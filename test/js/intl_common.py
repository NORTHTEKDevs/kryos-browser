# Common date and number formats of many locales against node's answers, kept in
# intl_common.txt (made by "node test/js/intl_common.js"), so this runs without node.
#   python test/js/intl_common.py <script runner> [locale ...]
import sys, subprocess, pathlib, collections
here = pathlib.Path(__file__).parent
want = here.joinpath("intl_common.txt").read_text(encoding="utf-8").splitlines()
got = subprocess.run([str(pathlib.Path(sys.argv[1]).resolve()), str(here / "intl_common.js")], capture_output=True, timeout=600).stdout.decode("utf-8", "replace").splitlines()
got = got[:len(want)] + [""] * (len(want) - len(got))
bad = collections.Counter(w.split(" ")[0] for w, g in zip(want, got) if w != g)
show = sys.argv[2:]
for w, g in zip(want, got):
    if w != g and w.split(" ")[0] in show:
        print(ascii(g)[1:-1], "|", ascii(w.split(" ", 2)[2])[1:-1])
print(", ".join("%s %d" % p for p in sorted(bad.items(), key=lambda p: -p[1])))
print("%d of %d differ" % (sum(bad.values()), len(want)))
