# Regular expressions (syntax, messages and matches) against Node.
import json, random

def hx(s): return s.encode("utf-16-be", "surrogatepass").hex() or "-"
R = random.Random(1)
ALPH=["a","b","c","A","B","1","2"," ","\n","_",".","-","é","É","ſ","K","k","s","S","σ","Σ","ς","\U0001F600","\ud83d","\ude00","{","}","]"]
ATOMS=["a","b","c","1",".","\\d","\\w","\\s","\\b","\\B","\\D","\\W","\\S","[ab]","[^a]","[a-c]","[\\d-z]","^","$","é","É","ſ","k","s","σ","\U0001F600","[\U0001F600a]","\\u{61}","\\u0061","\\x41","\\1","\\2","\\k<n>","\\p{L}","\\p{Lu}","\\P{L}","[\\p{Greek}--[α]]","\\p{Script=Greek}","{","}","]","\\n","\\0","\\cJ","\\c","\\q","[\\q{ab|c|}]","[[a-z]&&[^b]]","[\\w--\\d]","\\/","\\.","\\-","(?i:a)","(?-i:a)","[]","[^]","-",",","\\p{RGI_Emoji}","[\\c_]","\\8"]
def gen(d=0):
    out=[]
    for _ in range(R.randrange(1,5)):
        x=R.random()
        if x<0.18 and d<3:
            kind=R.choice(["(","(?:","(?=","(?!","(?<=","(?<!","(","(?<n>","(?<m>"])
            t=kind+gen(d+1)+")"
        else: t=R.choice(ATOMS)
        if R.random()<0.3: t+=R.choice(["*","+","?","*?","+?","??","{2}","{1,3}","{0,}","{2,}?","{,1}","{3,1}"])
        out.append(t)
        if R.random()<0.12: out.append("|")
    return "".join(out)
def damaged():
    s=gen()
    s=list(s)
    for _ in range(R.randrange(1,4)):
        i=R.randrange(len(s)+1)
        if R.random()<0.5 and s: del s[min(i,len(s)-1)]
        else: s.insert(i,R.choice(list("()[]{}*+?|\\^$-.<>=!:,1aik&") ))
    return "".join(s)
FLAGS=["","i","m","s","u","iu","v","iv","g","y","gu","ims"]

def cases(seed, count=8000):
    R.seed(seed)
    out = []
    for n in range(count):
        p = gen() if n % 3 else damaged()
        f = R.choice(FLAGS)
        t = "".join(R.choice(ALPH[:8] if R.random() < 0.6 else ALPH) for _ in range(R.randrange(0, 9)))
        start = R.randrange(0, len(t.encode("utf-16-le", "surrogatepass")) // 2 + 1) if R.random() < 0.3 else 0
        # V8 lets some repeated group names pass that the standard refuses
        if p.count("(?<n>") > 1 or p.count("(?<m>") > 1: continue
        out.append([p, f, t, start])
    return out

def lines(cs): return [["re", hx(p), hx(f), hx(t), str(s)] for p, f, t, s in cs]

JS = r"""const c=JSON.parse(require('fs').readFileSync(0));const h=s=>{let o='';for(let i=0;i<s.length;i++)o+=s.charCodeAt(i).toString(16).padStart(4,'0');return o||'-'};
console.log(c.map(([p,f,t,st])=>{let r;try{r=new RegExp(p,f.includes('d')?f:f+'d')}catch(e){return JSON.stringify('error '+e.message.replace(/^Invalid regular expression: /,'').replace(/\/([a-z]*)d([a-z]*): /,'/$1$2: '))}
r=new RegExp(p,f+'d'+(f.includes('g')||f.includes('y')?'':'g'));r.lastIndex=st;const m=r.exec(t);if(!m)return '"null"';let o=[];for(const x of m.indices){o.push(x?x[0]:-1,x?x[1]:-1)}return JSON.stringify(o.join(' '))}).join('\n'))"""

def same(case, got, line):
    want = json.loads(line)
    if got != "null" and not got.startswith("error"): got = " ".join(x for x in got.split(" ") if "=" not in x)
    if got == want: return True
    # half a surrogate pair in a message cannot be carried back
    return want.startswith("error") and got.startswith("error") and max(case[0] or " ") >= "\ud800"
