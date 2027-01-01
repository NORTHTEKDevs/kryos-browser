"""setup.py [exe]: puts the browser on the computer and takes it off again, into a folder of its own and below
HKCU\\Software\\KryosBrowserTest, so nothing of the real person is touched. Also looks into the program file."""
import os, pathlib, shutil, struct, subprocess, sys, tempfile, time, winreg
root = pathlib.Path(__file__).resolve().parents[2]; exe = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else root / "out/browser/Kryos Browser.exe").resolve()
base = pathlib.Path(tempfile.mkdtemp(prefix="kb-setup-")); own = "Software\\KryosBrowserTest"; bad = 0


def say(ok, what):
    global bad; bad += not ok; print(("ok   " if ok else "FAIL ") + what)
def value(path, name=""):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, own + "\\" + path) as k: return winreg.QueryValueEx(k, name)[0]
    except OSError: return None
def run(prog, *a): return subprocess.run([str(prog), *a, "--setup-test", str(base)], capture_output=True, timeout=60, cwd=base, creationflags=0x08000000)


b = exe.read_bytes(); pe = struct.unpack_from("<I", b, 60)[0]
say(struct.unpack_from("<H", b, pe + 92)[0] == 2, "a program for windows: no black box opens")
say("PerMonitorV2".encode() in b, "tells Windows that it draws for every screen itself")
say("ProductVersion".encode("utf-16-le") in b, "says its version")
first = base / "KryosBrowserSetup.exe"; shutil.copy(exe, first); data = base / "Data"; data.mkdir(); (data / "bookmarks").write_text("x")
r = run(first, "--install", "--quiet", "--desktop"); prog = base / "Programs/Kryos Browser/Kryos Browser.exe"
say(r.returncode == 0 and b"installed" in r.stdout, f"--install: {r.returncode} {r.stdout[-80:]!r}")
say(prog.is_file() and prog.read_bytes() == b, "the program is in its folder")
for f in ("Menu", "Desktop"):
    l = base / f / "Kryos Browser.lnk"; say(l.is_file() and "Kryos Browser.exe".encode("utf-16-le") in l.read_bytes(), f"shortcut in {f}")
say(value("Classes\\KryosBrowserPage\\shell\\open\\command") == f'"{prog}" "%1"', "opens pages")
cap = "Clients\\StartMenuInternet\\Kryos Browser\\Capabilities"
say(value(cap + "\\URLAssociations", "https") == "KryosBrowserPage" and value("RegisteredApplications", "Kryos Browser") == own + "\\" + cap, "can be the default browser")
gone = "Microsoft\\Windows\\CurrentVersion\\Uninstall\\Kryos Browser"
say(value(gone, "UninstallString") == f'"{prog}" --uninstall' and value(gone, "EstimatedSize") > 1000, "is in the list of programs")
# it needs nothing but its one file
(base / "t.list").write_text("window 600 400\ngo kryos:licences\nidle\ntabs\n")
r = subprocess.run([str(prog), "--folder", "none", "--test", str(base / "t.list")], capture_output=True, timeout=60, cwd=base, creationflags=0x08000000)
say(b"Licences" in r.stdout and r.returncode == 0, "runs alone from its folder")
# an update while it runs
(base / "u.list").write_text("window 600 400\ngo kryos:newtab\nidle\nwait 6000\n")
p = subprocess.Popen([str(prog), "--folder", "none", "--test", str(base / "u.list")], stdout=subprocess.DEVNULL, creationflags=0x08000000); time.sleep(2)
r = run(first, "--install", "--quiet"); say(r.returncode == 0 and prog.is_file() and p.poll() is None, "an update while it runs"); p.wait(60)
# a new version that was fetched takes over at the next start (src/hupdate.kry); one that is not the signed file does not
import hashlib
sys.path.insert(0, str(root / "tools")); sys.dont_write_bytecode = True
import sign
key = sign.secret(root / "test/update/key.txt"); new = b + b"KRYOS BROWSER, THE NEXT ONE"; prof = base / "Profile"; upd = prof / "update"
def waiting(body, who=key, version="9.9.9"):
    upd.mkdir(parents=True, exist_ok=True); (upd / "next.exe").write_bytes(body)
    (upd / "next.txt").write_bytes(sign.note(who, version, len(new), hashlib.sha256(new).hexdigest(), "https://example.org/next.exe"))
def start():
    r = subprocess.run([str(prog), "--setup-test", str(base), "--folder", str(prof), "--test", str(base / "t.list")], capture_output=True, timeout=60, cwd=base, creationflags=0x08000000)
    for i in range(60):
        if not (upd / "next.txt").exists(): break
        time.sleep(.25)
    time.sleep(.5); return r
old = prog.read_bytes()
waiting(new[:-1] + b"x"); r = start(); say(prog.read_bytes() == old and b"Licences" in r.stdout and not (upd / "next.exe").exists(), "a fetched program that is not the signed one: cleared away, the browser starts as it is")
waiting(new, who=12345); r = start(); say(prog.read_bytes() == old and b"Licences" in r.stdout and not (upd / "next.exe").exists(), "a note signed by somebody else: cleared away")
waiting(new, version="0.9.0"); r = start(); say(prog.read_bytes() == old and b"Licences" in r.stdout and not (upd / "next.exe").exists(), "an older version: cleared away")
waiting(new); r = start(); say(prog.read_bytes() == new and b"Licences" not in r.stdout, "the signed new version takes the place of the old one, which ends")
r = start(); say(prog.read_bytes() == new and b"Licences" in r.stdout and not (upd / "next.exe").exists(), "the next start is the new version's, and nothing waits any more")
r = run(prog, "--uninstall", "--quiet"); say(b"removed" in r.stdout, "--uninstall")
for i in range(40):
    if not prog.parent.exists(): break
    time.sleep(.25)
say(not prog.parent.exists(), "program and folder are gone"); say(not (base / "Menu/Kryos Browser.lnk").exists() and not (base / "Desktop/Kryos Browser.lnk").exists(), "shortcuts are gone")
say(value(gone, "DisplayName") is None and value(cap, "ApplicationName") is None and value("Classes\\KryosBrowserPage") is None, "the registry is clean"); say((data / "bookmarks").exists(), "bookmarks stay unless asked")


def cut(path):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_ALL_ACCESS) as k:
        while True:
            try: cut(path + "\\" + winreg.EnumKey(k, 0))
            except OSError: break
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)
try: cut(own)
except OSError: pass
shutil.rmtree(base, ignore_errors=True); print("ALL GOOD" if not bad else f"{bad} FAILED"); sys.exit(1 if bad else 0)
