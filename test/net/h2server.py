# A small HTTP/2 server (and HTTP/1.1, by ALPN) over TLS for the tests: own frames and own HPACK,
# nothing but the standard library. The certificates are made with the openssl that comes with git.
import gzip, hashlib, json, os, pathlib, shutil, socket, ssl, struct, subprocess, threading, time

DATA, HEADERS, PRIORITY, RST, SETTINGS, PUSH, PING, GOAWAY, WINDOW, CONT = range(10)
END_STREAM, ACK, END_HEADERS, PADDED, PRIO = 1, 1, 4, 8, 32
PREFACE = b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"

STATIC = [tuple(x.split("=", 1)) for x in (
    ":authority=|:method=GET|:method=POST|:path=/|:path=/index.html|:scheme=http|:scheme=https|:status=200|"
    ":status=204|:status=206|:status=304|:status=400|:status=404|:status=500|accept-charset=|"
    "accept-encoding=gzip, deflate|accept-language=|accept-ranges=|accept=|access-control-allow-origin=|age=|"
    "allow=|authorization=|cache-control=|content-disposition=|content-encoding=|content-language=|"
    "content-length=|content-location=|content-range=|content-type=|cookie=|date=|etag=|expect=|expires=|"
    "from=|host=|if-match=|if-modified-since=|if-none-match=|if-range=|if-unmodified-since=|last-modified=|"
    "link=|location=|max-forwards=|proxy-authenticate=|proxy-authorization=|range=|referer=|refresh=|"
    "retry-after=|server=|set-cookie=|strict-transport-security=|transfer-encoding=|user-agent=|vary=|via=|"
    "www-authenticate=").split("|")]

# RFC 7541 appendix B, as the lengths of the canonical code
LENS = [int(x) for x in (
    "13 23 28 28 28 28 28 28 28 24 30 28 28 30 28 28 28 28 28 28 28 28 30 28 28 28 28 28 28 28 28 28 "
    "6 10 10 12 13 6 8 11 10 10 8 11 8 6 6 6 5 5 5 6 6 6 6 6 6 6 7 8 15 6 12 10 "
    "13 6 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 7 8 7 8 13 19 13 14 6 "
    "15 5 6 5 6 5 6 6 6 5 7 7 6 6 6 5 6 7 6 5 5 6 7 7 7 7 7 15 11 14 13 28 "
    "20 22 20 20 22 22 22 23 22 23 23 23 23 23 24 23 24 24 22 23 24 23 23 23 23 21 22 23 22 23 23 24 "
    "22 21 20 22 22 23 23 21 23 22 22 24 21 22 23 23 21 21 22 21 23 22 23 23 20 22 22 22 23 22 22 23 "
    "26 26 20 19 22 23 22 25 26 26 26 27 27 26 24 25 19 21 26 27 27 26 27 24 21 21 26 26 28 27 27 27 "
    "20 24 20 21 22 21 21 23 22 22 25 25 24 24 26 23 26 27 26 26 27 27 27 27 27 28 27 27 27 27 27 26 30").split()]
CODE = {}
_c = 0
for _n in range(1, 31):
    _c <<= 1
    for _s in range(257):
        if LENS[_s] == _n:
            CODE[(_n, _c)] = _s
            _c += 1
BACK = {s: k for k, s in CODE.items()}


def unhuff(b):
    out, c, n = bytearray(), 0, 0
    for byte in b:
        for k in range(7, -1, -1):
            c, n = c << 1 | byte >> k & 1, n + 1
            if (n, c) in CODE:
                out.append(CODE[(n, c)])
                c, n = 0, 0
    assert n < 8 and c == (1 << n) - 1, "bad padding"
    return bytes(out)


def huff(b):
    v = n = 0
    for x in b:
        size, code = BACK[x]
        v, n = v << size | code, n + size
    pad = -n % 8
    return (v << pad | (1 << pad) - 1).to_bytes((n + pad) // 8, "big") if n else b""


def integer(first, bits, v):
    top = (1 << bits) - 1
    if v < top:
        return bytes([first | v])
    out = bytearray([first | top])
    v -= top
    while v >= 128:
        out.append(v & 127 | 128)
        v >>= 7
    out.append(v)
    return bytes(out)


class Decoder:
    def __init__(self):
        self.table = []

    def entry(self, i):
        assert 0 < i <= 61 + len(self.table), "bad index %d" % i
        return STATIC[i - 1] if i <= 61 else self.table[i - 62]

    def read(self, b):
        at = 0

        def num(bits):
            nonlocal at
            top = (1 << bits) - 1
            v = b[at] & top
            at += 1
            if v == top:
                shift = 0
                while True:
                    c = b[at]
                    at += 1
                    v += (c & 127) << shift
                    shift += 7
                    if not c & 128:
                        break
            return v

        def text():
            nonlocal at
            packed = b[at] & 128
            n = num(7)
            s = b[at:at + n]
            at += n
            return (unhuff(s) if packed else s).decode("latin1")

        out = []
        while at < len(b):
            first = b[at]
            if first & 128:
                out.append(self.entry(num(7)))
                continue
            if first & 0xe0 == 0x20:
                num(5)
                continue
            keep = first & 64
            i = num(6 if keep else 4)
            name = self.entry(i)[0] if i else text()
            value = text()
            out.append((name, value))
            if keep:
                self.table.insert(0, (name, value))
        return out


class Encoder:
    """Puts lines into the dynamic table and refers to them again, so that the other side's table is used."""

    def __init__(self):
        self.table = []
        self.sizes = 0

    def block(self, lines):
        out = bytearray()
        for name, value in lines:
            name, value = name.lower(), str(value)
            if (name, value) in self.table:
                out += integer(128, 7, 62 + self.table.index((name, value)))
                continue
            n, v = name.encode("latin1"), value.encode("latin1")
            keep = len(n) + len(v) + 32 <= 1000
            out += integer(64, 6, 0) if keep else integer(0, 4, 0)
            for s in (n, v):
                h = huff(s)
                out += integer(128, 7, len(h)) + h if len(h) < len(s) else integer(0, 7, len(s)) + s
            if keep:
                self.table.insert(0, (name, value))
                while sum(len(a) + len(b) + 32 for a, b in self.table) > 4096:
                    self.table.pop()
        return bytes(out)


def frame(kind, flags, stream, data=b""):
    return struct.pack(">I", len(data))[1:] + bytes([kind, flags]) + struct.pack(">I", stream) + data


def pattern(n):
    return (bytes(range(251)) * (n // 251 + 1))[:n]


def certs(folder):
    """A root of our own and a certificate for h2.test signed by it; returns (root as DER, chain, key)."""
    exe = shutil.which("openssl") or r"C:\Program Files\Git\mingw64\bin\openssl.exe"
    d = pathlib.Path(folder)
    (d / "ca.cnf").write_text("[req]\ndistinguished_name=dn\n[dn]\n[ca]\nbasicConstraints=critical,CA:TRUE\n"
                              "keyUsage=critical,keyCertSign,cRLSign\nsubjectKeyIdentifier=hash\n")
    (d / "leaf.cnf").write_text("basicConstraints=CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\n"
                                "subjectAltName=DNS:localhost,DNS:h2.test\nauthorityKeyIdentifier=keyid\n")

    def go(*a):
        subprocess.run([exe, *a], cwd=d, check=True, capture_output=True, env={**os.environ, "MSYS_NO_PATHCONV": "1"})

    ec = ["-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes"]
    go("req", "-x509", *ec, "-keyout", "ca.key", "-out", "ca.pem", "-days", "3", "-subj", "/CN=Test Root", "-config", "ca.cnf", "-extensions", "ca")
    go("req", "-new", *ec, "-keyout", "leaf.key", "-out", "leaf.csr", "-subj", "/CN=h2.test", "-config", "ca.cnf")
    go("x509", "-req", "-in", "leaf.csr", "-CA", "ca.pem", "-CAkey", "ca.key", "-CAcreateserial", "-out", "leaf.pem", "-days", "3", "-extfile", "leaf.cnf")
    go("x509", "-in", "ca.pem", "-outform", "DER", "-out", "ca.der")
    (d / "chain.pem").write_bytes((d / "leaf.pem").read_bytes() + (d / "ca.pem").read_bytes())
    return d / "ca.der", d / "chain.pem", d / "leaf.key"


class Server:
    def __init__(self, folder, alpn=("h2", "http/1.1")):
        self.root, chain, key = certs(folder)
        self.ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.ctx.load_cert_chain(chain, key)
        self.ctx.set_alpn_protocols(list(alpn))
        self.conns = []          # one record per connection
        self.once = set()        # paths that misbehaved already
        self.lock = threading.Lock()
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(64)
        self.port = self.sock.getsockname()[1]
        self.settings = {3: 100, 4: 65535}
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while True:
            try:
                c, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self.serve, args=(c,), daemon=True).start()

    def first(self, key):
        with self.lock:
            if key in self.once:
                return False
            self.once.add(key)
            return True

    def serve(self, raw):
        try:
            raw.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            s = self.ctx.wrap_socket(raw, server_side=True)
        except (OSError, ssl.SSLError):
            return
        rec = {"alpn": s.selected_alpn_protocol(), "requests": [], "rst": [], "goaway": None, "bad": [], "open": True}
        with self.lock:
            rec["no"] = len(self.conns)
            self.conns.append(rec)
        try:
            if rec["alpn"] == "h2":
                H2(self, s, rec).run()
            else:
                self.one(s, rec)
        except (OSError, ssl.SSLError, EOFError):
            pass
        finally:
            rec["open"] = False
            try:
                s.close()
            except OSError:
                pass

    def one(self, s, rec):
        """HTTP/1.1, kept alive."""
        f = s.makefile("rb")
        while True:
            line = f.readline()
            if not line:
                return
            method, path, _ = line.decode("latin1").split(" ", 2)
            head = {}
            while True:
                h = f.readline().decode("latin1").rstrip("\r\n")
                if not h:
                    break
                k, v = h.split(":", 1)
                head[k.lower()] = v.strip()
            body = f.read(int(head.get("content-length", 0)))
            rec["requests"].append({"method": method, "path": path, "headers": head, "body": len(body)})
            if path.startswith("/slow"):
                time.sleep(int(path.split("=")[1]) / 1000)
            out = ("h1 " + path).encode()
            s.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\nContent-Type: text/plain\r\n\r\n" % len(out) + out)


class H2:
    def __init__(self, server, s, rec):
        self.server, self.s, self.rec = server, s, rec
        self.wlock = threading.Lock()      # the socket and the encoder
        self.flow = threading.Condition()
        self.enc, self.dec = Encoder(), Decoder()
        self.window, self.initial = 65535, 65535
        self.streams = {}                  # id -> {window, ours, body, head, done}
        self.gone = False
        self.inb = b""

    # A TLS socket of Python's may not be read and written by two threads at once.
    def send(self, b):
        with self.wlock:
            self.s.sendall(b)

    def read(self, n):
        while len(self.inb) < n:
            with self.wlock:
                self.s.settimeout(0.005)
                try:
                    d = self.s.recv(65536)
                    if not d:
                        raise EOFError
                    self.inb += d
                except (socket.timeout, ssl.SSLWantReadError):
                    pass
                finally:
                    self.s.settimeout(20)
            if len(self.inb) < n:
                time.sleep(0.001)
                if self.gone:
                    raise EOFError
        out, self.inb = self.inb[:n], self.inb[n:]
        return out

    def headers(self, sid, lines, end=False, split=0):
        with self.wlock:
            block = self.enc.block(lines)
            flags = END_STREAM if end else 0
            if split and len(block) > split:
                out = frame(HEADERS, flags, sid, block[:split])
                rest = block[split:]
                while len(rest) > split:
                    out += frame(CONT, 0, sid, rest[:split])
                    rest = rest[split:]
                out += frame(CONT, END_HEADERS, sid, rest)
            else:
                out = frame(HEADERS, flags | END_HEADERS, sid, block)
            self.s.sendall(out)

    def data(self, sid, b, end=True):
        st = self.streams[sid]
        at = 0
        while True:
            with self.flow:
                while not st["done"] and not self.gone and min(self.window, st["window"]) <= 0 and at < len(b):
                    self.flow.wait(0.2)
                if st["done"] or self.gone:
                    return False
                n = min(len(b) - at, self.window, st["window"], 16384)
                n = max(n, 0)
                self.window -= n
                st["window"] -= n
            last = at + n >= len(b)
            self.send(frame(DATA, END_STREAM if end and last else 0, sid, b[at:at + n]))
            at += n
            if last:
                return True

    def run(self):
        assert self.read(24) == PREFACE, "no preface"
        self.send(frame(SETTINGS, 0, 0, b"".join(struct.pack(">HI", k, v) for k, v in self.server.settings.items())))
        block, block_of, block_end = b"", 0, False
        while True:
            h = self.read(9)
            size, kind, flags = int.from_bytes(h[:3], "big"), h[3], h[4]
            sid = int.from_bytes(h[5:], "big") & 0x7fffffff
            d = self.read(size)
            if size > 16384:
                self.rec["bad"].append("frame of %d" % size)
            if kind == SETTINGS and not flags & ACK:
                got = {struct.unpack(">H", d[i:i + 2])[0]: struct.unpack(">I", d[i + 2:i + 6])[0] for i in range(0, len(d), 6)}
                self.rec["settings"] = got
                with self.flow:
                    if 4 in got:
                        for st in self.streams.values():
                            st["window"] += got[4] - self.initial
                        self.initial = got[4]
                    self.flow.notify_all()
                self.send(frame(SETTINGS, ACK, 0))
            elif kind == WINDOW:
                n = int.from_bytes(d, "big")
                with self.flow:
                    if sid == 0:
                        self.window += n
                    elif sid in self.streams:
                        self.streams[sid]["window"] += n
                    self.flow.notify_all()
            elif kind == PING and not flags & ACK:
                self.send(frame(PING, ACK, 0, d))
            elif kind == RST:
                self.rec["rst"].append([sid, int.from_bytes(d, "big")])
                with self.flow:
                    if sid in self.streams:
                        self.streams[sid]["done"] = True
                    self.flow.notify_all()
            elif kind == GOAWAY:
                self.rec["goaway"] = int.from_bytes(d[4:8], "big")
                return
            elif kind in (HEADERS, CONT):
                if kind == HEADERS:
                    block, block_of, block_end = d, sid, bool(flags & END_STREAM)
                    if not sid & 1 or sid in self.streams:
                        self.rec["bad"].append("bad stream %d" % sid)
                else:
                    block += d
                if flags & END_HEADERS:
                    head = self.dec.read(block)
                    self.streams[block_of] = {"window": self.initial, "ours": self.server.settings.get(4, 65535),
                                              "body": b"", "head": head, "done": False}
                    self.request(block_of, block_end)
            elif kind == DATA:
                st = self.streams.get(sid)
                if st is None or st["done"]:
                    continue
                st["ours"] -= size
                if st["ours"] < 0:
                    self.rec["bad"].append("sent past the window of stream %d" % sid)
                st["body"] += d
                if size:
                    st["ours"] += size
                    self.send(frame(WINDOW, 0, sid, struct.pack(">I", size)) + frame(WINDOW, 0, 0, struct.pack(">I", size)))
                if flags & END_STREAM:
                    self.answer(sid)

    def request(self, sid, end):
        st = self.streams[sid]
        head = dict(st["head"])
        order = [n for n, _ in st["head"]]
        pseudo = [n for n in order if n.startswith(":")]
        if order[:len(pseudo)] != pseudo or any(n != n.lower() for n in order) or "connection" in head or "host" in head:
            self.rec["bad"].append("request header order or names %r" % order)
        self.rec["requests"].append({"stream": sid, "method": head.get(":method"), "path": head.get(":path"), "headers": head})
        if end:
            self.answer(sid)

    def answer(self, sid):
        threading.Thread(target=self.guard, args=(sid,), daemon=True).start()

    def guard(self, sid):
        try:
            self.reply(sid)
        except (OSError, ssl.SSLError, EOFError):
            pass

    def cut(self):
        self.gone = True
        with self.flow:
            self.flow.notify_all()
        try:
            self.s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def reply(self, sid):
        st = self.streams[sid]
        head = dict(st["head"])
        path = head[":path"]
        name, _, arg = path[1:].partition("?")
        q = dict(x.split("=", 1) for x in arg.split("&") if "=" in x)
        text = [(":status", 200), ("content-type", "text/plain")]

        def plain(body, extra=(), status=200):
            lines = [(":status", status), ("content-type", "text/plain"), ("content-length", len(body)), *extra]
            headless = head[":method"] == "HEAD"
            self.headers(sid, lines, end=headless or not body)
            if body and not headless:
                self.data(sid, body)

        if "ms" in q and name != "pieces":
            time.sleep(int(q["ms"]) / 1000)
        if name == "echo":
            info = {"method": head[":method"], "headers": head, "body": len(st["body"]), "sha": hashlib.sha256(st["body"]).hexdigest(), "conn": self.rec["no"]}
            plain(json.dumps(info).encode())
        elif name == "big":
            plain(pattern(int(q["size"])), [("cache-control", "no-store")])
        elif name == "nolength":
            self.headers(sid, text)
            self.data(sid, pattern(int(q["size"])))
        elif name == "huge":
            self.headers(sid, text + [("content-length", 200000000)])
            self.data(sid, b"x", end=False)
        elif name == "gzip":
            plain(gzip.compress(pattern(int(q["size"]))), [("content-encoding", "gzip")])
        elif name == "pieces":
            self.headers(sid, [(":status", 200), ("content-type", "text/event-stream")])
            for i in range(int(q["n"])):
                time.sleep(int(q.get("ms", 0)) / 1000)
                if not self.data(sid, b"data: %d\n\n" % i, end=False):
                    return
            self.data(sid, b"", end=True)
        elif name == "early":
            self.headers(sid, [(":status", 103), ("link", "</a.css>; rel=preload")])
            self.headers(sid, [(":status", 100)])
            plain(b"after early")
        elif name == "trailers":
            self.headers(sid, text)
            self.data(sid, b"with trailers", end=False)
            self.headers(sid, [("x-checksum", "abc")], end=True)
        elif name == "continued":
            self.headers(sid, text + [("x-long", "v" * 600)], split=64)
            self.data(sid, b"continued")
        elif name == "padded":
            with self.wlock:
                self.s.sendall(frame(HEADERS, END_HEADERS | PADDED | PRIO, sid, b"\x05" + b"\0\0\0\0\x10" + self.enc.block(text) + b"\0" * 5)
                               + frame(DATA, PADDED, sid, b"\x03padded\0\0\0") + frame(DATA, END_STREAM, sid, b""))
        elif name == "never":
            pass
        elif name == "goaway":
            if self.server.first(path):
                self.send(frame(GOAWAY, 0, 0, struct.pack(">II", max(0, sid - 2), 0)))
                time.sleep(0.3)
                self.cut()
            else:
                plain(b"after goaway")
        elif name == "goaway-late":
            # takes this one, says it takes no more, answers
            self.send(frame(GOAWAY, 0, 0, struct.pack(">II", sid, 0)))
            time.sleep(0.2)
            plain(b"last one")
        elif name == "refuse":
            if self.server.first(path):
                self.send(frame(RST, 0, sid, struct.pack(">I", 7)))
                st["done"] = True
            else:
                plain(b"taken")
        elif name == "reset":
            self.send(frame(RST, 0, sid, struct.pack(">I", 2)))
            st["done"] = True
        elif name == "die":
            # the first time the connection just ends
            if self.server.first(path):
                self.cut()
            else:
                plain(b"second time")
        elif name == "half":
            self.headers(sid, text + [("content-length", 100)])
            self.data(sid, b"half", end=False)
            time.sleep(0.2)
            self.cut()
        elif name == "close-after":
            plain(b"closing")
            time.sleep(0.2)
            self.cut()
        elif name == "cookie":
            plain(head.get("cookie", "").encode(), [("set-cookie", "a=1; Secure"), ("set-cookie", "b=2; Secure")])
        elif name == "redirect":
            plain(b"", [("location", q["to"])], status=302)
        elif name == "bad":
            what = q["what"]
            if what == "frame":
                self.send(struct.pack(">I", 20000)[1:] + bytes([0, 0]) + struct.pack(">I", sid) + b"x" * 20000)
            elif what == "continuations":
                self.send(frame(HEADERS, 0, sid, b"") + frame(CONT, 0, sid, b"") * 200)
            elif what == "pings":
                self.send(frame(PING, 0, 0, b"12345678") * 3000)
            elif what == "headers":
                self.headers(sid, [(":status", 200)] + [("x-%d" % i, "y" * 900) for i in range(400)], split=16000)
            elif what == "window":
                self.send(frame(WINDOW, 0, 0, struct.pack(">I", 0x7fffffff)))
            elif what == "idle":
                self.send(frame(DATA, 0, sid + 100, b"x"))
            elif what == "push":
                self.send(frame(PUSH, END_HEADERS, sid, struct.pack(">I", 2)))
        else:
            plain(("h2 " + path).encode(), [("x-conn", self.rec["no"])])
