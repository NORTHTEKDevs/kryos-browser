var p = typeof print === "function" ? print : console.log;
var texts = ["", "a", "abcabc", "aaaaaaaaab", "  padded  ", "\ud83d\ude00x\ud800", "Hello, World", "0123456789abcdefghijklmnopqrstuvwxyz".repeat(3), "a,b,,c,"];
var needles = ["", "a", "b", "abc", "cab", "aab", ",", "o, W", "789abc", "zz", "\ude00", undefined];
var nums = [undefined, -100, -2, -1, 0, 1, 2, 5, 13, 100, NaN, Infinity, -Infinity, 2.7];
var out = [];
function t(f) { try { out.push(JSON.stringify(f())) } catch (e) { out.push(e.name) } }
for (var s of texts) {
  for (var n of needles) {
    t(() => [s.indexOf(n), s.lastIndexOf(n), s.includes(n), s.startsWith(n), s.endsWith(n), s.split(n), s.replace(n, "[$&|$`|$'|$$|$1|$<a>]"), s.replaceAll(n, "-"), s.concat(n)]);
    for (var k of [0, 1, 3, 100, -1, NaN]) t(() => [s.indexOf(n, k), s.lastIndexOf(n, k), s.split(n, k), s.startsWith(n, k), s.endsWith(n, k)]);
  }
  for (var a of nums) {
    t(() => [s.at(a), s.charAt(a), s.charCodeAt(a), s.codePointAt(a), s.padStart(a === Infinity ? 3 : a, "xy"), s.padEnd(a === Infinity ? 3 : a)]);
    t(() => s.repeat(a));
    for (var b of nums) t(() => [s.slice(a, b), s.substring(a, b), s.substr(a, b)]);
  }
  t(() => [s.trim(), s.trimStart(), s.trimEnd(), s.trimLeft(), s.trimRight(), s.toUpperCase(), s.toLowerCase(), s.isWellFormed(), s.toWellFormed(), [...s], s.normalize("NFKD")]);
}
p(out.length);
for (var i = 0; i < out.length; i += 7) p(i, out.slice(i, i + 7).join(" "));
