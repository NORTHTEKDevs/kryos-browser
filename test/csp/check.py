"""check.py: the rules of Content-Security-Policy (src/csp.kry) on cases worked out by hand from the standard
(https://www.w3.org/TR/CSP3/): which address fits which source, nonces, hashes, strict-dynamic, several policies."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); import kb
import shutil, subprocess, tempfile
root = pathlib.Path(__file__).resolve().parents[2]; here = pathlib.Path(__file__).resolve().parent
tmp = pathlib.Path(tempfile.mkdtemp(prefix="kryos-csp-")); (tmp / "src").mkdir()
for n in kb.reach(root / "src", [here / "main.kry"]): shutil.copy(root / "src" / (n + ".kry"), tmp / "src")
shutil.copy(here / "main.kry", tmp / "src/main.kry"); shutil.copy(root / "kryos.toml", tmp)
b = kb.build(tmp)
if not (tmp / "t.exe").exists(): print(b.stdout[-3000:], b.stderr[-3000:]); sys.exit(1)
S, H = "https://site.com", "http://site.com"
H1, H2 = "sha256-" + "A" * 43, "sha256-" + "B" * 43
# what, policy, origin, address or the like, nonce, hashes, does it pass?
C = [
 # no policy, or one that says nothing about it
 ("img-src", "", S, "https://x.com/a.png", 1), ("img-src", "script-src 'self'", S, "https://x.com/a.png", 1), ("img-src", "default-src 'self'", S, "https://x.com/a.png", 0),
 ("img-src", "default-src 'none'; img-src *", S, "https://x.com/a.png", 1), ("img-src", "img-src", S, S + "/a.png", 0), ("img-src", "img-src 'none'", S, S + "/a.png", 0), ("IMG", "", S, "x", 1),
 # 'self'
 ("img-src", "img-src 'self'", S, S + "/a.png", 1), ("img-src", "img-src 'SELF'", S, S + "/a.png", 1), ("img-src", "img-src 'self'", H, S + "/a.png", 1), ("img-src", "img-src 'self'", S, H + "/a.png", 0),
 ("img-src", "img-src 'self'", S, "https://www.site.com/a.png", 0), ("img-src", "img-src 'self'", S, "https://site.com:444/a.png", 0), ("img-src", "img-src 'self'", "https://site.com:444", "https://site.com:444/a", 1),
 ("img-src", "img-src 'self'", S, "data:image/png,x", 0), ("connect-src", "connect-src 'self'", S, "wss://site.com/s", 1), ("connect-src", "connect-src 'self'", H, "ws://site.com/s", 1), ("connect-src", "connect-src 'self'", S, "wss://other.com/s", 0),
 # * is every address of the net, not data:
 ("img-src", "img-src *", S, "http://x.com/a", 1), ("img-src", "img-src *", S, "data:image/png,x", 0), ("img-src", "img-src *", S, "blob:https://site.com/1", 0), ("img-src", "img-src * data:", S, "data:image/png,x", 1),
 # schemes
 ("img-src", "img-src https:", S, "https://x.com/a", 1), ("img-src", "img-src https:", S, "http://x.com/a", 0), ("img-src", "img-src http:", S, "https://x.com/a", 1), ("img-src", "img-src blob:", S, "blob:https://site.com/1", 1),
 # hosts
 ("img-src", "img-src x.com", S, "https://x.com/a", 1), ("img-src", "img-src X.com", S, "https://x.COM/a", 1), ("img-src", "img-src x.com", S, "http://x.com/a", 0), ("img-src", "img-src x.com", H, "http://x.com/a", 1), ("img-src", "img-src x.com", H, "https://x.com/a", 1),
 ("img-src", "img-src http://x.com", S, "http://x.com/a", 1), ("img-src", "img-src http://x.com", S, "https://x.com/a", 1), ("img-src", "img-src https://x.com", H, "http://x.com/a", 0), ("img-src", "img-src x.com", S, "https://a.x.com/a", 0),
 ("img-src", "img-src *.x.com", S, "https://a.x.com/a", 1), ("img-src", "img-src *.x.com", S, "https://b.a.x.com/a", 1), ("img-src", "img-src *.x.com", S, "https://x.com/a", 0), ("img-src", "img-src *.x.com", S, "https://ax.com/a", 0),
 # ports
 ("img-src", "img-src x.com", S, "https://x.com:8443/a", 0), ("img-src", "img-src x.com:8443", S, "https://x.com:8443/a", 1), ("img-src", "img-src x.com:*", S, "https://x.com:8443/a", 1), ("img-src", "img-src x.com:443", S, "https://x.com/a", 1), ("img-src", "img-src http://x.com:80", S, "https://x.com/a", 1), ("img-src", "img-src x.com:8443", S, "https://x.com/a", 0),
 # paths
 ("img-src", "img-src x.com/a/", S, "https://x.com/a/b.png", 1), ("img-src", "img-src x.com/a/", S, "https://x.com/b.png", 0), ("img-src", "img-src x.com/a", S, "https://x.com/a", 1), ("img-src", "img-src x.com/a", S, "https://x.com/a/b", 0), ("img-src", "img-src x.com/", S, "https://x.com/a", 1),
 ("img-src", "img-src x.com/a%20b", S, "https://x.com/a%20b?q", 1), ("moved", "img-src x.com/a/", S, "https://x.com/b.png", 1), ("moved", "img-src y.com/a/", S, "https://x.com/b.png", 0),
 # which rule speaks for what
 ("frame-src", "child-src 'none'", S, S + "/", 0), ("frame-src", "child-src 'none'; frame-src 'self'", S, S + "/", 1), ("frame-src", "script-src 'none'", S, S + "/", 1), ("connect-src", "default-src x.com", S, "https://x.com/", 1), ("form-action", "default-src 'none'", S, S + "/", 1), ("form-action", "form-action 'self'", S, "https://x.com/", 0), ("base-uri", "base-uri 'none'", S, S + "/", 0),
 # the first of two of the same name counts; case of names does not matter; every policy counts
 ("img-src", "img-src 'none'; img-src *", S, "https://x.com/a", 0), ("img-src", "IMG-SRC 'none'", S, "https://x.com/a", 0), ("img-src", "img-src *, img-src 'self'", S, "https://x.com/a", 0), ("img-src", "img-src *|img-src x.com", S, "https://x.com/a", 1), ("img-src", "script-src 'none', img-src x.com", S, "https://x.com/a", 1),
 ("meta", "img-src 'self'; sandbox; frame-ancestors 'none'", S, S + "/a", 1),
 # scripts from an address
 ("script", "script-src 'self'", S, S + "/a.js", 1), ("script", "script-src 'self'", S, "https://x.com/a.js", 0), ("script", "script-src 'nonce-abc'", S, "https://x.com/a.js", "abc", 1), ("script", "script-src 'nonce-abc'", S, "https://x.com/a.js", "abC", 0), ("script", "script-src 'nonce-abc'", S, "https://x.com/a.js", 0),
 ("script", "script-src 'nonce-abc' 'strict-dynamic'", S, "https://x.com/a.js", 0), ("added", "script-src 'nonce-abc' 'strict-dynamic'", S, "https://x.com/a.js", 1), ("script", "script-src 'strict-dynamic' x.com", S, "https://x.com/a.js", 0), ("added", "script-src 'nonce-abc'", S, "https://x.com/a.js", 0),
 ("script", f"script-src '{H1}'", S, "https://x.com/a.js", "", H1, 1), ("script", f"script-src '{H1}'", S, "https://x.com/a.js", "", H1 + " " + H2, 0), ("script", "script-src-elem 'none'; script-src *", S, "https://x.com/a.js", 0),
 # scripts and styles in the page
 ("inline", "default-src 'self'", S, "", 0), ("inline", "script-src 'unsafe-inline'", S, "", 1), ("inline", "script-src 'unsafe-inline' 'nonce-abc'", S, "", 0), ("inline", "script-src 'unsafe-inline' 'nonce-abc'", S, "", "abc", 1), ("inline", f"script-src 'unsafe-inline' '{H1}'", S, "", "", H1, 1), ("inline", f"script-src '{H1}'", S, "", "", H2, 0),
 ("inline", "script-src 'unsafe-inline' 'strict-dynamic'", S, "", 0), ("inline", "style-src 'none'", S, "", 1), ("handler", "script-src 'nonce-abc'", S, "", "abc", 0), ("handler", "script-src 'unsafe-inline'", S, "", 1), ("handler", f"script-src '{H1}'", S, "", "", H1, 0), ("handler", f"script-src 'unsafe-hashes' '{H1}'", S, "", "", H1, 1), ("handler", "script-src 'none'; script-src-attr 'unsafe-inline'", S, "", 1),
 ("style", "default-src 'none'", S, "", 0), ("style", "style-src 'unsafe-inline' 'strict-dynamic'", S, "", 1), ("style", "style-src 'nonce-q'", S, "", "q", 1), ("style", "style-src 'self' 'unsafe-inline'", S, "", 1),
 ("inline", f"script-src 'SHA256-{'A' * 42 + '-'}='", S, "", "", "sha256-" + "A" * 42 + "+", 1),
 ("eval", "script-src 'self'", S, "", 0), ("eval", "script-src 'unsafe-eval'", S, "", 1), ("eval", "img-src 'none'", S, "", 1), ("eval", "default-src 'self'", S, "", 0), ("eval", "script-src 'unsafe-eval', default-src 'self'", S, "", 0),
 # who may show the page in a frame: all around it count
 ("around", "frame-ancestors 'none'", S, S, 0), ("around", "frame-ancestors 'self'", S, S, 1), ("around", "frame-ancestors 'self'", S, S + " https://x.com", 0), ("around", "frame-ancestors x.com *.y.com", S, "https://x.com https://a.y.com", 1), ("around", "frame-ancestors x.com", S, "null", 0), ("around", "default-src 'none'", S, "https://x.com", 1), ("around", "frame-ancestors *", S, "https://x.com", 1)]
BOX = [("sandbox", 1), ("sandbox allow-scripts", 3), ("sandbox allow-scripts allow-same-origin", 7), ("sandbox ALLOW-FORMS", 9), ("img-src *", 0), ("sandbox allow-scripts, sandbox allow-scripts allow-forms", 3)]
rows, want = [], []
for c in C:
    c = list(c); ok = c.pop(); rows.append("\t".join(c)); want.append(ok)
for p, n in BOX: rows.append(f"box\t{p}\t{S}\t"); want.append(str(n))
(tmp / "cases.txt").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
r = subprocess.run([str(tmp / "t.exe"), str(tmp / "cases.txt")], capture_output=True, text=True, encoding="utf-8", timeout=60)
got = r.stdout.split("\n")[:-1]; bad = 0
if len(got) != len(rows): bad = 1; print("FAIL", len(got), "answers for", len(rows), r.stderr[-500:])
for row, w, g in zip(rows, want, got):
    if (g == w) if isinstance(w, str) else ((g == "") == bool(w)): continue
    bad += 1; print("FAIL", row.replace("\t", " | "), "-> wanted", w if isinstance(w, str) else ("allowed" if w else "refused"), "got", repr(g))
print(f"ALL GOOD, {len(rows)} cases" if not bad else f"{bad} of {len(rows)} FAILED"); shutil.rmtree(tmp, ignore_errors=True); sys.exit(bool(bad))
