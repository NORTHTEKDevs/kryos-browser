# Canvas checks the web platform tests do not make: the PNG and JPEG it writes
# (read back by Python), speed, and hostile calls. Needs out/page/page.exe
# (sh test/page/build.sh). Nothing on screen.
#   python -X utf8 test/canvas/check.py
import base64, io, pathlib, re, subprocess, sys, zlib
from PIL import Image

root = pathlib.Path(__file__).resolve().parent.parent.parent
exe = root / "out/page/page.exe"
out = root / "out/canvas"
out.mkdir(parents=True, exist_ok=True)
failed = 0

def say(good, text):
    global failed
    failed += not good
    print(("ok   " if good else "FAIL ") + text)

def run(name, script, ms=20000):
    (out / name).write_text("<!doctype html>\n<meta charset=utf-8>\n<body><script>\n" + script + "\nconsole.log('@done')\n</script>\n", encoding="utf8", newline="\n")
    try:
        r = subprocess.run([str(exe), f"http://web-platform.test:8000/{name}", str(ms), str(out)], capture_output=True, timeout=ms / 1000 + 10, creationflags=0x4000)
    except subprocess.TimeoutExpired:
        return {}, "hangs"
    text = r.stdout.decode("utf8", "replace").replace("\r", "")
    got = dict(re.findall(r"^=(\w+) (.*)$", text, re.M))
    state = f"stopped {r.returncode} {r.stderr.decode('utf8', 'replace')[:300]}" if r.returncode else "" if "@done" in text else "did not finish: " + text[-300:]
    return got, state

PICTURE = """
var c = document.createElement('canvas'); c.width = 97; c.height = 61; var g = c.getContext('2d');
var lg = g.createLinearGradient(0, 0, 97, 61); lg.addColorStop(0, '#f00'); lg.addColorStop(1, '#00f');
g.fillStyle = lg; g.fillRect(0, 0, 97, 61);
g.fillStyle = 'rgba(0,200,0,0.5)'; g.beginPath(); g.arc(48, 30, 25, 0, 7); g.fill();
g.clearRect(0, 0, 10, 10);
var d = g.getImageData(0, 0, 97, 61).data; var t = '';
for (var i = 0; i < d.length; i++) t += String.fromCharCode(d[i]);
console.log('=raw ' + btoa(t));
console.log('=png ' + c.toDataURL());
console.log('=jpg ' + c.toDataURL('image/jpeg', 0.92));
console.log('=low ' + c.toDataURL('image/jpeg', 0.2));
"""

def data(url, kind):
    head = f"data:{kind};base64,"
    return base64.b64decode(url[len(head):]) if url.startswith(head) else b""

got, state = run("picture.html", PICTURE)
say(not state and {"raw", "png", "jpg", "low"} <= got.keys(), "picture page " + state)
if not failed:
    raw = base64.b64decode(got["raw"])
    png = data(got["png"], "image/png")
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    worst = max(abs(a - b) for a, b in zip(im.tobytes(), raw))
    say(im.size == (97, 61) and worst <= 1, f"PNG read back: {len(png)} bytes for {97 * 61 * 4}, worst difference {worst}")
    for key, most in (("jpg", 4.0), ("low", 12.0)):
        jpg = data(got[key], "image/jpeg")
        im = Image.open(io.BytesIO(jpg)).convert("RGB").tobytes()
        diff, n = 0, 0
        for p in range(97 * 61):
            a = raw[p * 4 + 3] / 255
            for k in range(3):
                diff += abs(im[p * 3 + k] - raw[p * 4 + k] * a)
                n += 1
        say(diff / n <= most, f"JPEG {key}: {len(jpg)} bytes, mean difference {diff / n:.2f} (at most {most})")

SPEED = """
var c = document.createElement('canvas'); c.width = 800; c.height = 600; var g = c.getContext('2d');
function time(name, rounds, f) {
  var best = 1e9;
  for (var r = 0; r < rounds; r++) { var t = performance.now(); f(); best = Math.min(best, performance.now() - t); }
  console.log('=' + name + ' ' + best.toFixed(2));
}
time('rects', 5, function() { for (var i = 0; i < 10000; i++) g.fillRect(i % 790, (i * 7) % 590, 8, 8); });
time('colours', 5, function() { for (var i = 0; i < 10000; i++) { g.fillStyle = (i & 1) ? '#f00' : '#0f0'; g.fillRect(i % 790, (i * 7) % 590, 8, 8); } });
time('arcs', 3, function() { for (var i = 0; i < 1000; i++) { g.beginPath(); g.arc(i % 790, (i * 7) % 590, 6, 0, 6.29); g.fill(); } });
time('lines', 3, function() { g.beginPath(); for (var i = 0; i < 1000; i++) g.lineTo(i % 790, (i * 37) % 590); g.stroke(); });
time('texts', 3, function() { g.font = '14px sans-serif'; for (var i = 0; i < 500; i++) g.fillText('Hello world ' + i, i % 700, 20 + (i * 7) % 560); });
var small = document.createElement('canvas'); small.width = 32; small.height = 32;
small.getContext('2d').fillRect(0, 0, 32, 32);
time('images', 3, function() { for (var i = 0; i < 2000; i++) g.drawImage(small, i % 760, (i * 7) % 560); });
time('full', 3, function() { g.fillRect(0, 0, 800, 600); g.getImageData(0, 0, 800, 600); });
"""

got, state = run("speed.html", SPEED, 60000)
say(not state, "speed page " + state)
for key, limit, what in (("rects", 10, "10000 fillRect"), ("colours", 40, "10000 fillRect changing colour"), ("arcs", 100, "1000 filled circles"),
                         ("lines", 200, "1000 line stroke"), ("texts", 200, "500 fillText"), ("images", 100, "2000 drawImage 32x32"), ("full", 100, "800x600 fill and read")):
    if key in got:
        say(float(got[key]) <= limit, f"{what}: {got[key]} ms (at most {limit})")

HOSTILE = """
var bad = [NaN, Infinity, -Infinity, 1e308, -1e308, 1e-308, 0, -0, -1, 1e9, -1e9, 4294967296, undefined, null, '', 'x', '12px', {}, [], true, function() {}];
function pick(i) { return bad[((i % bad.length) + bad.length) % bad.length]; }
var c = document.createElement('canvas'); c.width = 64; c.height = 64; var g = c.getContext('2d');
var names = [];
for (var k in g) if (typeof g[k] == 'function') names.push(k);
var seed = 7; function next() { seed = (seed * 1103515245 + 12345) % 2147483648; return seed >> 8; }
var calls = 0, thrown = 0;
for (var i = 0; i < 6000; i++) {
  var name = names[next() % names.length]; var a = [];
  var count = next() % 9;
  for (var j = 0; j < count; j++) a.push(next() % 3 ? pick(next()) : next() % 100);
  try { g[name].apply(g, a); calls++; } catch (e) { thrown++; }
  if (i % 17 == 0) {
    var keys = ['lineWidth', 'miterLimit', 'globalAlpha', 'shadowBlur', 'shadowOffsetX', 'font', 'filter', 'fillStyle', 'strokeStyle', 'lineDashOffset', 'letterSpacing', 'wordSpacing', 'shadowColor'];
    try { g[keys[next() % keys.length]] = next() % 2 ? pick(next()) : next() % 1000; } catch (e) { thrown++; }
  }
}
console.log('=calls ' + (calls + thrown));
g.reset();
['url(#a)', 'blur(1e30px)', 'blur(' + '9'.repeat(400) + 'px)', 'drop-shadow(1px 1px 1e9px red)', 'blur('.repeat(3000)].forEach(function(f) { g.filter = f; g.fillRect(0, 0, 4, 4); });
['1e999px serif', '10px ' + 'a,'.repeat(20000) + 'b', '"' + 'x'.repeat(100000), 'bold '.repeat(5000)].forEach(function(f) { g.font = f; g.fillText('x', 1, 1); });
g.filter = 'none';
g.font = '20px serif'; g.fillText('y'.repeat(100000), 0, 20); g.measureText('z '.repeat(50000));
var p = new Path2D('M0 0 ' + 'L 1e30 -1e30 '.repeat(20000) + 'A 1 1 0 0 1 5 5 garbage'); g.fill(p); g.stroke(p);
g.setLineDash([1e-30, 1e-30]); g.beginPath(); g.moveTo(0, 0); g.lineTo(1e9, 1e9); g.stroke();
g.setLineDash(new Array(10000).fill(1)); g.stroke();
for (var i = 0; i < 100000; i++) g.save();
for (var i = 0; i < 100001; i++) g.restore();
for (var i = 0; i < 200000; i++) g.lineTo(i % 60, i % 50);
g.fill();
var made = 0;
try { for (var i = 0; i < 2000; i++) { var d = document.createElement('canvas'); d.width = 4000; d.height = 4000; d.getContext('2d').fillRect(0, 0, 1, 1); made++; } } catch (e) {}
console.log('=big ' + made);
[[1e9, 1e9], [65536, 65536], [-1, 5], [0, 0]].forEach(function(s) { var d = document.createElement('canvas'); d.width = s[0]; d.height = s[1]; var x = d.getContext('2d'); if (x) { x.fillRect(0, 0, 10, 10); try { x.getImageData(0, 0, 1, 1); } catch (e) {} } d.toDataURL(); });
[[1e9, 1e9], [2147483647, 1], [-2147483648, -2147483648]].forEach(function(s) { try { g.getImageData(0, 0, s[0], s[1]); } catch (e) {} try { g.createImageData(s[0], s[1]); } catch (e) {} });
console.log('=after ' + g.getImageData(0, 0, 1, 1).data.length);
"""

got, state = run("hostile.html", HOSTILE, 60000)
say(not state and got.get("after") == "4", f"hostile calls: {got.get('calls', '?')} random calls, {got.get('big', '?')} big canvases " + state)

print("ALL GOOD" if not failed else f"{failed} FAILED")
sys.exit(1 if failed else 0)
