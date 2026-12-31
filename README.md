# Kryos Browser

A web browser written from nothing in one language, Kryos, without a single outside library: the network
and its encryption, HTML, CSS, the script engine, pictures, fonts, layout, painting, the window and the bar. It runs on 64-bit Windows 10 and 11.

It is free. It has no accounts, sends nothing about you to anybody, and its settings page says in plain words what it keeps and where.

## Why another one

- **Every page is locked in.** Each site, each frame of another site and each worker runs in a process of its own that Windows lets do
  nothing at all: no files, no network, no other programs. The compiler proves the same from the other side: code that touches the web has only
  the right to compute.
- **No memory errors.** Kryos checks every access to a list. The kind of fault behind most attacks on browsers stops the page instead of giving it away.
- **Trackers are off** from the first start: known trackers are not loaded, sites cannot set cookies through other sites, pages open encrypted where they can.
- **Small.** One file of about 20 MB is the browser, its installer and its portable version.

## What it cannot do yet

WebGL, video calls, extensions, sync, printing, protected films (DRM), other systems than Windows. Video and
sound play (MP4 and WebM, decoded by Windows) but are new and not yet part of what 1.0 promises. On heavy sites it takes two to three times
as long as Edge until everything is loaded, because scripts are interpreted. Nobody outside has reviewed its
encryption yet, and its installer is not signed, so Windows will warn the first time. `spec/1.0.md` has the whole list of what 1.0 promises.

## Building

You need the Kryos compiler (see `docs/KRYOS-NOTES.md` for the changes it needs) and Windows.

    sh tools/browser.sh          # out/browser/Kryos Browser.exe
    sh test/release.sh           # every check there is, one after the other; the last line is RELEASE OK or NOT READY

`DESIGN.md` explains how the parts fit together, `docs/PAGE.md` the page side, `docs/ENGINE.md` the script engine.

## Whose work is in it

The program is original. A few tables are not (the public suffix list, the Brotli dictionary, Unicode and language data); they and their licences are in
`res/licences.txt`, which the browser shows under Settings. The test suites below `test/` keep their own licences.
