"""Run one demo job; closing the controller input interrupts it, also over SSH."""
import json
import os
from pathlib import Path
import select
import subprocess
import sys

PRINTERS = {"Säde": "901", "Havu": "902", "Loimu": "903", "Usva": "904"}

def main():
    job = json.loads(sys.stdin.buffer.readline(8192))
    printer = PRINTERS[job["printer"]]
    seconds = int(job["seconds"])
    if not 1 <= seconds <= 86400 or not 1 <= len(job["file"].encode()) <= 255:
        raise ValueError("Virheellinen kesto tai nimi")
    env = dict(os.environ, PURSOTIN_GUI_JOB="1", PURSOTIN_NAME=job["printer"],
               PURSOTIN_MATERIAL=job["material"], PURSOTIN_GRAMS=job["grams"],
               PURSOTIN_NOZZLE=job["nozzle"], PURSOTIN_BED=job["bed"])
    locks = Path(os.environ.get("XDG_CACHE_HOME", Path.home()/".cache"))/"pursotin"
    locks.mkdir(mode=0o700, parents=True, exist_ok=True)
    script = Path(__file__).resolve().with_name("simuloi.sh")
    process = subprocess.Popen(["flock","--no-fork","-n","-E","75",str(locks/f"{printer}.lock"),
                                "/bin/bash",str(script),printer,str(seconds),job["file"]],
                               env=env, stdin=subprocess.DEVNULL)
    while process.poll() is None:
        if select.select([sys.stdin.buffer], [], [], .2)[0]:
            process.terminate()
            break
    return process.wait()

if __name__ == "__main__":
    sys.exit(main())
