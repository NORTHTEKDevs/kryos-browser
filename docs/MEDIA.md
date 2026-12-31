# Sound and film

Wanted: `<video>`, `<audio>`, `new Audio()`, Media Source Extensions, so that ordinary sites with films work (news sites, YouTube
as far as it lets us, self-hosted mp4). Not wanted: DRM (EME), WebRTC, recording, WebGL, Web Audio beyond what is said at the end.

## Who does what
- **Page process** (locked, compute only): everything the page sees (`HTMLMediaElement`, `MediaSource`, `SourceBuffer`, `TimeRanges`,
  events, promises), reading the containers (mp4 plain and fragmented, WebM, mp3, adts/aac, wav, ogg if time is left), timing, painting the current picture
  as part of the page (object-fit, poster, controls drawn by us from HTML in a shadow tree with our own CSS).
- **Media process** (new kind 4, one per page process that plays something, started when first needed, ended when nothing plays for 30 s):
  hosts the decoders of Windows (Media Foundation transforms: H.264, HEVC only if there, AAC, MP3, VP9/AV1/Opus where Windows has them).
  They are the one part of this that is not Kryos: they belong to the system like its fonts, and patents for H.264 and AAC are paid by Windows.
  They get data of strangers, so this process has the same lock as a page (`pr_lock`): the DLLs are loaded and the transforms are created
  BEFORE it locks itself, nothing is read from outside before the lock. If a transform cannot be created without rights, say so and
  measure what the least is. Its entry function gets only the rights it needs; it never sees addresses, cookies or files.
- **Host**: starts the processes, moves nothing but handles; plays the sound (WASAPI shared mode or waveOut) from a shared ring;
  knows which tab makes a sound (small loudspeaker in the tab, click mutes); fetches the data like any other fetch (Range requests, cache).

Shared memory rings as in `prc.kry`/`pgproc.kry`. Pictures go from the media process to the page process in shared memory as NV12 or BGRA:
measure which is cheaper; a 1280x720 film with 30 pictures a second has to stay under 25 % of one core outside the decoder, and
nothing may be converted or painted for a film that is not on the screen or in a tab nobody sees (sound goes on).

## Rules for playing
- Without a click of the person only muted films start (`play()` rejects with NotAllowedError otherwise), as in Edge.
- `preload=metadata` reads only what it needs. `loading=lazy` counts for media too.
- The clock is the sound card's when there is sound, else the system's. Late pictures are dropped, never queued.
- `canPlayType`/`isTypeSupported` say yes only to what the machine can really decode (asked once at the start of the media process and kept on disk).

## Proof
- `test/media/check.py`: containers against ffprobe-like expectations made with a Python reader of our own, 500 damaged files;
  WPT `html/semantics/embedded-content/media-elements` and `media-source` counted against a baseline;
  a film made for the test (each picture has its number as black and white fields) shown and read back pixel by pixel through the
  driver (`src/htest.kry`), sound compared as samples before the sound card (the driver has a way to catch the ring; tests make no noise).
- The lock probe (`test/browser/cases/locks.txt`, `test/lock`) covers the new process.
