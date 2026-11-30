"""Run under Xvfb against the installed Debian MQTT stack."""
import json
import sys
from unittest.mock import patch
import time
import tkinter as tk
from urllib.request import urlopen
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

def printer():
    with urlopen("http://localhost:5000/api/tilat", timeout=3) as response:
        return json.load(response).get("1", {})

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
assert ui.process is None
ui.values["seconds"].set("3")
ui.values["file"].set("Testi & kotelo.stl")
ui.values["grams"].set("65")
ui.start_button.invoke()
until(lambda: printer().get("tila") == "tulostaa")
data = printer()
assert data["nimi"] == "Säde"
assert (data["tiedosto"],data["grammat"],data["suutin"],data["alusta"]) == ("Testi & kotelo.stl","65","215","60")
until(lambda: ui.process is None and printer().get("tila") == "valmis")
ui.values["seconds"].set("30")
ui.start_button.invoke()
until(lambda: printer().get("tila") == "tulostaa")
ui.stop_button.invoke()
until(lambda: ui.process is None and printer().get("tila") == "hairio")
ui.close()
