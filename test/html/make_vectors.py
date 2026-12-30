# Makes serial.json: what Microsoft Edge (headless, nothing shown) writes for a
# set of documents. Run by hand when the documents change:
#     python test/html/make_vectors.py
import base64, json, os, pathlib, re, shutil, socket, struct, subprocess, sys, tempfile, time, urllib.request

here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import check, xml_tests

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

PAGE = """<!DOCTYPE html><meta charset=utf-8><pre id=r></pre><script>
const cases = %s;
const out = cases.map(([kind, text]) => {
  const d = new DOMParser().parseFromString(text, kind ? "application/xml" : "text/html");
  const root = d.documentElement;
  if (!root || d.getElementsByTagName("parsererror").length) return null;
  const x = new XMLSerializer();
  return [kind ? "" : root.outerHTML, kind ? "" : root.innerHTML, x.serializeToString(d), x.serializeToString(root)];
});
document.getElementById("r").textContent = "@@" + JSON.stringify(out).replace(/[^ -~]|[<>&]/g, c => "\\\\u" + c.charCodeAt(0).toString(16).padStart(4, "0")) + "@@";
</script>"""

OWN_HTML = ["<p title='a\"<>&\u00a0\n\tb'>x<y>&amp;\u00a0</p><br><img src=a><template><b>t</b></template><style>a<b&</style><script>1<2</script><!--c-->",
            "<svg viewBox='0 0 1 1'><a xlink:href=#a xml:lang=en><foreignObject><div>d</div></foreignObject></a><path/></svg><math><mi definitionurl=u>x</mi></math>",
            "<textarea><a></textarea><title>&lt;t</title><iframe><p></iframe><noscript><p>&lt;</noscript><xmp><b></xmp><plaintext></p>",
            "<custom-el a=1></custom-el><input value=v><wbr><keygen><param><source><track><embed><col><table><col></table><frameset>"]
OWN_XML = ["<a xmlns='u' x='1'><b xmlns=''><c xmlns='v'/></b><d/></a>", "<p:a xmlns:p='u' p:x='1'><p:b xmlns:p='w'/><c xmlns='u'/></p:a>",
           "<a xmlns='http://www.w3.org/1999/xhtml'><br/><div/><p> </p><template><b/></template></a>", "<a b='&#9;&#10;&#13;&quot;&apos;&lt;'>&#13;]]&gt;<![CDATA[<&]]><?p d?><!--c--></a>",
           "<!DOCTYPE a PUBLIC 'p' 's'><a/>", "<!DOCTYPE a SYSTEM 's'><a xml:lang='en' xml:space='preserve'/>", "<svg xmlns='http://www.w3.org/2000/svg' xmlns:x='http://www.w3.org/1999/xlink'><use x:href='#'/></svg>",
           "<a xmlns:p='u'><p:b p:c='1'/><b xmlns:q='u' q:c='2'/></a>"]

# A small DevTools client: starts Edge with its own profile, asks, closes it.
def evaluate(tmp, expression):
    proc = subprocess.Popen([EDGE, "--headless=new", "--disable-gpu", "--no-first-run", "--remote-debugging-port=0", f"--user-data-dir={tmp / 'profile'}", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sock = None
    try:
        portfile = tmp / "profile" / "DevToolsActivePort"
        for _ in range(200):
            if portfile.exists() and len(portfile.read_text().split()) >= 2:
                break
            time.sleep(0.1)
        port = int(portfile.read_text().split()[0])
        for _ in range(100):
            pages = [t for t in json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=10)) if t["type"] == "page"]
            if pages:
                break
            time.sleep(0.1)
        path = pages[0]["webSocketDebuggerUrl"].split(str(port), 1)[1]
        sock = socket.create_connection(("127.0.0.1", port), timeout=60)
        key = base64.b64encode(os.urandom(16)).decode()
        sock.sendall(f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        stream = sock.makefile("rb")
        while stream.readline() not in (b"\r\n", b""):
            pass
        def send(obj):
            data = json.dumps(obj).encode()
            n = len(data)
            head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n))
            mask = os.urandom(4)
            sock.sendall(head + mask + bytes(b ^ mask[i & 3] for i, b in enumerate(data)))
        def receive():
            data = b""
            while True:
                a, b = stream.read(2)
                n = b & 127
                if n == 126:
                    n = struct.unpack(">H", stream.read(2))[0]
                elif n == 127:
                    n = struct.unpack(">Q", stream.read(8))[0]
                data += stream.read(n)
                if a & 0x80:
                    return json.loads(data)
        send({"id": 1, "method": "Runtime.evaluate", "params": {"expression": "(() => {" + expression.replace('"@@" + JSON', 'return "@@" + JSON') + "})()", "returnByValue": True}})
        while True:
            m = receive()
            if m.get("id") == 1:
                break
        send({"id": 2, "method": "Browser.close"})
        return m["result"]["result"]["value"]
    finally:
        if sock:
            sock.close()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()

def main():
    cases = [[0, t] for t in OWN_HTML] + [[1, t] for t in OWN_XML]
    html = []
    for p in sorted((here / "tree").glob("*.dat")):
        html += [t["data"] for t in check.read_dat(p) if "document-fragment" not in t and not check.left_out(t) and len(t["data"]) < 600]
    cases += [[0, t] for t in html[::2]]
    for tid, kind, path, a in xml_tests.catalog():
        if kind == "valid" and a.get("ENTITIES", "none") == "none" and path.stat().st_size < 1500 and a.get("VERSION") != "1.1":
            data = path.read_bytes()
            try:
                cases.append([1, data.decode("utf-8")])
            except UnicodeError:
                pass
    # Edge's own ways, not the serialisers': its parsers are older than the
    # standard in a few places, and it keeps processing instructions and
    # comments of the DTD in the document
    def edge_differs(kind, t):
        if kind:
            return t.startswith("\ufeff") or re.search(r"\[[^\]]*(<\?|<!--)", t) is not None
        return any(x in t.lower() for x in ("<search", "<frameset", "\0", "&#0;", "<![cdata", "<?", "<select"))
    cases = [c for c in cases if not edge_differs(*c)]
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-edge-"))
    script = PAGE % json.dumps(cases).replace("<", "\\u003c")
    expression = script[script.index("<script>") + 8:script.rindex("</script>")]
    expression = expression.replace('document.getElementById("r").textContent = ', "")
    text = evaluate(tmp, expression)
    out = json.loads(text[2:-2])
    keep = [[k, t, o] for (k, t), o in zip(cases, out) if o is not None]
    (here / "serial.json").write_text(json.dumps(keep, separators=(",", ":")), encoding="utf8", newline="\n")
    shutil.rmtree(tmp, ignore_errors=True)
    print(len(keep), "documents")

if __name__ == "__main__":
    main()
