# How Kryos Browser looks

The owner, 2027-01-01: "the UI also needs help because it just looks super generic and not custom. Kryos UI in the
application needs to look like multi million dollar custom art spend and be genuinely different and look cool".
Until then the window was Chrome's outline (a grey strip of tabs, a white rounded tab, a pill for the address) and
the start page was Google's (one word over a pill).

## The idea: cold light

Kryos is Greek for icy cold, and it is made in Alaska. So: dense cold colours, corners cut like cleaved ice, and one
living thing, the aurora.

- **Colours** (`res/ui/vars.css`). Dark is polar night: the strip of tabs nearly black with blue in it (`#040e14`),
  the bar night ice (`#10252f`), letters snow (`#e8f3f6`). Light is a glacier by day: milk (`#cfdfe7`), snow
  (`#f3f8fa`), deep water for the letters (`#0c232f`). A private window is the same night in violet. The aurora is
  three colours, `--a1` to `--a3`: green, ice blue, violet (in a private window rose, violet, blue).
- **The cut corner.** Nothing is a pill. The tab in front is a plate with its top right corner cut off and a lit
  top edge; the search field of the start page and the button that does the main thing have their bottom right
  corner cut. Everything else has small plain corners (6 to 10 px).
- **The line between the browser and the page** is the aurora: one pixel of the three colours. It breathes while the
  page in front loads (`#edge.busy`), and a little of its light lies on the bar above it.
- **Icons** are drawn with square ends and sharp joins. The menu is a crystal of six arms, not three dots.
- **The start page** is the sky over the ice: rays of light coming down from the upper right (at night the aurora,
  by day light through ice), a horizon, and on it the name, the search field and the sites visited most, set to the
  left and not in the middle. Headings of the built-in pages are large and light.

Pictures of the real window: `docs/look/start-dark.png`, `start-light.png`, `settings-dark.png`.

## Rules that keep it fast and checkable

- The bar keeps its heights (tabs 40, tools 46, line 1): the cases count pixels from the top of the window.
- The sky is one element with plain layered gradients and one mask. The first version, made of blurred and masked
  layers, took 430 ms to paint a new tab; this one takes 85 to 95 ms at 1000 x 613. Still too long: painting a
  gradient costs about 12 ms a layer for a whole window, which is the painter's to mend (`spec/smooth.md`).
- Everything is in `res/ui` and is built into the program by `python tools/uigen.py` (it writes `src/hres.kry`).
  To try a look without building: a page of `test/browser/pages` with the bar's own elements, painted by the
  browser itself (`~/kryos-tools/work/look/ui/ui.py <page>`); to see the real window: a test list with
  `go kryos:newtab` and `shot`, and a folder whose `settings.txt` says `look<TAB>dark`.

## Not done yet

- The built-in pages (settings, history, bookmarks, downloads) have the colours and corners, not yet a design of
  their own.
- Menus, the find box and the downloads list have the colours and corners only.
- No type of its own: the letters are Windows' Segoe UI Variable.
- The icon of the program (a K in a blue circle) is older than this and does not yet speak the same language.
