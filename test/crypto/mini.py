# A small TLS 1.3 server of our own (X25519, ChaCha20 or AES-128), so the tests
# can make it lie in ways OpenSSL never would.
import hashlib, hmac, os, socket
from cryptography.hazmat.primitives.asymmetric import ec, x25519
from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305, AESGCM

H = lambda d: hashlib.sha256(d).digest()
mac = lambda k, d: hmac.new(k, d, "sha256").digest()
two = lambda v: v.to_bytes(2, "big")
three = lambda v: v.to_bytes(3, "big")
msg = lambda kind, body: bytes([kind]) + three(len(body)) + body
ext = lambda kind, body: two(kind) + two(len(body)) + body

def expand(key, label, data, n):
    info = two(n) + bytes([6 + len(label)]) + b"tls13 " + label + bytes([len(data)]) + data
    out, t, i = b"", b"", 1
    while len(out) < n:
        t = mac(key, t + info + bytes([i])); out += t; i += 1
    return out[:n]

class Keys:
    def __init__(self, secret, aes):
        self.secret = secret; self.aes = aes; self.n = 0
        k = expand(secret, b"key", b"", 16 if aes else 32)
        self.a = AESGCM(k) if aes else ChaCha20Poly1305(k)
        self.iv = int.from_bytes(expand(secret, b"iv", b"", 12), "big")
    def nonce(self):
        v = (self.iv ^ self.n).to_bytes(12, "big"); self.n += 1; return v
    def seal(self, kind, data, pad=0):
        inner = data + bytes([kind]) + bytes(pad)
        head = b"\x17\3\3" + two(len(inner) + 16)
        return head + self.a.encrypt(self.nonce(), inner, head)
    def open(self, head, body):
        p = self.a.decrypt(self.nonce(), body, head).rstrip(b"\0")
        return p[-1], p[:-1]

def read_record(c):
    def exact(n):
        b = b""
        while len(b) < n:
            g = c.recv(n - len(b))
            if not g: raise EOFError
            b += g
        return b
    head = exact(5)
    return head, exact(int.from_bytes(head[3:], "big"))

def serve(c, chain_der, key, twist=(), body=b"hello", rng=None):
    """twist: names of lies to tell; rng with twist 'damage' flips message bytes."""
    def take_hello():
        head, hello = read_record(c)
        while head[0] == 20: head, hello = read_record(c)
        sid = hello[39:39 + hello[38]]
        p = 39 + hello[38]
        n = int.from_bytes(hello[p:p + 2], "big"); p += 2 + n
        p += 1 + hello[p] + 2
        share = cookie = None
        while p < len(hello):
            kind, size = int.from_bytes(hello[p:p + 2], "big"), int.from_bytes(hello[p + 2:p + 4], "big")
            if kind == 51:
                q = p + 6
                while q < p + 4 + size:
                    g, l = int.from_bytes(hello[q:q + 2], "big"), int.from_bytes(hello[q + 2:q + 4], "big")
                    if g == 29: share = hello[q + 4:q + 4 + l]
                    q += 4 + l
            if kind == 44: cookie = hello[p + 6:p + 4 + size]
            p += 4 + size
        return hello, sid, share, cookie
    hello, sid, share, cookie = take_hello()
    before = b""
    if {"cookie", "retrytwice", "retrysame"} & set(twist):
        def retry(more):
            ex = ext(43, b"\3\4") + more
            magic = hashlib.sha256(b"HelloRetryRequest").digest()
            m = msg(2, b"\3\3" + magic + bytes([len(sid)]) + sid + b"\x13\x03\0" + two(len(ex)) + ex)
            c.sendall(b"\x16\3\3" + two(len(m)) + m)
            return m
        crumb = os.urandom(40)
        hrr = retry(ext(51, two(29)) if "retrysame" in twist else ext(44, two(len(crumb)) + crumb))
        before = msg(254, H(hello)) + hrr
        hello, sid, share, cookie = take_hello()
        if cookie != crumb: return "no cookie back"
        if "retrytwice" in twist:
            retry(ext(44, two(len(crumb)) + crumb))
            read_record(c); read_record(c)
            return "asked twice"
    aes = "aes" in twist
    suite = b"\x13\x01" if aes else b"\x13\x03"
    mine = x25519.X25519PrivateKey.generate()
    both = mine.exchange(x25519.X25519PublicKey.from_public_bytes(share))
    def damage(m, name):
        if "damage" in twist and rng.random() < 0.3:
            m = bytearray(m)
            how = rng.randrange(4)
            if how == 0:
                for _ in range(rng.randrange(1, 4)): m[rng.randrange(len(m))] ^= 1 << rng.randrange(8)
            elif how == 1: m = m[:rng.randrange(1, len(m))]
            elif how == 2: m[rng.randrange(1, min(len(m), 12))] = 255
            else: m += os.urandom(rng.randrange(1, 40))
            return bytes(m)
        return m
    ex = ext(43, b"\3\4") + ext(51, two(29) + two(32) + mine.public_key().public_bytes_raw())
    sh = msg(2, b"\3\3" + os.urandom(32) + bytes([len(sid)]) + sid + suite + b"\0" + two(len(ex)) + ex)
    sh = damage(sh, "hello")
    c.sendall(b"\x16\3\3" + two(len(sh)) + sh)
    c.sendall(b"\x14\3\3\0\1\1")
    said = before + hello + sh
    early = mac(bytes(32), bytes(32))
    hs = mac(expand(early, b"derived", H(b""), 32), both)
    cs, ss = expand(hs, b"c hs traffic", H(said), 32), expand(hs, b"s hs traffic", H(said), 32)
    w, r = Keys(ss, aes), Keys(cs, aes)
    out = []
    def say(m):
        nonlocal said
        said += m; out.append(m)
    say(damage(msg(8, two(0)), "ee"))
    certs = b"".join(three(len(d)) + d + two(0) for d in chain_der)
    say(damage(msg(11, b"\0" + three(len(certs)) + certs), "cert"))
    signed = b" " * 64 + b"TLS 1.3, server CertificateVerify\0" + H(said)
    if "badsig" in twist: signed += b"x"
    sig = key.sign(signed, ec.ECDSA(hashes.SHA256()))
    cv = damage(msg(15, two(0x0403) + two(len(sig)) + sig), "cv")
    if "noverify" not in twist: say(cv)
    fin = mac(expand(ss, b"finished", b"", 32), H(said))
    if "badfinished" in twist: fin = bytes([fin[0] ^ 1]) + fin[1:]
    if "shortfinished" in twist: fin = fin[:12]
    say(damage(msg(20, fin), "fin"))
    blob = b"".join(out)
    if "pieces" in twist:
        for i in range(0, len(blob), 7): c.sendall(w.seal(22, blob[i:i + 7], pad=i % 5))
    else:
        c.sendall(w.seal(22, blob))
    master = mac(expand(hs, b"derived", H(b""), 32), bytes(32))
    ca, sa = expand(master, b"c ap traffic", H(said), 32), expand(master, b"s ap traffic", H(said), 32)
    app = Keys(sa, aes)
    # the client's change-cipher-spec, then its Finished
    while True:
        head, data = read_record(c)
        if head[0] != 20: break
    kind, fin = r.open(head, data)
    if kind != 22 or fin[4:] != mac(expand(cs, b"finished", b"", 32), H(said)): return "client refused"
    capp = Keys(ca, aes)
    kind, ask = capp.open(*read_record(c))
    if "plain" in twist:
        c.sendall(b"\x16\3\3\0\x05hello"); return "sent"
    if "plainbye" in twist:
        c.sendall(b"\x15\3\3\0\2\1\0"); return "sent"
    if "ccslate" in twist:
        c.sendall(b"\x14\3\3\0\1\1")
    if "certlate" in twist:
        c.sendall(app.seal(22, msg(13, b"\0" + two(0))))
    if "zeros" in twist:
        c.sendall(app.seal(0, b""))
    if "huge" in twist:
        c.sendall(app.seal(23, bytes(16600)))
    if "forever" in twist:
        for i in range(3000): c.sendall(app.seal(23, b""))
    if "quietupdate" in twist:
        c.sendall(app.seal(23, body[:2]))
        c.sendall(app.seal(22, msg(24, b"\0")))
        app = Keys(expand(app.secret, b"traffic upd", b"", 32), aes)
        c.sendall(app.seal(23, body[2:]))
        c.sendall(app.seal(21, b"\1\0"))
        kind, got = capp.open(*read_record(c))
        return "old keys kept" if (kind, got) == (21, b"\1\0") else "bad goodbye"
    if "update" in twist:
        c.sendall(app.seal(23, body[:2]))
        c.sendall(app.seal(22, msg(24, b"\1")))
        app = Keys(expand(app.secret, b"traffic upd", b"", 32), aes)
        c.sendall(app.seal(23, body[2:]))
        # the client must answer with an update of its own and then use the new key
        kind, got = capp.open(*read_record(c))
        if kind != 22 or got != msg(24, b"\0"): return "no update back"
        capp = Keys(expand(capp.secret, b"traffic upd", b"", 32), aes)
        c.sendall(app.seal(21, b"\1\0"))
        kind, got = capp.open(*read_record(c))
        return "update done" if (kind, got) == (21, b"\1\0") else "bad goodbye"
    if "tickets" in twist:
        for i in range(8):
            t = (3600).to_bytes(4, "big") + os.urandom(4) + b"\1x" + two(16) + os.urandom(16) + two(0)
            c.sendall(app.seal(22, damage(msg(4, t), "ticket")))
    for i in range(0, len(body), 16000): c.sendall(app.seal(23, body[i:i + 16000]))
    c.sendall(app.seal(21, b"\1\0"))
    return "sent"
