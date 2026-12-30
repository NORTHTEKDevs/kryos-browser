"""hostile.py [--exe FILE] [name ...]: damaged and nasty pages. A damaged page must stay alive; one that asks for
everything may be ended; in both cases the same browser must open the next page as if nothing had been."""
import concurrent.futures as cf, gzip, os, pathlib, random, re, shutil, subprocess, sys, tempfile, time
here = pathlib.Path(__file__).resolve().parent; root = here.parents[1]
sys.path.insert(0, str(here)); sys.dont_write_bytecode = True
import server
args = sys.argv[1:]; exe = root / "out/browser/Kryos Browser.exe"
if "--exe" in args: i = args.index("--exe"); exe = pathlib.Path(args[i + 1]).resolve(); del args[i:i + 2]
rnd = random.Random(7); pages = {}; H = "text/html; charset=utf-8"
def page(name, body, may_end=False, type_=H, more=(), limit=8000):
    if isinstance(body, str): body = body.encode("utf-8", "surrogatepass")
    pages[name] = (body, type_, more, may_end, limit)
def js(name, code, may_end=False, limit=8000): page(name, "<!doctype html><title>x</title><body><div id=d>x</div><script>" + code + "</script>", may_end, limit=limit)
# damaged HTML
for n, b in {"empty": "", "lt": "<", "amp": "&", "deep": "<div>" * 20000 + "x", "deepspan": "<b><i>" * 9000 + "x", "tables": "<table><tr><td>" * 60 + "x", "floats": "<div style='float:left'>" * 60 + "x",
             "spans": "<table><tr><td colspan=999999 rowspan=99999999>x<td>y</table>", "word": "x" * 300000, "comment": "<!-- never ends", "attr": "<a href='never ends", "entity": "&#xFFFFFFFFFFFFFFFFFFFFFFFF; &#0; &#55296; &#99999999999999999999999; &zzz; x",
             "numbers": "<p style='font-size:99999999999999999999px;margin:-99999em;width:1e999px;padding:99999999px'>x<p style='font-size:0;line-height:0'>y",
             "imgs": "<img src=x width=1e999 height=1e999><img src=data:><img src=data:image/png;base64,iVBORw0KGgo= style='width:99999999px;height:9999999px'><img srcset=','><canvas width=2147483647 height=2147483647></canvas><canvas width=-5></canvas>",
             "select": "<select>" + "<option>x" * 20000 + "</select>", "formnest": "<form>" * 3000 + "<input>" * 3000, "rtl": "<p dir=rtl>" + "\u05d0\u202e\u2066a\u202a" * 4000, "marks": "<p>a" + "\u0301" * 50000, "nul": "<p>a\0b<\0div>" * 2000,
             "frames": "<iframe src='?'></iframe>" * 3 + "<iframe srcdoc='<iframe srcdoc=x></iframe>'></iframe>", "base": "<base href='javascript:1'><a href=x>x</a><link rel=stylesheet href=:::><script src='http://[::'></script>"}.items(): page(n, b)
page("bytes", bytes(rnd.randrange(256) for _ in range(30000))); page("utf16", b"\xff\xfe" + b"\xd8\x00" * 5000, type_="text/html"); page("cut", "<!doctype html><title>é".encode()[:-1])
small = (root / "test/pages/small.html").read_bytes(); wiki = (root / "test/pages/wiki.html").read_bytes()
for i in range(30):
    b = bytearray(small if i % 3 else wiki[60000:120000])
    for _ in range(rnd.randrange(1, 60)):
        p = rnd.randrange(len(b)); k = rnd.randrange(3)
        if k == 0: b[p] = rnd.choice(b"<>&\"'=/;{}():\x00\xff 9")
        elif k == 1: del b[p:p + rnd.randrange(40)]
        else: b[p:p] = b[p:p + rnd.randrange(80)]
    page(f"mixed{i}", bytes(b))
# style sheets
def css(name, sheet, body="<p class=a>x<b>y</b></p>", may_end=False): page(name, "<!doctype html><style>" + sheet + "</style>" + body, may_end)
css("css", "a{b:c;d{e}}}}}{{{((( @media @media{ a>b>c{color:rgb(1,2} [x={} .{} #{}"); css("vars", ":root{--a:var(--b) var(--b);--b:var(--a) var(--a)}p{color:var(--a)}")
css("laughs", ":root{--a0:x x x x x x x x x x;" + "".join(f"--a{i}:" + f"var(--a{i-1}) " * 10 + ";" for i in range(1, 12)) + "}p{--z:var(--a11);content:var(--a11)}", may_end=True)
css("calc", "p{width:" + "calc(1px + " * 3000 + "1px" + ")" * 3000 + "}"); css("nest", "p{" * 5000 + "color:red" + "}" * 5000); css("has", "div:has(div:has(div:has(div))) div{color:red}", "<div>" * 300 + "x"); css("not", ":not(" * 2000 + "p" + ")" * 2000 + "{color:red}")
css("grid", "p{display:grid;grid-template-columns:repeat(100000,1px);grid-row:9999999;grid-column:-9999999/9999999}"); css("shadow", "p{box-shadow:" + ",".join(["0 0 9999px red"] * 200) + ";filter:blur(9999px);transform:scale(99999)}"); css("counter", "p{counter-increment:a 2147483647}p::before{content:counters(a,'.',georgian)}", "<p>" * 3000)
css("columns", "div{columns:1000;column-gap:0;height:1px}", "<div>" + "<p>x" * 2000 + "</div>"); css("import", "@import '?';@import url(data:text/css,@import%20'x');"); css("anim", "@keyframes k{from{width:1px}to{width:99999999px}}p{animation:k 1ms infinite}"); css("gradient", "p{background:linear-gradient(" + ",".join(["red", "blue"] * 5000) + ");height:9999999px}")
# pictures, fonts, SVG, XML
page("svguse", "<svg><g id=a><use href=#b /><use href=#b /></g><g id=b><use href=#a /><use href=#a /></g><use href=#a /></svg>"); page("svglaughs", "<svg>" + "<g id=a0><path d='M0 0h9'/></g>" + "".join(f"<g id=a{i}>" + f"<use href='#a{i-1}'/>" * 10 + "</g>" for i in range(1, 12)) + "<use href='#a11'/></svg>", True)
page("svgpath", "<svg viewBox='0 0 1e999 -5'><path d='M" + "1e308 -1e308 " * 3000 + "z' stroke-width=1e99 stroke-dasharray='.0001'/></svg>"); page("svgfilter", "<svg><filter id=f><feGaussianBlur stdDeviation=9999999 /><feTurbulence numOctaves=9999 /></filter><rect width=9999 height=9999 filter=url(#f) /></svg>", True)
page("xml", "<?xml version='1.0'?><!DOCTYPE a [<!ENTITY a0 'ha'>" + "".join(f"<!ENTITY a{i} '" + f"&a{i-1};" * 10 + "'>" for i in range(1, 12)) + "]><a>&a11;</a>", True, "text/xml"); page("xmlbad", "<a><b></a>", type_="application/xhtml+xml")
page("gzipbomb", gzip.compress(b"<p>0" + b"0" * 300_000_000, 9), True, more=(("Content-Encoding", "gzip"),), limit=15000); page("gzipbad", b"\x1f\x8b\x08\0garbage", more=(("Content-Encoding", "gzip"),))
# scripts
js("recursion", "function f(){return f()+1} try{f()}catch(e){document.title=e.name}"); js("throwing", "setInterval(()=>{throw {toString(){throw 1}}},1)"); js("getter", "const o={get a(){return o.a}};try{o.a}catch(e){}"); js("proxy", "let p={};for(let i=0;i<20000;i++)p=new Proxy(p,{});try{p.x}catch(e){}")
js("regex", "/^(a+)+$/.test('a'.repeat(40)+'b')", True); js("json", "try{JSON.parse('['.repeat(200000))}catch(e){};let a=[];a[0]=a;try{JSON.stringify(a)}catch(e){}"); js("sort", "[1,2,3,4,5,6].sort(()=>Math.random()-.5);const a=[...Array(1e5)].map(Math.random);a.sort((x,y)=>{a.length=0;return x-y})")
js("strings", "let s='x';try{for(;;)s+=s}catch(e){document.title=e.name}", True, 15000); js("arrays", "const a=[];try{for(;;)a.push(new Array(1e5).fill(1))}catch(e){}", True, 20000); js("buffers", "const a=[];try{for(;;)a.push(new Uint8Array(1e8))}catch(e){document.title=e.name}", True, 15000)
js("nodes", "const f=document.createDocumentFragment();for(let i=0;i<60000;i++)f.append(document.createElement('p'));d.append(f)", limit=12000); js("inner", "for(let i=0;i<14;i++)d.innerHTML+=d.innerHTML"); js("write", "for(let i=0;i<3000;i++)document.write('<p>'+i);document.write('<script>document.write(\"<b>\")<\\/script>')")
js("observer", "new MutationObserver(()=>d.append('x')).observe(d,{childList:true});d.append('y')", True); js("promises", "(function f(){Promise.resolve().then(f)})()", True); js("timers", "for(let i=0;i<5000;i++)setInterval(()=>{d.textContent=Math.random()},0)", True); js("frames2", "(function f(){requestAnimationFrame(f);d.style.width=Math.random()*500+'px'})()")
js("history", "try{for(let i=0;i<5000;i++)history.pushState(i,'','?'+i)}catch(e){}"); js("popups", "for(let i=0;i<200;i++)window.open('?'+i)"); js("console", "for(let i=0;i<20000;i++)console.log('x'.repeat(100))"); js("adopt", "const f=document.createElement('iframe');d.append(f);const x=f.contentDocument.body;f.remove();x.append(d);x.innerHTML='<p>'")
js("removeself", "d.addEventListener('click',()=>{d.remove();d.innerHTML='';document.body.remove()});d.click();document.documentElement.remove()"); js("canvas", "const c=document.createElement('canvas');c.width=c.height=30000;const g=c.getContext('2d');if(g){g.fillRect(0,0,1e9,1e9);try{g.getImageData(0,0,30000,30000)}catch(e){}}", True, 15000)
js("storage", "try{for(let i=0;;i++)localStorage['k'+i]='x'.repeat(1e6)}catch(e){document.title=e.name}"); js("select2", "getSelection().selectAllChildren(document);document.execCommand('delete');document.designMode='on';document.execCommand('insertHTML',false,'<table><tr><td>')"); js("loop", "for(;;){}", True)
js("parentloop", "try{d.append(document.body)}catch(e){};const s=d.attachShadow({mode:'open'});s.innerHTML='<slot></slot>';d.append(d.cloneNode(true))"); js("eval", "let s='1';for(let i=0;i<16;i++)s='('+s+'+'+s+')';eval(s);try{eval('('.repeat(100000))}catch(e){}"); js("url", "try{location.hash='#'+'x'.repeat(3e6)}catch(e){}")
pages["endless"] = (None, "", (), True, 6000)
names = [n for n in pages if not args or n in args]
srv = server.start(); port = srv.server_address[1]
for n in names:
    if pages[n][0] is not None: srv.mem[n] = pages[n][:3]
work = pathlib.Path(tempfile.mkdtemp(prefix="kb-hostile-")); prog = work / "browser.exe"; shutil.copy(exe, prog)
def run(part):
    k, some = part; L = ["window 900 700"]
    for n in some:
        L += [f"print page {n}", f"go http://a.localhost:{port}/" + ("endless" if n == "endless" else "mem/" + n), f"idle {pages[n][4]}", "eval 'alive ' + (6*7)", "wait 60", f"print next", f"go http://b.localhost:{port}/page?t=Good-{n}", f"until Good-{n}", "idle", "eval document.title", "wait 30"]
    f = work / f"{k}.txt"; f.write_text("\n".join(L), encoding="utf-8"); res = {}
    try: r = subprocess.run([str(prog), "--home", str(root / "out/browser"), "--folder", "none", "--test", str(f)], capture_output=True, timeout=60 + 25 * len(some), creationflags=0x08000000); out, end = r.stdout, f"ended with {r.returncode}"
    except subprocess.TimeoutExpired as e: out, end = e.stdout or b"", "did not end"
    parts = re.split(r"(?m)^page (\S+)\r?$", out.decode("utf-8", "replace"))
    for i in range(1, len(parts), 2):
        a, _, b = parts[i + 1].partition("\nnext"); res[parts[i]] = ("alive 42" in a, f"Good-{parts[i]}" in b and "never saw" not in b, a.strip()[-160:])
    return [(n, *res.get(n, (False, False, end))) for n in some] + ([] if "done" in out.decode("utf-8", "replace").splitlines()[-1:] else [("browser " + str(k), False, False, end)])
N = int(os.environ.get("JOBS", 3)); parts = [(k, names[k::N]) for k in range(N) if names[k::N]]; t = time.time(); bad = ended = 0
with cf.ThreadPoolExecutor(N) as ex:
    for res in ex.map(run, parts):
        for n, alive, nxt, said in res:
            may = pages[n][3] if n in pages else False
            if not alive: ended += 1
            if not nxt or not alive and not may: bad += 1; print(f"FAIL {n}: " + ("" if alive else "the page ended; ") + ("" if nxt else "the browser did not go on; ") + said.replace("\n", " | "))
print(f"{len(names)} pages, {ended} ended, {time.time() - t:.0f} s"); print("ALL GOOD" if not bad else f"{bad} FAILED")
shutil.rmtree(work, ignore_errors=True); sys.stdout.flush(); os._exit(bool(bad))
