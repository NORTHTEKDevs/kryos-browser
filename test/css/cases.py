# Test pages: many small cases, each one element.

def page(css, body, head="", doctype="<!DOCTYPE html>"):
    return "%s<html><head><meta charset=utf-8><style>%s</style>%s</head><body>%s</body></html>" % (doctype, css, head, body)


def inline(decls, tag="div"):
    return "".join('<%s style="%s">x</%s>' % (tag, d.replace('"', "&quot;"), tag) for d in decls)


ELEMENTS = """a abbr acronym address area article aside audio b base bdi bdo big blink blockquote br button canvas
center cite code data datalist dd del details dfn dialog dir div dl dt em embed fieldset figcaption figure font footer
form h1 h2 h3 h4 h5 h6 header hgroup hr i iframe img input ins kbd label legend li link listing main map mark marquee
menu meter nav nobr noframes noscript object ol optgroup option output p param picture plaintext pre progress q rp rt
ruby s samp script search section select slot small source span strike strong style sub summary sup template textarea
time tt u ul var video wbr xmp unknown-thing""".split()

INPUTS = "text password search email url tel number range color date time datetime-local month week checkbox radio file submit reset button image hidden".split()


def defaults():
    body = []
    for t in ELEMENTS:
        if t in ("plaintext", "noframes", "script", "style", "template", "noscript", "iframe", "textarea", "select", "xmp"):
            continue
        if t in ("area", "base", "br", "embed", "hr", "img", "input", "link", "param", "source", "wbr"):
            body.append("<%s>" % t)
        else:
            body.append("<%s>x</%s>" % (t, t))
    body.append("<iframe></iframe><textarea>x</textarea><select><option>a</option><optgroup label=g><option>b</option></optgroup></select>")
    body.append("<select multiple><option>a</option></select><select size=4><option>a</option></select><xmp>x</xmp>")
    forms = "".join('<input type="%s">' % t for t in INPUTS) + "".join('<input type="%s" disabled>' % t for t in INPUTS)
    forms += "<button>b</button><button disabled>b</button><textarea disabled></textarea><select disabled><option>x</option></select><input placeholder=p><textarea placeholder=p></textarea><input type=file multiple>"
    lists = "<ul><li>a<ul><li>b<ul><li>c</li></ul></li></ul></li></ul><ol><li>a<ol><li>b</li></ol></li></ol><menu><li>m</li></menu><dl><dt>t<dd>d</dl>"
    table = "<table><caption>c</caption><colgroup><col></colgroup><thead><tr><th>h</th></tr></thead><tbody><tr><td>d</td></tr></tbody><tfoot><tr><td>f</td></tr></tfoot></table>"
    more = "<details><summary>s</summary>t</details><details open><summary>s</summary><summary>2</summary></details><dialog open>o</dialog><dialog>c</dialog><fieldset><legend>l</legend></fieldset><a href=x>l</a><ruby>a<rp>(</rp><rt>b</rt></ruby><q>q<q>r</q></q><abbr title=t>a</abbr><div hidden>h</div><div hidden=until-found>u</div><section><h1>s</h1><article><h1>a</h1></article></section><svg width=10 height=10><g><rect width=5 height=5 /></g><svg><circle r=2 /></svg></svg><math><mi>x</mi></math>"
    return [("defaults-elements", page("", "".join(body))), ("defaults-forms", page("", forms)), ("defaults-lists", page("", lists + table)),
            ("defaults-more", page("", more)), ("defaults-quirks", page("", table + "<font size=+1>f</font><p>p</p><form>f</form>" + lists, doctype=""))]


def hints():
    b = ""
    b += '<table width=300 height=40 bgcolor=red border=2 cellpadding=5 cellspacing=3 align=center bordercolor=blue><tr align=right valign=top bgcolor="#0f0"><td width=50% height=20 nowrap>a</td><th align=middle bgcolor=chucknorris>b</th></tr></table>'
    b += '<table border><tr><td>x</td></tr></table><table border=0 align=left><tr><td align=justify>x</td></tr></table>'
    b += '<img src=x width=100 height=50 hspace=4 vspace=5 border=3 align=left><img width=20% align=middle><img align=top><img align=absmiddle><img align=bottom>'
    b += '<font color=ff0000 size=5 face="Courier New, monospace">f</font><font size=-1>a</font><font size=9>b</font><font size=0>c</font><font color="#abc">d</font><font color="rgb(1,2,3)">e</font>'
    b += '<div align=center>c<p>p</p></div><p align=right>r</p><h2 align=center>h</h2><hr width=50% size=5 noshade color=green align=left><hr size=1><hr size=10>'
    b += '<br clear=all><br clear=left><ol type=A start=5><li value=9>x</li><li type=i>y</li></ol><ul type=square><li>z</li></ul>'
    b += '<iframe width=200 height=100 frameborder=0></iframe><video width=64 height=48></video><canvas width=30 height=20></canvas><input type=image width=10 height=12>'
    b += '<div dir=rtl>r<span dir=ltr>l</span></div><div dir=auto>a</div><embed width=5 height=6><object width=7 height=8 border=2></object>'
    b += '<caption align=bottom>x</caption><table><caption align=bottom>c</caption><colgroup width=20><col width=30></colgroup></table>'
    s = '<svg width=100 height=50 fill=red stroke="#00f" stroke-width=2 font-size=20 font-family=serif opacity=0.5><g transform="translate(5, 6) scale(2)" fill-opacity=0.3><rect x=1 y=2 width=3 height=4 rx=1 /><circle cx=5 cy=6 r=7 stroke-dasharray="1 2" /><text text-anchor=middle dominant-baseline=central>t</text><path d="M0 0L1 1" fill=none stroke-linecap=round /></g></svg>'
    return [("hints-html", page("", b)), ("hints-body", "<!DOCTYPE html><body bgcolor=#123456 text=white marginwidth=3 topmargin=4>x"), ("hints-svg", page("", s)),
            ("hints-css-wins", page("td { width: 10px; background: yellow } img { width: 1px }", b))]


def cascade():
    css = """
    div { color: black }
    .a { color: rgb(1,0,0) } div.a { color: rgb(2,0,0) } .a.b { color: rgb(3,0,0) } #i { color: rgb(4,0,0) }
    .later { color: rgb(5,0,0) } .later { color: rgb(6,0,0) }
    .imp { color: rgb(7,0,0) !important } #imp2 { color: rgb(8,0,0) }
    :where(#i2) { margin-left: 1px } .w { margin-left: 2px }
    :is(#none, .x) { margin-left: 3px } .x.y { margin-left: 4px }
    @layer one, two;
    @layer two { .l { color: rgb(0,2,0); padding-left: 2px !important; margin-top: 2px } }
    @layer one { div.l.l { color: rgb(0,1,0); padding-left: 1px !important; padding-top: 1px; margin-top: 1px } }
    .l { margin-top: 9px }
    @layer three { .l3 { width: 3px } @layer in { .l3 { width: 4px; height: 4px } } .l3 { height: 3px } }
    @layer { .anon { width: 1px } } @layer { .anon { width: 2px } }
    .r { display: inline; color: revert } h1.r2 { font-size: revert; margin-top: revert }
    @layer one { .rl { color: rgb(0,9,0); width: 9px } } .rl { color: revert-layer; width: 5px }
    .u { color: unset; margin-top: unset; display: unset } .ini { color: initial; display: initial } .inh { border-top-style: inherit; width: inherit }
    .p { border-top-style: dashed; width: 40px; color: green }
    .all { all: unset } .all2 { all: initial } .all3 { all: revert }
    div > .c { left: 1px } div ~ .c { top: 2px } .c + .c { right: 3px } div .c { bottom: 4px }
    .nest { color: red; & .in { color: blue } & + .sib { color: lime } .deep { color: teal; &.q { color: navy } } width: 7px }
    @media (min-width: 100px) { .m { width: 11px } } @media (max-width: 100px) { .m { height: 11px } }
    @media screen and (400px <= width < 4000px) { .m { min-width: 12px } } @media not print { .m { max-width: 13px } }
    @media (orientation: landscape) and (hover: hover) and (pointer: fine) { .m { margin-left: 14px } }
    @media (prefers-color-scheme: dark) { .m { margin-right: 15px } } @media (prefers-reduced-motion: no-preference) { .m { margin-top: 16px } }
    @media print, (min-resolution: 1dppx) { .m { margin-bottom: 17px } } @media (aspect-ratio: 16/9) { .m { padding-left: 18px } }
    @supports (display: grid) { .s { width: 21px } } @supports not (display: grid) { .s { height: 21px } }
    @supports (nonsense: 1) or (color: red) { .s { min-width: 22px } } @supports selector(a > b) { .s { max-width: 23px } }
    @supports selector(a >> b) { .s { margin-left: 24px } } @supports (width: banana) { .s { margin-right: 25px } }
    """
    b = '<div class=a>1</div><div class="a b">2</div><div class=a id=i>3</div><div class=later>4</div><div class=imp style="color:blue">5</div><div class=imp id=imp2>6</div>'
    b += '<div id=i2 class=w>7</div><div class="x y">8</div><div class=l>9</div><div class=l3>10</div><div class=anon>11</div><div class=r>12</div><h1 class=r2 style="font-size:5px">13</h1><div class=rl>14</div>'
    b += '<div class=p><div class=u>a</div><div class=ini>b</div><div class=inh>c</div><div class=all>d</div><span class=all2>e</span><p class=all3>f</p></div>'
    b += '<div><div class=c>c1</div><div class=c>c2</div></div><div class=c>c3</div>'
    b += '<div class=nest><p class=in>i</p><p class=deep>d</p><p class="deep q">q</p></div><div class=sib>s</div><div class=m>m</div><div class=s>s</div>'
    b += '<div style="color: red !important; color: blue">x</div><div style="color: red; color: blue; width: 1px; width: bad">y</div>'
    return [("cascade", page(css, b))]


def variables():
    css = """
    :root { --a: 10px; --color: rgb(10, 20, 30); --empty:; --calc: calc(var(--a) * 3); --list: 1px 2px 3px 4px }
    @property --len { syntax: "<length>"; inherits: false; initial-value: 7px }
    @property --num { syntax: "<number>"; inherits: true; initial-value: 2 }
    @property --col { syntax: "<color>"; inherits: true; initial-value: red }
    .a { width: var(--a) } .b { width: var(--nope, 20px) } .c { width: var(--nope, var(--a)) } .d { color: var(--color) }
    .e { width: var(--nope) } .f { color: var(--nope) } .g { margin: var(--list) } .h { margin: var(--a) var(--a) }
    .cyc { --x: var(--y); --y: var(--x); width: var(--x, 33px); height: var(--y, 34px) }
    .self { --z: var(--z); width: var(--z, 35px) }
    .i { width: var(--calc) } .j { --a: 50px; width: var(--calc); height: var(--a) }
    .k { width: var(--len) } .l { width: calc(var(--num) * 5px) } .m { color: var(--col) }
    .p { --len: 3em; --num: 4; --col: blue } .q { --len: banana }
    .r { padding: var(--empty) 5px } .s { border: 1px solid var(--color) } .t { font: var(--a) serif }
    .u { --v: 1px !important; width: var(--v) } .u { --v: 2px }
    .v { --w: initial; width: var(--w, 36px) } .w { width: VAR(--a) } .x { --Case: 1px; width: var(--case, 37px) }
    .y { --s: solid; border-top: var(--a) var(--s) red }
    .z { --n: 3; width: calc(var(--n) * 1px + var(--a)) }
    """
    b = "".join('<div class="%s">%s</div>' % (c, c) for c in "a b c d e f g h cyc self i j k l m r s t u v w x y z".split())
    b += '<div class=p><div class=k>k</div><div class=l>l</div><div class=m>m</div></div><div class=q><div class=k>k</div></div>'
    b += '<div style="--q: 5px"><div style="width: var(--q)"><span style="width: var(--q); --q: 6px">s</span></div></div>'
    return [("variables", page(css, b))]


def shorthands():
    d = []
    for s in ["margin", "padding", "inset", "scroll-margin", "scroll-padding"]:
        for v in ["1px", "1px 2px", "1px 2px 3px", "1px 2px 3px 4px", "inherit", "initial"]:
            d.append("%s: %s" % (s, v))
    d += ["margin: auto", "margin: -1px 2%", "border: 1px solid red", "border: solid", "border: red", "border: thick double", "border-top: 2px dotted blue", "border-bottom: none",
          "border-width: thin medium thick", "border-style: solid dashed", "border-color: red green blue", "border-radius: 1px", "border-radius: 1px 2px 3px 4px", "border-radius: 10px / 20px",
          "border-radius: 50%", "outline: 2px solid red", "outline: auto", "background: red", "background: url(a.png) no-repeat", "background: url(a.png) center / cover fixed",
          "background: linear-gradient(red, blue)", "background: #fff url(a.png) repeat-x left top", "background: linear-gradient(to right, red 10%, blue) 5px 6px / 10px 20px no-repeat content-box, green",
          "background: radial-gradient(circle at top, red, blue)", "background: conic-gradient(from 45deg, red, blue)", "background-position: right 10px bottom 5px",
          "font: 12px serif", "font: italic bold 14px/1.5 Arial, sans-serif", "font: small-caps 700 2em 'Times New Roman'", "font: 10pt/12pt monospace", "font: menu",
          "flex: 1", "flex: 2 2", "flex: none", "flex: auto", "flex: 0 0 100px", "flex: 1 1 0%", "flex: initial", "flex-flow: column wrap", "flex-flow: row-reverse",
          "gap: 1px", "gap: 1px 2%", "place-content: center", "place-items: start end", "place-self: center stretch",
          "grid-row: 1 / 3", "grid-column: span 2", "grid-area: 1 / 2 / 3 / 4", "grid-area: main", "grid-template: 10px 1fr / auto 20px", "list-style: none", "list-style: square inside",
          "text-decoration: underline", "text-decoration: line-through wavy red 2px", "columns: 3", "columns: 100px 2", "column-rule: 1px solid red", "overflow: hidden", "overflow: auto scroll",
          "overscroll-behavior: contain", "margin-block: 1px 2px", "margin-inline: 3px", "padding-block: 4px", "inset-inline: 5px 6px", "white-space: pre", "white-space: nowrap",
          "white-space: pre-line", "white-space: break-spaces", "transition: width 1s", "transition: all 0.2s ease-in 0.1s, color 1s linear", "animation: spin 2s infinite linear",
          "animation: a 1s cubic-bezier(.1,.2,.3,.4) 0.5s 3 alternate both paused", "border-image: url(a.png) 30 round", "mask: url(a.png) no-repeat", "text-wrap: balance",
          "border-block: 1px solid red", "border-inline-start: 2px dashed", "container: side / inline-size", "text-emphasis: filled red"]
    logical = []
    for wm in ["", "writing-mode: vertical-rl; ", "writing-mode: vertical-lr; ", "direction: rtl; "]:
        logical.append(wm + "margin-block-start: 1px; margin-inline-start: 2px; margin-block-end: 3px; margin-inline-end: 4px; inline-size: 5px; block-size: 6px; border-start-start-radius: 7px; inset-inline-start: 8px; border-inline-width: 9px; border-inline-style: solid")
    return [("shorthands", page("", inline(d))), ("logical", page("", inline(logical)))]


def units():
    d = []
    for u in "px em rem ex ch lh rlh vw vh vmin vmax svw svh lvw dvh vi vb cm mm in pt pc q cqw cqh cqi".split():
        d.append("width: 2.5%s" % u)
        d.append("font-size: 20px; height: 3%s" % u)
    d += ["font-size: 2em", "font-size: 150%", "font-size: larger", "font-size: smaller", "font-size: xx-small", "font-size: medium", "font-size: x-large", "font-size: xxx-large",
          "font-size: 2rem", "font-family: monospace", "font-family: monospace; font-size: 2em", "line-height: 1.5", "line-height: 150%", "line-height: 2em", "line-height: 30px",
          "letter-spacing: .1em", "word-spacing: 1em", "text-indent: 2em", "border-top: 0.5px solid", "border-top: 1.7px solid", "border-top: 0.2px solid", "outline: 2.5px solid",
          "width: -5px", "width: 0", "width: 5", "margin-left: -5px", "width: 1e2px", "width: +3px", "width: .5px", "z-index: 5", "z-index: -1", "opacity: 2", "opacity: 50%",
          "order: 3", "flex-grow: 2.5", "font-weight: bold", "font-weight: bolder", "font-weight: lighter", "font-weight: 550", "tab-size: 4", "tab-size: 10px"]
    fns = ["calc(10px + 5px)", "calc(100% - 10px)", "calc(2em * 3)", "calc(10px / 4)", "calc((5px + 1px) * (2 + 1))", "min(10px, 20px)", "max(10px, 3em)", "clamp(10px, 5px, 20px)",
           "min(50%, 300px)", "max(10%, 1em)", "clamp(1em, 50%, 40em)", "calc(min(1px, 2px) + max(3px, 4px))", "calc(50% + 25%)", "calc(-1 * 5px)", "calc(5px - 10px)", "round(17px, 5px)",
           "round(up, 11px, 5px)", "mod(17px, 5px)", "rem(-17px, 5px)", "abs(-4px)", "calc(sign(-4px) * 10px + 20px)", "calc(1px * pow(2, 3))", "calc(1px * sqrt(16))", "hypot(3px, 4px)",
           "calc(100px * sin(30deg))", "calc(1px * log(100, 10))", "calc(1px * exp(0))", "calc(pi * 10px)", "calc(10px + )", "calc(10px + 5)", "calc( 1px+2px )", "calc(1px * 2px)"]
    d += ["width: " + f for f in fns] + ["margin-left: " + f for f in fns[:10]] + ["font-size: calc(1em + 1vw)", "font-size: clamp(12px, 2.5vw, 40px)", "line-height: calc(1 + 0.5)"]
    return [("units", page("html { font-size: 18px }", inline(d)))]


def colors():
    vals = """red transparent currentcolor rebeccapurple #f00 #f00a #ff0000 #ff000080 rgb(1,2,3) rgb(10%,20%,30%) rgba(1,2,3,0.5) rgb(1_2_3) rgb(1_2_3_/_25%) rgb(300,-5,3)
    hsl(120,50%,50%) hsl(120deg_50%_50%_/_0.3) hsla(0.5turn,100%,25%,1) hwb(90_10%_20%) hwb(0_60%_60%) lab(50%_40_30) lch(60%_50_120) oklab(0.6_0.1_-0.1) oklch(70%_0.1_200)
    oklch(0.9_0.4_30) color(srgb_1_0.5_0) color(display-p3_1_0_0) color(xyz_0.3_0.4_0.2) color(srgb-linear_0.5_0.5_0.5) color-mix(in_srgb,red,blue) color-mix(in_srgb,red_30%,blue)
    color-mix(in_oklab,white,black) color-mix(in_oklch,red,blue) color-mix(in_hsl_longer_hue,red,lime) color-mix(in_srgb,red_20%,blue_20%) color-mix(in_lab,red,transparent)
    rgb(from_red_r_g_b_/_50%) rgb(from_#123456_b_g_r) hsl(from_red_calc(h_+_120)_s_l) oklch(from_blue_calc(l_*_0.5)_c_h) light-dark(red,blue) rgb(calc(100_+_100),0,0)
    Canvas CanvasText ButtonFace ButtonText Field FieldText LinkText VisitedText ActiveText Highlight HighlightText GrayText Mark MarkText AccentColor AccentColorText ButtonBorder
    ThreeDFace ThreeDShadow InfoBackground Window WindowText Menu -webkit-link -webkit-activelink -webkit-focus-ring-color #ggg rgb(1,2) hsl() notacolor""".split()
    d = ["color: " + v.replace("_", " ") for v in vals]
    d += ["color: red; border: 1px solid", "color: red; background-color: currentcolor", "color: red; outline-color: currentcolor", "color: rgb(1,1,1); text-decoration-color: currentcolor; column-rule-color: green",
          "accent-color: red", "accent-color: auto", "caret-color: blue", "-webkit-text-fill-color: green", "-webkit-text-stroke: 1px red", "color-scheme: dark; color: CanvasText",
          "box-shadow: 1px 2px 3px 4px red", "box-shadow: inset 0 0 5px rgba(0,0,0,.5), 2px 2px green", "text-shadow: 1px 1px red", "text-shadow: 0 0 2px", "fill: url(#a) red", "stroke: currentColor"]
    return [("colors", page("", inline(d)))]


def properties():
    d = []
    kw = {
        "display": "none contents block inline inline-block flex inline-flex grid inline-grid table inline-table table-row table-cell list-item flow-root -webkit-box".split() + ["inline flex", "block flow", "inline list-item"],
        "position": "static relative absolute fixed sticky".split(), "float": "none left right inline-start".split(), "clear": "none both left".split(),
        "box-sizing": "border-box content-box".split(), "visibility": "hidden collapse visible".split(), "cursor": "pointer text wait grab zoom-in".split(),
        "text-align": "left right center justify start end -webkit-center".split(), "text-transform": "uppercase lowercase capitalize none".split(),
        "vertical-align": "baseline middle top sub super text-bottom 5px 20% -2px".split(), "word-break": "break-all keep-all break-word".split(),
        "overflow-wrap": "anywhere break-word".split(), "word-wrap": ["break-word"], "hyphens": "auto none manual".split(), "direction": ["rtl"], "unicode-bidi": "isolate bidi-override plaintext".split(),
        "font-style": ["italic", "oblique", "oblique 20deg"], "font-variant": ["small-caps", "normal"], "font-stretch": "condensed expanded 80%".split(),
        "list-style-type": "disc circle square decimal lower-alpha upper-roman none".split() + ['"- "'], "object-fit": "cover contain scale-down".split(), "object-position": ["left top", "10px 20%", "center"],
        "resize": "both horizontal".split(), "user-select": "none all".split(), "pointer-events": "none auto".split(), "mix-blend-mode": ["multiply"], "isolation": ["isolate"],
        "content-visibility": "hidden auto".split(), "contain": "strict content layout paint size".split() + ["layout paint"], "will-change": "transform opacity".split(),
        "appearance": "none auto".split(), "-webkit-appearance": ["none"], "scroll-behavior": ["smooth"], "scroll-snap-type": ["x mandatory", "both", "y proximity"], "scroll-snap-align": ["center", "start end"],
        "touch-action": "none manipulation pan-y".split(), "table-layout": ["fixed"], "border-collapse": ["collapse"], "border-spacing": ["1px", "1px 2px"], "caption-side": ["bottom"], "empty-cells": ["hide"],
        "align-items": "center flex-start baseline stretch".split() + ["last baseline", "safe center"], "justify-content": "space-between space-evenly flex-end".split(), "align-content": ["space-around"],
        "justify-items": ["center", "legacy"], "align-self": ["auto", "flex-end"], "flex-direction": "column row-reverse".split(), "flex-wrap": ["wrap-reverse"], "flex-basis": ["auto", "content", "10px", "50%"],
        "width": "auto min-content max-content fit-content 50% -webkit-fill-available".split() + ["fit-content(10px)"], "max-width": ["none", "100%"], "min-height": ["auto", "0", "10vh"],
        "aspect-ratio": ["16 / 9", "auto 4/3", "2", "auto"], "column-count": ["3", "auto"], "column-width": ["10em"], "column-span": ["all"], "break-before": ["page"], "break-inside": ["avoid"],
        "text-overflow": ["ellipsis", "clip"], "-webkit-line-clamp": ["3", "none"], "writing-mode": ["vertical-rl"], "image-rendering": ["pixelated"], "text-rendering": ["optimizeLegibility"],
        "line-break": ["strict"], "text-justify": ["none"], "text-underline-offset": ["3px", "auto"], "text-underline-position": ["under"], "text-decoration-skip-ink": ["none"],
        "shape-rendering": ["crispEdges"], "vector-effect": ["non-scaling-stroke"], "paint-order": ["stroke", "markers fill"], "fill-rule": ["evenodd"], "stroke-width": ["3", "2px", "10%"],
        "transform": ["translate(10px, 20px)", "rotate(90deg)", "scale(2, 3)", "skew(10deg, 20deg)", "matrix(1,2,3,4,5,6)", "translate3d(1px,2px,3px)", "rotateY(45deg)", "perspective(100px) translateZ(10px)", "none", "translate(5px) rotate(30deg) scale(.5)"],
        "translate": ["10px", "10px 20%", "1px 2px 3px", "none"], "rotate": ["45deg", "x 10deg", "1 1 1 90deg", "0.25turn"], "scale": ["2", "1 2", "50%", "1 1 2"],
        "transform-origin": ["left top", "10px 20px", "right 5px", "center"], "perspective": ["200px", "none"], "perspective-origin": ["left"], "transform-style": ["preserve-3d"], "backface-visibility": ["hidden"],
        "filter": ["blur(5px)", "brightness(50%) contrast(2)", "drop-shadow(1px 2px 3px red)", "hue-rotate(90deg) invert(1)", "url(#f)", "none"], "backdrop-filter": ["blur(2px) saturate(180%)"],
        "clip-path": ["inset(1px 2px)", "circle(50%)", "circle(10px at 20px 30px)", "ellipse(5px 10px at left)", "polygon(0 0, 100% 0, 50% 100%)", 'path("M0 0 L10 10")', "url(#c)", "inset(5px round 3px)", "border-box", "none"],
        "clip": ["rect(1px, 2px, 3px, 4px)", "auto"], "counter-reset": ["a", "a 5 b", "none"], "counter-increment": ["a 2"], "counter-set": ["a 3"], "quotes": ['"<" ">"', "none", "auto"],
        "grid-template-columns": ["100px 1fr", "repeat(3, 1fr)", "repeat(auto-fill, minmax(100px, 1fr))", "[a] 10px [b c] auto", "minmax(min-content, 2fr) fit-content(50%)", "subgrid", "none"],
        "grid-template-areas": ['"a b" "c d"', '"head head" ". main"'], "grid-auto-flow": ["column", "row dense", "dense"], "grid-auto-rows": ["20px", "1fr auto"], "grid-row-start": ["span 2 foo", "-1", "foo 2", "auto"],
        "shape-outside": ["circle(50%)", "margin-box"], "shape-margin": ["5px"], "scrollbar-width": ["thin", "none"], "scrollbar-gutter": ["stable"], "scrollbar-color": ["red blue"], "overflow-clip-margin": ["5px"],
        "font-kerning": ["none"], "font-variant-numeric": ["tabular-nums slashed-zero"], "font-variant-caps": ["all-small-caps"], "font-variant-ligatures": ["none", "no-common-ligatures"],
        "font-feature-settings": ['"liga" 0, "tnum"'], "font-variation-settings": ['"wght" 450'], "font-size-adjust": ["0.5"], "font-optical-sizing": ["none"],
        "text-emphasis-style": ["filled", "open circle", '"x"'], "orphans": ["3"], "widows": ["4"], "forced-color-adjust": ["none"], "text-anchor": ["end"], "dominant-baseline": ["middle"],
        "field-sizing": ["content"], "box-decoration-break": ["clone"], "-webkit-box-decoration-break": ["clone"], "text-align-last": ["center"], "white-space-collapse": ["preserve"],
        "-webkit-box-orient": ["vertical"], "-webkit-box-flex": ["1"], "-webkit-box-pack": ["center"], "-webkit-box-align": ["center"],
        "content": ['"x"', "none", "normal", "url(a.png)", 'counter(a) " of " counters(b, ".", upper-roman)', "open-quote"],
    }
    for p, vs in kw.items():
        d += ["%s: %s" % (p, v) for v in vs]
    d += ["position: absolute; display: inline", "float: left; display: inline-flex", "position: fixed; float: left", "float: right; display: table-cell", "overflow-x: hidden", "overflow-y: scroll", "overflow-x: clip", "overflow-x: clip; overflow-y: auto"]
    nest = '<div style="display:flex"><span>a</span><div style="display:inline-grid">b<span>c</span></div></div><div style="color:red; font: italic 20px/2 serif; text-align: center; visibility:hidden; cursor:pointer; letter-spacing: 1px; white-space: pre"><span>i<b>b</b></span></div>'
    before = page('.q::before { content: "a" } .q::after { content: attr(data-v) "z"; display: block; color: red; position: absolute } .n::before { color: red } .o::before { content: ""; display: none } :root { --c: "v" } .v::before { content: var(--c) }',
                  '<div class=q data-v="hello">x</div><div class=n>y</div><div class=o>z</div><span class=v>v</span>')
    return [("properties", page("", inline(d) + nest)), ("pseudo", before)]


def selectors():
    css = []
    sels = ["div p", "div > p", "h2 + p", "h2 ~ p", "[data-a]", "[data-a=one]", "[data-a~=two]", "[data-a|=en]", "[data-a^=on]", "[data-a$=ne]", "[data-a*=n]", "[data-a=ONE i]", "[data-a=ONE]",
            "p:first-child", "p:last-child", "p:only-child", "p:first-of-type", "p:last-of-type", "span:only-of-type", "li:nth-child(2n+1)", "li:nth-child(even)", "li:nth-child(3)", "li:nth-child(-n+2)",
            "li:nth-last-child(2)", "p:nth-of-type(2)", "p:nth-last-of-type(1)", "li:nth-child(2 of .k)", "li:nth-last-child(1 of .k)", ":root", "div:empty", "p:not(.k)", "p:not(.k, #first)", "p:is(.k, #first)",
            "p:where(.k)", "div:has(> span)", "div:has(p)", "div:has(+ h2)", "h2:has(~ ul)", "section:has(.k):not(:has(ul))", "a:link", "a:visited", ":any-link", "input:checked", "option:checked",
            "input:disabled", "input:enabled", "input:required", "input:optional", "input:valid", "input:invalid", "input:placeholder-shown", "input:read-only", "p:read-write", ":read-write", "button:default",
            "input:indeterminate", ":lang(fr)", "p:lang(en)", ":dir(rtl)", "details[open]", ":open", ":defined", "#first.k", "DIV.K", "div.k p.k", "*.k > *", "div:hover", ":focus", ":target",
            "p:has(+ p.k)", "li:has(~ li.k)", "div div div", "body > div > p:first-child ~ p", ".x:not(div p)", "span:is(div > span, li > span)", "ns|p", "::selection", "p:unknown-thing", "p >> a"]
    n = 0
    for i, s in enumerate(sels):
        css.append("%s { counter-reset: s%d }" % (s, i))
    b = """<div data-a="one two"><h2>h</h2><p id=first class=k>1</p><p>2</p><p class="k x" data-a=en-GB>3</p><span>s</span></div>
    <div><p>only</p></div><div></div><div> </div><div><!--c--></div><section><p class=k>a</p></section><section><ul><li class=k>1</li><li>2</li><li class=k>3</li><li>4</li><li class=k>5</li><li>6</li></ul></section>
    <div><span>x</span></div><h2>after</h2><ul><li><span>y</span></li></ul>
    <a href=x>l</a><a>n</a><input type=checkbox checked><input type=radio name=r><input disabled><input required><input required value=v><input placeholder=p><input placeholder=p value=v><input readonly>
    <input type=email value="bad"><input type=number value=5 min=10><select><option>a</option><option selected>b</option></select><form><button>one</button><button>two</button></form><fieldset disabled><input></fieldset>
    <p contenteditable>e</p><div lang=fr><p>f</p></div><div dir=rtl><p>r</p></div><details open><summary>s</summary></details><my-el>m</my-el><textarea></textarea><div class=x>z</div>"""
    out = []
    css2 = "".join("%s { --m%d: y }" % (s, i) for i, s in enumerate(sels))
    # each selector sets its own custom property; all are read back through one
    use = ";".join("--r%d: var(--m%d, n)" % (i, i) for i in range(len(sels)))
    zs = []
    for k in range(0, len(sels), 8):
        chunk = list(enumerate(sels))[k:k + 8]
        rules = "".join("%s { counter-reset: s%d }" % (s, i) for i, s in chunk)
        out.append(("selectors%d" % (k // 8), page(rules, b)))
    return out


def damaged_free():
    css = """@charset "utf-8"; <!-- .a { color: red } -->
    .b { color: red; ; width: 1px } } .c { color: blue }
    .d { color: red; width: } .d { height: 2px !important ; margin: 1px !ie }
    .e { color: "bad
    ; width: 3px } .f { width: 4px; color: url(a b); height: 4px }
    @unknown { .g { color: red } } .g { width: 5px }
    @media { .h { width: 6px } } @media screen { .i { width: 7px } .j { width: 8px }
    } .k { width: 9px; .l { color: red } height: 9px }
    .m, , .n { width: 10px } .o { width: 11px } .p { color: rgb(1,2,3 } .q { width: 12px }
    """
    b = "".join("<div class=%s>%s</div>" % (c, c) for c in "a b c d e f g h i j k l m n o p q".split())
    return [("errors", page(css, b)), ("errors-eof", page(".a { width: 1px } .b { width: calc(2px", "<div class=a>a</div><div class=b>b</div>"))]


def pages():
    out = []
    for f in (defaults, hints, cascade, variables, shorthands, units, colors, properties, selectors, damaged_free):
        out += f()
    return out
