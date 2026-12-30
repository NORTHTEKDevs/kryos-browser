# Answers that come in pieces, and WebSockets, against the server of the browser checks (which knows
# how to be nasty).
import importlib.util, time
from __main__ import run, ask, total, here

spec = importlib.util.spec_from_file_location("websites", here.parent / "browser" / "server.py")
web = importlib.util.module_from_spec(spec)
spec.loader.exec_module(web)


def lines(x, tag):
    return [l.rstrip("\r").split("\t")[1:] for l in x["raw"] if l.startswith(tag + "\t")]


def piece(url, pieces="1", kind=6, headers=""):
    return ask(url, kind=kind, headers=headers) + "\t" + pieces


def pieces(d):
    s = web.start()
    u = "http://127.0.0.1:%d" % s.server_address[1]
    out = []
    # what is whole at once stays one reply
    x = run(d, ["start\t\t4", piece(u + "/echo?json=1"), "run", piece(u + "/status?s=404"), "run", "end"])
    out.append(("small answers come whole", x["code"] == 0 and lines(x, "S") == [] and x["R"][1].status == 200 and x["R"][2].status == 404, x["raw"]))
    x = run(d, ["start\t\t4", piece(u + "/pieces?n=4&ms=300"), "run", "end"])
    S = lines(x, "S")
    out.append(("head first, then the pieces, then the end", [p[1] for p in S] == ["1", "2", "2", "2", "2", "3"] and int(S[0][4]) < int(S[-1][4]) - 700 and sum(int(p[3]) for p in S) == 32, S))
    out.append(("the last reply ends it", x["R"].get(1) is not None and not x["R"][1].error, x["R"]))
    x = run(d, ["start\t\t4", piece(u + "/pieces?n=3&ms=100", "0"), "run", "end"])
    out.append(("not asked for: whole", lines(x, "S") == [] and x["R"][1].body == b"piece 0;piece 1;piece 2;", x["raw"]))
    # connections that stay open do not keep the workers: 2 workers, 6 endless answers, loading goes on
    held = [piece(u + "/pieces?mode=hold&i=%d" % i) for i in range(6)]
    x = run(d, ["start\t\t2"] + held + ["sleep\t1500", piece(u + "/echo?json=1", "0"), "sleep\t500"] + ["stop\t%d" % i for i in range(1, 7)] + ["run", "end"], timeout=60)
    out.append(("long answers do not stop loading", x["code"] == 0 and x["R"].get(7) is not None and x["R"][7].status == 200 and len([p for p in lines(x, "S") if p[1] == "1"]) == 6, x["raw"][-20:]))
    # nobody acks: the worker stops reading
    s.counts.clear()
    x = run(d, ["start\t\t4", "ack\t0", piece(u + "/pieces?mode=flood&k=hold"), "sleep\t2500", "ack\t0", "stop\t1", "run", "end"])
    got = s.counts.get("hold", 0)
    out.append(("an answer nobody reads is held back (server wrote %d)" % got, 0 < got < 24 << 20, got))
    s.counts.clear()
    x = run(d, ["start\t\t4", piece(u + "/sse?mode=hold&k=a", headers="accept|text/event-stream"), "sleep\t600", "progress\t1", "stop\t1", "run", "end"])
    S = lines(x, "S")
    out.append(("an event comes while the stream is open", [p[1] for p in S] == ["1", "2"] and int(S[1][4]) < 500, x["raw"]))
    enc = [l for l in s.log if l[2].startswith("/sse")]
    out.append(("event streams are asked for unpacked", enc and dict((k.lower(), v) for k, v in enc[-1][3].items()).get("accept-encoding") == "identity", enc))
    s.shutdown()
    return out


def sockets(d):
    s = web.start()
    u = "ws://127.0.0.1:%d/ws" % s.server_address[1]
    out = []

    def go(mode, orders, ms=8000, most=0, ack=1, protocols=""):
        try: x = run(d, ["wsopen\t%s?mode=%s\t%s" % (u, mode, protocols)] + orders + ["wrun\t%d\t%d\t%d" % (ms, most, ack), "wend"], timeout=40)
        except Exception as e: out.append(("ends: " + mode, False, (e.stdout or b"")[-600:])); return [], {"code": 1, "err": "hung"}
        return lines(x, "W"), x

    def closed(W):
        return [w for w in W if w[0] == "4"]

    def ended(W, code, clean):
        c = closed(W)
        return len(c) == 1 and int(c[0][1]) == code and int(c[0][2]) == clean

    W, x = go("echo", ["wsend\t1\thello", "wsend\t2\t", "wsend\t1\tzwei", "wclose\t1000\tdone"])
    msgs = [w for w in W if w[0] == "2"]
    out.append(("echo and close", W[0][0] == "1" and [(m[1], m[4], m[6]) for m in msgs] == [("1", "5", "68656c6c6f"), ("2", "0", ""), ("1", "4", "7a776569")] and ended(W, 1000, 1), W))
    sent = sum(int(w[1]) for w in W if w[0] == "3")
    out.append(("sent bytes are told", sent == 9, W))
    W, x = go("echo", ["wbig\t300\t1", "wbig\t70000\t1", "wbig\t9000000\t1"], ms=30000, most=3)
    want = [(n, total(bytes(k % 251 for k in range(n)))) for n in (300, 70000, 9000000)]
    out.append(("16 and 64 bit lengths, 9 MB", [(int(m[4]), int(m[5])) for m in W if m[0] == "2"] == want, W))
    masked = [f for f in s.frames if not f[3]]
    out.append(("every frame is masked", s.frames and not masked, masked[:3]))
    W, x = go("frag", [], most=3)
    m = [w for w in W if w[0] == "2"]
    out.append(("fragments with pings between", [bytes.fromhex(w[6]).decode() for w in m] == ["fragmented \u00e9", "pong between", "pong "], W))
    W, x = go("close", [])
    out.append(("the server closes", ended(W, 3001, 1) and closed(W)[0][6] == "bye now", W))
    W, x = go("closeempty", [])
    out.append(("a close without a code", ended(W, 1005, 1), W))
    W, x = go("echo", [], protocols="one, two", most=1, ms=3000)
    out.append(("protocol chosen", W[0][0] == "1" and W[0][6] == "two", W))
    for mode in ("badaccept", "refuse", "masked", "badutf8", "splitbad", "huge", "big", "badop", "lonecont", "longping", "rsv", "badclose", "drop"):
        W, x = go(mode, [])
        out.append(("fails: " + mode, x["code"] == 0 and ended(W, 1006, 0) and not [w for w in W if w[0] == "2" and mode != "nothing"], (W, x["err"])))
    W, x = go("never", ["wsend\t1\tx", "wclose\t1000"], ms=20000)
    out.append(("a server that never closes", ended(W, 1006, 0) and 9000 < int(closed(W)[0][7]) < 13000, W))
    W, x = go("flood&n=5000&size=1000", [], ms=30000)
    out.append(("5000 messages", len([w for w in W if w[0] == "2"]) == 5000 and ended(W, 1000, 1), (len(W), W[-3:])))
    W, x = go("flood&n=200&size=100000", [], ms=4000, ack=0)
    n = len([w for w in W if w[0] == "2"])
    out.append(("messages nobody takes are held back (%d of 200 handed on)" % n, 0 < n <= 45 and not closed(W), n))
    W, x = go("deflate", [], most=1)
    out.append(("permessage-deflate", [w[4] for w in W if w[0] == "2"] == ["7000"], W))
    s.shutdown()
    return out


ALL = [pieces, sockets]
