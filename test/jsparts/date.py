# Dates against Node (same computer, same time zone).
import json, random, struct, sys

def hx(s): return s.encode("utf-16-be", "surrogatepass").hex() or "-"
def bits(x): return "nan" if x != x else str(struct.unpack("<q", struct.pack("<d", x))[0])
NAN = "9221120237041090560"

MON = ["jan","Feb","MARCH","April","may","June","jul","Aug","Sep","October","nov","December","Janu","xyz"]
def date_text(R):
    n = lambda a, b, w=0: str(R.randrange(a, b)).zfill(w)
    k = R.randrange(9)
    y = R.choice([n(1970, 2101), n(1970, 2101), n(0, 3000, 4), n(0, 100, 2), "+0" + n(10000, 99999), "-000001", "-000000"])
    if k < 3:
        s = y if k == 0 else R.choice([n(1970, 2101), y])
        if R.random() < .9:
            s += "-" + n(0, 14, 2)
            if R.random() < .9: s += "-" + n(0, 33, 2)
        if R.random() < .7:
            s += R.choice(["T", "T", " ", "t"]) + n(0, 26, 2) + ":" + n(0, 61, 2)
            if R.random() < .6:
                s += ":" + n(0, 61, 2)
                if R.random() < .5: s += "." + n(0, 10**R.randrange(1, 7))
            s += R.choice(["", "", "Z", "z", "+05:30", "-0800", "+25:00", "-09:00", " GMT", "+9", "UTC"])
        return s
    wd = R.choice(["", "", "Mon", "Tuesday,", "Sun ", "foo "])
    m = R.choice(MON); d = n(0, 34); y = R.choice([n(1970, 2101), n(1970, 2101), n(0, 100), n(100, 300), "-12", "+2020"])
    t = R.choice(["", " " + n(0, 25) + ":" + n(0, 61), " 10:20:30", " 10:20:30.5", " 12:00 AM", " 3:4:5 pm", " 13:00 pm", " 24:00:00", " 10:", " 10:20:30:40"])
    z = R.choice(["", "", " GMT", " UTC", " Z", " GMT+0200", " GMT-09:00", " +0530", " -8", " GMT+1", " EST", " PST", " (comment)", " (a (b) c", " xx", " +12:34"])
    if k == 3: s = f"{wd} {m} {d} {y}{t}{z}"
    elif k == 4: s = f"{wd} {d} {m} {y}{t}{z}"
    elif k == 5: s = f"{n(0,14)}/{d}/{y}{t}{z}"
    elif k == 6: s = f"{wd}, {d}-{m}-{y}{t}{z}"
    elif k == 7: s = f"{n(0,2101)}{R.choice(['-','/','.',' '])}{n(0,14)}{R.choice(['-','/','.',' '])}{n(0,33)}{t}{z}"
    else:
        s = f"{wd} {m} {d} {y}{t}{z}"
        s = list(s)
        for _ in range(R.randrange(1, 4)):
            i = R.randrange(len(s) + 1)
            if R.random() < .5 and s: del s[min(i, len(s) - 1)]
            else: s.insert(i, R.choice(list("0123456789:-+./ (),TZamgx")))
        s = "".join(s)
    return s.strip() if R.random() < .7 else s

def moment(R):
    k = R.randrange(8)
    if k == 0: return float("nan")
    if k == 1: return float(R.randrange(-8640000000000000, 8640000000000001))
    if k == 2: return R.choice([0.0, -1.0, 8640000000000000.0, -8640000000000000.0, 951782400000.0, -62167219200000.0, 253402300800000.0])
    if k == 3:  # near a change of the clocks
        import datetime
        y = R.randrange(1970, 2040)
        mo, d = R.choice([(3, 8), (3, 11), (4, 3), (10, 28), (11, 4)])
        t = datetime.datetime(y, mo, d, tzinfo=datetime.timezone.utc).timestamp()
        return float(int(t * 1000) + R.randrange(-8 * 86400000, 8 * 86400000, 900000))
    return float(R.randrange(0, 4100000000000))

def cases(seed, n=1500):
    R = random.Random(seed)
    out = []
    for _ in range(n * 3):
        out.append(["dp", hx(date_text(R))])
    for _ in range(n):
        t = moment(R)
        out.append(["ds", NAN if t != t else bits(t)])
    # every combination of fields
    for wd in range(4):
        for yr in range(3):
            for mo in range(6):
                for dy in range(3):
                    out.append(["dl", bits(1.0e12 + 86400000 * R.randrange(9000)), str(1 if wd + yr + mo + dy else 0), str(wd), str(yr), str(mo), str(dy), "0", "0", "0", "-1", "0", "0", "0", "1"])
    for hr in range(3):
        for mi in range(3):
            for se in range(3):
                for h12 in (-1, 0, 1):
                    out.append(["dl", bits(1.0e12 + 3600000 * R.randrange(9000) + 3000 * R.randrange(20)), "0", "0", "0", "0", "0", str(hr), str(mi), str(se), str(h12), "0", "0", "0", "1"])
    for _ in range(n * 3):
        t = float(R.randrange(0, 4100000000000)) if R.random() < .9 else float(R.randrange(-2000000000000, 0))
        what = R.randrange(3)
        o = [0] * 12
        o[7] = -1
        styles = R.random() < .2
        if styles:
            if what != 2: o[9] = R.randrange(5)
            if what != 1: o[10] = R.randrange(5)
        else:
            if R.random() < .75:
                if R.random() < .3: o[0] = R.randrange(4)
                if R.random() < .5: o[1] = R.randrange(3)
                if R.random() < .5: o[2] = R.randrange(6)
                if R.random() < .5: o[3] = R.randrange(3)
                if R.random() < .35: o[4] = R.randrange(3)
                if R.random() < .35: o[5] = R.randrange(3)
                if R.random() < .3: o[6] = R.randrange(3)
                if R.random() < .25: o[8] = R.randrange(3)
        if R.random() < .3: o[7] = R.randrange(2)
        o[11] = R.randrange(2)
        # before 1970 only UTC: the zone table starts there
        if t < 86400000: o[11] = 1
        out.append(["dl", bits(t), str(what)] + [str(v) for v in o])
    return out

JS = r"""const c=JSON.parse(require('fs').readFileSync(0));
const dv=new DataView(new ArrayBuffer(8));const fb=s=>{dv.setBigInt64(0,BigInt(s));return dv.getFloat64(0)};const bf=x=>{if(x!==x)return 'nan';dv.setFloat64(0,x);return dv.getBigInt64(0).toString()};
const un=h=>{if(h==='-')return '';let o='';for(let i=0;i<h.length;i+=4)o+=String.fromCharCode(parseInt(h.substr(i,4),16));return o};
const W=[,'narrow','short','long','numeric','2-digit'],N=[,'numeric','2-digit'],S=[,'full','long','medium','short'];
console.log(c.map(q=>{const op=q[0];
if(op==='dp')return bf(Date.parse(un(q[1])));
const t=fb(q[1]),d=new Date(t);
if(op==='ds'){let iso='';try{iso=d.toISOString()}catch(e){}
// the local time t read as UTC
let u=NaN;if(t===t){const x=new Date(0);x.setUTCFullYear(2000);const p=new Date(t);if(!isNaN(p)){const l=new Date(2000,0,1);l.setFullYear(p.getUTCFullYear(),p.getUTCMonth(),p.getUTCDate());l.setHours(p.getUTCHours(),p.getUTCMinutes(),p.getUTCSeconds(),p.getUTCMilliseconds());u=l.getTime()}}
return [d.toString(),d.toUTCString(),iso,d.toDateString(),bf(d.getTimezoneOffset()),bf(u)].join('|')}
const what=+q[2],o={};const v=q.slice(3).map(Number);
const names=['weekday','year','month','day','hour','minute','second'];
names.forEach((n,i)=>{if(v[i])o[n]=(n==='weekday'||n==='month')?W[v[i]]:N[v[i]]});
if(v[7]>=0)o.hour12=!!v[7];if(v[8])o.timeZoneName=['','short','long'][v[8]];if(v[9])o.dateStyle=S[v[9]];if(v[10])o.timeStyle=S[v[10]];if(v[11])o.timeZone='UTC';
try{return d[['toLocaleString','toLocaleDateString','toLocaleTimeString'][what]]('en-US',o)}catch(e){return 'throw'}}).join('\n'))"""

def same(case, got, want):
    if case[0] == "ds":
        g, w = got.split("|"), want.split("|")
        t = float("nan") if case[1] == NAN else struct.unpack("<d", struct.pack("<q", int(case[1])))[0]
        if len(g) != len(w): return False
        if t == t and not t >= 86400000:
            # outside the zone table only the UTC forms can agree
            return g[1:3] == w[1:3]
        return g == w
    if want == "throw": return True
    if case[0] == "dp" and got != want and "nan" not in (got, want):
        # before 1970 Node knows local times the Windows table does not
        g, w = (struct.unpack("<d", struct.pack("<q", int(v)))[0] for v in (got, want))
        return w < 86400000 and abs(g - w) <= (90000000 if w < -2208988800000 else 3600000)
    return got == want
