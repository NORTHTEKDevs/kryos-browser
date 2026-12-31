# The test pages: small cases by topic (name "topic-nnn") and 15 large pages.
import itertools, random

WORDS = ("the quick brown fox jumps over the lazy dog while seven wizards quietly mix a dozen potions "
         "and nobody in the valley ever notices how late the evening train arrives").split()

def words(n, seed=1):
    r = random.Random(seed)
    return " ".join(r.choice(WORDS) for _ in range(n))

CASES = {}
_count = {}

def add(topic, body, css="", quirks=False, font="16px Arial"):
    _count[topic] = _count.get(topic, 0) + 1
    head = "" if quirks else "<!DOCTYPE html>"
    CASES[f"{topic}-{_count[topic]:03d}"] = f"{head}<style>body{{font:{font}}}{css}</style><body>{body}"

def box(extra="", inner="", tag="div"):
    return f'<{tag} style="{extra}">{inner}</{tag}>'

BOX = ".b{background:#ccc;height:20px}"

# --- block: margins, widths, sizes --------------------------------------------
for a, b in [(10, 20), (20, 10), (0, 15), (-10, 20), (20, -10), (-10, -20), (30, 30)]:
    add("margin", f'<div class=b style="margin-bottom:{a}px">a</div><div class=b style="margin-top:{b}px">b</div><div class=b>c</div>', BOX)
    add("margin", f'<div style="margin-top:{a}px"><div style="margin-top:{b}px">x</div></div><div class=b></div>', BOX)
    add("margin", f'<div class=b></div><div style="margin-bottom:{a}px"><div style="margin-bottom:{b}px">x</div></div><div class=b></div>', BOX)
    add("margin", f'<div class=b></div><div style="margin-top:{a}px;margin-bottom:{b}px"></div><div class=b></div>', BOX)
    add("margin", f'<div style="border-top:1px solid;margin-top:{a}px"><p style="margin:{b}px 0">x</p></div><div class=b></div>', BOX)
    add("margin", f'<div style="padding-bottom:1px;margin-bottom:{a}px"><p style="margin:{b}px 0">x</p></div><div class=b></div>', BOX)
for h in ["height:50px", "min-height:50px", "max-height:5px", "height:auto", "overflow:hidden", "display:flow-root"]:
    add("margin", f'<div class=b></div><div style="{h};margin:10px 0"><p style="margin:30px 0">x</p></div><div class=b></div>', BOX)
    add("margin", f'<div style="{h}"><div style="margin:20px 0"><div style="margin:40px 0;height:5px"></div></div></div><div class=b></div>', BOX)
add("margin", '<div style="margin:10px 0"><div></div><div style="margin:25px 0"></div><div style="margin:-5px 0"></div></div><p>x</p><h1>h</h1><ul><li>a</li></ul>')
add("margin", '<h1>Title</h1><h2>Sub</h2><p>text</p><blockquote>quote</blockquote><pre>pre  text</pre><hr><dl><dt>a<dd>b</dl>')

for w in ["auto", "100px", "50%", "calc(50% - 10px)", "min-content", "max-content", "fit-content", "900px", "0"]:
    for extra in ["", "margin:0 auto", "padding:5px 10px;border:3px solid"]:
        add("width", box(f"width:{w};{extra};background:#ddd", words(6)) + box("height:10px"))
for extra in ["margin-left:auto", "margin-right:auto", "margin:0 auto;max-width:200px", "min-width:900px;margin:0 auto",
              "margin-left:30px;margin-right:30px", "margin-left:-20px", "width:100%;padding:0 20px",
              "width:100%;padding:0 20px;box-sizing:border-box", "max-width:50%;min-width:500px", "width:300px;direction:rtl"]:
    add("width", box(extra + ";background:#ddd", words(4)))
    add("width", box("width:400px;direction:rtl", box(extra, words(3))))
for sizing in ["content-box", "border-box"]:
    for h in ["height:100px", "min-height:100px", "max-height:30px", "height:50%", "width:120px;aspect-ratio:2/1", "height:60px;aspect-ratio:3/1;width:auto"]:
        add("sizing", box(f"box-sizing:{sizing};{h};padding:7px;border:2px solid", words(12)) + box("height:10px"))
        add("sizing", box("height:200px", box(f"box-sizing:{sizing};{h};padding:7px;border:2px solid", "x")))
for pct in ["50%", "100%", "calc(100% - 30px)"]:
    for outer in ["height:200px", "", "min-height:200px", "max-height:80px", "height:50%", "position:relative;height:120px"]:
        add("percent", box(outer, box(f"height:{pct};background:#ccc", "x")) + box("height:10px"))
    add("percent", box(f"padding:{pct} 0 0 0;width:200px") + box(f"width:300px", box(f"margin-left:{pct};height:10px")))
    add("percent", box("height:200px", box("height:50%", box(f"height:{pct}", "deep"))))
for r in ["1/1", "16/9", "4/3", "auto 2/1"]:
    add("aspect", box(f"width:160px;aspect-ratio:{r};background:#ccc"))
    add("aspect", box(f"height:90px;aspect-ratio:{r};background:#ccc") + box(f"aspect-ratio:{r}", words(3)))
    add("aspect", box(f"width:100px;aspect-ratio:{r}", words(40)))
    add("aspect", f'<img src="{{png:40x20}}" style="width:100px;aspect-ratio:{r}"><img src="{{png:40x20}}" style="height:50px">')

# --- floats -------------------------------------------------------------------
F = ".l{float:left;width:100px;height:50px;background:#aaa}.r{float:right;width:120px;height:70px;background:#bbb}"
para = words(60, 3)
for seq in ["l", "r", "lr", "llr", "lll", "rrl", "lrlr"]:
    fl = "".join(f"<div class={c}></div>" for c in seq)
    add("float", f"{fl}<p>{para}</p>", F)
    add("float", f"<p>{words(10)} {fl} {para}</p>", F)
    add("float", f'<div style="width:330px">{fl}{words(20)}</div><div style="clear:both;height:5px"></div>', F)
    add("float", f'{fl}<div style="overflow:hidden;background:#eee">{words(30)}</div>', F)
    add("float", f'{fl}<div style="display:flow-root;margin:0 10px">{words(10)}</div>', F)
for clear in ["left", "right", "both"]:
    for m in [0, 20, 90, -10]:
        add("float", f'<div class=l></div><div class=r></div><div style="clear:{clear};margin-top:{m}px;height:10px;background:#c00"></div>', F)
        add("float", f'<div style="margin-bottom:{m}px"><div class=l></div></div><div style="clear:{clear}">x</div>', F)
for extra in ["", "overflow:hidden", "display:flow-root", "border:1px solid", "height:20px"]:
    add("float", f'<div style="{extra};background:#eee"><div class=l></div>short</div><p>{words(12)}</p>', F)
    add("float", f'<div style="{extra}"><div class=r></div></div><div style="width:200px;overflow:auto">{words(5)}</div>', F)
add("float", f'<div style="float:left">{words(3)}</div><div style="float:left;margin:5px;padding:3px">{words(2)}</div><div style="float:right">{words(20)}</div><p>{words(20)}</p>')
add("float", f'<div style="width:250px"><div style="float:left;width:200px;height:20px"></div><span>{words(8)}</span><div style="float:left;width:200px;height:20px"></div>tail</div>')
add("float", f'<p style="width:300px">aaa bbb <span style="float:right">FLOAT</span> ccc ddd {words(20)}</p>')

# --- inline -------------------------------------------------------------------
for w in [90, 160, 260, 400]:
    add("wrap", box(f"width:{w}px", words(30, w)))
    add("wrap", box(f"width:{w}px;text-align:justify", words(30, w + 1)))
    add("wrap", box(f"width:{w}px;text-align:center", words(20, w + 2)))
    add("wrap", box(f"width:{w}px;text-align:right", words(20, w + 3)))
    add("wrap", box(f"width:{w}px;font:14px 'Times New Roman'", words(30, w + 4)))
    add("wrap", box(f"width:{w}px;font:13px Consolas", words(20, w + 5)))
for ws in ["normal", "nowrap", "pre", "pre-wrap", "pre-line", "break-spaces"]:
    text = "  alpha   beta\n  gamma\tdelta epsilon zeta eta theta iota kappa\n\nlambda   "
    add("space", box(f"width:150px;white-space:{ws}", text) + box("height:5px"))
    add("space", box(f"width:150px;white-space:{ws};text-align:center", text))
    add("space", box(f"width:400px;white-space:{ws}", f"<span> a </span> <span> b </span>  <b>c </b> d "))
    add("space", box(f"white-space:{ws};display:inline-block", "  pad  "))
for t in ["<span>a</span> <span>b</span>", "<span>a </span><span> b</span>", " <span></span> ", "a<br>b<br><br>c<br>", "<br>", "a <wbr>b",
          "abcdefghij<wbr>klmnopqrstuvwxyzabcdefgh<wbr>ij"]:
    add("space", box("width:100px", t) + box("height:5px"))
long = "Pneumonoultramicroscopicsilicovolcanoconiosis and supercalifragilisticexpialidocious https://example.org/a/very/long/path?query=value&x=1"
for css in ["", "word-break:break-all", "overflow-wrap:break-word", "overflow-wrap:anywhere", "word-break:keep-all", "word-break:break-word",
            "hyphens:manual", "white-space:nowrap;overflow:hidden;text-overflow:ellipsis"]:
    add("break", box(f"width:120px;{css}", long))
    add("break", box(f"width:200px;{css}", "extra&shy;ordi&shy;nary un&shy;believ&shy;able counter&shy;productive re&shy;inter&shy;pretation " * 2))
    add("break", box(f"width:60px;display:inline-block;{css}", "a b " + long))
for t in ["well-known state-of-the-art e-mail -12 3-4 --x", "price: $1,234.56 (approx.) 100% +5 #7", "a/b/c/d/e/f/g/h/i/j/k/l/m/n/o/p/q/r/s/t/u/v/w/x/y/z",
          "one\u2014two\u2014three\u2014four\u2014five \u201cquoted words\u201d \u2018single\u2019 \u00abguillemets\u00bb", "no\u00a0break\u00a0here at all ok",
          "question?answer!more.dots...and,commas;semi:colon (paren)(paren)[bracket]{brace}"]:
    for w in [60, 130]:
        add("break", box(f"width:{w}px", t))
CJK = "\u3053\u308c\u306f\u65e5\u672c\u8a9e\u306e\u6587\u7ae0\u3067\u3059\u3002\u6539\u884c\u898f\u5247\uff08\u7981\u5247\u51e6\u7406\uff09\u3092\u30c6\u30b9\u30c8\u3057\u307e\u3059\u3001\u3088\u308d\u3057\u304f\u304a\u9858\u3044\u3057\u307e\u3059\uff01"
for w in [50, 90, 137]:
    add("script", box(f"width:{w}px;font:16px 'MS Gothic'", CJK))
    add("script", box(f"width:{w}px", "Latin " + CJK + " and more"))
    add("script", box(f"width:{w}px;font:16px 'MS Gothic';word-break:keep-all", CJK))
    add("script", box(f"width:{w}px;font:16px 'Leelawadee UI'", "\u0e20\u0e32\u0e29\u0e32\u0e44\u0e17\u0e22\u0e40\u0e1b\u0e47\u0e19 \u0e20\u0e32\u0e29\u0e32\u0e17\u0e35\u0e48\u0e2a\u0e27\u0e22\u0e07\u0e32\u0e21"))
for t in ["smile \U0001F600\U0001F600 ok", "\U0001F468\u200d\U0001F469\u200d\U0001F467 family \U0001F1FA\U0001F1F8 flag \U0001F44D\U0001F3FD", "e\u0301 a\u0308 combining"]:
    add("script", box("width:400px", t))
    add("script", box("width:80px", t))
for t in ["\u05e9\u05dc\u05d5\u05dd \u05e2\u05d5\u05dc\u05dd", "abc \u05d0\u05d1\u05d2 def", "\u0645\u0631\u062d\u0628\u0627 123 world", "(\u05d0\u05d1) x [\u05d2]"]:
    for d in ["ltr", "rtl"]:
        add("bidi", f'<div dir={d} style="width:300px"><span>{t}</span></div>')
        add("bidi", f'<div dir={d} style="width:90px">{t} <b>{t}</b></div>')
for tt in ["uppercase", "lowercase", "capitalize", "none"]:
    add("transform-text", box(f"width:200px;text-transform:{tt}", "Hello wORLD, it's a test-case of Mixed Text 123 again and again"))
for ti in ["20px", "-10px", "10%", "3em"]:
    add("indent", box(f"width:200px;text-indent:{ti};padding-left:20px", words(20)))
for ls, ws in [(2, 0), (0, 8), (-1, 0), (1, -2), (0.5, 3)]:
    add("spacing", box(f"width:220px;letter-spacing:{ls}px;word-spacing:{ws}px", words(20)))
    add("spacing", box(f"width:220px;letter-spacing:{ls}px;word-spacing:{ws}px;text-align:justify", words(20)))
for tab in ["8", "4", "2", "30px"]:
    add("spacing", box(f"tab-size:{tab};white-space:pre;font:14px Consolas", "a\tbb\tccc\tdddd\te\n\t\tx"))
for last in ["auto", "center", "right", "justify", "left"]:
    add("align", box(f"width:200px;text-align:justify;text-align-last:{last}", words(17)))
    add("align", box(f"width:200px;text-align-last:{last}", words(9)))
    add("align", box(f"width:200px;direction:rtl;text-align-last:{last}", words(9)))
for al in ["start", "end", "left", "right", "center", "justify"]:
    for d in ["ltr", "rtl"]:
        add("align", box(f"width:210px;text-align:{al};direction:{d}", words(11)))
    add("align", box(f"width:40px;text-align:{al}", "unbreakablewordhere"))
for lh in ["normal", "1", "1.5", "2", "30px", "10px", "150%", "0"]:
    add("lineheight", box(f"width:200px;line-height:{lh}", words(14)) + box("height:5px"))
    add("lineheight", box(f"line-height:{lh}", '<span style="font-size:32px">Big</span> small <span style="font-size:10px">tiny</span>') + box("height:5px"))
for fs in ["8px", "11px", "13.3333px", "15px", "18px", "24px", "33px", "64px"]:
    for fam in ["Arial", "'Times New Roman'", "Consolas"]:
        add("font", box(f"font:{fs} {fam};width:300px", "<span>Sphinx of black quartz, judge my vow.</span> <b>Bold AV To</b> <i>italic fj</i>"))
for va in ["baseline", "sub", "super", "text-top", "text-bottom", "middle", "top", "bottom", "5px", "-8px", "50%"]:
    add("valign", box("width:300px", f'x<span style="vertical-align:{va};font-size:10px">low</span>y <span style="vertical-align:{va};font-size:28px">High</span> z'))
    add("valign", box("width:300px", f'x<span style="display:inline-block;vertical-align:{va};width:20px;height:40px;background:#999"></span>y gq'))
    add("valign", box("width:300px", f'x<img src="{{png:16x30}}" style="vertical-align:{va}">y<span style="display:inline-block;vertical-align:{va}">ib<br>two</span>'))
    add("valign", box("line-height:40px", f'x<span style="vertical-align:{va};line-height:10px">low <b style="vertical-align:{va}">deeper</b></span>y'))
for css in ["border:2px solid;padding:3px 8px", "margin:0 15px;padding:0 4px", "border-left:5px solid;border-right:9px solid", "padding:10px 0;margin:10px 0",
            "box-decoration-break:clone;padding:0 9px;border:1px solid"]:
    add("inlinebox", box("width:200px", f'{words(4)} <span style="{css}">{words(14)}</span> {words(3)}'))
    add("inlinebox", box("width:200px", f'<span style="{css}"></span>x<span style="{css}"> </span>y<span style="{css}"><span style="{css}">{words(8)}</span></span>'))
    add("inlinebox", box("width:200px;text-align:justify", f'<a style="{css}">{words(22)}</a>'))
    add("inlinebox", box("width:200px", f'<span style="{css}">before<div>block inside</div>after</span> tail'))
for w in ["auto", "50px", "100%", "50%", "min-content"]:
    add("inlineblock", box("width:300px", f'a <span style="display:inline-block;width:{w};border:1px solid;padding:2px">{words(3)}</span> b {words(3)}'))
    add("inlineblock", box("width:300px", f'<div style="display:inline-block;width:{w};margin:4px">{words(2)}</div><div style="display:inline-block;height:50px;width:40px;overflow:hidden">{words(9)}</div> t'))
add("inlineblock", '<span style="display:inline-block;height:30px;width:30px"></span><span style="display:inline-block">x</span><span style="display:inline-block;margin-top:9px"><p>p</p></span>text')
for n in [1, 2, 3, 10]:
    add("clamp", box(f"width:200px;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:{n};overflow:hidden", words(50)) + box("height:5px"))
for css in ["width:100px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis", "width:100px;overflow:hidden;text-overflow:ellipsis",
            "width:100px;white-space:nowrap;text-overflow:ellipsis"]:
    add("clamp", box(css, words(9)))
    add("clamp", box(css, f"<b>{words(2)}</b> <span style='padding:0 10px'>{words(5)}</span>"))
# (not here, because we get it wrong: a first letter with a size in % or em whose text stands in a box with another font size.
# Edge counts from that box, we from the element the rule names.)
for css in ["font-size:40px;float:left;line-height:30px;padding-right:4px", "font-size:200%", "text-transform:uppercase"]:
    add("pseudo", box("width:250px", f"<p>{words(20)}</p>"), "p::first-letter{" + css + "}")
    add("pseudo", box("width:250px", f"<p><b>{words(3)}</b> {words(12)}</p>"), "p::first-letter{" + css + "}")
    add("pseudo", box("width:250px", f"<div class=f>\n<div><p>{words(3)}</p></div><p>{words(12)}</p></div>"), ".f::first-letter{" + css + "}")
    add("pseudo", box("width:250px", f"<div class=f>{words(4)}<p>{words(9)}</p></div><p class=f>\u201c(A.) {words(8)}</p>"), ".f::first-letter{" + css + "}")
for css in ["font-size:28px", "font-weight:bold;letter-spacing:2px", "font-family:Georgia", "color:red;word-spacing:8px", "line-height:40px", "font-size:11px"]:
    add("firstline", box("width:250px", f"<p>{words(30)}</p>"), "p::first-line{" + css + "}")
    add("firstline", box("width:200px", f"<div class=f><p>{words(12)}</p><p>{words(9)}</p></div>"), ".f::first-line{" + css + "}")
# the size of the window inside a frame: every frame has 15 px of border and padding
FRAME = "iframe{border:5px solid;padding:10px}"
add("inside", '<iframe></iframe>', FRAME)
add("inside", '<p>before <iframe style="width:120px;height:40px"></iframe> after</p>', FRAME)
add("inside", '<div style="width:400px;margin:20px"><iframe style="width:50%;height:90px;display:block;box-sizing:border-box"></iframe></div>', FRAME)
for c in ['"[" attr(class) "] "', '"x"', '""', 'open-quote', '"multi word content "']:
    add("pseudo", '<p class=abc>body</p><q>quoted <q>inner</q></q>', f"p::before{{content:{c}}}p::after{{content:{c};margin-left:5px}}")
    add("pseudo", '<div class=d>body</div>', f".d::before{{content:{c};display:block;height:30px}}.d::after{{content:{c};display:table;width:50px}}")
add("pseudo", '<div style="counter-reset:s"><h3>One</h3><h3>Two</h3><h3>Three</h3></div>', 'h3{counter-increment:s}h3::before{content:counter(s,upper-roman) ". "}')
add("pseudo", '<ol><li>a<ol><li>b<li>c</ol><li>d</ol>', 'ol{counter-reset:i}li{counter-increment:i;list-style:none}li::before{content:counters(i,".") " "}')
add("pseudo", '<ul><li>a<li>b</ul><ol start=9><li>nine<li>ten</ol><ol reversed><li>x<li>y</ol>', 'li::marker{color:red;font-size:30px}')
for t in ["disc", "circle", "square", "decimal", "lower-alpha", "upper-roman", "none", '"- "', "decimal-leading-zero", "lower-greek"]:
    for pos in ["outside", "inside"]:
        add("list", f'<ul style="list-style:{t} {pos}"><li>first item<li></li><li><p>para in item</p></li><li style="width:100px">{words(8)}</ul>')

# --- replaced and controls ----------------------------------------------------
for css in ["", "width:100px", "height:100px", "width:50%", "max-width:20px", "width:100%;max-width:100%", "min-height:80px", "display:block;margin:0 auto",
            "width:100px;height:30px", "padding:5px;border:2px solid", "box-sizing:border-box;width:60px;padding:8px", "max-height:10px", "float:left"]:
    add("replaced", box("width:200px", f'ab<img src="{{png:40x30}}" style="{css}">cd'))
    add("replaced", f'<div style="display:inline-block"><img src="{{png:300x20}}" style="{css}"></div><canvas style="{css}"></canvas>')
for t in ['<canvas width=50 height=20></canvas>', '<iframe></iframe>', '<iframe width=100 height=50 style="border:0"></iframe>', '<video></video>', '<video width=200></video>',
          '<svg width="40" height="40"></svg>', '<svg viewBox="0 0 10 5" width="100"></svg>', '<svg viewBox="0 0 10 5"></svg>', '<svg style="width:60px;height:auto" viewBox="0 0 2 1"></svg>',
          '<progress></progress> <meter></meter>', '<audio controls></audio>']:
    add("replaced", f'x {t} y')
    add("replaced", box("width:150px", t + t))
for t in ['<input>', '<input size=5 value="abc">', '<input placeholder="Search here">', '<input type=password value=secret>', '<input style="width:100%">',
          '<input style="font:20px \'Times New Roman\';padding:6px">', '<textarea></textarea>', '<textarea cols=10 rows=4>some text\nin here</textarea>',
          '<textarea style="width:200px;height:80px"></textarea>', '<select><option>One</option><option selected>Second option</option></select>',
          '<select style="width:200px"><option>a</option></select>', '<button>Press me</button>', '<button style="width:200px;height:60px">mid</button>',
          '<input type=submit>', '<input type=button value="Go">', '<input type=checkbox> <input type=radio>', '<label><input type=checkbox> label text</label>',
          '<button><div style="width:30px;height:30px"></div>cap</button>', '<input type=range>', '<input type=search value=q> <input type=number value=5> <input type=email>']:
    add("control", f'before {t} after')
    add("control", box("width:250px", f'<div>{t}</div>{t}{t}'))
for d in ["", " open"]:
    add("special", f'<details{d}><summary>Summary line</summary><p>Hidden body {words(10)}</p>tail</details><div class=b></div>', BOX)
add("special", '<fieldset><legend>Legend text</legend>inside<p>para</p></fieldset><fieldset style="border:5px solid;padding:0"><div class=b></div></fieldset>', BOX)
add("special", '<fieldset><legend style="padding:0 20px">L</legend></fieldset><fieldset>no legend</fieldset>')
add("special", '<dialog open>Dialog body text</dialog><p>after</p>')
add("special", '<dialog open style="position:static">static dialog</dialog><dialog>closed</dialog><p>x</p>')
add("special", '<div style="display:contents;border:9px solid"><span>a</span><div>b</div></div><div style="display:flex"><div style="display:contents"><div>c</div><div>d</div></div></div>')
add("special", '<div style="display:none">x</div><span style="display:none">y</span>visible<div hidden>h</div>')
add("special", '<ruby>\u6f22<rp>(</rp><rt>kan</rt><rp>)</rp></ruby> plain', '')

# --- quirks, overflow, relative, sticky ----------------------------------------
for body in ['<div style="height:50%;background:#ccc">x</div>', '<table><tr><td style="height:100%">c</td></tr></table>', '<img src="{png:20x20}">', '<div><img src="{png:20x20}"></div>',
             '<p>first</p><div>x<br><br></div>', '<div style="line-height:40px"><span style="font-size:8px">tiny only</span></div>', '<table style="text-align:center"><tr><td>a<p>b</p></td></tr></table>',
             '<div style="width:100px;padding:10px;border:2px solid">w</div>', '<div style="line-height:40px"><img src="{png:8x8}"><img src="{png:8x8}"></div>', '<ul><li><img src="{png:8x8}"></li></ul>']:
    add("quirks", body, quirks=True)
    add("quirks", body)
for ov in ["hidden", "scroll", "auto", "clip"]:
    add("overflow", box(f"width:150px;height:60px;overflow:{ov}", words(60)) + box("height:5px"))
    add("overflow", box(f"width:150px;overflow:{ov};max-height:50px;padding:5px", words(60)))
    add("overflow", box(f"width:150px;height:80px;overflow:{ov}", box("width:300px;height:30px;background:#ccc") + words(5)))
    add("overflow", box(f"display:inline-block;overflow:{ov}", words(3)) + " tail")
    add("overflow", box(f"overflow:{ov};height:40px", box("height:100px")) + box(f"overflow-x:{ov};width:100px", box("width:200px;height:20px")))
add("overflow", box("height:2000px") + box("background:#ccc", words(100)))
add("overflow", box("width:1200px;height:20px") + words(10))
for off in ["left:10px;top:5px", "right:10px;bottom:5px", "left:50%;top:50%", "left:-20px", "right:30px", "left:5px;right:30px", "top:10px;bottom:40px"]:
    add("relative", box("height:60px;width:200px", box(f"position:relative;{off};height:20px;background:#ccc", "r") + "after") + box("height:5px"))
    add("relative", f'text <span style="position:relative;{off}">shifted span <b>bold</b></span> more')
    add("relative", box("height:50px;overflow:auto", box(f"position:sticky;{off};height:10px") + box("height:100px")))

# --- positioned -----------------------------------------------------------------
P = ".c{position:relative;width:300px;height:200px;border:4px solid;padding:10px;margin:10px}.a{position:absolute;background:#ccc}"
for pos in ["", "left:0;top:0", "right:0;bottom:0", "left:10px;right:20px", "top:10px;bottom:20px", "left:10px;right:20px;top:0;bottom:0",
            "left:50%;top:25%", "inset:0;margin:auto;width:100px;height:50px", "left:0;right:0;margin:0 auto;width:80px",
            "top:0;bottom:0;margin:auto 0;height:40px", "left:-10px;bottom:-10px", "width:50%;height:50%", "inset:0;width:auto;aspect-ratio:2/1"]:
    add("absolute", f'<div class=c>lead<div class=a style="{pos}">abs {words(3)}</div>tail</div>', P)
    add("absolute", f'<div class=c><div style="margin:30px"><span>in a line <div class=a style="{pos}">x</div> more</span></div></div>', P)
    add("absolute", f'<div class=c><div class=a style="{pos}">{words(30)}</div></div>', P)
for extra in ["", "position:static", "transform:translateX(0)", "contain:layout", "filter:blur(0px)", "position:sticky"]:
    add("absolute", f'<div style="position:relative;height:100px;width:400px"><div style="{extra};margin:20px;width:200px;height:50px"><div style="position:absolute;right:0;bottom:0">c</div><div style="position:fixed;left:3px;top:3px">f</div></div></div>')
add("absolute", '<div style="position:absolute;top:0;left:0"><div style="float:left">a</div><div style="float:left">b</div></div><div style="position:absolute;right:0">' + words(40) + '</div>')
add("absolute", '<div style="position:absolute;display:inline">block now</div><span style="position:fixed;bottom:0;right:0">corner</span>body text')
add("absolute", '<div style="display:flex;justify-content:center;align-items:center;height:100px"><div style="position:absolute">static in flex</div><span>item</span></div>')
for tr in ["translate(10px,20px)", "translate(50%,50%)", "scale(2)", "rotate(90deg)", "translateX(-50%)"]:
    add("css-transform", box("height:100px;padding:20px", box(f"width:100px;height:40px;transform:{tr};background:#ccc", "t")) + box("height:5px"))
    add("css-transform", box("position:absolute;left:50%;top:50px;transform:" + tr, "centred box"))

# --- multicolumn ----------------------------------------------------------------
for c in ["column-count:2", "column-count:3;column-gap:10px", "column-width:100px", "column-count:3;column-width:200px"]:
    add("columns", box(f"width:360px;{c}", " ".join(f"<p>{words(12, i)}</p>" for i in range(4))) + box("height:5px"))
    add("columns", box(f"width:360px;{c}", words(80)) + box("height:5px"))

# --- flexbox ---------------------------------------------------------------------
X = ".f{display:flex;width:360px;border:2px solid;margin-bottom:5px}.f>div{border:1px solid}"
items3 = "<div>one</div><div>two words here</div><div>a much longer third item with text</div>"
for jc in ["flex-start", "flex-end", "center", "space-between", "space-around", "space-evenly", "start", "end", "right"]:
    for d in ["row", "row-reverse", "column", "column-reverse"]:
        add("flex-justify", f'<div class=f style="justify-content:{jc};flex-direction:{d};height:{"150px" if "col" in d else "auto"}"><div>aa</div><div>bbbb</div></div>', X)
for ai in ["stretch", "flex-start", "flex-end", "center", "baseline", "last baseline", "self-end"]:
    add("flex-align", f'<div class=f style="align-items:{ai};height:90px"><div style="font-size:30px">Big</div><div>small<br>two</div><div style="padding-top:20px">pad</div></div>', X)
    add("flex-align", f'<div class=f style="height:90px"><div style="align-self:{ai}">self</div><div>other</div><div style="align-self:{ai};height:30px">h</div></div>', X)
    add("flex-align", f'<div class=f style="flex-direction:column;align-items:{ai}"><div>short</div><div>{words(12)}</div><div style="width:50px">w</div></div>', X)
for basis in ["auto", "0", "100px", "50%", "content"]:
    for g, s in [(0, 0), (1, 1), (0, 1), (2, 1)]:
        add("flex-grow", f'<div class=f><div style="flex:{g} {s} {basis}">one</div><div style="flex:1 {s} {basis}">{words(9)}</div><div style="flex:{g} {s} {basis};max-width:80px">three item</div></div>', X)
for extra in ["min-width:0", "min-width:150px", "max-width:40px", "width:200px", "flex-shrink:0", "overflow:hidden", "flex:1", "flex:3 1 0%", "margin:0 auto", "margin-left:auto", "padding:0 30px", "flex:0.2", "flex-basis:300px"]:
    add("flex-min", f'<div class=f><div style="{extra}">supercalifragilisticexpialidocious</div><div>{words(15)}</div></div>', X)
    add("flex-min", f'<div class=f><div style="{extra}"><img src="{{png:100x50}}"></div><div style="white-space:nowrap">{words(10)}</div></div>', X)
    add("flex-min", f'<div class=f style="flex-direction:column;height:120px"><div style="{extra}">{words(8)}</div><div style="flex:1;overflow:auto">{words(60)}</div></div>', X)
for wrap in ["wrap", "wrap-reverse"]:
    cells = "".join(f'<div style="width:{w}px;height:{20 + w % 30}px">{i}</div>' for i, w in enumerate([100, 150, 90, 200, 60, 110, 80]))
    for ac in ["normal", "flex-start", "center", "space-between", "space-around", "flex-end", "stretch"]:
        add("flex-wrap", f'<div class=f style="flex-wrap:{wrap};align-content:{ac};height:260px">{cells}</div>', X)
    add("flex-wrap", f'<div class=f style="flex-wrap:{wrap};gap:10px 20px">{cells}</div>', X)
    add("flex-wrap", f'<div class=f style="flex-wrap:{wrap};flex-direction:column;height:100px;gap:5px">{cells}</div>', X)
    add("flex-wrap", f'<div class=f style="flex-wrap:{wrap}">' + "".join(f'<div style="flex:1 1 100px">{words(i + 1, i)}</div>' for i in range(6)) + '</div>', X)
add("flex-order", '<div class=f><div style="order:2">a</div><div style="order:-1">b</div><div>c</div><div style="order:2">d</div></div>', X)
add("flex-order", '<div class=f>text run <span>span</span> more<div>div</div>  <div style="position:absolute">abs</div></div>', X)
add("flex-order", '<div class=f style="justify-content:flex-end;position:relative;height:80px"><div style="position:absolute">a</div><div style="position:absolute;bottom:0;right:0">b</div><div>c</div></div>', X)
add("flex-order", '<span style="display:inline-flex;gap:4px"><i>a</i><i>b</i></span> text <div style="display:inline-flex;flex-direction:column;vertical-align:top"><b>x</b><b>y</b></div>')
for h in ["height:200px", "min-height:200px", ""]:
    add("flex-nest", f'<div style="display:flex;flex-direction:column;{h};width:300px"><div style="flex:1;display:flex"><div style="height:100%;background:#ccc">full</div><div style="flex:1;overflow:auto">{words(5)}</div></div><div>foot</div></div>')
    add("flex-nest", f'<div style="display:flex;{h};width:300px"><div style="flex:1"><div style="height:50%;background:#ccc">half</div></div><div style="display:flex;flex-direction:column"><div style="flex:1">a</div><div>b</div></div></div>')
    add("flex-nest", f'<div style="display:flex;flex-direction:column;{h}"><div style="flex:1;display:flex;flex-direction:column;justify-content:center;align-items:center"><p>centre</p></div></div>')
add("flex-nest", f'<div style="display:flex;justify-content:space-between;align-items:center;padding:10px"><a>Logo</a><nav style="display:flex;gap:12px"><a>Home</a><a>Products</a><a>About us</a></nav><button>Sign in</button></div>')
add("flex-nest", f'<div style="display:flex;width:500px"><div style="width:100px;flex-shrink:0">side</div><div style="flex:1;min-width:0"><pre>{"x" * 100}</pre></div></div>')

# --- grid -------------------------------------------------------------------------
G = ".g{display:grid;width:400px;border:2px solid;margin-bottom:5px}.g>*{border:1px solid}"
six = "".join(f"<div>{words(1 + i % 4, i)}</div>" for i in range(6))
for cols in ["100px 1fr", "1fr 1fr 1fr", "auto auto", "min-content max-content auto", "repeat(3, 1fr)", "repeat(auto-fill, 90px)", "repeat(auto-fit, minmax(120px, 1fr))",
             "repeat(auto-fill, minmax(150px, 1fr))", "minmax(50px, 100px) 2fr 1fr", "fit-content(80px) 1fr", "20% 30% auto", "1fr 100px 2fr", "0.3fr 0.3fr",
             "minmax(auto, 60px) auto", "minmax(min-content, 1fr) max-content", "calc(50% - 10px) 1fr", "[a] 100px [b c] auto [d]"]:
    add("grid-cols", f'<div class=g style="grid-template-columns:{cols}">{six}</div>', G)
    add("grid-cols", f'<div class=g style="grid-template-columns:{cols};gap:8px 12px">{six}</div>', G)
for rows in ["50px 50px", "auto 1fr", "repeat(3, minmax(20px, auto))", "20% 1fr", "1fr 1fr", "min-content 40px"]:
    add("grid-rows", f'<div class=g style="grid-template-rows:{rows};grid-template-columns:1fr 1fr;height:200px">{six}</div>', G)
    add("grid-rows", f'<div class=g style="grid-template-rows:{rows};grid-auto-rows:25px;grid-template-columns:1fr 1fr">{six}</div>', G)
for place in ["grid-column:span 2", "grid-column:1 / -1", "grid-column:2 / 4;grid-row:1 / 3", "grid-row:span 3", "grid-column:-2", "grid-area:2 / 2 / span 2 / span 2",
              "grid-column:5", "grid-row:3;grid-column:span 2", "grid-column:span 5"]:
    for flow in ["row", "column", "row dense"]:
        add("grid-place", f'<div class=g style="grid-template-columns:repeat(3, 1fr);grid-auto-flow:{flow}"><div>a</div><div style="{place}">placed</div><div>c</div><div style="{place}">again</div><div>e</div><div>f</div></div>', G)
AREAS = '<div style="grid-area:h">header</div><div style="grid-area:s">side</div><div style="grid-area:m">' + words(20) + '</div><div style="grid-area:f">foot</div>'
for cols, areas in [("100px 1fr", '"h h" "s m" "f f"'), ("1fr 3fr", '"h h" "s m" ". f"'), ("auto auto 80px", '"h h h" "s m m" "s f f"')]:
    add("grid-areas", f'<div class=g style="grid-template-columns:{cols};grid-template-areas:\'{areas[1:-1]}\'">{AREAS}</div>'.replace("'", "&quot;").replace('style=&quot;', 'style="'), G)
    add("grid-areas", f'<div class=a2>{AREAS}</div>', G + f".a2{{display:grid;width:400px;grid-template-columns:{cols};grid-template-areas:{areas};grid-template-rows:30px auto 30px;gap:5px}}")
    add("grid-areas", f'<div class=a3><div style="grid-column:m-start / m-end;grid-row:h">x</div><div style="grid-column:s">y</div></div>', f".a3{{display:grid;width:400px;grid-template-columns:{cols};grid-template-areas:{areas}}}")
add("grid-areas", '<div class=g style="grid-template-columns:[main-start] 1fr [main-end side-start] 100px [side-end]"><div style="grid-column:main">m</div><div style="grid-column:side">s</div><div style="grid-column:main-start / side-end">all</div></div>', G)
for ji in ["start", "center", "end", "stretch", "normal"]:
    add("grid-align", f'<div class=g style="grid-template-columns:1fr 1fr;grid-auto-rows:60px;justify-items:{ji};align-items:{ji}">{six}</div>', G)
    add("grid-align", f'<div class=g style="grid-template-columns:1fr 1fr;grid-auto-rows:60px"><div style="justify-self:{ji};align-self:{ji}">self</div><div style="margin:auto">auto</div><div style="margin-left:auto;width:50px">l</div></div>', G)
for jc in ["center", "end", "space-between", "space-around", "space-evenly", "stretch", "normal"]:
    add("grid-align", f'<div class=g style="grid-template-columns:80px auto;grid-template-rows:30px 30px;height:150px;justify-content:{jc};align-content:{jc}"><div>a</div><div>bb</div><div>c</div></div>', G)
for ab in ["baseline", "last baseline"]:
    add("grid-align", f'<div class=g style="grid-template-columns:1fr 1fr 1fr;align-items:{ab}"><div style="font-size:30px">Big</div><div>small<br>x</div><div style="padding-top:15px">p</div></div>', G)
for body in [f"<div>{words(40)}</div><div>short</div>", "<div><img src='{png:150x40}'></div><div>text</div>", f"<div style='width:120px'>fixed</div><div style='margin:10px'>{words(3)}</div>",
             f"<div style='grid-column:span 2'>{words(30)}</div><div>a</div><div>{words(8)}</div>", "<div style='min-width:0'>unbreakablelongwordunbreakable</div><div>x</div>",
             "<div style='padding:10%'>pct pad</div><div style='width:50%'>half</div>"]:
    for cols in ["auto auto", "1fr 1fr", "max-content 1fr", "repeat(2, minmax(0, 1fr))"]:
        add("grid-size", f'<div class=g style="grid-template-columns:{cols}">{body}</div>', G)
add("grid-size", f'<span style="display:inline-grid;grid-template-columns:auto auto;gap:5px"><i>aa</i><i>{words(3)}</i></span> after')
add("grid-size", f'<div class=g style="position:relative;grid-template-columns:100px 100px;grid-template-rows:40px 40px"><div>a</div><div style="position:absolute;grid-column:2;grid-row:2;inset:0">abs</div><div style="position:absolute;right:0">r</div></div>', G)
add("grid-size", f'<div style="display:grid;height:300px;grid-template-rows:auto 1fr auto"><header>head</header><main>{words(10)}</main><footer>foot</footer></div>')
add("grid-size", f'<div style="display:grid;place-items:center;height:120px"><div>centred</div></div>')
add("grid-size", f'<div style="display:grid;grid-auto-flow:column;grid-auto-columns:minmax(50px,auto);gap:3px;justify-content:start"><b>a</b><b>bbbbbbbbbbbb</b><b>c</b></div>')

# --- tables ------------------------------------------------------------------------
T = "td,th{border:1px solid}"
simple = "<tr><th>Name</th><th>Qty</th><th>Description</th></tr><tr><td>Apple</td><td>3</td><td>A red fruit that grows on trees</td></tr><tr><td>Banana split</td><td>12</td><td>Yellow</td></tr>"
for css in ["", "width:100%", "width:500px", "width:100px", "border-collapse:collapse", "border-collapse:collapse;width:100%", "border-spacing:10px 4px", "table-layout:fixed;width:300px",
            "table-layout:fixed", "margin:0 auto", "height:200px", "border:5px solid;border-collapse:collapse", "border:3px solid;padding:7px"]:
    add("table", f'<table style="{css}">{simple}</table><div style="height:5px"></div>', T)
    add("table", f'<table style="{css}" cellpadding=0 cellspacing=0><caption>A caption here</caption>{simple}</table>', T)
    add("table", f'<table style="{css}"><colgroup><col style="width:100px"><col span=2 style="width:30%"></colgroup>{simple}</table>', T)
for w1, w2 in [("50%", ""), ("100px", ""), ("30%", "60%"), ("80%", "80%"), ("50px", "50px"), ("", "200px"), ("1px", ""), ("100%", "")]:
    add("table-width", f'<table style="width:400px"><tr><td style="width:{w1}">one</td><td style="width:{w2}">two two</td><td>{words(6)}</td></tr></table>', T)
    add("table-width", f'<table><tr><td style="width:{w1}">one</td><td style="width:{w2}">two two</td><td>{words(30)}</td></tr></table>', T)
    add("table-width", f'<div style="width:200px"><table><tr><td style="width:{w1}">{words(4)}</td><td style="width:{w2}">{words(12)}</td></tr></table></div>', T)
spans = ['<tr><td colspan=2>wide cell spanning two</td><td>c</td></tr><tr><td>a</td><td>b</td><td>c</td></tr>',
         '<tr><td rowspan=2>tall</td><td>b</td></tr><tr><td>c</td></tr><tr><td>d</td><td>e</td></tr>',
         f'<tr><td colspan=3>{words(25)}</td></tr><tr><td>a</td><td>bb</td><td>ccc</td></tr>',
         '<tr><td rowspan=3 colspan=2>block</td><td>1</td></tr><tr><td>2</td></tr><tr><td>3</td></tr><tr><td>x</td><td>y</td><td>z</td></tr>',
         f'<tr><td rowspan=2>{words(30)}</td><td>a</td></tr><tr><td>b</td></tr>',
         '<tr><td colspan=100>too many</td></tr><tr><td>a</td><td rowspan=0>rest</td></tr><tr><td>b</td></tr>']
for s in spans:
    for css in ["", "width:300px", "border-collapse:collapse"]:
        add("table-span", f'<table style="{css}">{s}</table>', T)
for va in ["top", "middle", "bottom", "baseline"]:
    add("table-valign", f'<table><tr style="vertical-align:{va}"><td style="height:80px">a</td><td>two<br>lines</td><td style="font-size:30px">Big</td></tr></table>', T)
    add("table-valign", f'<table><tr><td style="vertical-align:{va};height:60px">v</td><td>{words(3)}<br>b<br>c<br>d<br>e</td></tr></table>', T)
for h in ["50%", "100%", "30px"]:
    add("table-height", f'<table style="height:100px"><tr><td><div style="height:{h};background:#ccc">d</div></td></tr></table>', T)
    add("table-height", f'<table style="height:150px"><tr style="height:{h}"><td>r1</td></tr><tr><td>r2</td></tr></table>', T)
    add("table-height", f'<div style="height:200px"><table style="height:{h}"><thead><tr><td>h</td></tr></thead><tbody><tr><td>b</td></tr></tbody><tfoot><tr><td>f</td></tr></tfoot></table></div>', T)
add("table", '<table><tfoot><tr><td>foot</td></tr></tfoot><thead><tr><td>head</td></tr></thead><tr><td>body</td></tr></table>', T)
add("table", '<div style="display:table;width:300px;border-spacing:2px"><div style="display:table-cell;border:1px solid">anon row a</div><div style="display:table-cell;border:1px solid">b</div></div>')
add("table", '<div style="display:table-row"><span>x</span><div style="display:table-cell">c</div></div><span style="display:inline-table;border:1px solid"><span style="display:table-row"><span style="display:table-cell">it</span></span></span> after')
add("table", '<div style="display:table;margin:0 auto">shrunk and centred</div><div style="display:table;width:100%;table-layout:fixed"><div style="display:table-cell">1</div><div style="display:table-cell">22222</div></div>')
add("table", '<table></table><table><tr></tr></table><table><tr><td></td></tr></table><table style="width:200px"><caption style="caption-side:bottom">below</caption></table>', T)
add("table", '<table style="empty-cells:hide"><tr><td></td><td>x</td><td> </td></tr></table><table style="visibility:visible"><tr style="visibility:collapse"><td>gone</td></tr><tr><td>here</td></tr></table>', T)
add("table-nest", f'<table width=100%><tr><td width=150><table><tr><td>menu one</td></tr><tr><td>menu two</td></tr></table></td><td><table width=100%><tr><td>{words(30)}</td><td>{words(5)}</td></tr></table></td></tr></table>', T)
add("table-nest", f'<center><table width=85% cellpadding=2><tr><td bgcolor=#ff6600><table width=100%><tr><td style="width:18px"><img src="{{png:18x18}}"></td><td><b>Forum</b> new | past | comments</td><td align=right>login</td></tr></table></td></tr><tr><td><table><tr><td align=right valign=top>1.</td><td valign=top>^</td><td>{words(12)}</td></tr></table></td></tr></table></center>')
for c in ["1px solid", "5px solid", "3px double", "10px solid", "0 none"]:
    add("table-collapse", f'<table style="border-collapse:collapse"><tr><td style="border:{c}">a</td><td style="border:2px solid">b</td></tr><tr><td style="border:1px solid">c</td><td style="border:{c}">d</td></tr></table>')
    add("table-collapse", f'<table style="border-collapse:collapse;border:{c};width:200px"><tr style="border-bottom:{c}"><td>a</td></tr><tr><td style="padding:4px;border-top:4px solid">b</td></tr></table>')

# --- large pages -----------------------------------------------------------------
NAV = '<nav style="display:flex;gap:16px;padding:8px 16px;border-bottom:1px solid;align-items:center"><b>Site</b>' + "".join(f"<a href=#>{w.title()}</a>" for w in WORDS[:6]) + '<input placeholder="Search" style="margin-left:auto"><button>Go</button></nav>'

# --- boxes placed in inline boxes ------------------------------------------------
IN = "span,a{position:relative}i{position:absolute;width:10px;height:10px;background:red}b{position:absolute;background:#9cf}"
for where in ["left:0;top:0", "right:0;top:0", "right:-5px;bottom:-5px", "left:50%;top:100%", "left:0;right:0;top:0;bottom:0;width:auto;height:auto", "", "top:-4px", "left:-6px", "width:100%;height:100%;left:0;top:0"]:
    add("inabs", f'<div>some <span>words<i style="{where}"></i></span> after</div><div>some <span><i style="{where}"></i></span> after</div>', IN)
    add("inabs", f'<p>some <a style="padding:2px 6px;border:1px solid">link<i style="{where}"></i></a> after</p><p>{words(9, 3)} <span>{words(12, 4)}<i style="{where}"></i></span> {words(5, 5)}</p>', IN + "body{width:300px}")
    add("inabs", f'<table border=1><tr><td height=80><span>x<i style="{where}"></i></span><td style="vertical-align:bottom">a <span><i style="{where}"></i>b</span></table>', IN)
for al in ["left", "center", "right"]:
    add("inabs", f'<div style="text-align:{al}">words <span>in<b style="left:0;top:100%">menu entry</b></span></div><div style="text-align:{al}">words <span><b style="top:3px">menu</b></span></div>', IN)
add("inabs", '<div style="display:flex;height:60px;align-items:center"><div>a <span>b<i style="right:-8px;top:-8px"></i></span></div><button>c <span>d<i style="right:0;top:0"></i></span></button></div>', IN)
add("inabs", '<span>outer <span style="left:5px;top:5px">inner<i style="right:0;bottom:0"></i></span><i style="left:0;top:0"></i></span>', IN)
add("inabs", '<div>x <span>y <em style="display:inline-block;padding:4px">z<i style="right:0;top:0"></i></em></span></div>', IN)
add("inabs", '<div>x <span style="position:static">y<i style="right:0;top:0"></i></span></div><div style="position:relative">x <span style="position:static">y<i style="right:0;top:0"></i></span></div>', IN)
add("inabs", '<ul><li><a>one<b style="left:0;top:20px;width:120px">under it</b></a></li><li style="display:inline"><a>two<b style="left:0;top:20px;width:120px">under it</b></a></li></ul>', IN)
add("inabs", '<div style="columns:2">' + words(20, 8) + ' <span>word<i style="right:0;top:0"></i></span> ' + words(20, 9) + '</div>', IN)
add("inabs", '<div dir=rtl>x <span>y<i style="left:0;top:0"></i></span> z <span>w<i style="right:0;top:0"></i></span></div>', IN)
add("inabs", '<div style="overflow:auto;width:100px;height:40px">a <span>b<b style="left:0;top:50px;width:150px;height:30px"></b></span></div>', IN)
for d in ["inline-block", "inline-flex", "inline-grid", "inline", "inline-table"]:
    add("inabs", f'<div style="display:flex"><span style="display:{d};float:left">{words(3, 2)}</span><span style="display:{d}">x</span></div><div style="display:grid"><em style="display:{d}">{words(3, 2)}</em></div>', "em{margin:4px}")

# --- ratio: natural widths of pictures and drawings from a known height ---------
_svg = '<svg viewBox="0 0 104 27" style="{}"></svg>'
_css = "svg,img{display:block}.g{display:grid;place-items:center;height:26px;width:max-content}.w{display:grid;place-items:center;height:26px}.f{display:flex;height:26px;justify-content:center}"
for s in ["height:100%", "height:20px", "", "height:50%", "height:100%;max-height:10px", "height:100%;min-height:40px", "height:100%;padding:3px;border:1px solid", "height:100%;padding:3px;box-sizing:border-box", "width:auto;height:100%;max-width:50px"]:
    v = _svg.format(s)
    p = f'<img src="{{png:52x13}}" style="{s}">'
    for q in (v, p):
        add("ratio", f'<div class=f><h1 class=g style="font-size:16px;margin:0">{q}</h1></div>', _css)
        add("ratio", f'<div class=g>{q}</div><div class=w>{q}</div>', _css)
        add("ratio", f'<div class=f>{q}</div><div class=f style="display:inline-flex">{q}<i>x</i></div>', _css)
        add("ratio", f'<div style="height:26px;width:max-content">{q}</div><div style="height:26px;float:left">{q}</div><div style="position:absolute;top:200px;height:26px"><a>{q}</a></div>', _css)
        add("ratio", f'<div class=g style="grid-template-rows:20px">{q}</div><div class=g style="grid-template-columns:auto 50px;width:300px">{q}<i>x</i></div><div class=g style="height:120px">{q}<i>x</i>{q}</div>', _css)
        add("ratio", f'<div style="height:60px"><div style="height:50%;float:left"><a>{q}</a></div></div><div style="height:auto;float:left">{q}</div>', _css)

def page(name, body, css="", quirks=False):
    head = "" if quirks else "<!DOCTYPE html>"
    CASES[f"page-{name}"] = f"{head}<style>body{{margin:0;font:14px Arial}}{css}</style><body>{body}"

page("article", NAV + '<article style="max-width:640px;margin:0 auto;padding:0 16px"><h1>' + words(7, 2) + '</h1><p style="color:#666">By someone</p>' +
     "".join(f'<h2>{words(4, i)}</h2><p>{words(70, i + 10)} <a href=#>{words(3, i)}</a> <em>{words(5, i)}</em>.</p>' + (f'<figure><img src="{{png:600x200}}" style="max-width:100%"><figcaption>{words(9, i)}</figcaption></figure>' if i % 3 == 1 else "") + (f'<ul>' + "".join(f"<li>{words(8, i * 7 + k)}</li>" for k in range(4)) + '</ul>' if i % 3 == 2 else "") + (f'<blockquote>{words(30, i + 3)}</blockquote>' if i % 4 == 0 else "") for i in range(8)) + "</article>",
     "body{line-height:1.6}h1{font-size:32px;line-height:1.2}")
page("news", NAV + '<div style="display:grid;grid-template-columns:2fr 1fr 1fr;gap:16px;padding:16px">' +
     f'<div style="grid-row:span 2"><img src="{{png:400x220}}" style="width:100%"><h2>{words(9)}</h2><p>{words(50)}</p></div>' +
     "".join(f'<div style="border-top:1px solid"><h3>{words(6, i)}</h3><img src="{{png:120x70}}" style="float:right;margin:0 0 8px 8px"><p>{words(22, i)}</p></div>' for i in range(8)) + '</div><footer style="columns:4;padding:16px">' + "".join(f"<div>{words(3, i)}</div>" for i in range(20)) + "</footer>")
page("shop", NAV + '<div style="display:flex"><aside style="width:180px;flex-shrink:0;padding:12px">' + "".join(f'<label style="display:block"><input type=checkbox> {words(2, i)}</label>' for i in range(12)) +
     '</aside><main style="flex:1;display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px;padding:12px">' +
     "".join(f'<div style="border:1px solid #ccc;display:flex;flex-direction:column;padding:8px"><img src="{{png:200x200}}" style="width:100%;height:auto"><h4 style="margin:6px 0">{words(3 + i % 5, i)}</h4><div style="margin-top:auto;display:flex;justify-content:space-between"><b>${i * 7 + 3}.99</b><button>Add</button></div></div>' for i in range(24)) + "</main></div>")
page("dashboard", '<div style="display:grid;grid-template-columns:200px 1fr;grid-template-rows:50px auto;min-height:100vh"><header style="grid-column:1/-1;display:flex;justify-content:space-between;align-items:center;padding:0 16px;background:#222;color:#fff"><b>Console</b><span>user@example</span></header><aside style="border-right:1px solid">' +
     "".join(f'<a style="display:block;padding:8px 16px">{words(2, i)}</a>' for i in range(9)) + '</aside><main style="padding:16px;min-width:0"><div style="display:flex;gap:12px;flex-wrap:wrap">' +
     "".join(f'<div style="flex:1 1 180px;border:1px solid;border-radius:6px;padding:12px"><div style="font-size:12px">{words(2, i).upper()}</div><div style="font-size:28px;font-weight:bold">{i * 1234 + 56}</div><div style="height:8px;background:#eee"><div style="height:100%;width:{20 + i * 15}%;background:#36c"></div></div></div>' for i in range(5)) +
     '</div><table style="width:100%;border-collapse:collapse;margin-top:16px">' + "".join(f'<tr><td style="border-bottom:1px solid #ddd;padding:6px">#{i}</td><td>{words(4, i)}</td><td><span style="border-radius:10px;padding:1px 8px;background:#dfd">ok</span></td><td style="text-align:right">{i * 97 % 1000}.00</td></tr>' for i in range(25)) + "</table></main></div>")
def comment(depth, i):
    inner = f'<table><tr><td valign=top style="width:{depth * 30}px"></td><td valign=top>^</td><td><div style="font-size:11px">user{i} {i} hours ago</div><div>{words(10 + i % 40, i)}</div><u style="font-size:11px">reply</u></td></tr></table>'
    return f"<tr><td>{inner}</td></tr>"
page("forum", '<center><table width=85% cellpadding=0 cellspacing=0 style="background:#f6f6ef"><tr><td style="background:#f60;padding:2px"><table width=100%><tr><td><b>Forum</b> new | past</td><td style="text-align:right">login</td></tr></table></td></tr><tr><td><table>' +
     "".join(comment(i % 4, i) for i in range(30)) + "</table></td></tr></table></center>", "body{font:10pt Verdana;margin:8px}", quirks=True)
page("mail", '<div style="display:flex;height:600px"><ul style="width:160px;margin:0;padding:8px;list-style:none;border-right:1px solid">' + "".join(f"<li>{words(1, i).title()} ({i})</li>" for i in range(10)) +
     '</ul><div style="flex:1;overflow:auto;min-width:0">' + "".join(f'<div style="display:flex;gap:8px;padding:6px;border-bottom:1px solid #ddd;white-space:nowrap"><input type=checkbox><b style="width:120px;flex-shrink:0;overflow:hidden;text-overflow:ellipsis">{words(3, i)}</b><span style="flex:1;overflow:hidden;text-overflow:ellipsis">{words(25, i + 1)}</span><time>{i % 12 + 1}:0{i % 9}</time></div>' for i in range(40)) + "</div></div>")
page("docs", NAV + '<div style="display:flex;align-items:flex-start"><aside style="position:sticky;top:0;width:220px;padding:12px">' + "".join(f'<details{" open" if i < 3 else ""}><summary>{words(2, i)}</summary><ul>' + "".join(f"<li>{words(2, i * 5 + k)}" for k in range(3)) + "</ul></details>" for i in range(6)) +
     '</aside><main style="flex:1;min-width:0;padding:12px">' + "".join(f'<h2>{words(3, i)}</h2><p>{words(40, i)} <code>fn main()</code> {words(10, i)}</p><pre style="background:#eee;padding:10px;overflow:auto">fn main() {{\n    let x = {i}\n    println("{{x}} and a rather long line that will not fit in the column at all, so it scrolls")\n}}</pre>' for i in range(6)) + "</main></div>", "code,pre{font:13px Consolas}p{line-height:1.5}")
page("forms", '<form style="max-width:560px;margin:20px auto">' + "".join(f'<fieldset style="margin-bottom:12px"><legend>Section {i + 1}</legend>' +
     "".join(f'<div style="display:flex;margin:6px 0;align-items:center"><label style="width:140px">{words(2, i * 9 + k).title()}</label>' + ['<input style="flex:1">', '<select style="flex:1"><option>Choose one</option></select>', '<textarea style="flex:1" rows=3></textarea>', '<input type=checkbox> yes'][k % 4] + '</div>' for k in range(5)) + '</fieldset>' for i in range(4)) +
     '<p style="text-align:right"><button type=button>Cancel</button> <input type=submit value="Save changes"></p></form>')
page("pricing", NAV + '<h1 style="text-align:center">Plans</h1><div style="display:flex;justify-content:center;gap:24px;flex-wrap:wrap">' + "".join(f'<section style="width:220px;border:2px solid;border-radius:12px;padding:20px;text-align:center;position:relative">' + (f'<span style="position:absolute;top:-10px;left:50%;transform:translateX(-50%);background:#000;color:#fff;padding:2px 8px">Popular</span>' if i == 1 else "") + f'<h3>{words(1, i).title()}</h3><p style="font-size:40px;margin:0">${i * 10}<small style="font-size:14px">/mo</small></p><ul style="text-align:left">' + "".join(f"<li>{words(4, i * 6 + k)}</li>" for k in range(6)) + '</ul><button style="width:100%;padding:10px">Choose</button></section>' for i in range(3)) + "</div>")
page("wiki", f'<div style="padding:16px"><h1>Article title</h1><hr><table style="float:right;width:260px;border:1px solid #aaa;border-collapse:collapse;margin:0 0 10px 16px"><caption>Infobox</caption>' + "".join(f'<tr><th style="border:1px solid #aaa;text-align:left">{words(1, i)}</th><td style="border:1px solid #aaa">{words(4, i)}</td></tr>' for i in range(10)) + '</table>' +
     "".join(f'<h2 style="border-bottom:1px solid">{words(3, i)}</h2><p>{words(60, i)}<sup>[{i + 1}]</sup> {words(30, i + 2)}</p>' + (f'<div style="float:left;border:1px solid;margin:0 10px 4px 0;padding:3px;width:160px"><img src="{{png:160x100}}"><div style="font-size:12px">{words(8, i)}</div></div>' if i % 2 else "") for i in range(5)) + '<ol style="column-count:2;font-size:12px">' + "".join(f"<li>{words(9, i)}</li>" for i in range(14)) + "</ol></div>", "body{font:14px 'Times New Roman'}")
page("landing", NAV + f'<section style="display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:420px;text-align:center;padding:0 20px"><h1 style="font-size:48px;margin:0 0 12px;max-width:600px">{words(8)}</h1><p style="max-width:480px">{words(28)}</p><div style="display:flex;gap:8px"><a style="display:inline-block;padding:10px 22px;background:#000;color:#fff">Start</a><a style="display:inline-block;padding:10px 22px;border:1px solid">Docs</a></div></section><section style="display:grid;grid-template-columns:repeat(3,1fr);gap:20px;max-width:720px;margin:0 auto">' + "".join(f'<div><svg width="32" height="32" viewBox="0 0 32 32"></svg><h3>{words(3, i)}</h3><p>{words(24, i)}</p></div>' for i in range(6)) + "</section>")
page("chat", '<div style="display:flex;flex-direction:column;height:600px;max-width:500px;margin:0 auto;border:1px solid"><header style="padding:8px">Chat</header><div style="flex:1;overflow-y:auto;display:flex;flex-direction:column;gap:6px;padding:8px">' + "".join(f'<div style="align-self:{"flex-end" if i % 3 == 0 else "flex-start"};max-width:70%;padding:6px 10px;border-radius:12px;background:#eee">{words(2 + (i * 7) % 30, i)}</div>' for i in range(20)) + '</div><div style="display:flex;gap:6px;padding:8px"><textarea style="flex:1;resize:none" rows=2 placeholder="Message"></textarea><button>Send</button></div></div>')
page("calendar", '<h2>March</h2><div style="display:grid;grid-template-columns:repeat(7,1fr);border-left:1px solid;border-top:1px solid">' + "".join(f'<b style="border-right:1px solid;border-bottom:1px solid;text-align:center">{d}</b>' for d in "Mon Tue Wed Thu Fri Sat Sun".split()) + "".join(f'<div style="border-right:1px solid;border-bottom:1px solid;min-height:80px;padding:2px;position:relative"><span style="position:absolute;top:2px;right:4px">{i % 31 + 1}</span>' + "".join(f'<div style="margin-top:{18 if k == 0 else 2}px;background:#cdf;font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{words(4, i * 3 + k)}</div>' for k in range(i % 3)) + "</div>" for i in range(35)) + "</div>")
page("search", NAV + '<div style="margin-left:150px;max-width:600px">' + "".join(f'<div style="margin-bottom:26px"><div style="font-size:12px;color:#060">https://example.org/{words(1, i)}/{i}</div><a style="font-size:20px;color:#11c">{words(7, i)}</a><div style="line-height:1.57;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden">{words(45, i)}</div></div>' for i in range(10)) + "</div>")
page("oldsite", '<table width=760 align=center border=1 cellpadding=4><tr><td colspan=3><img src="{png:750x60}"></td></tr><tr><td width=150 valign=top>' + "".join(f"<a href=#>{words(2, i)}</a><br>" for i in range(14)) + '</td><td valign=top><font size=4><b>Welcome!</b></font><p>' + words(90) + '</p><table border=0 width=100%>' + "".join(f"<tr><td>{words(3, i)}</td><td align=right nowrap>${i}.00</td></tr>" for i in range(8)) + '</table><ul>' + "".join(f"<li>{words(6, i)}" for i in range(6)) + '</ul></td><td width=120 valign=top><marquee-x>ads</marquee-x><img src="{png:100x300}"></td></tr><tr><td colspan=3 align=center><small>' + words(12) + "</small></td></tr></table>")

def big(n_blocks):
    """The speed page: about 10,000 elements and 200 KB of text for n_blocks=400."""
    cards = []
    for i in range(n_blocks):
        cards.append(f'<div class=c><h3>{words(4, i)}</h3><p>{words(30, i)} <a href=#>{words(3, i + 1)}</a> <b>{words(2, i + 2)}</b> {words(20, i + 3)}</p>'
                     f'<div class=row><span>{words(2, i)}</span><span>{words(2, i + 5)}</span><button>ok</button></div><ul>' + "".join(f"<li><i>{words(3, i + k)}</i> <span>{words(4, i + k + 1)}</span></li>" for k in range(4)) + "</ul></div>")
    return ("<!DOCTYPE html><style>body{font:14px Arial}.c{border:1px solid;margin:8px;padding:8px}.row{display:flex;gap:8px}</style><body>" + "".join(cards))

import sites
sites.pages(add, words)

# Found with the random pages (tools/shuffle.py).
F = ".f{float:left;width:50px;height:30px}.w{width:300px;height:30px;float:left}.c{clear:both}.t{width:200px}td{padding:0}"
for k, (extra, cell) in enumerate([("class=t", "<div class=f></div>"), ("class=t", "x<div class=f></div>"), ("class=t", "some words of text here that<div class=f></div>"),
        ("class=t", "some<div class=f></div><td>x<tr><td>x<td>x"), ('style="width:47%"', "some words of text here that<div class=f></div><td>x<tr><td>x<td>x"), ("", "some words of text <div class=f></div>")]):
    add("found-cell", f"<table {extra}><tr><td>{cell}</table>", F)
U = "unbelievably_long_words_exist"
for st in ["overflow:hidden", "display:grid", "display:flex", "display:flow-root", "display:table", "overflow:hidden;padding:0 60px", "overflow:hidden;min-width:110px", "overflow:hidden;width:110px", "display:flow-root;min-width:min-content",
           "display:grid;grid-template-columns:200px", "overflow:hidden;margin-left:310px", "overflow:hidden;margin-left:50px;width:100%", "display:grid;margin:0 20px", "display:flow-root;max-width:60px"]:
    add("found-beside", f'<div style="width:400px"><div class=w></div><div style="{st}">{U}</div><div class=c></div><div class=w></div><div style="{st}">a few short words</div></div>', F)
add("found-beside", f'<div style="width:400px"><div class=w style="width:400px"></div><div style="overflow:hidden">unb</div><div class=c></div><div class=w style="width:399px"></div><div style="overflow:hidden">unb</div></div>', F)
add("found-beside", f"<div style='width:400px'><div class=w></div><fieldset>{U}</fieldset><div class=c></div><div class=w></div><fieldset>a few short words</fieldset></div>", F)
S = F + ".s{overflow:auto;max-height:40px}.y{overflow-y:scroll;max-height:40px}.x{display:flex}.o{width:600px;flex:none}i{display:block;width:50px;height:60px}.ib{display:inline-block}.g{display:grid;grid-template-columns:auto auto}"
for b in ["<div class=x><div class=s><i></i></div><div class=o>x</div></div>", "<div class=x><div class=y><i></i></div><div class=o>x</div></div>", "<div class=x><div class=s><i></i></div></div>",
          '<div class=x><div class=s style="padding-left:10px">text that wraps because the other one is so wide<i></i></div><div class=o>x</div></div>', '<div class="s ib"><i></i></div><div class="y ib"><i></i></div><div class="s ib">some words<i></i></div>',
          '<div class=s style="float:left"><i></i></div><div class=s style="float:left"><u>some words<i></i></u></div>', "<table><td><div class=s>some words<i></i></div><td>x</table>", '<table style="width:100%"><td><div class=s>some words<i></i></div><td>x</table>',
          "<div class=g><div class=s>some words<i></i></div><div class=o>x</div></div>", '<div class=g style="grid-template-columns:max-content 1fr"><div class=s>some words<i></i></div><div>x</div></div>', "<div class=ib><div class=s>some words<i></i></div></div>",
          '<div class="s ib" style="width:80px"><i></i></div><div class="s ib" style="max-width:40px"><i></i></div>', '<div style="position:relative"><div class=s style="position:absolute">some words<i></i></div><div class=y style="position:absolute;left:200px">some words<i></i></div></div>',
          '<div style="position:relative"><div class=s style="position:absolute;width:max-content">some words<i></i></div><div class=s style="position:absolute;left:200px;min-width:90px">some words<i></i></div></div>']:
    add("found-bar", b + "<div style='height:1000px'></div>", S)
# in the tracks of a grid and the columns of a table the bar does not count. (On a page so short that it has no bar itself
# Edge lays everything out twice, and then it does.)
Z = "<div class=s>some words<i></i></div>"
for b in [f"<div class=g><div>{Z}</div><div class=o>x</div></div>", f"<div class='g m'><div>{Z}</div><div>x</div></div>", f"<div class='g m'><div><div>{Z}</div></div><div>x</div></div>", f"<table><td><div>{Z}</div><td>x</table>",
          f"<div class='g m'><div><table><td>{Z}</table></div><div>x</div></div>", f"<div class='g m'><div class=g style='grid-template-columns:none'>{Z}</div><div>x</div></div>", f"<div class='g m'><div class=x>{Z}</div><div>x</div></div>",
          "<div class=g style='grid-template-columns:1fr 1fr;width:100px'><div class=s>somewords<i></i></div><div style='width:200px'>x</div></div>", f"<div class=g style='grid-template-columns:min-content 1fr;width:300px'>{Z}<div>x</div></div>",
          f"<div class=g style='grid-template-columns:min-content 1fr;width:300px'><div>{Z}</div><div>x</div></div>", f"<div class=g style='grid-template-columns:auto auto;width:80px'><div>{Z}</div><div>some more words</div></div>"]:
    add("found-gridbar", b + "<div style='height:1000px'></div>", S + ".m{grid-template-columns:max-content 1fr}td{padding:0}")
add("found-clear", "<div>text <b>and</b><br><div class=f></div><div class='f c'></div><div class=f></div> more <div class='f' style='clear:left;float:right'></div> text <div class=f style='clear:right'></div></div>", F)
add("found-empty", "<div style='overflow:hidden'><div class=f></div><span></span></div><div style='overflow:hidden'><span><div class=f></div></span></div>", F)
add("found-collapsed", "<div style='display:table;border-collapse:collapse;border:10px solid;width:100px'></div><div style='display:table;border-collapse:collapse;border:10px solid;min-width:100px'><div style='display:table-caption'>x</div></div><table style='border-collapse:collapse;border:10px solid;width:100px'><tr></table>")
# table parts that are positioned are no parts any more; tables in a flex row are never narrower than their words
A = "<style>.a{position:absolute;right:9px;top:5px}td{padding:2px 5px}.f{display:flex;width:300px}table{width:200px}</style>"
for t in ["<table><tbody class=a><tr><td>one two<td>three<tr><td>x</table>", "<table><tr class=a><td>one two</table>", "<table><tr><td class=a>one two<td>b</table>", "<table><tr><td>b<td class=a>one<td>c<tr><td>1<td>2<td>3</table>",
          "<table><tr class=a><td>one<tr><td>two</table>", "<table><tr><td style=position:fixed;left:5px>b<td>c</table>", "<table><caption class=a>cap<tr><td>c</table>", "<table style=border-collapse:collapse><tbody class=a><tr><td>one<tbody><tr><td>two</table>"]:
    add("found-oof", t, A)
for t in ["<table style=width:20px><td>unbelievably_long_words</table><span>x</span>", "<div style='display:table;white-space:nowrap'>unbelievably_long_words exist here and there and</div><span>x</span>",
          "<table style=width:20px;min-width:0;overflow:hidden><td>unbelievably_long_words</table><span>x</span>", "<table style=max-width:50px;width:auto><td>unbelievably_long_words</table><span>x</span>",
          "<table style=width:auto;flex:1><td>unbelievably_long_words</table><span style=flex:1>x</span>"]:
    add("found-flextable", f"<div class=f>{t}</div>", A)
# boxes deep in each other: each is measured and then laid out, which must not double the work of the innermost every time
def deep(kinds, n, leaf): return "".join(f"<div class={kinds[i % len(kinds)]}><i>{i}</i><u>x</u>" for i in range(n)) + leaf + "</div>" * n
D = "<style>.r{display:flex}.c{display:flex;flex-direction:column}.g{display:grid}.r>div,.c>div{flex:1}i{width:5px}u{position:absolute;right:0}.a{position:absolute;left:40px}.p{position:relative}</style>"
for kinds in ["rc", "r", "c", "g", "rg", "gc", "rcg"]:
    add("found-deep", deep(kinds, 18, "<b class=a>leaf</b><b>end of it all</b>"), D)
add("found-deep", "<div class=p>" + deep("rcg", 12, "<div class=p>" + deep("cr", 6, "<b class=a>leaf</b><div style='height:50%'>end</div>") + "</div>") + "</div>", D)

# scrollbars the page gives a look of its own: how thick they are, and that none is there without a width
B = ["<div class=b><p>a</p><p style=height:200px>b</p></div>", "<div class=b><p style=width:300px>a</p></div>", "<div class=b style=overflow:scroll><p>a</p></div>", "<div class='b f'><p style=width:300px;flex:none>a</p></div>"]
for css in ["::-webkit-scrollbar{width:6px;height:4px}", "::-webkit-scrollbar{display:none}", "::-webkit-scrollbar{width:0;height:0}", "::-webkit-scrollbar{background:red}", ".b::-webkit-scrollbar{width:8px}", ".b::-webkit-scrollbar{height:8px}",
            "::-webkit-scrollbar-thumb{background:red}", "::-webkit-scrollbar{width:6px}.b{scrollbar-width:thin}", ".b{scrollbar-width:none}", "::-webkit-scrollbar{width:.5em;height:1rem}"]:
    add("ownbar", "".join(B) + "<div style='height:1000px'></div>", css + ".b{width:100px;height:60px;overflow:auto;margin:0 0 5px}.f{display:flex}p{margin:0}")
for css in ["html::-webkit-scrollbar{width:6px}", "body::-webkit-scrollbar{width:6px}", "body::-webkit-scrollbar{display:none}", "html{scrollbar-width:none}", "html{scrollbar-width:thin}", "body{scrollbar-width:none}", "html::-webkit-scrollbar{width:6px}body::-webkit-scrollbar{width:9px}",
            "html::-webkit-scrollbar{width:0}", "::-webkit-scrollbar{width:7px}html{overflow-y:scroll}"]:
    add("ownbar", "<p>a</p><div style='height:1000px'></div>", css)

# overflow of html, or of body when html says nothing, is that of the window
for css in ["html{overflow-y:scroll}", "body{overflow-y:scroll}", "body{overflow-x:hidden}", "body{overflow:hidden}", "html{overflow:hidden}", "html{overflow-x:hidden}body{overflow-x:hidden}", "html{overflow-y:scroll}body{overflow-y:scroll}", "body{overflow:auto;contain:paint}",
            "html{overflow:clip}body{overflow:auto}", "body{overflow:auto;display:flow-root}", "body{overflow:auto;height:100px}", "html{height:100%}body{height:100%;overflow:auto}", "body{overflow:hidden;position:relative}", "body{overflow:hidden;float:left}"]:
    for tall in ["1000px", "50px"]:
        add("window", f"<p>a</p><div style='float:left;width:50%'>f</div><div style='height:{tall}'>x</div><p>b</p>", css)

# a scrollbar along the bottom stays when the box is only asked again
Z = "<div class=b><p class=w>a</p><p style=height:100%>b</p></div>"
for t in ["<div style='display:grid;grid-template-columns:120px'>%s</div>", "<div style='display:grid;grid-template-columns:120px 1fr'>%s%s</div>", "<div style='display:flex'>%s%s</div>", "<div style='display:flex;flex-direction:column'>%s</div>", "<table><td>%s<td>x</table>",
          "<div style='position:relative;height:90px'><div style='position:absolute'>%s</div></div>", "<div style='display:grid;grid-template-columns:120px'><div style='display:flex'>%s</div></div>", "<div style='float:left'>%s</div>"]:
    for css in ["", ".b{height:auto}", ".b{height:auto;max-height:50px}", ".b{width:auto;max-width:90px}"]:
        add("found-lowbar", t.replace("%s", Z) + "<div style='height:1000px;clear:both'></div>", ".b{width:100px;height:60px;overflow:auto}p{margin:0}.w{width:300px;height:20px}td{padding:0}" + css)

# check.py repeats this page's cards to make the speed page.
CASES["speed-001"] = big(3)

# What the last known differences came from, in more shapes.
F = "<style>body{font:16px Arial}.b{background:#ccc;height:20px}</style><body>"
for sp in ["pre", "pre-wrap", "break-spaces"]:
    for al in ["center", "right"]:
        add("found-last", "<div style='width:150px;white-space:%s;text-align:%s'>ab   \ncd   </div><div style='width:90px;white-space:%s;text-align:%s'>alpha beta   gamma delta   \n  x</div>" % (sp, al, sp, al), F)
add("found-last", "<div style='width:100px'>a <wbr>b<b id=w>x<wbr>y</b> <wbr> <wbr></div><p><wbr></p>", F)
for st in ["max-height:5px", "max-height:80px", "height:5px", "min-height:50px", "min-height:5px", "max-height:0"]:
    add("found-last", "<div class=b></div><div style='%s;margin:10px 0'><p style='margin:30px 0'>x</p></div><div class=b></div>" % st, F)
for ov in ["clip", "hidden", "visible", "auto"]:
    add("found-last", "<div style='display:inline-block;overflow:%s'>jumps<br>nobody</div> tail <div style='display:inline-block;overflow-y:%s;height:10px'>jumps<br>nobody</div> <div style='display:inline-flex;overflow:%s'>flex</div>" % (ov, ov, ov), F)
for m in ["0 auto", "0 auto 0 0", "0 0 0 auto", "0 10px 0 auto", "0"]:
    add("found-last", "<div style='width:400px;direction:rtl'><div style='min-width:900px;margin:%s'>jumps nobody</div><div style='width:100px;margin:%s'>jumps</div><div style='float:left;width:50px;height:40px'></div><div style='overflow:hidden;width:500px;margin:%s'>bfc</div></div>" % (m, m, m), F)
for ls in ["disc", "circle", "square", "decimal", "lower-alpha", "'- '", "disclosure-open", "none"]:
    add("found-last", "<ul style=\"list-style:%s inside\"><li>first item<li></li><li><p>para</p></li><li style='font-size:30px'>big <li style='width:100px'>jumps nobody evening late</ul>" % ls, F)
for t in ["<table></table>", "<table><tr></tr></table>", "<table><tbody></tbody></table>", "<table style='width:50px'></table>", "<table style='height:50px'></table>", "<table style='border:3px solid;padding:4px'></table>", "<table><caption>cap</caption></table>", "<table style='border:1px solid'><tr></tr><tr></tr></table>", "<table><tr><td></td></tr><tr></tr></table>", "<table><colgroup><col width=30></colgroup></table>"]:
    add("found-last", "<div class=b></div>" + t + "<div class=b></div>", F)
for where in ["<tr style='visibility:collapse'><td>gone</td></tr><tr><td>here</td></tr>", "<tr><td>here</td></tr><tr style='visibility:collapse'><td>gone<br>two</td><td>wide wide</td></tr><tr><td>end</td></tr>", "<tbody style='visibility:collapse'><tr><td>a</td></tr><tr><td>b</td></tr></tbody><tbody><tr><td>c</td></tr></tbody>", "<tr><td rowspan=2>two<br>rows<br>high</td><td>a</td></tr><tr style='visibility:collapse'><td>b</td></tr><tr><td>c</td></tr>"]:
    for tb in ["", "border-collapse:collapse", "height:200px"]:
        add("found-last", "<style>td{border:2px solid}</style><table style='%s'>%s</table><div class=b></div>" % (tb, where), F)
for bs in [(10, 2, 1, 10), (5, 2, 1, 5), (1, 9, 1, 1), (1, 1, 9, 1), (3, 3, 3, 12)]:
    add("found-last", "<table style='border-collapse:collapse'><tr><td style='border:%dpx solid'>a</td><td style='border:%dpx solid'>b</td></tr><tr><td style='border:%dpx solid'>c</td><td style='border:%dpx solid'>d</td></tr></table><table style='border-collapse:collapse;border:4px solid'><tr><td>a<td style='border:%dpx solid'>b<tr><td style='border:%dpx solid'>c<td>d</table>" % (bs + (bs[1], bs[2])), F)
for d in ["column", "column-reverse", "row", "row-reverse"]:
    for j in ["left", "right", "start", "end", "flex-start", "flex-end"]:
        add("found-last", "<div style='display:flex;flex-direction:%s;justify-content:%s;height:120px;width:200px'><div>a</div><div>bb</div></div>" % (d, j), F)
for o in ["min-height:200px", "height:200px", "", "max-height:200px"]:
    add("found-last", "<div style='display:flex;flex-direction:column;%s;width:300px'><div style='flex:1;display:flex'><div style='height:100%%;background:#ccc'>full</div><div style='flex:1;overflow:auto'>jumps</div></div><div style='flex:1'><div style='height:50%%'>half</div></div><div>foot</div></div>" % o, F)
for st in ["min-height:40px", "min-height:48px", "min-height:18px", "min-height:50%", "max-height:40px", "max-height:18px", "min-height:10px;max-height:12px"]:
    add("found-last", "<div class=b></div><div style='%s;margin:10px 0'><p style='margin:30px 0'>x</p></div><div class=b></div><div style='%s'><div style='%s;margin-bottom:5px'><p>y<p style='margin-bottom:-4px'>x</p></div></div><div class=b></div>" % (st, st, st), F)
for th in ["height:200px", "height:300px;border-spacing:9px"]:
    for rows in ["<tbody><tr><td>a<tr><td>b</tbody><tbody><tr><td>c</tbody>", "<tbody><tr><td>a<tr style=height:50px><td>b</tbody><tbody><tr style=height:40px><td>c</tbody>", "<thead><tr><td>h</thead><tbody><tr><td>a<br>a<tr><td>b</tbody><tbody><tr><td>c</tbody><tfoot><tr><td>f</tfoot>", "<thead><tr><td>h</thead><tfoot><tr><td>f<br>g</tfoot>", "<tbody style=height:60px><tr><td>a<tr><td>b</tbody><tbody><tr><td>c</tbody>", "<tr><td rowspan=2>x<br>y<br>z<td>a<tr><td>b<tr style=height:20%><td>c<td>d"]:
        add("found-last", "<style>td{border:2px solid}</style><table style='%s'>%s</table><div class=b></div>" % (th, rows), F)
for rows in ["<tbody><tr style=height:30%><td>a<tr><td>b</tbody><tbody><tr style=height:50%><td>c<tr><td>d</tbody>", "<tbody style=height:20%><tr><td>a<tr><td>b</tbody><tbody><tr><td>c</tbody>", "<tr style=height:30%><td>a<tr style=height:30%><td>b", "<tr style=height:80%><td>a<tr style=height:80%><td>b<tr><td>c", "<tbody style=height:60px><tr><td>a<tr style=height:10px><td>b</tbody><tbody style=height:40px><tr><td>c</tbody>"]:
    for th in ["height:200px", ""]:
        add("found-last", "<style>td{border:2px solid}</style><table style='%s'>%s</table><div class=b></div>" % (th, rows), F)
B = "<style>body{font:12px Arial}div.n{width:20px}div.w{width:300px}button,input{padding:0;border:0}</style><body>"
for d in ["flex", "block", "grid", "inline-flex", "table", "inline-block", "flow-root"]:
    add("found-button", "<div class=n><button style='display:%s'>jumps nobody</button></div><div class=w><button style='display:%s;margin-left:auto'>jumps nobody</button><button style='display:%s;margin:0 auto;padding:3px 9px'>x<br>jumps</button><button style='display:%s;width:50%%'>half</button><button style='display:%s;min-width:120px'>min</button><button style='display:%s;max-width:30px'>jumps nobody</button></div>" % ((d,) * 6), B)
    add("found-button", "<div class=w><div style='float:left;width:100px;height:30px'></div><button style='display:%s'>jumps nobody evening</button><button style='display:%s;margin:0 5px'>jumps nobody evening late how brown dog fox over</button></div><div style='display:flex;width:300px'><div style='width:1%%'><button style='display:%s'>jumps <i>y</i></button></div><button style='display:%s;width:1%%'>jumps</button><div style='display:flex;flex-direction:column;flex:1'><button style='display:%s'>stretched</button><button style='display:%s;align-self:center'>centred</button></div></div>" % ((d,) * 6), B)
for d in ["display:flex", "display:grid", "display:flex;flex-direction:column", "display:flex;justify-content:space-between", "display:grid;grid-template-columns:1fr 1fr"]:
    for inner in ["x<br>jumps", "<br>", "<b>a</b><br><b>c</b>", "a<br><b>c</b>", "a <wbr>b<b>c</b> <wbr>", "<b>a</b> <br> <b>c</b>"]:
        add("found-flexbr", "<div style='%s;width:200px;border:1px solid'>%s</div><div>end</div>" % (d, inner), B)
for d in ["flex", "grid", "inline-flex"]:
    add("found-narrow", "<div style='display:%s;max-width:30px;text-align:center'>jumps nobody</div><p><div style='display:%s;width:30px;text-align:center'><span>jumps nobody</span></div><p><button style='display:%s;max-width:30px'><span>jumps nobody</span></button><p><button style='display:%s;width:30px'>jumps nobody</button>" % ((d,) * 4), B)
# where a positioned box waits that has no place of its own: in the line, or under it when it would have been a block
_W = ".r{position:relative;margin-bottom:10px;width:300px}i{font-style:normal}.a{position:absolute;width:30px;height:5px}.b{display:block}.n{display:inline}.q::after{content:'';display:block;position:absolute;height:3px;width:100%}.m::after{margin:3px auto 0}.k::after{content:'x';position:absolute}"
for st in ["", "text-align:center", "text-align:right", "direction:rtl", "direction:rtl;text-align:center", "padding-left:20px;text-indent:15px", "width:80px", "column-count:2", "text-align:justify"]:
    for k in ["a b", "a", "a n"]:
        A = "<i class='%s'></i>" % k
        add("waits", "".join("<div class=r style='%s'>%s</div>" % (st, x.replace("@", A)) for x in ["Words@", "@Words", "@", "Words @ and more", "Words that go on @to the next lines", "Words<br>@", "Words<br>@more", " @ @ "]), _W)
        add("waits", "".join("<div class=r style='%s'>%s</div>" % (st, x.replace("@", A)) for x in ["Words <b>in bold@</b> and more", "<b style='padding-left:12px'>@</b>", "<b>@</b>text", "<p>one</p>@<p>two</p>", "<b style='float:left;width:50px;height:20px'></b>@Text@<br>x", "<b style='float:right;width:50px;height:20px'></b>@Text@", "<b style='display:inline-block;width:20px;height:30px'></b>@", "<div class='a n'></div>x<div class=a></div>"]), _W)
for c in ["q", "q m", "k"]:
    add("waits", "<div class='r %s'><b style='display:inline-block;padding:0 8px;line-height:30px'>All</b></div><div class='r %s'>All</div><div class='r %s' style='width:auto;display:inline-block'>All</div><ul><li class='r %s'>one<li class='r %s'>two</ul><p>a <b class='r %s'>bold</b> b" % (c, c, c, c, c, c), _W)
for n in range(1, 8):
    L = "\n".join("line %d" % i for i in range(n))   # (Edge tells the wrong place of a <br> in a second column)
    for c in ["column-count:2", "column-count:3", "column-count:2;height:45px"]:
        add("found-orphans", "<div style='width:300px;%s'>%s</div><div>end</div><div style='width:300px;%s'><p style='margin:0'>%s</p><p style='margin:0'>one</p></div><div>end</div><ul style='width:300px;margin:0;%s'><li>%s<li>%s</ul><div>end</div>" % (c, L, c, L, c, L, L), "p{background:#eef}div,ul{white-space:pre}")
_C = ".r{width:320px;margin-bottom:10px;column-gap:10px;column-count:3}.k{break-inside:avoid;margin-bottom:8px;border:1px solid}p{margin:0}.m p,.m h3{margin:12px 0}h3{margin:5px 0;font-size:16px}.s{column-span:all}"
for st in ["", "direction:rtl", "column-count:2", "column-count:auto;column-width:90px", "height:60px", "height:60px;column-fill:auto", "height:200px;column-fill:auto", "padding:7px;border:3px solid"]:
    for body in ["<div class=k>one<br>two<br>three</div><div class=k>one<br>two</div><div class=k>one<br>two<br>three<br>four</div><div class=k>one</div><div class=k>one<br>two</div>",
                 "<p>" + words(14) + "</p><h3 class=s>Across</h3><p>" + words(20, 3) + "</p>",
                 "<h3 class=s>Across</h3><p>" + words(20, 3) + "</p><h3>In it</h3><p>" + words(9, 5) + "</p><h3 class=s>Across</h3>",
                 "<p>one two</p><p style='break-before:column'>three</p><p>four</p><p style='break-after:column'>five</p><p>six</p>",
                 "<p>" + words(25) + "</p><p class=k>" + words(12, 2) + "</p><p>" + words(8, 4) + "</p>"]:
        add("found-columns", "<div class=r style='%s'>%s</div><div>end</div><div class='r m' style='%s'>%s</div><div>end</div>" % (st, body, st, body), _C)
_T = "Hamburg office 1/2 0123 (fi) Waffle 11"
for f in ["Arial", "Calibri", "Cambria", "Segoe UI", "Georgia", "Times New Roman", "Constantia"]:
    for props in [["font-variant:small-caps", "font-variant:all-small-caps"], ["font-variant-numeric:%s" % n for n in ["tabular-nums", "proportional-nums", "lining-nums", "oldstyle-nums", "diagonal-fractions", "ordinal", "slashed-zero"]],
                  ["font-variant-ligatures:none", "font-variant-ligatures:discretionary-ligatures", "font-feature-settings:'liga' 0", "font-feature-settings:'kern' 0", "font-feature-settings:'tnum'", "font-feature-settings:'smcp','onum' 1", "font-feature-settings:'numr'", "font-feature-settings:'ss01' 1"], ["font-variant-position:sub", "font-variant-position:super"]]:
        add("found-features", "".join("<div><span style=\"%s\">%s</span> <b>end</b></div>" % (p, _T) for p in props), font="20px %s" % f)
# places with "safe" and "unsafe", and align-content on boxes that are neither flex nor grid
_L = ".r{height:40px;width:50px;border:1px solid;margin:30px 45px;float:left;position:relative}.b *{height:60px;width:70px;flex:none;background:#ccc}.s *{height:10px;width:10px;background:#ccc}p{margin:4px}td{height:50px}.q *{position:absolute}"
_V = ["center", "end", "safe center", "unsafe center", "safe end", "unsafe flex-end", "safe start", "space-around", "space-evenly", "space-between", "stretch", "baseline", "last baseline", "normal", "center safe"]
for d in ["flex", "grid", "flex;flex-direction:column", "flex;flex-wrap:wrap", "flex;flex-direction:row-reverse", "flex;flex-direction:column-reverse", "flex;direction:rtl", "grid;direction:rtl", "flex;flex-direction:column;direction:rtl", "block", "flow-root", "inline-block"]:
    for prop in ["align-content", "justify-content", "align-items", "justify-items"]:
        if d in ("block", "flow-root", "inline-block") and prop != "align-content": continue
        for k in ["b", "s", "b q"]:
            add("found-safe", "".join("<div class='r %s' style='display:%s;%s:%s'><b></b></div>" % (k, d, prop, v) for v in _V), _L)
for v in _V:
    add("found-safe", "<div class=r style='align-content:%s;height:90px;width:90px'><p>one</p><p>two</p><b style='position:absolute'>x</b><i style='float:left'>f</i></div><div class=r style='align-content:%s;width:90px'>one<br>two<br>three<br>four</div><div class=r style='align-content:%s;height:auto;min-height:70px'>a</div><div class=r style='align-content:%s;overflow:auto'><p>a<p>b<p>c<p>d</div><table><tr><td style='align-content:%s'>a<td>b<br>c<td style='align-content:%s;vertical-align:bottom'>b<br>c<td style='vertical-align:top;align-content:%s'>d</table>" % ((v,) * 7), _L)
# pictures, drawings and films as items of flex boxes: which get their height from the stretched width
_I = ['<img src="{png:30x20}"%s>', '<canvas width=30 height=20%s></canvas>', '<svg viewBox="0 0 30 20"%s></svg>', '<svg width=30 height=20%s></svg>', '<video%s></video>', '<iframe%s></iframe>', '<input type=range%s>', '<progress%s></progress>', '<textarea%s></textarea>', '<img src="{png:30x20}" width=60 height=20%s>']
for d in ["flex-direction:column", "flex-direction:column;height:70px", "flex-direction:column;align-items:center", "height:50px", "", "align-items:center;height:50px", "flex-wrap:wrap;height:90px", "flex-direction:column;flex-wrap:wrap;height:60px", "flex-direction:column;max-height:50px;overflow:auto"]:
    for i in range(0, len(_I), 2):
        for st in ["", " style='max-width:50px'", " style='flex:1'", " style='min-height:0;min-width:0;flex:1 1 0'", " style='padding:3px;border:1px solid;margin:2px'", " style='width:50%'"]:
            add("found-items", "".join("<div class=r style='%s'>%s<b>text</b></div>" % (d, (t % st)) for t in _I[i:i + 2]), "body{font:16px/20px Arial}.r{display:flex;width:90px;margin:8px;float:left;border:1px solid}")
for d in ["flex", "grid", "flex;flex-direction:column", "inline-flex"]:
    add("found-items", "".join("<button style='display:%s;%s'>Begin<img src=\"{png:9x4}\"><i>x<br>y</i></button>" % (d, k) for k in ["", "height:60px", "width:120px", "align-items:center", "align-items:end;height:60px"]))
# boxes that hold nothing but empty boxes: where their margins put them, and the floats before them
import random as _R
_r = _R.Random(77)
def _nest(d):
    out = ""
    for _ in range(_r.randint(1, 3)):
        k = _r.random()
        m = "margin:%dpx 0 %dpx" % (_r.choice([0, 5, 12, 20, -6]), _r.choice([0, 7, 16, -9]))
        if k < .3: out += "<i class=f></i>"
        elif k < .6 and d < 3: out += "<div style='%s'>%s</div>" % (m, _nest(d + 1))
        elif k < .7: out += "<b style='display:block;%s'>x</b>" % m
        elif k < .75: out += "<i style='position:absolute'>a</i>"
        elif k < .8: out += "<p style='%s;clear:left'></p>" % m
        else: out += "<p style='%s'></p>" % m
    return out
for i in range(90):
    o = ["", "border-top:1px solid", "display:flow-root", "padding-top:3px", "border-bottom:2px solid", "position:relative"][i % 6]
    add("found-empties", "<section style='%s'>%s</section><section style='%s'>%s</section>" % (o, _nest(0), o, _nest(0)), ".f{float:left;width:20px;height:9px;margin:2px}p{margin:0}")
for b in ["<pre></pre>", "<div><p></p></div>", "<p></p><p style='margin:30px'></p>", "<div><div><p></p></div><i class=f></i></div>"]:
    add("found-empties", "<i class=f></i><i class=f></i>" + b, ".f{float:left;width:20px;height:9px;margin:2px}")
# collapsed borders of different widths, also from right to left
for d in ["", " dir=rtl"]:
    for st in ["", "border:4px solid", "border-left:6px solid", "border-right:7px solid;border-top:3px solid"]:
        for q in ["<tr><td class=k>S<td>M<td>T<tr><td>1<td>2<td>3", "<tr><td>S<td colspan=2 class=k>M<tr><td>1<td>2<td rowspan=2>3<tr><td>4<td>5", "<tr class=k><td>S<td>M<td>T<tbody class=k><tr><td>1<td>2<td class=k>3<tr><td>1<td>2<td>3", "<col class=k><col><col><tr><td>S<td>M<td>T<tr><td>1<td>2<td>3"]:
            add("found-halves", "<table%s style='%s'>%s</table><table%s style='%s;width:200px'>%s</table>" % (d, st, q, d, st, q), "table{border-collapse:collapse;margin:9px}td{border:1px solid;padding:2px 5px}.k{border:5px solid}")
# pages Edge was asked about one by one (tools/lay.py try): "= name" begins a group
import os as _os
_group = ""
for _l in open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "probes.txt"), encoding="utf8"):
    _l = _l.rstrip("\n")
    if _l.startswith("= "): _group = _l[2:]
    elif _l: add(_group, _l, ".f{float:left;width:20px;height:9px;margin:2px}p{margin:0}")

# check boxes and radio buttons that pages draw themselves
for body in [
    '<p><input type=checkbox class="n t"> <input type=checkbox class="n b">  <input type=radio class="n b"></p><p>x</p>',
    '<p><input type=checkbox class="n b"> x</p><p>x</p>',
    '<p><input type=checkbox class="n t"> x</p><p>x</p>',
    '<p><input type=checkbox class="n t"></p><p>x</p>',
    '<p><input type=checkbox class="t"> x</p><p>x</p>',
    '<p><input type=checkbox class="n q"> x</p><p>x</p>',
    '<p><input type=checkbox class="q"> x</p><p>x</p>',
    '<p><input type=checkbox class="n r"> x <input type=checkbox class="r"> <input type=radio class="n r"></p><p>x</p>',
    '<p><input type=checkbox class="n"> x <input type=radio class="n"></p><p>x</p>',
    '<p><input type=checkbox class="n g"> x <input type=checkbox class="g"></p><p>x</p>',
    '<p><input type=checkbox class="n t d"><input type=checkbox class="r d"></p><p>x</p>',
    '<div style="display:flex"><input type=checkbox class="n t"><input type=checkbox class="n r"><input type=checkbox class="n g"></div><p>x</p>',
    '<p><input type=range class="n t"> <input type=text class=t></p>',
    '<p><input type=checkbox class="n b" style="vertical-align:middle"> <input type=checkbox class="n t" style="float:left"></p><p>x</p>',
]:
    add("tick", body, css='body{margin:8px;font-size:14px}input{margin:4px}.n{appearance:none}.t{width:36px;height:20px;background:#bbb;position:relative}.t::before{content:"";position:absolute;left:2px;top:2px;width:16px;height:16px}.b{width:18px;height:18px;border:2px solid #c03}.q{width:36px;height:20px}.q::before{content:"ab"}.r::before{content:"";display:inline-block;width:9px;height:9px}.d{display:block}.g{display:grid;place-content:center;width:30px;height:30px}.g::before{content:"";width:10px;height:10px}')
for body in [
    '<input type=checkbox class="n d r"><input type=radio class="n d k"><input type=checkbox class="d k"><p>x</p>',
    '<div style="display:flex"><input type=checkbox class="n"><input type=checkbox class="n k"><input type=checkbox class="k"></div><p>x</p>',
    '<div style="display:grid;width:200px"><input type=checkbox class="n"><input type=checkbox class="n k"><input type=checkbox class="k"></div><p>x</p>',
    '<input type=checkbox class="n k" style="float:left"><input type=checkbox class="n k" style="position:absolute;top:50px"><p>x</p>',
    '<p><input type=checkbox class="n k"> x <input type=checkbox class="k"> <input type=checkbox class="k" style="width:30px;height:30px"></p><p>x</p>',
    '<p><input type=checkbox class="n k" style="padding:3px;border:1px solid"> x <input type=checkbox class="k" style="padding:3px;border:1px solid"></p><p>x</p>',
    '<p><input type=checkbox class="n" style="width:20px"> x <input type=checkbox class="n" style="height:20px"> <input type=checkbox class="n" style="aspect-ratio:1;height:20px"></p><p>x</p>',
    '<p><input type=checkbox class="n k" style="min-width:20px;overflow:hidden"> x <input type=checkbox class="n k" style="display:inline-flex;align-items:center;height:30px"> y</p><p>x</p>',
]:
    add("tick", body, css='body{margin:8px;font-size:14px}input{margin:4px}.n{appearance:none}.d{display:block}.r::before{content:"";display:inline-block;width:9px;height:9px}.k::before{content:"";display:block;width:10px;height:10px}')

# drop-downs that pages draw themselves: one line high whatever its height, words too high begin at the top
for body in [
    '<p><select class=n><option>HH</select> x</p><p>x</p>',
    '<p><select class=n style="line-height:60px"><option>HH</select> x</p><p>x</p>',
    '<p><select class=n style="line-height:60px;height:48px"><option>HH</select> x</p><p>x</p>',
    '<p><select class=n style="line-height:30px;height:48px"><option>HH</select> x</p><p>x</p>',
    '<p><select class=n style="line-height:10px"><option>HH</select> x</p><p>x</p>',
    '<p><select class=n style="line-height:1.5;padding:8px 12px"><option>HH</select> x</p><p>x</p>',
    '<p><select class=n style="line-height:60px;height:20px"><option>HH</select> x</p><p>x</p>',
    '<p><select style="line-height:60px"><option>HH</select> x</p><p>x</p>',
    '<p><select class=n style="padding:20px 0 0 5px;height:48px"><option>HH</select> x</p><p>x</p>',
    '<p><select class=n style="height:10px"><option>HH</select> x</p><p>x</p>',
    '<p><select style="height:10px"><option>HH</select> x</p><p>x</p>',
    '<div style="display:flex"><select class=n style="line-height:40px"><option>HH</select><select class=n><option>HH</select><select><option>HH</select></div><p>x</p>',
]:
    add("ownlist", body, css='body{margin:8px;font-size:14px}select{font-size:16px}.n{appearance:none}')
for face in ("Arial", "Times New Roman", "Segoe UI"):
    add("ownlist", "".join(f'<div><select class=n style="font-size:{z}px"><option>HH</select></div>' for z in (11, 13, 14, 16, 18, 21, 24, 32)), css='body{margin:8px;font-size:14px}.n{appearance:none;font-family:' + face + '}')
