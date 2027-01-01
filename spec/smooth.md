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

## What is next, in the order of what it costs the person in front of it

1. Painting groups (anything with opacity, a transform that is not a plain shift, a filter, a mask): each gets a
   picture of its own that is made new, as large as the part of the window being painted, every time. On apple.com
   that is where nearly all the time goes (a painted piece takes 100 ms and more; memory being fetched and cleared
   is 45 % of the page process). Keep and reuse those pictures; making the numbers faster to make was tried and gives
   nothing, the cost is the fresh memory.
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
