# Huge and damaged inputs: every one must answer, none may stop the program.
import random

def hx(s): return s.encode("utf-16-be", "surrogatepass").hex() or "-"
def rep(*parts): return ".".join(f"{n}*{hx(s)}" for s, n in parts)

def t(s, n=1): return rep((s, n))

# (case, allowed answers or None for "any line that is not a crash")
def cases(seed=1):
    out = []
    def re(pat, flags, text, *want): out.append((["xre", pat, hx(flags), text], want or None))
    slow = ("throw slow", "throw memory")
    big = ("error", "throw Regular expression too large", "throw memory")
    re(t("(a+a+)+b"), "", t("a", 40), *slow)
    re(t("(a|a)*b"), "", t("a", 60), *slow)
    re(t("(.*)*=.*"), "", t("x", 5000), *slow, "null")
    re(t("(?:a|b)*c"), "", t("a", 1000000), *slow, "null")
    re(t("(a)*?\\1c"), "", t("a", 100000), *slow, "null")
    re(rep(("(", 100000), ("a", 1), (")", 100000)), "", t("a"), *big)
    re(rep(("(?=", 5000), ("a", 1), (")", 5000)), "", t("a"), *big, "0 0")
    re(rep(("(?<=", 5000), ("a", 1), (")", 5000)), "", t("a"), *big, "null", "1 1")
    re(rep(("[", 100000), ("a", 1), ("]", 100000)), "v", t("a"), *big)
    re(rep(("[", 100000)), "v", t("a"), *big)
    re(t("(", 100000), "", t("a"), *big)
    re(t("\\", 100001), "", t("a"), "error")
    re(t("a{1000000000}"), "", t("a", 100), "null", *big)
    re(t("(?:(?:(?:a{100}){100}){100}){100}"), "", t("a", 100), "null", *big, *slow)
    re(t("a{99999999999999999999,}"), "", t("a"), "null", *big)
    re(t("(?:){1000000000}"), "", t("a"), "0 0", *slow, *big)
    re(t("(?:a*){2000000000}"), "", t("a", 100), "0 100", *slow, *big)
    re(t("a", 100000), "", t("a", 100000), "0 100000", *big)
    re(t("()", 100000), "", t("a"), "0 0", "throw Too many captures", *big)
    re(t("a|", 50000), "", t("b"), "0 0", *big)
    re(t("(?<n>a)|", 1000), "", t("a"), "0 1", *big)
    re(t("\\p{L}", 50000), "u", t("a", 50000), "0 50000", *big)
    re(t("[\\p{L}--\\p{Lu}]", 3000), "v", t("a", 3000), "0 3000", *big)
    re(t("\\p{RGI_Emoji}", 2000), "v", t("a"), "null", *big)
    re(t("a.*b"), "s", t("a", 500000), "null", *slow)
    re(t("[^\\n]*$"), "m", t("a", 500000), "0 500000")
    re(t("x*+"), "", t("x"), "error")
    for s, n in (("a\u0301", 100000), ("\u0300", 200000), ("\u0316\u0301", 100000), ("\ud800", 100000), ("\ufdfa", 20000), ("\uac00\u11a8", 50000)):
        for form in range(4):
            out.append((["xnorm", t(s, n), str(form)], None))
        out.append((["xcase", t(s, n)], None))
    out.append((["xcase", rep(("\u03a3", 1), ("\u0300", 200000))], None))
    out.append((["xcase", rep(("A", 1), ("\u03a3\u0300", 50000))], None))
    out.append((["xcmp", t("a1\u0301", 50000)], ("0",)))
    out.append((["xdate", t("1", 100000)], ("nan",)))
    out.append((["xdate", t("(", 400)], ("nan",)))
    for s in ("9", "0", "1.", "e", "-", " "):
        out.append((["xnum", rep((s, 300000), ("1", 1))], ("done",)))
    out.append((["xnum", rep(("1e", 1), ("9", 100000))], ("done",)))
    out.append((["xnum", rep(("0.", 1), ("0", 300000), ("1e300000", 1))], ("done",)))
    out.append((["xbig", t("9", 6000000)], ("throw range",)))
    out.append((["xbig", rep(("0x", 1), ("f", 6000000))], ("throw range",)))
    out.append((["xbig", t("7", 100000)], ("100000",)))
    for b, e, k in (("2", "16777216", "0"), ("3", "1000000000", "0"), ("1", "100000000000000000000", "0"), ("2", "-1", "0"),
                    ("1", "16777216", "1"), ("1", "100000000000000000000", "1"), ("0", "100000000000000000000", "1")):
        out.append((["xpow", t(b), hx(e), k], ("throw range", "ok")))
    # damaged text for every reader
    R = random.Random(seed)
    letters = list("0123456789abcdefxXoOnNeE+-.,:/ ()TZ_\t") + ["\ud800", "\udc00", "\u0000", "\uffff", "\u00e9", "\U0001f600"]
    for _ in range(150):
        s = "".join(R.choice(letters) for _ in range(R.randrange(0, 40)))
        for op in ("xdate", "xnum"):
            out.append(([op, t(s)], None))
        out.append((["xbig", t(s)], None))
        p = "".join(R.choice(list("()[]{}*+?|\\^$.-=!<>:,kpu0123abPq&") + letters[-6:]) for _ in range(R.randrange(0, 30)))
        re(t(p), R.choice(["", "i", "u", "v", "iv", "y", "zz", "gg"]), t(s))
    return out

def same(want, got):
    if got is None or got == "?": return False
    return want is None or got in want
