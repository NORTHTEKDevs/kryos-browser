# After 1.0

Decided by the owner on 2026-12-31: the browser gets everything a stranger expects of one, on Windows and Linux.
A Mac version comes later and is made separately. No phone version.

Each release gets its own `spec/<version>.md` with rules and checks before code, as 1.0 and 1.1 have, and counts as done
only when its checks pass in one run. The order follows what keeps a stranger from using the browser every day, and
what the later parts need.

## 1.1 Everyday
- Saved passwords (written, read by somebody else, being tested).
- Automatic updates: a signed list of versions, checked by the browser with its own key; the exe swaps itself.
  Needs a place to download from.
- Printing and saving as PDF (begun: `src/pdfout.kry` on branch h-print).
- Filling in names, addresses, cards.
- Bringing over bookmarks, history and passwords from Chrome, Edge, Firefox.
- Reader view. Spell check and reading aloud through what Windows has. Picture in picture.
- Profiles.
- Screen readers (UI Automation) and touch: nobody is locked out.

## 1.2 Sites that do not work yet
- Adaptive video (MediaSource; branch h-mse), Web Audio.
- Service workers, offline pages, notifications, CacheStorage.
- WebGL through Direct3D, later WebGPU.
- Location, gamepads, files and folders, passkeys through Windows.

## 1.3 Calls
- Camera, microphone, screen sharing, WebRTC (connection finding, DTLS-SRTP, Opus, VP8/H.264, echo).

## 1.4 Made by others
- Extensions: the part of the WebExtensions interface that content blockers and password managers use, then more.
- Developer tools: elements, console, network, sources.

## 1.5 Speed
- Scripts compiled to machine code by a process of its own that writes into the page process, so that page processes
  stay unable to make code themselves (as the lock demands).

## Along the way
- Sync, encrypted on the computer before it leaves; the server sees nothing. Needs a place to keep the data.
- Translation: needs either a model on the computer or a service; to be decided when reached.
- Casting.
- Linux: a second layer below the browser (window, fonts, sockets, lock, sound and video) and a Kryos that builds for
  Linux. Starts when 1.1 is out, beside the releases above.

## What code cannot do
- A signed installer: a certificate has to be bought by the owner.
- Paid streaming (Netflix and the like): the route through Windows' own protected playback can be tried; whether a
  service lets an unknown browser in is the service's decision. The browser will not pretend to be another one.
- An outside review of the encryption and of the lock.
