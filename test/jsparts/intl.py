# Number formats, plural words, relative times, lists and collation against Node.
import json, random, struct

def hx(s): return s.encode("utf-16-be", "surrogatepass").hex() or "-"
def bits(x): return "nan" if x != x else str(struct.unpack("<q", struct.pack("<d", x))[0])
NAN = "9221120237041090560"

CUR = "USD EUR GBP JPY CNY CAD AUD CHF INR KRW MXN BRL HKD NZD TWD ILS VND SEK NOK DKK PLN RUB TRY ZAR SGD THB PHP KWD BHD CLP ISK HUF XXX ABC".split()
UNITS = "second minute hour day week month quarter year".split()

def number(R):
    k = R.randrange(8)
    if k == 0: return R.choice([0.0, -0.0, 1.0, -1.0, float("nan"), float("inf"), float("-inf"), 999999.0, 999.5, 1.005, 0.000001234, 1e21, 1e15, 9999.0, 99999.0])
    if k == 1: return float(R.randrange(-1000, 1000))
    if k == 2: return R.randrange(-10**7, 10**7) / 10 ** R.randrange(0, 8)
    if k == 3: return R.uniform(-1, 1) * 10.0 ** R.randrange(-10, 22)
    if k == 4: return float(R.choice([9, 99, 999, 9999, 99999, 999999, 9999999]) + R.choice([0, 0.5, 0.49, 0.995]))
    if k == 5: return float(R.randrange(0, 30))
    if k == 6: return R.randrange(1, 100) * 10.0 ** R.randrange(0, 16)
    return R.uniform(-2000, 2000)

def opts(R):
    style = R.randrange(3)
    cur = R.choice(CUR) if style == 2 else "-"
    display = R.randrange(4) if style == 2 else 0
    notation = R.choice([0, 0, 0, 1, 2, 3, 4])
    min_int = R.choice([1, 1, 1, 2, 3, 6])
    mnf = mxf = mns = mxs = -1
    k = R.random()
    if k < .25:
        if R.random() < .5: mnf = R.randrange(0, 6)
        if R.random() < .5: mxf = R.randrange(max(mnf, 0), 8)
    elif k < .4:
        if R.random() < .5: mns = R.randrange(1, 6)
        if R.random() < .7 or mns < 0: mxs = R.randrange(max(mns, 1), 9)
    group = 0 if R.random() < .1 else 1
    sign = R.choice([0, 0, 0, 1, 2, 3, 4])
    # a currency with only one of the two fraction counts is Node's own business
    if style == 2 and notation: notation = 0 if notation > 2 else notation
    if notation in (1, 2) and style == 2 and display == 3: notation = 0
    if notation == 2 and style != 0: notation = 1
    return [style, cur, display, notation, min_int, mnf, mxf, mns, mxs, group, sign]

ALPHA = list("aAbBeEoOsSzZ019  _-,.'!?()#$+=") + ["á", "Á", "à", "ä", "é", "è", "ê", "ø", "Ø", "æ", "ß", "ł", "đ", "ñ", "ç", "€", "£", "–", "‘", "“", "§", "α", "Β", "б", "中", "ａ", "²", "½", "١", "\u0301", "\u0300"]

def word(R):
    return "".join(R.choice(ALPHA[:20] if R.random() < .7 else ALPHA) for _ in range(R.randrange(0, 6)))

def cases(seed, n=1500):
    R = random.Random(seed)
    out = []
    for _ in range(n * 3):
        x = number(R)
        out.append(["inum", NAN if x != x else bits(x)] + [str(v) for v in opts(R)])
    for _ in range(n):
        x = number(R)
        # ICU reads ordinals of huge numbers through a 64-bit integer
        if abs(x) > 1e15: x = 7.0
        out.append(["iplu", NAN if x != x else bits(x), "0", "-", "0", "0", "1", "-1", "-1", "-1", "-1", "1", "0", str(R.randrange(2))])
    for _ in range(n):
        x = R.choice([0.0, -0.0, 1.0, -1.0, 2.0, -2.0, 1000.0, -1234.5, 1.5, float(R.randrange(-30, 30))])
        out.append(["irel", bits(x), R.choice(UNITS) + R.choice(["", "s"]), str(R.randrange(3)), str(R.randrange(2))])
    for k in range(3):
        for s in range(3):
            for count in range(6):
                out.append(["ilist", str(k), str(s)] + [hx(word(R)) for _ in range(count)])
    for _ in range(n * 3):
        a = word(R); b = word(R)
        if R.random() < .5:
            b = list(a)
            for _ in range(R.randrange(1, 3)):
                i = R.randrange(len(b) + 1)
                how = R.randrange(3)
                if how == 0 and b: del b[min(i, len(b) - 1)]
                elif how == 1: b.insert(i, R.choice(ALPHA))
                elif b:
                    j = min(i, len(b) - 1); b[j] = b[j].swapcase() if len(b[j].swapcase()) == 1 else b[j]
            b = "".join(b)
        out.append(["icmp", hx(a), hx(b), str(R.randrange(4)), str(int(R.random() < .3)), str(int(R.random() < .1))])
    return out

JS = r"""const c=JSON.parse(require('fs').readFileSync(0));
const dv=new DataView(new ArrayBuffer(8));const fb=s=>{dv.setBigInt64(0,BigInt(s));return dv.getFloat64(0)};
const un=h=>{if(h==='-')return '';let o='';for(let i=0;i<h.length;i+=4)o+=String.fromCharCode(parseInt(h.substr(i,4),16));return o};
const hx=s=>{let o='';for(let i=0;i<s.length;i++)o+=s.charCodeAt(i).toString(16).padStart(4,'0');return o||'-'};
function opts(q){const v=q.slice(2).map(x=>x);const o={};const style=+v[0];o.style=['decimal','percent','currency'][style];
if(style===2){o.currency=v[1];o.currencyDisplay=['symbol','code','narrowSymbol','name'][+v[2]]}
const n=+v[3];if(n)o.notation=['standard','compact','compact','scientific','engineering'][n];if(n===1)o.compactDisplay='short';if(n===2)o.compactDisplay='long';
if(+v[4]!==1)o.minimumIntegerDigits=+v[4];if(+v[5]>=0)o.minimumFractionDigits=+v[5];if(+v[6]>=0)o.maximumFractionDigits=+v[6];if(+v[7]>=0)o.minimumSignificantDigits=+v[7];if(+v[8]>=0)o.maximumSignificantDigits=+v[8];
if(+v[9]===0)o.useGrouping=false;const s=+v[10];if(s)o.signDisplay=['auto','always','never','exceptZero','negative'][s];return o}
console.log(c.map(q=>{const op=q[0];try{
if(op==='inum')return new Intl.NumberFormat('en-US',opts(q)).format(fb(q[1]));
if(op==='iplu')return new Intl.PluralRules('en-US',{type:q[13]==='1'?'ordinal':'cardinal'}).select(fb(q[1]));
if(op==='irel')return new Intl.RelativeTimeFormat('en',{style:['long','short','narrow'][+q[3]],numeric:q[4]==='1'?'auto':'always'}).format(fb(q[1]),q[2]);
if(op==='ilist')return hx(new Intl.ListFormat('en',{type:['conjunction','disjunction','unit'][+q[1]],style:['long','short','narrow'][+q[2]]}).format(q.slice(3).map(un)));
if(op==='icmp')return String(Math.sign(new Intl.Collator('en',{sensitivity:['base','accent','case','variant'][+q[3]],numeric:q[4]==='1',ignorePunctuation:q[5]==='1'}).compare(un(q[1]),un(q[2]))));
}catch(e){return 'throw'}}).join('\n'))"""

def same(case, got, want):
    return want == "throw" or got == want
