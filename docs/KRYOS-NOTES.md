# Working notes for writing this browser in Kryos

Read this before writing any code here. Everything below was measured or hit in this project.

## Build
- `sh kb.sh` in the project folder builds `browser.exe` with optimisation (LLVM). `sh kb.sh debug` is the quick unoptimised build (10 times slower code).
- One other program: `sh kb.sh <dir with kryos.toml and src/main.kry> <out.exe>`.
- The compiler is our own copy at `~/kryos-tools/kr/bin/kryos.exe`. Never change `~/kryos-lang`, `~/knet`, `~/frostos`.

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
- `a[f()]` reads `a` before `f` runs. If `f` grows `a`, call it first.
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
- Text (`str`) is UTF-8, immutable. `byte_at(s, i)` walks from the start (slow for long text). Turn text into a list of numbers once and work on that.
- Never build long text by `out = out + x` in a loop over thousands: collect parts and `join`.

## Rules here
- No outside code. Standards and test vectors yes, libraries no.
- Files come from strangers: sizes limited before allocating, no recursion without a depth limit, no loop whose length only the file decides.
- Tests are Python 3.14 in `test/<part>/check.py`: they build a small Kryos program next to a copy of `src`, run it in parallel, compare with a second implementation or published vectors, print FAIL lines and end with `ALL GOOD` or `n FAILED` (exit code). They finish in well under a minute, show nothing on screen, take no focus, move no mouse.
- Write result files with `newline="\n"`.
- Comments in plain words, only where the reason is not obvious. No em dashes or smart quotes.
