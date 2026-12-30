var p = typeof print === 'function' ? print : console.log
function s(x) { return JSON_(x) }
function JSON_(x) {
  if (Array.isArray(x)) { var r = []; for (var i = 0; i < x.length; i++) r.push(i in x ? JSON_(x[i]) : "_"); return "[" + r.join(",") + "]" }
  if (typeof x === 'string') return "'" + x + "'"
  if (typeof x === 'object' && x) { var r = []; for (var k in x) r.push(k + ":" + JSON_(x[k])); return "{" + r.join(",") + "}" }
  return "" + x
}
var a = [1, 2, 3, 4, 5]
p(a.join(), a.join("-"), a.join(""), [null, undefined, , 1.5, -0, "x", true].join("|"))
p(s(a.map(x => x * 2)), s(a.filter(x => x % 2)), a.reduce((p, c) => p + c), a.reduceRight((p, c) => p + c, ""))
p(a.indexOf(3), a.indexOf(9), a.lastIndexOf(5), a.includes(4), [NaN].includes(NaN), [NaN].indexOf(NaN), [, 1].includes(undefined), [, 1].indexOf(undefined))
p(a.every(x => x > 0), a.some(x => x > 4), a.find(x => x > 2), a.findIndex(x => x > 2), a.findLast(x => x < 3), a.findLastIndex(x => x < 3), a.at(-1), a.at(9))
p(s(a.slice(1, 3)), s(a.slice(-2)), s(a.concat([6], 7, [[8]])), s([1, , 3].concat([, 2])))
var b = a.slice(); p(b.push(6, 7), b.pop(), b.shift(), b.unshift(0, 1), s(b))
b = [1, 2, 3, 4, 5]; p(s(b.splice(1, 2)), s(b), s(b.splice(1, 0, "a", "b", "c")), s(b), s(b.splice(-2)), s(b), s(b.splice(0, 2, 9)), s(b), s(b.splice(1)), s(b))
p(s([1, 2, 3].reverse()), s([1, , 3, 4].reverse()), s(new Array(4).fill(7)), s([1, 2, 3, 4, 5].copyWithin(0, 3)), s([1, 2, 3, 4, 5].copyWithin(2, 0)))
p(s([1, [2, [3, [4]]]].flat()), s([1, [2, [3, [4]]]].flat(Infinity)), s([1, 2].flatMap(x => [x, [x * 2]])))
p(s([3, 1, 10, 2, -1, -10, 0].sort()), s([3, 1, 10, 2, -1].sort((a, b) => a - b)), s(["b", "a", undefined, , "B", "aa"].sort()), s([5, "40", 3.5, null, true, {}].sort()))
p(s([3, 1, 2].toSorted()), s([1, 2, 3].toReversed()), s([1, 2, 3, 4].toSpliced(1, 2, "x")), s([1, 2, 3].with(-1, 9)))
p("" + [1, [2, 3]], [{toLocaleString() { return "L" }}, null, [{toLocaleString() { return "M" }}]].toLocaleString(), Object.prototype.toString.call([].concat()))
var c = [1]; c.push(c); p(c.join(), "" + c)
p(s(Array.of(1, 2, 3)), s(Array.from("abc")), s(Array.from({length: 3}, (_, i) => i * i)), s(Array.from([1, , 3])))
p(s([..."hi"].entries().next().value))
p(Object.keys(Array.prototype[Symbol.unscopables]).join(), Array[Symbol.species] === Array)
class My extends Array {}
var m = My.from([1, 2, 3]); p(m instanceof My, m.map(x => x) instanceof My, m.filter(x => 1).length, m.slice(1) instanceof My, s(m.splice(0, 1)), m.length, m.concat([4]).length)
p(Array.prototype.join.call({length: 3, 0: "a", 2: "c"}), Array.prototype.map.call("abc", x => x + x).join(), s(Array.prototype.slice.call({length: 2, 0: 1, 1: 2})))
var o = {length: 0}; Array.prototype.push.call(o, 1, 2); Array.prototype.unshift.call(o, 0); p(s(o), Array.prototype.shift.call(o), Array.prototype.pop.call(o), s(o))
var q = []; for (var i = 0; i < 2000; i++) { q.push(i); q.push(i + 0.5); q.shift() } p(q.length, q[0], q[q.length - 1])
var u = []; for (var i = 0; i < 2000; i++) { u.unshift(i); if (i % 3 == 0) u.shift(); if (i % 5 == 0) u.splice(0, 0, -i, -i); if (i % 7 == 0) u.splice(0, 3) } p(u.length, u.reduce((a, b) => a + b, 0), u[0], u[100])
var v = []; for (var i = 0; i < 300; i++) v.push("s" + i); while (v.length > 3) { v.shift(); if (v.length % 50 == 0) v.unshift("u" + v.length); v.shift() } p(v.join())
Array.fromAsync([1, Promise.resolve(2), 3], x => x * 10).then(r => p("async", s(r)))
Array.fromAsync({length: 2, 0: Promise.resolve("a"), 1: "b"}).then(r => p("async2", s(r)))
async function* g() { yield 1; yield 2 }
Array.fromAsync(g()).then(r => p("async3", s(r)))
Array.fromAsync([Promise.reject(new Error("no"))]).catch(e => p("caught", e.message))
Array.fromAsync(null).catch(e => p("caught2", e.constructor.name))
var z = [0, , 2]; Array.prototype[1] = "proto"; p(z.indexOf("proto"), z.join(), s(z.slice()), z.shift(), s(z)); delete Array.prototype[1]
var y = [0, , 2]; Object.prototype[1] = "op"; p(y.indexOf("op"), y.join(), y.map(x => x).join()); delete Object.prototype[1]
