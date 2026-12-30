# Writes src/consts.kry. The hash constants are worked out from prime numbers,
# the curve numbers come from OpenSSL's own tables.
import subprocess, re, math
def primes(n):
    out=[]; k=2
    while len(out)<n:
        if all(k%p for p in out): out.append(k)
        k+=1
    return out
def root(p,k,bits):  # fractional bits of the k-th root
    n=p<<(k*bits); lo,hi=0,1<<(bits+10)
    while lo<hi:
        m=(lo+hi+1)//2
        if m**k<=n: lo=m
        else: hi=m-1
    return lo&((1<<bits)-1)
s64=lambda v: v-(1<<64) if v>>63 else v
# functions, not module-level lists: those are refused in code a thread can reach
def arr(name,v): return f"fn {name}() -> [i64] {{ return [{', '.join(map(str,v))}] }}\n"
P=primes(80)
o="// Written by test/crypto/consts.py. Do not edit.\n"
o+=arr("K256",[root(p,3,32) for p in P[:64]])+arr("H256",[root(p,2,32) for p in P[:8]])
o+=arr("K512",[s64(root(p,3,64)) for p in P])+arr("H512",[s64(root(p,2,64)) for p in P[:8]])+arr("H384",[s64(root(p,2,64)) for p in P[8:16]])
for nm,c in (("P256","prime256v1"),("P384","secp384r1")):
    t=subprocess.run(["openssl","ecparam","-name",c,"-param_enc","explicit","-text","-noout"],capture_output=True,text=True).stdout
    g=lambda k: bytes.fromhex(re.sub(r"[\s:]","",re.search(k+r":?\s*\n((?:    .*\n)+)",t).group(1)))
    n=int(nm[1:])//8
    G=g(r"Generator \(uncompressed\)")[1:]
    for k,v in (("P",g("Prime")),("B",g("B")),("N",g("Order")),("X",G[:n]),("Y",G[n:])):
        o+=arr(f"{nm}_{k}",list(v.lstrip(b"\0").rjust(n,b"\0")))
open("src/consts.kry","w",newline="\n").write(o)
