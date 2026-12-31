# Time of a restyle of the whole page.  python test/css/bench.py --work DIR [--reps N] [--only NAME]
# DIR has the harness (t.exe) of test/css/check.py. Two pages:
#   site: 2100 elements as a Bootstrap 5 + Font Awesome page has them, about a dozen sheets. The two
#         libraries are read from out/muni/*.min.css when they are there (fetched once, not kept in
#         the repository); without them sheets of the same shape are written here.
#   wiki: a long article as Wikipedia has it (test/pages of the browser, only read).
import html.parser, pathlib, random, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run, large

ROOT = HERE.parent.parent
VOID = "area base br col embed hr img input link meta source track wbr".split()


def bootstrap_like():
    out = [large.BASE, large.GRID, large.COMPONENTS]
    colors = "primary secondary success danger warning info light dark".split()
    for c in colors:
        out.append(".btn-%s{color:#fff;background-color:#0d6efd;border-color:#0d6efd}.btn-%s:hover{background-color:#0b5ed7}.text-%s{color:#6c757d!important}.bg-%s{background-color:#f8f9fa!important}.border-%s{border-color:#dee2e6!important}.table-%s{--bs-table-bg:#cfe2ff;color:#000}.alert-%s{color:#055160;background-color:#cff4fc}" % ((c,) * 7))
    for bp, w in [("sm", 576), ("md", 768), ("lg", 992), ("xl", 1200), ("xxl", 1400)]:
        out.append("@media (min-width:%dpx){%s}" % (w, "".join(".col-%s-%d{flex:0 0 auto;width:%d%%}.m-%s-%d{margin:%dpx!important}.p-%s-%d{padding:%dpx!important}" % (bp, i, i * 8, bp, i, i, bp, i, i) for i in range(13))))
    return "".join(out)


def icons_like():
    return ".fa{font-family:'Font Awesome';display:inline-block}" + "".join(".fa-icon%d:before{content:'\\f%03x'}" % (i, i % 4095) for i in range(2000))


def site():
    lib = ROOT / "out" / "muni"
    have = [lib / "bootstrap.min.css", lib / "fontawesome.min.css"]
    sheets = [p.read_text(encoding="utf8", errors="replace") if p.exists() else f() for p, f in zip(have, (bootstrap_like, icons_like))]
    rng = random.Random(5)
    # the site's own sheets
    for n in range(10):
        rules = []
        for i in range(70):
            c = "s%d-%d" % (n, i % 40)
            rules.append(rng.choice([".%s{margin:0 0 %dpx;color:#%03x}" % (c, i, i * 37 % 4096), "#main .%s a{text-decoration:none}" % c, ".site-header .nav .%s>a:hover{opacity:.8}" % c,
                                     "@media (max-width:%dpx){.%s{display:none}}" % (500 + i * 7, c), ".%s ul li+li{border-top:1px solid #ddd}" % c, "body .%s h3,body .%s h4{font-weight:600}" % (c, c),
                                     "div.%s[data-x] span::after{content:' '}" % c, ".%s:nth-child(2n+1){background:#fafafa}" % c]))
        sheets.append(":root{--brand-%d:#135}\n" % n + "\n".join(rules))

    def icon():
        return '<i class="fa fas fa-%s" aria-hidden="true"></i>' % rng.choice(["house", "user", "bars", "phone", "search", "file", "icon%d" % rng.randrange(900)])

    def own():
        return "s%d-%d" % (rng.randrange(10), rng.randrange(40))

    menu = "".join('<li class="nav-item dropdown %s"><a class="nav-link dropdown-toggle" href="#">%s Menu %d</a><ul class="dropdown-menu">%s</ul></li>'
                   % (own(), icon(), i, "".join('<li><a class="dropdown-item" href="#">%s Entry %d</a></li>' % (icon(), j) for j in range(12))) for i in range(9))
    card = lambda i: '<div class="col-12 col-md-4 col-lg-3 mb-3 %s"><div class="card h-100 shadow-sm"><img class="card-img-top img-fluid" src="a.jpg" alt=""><div class="card-body d-flex flex-column"><h3 class="card-title h5">%s News %d</h3><p class="card-text text-muted">Some <strong>words</strong> about <a href="#" class="link-primary">a thing</a>.</p><a class="btn btn-primary mt-auto" href="#">Read %s</a></div></div></div>' % (own(), icon(), i, icon())
    body = ('<header class="site-header"><nav class="navbar navbar-expand-lg navbar-dark bg-dark"><div class="container-fluid"><a class="navbar-brand" href="#">City</a><ul class="navbar-nav me-auto">%s</ul></div></nav></header>' % menu
            + '<main id="main" class="container-xxl py-3"><div class="row g-3">%s</div><table class="table table-striped table-hover"><tbody>%s</tbody></table></main>'
            % ("".join(card(i) for i in range(72)), "".join('<tr><th scope="row">%d</th><td class="%s">%s cell</td><td><span class="badge rounded-pill bg-success">ok</span></td></tr>' % (i, own(), icon()) for i in range(30)))
            + '<footer class="bg-light py-4 %s"><div class="container"><div class="row">%s</div></div></footer>' % (own(), "".join('<div class="col-6 col-md-3"><h4>%s</h4><ul class="list-unstyled">%s</ul></div>' % (icon(), "".join('<li class="mb-1"><a href="#">%s Link %d</a></li>' % (icon(), j) for j in range(10))) for _ in range(4))))
    return sheets, "<html><head></head><body>%s</body></html>" % body


def wiki():
    pages = pathlib.Path.home() / "kryos-browser" / "test" / "pages"
    text = (pages / "wiki.html").read_text(encoding="utf8", errors="replace")
    return [(pages / "wiki.css").read_text(encoding="utf8", errors="replace")], text


class Lines(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.lines, self.open, self.count = [], [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script"):
            self.skip = tag
        line = "E %d 0 %s" % (len(self.open), tag)
        for k, v in attrs:
            line += " %s %s" % (run.word(k), run.word(v or ""))
        self.lines.append(line)
        self.count += 1
        if tag not in VOID:
            self.open.append(tag)

    def handle_endtag(self, tag):
        if tag in self.open:
            while self.open.pop() != tag:
                pass

    def handle_data(self, data):
        if self.open and data.strip() and self.open[-1] not in ("style", "script"):
            self.lines.append("T %d %s" % (len(self.open), run.word(data[:2000])))


def case(sheets, text):
    p = Lines()
    p.feed(text)
    return "\n".join(["S " + run.word(s) for s in sheets] + p.lines + ["END"]) + "\n", p.count


def main():
    a = sys.argv
    work = pathlib.Path(a[a.index("--work") + 1])
    reps = int(a[a.index("--reps") + 1]) if "--reps" in a else 10
    only = a[a.index("--only") + 1] if "--only" in a else ""
    bad = 0
    for name, page in (("site", site), ("wiki", wiki)):
        if not name.startswith(only):
            continue
        text, count = case(*page())
        f = work / ("bench-%s.txt" % name)
        f.write_text(text, encoding="utf8", newline="\n")
        r = subprocess.run([str(work / "t.exe"), "bench", str(f), str(reps)], capture_output=True, encoding="utf8", errors="replace", timeout=600)
        got = {l.split()[0]: l.split()[1:] for l in r.stdout.split("\n") if l and l != "DONE"}
        if "DONE" not in r.stdout:
            print("FAIL %s: %s" % (name, (r.stdout + r.stderr)[-500:]))
            bad += 1
            continue
        n, ms = int(got["full"][0]), int(got["full"][1])
        print("     %s: %d elements, sheets %s bytes read in %s ms, first styles %s ms" % (name, count, got["sheets"][0], got["sheets"][1], got["first"][1]))
        print("ok   %s: %.1f us an element restyled whole (%.1f ms per 1000 elements, %d restyles)" % (name, 1000.0 * ms / max(1, n), 1000.0 * ms / max(1, n), reps))
    print("ALL GOOD" if not bad else "%d FAILED" % bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
