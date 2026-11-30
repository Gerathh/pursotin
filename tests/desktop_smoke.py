"""Run under Xvfb against the installed Debian MQTT stack."""
import json
import sys
from unittest.mock import patch
import time
import tkinter as tk
from urllib.request import Request, urlopen
from urllib.parse import urljoin

from simulaattori import Simulator

root = tk.Tk()
ui = Simulator(root)

def until(predicate):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        root.update()
        if predicate():
            return
        time.sleep(.05)
    raise AssertionError(ui.status.get())

def printer(number="1"):
    with urlopen("http://localhost:5000/api/tilat", timeout=3) as response:
        return json.load(response).get(number, {})

if "--ssh" in sys.argv:
    ui.remote_toggle.invoke()
    ui.target.set("root@localhost")
    with patch("webbrowser.open") as opener:
        ui.open_board()
        until(lambda: opener.called)
        with urlopen(urljoin(opener.call_args.args[0], "/api/demo"), timeout=5) as response:
            assert len(json.load(response)) == 4

ui.values["seconds"].set("0")
ui.start_button.invoke()
assert not ui.jobs
ui.values["seconds"].set("3")
ui.values["file"].set("Testi & kotelo.stl")
ui.values["grams"].set("65")
ui.start_button.invoke()
until(lambda: printer().get("tila") == "tulostaa")
data = printer()
assert data["nimi"] == "Säde"
assert (data["tiedosto"],data["grammat"],data["suutin"],data["alusta"]) == ("Testi & kotelo.stl","65","215","60")
ui.values["printer"].set("Havu")
ui.values["seconds"].set("60")
ui.start_button.invoke()
until(lambda: printer("2").get("tila") == "tulostaa")
assert "Havu" in ui.jobs
until(lambda: "Säde" not in ui.jobs and printer().get("tila") == "valmis")
ui.values["printer"].set("Säde")
ui.start_button.invoke()
until(lambda: "Säde" not in ui.jobs)
assert "Nouda edellinen" in ui.status.get()
assert printer()["tiedosto"] == "Testi & kotelo.stl"
assert printer("2")["tila"] == "tulostaa"

def post(path, data):
    request = Request("http://localhost:5000/api/tulostin/"+path,
                      json.dumps(data).encode(), {"Content-Type":"application/json"})
    with urlopen(request, timeout=5) as response:
        assert response.status == 200

post("1/noudettu", {})
until(lambda: printer().get("tila") == "vapaa")
ui.values["seconds"].set("30")
ui.start_button.invoke()
until(lambda: printer().get("tila") == "tulostaa")
ui.stop_button.invoke()
until(lambda: "Säde" not in ui.jobs and printer().get("tila") == "hairio")
assert printer("2")["tila"] == "tulostaa"
post("1/hairio/kuittaa", {"token": printer()["fault_token"]})
ui.values["printer"].set("Havu")
ui.stop_button.invoke()
until(lambda: not ui.jobs and printer("2").get("tila") == "hairio")
post("2/hairio/kuittaa", {"token": printer("2")["fault_token"]})
ui.close()
