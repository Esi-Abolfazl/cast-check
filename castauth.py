# /// script
# dependencies = ["cryptography"]
# ///
"""Do what a phone does before casting: ask the receiver for its device certificate and check it.

Usage: uv run castauth.py <host>
"""
import os, socket, ssl, struct, sys, datetime
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding


from cast_proto import field, parse

NS = b"urn:x-cast:com.google.cast.tp.deviceauth"
host = sys.argv[1]
nonce = os.urandom(16)
challenge = field(1, 0, 1) + field(2, 2, nonce) + field(3, 0, 1)  # PKCS1v15, nonce, SHA256
auth_msg = field(1, 2, challenge)
msg = (field(1, 0, 0) + field(2, 2, b"sender-0") + field(3, 2, b"receiver-0")
       + field(4, 2, NS) + field(5, 0, 1) + field(7, 2, auth_msg))

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
with socket.create_connection((host, 8009), timeout=10) as raw, ctx.wrap_socket(raw) as s:
    peer_der = s.getpeercert(binary_form=True)
    s.sendall(struct.pack(">I", len(msg)) + msg)
    while True:
        hdr = b""
        while len(hdr) < 4:
            hdr += s.recv(4 - len(hdr))
        ln = struct.unpack(">I", hdr)[0]
        body = b""
        while len(body) < ln:
            body += s.recv(ln - len(body))
        cm = parse(body)
        if cm.get(4, [b""])[0] == NS:
            break

dam = parse(cm[7][0])
if 3 in dam:
    print("RESULT: receiver returned AuthError", parse(dam[3][0]))
    sys.exit(1)
resp = parse(dam[2][0])
now = datetime.datetime.now(datetime.timezone.utc)
leaf = x509.load_der_x509_certificate(resp[2][0])
chain = [leaf] + [x509.load_der_x509_certificate(c) for c in resp.get(3, [])]
for c in chain:
    ok = c.not_valid_before_utc <= now <= c.not_valid_after_utc
    print(f"cert: {c.subject.rfc4514_string()}\n  issuer: {c.issuer.rfc4514_string()}\n"
          f"  valid {c.not_valid_before_utc:%Y-%m-%d %H:%M} to {c.not_valid_after_utc:%Y-%m-%d %H:%M} UTC: {'OK' if ok else 'EXPIRED/NOT YET'}")
for child, parent in zip(chain, chain[1:]):
    parent.public_key().verify(child.signature, child.tbs_certificate_bytes,
                               padding.PKCS1v15(), child.signature_hash_algorithm)
    print(f"  chain link OK: {child.subject.rfc4514_string()} signed by {parent.subject.rfc4514_string()}")
leaf.public_key().verify(resp[1][0], nonce + peer_der, padding.PKCS1v15(), hashes.SHA256())
print("RESULT: signature over nonce + TLS certificate verifies with the device certificate")
