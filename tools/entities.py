# Writes the named character reference table as number matches (no loading time).
import html.entities
def key(s):
    h = 0
    for c in s:
        h = (h * 131 + ord(c)) & ((1 << 54) - 1)
    return h
e = html.entities.html5
names = sorted(e)
legacy = {n for n in names if not n.endswith(";")}
full = {n.rstrip(";") for n in names if n.endswith(";")}
assert legacy <= full
keys = {}
for n in sorted(full):
    v = e[n + ";"]
    val = ord(v[0]) | ((ord(v[1]) if len(v) > 1 else 0) << 24) | ((1 if n in legacy else 0) << 52)
    k = key(n)
    assert k not in keys
    keys[k] = val
items = sorted(keys.items())
out = []
chunk = 200
starts = []
for i in range(0, len(items), chunk):
    part = items[i:i + chunk]
    starts.append(part[0][0])
    out.append(f"fn hr_ent{len(starts)-1}(k: i64) -> i64 {{\n    match k {{")
    out += [f"        {k} => {v}," for k, v in part]
    out.append("        _ => 0,\n    }\n}")
out.append("// Value of a name without '&' and ';': first code point, second << 24,")
out.append("// bit 52 when it is also known without ';'. 0: no such name.")
out.append("fn hr_entity(k: i64) -> i64 {")
for i in range(1, len(starts)):
    out.append(f"    if k < {starts[i]} {{ return hr_ent{i-1}(k) }}")
out.append(f"    return hr_ent{len(starts)-1}(k)\n}}")
print("\n".join(out))
