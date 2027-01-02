# How the real sites look and feel

The owner used 1.0.2 and said (2027-01-01): "the websites feel glitchy and laggy and some things don't work on
certain websites, loading certain fonts and art. Its pretty cool to see but its not ready yet and doesn't provide a
smooth user experience". RELEASE OK did not see that: the check of the real sites asks whether a site opens and
shows its text, and scrolling was measured on one saved article served from this computer.

## What measures it now

`python test/browser/look.py [--edge] [--proof] [site ...]` opens every site of `spec/sites.txt` and says for each:
how many of its pictures and fonts arrived, which scripts ended with an error, how long until the page is idle, how
many pictures a second scrolling gives (Edge: 60), which single steps take a tenth of a second or more. `--edge`
puts Edge's picture of the same address beside ours (`out/look/<name>.png`). `--proof` makes the page process
compare, while it scrolls, every picture that kept something with one made from nothing, and every kept list of
what to paint with one made again.

`python tools/profpage.py <exe> <steps> [seconds]` says in which functions the page processes spend their time
between the lines PROF-START and PROF-END of a test run.

## What 1.0.2 does (2027-01-01, 47 sites)

- Scrolling at 55 pictures a second or more on 24 sites; under 30, or too busy to count, on 17: NPR 7, Allrecipes 7,
  Microsoft 8, The Verge 12, archive.org 12, Apple 14, NASA 15, Wikipedia 16, ADN 18, Vercel 18, example.com 24,
  BBC 26; no number at all on AP News, eBay, ESPN, IMDb, muni.org.
- Single steps of a second and more: AP News 7.2 s, eBay 3.0 s, Allrecipes 1.9 s, Stripe's docs 1.9 s, NPR 1.7 s,
  YouTube 1.5 s, Microsoft 1.4 s, The Verge 1.2 s, Craigslist 1.0 s.
- Scripts that end with an error: AP News 8, Microsoft 4 (`disconnect` of something that is not there), NASA 3
  (`jQuery is not defined`: a script before it did not run), Allrecipes 1.
- Pictures: the `<img>` of the first two screens arrive nearly everywhere. Video is not in 1.0: where a site shows
  a film as its main picture (Apple, NASA, The Guardian, AP News) there is nothing.
- While scrolling, parts of the window are painted differently from a picture made from nothing (`--proof`): on
  apple.com about 600 x 250 px, on bing.com small icons (in about two runs of three), on wordpress.org five rows at
  the top. Faults 1.0.2 has and nobody had looked for; what they were is under "What was mended".
- The window follows Windows' dark setting; the test runs show the light form. The pictures beside Edge's are only
  comparable on sites that have one form.

## What was mended

1. **The list of what to paint is kept while the page scrolls** (2027-01-01). Every step of scrolling made the list
   for the whole page again: on Wikipedia 24 of the 37 ms a picture took. Now it is made again only when something
   changed, or when a sticky box is no longer where the list has it; a sticky box that the window holds in place is
   painted like a fixed one, so the list stays right under it. Measured several times since, with nothing else
   running: Wikipedia 16 -> 42 to 47 pictures a second, example.com 24 -> 60 to 64, python.org's docs 46 -> 62 to
   64, Gutenberg 38 -> 47 to 54. That is the gain: long pages of text. The first run after this change also showed
   Allrecipes at 61 instead of 7 and AP News at 62 instead of nothing; both were one lucky load (see "How far the
   numbers can be trusted"), and the count of sites at 55 or more is 24 as it was.
2. **What is made smaller fits together after scrolling** (2027-01-01). A box with a transform is painted into a
   picture of its own and put down through the matrix; when it comes out much smaller (1.5 times and more: scaled
   icons, a strip of pictures of which a part shows) a smaller copy is made first. That copy was fitted to the part
   being painted, so a part painted by scrolling had another rounding than the whole, and the edges of such icons
   changed and stayed wrong until something else painted them again (bing.com, in two runs of three). Now the copy is
   smaller by a number that hangs on the matrix alone (halves of pixels: 1.5, 2, 2.5 ...) on a grid that hangs on the
   box. Check: `cases/scrolled` (fails on 1.0.2 with thousands of pixels).
3. **A film inside a group is painted again where it shows** (2027-01-01). A `<video>` inside something see-through,
   turned or made smaller remembered its place inside the group's picture, not in the window. When its next picture
   came, the wrong part of the window was painted again (often all of it), the film itself was not, and since it was
   never painted the page asked for a new picture for ever: such a page never came to rest. apple.com's first
   picture is such a film. Check: `cases/filmgroup` (on 1.0.2 the page is still busy after 15 s).
4. **A background that stays put in the window** (`background-attachment: fixed`) was moved along with the page and
   only the new strip was painted (wordpress.org's bar of signs; any page with a picture that stands still behind
   its text). Now a box with such a background is painted again with every step, and when the page itself has one,
   the whole window. Checks: `cases/held`, and the right column of `cases/scrolled`.

After 2 to 4 the proof is clean on all 47 sites (before: apple.com, wordpress.org, bing.com), the painter's
pictures are as near to Edge's as before (`test/paint/check.py`, 21 pages), and scrolling is as fast as with 1
alone (measured in turns, below).

### How far the numbers can be trusted

- **Nothing else may run.** A run over all 47 sites made while a little other work ran on this computer (reading
  files, a search through a repository) showed Wikipedia at 29 instead of 45 and 21 sites at 55 or more instead
  of 24. It does not count.
- **Sites with advertisements are another page at every load.** Allrecipes gave 7, 61, 7, 7, 7, 6 and 8 pictures a
  second over the day, BBC between 3 and 48, AP News once 62 and otherwise too busy to count. One run says
  nothing about such a site. Two builds are compared in turns, twice: build A, build B, A, B.
- In turns, the build with 1 alone against the build with 1 to 4: example.com 62 and 64 against 64 and 64,
  Wikipedia 44 and 45 against 42 and 46, python.org's docs 62 and 64 against 64 and 62, Gutenberg 47 and 50
  against 50 and 52; BBC 24 and 48 against 36 and 30, Allrecipes 7 and 7 against 7 and 6, AP News and The Verge
  too busy to count with both. No difference.
- The run over all 47 sites alone, with 1 to 4: 24 sites at 55 pictures a second or more, 16 under 30 or too busy
  to count (1.0.2: 24 and 17). Still slow, as in 1.0.2: NPR 4, eBay 4, ESPN 3, Allrecipes 8, Anchorage 10,
  archive.org 11, Apple 12, Vercel 13, Microsoft 14, ADN 19; no number on AP News, The Verge, NASA, IMDb. So the
  mends made long pages of text smooth and made pages right that were wrong; the heavy sites feel as they did.
  That is what "What is next" is for.

Seen on the way and not mended: the case `daily3` (a performance observer has 30 ms to be told of a mark) fails
when it starts together with `daily` and `daily2`, with 1.0.2 as well, and passes alone.

The proof now says what the list has where the picture is wrong (`there:` lines); that is how 2 to 4 were found.
It leaves out where a film plays, because a film's pictures are written by another process and the two paintings can
see different ones (that, and 3, was the "fault of the painter" on apple.com).

5. **A page with a moving picture and a frame further down no longer ends** (2027-01-01). When the next picture of
   a GIF was due, every window inside the page was asked for its painter, and a frame that was laid out but had
   never been painted has none: "index out of bounds", and the page process was gone. theverge.com went blank
   that way while it was scrolled (which is why it never gave a number), and so does any page with an animated
   picture and a frame below the window. Check: `cases/filmframe` (fails on 1.0.2). `look.py` did not see page
   processes that ended; it reports them now, in every mode, as a fault.

6. **The memory of group pictures is kept** (2027-01-01). Everything with opacity, a transform, a filter or a
   mask is painted into a picture of its own. Its canvas state and its pixels were fetched new and cleared for
   every group at every paint; now one pair is kept for every depth of groups inside groups (`pt_room`,
   `pa_again`), and a turned group is no longer copied once more before it is put down.
7. **A box shadow is worked out once per kind of box** (2027-01-01). Its mask and its blur were worked out for
   every box with a shadow at every paint. Now they are kept (`pa_shadekept`), and one kept shadow serves boxes of
   every size: along a straight edge, further from the corners than the blur reaches, every column of a shadow is
   the same, so those columns and rows are taken out of what is kept. The pictures differ from before by at most
   2 of 255 (a wide blur is worked out on cells, which now begin at the shadow and not at the part painted).
   Check: `cases/shadows` (every kind of shadow, scrolled, each step compared with a whole painting).
8. **What stays put and is turned is painted again where it shows** (2027-01-01). A fixed thing with a transform
   was painted again at the place of its own box, and a rim of what had scrolled past stayed around it
   (theverge.com, found by the proof once the page no longer ended). Check: `cases/fixedturn` (more than 20 000
   wrong pixels on 1.0.2).
9. **A film's reader is no longer copied with every piece fed to it** (`mv_feedtrack`, 4 to 5 % of the page
   process while a film plays).

What 6 to 9 give, measured in turns against the build before them, with nothing else running:

| | before | after |
|---|---|---|
| `pages/groups.html` (cards with shadows, each see-through, turned, filtered or masked) | 36 and 42 pictures a second, 2.8 s of painting in 3 s | 58 and 58, 1.3 s |
| `pages/shadows.html` | 58 and 57, 1.1 s of painting | 62 and 62, 0.1 s |
| theverge.com | 14 and 13 | 26 and 22 |
| apple.com | 11 and 12 | 20 and 15 |
| microsoft.com | 12 | 13 (one paint of a second in it: a picture read while painting) |
| ESPN | 2 to 4 | 4 (scripts) |

10. **Gradients are painted the short way** (2027-01-01). A gradient background went through the same steps as
    any shape: its edges worked out and summed for every pixel, a function called for every pixel to find the
    colour, another to mix it in. Now a rectangle on whole pixels has no edges to work out (`pa_box_paint`); a
    line along which a linear gradient does not change is one colour and painted as one (everything that goes
    up or down), lines that are all alike are worked out once (everything that goes across), a radial
    gradient stops working anything out beyond its outer circle, and the colour and the mixing are written
    into the loops. Between two edges of any shape the coverage is no longer worked out for cells that hold
    nothing (`pa_sum`: rounded boxes, clip shapes). And the canvas, which has no corners, no longer gets a clip
    shape the size of the window for every layer of the root's background (negative "cuts" made radii out of
    nothing wherever the window reached past the root's box). The pictures are the same pixel for pixel
    (`pages/gradients.html` at two places, the start page and the settings page in both looks), and the
    painter is as near to Edge as before (`test/paint/check.py`).

    | in turns, nothing else running | before | after |
    |---|---|---|
    | `pages/gradients.html` (seven gradients over the whole window that stay put, 1280 x 713) | 9.7 and 10.7 pictures a second, 108 ms a paint | 41.7 and 44.3, 28 ms |
    | the start page, first paint (1000 x 613) | 102 ms light, 74 ms dark | 69 ms, 50 ms |

    Edge paints such a page with the graphics card at 60. 28 ms for seven layers is 4 ms a layer of 900 000
    pixels; what is left is the colours themselves (8 bytes a pixel, a bounds check per read).

11. **No painting waits for a picture any more** (2027-01-01, first half). A photograph takes 50 to 300 ms to read
    from its file and up to 50 to fit to its box, and the painting that first showed it did both: the page stood
    still for that long whenever a picture came into the window. Now the painter of a page asks for a large
    picture (12 KB of file and more) and goes on without it (`pi_get`, `pi_ask`); the page reads one at a time
    when nothing else is due (`pg_reads`, `pi_work`), not while the wheel turns, and what shows the picture is
    painted then. A picture that is there but not fitted yet is drawn the quick way first. What lies within a
    window and a half above and below the window is asked for ahead (`pt_ahead`), so a page scrolled at reading
    speed has its pictures before they are seen. The browser is told while a page still reads (message 72), so
    the checks wait for it. Frames inside a page, the bar and films read as before.

    On the way, copies of whole pictures went: the language copies a list that is handed on through a state or
    stored into another list, and a photograph is 30 MB as a list. The colours were changed through a function
    that copied the picture, the JPEG reader took its pixels out of its state (a copy), the picture was copied
    into the painter's list (now its memory is taken over, `pr_swap`), and the pattern painter copied the whole
    picture for every drawing that is not fitted (`pa_pattern`, also behind canvas `drawImage`).

    | | before | after |
    |---|---|---|
    | `pages/pictures.html` (twelve photographs of 1 to 4 million pixels), scrolled 3 s: time in paintings | 1.9 to 2.4 s | 0.3 to 0.4 s |
    | the same: pictures a second | 19 to 25 | 28 |
    | reading a JPEG of 4 million pixels (in turns, least of six) | 223 ms | 179 ms |
    | a progressive one | 300 ms | 242 ms |

    The pictures of the page are the same pixel for pixel once it is at rest (three places).

    **Second half (2027-01-01): a picture process beside the page** (`pkproc.kry`, started by the browser like
    the media process: `hpics.kry`; locked like a page before a byte of a picture reaches it). The page puts the
    bytes of a file into memory the two share, the process reads it and fits it, and the page takes only the
    pixels at the size it draws (`pg_pkturn`, `pi_next`, `pi_answer`). The picture at its own size stays with
    the process: the page knows its width and height and asks for pixels at a size when a painting wants them
    (a picture drawn as large as it is comes over whole). If the browser gives no process, or it ends, the page
    reads by itself as in the first half.

    | `pages/pictures.html` scrolled for 3 s, in turns | pictures a second | in paintings |
    |---|---|---|
    | 1.0.3 as installed (reads inside the painting) | 19 to 28 | 1.9 to 2.4 s |
    | first half (reads in the page, between paintings) | 25 | 0.3 s |
    | with the picture process | 52 and 59 | 0.2 s |

    Checks: `cases/pictures` (stretched, cut to fit, and a background that covers: each there and fine when the
    page rests), all browser cases, paint, pict and pure checks. Seen on the way: `idle` of the test driver
    does not wait for a picture that is still being fetched after the page has loaded (a background is fetched
    when it is first painted); and 1.0.3 itself could be caught by `idle` in the middle of a painting that
    took longer than a quarter of a second, which is how two comparisons of pictures first looked wrong.

    Not done: frames inside a page, the bar and films still read in their own process; a picture of the
    process's memory is 48 MB of address room for every page that shows large pictures; the pixels a page
    keeps are still 8 bytes each.

12. **Rounded boxes, turned groups, message texts** (2027-01-02).
    - A box with round corners (a card, a picture cut to round corners, a button) had its edges worked out and
      summed over its whole area, as a filling and as a clip shape. Now only the two bands with the corners are
      worked out; the lines between them are a plain rectangle (`pa_between`, `pa_fill_round`, `pa_clip_round`).
    - A picture drawn through a matrix (every group that is turned or made smaller, every picture not on
      whole pixels) was copied whole twice for each drawing: as a picture with a name of its own, and again
      inside the paint. Now its pixels are handed on beside the paint (`pa_imagefill`, `pa_fillpic`).
    - The texts of messages from the browser (addresses, headers, cookies with every answer) were built one
      letter at a time, a text of its own for each; now in one piece of memory (`ms_text`): 4 to 6 % of the page
      process on ESPN and NPR.
    - Seen once in some forty visits of a long Wikipedia article, with the build installed on 2027-01-01: the
      page process ended by itself (code 98). Not reproduced in 36 further visits, and its message was not
      kept. One way it can happen was found by reading and closed: between two paintings the page looks ahead
      for pictures through the list of what to paint, which names boxes by their place in the layout it was
      made from, and a script can have the page laid out again before the next painting. The list is now only
      looked through while nothing has changed what is shown (`pg_ahead`). Whether that was the fault is not
      known; `look.py` now keeps the message of a page that dies. `cases/aheadlist` does what was described and
      passes, also with the build before, so it proves nothing about the fault.

    | in turns | before | after |
    |---|---|---|
    | `pages/rounded.html` (60 cards with round corners, clipped pictures, buttons): in paintings of 3 s | 991 and 1065 ms | 807 and 904 ms |
    | `pages/groups.html` (cards that are see-through, turned, filtered, masked) | 53 and 53 pictures a second, 1.5 s in paintings | 63 and 61, 0.8 s |

    The pictures are the same pixel for pixel. **The large sites did not move**: in turns, eBay 15 and 3 against 6
    and 2 pictures a second, ESPN 9 and 2 against 2 and 2, NPR 4 and 5 against 4 and 4, apple.com 22 and 26
    against 21 and 23, microsoft.com 42 and 43 against 42 and 38, The Verge 35 and 34 against 34 and 34,
    Wikipedia 33 against 38 and 38. What holds eBay, ESPN and NPR is not painting (below).

13. **Scripts: the check after every call, and styles set by scripts** (2027-01-02).
    - In the runtime (not in the browser; `compiler/rt/src/rtthr.kry` of the toolchain, commit 909fde9d on
      `laptop-wip`): every call that can throw is followed by a check whether something was thrown, and that
      check looked up the thread's own place each time: 10 % of eBay's page process plus 5 % in the check itself.
      Now the runtime counts the threads that have an error thrown and not taken; while that is 0 the check is
      one read. The runtime's own checks against the Rust runtime pass with three seeds.
    - `element.style.x = value` tried every value out on a style built anew from 269 numbers pushed one by one.
      Now that style is kept and made fresh in place, and what was asked before is remembered.

    `pages/scripts.html` measures what scripts of large sites do, each for a fixed amount of work (least of
    three runs, `~/kryos-tools/work/look/bench.py`), in ms:

    | | before | after |
    |---|---|---|
    | 1.5 million calls | 58 | 57 |
    | a million property reads and writes | 63 | 75 (varies) |
    | arrays | 92 | 86 |
    | objects made and copied, 200 000 | 251 | 207 to 245 |
    | a style set on 30 000 elements | 428 | 267 |
    | a style that moves (another value every time), 30 000 | 1269 | 1011 |
    | a height set and a place asked, 900 times on 3000 rows | 1785 | 1767 |

    That table is the honest state of the engine. A call costs about 37 ns, a style set from a script 9 to 33
    µs, a layout that a script forces on 3000 rows 2 ms. Chromium is ten to a hundred times faster at each.
    These three, not painting, are what keeps eBay, ESPN and NPR at 2 to 6 pictures a second while they scroll.

## Where the time goes on the slow sites

Measured 2027-01-01 with `tools/profpage.py` (it now says who called the runtime's memory and list functions, and
where a process was last seen when it ends while watched) and `~/kryos-tools/work/look/agg.py` (which steps take
the time while a site is scrolled for three seconds).

On every slow site it is painting. What differs is why:

- **apple.com**: every step of scrolling paints the whole window (47 of 47 steps: the page changes large things
  with every step), 58 ms each. 46 % of the page process is memory and lists of the runtime: a new canvas state
  and new pixels for every group at every paint (`pa_new` 14 %, `pa_layer` 11 %, both called by `pt_group`),
  the picture copied to the window (5 %), the film reader's whole state copied with every piece fed to it
  (`mv_feedtrack`, 3.7 %), the pixels of a turned group copied once more (2 %).
- **microsoft.com**: the pieces painted are small (a strip of 60 rows, a box of 284 x 257), yet one paint takes up
  to 970 ms. Pictures are read from their files inside the paint that first shows them: reading WebP 14 %,
  colours 4 %, keeping the picture (one more copy) 4.5 %, fitting it 3 %. And box shadows are worked out anew for
  every paint: a mask and a blur for every box that has one, about 15 to 20 %.
- **ESPN, The Verge**: the same two, shadows and pictures read while painting.
- **Measured again 2027-01-02** (`~/kryos-tools/work/look/profsite.py`, page process while scrolled): eBay: the
  script engine's loop 13 to 28 %, memory of the runtime 29 %, finding a property 6 %, the runtime's look for
  the thread's own memory at every allocation 4 to 9 % (`rt_tls`, in the runtime, not in the browser). NPR: the
  loop 11 %, lists of nodes 5 %, finding by id 2.5 %. ESPN: clip shapes 14 % (mended, 12), memory 31 %.
- **NPR, eBay, Allrecipes, BBC**: scripts. Timers and tasks of the page take a third to a half of the three
  seconds (one script of 1.9 s on eBay), and NPR works out styles 43 times in them.
- Everywhere: a pixel is a whole number of 8 bytes in a list, so every picture and every group is twice the
  memory it needs, cleared and copied at that size.

## What is next, in the order of what it costs the person in front of it

1. The painter, by what the profile says (above). Done: a (group memory kept), b (shadows kept), d (film reader).
   Open:
   c. pictures read from their files before the paint that shows them, on another thread, so that no step of
      scrolling waits for a picture. This is now the largest single stall: up to a second on microsoft.com when
      a large picture comes into the window;
   e. four bytes a pixel instead of eight (large: every function of the painter);
   f. apple.com still paints the whole window with every step of scrolling (the page changes large groups
      with every step): the groups' finished pictures could be kept and only put down again when nothing
      inside them changed.
2. `styles WRONG` on youtube.com under `--proof`, once in 47 sites: the check of src/csmem.kry found, when styles
   were freed, a word in something that stays that is the place of something that went. That word may be a plain
   number that happens to be such a place (the check cannot always tell); not looked into yet. Related and not seen
   so far: the painter compares two lists by the numbers of styles, and after styles were freed a number can mean
   another style (layout knows this, LV_SWEPT; the painter does not).
3. Pages whose scripts change styles with every step of scrolling (NPR: styles worked out 44 times in 3 s, 14 ms
   each; timers 20 ms each): what a small change costs in styles and layout.
4. Long scripts (eBay 3 s, NPR 1.7 s for one file of 470 000 letters): the speed of the script engine.
5. The script errors, one by one: each is something a site expects and we do not have or do differently.
6. Then `look` becomes a check of the release run, with numbers the owner agrees to.
