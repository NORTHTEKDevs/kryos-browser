var p = typeof print === "function" ? print : console.log;
function t(f) { try { var x = f(); p("ok", typeof x === "string" ? x.length + ":" + x.slice(0, 20) : String(x)) } catch (e) { p(e.name) } }
// lastIndex as an object
t(() => { var r = /a/g; r.lastIndex = { valueOf() { r.compile("c", "g"); return 1 } }; var m = r.exec("aaacc"); return m && m.index });
t(() => { var r = /a/y; r.lastIndex = { valueOf() { return 2 } }; return r.test("bbab") + " " + r.lastIndex });
t(() => { var r = /a/; r.lastIndex = { valueOf() { r.foo = 1; return 0 } }; return "xax".replace(r, "b") });
t(() => { var r = /a/g; r.lastIndex = { valueOf() { throw 1 } }; return "xax".replace(r, "b") });
t(() => { var r = Object.freeze(/a/g); return "aa".replace(r, "b") });
// halves of pairs everywhere
var hi = "\ud800", lo = "\udc00", s = lo + hi + "a" + hi + lo + lo + hi;
t(() => [s.split("").length, s.split(/(?:)/u).length, [...s].length, s.isWellFormed(), s.toWellFormed().charCodeAt(0), s.indexOf(lo), s.indexOf(hi + lo), s.codePointAt(3), s.toUpperCase().length, s.normalize().length, s.match(/./gu).length, s.match(/./g).length, /\udc00/u.test(hi + lo), /\udc00/.test(hi + lo), RegExp.escape(s).length].join(" "));
t(() => (hi + lo).replace(/(?:)/gu, "-").length); t(() => (hi + lo).replace("", "-").length); t(() => (hi + lo).replaceAll("", "-").length);
t(() => "a".repeat(1000000).indexOf("a".repeat(50000) + "b"));
t(() => ("a".repeat(100) + "b").repeat(1000).split("a".repeat(100) + "c").length);
t(() => "a".repeat(100000).replace(/a*/g, "x"));
t(() => new RegExp("(".repeat(100000) + ")".repeat(100000)).test("a"));
t(() => new RegExp("a{1000000000}").test("aaa"));
t(() => /(?:a|b)*c/.test("ab".repeat(1000000)));
