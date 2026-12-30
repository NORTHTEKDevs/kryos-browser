"""Puts the styles and icons of the browser's own pages (res/ui) into src/hres.kry."""
import os, re
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def q(s):
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("{", "\\{").replace("}", "\\}").replace("\n", "\\n")
    return '"' + s + '"'
def tight(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = re.sub(r"\s+", " ", s)
    return re.sub(r" ?([{};,]) ?", r"\1", s).strip()
out = ["// Written by tools/uigen.py from res/ui. Do not change it here."]
for n in ("vars", "bar", "pages"):
    out.append(f"let UI_{n.upper()} = " + q(tight(open(f"{here}/res/ui/{n}.css", encoding="utf8").read())))
out.append("// The picture with this name, 16 by 16.\nfn ui_icon(name: str) -> str {\n    let p = match name {")
for l in open(f"{here}/res/ui/icons.txt", encoding="utf8"):
    if l.strip():
        name, path = l.strip().split(" ", 1)
        path = re.sub(r"(\d\.\d*?)0+(?=[^\d])", lambda m: m.group(1).rstrip("."), path)
        out.append(f"        {q(name)} => {q(path)},")
out.append('        _ => ""\n    }\n    return "<svg width=16 height=16 viewBox=\\"0 0 16 16\\">" + p + "</svg>"\n}')
open(f"{here}/src/hres.kry", "w", encoding="utf8", newline="\n").write("\n".join(out) + "\n")
