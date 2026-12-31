# The media process, locked, driven without a browser and without a sound: python -X utf8 test/media/play.py
import pathlib, re, subprocess, sys
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
sys.path.insert(0, str(here)); import build
films = root / "out" / "media" / "films"
if not (films / "plain.mp4").exists(): subprocess.run([sys.executable, "-X", "utf8", str(here / "check.py")], capture_output=True)
exe = build.make("play")
failed = 0
def run(film, *what):
    global failed
    r = subprocess.run([str(exe), str(films / film), *what], capture_output=True, text=True, encoding="utf8", errors="replace", timeout=40)
    n = {k: int(v) for k, v in re.findall(r"(units|seeked|ended|error|pictures|rising|first|last|peak) (-?\d+)", r.stdout.split("units ", 1)[-1].replace("first picture", "") if "units " in r.stdout else "")}
    m = re.search(r"sound (\d+) frames, peak (\d+), (\d+) waves, time (\d+) us, played (\d+) ms, processor (\d+) ms", r.stdout)
    if m: n.update(zip(("heard", "peak", "waves", "time", "wall", "cpu"), map(int, m.groups())))
    return n, r.stdout
def check(name, film, what, **want):
    global failed
    n, out = run(film, *what)
    bad = [f"{k} {n.get(k)} not {v}" for k, v in want.items() if not (v[0] <= n.get(k, -10**9) <= v[1] if isinstance(v, tuple) else n.get(k) == v)]
    print("ok  " if not bad else "FAIL", name, "; ".join(bad))
    if bad: print(out); failed += 1
    else: print("     " + out.strip().splitlines()[-1])
check("mp4 H.264 + AAC plays to its end", "plain.mp4", ["all"], ended=1, error=0, pictures=(85, 90), rising=(84, 89), last=89, waves=(1300, 1340), peak=(11000, 13000), time=(2990000, 3040000), wall=(2900, 3500))
check("a jump to 1.5 s shows picture 45", "plain.mp4", ["seek", "1500"], ended=1, first=45, last=89, waves=(640, 690), wall=(1400, 2000))
check("WebM VP9 + AAC", "plain.webm", ["all"], ended=1, error=0, pictures=(85, 90), last=89, waves=(1300, 1340))
check("twice the speed", "plain.mp4", ["speed", "2000"], ended=1, last=89, wall=(1400, 2100), heard=(70000, 76000))
check("muted: the clock goes on and only silence comes", "plain.mp4", ["mute"], ended=1, last=89, waves=(0, 2), peak=0, heard=(140000, 150000))
check("MP3", "tone.mp3", ["all"], ended=1, waves=(1300, 1400), peak=(11000, 13000))
check("WAV", "tone.wav", ["all"], ended=1, waves=(270, 280), peak=(11900, 12100), wall=(500, 1100))
check("AAC with ADTS heads", "tone.aac", ["all"], ended=1, waves=(1300, 1340))
print("ALL GOOD" if not failed else f"{failed} FAILED"); sys.exit(1 if failed else 0)
