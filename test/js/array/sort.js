var p = typeof print === 'function' ? print : console.log
var seed = 7; function rnd(n) { seed = (seed * 48271) % 2147483647; return seed % n }
var abc = ["", "a", "b", "A", "\u0000", "z", "\u00e9", "\uffff", "\ud800", "1", "-", " "]
function word() { var s = ""; var n = rnd(12); for (var i = 0; i < n; i++) s += abc[rnd(abc.length)]; return s }
function code(a) { var x = 0; for (var i = 0; i < a.length; i++) { var s = "" + a[i]; for (var j = 0; j < s.length; j++) x = (x * 31 + s.charCodeAt(j)) % 1000000007; x = (x * 31 + 1) % 1000000007 } return x }
for (var round = 0; round < 60; round++) {
  var a = [], b = [], c = [], n = rnd(200)
  for (var i = 0; i < n; i++) { a.push(word()); b.push(rnd(3) == 0 ? -rnd(3000000000) % 2147483648 : rnd(100000)); c.push([word(), rnd(50), 1.5, -rnd(9), null, undefined, true][rnd(7)]) }
  p(round, code(a.sort()), code(b.sort()), code(c.sort()), c.length)
}
// stable, runs, reversed, sawtooth
function check(n, gen) {
  var a = []; for (var i = 0; i < n; i++) a.push({k: gen(i), i: i})
  var calls = 0
  a.sort((x, y) => { calls++; return x.k - y.k })
  for (var i = 1; i < n; i++) if (a[i - 1].k > a[i].k || (a[i - 1].k === a[i].k && a[i - 1].i > a[i].i)) return "bad at " + i
  return "ok " + (calls < n * 20)
}
for (var n of [0, 1, 2, 3, 11, 12, 13, 24, 25, 100, 1000, 4097]) p(n, check(n, i => i), check(n, i => n - i), check(n, i => i % 7), check(n, i => rnd(10)), check(n, i => (i < n / 2 ? i : n - i)), check(n, i => (n - i) >> 2))
// comparison functions that lie or change the list
var a = []; for (var i = 0; i < 500; i++) a.push(i)
a.sort(() => 1); p(a.length, code(a.slice().sort((x, y) => x - y)))
a.sort(() => rnd(3) - 1); p(a.length, code(a.slice().sort((x, y) => x - y)))
a.sort(() => NaN); p(a.length)
var b = [3, 1, 2]; b.sort((x, y) => { b.length = 0; return x - y }); p(b.join())
b = [3, 1, 2]; b.sort((x, y) => { b.push(9); return x - y }); p(b.slice(0, 3).join(), b.length > 3)
try { b = [3, 1, 2]; b.sort(() => { throw new Error("stop") }) } catch (e) { p(e.message, b.join()) }
p([3, , undefined, 1].sort().join(), 2 in [3, , undefined, 1].sort(), 3 in [3, , undefined, 1].sort(), [3, , undefined, 1].toSorted().join())
p(Array.prototype.sort.call({length: 4, 0: "b", 2: "a"})[1])
