# Intl and the toLocale methods against Node (full ICU), which is only the judge here.
#   python test/jsparts/intl.py <script runner> [seed]     runs both and compares line by line
# check.py uses cases/JS/same for the order of texts, which has its own entrance.
import json, random, sys, subprocess, pathlib, tempfile, collections

def hx(s): return s.encode("utf-16-be", "surrogatepass").hex() or "-"

ALPHA = list("aAbBeEoOsSzZ019  _-,.'!?()#$+=") + ["á", "Á", "à", "ä", "é", "è", "ê", "ø", "Ø", "æ", "ß", "ł", "đ", "ñ", "ç", "€", "£", "–", "‘", "“", "§", "α", "Β", "б", "中", "ａ", "²", "½", "١", "\u0301", "\u0300"]

def word(R):
    return "".join(R.choice(ALPHA[:20] if R.random() < .7 else ALPHA) for _ in range(R.randrange(0, 6)))

def cases(seed, n=1500):
    R = random.Random(seed)
    out = []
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
const un=h=>{if(h==='-')return '';let o='';for(let i=0;i<h.length;i+=4)o+=String.fromCharCode(parseInt(h.substr(i,4),16));return o};
console.log(c.map(q=>String(Math.sign(new Intl.Collator('en',{sensitivity:['base','accent','case','variant'][+q[3]],numeric:q[4]==='1',ignorePunctuation:q[5]==='1'}).compare(un(q[1]),un(q[2]))))).join('\n'))"""

def same(case, got, want):
    return got == want

# --- the script both run -----------------------------------------------------

LOCALES = ["en-US", "en-GB", "de-DE", "fr-FR", "es-ES", "it-IT", "pt-BR", "pt-PT", "nl-NL", "sv-SE", "da-DK", "nb-NO", "fi-FI", "pl-PL", "cs-CZ", "sk-SK", "hu-HU", "ro-RO", "el-GR", "tr-TR", "ru-RU", "uk-UA", "bg-BG", "hr-HR", "sr-RS", "sl-SI", "et-EE", "lv-LV", "lt-LT", "he-IL", "ar", "fa-IR", "hi-IN", "bn-BD", "th-TH", "vi-VN", "id-ID", "ms-MY", "ja-JP", "ko-KR", "zh-CN", "zh-TW"]
CUR = "USD EUR GBP JPY CNY CAD AUD CHF INR KRW MXN BRL HKD NZD TWD ILS VND SEK NOK DKK PLN RUB TRY ZAR SGD THB PHP KWD BHD CLP ISK HUF XXX".split()
UNITS = "acre bit byte celsius centimeter day degree fahrenheit fluid-ounce foot gallon gigabit gigabyte gram hectare hour inch kilobit kilobyte kilogram kilometer liter megabit megabyte meter microsecond mile mile-scandinavian milliliter millimeter millisecond minute month nanosecond ounce percent petabyte pound second stone terabit terabyte week yard year kilometer-per-hour mile-per-hour meter-per-second byte-per-second".split()
ZONES = ["UTC", "America/New_York", "Europe/Berlin", "Europe/London", "Asia/Tokyo", "Asia/Kolkata", "America/Los_Angeles", "America/Chicago", "Australia/Sydney", "Pacific/Auckland", "Europe/Moscow", "America/Sao_Paulo", "+05:30", "Asia/Shanghai", "Europe/Paris", "America/Denver", "America/Anchorage", "Pacific/Honolulu", "Asia/Dubai", "Africa/Cairo"]

def number(R):
    k = R.randrange(8)
    if k == 0: return R.choice(["0", "-0", "1", "-1", "NaN", "Infinity", "-Infinity", "999999", "999.5", "1.005", "0.000001234", "1e21", "1e15", "9999", "99999"])
    if k == 1: return str(R.randrange(-1000, 1000))
    if k == 2: return repr(R.randrange(-10**7, 10**7) / 10 ** R.randrange(0, 8))
    if k == 3: return repr(R.uniform(-1, 1) * 10.0 ** R.randrange(-10, 22))
    if k == 4: return repr(R.choice([9, 99, 999, 9999, 99999, 999999]) + R.choice([0, 0.5, 0.49, 0.995]))
    if k == 5: return str(R.randrange(0, 30))
    if k == 6: return str(R.randrange(1, 100) * 10 ** R.randrange(0, 16))
    return repr(R.uniform(-2000, 2000))

def numopts(R):
    o = {}
    style = R.choice(["decimal", "decimal", "percent", "currency", "unit"])
    if style != "decimal": o["style"] = style
    if style == "currency":
        o["currency"] = R.choice(CUR)
        o["currencyDisplay"] = R.choice(["symbol", "code", "narrowSymbol", "name"])
        if R.random() < .2: o["currencySign"] = "accounting"
    if style == "unit":
        o["unit"] = R.choice(UNITS)
        o["unitDisplay"] = R.choice(["short", "narrow", "long"])
    n = R.choice(["standard"] * 5 + ["compact", "compact", "scientific", "engineering"])
    if n != "standard": o["notation"] = n
    if n == "compact" and R.random() < .5: o["compactDisplay"] = "long"
    if R.random() < .1: o["minimumIntegerDigits"] = R.choice([2, 3, 6])
    k = R.random()
    if k < .2:
        a = R.randrange(0, 5)
        if R.random() < .5: o["minimumFractionDigits"] = a
        o["maximumFractionDigits"] = R.randrange(a, 7)
    elif k < .3:
        a = R.randrange(1, 5)
        if R.random() < .5: o["minimumSignificantDigits"] = a
        o["maximumSignificantDigits"] = R.randrange(a, 9)
    if R.random() < .1: o["useGrouping"] = R.choice([False, "always", "min2", "auto"])
    if R.random() < .2: o["signDisplay"] = R.choice(["always", "never", "exceptZero", "negative"])
    if R.random() < .15: o["roundingMode"] = R.choice(["ceil", "floor", "expand", "trunc", "halfCeil", "halfFloor", "halfTrunc", "halfEven"])
    if R.random() < .05: o["trailingZeroDisplay"] = "stripIfInteger"
    return o

def dateopts(R):
    o = {}
    k = R.random()
    if k < .3:
        if R.random() < .75: o["dateStyle"] = R.choice(["full", "long", "medium", "short"])
        if R.random() < .5 or not o: o["timeStyle"] = R.choice(["full", "long", "medium", "short"])
    elif k < .9:
        for name, values, p in (("weekday", ["long", "short", "narrow"], .25), ("era", ["short", "long"], .04),
                                ("year", ["numeric", "2-digit"], .5), ("month", ["numeric", "2-digit", "long", "short", "narrow"], .55),
                                ("day", ["numeric", "2-digit"], .5), ("hour", ["numeric", "2-digit"], .3),
                                ("minute", ["numeric", "2-digit"], .25), ("second", ["numeric", "2-digit"], .15),
                                ("timeZoneName", ["short", "long", "shortOffset", "longOffset"], .1)):
            if R.random() < p: o[name] = R.choice(values)
    if R.random() < .15: o["hour12"] = R.random() < .5
    o["timeZone"] = R.choice(ZONES)
    return o

def moment(R):
    k = R.randrange(4)
    if k == 0: return R.randrange(0, 2000000000000)
    if k == 1: return R.randrange(1700000000000, 1900000000000)
    if k == 2: return R.choice([0, 946684799999, 1710053999999, 1710054000000, 1730613600000, 1729987200000, 1743296400000, 1767225600000])
    return R.randrange(300000000000, 1700000000000)

def script(seed, per):
    R = random.Random(seed)
    L = ["var out = typeof print == 'function' ? print : function (s) { console.log(s) };",
         "function t(n, f) { var v; try { v = JSON.stringify(f()) } catch (e) { v = 'throws ' + e.name } out(n + ' ' + v) }"]
    k = 0
    def add(kind, expr):
        nonlocal k
        k += 1
        L.append("t('%s:%d', function () { return %s });" % (kind, k, expr))
    J = json.dumps
    for loc in LOCALES:
        l = J(loc)
        share = 1 if loc == "en-US" else 12
        for _ in range(per // share):
            add("number", "new Intl.NumberFormat(%s, %s).format(%s)" % (l, J(numopts(R)), number(R)))
        for _ in range(per // share // 4):
            add("toLocaleString", "(%s).toLocaleString(%s)" % (number(R), l))
            add("bigint", "(%dn).toLocaleString(%s)" % (R.randrange(-10**30, 10**30), l))
        for _ in range(per // share):
            add("date", "new Intl.DateTimeFormat(%s, %s).format(%d)" % (l, J(dateopts(R)), moment(R)))
        for _ in range(per // share // 4):
            o = J({"timeZone": R.choice(ZONES)})
            add("dateLocale", "new Date(%d).%s(%s, %s)" % (moment(R), R.choice(["toLocaleString", "toLocaleDateString", "toLocaleTimeString"]), l, o))
        for _ in range(per // share // 8):
            o = dateopts(R)
            a = moment(R)
            b = a + R.choice([0, 1000, 3600000, 7200000, 40000000, 86400000 * 2, 86400000 * 45, 86400000 * 400])
            add("dateRange", "new Intl.DateTimeFormat(%s, %s).formatRange(%d, %d)" % (l, J(o), a, b))
            add("dateParts", "new Intl.DateTimeFormat(%s, %s).formatToParts(%d)" % (l, J(o), a))
        for _ in range(per // share // 8):
            o = numopts(R)
            a = number(R); b = number(R)
            add("numberParts", "new Intl.NumberFormat(%s, %s).formatToParts(%s)" % (l, J(o), a))
            add("numberRange", "new Intl.NumberFormat(%s, %s).formatRange(%s, %s)" % (l, J(o), a, b))
        for x in [0, 1, 2, 3, 4, 5, 10, 11, 12, 13, 21, 22, 23, 100, 101, 111, 1.5, 0.5, 1000000, -1]:
            add("plural", "new Intl.PluralRules(%s).select(%r)" % (l, x))
            add("ordinal", "new Intl.PluralRules(%s, {type: 'ordinal'}).select(%r)" % (l, x))
        for unit in "second minute hour day week month quarter year".split():
            for style in ["long", "short", "narrow"]:
                for x in ["1", "-1", "0", R.choice(["2", "-5", "1234.5", "-0"])]:
                    add("relative", "new Intl.RelativeTimeFormat(%s, {style: '%s', numeric: '%s'}).format(%s, '%s')" % (l, style, R.choice(["always", "auto"]), x, unit))
        for kind in ["conjunction", "disjunction", "unit"]:
            for style in ["long", "short", "narrow"]:
                for count in range(5):
                    add("list", "new Intl.ListFormat(%s, {type: '%s', style: '%s'}).format(%s)" % (l, kind, style, J([word(R) for _ in range(count)])))
    for loc in LOCALES[1:]:
        for _ in range(20):
            a = word(R); b = word(R)
            add("collate", "Math.sign(new Intl.Collator(%s).compare(%s, %s))" % (J(loc), J(a), J(b)))
        for kind, codes in (("language", "en de fr es ja zh"), ("region", "US GB DE FR JP CN"), ("currency", "USD EUR JPY GBP CHF")):
            for c in codes.split():
                add("names", "new Intl.DisplayNames(%s, {type: '%s'}).of('%s')" % (J(loc), kind, c))
    for _ in range(per // 4):
        a = word(R); b = word(R)
        if R.random() < .5: b = a.swapcase()
        add("localeCompare", "Math.sign(%s.localeCompare(%s))" % (J(a), J(b)))
    words = ["the", "Quick", "3.14", "can't", "e.g.", "U.S.", "1,000", "hello_world", "né", "👨‍👩‍👧", "🇺🇸", "नमस्ते", "한글", "\r\n", " ", "  ", ". ", "! ", "? ", ", ", ": ", "\"", "(", ")", "-", "a", "Dr. ", "x2"]
    for _ in range(per // 4):
        text = "".join(R.choice(words) for _ in range(R.randrange(1, 9)))
        g = R.choice(["grapheme", "word", "sentence"])
        add("segment", "Array.from(new Intl.Segmenter('en', {granularity: '%s'}).segment(%s), function (s) { return s.segment + (s.isWordLike ? '+' : '') })" % (g, J(text)))
    for tag in ["en", "en-US", "zh-TW", "und", "und-RU", "de-Latn-DE-u-ca-buddhist-nu-latn", "sr-Latn", "iw", "EN-latn-us", "fr-CA-u-hc-h23-kn", "x", "en_US", "ja-JP-x-abc"]:
        for what in ["toString()", "baseName", "language", "script", "region", "maximize().toString()", "minimize().toString()", "calendar", "hourCycle", "numeric"]:
            add("locale", "new Intl.Locale(%s).%s" % (J(tag), what))
    for kind, codes in (("language", "en en-GB de fr zh-Hant pt-BR ja ru xx"), ("region", "US GB DE FR JP CN 419 ZZ"), ("currency", "USD EUR JPY GBP CHF XTS"), ("script", "Latn Cyrl Hans Arab"), ("calendar", "gregory roc"), ("dateTimeField", "era year month day hour")):
        for c in codes.split():
            add("names", "new Intl.DisplayNames('en', {type: '%s'}).of('%s')" % (kind, c))
    return "\n".join(L) + "\n", k

def run(exe, seed=1, per=1200):
    text, n = script(seed, per)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="intl-"))
    src = tmp / "cases.js"
    src.write_text(text, encoding="utf-8")
    def lines(cmd):
        r = subprocess.run(cmd, capture_output=True, timeout=600)
        return [x for x in r.stdout.decode("utf-8", "replace").replace("\r", "").split("\n") if x]
    want = lines(["node", str(src)])
    got = lines([str(pathlib.Path(exe).resolve()), str(src)])
    src.unlink(); tmp.rmdir()
    total = collections.Counter()
    good = collections.Counter()
    bad = collections.defaultdict(list)
    have = {g.split(" ", 1)[0]: g for g in got if " " in g}
    for w in want:
        name = w.split(" ", 1)[0]
        kind = name.split(":")[0]
        total[kind] += 1
        g = have.get(name, name + " (nothing)")
        if g == w: good[kind] += 1
        else: bad[kind].append((name, g[len(name) + 1:], w[len(name) + 1:]))
    code = {l.split("'")[1]: l for l in text.split("\n") if l.startswith("t('")}
    for kind in sorted(total):
        print("%-16s %5d/%d" % (kind, good[kind], total[kind]))
        for name, g, w in bad[kind][:int(__import__("os").environ.get("SHOW", "3"))]:
            print("   ", ascii(code[name].split("return ", 1)[1][:-4])[1:-1][:230])
            print("      got ", ascii(g)[:200])
            print("      want", ascii(w)[:200])
    print("total %d/%d = %.2f %%" % (sum(good.values()), sum(total.values()), 100 * sum(good.values()) / sum(total.values())))
    if len(want) != n: print("node printed", len(want), "of", n)

if __name__ == "__main__":
    run(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
