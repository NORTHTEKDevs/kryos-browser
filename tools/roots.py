"""roots.py: res/certdata.txt -> res/roots.bin and res/roots.txt.

res/certdata.txt is Mozilla's own list of certificate authorities, the file its programs are built from
(https://raw.githubusercontent.com/mozilla-firefox/firefox/refs/heads/release/security/nss/lib/ckfw/builtins/certdata.txt,
Mozilla Public License 2.0). A newer one is put in its place by hand and this script is run again.
Taken from it: every certificate Mozilla trusts for websites, and for each the day after which Mozilla no longer
trusts what it issues ("server distrust after"). One more limit is not in that file but in Mozilla's program
(security/nss/lib/certdb/genname.c, builtInNameConstraints): the names an authority may vouch for. It is
repeated in LIMITS below and has to be looked at again when the list is renewed.

roots.bin is what the browser carries (read by cert_roots in src/cert.kry): "KRT2", how many (4 bytes), then for
each: the last moment it vouches for as seconds since 1970 (8 bytes, 0: no limit), the endings of names it may
vouch for (a count; each its length and its letters), the certificate's length (4 bytes) and the certificate.
roots.txt lists them for people."""
import calendar, hashlib, pathlib, re, struct, sys
root = pathlib.Path(__file__).resolve().parents[1]; text = (root / "res/certdata.txt").read_text(encoding="utf8")
LIMITS = {"TUBITAK Kamu SM SSL Kok Sertifikasi - Surum 1": [".tr"]}
def octal(block, key):
    m = re.search(key + r" MULTILINE_OCTAL\n((?:\\[0-7]{3}|\n)+?)END", block)
    return bytes(int(x, 8) for x in re.findall(r"\\([0-7]{3})", m[1])) if m else None
certs, trusted = {}, set()
for block in re.split(r"\n(?=CKA_CLASS CK_OBJECT_CLASS )", text):
    label = re.search(r'CKA_LABEL UTF8 "(.*)"', block)
    if "CKO_CERTIFICATE" in block.split("\n")[0]:
        der = octal(block, "CKA_VALUE"); after = octal(block, "CKA_NSS_SERVER_DISTRUST_AFTER"); last = 0
        if after:
            t = after.decode("ascii"); assert re.fullmatch(r"\d{12}Z", t), t
            last = calendar.timegm((2000 + int(t[:2]), int(t[2:4]), int(t[4:6]), int(t[6:8]), int(t[8:10]), int(t[10:12])))
        certs[hashlib.sha1(der).digest()] = (label[1].encode().decode("unicode_escape").encode("latin1").decode("utf8"), der, last)
    elif "CKO_NSS_TRUST" in block.split("\n")[0] and "CKA_TRUST_SERVER_AUTH CK_TRUST CKT_NSS_TRUSTED_DELEGATOR" in block:
        trusted.add(octal(block, "CKA_CERT_SHA1_HASH"))
rows = sorted((certs[h] for h in trusted), key=lambda r: r[0].lower()); assert len(rows) == len(trusted) > 80, (len(rows), len(trusted))
assert all(n in [r[0] for r in rows] for n in LIMITS), "an authority with a limit on names is no longer in the list: look at genname.c again"
out = b"KRT2" + struct.pack(">I", len(rows))
for name, der, last in rows:
    ends = LIMITS.get(name, [])
    out += struct.pack(">QB", last, len(ends)) + b"".join(bytes([len(e)]) + e.encode() for e in ends) + struct.pack(">I", len(der)) + der
(root / "res/roots.bin").write_bytes(out)
import time
lines = [f"{hashlib.sha256(der).hexdigest()}  {name}" + (f"  [only what it issued up to {time.strftime('%Y-%m-%d', time.gmtime(last))}]" if last else "") + (f"  [only names ending in {' '.join(LIMITS[name])}]" if name in LIMITS else "") for name, der, last in rows]
(root / "res/roots.txt").write_text(f"Mozilla's list (res/certdata.txt, sha256 {hashlib.sha256(text.encode('utf8')).hexdigest()[:16]}...): {len(rows)} authorities for websites\n" + "\n".join(lines) + "\n", encoding="utf8", newline="\n")
print(f"{len(rows)} authorities, {sum(1 for r in rows if r[2])} with a last day, {len(LIMITS)} with a limit on names; roots.bin {len(out)} bytes, sha256 {hashlib.sha256(out).hexdigest()}")
if len(sys.argv) > 1:   # roots.py OTHER.pem: the same certificates as another copy of the list?
    import base64
    other = {base64.b64decode(b) for b in re.findall(r"-----BEGIN CERTIFICATE-----(.*?)-----END CERTIFICATE-----", pathlib.Path(sys.argv[1]).read_text(encoding="utf8"), re.S)}
    mine = {r[1] for r in rows}; print(f"against {sys.argv[1]}: {len(mine & other)} the same, {len(mine - other)} only here, {len(other - mine)} only there")
