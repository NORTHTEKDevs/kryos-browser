// META: title=crypto: nonsense from a page gives errors, never a stop
test(() => {
    for (const x of [undefined, null, 1, "a", {}, [], new ArrayBuffer(4), new Float32Array(1)])
        assert_throws_dom("TypeMismatchError", () => crypto.getRandomValues(x));
}, "getRandomValues with other things");
test(() => {
    assert_throws_quotaexceedederror(() => crypto.getRandomValues(new Uint8Array(65537)), null, null);
    const q = new QuotaExceededError("m", { quota: 1, requested: 2 });
    assert_true(q instanceof DOMException);
    assert_equals(q.name, "QuotaExceededError");
    assert_equals(q.code, 22);
    assert_equals(q.quota, 1);
    assert_equals(q.requested, 2);
}, "QuotaExceededError");
test(() => {
    const b = new ArrayBuffer(16);
    const a = new Uint8Array(b);
    b.transfer();
    assert_equals(crypto.getRandomValues(a).length, 0);
}, "detached array");
