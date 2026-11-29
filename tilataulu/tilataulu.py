#!/usr/bin/env python3
"""Tilataulu: kuuntelee MQTT-viestejä (paho) ja jakaa tilan selaimelle (flask)."""
import logging
import os
import threading
from datetime import datetime

import paho.mqtt.client as mqtt
from flask import Flask, jsonify, request, send_from_directory

MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")  # Tailscale-IP tai nimi, esim. 100.x.y.z
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1886"))
TOPIC = "tulostin/+/+"  # tulostin/<numero>/<kenttä>
KENTAT = {"tila", "tiedosto", "edistyminen", "jaljella"}
HERE = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
logging.getLogger("werkzeug").setLevel(logging.ERROR)  # ei GET-rivejä lokiin
tilat = {}  # {"2": {"tila": "valmis", "tiedosto": "Kiinnike.stl", "aika": "12:34:56"}}
lukko = threading.Lock()
mqtt_client = None
kuittaukset = set()


def on_connect(client, userdata, flags, rc, properties=None):
    print(f"MQTT yhdistetty ({MQTT_HOST}:{MQTT_PORT}), rc={rc}")
    client.subscribe(TOPIC)


def on_message(client, userdata, msg):
    osat = msg.topic.split("/")
    if len(osat) != 3 or osat[2] not in KENTAT:
        return
    numero, kentta = osat[1], osat[2]
    arvo = msg.payload.decode("utf-8", errors="replace").strip()
    with lukko:
        if arvo == "":  # tyhjä retain-viesti poistaa kentän (tai koko tulostimen)
            if kentta == "tila":
                tilat.pop(numero, None)
            else:
                tilat.get(numero, {}).pop(kentta, None)
            return
        tulostin = tilat.setdefault(numero, {})
        if kentta == "tila":
            arvo = arvo.lower()
            tulostin["aika"] = datetime.now().strftime("%H:%M:%S")
        tulostin[kentta] = arvo
    print(f"Tulostin {numero}: {kentta} = {arvo}")


def käynnistä_mqtt():
    global mqtt_client
    try:  # paho-mqtt 2.x
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:  # paho-mqtt 1.x
        client = mqtt.Client()
    mqtt_client = client
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect_async(MQTT_HOST, MQTT_PORT, keepalive=30)
    client.loop_start()  # yhdistää uudelleen automaattisesti


@app.route("/")
def index():
    return send_from_directory(HERE, "index.html")


@app.route("/images/pursotinlogo.png")
def logo():
    return send_from_directory(
        os.path.join(HERE, "..", "images"), "pursotinlogo.png"
    )


@app.route("/api/tilat")
def api_tilat():
    with lukko:
        # näytetään vain tulostimet, joille on asetettu tila
        vastaus = jsonify({n: t for n, t in tilat.items() if "tila" in t})
    vastaus.headers["X-MQTT-Connected"] = (
        "1" if mqtt_client is not None and mqtt_client.is_connected() else "0"
    )
    return vastaus


@app.post("/api/tulostin/<numero>/noudettu")
def noudettu(numero):
    # JSON-vaatimus estää tavallisen ristiinsivuston lomakepyynnön.
    if not request.is_json:
        return jsonify(error="JSON-pyyntö vaaditaan"), 415
    if not numero.isascii() or not numero.isdigit():
        return jsonify(error="Virheellinen tulostimen numero"), 400

    client = mqtt_client
    with lukko:
        if tilat.get(numero, {}).get("tila") != "valmis":
            return jsonify(error="Tulostus ei ole valmis noudettavaksi"), 409
        if numero in kuittaukset:
            return jsonify(error="Noutokuittaus on jo käynnissä"), 409
        if client is None or not client.is_connected():
            return jsonify(error="Ei MQTT-yhteyttä"), 503
        kuittaukset.add(numero)

    try:
        # Tyhjät retained-viestit poistavat vanhan työn tiedot.
        # Julkaistaan vapaa vasta kun vanhat kentät on kuitattu brokerilta.
        for kentta in ("tiedosto", "edistyminen", "jaljella"):
            info = client.publish(
                f"tulostin/{numero}/{kentta}", b"", qos=1, retain=True
            )
            if info.rc != mqtt.MQTT_ERR_SUCCESS:
                raise RuntimeError("MQTT-julkaisu epäonnistui")
            info.wait_for_publish(timeout=2)
            if not info.is_published():
                raise RuntimeError("MQTT-kuittaus puuttuu")

        with lukko:
            if tilat.get(numero, {}).get("tila") != "valmis":
                return jsonify(error="Tulostimen tila muuttui"), 409
            info = client.publish(
                f"tulostin/{numero}/tila", "vapaa", qos=1, retain=True
            )
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError("MQTT-julkaisu epäonnistui")
        info.wait_for_publish(timeout=2)
        if not info.is_published():
            raise RuntimeError("MQTT-kuittaus puuttuu")
        return jsonify(ok=True)
    except (RuntimeError, ValueError):
        return jsonify(error="MQTT-kuittaus epäonnistui; tarkista tulostimen tila"), 503
    finally:
        with lukko:
            kuittaukset.discard(numero)


if __name__ == "__main__":
    käynnistä_mqtt()
    app.run(host="0.0.0.0", port=5000)
