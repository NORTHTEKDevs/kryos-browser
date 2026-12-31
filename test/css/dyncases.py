# The changing pages: (name, html, steps).
from urllib.parse import quote


def page(css, body, more=""):
    return "<!DOCTYPE html><html><head><style>%s</style>%s</head><body>%s</body></html>" % (css, more, body)


def dump(el, props):
    return ["dump", el, props.split()]


def t(ms):
    return ["time", ms]


def cases():
    out = []
    p = "width opacity color margin-left"
    css = "#a { width: 100px; opacity: 1; color: rgb(0,0,0); transition: width 1s linear, opacity 2s ease, color 1s ease-in .5s } #a.on { width: 300px; opacity: 0; color: rgb(200,100,0); margin-left: 40px }"
    out.append(("transition-run", page(css, '<div id="a">x</div>'), [
        dump("a", p), ["attr", "a", "class", "on"], dump("a", p), ["events"], t(250), dump("a", p), t(750), dump("a", p), t(1200), dump("a", p), ["events"], t(2500), dump("a", p), ["events"]]))
    out.append(("transition-reverse", page(css, '<div id="a">x</div>'), [
        ["attr", "a", "class", "on"], t(400), dump("a", p), ["unattr", "a", "class"], dump("a", p), t(500), dump("a", p), t(700), dump("a", p),
        ["attr", "a", "class", "on"], t(800), dump("a", p), t(5000), dump("a", p), ["events"]]))
    out.append(("transition-cancel", page("#a { width: 10px; transition: width 1s linear } .on { width: 110px !important } .off { display: none }", '<div id="a">x</div>'), [
        ["attr", "a", "class", "on"], t(300), dump("a", "width"), ["attr", "a", "class", "off"], dump("a", "width display"), ["events"],
        ["attr", "a", "class", "on"], dump("a", "width"), t(900), dump("a", "width"), ["events"]]))

    one = quote("#a { color: rgb(1,2,3) } #b { color: rgb(4,5,6) }", safe=" #{}():,;")
    imp = lambda sheet, rest="": '@import url("data:text/css,%s") %s;' % (sheet.replace("#", "%23"), rest)
    body = '<div id="a">a</div><div id="b">b</div>'
    out.append(("import-plain", page(imp("#a{color:rgb(1,2,3)}") + " #b { color: red }", body), [dump("a", "color"), dump("b", "color")]))
    out.append(("import-media", page(imp("#a{color:rgb(1,2,3)}", "screen and (min-width: 100px)") + imp("#b{color:rgb(4,5,6)}", "(min-width: 5000px)") + " div { margin-left: 1px }", body),
        [dump("a", "color"), dump("b", "color")]))
    out.append(("import-layer", page(imp("#a{color:rgb(1,2,3)}", "layer(base)") + imp("div{color:rgb(9,9,9);width:7px}", "layer(top)") + " @layer base { #b { color: rgb(4,5,6); width: 3px } } div { height: 2px }", body),
        [dump("a", "color width height"), dump("b", "color width height")]))

    faces = """@font-face { font-family: "Own Face"; src: url(a.woff2) format("woff2"), local("Arial"); font-weight: 200 700; font-style: italic;
  font-stretch: 75% 125%; unicode-range: U+0000-00FF, U+2013; font-display: swap } @font-face { font-family: Other; src: url("b.ttf") }
  @media (min-width: 100px) { @font-face { font-family: Third; src: url(c.woff) } } @media (max-width: 10px) { @font-face { font-family: Never; src: url(d.woff) } }"""
    out.append(("font-face", page(faces, '<div id="a">a</div>'), [["faces"]]))

    cq = """#box { container-type: inline-size; container-name: card; width: 300px } #tall { container-type: size; width: 200px; height: 100px }
  #a { color: rgb(0,0,0); width: 50cqw } @container (min-width: 250px) { #a { color: rgb(1,0,0) } } @container card (max-width: 150px) { #a { color: rgb(2,0,0) } }
  @container (orientation: landscape) { #b { color: rgb(3,0,0) } } #b { height: 10cqh }"""
    out.append(("container", page(cq, '<div id="box"><div id="a">a</div></div><div id="tall"><div id="b">b</div></div>'), [
        ["cq", "box", 300, 18], ["cq", "tall", 200, 100], dump("a", "color width"), dump("b", "color height"),
        ["attr", "box", "style", "width: 120px"], ["cq", "box", 120, 18], dump("a", "color width"),
        ["attr", "box", "style", "width: 200px"], ["cq", "box", 200, 18], dump("a", "color width")]))

    base = "#a { color: rgb(1,1,1) } .k { max-width: 10px }"
    body = '<div id="a" class="k">a</div><div id="b" class="k">b</div>'
    ab = [dump("a", "color max-width max-height"), dump("b", "color max-width max-height")]
    edit = [*ab, ["ins", 0, 2, "#a { color: rgb(2,2,2); max-height: 5px }"], *ab, ["ins", 0, 0, "#b { color: rgb(3,3,3) }"], *ab, ["delr", 0, 1], *ab,
        ["delr", 0, 0], *ab, ["repl", 0, ".k { max-height: 9px } #b { max-width: 4px }"], *ab, ["dis", 0, 1], *ab, ["dis", 0, 0], *ab,
        ["dis", 1, 1], *ab, ["dis", 1, 0], ["med", 1, "(min-width: 5000px)"], *ab, ["med", 1, "screen"], *ab, ["med", 1, ""], *ab]
    out.append(("cssom", page(base, body, "<style>#b { color: rgb(7,7,7) }</style>"), edit))

    layers = """@layer one, two; @layer two { #a { color: rgb(2,0,0); max-width: 2px !important } } @layer one { #a { color: rgb(1,0,0); max-width: 1px !important; max-height: 1px } }
  @layer two.sub { #a { max-height: 3px; margin-left: 3px } } @layer two { #a { margin-left: 2px } } @layer { #a { margin-top: 5px } } #b { color: rgb(5,0,0) } @layer three { #b { color: rgb(6,0,0) !important } }
  #a { padding-left: revert-layer; margin-right: 4px } @layer one { #a { margin-right: 8px !important; padding-left: 6px } }"""
    ab = [dump("a", "color max-width max-height margin-left margin-top margin-right padding-left"), dump("b", "color")]
    out.append(("layer-order", page(layers, body), [*ab, ["ins", 0, 0, "@layer two, one;"], *ab]))

    scope = """@scope (.card) to (.inner) { img { border-top-style: solid } :scope { color: rgb(1,0,0) } p { max-width: 5px } > b { max-height: 4px } }
  @scope (#other) { p { max-width: 9px } } .card p { margin-left: 1px } @scope (.near) { p { margin-top: 2px } } @scope (.far) { p { margin-top: 7px } }"""
    body = '<div class="card" id="c"><p id="p1">1</p><b id="b1">b</b><div class="inner"><p id="p2">2</p></div></div><div id="other"><p id="p3">3</p></div><div class="far"><div class="near"><p id="p4">4</p></div></div>'
    looks = [dump("c", "color"), dump("p1", "max-width margin-left margin-top"), dump("b1", "max-height"), dump("p2", "max-width margin-left"), dump("p3", "max-width margin-left"), dump("p4", "margin-top")]
    out.append(("scope", page(scope, body), [*looks, ["attr", "c", "class", "x"], *looks, ["attr", "other", "class", "card"], *looks]))

    has = """#w:has(.on) { color: rgb(1,0,0) } .box:has(> p + p) { max-width: 7px } #w:has(~ .flag) { max-height: 3px } .box:has(:empty) { margin-left: 2px }
  .item:has(+ .item.on) { margin-top: 4px } body:has(#w .deep) p { padding-left: 1px }"""
    body = '<div id="w" class="box"><div id="i1" class="item">1</div><div id="i2" class="item">2</div></div><div id="s">s</div><p id="q">q</p>'
    looks = [dump("w", "color max-width max-height margin-left"), dump("i1", "margin-top"), dump("q", "padding-left")]
    out.append(("has-changes", page(has, body), [*looks, ["attr", "i2", "class", "item on"], *looks, ["add", "w", "n1", "p", ""], *looks, ["add", "w", "n2", "p", "deep"], *looks,
        ["attr", "s", "class", "flag"], *looks, ["rm", "n2"], *looks, ["unattr", "i2", "class"], *looks, ["txt", "n1", "t"], *looks]))

    # changes that :has() does not ask about, and those it does
    has = """.b { max-width: 100px } .x { padding-top: 1px } #w:has(.a) { color: rgb(1,0,0) } #w:has(.a + .c) { max-width: 7px } .b:has(:nth-child(2 of .x)) { max-height: 3px } .b:has(i:not(.k)) { margin-left: 2px }
  .b:has(+ .b .c) { margin-top: 4px } body:has(#i3[title]) p { padding-left: 1px } #w:has(> i:last-child) { margin-right: 6px }"""
    body = '<p id="q">q</p><div id="v" class="b"><i id="i0" class="k">0</i></div><div id="w" class="b"><i id="i1" class="k">1</i><i id="i2" class="k">2</i><i id="i3" class="k">3</i></div>'
    looks = [dump("w", "color max-width max-height margin-left margin-right"), dump("v", "margin-top margin-left"), dump("q", "padding-left"), dump("i2", "padding-top")]
    steps = [*looks]
    for st in [["attr", "i1", "lang", "en"], ["attr", "i1", "class", "k a"], ["attr", "i2", "class", "k c"], ["attr", "i2", "class", "k c x"], ["attr", "i3", "class", "k x"], ["attr", "i3", "title", "t"], ["attr", "i3", "title", "u"],
               ["attr", "i3", "class", "x"], ["add", "i2", "n1", "u", "z"], ["add", "w", "n2", "b", ""], ["rm", "n2"], ["rm", "n1"], ["ins", 0, 0, "#w:has(.late) { min-width: 9px }"], ["attr", "i1", "class", "late"], ["unattr", "i1", "class"],
               ["add", "w", "n3", "i", "k c"], ["rm", "i1"], ["unattr", "i3", "title"], ["unattr", "i3", "class"], ["attr", "i0", "class", ""]]:
        steps += [st, *looks, dump("w", "min-width")]
    out.append(("has-narrow", page(has, body), steps))

    empty = "#e:empty { max-width: 5px } #e:empty + p { color: rgb(1,0,0) } #f:empty { max-height: 6px } .x #g:empty { max-width: 8px }"
    body = '<div id="e"></div><p id="q">q</p><div id="f"></div><div class="x"><div id="g"></div></div>'
    looks = [dump("e", "max-width"), dump("q", "color"), dump("f", "max-height"), dump("g", "max-width")]
    out.append(("empty-text", page(empty, body), [*looks, ["txt", "e", "hello"], *looks, ["txt", "f", ""], *looks, ["txt", "g", " "], *looks]))
    return out
