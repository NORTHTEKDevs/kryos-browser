const kinds = [Int8Array, Uint8Array, Uint8ClampedArray, Int16Array, Uint16Array, Int32Array, Uint32Array, Float16Array, Float32Array, Float64Array]
const values = [0, -0, 1, -1, 1.5, 2.5, 127, 128, 255, 256, -129, 32768, 65536, 2147483648, 4294967297, -4294967297, 1e20, 0.1, 100000, 65504, 65520, 6e-8, 1e-45, 3.4028235677973366e38, NaN, Infinity, -Infinity]
for (const K of kinds) {
  const a = new K(values)
  print(K.name, K.BYTES_PER_ELEMENT, a.length, a.byteLength, a.join())
  print(new Uint8Array(a.buffer).join())
}
for (const K of [BigInt64Array, BigUint64Array]) {
  const a = new K([0n, 1n, -1n, 9223372036854775807n, -9223372036854775808n, 18446744073709551615n, 123456789012345678901234567890n])
  print(K.name, a.join(), new Uint8Array(a.buffer).join())
}
const u = new Uint8Array(10)
u[0] = 300; u[1] = -1; u[2] = '7'; u[3] = {valueOf: () => 9}; u[20] = 1; u[-1] = 5; u['1.5'] = 2; u['-0'] = 3
print(u.join(), u[20], u[-1], u['1.5'], u['-0'], '-0' in u, 0 in u, 10 in u, Object.keys(u).join())
print(Object.getOwnPropertyNames(Object.getPrototypeOf(Int8Array.prototype)).sort().join())
print(Object.prototype.toString.call(u), Object.prototype.toString.call(u.buffer), u.constructor === Uint8Array, typeof Object.getPrototypeOf(Uint8Array))
print(Object.getPrototypeOf(Uint8Array.prototype).toString === Array.prototype.toString, String(u))
const desc = Object.getOwnPropertyDescriptor(u, '0')
print(desc.value, desc.writable, desc.enumerable, desc.configurable)
for (const x of new Int8Array([1, 2, 3])) print(x)
for (const e of new Uint16Array([5, 6]).entries()) print(e)
print(new Uint16Array(u.buffer, 4).length, new Uint16Array(u.buffer, 2, 3).join(), ArrayBuffer.isView(u), ArrayBuffer.isView(u.buffer))
print(Uint8Array.from('123').join(), Uint8Array.of(1, 2, 3).join(), Int16Array.from({length: 4}, (_, i) => i * -3).join())
class My extends Float64Array {}
const m = new My([3, 1, 2])
print(m.map(x => x * 2) instanceof My, m.subarray(1) instanceof My, m.slice(1) instanceof My, m.filter(x => x > 1).join())
