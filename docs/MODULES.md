# Modules

Made by `python tools/modules.py` from the first comment of each file in `src/`.

## Program and windows

- `agent`: How the browser names itself to sites, the same in requests and in navigator.userAgent.
- `box`: Locked processes. Every site runs in one
- `bwait`: A script waits: a synchronous XMLHttpRequest, alert, confirm, prompt.
- `hframe`: Frames whose content is of another origin, or locked up with sandbox
- `host`: The browser: windows, tabs, page processes and what goes between them.
- `hpages`: The browser's own pages (kryos:...)
- `hres`: Written by tools/uigen.py from res/ui.
- `hstore`: What the browser remembers
- `htest`: Runs the browser without a window, by a list of commands
- `hui`: What surrounds the pages
- `main`: Kryos Browser. Started by the person it is the browser itself
- `pgproc`: The program inside a locked page process
- `prc`: Page processes: how the browser starts one, how it locks itself, and how the two talk.
- `raw`: The only file that touches Windows, files and raw memory.
- `setup`: Putting the browser on the computer and taking it off again, for this person only, so nobody needs to be an administrator.
- `stash`: The HTTP cache (RFC 9111, a private cache).
- `winfonts`: Made by tools/winfonts.py
- `wnd`: The windows of the browser

## Network and encryption

- `aes`: AES-128/256 and GHASH for GCM (FIPS 197, SP 800-38D).
- `brot`: Brotli decoder (RFC 7932).
- `cert`: Certificates: reading them and deciding whether to believe a server.
- `cipher`: AEAD for TLS: ChaCha20-Poly1305 (RFC 8439) and AES-GCM (aes.kry) on raw memory, and X25519 (RFC 7748).
- `consts`: Written by test/crypto/consts.py.
- `cook`: Cookies after RFC 6265bis, and the public suffix list.
- `csp`: Content-Security-Policy
- `hash`: SHA-256, SHA-384, SHA-512, HMAC, HKDF and the TLS 1.2 PRF.
- `hnet`: What pages want from the network, checked and fetched here
- `http`: HTTP messages: building requests, reading answers, pieces, dates, unpacking.
- `hwrite`: Writing a tree back as text
- `mlkem`: SHA-3 and SHAKE (FIPS 202) and ML-KEM-768 (FIPS 203).
- `net`: The browser's network
- `pack`: Packs bytes as deflate does (RFC 1951)
- `sock`: WebSocket connections (RFC 6455), a thread each, apart from the workers that load pages.
- `tls`: TLS 1.3 (RFC 8446) and TLS 1.2 (RFC 5246, ECDHE and AEAD only), client side.
- `url`: Addresses, after the WHATWG URL standard.
- `wccore`: The ciphers of crypto.subtle that the browser's own TLS does not need
- `xpcore`: XPath 1.0: the text of an expression to a tree of small lists.
- `xread`: XML reader with namespaces, for SVG pictures, XHTML pages, DOMParser and XMLHttpRequest.

## HTML, styles, layout

- `csanim`: Transitions and animations
- `csapply`: One longhand declaration into a style being made (st).
- `csapply2`: Longhands with larger values
- `cscomp`: The cascade: which declarations reach an element, custom properties, and the computed style that comes out.
- `cscompose`: The list properties whose longhands are lists of their own
- `cscssom`: The text form for scripts
- `cshints`: Presentational attributes of HTML and SVG as declarations.
- `cshost`: What the browser calls
- `csinit`: The initial style and what in a style refers to other things.
- `csmem`: The style list y as memory
- `csprop`: Longhand values: from tokens to what a style holds.
- `csquery`: querySelector and matches, with compiled selectors kept for the next time.
- `cssel`: Selectors: reading them into y and matching them against elements.
- `cssheet`: Sheets and rules: reading them, the environment's questions (media, supports) and the index the cascade looks rules up in.
- `csshort`: Shorthands: split into longhands.
- `cstab`: The properties: names, kinds, keywords and initial values.
- `cstext`: Values as text, the way Chrome's getComputedStyle writes them.
- `cstok`: CSS Syntax 3 tokens. A token is 3 words
- `csua`: Made from res/ua.css by res/csua.py.
- `csval`: Values: numbers, lengths with all units and the maths functions, colours.
- `dom`: The page as a tree of nodes.
- `field`: What a form field holds
- `font`: Fonts: TrueType and OpenType (CFF, CFF2), variable fonts, colour glyphs, anti-aliased drawing, a glyph store and choosing a face.
- `hblock`: Who follows people from site to site
- `hread`: HTML tokenizer and tree builder (WHATWG).
- `la`: Layout: from nodes with finished styles to a list of boxes, lines and text pieces.
- `labidi`: The Unicode bidirectional algorithm (UAX 9).
- `lablock`: Block layout: widths, heights, margins, floats, replaced boxes, positioned boxes, columns, and the entrance la_layout.
- `laflex`: Flexible boxes (CSS Flexbox level 1).
- `laforeign`: Pages inside drawings
- `lagen`: Box making: from nodes to the box tree.
- `lagrid`: Grids (CSS Grid level 2, without subgrid).
- `laline`: Lines: filling them, placing what is on them (vertical-align, alignment, direction) and writing the line and piece records.
- `laquery`: What other parts ask about the layout.
- `latab`: Made by test/layout/gen_tables.py.
- `latable`: Tables: the automatic and the fixed algorithm, spans, collapsed borders, captions, as Edge lays them out.
- `latext`: Inline layout: the text of a block, broken into lines.
- `shape`: Text shaping: characters to glyphs with advances and offsets.
- `style`: What a style is made of
- `woff`: WOFF and WOFF2 web font files back to a plain font (sfnt).

## Pictures and painting

- `ico`: Windows bitmaps (BMP) and the icon files (ICO, CUR) made of them or of PNG.
- `imgenc`: Writing pictures: PNG and baseline JPEG, from premultiplied 0xAARRGGBB pixels (what canvas.toDataURL and toBlob hand out).
- `jbig`: BigInt. A value is a raw block [head, limbs * 2 + sign, limbs...], limbs of 30 bits, lowest first, no zero limb on top; zero has no limbs and no sign.
- `paint`: The painter: finished styles and boxes become pixels.
- `path`: Vector drawing: paths, filling with exact area coverage, strokes, paints, compositing, blur, shadows and rounded boxes.
- `pict`: Pictures: PNG (with APNG), JPEG, GIF, WebP, BMP and ICO into pixels, animation frame by frame, and resizing.
- `ptbox`: The painter: rectangles, borders, shadows, backgrounds and gradients, all in device pixels of the canvas g / px.
- `ptfilm`: Moving pictures (GIF, animated PNG and WebP).
- `ptform`: The painter: the parts of form controls that are drawn and not styled, and the resize handle and scrollbars.
- `ptgroup`: The painter: boxes drawn apart and put down as one
- `ptimg`: The painter: decoded pictures and the background layers.
- `ptrun`: The painter: carries out the display list on a canvas.
- `pttext`: The painter: letters, their decorations, selection and list markers.
- `svg`: SVG: drawing, geometry and SVG files as pictures.
- `svgfile`: SVG: <image>, SVG files as pictures (their own heap and style list), and the geometry that scripts and hit testing ask for.
- `svgfilter`: SVG and CSS filters on the layer of a group.
- `svgfx`: SVG group effects: opacity and blending, clip paths, masks and filters.
- `svgtext`: SVG text: text, tspan and textPath with per letter positions, anchors and baselines.
- `webp`: WebP: the chunks of the file, lossy pictures (VP8 key frames), lossless ones (VP8L) and the see-through plane (ALPH).

## Script engine

- `jarray`: The script language: Array.
- `jbase`: The script language, part 10
- `jcalc`: Built-in objects for computing
- `jcode`: The script language, part 3
- `jcoll`: The script language: Map, Set, WeakMap, WeakSet, WeakRef, FinalizationRegistry.
- `jdate`: Dates as ECMAScript counts them
- `jdateobj`: Date. The counting is in jdate.kry; here are the script objects, the clock and the local time zone.
- `jgc`: The script language, part 7
- `jgen`: The script language, part 8
- `jhost`: What the page adds to the script engine
- `jintl`: Currencies and the order of texts for Intl.
- `jintld`: What differs between languages.
- `jintldt`: Intl.DateTimeFormat. The choices become a pattern in the letters of the Unicode date patterns (~ stands for a narrow space, 'text' for itself), and the pattern and a moment become parts.
- `jintlduration`: Intl.DurationFormat: how long something took, in words or as a clock.
- `jintllang`: The languages besides en-US.
- `jintlloc`: Language tags, the choice of a locale, and the words of relative times and lists.
- `jintlmore`: Intl.Locale, Intl.DisplayNames and Intl.Segmenter.
- `jintlnum`: Numbers as Intl writes them
- `jintlobj`: The script object Intl
- `jintlreg`: The regional forms of a language
- `jintltz`: Time zones by their IANA names, for Intl and the toLocale functions.
- `jintlunit`: Unit words of the languages most used, from the facts of Unicode CLDR.
- `jiter`: The script language: Iterator, Iterator.from, Iterator.concat and the helpers of Iterator.prototype.
- `jjson`: JSON. Reading walks the letters of the text once and builds objects through the usual forms; writing fills a list of letters.
- `jlex`: The script language, part 1
- `jmod`: Modules: import and export, import(), import.meta.
- `jnum`: Numbers: text and number as ECMAScript says, the integer conversions, and the Math functions.
- `jparse`: The script language, part 2
- `jprop`: The script language, part 5
- `jproxy`: The script language, part 9
- `jre`: Regular expressions of ES2025, with the Annex B forms.
- `jrealm`: Several windows in one script memory.
- `jregexp`: The script language: RegExp.
- `jrun`: The script language, part 6
- `js`: The script engine's memory
- `jsk`: Made by tools/names.py from the names used in the other files.
- `jsort`: The script language: Array.prototype.sort and toSorted.
- `jstring`: The script language: String and everything on String.prototype.
- `jtab`: Made by tools/natives.py from the //js lines in the other files.
- `jtarray`: %TypedArray% and the twelve typed arrays.
- `jtbuffer`: ArrayBuffer, SharedArrayBuffer and DataView.
- `jtcodec`: Atomics (there is one agent only, so every operation is atomic as it is) and the base64 and hex functions of Uint8Array.
- `jtyped`: Bytes in script memory
- `juni`: Made by tools/unicode.py from the Unicode 17.0.0 data files.
- `jval`: The script language, part 4
- `jworld`: The World: the lists everything outside the script memory lives in, and their numbers.
- `jzone`: The computer's time zone as a table for jdate, 1970 to 2500.

## Web interfaces

- `bahead`: Looking ahead. While the reader waits for a script, the rest of the page that is already here is searched for what it will want
- `banim`: Web Animations: element.animate(), KeyframeEffect, Animation, document.timeline, getAnimations().
- `battr`: The web platform for scripts, part 20
- `bbytes`: The web platform for scripts, part 15
- `bcanvas`: <canvas> and the 2D context.
- `bclone`: The web platform for scripts, part 9
- `bcmd`: The web platform for scripts
- `bcookie`: window.cookieStore: the cookies a page may see, asked for with promises, and news when they change.
- `bcrypto`: window.crypto: getRandomValues, randomUUID and crypto.subtle (Web Cryptography API).
- `bcsp`: The web platform for scripts, part 27
- `bcssom`: The web platform for scripts, part 13
- `bctext`: Text for the canvas: the fonts are the ones the window's layout has (VX faces, VF fonts), words are shaped as layout shapes them, at 1000 px, and scaled.
- `bcustom`: The web platform for scripts, part 5
- `bdecl`: setHTMLUnsafe, getHTML, parseHTMLUnsafe, moveBefore, declarative shadow DOM, invoker buttons, Element.part and dialog closedBy.
- `bdnd`: Dragging things of the page, and files that are dropped on it from outside.
- `bedit`: The web platform for scripts
- `bevent`: The web platform for scripts, part 3
- `bfar`: The web platform for scripts, part 26
- `bfetch`: The web platform for scripts, part 16
- `bfont`: The web platform for scripts
- `bform`: The web platform for scripts, part 12
- `bframe`: The web platform for scripts, part 25
- `bhtml`: The web platform for scripts, part 11
- `bidb`: indexedDB as scripts see it.
- `big`: Large numbers: RSA and ECDSA signature checks, and ECDH on P-256 and P-384.
- `bkey`: The web platform for scripts
- `blater`: Pictures and frames with loading=lazy
- `bload`: The web platform for scripts, part 6
- `bmatrix`: DOMMatrix, DOMPoint.matrixTransform and DOMQuad (Geometry Interfaces).
- `bmisc`: Geolocation (always refused), ClipboardItem and Clipboard.write/read, TrustedTypes without enforcement, Highlight and CSS.highlights (kept, not painted), and the fullscreen API.
- `bmod`: Modules of a page: scripts with type=module, import maps, where import() finds things; links that load something early; pages that say after which time another one follows.
- `bmouse`: The web platform for scripts
- `bnode`: The web platform for scripts, part 2
- `bobs`: The web platform for scripts
- `bolder`: Names from older browsers that sites still ask for, and answers of the browser to questions about itself that never change here.
- `bown`: The pages of the browser itself
- `bpage`: The web platform for scripts, part 7
- `bparse`: The web platform for scripts, part 18
- `bpattern`: URLPattern: every part of an address has its own pattern, turned into a regular expression.
- `bperf`: performance: marks and measures, how long the page and everything it loaded took, and observers of all that.
- `bsmil`: Animations written into SVG
- `bsock`: The web platform for scripts
- `bstream`: The web platform for scripts, part 17
- `bstyle`: The web platform for scripts, part 10
- `bsvg`: The SVG document interfaces
- `bsys`: Small services of a page
- `btab`: Made by tools/webgen.py from res/webidl.json and the //web lines.
- `burl`: The web platform for scripts, part 14
- `bview`: The page as it is seen, for scripts and for the host
- `bwatch`: The web platform for scripts, part 4
- `bweb`: The web platform for scripts, part 1
- `bwin`: The web platform for scripts, part 8
- `bwork`: The web platform for scripts, part 27
- `bxfer`: The web platform for scripts
- `bxpath`: document.evaluate, XPathEvaluator, XPathExpression, XPathResult

## Other

- `encode`: Character encodings of the WHATWG Encoding Standard
- `h2`: HTTP/2 (RFC 9113): one connection, as a machine that takes the bytes that came and gives the bytes to send and what happened.
- `h2_hpack`: HPACK (RFC 7541): how HTTP/2 packs header lines.
- `h2_net`: HTTP/2 on the wire: a network thread whose connection agreed on h2 stays with that site and carries all requests to it at once.
- `hidb`: indexedDB, the side of the browser process.
- `jintldat1`: en-GB, de, fr, es, it, pt, pt-PT, nl.
- `jintldat2`: sv, da, nb, fi, pl, cs, sk, hu.
- `jintldat3`: ro, el, tr, ru, uk, bg, hr, sr, sl, et, lv, lt.
- `jintldat4`: he, ar, fa, hi, bn, th, vi, id, ms, ja, ko, zh, zh-Hant.
- `jintldat5`: Catalan, Basque and Galician
- `kpc`: Kryos programs in pages, part 3
- `kpfacts`: Kryos programs in pages, part 2
- `kpread`: Kryos programs in pages (docs/KRYOS-PAGES.md), part 1
- `kprun`: Kryos programs in pages, part 4
- `kpweb`: Kryos programs in pages, part 5
