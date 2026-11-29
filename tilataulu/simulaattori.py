"""Pursotin desktop controls for the local Debian demo printers."""
import os
from pathlib import Path
import subprocess
import tempfile
import tkinter as tk
from tkinter import messagebox, ttk
import webbrowser

HERE = Path(__file__).resolve().parent
PRINTERS = {"Säde": "901", "Havu": "902", "Loimu": "903", "Usva": "904"}


class Simulator:
    def __init__(self, root):
        self.root = root
        self.process = None
        self.closing = False
        self.stopping = False
        self.values = {}
        root.title("Pursotin · Simulaattori")
        panel = ttk.Frame(root, padding=18)
        panel.grid(sticky="nsew")
        root.columnconfigure(0, weight=1)
        panel.columnconfigure(1, weight=1)
        ttk.Label(panel, text="Tulostussimulaattori", font=("TkDefaultFont", 16, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        rows = [
            ("printer", "Demotulostin", "Säde", tuple(PRINTERS)),
            ("file", "Tulosteen nimi", "Anturikotelo.stl", None),
            ("seconds", "Kesto (sekuntia)", "30", None),
            ("nozzle", "Suutin (°C)", "215", None),
            ("bed", "Tulostusalusta (°C)", "60", None),
            ("material", "Filamentti", "PLA", ("PLA", "PETG", "ABS", "ASA", "TPU")),
            ("grams", "Filamenttia jäljellä (g)", "340", None),
        ]
        self.inputs = []
        for row, (key, label, default, options) in enumerate(rows, 1):
            value = tk.StringVar(value=default)
            self.values[key] = value
            ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w", padx=(0, 16))
            if options:
                widget = ttk.Combobox(panel, textvariable=value, values=options, state="readonly")
            else:
                widget = ttk.Entry(panel, textvariable=value)
            widget.grid(row=row, column=1, sticky="ew", pady=3)
            self.inputs.append((widget, "readonly" if options else "normal"))
        buttons = ttk.Frame(panel)
        buttons.grid(row=8, column=0, columnspan=2, sticky="w", pady=(12, 4))
        self.start_button = ttk.Button(buttons, text="Käynnistä tulostus", command=self.start)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(buttons, text="Simuloi häiriö", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=4)
        ttk.Button(buttons, text="Avaa live-taulu", command=lambda: webbrowser.open("http://localhost:5000/")).pack(side="left")
        self.status = tk.StringVar(value="Valitse asetukset ja käynnistä tulostus.")
        ttk.Label(panel, textvariable=self.status, wraplength=400).grid(row=9, column=0, columnspan=2, sticky="w", pady=6)
        root.protocol("WM_DELETE_WINDOW", self.close)

    def start(self):
        if self.process is not None:
            return
        values = {key: value.get().strip() for key, value in self.values.items()}
        if not values["file"] or len(values["file"].encode()) > 255:
            self.status.set("Anna tulosteelle nimi (1–255 tavua).")
            return
        for key, maximum, label in [("seconds",86400,"Kesto"), ("nozzle",500,"Suutin"),
                                    ("bed",200,"Tulostusalusta"), ("grams",10000,"Filamentin määrä")]:
            minimum = 1 if key == "seconds" else 0
            try:
                number = int(values[key])
                if not minimum <= number <= maximum:
                    raise ValueError()
                values[key] = str(number)
            except ValueError:
                self.status.set(f"{label}: anna kokonaisluku väliltä {minimum}–{maximum}.")
                return
        env = dict(os.environ, PURSOTIN_GUI_JOB="1", PURSOTIN_NAME=values["printer"],
                   PURSOTIN_MATERIAL=values["material"], PURSOTIN_GRAMS=values["grams"],
                   PURSOTIN_NOZZLE=values["nozzle"], PURSOTIN_BED=values["bed"])
        self.errors = tempfile.TemporaryFile()
        try:
            printer = PRINTERS[values["printer"]]
            locks = Path(os.environ.get("XDG_CACHE_HOME", Path.home()/".cache"))/"pursotin"
            locks.mkdir(mode=0o700, parents=True, exist_ok=True)
            self.process = subprocess.Popen(["flock", "--no-fork", "-n", "-E", "75", str(locks/f"{printer}.lock"),
                                             "/bin/bash", str(HERE/"simuloi.sh"), printer,
                                             values["seconds"], values["file"]], env=env, stderr=self.errors)
        except OSError as error:
            self.errors.close()
            self.status.set(str(error))
            return
        self.stopping = False
        for widget, _ in self.inputs:
            widget.configure(state="disabled")
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.status.set(f"{values['printer']} · {values['file']} · {values['seconds']} s")
        self.root.after(150, self.check)

    def check(self):
        result = self.process.poll()
        if result is None:
            self.root.after(150, self.check)
            return
        self.errors.seek(0)
        error = self.errors.read(500).decode(errors="replace").strip()
        self.errors.close()
        self.process = None
        if self.closing:
            self.root.destroy()
            return
        for widget, state in self.inputs:
            widget.configure(state=state)
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
        if result == 0:
            self.status.set("Tuloste on valmis noudettavaksi live-taulussa.")
        elif result == 75:
            self.status.set("Tulostin on jo käytössä toisessa simulaattori-ikkunassa.")
        elif result == 130:
            self.status.set("Häiriö lähetetty live-taululle.")
        else:
            self.status.set(error or "Simulointi epäonnistui. Tarkista Mosquitto-yhteys.")

    def stop(self):
        if self.process and self.process.poll() is None and not self.stopping:
            self.stopping = True
            self.process.terminate()
            self.stop_button.configure(state="disabled")
            self.status.set("Keskeytetään tulostusta…")

    def close(self):
        if self.process is None:
            self.root.destroy()
        elif messagebox.askyesno("Sulje simulaattori", "Keskeytetäänkö tulostus ja suljetaanko ikkuna?"):
            self.closing = True
            self.stop()


if __name__ == "__main__":
    window = tk.Tk()
    Simulator(window)
    window.mainloop()
