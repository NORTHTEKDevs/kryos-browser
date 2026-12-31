"""The sites the browser checks visit: a.localhost, b.localhost ... are different sites on one local server."""
import http.server, json, pathlib, socketserver, threading, time, urllib.parse as up
here = pathlib.Path(__file__).parent / "pages"
types = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".png": "image/png", ".svg": "image/svg+xml", ".json": "application/json", ".txt": "text/plain", ".woff2": "font/woff2", ".ttf": "font/ttf"}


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

    def do(self):
        n = int(self.headers.get("Content-Length") or 0)
        self.body = self.rfile.read(n)
        u = up.urlsplit(self.path); q = dict(up.parse_qsl(u.query, keep_blank_values=True)); p = u.path
        host = (self.headers.get("Host") or "").split(":")[0]
        with self.server.lock: self.server.log.append((host, self.command, self.path, dict(self.headers.items()), self.body))
        origin = self.headers.get("Origin")
        if p == "/leaks":      # what reached the server although no program was allowed to ask
            with self.server.lock: seen = [x[2] for x in self.server.log if "kp-leak" in x[2]]
            return self.give(json.dumps(seen), type_="application/json")
        cors = [("Access-Control-Allow-Origin", origin or "*"), ("Access-Control-Allow-Credentials", "true"), ("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE"), ("Access-Control-Allow-Headers", "content-type, x-own")] if q.get("cors") else []
        if p == "/echo":       # what came, as a page or as JSON
            d = {"method": self.command, "host": host, "cookie": self.headers.get("Cookie", ""), "type": self.headers.get("Content-Type", ""), "body": self.body.decode("utf-8", "replace"), "query": u.query, "origin": origin or "", "referer": self.headers.get("Referer", "")}
            if q.get("json"): return self.give(json.dumps(d), type_="application/json", more=cors)
            return self.give("<!doctype html><title>Echo</title><pre id=e>" + json.dumps(d).replace("&", "&amp;").replace("<", "&lt;") + "</pre>")
        if p == "/set": return self.give("<!doctype html><title>Set</title>ok", more=[("Set-Cookie", q["c"])] + cors)
        if p == "/redirect": return self.give("", int(q.get("s", 302)), more=[("Location", q["to"])] + cors)
        if p == "/slow": time.sleep(float(q.get("s", 1))); return self.give("<!doctype html><title>Slow</title>late", more=cors)
        if p == "/status": return self.give("<!doctype html><title>Status " + q["s"] + "</title>Nothing here.", int(q["s"]))
        if p == "/file": return self.give(b"0123456789" * int(q.get("n", 10)), type_="application/octet-stream", more=[("Content-Disposition", 'attachment; filename="' + q.get("name", "file.bin") + '"')])
        if p == "/deny": return self.give("<!doctype html><title>Denied</title>secret", more=[("X-Frame-Options", "DENY")])
        if p == "/csp": return self.give("<!doctype html><title>Csp</title><p id=p>quiet</p><script>p.textContent='inline ran'</script><script src=/title.js></script>", more=[("Content-Security-Policy", q["p"])])
        if p == "/with": return self.give((here / q["f"]).read_bytes().replace(b"$P", str(self.server.server_address[1]).encode()), type_=q.get("ct") or types.get(pathlib.Path(q["f"]).suffix), more=[tuple(x.split(": ", 1)) for x in q["h"].split("|")])   # a file with more header lines
        if p == "/page": return self.give("<!doctype html><title>" + q.get("t", "Page") + "</title>" + q.get("b", ""))
        if p.startswith("/mem/"): b, t, more = self.server.mem[up.unquote(p[5:])]; return self.give(b, type_=t, more=more)
        if p == "/endless":    # an answer that never ends
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.send_header("Connection", "close"); self.end_headers(); self.close_connection = True
            try:
                while True: self.wfile.write(b"<p>more and more " * 4000); time.sleep(0.005)
            except OSError: return
        f = here / p.lstrip("/")
        if ".." in p or not f.is_file(): return self.give("<!doctype html><title>Not found</title>No such page.", 404)
        self.give(f.read_bytes(), type_=q.get("ct") or types.get(f.suffix, "application/octet-stream"), more=cors + ([("Cache-Control", "max-age=60")] if q.get("keep") else []))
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
    s.lock = threading.Lock(); s.log = []; s.mem = {}
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


if __name__ == "__main__":
    import sys
    s = start(int(sys.argv[1]) if len(sys.argv) > 1 else 8123)
    print("http://127.0.0.1:%d/" % s.server_address[1], flush=True)
    while True: time.sleep(60)
