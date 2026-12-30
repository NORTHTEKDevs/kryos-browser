# Larger pages with style sheets like real sites use (written for these tests).
from cases import page

BASE = """
*, *::before, *::after { box-sizing: border-box }
:root { --bg: #fff; --fg: #1f2328; --muted: #656d76; --accent: #0969da; --border: #d0d7de; --radius: 6px; --space: 8px; --font: system-ui, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif }
html { -webkit-text-size-adjust: 100%; line-height: 1.15 }
body { margin: 0; font-family: var(--font); font-size: 1rem; line-height: 1.5; color: var(--fg); background-color: var(--bg); -webkit-font-smoothing: antialiased }
h1, h2, h3 { margin-top: 0; margin-bottom: .5rem; font-weight: 600; line-height: 1.25 }
h1 { font-size: 2.25rem } h2 { font-size: 1.5rem; border-bottom: 1px solid var(--border); padding-bottom: .3em } h3 { font-size: 1.25em }
a { color: var(--accent); text-decoration: none } a:hover { text-decoration: underline }
img, svg, video { display: block; max-width: 100% }
button, input, select, textarea { font: inherit; color: inherit }
table { border-collapse: collapse; width: 100% }
code, pre { font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 85% }
pre { padding: 16px; overflow: auto; background: #f6f8fa; border-radius: var(--radius) }
[hidden] { display: none !important }
"""

GRID = "".join(".col-%d { flex: 0 0 auto; width: %.6f%% }\n" % (i, i * 100 / 12) for i in range(1, 13))
GRID += "".join(".m-%d { margin: %.2frem !important } .p-%d { padding: %.2frem } .mt-%d { margin-top: %.2frem } .gap-%d { gap: %dpx }\n" % (i, i * .25, i, i * .25, i, i * .25, i, i * 4) for i in range(9))
GRID += "@media (min-width: 576px) { .container { max-width: 540px } } @media (min-width: 768px) { .container { max-width: 720px } .d-md-none { display: none } } @media (min-width: 1200px) { .container { max-width: 1140px } .col-xl-3 { width: 25% } } @media (max-width: 767.98px) { .d-sm-none { display: none } }\n"
GRID += ".container { width: 100%; padding-right: calc(var(--space) * 1.5); padding-left: calc(var(--space) * 1.5); margin-right: auto; margin-left: auto } .row { display: flex; flex-wrap: wrap; margin: 0 calc(var(--space) * -1.5) } .row > * { flex-shrink: 0; max-width: 100%; padding: 0 12px }\n"

COMPONENTS = """
@layer reset, components, utilities;
@layer components {
  .btn { display: inline-flex; align-items: center; justify-content: center; gap: .5em; padding: 5px 16px; font-size: 14px; font-weight: 500; line-height: 20px; white-space: nowrap; border: 1px solid rgba(31,35,40,.15); border-radius: var(--radius); background-color: #f6f8fa; box-shadow: 0 1px 0 rgba(31,35,40,.04), inset 0 1px 0 rgba(255,255,255,.25); cursor: pointer; user-select: none; transition: background-color .2s cubic-bezier(.3,0,.5,1), border-color 80ms ease }
  .btn-primary { color: #fff; background-color: #1f883d; border-color: rgba(31,35,40,.15) }
  .btn-outline { color: var(--accent); background: transparent; border-color: currentColor }
  .btn:disabled, .btn.disabled { opacity: .65; pointer-events: none }
  .card { position: relative; display: flex; flex-direction: column; min-width: 0; word-wrap: break-word; background: #fff; border: 1px solid var(--border); border-radius: calc(var(--radius) * 2); overflow: hidden }
  .card > .card-header { padding: .75rem 1rem; margin: 0; background-color: rgba(0,0,0,.03); border-bottom: 1px solid var(--border) }
  .card-body { flex: 1 1 auto; padding: 1rem } .card-title { font-size: 1.1rem; margin-bottom: .5rem }
  .badge { display: inline-block; padding: .35em .65em; font-size: .75em; font-weight: 700; line-height: 1; vertical-align: baseline; border-radius: 10rem; background: color-mix(in srgb, var(--accent) 15%, white); color: hsl(212 92% 30%) }
  .nav { display: flex; flex-wrap: wrap; padding-left: 0; margin-bottom: 0; list-style: none; gap: 1rem }
  .nav-link { display: block; padding: .5rem 1rem; color: var(--muted) } .nav-link.active { color: var(--fg); border-bottom: 2px solid #fd8c73; font-weight: 600 }
  .alert { padding: 12px 16px; margin-bottom: 1rem; border: 1px solid transparent; border-radius: var(--radius) } .alert-warning { color: #9a6700; background-color: #fff8c5; border-color: rgb(212 167 44 / 40%) }
  .table th, .table td { padding: .5rem; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top } .table tbody tr:nth-child(odd) td { background: #f6f8fa }
  .form-control { display: block; width: 100%; padding: .375rem .75rem; line-height: 1.5; border: 1px solid #ced4da; border-radius: .375rem; appearance: none; outline: 0 } .form-control:focus { border-color: #86b7fe }
  .breadcrumb { display: flex; list-style: none; padding: 0; font-size: 14px } .breadcrumb li + li::before { content: "/"; padding: 0 .5rem; color: var(--muted) }
  .avatar { width: 2.5rem; aspect-ratio: 1; border-radius: 50%; object-fit: cover; flex: none }
}
@layer utilities { .text-muted { color: var(--muted) } .text-center { text-align: center } .fw-bold { font-weight: 700 } .d-flex { display: flex } .d-grid { display: grid } .w-100 { width: 100% } .sticky { position: sticky; top: 0; z-index: 100 } .truncate { overflow: hidden; text-overflow: ellipsis; white-space: nowrap } .clamp-2 { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden } }
"""


def nav(n):
    return '<header class="sticky"><div class="container d-flex"><ul class="nav">%s</ul><button class="btn btn-primary mt-1">Sign up</button></div></header>' % "".join(
        '<li><a href="#s%d" class="nav-link%s">Item %d</a></li>' % (i, " active" if i == 0 else "", i) for i in range(n))


def cards(n):
    return '<div class="row gap-2">%s</div>' % "".join(
        '<div class="col-4 col-xl-3 mt-2"><article class="card"><h3 class="card-header">Card %d <span class="badge">new</span></h3><div class="card-body"><img class="avatar" src="a.png" alt=""><h4 class="card-title truncate">Title %d</h4><p class="clamp-2 text-muted">Some <em>words</em> and <a href="#">a link</a>.</p><button class="btn%s"%s>Buy</button></div></article></div>'
        % (i, i, " btn-outline" if i % 2 else "", " disabled" if i % 3 == 0 else "") for i in range(n))


def table(n):
    return '<table class="table"><thead><tr><th>Name</th><th>Value</th></tr></thead><tbody>%s</tbody></table>' % "".join(
        "<tr><td><code>row_%d</code></td><td align=right>%d</td></tr>" % (i, i * 7) for i in range(n))


def pages():
    css = BASE + GRID + COMPONENTS
    blog = nav(4) + '<main class="container"><ol class="breadcrumb"><li><a href=/>Home</a></li><li>Blog</li></ol><article><h1>A post</h1><p class="text-muted">by someone</p>' + "".join(
        '<h2 id="s%d">Part %d</h2><p>Lorem <strong>ipsum</strong> dolor <code>sit()</code> amet.</p><ul><li>one</li><li>two<ul><li>three</li></ul></li></ul><blockquote><p>quote</p></blockquote><pre><code>let a = 1</code></pre>' % (i, i) for i in range(4)) + "</article></main>"
    blog_css = css + "article { max-width: 65ch } article p { margin: 0 0 1em } article p:first-of-type::first-line { font-weight: 600 } blockquote { margin: 0 0 1rem; padding: 0 1em; color: var(--muted); border-left: .25em solid var(--border) } article ul { padding-left: 2em } article li + li { margin-top: .25em } h2::before { content: '# '; color: var(--border) }"
    dash = nav(6) + '<div class="layout"><aside><ul>%s</ul></aside><section><div class="alert alert-warning" role=alert>Careful</div>%s%s</section></div>' % ("".join('<li><a href="#">Menu %d</a></li>' % i for i in range(10)), cards(8), table(20))
    dash_css = css + ".layout { display: grid; grid-template-columns: minmax(200px, 18rem) 1fr; grid-template-areas: 'side main'; gap: clamp(8px, 2vw, 32px); min-height: 100vh } aside { grid-area: side; padding: 1rem; border-right: 1px solid var(--border) } section { grid-area: main; min-width: 0 } aside ul { list-style: none; margin: 0; padding: 0 } aside li a { display: block; padding: 6px 8px; border-radius: 6px } aside li:first-child a { background: rgb(208 215 222 / .32) }"
    shop = nav(5) + '<main class="container">' + cards(24) + "</main>"
    form = '<main class="container"><form class="card"><div class="card-body">' + "".join(
        '<div class="mt-3"><label for="f%d">Field %d</label><input id="f%d" class="form-control" type="%s" placeholder="p" %s></div>' % (i, i, i, ["text", "email", "password", "number", "search", "date"][i % 6], "required" if i % 2 else "") for i in range(12)) + \
        '<select class="form-control"><option>a</option></select><textarea class="form-control" rows=3></textarea><input type=checkbox> <input type=radio> <input type=range><button type=submit class="btn btn-primary w-100 mt-3">Send</button></div></form></main>'
    dark = "@media (prefers-color-scheme: light) { :root { --bg: #fdfdfd } } @supports (backdrop-filter: blur(1px)) { header { backdrop-filter: blur(8px); background: rgba(255,255,255,.8) } } header { border-bottom: 1px solid var(--border); box-shadow: 0 1px 3px rgb(0 0 0 / 10%) } .card:has(.disabled) { border-style: dashed } .card:not(:has(img)) { opacity: .5 } input:required { border-left: 3px solid orange } input:placeholder-shown { font-style: italic }"
    landing = nav(3) + '<div class="hero text-center"><h1>Big <span>words</span></h1><p>Sub</p><a class="btn btn-primary" href=#>Go</a></div><div class="features d-grid">%s</div><footer class="text-muted text-center">c</footer>' % "".join('<div class=f><h3>F%d</h3><p>text</p></div>' % i for i in range(9))
    landing_css = css + ".hero { padding: 6rem 1rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white } .hero h1 { font-size: clamp(2rem, 5vw + 1rem, 4rem); letter-spacing: -.02em; text-shadow: 0 2px 4px rgba(0,0,0,.2) } .hero h1 span { background: linear-gradient(90deg, #f7971e, #ffd200); -webkit-background-clip: text; -webkit-text-fill-color: transparent } .features { grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 2em; padding: 3em } .f { transition: transform .3s; border-radius: 1rem; padding: 2em; box-shadow: 0 10px 30px -10px rgb(0 0 0 / .3) } .f:nth-child(3n+1) { transform: translateY(-4px) } footer { padding: 2em; border-top: 1px solid }"
    return [("large-blog", page(blog_css, blog)), ("large-dashboard", page(dash_css, dash)), ("large-shop", page(css + dark, shop)),
            ("large-form", page(css + dark, form)), ("large-landing", page(landing_css, landing))]
