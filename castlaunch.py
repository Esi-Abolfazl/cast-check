"""Launch a Cast receiver app on <host>, report what the receiver says, then stop it.

Usage: uv run castlaunch.py <host> [appId]   (default CC1AD845, Google's Default Media Receiver)
"""
import json, socket, ssl, struct, sys, time
from cast_proto import field, parse

host = sys.argv[1]
app = sys.argv[2] if len(sys.argv) > 2 else "CC1AD845"


def frame(ns, payload, dest="receiver-0"):
    m = (field(1, 0, 0) + field(2, 2, b"sender-0") + field(3, 2, dest.encode())
         + field(4, 2, ns.encode()) + field(5, 0, 0) + field(6, 2, json.dumps(payload).encode()))
    return struct.pack(">I", len(m)) + m


def recv(s):
    hdr = b""
    while len(hdr) < 4:
        hdr += s.recv(4 - len(hdr))
    ln = struct.unpack(">I", hdr)[0]
    body = b""
    while len(body) < ln:
        body += s.recv(ln - len(body))
    cm = parse(body)
    return cm[4][0].decode(), json.loads(cm[6][0]) if 6 in cm else None


CONN, HB, RCV = ("urn:x-cast:com.google.cast.tp.connection", "urn:x-cast:com.google.cast.tp.heartbeat",
                 "urn:x-cast:com.google.cast.receiver")
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
with socket.create_connection((host, 8009), timeout=30) as raw, ctx.wrap_socket(raw) as s:
    s.sendall(frame(CONN, {"type": "CONNECT"}))
    s.sendall(frame(RCV, {"type": "LAUNCH", "appId": app, "requestId": 1}))
    t0, session = time.time(), None
    while time.time() - t0 < 25:
        ns, p = recv(s)
        if ns == HB and p and p.get("type") == "PING":
            s.sendall(frame(HB, {"type": "PONG"})); continue
        if ns != RCV or not p:
            continue
        if p.get("type") == "LAUNCH_ERROR":
            print(f"RESULT: LAUNCH_ERROR {p.get('reason')} after {time.time()-t0:.1f}s"); break
        st = p.get("status")
        apps = (st.get("applications") if isinstance(st, dict) else None) or []
        hit = [a for a in apps if a.get("appId") == app]
        if p.get("requestId") == 1 and hit:
            session = hit[0]["sessionId"]
            print(f"RESULT: launched {hit[0].get('displayName')!r} after {time.time()-t0:.1f}s"); break
    else:
        print("RESULT: no answer to LAUNCH within 25 s")
    if session:
        time.sleep(2)
        s.sendall(frame(RCV, {"type": "STOP", "sessionId": session, "requestId": 2}))
        time.sleep(1)
        print("stopped")
