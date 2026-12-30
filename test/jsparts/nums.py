# Numbers to text, text to numbers and Math against Node.
import math, random, struct

def hx(s): return s.encode("utf-16-be","surrogatepass").hex() or "-"
def bits(x): return "nan" if x!=x else str(struct.unpack("<q",struct.pack("<d",x))[0])
def fb(b): return struct.unpack("<d",struct.pack("<q",b))[0]
SP=[0.0,-0.0,1.0,-1.0,0.5,1.5,2.0,10.0,100.0,1e21,1e-7,1e-6,123456.789,0.1,1/3,5e-324,2.2250738585072014e-308,1.7976931348623157e308,float("inf"),float("-inf"),float("nan"),9007199254740993.0,4294967296.0,2147483648.0,-2147483649.0,1e22,1e23,709.78,-745.2,0.9999999999999999,math.pi,math.pi/2,1e300,6381956970095103*2.0**797]
def rnd(R):
    k=R.randrange(8)
    if k==0: return R.choice(SP)*R.choice([1,-1])
    if k==1: return fb(R.getrandbits(64)-(1<<63))
    if k==2: return R.uniform(-10,10)
    if k==3: return float(R.randrange(-1000,1000))
    if k==4: return R.randrange(-10**6,10**6)/10**R.randrange(0,8)
    if k==5: return R.uniform(-1,1)*10.0**R.randrange(-30,30)
    if k==6: return R.uniform(-800,800)
    return float(R.getrandbits(R.randrange(1,70)))
def num_text(R):
    k=R.randrange(7)
    ws="".join(R.choice([" ","\t","\n","\u00a0","\ufeff","\u3000"]) for _ in range(R.randrange(0,3))) if R.random()<0.3 else ""
    sign=R.choice(["","","-","+"])
    def dg(n,al="0123456789"): return "".join(R.choice(al) for _ in range(n))
    if k==0: s=sign+dg(R.randrange(1,25))
    elif k==1: s=sign+dg(R.randrange(0,25))+"."+dg(R.randrange(0,25))+R.choice(["","e5","E-7","e+300","e-330","e400","e","e+"])
    elif k==2: s=R.choice(["0x","0X","0b","0o",""])+dg(R.randrange(0,30),R.choice(["01","01234567","0123456789abcdefABCDEF","0123456789"]))
    elif k==3: s=sign+R.choice(["Infinity","infinity","NaN","Inf",".","1_000","1n","0x-1","-0x1","..1","1..","e1",".e1"])
    elif k==4: s=sign+dg(R.randrange(1,900))+R.choice(["","."+dg(100),"e-"+str(R.randrange(1000))])
    elif k==5: s=sign+"0."+"0"*R.randrange(0,500)+dg(R.randrange(1,30))+R.choice(["","e"+str(R.randrange(600))])
    else: s=dg(R.randrange(1,60),"0123456789abcdefghijklmnopqrstuvwxyzABZ")
    return ws+s+R.choice(["","","", " ","px"," x"])+ws
def cases(seed, N=1500):
    R = random.Random(seed)
    cases=[]
    for i in range(N):
        x=rnd(R)
        cases.append(["str",bits(x) if x==x else "9221120237041090560"])
        r=R.randrange(2,37); cases.append(["radix",cases[-1][1],str(r)])
        d=R.choice([0,1,2,3,5,10,20,100,R.randrange(101)]); cases.append(["fix",cases[-2][1],str(d)])
        cases.append(["exp",cases[-3][1],str(R.choice([-1,0,1,2,5,15,20,100]))])
        cases.append(["prec",cases[-4][1],str(R.choice([1,2,3,6,15,17,21,100]))])
        y=rnd(R)
        cases.append(["m1",cases[-5][1]])
        cases.append(["m2",cases[-6][1],bits(y) if y==y else "9221120237041090560"])
        cases.append(["i32",cases[-7][1]])
    for i in range(N * 3 // 2):
        s=num_text(R)
        cases.append([R.choice(["num","pf"]),hx(s)])
        cases.append(["pi",hx(s),str(R.choice([0,0,10,16,2,8,36,7,3,32,1,37]))])
    sums=[]
    for i in range(N // 3):
        a=[rnd(R) for _ in range(R.randrange(0,9))]
        if R.random()<0.3 and a: a+=[-v for v in a]+[rnd(R)]
        if R.random()<0.05: a=[-0.0]*R.randrange(0,4)
        cases.append(["sum"]+[bits(v) if v==v else "9221120237041090560" for v in a])
    return cases

JS = r"""const c=JSON.parse(require('fs').readFileSync(0));
const dv=new DataView(new ArrayBuffer(8));const fb=s=>{dv.setBigInt64(0,BigInt(s));return dv.getFloat64(0)};const bf=x=>{if(x!==x)return 'nan';dv.setFloat64(0,x);return dv.getBigInt64(0).toString()};
const un=h=>{if(h==='-')return '';let o='';for(let i=0;i<h.length;i+=4)o+=String.fromCharCode(parseInt(h.substr(i,4),16));return o};
const sumP=a=>{ // exact rational sum with BigInt
 let pos=false,neg=false,nan=false,any=false,acc=0n;for(const x of a){if(x!==x)nan=true;else if(x===Infinity)pos=true;else if(x===-Infinity)neg=true;else{if(!Object.is(x,-0))any=true;dv.setFloat64(0,x);const b=dv.getBigUint64(0);const e=Number((b>>52n)&2047n);let m=b&((1n<<52n)-1n);if(e)m|=1n<<52n;let v=m<<BigInt(e?e-1:0);acc+=(b>>63n)?-v:v}}
 if(nan||(pos&&neg))return NaN;if(pos)return Infinity;if(neg)return -Infinity;if(!any)return -0;if(acc===0n)return 0;let s=acc<0n;if(s)acc=-acc;let len=acc.toString(2).length;let shift=len>53?len-53:0;let q=acc>>BigInt(shift);if(shift){const half=(acc>>BigInt(shift-1))&1n;const rest=acc&((1n<<BigInt(shift-1))-1n);if(half&&(rest||(q&1n)))q++}let r=Number(q);let k=shift-1074;while(k>1000){r*=2**1000;k-=1000}while(k<-1000){r*=2**-1000;k+=1000}r*=2**k;return s?-r:r};
const f16=Math.f16round||(x=>x);
console.log(c.map(q=>{const op=q[0];const x=op==='num'||op==='pf'||op==='pi'?un(q[1]):op==='sum'?0:fb(q[1]);
switch(op){case 'str':return String(x);case 'radix':return x.toString(+q[2]);case 'fix':return x.toFixed(+q[2]);case 'exp':return +q[2]<0?x.toExponential():x.toExponential(+q[2]);case 'prec':return x.toPrecision(+q[2]);
case 'num':return bf(Number(x));case 'pf':return bf(parseFloat(x));case 'pi':return bf(parseInt(x,+q[2]));case 'i32':return (x|0)+' '+(x>>>0);
case 'm1':return ['sin','cos','tan','asin','acos','atan','exp','log','log2','log10','log1p','expm1','sinh','cosh','tanh','asinh','acosh','atanh','cbrt','sqrt','fround'].map(f=>bf(Math[f](x))).concat([bf(f16(x))],['floor','ceil','round','trunc','sign'].map(f=>bf(Math[f](x)))).join(' ');
case 'm2':{const y=fb(q[2]);return [Math.atan2(x,y),x**y,x%y,Math.hypot(x,y),Math.hypot(x,y,x)].map(bf).join(' ')}
case 'sum':return bf(sumP(q.slice(1).map(fb)))}}).join('\n'))"""

def fb(b): return struct.unpack("<d", struct.pack("<q", b))[0]

def near(a, b):
    # V8's own trigonometry and powers are now and then one step away
    if a == b: return True
    if "nan" in (a, b): return False
    return abs(int(a) - int(b)) <= 1

def same(case, got, want):
    if got == want: return True
    if case[0] == "m1":
        g, w = got.split(), want.split()
        return len(g) == len(w) and all(near(x, y) if i in (0, 1, 2, 6) else x == y for i, (x, y) in enumerate(zip(g, w)))
    if case[0] == "m2":
        g, w = got.split(), want.split()
        return len(g) == len(w) and all(near(x, y) if i == 1 else x == y for i, (x, y) in enumerate(zip(g, w)))
    return False
