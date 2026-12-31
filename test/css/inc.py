# Restyling only what changed must give what restyling everything gives. Random
# pages with shadow trees are changed at random; after some steps every value is
# noted, everything is styled again from nothing, and the two are compared.
#   python test/css/inc.py --work DIR [--runs N] [--seed S]
import pathlib, random, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run

CLASSES = "a b c d".split()
TAGS = "div div i b span".split()
PROPS = "color background-color margin-left padding-left max-width max-height --v".split()


class Node:
    def __init__(self, ident, tag, parent):
        self.id, self.tag, self.parent = ident, tag, parent
        self.kids, self.shadow, self.attrs = [], None, {}


class Page:
    def __init__(self, rng):
        self.rng, self.n = rng, 0
        self.body = Node("body", "body", None)
        self.live = [self.body]
        for i in range(rng.randrange(8, 30)):
            self.grow()
        for i in range(rng.randrange(1, 7)):
            e = rng.choice(self.live)
            if e is not self.body and e.shadow is None:
                e.shadow = Node("^" + e.id, "#root", e)
                for k in range(rng.randrange(1, 7)):
                    self.grow(e.shadow)

    def places(self):
        return self.live + [e.shadow for e in self.live if e.shadow]

    def grow(self, parent=None):
        parent = parent or self.rng.choice(self.places())
        self.n += 1
        tag = self.rng.choice(TAGS + (["slot"] * 3 if self.inshadow(parent) else []))
        e = Node("n%d" % self.n, tag, parent)
        e.attrs["class"] = " ".join(self.rng.sample(CLASSES, self.rng.randrange(0, 3)))
        r = self.rng
        if r.random() < 0.25: e.attrs["slot"] = r.choice(["x", "y"])
        if r.random() < 0.25: e.attrs["part"] = r.choice(["p", "q", "p q"])
        if tag == "slot" and r.random() < 0.5: e.attrs["name"] = r.choice(["x", "y"])
        if r.random() < 0.1: e.attrs["exportparts"] = r.choice(["p", "p: q", "q: p, p"])
        parent.kids.append(e)
        self.live.append(e)
        return e

    def inshadow(self, e):
        while e:
            if e.tag == "#root": return True
            e = e.parent
        return False

    def inside(self, a, b):
        while a:
            if a is b: return True
            a = a.parent
        return False

    def forget(self, e):
        for k in list(e.kids): self.forget(k)
        if e.shadow:
            for k in list(e.shadow.kids): self.forget(k)
        self.live.remove(e)

    def lines(self):
        out = ["E 0 0 html", "E 1 0 head", "E 2 0 style"]
        out.append("T 3 " + run.word(self.sheet0))
        word = run.word

        def walk(e, d):
            l = "E %d 0 %s %s %s" % (d, e.tag, word("id"), word(e.id))
            for k, v in e.attrs.items():
                l += " %s %s" % (word(k), word(v))
            out.append(l)
            if e.shadow:
                out.append("S %d" % (d + 1))
                for k in e.shadow.kids: walk(k, d + 2)
            for k in e.kids: walk(k, d + 1)
        walk(self.body, 1)
        return out


def rule(rng, shadow):
    def simple():
        return rng.choice([".a", ".b", ".c", ".d", "div", "i", "b", "#n%d" % rng.randrange(1, 40), "[part]", ".a.b", ".a", ".b"])

    def selector():
        kind = rng.random()
        if kind < 0.35: s = simple()
        elif kind < 0.6: s = simple() + rng.choice([" ", " > ", " + ", " ~ "]) + simple()
        elif kind < 0.66: s = simple() + rng.choice([":first-child", ":last-child", ":empty", ":nth-child(2)", ":not(.a)"])
        elif kind < 0.76:
            what = rng.choice([simple(), "> " + simple(), "+ " + simple(), "~ " + simple(), simple() + " + " + simple(), simple() + " > " + simple(), simple() + " " + simple(), ":nth-child(2 of %s)" % simple(),
                               ":nth-last-child(1 of %s)" % simple(), simple() + ":first-child", ":not(%s)" % simple(), simple() + ":empty", ":is(%s, %s)" % (simple(), simple()), "> .a:last-child"])
            s = simple() + ":has(%s)" % what + rng.choice(["", "", " " + simple(), " + " + simple(), " > " + simple()])
        elif shadow and kind < 0.81: s = rng.choice([":host", ":host(.a)", ":host(.b) " + simple(), ":host-context(.c)", ":host-context(.d) " + simple()])
        elif shadow and kind < 0.87: s = rng.choice(["", "slot[name=x]", ".a slot", "slot"]) + "::slotted(%s)" % rng.choice(["*", ".a", "i", ".b"])
        elif kind < 0.93: s = rng.choice(["", "div", ".a", "#n%d" % rng.randrange(1, 40), ".c > *"]) + "::part(%s)" % rng.choice(["p", "q", "p q"])
        else: s = simple()
        return s

    n = lambda: rng.randrange(1, 60)
    decl = lambda: rng.choice(["color: rgb(%d, %d, %d)" % (n() * 4, n() * 4, n() * 4), "margin-left: %dpx" % n(), "max-width: %dpx" % n(),
                               "--v: v%d" % n(), "background-color: var(--v2, rgb(%d, 0, 0))" % n(), "padding-left: inherit", "max-height: %dpx !important" % n()])
    body = "{ %s; %s }" % (decl(), decl())
    r = rng.random()
    text = "%s %s" % (selector(), body)
    if r < 0.05: return "@media (min-width: 100px) { %s }" % text
    if r < 0.08: return "@layer l%d { %s }" % (rng.randrange(3), text)
    if r < 0.1: return "%s, %s %s" % (selector(), selector(), body) if "slot" not in text else text
    return text


def sheet(rng, shadow, n):
    return " ".join(rule(rng, shadow) for i in range(n))


def script(rng, steps):
    """One page and its changes: the lines for the harness."""
    p = Page(rng)
    counts = [1 + 0]
    p.sheet0 = sheet(rng, False, rng.randrange(3, 12))
    lines = p.lines() + ["END"]
    made = []
    styles = [False]    # per <style>: is it in a shadow tree
    for k in range(rng.randrange(1, 4)):
        name = "s%d" % k
        lines.append("mk %s %s" % (name, run.word(sheet(rng, True, rng.randrange(1, 6)))))
        made.append(name)
    for e in [e for e in p.live if e.shadow]:
        if rng.random() < 0.7:
            lines.append("style ^%s %s" % (e.id, run.word(sheet(rng, True, rng.randrange(1, 8)))))
            styles.append(True)
        if rng.random() < 0.6:
            lines.append("adopt ^%s %s" % (e.id, " ".join(rng.sample(made, rng.randrange(1, len(made) + 1)))))
    lines.append("check")
    for step in range(steps):
        r = rng.random()
        e = rng.choice(p.live)
        hosts = [e for e in p.live if e.shadow]
        if r < 0.2 and e is not p.body:
            what = rng.choice(["class"] * 4 + ["slot", "part", "name", "exportparts"])
            value = {"class": " ".join(rng.sample(CLASSES, rng.randrange(0, 3))), "slot": rng.choice(["x", "y", "", "z"]),
                     "part": rng.choice(["p", "q", "p q", "r"]), "name": rng.choice(["x", "y", ""]), "exportparts": rng.choice(["p", "p: q", "q: p"])}[what]
            if value: lines.append("attr %s %s %s" % (e.id, what, run.word(value)))
            else: lines.append("unattr %s %s" % (e.id, what))
        elif r < 0.27 and len(p.live) < 60:
            at = rng.choice(p.places())
            n = p.grow(at)
            lines.append("add %s %s %s %s" % (at.id, n.id, n.tag, run.word(n.attrs["class"])))
        elif r < 0.31 and e is not p.body:
            lines.append("rm %s" % e.id)
            e.parent.kids.remove(e)
            p.forget(e)
        elif r < 0.35 and e is not p.body:
            to = rng.choice(p.places())
            if not p.inside(to, e):
                lines.append("move %s %s" % (e.id, to.id))
                e.parent.kids.remove(e)
                to.kids.append(e)
                e.parent = to
        elif r < 0.37 and e is not p.body and not e.shadow:
            lines.append("attach %s" % e.id)
            e.shadow = Node("^" + e.id, "#root", e)
        elif r < 0.56:
            # the document's own sheet: the way script libraries write styles
            at = rng.choice([0, 1, 1000])
            lines.append("ins 0 %d %s" % (min(at, counts[0]), run.word(rule(rng, False))))
            counts[0] += 1
        elif r < 0.6 and counts[0] > 1:
            lines.append("delr 0 %d" % rng.randrange(counts[0]))
            counts[0] -= 1
        elif r < 0.68:
            name = rng.choice(made)
            lines.append("sins %s 0 %s" % (name, run.word(rule(rng, True))))
        elif r < 0.71:
            lines.append("sdel %s 0" % rng.choice(made))
        elif r < 0.73:
            lines.append("srepl %s %s" % (rng.choice(made), run.word(sheet(rng, True, rng.randrange(0, 5)))))
        elif r < 0.79:
            names = rng.sample(made, rng.randrange(0, len(made) + 1))
            where = "doc" if rng.random() < 0.4 or not hosts else "^" + rng.choice(hosts).id
            lines.append("adopt %s %s" % (where, " ".join(names)))
        elif r < 0.84 and hosts:
            lines.append("style ^%s %s" % (rng.choice(hosts).id, run.word(sheet(rng, True, rng.randrange(1, 5)))))
            styles.append(True)
        elif r < 0.86:
            lines.append("dis %d %d" % (rng.randrange(len(styles)), rng.randrange(2)))
        elif r < 0.97 and counts[0] > 1:
            lines.append("swap %s %d %d" % (rng.choice("ds"), rng.randrange(counts[0]), rng.randrange(counts[0])))
        else:
            continue
        if rng.random() < 0.6: lines.append("check")
    lines.append("check")
    return lines


def main():
    a = sys.argv
    work = pathlib.Path(a[a.index("--work") + 1])
    runs = int(a[a.index("--runs") + 1]) if "--runs" in a else 300
    seed = int(a[a.index("--seed") + 1]) if "--seed" in a else 1
    checks = bad = 0
    broken = []
    for first in range(seed, seed + runs, 50):
        lines = []
        for s in range(first, min(first + 50, seed + runs)):
            lines.append("CASE %d" % s)
            lines += script(random.Random(s), 40)
            lines.append(".")
        f = work / "inc.txt"
        f.write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")
        r = subprocess.run([str(work / "t.exe"), "dyn", str(f)], capture_output=True, encoding="utf8", errors="replace", timeout=300)
        case = None
        for l in r.stdout.split("\n"):
            if l.startswith("CASE "): case = l[5:]
            elif l.startswith("V same"): checks += 1
            elif l.startswith("V differs"):
                checks += 1
                bad += 1
                if case not in [c for c, _ in broken]: broken.append((case, l))
        if "DONE" not in r.stdout:
            broken.append((case, "stopped: " + r.stderr[-300:]))
            bad += 1
    for case, what in broken[:8]:
        print("     seed %s: %s" % (case, what[:200]))
    print("%s partial restyle equals full restyle: %d of %d comparisons on %d pages" % ("ok  " if not bad else "FAIL", checks - bad, checks, runs))
    print("ALL GOOD" if not bad else "%d FAILED" % bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
