// valueOf that detaches or shrinks the buffer in the middle of an operation
const show = a => { try { return a.length + " " + a.join() } catch (e) { return a.length + " " + e.name } }
const methods = [
  ['at', x => [x]], ['fill', x => [1, x]], ['fill', x => [x]], ['fill', x => [1, 0, x]], ['copyWithin', x => [x, 1]], ['copyWithin', x => [0, x]], ['copyWithin', x => [0, 1, x]],
  ['indexOf', x => [0, x]], ['lastIndexOf', x => [0, x]], ['includes', x => [undefined, x]], ['includes', x => [3, x]], ['slice', x => [x]], ['slice', x => [0, x]], ['subarray', x => [x]], ['subarray', x => [0, x]],
  ['set', x => [[1, 2], x]], ['set', x => [{length: 2, 0: x, 1: 5}]], ['with', x => [x, 5]], ['with', x => [1, x]], ['join', x => [x]],
]
const actions = {
  detach: b => b.transfer(), shrink: b => b.resize(3), empty: b => b.resize(0), grow: b => b.resize(48),
}
for (const [name, act] of Object.entries(actions)) {
  for (const [m, args] of methods) {
    for (const tracking of [false, true]) {
      const b = new ArrayBuffer(16, {maxByteLength: 64})
      const a = tracking ? new Uint8Array(b) : new Uint8Array(b, 4, 12)
      for (let i = 0; i < a.length; i++) a[i] = i + 1
      let done = false
      const x = {valueOf() { if (!done) { done = true; act(b) } return 1 }, toString() { this.valueOf(); return '+' }}
      let out
      try { const r = a[m](...args(x)); out = 'ok ' + String(r) } catch (e) { out = e.name }
      print(name, m, tracking, out, '|', show(a))
    }
  }
  for (const m of ['every', 'some', 'forEach', 'find', 'findIndex', 'findLast', 'findLastIndex', 'map', 'filter', 'reduce', 'reduceRight', 'sort', 'toSorted']) {
    const b = new ArrayBuffer(16, {maxByteLength: 64})
    const a = new Uint8Array(b)
    for (let i = 0; i < 16; i++) a[i] = 16 - i
    const seen = []
    let done = false
    const f = (p, q) => { if (!done) { done = true; act(b) } seen.push(String(p), String(q)); return m == 'every' ? true : (m == 'sort' || m == 'toSorted') ? p - q : m == 'reduce' || m == 'reduceRight' ? p + '.' : false }
    let out
    try { const r = a[m](f); out = 'ok ' + String(r) } catch (e) { out = e.name }
    print(name, m, out, m == 'sort' || m == 'toSorted' ? '' : seen.join(), '|', show(a))
  }
}
let big = [new Uint8Array(0)]
for (const n of [2 ** 28 + 1, 2 ** 31, 2 ** 32, 2 ** 53 - 1]) {
  for (const C of [Uint8Array, Float64Array]) { try { new C(n); print('no error') } catch (e) { print(e.name) } }
}
for (let i = 0; i < 300; i++) { const a = new Float64Array(20000); a[19999] = i; big = [a] }
gc()
print(big[0][19999])
