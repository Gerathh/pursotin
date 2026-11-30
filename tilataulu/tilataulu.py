#!/usr/bin/env python3
"""Tilataulu: kuuntelee MQTT-viestejä (paho) ja jakaa tilan selaimelle (flask)."""
import hmac
import time
from simulator_worker import PRINTERS
import history
import events
import math
import logging
import os
import threading
from datetime import datetime

import paho.mqtt.client as mqtt
from flask import Flask, jsonify, request, send_from_directory

MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")  # Tailscale-IP tai nimi, esim. 100.x.y.z
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1886"))
TOPIC = "tulostin/+/+"  # tulostin/<numero>/<kenttä>
KENTAT = {"tila", "tiedosto", "edistyminen", "jaljella", "nimi", "malli", "omistaja", "suutin", "alusta", "filamentti", "grammat", "heartbeat", "kamera"}
HERE = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16384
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
    if not numero.isascii() or not numero.isdigit() or len(numero) > 12 or len(msg.payload) > 1024:
        return
    now = int(time.time())
    arvo = msg.payload.decode("utf-8", errors="replace").strip()
    with lukko:
        if kentta in ("nimi", "malli"):
            history.save_profile(numero, kentta, arvo or None)
        if arvo == "":  # tyhjä retain-viesti poistaa kentän (tai koko tulostimen)
            if kentta == "tila":
                if not msg.retain:
                    history.record(numero, "poistettu", None, now)
                history.update_fault(numero, "poistettu")
                tilat.pop(numero, None)
            else:
                tilat.get(numero, {}).pop(kentta, None)
            return
        if numero not in tilat:
            tilat[numero] = history.profile(numero)
        tulostin = tilat[numero]
        if not msg.retain:
            tulostin["seen"] = now
            if kentta == "jaljella":
                tulostin["eta_updated"] = now
        if kentta == "tila":
            arvo = arvo.lower()
            history.update_fault(numero, arvo)
            if not msg.retain and (arvo != tulostin.get("tila") or not tulostin.get("confirmed_state")):
                history.record(numero, arvo, tulostin.get("tiedosto"), now)
                tulostin["confirmed_state"] = True
                tulostin["state_since"] = now
                if arvo in ("vapaa", "valmis", "hairio"):
                    events.emit(numero, arvo, now)
            tulostin["aika"] = datetime.now().strftime("%H:%M:%S")
        tulostin[kentta] = arvo



def käynnistä_mqtt():
    global mqtt_client
    try:  # paho-mqtt 2.x
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:  # paho-mqtt 1.x
        client = mqtt.Client()
    mqtt_client = client
    if os.environ.get("MQTT_PASSWORD"):
        client.username_pw_set("board", os.environ["MQTT_PASSWORD"])
    if os.environ.get("MQTT_CA"):
        client.tls_set(os.environ["MQTT_CA"])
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


def is_stale(t, printer=None):
    # Simulated jobs stop publishing at completion and wait for an explicit pickup.
    if printer in PRINTERS.values() and t.get("tila") == "valmis":
        return False
    return time.time() - t.get("seen", 0) > 90

@app.get("/api/demo")
def demo():
    return jsonify(history.demo())

@app.get("/api/history")
def jobs():
    return jsonify(history.report(request.args.get("demo") == "1", request.args.get("printer")))

@app.post("/api/tulostin/<numero>/telemetry")
def telemetry(numero):
    """Accept normalized HTTP telemetry from a printer or an adapter."""
    password = os.environ.get("PUBLISHER_PASSWORD", "")
    token = request.headers.get("Authorization", "")
    if not password or not hmac.compare_digest(token.encode(), ("Bearer " + password).encode()):
        return jsonify(error="Publisher token required"), 401
    fields = request.get_json(silent=True)
    if not (numero.isascii() and numero.isdigit() and len(numero) <= 12 and
            isinstance(fields, dict) and fields and fields.keys() <= KENTAT):
        return jsonify(error="Invalid printer or fields"), 400
    for key, value in fields.items():
        if type(value) not in (str, int, float) or len(str(value).encode()) > 1024:
            return jsonify(error="Invalid value"), 400
        if key == "tila" and value not in ("tulostaa","vapaa","valmis","hairio"):
            return jsonify(error="Invalid state"), 400
        if key in ("jaljella","edistyminen","grammat","suutin","alusta"):
            try:
                number = float(value)
            except ValueError:
                return jsonify(error="Invalid number"), 400
            if not math.isfinite(number) or number < 0 or (key == "edistyminen" and number > 100):
                return jsonify(error="Invalid range"), 400
    client = mqtt_client
    if not client or not client.is_connected():
        return jsonify(error="Broker unavailable"), 503
    try:
        for key in sorted(fields, key=lambda k: k == "tila"):
            receipt = client.publish(f"tulostin/{numero}/{key}", str(fields[key]), qos=1, retain=True)
            receipt.wait_for_publish(timeout=2)
            if not receipt.is_published():
                raise RuntimeError()
    except (RuntimeError,ValueError):
        return jsonify(error="Incomplete publish; retry the snapshot"), 503
    return jsonify(ok=True)

@app.route("/api/tilat")
def api_tilat():
    with lukko:
        devices = {n: dict(t, stale=is_stale(t, n)) for n, t in tilat.items() if "tila" in t}
        if "simulator" in request.args or os.path.isfile("/etc/pursotin/local-demo"):
            for name, number in PRINTERS.items():
                device = devices.setdefault(number, {"tila": "vapaa", "stale": False})
                if device["tila"] == "vapaa":
                    device["stale"] = False
                device.setdefault("nimi", name)
                legacy_id = str(900 + int(number))
                legacy = devices.get(legacy_id)
                if legacy and legacy.get("nimi") == name and legacy["stale"]:
                    del devices[legacy_id]
        for fault in history.visible_faults():
            device = devices.setdefault(fault["printer"], {"tila": "waiting", "stale": True})
            device["fault_token"] = fault["token"]
            device["fault_acknowledged"] = bool(fault["acknowledged"])
        vastaus = jsonify(devices)
    vastaus.headers["X-MQTT-Connected"] = (
        "1" if mqtt_client is not None and mqtt_client.is_connected() else "0"
    )
    return vastaus


def operator_request_error(numero):
    # JSON-vaatimus estää tavallisen ristiinsivuston lomakepyynnön.
    if not request.is_json:
        return jsonify(error="JSON-pyyntö vaaditaan"), 415
    if not numero.isascii() or not numero.isdigit():
        return jsonify(error="Virheellinen tulostimen numero"), 400

    local_demo = (
        os.path.isfile("/etc/pursotin/local-demo")
        and request.remote_addr in {"127.0.0.1", "::1"}
        and request.host in {"localhost:5000", "127.0.0.1:5000", "[::1]:5000"}
        and request.headers.get("Origin", request.host_url.rstrip("/")) == request.host_url.rstrip("/")
    )
    if not local_demo:
        auth = request.authorization
        password = os.environ.get("OPERATOR_PASSWORD", "")
        if not password or not auth or auth.username != "operator" or not hmac.compare_digest((auth.password or "").encode(), password.encode()):
            return jsonify(error="Operator login required"), 401, {"WWW-Authenticate": 'Basic realm="Pursotin"'}
    return None

@app.post("/api/tulostin/<numero>/hairio/kuittaa")
def acknowledge_fault(numero):
    error = operator_request_error(numero)
    if error:
        return error
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("token"), str):
        return jsonify(error="Missing fault identifier"), 400
    if not history.acknowledge_fault(numero, data["token"]):
        return jsonify(error="Fault has changed"), 409
    return jsonify(ok=True)

@app.post("/api/tulostin/<numero>/noudettu")
def noudettu(numero):
    error = operator_request_error(numero)
    if error:
        return error
    client = mqtt_client
    with lukko:
        if is_stale(tilat.get(numero, {}), numero):
            return jsonify(error="Tilatieto on vanhentunut"), 409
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
        for kentta in ("tiedosto", "edistyminen", "jaljella", "omistaja"):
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
    history.initialize()
    events.start()
    käynnistä_mqtt()
    from waitress import serve
    serve(app, host=os.environ.get("WEB_HOST", "127.0.0.1"), port=5000)
