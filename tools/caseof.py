"""caseof.py NAME [WAIT]: writes test/browser/cases/NAME.txt from what Edge puts into #o of test/browser/pages/NAME.html (server on port 8156)."""
import pathlib, sys, time
root = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(root / "test/layout"))
import edge as E
name = sys.argv[1]; e = E.Edge(800, 600); e.call("Page.navigate", url=f"http://localhost:8156/{name}.html"); time.sleep(float(sys.argv[2]) if len(sys.argv) > 2 else 3)
lines = str(e.eval("o.textContent")).split("\n"); e.close()
out = [f"# answers of Edge (tools/caseof.py {name})", "window 800 687", f"go http://localhost:$P/{name}.html", ("seek 8000 window.done" if "window.done" in open(f"test/browser/pages/{name}.html",encoding="utf8").read() else "until done"), "eval o.textContent", "= console = " + lines[0]] + ["= " + l for l in lines[1:]]
(root / f"test/browser/cases/{name}.txt").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n"); print(len(lines), "lines")
