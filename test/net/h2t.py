# HTTP/2 cases: the vectors of RFC 7541, the network layer against a server of our own (h2server.py),
# and damaged streams.
import hashlib, itertools, json, random, struct

import h2server as hs
from __main__ import run, ask, total, tmp

folders = itertools.count()


def server(**kw):
    d = tmp / ("h2-%d" % next(folders))
    d.mkdir()
    s = hs.Server(str(d), **kw)
    s.url = "https://localhost:%d" % s.port
    return s


def start(s, workers=8):
    return ["start\t\t%d" % workers, "root\t%s" % s.root.as_posix()]


def got(r, body, status=200):
    return r is not None and r.status == status and r.size == len(body) and r.sum == total(body) and not r.error


def h2only(s):
    return [c for c in s.conns if c["alpn"] == "h2"]


def bad(s):
    return [b for c in s.conns for b in c["bad"]]


# --- RFC 7541 appendix C -------------------------------------------------------

REQ = [[(":method", "GET"), (":scheme", "http"), (":path", "/"), (":authority", "www.example.com")]]
REQ.append(REQ[0] + [("cache-control", "no-cache")])
REQ.append([(":method", "GET"), (":scheme", "https"), (":path", "/index.html"), (":authority", "www.example.com"), ("custom-key", "custom-value")])
C3 = ["828684410f7777772e6578616d706c652e636f6d", "828684be58086e6f2d6361636865", "828785bf400a637573746f6d2d6b65790c637573746f6d2d76616c7565"]
C4 = ["828684418cf1e3c2e5f23a6ba0ab90f4ff", "828684be5886a8eb10649cbf", "828785bf408825a849e95ba97d7f8925a849e95bb8e8b4bf"]
D1 = "Mon, 21 Oct 2013 20:13:21 GMT"
D2 = "Mon, 21 Oct 2013 20:13:22 GMT"
LOC = "https://www.example.com"
COOKIE = "foo=ASDJKHQKBZXOQWEOPIUAXQWEOIU; max-age=3600; version=1"
RES = [[(":status", "302"), ("cache-control", "private"), ("date", D1), ("location", LOC)],
       [(":status", "307"), ("cache-control", "private"), ("date", D1), ("location", LOC)],
       [(":status", "200"), ("cache-control", "private"), ("date", D2), ("location", LOC), ("content-encoding", "gzip"), ("set-cookie", COOKIE)]]
C5 = ["4803333032580770726976617465611d4d6f6e2c203231204f637420323031332032303a31333a323120474d546e1768747470733a2f2f7777772e6578616d706c652e636f6d",
      "4803333037c1c0bf",
      "88c1611d4d6f6e2c203231204f637420323031332032303a31333a323220474d54c05a04677a69707738666f6f3d4153444a4b48514b425a584f5157454f50495541585157454f49553b206d61782d6167653d333630303b2076657273696f6e3d31"]
C6 = ["488264025885aec3771a4b6196d07abe941054d444a8200595040b8166e082a62d1bff6e919d29ad171863c78f0b97c8e9ae82ae43d3",
      "4883640effc1c0bf",
      "88c16196d07abe941054d444a8200595040b8166e084a62d1bffc05a839bd9ab77ad94e7821dd7f2e6c7b335dfdfcd5b3960d5af27087f3672c1ab270fb5291f9587316065c003ed4ee5b1063d5007"]


def vectors(d):
    lines = ["hpack\t4096\t" + "\t".join(C3), "hpack\t4096\t" + "\t".join(C4), "hpack\t256\t" + "\t".join(C5), "hpack\t256\t" + "\t".join(C6),
             # C.2: the forms of one literal
             "hpack\t4096\t400a637573746f6d2d6b65790d637573746f6d2d686561646572", "hpack\t4096\t040c2f73616d706c652f70617468",
             "hpack\t4096\t100870617373776f726406736563726574", "hpack\t4096\t82",
             # broken: index 0, an index past both tables, a number without end, a table size above ours, padding of zeros
             "hpack\t4096\t80", "hpack\t4096\tbe", "hpack\t4096\tffffffffffffffffffff", "hpack\t4096\t3fe21f", "hpack\t4096\t00818000",
             "hint\t5\t10", "hint\t5\t1337", "hint\t8\t42", "huff\twww.example.com", "huff\tno-cache", "huff\t" + "".join(chr(c) for c in range(33, 127)),
             "henc\t:method\tGET\t:path\t/x\tauthorization\tsecret"]
    x = run(d, lines)
    k = [l.rstrip("\r").split("\t") for l in x["raw"] if l[:2] == "K\t"]
    i_ = [l.split()[1:] for l in x["raw"] if l[:2] == "I\t"]
    h_ = [l.split() for l in x["raw"] if l[:2] == "H\t"]
    e_ = [l.split() for l in x["raw"] if l[:2] == "E\t"]

    def lines_of(row):
        return [tuple(p.split(": ", 1)) for p in row[4].split("|")]

    out = [("driver finished", x["code"] == 0 and len(k) == 21, (x["err"], x["raw"][-6:]))]
    if len(k) != 21:
        return out
    for at, name, want, sizes in [(0, "C.3 requests", REQ, [57, 110, 164]), (3, "C.4 requests with Huffman", REQ, [57, 110, 164]),
                                  (6, "C.5 responses, table of 256", RES, [222, 222, 215]), (9, "C.6 responses with Huffman", RES, [222, 222, 215])]:
        rows = k[at:at + 3]
        out.append((name, [r[1] for r in rows] == ["0"] * 3 and [lines_of(r) for r in rows] == want and [int(r[2]) for r in rows] == sizes, rows))
    two = [(r[1], r[4], r[2]) for r in k[12:16]]
    out.append(("C.2 literal forms", two == [("0", "custom-key: custom-header", "55"), ("0", ":path: /sample/path", "0"), ("0", "password: secret", "0"), ("0", ":method: GET", "0")], two))
    out.append(("broken blocks are refused", all(r[1] != "0" for r in k[16:21]), k[16:21]))
    out.append(("C.1 numbers", i_ == [["0a", "10"], ["1f9a0a", "1337"], ["2a", "42"]], i_))
    out.append(("Huffman", len(h_) == 3 and h_[0][1] == "f1e3c2e5f23a6ba0ab90f4ff" and h_[1][1] == "a8eb10649cbf" and all(h[2] == "1" for h in h_), h_))
    dec = hs.Decoder().read(bytes.fromhex(e_[0][1])) if e_ else []
    out.append(("our encoder is read by another decoder; secrets are never indexed", dec == [(":method", "GET"), (":path", "/x"), ("authorization", "secret")] and "1f08" in e_[0][1], (dec, e_)))
    return out


# --- against the server --------------------------------------------------------

def many(d):
    s = server()
    lines = start(s, 24) + [ask(s.url + "/n?i=%d" % i, kind=4, top=s.url + "/") for i in range(150)] + ["run"]
    lines += [ask(s.url + "/n?i=later", kind=6, top=s.url + "/"), "run", "end"]
    x = run(d, lines)
    r = x["R"]
    out = [("driver finished", x["code"] == 0, (x["err"], x["raw"][-5:]))]
    out.append(("151 answers over h2", all(got(r.get(i + 1), b"h2 /n?i=%d" % i) and r[i + 1].proto == "h2" for i in range(150)) and got(r.get(151), b"h2 /n?i=later"), (len(r), list(r.values())[:3])))
    out.append(("one connection to the site", len(s.conns) == 1 and len(s.conns[0]["requests"]) == 151, [(c["alpn"], len(c["requests"])) for c in s.conns]))
    first = s.conns[0]["requests"][1:101]
    out.append(("many at once: streams numbered in order", [q["stream"] for q in s.conns[0]["requests"]] == list(range(1, 303, 2)), first[:3]))
    out.append(("we greet with no push and a wide window", s.conns[0].get("settings", {}).get(2) == 0 and s.conns[0]["settings"].get(4, 0) >= 1 << 20, s.conns[0].get("settings")))
    out.append(("the server saw nothing against the rules", not bad(s), bad(s)))
    return out


def priorities(d):
    s = server()
    kinds = [4, 5, 3, 2, 1, 0]
    lines = start(s) + [ask(s.url + "/first", kind=0)]
    lines += [ask(s.url + "/n?k=%d" % k, kind=k, top="" if k == 0 else s.url + "/") for k in kinds] + ["run", "end"]
    x = run(d, lines)
    q = s.conns[0]["requests"] if s.conns else []
    said = {q_["path"]: q_["headers"].get("priority") for q_ in q}
    want = {"/n?k=0": "u=0, i", "/n?k=1": "u=1, i", "/n?k=2": "u=1", "/n?k=3": "u=2", "/n?k=5": "u=3", "/n?k=4": "u=5, i"}
    order = [q_["path"][-1] for q_ in q[1:]]
    return [("all answered", len(x["R"]) == 7 and all(r.status == 200 for r in x["R"].values()), x["R"]),
            ("the priority header says what it is", all(said.get(p) == v for p, v in want.items()), said),
            ("the important ones are asked first", order == ["0", "1", "2", "3", "5", "4"], order)]


def volume(d):
    s = server()
    s.settings = {3: 100, 4: 16384}
    size = 3000000
    body = "0123456789abcdef" * 40000
    lines = start(s) + [ask(s.url + "/first"), "run"]
    lines += [ask(s.url + "/big?size=%d" % size, kind=6, top=s.url + "/") for _ in range(8)] + ["run"]
    lines += [ask(s.url + "/echo", method="POST", body=body, kind=6, top=s.url + "/"), ask(s.url + "/echo", method="PUT", body="abc", kind=6, top=s.url + "/"), "run",
              ask(s.url + "/huge"), "run", ask(s.url + "/nolength?size=70000"), ask(s.url + "/gzip?size=100000"), "run", "end"]
    x = run(d, lines, timeout=120)
    r = x["R"]
    want = hs.pattern(size)
    out = [("24 MB down in eight streams (more than the connection window)", all(got(r.get(i), want) for i in range(2, 10)), [r.get(i) for i in range(2, 4)])]
    e = json.loads(r[10].body) if 10 in r and r[10].status == 200 else {}
    out.append(("640 KB up through a window of 16 KB", e.get("body") == len(body) and e.get("sha") == hashlib.sha256(body.encode()).hexdigest() and e["headers"].get("content-length") == str(len(body)), e or r.get(10)))
    e2 = json.loads(r[11].body) if 11 in r and r[11].status == 200 else {}
    out.append(("a PUT beside it", e2.get("body") == 3 and e2.get("method") == "PUT", e2 or r.get(11)))
    out.append(("too large is refused", r.get(12) is not None and r[12].status == 0 and "too large" in r[12].error, r.get(12)))
    out.append(("no length stated", got(r.get(13), hs.pattern(70000)), r.get(13)))
    out.append(("gzip", got(r.get(14), hs.pattern(100000)), r.get(14)))
    out.append(("one connection, windows kept", len(s.conns) == 1 and not bad(s), (len(s.conns), bad(s))))
    return out


def shapes(d):
    s = server()
    lines = start(s) + [ask(s.url + "/" + p) for p in ("early", "trailers", "continued", "padded")] + ["run"]
    lines += [ask(s.url + "/n", method="HEAD"), ask(s.url + "/redirect?to=/n%3Fafter"), "run", ask(s.url + "/cookie"), "run", ask(s.url + "/cookie"), "run", "end"]
    x = run(d, lines)
    r = x["R"]
    out = [("1xx skipped", got(r.get(1), b"after early"), r.get(1)),
           ("trailers", got(r.get(2), b"with trailers") and "x-checksum" not in r[2].headers, r.get(2)),
           ("CONTINUATION", got(r.get(3), b"continued") and len(r[3].headers.get("x-long", "")) == 600, r.get(3)),
           ("padding and old priority", got(r.get(4), b"padded"), r.get(4)),
           ("HEAD", r.get(5) is not None and r[5].status == 200 and r[5].size == 0, r.get(5)),
           ("redirect", r.get(6) is not None and r[6].status == 200 and r[6].body.startswith(b"h2 /n") and "r" in r[6].flags, r.get(6)),
           ("cookies go and come", r.get(7) is not None and r.get(8) is not None and r[7].body == b"" and b"a=1" in r[8].body and b"b=2" in r[8].body, (r.get(7), r.get(8))),
           ("one connection", len(s.conns) == 1 and not bad(s), (len(s.conns), bad(s)))]
    return out


def pieces(d):
    s = server()

    def flagged(u):
        return ask(u, kind=6, top=s.url + "/") + "\t1"

    text = b"".join(b"data: %d\n\n" % i for i in range(20))
    lines = start(s) + [flagged(s.url + "/pieces?n=20&ms=10"), "run", "ack\t2", flagged(s.url + "/big?size=6000000"), "run", "ack\t1", flagged(s.url + "/big?size=5000000"), "run"]
    # nobody takes the pieces: the stream stands still at its window while others go on; then it is stopped
    lines += ["ack\t0", flagged(s.url + "/big?size=20000000"), "sleep\t800", ask(s.url + "/n?beside", kind=6, top=s.url + "/"), "sleep\t500", "stop\t4", "run", "sleep\t300", "end"]
    x = run(d, lines, timeout=90)
    parts = [l.split("\t") for l in x["raw"] if l.startswith("S\t")]

    def sizes(i):
        return sum(int(p[4]) for p in parts if p[1] == str(i) and p[2] == "2")

    r = x["R"]
    out = [("an event stream comes piece by piece", sizes(1) == len(text) and len([p for p in parts if p[1] == "1" and p[2] == "2"]) > 3 and [p[2] for p in parts if p[1] == "1"][-1:] == ["3"], (sizes(1), parts[:4])),
           ("6 MB with no limit", sizes(2) == 6000000, sizes(2)),
           ("5 MB acked as used", sizes(3) == 5000000, sizes(3)),
           ("an untaken stream holds at its window", 1500000 < sizes(4) <= 2200000, sizes(4)),
           ("others go on beside it", got(r.get(5), b"h2 /n?beside"), r.get(5)),
           ("stop is a stream reset, the connection stays", r.get(4) is not None and "Stopped" in r[4].error and len(s.conns) == 1 and s.conns[0]["rst"] == [[7, 8]], (r.get(4), [c["rst"] for c in s.conns], len(s.conns)))]
    return out


def cancel(d):
    s = server()
    x = run(d, start(s) + [ask(s.url + "/never"), "sleep\t700", "stop\t1", "run", ask(s.url + "/n?next"), "run", "end", "sleep\t500"])
    return [("stopped", x["R"].get(1) is not None and "Stopped" in x["R"][1].error, x["R"]),
            ("RST_STREAM with CANCEL, then the same connection", got(x["R"].get(2), b"h2 /n?next") and len(s.conns) == 1 and s.conns[0]["rst"] == [[1, 8]], (len(s.conns), [c["rst"] for c in s.conns])),
            ("GOAWAY when the browser closes", s.conns and s.conns[0]["goaway"] == 0, s.conns and s.conns[0]["goaway"])]


def retries(d):
    out = []

    def one(path, method="GET", warm=True, pause=0):
        s = server()
        lines = start(s) + ([ask(s.url + "/n?warm"), "run"] if warm else []) + [ask(s.url + path, method=method), "run", "sleep\t%d" % pause, ask(s.url + "/n?then"), "run", "end"]
        x = run(d, lines)
        n = 2 if warm else 1
        return s, x["R"].get(n), x["R"].get(n + 1)

    for name, path, method, body in [("GOAWAY before it was looked at: asked again", "/goaway", "GET", b"after goaway"), ("a POST too, when GOAWAY says it was not looked at", "/goaway", "POST", b"after goaway"),
                                     ("the last one before GOAWAY is answered", "/goaway-late", "GET", b"last one"), ("REFUSED_STREAM: asked again", "/refuse", "POST", b"taken"),
                                     ("a closed connection: a GET is asked again", "/die", "GET", b"second time")]:
        s, a, b = one(path, method)
        out.append((name, got(a, body) and got(b, b"h2 /n?then") and not bad(s), (a, b, bad(s))))
    s, a, b = one("/die", "POST")
    out.append(("a POST is not sent twice", a is not None and a.status == 0 and got(b, b"h2 /n?then") and sum(1 for c in s.conns for q in c["requests"] if q["path"] == "/die") == 1, (a, b)))
    s, a, b = one("/reset")
    out.append(("a reset stream fails alone", a is not None and a.status == 0 and got(b, b"h2 /n?then") and len(s.conns) == 1, (a, b, len(s.conns))))
    s, a, b = one("/half")
    out.append(("a cut answer is incomplete", a is not None and a.status == 0 and "incomplete" in a.error and got(b, b"h2 /n?then"), (a, b)))
    s, a, b = one("/close-after", pause=700)
    out.append(("a connection closed after an answer: a new one", got(a, b"closing") and got(b, b"h2 /n?then") and len(s.conns) == 2, (a, b, len(s.conns))))
    return out


def rules(d):
    out = []
    for what, code in [("frame", 6), ("continuations", 11), ("pings", 11), ("headers", 11), ("window", 3), ("idle", 1), ("push", 1)]:
        s = server()
        x = run(d, start(s) + [ask(s.url + "/bad?what=" + what), "run", ask(s.url + "/n?then"), "run", "sleep\t200", "end"])
        a, b = x["R"].get(1), x["R"].get(2)
        said = s.conns[0]["goaway"] if s.conns else None
        # the code is read by the server if it has not closed first
        said = None
        for c in s.conns[:1]:
            said = c["goaway"]
        ok = a is not None and a.status == 0 and got(b, b"h2 /n?then")
        out.append(("against the rules (%s): ends, the next one works" % what, ok, (a, b, said)))
        out.append(("  and says code %d" % code, said == code, said))
    return out


def fallback(d):
    s = server(alpn=("http/1.1",))
    lines = start(s, 24) + [ask(s.url + "/n?i=%d" % i, kind=4, top=s.url + "/") for i in range(60)] + ["run", "end"]
    x = run(d, lines)
    r = x["R"]
    out = [("a server without h2 is asked over HTTP/1.1", all(got(r.get(i + 1), b"h1 /n?i=%d" % i) and r[i + 1].proto == "http/1.1" for i in range(60)), (len(r), list(r.values())[:2])),
           ("over up to 6 connections", 1 < len(s.conns) <= 6 and all(c["alpn"] == "http/1.1" for c in s.conns), len(s.conns))]
    s = server()
    x = run(d, start(s) + [ask(s.url + "/n?down", kind=7, file=(tmp / "h2down.bin").as_posix()), "run", "end"])
    out.append(("a download goes over HTTP/1.1", x["R"].get(1) is not None and x["R"][1].status == 200 and [c["alpn"] for c in s.conns] == ["http/1.1"], (x["R"], [c["alpn"] for c in s.conns])))
    return out


# --- damaged streams -----------------------------------------------------------

def good_stream(rnd):
    enc = hs.Encoder()
    out = [hs.frame(hs.SETTINGS, 0, 0, struct.pack(">HI", 3, 100))]
    for sid in rnd.sample([1, 3, 5], 3):
        body = bytes(rnd.randrange(256) for _ in range(rnd.randrange(300)))
        head = enc.block([(":status", rnd.choice([200, 204, 301, 404])), ("content-type", "text/x"), ("x-a", "b" * rnd.randrange(200))])
        if rnd.random() < 0.2:
            out.append(hs.frame(hs.HEADERS, hs.END_HEADERS, sid, enc.block([(":status", 103), ("link", "</x>")])))
        if rnd.random() < 0.3:
            cut = rnd.randrange(1, len(head))
            out += [hs.frame(hs.HEADERS, 0, sid, head[:cut]), hs.frame(hs.CONT, hs.END_HEADERS, sid, head[cut:])]
        else:
            out.append(hs.frame(hs.HEADERS, hs.END_HEADERS, sid, head))
        out.append(rnd.choice([hs.frame(hs.PING, 0, 0, b"abcdefgh"), hs.frame(hs.WINDOW, 0, 0, struct.pack(">I", 1000)), hs.frame(hs.WINDOW, 0, sid, struct.pack(">I", 5000))]))
        out.append(hs.frame(hs.DATA, hs.END_STREAM, sid, body))
    out.append(hs.frame(hs.GOAWAY, 0, 0, struct.pack(">II", 5, 0)))
    return out


def damage(rnd, frames):
    frames = list(frames)
    for _ in range(rnd.choice([1, 1, 1, 2, 3, 6])):
        kind = rnd.randrange(8)
        i = rnd.randrange(len(frames))
        if kind == 0:
            b = bytearray(b"".join(frames))
            for _ in range(rnd.choice([1, 2, 5, 40])):
                b[rnd.randrange(len(b))] = rnd.randrange(256)
            frames = [bytes(b)]
        elif kind == 1:
            frames.insert(rnd.randrange(len(frames) + 1), frames[i])
        elif kind == 2 and len(frames) > 1:
            del frames[i]
        elif kind == 3:
            rnd.shuffle(frames)
        elif kind == 4:
            frames[i] = frames[i][:rnd.randrange(len(frames[i]) + 1)]
        elif kind == 5:
            frames.insert(i, hs.frame(rnd.randrange(12), rnd.randrange(256), rnd.choice([0, 1, 2, 3, 7, 101, 0x7fffffff]), bytes(rnd.randrange(256) for _ in range(rnd.choice([0, 1, 4, 5, 6, 8, 9, 30])))))
        elif kind == 6:
            f = frames[i]
            if len(f) > 9:
                body = bytes(rnd.randrange(256) for _ in range(len(f) - 9))
                frames[i] = f[:9] + body
        else:
            f = bytearray(frames[i])
            if len(f) >= 9:
                f[rnd.randrange(3, 9)] ^= 1 << rnd.randrange(8)
                frames[i] = bytes(f)
    return b"".join(frames)


def damaged_h2(d):
    rnd = random.Random(9113)
    streams = [b"".join(good_stream(rnd)) for _ in range(20)]
    damaged = [damage(rnd, good_stream(rnd)) for _ in range(1500)]
    # floods, each to end with ENHANCE_YOUR_CALM
    settings = hs.frame(hs.SETTINGS, 0, 0)
    head = hs.Encoder().block([(":status", 200)])
    floods = [settings + hs.frame(hs.PING, 0, 0, b"x" * 8) * 1500, settings + hs.frame(hs.SETTINGS, 0, 0) * 1500,
              settings + b"".join(hs.frame(hs.RST, 0, 1, struct.pack(">I", 8)) for _ in range(1500)),
              settings + hs.frame(hs.HEADERS, hs.END_HEADERS, 1, head) + hs.frame(hs.DATA, 0, 1, b"") * 1500,
              settings + hs.frame(hs.HEADERS, 0, 1, head) + hs.frame(hs.CONT, 0, 1, b"") * 80,
              settings + hs.frame(hs.HEADERS, hs.END_HEADERS, 1, hs.Encoder().block([(":status", 200), ("x", "y" * 900)]) + b"\xbe" * 15000)]
    all_ = streams + floods + damaged
    f = tmp / "h2feed.txt"
    f.write_text("".join((x.hex() or "00") + "\n" for x in all_), newline="\n")
    x = run(d, ["feed\t" + f.as_posix()], timeout=300)
    rows = [l.rstrip("\r").split("\t") for l in x["raw"] if l.startswith("F\t")]
    out = [("%d streams, the machine always returns" % len(all_), x["code"] == 0 and len(rows) == len(all_), (len(rows), x["err"]))]
    if len(rows) != len(all_):
        return out
    good = rows[:20]
    out.append(("20 sound streams pass: three answers each", all(r[2] == "0" and r[3] == "0" and r[5].count("1:") >= 3 for r in good), good[:1]))
    fl = [(r[2], r[3]) for r in rows[20:26]]
    out.append(("floods end with ENHANCE_YOUR_CALM", fl == [("1", "11")] * 6, fl))
    hurt = rows[26:]
    codes = {int(r[3]) for r in hurt}
    out.append(("damaged ones end with a proper code", codes <= {0, 1, 3, 5, 6, 9, 11} and len(codes) >= 5, sorted(codes)))

    def goaway_said(r):
        b, at, last = bytes.fromhex(r[6] if len(r) > 6 else ""), 0, None
        while at + 9 <= len(b):
            n = int.from_bytes(b[at:at + 3], "big")
            if b[at + 3] == hs.GOAWAY:
                last = int.from_bytes(b[at + 13:at + 17], "big")
            at += 9 + n
        return last

    wrong = [(r[1], r[2], r[3], goaway_said(r)) for r in hurt if r[2] == "1" and goaway_said(r) != int(r[3])]
    out.append(("a dead connection says why in GOAWAY", not wrong, wrong[:3]))
    return out


ALL = [vectors, many, priorities, volume, shapes, pieces, cancel, retries, rules, fallback, damaged_h2]
