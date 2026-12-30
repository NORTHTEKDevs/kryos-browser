"""lists.py file.ll: which functions copy a whole list (KRYOS_KEEP_LL=1 keeps the .ll of a build in /tmp).
A copy is wanted where a list is really taken over; in f(h)[..], h[g(h)] with a g that writes, or
let x = big[i] it is hidden, and costs as much as the list is long."""
import re, sys, collections
f = None; got = collections.defaultdict(collections.Counter)
for l in open(sys.argv[1], encoding="utf-8", errors="replace"):
    if l.startswith("define"): f = re.search(r'@("[^"]+"|[\w.$]+)\(', l)[1]
    elif "call" in l:
        m = re.search(r"@(__kryos_[pv]copy_\w+)", l)
        if m and not f.startswith("__kryos_"): got[m[1].replace("__kryos_", "")][f] += 1
for k in sorted(got, key=lambda k: -sum(got[k].values())):
    print(f"{k}: " + " ".join(n if v == 1 else f"{n}*{v}" for n, v in got[k].most_common()))
