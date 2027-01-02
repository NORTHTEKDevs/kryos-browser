# Working notes for writing this browser in Kryos

Read this before writing any code here. Everything below was measured or hit in this project.

## Build
- `sh kb.sh` in the project folder builds `browser.exe` with optimisation (LLVM). `sh kb.sh debug` is the quick unoptimised build (10 times slower code).
- One other program: `sh kb.sh <dir with kryos.toml and src/main.kry> <out.exe>`.
- The compiler is public Kryos 1.5.1 or later: `kryos` on `PATH`, or the file `KRYOS` names. LLVM is `clang` on `PATH`, in
  `C:\Program Files\LLVM\bin`, or in the folder `LLVM_PATH` names. `kb.sh` and `test/kb.py` say which one is missing.

## Language traps
- No semicolons, `elif`, no `null`, `let` / `let mut`. A line must not START with `(`, `[` or `-`: it continues the line before.
- EVERY string literal interpolates `{x}`. A literal brace is `\{` and `\}`.
- One flat namespace for all files: give every function in a file the same short prefix (`pn_`, `jp_`).
- `shared`, `none`, `match`, `actor`, `spawn`, `send`, `recv` are reserved.
- `+ - *` stop the program on overflow of 64 bits: mask as you go, or `wrapping_add/mul`. `/` and `%` truncate toward zero and stop on 0. `<<` and `>>` (arithmetic) do not trap.
- `a[i]` out of range stops the program. Check every index that comes from outside data BEFORE using it.
- `@capabilities(compute)` on a function: neither it nor anything it calls can reach files, network, memory. Put it on the entrance of every parser. `@pure` may only call `@pure`, do not use it.
- `if` is an expression: `let x = if a { 1 } else { 2 }`. Functions need explicit `return`.
- Map: `let m: map<str, i64> = {}`, `contains(m, k)`, `m[k]`. About 30 ns a lookup. List: `let a: [i64] = []`, `push(a, v)`.
- `throw "text"` and `try { } catch e { }` are cheap (6 ns).
- Numbers: `x as f64`, `x as i64` (truncates). `std::bits::{f64_to_bits, f64_from_bits}` is free in release builds.

## Sharing and copying (the most common source of bugs)
- A list or map given to a function is shared: changes are seen by the caller.
- `let p = c.px` or `let b = a` is a private COPY as soon as either side is written. To change a list, get it as a parameter.
- Number, text and struct FIELDS of a struct parameter are copied: writing `s.count = 1` inside a function is lost.
  So state that changes lives in slot 0 of a list: `v: [State]`, `v[0].count = 1`, `v[0].items[3] = 7` work.
- `v[0].list = push(v[0].list, x)` and `push(v[0].list, x)` both work.
- `a[f()]` reads `a` before `f` runs. If `f` grows `a`, call it first. The same goes for `f(h, g(h))` where `g` writes `h`, and for
  `h[g(h) + k]`: the outer use can see the list as it was before. Put the inner result into a `let` first. `tools/copies.py` finds these.
- `let n = NETS[i]` is a whole copy; what is written to `n` is lost. Write `NETS[i].x = 1`.
- Never return a list you were given: `return w` copies all of it. With the page state (`w: [[i64]]`) that is the memory of the whole page;
  one such line in the dates made DuckDuckGo stand still. Return nothing, the caller has the list already.
- A function that writes to a list INSIDE a struct parameter gets a deep copy of the whole struct at every call, and what it wrote is lost. This cost
  a factor of ten once and looked like a slow algorithm. Give the list as a parameter of its own, or keep it in a module-level list.
- A list or map in a top-level `let` keeps its contents between calls: `let VX: [[La]] = []` with `push(VX, ..)` is how state that belongs
  to a whole process is kept.
- Top-level `let mut` globals cost 100 ns per access. Do not use them. Top-level `let NAME = 5` constants are free.

## Speed (release build)
| | ns |
|---|---|
| `l[i]` read or write, `l` a parameter or local | 0.35 |
| function call | ~0 to 2 |
| `v[0].l[i]`, `ll[k][i]` | 4 to 6: in hot loops pass `v[0].l` to a helper function once |
| `match` on small numbers | 2 |
| map lookup | 30, string key 35 and more |
| `push` | 10 |
- Every list element is 8 bytes, also `[u8]`. An empty small list costs about 350 bytes: never one list per small thing. Use one long list with offsets.
- Text (`str`) is UTF-8, immutable. `byte_at(s, i)` counts LETTERS and gives the code point (-1 past the end), while `len`, `substr` and
  `index_of` count BYTES. The two agree for ASCII only, so a loop `while i < len(s)` with `byte_at` goes wrong with the first umlaut.
  For text outside ASCII use `js_codes(s)` (code points) or `js_bytesof(s)` (bytes, at the places `substr` cuts), both in `src/js.kry`.
  With our runtime a loop over a text is linear (it remembers the last place), jumping about in a long text is not. For real work turn
  text into a list of numbers once.
- Fast building of text under `compute`: `buf_new`, `buf_write_byte`, `buf_write_str`, `buf_str`, `buf_free` (8 ns per letter, joining
  single letters 100).
- Map keys that are numbers should differ in more than their top half with an old runtime: keys that were equal in the low bits all fell
  into one place and made the map as slow as a list. Our runtime mixes the upper half in.
- Never build long text by `out = out + x` in a loop over thousands: collect parts and `join`.

## Our compiler and runtime
The browser builds with public Kryos 1.5.1 and its Rust runtime (`std::bits`, the natives it declares itself, `KRYOS_CRT=static`,
and `KRYOS_CHECK=1`: stop after the analysis, 25 s instead of minutes). Release 1.0.2 was built with a compiler from a clone with changes
that are not in Kryos itself yet: no exception check after calls that cannot throw, errors with file and line in imported modules,
a fast analysis of large programs, fixed memory for top-level values, linear `byte_at`, the better map, and the runtime written in
Kryos (`KRYOS_RT_OBJ`). The notes above on linear text loops and map keys hold for that runtime. `KRYOS_KEEP_LL=1` keeps the LLVM
text of a build with that compiler (`tools/lists.py` reads it).

## Rights
`@capabilities(compute)` for everything that touches data from the web. The page process may use `ffi, crypto, compute` in the few files that talk
to the browser process (`pgproc, prc, bwait, bview, jdateobj`), nothing more; functions of the browser process that call Windows say `@capabilities(all)`.
A compile error "requires capabilities" is often only the echo of another one: read the first error that is not of this kind.

## Rules here
- No outside code. Standards and test vectors yes, libraries no.
- Files come from strangers: sizes limited before allocating, no recursion without a depth limit, no loop whose length only the file decides.
- Tests are Python 3.14 in `test/<part>/check.py`: they build a small Kryos program next to a copy of `src`, run it in parallel, compare with a second implementation or published vectors, print FAIL lines and end with `ALL GOOD` or `n FAILED` (exit code). They finish in well under a minute, show nothing on screen, take no focus, move no mouse.
- Write result files with `newline="\n"`.
- Comments in plain words, only where the reason is not obvious. No em dashes or smart quotes.
