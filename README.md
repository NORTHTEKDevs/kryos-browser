# Kryos Browser

> **Preview.** Kryos Browser is not yet a replacement for your main browser. It runs only on 64-bit Windows 10 and 11.
> It has no automatic updates yet, so a new version has to be installed by hand. Video and sound play, but that part is new.
> There is no WebGL, no video calling, no extensions, no sync and no printing. On heavy sites it takes two to three times
> as long as Edge until everything is loaded, because scripts are interpreted. Nobody outside has reviewed its encryption
> yet, and its installer is not signed, so Windows will warn the first time.

A web browser written from nothing in one language, [Kryos](https://github.com/NORTHTEKDevs/kryos-lang), without a single outside library: the network
and its encryption, HTML, CSS, the script engine, pictures, fonts, layout, painting, the window and the bar.

It is free. It has no accounts, sends nothing about you to anybody, and its settings page says in plain words what it keeps and where.

## Why another one

- **Every page is locked in.** Each site, each frame of another site and each worker runs in a process of its own that Windows lets do
  nothing at all: no files, no network, no other programs. The compiler proves the same from the other side: code that touches the web has only
  the right to compute.
- **No memory errors.** Kryos checks every access to a list. The kind of fault behind most attacks on browsers stops the page instead of giving it away.
- **Trackers are off** from the first start: known trackers are not loaded, sites cannot set cookies through other sites, pages open encrypted where they can.
- **Small.** One file of about 16 MB is the browser, its installer and its portable version.

## What it cannot do yet

WebGL, video calls, extensions, sync, printing, protected films (DRM), other systems than Windows. Video and
sound play (MP4 and WebM, decoded by Windows) but are new and not yet part of what 1.0 promises. On heavy sites it takes two to three times
as long as Edge until everything is loaded, because scripts are interpreted. Nobody outside has reviewed its
encryption yet, and its installer is not signed, so Windows will warn the first time. `spec/1.0.md` has the whole list of what 1.0 promises.

## Building

The browser builds with the public Kryos 1.5.1 or later from [NORTHTEKDevs/kryos-lang](https://github.com/NORTHTEKDevs/kryos-lang/releases)
and its Rust runtime. On 64-bit Windows you need:

- Kryos 1.5.1: the release zip (or its `install.ps1`), with `kryos` on `PATH`, or `KRYOS` set to the path of `kryos.exe`;
- LLVM `clang`: on `PATH`, in `C:\Program Files\LLVM\bin`, or in the folder `LLVM_PATH` names;
- the Microsoft linker (Visual Studio Build Tools), Git Bash or another `sh`, and Python 3.

Then:

    sh tools/browser.sh          # out/browser/Kryos Browser.exe
    sh test/release.sh           # every check there is, one after the other; the last line is RELEASE OK or NOT READY

`kb.sh` and `test/kb.py` stop with a message naming what is missing when the compiler or LLVM cannot be found. The program
carries its C runtime inside (`KRYOS_CRT=static`), so it starts without the Visual C++ package; `tools/needs.py` checks that.
Built this way it is about 24 MB. Kryos Browser 1.0.2 was built with a changed copy of the compiler and a runtime written in
Kryos (16 MB), which are not published yet (`docs/KRYOS-NOTES.md`); `KRYOS_RT_OBJ=<kryos_rt_kry.obj>` uses that runtime where
you have it. `KRYOS_TURN=<script>` makes every build wait for its turn through that script, so that one heavy job runs at a time.
Some checks compare with Edge or use test suites that are not in this repository (test262, web-platform-tests).

`DESIGN.md` explains how the parts fit together, `docs/PAGE.md` the page side, `docs/ENGINE.md` the script engine.

## Security

Please do not report security problems in public issues. `SECURITY.md` says how to report them privately.

## Licence

Kryos Browser is licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE). Parts from others keep their own licences.

## Whose work is in it

The program is original. A few tables are not (the public suffix list, the Brotli dictionary, Unicode and language data); they and their licences are in
`res/licences.txt`, which the browser shows under Settings. The test suites below `test/` keep their own licences.
The two fonts in `fonts/` are used by tests only. They are Inter, by the Inter Project Authors, under the SIL Open Font License 1.1,
with the names changed to "FrostOS Text" and "FrostOS Title" ([fonts/OFL.txt](fonts/OFL.txt)).
