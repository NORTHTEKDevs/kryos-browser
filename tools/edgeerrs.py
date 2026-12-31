"""edgeerrs.py URL [SECONDS]: the script errors and failed loads Edge reports for a page, to tell the site's own faults from ours."""
import collections, pathlib, sys, time
root = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(root / "test/layout"))
import edge as E
e = E.Edge(1280, 800); seen = collections.Counter(); end = time.time() + (float(sys.argv[2]) if len(sys.argv) > 2 else 15)
plain = e._msg
def msg():
    m = plain(); p = m.get("params", {}); k = m.get("method")
    if k == "Runtime.exceptionThrown":
        d = p["exceptionDetails"]; seen["error " + (d.get("exception", {}).get("description") or d.get("text", ""))[:300].replace("\n", " ") + f" @ {d.get('url', '')[:120]}:{d.get('lineNumber', 0) + 1}:{d.get('columnNumber', 0) + 1}"] += 1
    if k == "Log.entryAdded" and p["entry"]["level"] == "error": seen["log " + p["entry"]["text"][:200] + " " + p["entry"].get("url", "")[:120]] += 1
    if k == "Runtime.consoleAPICalled" and p["type"] == "error": seen["console.error " + " ".join(str(a.get("value", a.get("description", "")))[:200] for a in p["args"]).replace("\n", " ")[:300]] += 1
    return m
e._msg = msg
for x in ("Runtime.enable", "Log.enable", "Page.enable"): e.call(x)
e.call("Page.navigate", url=sys.argv[1])
while time.time() < end: e.call("Runtime.evaluate", expression="1"); time.sleep(.3)
print("title", e.call("Runtime.evaluate", expression="document.title", returnByValue=True)["result"].get("value")); e.close()
for k, n in seen.most_common(40): print(n, k)
