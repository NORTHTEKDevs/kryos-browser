# The cases of text.py. textcases.py --make picks them once from real sheets and
# from web-platform-tests and writes data/textcases.json, so that the check does
# not depend on either being there.
import json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
STORE = HERE / "data" / "textcases.json"
WPT = pathlib.Path.home() / "kryos-tools/suites/wpt/css"
FOLDERS = ["cssom", "css-backgrounds/parsing", "css-box/parsing", "css-animations/parsing", "css-transitions/parsing", "css-ui/parsing"]

# written by hand: what was seen wrong on real sites, and the corners of the rules
HAND_DECLS = [
    # a shorthand with var(): whole while its longhands come from it, else ""
    "border: 1px solid var(--c,#c8ccd1); border-bottom: 0", "border: 1px solid var(--c)", "border: var(--b); border-top-color: red", "margin: var(--a); margin-left: 2px", "padding: var(--p); padding-top: var(--q)",
    "background: var(--bg); background-color: red", "border-top: 1px solid var(--c); border-top-width: 3px", "border-width: var(--w); border-left-width: 0", "font: var(--f); line-height: 2", "flex: var(--x); flex-grow: 1", "gap: var(--g); row-gap: 1px",
    "margin: 0", "padding: 0 0", "margin: 0 auto", "margin: 1px 2px 1px 2px", "margin-top: 0; margin-right: 0; margin-bottom: 0; margin-left: 0",
    "margin: 0 !important", "margin: 1px; margin-left: 2px !important", "padding: var(--a)", "padding: var(--a) 2px", "margin-top: var(--x); margin-bottom: 2px",
    "color: rgba(0,0,0,0.6)", "color: #abc", "color: #11223344", "color: hsl(120, 50%, 50%)", "color: RGB(1 2 3 / 50%)", "color: Red", "color: currentColor", "color: transparent",
    "font-family: Roboto,Arial,sans-serif", "font-family: 'Segoe UI', \"Times New Roman\", serif", "font: 14px/20px Roboto, Arial", "font: italic bold 12px/1.5 'A B', serif",
    "backdrop-filter: blur(8px)", "-webkit-backdrop-filter: blur(8px); backdrop-filter: blur(8px)", "width: .5em", "width: +1.50px", "width: 1E3px", "width: calc(100% - 10px)", "width: calc(1px + 2px)",
    "background: none", "background: #fff", "background: url(a.png) no-repeat 0 0 / cover, red", "background-image: url('a b.png')", "background-position: 0 0",
    "border: 0", "border: none", "border: 1px solid", "border: 1px solid rgba(0,0,0,.1)", "border-top: 2px dashed red; border-bottom: 2px dashed red",
    "border-radius: 0", "border-radius: 4px 4px 0 0", "border-radius: 50% / 10px", "border-width: 0 0 1px", "border-color: transparent",
    "border-style: solid; border-width: 1px; border-color: red", "border: 1px solid red; border-left: 0",
    "flex: 1", "flex: 1 1 0", "flex: none", "flex: auto", "flex: 0 0 auto", "flex-flow: column wrap", "gap: 0", "gap: 8px 8px", "overflow: hidden", "overflow-x: hidden; overflow-y: hidden",
    "inset: 0", "top: 0; right: 0; bottom: 0; left: 0", "place-items: center", "align-items: center; justify-items: center", "place-content: center space-between",
    "list-style: none", "outline: 0", "outline: none", "text-decoration: none", "text-decoration: underline", "transition: all .2s ease", "transition: opacity 0.3s cubic-bezier(.4,0,.2,1) 0s, transform 200ms",
    "animation: spin 1s linear infinite", "animation: a .5s ease-in-out .1s 2 alternate both paused", "grid-area: 1 / 2 / 3 / 4", "grid-template-columns: repeat(2, minmax(0,1fr))", "grid-column: 1 / -1", "grid-template: auto / auto",
    "columns: 2", "column-rule: 1px solid red", "text-emphasis: none", "scroll-margin: 0", "mask: none", "offset: none", "white-space: nowrap", "container: a / size",
    "line-height: 0", "line-height: 1.20", "z-index: 0", "opacity: .50", "flex-grow: 0", "order: 0", "tab-size: 0", "font-weight: BOLD", "display: FLEX", "transform: translate(0,0) scale(1)", "transform: translateX(0) rotate(0)",
    "box-shadow: 0 0 0 1px rgba(0,0,0,.1) inset", "box-shadow: 0 1px 2px #000, inset 0 0 4px red", "text-shadow: 1px 1px red", "filter: drop-shadow(0 0 2px red)", "cursor: url(a.cur), pointer",
    "content: 'a\\'b'", "content: \"\\201C\"", "quotes: '«' '»'", "will-change: transform, opacity", "--a: {  1px ,2 }", "--Long-Name:  x  ", "--e:", "width: var( --a , 10px )",
    "all: unset", "margin: inherit", "border: initial", "padding: revert-layer", "width: ENV(safe-area-inset-bottom)",
]
HAND_SHEETS = [
    ".\\:popover-open { margin: 0 }", "#\\31 23 { color: red }", ".a\\/b.c\\.d { color: red }", ".\\@md\\:flex:hover { display: flex }", "[data-x=y] { color: red }", "[data-x='a\"b' i] { color: red }", "A:HOVER > b+c ~ d e { color: red }",
    "*.x, *::before, :before, *|* { color: red }", "li:nth-child( 2n + 1 ) { color: red }", "li:nth-child(odd):nth-last-of-type( -n+3 ) { color: red }", ":not( .a , .b ):is(c,d):where( e ) { color: red }", "a:has(> img):not(:hover) { color: red }",
    "::-webkit-scrollbar, ::selection, :focus-visible::after { color: red }", "html[dir=rtl] .a::-moz-focus-inner { color: red }", ":root{--a:1}", "ytd-app[guide-persistent_] #content.ytd-app { margin: 0 0 0 240px }",
    "@media screen and (max-width:600px),print { a { margin: 0 } }", "@media (min-width: 100px) and (max-width: 200px) { a { color: red } }", "@media ONLY Screen AND (orientation:portrait) { a{color:red} }", "@media not all and (hover) { a{color:red} }", "@media (400px<=width<800px) { a{color:red} }",
    "@supports (display:grid) and (not (color:red)) { a { color: red } }", "@supports selector(a>b) { a { color: red } }", "@font-face{font-family:Roboto;src:url(a.woff2) format('woff2'),url(a.woff) format(\"woff\");font-weight:400;font-stretch:normal;unicode-range:U+0000-00FF,U+0131}",
    "@keyframes spin{from{transform:rotate(0)}50%{opacity:.5}to{transform:rotate(360deg)}}", "@-webkit-keyframes a { 0%,100% { margin: 0 } }", "@layer a, b.c;", "@layer a { p { margin: 0 } }",
    "@import url(a.css) screen;", "@property --p { syntax: '<length>'; inherits: false; initial-value: 0px }", "@container card (min-width:400px){a{color:red}}", "@scope (.a) to (.b) { p { color: red } }", "@page :first { margin: 0 }", "@namespace svg url(http://www.w3.org/2000/svg);",
    ".a { .b { color: red } & + & { margin: 0 } color: blue }", ".a { @media (hover) { color: red } }", "@counter-style x { system: cyclic; symbols: '*'; suffix: ' ' }",
]


def blocks(css):
    """The top-level rules of a sheet."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, depth, start, q, i = [], 0, 0, "", 0
    while i < len(css):
        c = css[i]
        if c == "\\":
            i += 2
            continue
        if q:
            if c == q:
                q = ""
        elif c in "\"'":
            q = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth <= 0:
                out.append(css[start:i + 1].strip())
                start, depth = i + 1, 0
        elif c == ";" and depth == 0:
            out.append(css[start:i + 1].strip())
            start = i + 1
        i += 1
    return out


def from_wpt():
    out = []
    call = re.compile(r"""test_(?:valid_value|invalid_value|computed_value|shorthand_value|valid_forgiving_selector)\(\s*(['"])([-a-zA-Z]+)\1\s*,\s*(['"`])((?:\\.|(?!\3).)*)\3""")
    text = re.compile(r"""(?:cssText\s*=\s*|style=)(['"])((?:\\.|(?!\1).){3,200})\1""")
    for folder in FOLDERS:
        got = []
        for f in sorted((WPT / folder).glob("*.html")):
            t = f.read_text(encoding="utf8", errors="replace")
            mine = []
            for m in call.finditer(t):
                v = m.group(4)
                if "${" in v:
                    continue
                v = v.replace("\\\"", "\"").replace("\\'", "'").replace("\\\\", "\\")
                mine.append("%s: %s" % (m.group(2), v))
            for m in text.finditer(t):
                v = m.group(2)
                if ":" in v and "{" not in v and "<" not in v and "$" not in v and "' +" not in v:
                    mine.append(v.replace("\\\"", "\"").replace("\\'", "'"))
            # a few of every file, spread over it
            if mine:
                step = max(1, len(mine) // 5)
                got += mine[::step][:5]
        cap = 90 if folder == "cssom" else 70
        step = max(1, len(got) // cap)
        out += got[::step][:cap]
    return out


def make():
    sheets = list(HAND_SHEETS)
    wiki = pathlib.Path.home() / "kryos-browser/test/pages/wiki.css"
    rules = [r for r in blocks(wiki.read_text(encoding="utf8", errors="replace")) if 0 < len(r) < 600 and "data:" not in r]
    step = max(1, len(rules) // 260)
    sheets += rules[::step][:260]
    seen, decls = set(), []
    for d in HAND_DECLS + from_wpt():
        if d not in seen and all(32 <= ord(c) < 0xD800 or c in "\t\n" for c in d):
            seen.add(d)
            decls.append(d)
    STORE.write_text(json.dumps({"decls": decls, "sheets": sheets}, indent=0, ensure_ascii=True), encoding="utf8", newline="\n")
    print(len(decls), "declaration blocks,", len(sheets), "rules")


def cases():
    c = json.loads(STORE.read_text(encoding="utf8"))
    return c["decls"], c["sheets"]


if __name__ == "__main__" and "--make" in sys.argv:
    make()
