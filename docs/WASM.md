# WebAssembly

Wanted: the `WebAssembly` object of a normal browser, in pages and workers, so that sites which bring compiled code work (robot checks,
image and font tools, editors, sqlite, small games). The page process is locked and Windows forbids it to make machine code, so this is an
interpreter, like the script engine. It is written in Kryos with `@capabilities(compute)` only.

## Parts (names start with `wa_`, `WA_`)
- `src/wabin.kry`: reads the binary form, checks it completely (validation as in the spec) and translates every function, on its first call,
  into our own code: no value stack at run time, but numbered places (`a = b + c`), jumps that know where they go, constants folded in,
  the usual pairs (compare and jump, load with offset, add constant) in one step.
- `src/warun.kry`: runs it. One loop, no copies, no lists made per call. Memory is the same bytes as the page's `ArrayBuffer` (`memory.buffer`), with
  a bounds check for each access. Traps, too deep recursion and too much memory are errors of the page (`RuntimeError`, `RangeError`), never a stop.
- `src/bwasm.kry`: what scripts see: `Module, Instance, Memory, Table, Global, Tag, Exception, CompileError, LinkError, RuntimeError, compile, instantiate,
  validate, compileStreaming, instantiateStreaming, Module.exports/imports/customSections`; i64 as BigInt; imports that are scripts; scripts that call exports
  which call scripts. `WebAssembly.Module` can be sent to workers with postMessage. The site policy (`script-src` without `'wasm-unsafe-eval'` or `'unsafe-eval'`) counts.

## Which version
The first standard with everything browsers have had for years: mutable globals, sign extension, saturating conversions, several results, bulk memory,
reference types; then tail calls, exceptions with `Tag`, extended constants. SIMD after that (many programs ask for it and have a second build without:
until it is there, `validate` must say no). Not wanted: threads, garbage collection, memory64, several memories, JSPI.

## Memory of the page process
Garbage collection of the script heap must see everything a module keeps (functions, tables, externref values), and must give back what nobody uses any more.
Read `docs/ENGINE.md` first. Finished code does not belong into the script heap as single values: use lists of its own, freed with the module.

## Proof
- `wasm/core`, `wasm/jsapi`, `wasm/webapi` of web-platform-tests (`~/kryos-tools/suites/wpt/wasm`) with `test/page/check.py`: goal 95 % of core without the
  proposals that are not wanted, 90 % of jsapi. `test/wasm/check.py`: our own programs, answers compared with node or Edge, and 1000 damaged modules.
- Speed: `test/wasm/speed.py`: loops with whole numbers, floats, memory, calls, and one real program; compared with the same in Edge with its compiler off
  if that can be asked for, and with our own script engine. Goal: more than 150 million simple steps in a second, and at least 3 times our scripts.

## State
Parts 1 to 4, tail calls, exceptions with `Tag`, extended constants, the 128 bit vectors (`src/wasimd.kry`) and the older
`try`/`catch`/`rethrow`/`delegate` are there. Checks:

    sh test/wasm/build.sh <full path of out/wasm/run.exe>     the script engine with WebAssembly, no page
    python -X utf8 test/wasm/wpt.py            wasm/core 174347/174959, wasm/jsapi 912/927 (STRESS=1: cleaning all the time)
    python -X utf8 test/wasm/wpt.py simd/      the vector files alone
    python -X utf8 test/wasm/check.py          own programs (with the older exceptions, vectors) and llhttp.wasm against node
    python -X utf8 test/wasm/speed.py          510 to 1040 million steps a second; 1.2 to 3.4 times our scripts
    sh tools/browser.sh ; python -X utf8 test/wasm/browser.py      llhttp.wasm in the browser, a Module sent to a worker
    PAGE=<page.exe> python -X utf8 test/page/check.py own/wasm wasm/webapi wasm/jsapi wasm/serialization

A vector has one numbered place like any value: its low half in `rs`, its high half in `rh` (world list 61) at the same number.

Not there: relaxed SIMD, typed function references and the other types of the garbage collection proposal (most of what
`wasm/core` still fails), resizable buffers of a memory, `Tag.prototype.type`, shared memory.
`anyref` and `eqref` are taken as `externref` in signatures, and a table or memory descriptor with `address: "i64"` and BigInts makes
an ordinary one: the harness of `wasm/core` needs both before its first test.
