"""release.py [check ...]: runs the checks of spec/features.json one after the other and says which features of
1.0 are proved. With names only those checks run; "RELEASE OK" needs all of them. What each one printed is in
out/release/<check>.txt. A check passes with exit code 0, one with "least" when the per cent it prints reach that."""
import json, os, pathlib, re, subprocess, sys, time
root = pathlib.Path(__file__).resolve().parents[1]; spec = json.loads((root / "spec/features.json").read_text(encoding="utf-8"))
out = root / "out/release"; out.mkdir(parents=True, exist_ok=True); checks = spec["checks"]
names = sys.argv[1:] or list(checks); good = {}
for n in names:
    c = checks[n]; t = time.time(); f = out / (n + ".txt")
    with open(f, "wb") as o: code = subprocess.run(["sh", "-c", c["run"]], cwd=root, stdout=o, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONIOENCODING="utf-8")).returncode
    text = f.read_text(encoding="utf-8", errors="replace"); last = next((l.strip() for l in reversed(text.splitlines()) if l.strip()), "")
    if "least" in c:
        m = re.search(r"= ([0-9.]+) %", text); good[n] = bool(m) and float(m[1]) >= c["least"]; last = (m[0][2:] if m else "no result") + f", wanted {c['least']} %"
    else: good[n] = code == 0
    print(("ok     " if good[n] else "FAILED ") + f"{n:12} {time.time() - t:6.0f} s  {last[:110]}", flush=True)
print()
for x in spec["features"]:
    missing = [c for c in x["checks"] if not good.get(c)]
    print(("ok     " if not missing else "open   ") + x["id"] + "  " + x["what"] + ("" if not missing else "   (" + ", ".join(missing) + ")"))
done = all(good.get(c) for c in checks)
print("RELEASE OK" if done else "NOT READY"); sys.exit(0 if done else 1)
