"""The sites the browser checks visit: a.localhost, b.localhost ... are different sites on one local server."""
import base64, hashlib, http.server, json, pathlib, socket, socketserver, struct, threading, time, zlib, urllib.parse as up
here = pathlib.Path(__file__).parent / "pages"
types = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".png": "image/png", ".svg": "image/svg+xml", ".json": "application/json", ".mp4": "video/mp4", ".webm": "video/webm", ".mp3": "audio/mpeg", ".txt": "text/plain", ".pdf": "application/pdf", ".woff2": "font/woff2", ".ttf": "font/ttf"}


# --- WebSocket (RFC 6455), as a server must and, on demand, as it must not

def longfilm(times=40):
    """A film of two minutes (320x240, H.264 and AAC, about 3 MB), put together from the streams of 3 seconds."""
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "media"))
    import mux
    here = pathlib.Path(__file__).resolve().parent / "pages"
    avcc, pics = mux.avc(here / "h264.au"); aac = mux.units(here / "aac.au")
    v = mux.Track("video", "h264", pics * times, 30000, 1000, width=320, height=240, conf=avcc)
    a = mux.Track("audio", "aac", [(x, True) for x in aac] * times, 48000, 1024, rate=48000, chans=2, conf=bytes([0x11, 0x90]))
    return mux.mp4([v, a])[0]
made = {}
def photo(w, h, kind, seed, flat=""):
    import io, numpy as np
    from PIL import Image, ImageFilter
    y, x = np.mgrid[0:h, 0:w]; r = np.random.default_rng(seed); k = 5 + seed % 7
    a = np.stack([128 + 100 * np.sin(x / (k + 4) + y / 17), 128 + 90 * np.cos(y / k + seed), (x * 3 + y * 2 + seed * 40) % 256], -1) + r.normal(0, 6, (h, w, 3))
    im = Image.fromarray(a.clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.8)); o = io.BytesIO()
    if flat: im.paste(tuple(int(flat[i:i + 2], 16) for i in (0, 2, 4)), (0, 0, w // 3, h))     # a third of one colour, to look at
    im.save(o, {"jpg": "JPEG", "png": "PNG", "webp": "WEBP"}[kind], **({"quality": 85} if kind != "png" else {}))
    return o.getvalue()

def ws_frame(op, data=b"", fin=True, rsv=0, mask=False, length=None):
    n = len(data) if length is None else length
    b = bytes([(128 if fin else 0) | rsv | op])
    m = 128 if mask else 0
    if n < 126: b += bytes([m | n])
    elif n < 65536 and length is None: b += bytes([m | 126]) + struct.pack(">H", n)
    else: b += bytes([m | 127]) + struct.pack(">Q", n)
    if mask: return b + b"\0\0\0\0" + data
    return b + data


def ws_read(f):
    """One frame from the client: (op, fin, data, masked); None at the end."""
    h = f.read(2)
    if len(h) < 2: return None
    n = h[1] & 127
    if n == 126: n = struct.unpack(">H", f.read(2))[0]
    elif n == 127: n = struct.unpack(">Q", f.read(8))[0]
    key = f.read(4) if h[1] & 128 else b"\0\0\0\0"
    data = f.read(n)
    if len(data) < n: return None
    k = (key * (n // 4 + 1))[:n]
    data = (int.from_bytes(data, "little") ^ int.from_bytes(k, "little")).to_bytes(n, "little")
    return h[0] & 15, bool(h[0] & 128), data, bool(h[1] & 128)


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a): pass

    def give(self, body=b"", status=200, type_="text/html; charset=utf-8", more=()):
        if isinstance(body, str): body = body.encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        if type_: self.send_header("Content-Type", type_)
        for k, v in more: self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(body)

    def websocket(self, q):
        mode = q.get("mode", "echo")
        key = self.headers.get("Sec-WebSocket-Key", "")
        accept = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        offered = [x.strip() for x in (self.headers.get("Sec-WebSocket-Protocol") or "").split(",") if x.strip()]
        self.close_connection = True
        if mode == "refuse": return self.give("no", 403)
        out = ["HTTP/1.1 101 Switching Protocols", "Upgrade: websocket", "Connection: Upgrade", "Sec-WebSocket-Accept: " + (accept if mode != "badaccept" else "AAAA" + accept[4:])]
        if q.get("p"): out.append("Sec-WebSocket-Protocol: " + q["p"])
        elif offered: out.append("Sec-WebSocket-Protocol: " + offered[-1])
        zipped = mode == "deflate" and "permessage-deflate" in (self.headers.get("Sec-WebSocket-Extensions") or "")
        if zipped: out.append("Sec-WebSocket-Extensions: permessage-deflate; server_no_context_takeover; client_no_context_takeover")
        if q.get("setcookie"): out.append("Set-Cookie: " + q["setcookie"])
        w = self.wfile
        w.write(("\r\n".join(out) + "\r\n\r\n").encode())
        send = lambda *a, **k: w.write(ws_frame(*a, **k))
        closed = False
        def close(code=1000, reason=b""):
            nonlocal closed
            if not closed: closed = True; send(8, struct.pack(">H", code) + reason)
        try:
            if mode == "hello": send(1, json.dumps({"cookie": self.headers.get("Cookie", ""), "origin": self.headers.get("Origin", ""), "protocols": offered, "path": self.path}).encode())
            if mode == "frag":
                send(1, b"frag", fin=False); send(9, b"between"); send(0, b"men", fin=False); send(9, b""); send(0, b"ted \xc3", fin=False); send(0, b"\xa9")
            if mode == "masked": send(1, b"no", mask=True)
            if mode == "badutf8": send(1, b"ok\xff")
            if mode == "splitbad": send(1, b"\xc3", fin=False); send(0, b"\x28")
            if mode == "huge": w.write(b"\x82\x7f" + b"\xff" * 8)
            if mode == "big": w.write(ws_frame(2, length=100 << 20))
            if mode == "badop": send(3, b"x")
            if mode == "lonecont": send(0, b"x")
            if mode == "longping": send(9, b"x" * 126)
            if mode == "rsv": send(1, b"x", rsv=64)
            if mode == "badclose": send(8, struct.pack(">H", 1005))
            if mode == "close": close(3001, b"bye now")
            if mode == "closeempty": send(8); closed = True
            if mode == "drop": self.connection.shutdown(socket.SHUT_RDWR); return
            if mode == "flood":
                for i in range(int(q.get("n", 100))): send(2, struct.pack(">I", i) + b"x" * (int(q.get("size", 1000)) - 4))
                close()
            if mode == "deflate" and zipped:
                c = zlib.compressobj(9, zlib.DEFLATED, -15)
                send(1, (c.compress(b"packed " * 1000) + c.flush(zlib.Z_SYNC_FLUSH))[:-4], rsv=64)
            part, kind = b"", 0
            while True:
                m = ws_read(self.rfile)
                if m is None: break
                op, fin, data, masked = m
                with self.server.lock: self.server.frames.append((mode, op, len(data), masked, data[:200]))
                if not masked: close(1002); break
                if op == 8:
                    if mode == "never": time.sleep(20); break
                    if not closed: send(8, data[:2]); closed = True
                    break
                if op == 9: send(10, data); continue
                if op == 10: send(1, b"pong " + data); continue
                if op: kind, part = op, b""
                part += data
                if not fin: continue
                if mode == "sink": send(1, str(len(part)).encode()); continue
                if part == b"close me": close(4000, b"asked to"); continue
                if mode != "never": send(kind, part)
        except OSError: return
        try: self.connection.shutdown(socket.SHUT_WR); self.rfile.read(65536)
        except OSError: pass

    def events(self, q):
        """An event stream. mode=plain: the pieces given in turn; again: tells the Last-Event-ID."""
        mode = q.get("mode", "plain")
        last = self.headers.get("Last-Event-ID", "").encode("latin1").decode("utf-8", "replace")
        with self.server.lock: n = self.server.counts[q.get("k", mode)] = self.server.counts.get(q.get("k", mode), 0) + 1
        origin = self.headers.get("Origin")
        more = []
        if q.get("cors"): more = [("Access-Control-Allow-Origin", origin or "*")] + ([("Access-Control-Allow-Credentials", "true")] if q["cors"] == "2" else [])
        self.close_connection = True
        if mode == "status": return self.give("data: x\n\n", int(q["s"]), "text/event-stream")
        self.send_response(200)
        self.send_header("Content-Type", q.get("ct", "text/event-stream"))
        self.send_header("Connection", "close")
        for k, v in more: self.send_header(k, v)
        self.end_headers()
        def put(b): self.wfile.write(b); self.wfile.flush()
        try:
            if mode == "plain":
                # a mark at the start, all three line ends, pieces cut in the middle of names, of CR LF and of letters
                for b in [b"\xef\xbb", b"\xbfda", b"ta: one\r", b"\n\r\n", b"data:two\rdata:  lines\r\r", b": remark\nevent: own\ndata: \xc3", b"\xa9\nid: 7\n\n", b"data\n\n", b"id: 8\n\ndata: after\nnonsense: x\n\n", b"retry: 100\nretry: 5x\ndata: unfinished"]:
                    put(b); time.sleep(0.02)
            elif mode == "again":
                if n == 1: put(b"retry: 50\nid: \xc3\xa9 1\ndata: first\n\n")
                elif n == 2: put(("data: " + last + "|" + self.headers.get("Accept", "") + "\n\n").encode())
                else: put(b"data: third\n\n"); time.sleep(20)
            elif mode == "hold":
                put(("data: " + self.headers.get("Cookie", "none") + "\n\n").encode()); time.sleep(20)
        except OSError: return

    def pieces(self, q):
        """A chunked body: n pieces, ms apart. mode=flood: for ever, counted; hold: one and silence."""
        mode = q.get("mode", "n")
        self.send_response(200); self.send_header("Content-Type", q.get("ct", "text/plain")); self.send_header("Transfer-Encoding", "chunked"); self.end_headers()
        def put(b): self.wfile.write(b"%x\r\n" % len(b) + b + b"\r\n"); self.wfile.flush()
        try:
            if mode == "n":
                for i in range(int(q.get("n", 3))):
                    put(b"piece %d;" % i); time.sleep(int(q.get("ms", 100)) / 1000)
            elif mode == "hold": put(b"one"); time.sleep(20)
            else:
                k = q.get("k", "f")
                while True:
                    put(b"z" * 65536)
                    with self.server.lock: self.server.counts[k] = self.server.counts.get(k, 0) + 65536
            self.wfile.write(b"0\r\n\r\n")
        except OSError: self.close_connection = True

    def do(self):
        n = int(self.headers.get("Content-Length") or 0)
        self.body = self.rfile.read(n)
        u = up.urlsplit(self.path); q = dict(up.parse_qsl(u.query, keep_blank_values=True)); p = u.path
        host = (self.headers.get("Host") or "").split(":")[0]
        with self.server.lock: self.server.log.append((host, self.command, self.path, dict(self.headers.items()), self.body))
        if q.get("n") and p.startswith("/ahead/"):    # counted, and only after a while
            with self.server.lock: self.server.counts[q["n"]] = self.server.counts.get(q["n"], 0) + 1
            time.sleep(int(q.get("wait", 0)) / 1000)
        origin = self.headers.get("Origin")
        if p == "/leaks":      # what reached the server although no program was allowed to ask
            with self.server.lock: seen = [x[2] for x in self.server.log if "kp-leak" in x[2]]
            return self.give(json.dumps(seen), type_="application/json")
        cors = [("Access-Control-Allow-Origin", origin or "*"), ("Access-Control-Allow-Credentials", "true"), ("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE"), ("Access-Control-Allow-Headers", "content-type, x-own")] if q.get("cors") else []
        if p == "/ws": return self.websocket(q)
        if p == "/sse": return self.events(q)
        if p == "/pieces": return self.pieces(q)
        if p == "/count": return self.give(str(self.server.counts.get(q["k"], 0)), type_="text/plain", more=cors)
        if p == "/echo":       # what came, as a page or as JSON
            d = {"method": self.command, "host": host, "cookie": self.headers.get("Cookie", ""), "type": self.headers.get("Content-Type", ""), "body": self.body.decode("utf-8", "replace"), "query": u.query, "origin": origin or "", "referer": self.headers.get("Referer", "")}
            if q.get("json"): return self.give(json.dumps(d), type_="application/json", more=cors)
            return self.give("<!doctype html><title>Echo</title><pre id=e>" + json.dumps(d).replace("&", "&amp;").replace("<", "&lt;") + "</pre>")
        if p == "/set": return self.give("<!doctype html><title>Set</title>ok", more=[("Set-Cookie", q["c"])] + cors)
        if p == "/redirect": return self.give("", int(q.get("s", 302)), more=[("Location", q["to"])] + cors)
        if p == "/slow": time.sleep(float(q.get("s", 1))); return self.give("<!doctype html><title>Slow</title>late", more=cors)
        if p == "/status": return self.give("<!doctype html><title>Status " + q["s"] + "</title>Nothing here.", int(q["s"]))
        if p == "/file": return self.give(b"0123456789" * int(q.get("n", 10)), type_=q.get("ct", "application/octet-stream"), more=[("Content-Disposition", 'attachment; filename="' + q.get("name", "file.bin") + '"')])
        if p == "/deny": return self.give("<!doctype html><title>Denied</title>secret", more=[("X-Frame-Options", "DENY")])
        if p == "/csp": return self.give("<!doctype html><title>Csp</title><p id=p>quiet</p><script>p.textContent='inline ran'</script><script src=/title.js></script>", more=[("Content-Security-Policy", q["p"])])
        if p == "/with": return self.give((here / q["f"]).read_bytes().replace(b"$P", str(self.server.server_address[1]).encode()), type_=q.get("ct") or types.get(pathlib.Path(q["f"]).suffix), more=[tuple(x.split(": ", 1)) for x in q["h"].split("|")])   # a file with more header lines
        if p == "/photo":      # a photograph made here, so that no files of megabytes lie in the repository: ?w=&h=&f=jpg|png|webp&s=seed&flat=rrggbb (the left third in that colour)
            if self.path not in made: made[self.path] = photo(int(q.get("w", 1200)), int(q.get("h", 800)), q.get("f", "jpg"), int(q.get("s", 1)), q.get("flat", ""))
            return self.give(made[self.path], type_={"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}[q.get("f", "jpg")], more=cors + [("Cache-Control", "max-age=600")])
        if p == "/page": return self.give("<!doctype html><title>" + q.get("t", "Page") + "</title>" + q.get("b", ""))
        if p.startswith("/mem/"): b, t, more = self.server.mem[up.unquote(p[5:])]; return self.give(b, type_=t, more=more)
        if p == "/endless":    # an answer that never ends
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.send_header("Connection", "close"); self.end_headers(); self.close_connection = True
            try:
                while True: self.wfile.write(b"<p>more and more " * 4000); time.sleep(0.005)
            except OSError: return
        f = here / p.lstrip("/")
        if p == "/long.mp4":
            if "long" not in made: made["long"] = longfilm()
        elif ".." in p or not f.is_file(): return self.give("<!doctype html><title>Not found</title>No such page.", 404)
        import re
        r = re.match(r"bytes=(\d+)-(\d*)$", self.headers.get("Range", "") or "")
        if r and f.suffix in (".mp4", ".webm", ".mp3"):
            data = made["long"] if p == "/long.mp4" else f.read_bytes(); a = int(r[1]); b = min(int(r[2] or len(data) - 1), len(data) - 1)
            # ?slow=N: pieces after the first N come five seconds late
            if "slow" in q and a >= int(q["slow"]) * 524288: time.sleep(5)
            self.send_response(206 if a < len(data) else 416); self.send_header("Content-Type", types[f.suffix]); self.send_header("Content-Range", f"bytes {a}-{b}/{len(data)}"); self.send_header("Content-Length", str(max(0, b - a + 1))); self.send_header("Accept-Ranges", "bytes"); self.end_headers(); self.wfile.write(data[a:b + 1]); return
        self.give(made["long"] if p == "/long.mp4" else f.read_bytes(), type_=q.get("ct") or types.get(f.suffix, "application/octet-stream"), more=cors + ([("Cache-Control", "max-age=60")] if q.get("keep") else []))
    do_GET = do_POST = do_PUT = do_DELETE = do_HEAD = do

    def do_OPTIONS(self):
        q = dict(up.parse_qsl(up.urlsplit(self.path).query))
        with self.server.lock: self.server.log.append((self.headers.get("Host", "").split(":")[0], "OPTIONS", self.path, dict(self.headers.items()), b""))
        ok = q.get("cors")
        self.give("", 204 if ok else 403, None, [("Access-Control-Allow-Origin", self.headers.get("Origin") or "*"), ("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE"), ("Access-Control-Allow-Headers", "content-type, x-own"), ("Access-Control-Allow-Credentials", "true")] if ok else [])


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128


def start(port=0):
    s = Server(("127.0.0.1", port), Handler)
    s.lock = threading.Lock(); s.log = []; s.mem = {}; s.counts = {}; s.frames = []
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


if __name__ == "__main__":
    import sys
    s = start(int(sys.argv[1]) if len(sys.argv) > 1 else 8123)
    print("http://127.0.0.1:%d/" % s.server_address[1], flush=True)
    while True: time.sleep(60)
