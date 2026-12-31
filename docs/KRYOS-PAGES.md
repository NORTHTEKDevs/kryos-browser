# Kryos programs in pages (goal K2)

A page can bring a program in Kryos:

    <p id=n>0</p><button id=b>Count</button>
    <script type="text/kryos">
    use web

    let STATE: [i64] = [0]

    fn clicked(e: Event) {
        STATE[0] = STATE[0] + 1
        web::set_text(web::find("#n"), "{STATE[0]}")
    }

    fn main() { web::on(web::find("#b"), "click", clicked) }
    </script>

Other browsers ignore a script of a type they do not know. A page can therefore bring both.

## Why it is more than another script language

- It is the real language: static types, `i64` with 64 bits that stops on overflow, bounds checks, no `null`, no `eval`.
- **Rights are part of the program.** A function that reaches the network needs `@capabilities(net:http)`, one that reads or
  writes what the site keeps needs `fs:read` or `fs:write`, and so does everything that calls it, exactly as in Kryos itself.
  A program that breaks this is refused before its first line runs, with file, line and the missing right in the console.
- A program without `net:http` cannot reach the network in ANY way, also not by a trick: see "No way around" below.
- The site panel shows how many Kryos programs run in the page and which rights they declare together (message QM_KRYOS, `HKRYOS` in host.kry, `hu_maydo` in hui.kry).

## What runs, and when

- `<script type="text/kryos">` with text or `src`, compared without regard to case, as a script of a page counts for the
  content security policy (`script-src`, nonce, hash, integrity) and for a sandboxed frame without `allow-scripts`.
- Like a module: fetched beside the reading, run in order after the document was read, before `DOMContentLoaded`.
- One script element is one program with a memory of its own. Top-level `let`s first, then `main()` if there is one.
- A program that stops (overflow, place outside a list, division by zero, an uncaught `throw`) is over: its handlers and timers are
  taken off, the console gets the reason with the line, `error` is fired at `window`, the page lives on.
- The clock that ends endless scripts counts for it as for JavaScript.

## The language in pages

All of: `fn`, `let`, `let mut`, assignment to names, fields and places, `if / elif / else` (also as an expression), `while`, `for x in list`,
`for i in a..b`, `break`, `continue`, `return`, `match` with numbers, texts, `|`, `_`, `struct`, lists, `map<K, V>`, function values by
name and closures `|x| expr`, `throw`, `try / catch`, text with `{...}` inside, `as` between numbers, `and or not`, bit operators,
the types `i64 i32 u8 f64 bool str`, `[T]`, structs, function types. Sharing and copying of lists and structs as Kryos does it
(`docs/KRYOS-NOTES.md`). Built in: `len push pop substr index_of contains split join trim replace to_lower to_upper starts_with ends_with
parse_int parse_float to_str byte_at abs min max sqrt sin cos floor ceil round println` (to the console).

Not in pages, refused with a clear message: actors, `spawn`, `ffi`, generics and traits, macros, `use` of anything but `web`.

## Module `web`

`Node` and `Event` are types that a program can only get from this module.

| | right |
|---|---|
| `find(selector) -> Node`, `find_all(selector) -> [Node]`, `is_there(n) -> bool` | |
| `text(n) -> str`, `set_text(n, s)`, `attr(n, name) -> str`, `set_attr(n, name, value)`, `remove_attr(n, name)` | |
| `add_class(n, c)`, `remove_class(n, c)`, `has_class(n, c) -> bool`, `set_style(n, property, value)` | |
| `create(tag) -> Node`, `append(parent, n)`, `insert_before(n, other)`, `remove(n)`, `parent(n)`, `children(n) -> [Node]` | |
| `value(n) -> str`, `set_value(n, s)`, `checked(n) -> bool`, `focus(n)`, `width(n) -> f64`, `height(n) -> f64` | |
| `on(n, kind, f: fn(Event))`, `key(e) -> str`, `x(e) -> f64`, `y(e) -> f64`, `target(e) -> Node`, `prevent(e)` | |
| `after(ms, f: fn()) -> i64`, `every_frame(f: fn(f64)) -> i64`, `stop(id)`, `now() -> f64` | |
| `canvas(n) -> Canvas`, `fill(c, color)`, `rect(c, x, y, w, h)`, `clear(c, x, y, w, h)`, `line(c, x1, y1, x2, y2, width)`, `circle(c, x, y, r)`, `write(c, s, x, y)` | |
| `fetch(url, f: fn(i64, str))` (status and text; 0 when it failed), `set_url(n, name, url)`, `open(url)` | `net:http` |
| `load(key) -> str` | `fs:read` |
| `save(key, value)`, `forget(key)` | `fs:write` |

`fetch`, `load` and `save` follow the same rules as those of JavaScript (origin, CORS, `connect-src`, quota).

## No way around

Without `net:http` nothing a program writes may cause a request. Therefore:

- there is no function that takes markup;
- `create` refuses `script iframe frame object embed link base meta img audio video source track portal style`
  and names with a `-` (elements of the page's scripts), unless the calling function has `net:http`;
- `set_attr` refuses attributes that load, lead somewhere or run: `src srcset href action formaction data poster background ping
  style srcdoc xlink:href manifest imagesrcset nonce` and everything that begins with `on`. `set_url` is for these addresses (not
  for `srcdoc` and `on...`, which nobody can set);
- `set_style` refuses values with `url(`, `image(`, `image-set(`, `src(`, `@import`, a backslash or `var(`;
- `on` does not run anything of the page. A program cannot see or call values of JavaScript.

What stays open, and is said so: style sheets and scripts of the page itself. When a program sets a class or an attribute, a rule the page
brought along may load a picture, and a script of the page may read what the program wrote. The rights bind the program, not the page.

The check happens twice: when the program is read, and again in each function of `web` when it runs, by the rights of the program.

## How it is built

`src/kp*.kry` (prefix `kp_`), `@capabilities(compute)`: reader, types and rights, code, machine. The machine works on `[i64]` words:
`i64` and `f64` as they are, texts and lists as places in the heap of the page, so the memory cleaner knows them. No other part of the browser
trusts it: it runs inside the locked process of the page like everything else.

## Checks

`test/browser/cases/kryos.*.txt`, among them each line of "No way around" with a server that would notice a request, programs that
break the rules of rights, endless loops, damaged programs, and one page (`test/browser/pages/kryos/`) worth showing.
`test/kryos/check.py`: programs without `web` give the same output in a page as with the real compiler, at least 60 of them.
