# ha_client.py
# Minimal Home Assistant REST client for MicroPython (Pico W).
# Pulls every value we need in ONE request via HA's /api/template endpoint.
# Plain HTTP to local HA via raw sockets - no external libraries required.

import usocket as socket
import json as ujson
import gc

# ---------------------------------------------------------------------------
from secrets import HA_HOST, HA_PORT, HA_TOKEN
from secrets import (DRYER_MODE, DRYER_PHASE, DRYER_REMAINING, DRYER_PROGRAM_NAME,
                      DRYER_PAUSED, DRYER_DOOR, DRYER_REMOTE,
                      OCTOPUS_DISPATCH, OCTOPUS_RATE, WEATHER_ENTITY,
                      DRYER_TARGET_ENTITY)
# ---------------------------------------------------------------------------

ENTITIES = [
    DRYER_MODE,
    DRYER_PHASE,
    DRYER_REMAINING,
    DRYER_PROGRAM_NAME,
    DRYER_PAUSED,
    DRYER_DOOR,
    DRYER_REMOTE,
    OCTOPUS_DISPATCH,
    OCTOPUS_RATE,
    WEATHER_ENTITY,
]
KEYS = ["mode", "phase", "remaining", "program",
        "paused", "door", "remote", "dispatch", "rate", "weather"]

# Extra fields that need more than a plain states() call.
_EXTRA = ["{{ state_attr('%s','temperature') | default('', true) }}" % WEATHER_ENTITY]
_EXTRA_KEYS = ["temp"]

ALL_KEYS = KEYS + _EXTRA_KEYS

# One-line, pipe-separated template -> tiny response, trivial to parse.
_TEMPLATE = "|".join(["{{ states('%s') }}" % e for e in ENTITIES] + _EXTRA)


def _post(path, body):
    addr = socket.getaddrinfo(HA_HOST, HA_PORT)[0][-1]
    s = socket.socket()
    s.settimeout(8)
    try:
        s.connect(addr)
        req  = "POST %s HTTP/1.0\r\n" % path
        req += "Host: %s:%d\r\n" % (HA_HOST, HA_PORT)
        req += "Authorization: Bearer %s\r\n" % HA_TOKEN
        req += "Content-Type: application/json\r\n"
        req += "Content-Length: %d\r\n" % len(body)
        req += "Connection: close\r\n\r\n"
        req += body
        s.send(req.encode())
        resp = b""
        while True:
            chunk = s.recv(256)
            if not chunk:
                break
            resp += chunk
    finally:
        s.close()
    head, _, payload = resp.partition(b"\r\n\r\n")
    status = 0
    try:
        status = int(head.split(b" ")[1])
    except:
        pass
    return status, payload


def fetch():
    """Return a dict of entity states keyed by KEYS, or None on failure."""
    body = ujson.dumps({"template": _TEMPLATE})
    try:
        status, payload = _post("/api/template", body)
    except Exception as e:
        print("HA fetch error:", e)
        gc.collect()
        return None
    gc.collect()
    if status != 200:
        print("HA HTTP status:", status, "body:", payload[:200])
        return None
    parts = payload.decode().strip().split("|")
    if len(parts) != len(ALL_KEYS):
        print("HA parse mismatch (%d vs %d):" % (len(parts), len(ALL_KEYS)), payload[:120])
        # degrade gracefully: keep what we got rather than dropping the link
        parts = (parts + [""] * len(ALL_KEYS))[:len(ALL_KEYS)]
    return dict(zip(ALL_KEYS, (p.strip() for p in parts)))


# ---------------- control: start a programme ----------------
# Target entity for hon.start_program. If starts are accepted by HA (HTTP 200)
# but the dryer never reacts, this is the first thing to try changing - any
# entity belonging to the dryer device should work.
TARGET_ENTITY = DRYER_TARGET_ENTITY


def call_service(domain, service, payload):
    """POST /api/services/<domain>/<service>. Returns (status, body)."""
    body = ujson.dumps(payload)
    return _post("/api/services/%s/%s" % (domain, service), body)


def start_program(program, delay_min=0):
    """Ask hOn to start `program` (hqd_* code). delay_min queues a delayed
    start (hOn takes it in minutes, 30-min steps, max 1410)."""
    payload = {"entity_id": TARGET_ENTITY, "program": program}
    if delay_min:
        payload["parameters"] = {"delayTime": str(delay_min)}
    return call_service("hon", "start_program", payload)
