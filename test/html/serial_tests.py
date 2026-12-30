# The serialisers against what Edge writes (serial.json, made by make_vectors.py).
import json, pathlib, re, struct

here = pathlib.Path(__file__).resolve().parent

def u16(s):
    b = s.encode("utf-16-le", "surrogatepass")
    return list(struct.unpack(f"<{len(b) // 2}H", b))

def text(line):
    a = [int(x) for x in line.split()]
    return struct.pack(f"<{len(a)}H", *a).decode("utf-16-le", "surrogatepass")

def run_all(c, exe, tmp):
    vectors = json.loads((here / "serial.json").read_text(encoding="utf8"))
    cases = [c.bcase(16 if k else 15, 0, 0, "", u16(t)) for k, t, o in vectors]
    out, errors = c.run_parallel(exe, tmp, cases, "serial", 16)
    names = ["outerHTML", "innerHTML", "XMLSerializer of the document", "XMLSerializer of the root"]
    wrong = []
    for (k, t, want), got in zip(vectors, out):
        lines = None if got is None else got.split("\n")[:4]
        for i in range(4):
            if k and i < 2:
                continue
            have = None if lines is None or len(lines) < 4 else text(lines[i])
            w = want[i]
            if i == 2:
                # Edge writes the XML declaration it read back out
                w = re.sub(r"^<\?xml .*?\?>", "", w)
            if have is not None and i >= 2 and not k:
                # a doctype of an HTML page: compare from the root element on
                w, have = [re.sub(r"<!DOCTYPE[^>]*>", "", x) for x in (w, have)]
            if have != w:
                wrong.append((t, names[i], w, have))
                break
    for e in errors[:3]:
        print("   stopped:", e)
    for t, what, w, have in wrong[: (80 if c.VERBOSE else 5)]:
        at = next((i for i, (a, b) in enumerate(zip(w, have or "")) if a != b), min(len(w), len(have or "")))
        print(f"    {what} of {t[:90]!r}: Edge {w[max(0, at - 30):at + 30]!r} here {(have or '')[max(0, at - 30):at + 30]!r}")
    c.say(not errors and len(wrong) <= len(vectors) // 100, f"writing back: {len(vectors) - len(wrong)} of {len(vectors)} documents as Edge writes them (outerHTML, innerHTML, XMLSerializer)")
