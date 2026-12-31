# Kryos Browser

A web browser written from nothing in Kryos: its own HTML and CSS engine, its own JavaScript engine, its own
TLS 1.3, picture and font decoders, window and installer. No browser engine and no outside libraries. Below it are
only the Kryos runtime and Windows' own calls: window, pixels, files, sockets, random numbers, processes, and the list
of certificate issuers Windows trusts.

What version 1.0 has to do is in `spec/1.0.md`, how each point is proved in `spec/features.json`, and
`sh test/release.sh` runs all of it.

## Who does what

    host process (main, host, hnet, hframe, hstore, hui, hpages, wnd)
      window, tabs, network threads (net, tls, http, cook), cache, cookies, history, bookmarks, downloads
        |            |                 |                        |
      bar process   page process      page process             frame process
      our own UI    one per page load  one per tab             one per frame of another origin
      (HTML, CSS)   (pgproc, b*, j*, la*, pt*, cs*, h* reader)

- **Page process**: the same exe started with `--page`. It runs under a token that has no user, no groups and no rights, at the
  lowest integrity, in a job that allows no child process, no clipboard and no desktop; Windows refuses it windows, code made
  while running and foreign libraries (`pr_start` in `src/prc.kry`). It gets bytes through shared memory and gives pixels and
  messages back. `test/lock` proves from inside that it reaches neither files nor network nor other programs.
- **Every page load gets a fresh process**; one is always kept ready so that this costs no time.
- **Frames of another origin** (and `sandbox`ed ones) live in a process of their own. The page around leaves a hole in its
  picture and the host lays the picture of the frame under it (`src/hframe.kry`, `src/bfar.kry`).
- **The host believes no page.** A message says what a page wants; which origin it has, which cookies it may see, what it
  may load is decided from what the host itself loaded into it.
  Where this was found broken (2026-12-31, by reading the host as a page process that was broken into; `test/browser/cases/taken.txt`
  plays one): a page without an origin of its own could give itself any address; our own pages were known by the address of
  the tab, not by what the host had started; the address of a tab's picture was kept with whatever characters it had. The rule
  for new code: what a message names (an address, a place, a number) is checked against what the host holds, never the other way.
- **Nothing behind a link is read.** Other programs start the browser with a link as the first word; a link can hold a quote
  and words of its own behind it. Switches count only when the first word is one (`src/hargs.kry`).
- **Our own interface** (tabs, address bar, menus, settings) is HTML and CSS drawn by our own engine, in a locked process too,
  without any JavaScript. Its logic is Kryos in the host.

## Two walls

1. The language: page code is declared `@capabilities(ffi, crypto, compute)`. Reaching for a file, the network, a program or
   a setting anywhere below it does not compile. Parsers for foreign data are `compute` only. `test/pure` plants cheats and
   expects each to be refused. Every list access is checked, so a wrong index ends the page instead of reading elsewhere.
2. Windows: the locked process. It holds even if the first wall has a hole (a compiler bug, say).

Nobody outside has reviewed the encryption yet; the browser says so before the first password.

## Where to read on

| file | about |
|---|---|
| `docs/ENGINE.md` | the lists everything lives in, texts, units, names |
| `docs/PAGE.md` | the web platform for scripts, frames, site policies, messages between page and host |
| `docs/NATIVES.md` | writing built-in functions of the script engine |
| `docs/KRYOS-NOTES.md` | language traps and speeds, measured here |

| sources | part |
|---|---|
| `host hnet hframe hstore hblock hpages hui htest` | host: tabs, answers, frames elsewhere, memory on disk, trackers, our pages, the bar, the test driver |
| `wnd bown setup main raw prc` | windows, installer, start, all calls to Windows, processes and shared memory |
| `net http tls cert cook stash url csp` | network threads, protocols, certificates, cookies, cache, addresses, site policies |
| `hash cipher big` | SHA-2, HMAC, HKDF, ChaCha20-Poly1305, AES-GCM, X25519, RSA, ECDSA |
| `js jval jprop jrun jread ... j*` | the script engine: memory, values, reader, interpreter, built-ins, modules |
| `dom hread encode b*` | nodes, HTML reader, character sets, the web platform for scripts |
| `cs* style` | style sheets, which rule wins, finished styles |
| `la*` | layout: blocks, lines, flex, grid, tables, floats, columns |
| `pt* paint path svg* filter` | painting: display list, layers, shapes, SVG |
| `font* pict png jpeg gif webp brot` | fonts and text shaping, pictures, unpacking |

## Use

- `sh tools/browser.sh` builds `out/browser/Kryos Browser.exe` (one file with everything inside).
- `test/browser/check.py [names]` drives the finished browser without a window through the lists in `test/browser/cases`.
- `sh test/release.sh` runs every check of the release.
