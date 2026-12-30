# Upper, lower and the four normal forms against Node.
import random

def hx(s): return s.encode("utf-16-be", "surrogatepass").hex() or "-"

def strings(seed, count=2500):
    random.seed(seed)
    pool=[chr(c) for c in range(0x20,0x300)]+[chr(c) for c in range(0x300,0x370)]+list("ΑΒΓΔΣσςΟ.' ︎’ǅǈﬁﬂİIi̇ͅ")+[chr(random.randrange(0x110000)) for _ in range(3000)]+[chr(c) for c in (0x1100,0x1161,0x11a8,0xac00,0xac01,0x0f73,0x0f71,0x0f72,0x1d15e,0x2126,0x212b,0xfdfa,0x3300,0x1e9b,0x323,0x307,0x3d5)]
    cases=[]
    for i in range(count):
        s="".join(random.choice(pool[:900] if i%2 else pool) for _ in range(random.randrange(1,12)))
        s=s.encode("utf-16","surrogatepass").decode("utf-16","surrogatepass")
        cases.append(s)
    return cases

JS = """const c=JSON.parse(require('fs').readFileSync(0));const h=s=>{let o='';for(let i=0;i<s.length;i++)o+=s.charCodeAt(i).toString(16).padStart(4,'0');return o||'-'};
console.log(c.map(s=>[h(s.toUpperCase()),h(s.toLowerCase()),h(s.normalize('NFC')),h(s.normalize('NFD')),h(s.normalize('NFKC')),h(s.normalize('NFKD'))].join(' ')).join('\\n'))"""

def cases(seed, count=2500):
    out = []
    for s in strings(seed, count):
        out += [f"up {hx(s)}", f"low {hx(s)}"] + [f"norm {f} {hx(s)}" for f in (0, 1, 2, 3)]
    return [c.split(" ") for c in out]
