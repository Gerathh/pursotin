"""Optional outbound event relay, isolated from MQTT receipt and web requests."""
import json
import logging
import os
import queue
import threading
import urllib.request

events = queue.Queue(maxsize=256)

def start():
    url = os.environ.get("PURSOTIN_WEBHOOK", "")
    if not url:
        return
    if not url.startswith("https://"):
        raise ValueError("PURSOTIN_WEBHOOK requires HTTPS")

    def deliver():
        while True:
            payload = events.get()
            try:
                request = urllib.request.Request(url, json.dumps(payload).encode(),
                                                 {"Content-Type":"application/json"})
                with urllib.request.urlopen(request, timeout=5):
                    pass
            except OSError:
                logging.warning("Pursotin webhook delivery failed")
            finally:
                events.task_done()

    threading.Thread(target=deliver, name="event-relay", daemon=True).start()

def emit(printer, event, timestamp):
    if os.environ.get("PURSOTIN_WEBHOOK"):
        try:
            events.put_nowait(dict(printer=printer,event=event,timestamp=timestamp))
        except queue.Full:
            logging.warning("Pursotin webhook queue is full")
