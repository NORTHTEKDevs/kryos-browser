# Writing built-in functions for the script engine

Read first: `docs/KRYOS-NOTES.md`, the heads of `src/js.kry`, `src/jval.kry`, `src/jprop.kry`, and `src/jbase.kry` as the model to copy.

## Memory and values
- `h: [i64]` is the whole script memory, one list of words. `w: World` is a list of lists for things outside of it.
- A value is one word. Numbers: `j_isint(v)` / `j_toint(v)` / `j_int(n)` (32 bits), otherwise a double: `j_isnum`, `j_f64(v)`,
  `j_num(f)` (gives a small whole number its int form, ALWAYS use it for results), `j_numi(n)` for any i64. `JZERO`, `JNAN`.
- `UNDEF NULL TRUE FALSE`, `j_bool(b)`. `HOLE` = 0 only inside element blocks: "nothing here".
- Kinds: `j_isobj j_isstr j_issym j_isbig`. The place of a block is `v >> 3`; an object at place `o` is the value `o * 8 + 1`,
  text `* 8 + 2`, symbol `+ 3`, bigint `+ 4`, any inner block `j_ref(a)` (`* 8 + 5`).
- A block: `h[a]` = size in words * 256 + sort. `T_VALS`: every word is a value the cleaner follows (store plain numbers as `n * 8`).
  `T_RAW`: words the cleaner ignores. `j_alloc(h, words including head, sort)` gives zeroed words.
- Object: `O_CLASS O_SHAPE O_SLOTS O_ELEMS O_LEN` then own fields from `O_X` = 6 on (values! numbers as `n * 8`).
  `jo_make(h, class | flags, sh_root(h, proto), own fields, room for properties)`; `jo_class(h, o)`; class numbers `C_...` in js.kry.
  Checking `this`: `j_isobj(v) and jo_class(h, v >> 3) == C_MAP`, else TypeError as V8 words it.
- Lists: `ja_new(h, room)` gives a place, `ja_push(h, o, v)`, elements in block `h[o + 4]` (word 1 is element 0), length `h[o + 5] >> 3`.
  The short way is right only for `C_ARRAY` without `F_SPARSE`/`F_ODD`/`F_FIXED`..; a 0 element is a gap: then look at the prototypes
  (`h[H_ODDINDEX] == 8` tells that some prototype has a list position). `jp_geti` does all that.
- Inner lists of values: `jl_new jl_push jl_len jl_at` (jl_push returns the list's place, it can move).
- Texts are UTF-16, four letters per word, may be ropes: `js_len`, `js_charat(h, v, i)`, `js_flat(h, v)` then `js_get(h, flat, i)` in loops,
  `js_part(h, v, a, z)`, `js_join(h, a, b)`, `js_from(h, units, a, z)`, `js_blank(h, n)` + `js_put`/`js_copy`, `js_letter(h, c)`,
  `js_text(h, "kryos text")`, `js_str(h, v)` back, `js_same`, `js_order`, `js_atom` (unique text, needed for keys).
- **Blocks do not move**, but a block nobody can see is cleaned away.

## The one rule about cleaning: hold what you keep
The cleaner runs only when script code runs (any `jc_...`, `jp_get` on accessors/proxies, `jr_str`/`jr_num`/`jr_key` of objects, iterators),
never inside `j_alloc`. Before such a call, `j_hold(h, v)` every new object, text, bigint or inner block (`j_ref(a)`) you still need afterwards.
Arguments and `this` are safe already. Everything held is let go when your function returns. In long loops:
`let sp = h[H_SP]` before, `h[H_SP] = sp` at the end of each round. Test with `STRESS=1`.

## A native
```
//js Map.prototype.get/1
fn n_Map_get(h: [i64], w: World, at: i64, n: i64) -> i64 {
```
Arguments `h[at]`, `h[at + 1]`.. up to 6 are always there (UNDEF when not given), `n` is how many were really given. `h[at - 5]` this,
`h[at - 2]` new.target (UNDEF when called without new), `h[at - 6]` the function itself. All comment forms (`class`, `proto`, `object`, `get`, `set`,
`alias`, `tag`, `hidden`, `setup`, `frozen`, `#k`, `as Name`) are explained at the top of `tools/natives.py`; `python tools/names.py` runs in every build.
They create `P_Name` / `P_NamePrototype` (value of that object: `h[P_MapPrototype]`), `K_name` (`h[K_length]` the key text), `Y_iterator` (`h[Y_iterator]`),
`NATIVE_name`. `#k`: one Kryos function for several names, `h[(h[at - 6] >> 3) + NX_A] >> 3` is k. Every file with `//js` lines is picked up by itself.
- Constructors: `if h[at - 2] == UNDEF { return jr_type(h, "Constructor Map requires 'new'") }`, prototype `jr_protofrom(h, w, h[at - 2], h[P_MapPrototype])`.
- Errors: `jr_type(h, "text")`, `jr_range(h, "text")`, `jr_err(h, kind, text)`: they throw. Use V8's wording: sites and libraries read it.
- A function made while running (with things of its own): `//js hidden name/1`, `jr_native(h, NATIVE_name, nametext, length, false)` gives a value, its own
  field is `h[(f >> 3) + NX_A]`.
- Turning values: `jr_str jr_num jr_f64 jr_whole jr_int32 jr_length jr_index jr_within jr_key jr_bool jr_prim jr_numeric`, `jb_obj` (ToObject, held).
- Properties: `jp_get(h, w, o, key, self)`, `jp_getv` (any value), `jp_geti`, `jp_method`, `jp_lengthof`, `jp_has`, `jp_set`, `jp_setv` (or TypeError), `jp_put` / `jp_putorfail`
  (CreateDataProperty), `jp_define`, `jp_delete`, `jp_keys`; position as key: `jk_of(h, i)`.
- Calling: `jc_call0..4(h, w, f, this, ...)`, `jc_list`, `jc_new(h, w, f, listblock, newtarget)`, `jc_new1`. `jr_species`.
- Iterating: `let p = ji_start(h, w, v)  while ji_step(h, w, p) { try { .. h[p + 3] .. } catch e { ji_fail(h, w, p, e) } }  h[H_SP] = p`. Results `ji_result(h, v, done)`.
- Exceptions of scripts: `throw "js"` with the value in `h[H_EXC]`. After catching: `if e != "js" { throw e }`, restore `h[H_SP]`, take and zero `h[H_EXC]`.
  Never swallow anything but "js". Long loops without script calls (over ~10^6 steps) must count `h[H_TICKS]` down and call `jr_pause(h, w)` when it is <= 0.
- Never build a result larger than memory allows: check lengths first (`Invalid string length`, `Invalid array length`: RangeError).

## Traps of the language
- `f(h, g(h))` when `f` only reads `h`: the compiler hands `f` an old COPY of the whole memory. Put `g(h)` in a `let` first. `python tools/copies.py out/js/t262_main`
  finds such places; it must list only `raw_certs`, `jb_whole`, `jr_prepare`.
- `let b = w[WB]` and then writing to `b` copies too: write as `w[WB][i] = x`.
- All files share one name space: start your function names with your own prefix. Matches must have void arms or all the same type.
- Speed: a list access costs under 1 ns, a call 1-2 ns, a map lookup 30 ns, `push` 10 ns. Give the common case (plain list, flat text, small whole numbers, no species,
  untouched prototypes) a short path at the top and the full rules below it.

## Building and testing (in your own worktree)
```
sh test/js/look.sh t262_main jarray            errors with line numbers for src/jarray.kry (a few seconds)
sh test/js/build.sh t262_main.kry out/t262.exe    the test262 runner (30-40 s)
N=4 python test/js/t262.py built-ins/Array        SHOW=n EACH=n lines, KEEP=name / OLD=name to compare, STRESS=1 cleans all the time, -part leaves out
sh test/js/build.sh run_main.kry out/run.exe      out/run.exe my.js : runs a script, print(x), gc()
MAP=run.map sh test/js/build.sh run_main.kry out/run.exe ; python tools/prof.py out/run.exe my.js     where the time goes
```
`test/js/t262.py` leaves out what 1.0 does not have (list `later` in it). Node is installed: `node -e` answers what V8 does.
A clean run of the whole thing with `STRESS=1` on your folders is part of being finished, and a comparison of speed with `node --jitless`.
