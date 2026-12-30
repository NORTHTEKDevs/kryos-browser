# Short list of the compiler's messages on standard input, one per line.
import re, sys  # nothing to say about warnings
t = sys.stdin.read(); b = re.split(r"(?m)^(?=error)", t)
for x in b[1:]:
    l = x.split("\n"); p = re.search(r"(\w+\.kry):(\d+)", x); s = re.search(r"(?m)^\s*\d* ?\| (.*)$", x)
    print((p[0] if p else "?"), re.sub(r"^error(\[\w+\])?: ", "", l[0])[:120], "|", s[1].strip()[:120] if s else "")
if not b[1:]: print("built" if not re.search("(?i)failed|panick|not found|denied|webgen:|traceback", t) else t[-600:])
