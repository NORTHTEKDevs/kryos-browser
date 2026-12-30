// valid data only: node 24 has no toBase64, so codec.node stands in with Buffer (errors: test262)
let x = 7
for (const n of [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 63, 64, 65, 1000, 4097]) {
  const a = new Uint8Array(n)
  for (let i = 0; i < n; i++) { x = (x * 75 + 74) % 65537; a[i] = x }
  print(n, a.toBase64(), a.toBase64({alphabet: 'base64url', omitPadding: true}), a.toHex())
  print(Uint8Array.fromBase64(a.toBase64()).join() === a.join(), Uint8Array.fromHex(a.toHex()).join() === a.join(),
    Uint8Array.fromBase64(a.toBase64({alphabet: 'base64url'}), {alphabet: 'base64url'}).join() === a.join(),
    Uint8Array.fromBase64(' ' + a.toBase64().split('').join('\n') + ' ').join() === a.join())
  const room = new Uint8Array(n + 2), r = room.setFromHex(a.toHex()), r2 = new Uint8Array(n + 2).setFromBase64(a.toBase64())
  print(r.read, r.written, r2.read, r2.written, room.join() === a.join() + (n ? ',' : '') + '0,0')
}
