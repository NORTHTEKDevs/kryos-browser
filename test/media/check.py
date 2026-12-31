# Our container readers against what was written, and against 500 damaged files:
#   python -X utf8 test/media/check.py [--no-build]
import math, pathlib, random, struct, subprocess, sys, time, wave, io
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
sys.path.insert(0, str(here)); import build, mux
out = root / "out" / "media"; au = out / "au"; films = out / "films"; films.mkdir(parents=True, exist_ok=True); au.mkdir(exist_ok=True)
if "--no-build" in sys.argv: enc, demux = out / "enc.exe", out / "demux.exe"
else: enc, demux = build.make("enc"), build.make("demux")
if not (au / "h264.au").exists(): subprocess.run([str(enc), str(au)], capture_output=True, timeout=60)
failed = 0
def check(name, good, why=""):
    global failed
    print("ok  " if good else "FAIL", name, "" if good else why)
    failed += not good

def crc(b):
    h = 2166136261
    for x in b: h = ((h ^ x) * 16777619) & 0xFFFFFFFF
    return h

avcc, pics = mux.avc(au / "h264.au")
aac = mux.units(au / "aac.au")
vp9 = mux.units(au / "vp9.au") if (au / "vp9.au").exists() else []
asc = bytes([0x11, 0x90])
def video(**kw): return mux.Track("video", "h264", pics, 30000, 1000, width=320, height=240, conf=avcc, **kw)
def sound(): return mux.Track("audio", "aac", [(f, True) for f in aac], 48000, 1024, rate=48000, chans=2, conf=asc)
def vvideo(): return mux.Track("video", "vp9", [(f, not (f[0] >> 2 & 1)) for f in vp9], 30000, 1000, width=320, height=240)
CODEC = {"h264": 1, "aac": 2, "mp3": 3, "vp9": 4}

def annexb(data, key):
    r = b""
    if key:
        n = struct.unpack_from(">H", avcc, 6)[0]; sps = avcc[8:8 + n]; m = struct.unpack_from(">H", avcc, 9 + n)[0]
        r = b"\0\0\0\1" + sps + b"\0\0\0\1" + avcc[11 + n:11 + n + m]
    p = 0
    while p < len(data):
        k = struct.unpack_from(">I", data, p)[0]; r += b"\0\0\0\1" + data[p + 4:p + 4 + k]; p += 4 + k
    return r

def expect(tracks, where, times):
    "times(track, i) -> (dts, pts, dur). Lines as demux prints them, per track."
    lines = []
    for i, t in enumerate(tracks):
        for j, (d, key, comp) in enumerate(t.samples):
            off, n = where[i][j]
            unit = annexb(d, key) if t.codec == "h264" else d
            dts, pts, dur = times(i, j)
            lines.append(f"s {i} {off} {n} {dts} {pts} {dur} {int(key)} {crc(d)} {len(unit)} {crc(unit)}")
    return sorted(lines)

def run(paths, chunk, detail=True, straight=False):
    lst = out / "list.txt"; lst.write_text("".join(str(p) + "\n" for p in paths), encoding="utf8", newline="\n")
    r = subprocess.run([str(demux), str(lst), str(chunk)] + (["all"] if detail else []) + (["straight"] if straight else []), capture_output=True, text=True, encoding="utf8", errors="replace", timeout=120)
    res = {}; cur = None
    for line in r.stdout.splitlines():
        if line.startswith("file "): cur = res.setdefault(line[5:], [])
        elif line != "end" and cur is not None: cur.append(line)
    return res, r

cases = []   # name, bytes, tracks or None, lines, head words
def mp4times(tracks):
    def f(i, j):
        t = tracks[i]; dts = j * t.dur - t.shift
        return (dts * 1000000 // t.scale if dts >= 0 else -(-dts * 1000000 // t.scale), (dts + t.samples[j][2]) * 1000000 // t.scale if dts + t.samples[j][2] >= 0 else -(-(dts + t.samples[j][2]) * 1000000 // t.scale), t.dur * 1000000 // t.scale)
    return f
def add(name, data, tracks, where, times, **head):
    p = films / name; p.write_bytes(data)
    cases.append((p, tracks, expect(tracks, where, times) if tracks else None, head))

av = [video(), sound()]
for name, kw in [("plain.mp4", {}), ("moov-last.mp4", {"moov_last": True}), ("co64.mp4", {"co64": True, "per_chunk": 1})]:
    d, w = mux.mp4(av, **kw); add(name, d, av, w, mp4times(av), format=1, whole=1, fragments=0)
shifted = [mux.Track("video", "h264", [(d, k, 2000 if j % 3 == 0 else 1000) for j, (d, k) in enumerate(pics)], 30000, 1000, width=320, height=240, conf=avcc, shift=1000), sound()]
d, w = mux.mp4(shifted); add("offsets.mp4", d, shifted, w, mp4times(shifted), format=1, whole=1)
for name, moofbase in [("frag.mp4", True), ("frag-offset.mp4", False)]:
    init, segs, w = mux.fmp4(av, base_is_moof=moofbase); add(name, init + b"".join(segs), av, w, mp4times(av), format=1, whole=0, fragments=1)

def webmtimes(tracks, lacing=0):
    def f(i, j):
        t = tracks[i]; dur = t.dur * 1000000000 // t.scale // 1000
        ms = int(j * t.dur * 1000 / t.scale + 0.5) * 1000
        return ms, ms, dur
    return f
if vp9:
    wv = [vvideo(), mux.Track("audio", "aac", [(f, True) for f in aac], 48000, 1024, rate=48000, chans=2, conf=asc)]
    for name, kw in [("plain.webm", {}), ("unknown.webm", {"unknown": True, "cues": False}), ("groups.webm", {"groups": True}),
                     ("xiph.webm", {"lacing": 1}), ("ebml-lacing.webm", {"lacing": 3})]:
        d, w, places = mux.webm(wv, **kw)
        lines = None
        add(name, d, wv, w, webmtimes(wv), format=2, fragments=1)
        if kw.get("lacing"):
            # frames of one lace are timed from its first one by the default duration
            cases[-1] = (cases[-1][0], wv, [l for l in cases[-1][2]], {"format": 2, "laced": 1})
d, w = mux.adts(aac)
a = [sound()]
def soundtimes(samples, rate): return lambda i, j: (j * samples * 1000000 // rate, j * samples * 1000000 // rate, (j + 1) * samples * 1000000 // rate - j * samples * 1000000 // rate)
add("tone.aac", d, a, [w], soundtimes(1024, 48000), format=4)
mp3 = b"".join(mux.units(au / "mp3.au")); frames = mux.mp3frames(mp3)
m = [mux.Track("audio", "mp3", [(mp3[p:p + n], True) for p, n, _, _ in frames], 48000, frames[0][2], rate=48000, chans=2)]
add("tone.mp3", mp3, m, [[(p, n) for p, n, _, _ in frames]], soundtimes(frames[0][2], 48000), format=3)
pcm = b"".join(struct.pack("<hh", int(12000 * math.sin(2 * math.pi * 440 * i / 48000)), int(12000 * math.sin(2 * math.pi * 880 * i / 48000))) for i in range(30000))
pieces = [pcm[i:i + 16384] for i in range(0, len(pcm), 16384)]
wt = [mux.Track("audio", "pcm", [(x, True) for x in pieces], 48000, 4096, rate=48000, chans=2)]
data = mux.wav(pcm, 48000, 2, extra=b"LIST" + struct.pack("<I", 5) + b"INFO!\0")
start = data.index(b"data" + struct.pack("<I", len(pcm))) + 8
(films / "tone.wav").write_bytes(data)
def wavtimes(i, j):
    a, b = j * 4096, j * 4096 + len(pieces[j]) // 4
    return a * 1000000 // 48000, a * 1000000 // 48000, b * 1000000 // 48000 - a * 1000000 // 48000
cases.append((films / "tone.wav", wt, expect(wt, [[(start + i * 16384, len(x)) for i, x in enumerate(pieces)]], wavtimes), {"format": 5}))

t0 = time.time()
for chunk, straight in ((1 << 22, False), (4096, False), (13, False), (4096, True), (977, True)):
    res, r = run([c[0] for c in cases], chunk, True, straight)
    for path, tracks, lines, head in cases:
        got = res.get(str(path), [])
        if not got: check(f"{path.name} chunk {chunk}", False, "no answer " + r.stderr[-300:]); continue
        words = got[0].split()
        h = dict(zip(words[0::2], words[1::2]))
        bad = [k for k, v in head.items() if k != "laced" and h.get(k) != str(v)]
        if not got[0].rstrip().endswith("bad"): bad.append("bad: " + got[0].split("bad", 1)[1])
        have = sorted(l for l in got if l.startswith("s "))
        if head.get("laced"):
            strip = lambda ls: sorted(" ".join(x.split()[:4] + x.split()[7:]) for x in ls)
            same = strip(have) == strip(lines)
        else: same = have == lines
        if not same:
            first = next((x for x in zip(have, lines) if x[0] != x[1]), None)
            bad.append(f"samples {len(have)}/{len(lines)} first {first}")
        ts = [l.split() for l in got if l.startswith("track ")]
        if [int(x[5]) for x in ts] != [CODEC.get(t.codec, 8) for t in tracks]: bad.append("codecs " + str([x[5] for x in ts]))
        check(f"{path.name} chunk {chunk}{' straight' if straight else ''}", not bad, "; ".join(bad) + " | " + got[0])
print(f"     {len(cases)} files, {sum(c[0].stat().st_size for c in cases) * 3} bytes read in {time.time() - t0:.1f} s")

# Windows' own sound files against Python's reader
import os
sysw = sorted(pathlib.Path(os.environ.get("WINDIR", "C:\\Windows"), "Media").glob("*.wav"))[:25]
res, r = run(sysw, 65536, False)
wrong = []
for p in sysw:
    try:
        with wave.open(str(p)) as f: want = f.getnframes() * 1000000 // f.getframerate(); ch = f.getnchannels(); rate = f.getframerate()
    except wave.Error: continue
    got = res.get(str(p), [""])
    if f"duration {want} " not in got[0] or not any(f"rate {rate} chans {ch}" in l for l in got): wrong.append((p.name, want, got[:2]))
check(f"{len(sysw)} sounds of Windows: length, rate, channels", not wrong, str(wrong[:3]))

# damaged files: none may stop or hang the program
rnd = random.Random(7)
good = [c[0].read_bytes() for c in cases]
bad_dir = out / "damaged"; bad_dir.mkdir(exist_ok=True)
paths = []
for i in range(500):
    b = bytearray(good[i % len(good)]); how = i // len(good) % 6
    n = len(b)
    heads = [k for k in range(0, n - 8) if b[k:k + 4] in (b"moov", b"trak", b"stbl", b"stsz", b"stco", b"stsc", b"stts", b"trun", b"tfhd", b"moof", b"avcC", b"esds", b"elst", b"data", b"fmt ")][:200]
    heads += [k for k in range(0, min(n, 400))]
    if how == 0: b = b[:rnd.randrange(1, n)]
    elif how == 1:
        for _ in range(rnd.randrange(1, 40)): k = rnd.choice(heads) + rnd.randrange(24); b[min(k, n - 1)] = rnd.randrange(256)
    elif how == 2:
        for _ in range(rnd.randrange(1, 8)):
            k = min(rnd.choice(heads) + rnd.choice((-4, 4, 8, 12, 16)), n - 8); k = max(k, 0)
            b[k:k + 4] = rnd.choice((b"\xff\xff\xff\xff", b"\x7f\xff\xff\xff", b"\x80\0\0\0", b"\0\0\0\0", b"\0\0\0\1", b"\x01\0\0\0"))
    elif how == 3: k = rnd.randrange(n); b[k:k] = b[rnd.randrange(n):][:rnd.randrange(1, 2000)]
    elif how == 4: k = rnd.randrange(n); del b[k:k + rnd.randrange(1, 500)]
    else: k = rnd.randrange(0, max(1, min(n, 2000))); b[k:k + 64] = rnd.randbytes(64)
    p = bad_dir / f"{i:03d}"; p.write_bytes(bytes(b[:200000])); paths.append(p)
t0 = time.time(); slow = []
for chunk in (65536, 37):
    try:
        res, r = run(paths, chunk)
        check(f"500 damaged files, chunk {chunk}: all read to the end", r.returncode == 0 and r.stdout.rstrip().endswith("end"), f"after {len(res)} files (the last one stops it): {r.stderr[-300:]}")
    except subprocess.TimeoutExpired: check(f"500 damaged files, chunk {chunk}", False, "hangs")
print(f"     damaged files in {time.time() - t0:.1f} s")
print("ALL GOOD" if not failed else f"{failed} FAILED"); sys.exit(1 if failed else 0)
