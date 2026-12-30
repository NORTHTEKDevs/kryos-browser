var p = typeof print === "function" ? print : console.log;
var texts = ["", "a", "abcabc", "aaa1b22c333", "2020-01-02 and 1999-12-31", "\ud83d\ude00x\ud800\udc00", "line1\nline2\r\nLINE3", "foo.bar[0]"];
var res = [/a/, /a/g, /a/y, /a/gy, /(\d+)/g, /(a)(b)?/g, /(?<y>\d{4})-(?<m>\d\d)-(?<d>\d\d)/g, /(?:)/g, /(?:)/gu, /./gsu, /^line/gim, /$/gm, /[^a-z]+/i, /(x*)/g, /\b/g, /\udc00/u, /(?<n>a)|(?<m>b)/dg, /(.)\1/g, /[\p{L}--[a-b]]/gv];
var out = [];
function t(f) { try { out.push(JSON.stringify(f())) } catch (e) { out.push(e.name) } }
function ex(m) { return m && [Array.from(m), m.index, m.groups, m.indices && Array.from(m.indices), m.indices && m.indices.groups] }
for (var s of texts) for (var r of res) {
  var mk = () => new RegExp(r.source, r.flags);
  t(() => { var x = mk(), l = [], m, i = 0; while ((m = x.exec(s)) && i++ < 20) { l.push(ex(m), x.lastIndex); if (!x.global && !x.sticky) break; if (m[0] === "") x.lastIndex++ } return l });
  t(() => { var x = mk(); return [x.test(s), x.lastIndex, s.search(x), s.match(x), x.lastIndex] });
  t(() => [s.split(mk()), s.split(mk(), 3)]);
  t(() => [s.replace(mk(), "<$&,$1,$2,$<y>,$00,$10,$>"), s.replace(mk(), function () { return "(" + JSON.stringify(Array.from(arguments).slice(0, -1)) + ")" })]);
  t(() => { var x = mk(); x.lastIndex = 2; return [s.replace(x, "_"), x.lastIndex, x.exec(s) && x.lastIndex] });
  if (r.global) t(() => [...s.matchAll(mk())].slice(0, 20).map(ex));
  // the long way: an own exec makes every method go through the rules
  t(() => { var x = mk(); x.exec = function (v) { return RegExp.prototype.exec.call(this, v) }; return [s.split(x), s.replace(x, "<$&$1$<y>>"), s.match(x), s.search(x)] });
  t(() => { class R extends RegExp {}; var x = new R(r.source, r.flags); return [s.split(x), s.replace(x, "<$&$2>"), s.match(x), x.flags, String(x)] });
}
p(out.length);
for (var i = 0; i < out.length; i++) p(i, out[i]);
p(String(RegExp("a/b\n")), new RegExp("[/]").source, RegExp.prototype.source, String(RegExp.prototype), RegExp.prototype.flags === "");
for (var bad of [["("], ["a", "gg"], ["[b-a]"], ["\\", ""], ["(?<a>.)(?<a>.)"]]) try { RegExp(bad[0], bad[1]) } catch (e) { p(e.name) }
var re = /x/; p(RegExp(re) === re, new RegExp(re) === re, String(new RegExp(re, "g")));
var it = "aXa".matchAll(/a/g); p(Object.prototype.toString.call(it), it.next().value.index, it.next().value.index, it.next().done);
