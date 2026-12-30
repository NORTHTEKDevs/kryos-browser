# Certificate chains made to be right or wrong in one way each, and damaged
# ones. Used by check.py: every case becomes one line for the test program.
import datetime as D, ipaddress, random, warnings
from cryptography import x509
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID as EK
from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.asymmetric import ec, rsa, padding
warnings.filterwarnings("ignore")

now = D.datetime(2026, 6, 1, tzinfo=D.timezone.utc); day = D.timedelta(days=1)
P = lambda: ec.generate_private_key(ec.SECP256R1())
nm = lambda s, o=None: x509.Name(([x509.NameAttribute(NameOID.ORGANIZATION_NAME, o)] if o else []) + [x509.NameAttribute(NameOID.COMMON_NAME, s)])
dns = lambda *n: [x509.DNSName(x) for x in n]
ip = lambda s: x509.IPAddress(ipaddress.ip_address(s))
net = lambda s: x509.IPAddress(ipaddress.ip_network(s))
def usage(sig=False, enc=False, certs=False):
    return x509.KeyUsage(sig, False, enc, False, False, certs, False, False, False)

def make(cn, key, by=None, bykey=None, ca=False, names=None, a=-30*day, z=30*day, eku=None, path=None, h=hashes.SHA256(), ku=None, nc=None, extra=(), org=None, pss=False, issuer=None):
    b = x509.CertificateBuilder().subject_name(nm(cn, org)).issuer_name(issuer or (by.subject if by else nm(cn, org))).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now+a).not_valid_after(now+z)
    if ca is not None: b = b.add_extension(x509.BasicConstraints(ca, path if ca else None), True)
    if names: b = b.add_extension(x509.SubjectAlternativeName(names), False)
    if eku: b = b.add_extension(x509.ExtendedKeyUsage(eku), False)
    if ku is not None: b = b.add_extension(ku, True)
    if nc: b = b.add_extension(x509.NameConstraints(*nc), True)
    for e, critical in extra: b = b.add_extension(e, critical)
    if pss: return b.sign(bykey or key, h, rsa_padding=padding.PSS(padding.MGF1(h), h.digest_size))
    return b.sign(bykey or key, h)
der = lambda c: c.public_bytes(ser.Encoding.DER)

rk = P(); R = make("Root", rk, ca=True, org="Test"); ik = P(); I = make("Middle", ik, R, rk, ca=True)
k = P()
def leaf(*names, by=I, bykey=ik, **kw):
    return make("s", k, by, bykey, names=dns(*names) if names and isinstance(names[0], str) else list(names) or None, **kw)

def cases():
    """(name, host, message wanted, root, leaf, others)"""
    out = []
    def case(name, want, chain, host="a.example.com", root=R):
        out.append((name, host, want, der(root), [der(c) for c in chain]))
    DIFF, NOBODY, WEB, WEAK = "The certificate belongs to a different site.", "Nobody we trust vouches for this certificate.", "The certificate is not meant for websites.", "The certificate uses a key that is too weak."
    good = leaf("a.example.com")
    case("plain", "", [good, I])
    case("root straight", "", [leaf("a.example.com", by=R, bykey=rk)])
    for name, san, host, want in (
        ("wildcard", "*.example.com", "a.example.com", ""), ("wildcard two levels", "*.example.com", "a.b.example.com", DIFF),
        ("wildcard bare domain", "*.example.com", "example.com", DIFF), ("wildcard over a whole ending", "*.com", "example.com", DIFF),
        ("wildcard over co.uk", "*.co.uk", "example.co.uk", DIFF), ("wildcard under co.uk", "*.example.co.uk", "a.example.co.uk", ""),
        ("half a wildcard", "a*.example.com", "ab.example.com", DIFF), ("wildcard in the middle", "a.*.com", "a.example.com", DIFF),
        ("capital letters", "A.EXAMPLE.COM", "a.example.com", ""), ("a longer name", "a.example.com.evil.com", "a.example.com", DIFF),
        ("address written as a name", "10.0.0.1", "10.0.0.1", DIFF), ("star asked for", "*.example.com", "*.example.com", DIFF)):
        case(name, want, [leaf(san), I], host)
    case("IPv4 address", "", [leaf(ip("10.1.2.3")), I], "10.1.2.3")
    case("another IPv4 address", DIFF, [leaf(ip("10.1.2.3")), I], "10.1.2.4")
    case("IPv6 address", "", [leaf(ip("2001:db8::7")), I], "2001:db8::7")
    case("another IPv6 address", DIFF, [leaf(ip("2001:db8::7")), I], "2001:db8::8")
    case("no names at all", DIFF, [leaf(), I])
    case("for clients only", WEB, [leaf("a.example.com", eku=[EK.CLIENT_AUTH]), I])
    case("for any use", "", [leaf("a.example.com", eku=[x509.ObjectIdentifier("2.5.29.37.0")]), I])
    case("key only for enciphering", WEB, [leaf("a.example.com", ku=usage(enc=True)), I])
    case("key for signing", "", [leaf("a.example.com", ku=usage(sig=True)), I])
    def under(name, want, host="a.example.com", names=("a.example.com",), **kw):
        key = P(); M = make("M", key, R, rk, ca=True, **kw)
        case(name, want, [leaf(*names, by=M, bykey=key), M], host)
    under("signer for mail only", NOBODY, eku=[EK.EMAIL_PROTECTION])
    under("signer for web servers", "", eku=[EK.SERVER_AUTH, EK.CLIENT_AUTH])
    under("signer allowed to sign certificates", "", ku=usage(sig=True, certs=True))
    under("signer not allowed to sign certificates", NOBODY, ku=usage(sig=True))
    under("signer expired", NOBODY, z=-day)
    under("signer not yet valid", NOBODY, a=day)
    under("signer with an unknown critical rule", NOBODY, extra=[(x509.UnrecognizedExtension(x509.ObjectIdentifier("1.3.6.1.4.1.99999.1"), b"\5\0"), True)])
    unknown = x509.UnrecognizedExtension(x509.ObjectIdentifier("1.3.6.1.4.1.99999.1"), b"\5\0")
    case("unknown critical extension", WEB, [leaf("a.example.com", extra=[(unknown, True)]), I])
    case("unknown extension that may be ignored", "", [leaf("a.example.com", extra=[(unknown, False)]), I])
    # name constraints
    under("inside the allowed names", "", nc=(dns("example.com"), None))
    under("outside the allowed names", NOBODY, nc=(dns("example.org"), None))
    under("a second name outside", NOBODY, names=("a.example.com", "other.org"), nc=(dns("example.com"), None))
    under("allowed name is not a suffix of letters", NOBODY, names=("a.example.com", "badexample.com"), nc=(dns("example.com"), None))
    under("forbidden name", NOBODY, nc=(None, dns("a.example.com")))
    under("another name forbidden", "", nc=(None, dns("b.example.com")))
    under("wildcard reaching into forbidden names", NOBODY, host="b.example.com", names=("*.example.com",), nc=(None, dns("a.example.com")))
    key = P(); M = make("M", key, R, rk, ca=True, nc=([net("10.0.0.0/8")], None))
    case("address inside the allowed range", "", [leaf(ip("10.1.2.3"), by=M, bykey=key), M], "10.1.2.3")
    case("address outside the allowed range", NOBODY, [leaf(ip("11.1.2.3"), by=M, bykey=key), M], "11.1.2.3")
    M = make("M", key, R, rk, ca=True, nc=(None, [net("10.0.0.0/8")]))
    case("forbidden address", NOBODY, [leaf(ip("10.1.2.3"), by=M, bykey=key), M], "10.1.2.3")
    under("subject inside the allowed directory", NOBODY, nc=([x509.DirectoryName(x509.Name([x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Someone")]))], None))
    lim = make("Root", rk, ca=True, org="Test", nc=(dns("example.org"), None))
    case("root limited to other names", NOBODY, [leaf("a.example.com"), I], root=lim)
    # path length
    ak, bk = P(), P()
    A = make("A", ak, R, rk, ca=True, path=0); B = make("B", bk, A, ak, ca=True)
    case("chain longer than allowed", NOBODY, [leaf("a.example.com", by=B, bykey=bk), B, A])
    A1 = make("A", ak, R, rk, ca=True, path=1); B1 = make("B", bk, A1, ak, ca=True)
    case("chain just as long as allowed", "", [leaf("a.example.com", by=B1, bykey=bk), B1, A1])
    again = make("A", bk, A, ak, ca=True)
    case("a signer renewing itself does not count", "", [leaf("a.example.com", by=again, bykey=bk), again, A])
    # order and extras
    case("signers in the wrong order", "", [leaf("a.example.com", by=B1, bykey=bk), I, A1, R, B1])
    case("signer missing", NOBODY, [leaf("a.example.com", by=B1, bykey=bk), B1])
    ok_old = P(); Old = make("OldRoot", ok_old, ca=True); cross = make("Middle", ik, Old, ok_old, ca=True)
    case("also signed by an unknown root", "", [good, cross, I])
    x, y = P(), P()
    X = make("X", x, by=None, bykey=y, ca=True, issuer=nm("Y")); Y = make("Y", y, by=None, bykey=x, ca=True, issuer=nm("X"))
    case("two signers vouching for each other", NOBODY, [leaf("a.example.com", by=X, bykey=x), X, Y])
    many = [make("Middle", P(), R, rk, ca=True) for i in range(9)]
    case("many signers with the same name", "", [good] + many[:8] + [I])
    case("ordinary certificate used as signer", NOBODY, [make("s", k, good, k, names=dns("a.example.com")), good, I])
    fake = make("Root", P(), ca=True, org="Test")
    case("an unknown root with the right name", NOBODY, [good, I], root=fake)
    case("signed by itself", NOBODY, [make("s", k, names=dns("a.example.com"))])
    # keys and hashes
    weak = rsa.generate_private_key(65537, 1024)
    case("RSA 1024 bit site key", WEAK, [make("s", weak, I, ik, names=dns("a.example.com")), I])
    W = make("W", weak, R, rk, ca=True)
    case("RSA 1024 bit signer", NOBODY, [leaf("a.example.com", by=W, bykey=weak), W])
    big = ec.generate_private_key(ec.SECP521R1())
    case("a key of a kind we do not take", WEAK, [make("s", big, I, ik, names=dns("a.example.com")), I])
    r3 = rsa.generate_private_key(65537, 2048); M = make("RSA", r3, R, rk, ca=True)
    for h in (hashes.SHA256(), hashes.SHA384(), hashes.SHA512()):
        case(f"RSA-PSS signature, {h.name}", "", [leaf("a.example.com", by=M, bykey=r3, pss=True, h=h), M])
        case(f"RSA signature, {h.name}", "", [leaf("a.example.com", by=M, bykey=r3, h=h), M])
        case(f"ECDSA signature, {h.name}", "", [leaf("a.example.com", h=h), I])
    good_der = der(good)
    return out, good_der

def sha1_case(run):
    """SHA-1 signatures: cryptography will not make them, the openssl tool will."""
    import shutil, subprocess, tempfile, pathlib
    d = pathlib.Path(tempfile.mkdtemp(prefix="kryos-sha1-"))
    exe = shutil.which("openssl") or r"C:\Program Files\Git\mingw64\bin\openssl.exe"
    pem = lambda key: key.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption())
    r = rsa.generate_private_key(65537, 2048); M = make("S1", r, R, rk, ca=True)
    (d/"ca.key").write_bytes(pem(r)); (d/"ca.crt").write_bytes(M.public_bytes(ser.Encoding.PEM)); (d/"s.key").write_bytes(pem(k))
    (d/"ext").write_text("subjectAltName=DNS:a.example.com\nbasicConstraints=CA:FALSE\n")
    q = lambda *a: subprocess.run([exe, *a], cwd=d, capture_output=True, check=True)
    q("req", "-new", "-key", "s.key", "-subj", "/CN=s", "-out", "s.csr")
    q("x509", "-req", "-in", "s.csr", "-CA", "ca.crt", "-CAkey", "ca.key", "-set_serial", "7", "-sha1", "-not_before", "20260101000000Z", "-not_after", "20300101000000Z", "-extfile", "ext", "-outform", "DER", "-out", "s.der")
    out = (d/"s.der").read_bytes()
    shutil.rmtree(d, ignore_errors=True)
    assert x509.load_der_x509_certificate(out).signature_hash_algorithm.name == "sha1"
    return ("signed with SHA-1", "a.example.com", "The certificate is signed with SHA-1, which can be forged.", der(R), [out, der(M)])

def damaged(good_der, count, seed):
    rng = random.Random(seed)
    for n in range(count):
        b = bytearray(good_der); how = rng.randrange(5)
        if how == 0:
            for _ in range(rng.randrange(1, 6)): b[rng.randrange(len(b))] ^= 1 << rng.randrange(8)
        elif how == 1: b = b[:rng.randrange(0, len(b))]
        elif how == 2:
            p = rng.randrange(len(b) - 4); b[p:p+4] = rng.choice((b"\x83\xff\xff\xff", b"\x82\xff\xff\xff", b"\x84\xff\xff\xff", b"\0\0\0\0", b"\x30\x80\x30\x80"))
        elif how == 3: p = rng.randrange(len(b)); b[p:p] = rng.randbytes(rng.randrange(1, 20))
        else:
            p = rng.randrange(1, len(b)); b[p] = rng.choice((0, 1, 127, 128, 129, 130, 255))
        yield bytes(b)
