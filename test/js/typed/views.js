const b = new ArrayBuffer(32), v = new DataView(b), u = new Uint8Array(b)
const types = ['Int8', 'Uint8', 'Int16', 'Uint16', 'Int32', 'Uint32', 'Float16', 'Float32', 'Float64', 'BigInt64', 'BigUint64']
for (const t of types) {
  const big = t.startsWith('Big')
  for (const off of [0, 1, 3, 8, 13]) {
    for (const little of [false, true]) {
      u.fill(0)
      v['set' + t](off, big ? -123456789012345n : -1234.5, little)
      print(t, off, little, u.join(), String(v['get' + t](off, little)), String(v['get' + t](off, !little)))
    }
  }
}
const w = new DataView(b, 4, 8)
print(w.byteLength, w.byteOffset, w.buffer === b)
for (const f of [() => w.getInt32(5), () => w.getInt8(-1), () => w.setInt8(8, 0), () => new DataView(b, 33), () => new DataView(b, 0, 33), () => new DataView({}), () => DataView(b),
  () => new ArrayBuffer(-1), () => new ArrayBuffer(2 ** 53), () => new ArrayBuffer(1e12), () => new Uint8Array(1e12), () => new Float64Array(2 ** 52), () => new Int32Array(b, 1), () => new Int32Array(b, 0, 2 ** 53 - 1),
  () => new Int32Array(new ArrayBuffer(7)), () => new ArrayBuffer(8, {maxByteLength: 4}), () => new ArrayBuffer(0, {maxByteLength: 2 ** 53 - 1}), () => new Uint8Array(4).set([1], 2 ** 53), () => new Uint8Array(4).set({length: 2 ** 53 - 1}, 0),
  () => new Uint8Array({length: 2 ** 53 - 1}), () => Uint8Array.prototype.join.call([1]), () => new ArrayBuffer(4).resize(2)]) {
  try { f(); print('no error') } catch (e) { print(e.name) }
}
const r = new ArrayBuffer(4, {maxByteLength: 4096}), auto = new Uint8Array(r), fixed = new Uint8Array(r, 0, 4), rv = new DataView(r)
print(auto.length, fixed.length, r.resizable, r.maxByteLength)
auto[3] = 9
r.resize(3000); auto[2999] = 1
print(auto.length, fixed.length, auto[3], auto[2999], rv.byteLength)
r.resize(2)
print(auto.length, fixed.length, fixed.byteLength, fixed.byteOffset, fixed[0], rv.byteLength)
r.resize(8)
print(auto.join(), fixed.join())
const t = r.transfer(12)
print(r.detached, r.byteLength, auto.length, fixed.length, t.byteLength, t.resizable, new Uint8Array(t).join())
const s = new Uint8Array([1,2,3,4]), tb = s.buffer.transferToFixedLength(2)
print(s.length, s[0], s.byteLength, tb.byteLength, new Uint8Array(tb).join(), s.buffer.slice === ArrayBuffer.prototype.slice)
const g = new SharedArrayBuffer(2, {maxByteLength: 100}), ga = new Uint8Array(g)
g.grow(50); ga[49] = 5
print(ga.length, ga[49], g.growable, g.byteLength, new Uint8Array(g.slice(48)).join())
print(new Uint8Array(new Uint8Array([0,1,2,3,4,5]).buffer.slice(1, -1)).join())
const i32 = new Int32Array(new SharedArrayBuffer(16))
print(Atomics.add(i32, 0, 5), Atomics.sub(i32, 0, 7), Atomics.load(i32, 0), Atomics.exchange(i32, 1, 9), Atomics.compareExchange(i32, 1, 9, -1), Atomics.compareExchange(i32, 1, 9, 100), Atomics.and(i32, 1, 12), Atomics.or(i32, 1, 3), Atomics.xor(i32, 1, 5), i32.join())
print(Atomics.store(i32, 2, 3.7), i32[2], Atomics.notify(i32, 0, 1), Atomics.wait(i32, 0, 5, 0), Atomics.wait(i32, 0, -2, 0), Atomics.isLockFree(4), Atomics.isLockFree(3))
const u8 = new Uint8Array(3)
print(Atomics.add(u8, 0, 300), Atomics.add(u8, 0, 300), u8[0], Atomics.compareExchange(u8, 0, 600, 1), u8[0])
const b64 = new BigInt64Array(2)
print(String(Atomics.add(b64, 0, -5n)), String(Atomics.load(b64, 0)), b64.join())
