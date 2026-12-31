# How the page engine fits together

One locked process per site runs all of this. It can only compute; bytes come in and pixels go out through pipes.

    bytes -> encode.kry -> hread.kry -> nodes in h (dom.kry)      <- scripts (jrun.kry, built-ins)
                                            |
    css text -> cs*.kry ----------------> styles in y (style.kry)
                                            |
    fonts, pictures ---------> la*.kry -> boxes in b -> paint.kry -> pixels

## The big lists
Kryos copies structs that hold lists, so big data lives in plain `[i64]` lists passed as separate parameters:
- `h` the script engine's memory (js.kry): texts, nodes, script objects. Values, not raw numbers; blocks never move.
  A block that nothing in h points to is cleaned away between script steps, never while your code runs.
  Anything outside h (y, b, own lists) that remembers a text must call `js_keep(h, v)` on it. Nodes may be remembered in b
  only: b is made again before use whenever the tree changed.
- `y` styles, rules, calc sums (style.kry describes a finished style).
- `b` boxes and lines, owned by the layout.
Never put one of these lists, or a `Font`, into a struct.

## Texts
A text is a value (`js_from(h, units, a, z)`, `js_text(h, "...")`), UTF-16 letters, 4 per word. `js_flat` + `js_get` read it.
`js_atom` gives THE one copy of a text: names (tags, attributes, classes, ids, properties) are always atoms and compared with `==`.
`h[K_href]` is the atom of "href" (names.py finds every `K_name` in the sources and makes jsk.kry; `_` means `-`).
`TAG_div` is the number `dm_tag(h, h[K_div])` gives, for `match` (as a pattern write the number's name in an `if`, a name in a
pattern binds). `V_inline_block` is a style keyword, `h[V_TEXT + V_inline_block]` its text.

## Setting up memory for a test (the browser does the same)
    let h = j_new_heap(400000000)   // most words it may grow to
    js_words(h)  dm_words(h)  jk_init(h)
Build with `python ~/kryos-browser/tools/names.py <folder>` before `kb.sh`.
Files you need besides your own: js, jsk (made), dom, style, raw (host functions for reading files in tests).

## Names
All functions, constants and structs of all files share one name space. Prefixes: js_ jk_ jl_ jo_ je_ sh_ j_ (js.kry), px_ p_ g_ jr_ (scripts),
dm_ DN_ DB_ DS_ (dom), sp_ SP_ LK_ CO_ V_ (style), hr_ HR_ en_ xr_ (HTML reader), cs_ CS_ (styles), la_ LA_ LB_ (layout), pt_ PT_ (paint),
pa_ PA_ (path.kry). Struct names in use: Reply Ask Net Pipe Box Font Fonts Glyph Face Plan Run Pict Film Canvas.
No `let mut` at module level, no module-level lists.

## Units
Layout counts in whole numbers of 1/64 CSS pixel like Chrome does, so results can be compared with Edge to the fraction.
Rounding must match Chrome where it shows. Screen scale and zoom come in as one factor when painting and when choosing glyph sizes.

## Comparing with Edge
`msedge.exe --headless=new` is on this computer and is the judge. Drive it through its debugging port with your own small Python client
(websocket by hand, standard library only), own `--user-data-dir` in your work folder, always end the process you started, nothing on screen.
Tests in the project keep Edge's answers in a file, so that they run without Edge; a switch (`--fresh`) asks Edge again.
Text widths depend on fonts: use `fonts/text.ttf` through @font-face and Windows fonts by name.

## How things that wait work
- **Slots** (bnode.kry `bs_`): the nodes of a slot are looked up each time (`bs_assigned`), nothing is stored. `bs_moves` runs after a
  part of a shadow tree came in and before one goes, `bs_changed` when a child of a host comes or goes, `bs_renamed` for a new name.
  They only note the slots (`H_SLOTS`); the events go out with the mutation observers (`bo_tell`), and who listens is asked then.
- **What the reader made** (`H_NEWS`, hread.kry `hr_news`): the page looks at new elements after each step of reading (`bp_news`).
  A new kind of element needs a line in `hr_news` and in `bp_wants`/`bp_inserted`. `TRUE` in the list stands before a node that came into a host.
- **loading=lazy** (blater.kry): `lz_waits` keeps a picture or frame back, `lz_look` starts it when it is within 1250 px.
- **SVG animations** (bsmil.kry): the clock of a drawing is stored as time + 1 when it is stopped, so 0 means "runs".
- **Fonts on their way** (pttext.kry `PXCOMING`): letters without a font stay empty while one is loading, instead of showing boxes.

## Drawings in pages
- The outermost `<svg>` is one box (BK_REPLACED); what is in it has no boxes. `sb_place` (bsvg.kry) gives the place of an element inside it.
- `<foreignObject>` (laforeign.kry) is a box below that box, laid out at its own size, with the drawing's matrix as its transform. When only
  the matrix changed, `lf_follow` puts it in place without a new layout.

## From a changed style to the screen

- A box keeps the style it was made with (`BX_STYLE`). `cs_update` and `cs_tick` write pairs (element, how) into the list `w[h[375] >> 3]`: 1 boxes must be made again (the element is marked at once), 2 only painting, 3 painting that also concerns `::before` and the like. `bv_restyled` (bview.kry) works off 2 and 3 before anybody measures or paints: `la_restyled` gives the box the new style where it stands when only the painter reads what changed (`la_boxonly`), else the element is marked like for 1. **A new property the painter reads belongs into `cu_paintonly`, and into `la_boxonly` only if it is not inherited and nothing but the box of the element shows it.**
- While a transform moves, the box only gets the style; how far things can be scrolled is worked out again when it has arrived.
- `cs_moving` counts what wants another picture. What rests at its last picture (`fill: both`) or is paused does not count, else the page would draw for ever.
- Every picture of a moving element makes a new style record. `cu_sweep` frees those nobody has; boxes tell theirs before that (`la_styles` into `CU_BOXES`).
- Case `fade` checks all this with pixels. A computed style that is right proves nothing about what is seen.

## Layers of painting
- `la_stacking`: does a box hold its layers together? `la_layered`: is it painted by the stacking context above? Children of flex and grid
  boxes count with a z-index even when they are not positioned. `PI_CUT` is the old `clip: rect()`, `PI_CLIP` overflow, `PI_GROUP` everything
  that is drawn apart first (opacity, transform, filter, mask).
- `BX_REL` is the box a place is measured from; an inline box has none (0): use `la_around`.
- A bar at the side is decided first and the content laid out again before the one at the bottom is.

## Mistakes the compiler does not tell
- `f(x, g(x))` when g writes to x: f gets a copy from before. Take g's result into a `let` first. `tools/copies.py` lists them; none may be about h, y or b
  of the layout. This holds for `x: [La]` too.
- Style records are shared: equal ones are the same record. Make a changed one with `ci_make`.

All files with one line each: [MODULES.md](MODULES.md).
