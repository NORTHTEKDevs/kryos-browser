# The decoders of Windows behind the lock of page processes: python -X utf8 test/media/probe.py
# Makes streams with Windows' encoders, then decodes them in a free and in a locked process (which
# made its decoders before the lock, as the media process does).
import pathlib, subprocess, sys
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
sys.path.insert(0, str(here)); import build
au = root / "out" / "media" / "au"; au.mkdir(parents=True, exist_ok=True)
enc = build.make("enc"); probe = build.make("probe")
print(subprocess.run([str(enc), str(au)], capture_output=True, text=True, timeout=60).stdout, end="")
r = subprocess.run([str(probe), str(au)], capture_output=True, text=True, encoding="utf8", errors="replace", timeout=120)
print(r.stdout, end="")
failed = 0
locked = r.stdout[r.stdout.find("--- --locked"):]
for name, want in [("h264", "90 pictures"), ("aac", "Hz 2 ch"), ("mp3", "Hz 2 ch"), ("vp9", "90 pictures"), ("hevc", "90 pictures")]:
    if not (au / (name + ".au")).exists(): print("skip", name, "(no encoder here)"); continue
    lines = [l for l in locked.splitlines() if l.startswith("--locked " + name + " ")]
    good = len(lines) == 2 and all(want in l and "gave up" not in l and "refused" not in l and ("with their number" not in l or "90 with their number" in l) for l in lines)
    print("ok  " if good else "FAIL", name, "decodes in the locked process")
    failed += not good
print("ALL GOOD" if not failed else f"{failed} FAILED"); sys.exit(1 if failed else 0)
