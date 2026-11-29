"""Run against the local, freshly provisioned board with a disposable printer ID."""
import base64
import json
import os
import time
import sys
import urllib.error
import urllib.request

BASE = "http://localhost:5000"
printer = "/api/tulostin/987654"

def call(path, payload=None, auth=None):
    headers = {"Content-Type": "application/json"}
    if auth:
        headers["Authorization"] = auth
    data = None if payload is None else json.dumps(payload).encode()
    with urllib.request.urlopen(urllib.request.Request(BASE+path,data=data,headers=headers),timeout=8) as response:
        return json.load(response)

def wait_for_state(state):
    for _ in range(40):
        if call("/api/tilat").get("987654",{}).get("tila")==state:
            return
        time.sleep(.25)
    raise AssertionError(state)

def main():
    token = "Bearer "+os.environ["PUBLISHER_PASSWORD"]
    operator = "Basic "+base64.b64encode(("operator:"+os.environ["OPERATOR_PASSWORD"]).encode()).decode()
    for _ in range(60):
        with urllib.request.urlopen(BASE+"/api/tilat", timeout=5) as response:
            if response.headers.get("X-MQTT-Connected") == "1":
                break
        time.sleep(.5)
    else:
        raise AssertionError("MQTT connection timeout")
    assert len(call("/api/demo")) == 4
    for state in ["tulostaa","valmis"]:
        call(printer+"/telemetry",{"tiedosto":"smoke.stl","tila":state,"grammat":65},token)
        wait_for_state(state)
    if "--local-demo" in sys.argv:
        call(printer+"/noudettu",{})
    else:
        confirm_with_login(operator)
    wait_for_state("vapaa")
    row = call("/api/history?printer=987654")["recent"][0]
    assert row["file"]=="smoke.stl" and row["result"]=="valmis" and row["picked"] is not None


def confirm_with_login(operator):
    try:
        call(printer+"/noudettu",{})
    except urllib.error.HTTPError as error:
        assert error.code==401
    else:
        raise AssertionError("Unauthenticated pickup succeeded")
    call(printer+"/noudettu",{},operator)

if __name__ == "__main__":
    main()
