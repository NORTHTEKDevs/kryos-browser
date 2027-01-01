# Real handshakes against local servers: OpenSSL (through Python's ssl and
# through `openssl s_server`) for every version, suite and group, and servers
# that are wrong in one way each, which must all be refused.
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); import kb
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import mini
import datetime as D, ipaddress, os, pathlib, random, shutil, socket, ssl, subprocess, sys, tempfile, threading, time, warnings
from concurrent.futures import ThreadPoolExecutor
from cryptography import x509
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID as EK
from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.asymmetric import ec, rsa
warnings.filterwarnings("ignore")
root = pathlib.Path(__file__).resolve().parents[2]; here = pathlib.Path(__file__).resolve().parent
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-tls-"))
shutil.copytree(root/"src", tmp/"src"); shutil.copy(here/"tls_main.kry", tmp/"src/main.kry"); shutil.copy(root/"kryos.toml", tmp)
api = pathlib.Path(tempfile.mkdtemp(prefix="kryos-tlsapi-"))
shutil.copytree(root/"src", api/"src"); shutil.copy(here/"api_main.kry", api/"src/main.kry"); shutil.copy(root/"kryos.toml", api)
with ThreadPoolExecutor(2) as ex: built = list(ex.map(kb.build, (tmp, api)))
for d, b in zip((tmp, api), built):
    if not (d/"t.exe").exists(): print(b.stdout[-3000:], b.stderr[-3000:]); print("1 FAILED"); sys.exit(1)
OPENSSL = shutil.which("openssl") or r"C:\Program Files\Git\mingw64\bin\openssl.exe"

now = D.datetime.now(D.timezone.utc); day = D.timedelta(days=1)
nm = lambda s: x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, s)])
P = lambda: ec.generate_private_key(ec.SECP256R1())
LOCAL = [x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]
def make(cn, key, by=None, bykey=None, ca=False, names=LOCAL, a=-day, z=30*day, eku=None, up=None):
    b = x509.CertificateBuilder().subject_name(nm(cn)).issuer_name(by.subject if by else nm(cn)).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now+a).not_valid_after(now+z)
    b = b.add_extension(x509.BasicConstraints(ca, None), True)
    if names and not ca: b = b.add_extension(x509.SubjectAlternativeName(names), False)
    if eku: b = b.add_extension(x509.ExtendedKeyUsage(eku), False)
    if up: b = b.add_extension(x509.AuthorityInformationAccess([x509.AccessDescription(x509.oid.AuthorityInformationAccessOID.CA_ISSUERS, x509.UniformResourceIdentifier(up))]), False)
    return b.sign(bykey or key, hashes.SHA256())
rk = P(); R = make("Root", rk, ca=True); ik = P(); I = make("Middle", ik, R, rk, ca=True)
ek = P(); E = make("s", ek, I, ik)
r2 = rsa.generate_private_key(65537, 2048); RS = make("s", r2, I, ik)
k3 = ec.generate_private_key(ec.SECP384R1()); E3 = make("s", k3, I, ik)
(tmp/"root.der").write_bytes(R.public_bytes(ser.Encoding.DER))
pem = lambda c: c.public_bytes(ser.Encoding.PEM)
def files(name, key, chain):
    (tmp/f"{name}.key").write_bytes(key.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption()))
    (tmp/f"{name}.crt").write_bytes(pem(chain[0])); (tmp/f"{name}.ca").write_bytes(b"".join(map(pem, chain[1:])) or pem(chain[0]))
    (tmp/f"{name}.full").write_bytes(b"".join(map(pem, chain)))
files("ec", ek, [E, I]); files("rsa", r2, [RS, I]); files("p384", k3, [E3, I])

BODY = os.urandom(70000)
def total(b):
    s = 0
    for c in b: s = (s*31 + c) % 1000003
    return s
SUM = total(BODY)

def client(port, times=1, host="127.0.0.1", near=False, roots="root.der"):
    r = subprocess.run([str(tmp/"t.exe"), str(port), str(tmp/roots), str(times), host] + (["near"] if near else []), capture_output=True, text=True, timeout=60)
    out = r.stdout.strip().splitlines()
    if r.returncode or len(out) != times: out.append(f"crashed {r.returncode}: {r.stderr[:300]}")
    return out
def field(line, k):
    return next((w[len(k)+1:] for w in line.split() if w.startswith(k+"=")), None)

# --- a Python server, one connection per wanted answer -------------------------
def context(key="ec", low=ssl.TLSVersion.TLSv1_2, high=None, ciphers=None, curve=None):
    x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); x.load_cert_chain(tmp/f"{key}.full", tmp/f"{key}.key"); x.minimum_version = low
    if high: x.maximum_version = high
    if ciphers: x.set_ciphers(ciphers)
    if curve: x.set_ecdh_curve(curve)
    return x
def serve(x, twist=None, times=1, seen=None):
    s = socket.create_server(("127.0.0.1", 0)); s.settimeout(20)
    def one(c):
        try:
            c.settimeout(10)
            i, o = ssl.MemoryBIO(), ssl.MemoryBIO(); t = x.wrap_bio(i, o, server_side=True); st = {"n": 0}
            def out(data_phase=False):
                q = o.read()
                while len(q) >= 5:
                    n = 5 + int.from_bytes(q[3:5], "big"); r = bytearray(q[:n]); q = q[n:]
                    if twist and twist[0] == "flip" and not data_phase and r[0] != 20:
                        if st["n"] == twist[1]: r[-1 if r[0] == 23 else min(45, len(r) - 1)] ^= 1
                        st["n"] += 1
                    if twist and twist[0] == "flipdata" and data_phase: r[len(r)//2] ^= 1
                    c.sendall(r)
            def feed():
                g = c.recv(65536)
                if not g: raise EOFError
                i.write(g)
            while True:
                try: t.do_handshake(); out(); break
                except ssl.SSLWantReadError: out(); feed()
                except ssl.SSLError: out(); raise   # say why before hanging up
            while True:
                try: t.read(1000); break
                except ssl.SSLWantReadError: feed()
            if seen is not None: seen.append(t.session_reused)
            t.write(BODY); out(True)
            if not (twist and twist[0] == "cut"):
                try: t.unwrap()
                except ssl.SSLWantReadError: pass
                out(True)
                # wait for the other side to close, so nothing is lost
                c.settimeout(3)
                while c.recv(65536): pass
        except (OSError, ssl.SSLError, EOFError): pass
        try: c.close()
        except Exception: pass
    def run():
        for _ in range(times):
            try: c, _a = s.accept()
            except OSError: break
            one(c)
        s.close()
    threading.Thread(target=run, daemon=True).start(); return s.getsockname()[1]

full = f"YES {len(BODY)} {SUM} "
def good(line, **want):
    return line.startswith(full) and line.endswith(" end") and all(field(line, k) == str(v) for k, v in want.items())

tests = []   # (name, function returning (ok, what was seen))
def test(name):
    def add(f): tests.append((name, f)); return f
    return add
def simple(name, check, x, **kw):
    def f():
        g = client(serve(x(), kw.get("twist")), host=kw.get("host", "127.0.0.1"), near=kw.get("near", False), roots=kw.get("roots", "root.der"))[0]
        return check(g), g
    tests.append((name, f))

V12, V13 = ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3
refused = lambda words: (lambda g: g.startswith("NO " + words))
for key in ("ec", "rsa", "p384"):
    simple(f"1.3, {key} key", lambda g: good(g, v=772, g=29), lambda key=key: context(key, V13))
simple("1.3 asked by name", lambda g: good(g, v=772), lambda: context("ec", V13), host="localhost")
suites12 = {"ECDHE-ECDSA-AES128-GCM-SHA256": ("ec", 0xc02b), "ECDHE-ECDSA-AES256-GCM-SHA384": ("ec", 0xc02c), "ECDHE-ECDSA-CHACHA20-POLY1305": ("ec", 0xcca9),
            "ECDHE-RSA-AES128-GCM-SHA256": ("rsa", 0xc02f), "ECDHE-RSA-AES256-GCM-SHA384": ("rsa", 0xc030), "ECDHE-RSA-CHACHA20-POLY1305": ("rsa", 0xcca8)}
for c, (key, num) in suites12.items():
    for curve, g in (("prime256v1", 23), ("secp384r1", 24)):
        simple(f"1.2 {c} {curve}", lambda l, num=num, g=g: good(l, v=771, s=num, g=g), lambda key=key, c=c, curve=curve: context(key, V12, V12, c, curve))
simple("1.2 with x25519", lambda l: good(l, v=771, g=29), lambda: context("rsa", V12, V12, "ECDHE-RSA-AES128-GCM-SHA256", "X25519"))
simple("1.2, P-384 key and SHA-384 signature", lambda l: good(l, v=771), lambda: context("p384", V12, V12))
for c in ("ECDHE-ECDSA-AES128-SHA256", "ECDHE-ECDSA-AES128-SHA"):
    simple(f"CBC only ({c}) is refused", refused("The site does not offer"), lambda c=c: context("ec", V12, V12, c + ":@SECLEVEL=0"))
simple("RSA key transport only is refused", refused("The site does not offer"), lambda: context("rsa", V12, V12, "AES128-GCM-SHA256"))
simple("TLS 1.1 only is refused", lambda g: g.startswith("NO The site"), lambda: context("ec", ssl.TLSVersion.TLSv1_1, ssl.TLSVersion.TLSv1_1, "DEFAULT:@SECLEVEL=0"))
for n in range(6):
    simple(f"byte changed in record {n+1}", (lambda g: g.startswith("NO ")) if n < 5 else (lambda g: g.startswith("NO ") or " cut " in g), lambda: context("ec", V13), twist=("flip", n))
for n in range(5):
    simple(f"1.2, byte changed in record {n+1}", lambda g: g.startswith("NO "), lambda: context("ec", V12, V12), twist=("flip", n))
for v, nmv in ((V12, "1.2"), (V13, "1.3")):
    simple(f"{nmv} page data changed", lambda g: g.startswith("YES 0 0 ") and "cut The data was changed" in g, lambda v=v: context("ec", v, v), twist=("flipdata", 0))
    simple(f"{nmv} line cut without goodbye", lambda g: g.startswith(full) and "cut The connection was cut" in g, lambda v=v: context("ec", v, v), twist=("cut", 0))

# a server that leaves out the certificate between its own and the authority's: the certificate says where the
# one above it can be fetched, and the browser fetches it itself (from this computer only in a test: "near")
import http.server
from cryptography.hazmat.primitives.serialization import pkcs7
UP = {}   # path -> (status, bytes, in pieces?)
ASKED = []   # every path the browser asked this server for
class Up(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def do_GET(self):
        ASKED.append(self.path)
        status, body, pieces = UP.get(self.path, (404, b"no", False)); self.send_response(status)
        if pieces:
            self.send_header("Transfer-Encoding", "chunked"); self.end_headers()
            for i in range(0, len(body), 97): c = body[i:i + 97]; self.wfile.write(b"%x\r\n" % len(c) + c + b"\r\n")
            self.wfile.write(b"0\r\n\r\n")
        else: self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        self.close_connection = True
ups = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Up); threading.Thread(target=ups.serve_forever, daemon=True).start()
there = f"http://127.0.0.1:{ups.server_address[1]}"
der = lambda c: c.public_bytes(ser.Encoding.DER)
i2k = P(); I2 = make("Lower", i2k, I, ik, ca=True, up=there + "/middle.der"); other = make("Other", P(), ca=True)
UP.update({"/middle.der": (200, der(I), False), "/middle.p7c": (200, pkcs7.serialize_certificates([I], ser.Encoding.DER), False), "/pieces.der": (200, der(I), True),
           "/lower.der": (200, der(I2), False), "/other.der": (200, der(other), False), "/garbage.der": (200, os.urandom(900), False), "/empty.der": (200, b"", False),
           "/gone.der": (404, der(I), False), "/quiet.der": (200, der(I), False), "/big.der": (200, der(I) + bytes(80000), False)})
lk = P()
for name, by, bykey, up in (("lone", I, ik, there + "/middle.der"), ("lonep7", I, ik, there + "/middle.p7c"), ("lonepieces", I, ik, there + "/pieces.der"), ("lonetwo", I2, i2k, there + "/lower.der"),
                            ("loneother", I, ik, there + "/other.der"), ("lonegarbage", I, ik, there + "/garbage.der"), ("loneempty", I, ik, there + "/empty.der"), ("lonegone", I, ik, there + "/gone.der"),
                            ("lonebig", I, ik, there + "/big.der"), ("lonenobody", I, ik, "http://127.0.0.1:9/middle.der"), ("lonequiet", I, ik, there + "/quiet.der"), ("lonehttps", I, ik, "https://127.0.0.1/middle.der"), ("lonesilent", I, ik, None)):
    files(name, lk, [make("s", lk, by, bykey, up=up)])
for v, nmv in ((V12, "1.2"), (V13, "1.3")):
    simple(f"{nmv} a left-out certificate is fetched", lambda g: good(g), lambda v=v: context("lone", v, v), near=True)
simple("a left-out certificate comes as a package", lambda g: good(g), lambda: context("lonep7", V13), near=True)
simple("a left-out certificate comes in pieces", lambda g: good(g), lambda: context("lonepieces", V13), near=True)
simple("two left-out certificates are fetched one after the other", lambda g: good(g), lambda: context("lonetwo", V13), near=True)
@test("a left-out certificate is not fetched from this computer outside a test")
def _():
    g = client(serve(context("lonequiet", V13)))[0]; asked = ASKED.count("/quiet.der")
    return g.startswith("NO Nobody we trust") and asked == 0, g + f" (asked {asked} times)"
# which addresses count as this computer or the network around it: those are never asked outside a test
NEAR = {"near": ["127.0.0.1", "10.1.2.3", "172.16.0.1", "172.31.255.255", "192.168.1.1", "169.254.1.1", "100.64.0.1", "0.0.0.0", "192.0.0.8", "198.18.0.1", "198.19.255.255", "224.0.0.1", "255.255.255.255",
                 "::", "::1", "::7f00:1", "::ffff:0:7f00:1", "fe80::1", "febf::1", "fec0::1", "fc00::1", "fdff::1", "ff02::1", "64:ff9b::7f00:1", "64:ff9b::a00:1", "64:ff9b:1::1", "2002:7f00:1::1", "2002:c0a8:101::1", "2001::1", "2001:0:1234::1"],
        "far": ["1.1.1.1", "8.8.8.8", "172.15.255.255", "172.32.0.1", "192.167.1.1", "192.169.1.1", "100.63.255.255", "100.128.0.1", "198.17.255.255", "198.20.0.1", "192.0.1.1", "223.255.255.255", "169.253.1.1",
                "2606:4700:4700::1111", "2a00:1450:4001::1", "64:ff9b::808:808", "2002:808:808::1", "2001:db9::1", "2001:4860:4860::8888", "fbff::1", "2400::1"]}
@test("addresses of this computer and the network around it are told from the others")
def _():
    def hex16(ip): return (socket.inet_pton(socket.AF_INET6, ip) if ":" in ip else bytes(10) + b"\xff\xff" + socket.inet_aton(ip)).hex()
    ips = [(ip, want) for want, l in NEAR.items() for ip in l]
    got = subprocess.run([str(tmp/"t.exe"), "near"] + [hex16(ip) for ip, _ in ips], capture_output=True, text=True, timeout=60).stdout.split()
    wrong = [f"{ip}: {g}" for (ip, want), g in zip(ips, got) if g != want]
    return len(got) == len(ips) and not wrong, f"{len(ips)} addresses" + (", wrong: " + ", ".join(wrong) if wrong or len(got) != len(ips) else "")
# an authority of our list may be trusted only for what it issued up to a day, or only for names with an ending
def krt(name, last=0, endings=()):
    (tmp/name).write_bytes(b"KRT2" + (1).to_bytes(4, "big") + int(last).to_bytes(8, "big") + bytes([len(endings)]) + b"".join(bytes([len(e)]) + e.encode() for e in endings) + len(der(R)).to_bytes(4, "big") + der(R))
stamp = lambda d: int((now + d).timestamp())
krt("plain.krt"); krt("later.krt", last=stamp(day)); krt("earlier.krt", last=stamp(-3 * day)); krt("local.krt", endings=["localhost"]); krt("tr.krt", endings=[".tr"]); (tmp/"cut.krt").write_bytes((tmp/"plain.krt").read_bytes()[:-9])
simple("a list with the authority in it", lambda g: good(g), lambda: context("ec", V13), roots="plain.krt", host="localhost")
simple("an authority trusted for what it issued up to tomorrow", lambda g: good(g), lambda: context("ec", V13), roots="later.krt", host="localhost")
simple("an authority trusted only for what it issued up to three days ago: refused", refused("Nobody we trust"), lambda: context("ec", V13), roots="earlier.krt", host="localhost")
simple("an authority that may vouch for this name", lambda g: good(g), lambda: context("ec", V13), roots="local.krt", host="localhost")
simple("an authority that may only vouch for names ending in .tr: refused", refused("Nobody we trust"), lambda: context("ec", V13), roots="tr.krt", host="localhost")
simple("a list that is cut short holds nobody: refused", refused("Nobody we trust"), lambda: context("ec", V13), roots="cut.krt", host="localhost")
for key, what in (("loneother", "another authority's certificate"), ("lonegarbage", "bytes that are no certificate"), ("loneempty", "nothing"), ("lonegone", "a certificate under 'not found'"),
                  ("lonebig", "more than a certificate can be"), ("lonenobody", "no answer at all"), ("lonehttps", "an address that is not plain http"), ("lonesilent", "no address")):
    simple(f"left out, and the fetch brings {what}: refused", refused("Nobody we trust"), lambda key=key: context(key, V13), near=True)

# the certificate has to be checked in 1.2 as well
ek2 = P(); files("old", ek2, [make("s", ek2, I, ik, a=-9*day, z=-day), I]); files("who", ek2, [make("s", ek2, I, ik, names=[x509.DNSName("example.com")]), I]); files("self", ek2, [make("s", ek2)])
for v, nmv in ((V12, "1.2"), (V13, "1.3")):
    for key, words in (("old", "The certificate has run out"), ("who", "The certificate belongs"), ("self", "Nobody we trust")):
        simple(f"{nmv} {words}", refused(words), lambda key=key, v=v: context(key, v, v))

def resume(x, n=3, want=None):
    def f():
        seen = []
        out = client(serve(x(), times=n, seen=seen), n)
        ok = len(out) == n and all(good(l, **(want or {})) for l in out) and [field(l, "r") for l in out] == ["false"] + ["true"]*(n-1) and seen == [False] + [True]*(n-1)
        return ok, " / ".join(out)
    return f
tests.append(("1.3 resumption", resume(lambda: context("ec", V13), want={"v": 772})))
tests.append(("1.3 resumption with an RSA key", resume(lambda: context("rsa", V13))))

# --- openssl s_server ---------------------------------------------------------
def s_server(args, key="ec", naccept=1, www=True):
    cmd = [OPENSSL, "s_server", "-accept", "127.0.0.1:0", "-cert", str(tmp/f"{key}.crt"), "-key", str(tmp/f"{key}.key"), "-cert_chain", str(tmp/f"{key}.ca"), "-naccept", str(naccept)] + (["-www"] if www else []) + args
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    said = []
    while True:
        line = p.stdout.readline()
        if not line: raise RuntimeError("s_server: " + b"".join(said).decode(errors="replace")[-300:])
        said.append(line)
        if line.startswith(b"ACCEPT"): break
    port = int(line.split(b":")[-1])
    threading.Thread(target=lambda: said.extend(p.stdout), daemon=True).start()
    return p, port, said
def with_s_server(name, args, key="ec", times=1, check=None, **want):
    def f():
        p, port, said = s_server(args, key, times)
        try: out = client(port, times)
        finally: p.kill()
        ok = len(out) == times and all(l.startswith("YES ") and l.endswith(" end") and all(field(l, k) == str(v) for k, v in want.items()) for l in out)
        if check: ok = check(out)
        return ok, " / ".join(out)
    tests.append((name, f))
for suite, num in (("TLS_CHACHA20_POLY1305_SHA256", 0x1303), ("TLS_AES_128_GCM_SHA256", 0x1301), ("TLS_AES_256_GCM_SHA384", 0x1302)):
    for group, g, hrr in (("X25519MLKEM768", 0x11ec, "false"), ("x25519", 29, "false"), ("P-256", 23, "true"), ("P-384", 24, "true")):
        with_s_server(f"1.3 {suite[4:]} {group}", ["-tls1_3", "-ciphersuites", suite, "-groups", group], v=772, s=num, g=g, h=hrr)
for group, g, hrr in (("x25519", 29, "false"), ("P-256", 23, "true"), ("X25519MLKEM768", 0x11ec, "false")):
    for suite, num in (("TLS_AES_128_GCM_SHA256", 0x1301), ("TLS_AES_256_GCM_SHA384", 0x1302)):
        with_s_server(f"1.3 resumption {suite[4:]} {group}", ["-tls1_3", "-ciphersuites", suite, "-groups", group], times=3, s=num, g=g, h=hrr,
                      check=lambda out: [field(l, "r") for l in out] == ["false", "true", "true"])
with_s_server("1.3 server asks for a certificate of ours", ["-tls1_3", "-verify", "1"], v=772)
with_s_server("1.2 server asks for a certificate of ours", ["-tls1_2", "-verify", "1"], v=771)
with_s_server("1.3 server insists on a certificate", ["-tls1_3", "-Verify", "1"], check=lambda out: "wants a personal certificate" in out[0] or "refused the connection" in out[0])
for sig in ("rsa_pss_rsae_sha384", "rsa_pss_rsae_sha512", "rsa_pkcs1_sha256", "rsa_pkcs1_sha384", "rsa_pkcs1_sha512"):
    with_s_server(f"1.2 signature {sig}", ["-tls1_2", "-sigalgs", sig], key="rsa", v=771)
with_s_server("1.2 without extended master secret", ["-tls1_2", "-no_ems"], v=771)
with_s_server("1.3 server with padded records", ["-tls1_3", "-record_padding", "512"], v=772)

# --- something in the middle --------------------------------------------------
def middle(target, change_hello=None, change_server=None):
    s = socket.create_server(("127.0.0.1", 0)); s.settimeout(20)
    def run():
        try:
            c, _ = s.accept(); d = socket.create_connection(("127.0.0.1", target))
            def pipe(a, b, change):
                first = True
                try:
                    while True:
                        head, body = mini.read_record(a)
                        if first and change: body = change(bytearray(body)); head = head[:3] + len(body).to_bytes(2, "big")
                        first = False
                        b.sendall(head + bytes(body))
                except (OSError, EOFError): pass
                try: b.shutdown(socket.SHUT_WR)
                except OSError: pass
            threading.Thread(target=pipe, args=(d, c, change_server), daemon=True).start()
            pipe(c, d, change_hello)
        except OSError: pass
    threading.Thread(target=run, daemon=True).start(); return s.getsockname()[1]
def only_12(body):   # take TLS 1.3 out of the client's list of versions
    i = bytes(body).index(b"\x00\x2b\x00\x05\x04\x03\x04\x03\x03"); body[i+5:i+7] = b"\x7f\x17"; return body
def no_renegotiation_info(body):   # hide the server's promise under an unused number
    i = bytes(body).index(b"\xff\x01\x00\x01\x00"); body[i:i+2] = b"\x00\x00"; return body
def check_middle(name, words, x, **kw):
    def f():
        g = client(middle(serve(x()), **kw))[0]
        return g.startswith("NO " + words), g
    tests.append((name, f))
check_middle("pushed down to 1.2 by someone on the way", "Someone on the way tried to weaken", lambda: context("ec"), change_hello=only_12)
check_middle("1.2 without renegotiation protection", "The site uses an old, unsafe way", lambda: context("ec", V12, V12, "ECDHE-ECDSA-AES128-GCM-SHA256"), change_server=no_renegotiation_info)

# --- our own server -----------------------------------------------------------
CHAIN = [E.public_bytes(ser.Encoding.DER), I.public_bytes(ser.Encoding.DER)]
def mine(twist, rng=None, times=1, result=None, body=b"hello, world", key=ek):
    s = socket.create_server(("127.0.0.1", 0)); s.settimeout(20)
    def run():
        for _ in range(times):
            try: c, _a = s.accept()
            except OSError: break
            c.settimeout(0.6 if "damage" in twist else 6)
            try:
                r = mini.serve(c, CHAIN, key, twist, body, rng)
                if result is not None: result.append(r)
                c.shutdown(socket.SHUT_WR)
                while c.recv(4096): pass
            except Exception as e:
                if result is not None: result.append(type(e).__name__)
            c.close()
        s.close()
    threading.Thread(target=run, daemon=True).start(); return s.getsockname()[1]
def lie(name, twist, check, key=ek, body=b"hello, world", server=None):
    def f():
        result = []
        g = client(mine(twist, result=result, key=key, body=body))[0]
        time.sleep(0.05)
        return check(g) and (server is None or result[:1] == [server]), g + " " + str(result)
    tests.append((name, f))
hello = f"YES 12 {total(b'hello, world')} "
for aes in ((), ("aes",)):
    lie("our own server, honest " + ("AES" if aes else "ChaCha"), aes, lambda g: g.startswith(hello) and g.endswith(" end"))
lie("handshake in 7-byte pieces", ("pieces",), lambda g: g.startswith(hello) and g.endswith(" end"))
lie("key update asked for and answered", ("update",), lambda g: g.startswith(hello) and g.endswith(" end"), server="update done")
lie("key update without a request", ("quietupdate",), lambda g: g.startswith(hello) and g.endswith(" end"), server="old keys kept")
lie("retry with a cookie", ("cookie",), lambda g: g.startswith(hello) and g.endswith(" end") and field(g, "h") == "true", server="sent")
lie("retry asked twice", ("retrytwice",), lambda g: g.startswith("NO The site broke"))
lie("retry for a share it already has", ("retrysame",), lambda g: g.startswith("NO The site broke"))
lie("wrong Finished", ("badfinished",), lambda g: g.startswith("NO The connection was tampered"))
lie("short Finished", ("shortfinished",), lambda g: g.startswith("NO The connection was tampered"))
lie("wrong signature over the handshake", ("badsig",), lambda g: g.startswith("NO The site did not prove"))
lie("no signature at all", ("noverify",), lambda g: g.startswith("NO The site did not prove"))
lie("key does not match certificate", (), lambda g: g.startswith("NO The site did not prove"), key=P())
lie("plain data after the handshake", ("plain",), lambda g: g.startswith("YES 0 0 ") and "cut The site sent something unencrypted" in g)
lie("plain goodbye after the handshake", ("plainbye",), lambda g: g.startswith("YES 0 0 ") and " cut " in g)
lie("change-cipher-spec after the handshake", ("ccslate",), lambda g: g.startswith("YES 0 0 ") and "cut The site broke" in g)
lie("asking for our certificate afterwards", ("certlate",), lambda g: g.startswith("YES 0 0 ") and "cut The site broke" in g)
lie("record with nothing but padding", ("zeros",), lambda g: g.startswith("YES 0 0 ") and "cut The site sent an empty" in g)
lie("record too large", ("huge",), lambda g: g.startswith("YES 0 0 ") and " cut " in g)
lie("endless empty records", ("forever",), lambda g: g.startswith("YES 0 0 ") and " cut " in g)
def damaged(seed):
    def f():
        rng = random.Random(seed); n = 60
        twist = ("damage", "tickets") + (("aes",) if seed % 2 else ())
        out = client(mine(twist, rng, n), n)
        bad = [l for l in out if not (l.startswith("NO ") or l.startswith("YES "))]
        return len(out) == n and not bad, f"{n} damaged handshakes, {sum(l.startswith('NO') for l in out)} refused {bad[:1]}"
    return f
for seed in range(6): tests.append((f"damaged handshake messages, run {seed+1}", damaged(seed)))
def garbage(seed):
    def f():
        rng = random.Random(seed); n = 40
        s = socket.create_server(("127.0.0.1", 0)); s.settimeout(20)
        def run():
            for i in range(n):
                try: c, _ = s.accept(); c.recv(4096)
                except OSError: return
                size = rng.randrange(0, 200)
                body = rng.randbytes(size)
                head = bytes([rng.choice((20, 21, 22, 22, 22, 23)), 3, 3]) + (size if rng.random() < 0.8 else rng.randrange(65536)).to_bytes(2, "big")
                if i % 3 == 0 and size > 4: body = bytes([rng.choice((2, 2, 11))]) + (size - 4).to_bytes(3, "big") + b"\3\3" + body[6:]
                try: c.sendall(head + body); c.close()
                except OSError: pass
        threading.Thread(target=run, daemon=True).start()
        out = client(s.getsockname()[1], n)
        return len(out) == n and all(l.startswith("NO ") for l in out), f"{n} garbage answers {[l for l in out if not l.startswith('NO ')][:2]}"
    return f
for seed in range(3): tests.append((f"garbage instead of a server, run {seed+1}", garbage(seed)))

# --- what the HTTP layer relies on ---------------------------------------------
def quiet_server():
    """Silent after the handshake until asked, then answers and says goodbye."""
    s = socket.create_server(("127.0.0.1", 0)); s.settimeout(20); x = context("ec")
    def one(c):
        try:
            c.settimeout(10); t = x.wrap_socket(c, server_side=True)
            got = t.recv(100)
            if got == b"now": t.sendall(b"abcdef"); t.unwrap().close()
            else: t.close()
        except (OSError, ssl.SSLError): pass
    def run():
        for _ in range(2):
            try: c, _a = s.accept()
            except OSError: return
            threading.Thread(target=one, args=(c,), daemon=True).start()
    threading.Thread(target=run, daemon=True).start(); return s.getsockname()[1]
def api_run(*a):
    r = subprocess.run([str(api/"t.exe"), *map(str, a)], capture_output=True, text=True, timeout=60)
    return r.stdout.strip().splitlines() + ([f"crashed {r.returncode}: {r.stderr[:300]}"] if r.returncode else [])
def threads():
    ports = [serve(context("ec", V13), times=3), serve(context("rsa", V12, V12), times=3)]
    out = sorted(api_run("threads", tmp/"root.der", *ports))
    ok = len(out) == 2 and out[0].count(f"[{len(BODY)} true ") == 3 and out[1].count(f"[{len(BODY)} true ") == 3 and out[0].count("true true TLS 1.3") == 2 and "TLS 1.2 TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384 X25519" in out[1]
    return ok, " / ".join(out)
tests.append(("two connections each in two spawned threads", threads))
def limits():
    silent = socket.create_server(("127.0.0.1", 0)); silent.listen(8)
    talk = serve(context("ec", V13))
    out = api_run("limits", tmp/"root.der", silent.getsockname()[1], quiet_server(), talk)
    silent.close()
    v = {l.split()[0]: l.split(" ", 1)[1] for l in out if " " in l}
    def timed(k, low, high, rest):
        ms, tail = v[k].split(" ", 1)
        return low <= int(ms) <= high and tail.strip() == rest
    wants = {
        "handshake-limit": lambda k: timed(k, 650, 1500, "false The site took too long."),
        "handshake-stop": lambda k: timed(k, 450, 900, "false Stopped."),
        "ready-empty": lambda k: timed(k, 0, 100, "true 0"),
        "read-limit": lambda k: timed(k, 550, 1200, "-2 false"),
        "after-limit": lambda k: v[k] == "3 3 0 true",
        "read-stop": lambda k: timed(k, 100, 700, "0 false Stopped."),
        "connect-limit": lambda k: timed(k, 0, 1500, "false The site cannot be reached."),
        "connect-stop": lambda k: timed(k, 0, 800, "false Stopped.") or timed(k, 0, 800, "false The site cannot be reached."),
        "ready-data": lambda k: v[k].startswith("16384 16384 then ") and not v[k].startswith("16384 16384 then 0 "),
        "info": lambda k: v[k] == "TLS 1.3|TLS_AES_256_GCM_SHA384|X25519|CN=s|CN=Middle",
        "refused": lambda k: v[k] == "false The site cannot be reached.",
    }
    wrong = [f"{k}: {v.get(k)}" for k, f in wants.items() if k not in v or not f(k)]
    return not wrong, "; ".join(wrong) or " / ".join(out)
tests.append(("limits, giving up, reading without waiting, info", limits))

bad = 0
def go(t):
    name, f = t
    t0 = time.time()
    try: ok, g = f()
    except Exception as e: ok, g = False, f"{type(e).__name__}: {e}"
    return name, ok, g, time.time() - t0
with ThreadPoolExecutor(8) as ex:
    for n, ok, g, took in ex.map(go, tests):
        bad += not ok; print("ok  " if ok else "FAIL", n, "->", g[:150] if ok else g[:600], f"[{took:.1f}s]" if took > 5 else "")
shutil.rmtree(tmp, ignore_errors=True); shutil.rmtree(api, ignore_errors=True); print(len(tests), "cases"); print("ALL GOOD" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
