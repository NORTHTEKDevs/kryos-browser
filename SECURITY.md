# Security

Kryos Browser is a preview. Only the newest version gets fixes.

## Reporting a problem

Please do not open a public issue for a security problem.

- Use GitHub's private vulnerability reporting: on the repository page, open **Security**, then **Report a vulnerability**.
- Or write to info@northtek.io.

Say what you did, what happened, and which version you used. If you can, add a page or a file that shows the problem.
You will get an answer when the report has been read. Please give time for a fix before the problem is made public.

## What counts

- **Encryption and certificates** (`src/tls.kry`, `src/cert.kry`): a connection that is accepted although it should not be,
  or anything that lets someone read or change what is sent.
- **The script engine** (`src/j*.kry`) and the Kryos programs in pages (`src/kp*.kry`): a page that gets more rights than it should,
  reads or writes memory it should not, or runs code outside its process.
- **Process isolation** (`src/prc.kry`, the host in `src/h*.kry`): a page process that reaches files, the network or other programs,
  or a page that makes the host act for another site (cookies, addresses, our own pages).
- **Parsers and decoders** of HTML, CSS, pictures, fonts, PDF, SVG, WebAssembly and compressed data: input that stops the whole browser,
  runs without end or uses unlimited memory.
- The installer and, later, updates.

A page that only crashes its own tab is a bug, not a security problem, unless it does more than that.

## Known limits

- Nobody outside has reviewed the encryption or the lock of the page processes yet.
- The installer is not signed.
- There are no automatic updates yet. A new version has to be installed by hand.
