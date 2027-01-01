# Everything in Kryos

Asked for on 2026-12-31: "if it needs to be in kryos vs rust then get the whole thing in kryos".

## Where we stand

The browser's own 190 000 lines are Kryos. Two things under it are not.

1. **The runtime.** About 170 small functions (lists, text, maps, memory, files, sockets, threads, time) are Rust
   (`kryos-rt`, `kryos-stdlib-native`) and are linked into the program file. Through them the program also carries
   Rust's standard library and needs Microsoft's C runtime (`VCRUNTIME140.dll`, `api-ms-win-crt-*`).
2. **The compiler.** The browser is built with the Rust-written compiler and LLVM. The Kryos-written compiler
   (`compiler/self-host`, 21 652 lines, own x86-64 code) compiles itself, but its own notes list what it lacks for a
   program like this one: maps, decimals, errors that are thrown, outside functions, and it never gives memory back.

## Goal

The program file is made from Kryos source by tools written in Kryos, and holds no code that was not Kryos source.

## Stages

Each stage is done when its check passes, not before. The release run of the version in work must pass at every stage.

### K1: the runtime in Kryos

The Rust runtime goes; its functions are written again in Kryos (`rt/*.kry` in the Kryos repository). The compiler
gets the few things a runtime needs and cannot say in Kryos today:

- reading and writing memory at an address, in line (today these are calls into Rust);
- calling a function whose address is a number;
- calling Windows directly (today only names starting with `kryos_` may be outside functions);
- a fixed piece of memory for the runtime's own state, and the per-thread place Windows gives every thread;
- building without the C runtime: own start of the program, own `memcpy`, own mathematics.

Checks:

- `test/rt`: every function, with the same inputs, gives the same answer as the Rust one it replaces (both are
  linked into one test program; many thousand random inputs each; text in every script; lists, maps and text under
  several threads).
- The program file's list of what it needs from outside names only parts of Windows (`kernel32`, `ntdll`, `ws2_32`,
  `bcrypt`, `advapi32`, `user32`...): no `VCRUNTIME140`, no `api-ms-win-crt`.
- The linker's map of the program file holds no Rust name.
- The release run passes, speed included.

### K2: the Kryos-written compiler builds the browser

What has to be matched is the compiler the browser is built with today: about 110 000 lines of Rust on the way
from source text to what LLVM reads (reading 6 000, names and modules 2 000, types 26 000, ownership 2 000, rights
10 000, intermediate code 42 000, LLVM text 15 000). The compiler in `compiler/self-host` (21 652 lines of Kryos)
reads and parses like the Rust one, but its types, its intermediate code and its own machine code cover a small
part of the language, it keeps everything in values that are copied, and it never gives memory back. So K2 is
mostly new writing: the Rust stages, one after the other, in Kryos, in the style the browser is written in
(numbers in long lists, nothing copied).

Every stage has an exact check, because the Rust compiler can print what it has after each: the program as read
(a print to be added), the intermediate code (`--emit-mir`: 33 MB of text for the browser, 11 231 functions), the
LLVM text (`KRYOS_KEEP_LL`). The Kryos-written stage is right when it prints the same text, byte for byte, for the
browser, for every test program of the browser, and for the Kryos repository's own tests; and when programs that
must be refused (the `pure` check, the repository's tests of refusals) are refused with the same message.

Order: reading and parsing; names and modules; types; intermediate code with ownership; rights; LLVM text. What
the browser does not use (generics, traits, actors, tasks) comes after the browser builds.

Checks:

- For the browser and every test program: the same intermediate code and the same LLVM text as the Rust compiler.
- The browser built by the Kryos-written compiler passes the release run.
- The Kryos-written compiler, built by itself, builds itself again to the same bytes.

### K3: no LLVM

The Kryos-written compiler's own machine code becomes good enough (values in registers, inlining, the usual
simplifications) and it writes the program file itself instead of calling Microsoft's linker.

Checks: as K2, with no clang and no link.exe on the computer; the speed check of the release run passes.

## Rules

- `~/kryos-lang` is not touched; the work happens in the clone `~/kryos-tools/kryos` on its own branch, ready to be
  taken over.
- Nothing is said to be in Kryos before its check has passed. Until K3 the honest sentence is: "the browser and its
  runtime are Kryos; the compiler is written in Kryos and ... (state of K2/K3)".
- Footnotes that stay: the processor instructions no language can write itself (a stack probe of about ten lines), and
  Windows itself.

## State

- 2026-12-31: written. Found on the way: the 1.0 program file needs `VCRUNTIME140.dll`, which Windows does not bring
  along; mended for 1.0.1 by building the C runtime in (K1 removes it altogether).
- 2026-12-31, night: **K1 is written for everything the browser uses** (167 functions). It lives in the compiler
  clone `~/kryos-tools/kryos`, branch `runtime-in-kryos`, folder `compiler/rt` (its README has the rules and the
  commands). What has passed:
  - `test/check.py`: every function against the Rust original, both loaded into one process; about 155 000
    comparisons a seed, seeds 1 to 3: the same answers. One place where the Rust runtime is wrong was found and is
    not copied: "stop at the ends" multiplication of two large 64-bit numbers without a sign answers 0 in Rust (its
    own 128-bit number runs over), and the check leaves exactly that case out.
  - `test/check_math.py`: pow, exp, log, sin, cos, tan within half a unit in the last place of a high-precision
    reference on every sampled input (a million inputs each against the C runtime: never more than one step apart);
    floor, ceil, round, trunc, fmod bit for bit.
  - `test/progs.py`: four whole programs (text, lists, maps, decimals, thrown errors; threads and channels; the
    words a program is started with; thirteen ways of stopping) print, say and end the same against both runtimes.
    Built against the Kryos runtime they are about 125 KB instead of 400 KB to 3.7 MB and ask Windows for
    `kernel32` and `bcrypt` only.
  - Thirteen of the browser's own checks with their test programs built against the Kryos runtime (`KRYOS_RT_OBJ`):
    crypto, tls, csp, html, path, pict, font, jsparts, net, css, paint, svg, test262 (99.60 %).
  Not yet: the whole release run on the Kryos runtime (running); the speed numbers; the about 500 runtime functions
  the browser does not use (other Kryos programs keep the Rust runtime until those are written).
  What the compiler provides and is not Kryos source: `crates/kryos-codegen-llvm/src/rt_prims.ll`, 410 lines of
  LLVM text: reading and writing memory at an address, calls through an address, whole-number operations without a
  sign, the program's entry, and the stack probe (20 lines of processor instructions).
- 2027-01-01: **K1 passes for the browser.** `sh test/release.sh` with everything built on the Kryos runtime
  ended RELEASE OK (29 checks; `docs/release-kryos-runtime.txt` on branch h-typed): the program file holds no Rust
  and no C, is 16.2 MB instead of 19.9, asks Windows for `kernel32` and `bcrypt` only, and is a little faster
  (start 0.12 s, long article 0.52 s, layout 93 ms). A 14-minute run of one busy browser on each runtime shows the
  same memory, round for round. The Kryos runtime is the default of every build from 1.0.2 on (`KRYOS_RT=rust`
  brings the old one back). Open in K1: the runtime functions the browser does not use.
- 2027-01-01, morning: **K2, first stage of six: reading and parsing is done.** The compiler written again in Kryos
  is `compiler/kc` in the compiler clone (branch `runtime-in-kryos`, commit d124ebc; its README has the form of
  the prints and the commands). 4 800 lines of Kryos take a file from its bytes to its tokens and its tree and give
  every error and warning the Rust reader gives. Built against the runtime written in Kryos, `kc.exe` is 300 KB,
  holds no Rust and no C, and reads as fast as the Rust reader. The Rust compiler got the print this stage is
  checked against (`kryos emit-read tokens|tree`: every field of every node). What has passed:
  - the 4 473 Kryos files we have (the compiler repository's own tests, and the browser: its 244 source files and
    its test programs): 96 MB of tokens and 322 MB of trees, byte for byte the same from both readers;
  - 18 000 damaged files made from real ones by a fixed seed: the same 241 664 errors and 182 warnings, the same
    trees after them;
  - a proof that the check can fail: two files that differ in one sign.
  Next stage: names and modules (what `use` brings into a program: `resolve.rs`, 2 168 lines of Rust), checked the
  same way on the tree after everything is brought in. Then types (26 000 lines of Rust), which is the largest.
- 2027-01-01, 07:45: **K2, second stage (names and modules): two of its five pieces are done** (commit eb7c694 in
  the compiler clone). One memory for all files of a program; a file is read exactly as the Rust compiler reads it
  (a mark at the start left out, UTF-16 and files full of zero bytes refused with the same words); and where every
  `use` leads: beside the file, the project's `src` folder, a package, the standard library, with paths put together
  the way Rust does it and Windows asked directly for what is on the disk. The Rust compiler prints what it finds
  (`kryos emit-read paths`). Passed: for the 4 476 files, every `use` leads to the same file under the same name of
  the disk, or to the same error, in both compilers (2.3 MB, the same bytes); the same for 18 000 damaged files, and
  the tokens and trees are still the same. What is left of the stage is in `compiler/kc/README.md`, piece by piece:
  bringing the declarations in (`resolve_imports`), the checks of `module::name(..)` calls, and a program function
  with the name of a built-in.
- Found and mended on 2027-01-01: **the Rust compiler did not give the same bytes twice.** Two builds of the
  browser from the same sources differed in 22 513 bytes of machine code. The intermediate code was the same both
  times (`--emit-mir`, 33.5 MB); the difference came in at the end of the text handed to LLVM, where four kinds of
  helper functions were written in the order of a hash table, which changes from run to run. They are written in
  the order of their names now (commit 43b9886 in the compiler clone), and so are the errors of the import stage,
  which came in five different orders in six runs. Measured after it: the LLVM text of the browser (225.8 MB),
  written twice, is the same bytes, and so is the program file, built twice. "The same bytes as the Rust compiler"
  therefore means something at every stage. The compiler that builds the releases (`kr/bin`) is still the one
  before this: a release built with the new one has to pass its release run first.
- Also 2027-01-01: the runtime written in Kryos hands up to 32 values to a new thread, as the Rust one does
  (commit 801440c; all its checks passed again). The browser 1.0.2 is built with the runtime object before that.
