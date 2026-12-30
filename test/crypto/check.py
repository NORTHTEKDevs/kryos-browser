# Compares our encryption with published test values and, on random input, with
# OpenSSL (through the Python package cryptography, used only here).
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); import kb
import os, pathlib, random, shutil, subprocess, sys, tempfile, hashlib, hmac, json, collections
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.asymmetric import ec, rsa, padding, utils, x25519
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305, AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
root = pathlib.Path(__file__).resolve().parents[2]; here = pathlib.Path(__file__).resolve().parent
if sys.argv[1:] == ["live"]:
    sys.path.insert(0, str(here)); import live; live.main(root)
rnd = random.Random(11); R = rnd.randbytes
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-crypto-"))
shutil.copytree(root/"src", tmp/"src"); shutil.copy(here/"main.kry", tmp/"src/main.kry"); shutil.copy(root/"kryos.toml", tmp)
b = kb.build(tmp)
if not (tmp/"t.exe").exists(): print(b.stdout[-3000:], b.stderr[-3000:]); sys.exit(1)
T = []  # name, args, want
def t(n, want, *a): T.append((n, [x.hex() or "-" for x in a], want))
H = {256: hashes.SHA256, 384: hashes.SHA384, 512: hashes.SHA512}
two = lambda v: v.to_bytes(2, "big")
F = bytes.fromhex
for s in (b"", b"abc", b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"): 
    for n in (256, 384, 512): t(f"sha{n}", hashlib.new(f"sha{n}", s).hexdigest(), s)
assert hashlib.sha256(b"abc").hexdigest().startswith("ba7816bf")
for i in list(range(50, 70)) + list(range(108, 132)) + [1000, 5000]:
    d = R(i)
    for n in (256, 384, 512): t(f"sha{n}", hashlib.new(f"sha{n}", d).hexdigest(), d)
for i in (1, 32, 64, 65, 200): k, d = R(i), R(i*2); t("hmac", hmac.new(k, d, "sha256").hexdigest(), k, d)
for i in range(6): k, s, f = R(32), R(32), R(i*9); t("hkdf", HKDF(hashes.SHA256(), 80, s, f).derive(k).hex(), k, s, f, bytes([80]))
# RFC 7748 section 5.2 and 6.1
t("x", "c3da55379de9c6908e94ea4df28d084f32eccf03491c71f754b4075577a28552", F("a546e36bf0527c9d3b16154b82465edd62144c0ac1fc5a18506a2244ba449ac4"), F("e6db6867583030db3594c1a424b15f7c726624ec26b3353b10a903a6d0ab1c4c"))
t("x", "4a5d9d5ba4ce2de1728e3bf480350f25e07e21c947d19e3376f09b3c1e161742", F("77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a"), F("de9edb7d7b7dc1b4d35b61c2ece435373f8343c85b78674dadfc7e146f882b4f"))
for i in range(12):
    k, o = x25519.X25519PrivateKey.from_private_bytes(R(32)), x25519.X25519PrivateKey.from_private_bytes(R(32))
    raw = k.private_bytes(ser.Encoding.Raw, ser.PrivateFormat.Raw, ser.NoEncryption()); p = o.public_key().public_bytes_raw()
    t("x", k.exchange(o.public_key()).hex(), raw, p)
# RFC 8439 section 2.8.2
t("seal", "d31a8d34648e60db7b86afbc53ef7ec2a4aded51296e08fea9e2b5a736ee62d63dbea45e8ca9671282fafb69da92728b1a71de0a9e060b2905d6a5b67ecd3b3692ddbd7f2d778b8c9803aee328091b58fab324e4fad675945585808b4831d7bc3ff4def08e4b7a9de576d26586cec64b6116" + "1ae10b594f09e26a7e902ecbd0600691", bytes(range(0x80, 0xa0)), F("070000004041424344454647"), F("50515253c0c1c2c3c4c5c6c7"), b"Ladies and Gentlemen of the class of '99: If I could offer you only one tip for the future, sunscreen would be it.")
for i in list(range(0, 40)) + [63, 64, 65, 127, 128, 129, 1000, 16384]:
    k, n, a, d = R(32), R(12), R(i % 23), R(i); c = ChaCha20Poly1305(k).encrypt(n, d, a)
    t("seal", c.hex(), k, n, a, d); t("unseal", d.hex() + "01", k, n, a, c)
    x = bytearray(c); x[rnd.randrange(len(x))] ^= 1 << rnd.randrange(8); t("unseal", "", k, n, a, bytes(x))
t("seal", ChaCha20Poly1305(b"\xff"*32).encrypt(b"\xff"*12, b"\xff"*64, b"\xff"*16).hex(), b"\xff"*32, b"\xff"*12, b"\xff"*16, b"\xff"*64)
flip = lambda s: bytes([*s[:-1], s[-1] ^ 1])
for size in (2048, 3072, 4096):
    k = rsa.generate_private_key(65537, size); pub = k.public_key().public_numbers(); m = pub.n.to_bytes(size//8, "big"); e = b"\1\0\1"
    for n in (256, 384, 512):
        d = R(100)
        for nm, pad in (("rsa", padding.PKCS1v15()), ("pss", padding.PSS(padding.MGF1(H[n]()), n//8))):
            s = k.sign(d, pad, H[n]())
            t(nm, "true", m, e, two(n), d, s); t(nm, "false", m, e, two(n), d + b"x", s); t(nm, "false", m, e, two(n), d, flip(s)); t("pss" if nm == "rsa" else "rsa", "false", m, e, two(n), d, s)
for n, C in ((256, ec.SECP256R1), (384, ec.SECP384R1)):
    for i in range(6):
        k = ec.generate_private_key(C()); q = k.public_key().public_bytes(ser.Encoding.X962, ser.PublicFormat.UncompressedPoint)
        for hn in (256, 384):
            d = R(60); h = hashlib.new(f"sha{hn}", d).digest(); r, s = utils.decode_dss_signature(k.sign(d, ec.ECDSA(H[hn]())))
            r, s = r.to_bytes(n//8, "big"), s.to_bytes(n//8, "big")
            t("ec", "true", two(n), q, h, r, s); t("ec", "false", two(n), q, flip(h), r, s) if hn <= n else None; t("ec", "false", two(n), q, h, flip(r), s)
            t("ec", "false", two(n), flip(q), h, r, s); t("ec", "false", two(n), q, h, b"\0", s); t("ec", "false", two(n), q, h, r, b"\0")
# AES-GCM against OpenSSL, every length around the 16 and 64 byte edges
for i in list(range(0, 70)) + [127, 128, 129, 255, 256, 1000, 4096, 16384]:
    for kl in (16, 32):
        k, n, a, d = R(kl), R(12), R(i % 23), R(i); c = AESGCM(k).encrypt(n, d, a)
        t("gseal", c.hex(), k, n, a, d); t("gopen", d.hex() + "01", k, n, a, c)
        x = bytearray(c); x[rnd.randrange(len(x))] ^= 1 << rnd.randrange(8); t("gopen", "", k, n, a, bytes(x))
for bits, C in ((256, ec.SECP256R1), (384, ec.SECP384R1)):
    size = bits // 8
    order = {256: 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551, 384: 0xffffffffffffffffffffffffffffffffffffffffffffffffc7634d81f4372ddf581a0db248b0a77aecec196accc52973}[bits]
    for v in [1, 2, 3, 15, 16, order - 1, order - 2] + [rnd.randrange(1, order) for i in range(10)]:
        k = ec.derive_private_key(v, C()); o = ec.generate_private_key(C())
        enc = lambda q: q.public_bytes(ser.Encoding.X962, ser.PublicFormat.UncompressedPoint)
        t("ecpub", enc(k.public_key()).hex(), two(bits), v.to_bytes(size, "big"))
        t("ecdh", k.exchange(ec.ECDH(), o.public_key()).hex(), two(bits), v.to_bytes(size, "big"), enc(o.public_key()))
        p = bytearray(enc(o.public_key())); p[rnd.randrange(1, len(p))] ^= 1
        t("ecdh", "", two(bits), v.to_bytes(size, "big"), bytes(p))
for i in [0, 1, 3, 71, 72, 73, 135, 136, 137, 167, 168, 169, 500]:
    d = R(i)
    t("sha3", hashlib.sha3_256(d).hexdigest(), d, b"\0"); t("sha3", hashlib.sha3_512(d).hexdigest(), d, b"\1")
    for n in (32, 200, 700):
        t("shake", hashlib.shake_128(d).hexdigest(n), d, bytes([0]) + two(n)); t("shake", hashlib.shake_256(d).hexdigest(n), d, bytes([1]) + two(n))
# certificate chains, right and wrong
import certs
made, good_der = certs.cases(); made.append(certs.sha1_case(None))
when = int(certs.now.timestamp()).to_bytes(8, "big")
for name, host, want, root_der, chain in made:
    T.append(("judge", [x.hex() or "-" for x in [host.encode(), when, root_der, *chain]], want.encode().hex()))
# damaged input: any answer will do, it just has to answer
middle = bytes.fromhex(T[-len(made)][1][4])
for i, bad_der in enumerate(certs.damaged(good_der, 1200, 5)):
    T.append(("judge", [x.hex() or "-" for x in [b"a.example.com", when, made[0][3], bad_der, middle]], None))
for bad_der in certs.damaged(middle, 500, 6):
    T.append(("judge", [x.hex() or "-" for x in [b"a.example.com", when, made[0][3], good_der, bad_der]], None))
sid = R(32)
ext = lambda k, b: two(k) + two(len(b)) + b
exts = ext(43, b"\3\4") + ext(51, two(29) + two(32) + R(32))
body = b"\3\3" + R(32) + bytes([32]) + sid + two(0x1303) + b"\0" + two(len(exts)) + exts
shello = b"\2" + len(body).to_bytes(3, "big") + body
t("shello", "true", shello, sid)
for bad_hello in certs.damaged(shello, 1500, 7): T.append(("shello", [bad_hello.hex() or "-", sid.hex()], None))
entry = len(good_der).to_bytes(3, "big") + good_der
certmsg = b"\x0b\0\0\0" + (2 * len(entry)).to_bytes(3, "big") + entry + entry
T.append(("certmsg", [certmsg.hex(), "0400"], "2"))
for bad_msg in certs.damaged(certmsg, 600, 8):
    T.append(("certmsg", [bad_msg.hex() or "-", rnd.choice(("0400", "0501"))], None))
# Wycheproof: signatures and points chosen to break careless code
skipped = 0
for f in sorted((here/"wycheproof").glob("*.json")):
    J = json.loads(f.read_text(encoding="utf8"))
    for g in J["testGroups"]:
        for c in g["tests"]:
            ok = c["result"] == "valid"
            if "mlkem" in f.name:
                if "keygen_seed" in f.name:
                    seed = F(c["seed"]); t("kemkeys", c["ek"] + ":" + c["dk"], seed[:32], seed[32:])
                elif "encaps" in f.name:
                    t("kemenc", c["c"] + ":" + c["K"] if ok else "", F(c["ek"]), F(c["m"]) if c.get("m") else bytes(32))
                elif "semi_expanded" in f.name:
                    t("kemdec", c["K"] if ok else "", F(c["dk"]), F(c["c"]))
                else:
                    seed = F(c["seed"]); ct = F(c["c"])
                    if len(seed) != 64: skipped += 1; continue
                    t("kemboth", c["ek"] + ":" + c["K"] if ok else c.get("ek", "") + ":", seed[:32], seed[32:], ct)
                continue
            if "aes_gcm" in f.name:
                if g["ivSize"] != 96 or g["tagSize"] != 128 or g["keySize"] == 192: skipped += 1; continue
                t("gopen", c["msg"] + "01" if ok else "", F(c["key"]), F(c["iv"]), F(c["aad"]), F(c["ct"] + c["tag"]))
            elif "ecdh" in f.name:
                bits = 384 if "384" in f.name else 256; size = bits // 8
                pub = F(c["public"]); v = int(c["private"], 16)
                if len(pub) != 2 * size + 1 or pub[0] != 4:
                    t("ecdh", "", two(bits), v.to_bytes(size, "big"), pub); continue
                t("ecdh", c["shared"] if c["result"] != "invalid" else "", two(bits), v.to_bytes(size, "big"), pub)
            elif "x25519" in f.name: t("x", c["shared"], F(c["private"]), F(c["public"]))
            elif "chacha" in f.name:
                if g["ivSize"] != 96: skipped += 1; continue
                t("unseal", c["msg"] + "01" if ok else "", F(c["key"]), F(c["iv"]), F(c["aad"]), F(c["ct"] + c["tag"]))
            elif "ecdsa" in f.name:
                n = 384 if "384r1" in f.name else 256; sig = F(c["sig"])
                if len(sig) != n//4: skipped += 1; continue
                t("ec", str(ok).lower(), two(n), F(g["publicKey"]["uncompressed"]), hashlib.new(g["sha"].replace("-", "").lower(), F(c["msg"])).digest(), sig[:n//8], sig[n//8:])
            elif "pss" in f.name or "rsa" in f.name:
                if c["result"] == "acceptable": skipped += 1; continue
                n = int(g["sha"][4:]); m = F(g["publicKey"]["modulus"]).lstrip(b"\0")
                t("pss" if "pss" in f.name else "rsa", str(ok).lower(), m, F(g["publicKey"]["publicExponent"]), two(n), F(c["msg"]), F(c["sig"]))
W = 6; parts = [T[i::W] for i in range(W)]
def run(i):
    f = tmp/f"in{i}"; f.write_text("\n".join(" ".join([n, *a]) for n, a, _ in parts[i]), newline="\n")
    return subprocess.run([str(tmp/"t.exe"), str(f)], capture_output=True, text=True)
bad = 0; count = collections.Counter(); slow = collections.defaultdict(int)
with ThreadPoolExecutor(W) as ex:
    for i, r in enumerate(ex.map(run, range(W))):
        L = r.stdout.splitlines()
        if len(L) != len(parts[i]): bad += 1; print("FAIL stopped early:", r.stderr[:500], len(L), "of", len(parts[i]))
        for (n, a, want), l in zip(parts[i], L):
            got, ms = l.rsplit(" ", 1); count[n] += 1; slow[n] = max(slow[n], int(ms))
            if want is not None and got != want:
                bad += 1
                if bad < 12: print("FAIL", n, [x[:40] for x in a], "want", want[:60], "got", got[:60])
shutil.rmtree(tmp, ignore_errors=True)
print(dict(count), "skipped", skipped); print("slowest, ms:", dict(slow)); print("ALL GOOD" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
