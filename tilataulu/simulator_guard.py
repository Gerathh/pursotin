"""Check the broker's retained printer state before executing a simulator job."""
import errno
import os
from pathlib import Path
import socket
import sys
import time

import paho.mqtt.client as mqtt


def retained_state(printer):
    config = Path(os.environ.get("PURSOTIN_CLIENT_CONFIG", "/etc/pursotin/client")) / "mosquitto_pub"
    settings = dict(line.split(maxsplit=1) for line in config.read_text().splitlines() if line.strip())
    client = mqtt.Client(protocol=mqtt.MQTTv311)
    client.username_pw_set(settings["-u"], settings["-P"])
    client.tls_set(ca_certs=settings["--cafile"])
    topic = f"tulostin/{printer}/tila"
    state = None
    done = False

    def connected(client, userdata, flags, rc):
        if rc:
            raise RuntimeError("MQTT-kirjautuminen epäonnistui.")
        client.subscribe(topic, qos=1)

    def subscribed(client, userdata, mid, granted):
        if 128 in granted:
            raise RuntimeError("MQTT-tilatiedon lukeminen epäonnistui.")
        # Mosquitto queues matching retained messages when it handles SUBSCRIBE.
        # Wait for the following UNSUBACK so an empty topic needs no guessing timeout.
        client.unsubscribe(topic)

    def message(client, userdata, msg):
        nonlocal state
        state = msg.payload.decode()

    def unsubscribed(client, userdata, mid):
        nonlocal done
        done = True

    client.on_connect, client.on_subscribe = connected, subscribed
    client.on_message, client.on_unsubscribe = message, unsubscribed
    client.connect(os.environ.get("MQTT_HOST", "localhost"), int(os.environ.get("MQTT_PORT", "1886")))
    try:
        deadline = time.monotonic() + 8
        while not done:
            if time.monotonic() >= deadline or client.loop(timeout=0.5) != mqtt.MQTT_ERR_SUCCESS:
                raise RuntimeError("Tulostimen tilaa ei voitu tarkistaa MQTT-välittäjältä.")
    finally:
        client.disconnect()
    return state


def main():
    printer = sys.argv[1]
    if not printer.isascii() or not printer.isdigit() or len(printer) > 12:
        raise ValueError("Virheellinen tulostimen numero.")
    # All local and SSH publishers run on this Debian host. The kernel releases
    # the printer lock even if the simulator is killed. No writable home required.
    with socket.socket(socket.AF_UNIX) as lock:
        try:
            lock.bind("\0pursotin-simulator-" + printer)
        except OSError as error:
            if error.errno != errno.EADDRINUSE:
                raise
            print("Tulostin on käytössä.", file=sys.stderr)
            return 75
        state = retained_state(printer)
        if state == "valmis":
            print("Edellinen tuloste odottaa noutokuittausta.", file=sys.stderr)
            return 76
        if state == "tulostaa":
            print("Tulostin on jo käytössä.", file=sys.stderr)
            return 75
        lock.set_inheritable(True)
        script = Path(__file__).with_name("simulate_job.sh")
        os.execv("/bin/bash", ["bash", str(script), *sys.argv[1:]])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, KeyError, ValueError, RuntimeError) as error:
        sys.exit(str(error))
