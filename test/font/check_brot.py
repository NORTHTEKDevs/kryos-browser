# Brotli decoder against the files of google/brotli and against streams made by
# Python's brotli module (tests only), then hundreds of damaged streams.
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); import kb
import random, shutil, subprocess, tempfile, time
from concurrent.futures import ThreadPoolExecutor
import brotli
here = pathlib.Path(__file__).resolve().parent; root = here.parents[1]
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-brot-"))
(tmp/"src").mkdir()
for f in ("brot.kry", "raw.kry"): shutil.copy(root/"src"/f, tmp/"src"/f)
shutil.copy(here/"brmain.kry", tmp/"src/main.kry"); shutil.copy(root/"kryos.toml", tmp)
b = kb.build(tmp)
if not (tmp/"t.exe").exists(): print(b.stdout[-4000:], b.stderr[-4000:]); sys.exit(1)
dic = (root/"res/brotli.bin").as_posix()
bad = []
def run(name, lines, limit=60):
    (tmp/name).write_text("\n".join(lines), newline="\n")
    try: r = subprocess.run([str(tmp/"t.exe"), str(tmp/name), dic], capture_output=True, text=True, timeout=limit, errors="replace")
    except subprocess.TimeoutExpired: return -1, "", "took too long"
    return r.returncode, r.stdout, r.stderr
good = []  # name, packed, plain
for f in sorted((here/"brotli").glob("*.compressed*")):
    plain = here/"brotli"/f.name.split(".compressed")[0]
    good.append((f.name, f.read_bytes(), plain.read_bytes()))
official = len(good)
rnd = random.Random(7)
text = (here/"brotli/alice29.txt").read_bytes()
html = b"".join(b'<div class="item" id="n%d"><a href="http://www.example.com/page/%d">The time of the information</a></div>\n' % (i, i * 7) for i in range(900))
words = " ".join(rnd.choice("The the of and to in is was for on that with their Information however government".split()) for _ in range(20000)).encode()
uni = ("Привет мир, это данные. Ünïcode TEXT über alles. 中文内容很多。" * 300).encode()
kinds = {"text": text[:60000], "html": html, "words": words, "uni": uni, "noise": rnd.randbytes(70000), "zeros": bytes(100000), "one": b"A", "empty": b"",
         "mix": rnd.randbytes(3000) + text[:20000] + bytes(3000) + html[:20000]}
for name, data in kinds.items():
    for q in (0, 1, 5, 9, 11):
        mode = rnd.choice((brotli.MODE_GENERIC, brotli.MODE_TEXT, brotli.MODE_FONT))
        lw = rnd.choice((10, 16, 18, 22, 24))
        good.append((f"py-{name}-q{q}-w{lw}", brotli.compress(data, quality=q, lgwin=lw, mode=mode), data))
    c = brotli.Compressor(quality=rnd.choice((5, 11))); packed = b""; cut = 0
    while cut < len(data):
        n = rnd.randrange(1, 9000); packed += c.process(data[cut:cut + n]) + c.flush(); cut += n
    good.append((f"py-{name}-flushed", packed + c.finish(), data))
def check(part):
    mine = good[part::8]
    for k, (n, c, p) in enumerate(mine): (tmp/f"{part}_{k}.br").write_bytes(c)
    code, out, err = run(f"g{part}", [f"{(tmp/f'{part}_{k}.br').as_posix()} {(tmp/f'{part}_{k}.out').as_posix()} {len(p)}" for k, (n, c, p) in enumerate(mine)])
    rows = out.split("\n")
    for k, (n, c, p) in enumerate(mine):
        f = tmp/f"{part}_{k}.out"
        r = rows[k].split() if k < len(rows) else []
        if len(r) < 5 or int(r[1]) != len(c) or not f.exists() or f.read_bytes() != p:
            bad.append(n); print("FAIL", n, r, "want", len(c), len(p), err[-300:])
with ThreadPoolExecutor(8) as ex: list(ex.map(check, range(8)))
print("ok" if not bad else "--", f"{official} official files and {len(good) - official} streams made here")
# too small a limit is refused
(tmp/"l.br").write_bytes(brotli.compress(text[:5000]))
code, out, err = run("lim", [f"{(tmp/'l.br').as_posix()} - 4999"])
if out.split()[1:2] != ["-1"]: bad.append("limit"); print("FAIL limit", out)
else: print("ok larger than the limit is refused")
# damage
src = [g for g in good if 4 < len(g[1]) < 30000]
jobs = []
for i in range(900):
    d = bytearray(rnd.choice(src)[1]); k = rnd.randrange(4)
    if k == 0: d = d[:rnd.randrange(len(d))]
    elif k == 3: d = bytearray(rnd.randbytes(rnd.randrange(1, 400)))
    else:
        for _ in range(rnd.randrange(1, 10)): d[rnd.randrange(len(d) if k == 1 else min(40, len(d)))] = rnd.randrange(256)
    (tmp/f"x{i}.br").write_bytes(bytes(d)); jobs.append(f"{(tmp/f'x{i}.br').as_posix()} - 2000000")
def harm(part):
    lines = jobs[part::6]
    code, out, err = run(f"x{part}", lines)
    if code != 0 or len(out.strip().split("\n")) != len(lines):
        bad.append(f"damaged{part}"); print("FAIL damaged", part, code, len(out.split("\n")), lines[min(len(lines) - 1, len(out.strip().split(chr(10))))], err[-500:])
with ThreadPoolExecutor(6) as ex: list(ex.map(harm, range(6)))
if not any(x.startswith("damaged") for x in bad): print("ok 900 damaged streams")
# speed
big = (text + html + words + (here/"brotli/plrabn12.txt").read_bytes() + (here/"brotli/lcet10.txt").read_bytes()) * 4
for q in (1, 5, 11):
    (tmp/f"s{q}.br").write_bytes(brotli.compress(big, quality=q))
    code, out, err = run(f"s{q}l", [f"{(tmp/f's{q}.br').as_posix()} - {len(big)}"] )
    r = out.split()
    if len(r) < 5 or int(r[3]) != len(big): bad.append("speed"); print("FAIL speed", out, err); continue
    print(f"speed q{q}: {len(big) / 1e6:.1f} MB in {r[4]} ms = {len(big) / 1e3 / max(1, int(r[4])):.0f} MB/s")
shutil.rmtree(tmp, ignore_errors=True)
print("ALL GOOD" if not bad else f"{len(bad)} FAILED"); sys.exit(1 if bad else 0)
