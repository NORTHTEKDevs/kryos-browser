# The pages of shadow.py: (name, html, steps).

P = "color background-color margin-left max-width font-size --v".split()


def host(i, shadow, light="", tag="div", attrs=""):
    return '<%s id="%s" %s><template shadowrootmode="open">%s</template>%s</%s>' % (tag, i, attrs, shadow, light, tag)


def style(css):
    return "<style>%s</style>" % css


def page(css, body):
    return "<!DOCTYPE html><html><head>%s</head><body>%s</body></html>" % (style(css) if css else "", body)


ALL = ["all", P]


def cases():
    out = []

    def add(name, css, body, steps=None):
        out.append((name, page(css, body), steps or [ALL]))

    rgb = lambda n: "rgb(%d, %d, %d)" % (n % 256, (n * 7) % 256, (n * 13) % 256)
    c = lambda n: "color: " + rgb(n)

    # ---- every sheet its own tree
    add("scope-inside", "p { %s } .a { margin-left: 3px }" % c(1),
        '<p class="a">out</p>' + host("h", style(".a { %s } p { max-width: 4px }" % c(2)) + '<p class="a" id="i">in</p><span class="a">s</span>'))
    add("scope-none-inside", "div p { %s } body .a { margin-left: 3px } * { max-width: 40px }" % c(1),
        host("h", '<div><p class="a">in</p></div>'))
    add("scope-ids", "#x { %s }" % c(1), '<i id="x">o</i>' + host("h", style("#x { %s }" % c(2)) + '<i id="x">i</i>') + host("g", '<i id="x">j</i>'))
    add("scope-two-hosts", "", host("h", style("i { %s }" % c(3)) + "<i>a</i>") + host("g", style("i { %s }" % c(4)) + "<i>b</i>") + "<i>c</i>")
    add("scope-descendant-stops", "", host("h", style("#h i, body i { %s } div i { margin-left: 2px }" % c(3)) + "<i>a</i><div><i>b</i></div>"))
    add("scope-universal", "div { %s }" % c(9), host("h", style("* { max-width: 7px }") + "<b>a<i>b</i></b>", "<u>light</u>"))
    add("scope-structural", "", host("h", style("i:first-child { %s } i:last-child { margin-left: 3px } i:nth-of-type(2) { max-width: 5px } :empty { --v: e }" % c(5)) + "<i>a</i><i>b</i><i></i>"))
    add("scope-root", ":root { %s }" % c(11), host("h", style(":root { %s } :scope { margin-left: 3px }" % c(12)) + "<i>a</i>"))
    add("ua-inside", "", host("h", "<h1>t</h1><b>b</b><a href='#'>l</a><ul><li>x<ul><li>y</li></ul></li></ul>"), [["all", "font-size font-weight margin-left padding-left list-style-type color display".split()]])

    # ---- :host
    add("host-basic", "", host("h", style(":host { %s; max-width: 30px }" % c(20)) + "<i>a</i>"))
    add("host-outer-wins", "#h { %s }" % c(21), host("h", style(":host { %s; max-width: 30px }" % c(22)) + "<i>a</i>"))
    add("host-outer-weak-wins", "div { %s }" % c(21), host("h", style(":host { %s }" % c(22)) + "<i>a</i>"))
    add("host-important-inner-wins", "#h { %s !important }" % c(23), host("h", style(":host { %s !important }" % c(24))))
    add("host-important-outer-normal", "#h { %s }" % c(23), host("h", style(":host { %s !important }" % c(24))))
    add("host-important-outer-important", "#h { %s !important }" % c(23), host("h", style(":host { %s }" % c(24))))
    add("host-inline", "", '<div id="h" style="%s"><template shadowrootmode="open">%s</template></div>' % (c(25), style(":host { %s; max-width: 3px }" % c(26))))
    add("host-inline-important", "", '<div id="h" style="%s"><template shadowrootmode="open">%s</template></div>' % (c(25), style(":host { %s !important }" % c(26))))
    add("host-fn", "", host("h", style(":host(.a) { %s } :host(.b) { max-width: 3px } :host(div.a) { margin-left: 2px } :host([id]) { --v: yes }" % c(27)), attrs='class="a"'))
    add("host-specificity", "", host("h", style(":host(.a) { %s } :host { %s; max-width: 5px } :host(#h) { max-width: 6px } :host { max-width: 7px }" % (c(1), c(2))), attrs='class="a"'))
    add("host-featureless", "", host("h", style("div { %s } .a { max-width: 3px } #h { margin-left: 3px } div:host { --v: no } :host.a { --v: no2 } * { background-color: %s }" % (c(1), rgb(2))) + "<i>a</i>", attrs='class="a"'))
    add("host-child", "", host("h", style(":host > i { %s } :host i { margin-left: 4px } :host(.a) > i { max-width: 4px } :host > div > i { --v: deep }" % c(28)) + "<i>a</i><div><i>b</i></div>", attrs='class="a"'))
    add("host-context", "", '<section class="t"><div class="m">' + host("h", style(":host-context(.t) { %s } :host-context(.m) i { margin-left: 3px } :host-context(.no) { --v: n } :host-context(div) { max-width: 9px }" % c(29)) + "<i>a</i>") + "</div></section>")
    add("host-list-is", "", host("h", style(":is(:host, .z) { %s } :where(:host) { max-width: 4px }" % c(30)) + '<i class="z">a</i><i>b</i>'))
    add("host-pseudo-element", "", host("h", style(":host::before { content: 'x'; %s }" % c(31)) + "<i>a</i>"), [["dump", "h::before", ["color", "content"]], ALL])
    add("host-not-outside", ":host { %s } :host(div) { max-width: 3px } ::slotted(i) { margin-left: 2px }" % c(32), host("h", "<slot></slot>", "<i>a</i>"))

    # ---- ::slotted
    add("slotted-basic", "", host("h", style("::slotted(*) { max-width: 11px } ::slotted(i) { %s } ::slotted(.k) { margin-left: 2px }" % c(40)) + "<slot></slot>", "<i class='k'>a</i><b>b<i>deep</i></b>"))
    add("slotted-outer-wins", "i { %s }" % c(41), host("h", style("::slotted(i) { %s; max-width: 3px } ::slotted(#x) { %s }" % (c(42), c(43))) + "<slot></slot>", "<i id='x'>a</i>"))
    add("slotted-important", "#x { %s !important }" % c(41), host("h", style("::slotted(i) { %s !important }" % c(42)) + "<slot></slot>", "<i id='x'>a</i>"))
    add("slotted-named", "", host("h", style("slot[name=a]::slotted(*) { %s } slot:not([name])::slotted(*) { max-width: 3px } .w slot::slotted(b) { margin-left: 5px }" % c(44)) + '<div class="w"><slot name="a"></slot></div><slot></slot>', '<i slot="a">1</i><b slot="a">2</b><u>3</u><s slot="nowhere">4</s>'))
    add("slotted-not-in-slot", "", host("h", style("::slotted(i) { %s }" % c(45)) + "<i>own</i>", "<i>unshown</i>"))
    add("slotted-nested", "", host("o", style("::slotted(i) { %s; max-width: 2px } slot::slotted(b) { margin-left: 2px }" % c(46)) + host("n", style("::slotted(i) { %s; margin-left: 7px } slot { %s }" % (c(47), c(48))) + "<slot></slot>", "<slot></slot>"), "<i>a</i><b>b</b>"))
    add("slotted-nested-important", "", host("o", style("::slotted(i) { %s !important }" % c(46)) + host("n", style("::slotted(i) { %s !important }" % c(47)) + "<slot></slot>", "<slot></slot>"), "<i>a</i>"))
    add("slotted-before", "", host("h", style("::slotted(i)::before { content: 'q'; %s }" % c(49)) + "<slot></slot>", "<i id='x'>a</i>"), [["dump", "x::before", ["color", "content"]], ALL])
    add("slotted-fallback", "", host("h", style("slot { %s } ::slotted(*) { max-width: 3px } slot > i { margin-left: 2px }" % c(50)) + "<slot><i>fallback</i></slot>"))

    # ---- inheritance through slots
    add("inherit-slot", "#h { %s }" % c(60), host("h", style(".w { %s; font-size: 21px; --v: inner }" % c(61)) + '<div class="w"><slot></slot></div>', "<i>a<b>b</b></i>"))
    add("inherit-host", "#h { %s; font-size: 19px; --v: out }" % c(62), host("h", "<div><i>in</i></div>"))
    add("inherit-slot-own", "", host("h", style("slot { font-size: 23px; --v: slot; %s }" % c(63)) + "<slot></slot>", "<i>a</i>"))
    add("inherit-chain", "", host("o", style(".a { --v: outer; font-size: 17px }") + '<div class="a">' + host("n", style(".b { %s; margin-left: 1px }" % c(64)) + '<div class="b"><slot></slot></div>', "<slot></slot>") + "</div>", "<i style='max-width: inherit'>a</i>"))
    add("inherit-unslotted", "#h { %s; --v: host }" % c(65), host("h", "<i>x</i>", "<b>not shown</b>"))
    add("inherit-var", ":root { --v: r; }", host("h", style(":host { --v: h } i { %s }" % "color: var(--c, rgb(1,2,3))") + "<div style='--c: rgb(9,8,7)'><slot></slot></div>", "<i>a</i>") + "<i>o</i>")
    add("inherit-keyword", "i { color: inherit; max-width: inherit }", host("h", style("div { %s; max-width: 33px }" % c(66)) + "<div><slot></slot></div>", "<i>a</i>"))

    # ---- ::part
    add("part-basic", "#h::part(a) { %s } div::part(b) { max-width: 5px } ::part(c) { margin-left: 3px }" % c(70),
        host("h", '<i part="a">a</i><i part="b c">b</i><i class="a">no</i>') + '<i part="a">not in a shadow tree</i>')
    add("part-two-names", "#h::part(a b) { %s }" % c(71), host("h", '<i part="a">a</i><i part="b a">both</i>'))
    add("part-outer-beats-inner", "#h::part(a) { %s }" % c(72), host("h", style("i[part] { %s; max-width: 4px } #p { %s }" % (c(73), c(74))) + '<i id="p" part="a">a</i>'))
    add("part-inline", "#h::part(a) { %s }" % c(72), host("h", '<i part="a" style="%s">a</i>' % c(75)))
    add("part-important", "#h::part(a) { %s !important }" % c(72), host("h", style("i { %s !important }" % c(73)) + '<i part="a">a</i>'))
    add("part-not-selectors", "#h::part(a) b { %s } #h::part(a):first-child { max-width: 3px } #h i { margin-left: 3px }" % c(76), host("h", '<i part="a"><b>b</b></i>'))
    add("part-no-nesting", "#o::part(a) { %s }" % c(77), host("o", host("n", '<i part="a">a</i>')))
    add("part-export", "#o::part(a) { %s } #o::part(z) { max-width: 6px } #o::part(c) { margin-left: 2px }" % c(78),
        host("o", host("n", '<i part="a">a</i><i part="b">b</i><i part="c">c</i>', attrs='exportparts="a, b: z"')))
    add("part-export-deep", "#o::part(y) { %s }" % c(79), host("o", host("m", host("n", '<i part="a">a</i>', attrs='exportparts="a:x"'), attrs='exportparts="x : y"')))
    add("part-from-shadow", "", host("o", style("#n::part(a) { %s }" % c(80)) + host("n", '<i part="a">a</i>')) + '<i part="a">o</i>')
    add("part-host-part", "", host("h", style(":host::part(a) { %s } :host(.no)::part(a) { max-width: 3px }" % c(81)) + '<i part="a">a</i>'))
    add("part-hosts-compound", ".w > div::part(a) { %s } .x::part(a) { max-width: 3px } .w .y::part(a) { margin-left: 3px }" % c(82),
        '<div class="w">' + host("h", '<i part="a">a</i>', attrs='class="y"') + "</div>")
    add("part-pseudo-element", "#h::part(a)::before { content: 'p'; %s }" % c(83), host("h", '<i id="x" part="a">a</i>'), [["dump", "x::before", ["color", "content"]]])

    # ---- layers, names per tree
    add("layers-per-tree", "@layer b, a; @layer a { i { %s } } @layer b { i { max-width: 1px } }" % c(90),
        "<i>o</i>" + host("h", style("@layer a, b; @layer a { i { %s; max-width: 2px } } @layer b { i { %s } }" % (c(91), c(92))) + "<i>i</i>"))
    add("layers-context-first", "@layer low { #h { %s } }" % c(93), host("h", style(":host { %s; max-width: 2px }" % c(94))))
    add("layers-context-important", "@layer low { #h { %s !important } }" % c(93), host("h", style("@layer x { :host { %s !important } }" % c(94))))
    add("keyframes-tree", "@keyframes k { from, to { margin-left: 1px } } #o { animation: k 9s }",
        '<i id="o">o</i>' + host("h", style("@keyframes k { from, to { margin-left: 5px } } i { animation: k 9s }") + "<i>i</i>") + host("g", style("i { animation: k 9s }") + "<i>j</i>"))
    add("property-only-document", "", host("h", style("@property --v { syntax: '<length>'; inherits: false; initial-value: 3px } i { --w: 1 }") + "<i>a</i>"))

    # ---- nested shadow trees
    add("nested-three", "i { %s }" % c(100),
        host("a", style("i { %s } :host { --v: a }" % c(101)) + "<i>1</i>" + host("b", style("i { %s } :host { max-width: 3px }" % c(102)) + "<i>2</i>" + host("c", style("i { margin-left: 3px }") + "<i>3</i>"))))
    add("nested-host-rules", "#a { %s }" % c(103), host("a", style("#b { %s } :host { max-width: 9px }" % c(104)) + host("b", style(":host { %s; max-width: 8px }" % c(105)) + "<i>x</i>")))

    # ---- adopted sheets
    add("adopt-basic", "i { %s }" % c(110), "<i>o</i>" + host("h", "<i>a</i>") + host("g", "<i>b</i>"),
        [["mk", "s", "i { %s } :host { max-width: 12px }" % c(111)], ["adopt", "^h", "s"], ALL, ["adopt", "^g", "s"], ALL, ["adopt", "^h"], ALL])
    add("adopt-order", "", host("h", style("i { %s }" % c(112)) + "<i>a</i>"),
        [["mk", "s", "i { %s }" % c(113)], ["mk", "t", "i { %s }" % c(114)], ["adopt", "^h", "s", "t"], ALL, ["adopt", "^h", "t", "s"], ALL, ["adopt", "^h", "t"], ALL])
    add("adopt-document", "i { %s; max-width: 2px }" % c(115), "<i>o</i>" + host("h", "<i>a</i>"),
        [["mk", "s", "i { %s }" % c(116)], ["adopt", "doc", "s"], ALL, ["adopt", "doc"], ALL])
    add("adopt-both", "", "<i>o</i>" + host("h", "<i>a</i>"),
        [["mk", "s", "i { %s }" % c(117)], ["adopt", "doc", "s"], ["adopt", "^h", "s"], ALL, ["sins", "s", 1, "i { max-width: 14px }"], ALL])
    add("adopt-changes", "", host("h", "<i>a</i><b>b</b>") + host("g", "<i>c</i><b>d</b>"),
        [["mk", "s", "i { %s }" % c(118)], ["adopt", "^h", "s"], ["adopt", "^g", "s"], ALL,
         ["sins", "s", 1, "b { %s }" % c(119)], ALL, ["sins", "s", 0, "i { max-width: 3px }"], ALL, ["sdel", "s", 1], ALL,
         ["srepl", "s", ":host { %s } b { margin-left: 4px }" % c(120)], ALL])
    add("adopt-host-slotted-part", "#h::part(p) { max-width: 2px }", host("h", '<i part="p">a</i><slot></slot>', "<b>l</b>"),
        [["mk", "s", ":host { %s } ::slotted(b) { margin-left: 3px } i { background-color: %s }" % (c(121), rgb(3))], ["adopt", "^h", "s"], ALL])
    add("adopt-keyframes", "", host("h", "<i>a</i>"), [["mk", "s", "@keyframes k { from, to { margin-left: 6px } } i { animation: k 9s }"], ["adopt", "^h", "s"], ALL])
    add("adopt-attach", "", '<div id="h"><i>light</i></div>', [["mk", "s", "i { %s }" % c(122)], ["attach", "h"], ALL, ["adopt", "^h", "s"], ["add", "^h", "n", "i", ""], ALL])

    # ---- what changes
    add("revert-layers", "@layer one { #h { max-width: 6px; margin-left: 3px } } #h { max-width: revert-layer; margin-left: revert }",
        host("h", style("@layer one { i { max-width: 7px; margin-left: 5px } } @layer two { i { max-width: revert-layer } } i { margin-left: revert-layer } b { max-width: 2px } b { max-width: revert }") + "<i>a</i><b>b</b>"))
    add("change-slot-attr", "", host("h", style("slot[name=a]::slotted(*) { max-width: 3px }") + '<div style="%s"><slot name="a"></slot></div><div style="%s"><slot></slot></div>' % (c(130), c(131)), '<i id="x">a<b>b</b></i>'),
        [ALL, ["attr", "x", "slot", "a"], ALL, ["unattr", "x", "slot"], ALL, ["attr", "x", "slot", "nowhere"], ALL])
    add("change-slot-name", "", host("h", style(".one { %s } .two { %s } .two slot::slotted(i) { max-width: 5px }" % (c(132), c(133))) + '<div class="one"><slot id="s1" name="a"></slot></div><div class="two"><slot id="s2" name="b"></slot></div>', '<i slot="a">x</i>'),
        [ALL, ["attr", "s1", "name", "z"], ALL, ["attr", "s2", "name", "a"], ALL])
    add("change-nodes", "", host("h", style("::slotted(i) { %s } i { margin-left: 2px } slot { --v: s }" % c(134)) + "<slot></slot>", "<i id='x'>a</i>"),
        [ALL, ["add", "h", "y", "i", ""], ALL, ["move", "x", "^h"], ALL, ["move", "x", "h"], ALL, ["rm", "y"], ALL, ["add", "^h", "z", "i", ""], ALL])
    add("change-attach", "#h { %s } i { margin-left: 1px }" % c(135), '<div id="h"><i id="x">light</i></div>',
        [ALL, ["attach", "h"], ALL, ["style", "^h", ":host { max-width: 4px } slot { %s } ::slotted(i) { max-width: 6px }" % c(136)], ALL,
         ["add", "^h", "s", "slot", ""], ALL])
    add("change-host-class", "", host("h", style(":host(.on) { %s } :host(.on) i { margin-left: 3px } :host(.on) ::slotted(b) { max-width: 4px }" % c(137)) + "<i>a</i><slot></slot>", "<b>b</b>"),
        [ALL, ["attr", "h", "class", "on"], ALL, ["unattr", "h", "class"], ALL])
    add("change-inside", "", host("h", style(".on { %s } .on i { margin-left: 3px } .on + u { max-width: 4px } .on slot::slotted(b) { max-width: 6px }" % c(138)) + '<div id="d"><i>a</i><slot></slot></div><u>u</u>', "<b>b</b>"),
        [ALL, ["attr", "d", "class", "on"], ALL, ["unattr", "d", "class"], ALL])
    add("change-context", "", '<div id="w">' + host("h", style(":host-context(.dark) { %s } :host-context(.dark) i { margin-left: 3px }" % c(139)) + "<i>a</i>") + "</div>",
        [ALL, ["attr", "w", "class", "dark"], ALL, ["unattr", "w", "class"], ALL])
    add("change-part", ".on::part(a) { %s } .w .h::part(b) { max-width: 4px }" % c(140), '<div id="w">' + host("h", '<i id="x" part="a">a</i><i part="b">b</i>', attrs='class="h"') + "</div>",
        [ALL, ["attr", "h", "class", "h on"], ALL, ["attr", "w", "class", "w"], ALL, ["attr", "x", "part", "b"], ALL])
    add("change-exportparts", "#o::part(z) { %s }" % c(141), host("o", host("n", '<i part="a">a</i>')),
        [ALL, ["attr", "n", "exportparts", "a: z"], ALL, ["unattr", "n", "exportparts"], ALL])
    add("change-structure", "", host("h", style("i:first-child { %s } i:nth-child(2) { max-width: 3px } :host(:empty) { --v: e }" % c(142)) + '<i id="a">a</i><i id="b">b</i>'),
        [ALL, ["rm", "a"], ALL, ["add", "^h", "c", "i", ""], ALL])
    add("change-has", "", host("h", style("div:has(.on) { %s } :host(:has(i)) { max-width: 4px }" % c(143)) + '<div><b id="b">b</b></div>'),
        [ALL, ["attr", "b", "class", "on"], ALL, ["unattr", "b", "class"], ALL])
    add("change-style-element", "i { max-width: 1px }", "<i>o</i>" + host("h", "<i>a</i><u>u</u>"),
        [ALL, ["style", "^h", "i { %s }" % c(144)], ALL, ["ins", 1, 1, "u { %s }" % c(145)], ALL, ["delr", 1, 0], ALL, ["dis", 1, 1], ALL, ["dis", 1, 0], ALL])
    add("change-host-gone", "", '<div id="w">' + host("h", style("i { %s }" % c(146)) + "<i>a</i>") + "</div><section id='q'></section>",
        [ALL, ["move", "h", "q"], ALL])
    add("change-inherited", "", '<div id="w">' + host("h", "<div><slot></slot></div><i>s</i>", "<b>l<u>u</u></b>") + "</div>",
        [ALL, ["attr", "w", "style", "%s; --v: z; font-size: 22px" % c(147)], ALL, ["unattr", "w", "style"], ALL])
    return out
