"""Pursotin desktop controls for the local Debian demo printers."""
import json
import os
import re
import socket
from pathlib import Path
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import messagebox, ttk
import webbrowser

HERE = Path(__file__).resolve().parent
from simulator_worker import PRINTERS


class Simulator:
    def __init__(self, root):
        self.root = root
        self.jobs = {}
        self.tunnel = None
        self.tunnel_target = None
        self.closing = False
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
        self.remote = tk.BooleanVar(value="--remote" in sys.argv)
        self.target = tk.StringVar()
        self.remote_toggle = ttk.Checkbutton(panel, text="Etäyhteys Tailscalella", variable=self.remote,
                                            command=self.change_target)
        self.remote_toggle.grid(row=8, column=0, sticky="w")
        self.host = ttk.Entry(panel, textvariable=self.target, state="disabled")
        self.host.grid(row=8, column=1, sticky="ew")
        self.change_target()
        ttk.Label(panel, text="Etäosoite: käyttäjä@Tailscale-nimi tai käyttäjä@100.x.y.z").grid(
            row=9, column=0, columnspan=2, sticky="w")
        buttons = ttk.Frame(panel)
        buttons.grid(row=10, column=0, columnspan=2, sticky="w", pady=(12, 4))
        self.start_button = ttk.Button(buttons, text="Käynnistä tulostus", command=self.start)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(buttons, text="Simuloi häiriö", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=4)
        ttk.Button(buttons, text="Avaa live-taulu", command=self.open_board).pack(side="left")
        self.status = tk.StringVar(value="Valitse asetukset ja käynnistä tulostus.")
        ttk.Label(panel, textvariable=self.status, wraplength=400).grid(row=11, column=0, columnspan=2, sticky="w", pady=6)
        self.selected = self.values["printer"].get()
        self.defaults = {key: value.get() for key, value in self.values.items() if key != "printer"}
        self.settings = {}
        self.values["printer"].trace_add("write", self.select_printer)
        root.protocol("WM_DELETE_WINDOW", self.close)

    def change_target(self):
        self.host.configure(state="normal" if self.remote.get() else "disabled")

    def destination(self):
        target = self.target.get().strip()
        if not re.fullmatch(r"(?:[a-zA-Z0-9_][\w.-]*@)?[a-zA-Z0-9][a-zA-Z0-9.-]*", target):
            raise ValueError("Anna etäosoite, esimerkiksi jere@debian.")
        return target

    def ssh(self):
        return ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
                "-o", "ConnectTimeout=8", "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=2"]

    def close_tunnel(self):
        if self.tunnel is not None:
            if self.tunnel.poll() is None:
                self.tunnel.terminate()
            self.tunnel = None
            self.tunnel_errors.close()

    def open_board(self):
        if not self.remote.get():
            webbrowser.open("http://localhost:5000/?simulator")
            return
        try:
            target = self.destination()
            if self.tunnel is None or self.tunnel.poll() is not None or self.tunnel_target != target:
                self.close_tunnel()
                with socket.socket() as sock:
                    try:
                        sock.bind(("127.0.0.1", 5000))
                    except OSError:
                        sock.bind(("127.0.0.1", 0))
                    self.port = sock.getsockname()[1]
                self.tunnel_target = target
                self.tunnel_errors = tempfile.TemporaryFile()
                self.tunnel = subprocess.Popen(self.ssh()+["-N", "-o", "ExitOnForwardFailure=yes",
                    "-L", f"127.0.0.1:{self.port}:127.0.0.1:5000", target], stderr=self.tunnel_errors)
            self.wait_for_tunnel(self.tunnel, 0)
        except (OSError, ValueError) as error:
            self.status.set(str(error))

    def wait_for_tunnel(self, tunnel, attempt):
        if tunnel is not self.tunnel:
            return
        if tunnel.poll() is not None:
            self.tunnel_errors.seek(0)
            self.status.set(self.tunnel_errors.read(500).decode(errors="replace") or "SSH-yhteys suljettiin.")
            self.close_tunnel()
            return
        try:
            with socket.create_connection(("127.0.0.1", self.port), timeout=.1):
                pass
        except OSError:
            if attempt < 100:
                self.root.after(120, lambda: self.wait_for_tunnel(tunnel, attempt+1))
            else:
                self.status.set("SSH-tunnelin avaaminen aikakatkaistiin.")
                self.close_tunnel()
            return
        webbrowser.open(f"http://localhost:{self.port}/?simulator")

    def start(self):
        printer = self.values["printer"].get()
        if self.closing or printer in self.jobs:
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
        errors = tempfile.TemporaryFile()
        process = None
        try:
            if self.remote.get():
                command = self.ssh()+[self.destination(), "/usr/bin/python3", "/opt/pursotin/tilataulu/simulator_worker.py"]
            else:
                command = ["/usr/bin/python3", str(HERE/"simulator_worker.py")]
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=errors)
            process.stdin.write((json.dumps(values)+"\n").encode())
            process.stdin.flush()
        except (OSError, ValueError) as error:
            if process is not None:
                process.terminate()
                process.wait()
                process.stdin.close()
            errors.close()
            self.status.set(str(error))
            return
        self.jobs[printer] = (process, errors)
        self.refresh_controls()
        self.status.set(f"{printer} · {values['file']} · {values['seconds']} s")
        self.root.after(150, lambda: self.check(printer))

    def select_printer(self, *_):
        self.settings[self.selected] = {key: self.values[key].get() for key in self.defaults}
        self.selected = self.values["printer"].get()
        for key, value in self.settings.get(self.selected, self.defaults).items():
            self.values[key].set(value)
        self.refresh_controls()

    def refresh_controls(self):
        printer = self.values["printer"].get()
        busy = printer in self.jobs
        for widget, state in self.inputs[1:]:
            widget.configure(state="disabled" if busy else state)
        self.start_button.configure(state="disabled" if busy or self.closing else "normal")
        can_stop = busy and not self.jobs[printer][0].stdin.closed
        self.stop_button.configure(state="normal" if can_stop else "disabled")
        self.remote_toggle.configure(state="disabled" if self.jobs else "normal")
        self.host.configure(state="normal" if self.remote.get() and not self.jobs else "disabled")

    def check(self, printer):
        process, errors = self.jobs[printer]
        result = process.poll()
        if result is None:
            self.root.after(150, lambda: self.check(printer))
            return
        process.stdin.close()
        errors.seek(0)
        error = errors.read(1000).decode(errors="replace").strip()
        errors.close()
        del self.jobs[printer]
        if self.closing and not self.jobs:
            self.close_tunnel()
            self.root.destroy()
            return
        self.refresh_controls()
        messages = {0: "Tuloste on valmis noudettavaksi live-taulussa.",
                    75: "Tulostimella on jo tulostus käynnissä.",
                    76: "Nouda edellinen tuloste ja paina live-taulussa Merkitse noudetuksi.",
                    130: "Häiriö lähetetty live-taululle."}
        self.status.set(f"{printer} · {messages.get(result, error or 'Simulointi epäonnistui.')}")

    def stop(self):
        printer = self.values["printer"].get()
        if printer in self.jobs:
            self.jobs[printer][0].stdin.close()
            self.refresh_controls()
            self.status.set(f"{printer} · Keskeytetään tulostusta…")

    def close(self):
        if not self.jobs:
            self.close_tunnel()
            self.root.destroy()
        elif messagebox.askyesno("Sulje simulaattori", "Keskeytetäänkö kaikki käynnissä olevat tulostukset?"):
            self.closing = True
            for process, _ in self.jobs.values():
                process.stdin.close()
            self.refresh_controls()


if __name__ == "__main__":
    window = tk.Tk()
    Simulator(window)
    window.mainloop()
