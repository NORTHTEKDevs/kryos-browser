# Makes src/winfonts.kry: the fonts that come with Windows, as pages may name them. Reads C:/Windows/Fonts.
# Only these are shown to pages: what somebody installed would tell sites who they are.
import os, pathlib, struct
root = pathlib.Path(__file__).resolve().parent.parent; d = "C:/Windows/Fonts"
WITH = """Arial|Bahnschrift|Calibri|Cambria|Cambria Math|Candara|Comic Sans MS|Consolas|Constantia|Corbel|Courier New|Ebrima|Franklin Gothic Medium|Gabriola|Gadugi|Georgia|Impact|Ink Free|Javanese Text|Leelawadee UI|Lucida Console|Lucida Sans Unicode|Malgun Gothic|Microsoft Himalaya|Microsoft JhengHei|Microsoft JhengHei UI|Microsoft New Tai Lue|Microsoft PhagsPa|Microsoft Sans Serif|Microsoft Tai Le|Microsoft YaHei|Microsoft YaHei UI|Microsoft Yi Baiti|MingLiU-ExtB|MingLiU_HKSCS-ExtB|PMingLiU-ExtB|Mongolian Baiti|MS Gothic|MS PGothic|MS UI Gothic|MV Boli|Myanmar Text|Nirmala UI|Nirmala Text|NSimSun|Palatino Linotype|Segoe Fluent Icons|Segoe MDL2 Assets|Segoe Print|Segoe Script|Segoe UI|Segoe UI Emoji|Segoe UI Historic|Segoe UI Symbol|Segoe UI Variable|SimSun|SimSun-ExtB|Sitka|Sylfaen|Symbol|Tahoma|Times New Roman|Trebuchet MS|Verdana|Webdings|Wingdings|Yu Gothic|Yu Gothic UI""".split("|")
SAME = {"helvetica": "arial", "times": "times new roman", "courier": "courier new", "ms shell dlg": "microsoft sans serif", "ms shell dlg 2": "tahoma"}
def names(b, o):
    n, s = struct.unpack(">HH", b[o + 2:o + 6]); out = {}
    for i in range(n):
        p, e, l, nid, ln, of = struct.unpack(">6H", b[o + 6 + i * 12:o + 18 + i * 12])
        if p == 3 and nid in (1, 16): out.setdefault(nid, {})[l] = b[o + s + of:o + s + of + ln].decode("utf-16-be", "replace")
    return out
rows = []
for f in sorted(os.listdir(d)):
    if not f.lower().endswith((".ttf", ".ttc", ".otf")): continue
    b = open(f"{d}/{f}", "rb").read(); offs = [0]
    if b[:4] == b"ttcf": n = struct.unpack(">I", b[8:12])[0]; offs = struct.unpack(f">{n}I", b[12:12 + 4 * n])
    for i, o in enumerate(offs):
        t = {}
        for k in range(struct.unpack(">H", b[o + 4:o + 6])[0]): tag, _, of, ln = struct.unpack(">4sIII", b[o + 12 + k * 16:o + 28 + k * 16]); t[tag] = of
        nm = names(b, t[b"name"]); q = t[b"OS/2"]; w, wd = struct.unpack(">HH", b[q + 4:q + 8]); slant = struct.unpack(">H", b[q + 62:q + 64])[0] & 1
        lo = hi = w
        if b"fvar" in t:
            q = t[b"fvar"]; ao, _, ac, asz = struct.unpack(">4H", b[q + 4:q + 12])
            for a in range(ac):
                tg, mn, df, mx = struct.unpack(">4siii", b[q + ao + a * asz:q + ao + a * asz + 16])
                if tg == b"wght": lo, hi = mn >> 16, mx >> 16
        fam = nm.get(16) or nm[1]; main = fam.get(1033) or list(fam.values())[0]
        if main not in WITH: continue
        for x in sorted({z.lower() for z in list(fam.values()) + list(nm[1].values())}):
            if wd != 5 and x == main.lower(): continue
            r = f"{x}|{lo}|{hi}|{slant}|{f}|{i}"
            if r not in rows: rows.append(r)
rows += [s + r[len(g):] for s, g in SAME.items() for r in list(rows) if r.startswith(g + "|")]
o = ["// Made by tools/winfonts.py: the fonts that come with Windows. Do not edit.", "// family|lightest weight|heaviest|slanted|file|number in the file", "fn wf_rows() -> [str] {", "    let t: [str] = []"]
for i in range(0, len(rows), 40): o.append('    push(t, "' + ";".join(rows[i:i + 40]) + '")')
o += ['    return split(join(t, ";"), ";")', "}"]
(root / "src/winfonts.kry").write_text("\n".join(o) + "\n", encoding="utf8", newline="\n"); print(len(rows), "rows")
