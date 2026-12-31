// META: title=CryptoKey can be copied
promise_test(async () => {
    const data = new TextEncoder().encode("hello");
    const hmac = await crypto.subtle.generateKey({ name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"]);
    const h2 = structuredClone(hmac);
    assert_not_equals(h2, hmac);
    assert_true(h2 instanceof CryptoKey);
    assert_equals(h2.type, "secret");
    assert_equals(h2.extractable, false);
    assert_equals(h2.algorithm.name, "HMAC");
    assert_equals(h2.algorithm.length, hmac.algorithm.length);
    assert_array_equals(h2.usages, hmac.usages);
    assert_true(await crypto.subtle.verify("HMAC", h2, await crypto.subtle.sign("HMAC", hmac, data), data));
    const aes = await crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, true, ["encrypt", "decrypt"]);
    const a2 = structuredClone({ k: aes }).k;
    const iv = new Uint8Array(12);
    const sealed = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, aes, data);
    assert_array_equals(new Uint8Array(await crypto.subtle.decrypt({ name: "AES-GCM", iv }, a2, sealed)), data);
    const ec = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, false, ["sign", "verify"]);
    const pair = structuredClone(ec);
    const sig = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, pair.privateKey, data);
    assert_true(await crypto.subtle.verify({ name: "ECDSA", hash: "SHA-256" }, pair.publicKey, sig, data));
}, "structuredClone of keys");
