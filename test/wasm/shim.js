// Just enough of testharness.js to run wasm/core and wasm/jsapi in the script engine without a page.
var self = globalThis;
var results = { pass: 0, fail: [] };
var pending = 0;
var report = function (name, e) {
  if (e === null) results.pass++;
  else results.fail.push(String(name).slice(0, 150) + " :: " + String(e && e.message !== undefined ? e.message : e).slice(0, 250));
};
function subtest() { return { add_cleanup: function () {}, unreached_func: function (m) { return function () { throw new Error(m); }; }, step_func: function (f) { return f; } }; }
function test(f, name) { try { var t = subtest(); f.call(t, t); report(name, null); } catch (e) { report(name, e); } }
var chainOfTests = Promise.resolve();
function promise_test(f, name) {
  pending++;
  chainOfTests = chainOfTests.then(function () { var t = subtest(); return f.call(t, t); })
    .then(function () { report(name, null); pending--; }, function (e) { report(name, e); pending--; });
}
function AssertionError(m) { var e = new Error(m); e.name = "AssertionError"; return e; }
var show = function (v) { try { return typeof v === "string" ? JSON.stringify(v) : Object.is(v, -0) ? "-0" : String(v); } catch (e) { return typeof v; } };
function assert_true(v, m) { if (v !== true) throw AssertionError("assert_true: " + (m || "") + " got " + show(v)); }
function assert_false(v, m) { if (v !== false) throw AssertionError("assert_false: " + (m || "") + " got " + show(v)); }
function assert_equals(a, b, m) { if (!Object.is(a, b)) throw AssertionError("assert_equals: " + (m || "") + " expected " + show(b) + " got " + show(a)); }
function assert_not_equals(a, b, m) { if (Object.is(a, b)) throw AssertionError("assert_not_equals: " + (m || "") + " got " + show(a)); }
function assert_array_equals(a, b, m) {
  if (a.length !== b.length) throw AssertionError("assert_array_equals: " + (m || "") + " lengths " + a.length + " " + b.length);
  for (var i = 0; i < a.length; i++) if (!Object.is(a[i], b[i])) throw AssertionError("assert_array_equals: " + (m || "") + " at " + i + " " + show(a[i]) + " " + show(b[i]));
}
function assert_unreached(m) { throw AssertionError("unreached: " + (m || "")); }
function assert_class_string(o, s, m) { assert_equals(Object.prototype.toString.call(o), "[object " + s + "]", m); }
function assert_own_property(o, p, m) { if (!Object.prototype.hasOwnProperty.call(o, p)) throw AssertionError("missing own property " + String(p) + " " + (m || "")); }
function assert_readonly(o, p, m) { var old = o[p]; try { o[p] = old + "x"; } catch (e) {} assert_equals(o[p], old, m); }
function assert_throws_js(ctor, f, m) {
  try { f(); } catch (e) {
    if (!(e && e.constructor === ctor && e instanceof ctor)) throw AssertionError("assert_throws_js: " + (m || "") + " expected " + ctor.name + " got " + (e && e.constructor && e.constructor.name) + " " + (e && e.message));
    return;
  }
  throw AssertionError("assert_throws_js: " + (m || "") + " did not throw");
}
function assert_throws_exactly(v, f, m) {
  try { f(); } catch (e) { assert_equals(e, v, m); return; }
  throw AssertionError("assert_throws_exactly: did not throw");
}
function promise_rejects_js(t, ctor, p, m) {
  return p.then(function () { throw AssertionError("should reject " + (m || "")); }, function (e) {
    if (!(e && e.constructor === ctor)) throw AssertionError("rejected with " + (e && e.constructor && e.constructor.name) + " " + (e && e.message) + ", not " + ctor.name + " " + (m || ""));
  });
}
function promise_rejects_exactly(t, v, p, m) {
  return p.then(function () { throw AssertionError("should reject"); }, function (e) { assert_equals(e, v, m); });
}
function setup(f) { if (typeof f === "function") f(); }
function format_value(v) { return show(v); }
function done() {}
if (!globalThis.console) globalThis.console = { log: function () {} };
