"""look.py [--exe FILE] [--edge] [--proof] [name ...]: how the real sites of spec/sites.txt look and feel, which the other checks
do not ask: do the pictures and the fonts of a page arrive, which scripts end with an error, how many pictures a second
does scrolling give, which steps take a tenth of a second or more. With --edge the same address is also shown by Edge
(without a window, with a profile of its own that is thrown away) and the two pictures are put side by side in
out/look/<name>.png, with a number for how far they are apart. Prints a line per site; judges nothing yet.
--proof: while it scrolls, the page process compares every picture that kept something with one made from nothing,
and every list of what to paint that was kept with one made again; a line with WRONG is a fault (ends with 1 then),
and the lines `there:` after it say which boxes the list has at that place. A page process that ends by itself
(a panic) is a fault in every mode: the page is gone from the window. Where a film plays nothing is compared:
its pictures come from another process and may have changed between the two paintings."""
import concurrent.futures as cf, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time
here = pathlib.Path(__file__).resolve().parent; root = here.parents[1]; args = sys.argv[1:]; exe = root / "out/browser/Kryos Browser.exe"
if "--exe" in args: i = args.index("--exe"); exe = pathlib.Path(args[i + 1]).resolve(); del args[i:i + 2]
edge = "--edge" in args; proof = "--proof" in args; args = [a for a in args if a not in ("--edge", "--proof")]
EDGE = pathlib.Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
sites = []
for l in (root / "spec/sites.txt").read_text(encoding="utf-8").splitlines():
    if l.strip() and l[0] != "#": c = [x.strip() for x in l.split(" | ")]; sites.append((c[0], c[1]))
if args: sites = [s for s in sites if s[0] in args]
out = root / "out/look"; out.mkdir(parents=True, exist_ok=True)
work = pathlib.Path(tempfile.mkdtemp(prefix="kb-look-")); prog = work / "browser.exe"; shutil.copy(exe, prog)
# What the page itself can tell: pictures that did not come, the state of its fonts, what it has besides.
ASK = ("eval (() => { const im = [...document.images].filter(i => i.currentSrc || i.src); const near = im.filter(i => i.getBoundingClientRect().top < innerHeight * 2 && i.loading != 'lazy'); "
       "const bad = near.filter(i => !(i.complete && i.naturalWidth > 0)); const f = {}; let faces = 0; try { for (const x of document.fonts) { faces++; f[x.status] = (f[x.status] || 0) + 1 } } catch (e) { f.error = '' + e } "
       "const used = new Set(); for (const e of [...document.querySelectorAll('h1,h2,h3,p,a,li,span,button')].slice(0, 400)) used.add(getComputedStyle(e).fontFamily.split(',')[0].trim().replace(/[\"']/g, '')); "
       "const have = new Set(); try { for (const x of document.fonts) if (x.status == 'loaded') have.add(x.family.replace(/[\"']/g, '')) } catch (e) {} const declared = new Set(); try { for (const x of document.fonts) declared.add(x.family.replace(/[\"']/g, '')) } catch (e) {} "
       "return 'LOOK ' + JSON.stringify({imgs: near.length, bad: bad.length, badsrc: bad.slice(0, 3).map(i => (i.currentSrc || i.src).slice(0, 110)), faces, fonts: f, "
       "missing: [...used].filter(u => declared.has(u) && !have.has(u)).slice(0, 6), video: document.querySelectorAll('video').length, canvas: document.querySelectorAll('canvas').length, "
       "bg: [...document.querySelectorAll('*')].slice(0, 3000).filter(e => getComputedStyle(e).backgroundImage.includes('url(')).length, high: Math.round(document.documentElement.scrollHeight)}) })()")
SCROLL = "eval { let n = 0, t = performance.now(); (function f() { scrollBy(0, 60); n++; if (performance.now() - t < 2000) requestAnimationFrame(f); else console.log('pictures', n / 2) })() }"


def ours(s):
    name, url = s
    L = ["window 1280 800", "go " + url, "idle 25000", "time idle", "wait 1500", ASK, "wait 200", f"shot {out.as_posix()}/{name}.bmp", SCROLL, "wait 4500"]     # (2 s of scrolling; a stall of a second at its end must not cost the number)
    f = work / (name + ".txt"); f.write_text("\n".join(L), encoding="utf-8")
    try: r = subprocess.run([str(prog), "--home", str(root / "out/browser"), "--folder", "none", "--test", str(f), "--log", "1000000" if proof else "100"], capture_output=True, timeout=240 if proof else 120, creationflags=0x08000000); o = r.stdout.decode("utf-8", "replace"); err = r.stderr.decode("utf-8", "replace"); end = r.returncode
    except subprocess.TimeoutExpired as e: o = (e.stdout or b"").decode("utf-8", "replace"); err = (e.stderr or b"").decode("utf-8", "replace"); end = "never"
    (out / (name + ".txt")).write_text(o, encoding="utf-8")
    m = re.search(r"LOOK (\{.*\})", o); d = {}
    if m:
        try: d = json.loads(m[1])
        except ValueError: d = {}
    idle = re.search(r"time (\d+) idle", o); pics = re.search(r"pictures ([0-9.]+)", o)
    slow = sorted(((int(x[2]), x[1].strip()) for x in re.finditer(r"^(?:console )?\d+ (.*?): (\d+) ms\s*$", o, re.M)), reverse=True)
    errors = [l.split("Uncaught", 1)[1].strip()[:90] for l in o.splitlines() if "Uncaught" in l]
    wrong = [l.strip()[:200] for l in o.splitlines() if "WRONG" in l]
    # a page process that ended by itself (a panic ends it with 98): the page is gone from the window
    died = [l.strip()[:120] for l in o.splitlines() if re.search(r"page ended: code (?!0\b|9\b)\d+", l)] + [l.strip()[:200] for l in (err + "\n" + o).splitlines() if re.search(r"panic|out of bounds|integer overflow|kryos: ", l)]
    return name, end, d, int(idle[1]) / 1000 if idle else None, float(pics[1]) if pics else None, slow, errors, "still busy" in o, wrong, died


def theirs(s):
    name, url = s; prof = work / ("edge-" + name); png = out / (name + ".edge.png"); png.unlink(missing_ok=True)
    try: subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--mute-audio", f"--user-data-dir={prof}", "--window-size=1280,713", "--virtual-time-budget=20000",
                         f"--screenshot={png}", url], capture_output=True, timeout=90, creationflags=0x08000000)
    except subprocess.TimeoutExpired: pass
    shutil.rmtree(prof, ignore_errors=True)


def apart(name):
    """the two pictures side by side as out/look/<name>.png, and how far apart they are (0 the same, 100 black against white)"""
    from PIL import Image, ImageChops, ImageStat
    a = out / (name + ".bmp"); b = out / (name + ".edge.png")
    if not a.is_file() or not b.is_file(): return None
    x = Image.open(a).convert("RGB"); y = Image.open(b).convert("RGB")
    x = x.crop((0, x.height - 713, 1280, x.height)) if x.height >= 713 else x; y = y.crop((0, 0, 1280, min(713, y.height)))
    both = Image.new("RGB", (1280, 360), "white"); both.paste(x.resize((636, 354)), (0, 3)); both.paste(y.resize((636, 354)), (644, 3)); both.save(out / (name + ".png"))
    g = lambda p: p.convert("L").resize((128, 71))
    return ImageStat.Stat(ImageChops.difference(g(x), g(y))).mean[0] * 100 / 255


if edge and EDGE.is_file():
    with cf.ThreadPoolExecutor(3) as ex: list(ex.map(theirs, sites))
faults = 0
for s in sites:
    name, end, d, idle, pics, slow, errors, busy, wrong, died = ours(s)
    faults += len(wrong) + len(died)
    far = apart(name) if edge else None; fonts = d.get("fonts", {})
    line = f"{name:16}"
    line += f" ended {end}" if end != 0 else ""
    line += " | no answer" if not d else f" | pictures {d['imgs'] - d['bad']}/{d['imgs']}" + (f" fonts {fonts.get('loaded', 0)}/{d['faces']}" + (f" ({fonts.get('error', 0)} failed)" if fonts.get("error") else "") if d.get("faces") else " fonts -")
    line += f" | idle {idle:.1f} s" if idle is not None else " | never idle"
    line += " busy" if busy else ""
    line += f" | scroll {pics:.0f}/s" if pics is not None else " | scroll ?"
    line += f" | slow {len(slow)}" + (f", worst {slow[0][0]} ms {slow[0][1][:40]}" if slow else "")
    line += f" | {len(errors)} script errors" if errors else ""
    line += f" | apart {far:.0f}" if far is not None else ""
    print(line, flush=True)
    if d.get("badsrc"): print("      pictures missing: " + "  ".join(d["badsrc"]))
    if d.get("missing"): print("      fonts used but not loaded: " + ", ".join(d["missing"]))
    if d.get("video"): print(f"      {d['video']} video")
    for e in errors[:3]: print("      error: " + e)
    for x in died[:3]: print("      THE PAGE ENDED BY ITSELF: " + x)
    if proof: print(f"      {len(wrong)} times WRONG" + ("".join("\n        " + x for x in wrong[:3]) if wrong else ""), flush=True)
shutil.rmtree(work, ignore_errors=True)
if proof or faults: print("ALL GOOD" if not faults else f"{faults} FAILED"); sys.exit(1 if faults else 0)
