var p = typeof print === "function" ? print : console.log;
function t(f) { try { var x = f(); p("ok", typeof x === "string" ? x.length + ":" + x.slice(0, 20) : String(x)) } catch (e) { p(e.name) } }
t(() => "a".repeat(1e9)); t(() => "a".repeat(-1)); t(() => "a".repeat(Infinity)); t(() => "".repeat(1e9)); t(() => "abc".repeat(1e300));
t(() => "a".padStart(2 ** 31, "x")); t(() => "a".padEnd(1e15)); t(() => "a".padStart(1e15, ""));
t(() => { var s = "x".repeat(1 << 26); return s + s + s + s + s + s + s + s });
t(() => "x".repeat(1 << 26).replace(/x/, "$&$&$&$&$&$&$&$&$&"));
// a replace function that changes the regex under our feet
t(() => { var r = /a/g; return "aaaa".replace(r, function () { r.compile("b"); r.lastIndex = 2; RegExp.prototype.exec = null; return "c" }) });
t(() => { delete RegExp.prototype.exec; return "abc".replace(/b/, "d") });
