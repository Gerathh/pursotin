"""Build the public read-only example from the same SQLite seed as Ansible."""
import json
import os
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"tilataulu"))
import history

with tempfile.TemporaryDirectory() as folder:
    os.environ["PURSOTIN_DB"] = str(Path(folder)/"sample.db")
    history.initialize(1795950000)
    printers = history.demo()
    result = dict(printers=printers, history={key:history.report(True,key) for key in ["", *printers]})
    target = root/"tilataulu/static/example.json"
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
