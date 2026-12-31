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
No `let mut` at module level. A module-level `let NAME: [i64] = []` keeps its contents and is right for caches of a whole process.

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

## What is kept between two layouts
- A box is kept when what went into it is the same as last time (`BX_CK*`: mode, width and height it may use, forced sizes) and nothing below it is
  marked. `BF_NOREUSE` stands on boxes that must be laid out again each time (floats that reach in, last baseline, pieces of columns); it spreads to
  all ancestors, so set it only where the place of the box really changes what is inside.
- `BX_MEMO` keeps one measured result (`la_ask`), so a shrink-to-fit parent does not lay out its child twice.
- Mode 0 fills the width, 1 shrinks to fit, 3 is shrink where a forced height is no measure for percentages.
- Positioned boxes wait (`la_wait`) until the box they are measured from is finished. Without `left`/`right` they stand where they would have stood.
- Faces, axis settings and font features found for a style stay between layouts (`facemap`, `varmap`, `featmap`).
- `--log 1000000` compares every layout and picture that kept something with one made from nothing and says what differs. `--log 999` names every box
  that was laid out again and why. Use the first after any change to what is kept, the second when a page is slow.

- **`::first-letter`** (lagen.kry `la_firstletter`): after a block is filled, the first text in it is looked for, through inline elements and the
  first blocks inside, and stops at what has no line of the block (table, flex box, picture, button). `la_cutletter` shortens that text box in
  place and puts a box with the letter (and the punctuation around it, as Edge counts it) before it. A text box that was cut is no longer
  the whole text, so it and every box on the way down carry `BF_LETTER` and are made again in every layout; the letter box carries
  `BF_FIRSTLETTER`, and a block further out that also has a rule finds it and leaves it alone (the innermost rule wins, as in Edge).
  What the rule does not set comes from where the text stands (a link keeps its colour). Known gaps: a size in % or em counts from the
  element the rule names, Edge counts from the box the text stands in; punctuation alone in an inline element before the letter is
  not enlarged.

## Scrollbars of the page
`la_pagebars` decides about both bars together and lays the root out again when one takes room from the other (at most 4 passes).
`LV_LOWBAR` is the height of the bar along the bottom. `la_page` gives the view without the bars; `bv_seen` the same after a flush.
Sticky boxes are measured from inside the scroller's padding, as Edge does.

## Fonts letter by letter
`la_fontof` picks the font for a letter: the named fonts in order (each only for its `unicode-range`), then `la_fallback` by script, then
emoji. Marks stay with the letter before them (`la_clings`). A variable font at one setting is a `Font` with a number `no`; widths that come from
its outlines are kept in the module list `FW` under that number.

## Which elements a changed element touches
- Each element remembers which watched parts of selectors it matches: `ER_SIGA` those that stand above another in a selector, `ER_SIGS` those beside
  another, `ER_SIGH` those inside `:has()`. A change that leaves these the same cannot change anybody else, so only the element itself is done again.
- `cu_hasmarks` does the same upwards for `:has()`: it skips an element whose `ER_SIGH`, children and place among its siblings are unchanged.
- Declaration values are remembered per declaration only when they do not depend on the element or the page (`ce_static`): no `em`, no variables, no
  system colours, because those change with dark mode.
- System colours are stored as light and dark together: value - 1 at or above 2^32, light in the low half, dark above it WITHOUT its alpha. With alpha the
  number would overflow into the negative ones.

## Controls the page draws itself
`appearance: auto` check boxes, radio buttons and sliders do not paint the background or border of the page. With `appearance: none` nothing of ours is
drawn for check boxes and radio buttons, and only the thumb for sliders.

A check box or radio button is a replaced box until something can be in it: with `appearance: none`, or with a `::before` or `::after`, it becomes a box
like any other (`BF_TICK`). One we still draw keeps 13 x 13 whatever it holds (`BX_AUX`, `BX_AUX2`) and stands on the baseline with its border box; one of
the page is as large as its content, 0 x 0 when empty, and stands there with its margin. Most on/off switches on the web are made this way.

Borders and faces of our own controls (`pt_native`) are recognised by the exact colours in `res/ua.css`: change one there and `pt_native` must know it too.

## Colours that follow the text
Slot 0 of a style holds bits for "this colour is the text's": 1 caret, 2 text fill, 4 text stroke, 8 emphasis, 16 << side the border of that side. Comparing
the two colours instead is wrong: a black border on black text may have been given. Only the low four bits are inherited. A 3D border (`inset`, `ridge` ...)
without a colour of its own is shaded from #eee as in Edge, but not in tables.

## Container queries and cqw
The layout tells the styles how large the containers are (`bv_containers`), and only if `R_HASCQ` is set: by a sheet with `@container`, or by the first
style that used `cqw` or the like. Such a style also says that it must not be shared with elements that look alike (`CX_FLAGS` bit 1); `attr()` does so too.

## Declarations as scripts see them
`cs_decl_parse` makes the list of a rule or a style attribute: normal ones first, the important ones after them. The list of a rule is kept in
`bc_keep` until `DL_AGE` changes. **Whatever frees or replaces the declarations of a rule must raise `DL_AGE`**, or scripts read the old ones.

## Tools for layout and paint
- `python -X utf8 tools/lay.py build | fails PREFIX | show NAME | try FILE`: single layout pages without the whole suite. Pages found by hand stand in
  `test/layout/probes.txt`, one per line.
- `tools/stacks.py` samples the running browser and says where the time goes (`-under F`, `-of F`, `-spots F`).
- `tools/trywhere.sh` gives the function names of a stop in a page process, which cannot write a log itself.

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

## Frames without scrollbars
`scrolling=no` (also `off`, `noscroll`) means the page inside never gets bars and nobody but a script moves it, whatever its
`overflow` says. `fa_bare` answers for the running window: in the same process it asks the element each time, a page elsewhere
got it with its name (char 2 before it, `fa_ask` to `pg_part`) and keeps it for as long as it stands. Layout has it as `LV_BARE`.

## Text on a canvas
`gt_layout` (bctext.kry) shapes at 1000 px and scales. Outlines come from `gt_kept`: read from the font once, with the box of
their points, so `measureText` needs no outlines at all.

## What the self-checks say (`--log 1000000`, `sites.py --proof`)
- `proof WRONG`: the picture put together from parts differs from one painted at once.
- `styles WRONG`: something that stays points at a record that is thrown away; somebody forgot to name a kid in `cs_make`.
  Lengths and lists of words are left out, there a number may look like a place.

## Typing and editing against Edge
`tools/acts.py NAME` does the steps of `test/browser/acts/NAME.txt` (click, drag, key, type, run a script) in Edge on
`test/browser/pages/NAME.html`, asks the page's `snap()` after each and writes `test/browser/cases/NAME.txt`. So a new rule is first
asked for, then written. What typing over a selection keeps: the element of the first selected letter (`ed_ahead`, `ed_cutout` with keep),
after Backspace the looks of what went (`ek_looks`). Up in the first line goes to its start and still remembers the place in the line.

## Text that is copied
`bm_picked` in `src/bhtml.kry` walks what is selected with a small state (`st`): lines are owed, not written, and paid by the next letter.
Out of the flow means no line of its own. Closed `<details>` and `user-select: none` are left out.

## Handlers in attributes, templates
`onclick="..."` becomes a function only when it is first needed; the text waits in `h[H_HANDLERS]`. The content of a `<template>` belongs to a
document of its own without a window (`DN_INERT`), so its scripts do not run and its pictures do not load.

## Painting a part of the window
`pg_paint` collects rectangles (`pg_add`: joined only when that costs hardly more). When the page scrolled, the picture is moved and only the
strip that came in, the scrollbar and what stays put are painted. `backdrop-filter` reads the picture around each point, so a rectangle that
touches such a group grows until it holds all of it, and rectangles inside others go (`pg_backs`).

## What holds back the first picture and the reader
- **The first picture** waits (`bs_waits`, bstyle.kry) for the sheets linked in the head, what they import, and for a body: no
  style pass, no animation frame and no painting before that. `PG_HEADS` counts the sheets, `PG_BEGUN` says it is over for good.
  Without this every site flashes bare and starts transitions from the bare look.
- **The reader** stops at a script that must run now and, once there is a body, at a linked sheet (`hr_head` sets `HR_PENDING`,
  `bl_parsed` answers 2 for "wait"). `bl_unheld` goes on when something came. A script waits for the sheets before it.
- **Looking ahead** (bahead.kry): while the reader stands still the rest that is already here is searched for scripts, sheets and
  pictures. They are asked for at once and handed over in `bl_ask` when the reader gets there.
- Watch a page come in with a series of pictures of the window (ours and Edge's) before believing that it loads well: end results
  look right while the way there flashes.

## HTTP/2
`h2.kry` is a machine without a network: bytes in, bytes and events out, so any bytes can be tried on it. `h2_hpack.kry` packs the
header lines. `h2_net.kry` is the network thread that stays with one site; `net.kry` hands it requests like those for HTTP/1.1, and
answers leave the same way. What a page has not used yet is not acknowledged, so a page that stops reading stops the server.

## Smooth scrolling and its events
`scroll` is told with each picture, `scrollend` once the place has settled. An element whose own way still runs is put back into the
list (`bv_scrollevents`), else the end is lost when it falls between two pictures.
