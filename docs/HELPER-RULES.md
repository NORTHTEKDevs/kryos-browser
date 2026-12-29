# Rules for every helper working on Kryos Browser

Kryos Browser is a web browser written entirely in Kryos, no libraries. Read first: `spec/1.0.md` (what 1.0 is),
`docs/KRYOS-NOTES.md` (language traps, speeds, rules). More language detail: `~/kryos-tools/kr/stdlib/*.kry` and existing `src/*.kry`.

- Project: `C:/Users/Kristian/kryos-browser`. Several helpers work in it at the same time. Change ONLY the files your task names.
  If another file needs a change, write it in your report with the exact lines.
- Work and build in your own copy, never in the project folder itself: make a private folder under
  `C:/Users/Kristian/kryos-tools/work/<your part>/` with `kryos.toml` + `src/`, build with `sh ~/kryos-browser/kb.sh <folder> <out.exe>`.
  Do not run `sh kb.sh` without arguments and do not run `test/all.sh`; others would collide with it.
- Never touch `~/kryos-lang`, `~/knet`, `~/frostos`, FrostOS services, other people's windows. No git commands. Install nothing.
  Delete only things you made.
- Parsers and decoders carry `@capabilities(compute)` on their entrance so the compiler proves they cannot reach anything.
- Input comes from hostile strangers. Broken input must give an error value or a partial result, never a stop of the program,
  never an endless loop, never unlimited memory. Test this with hundreds of damaged inputs (cut off, flipped bytes, huge lengths).
- Correctness is judged against something independent: published vectors, conformance suites, or another implementation in Python
  (allowed in tests only). Download test suites into `test/<part>/...` in their own folder and keep their licence file. Under 15 MB each.
- Tests: `test/<part>/check.py`, using `test/kb.py` to build; parallel, clearly under one minute, output `ok`/`FAIL` lines and at the end
  `ALL GOOD` or `n FAILED` with matching exit code. Nothing appears on screen, no focus taken.
- Speed counts. Measure release builds, look for the hot loop, state numbers in the report.
- Work until it is finished and green, not until it is plausible. If something cannot be done, say so plainly.
- Final report (short): files, public functions with one line each, what the last test run printed (copied), measured speeds,
  what is NOT covered, changes needed in other files.
