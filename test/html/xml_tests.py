# XML tests: the W3C XML conformance suite (accept or reject) and Python's expat
# as a second reader for the trees. Called by check.py.
import pathlib, random, re, struct
import xml.parsers.expat as expat
from xml.dom import minidom

here = pathlib.Path(__file__).resolve().parent / "xml"

def catalog():
    """(id, type, path, namespace aware) of every test of every list in the suite."""
    out = []
    for p in sorted(here.rglob("*.xml")):
        data = p.read_bytes()
        if b"<TEST " not in data:
            continue
        base = p.parent
        text = data.decode("utf-8", "replace")
        for m in re.finditer(r"<TEST\s([^>]*)>", text):
            a = dict((k, v) for k, _, v in re.findall(r"([A-Z:a-z]+)\s*=\s*([\"'])(.*?)\2", m.group(1), re.S))
            uri = a.get("URI")
            if not uri or "ID" not in a:
                continue
            f = base / uri
            # the lists of the ibm and others sit next to their folders
            if not f.exists() and "xml:base" in text:
                for b in re.findall(r"xml:base=\"([^\"]*)\"", text):
                    if (base / b / uri).exists():
                        f = base / b / uri
            if f.exists():
                out.append((a["ID"], a.get("TYPE"), f, a))
    return out

def units_of(data):
    enc = "utf-8"
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        enc = "utf-16"
    elif data[:2] == b"<\x00":
        enc = "utf-16-le"
    elif data[:2] == b"\x00<":
        enc = "utf-16-be"
    else:
        m = re.match(rb"<\?xml[^>]*?encoding\s*=\s*[\"']([A-Za-z0-9._-]+)", data)
        if m:
            enc = m.group(1).decode()
    try:
        b = data.decode(enc).encode("utf-16-le", "surrogatepass")
    except (LookupError, UnicodeError):
        return None
    return list(struct.unpack(f"<{len(b) // 2}H", b))

def esc(s):
    b = s.encode("utf-16-le", "surrogatepass")
    return ",".join(str(x) for x in struct.unpack(f"<{len(b) // 2}H", b))

XHTML, SVG, MATH = "http://www.w3.org/1999/xhtml", "http://www.w3.org/2000/svg", "http://www.w3.org/1998/Math/MathML"

def expat_tree(data):
    """The dump of the driver, made with expat; None when expat refuses."""
    p = expat.ParserCreate(namespace_separator="\x01")
    p.namespace_prefixes = True
    p.ordered_attributes = True
    p.buffer_text = True
    out, text, decls = [], [], []
    state = {"dtd": False}
    def flush():
        if text:
            out.append("T " + esc("".join(text)))
            text.clear()
    def qname(n):
        a = n.split("\x01")
        if len(a) == 1:
            return "", a[0], ""
        return a[0], a[1], a[2] if len(a) > 2 else ""
    def start(name, attrs):
        flush()
        uri, local, prefix = qname(name)
        kind = "h" if uri == XHTML else "s" if uri == SVG else "m" if uri == MATH else "o" + esc(uri)
        out.append(f"S {kind} {esc(local)} {esc(prefix)}")
        for d in decls:
            out.append("A " + d)
        decls.clear()
        for i in range(0, len(attrs), 2):
            _, l, pre = qname(attrs[i])
            out.append(f"A {esc((pre + ':' if pre else '') + l)} {esc(attrs[i + 1])}")
    def end(name):
        flush()
        out.append("E")
    def ns(prefix, uri):
        decls.append(f"{esc('xmlns' + (':' + prefix if prefix else ''))} {esc(uri or '')}")
    def comment(d):
        if not state["dtd"]:
            flush()
            out.append("C " + esc(d))
    def pi(t, d):
        if not state["dtd"]:
            flush()
            out.append(f"P {esc(t)} {esc(d)}")
    def dtd(name, system, public, sub):
        state["dtd"] = True
        out.append(f"D {esc(name)} {esc(public or '')} {esc(system or '')}")
    def enddtd():
        state["dtd"] = False
    p.StartElementHandler, p.EndElementHandler = start, end
    p.StartNamespaceDeclHandler = ns
    p.CharacterDataHandler = text.append
    p.CommentHandler, p.ProcessingInstructionHandler = comment, pi
    p.StartDoctypeDeclHandler, p.EndDoctypeDeclHandler = dtd, enddtd
    try:
        p.Parse(data, True)
    except (expat.ExpatError, ValueError, LookupError, UnicodeError):
        return None
    return out

def canon(lines):
    """Attributes in one order (expat gives namespace declarations apart)."""
    out, block, merged = [], [], []
    for l in lines:
        # a CDATA section is a node of its own here
        if l == "T ":
            continue
        if l.startswith("T ") and merged and merged[-1].startswith("T "):
            merged[-1] += "," + l[2:]
        else:
            merged.append(l)
    for l in merged:
        if l.startswith("A "):
            block.append(l)
            continue
        out += sorted(block)
        block = []
        out.append(l)
    return out + sorted(block)

# small documents written for this reader: (text, accepted)
CASES = [
    ('<a/>', 1), ('<a></a >', 1), ('<a xmlns="u" b="1"><c/></a>', 1), ('<p:a xmlns:p="u" p:x="1" x="2"/>', 1),
    ('<a xml:lang="en">&lt;&gt;&amp;&apos;&quot;&#65;&#x1F600;</a>', 1), ('<a><![CDATA[<&]]]></a>', 1),
    ('<!DOCTYPE a [<!ENTITY e "x<b>y</b>"><!ATTLIST a d CDATA "v" t NMTOKEN " w ">]><a t="  q  r ">&e;&e;</a>', 1),
    ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"><use xlink:href="#a"/></svg>', 1),
    ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n<!-- c --><?p d?><a>\r\n\r x\t</a><?q?>', 1),
    ('<a b="x\ny\r\nz\tw&#10;"/>', 1),
    ('', 0), ('<a>', 0), ('<a></b>', 0), ('<a/><b/>', 0), ('<a b="1" b="2"/>', 0), ('<a b=1/>', 0), ('<a>&nbsp;</a>', 0), ('<a>]]></a>', 0),
    ('<a><!-- -- --></a>', 0), ('<p:a/>', 0), ('<a p:x="1"/>', 0), ('<a xmlns:p="u" xmlns:q="u" p:x="1" q:x="2"/>', 0), ('<a xmlns:p=""/>', 0),
    ('<a b="<"/>', 0), ('<a>\x01</a>', 0), ('<a>&#0;</a>', 0), ('x<a/>', 0), ('<a/>x', 0), (' <?xml version="1.0"?><a/>', 0), ('<a:b:c xmlns:a="u"/>', 0),
    ('<!DOCTYPE a [<!ENTITY e "&f;"><!ENTITY f "&e;">]><a>&e;</a>', 0), ('<!DOCTYPE a [<!ENTITY e "<b>">]><a>&e;</b></a>', 0),
    ('<!DOCTYPE a [<!ENTITY e SYSTEM "file:///etc/passwd">]><a b="&e;"/>', 0),
]

def bomb(levels, width):
    d = '<!ENTITY e0 "' + "lol" * 4 + '">'
    for i in range(1, levels):
        d += f'<!ENTITY e{i} "' + f"&e{i - 1};" * width + '">'
    return f"<!DOCTYPE a [{d}]><a>&e{levels - 1};</a>"

def u16(s):
    b = s.encode("utf-16-le", "surrogatepass")
    return list(struct.unpack(f"<{len(b) // 2}H", b))

def run_all(c, exe, tmp):
    def parse(docs, tag):
        out, errors = c.run_parallel(exe, tmp, [c.bcase(14, 0, 0, "", d) for d in docs], tag)
        return [None if o is None else o.split("\n")[:-1] for o in out], errors
    # own cases, and trees against expat
    docs = [u16(t) for t, _ in CASES]
    out, errors = parse(docs, "xmlown")
    wrong = []
    for (t, ok), got in zip(CASES, out):
        if got is None or got[0] != str(ok):
            wrong.append((t, ok, got))
        elif ok:
            want = expat_tree(t.encode())
            if want is not None and canon(want) != canon(got[1:]):
                # defaults and tokenised values of the DTD are compared by hand below
                wrong.append((t, "tree", canon(want), canon(got[1:])))
        elif not any(l.startswith("S o" + esc("http://www.mozilla.org/newlayout/xml/parsererror.xml")) for l in got):
            wrong.append((t, "no parsererror", got))
    for w in wrong[: (40 if c.VERBOSE else 6)]:
        print("    failed", str(w)[:700])
    c.say(not wrong and not errors, f"XML: {len(CASES)} small documents, trees as expat builds them, {len(wrong)} wrong")

    # the conformance suite
    tests, skipped = [], 0
    for tid, kind, path, a in catalog():
        edition = a.get("EDITION")
        if a.get("ENTITIES", "none") != "none" or a.get("VERSION") == "1.1" or a.get("RECOMMENDATION", "").startswith(("XML1.1", "NS1.1")) or (edition and "5" not in edition) or kind == "error":
            skipped += 1
            continue
        data = path.read_bytes()
        u = units_of(data)
        if u is None:
            # bytes that are not their encoding: the decoder's job
            skipped += 1
            continue
        tests.append((tid, kind, path, a, data, u))
    out, errors = parse([t[5] for t in tests], "xmlconf")
    wrong, trees, treewrong = [], 0, []
    for (tid, kind, path, a, data, u), got in zip(tests, out):
        want = "0" if kind == "not-wf" else "1"
        if got is None or got[0] != want:
            # without namespaces those documents are fine
            if not (a.get("NAMESPACE") == "no" and want == "1" and got is not None):
                wrong.append((tid, kind, str(path.relative_to(here))))
                continue
        if kind != "not-wf" and got and got[0] == "1":
            ref = expat_tree(data)
            if ref is not None:
                trees += 1
                if canon(ref) != canon(got[1:]):
                    treewrong.append((tid, str(path.relative_to(here))))
    for e in errors[:3]:
        print("   stopped:", e)
    for w in wrong[: (100 if c.VERBOSE else 10)]:
        print("    wrong", *w)
    for w in treewrong[: (100 if c.VERBOSE else 6)]:
        print("    other tree", *w)
    n = len(tests)
    c.say(not errors and len(wrong) <= n // 100, f"XML conformance suite: {n - len(wrong)} of {n} accepted or refused as it says ({skipped} left out: external entities, XML 1.1, older editions)")
    c.say(len(treewrong) <= trees // 100, f"XML trees: {trees - len(treewrong)} of {trees} the same as expat builds")

    # damaged and hostile
    rng = random.Random(11)
    seeds = [t[5] for t in tests if len(t[5]) < 2000]
    docs = []
    for i in range(1500):
        a = list(rng.choice(seeds))
        for _ in range(rng.randrange(1, 8)):
            k = rng.randrange(5)
            p = rng.randrange(len(a) + 1)
            if k == 0:
                del a[p:p + rng.randrange(1, 10)]
            elif k == 1:
                a[p:p] = a[rng.randrange(len(a) + 1):][:rng.randrange(1, 40)]
            elif k == 2:
                a = a[:p]
            elif k == 3:
                a[p:p] = [rng.randrange(65536)]
            else:
                a[p:p] = u16(rng.choice(["<", ">", "&", ";", "\"", "'", "]]>", "<!--", "<![CDATA[", "<!DOCTYPE a [", "<!ENTITY ", "%", "&e;", "xmlns:", ":", "</a>", "<a>", "?>", "="]))
        docs.append(a)
    n = 100000
    hostile = {"deep": "<a>" * n, "attributes": "<a " + " ".join(f"a{i}='1'" for i in range(n)) + "/>", "bomb": bomb(12, 12), "wide bomb": '<!DOCTYPE a [<!ENTITY e "' + "x" * 100000 + '">]><a>' + "&e;" * 20000 + "</a>",
               "default bomb": '<!DOCTYPE a [<!ATTLIST b c CDATA "' + "x" * 100000 + '">]><a>' + "<b/>" * 20000 + "</a>", "empty bomb": bomb(30, 2).replace("lol" * 4, ""), "long name": "<" + "a" * 300000 + "/>",
               "group": "<!DOCTYPE a [<!ELEMENT a " + "(" * n + "b" + ")" * n + ">]><a/>", "namespaces": "<a " + " ".join(f"xmlns:p{i}='u{i}'" for i in range(1900)) + ">" + "<p0:b/>" * 3000 + "</a>"}
    docs += [u16(x) for x in hostile.values()]
    out, errors = parse(docs, "xmlbad")
    missing = sum(x is None for x in out)
    for e in errors[:3]:
        print("   stopped:", e)
    bombs = [k for k, got in zip(hostile, out[1500:]) if "bomb" in k and (got is None or got[0] != "0")]
    c.say(not errors and not missing and not bombs, f"XML damaged input: {len(docs)} documents, none stops the program, entity bombs refused{': not ' + str(bombs) if bombs else ''}")
