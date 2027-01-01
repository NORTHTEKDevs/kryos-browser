# Contributing

Kryos Browser is a preview, and it cannot be built with the public Kryos toolchain yet (see "Building" in `README.md`).
Until that changes, bug reports and small fixes to the text are the most useful help.

- Say what you did, what you expected and what happened, with the address of the page if there is one.
- Security problems do not go into issues. See `SECURITY.md`.
- If you change code, keep the style of the files around it: plain words, one short prefix for the functions of each file,
  and `@capabilities(compute)` on everything that reads data from the web.
- A change should keep `sh test/release.sh` at "RELEASE OK". Say what you ran and what it printed.
- No outside libraries. Test suites of others keep their own licence files.
