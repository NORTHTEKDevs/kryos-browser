const K = [Int8Array, Uint8Array, Int16Array, Uint16Array, Int32Array, Uint32Array, Float16Array, Float32Array, Float64Array]
let seed = 12345
const rnd = n => { seed = (seed * 1103515245 + 12345) % 2147483648; return (seed >> 8) % n }
for (const C of K) {
  for (const n of [0, 1, 2, 7, 100, 3000]) {
    const a = new C(n)
    for (let i = 0; i < n; i++) a[i] = rnd(100000) - 50000
    if (n > 5 && C.name.startsWith('Float')) { a[1] = NaN; a[2] = -0; a[3] = 0; a[4] = -Infinity; a[5] = Infinity }
    const s = a.slice().sort()
    let h = 0
    for (let i = 0; i < n; i++) h = (h * 31 + (s[i] === 0 && 1 / s[i] < 0 ? 7 : s[i] | 0) + i) % 1000003
    const t = a.toSorted((x, y) => y - x)
    print(C.name, n, h, s.slice(0, 8).join(), s.slice(-4).join(), t.slice(0, 5).join(), a.slice(0, 5).join())
  }
}
const b = new BigInt64Array([5n, -3n, 100n, -100n, 0n])
print(b.toSorted().join(), new BigUint64Array([5n, -3n, 100n, -100n, 0n]).sort().join(), b.indexOf(100n), b.includes(-3n), b.indexOf(100))
const a = new Int32Array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
print(a.indexOf(3), a.indexOf(3, 3), a.lastIndexOf(3), a.lastIndexOf(10, -2), a.includes(10), a.includes(10.5), a.at(-1), a.at(10))
print(a.every(x => x > 0), a.some(x => x > 9), a.find(x => x % 3 == 0), a.findIndex(x => x == 99), a.findLast(x => x % 3 == 0), a.findLastIndex(x => x < 3))
print(a.reduce((p, x) => p + x), a.reduceRight((p, x) => p + ',' + x, 'r'), a.reverse().join('-'), a.toReversed().join(), a.join(''))
print(a.copyWithin(0, 3).join(), a.copyWithin(3, 0, 5).join(), a.copyWithin(-2).join(), a.fill(7, 2, -2).join(), a.with(1, 42).join(), a.with(-1, '8').join())
for (const C of [Uint8Array, Int16Array, Float32Array, Float64Array]) {
  const f = new C(40)
  for (let i = 0; i < 40; i++) f[i] = i
  print(f.fill(3, 3, 37).join(), f.fill(-2.5, 1, 9).join())
}
// copies between every alignment
for (let from = 0; from < 9; from++) {
  for (let to = 0; to < 9; to++) {
    const c = new Uint8Array(48)
    for (let i = 0; i < 48; i++) c[i] = i + 1
    c.copyWithin(to, from, from + 29)
    const d = new Uint8Array(48)
    d.set(c.subarray(from, from + 30), to)
    if ((from + to) % 4 == 0) print(from, to, c.join(), d.join())
    else print(c.reduce((p, x, i) => (p * 7 + x + i) % 999983, 0), d.reduce((p, x, i) => (p * 7 + x + i) % 999983, 0))
  }
}
const o = new Int16Array(new ArrayBuffer(16))
o.set([1, 2, 3, 4, 5, 6, 7, 8])
o.set(new Int8Array(o.buffer, 0, 4), 2)
print(o.join())
o.set(new Int32Array(o.buffer, 0, 2), 3)
print(o.join(), o.set({length: 2, 0: '9', 1: 10}, 6), o.join())
print(new Float64Array([1.5, 2]).toLocaleString(), new Uint8Array([1,2,3]).subarray(-2).join(), new Uint8Array([1,2,3]).slice(-2).join())
