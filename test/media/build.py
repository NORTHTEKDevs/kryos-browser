# Builds the encoder and the decoder probe into out/media: python -X utf8 test/media/build.py [enc probe]
import pathlib, shutil, subprocess, sys
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
sys.path.insert(0, str(here.parent))
import kb
def make(name):
    work = root / "out" / "media" / name; src = work / "src"; src.mkdir(parents=True, exist_ok=True)
    for f in src.glob("*.kry"): f.unlink()
    for n in kb.reach(root / "src", [here / (name + ".kry")]): shutil.copy(root / "src" / (n + ".kry"), src)
    shutil.copy(here / (name + ".kry"), src / "main.kry"); shutil.copy(root / "kryos.toml", work / "kryos.toml")
    exe = root / "out" / "media" / (name + ".exe")
    if exe.exists(): exe.unlink()
    r = subprocess.run(["sh", str(root / "kb.sh"), work.as_posix(), exe.as_posix()], capture_output=True, text=True, encoding="utf8", errors="replace", env={**__import__("os").environ, "KB_TURN": "1"})
    if not exe.exists(): print(r.stdout[-4000:], r.stderr[-2000:]); sys.exit(1)
    return exe
if __name__ == "__main__":
    for n in sys.argv[1:] or ["enc", "probe", "demux", "play"]: print(make(n))
