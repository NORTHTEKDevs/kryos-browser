// META: title=subtle: nonsense rejects
const s = crypto.subtle;
const raw = new Uint8Array(16);
const bad = async (p, name) => promise_rejects_dom(globalThis.__t, name, p);
promise_test(async t => {
    for (const a of [undefined, null, 1, "", "nope", {}, { name: null }, { name: "x".repeat(100000) }])
        await s.digest(a, raw).then(() => assert_unreached("accepted " + a), () => {});
    for (const d of [undefined, null, 5, "abc", {}, []])
        await promise_rejects_js(t, TypeError, s.digest("SHA-256", d));
    await promise_rejects_js(t, TypeError, s.digest({ get name() { throw new TypeError("x"); } }, raw));
}, "digest of nonsense");
promise_test(async t => {
    const base = await s.importKey("raw", raw, "PBKDF2", false, ["deriveBits"]);
    const p = n => s.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: raw, iterations: n }, base, 256);
    await promise_rejects_dom(t, "OperationError", p(0));
    await p(4294967295).then(() => assert_unreached("too many rounds"), () => {});
    await s.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: raw, iterations: 1 }, base, 4294967288)
        .then(() => assert_unreached("too long"), () => {});
}, "PBKDF2 stays bounded");
promise_test(async t => {
    await s.generateKey({ name: "RSA-PSS", hash: "SHA-256", modulusLength: 1000000, publicExponent: new Uint8Array([1, 0, 1]) }, false, ["sign"])
        .then(() => assert_unreached("huge key"), () => {});
    for (const jwk of [null, {}, { kty: "oct" }, { kty: "oct", k: "!!!" }, { kty: "oct", k: "A".repeat(1000000) }, { kty: "EC", crv: "P-256", x: "AA", y: "AA" }])
        await s.importKey("jwk", jwk, { name: "HMAC", hash: "SHA-256" }, true, ["sign"]).then(() => {}, () => {});
    await s.importKey("spki", new Uint8Array(100).fill(0x30), { name: "ECDSA", namedCurve: "P-256" }, true, ["verify"])
        .then(() => assert_unreached("bad spki"), () => {});
    await s.importKey("pkcs8", new Uint8Array([0x30, 0x84, 0xff, 0xff, 0xff, 0xff]), { name: "ECDSA", namedCurve: "P-256" }, true, ["sign"])
        .then(() => assert_unreached("bad pkcs8"), () => {});
}, "keys of nonsense");
promise_test(async t => {
    const k = await s.generateKey({ name: "AES-GCM", length: 256 }, true, ["encrypt", "decrypt"]);
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const c = await s.encrypt({ name: "AES-GCM", iv }, k, new TextEncoder().encode("hello"));
    const d = await s.decrypt({ name: "AES-GCM", iv }, k, c);
    assert_equals(new TextDecoder().decode(d), "hello");
    const bent = new Uint8Array(c.slice(0)); bent[0] ^= 1;
    await promise_rejects_dom(t, "OperationError", s.decrypt({ name: "AES-GCM", iv }, k, bent));
}, "AES-GCM round trip and a bent text");
