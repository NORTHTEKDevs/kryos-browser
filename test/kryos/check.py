#!/usr/bin/env python
"""Kryos programs in pages, outside a page.

  python test/kryos/check.py            build the machine and run every check
  python test/kryos/check.py --no-build use out/kp/kp.exe as it is
  python test/kryos/check.py --renew    ask the real compiler again for the expected outputs
                                        (test/kryos/cases/*.out), all programs in one executable

The checks: the programs in cases/ print what the real compiler's build of them prints, also while the
memory is cleaned all the time; the programs in errors/ are refused or stopped with the message named in
their first line; hundreds of damaged programs never stop the machine and never run without end.
"""
import glob, os, random, re, subprocess, sys, time

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(os.path.dirname(here))
outdir = os.path.join(root, "out", "kp")
exe = os.path.join(outdir, "kp.exe")
_rt = os.path.expanduser("~/kryos-tools/kr/lib/kryos_rt_kry.obj")
if os.environ.get("KRYOS_RT") == "rust": os.environ.pop("KRYOS_RT_OBJ", None)
elif not os.environ.get("KRYOS_RT_OBJ") and os.path.exists(_rt): os.environ["KRYOS_RT_OBJ"] = _rt.replace("\\", "/")
os.environ["KRYOS_CRT"] = "static"
kryos = os.path.expanduser("~/kryos-tools/kr/bin/kryos.exe")
os.makedirs(outdir, exist_ok=True)


def slash(p):
    return p.replace("\\", "/")


def read(p):
    with open(p, encoding="utf8", errors="replace", newline="") as f:
        return f.read().replace("\r\n", "\n")


def write(p, t):
    with open(p, "w", encoding="utf8", newline="\n") as f:
        f.write(t)


def sh(*a, **kw):
    return subprocess.run(["sh", *a], capture_output=True, text=True, encoding="utf8", errors="replace", **kw)


def build():
    r = sh(slash(os.path.join(here, "build.sh")), slash(exe))
    if r.returncode or not os.path.exists(exe):
        print(r.stdout[-4000:], r.stderr[-2000:])
        sys.exit("the machine did not build")


def run(files, stress=False, timeout=600, quick=False):
    """Output of each program, by path. A crash shows as a missing end."""
    args = [exe] + (["-stress"] if stress else []) + (["-quick"] if quick else []) + files
    r = subprocess.run(args, capture_output=True, timeout=timeout)
    text = r.stdout.decode("utf8", "replace").replace("\r\n", "\n")
    out, cur, name = {}, [], None
    ended = False
    for line in text.split("\n"):
        if line.startswith("== "):
            if name:
                out[name] = "".join(x + "\n" for x in cur)
            name, cur = line[3:], []
            if name == "end":
                ended, name = True, None
            continue
        cur.append(line)
    if not ended and name:
        out[name] = "".join(x + "\n" for x in cur)
    return out, ended, r.returncode


# --- the real compiler -------------------------------------------------------

def renew(cases):
    """One program out of all: names declared at the top get the number of their program."""
    parts, calls = [], []
    for n, path in enumerate(cases):
        src = read(path)
        names = re.findall(r"^(?:fn|struct)\s+(\w+)|^let\s+(?:mut\s+)?(\w+)", src, flags=re.M)
        names = [a or b for a, b in names]
        for name in names:
            # not a field (a.name) and not the name before a colon, except where it is declared
            def number(m, src=src, name=name, n=n):
                before = src[max(0, m.start() - 12):m.start()]
                declares = re.search(r"let\s+(mut\s+)?$", before)
                if not declares and (re.search(r"(^|[^.])\.$", before) or re.match(r"\s*:(?!:)", src[m.end():m.end() + 4])):
                    return name
                return "%s_zq%d" % (name, n)
            src = re.sub(r"(?<!\w)%s(?!\w)" % name, number, src)
        src = re.sub(r"^fn ", "@capabilities(all)\nfn ", src, flags=re.M)
        parts.append(src)
        calls.append('    println("== %d")\n    main_zq%d()\n' % (n, n))
    whole = "\n".join(parts) + "\n@capabilities(all)\nfn main() {\n" + "".join(calls) + "}\n"
    d = os.path.join(outdir, "real")
    os.makedirs(d, exist_ok=True)
    write(os.path.join(d, "all.kry"), whole)
    real = os.path.join(d, "all.exe")
    if os.path.exists(real):
        os.remove(real)
    r = sh(slash(os.path.join(root, "kb.sh")), slash(os.path.join(d, "all.kry")), slash(real))
    if r.returncode or not os.path.exists(real):
        print(r.stdout[-6000:])
        sys.exit("the real compiler did not build the programs")
    r = subprocess.run([real], capture_output=True, timeout=300)
    text = r.stdout.decode("utf8").replace("\r\n", "\n")
    if r.returncode:
        print(text[-2000:], r.stderr.decode("utf8", "replace")[-2000:])
        sys.exit("the real compiler's build failed while running")
    chunks = re.split(r"^== (\d+)\n", text, flags=re.M)
    for i in range(1, len(chunks), 2):
        path = cases[int(chunks[i])]
        write(path[:-4] + ".out", re.sub(r"_zq\d+", "", chunks[i + 1]))
    print("renewed %d expected outputs" % (len(chunks) // 2))


# --- damaged programs --------------------------------------------------------

BITS = ["(", ")", "{", "}", "[", "]", ",", ":", ".", "..", "\"", "'", "|", "=", "==", "+", "-", "*", "/", "%", "**",
        "<", ">", "<<", "->", "=>", "@", "@capabilities(net:http)", "fn", "let", "mut", "if", "else", "elif", "for",
        "in", "while", "match", "struct", "return", "break", "continue", "throw", "try", "catch", "use web", "web::",
        "as", "i64", "str", "f64", "u8", "map<", "[i64]", "_", "x", "a", "main", "0", "1", "-1", "9223372036854775807",
        "99999999999999999999", "1e999", "\"{", "}\"", "\\", "/*", "*/", "//", "\n", " ", "\t", "é", "\0", "`", "$", "#"]


def damage(src, rnd):
    kind = rnd.randrange(12)
    if not src:
        return rnd.choice(BITS)
    i = rnd.randrange(len(src))
    j = min(len(src), i + rnd.randrange(1, 40))
    if kind == 0:
        return src[:i] + src[j:]
    if kind == 1:
        return src[:i] + rnd.choice(BITS) + src[i:]
    if kind == 2:
        return src[:i] + rnd.choice(BITS) + src[j:]
    if kind == 3:
        return src[:i]
    if kind == 4:
        return src[:i] + src[i:j] * rnd.choice([2, 3, 50]) + src[j:]
    if kind == 5:
        k = rnd.randrange(len(src))
        return src[:i] + src[k:k + rnd.randrange(1, 80)] + src[i:]
    if kind == 6:
        lines = src.split("\n")
        rnd.shuffle(lines)
        return "\n".join(lines)
    if kind == 7:
        words = list(re.finditer(r"\b\w+\b", src))
        if len(words) > 1:
            a, b = rnd.sample(words, 2)
            return src[:a.start()] + b.group() + src[a.end():]
        return src
    if kind == 8:
        nums = list(re.finditer(r"\b\d+\b", src))
        if nums:
            a = rnd.choice(nums)
            return src[:a.start()] + rnd.choice(["0", "-1", "9223372036854775807", "-9223372036854775807", "100000000", "64"]) + src[a.end():]
        return src
    if kind == 9:
        ops = list(re.finditer(r" (\+|-|\*|/|<|>|==|!=|<=|>=|and|or) ", src))
        if ops:
            a = rnd.choice(ops)
            return src[:a.start()] + " " + rnd.choice(["+", "-", "*", "/", "%", "**", "<", ">", "==", "<<"]) + " " + src[a.end():]
        return src
    if kind == 10:
        o = rnd.choice(["(", "[", "{", "-", "not ", "if true { ", "|x| ", "[", "f("])
        return src[:i] + o * rnd.choice([5, 200, 5000]) + src[i:]
    return src[:i] + "".join(chr(rnd.randrange(1, 300)) for _ in range(rnd.randrange(1, 20))) + src[j:]


def damaged(cases, count=1500, seed=1):
    rnd = random.Random(seed)
    d = os.path.join(outdir, "damaged")
    os.makedirs(d, exist_ok=True)
    srcs = [read(p) for p in cases if "bigloop" not in p]
    files = []
    for n in range(count):
        t = rnd.choice(srcs)
        for _ in range(rnd.choice([1, 1, 1, 2, 3, 6])):
            t = damage(t, rnd)
        p = os.path.join(d, "%04d.kry" % n)
        write(p, t)
        files.append(slash(p))
    bad = []
    refused = stopped = ran = 0
    for at in range(0, len(files), 100):
        chunk = files[at:at + 100]
        t0 = time.time()
        while chunk:
            try:
                out, ended, code = run(chunk, stress=(at % 500 == 400), timeout=300, quick=True)
            except subprocess.TimeoutExpired:
                bad.append("no end within 300 s among %s .." % chunk[0])
                break
            for f in chunk:
                t = out.get(f)
                if t is None:
                    continue
                if t.startswith("refused: ") or "\nrefused: " in t:
                    refused += 1
                elif "failed: " in t or "stopped" in t:
                    stopped += 1
                else:
                    ran += 1
                if "BROKEN:" in t:
                    bad.append("memory broken: " + f)
            if ended and code == 0:
                break
            done = [f for f in chunk if f in out]
            culprit = done[-1] if done else chunk[0]
            bad.append("the machine stopped (%s) on %s: %s" % (code, culprit, out.get(culprit, "")[-300:]))
            chunk = chunk[chunk.index(culprit) + 1:]
        print("  damaged %d..%d in %.0f s" % (at, at + 99, time.time() - t0), flush=True)
    print("damaged programs: %d, of them %d refused, %d stopped while running, %d ran to the end" % (count, refused, stopped, ran))
    return bad[:12]


# The compiler hands a struct that stands before a call in a list of arguments over as a copy, when that
# call changes it: what the function then writes into the struct is lost. No such place may exist.
def stale_arguments():
    paths = sorted(glob.glob(os.path.join(root, "src", "kp*.kry")))
    STRUCTS={'KpSrc','KpC','KpFacts','KpLex','KpProg','KpOut'}
    src={p:read(p) for p in paths}
    def strip(s):
        s=re.sub(r'"(\\.|[^"\\\n])*"','""',s)
        return re.sub(r'//[^\n]*','',s)
    fns={}
    for p,s in src.items():
        t=strip(s)
        ms=list(re.finditer(r'^fn (\w+)\(([^)]*)\)',t,re.M))
        for i,m in enumerate(ms):
            end=ms[i+1].start() if i+1<len(ms) else len(t)
            params=[tuple(x.strip() for x in a.split(':',1)) for a in m.group(2).split(',') if ':' in a]
            fns[m.group(1)]=(p,params,t[m.end():end],m.start(),end,t)
    def direct(body,n):
        return bool(re.search(r'\bpush\(%s\.|\bpop\(%s\.|\bmap_delete\(%s\.|\b%s(\.\w+)+(\[[^\]\n]*\])?(\[[^\]\n]*\])? *=(?!=)'%(n,n,n,n),body))
    mut=set()
    for k,v in fns.items():
        if any(ty in STRUCTS and direct(v[2],n) for n,ty in v[1]): mut.add(k)
    while True:
        add={k for k,v in fns.items() if k not in mut and any(ty in STRUCTS for n,ty in v[1]) and any(re.search(r'\b%s\('%m,v[2]) for m in mut)}
        if not add: break
        mut|=add
    def args_of(t,i):
        d=0;out=[];cur=i
        j=i
        while j<len(t):
            ch=t[j]
            if ch in '([{': d+=1
            elif ch in ')]}':
                if d==0: break
                d-=1
            elif ch==',' and d==0: out.append(t[cur:j]); cur=j+1
            j+=1
        out.append(t[cur:j]); return out
    found=[]
    for p,s in src.items():
        t=strip(s)
        for m in re.finditer(r'(?<![\w])(\w+)\(',t):
            if t[max(0,m.start()-3):m.start()]=='fn ': continue
            a=args_of(t,m.end())
            first=None
            for i,x in enumerate(a):
                x=x.strip()
                if re.fullmatch(r'(s|c|f|l|o|p)(\.[sc])?',x):
                    later=' '.join(a[i+1:])
                    hits=[n for n in re.findall(r'\b(kp_\w+)\(',later) if n in mut]
                    if hits:
                        if m.group(1)!='push': found.append("%s line %d: %s(.. %s ..) before %s"%(os.path.basename(p),t.count('\n',0,m.start())+1,m.group(1),x,hits[0]))
                        break
    return found


def main():
    args = sys.argv[1:]
    cases = sorted(glob.glob(os.path.join(here, "cases", "*.kry")))
    cases = [slash(p) for p in cases]
    if "--renew" in args:
        renew(cases)
    if "--no-build" not in args:
        build()
    bad = stale_arguments()
    print("structs passed ahead of a call that changes them: %d" % len(bad))
    for stress in (False, True):
        out, ended, code = run(cases, stress=stress)
        same = 0
        for p in cases:
            want = read(p[:-4] + ".out") if os.path.exists(p[:-4] + ".out") else None
            got = out.get(p)
            if want is not None and got == want:
                same += 1
            else:
                bad.append("%s%s\n--- real compiler\n%s--- page machine\n%s" % (os.path.basename(p), " (memory cleaned all the time)" if stress else "", (want or "(none)\n")[:600], (got or "(nothing)\n")[:600]))
        if not ended or code:
            bad.append("the machine stopped with %s" % code)
        print("programs%s: %d of %d print what the real compiler's build prints" % (" while cleaning all the time" if stress else "", same, len(cases)))
    errs = sorted(slash(p) for p in glob.glob(os.path.join(here, "errors", "*.kry")))
    if errs:
        out, ended, code = run(errs)
        good = 0
        for p in errs:
            want = read(p).split("\n")[0][3:]
            got = out.get(p, "(nothing)")
            if want in got:
                good += 1
            else:
                bad.append("%s: expected %r, got %r" % (os.path.basename(p), want, got[-300:]))
        print("refused and stopped programs: %d of %d with the right message" % (good, len(errs)))
    bad += damaged(cases)
    for b in bad[:20]:
        print("BAD " + b)
    print("ALL GOOD" if not bad else "%d THINGS WRONG" % len(bad))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
