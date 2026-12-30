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
