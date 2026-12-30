# A local HTTP server with odd behaviour. Behaviour is chosen by the path.
import socket, threading, time, gzip, zlib, random, urllib.parse as up
import brotli

TEXT = b"".join(b"line %d of a page that packs well\n" % i for i in range(300))
BIG = bytes((i * 7 + i // 251) % 256 for i in range(400000))


def resp(body=b"", status="200 OK", headers=(), length=True):
    h = ["HTTP/1.1 " + status] + list(headers)
    if length:
        h.append("Content-Length: %d" % len(body))
    return ("\r\n".join(h) + "\r\n\r\n").encode("latin1") + body


def chunked(body, sizes=(1, 7, 100, 5000)):
    out, i, k = b"", 0, 0
    while i < len(body):
        n = sizes[k % len(sizes)]
        part = body[i:i + n]
        out += b"%X;name=\"v\"\r\n" % len(part) + part + b"\r\n"
        i += n
        k += 1
    return out + b"0\r\nX-Trailer: yes\r\n\r\n"


def mutate(seed):
    r = random.Random(seed)
    base = resp(chunked(gzip.compress(TEXT[:500])), headers=["Transfer-Encoding: chunked", "Content-Encoding: gzip", "Set-Cookie: a=b; Max-Age=5", "Cache-Control: max-age=60", "Vary: Accept"], length=False)
    if seed % 3 == 1:
        base = resp(brotli.compress(TEXT[:500]), headers=["Content-Encoding: br", "Date: Tue, 29 Dec 2026 10:00:00 GMT"])
    if seed % 3 == 2:
        base = resp(zlib.compress(TEXT[:500]), "301 Moved", headers=["Content-Encoding: deflate", "Location: /plain"])
    b = bytearray(base)
    kind = seed % 4
    if kind == 0:
        b = b[:r.randrange(len(b))]
    elif kind == 1:
        for _ in range(r.randrange(1, 8)):
            b[r.randrange(len(b))] = r.randrange(256)
    elif kind == 2:
        i = r.randrange(len(b))
        b[i:i] = r.choice([b"9" * 40, b"\r\n" * 3, b"\x00" * 50, b"ffffffffffffffffff\r\n", bytes(r.randrange(256) for _ in range(30))])
    else:
        head = b.index(b"\r\n\r\n") + 4
        for _ in range(r.randrange(1, 20)):
            b[r.randrange(head, len(b))] ^= 1 << r.randrange(8)
    return bytes(b)


class Server:
    def __init__(self):
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(256)
        self.port = self.sock.getsockname()[1]
        self.log = []          # (path, method, headers, body, connection number)
        self.hits = {}
        self.lock = threading.Lock()
        self.conns = 0
        self.open = 0
        self.most = 0
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while True:
            c, _ = self.sock.accept()
            with self.lock:
                self.conns += 1
                n = self.conns
            threading.Thread(target=self.serve, args=(c, n), daemon=True).start()

    def serve(self, c, n):
        buf = b""
        served = 0
        try:
            while True:
                while b"\r\n\r\n" not in buf:
                    d = c.recv(65536)
                    if not d:
                        return
                    buf += d
                    if buf[:1] == b"\x16":     # someone tries TLS
                        return
                head, buf = buf.split(b"\r\n\r\n", 1)
                lines = head.decode("latin1").split("\r\n")
                method, target, _ = lines[0].split(" ", 2)
                headers = {}
                for l in lines[1:]:
                    k, v = l.split(":", 1)
                    headers[k.lower()] = v.strip()
                size = int(headers.get("content-length", 0))
                while len(buf) < size:
                    d = c.recv(65536)
                    if not d:
                        return
                    buf += d
                body, buf = buf[:size], buf[size:]
                u = up.urlsplit(target)
                q = dict(up.parse_qsl(u.query, keep_blank_values=True))
                with self.lock:
                    self.log.append((target, method, headers, body, n))
                    self.hits[u.path] = self.hits.get(u.path, 0) + 1
                    hit = self.hits[u.path]
                    self.open += 1
                    self.most = max(self.most, self.open)
                try:
                    keep = self.answer(c, n, served, method, u.path, q, headers, body, hit)
                finally:
                    with self.lock:
                        self.open -= 1
                served += 1
                if not keep:
                    return
        except (OSError, ValueError):
            pass
        finally:
            c.close()

    def answer(self, c, n, served, method, path, q, headers, body, hit):
        send = c.sendall
        if path == "/plain":
            send(resp(b"hello", headers=["Content-Type: text/plain"]))
        elif path == "/echo":
            out = method + "\n" + "".join("%s: %s\n" % kv for kv in headers.items())
            send(resp(out.encode("latin1") + b"\n" + body))
        elif path == "/conn":
            send(resp(b"%d" % n))
        elif path == "/chunk":
            send(resp(chunked(TEXT), headers=["Transfer-Encoding: chunked"], length=False))
        elif path == "/1xx":
            send(b"HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 103 Early Hints\r\nLink: </x>\r\n\r\n")
            send(resp(b"after"))
        elif path == "/close":
            send(resp(TEXT, headers=["Connection: close"], length=False))
            return False
        elif path == "/old":
            send(b"HTTP/1.0 200 OK\r\n\r\nancient")
            return False
        elif path == "/lf":
            send(b"HTTP/1.1 200 OK\nContent-Length: 2\n\nlf")
        elif path == "/cut":
            send(b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\n" + b"x" * 50)
            return False
        elif path == "/cutchunk":
            send(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n10\r\nabc")
            return False
        elif path == "/long":
            send(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\n0123456789")
        elif path == "/badlen":
            send(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\nContent-Length: 6\r\n\r\n012345")
        elif path == "/gzip":
            send(resp(gzip.compress(TEXT), headers=["Content-Encoding: gzip"]))
        elif path == "/deflate":
            send(resp(zlib.compress(TEXT), headers=["Content-Encoding: deflate"]))
        elif path == "/rawdeflate":
            z = zlib.compressobj(wbits=-15)
            send(resp(z.compress(TEXT) + z.flush(), headers=["Content-Encoding: deflate"]))
        elif path == "/br":
            send(resp(brotli.compress(TEXT), headers=["Content-Encoding: br"]))
        elif path == "/brword":
            words = (b"<!DOCTYPE html><html><head><meta charset=\"utf-8\"><title>The information and the government of the United States</title></head><body>") * 3
            send(resp(brotli.compress(words, mode=brotli.MODE_TEXT, quality=11), headers=["Content-Encoding: br"]))
        elif path == "/brchunk":
            send(resp(chunked(brotli.compress(BIG, quality=4)), headers=["Content-Encoding: br", "Transfer-Encoding: chunked"], length=False))
        elif path == "/two":
            send(resp(brotli.compress(gzip.compress(TEXT)), headers=["Content-Encoding: gzip, br"]))
        elif path == "/gzcut":
            send(resp(gzip.compress(TEXT)[:-20], headers=["Content-Encoding: gzip"]))
        elif path == "/brcut":
            send(resp(brotli.compress(TEXT)[:-20], headers=["Content-Encoding: br"]))
        elif path == "/unknown":
            send(resp(b"????", headers=["Content-Encoding: zstd"]))
        elif path == "/bomb":
            z = zlib.compressobj(9, wbits=31)
            out = b"".join(z.compress(bytes(1 << 20)) for _ in range(120)) + z.flush()
            send(resp(out, headers=["Content-Encoding: gzip"]))
        elif path == "/liar":
            out = gzip.compress(bytes(3000000))[:-4] + (10).to_bytes(4, "little")
            send(resp(out, headers=["Content-Encoding: gzip"]))
        elif path == "/huge":
            send(b"HTTP/1.1 200 OK\r\nContent-Length: 999999999999\r\n\r\nx")
        elif path == "/bighead":
            send(b"HTTP/1.1 200 OK\r\n" + b"X-Pad: " + b"a" * 300000 + b"\r\nContent-Length: 0\r\n\r\n")
        elif path == "/manyhead":
            send(resp(b"ok", headers=["X-%d: v" % i for i in range(1500)]))
        elif path == "/garbage":
            send(b"SSH-2.0-nonsense\r\n\r\n")
            return False
        elif path == "/nothing":
            return False
        elif path == "/hang":
            time.sleep(8)
            return False
        elif path == "/stall":
            send(b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\nhalf")
            time.sleep(8)
            return False
        elif path == "/slow":
            time.sleep(float(q.get("s", "0.2")))
            send(resp(b"slow " + q.get("i", "").encode()))
        elif path == "/n":
            send(resp(b"n=" + q["i"].encode()))
        elif path == "/dropafter":
            # says keep-alive, then closes
            send(resp(b"%d" % n))
            return False
        elif path == "/diesecond":
            # a kept connection that dies when the next request arrives
            if served > 0:
                return False
            send(resp(b"%d" % n))
        elif path == "/die":
            if served > 0:
                return False
            send(resp(b"fresh"))
        elif path == "/redir":
            send(resp(b"moved", q.get("code", "302") + " Moved", ["Location: " + q["to"]]))
        elif path == "/loop":
            send(resp(b"", "302 Found", ["Location: /loop"]))
        elif path.startswith("/hop/"):
            k = int(path[5:])
            send(resp(b"end") if k == 0 else resp(b"", "302 Found", ["Location: /hop/%d" % (k - 1)]))
        elif path == "/set":
            send(resp(b"set", headers=["Set-Cookie: " + v for v in q["c"].split("|")]))
        elif path == "/setredir":
            send(resp(b"", "302 Found", ["Set-Cookie: " + q["c"], "Location: /echo"]))
        elif path.startswith("/cache/"):
            self.cached(c, path[7:], q, headers, hit, method)
        elif path == "/range":
            tag = '"v1"'
            start = 0
            if headers.get("range", "").startswith("bytes=") and headers.get("if-range") == tag:
                start = int(headers["range"][6:].split("-")[0])
            if start:
                send(resp(BIG[start:], "206 Partial Content", ["ETag: " + tag, "Content-Range: bytes %d-%d/%d" % (start, len(BIG) - 1, len(BIG))]))
            elif q.get("cut") and hit == 1:
                send(b"HTTP/1.1 200 OK\r\nETag: \"v1\"\r\nContent-Length: %d\r\n\r\n" % len(BIG) + BIG[:150000])
                return False
            else:
                send(resp(BIG, headers=["ETag: " + tag]))
        elif path == "/drip":
            send(b"HTTP/1.1 200 OK\r\nContent-Length: 100000\r\n\r\n" + b"d" * 50000)
            time.sleep(1.0)
            send(b"d" * 50000)
        elif path == "/fuzz":
            send(mutate(int(q["i"])))
            return False
        else:
            send(resp(b"no such page", "404 Not Found"))
        return True

    def cached(self, c, name, q, headers, hit, method):
        send = c.sendall
        body = b"%s %d" % (name.encode(), hit)
        date = time.strftime("%a, %d %b %Y %H:%M:%S GMT", time.gmtime())
        h = ["Date: " + date]
        if method != "GET":
            send(resp(b"posted"))
            return
        if name == "fresh" or name == "vary" or name == "post" or name == "disk" or name.startswith("many"):
            h.append("Cache-Control: max-age=600")
            if name == "vary":
                h.append("Vary: X-Kind")
        elif name == "nostore":
            h.append("Cache-Control: no-store, max-age=600")
        elif name == "nothing":
            pass
        elif name == "expired":
            h.append("Expires: Thu, 01 Jan 1970 00:00:00 GMT")
        elif name == "expires":
            h.append("Expires: " + time.strftime("%a, %d %b %Y %H:%M:%S GMT", time.gmtime(time.time() + 600)))
        elif name == "heuristic":
            h.append("Last-Modified: Mon, 01 Jan 2024 00:00:00 GMT")
        elif name == "etag":
            h += ["Cache-Control: no-cache", "ETag: \"abc\"", "X-Round: %d" % hit]
            if headers.get("if-none-match") == "\"abc\"":
                send(resp(b"", "304 Not Modified", h, length=False))
                return
        elif name == "lastmod":
            h += ["Cache-Control: max-age=0", "Last-Modified: Mon, 01 Jan 2024 00:00:00 GMT"]
            if headers.get("if-modified-since"):
                send(resp(b"", "304 Not Modified", h, length=False))
                return
        elif name == "moved":
            send(resp(b"", "301 Moved", h + ["Location: /cache/fresh"]))
            return
        elif name == "aged":
            h += ["Cache-Control: max-age=600", "Age: 700"]
        send(resp(body, headers=h))
