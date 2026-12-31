"""Puts the PDF viewer's page (res/pdf and the colours of res/ui) into src/pdfres.kry."""
import os, re
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def q(s):
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("{", "\\{").replace("}", "\\}").replace("\n", "\\n")
    return '"' + s + '"'
def tight(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = re.sub(r"\s+", " ", s)
    return re.sub(r" ?([{};,]) ?", r"\1", s).strip()
def read(p): return open(f"{here}/{p}", encoding="utf8").read()
page = read("res/pdf/view.html").replace("\n<", "<")
page = page.replace("/*CSS*/", tight(read("res/ui/vars.css") + read("res/pdf/view.css")))
js = "\n".join(l.strip() for l in read("res/pdf/view.js").split("\n") if l.strip() and not l.strip().startswith("//"))
page = page.replace("/*JS*/", js)
open(f"{here}/src/pdfres.kry", "w", encoding="utf8", newline="\n").write(
    "// Written by tools/pdfres.py from res/pdf. Do not change it here.\nlet PDV_PAGE = " + q(page) + "\n")
