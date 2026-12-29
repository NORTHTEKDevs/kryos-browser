# Local servers that are wrong in one way each. Every one of them must be refused.
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); import kb
import datetime as D, ipaddress, os, pathlib, shutil, socket, ssl, subprocess, sys, tempfile, threading
from concurrent.futures import ThreadPoolExecutor
from cryptography import x509
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID as EK
from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.asymmetric import ec, rsa
root = pathlib.Path(__file__).resolve().parents[2]; here = pathlib.Path(__file__).resolve().parent
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-tls-"))
shutil.copytree(root/"src", tmp/"src"); shutil.copy(here/"tls_main.kry", tmp/"src/main.kry"); shutil.copy(root/"kryos.toml", tmp)
b = kb.build(tmp)
if not (tmp/"t.exe").exists(): print(b.stdout[-3000:], b.stderr[-3000:]); sys.exit(1)
now = D.datetime.now(D.timezone.utc); day = D.timedelta(days=1)
nm = lambda s: x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, s)])
P = lambda: ec.generate_private_key(ec.SECP256R1())
def make(cn, key, by=None, bykey=None, ca=False, names=("localhost",), a=-day, z=30*day, eku=None, path=None, h=hashes.SHA256(), usage=None, extra=None):
    b = x509.CertificateBuilder().subject_name(nm(cn)).issuer_name(by.subject if by else nm(cn)).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now+a).not_valid_after(now+z)
    if ca is not None: b = b.add_extension(x509.BasicConstraints(ca, path if ca else None), True)
    if names and not ca: b = b.add_extension(x509.SubjectAlternativeName([x509.DNSName(n) for n in names]), False)
    if eku: b = b.add_extension(x509.ExtendedKeyUsage(eku), False)
    if usage is not None: b = b.add_extension(x509.KeyUsage(True, False, False, False, False, usage, False, False, False), True)
    if extra: b = b.add_extension(extra, True)
    return b.sign(bykey or key, h)
rk = P(); R = make("Root", rk, ca=True); ik = P(); I = make("Middle", ik, R, rk, ca=True); fk = P(); FAKE = make("Root", fk, ca=True)
C = {}  # name: (expected word, key, chain, twist)
def case(n, want, k, chain, twist=None): C[n] = (want, k, chain, twist)
k = P(); good = make("s", k, I, ik); case("good, through a middle one", "YES", k, [good, I])
case("good, straight from the root", "YES", k, [make("s", k, R, rk)])
r2 = rsa.generate_private_key(65537, 2048); case("good, RSA key", "YES", r2, [make("s", r2, I, ik), I])
k3 = ec.generate_private_key(ec.SECP384R1()); i3 = ec.generate_private_key(ec.SECP384R1()); I3 = make("M3", i3, R, rk, ca=True); case("good, P-384", "YES", k3, [make("s", k3, I3, i3, h=hashes.SHA384()), I3])
ir = rsa.generate_private_key(65537, 3072); IR = make("MR", ir, R, rk, ca=True); case("good, RSA signer", "YES", k, [make("s", k, IR, ir, h=hashes.SHA384()), IR])
case("expired", "NO The certificate has run out", k, [make("s", k, I, ik, a=-9*day, z=-day), I])
case("not yet valid", "NO The certificate is not valid yet", k, [make("s", k, I, ik, a=day), I])
case("other name", "NO The certificate belongs", k, [make("s", k, I, ik, names=("example.com", "*.localhost", "localhost.evil.com", "xlocalhost")), I])
case("name only in the old field", "NO The certificate belongs", k, [make("localhost", k, I, ik, names=()), I])
case("signed by itself", "NO Nobody", k, [make("s", k)])
case("fake root with the right name", "NO Nobody", k, [make("s", k, FAKE, fk), FAKE])
case("middle one missing", "NO Nobody", k, [good])
lk = P(); L = make("Leaf", lk, R, rk, ca=False); case("ordinary certificate used as signer", "NO Nobody", k, [make("s", k, L, lk), L])
N = make("NoCA", lk, R, rk, ca=None, names=()); case("signer that does not say it is one", "NO Nobody", k, [make("s", k, N, lk), N])
U = make("NoSign", lk, R, rk, ca=True, usage=False); case("signer not allowed to sign", "NO Nobody", k, [make("s", k, U, lk), U])
O = make("Old", lk, R, rk, ca=True, a=-9*day, z=-day); case("signer expired", "NO Nobody", k, [make("s", k, O, lk), O])
S = make("Short", lk, R, rk, ca=True, path=0); S2 = make("Below", ik, S, lk, ca=True); case("chain longer than allowed", "NO Nobody", k, [make("s", k, S2, ik), S2, S])
case("for e-mail only", "NO The certificate is not meant", k, [make("s", k, I, ik, eku=[EK.EMAIL_PROTECTION]), I])
case("for websites", "YES", k, [make("s", k, I, ik, eku=[EK.SERVER_AUTH]), I])
X = make("Lim", lk, R, rk, ca=True, extra=x509.NameConstraints([x509.DNSName("example.com")], None)); case("signer limited to other names", "NO Nobody", k, [make("s", k, X, lk), X])
case("SHA-1 is gone (skipped by OpenSSL)", None, k, [good, I])
for n in range(6): case(f"byte changed in record {n+1}", "NO" if n < 5 else "ANY", k, [good, I], ("flip", n))
case("page data changed", "CUT", k, [good, I], ("flipdata", 0)); case("line cut without goodbye", "CUT", k, [good, I], ("cut", 0)); case("old TLS 1.2 only", "NO The site does not offer", k, [good, I], ("old", 0))
BODY = os.urandom(70000); SUM = 0
for c in BODY: SUM = (SUM*31 + c) % 1000003
(tmp/"root.der").write_bytes(R.public_bytes(ser.Encoding.DER))
def serve(name, key, chain, twist):
    d = tmp/("c%d" % abs(hash(name))); d.mkdir()
    (d/"k").write_bytes(key.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption())); (d/"c").write_bytes(b"".join(c.public_bytes(ser.Encoding.PEM) for c in chain))
    x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); x.load_cert_chain(d/"c", d/"k"); x.minimum_version = ssl.TLSVersion.TLSv1_2
    if twist and twist[0] == "old": x.maximum_version = ssl.TLSVersion.TLSv1_2
    s = socket.create_server(("127.0.0.1", 0)); s.settimeout(20)
    def run():
        try:
            c, _ = s.accept(); c.settimeout(10)
            i, o = ssl.MemoryBIO(), ssl.MemoryBIO(); t = x.wrap_bio(i, o, server_side=True); st = {"n": 0}
            def out(data_phase=False):
                q = o.read()
                while len(q) >= 5:
                    n = 5 + int.from_bytes(q[3:5], "big"); r = bytearray(q[:n]); q = q[n:]
                    if twist and twist[0] == "flip" and not data_phase and r[0] != 20:
                        if st["n"] == twist[1]: r[-1 if r[0] == 23 else 45] ^= 1
                        st["n"] += 1
                    if twist and twist[0] == "flipdata" and data_phase: r[len(r)//2] ^= 1
                    c.sendall(r)
            while True:
                try: t.do_handshake(); out(); break
                except ssl.SSLWantReadError:
                    out(); g = c.recv(65536)
                    if not g: return
                    i.write(g)
                except ssl.SSLError: out(); c.close(); return   # say why before hanging up
            while True:
                try: t.read(1000); break
                except ssl.SSLWantReadError:
                    g = c.recv(65536)
                    if not g: return
                    i.write(g)
            t.write(BODY); out(True)
            if not (twist and twist[0] == "cut"):
                try: t.unwrap()
                except ssl.SSLWantReadError: pass
                out(True)
            c.close()
        except (OSError, ssl.SSLError): 
            try: c.close()
            except Exception: pass
    threading.Thread(target=run, daemon=True).start(); return s.getsockname()[1]
def go(item):
    name, (want, key, chain, twist) = item
    r = subprocess.run([str(tmp/"t.exe"), str(serve(name, key, chain, twist)), str(tmp/"root.der")], capture_output=True, text=True, timeout=60)
    g = r.stdout.strip() or f"crashed: {r.stderr[:200]}"
    full = g == f"YES {len(BODY)} {SUM} end"
    ok = full if want == "YES" else (g.startswith("YES") and " cut" in g) if want == "CUT" else (g.startswith("NO") or full or " cut" in g) if want == "ANY" else g.startswith(want)
    return name, ok, g
bad = 0
with ThreadPoolExecutor(6) as ex:
    for n, ok, g in ex.map(go, [c for c in C.items() if c[1][0]]):
        bad += not ok; print("ok  " if ok else "FAIL", n, "->", g[:110])
shutil.rmtree(tmp, ignore_errors=True); print("ALL GOOD" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
