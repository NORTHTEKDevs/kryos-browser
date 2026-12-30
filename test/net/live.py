# Front pages of well-known sites. Nothing personal is sent.
import time
from __main__ import run, ask

SITES = """example.com wikipedia.org en.wikipedia.org/wiki/Web_browser google.com youtube.com github.com stackoverflow.com
reddit.com amazon.com apple.com microsoft.com bing.com duckduckgo.com mozilla.org w3.org python.org rust-lang.org
cloudflare.com bbc.com cnn.com nytimes.com theguardian.com news.ycombinator.com lite.duckduckgo.com/lite imdb.com
netflix.com ebay.com openstreetmap.org nasa.gov archive.org debian.org kernel.org vg.no nrk.no""".split()


def main(d):
    lines = ["start\t\t24"] + [ask("http://" + s + ("" if "/" in s else "/")) for s in SITES] + ["run", "end"]
    x = run(d, lines, timeout=180)
    ok = 0
    for i, s in enumerate(SITES):
        r = x["R"].get(i + 1)
        if r is None:
            print("%-40s no reply" % s)
            continue
        ms = next((l.split("\t")[11] for l in x["raw"] if l.startswith("R\t%d\t" % (i + 1))), "?")
        good = 200 <= r.status < 400
        ok += good
        print("%-40s %3d %9d B %6s ms %s %s %s" % (s, r.status, r.size, ms, "s" if "s" in r.flags else "-", r.headers.get("content-type", "")[:24], r.error))
    print("%d of %d loaded, %.1f s in all, exit %d %s" % (ok, len(SITES), x["time"], x["code"], x["err"][-300:]))
