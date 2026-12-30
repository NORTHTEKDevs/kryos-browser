# How the page side works

The page side turns the script engine into a web page: nodes, events, loading, styles as
objects, the window. It is the files `src/b*.kry` (without `brot`). Facts about the engine
itself are in `docs/NATIVES.md`, the big picture is in `docs/ENGINE.md`.

## Files

| file | what |
|---|---|
| `bweb` | makes interfaces from the table `btab`; checks `this`, counts and turns arguments; mirrored attributes |
| `btab` | made by `tools/webgen.py` from `res/webidl.json` and the `//web` lines. Never edit |
| `bnode` | nodes, elements, attributes, documents, live lists |
| `bevent` | events, listeners, abort signals, errors nobody caught, DOMException |
| `bwatch` | mutation observers, ranges, selection, node iterators |
| `bcustom` | custom elements, shadow roots helpers |
| `bload` | the life of a page: reader, scripts, tasks, timers, loads |
| `bpage` | hooks: what happens when an element comes, goes, changes or is clicked |
| `bwin` | window, location, history, navigator, storage, performance |
| `bclone` | structuredClone, postMessage, message ports, console |
| `bstyle`, `bcssom` | style sheets, element.style, getComputedStyle, matchMedia; rules as objects |
| `bhtml` | links, pictures, frames, dialogs, focus, tables, document details |
| `bform` | form fields |
| `bmod` | module scripts, import maps, import() |
| `bframe`, `bfar` | frames of this site (same process); frames of other sites (the hole they leave, messages about them) |
| `bcsp` | what the site's own policy (Content-Security-Policy, integrity, sandbox) allows; rules are read by `csp` |
| `bwork` | workers, and message ports whose other end is in another process |
| `bwait`, `pgproc` | the page process: its messages, its loop, painting, waiting for an answer |
| `jhost` | what the engine calls: objects with their own ideas of properties |

## Writing a function

    //web Node.contains
    fn b_contains(h: [i64], w: World, at: i64, n: i64) -> i64 { ... }

The line above says which member this is. Arguments are already checked and turned into what
the interface description says, they are `h[at]`, `h[at + 1]` ...; `h[at - 5]` is `this`,
already known to be of the right interface (`h[at - 5] >> 3` is its place). `n` is how many
the script gave. Left out ones have their default, or `UNDEF`. The result is a script value.

    //web Node.contains            a method
    //web get Node.firstChild      reading an attribute
    //web set Node.nodeValue       writing it, the value is h[at]
    //web static URL.parse         on the constructor
    //web new Event                the constructor; use bx_new for the object, then bn_newproto(h, w, at, o)
    //web factory Image            new Image()
    //web pairs URLSearchParams    gives a list block name, value, name, value ... (entries, keys, values, forEach come from it)
    //web show Text CDATASection   the interface exists although nothing of it is written here
    //web field Range startOffset=20     this attribute is that word of the object, no function needed
    //web enum HTMLButtonElement.type submit submit : submit reset button     missing value, invalid value : known ones
    //web leave HTMLElement.nonce  do not make it although it could be made

Several lines above one function with ` #k` at the end give it a number: `bx_k(h, at)`.
Attributes that only mirror a content attribute need nothing: the table does them.
`python -X utf8 tools/webgen.py --missing [Name]` prints what has no function yet. A member
without a function does not exist for scripts, so pages that ask "is it there?" get the truth.

A new file: put `//web` lines in `src/b<name>.kry` and it is found. `python tools/uses.py
src/b<name>.kry` adds missing `use` lines. All functions and constants of all files share one
name space, so give yours a prefix nobody has.

## Objects

`bx_new(h, IF_Name, words)` makes an object with `words` words in all; the first six belong to
the engine, yours start at 6. An EventTarget needs at least `ET_WORDS` (14), its listeners
are in word 13, so use 6 to 12 and 14 up. Every word must hold a script value or a number
times 8, for the garbage collector looks at all of them. Text and numbers of any size:
`js_text(h, "...")`, `js_str(h, v)`, `j_num(f64)`, `j_f64(v)`, `j_int(i)`, `j_toint(v)`.
Bytes: an ArrayBuffer or typed array (see `jtyped`, `jtbuffer`).

- `bx_is(h, v, IF_Node, IT_Node)`: is v a Node or something below it?
- `bx_error(h, at, "SyntaxError", "...")` throws a DOMException, `bx_type(h, at, "...")` a TypeError, both
  with "Failed to execute 'x' on 'Y': " in front.
- `bd_get(h, w, obj, key)`, `bd_bool`, `bd_str`, `bd_num`: members of an options object that the table left as an object.
- Promises: `jq_new(h)`, `jq_fulfill(h, p, v)`, `jq_reject(h, w, p, v)`. If the description says a
  function gives a promise, whatever it throws becomes a rejection by itself.

## Memory

Cleaning up runs only in the interpreter and in `jr_clean`, so a function that never runs
scripts can keep places in variables. Across anything that may run a script (calling a
function, `jr_str` of an object, sending an event) hold what you made: `j_hold(h, v)`, and
put `h[H_SP]` back at the end. Lists inside the heap ("list blocks"): `jl_new`, `jl_push`
(gives the new place!), `jl_len`, items at `h[l + 2 + i]`, a reference to one is `j_ref(l)`.

## Things of the page

One block at `h[H_PAGE]` with `bl_pg(h, PG_...)` and `bl_put`. Free numbers: see the last
`PG_` constant in use (`grep -h "^let PG_" src/b*.kry`), take the next one, `PG_WORDS` is the
size. Rare things of a node: `bn_extra(h, node, EX_...)` and `bn_setextra`. Fixed places in
`h` for the page are 330 to 399.

- Later, as a task: `bl_task(h, TK_INTERNAL, BT_X * 8, a, b)`, comes back in `bm_task`. An event as a task: `bl_fire(h, object, h[K_load])`.
- Now: `be_fire(h, w, object, type, bubbles, cancelable)`, or `be_new` + fields + `be_send`.
- After a time: `bp_timer(h, w, what, whom, ms, args)`.
- From the network: `bl_ask(h, w, LD_X, address, whom, a, b, bits)`, the answer comes to `bm_answer`.
- To the host: `bq_say(h, w, QM_X, [numbers], text)`; the numbers are listed in `bload`.
- The tree is changed only with `bn_put`, `bn_out`, `bn_replaceall`, attributes with `bh_setattr`,
  `bh_delattr`: they do observers, custom elements, ranges and styles. `dom.kry` alone does none of that.

## Tests

`sh test/page/build.sh` builds `out/page/page.exe`, which runs a page without a window.
`python test/page/check.py dom/nodes` runs pages of web-platform-tests (`SHOW=1`: every
failure with its reason). `test/page/known.txt` has what is known to fail.

## Processes and messages

The browser process (`host`, `hnet`, `hframe`, `hui`, ...) owns the window, the network, the disk.
A page, a frame of another site, a worker and the browser's own bar are each a locked process that
runs `pg_main`. They talk through two rings of shared memory (`prc`): numbers and texts in a
row, with a kind in front.

- `PM_` kinds go to the page (list in `pgproc`), `HM_` kinds come from it. Most of what the page
  code says is a `QM_` message: `bq_say(h, w, QM_X, [numbers], text)`; all of one turn go out as one `HM_QUEUE`
  and are taken apart in `ho_wish`. What a frame or a worker may say is listed in `hf_wish` and `hf_workwish`:
  **a new QM_ kind does nothing for them until it is written there.**
- A page asks for a file with `bl_ask(h, w, LD_X, url, whom, a, b, bits)`; the answer comes to `bl_answer`, and from
  there to `bm_answer` with the same `whom, a, b`.
- `PG_` places hold what belongs to a window (0-79, 100-143) or to all windows of the process (80-99). `tools/slots.py` tells when a place
  or a message number is used twice.
- Values cross processes as words: `bk_away` (with buffers and ports that are handed over in front) and `bk_come`.
  A port whose other end is elsewhere has a number for its wire, 56 random bits; the browser process only knows which
  page has which end (`HWIRES`).
- A worker is `kind` 3 in `HP`, a frame elsewhere kind 2, the bar 1, a page 0.

## Things that take part in several files

- **Windows opened by scripts** (`bw_open`, `bw_popup` in `bwin`; `hf_popup`, `hf_window`, `hf_coop` in `hframe`): the new tab is a process of its own.
  The opener holds a remote window object with a number, the new page knows its opener as -3. Only `postMessage`, `closed`, `close`, `focus` and, on the
  same site, the address are there; no access to the other document. `Cross-Origin-Opener-Policy` cuts the tie.
- **window.name** is told to the browser (`QM_NAME`) and given to the next page of the same site in that tab.
- **Fullscreen**: `QM_FULLSCREEN` asks, `ho_unfull` ends it, Escape is taken by the browser before the page sees it.
- **Moving pictures** (`ptfilm`): the painter keeps a film for each picture with several frames, `fq_due` says when the next one is due and only places
  that show it are painted again.
- **Drag and drop** (`bdnd`): inside a page everything stays in the page process. Files from outside: `PM_DROP` tells names and types only; when the page
  takes them (`QM_DROPPED` 1) it gets the files, otherwise the browser opens them.
- **Modules** (`bmod`): `jm_want` asks for what is missing, the task `BT_MODULES` goes on when all of it is there.
- A second window in the same process gets its own copy of all built-in objects; `PROTOS` (written by `tools/names.py`) is how many there are.

## Finding faults

- `sh tools/try.sh NAME`: runs the steps in `test/browser/NAME.txt` without a window (commands: `src/htest.kry`).
- `sh tools/trywhere.sh NAME`: the same, and prints the call stack of whatever stops, in any process.
- `--log 15`: every step that takes 15 ms or longer, and counters. `--log 1000000`: after every picture the layout and
  the picture are made again from nothing and compared ("layout WRONG", "proof WRONG").
- `python tools/where.py -watch`: names for the addresses in a crash message. `tools/pair.py FILE.html`: the same page in Edge and here, side by side.
  `tools/edgeshot.py NAME`: the picture Edge makes of a site from `spec/sites.txt`.
- `tools/stacks.py MAP SECONDS EXE ...`: where the time goes, for every process. `tools/copies.py`, `tools/lists.py`: hidden copies of lists.
