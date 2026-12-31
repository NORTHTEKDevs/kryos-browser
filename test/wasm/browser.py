# A real program in the real browser, no window: llhttp.wasm from a server on this computer,
# compiled from the stream, used by the page and sent to a worker.
#   sh tools/browser.sh ; python -X utf8 test/wasm/browser.py       BROWSER=exe
import functools, http.server, os, pathlib, subprocess, sys, tempfile, threading
here = pathlib.Path(__file__).resolve().parent; root = here.parent.parent
exe = pathlib.Path(os.environ.get("BROWSER", str(root / "out/browser/Kryos Browser.exe")))
class Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm", ".js": "text/javascript"}
    def log_message(self, *a): pass
def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(here / "real")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as d:
        steps = pathlib.Path(d) / "steps"
        steps.write_text(f"go http://127.0.0.1:{server.server_port}/demo.html\nidle 20000\nseek 30000 document.title == 'done'\neval console.log(document.getElementById('log').textContent)\n", encoding="utf8")
        r = subprocess.run([str(exe), "--test", str(steps)], capture_output=True, timeout=120, creationflags=0x4000)
    server.shutdown()
    text = r.stdout.decode("utf8", "replace").replace("\r", "")
    print(text[-2000:])
    want = ["0 200 0 1 0 begin|status=OK", "body=wasm|body=run|complete", "body=hi|complete", "0 0 1 1 1 begin|url=/i?9", "worker: "]
    missing = [w for w in want if w not in text]
    for w in want: print(("FAIL " if w in missing else "ok   ") + w)
    print("ALL GOOD" if not missing else f"{len(missing)} FAILED")
    return 1 if missing else 0
sys.exit(main())
