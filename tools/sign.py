"""Signs the note that tells the browser of a new version (spec/1.1.md, "Automatic updates"). Python's own library only.

  sign.py key FILE                      makes a new secret key in FILE (keep it off this computer's backups and out of
                                        the repository) and prints the public key that goes into src/hupdate.kry
  sign.py public FILE                   prints the public key of the secret key in FILE again
  sign.py note FILE VERSION EXE URL [WORDS]
                                        prints the signed note for program file EXE, to be put where the browser looks

ECDSA over P-256 with SHA-256, as src/hupd.kry checks it. The number used once comes from the key and the note
(as RFC 6979 means it), so no random numbers are needed when signing."""
import hashlib, hmac, pathlib, secrets, sys
P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296, 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)
def add(a, b):
    if a is None: return b
    if b is None: return a
    if a[0] == b[0] and (a[1] + b[1]) % P == 0: return None
    l = (3 * a[0] * a[0] - 3) * pow(2 * a[1], -1, P) % P if a == b else (b[1] - a[1]) * pow(b[0] - a[0], -1, P) % P
    x = (l * l - a[0] - b[0]) % P
    return x, (l * (a[0] - x) - a[1]) % P
def mul(k, p):
    r = None
    while k:
        if k & 1: r = add(r, p)
        p = add(p, p); k >>= 1
    return r
def public(d): x, y = mul(d, G); return b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
def once(d, h):
    """The number used once, from the key and the sum (RFC 6979, SHA-256)."""
    x = d.to_bytes(32, "big"); v = b"\x01" * 32; k = b"\x00" * 32
    k = hmac.new(k, v + b"\x00" + x + h, hashlib.sha256).digest(); v = hmac.new(k, v, hashlib.sha256).digest()
    k = hmac.new(k, v + b"\x01" + x + h, hashlib.sha256).digest(); v = hmac.new(k, v, hashlib.sha256).digest()
    while True:
        v = hmac.new(k, v, hashlib.sha256).digest(); c = int.from_bytes(v, "big")
        if 0 < c < N: return c
        k = hmac.new(k, v + b"\x00", hashlib.sha256).digest(); v = hmac.new(k, v, hashlib.sha256).digest()
def sign(d, body):
    h = hashlib.sha256(body).digest(); z = int.from_bytes(h, "big")
    while True:
        k = once(d, h); r = mul(k, G)[0] % N; s = pow(k, -1, N) * (z + r * d) % N
        if r and s: return r.to_bytes(32, "big") + s.to_bytes(32, "big")
        h = hashlib.sha256(h).digest()
def verify(pub, body, sig):
    q = (int.from_bytes(pub[1:33], "big"), int.from_bytes(pub[33:], "big")); r = int.from_bytes(sig[:32], "big"); s = int.from_bytes(sig[32:], "big")
    if not (0 < r < N and 0 < s < N): return False
    z = int.from_bytes(hashlib.sha256(body).digest(), "big"); w = pow(s, -1, N)
    p = add(mul(z * w % N, G), mul(r * w % N, q))
    return p is not None and p[0] % N == r
def secret(path): return int(pathlib.Path(path).read_text().split()[-1], 16)
def note(d, version, size, sha, url, words=""):
    body = f"kryos browser update 1\nversion {version}\nsize {size}\nsha256 {sha}\nurl {url}\n" + (f"notes {words}\n" if words else "")
    return (body + "sig " + sign(d, body.encode()).hex() + "\n").encode()
if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "key":
        f = pathlib.Path(a[1])
        if f.exists(): sys.exit("there is a file of that name already: a key is never written over")
        d = secrets.randbelow(N - 1) + 1; f.write_text("kryos browser signing key, secret\n%064x\n" % d); print(public(d).hex())
    elif len(a) == 2 and a[0] == "public": print(public(secret(a[1])).hex())
    elif len(a) in (5, 6) and a[0] == "note":
        exe = pathlib.Path(a[3]).read_bytes(); d = secret(a[1])
        out = note(d, a[2], len(exe), hashlib.sha256(exe).hexdigest(), a[4], a[5] if len(a) == 6 else "")
        assert verify(public(d), out[:out.rindex(b"sig ")], bytes.fromhex(out[out.rindex(b"sig ") + 4:].decode().strip()))
        sys.stdout.buffer.write(out)
    else: print(__doc__)
