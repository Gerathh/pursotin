"""Run under Xvfb against the installed Debian MQTT stack."""
import json
import time
import tkinter as tk
from urllib.request import urlopen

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
        return json.load(response).get("901", {})

ui.values["seconds"].set("0")
ui.start_button.invoke()
assert ui.process is None
ui.values["seconds"].set("3")
ui.values["file"].set("Testi & kotelo.stl")
ui.values["grams"].set("65")
ui.start_button.invoke()
until(lambda: printer().get("tila") == "tulostaa")
data = printer()
assert (data["tiedosto"],data["grammat"],data["suutin"],data["alusta"]) == ("Testi & kotelo.stl","65","215","60")
until(lambda: ui.process is None and printer().get("tila") == "valmis")
ui.values["seconds"].set("30")
ui.start_button.invoke()
until(lambda: printer().get("tila") == "tulostaa")
ui.stop_button.invoke()
until(lambda: ui.process is None and printer().get("tila") == "hairio")
root.destroy()
