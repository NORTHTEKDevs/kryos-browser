"""Turns res/ua.css into src/csua.kry: python res/csua.py [project folder]"""
import os
import re
import sys

root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
css = open(os.path.join(root, "res", "ua.css"), encoding="utf-8").read()
css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
lines = [x.strip() for x in css.split("\n") if x.strip()]


def lit(s):
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("{", "\\{").replace("}", "\\}")


out = ["// Made from res/ua.css by res/csua.py. Do not edit.", "fn cs_ua_text() -> str {", "    let parts: [str] = []"]
out += ['    push(parts, "%s")' % lit(x) for x in lines]
out += ['    return join(parts, "\\n")', "}"]
open(os.path.join(root, "src", "csua.kry"), "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
