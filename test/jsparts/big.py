# BigInt against Python integers.
import random, struct, sys
def hx(s): return s.encode("utf-16-be").hex() or "-"
def bits(x): return str(struct.unpack("<q",struct.pack("<d",x))[0])
def big(R):
    k=R.randrange(10)
    if k==0: v=R.choice([0,1,2,(1<<30)-1,1<<30,1<<60,(1<<64)-1,1<<63,(1<<53)+1])
    elif k<5: v=R.getrandbits(R.randrange(1,100))
    elif k<8: v=R.getrandbits(R.randrange(100,2000))
    elif k==8: v=(1<<R.randrange(1,4000))-R.choice([0,1])
    else: v=R.getrandbits(R.randrange(2000,9000))
    return -v if R.random()<0.4 else v
def lit(R,v):
    r=R.choice([10,10,16,8,2])
    if v<0 or r==10: return str(v)
    return {16:hex,8:oct,2:bin}[r](v)
def hh(v): return ("-" if v<0 else "")+format(abs(v),"x")
def rad(v,r):
    d="0123456789abcdefghijklmnopqrstuvwxyz"; s="";x=abs(v)
    while True:
        x,m=divmod(x,r); s=d[m]+s
        if not x: break
    return ("-" if v<0 else "")+s
def tdiv(a,b): q=abs(a)//abs(b); return -q if (a<0)!=(b<0) else q
sys.set_int_max_str_digits(0)
def cases(seed, count=250):
    R = random.Random(seed)
    cases=[];exp=[]
    for i in range(count):
        a=big(R); b=big(R)
        if i%7==0: a=R.getrandbits(R.randrange(3000,40000))*R.choice([1,-1]); b=R.getrandbits(R.randrange(1500,20000))*R.choice([1,-1]) or 1
        if i%11==0: b=R.choice([1,-1])*R.getrandbits(R.randrange(1,3000)); a=b*R.getrandbits(3000)+R.choice([-1,0,1])
        cases.append(["bin",hx(str(a)),hx(str(b))])
        q=(hh(tdiv(a,b)), hh(a-b*tdiv(a,b))) if b else ("z","z")
        exp.append(" ".join([str((a>b)-(a<b)),hh(a+b),hh(a-b),hh(a*b),q[0],q[1],hh(a&b),hh(a|b),hh(a^b),hh(~a),hh(-a)]))
        s=R.randrange(-200,200); cases.append(["bsh",hx(str(a)),hx(str(s))]); exp.append(hh(a<<s if s>=0 else a>>-s)+" "+hh(a>>s if s>=0 else a<<-s))
        n=R.choice([0,1,8,29,30,31,32,53,60,64,65,128,R.randrange(5000)])
        u=a%(1<<n); sg=u-(1<<n) if n and u>>(n-1) else u
        i64=a%(1<<64); i64-=1<<64 if i64>>63 else 0
        cases.append(["basn",hx(str(a)),str(n)]); exp.append(f"{hh(sg)} {hh(u)} {i64}")
        r=R.randrange(2,37)
        cases.append(["btext",hx(str(a)),str(r)]); exp.append(rad(a,r))
        cases.append(["bparse",hx(R.choice(["","  ","\n"])+lit(R,a)+R.choice(["","  "]))]); exp.append(hh(a))
        try: f=float(a)
        except OverflowError: f=float("inf")*(1 if a>0 else -1)
        cases.append(["btod",hx(str(a))]); exp.append(bits(f))
        d=R.choice([f if abs(a)<1<<1000 else 1.5,0.5,-0.5,float(R.randrange(-1000,1000)),2.0**R.randrange(0,200),1e300])
        cases.append(["bcd",hx(str(a)),bits(d)]); exp.append(str((a>d)-(a<d)))
        if d==int(d): cases.append(["bd",bits(d)]); exp.append(hh(int(d)))
        e=R.randrange(0,30); base=R.getrandbits(R.randrange(1,80))*R.choice([1,-1]); cases.append(["bpow",hx(str(base)),hx(str(e))]); exp.append(hh(base**e))
    for bad in ["1n","0x","-0x1","1.5","1e3","Infinity","+","-","0b2","12a",".1"]:
        cases.append(["bparse",hx(bad)]); exp.append("bad")
    for n,r in [(20000,10),(100000,10),(40000,7),(5000,36)]:
        v=R.getrandbits(n); cases.append(["btext",hx("0x%x"%v),str(r)]); exp.append(rad(v,r))
        cases.append(["bparse",hx(str(v))]); exp.append(hh(v))
    return cases, exp
