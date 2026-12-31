import json, pathlib, random, re, subprocess, time, gzip, zlib, tempfile
from server import Server, TEXT, BIG
from __main__ import run, ask, total, tmp, here


def same(r, body, status=200):
    return r is not None and r.status == status and r.size == len(body) and r.sum == total(body) and not r.error


def basics(d):
    s = Server()
    u = "http://127.0.0.1:%d" % s.port
    names = ["plain", "chunk", "1xx", "close", "old", "lf", "gzip", "deflate", "rawdeflate", "br", "brword", "brchunk", "two", "long", "manyhead",
             "cut", "cutchunk", "badlen", "gzcut", "brcut", "unknown", "bomb", "liar", "huge", "bighead", "garbage", "nothing"]
    lines = ["start\t\t8"] + [ask(u + "/" + n) for n in names]
    lines += [ask(u + "/echo?a=1#frag", method="post", body="x=1&y=2", headers="Content-Type|text/plain|Cookie|no|X-Mine|yes|Host|evil|Bad|a\rb"),
              ask(u + "/plain", method="HEAD"), ask("ftp://x/y"), ask("http://no-such-host.invalid/"), ask(u + "/plain", method="TRACE"),
              ask("http://127.0.0.1:1/")]
    lines += ["run", "end"]
    x = run(d, lines)
    r = {n: x["R"].get(i + 1) for i, n in enumerate(names)}
    out = [("driver finished", x["code"] == 0, x["err"] + str(x["raw"][-5:]))]
    out += [("plain", same(r["plain"], b"hello") and r["plain"].headers.get("content-type") == "text/plain", r["plain"])]
    for n in ("chunk", "close", "gzip", "deflate", "rawdeflate", "br", "two"):
        out.append((n, same(r[n], TEXT), r[n]))
    out.append(("brotli with dictionary words", r["brword"].status == 200 and r["brword"].body.count(b"information and the government") == 3, r["brword"]))
    out.append(("brotli 400 KB in pieces", same(r["brchunk"], BIG), r["brchunk"]))
    out.append(("100 and 103 skipped", same(r["1xx"], b"after"), r["1xx"]))
    out.append(("HTTP/1.0 until close", same(r["old"], b"ancient"), r["old"]))
    out.append(("bare line ends", same(r["lf"], b"lf"), r["lf"]))
    out.append(("more than stated is cut off", same(r["long"], b"01234"), r["long"]))
    for n, word in [("manyhead", "no sense"), ("cut", "incomplete"), ("cutchunk", "incomplete"), ("badlen", "no sense"), ("gzcut", "cannot read"), ("brcut", "cannot read"),
                    ("unknown", "cannot read"), ("bomb", "too large"), ("liar", ""), ("huge", "too large"), ("bighead", "too large to read"), ("garbage", "no sense"), ("nothing", "without answering")]:
        out.append(("refused: " + n, r[n] is not None and r[n].status == 0 and r[n].error.endswith(".") and word in r[n].error, r[n]))
    k = len(names)
    e = x["R"].get(k + 1)
    body = e.body.decode("latin1") if e else ""
    want = ["POST\n", "host: 127.0.0.1:%d" % s.port, "user-agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Kryos/1.0", "accept-encoding: gzip, deflate, br", "accept-language: en-US,en;q=0.9",
            "sec-gpc: 1", "content-length: 7", "content-type: text/plain", "x-mine: yes", "upgrade-insecure-requests: 1", "sec-fetch-mode: navigate", "\n\nx=1&y=2"]
    out.append(("request headers and body", all(w in body for w in want) and "cookie" not in body and "evil" not in body and "bad:" not in body and e.url.endswith("#frag"), body))
    out.append(("HEAD has no body", x["R"].get(k + 2) is not None and x["R"][k + 2].status == 200 and x["R"][k + 2].size == 0, x["R"].get(k + 2)))
    for i, word in [(3, "not a web address"), (4, "was not found"), (5, "not allowed"), (6, "cannot be reached")]:
        g = x["R"].get(k + i)
        out.append(("error: " + word, g is not None and word in g.error, g))
    return out


def pool(d):
    s = Server()
    u = "http://127.0.0.1:%d" % s.port
    out = []
    x = run(d, ["start\t\t8", ask(u + "/conn"), "run", ask(u + "/conn"), "run", ask(u + "/conn"), "run", "end"])
    b = [x["R"].get(i).body if x["R"].get(i) else None for i in (1, 2, 3)]
    out.append(("one connection is kept and used again", b[0] is not None and b[0] == b[1] == b[2], x["R"]))
    x = run(d, ["start\t\t4", ask(u + "/dropafter"), "run", "sleep\t200", ask(u + "/dropafter"), "run", ask(u + "/diesecond"), "run", ask(u + "/diesecond"), "run",
                ask(u + "/die"), "run", ask(u + "/die", method="POST"), "run", "end"])
    r = x["R"]
    out.append(("closed kept connection: tried again", r.get(2) is not None and r[2].status == 200 and r[2].body != r[1].body, r))
    out.append(("dies on reuse: tried again", r.get(4) is not None and r[4].status == 200, r))
    out.append(("a POST is not sent twice", r.get(6) is not None and r[6].status == 0, r))
    s2 = Server()
    u2 = "http://127.0.0.1:%d" % s2.port
    lines = ["start\t\t24"] + [ask(u2 + "/n?i=%d" % i, kind=4, top=u2 + "/") for i in range(200)] + ["run", "end"]
    x = run(d, lines)
    out.append(("200 requests at once", all(same(x["R"].get(i + 1), b"n=%d" % i) for i in range(200)), (len(x["R"]), x["err"], x["raw"][-3:])))
    out.append(("at most 6 connections to a host", s2.conns <= 6, s2.conns))
    s3 = Server()
    u3 = "http://127.0.0.1:%d" % s3.port
    lines = ["start\t\t24"] + [ask(u3 + "/slow?s=0.3&i=%d" % i, kind=4, top=u3 + "/") for i in range(12)] + [ask(u3 + "/slow?s=0&i=page", kind=0), "run", "end"]
    x = run(d, lines)
    order = [x["R"][k].id for k in x["R"]]
    out.append(("6 at a time", s3.most == 6, s3.most))
    out.append(("the page goes before waiting pictures", len(order) == 13 and order.index(13) < 8, order))
    return out


def redirects(d):
    s = Server()
    u = "http://127.0.0.1:%d" % s.port
    other = "http://127.0.0.2:%d" % s.port
    from urllib.parse import quote
    lines = ["start\t\t4"]
    for code in (301, 302, 303, 307, 308):
        lines.append(ask(u + "/redir?code=%d&to=/echo" % code, method="POST", body="data", headers="Content-Type|a/b|Authorization|k"))
    lines += [ask(u + "/hop/19"), ask(u + "/hop/21"), ask(u + "/loop"), ask(u + "/redir?code=302&to=/plain", redirect=1), ask(u + "/redir?code=302&to=/plain", redirect=2),
              ask(u + "/redir?code=302&to=/plain#keep"), ask(u + "/redir?code=302&to=ftp://x/"), ask(u + "/redir?code=302&to=" + quote("/echo?x=1"), method="DELETE"),
              "run", "end"]
    x = run(d, lines)
    r = x["R"]
    out = []
    for i, code in enumerate((301, 302, 303, 307, 308)):
        g = r.get(i + 1)
        body = g.body.decode("latin1") if g else ""
        if code >= 307:
            ok = body.startswith("POST\n") and body.endswith("data") and "content-type: a/b" in body and "authorization: k" in body
        else:
            ok = body.startswith("GET\n") and "data" not in body and "content-type" not in body and "content-length" not in body
        out.append(("%d method rule" % code, ok and "r" in g.flags and g.url == u + "/echo", body))
    out.append(("19 hops followed", same(r.get(6), b"end"), r.get(6)))
    out.append(("21 hops refused", "circles" in r[7].error, r.get(7)))
    out.append(("loop refused", "circles" in r[8].error, r.get(8)))
    out.append(("redirect=error", r[9].status == 0 and r[9].error != "", r.get(9)))
    out.append(("redirect=manual", r[10].status == 302 and r[10].headers.get("location") == "/plain", r.get(10)))
    out.append(("fragment carried over", r[11].url == u + "/plain#keep", r.get(11)))
    out.append(("to a non web address", r[12].status == 0, r.get(12)))
    out.append(("DELETE stays on 302", r[13].body.startswith(b"DELETE\n"), r.get(13)))
    return out


def cache(d):
    s = Server()
    u = "http://127.0.0.1:%d/cache/" % s.port
    names = ["fresh", "nostore", "nothing", "expired", "expires", "heuristic", "etag", "lastmod", "aged", "moved"]
    lines = ["start\t\t4"]
    for n in names:
        lines += [ask(u + n), "run", ask(u + n), "run"]
    x = run(d, lines + ["end"])
    pair = {n: (x["R"].get(2 * i + 1), x["R"].get(2 * i + 2)) for i, n in enumerate(names)}

    def cached(n):
        a, b = pair[n]
        return a is not None and b is not None and "c" in b.flags and b.body == a.body and b.status == 200

    def anew(n):
        a, b = pair[n]
        return a is not None and b is not None and "c" not in b.flags and b.body != a.body
    out = [(n + " comes from the cache", cached(n), pair[n]) for n in ("fresh", "expires", "heuristic", "moved")]
    out += [(n + " is fetched again", anew(n), pair[n]) for n in ("nostore", "nothing", "expired", "aged")]
    out.append(("etag: revalidated, stored body, new headers", cached("etag") and pair["etag"][1].headers.get("x-round") == "2", pair["etag"]))
    out.append(("last-modified: revalidated", cached("lastmod"), pair["lastmod"]))
    seq = [ask(u + "vary", headers="X-Kind|a"), "run", ask(u + "vary", headers="X-Kind|a"), "run", ask(u + "vary", headers="X-Kind|b"), "run",
           ask(u + "fresh", cache=1), "run", ask(u + "fresh", cache=3), "run", ask(u + "fresh"), "run",
           ask(u + "post"), "run", ask(u + "post", method="POST", body="1"), "run", ask(u + "post"), "run",
           ask(u + "manyX", cache=2), "run", ask(u + "fresh", cache=2), "run",
           ask(u + "fresh", top="http://a.example/", kind=6), "run"]
    before = dict(s.hits)
    x = run(d, ["start\t\t4"] + seq + ["end"])
    r = x["R"]
    out.append(("Vary: same value cached, other value fetched", "c" in r[2].flags and "c" not in r[3].flags, (r.get(2), r.get(3))))
    out.append(("reload goes to the server and stores", "c" not in r[4].flags and r[6].body == r[4].body and "c" in r[6].flags, (r.get(4), r.get(6))))
    out.append(("no-store mode neither reads nor writes", r[5].body != r[4].body, (r.get(5), r.get(6))))
    out.append(("POST drops the stored copy", "c" not in r[9].flags, r.get(9)))
    out.append(("only-if-cached", r[10].status == 504 and r[10].error and "c" in r[11].flags, (r.get(10), r.get(11))))
    out.append(("partitioned by the site in the tab", "c" not in r[12].flags, r.get(12)))
    # on disk, across runs, and after damage
    store = tempfile.mkdtemp(dir=tmp)
    one = run(d, ["start\t%s\t4" % store, ask(u + "disk"), "run", "end"])
    two = run(d, ["start\t%s\t4" % store, ask(u + "disk"), "run", "end"])
    out.append(("kept on disk for the next start", "c" in two["R"][1].flags and two["R"][1].body == one["R"][1].body, two["R"]))
    idx = pathlib.Path(store, "cache", "index")
    idx.write_bytes(idx.read_bytes() + b"a 77 garbage\x00\xff\nd 999999\nu x y\na 5 1")
    three = run(d, ["start\t%s\t4" % store, ask(u + "disk"), "run", "end"])
    out.append(("damaged journal is survived", "c" in three["R"][1].flags, (three["R"], three["err"])))
    for f in pathlib.Path(store, "cache").glob("e*"):
        f.write_bytes(f.read_bytes()[:-3])
    four = run(d, ["start\t%s\t4" % store, ask(u + "disk"), "run", "end"])
    out.append(("cut entry file is dropped and fetched again", four["R"][1].status == 200 and "c" not in four["R"][1].flags, (four["R"], four["err"])))
    priv = run(d, ["start\t\t4", ask(u + "disk"), "run", "end"])
    out.append(("private window stores nothing", "c" not in priv["R"][1].flags and not (d / "cache").exists(), priv["R"]))
    return out


# (page the script runs on, [assignments], page that reads, what it sees)
COOKIE_CASES = [
    ("http://www.example.com/", ["a=1"], None, "a=1"),
    ("http://www.example.com/", ["a=1", "b=2"], None, "a=1; b=2"),
    ("http://www.example.com/", ["a=1", "a=2"], None, "a=2"),
    ("http://www.example.com/", ["  a  =  1  ; Path = / "], None, "a=1"),
    ("http://www.example.com/", ["nameless"], None, "nameless"),
    ("http://www.example.com/", ["=v"], None, "v"),
    ("http://www.example.com/", [""], None, ""),
    ("http://www.example.com/", ["="], None, ""),
    ("http://www.example.com/", ["a=b=c"], None, "a=b=c"),
    ("http://www.example.com/", ["a=\"q;x\""], None, "a=\"q"),
    ("http://www.example.com/", ["a=1\x02"], None, ""),
    ("http://www.example.com/", ["a=" + "x" * 4096], None, ""),
    ("http://www.example.com/", ["a=1; Max-Age=0"], None, ""),
    ("http://www.example.com/", ["a=1", "a=2; Max-Age=-1"], None, ""),
    ("http://www.example.com/", ["a=1; Max-Age=100"], None, "a=1"),
    ("http://www.example.com/", ["a=1; Max-Age=abc"], None, "a=1"),
    ("http://www.example.com/", ["a=1; Expires=Thu, 01 Jan 1970 00:00:00 GMT"], None, ""),
    ("http://www.example.com/", ["a=1; Expires=Wed, 09 Jun 2100 10:18:14 GMT"], None, "a=1"),
    ("http://www.example.com/", ["a=1; Expires=09-Jun-21 10:18:14"], None, ""),
    ("http://www.example.com/", ["a=1; Expires=nonsense"], None, "a=1"),
    ("http://www.example.com/", ["a=1; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Max-Age=60"], None, "a=1"),
    ("http://www.example.com/", ["a=1; Domain=example.com"], "http://other.example.com/", "a=1"),
    ("http://www.example.com/", ["a=1; Domain=.EXAMPLE.com"], "http://example.com/", "a=1"),
    ("http://www.example.com/", ["a=1"], "http://other.example.com/", ""),
    ("http://example.com/", ["a=1"], "http://www.example.com/", ""),
    ("http://www.example.com/", ["a=1; Domain=other.com"], None, ""),
    ("http://www.example.com/", ["a=1; Domain=com"], None, ""),
    ("http://a.co.uk/", ["a=1; Domain=co.uk"], None, ""),
    ("http://a.github.io/", ["a=1; Domain=github.io"], None, ""),
    ("http://github.io/", ["a=1; Domain=github.io"], "http://a.github.io/", ""),
    ("http://github.io/", ["a=1; Domain=github.io"], None, "a=1"),
    ("http://x.kawasaki.jp/", ["a=1; Domain=x.kawasaki.jp"], "http://y.x.kawasaki.jp/", ""),
    ("http://www.city.kawasaki.jp/", ["a=1; Domain=city.kawasaki.jp"], "http://city.kawasaki.jp/", "a=1"),
    ("http://127.0.0.1/", ["a=1; Domain=0.0.1"], None, ""),
    ("http://www.example.com/dir/page", ["a=1"], "http://www.example.com/dir/other", "a=1"),
    ("http://www.example.com/dir/page", ["a=1"], "http://www.example.com/", ""),
    ("http://www.example.com/", ["a=1; Path=/dir"], "http://www.example.com/dir", "a=1"),
    ("http://www.example.com/", ["a=1; Path=/dir"], "http://www.example.com/dirty", ""),
    ("http://www.example.com/", ["a=1; Path=relative"], None, "a=1"),
    ("http://www.example.com/x/y", ["a=short; Path=/", "a=long; Path=/x"], "http://www.example.com/x/y", "a=long; a=short"),
    ("http://www.example.com/", ["a=1; Secure"], None, ""),
    ("https://www.example.com/", ["a=1; Secure"], None, "a=1"),
    ("https://www.example.com/", ["a=1; Secure"], "http://www.example.com/", ""),
    ("http://localhost/", ["a=1; Secure"], None, "a=1"),
    ("http://www.example.com/", ["a=1; HttpOnly"], None, ""),
    ("https://www.example.com/", ["a=1; SameSite=None"], None, ""),
    ("https://www.example.com/", ["a=1; SameSite=None; Secure"], None, "a=1"),
    ("https://www.example.com/", ["a=1; SameSite=Strict"], None, "a=1"),
    ("https://www.example.com/", ["__Secure-a=1"], None, ""),
    ("https://www.example.com/", ["__Secure-a=1; Secure"], None, "__Secure-a=1"),
    ("https://www.example.com/", ["__SeCuRe-a=1"], None, ""),
    ("https://www.example.com/", ["__Host-a=1; Secure; Path=/"], None, "__Host-a=1"),
    ("https://www.example.com/", ["__Host-a=1; Secure"], None, ""),
    ("https://www.example.com/", ["__Host-a=1; Secure; Path=/; Domain=example.com"], None, ""),
    ("https://www.example.com/", ["__host-a=1; Path=/"], None, ""),
    ("https://www.example.com/", ["__Host-abc"], None, ""),
]


def cookies(d):
    s = Server()
    lines = ["start\t\t4"]
    for page, writes, reader, _ in COOKIE_CASES:
        lines.append("clear")
        lines += ["cwrite\t%s\t\t%s" % (page, w) for w in writes]
        lines.append("cread\t%s\t" % (reader or page))
    x = run(d, lines + ["end"])
    out = []
    bad = [(c[0], c[1], c[2], "wanted", c[3], "got", g) for c, g in zip(COOKIE_CASES, x["C"]) if c[3] != g]
    out.append(("%d document.cookie cases" % len(COOKIE_CASES), len(x["C"]) == len(COOKIE_CASES) and not bad, bad or x["err"]))

    lines = ["start\t\t4", "cwrite\thttp://w.example.com/\t\t__keep=1"]
    lines += ["cwrite\thttp://many.example.com/\t\tc%d=%d" % (i, i) for i in range(200)]
    lines += ["clist\texample.com", "cdel\texample.com\tc199", "clist\texample.com", "cdel\texample.com\t", "clist\t",
              "cwrite\thttp://a.test/\thttp://b.test/\tthird=1", "cread\thttp://a.test/\t", "end"]
    x = run(d, lines)
    n = [len(l) // 7 for l in x["L"]]
    out.append(("180 per site, list and delete", n == [181, 180, 0] or n == [180, 179, 0], n))
    out.append(("a frame of another site cannot set cookies", x["C"] == [""], x["C"]))

    u = "http://127.0.0.1:%d" % s.port
    x = run(d, ["start\t\t4", ask(u + "/set?c=a=1|h=2;HttpOnly|s=3;SameSite=Strict|p=4;Path=/none"), "run", "cread\t%s/\t" % u, ask(u + "/echo"), "run",
                ask(u + "/echo", creds=0), "run",
                ask(u + "/echo", kind=0, frm="http://elsewhere.test/"), "run",
                ask(u + "/echo", kind=4, top="http://127.0.0.2:1/"), "run",
                ask(u + "/setredir?c=r=9"), "run", "end"])
    r = x["R"]
    jar = lambda g: re.search(rb"cookie: ([^\n]*)", g.body).group(1) if g is not None and re.search(rb"\ncookie: ", g.body) else b""
    out.append(("Set-Cookie is hidden from the page", "set-cookie" not in r[1].headers, r[1].headers))
    out.append(("script does not see HttpOnly", x["C"] == ["a=1; s=3"], x["C"]))
    out.append(("cookies are sent back", jar(r[2]) == b"a=1; h=2; s=3", jar(r[2])))
    out.append(("no credentials, no cookies", jar(r[3]) == b"", jar(r[3])))
    out.append(("coming from another site: no Strict", jar(r[4]) == b"a=1; h=2", jar(r[4])))
    out.append(("third party: nothing", r[5].status == 200 and jar(r[5]) == b"", r[5]))
    out.append(("cookie set by a redirect is sent on", b"r=9" in jar(r[6]), r[6]))
    # kept for this Windows user only, encrypted
    store = tempfile.mkdtemp(dir=tmp)
    run(d, ["start\t%s\t2" % store, "cwrite\thttp://www.example.com/\t\tsecretname=secretvalue; Max-Age=999", "cwrite\thttp://www.example.com/\t\ttemp=1", "end"])
    y = run(d, ["start\t%s\t2" % store, "cread\thttp://www.example.com/\t", "end"])
    raw = pathlib.Path(store, "cookies.bin").read_bytes()
    out.append(("persistent cookies survive, session cookies do not", y["C"] == ["secretname=secretvalue"], y["C"]))
    out.append(("cookie file is encrypted", b"secret" not in raw and len(raw) > 50, raw[:80]))
    pathlib.Path(store, "cookies.bin").write_bytes(raw[:40] + b"junk")
    z = run(d, ["start\t%s\t2" % store, "cread\thttp://www.example.com/\t", "end"])
    out.append(("damaged cookie file is survived", z["C"] == [""] and z["code"] == 0, (z["C"], z["err"])))
    return out


def sites(d):
    s = Server()
    p = s.port
    a, b = "http://a.test:%d" % p, "http://b.test:%d" % p
    maps = ["map\ta.test\t127.0.0.1", "map\tb.test\t127.0.0.1"]
    x = run(d, ["start\t\t4"] + maps + [
        ask(b + "/set?c=tp=1"), "run", ask(a + "/set?c=own=1"), "run",
        ask(b + "/echo", kind=4, top=a + "/", frm=a + "/x/y?q=1"), "run",
        ask(a + "/echo", kind=4, top=a + "/", frm=a + "/x/y?q=1#f"), "run",
        ask("http://127.0.0.1:%d/plain" % p, kind=6, top=a + "/"), "run",
        ask(a + "/redir?code=302&to=http://127.0.0.1:%d/plain" % p, kind=4, top=a + "/"), "run",
        ask("http://c.test:%d/plain" % p, kind=4, top="https://a.test/"), "run",
        ask("http://127.0.0.1:%d/plain" % p, kind=0, frm=a + "/"), "run", "end"])
    r = x["R"]
    out = [("http tried as https first, then in the open for the page", r[1].status == 200 and r[1].url.startswith("http://") and "s" not in r[1].flags, r.get(1))]
    t = r[3].body if 3 in r else b""
    out.append(("third-party request: no cookie, short referrer", b"cookie:" not in t and b"referer: " + a.encode() + b"/\n" in t, r.get(3)))
    t = r[4].body if 4 in r else b""
    out.append(("own request: cookie and full referrer", b"cookie: own=1" in t and b"referer: " + a.encode() + b"/x/y?q=1\n" in t, t))
    out.append(("public page cannot reach this computer", "computer" in r[5].error, r.get(5)))
    out.append(("nor through a redirect", "computer" in r[6].error, r.get(6)))
    out.append(("no plain picture inside an https page", r[7].status == 0 and r[7].url.startswith("https://"), r.get(7)))
    out.append(("following a link to it is fine", r[8].status == 200, r.get(8)))
    store = tempfile.mkdtemp(dir=tmp)
    pathlib.Path(store, "hsts").write_text("a.test %d 1\ngarbage line\n" % (time.time() + 1000), newline="\n")
    n = len(s.log)
    y = run(d, ["start\t%s\t2" % store] + maps + [ask("http://sub.a.test:%d/plain" % p), "map\tsub.a.test\t127.0.0.1", "run", "end"])
    out.append(("strict transport: never in the open", y["R"][1].status == 0 and y["R"][1].url.startswith("https://") and len(s.log) == n, (y["R"], s.log[n:])))
    return out


def download(d):
    s = Server()
    u = "http://127.0.0.1:%d" % s.port
    f = tmp / "got ä.bin"
    x = run(d, ["start\t\t4", ask(u + "/range?cut=1", kind=7, file=str(f)), "run", "end"])
    part = pathlib.Path(str(f) + ".part")
    out = [("cut download keeps the part", x["R"][1].status == 0 and part.exists() and 0 < part.stat().st_size < len(BIG) and not f.exists(), (x["R"], part.exists()))]
    y = run(d, ["start\t\t4", ask(u + "/range?cut=1", kind=7, file=str(f)), "run", "end"])
    out.append(("and resumes it with Range", y["R"][1].status == 206 and y["R"][1].size == len(BIG) and f.exists() and f.read_bytes() == BIG and not part.exists()
                and s.log[-1][2].get("range", "").startswith("bytes="), (y["R"], s.log[-1][2])))
    z = run(d, ["start\t\t4", ask(u + "/nothing-here", kind=7, file=str(tmp / "no.bin")), "run", "end"])
    out.append(("a 404 writes no file", z["R"][1].status == 404 and not (tmp / "no.bin").exists(), z["R"]))
    w = run(d, ["start\t\t4", ask(u + "/drip", kind=0), "sleep\t500", "progress\t1", "run", "end"])
    out.append(("progress while loading", w["P"] == [(50000, 100000)] and w["R"][1].size == 100000, (w["P"], w["R"])))
    v = run(d, ["start\t\t2", ask(u + "/hang"), ask(u + "/stall"), "sleep\t600", "stop\t1", "stop\t2", "run", ask(u + "/plain"), "run", "end"])
    out.append(("stop, and the workers are free again", v["R"][1].error == "Stopped." and v["R"][2].error == "Stopped." and v["R"][3].status == 200 and v["time"] < 7, (v["R"], v["time"])))
    return out


def damaged(d):
    s = Server()
    u = "http://127.0.0.1:%d" % s.port
    n = 600
    x = run(d, ["start\t\t16"] + [ask(u + "/fuzz?i=%d" % i, kind=4, top=u + "/", cache=3 if i % 2 else 0) for i in range(n)] + ["run", ask(u + "/plain"), "run", "end"])
    good = sum(1 for r in x["R"].values() if r.status)
    return [("%d damaged answers, every one gets a reply (%d usable)" % (n, good), len(x["R"]) == n + 1 and x["code"] == 0 and x["R"][n + 1].status == 200, (len(x["R"]), x["code"], x["err"], x["raw"][-3:]))]


def urls(d):
    def h(t):
        return re.sub("[\ud800-\udfff]", "\ufffd", t).encode().hex()
    fields = ["href", "protocol", "username", "password", "host", "hostname", "port", "pathname", "search", "hash", "origin"]
    cs, lines = [], []
    for c in json.load(open(here / "wpt" / "urltestdata.json", encoding="utf8")):
        if isinstance(c, str):
            continue
        cs.append(("p", c))
        lines.append("p\t%s\t%s\t" % (h(c["input"]), h(c.get("base") or "")))
    for k, v in json.load(open(here / "wpt" / "setters_tests.json", encoding="utf8")).items():
        if k == "comment":
            continue
        for c in v:
            cs.append(("s", k, c))
            lines.append("s\t%s\t%s\t%s" % (h(k), h(c["href"]), h(c["new_value"])))
    # damaged and very long addresses
    random.seed(5)
    extra = []
    for _ in range(600):
        b = bytearray("https://u:p@[::1]:8/a/%2e/..\\x?q#f xn--caf-dma.example/C|/".encode())
        for _ in range(random.randint(1, 8)):
            b[random.randrange(len(b))] = random.randrange(1, 256)
        extra.append("p\t%s\t\t" % bytes(b[random.randrange(8):random.randint(9, len(b))]).hex())
    for big in ["http://" + "a" * 100000, "http://" + "\u00e9" * 3000, "data:" + "x" * 1000000, "a:/" + "../" * 100000, "http://x/" + "?" * 100000,
                "http://xn--" + "9" * 5000, "http://[" + ":" * 9999, "http://" + "1." * 50000, "http://0x" + "f" * 9999, "http://" + "%" * 9999]:
        extra.append("p\t%s\t\t" % big.encode().hex())
    f = d / "cases.txt"
    f.write_text("\n".join(lines + extra) + "\n", newline="\n")
    r = subprocess.run([str(d / "t.exe"), str(f)], capture_output=True, timeout=60)
    got = r.stdout.decode("utf8", "replace").split("\n")
    bad = []
    for c, o in zip(cs, got):
        g = dict(zip(fields, o.rstrip("\r").split("\t")))
        if c[0] == "p":
            e = c[1]
            if e.get("failure"):
                if o.rstrip("\r") != "FAIL":
                    bad.append((e["input"], "should fail", o[:80]))
            elif any(k in e and e[k] != g.get(k) for k in fields):
                bad.append((e["input"], e.get("base"), e.get("href"), o[:80]))
        elif any(g.get(k) != v for k, v in c[2]["expected"].items()):
            bad.append((c[1], c[2]["href"], c[2]["new_value"], o[:100]))
    return [("%d web-platform-tests URL and setter cases" % len(cs), not bad, (len(bad), bad[:5])),
            ("%d damaged and huge addresses" % len(extra), r.returncode == 0 and len(got) >= len(cs) + len(extra), (r.returncode, len(got), r.stderr[-300:]))]


ALL = [basics, pool, redirects, cache, cookies, sites, download, damaged, urls]
import streams
ALL += streams.ALL
import h2t
ALL += h2t.ALL
