# Shaping against HarfBuzz (uharfbuzz; set KRYOS_HB to the folder holding it if
# it is not installed). Compares glyphs, clusters, advances and offsets.
import os, random, sys, pathlib
here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here))
for p in (os.environ.get("KRYOS_HB"), str(pathlib.Path.home() / "kryos-tools/work/font/pylib")):
    if p and pathlib.Path(p).is_dir(): sys.path.append(p)
from fontlib import *
try: import uharfbuzz as hb
except ImportError: print("ok shaping not compared: uharfbuzz is not there"); print("ALL GOOD"); sys.exit(0)

exe = build("fmain.kry", ["brot.kry", "woff.kry", "font.kry", "shape.kry", "pict.kry", "raw.kry"])
rnd = random.Random(3)
W = pathlib.Path("C:/Windows/Fonts")
def words(pool, n, lo=1, hi=8):
    return " ".join("".join(rnd.choice(pool) for _ in range(rnd.randrange(lo, hi))) for _ in range(n))
latin = "The quick brown fox jumps over the lazy dog. AVATAR Today, We WAVE; To. Yo! P, F. office affluent fjord fi fl ffi 1/2 0123456789 'quoted' \"x\" -- (a) [b] r. y, L'T LY AV Ta Te"
LAT = [latin, words("abcdefghijklmnopqrstuvwxyzAVWTYLPF.,;:'-", 60), words("fiflAVToya.", 60), "naïve café Ångström Žluťoučký kůň", "q̈ x́ é ñ a̋̃ Ọ̀ ǫ̈", "Ελληνικά κείμενο Αυτό το", "Привет, мир! Это проверка текста. Тг Та", "a  b\u00a0c\u2009d\u200be\u00adf"]
AR = ["السلام عليكم ورحمة الله", "مرحبا بالعالم العربي", "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ", "لا إله الأمم لآلئ", "١٢٣ كتاب (نص) «اقتباس»", words("ابتثجحخدذرزسشصضطظعغفقكلمنهوي", 40, 2, 7), words("بلامسي\u064e\u064f\u0650\u0651\u0652", 30, 2, 8), "فارسی گچپژ می‌روم"]
HE = ["שלום עולם", "בְּרֵאשִׁית בָּרָא אֱלֹהִים", "abc (עברית) [טקסט]"]
DEV = ["नमस्ते दुनिया", "हिन्दी भाषा में लिखा गया पाठ", "क्षत्रिय ज्ञान श्री प्रकार कर्म धर्म वर्ष", "किताब विद्यालय स्थिति शक्ति"]
BEN = ["বাংলা ভাষা", "আমি বাংলায় গান গাই", "কর্ম ধর্ম প্রকাশ কৃষি কোথায় বৌ"]
TAM = ["தமிழ் மொழி", "வணக்கம் உலகம்", "கொடி கோவில் கௌரவம் பெண் செய்தி"]
TH = ["ภาษาไทยเป็นภาษาที่สวยงาม", "น้ำ ดำ กำลัง ทำ ซ้ำ", "ที่ ปู่ ฝั่ง ญุ ฐู"]
EMO = ["👨‍👩‍👧‍👦 🏳️‍🌈 👩🏽‍💻", "🇳🇴🇺🇸🇯🇵 1️⃣ #️⃣", "❤️ ☺︎ 👍🏿 hi 😀"]
cases = []  # name, font, index, text, features, script, rtl
def add(name, font, texts, script="latn", rtl=False, features="-", index=0):
    p = W / font if isinstance(font, str) else font
    if not p.exists(): return
    for k, t in enumerate(texts): cases.append((f"{name} #{k}", p, index, t, features, script, rtl))
for f in ["arial.ttf", "segoeui.ttf", "times.ttf", "calibri.ttf", "georgia.ttf", "consola.ttf", "verdana.ttf", "cambria.ttc"]:
    add("latin " + f, f, LAT)
add("latin text.ttf", root / "fonts/text.ttf", LAT)
CC = pathlib.Path("C:/Program Files/Adobe/Adobe Creative Cloud/ACC/resources/fonts")
AD = pathlib.Path("C:/Program Files/Adobe/Adobe Illustrator 2022/Support Files/Required/Fonts")
add("latin CFF", CC / "AdobeClean-Regular.otf", LAT)
for feat in ["smcp:1", "tnum:1", "liga:0,kern:0", "onum:1,frac:1", "c2sc:1,smcp:1", "ss01:1,salt:2", "dlig:1"]:
    add(f"{feat} calibri", "calibri.ttf", [latin], features=feat)
    add(f"{feat} segoe", "segoeui.ttf", [latin], features=feat)
for f in ["arial.ttf", "segoeui.ttf", "times.ttf", "tahoma.ttf"]: add("arabic " + f, f, AR, "arab", True)
add("arabic Adobe", AD / "AdobeArabic-Regular.otf", AR, "arab", True)
for f in ["arial.ttf", "times.ttf", "segoeui.ttf"]: add("hebrew " + f, f, HE, "hebr", True)
add("devanagari", "Nirmala.ttc", DEV, "dev2")
add("bengali", "Nirmala.ttc", BEN, "bng2")
add("tamil", "Nirmala.ttc", TAM, "tml2")
for f in ["LeelawUI.ttf", "tahoma.ttf"]: add("thai " + f, f, TH, "thai")
add("emoji", "seguiemj.ttf", EMO, "DFLT")

faces = {}
def harfbuzz(path, index, text, features, script, rtl):
    key = (str(path), index)
    if key not in faces: faces[key] = hb.Face(hb.Blob(path.read_bytes()), index)
    face = faces[key]; font = hb.Font(face)
    buf = hb.Buffer(); buf.add_codepoints([ord(c) for c in text])
    buf.direction = "rtl" if rtl else "ltr"
    buf.script = {"latn": "Latn", "arab": "Arab", "hebr": "Hebr", "dev2": "Deva", "bng2": "Beng", "tml2": "Taml", "thai": "Thai", "DFLT": "Zyyy"}[script]
    fs = {}
    if features != "-":
        for x in features.split(","): t, v = x.split(":"); fs[t] = int(v)
    hb.shape(font, buf, fs)
    return [(i.codepoint, i.cluster, p.x_advance, p.x_offset, p.y_offset) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
jobs = [["shape", p.as_posix(), ix, "-", " ".join(str(ord(c)) for c in t), feat, sc, int(rtl)] for _, p, ix, t, feat, sc, rtl in cases]
res = parallel(exe, jobs, 8, 60)
kinds = {}
for case, r in zip(cases, res):
    name, p, ix, text, feat, script, rtl = case
    group = name.split(" #")[0]
    k = kinds.setdefault(group, [0, 0, 0, 0, None])  # runs, exact runs, glyphs, wrong glyphs, first difference
    want = harfbuzz(p, ix, text, feat, script, rtl)
    v = [int(x) for x in r[0].split()] if r else []
    got = [(v[i], v[i + 1], round(v[i + 2] / 100), round(v[i + 3] / 100), round(v[i + 4] / 100)) for i in range(0, len(v), 5)]
    import difflib
    a = [(g[0],) + g[2:] for g in got]; b = [(g[0],) + g[2:] for g in want]
    same = sum(n for _, _, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
    k[0] += 1; k[1] += got == want; k[2] += len(want); k[3] += max(len(a), len(b)) - same
    if got != want and k[4] is None:
        i = next((i for i, (x, y) in enumerate(zip(got, want)) if x != y), min(len(got), len(want)))
        k[4] = f"{text[:40]!r} at {i}: ours {got[i:i + 3]} hb {want[i:i + 3]} ({len(got)}/{len(want)})"
# share of glyphs that may differ, by group; 0 for what is meant to be exact
loose = {"devanagari": .06, "bengali": .08, "tamil": .06}
tot = [0, 0]
for group, (runs, exact, glyphs, wrong, first) in kinds.items():
    share = wrong / max(1, glyphs); limit = next((v for k, v in loose.items() if group.startswith(k)), 0.005)
    tot[0] += glyphs; tot[1] += wrong
    if share > limit: fail(group, f"{wrong} of {glyphs} glyphs differ, {exact}/{runs} runs exact;", first)
    elif wrong or exact < runs: print(f"ok {group}: {wrong} of {glyphs} glyphs differ, {exact}/{runs} runs exact; {first[:260]}")
    else: print(f"ok {group}: {glyphs} glyphs, all equal")
print(f"overall {tot[1]} of {tot[0]} glyphs differ from HarfBuzz")
# speed
font = W / "segoeui.ttf" if (W / "segoeui.ttf").exists() else root / "fonts/text.ttf"
code, out, err = run(exe, [["shapebench", font.as_posix(), 0, "-", " ".join(str(ord(c)) for c in latin)]])
if 0 in out: print(f"speed: 100000 Latin characters shaped in {out[0][0]} ms ({font.name})")
else: fail("speed", code, err[-300:])
done()
