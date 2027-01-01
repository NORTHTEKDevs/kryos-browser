# The real web: `python test/crypto/check.py live`. Not part of the normal run,
# because it needs the network and other people's servers. Each request is a
# plain GET / with "User-Agent: Mozilla/5.0" and nothing else about anyone.
import sys, pathlib, shutil, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
import kb

WORK = """wikipedia.org www.wikipedia.org github.com www.google.com cloudflare.com www.amazon.com www.microsoft.com microsoft.com
www.apple.com www.bbc.com www.nytimes.com www.reddit.com stackoverflow.com www.youtube.com www.facebook.com www.instagram.com
www.linkedin.com www.netflix.com www.ebay.com ebay.com www.vg.no vg.no www.mozilla.org developer.mozilla.org www.python.org
news.ycombinator.com duckduckgo.com www.bing.com www.yahoo.com www.cnn.com www.theguardian.com www.wordpress.org www.debian.org
www.kernel.org letsencrypt.org www.nrk.no""".split()
# badssl.com: (host, port, must work)
BAD = [("expired", 443, False), ("wrong.host", 443, False), ("self-signed", 443, False), ("untrusted-root", 443, False),
       ("sha1-intermediate", 443, False), ("rc4", 443, False), ("3des", 443, False), ("null", 443, False), ("dh480", 443, False),
       ("tls-v1-0", 1010, False), ("tls-v1-1", 1011, False), ("tls-v1-2", 1012, True), ("sha256", 443, True), ("ecc256", 443, True), ("ecc384", 443, True), ("rsa4096", 443, True),
       ("incomplete-chain", 443, True)]   # the server leaves a certificate out: we fetch it ourselves

def main(root):
    here = pathlib.Path(__file__).resolve().parent
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-live-"))
    shutil.copytree(root/"src", tmp/"src"); shutil.copy(here/"live_main.kry", tmp/"src/main.kry"); shutil.copy(root/"kryos.toml", tmp)
    b = kb.build(tmp)
    if not (tmp/"t.exe").exists(): print(b.stdout[-3000:], b.stderr[-3000:]); print("1 FAILED"); sys.exit(1)
    cases = [(h, 443, True) for h in WORK] + [(h + ".badssl.com", p, w) for h, p, w in BAD]
    def once(host, port):
        try:
            r = subprocess.run([str(tmp/"t.exe"), host, str(port), str(root/"res/roots.bin")], capture_output=True, text=True, encoding="utf8", errors="replace", timeout=90)
            out = r.stdout.strip().splitlines() or [f"crashed {r.returncode}: {r.stderr[:200]}"]
        except subprocess.TimeoutExpired: out = ["timed out"]
        return out
    # badssl.com drops connections now and then (Python sees it too): a cut or
    # unreachable line says nothing about us, so it is asked again, twice.
    def go(c):
        host, port, want = c
        for turn in range(3):
            out = once(host, port)
            if "connection was cut" not in out[0] and "cannot be reached" not in out[0]: break
        good = out[0].startswith("YES") and "| HTTP/" in out[0]
        return host, (good if want else out[0].startswith("NO ")), out
    bad = 0
    with ThreadPoolExecutor(6) as ex:
        for host, ok, out in ex.map(go, cases):
            bad += not ok
            print("ok  " if ok else "FAIL", host, "->", out[0][:240])
            for more in out[1:]: print("       again ->", more[:200])
    shutil.rmtree(tmp, ignore_errors=True)
    print(len(cases), "sites"); print("ALL GOOD" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
