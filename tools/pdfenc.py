# Writes src/pdfenc.kry: the character sets PDF fonts name, and what their glyph names mean.
#   python -X utf8 tools/pdfenc.py
import pathlib, unicodedata
root = pathlib.Path(__file__).resolve().parent.parent

# the 229 first names of the CFF standard strings, in order (their number is their SID)
asc = "space exclam quotedbl numbersign dollar percent ampersand quoteright parenleft parenright asterisk plus comma hyphen period slash zero one two three four five six seven eight nine colon semicolon less equal greater question at".split()
asc += [chr(c) for c in range(65, 91)] + "bracketleft backslash bracketright asciicircum underscore quoteleft".split()
asc += [chr(c) for c in range(97, 123)] + "braceleft bar braceright asciitilde".split()
high = "exclamdown cent sterling fraction yen florin section currency quotesingle quotedblleft guillemotleft guilsinglleft guilsinglright fi fl endash dagger daggerdbl periodcentered paragraph bullet quotesinglbase quotedblbase quotedblright guillemotright ellipsis perthousand questiondown grave acute circumflex tilde macron breve dotaccent dieresis ring cedilla hungarumlaut ogonek caron emdash AE ordfeminine Lslash Oslash OE ordmasculine ae dotlessi lslash oslash oe germandbls".split()
rest = "onesuperior logicalnot mu trademark Eth onehalf plusminus Thorn onequarter divide brokenbar degree thorn threequarters twosuperior registered minus eth multiply threesuperior copyright Aacute Acircumflex Adieresis Agrave Aring Atilde Ccedilla Eacute Ecircumflex Edieresis Egrave Iacute Icircumflex Idieresis Igrave Ntilde Oacute Ocircumflex Odieresis Ograve Otilde Scaron Uacute Ucircumflex Udieresis Ugrave Yacute Ydieresis Zcaron aacute acircumflex adieresis agrave aring atilde ccedilla eacute ecircumflex edieresis egrave iacute icircumflex idieresis igrave ntilde oacute ocircumflex odieresis ograve otilde scaron uacute ucircumflex udieresis ugrave yacute ydieresis zcaron".split()
sids = [".notdef"] + asc + high + rest
assert len(sids) == 229, len(sids)

named = {}
def nm(n, u): named.setdefault(n, u)
for n, c in zip(asc, range(32, 127)): nm(n, {"quoteright": 0x2019, "quoteleft": 0x2018}.get(n, c))
hu = [0xA1,0xA2,0xA3,0x2044,0xA5,0x192,0xA7,0xA4,0x27,0x201C,0xAB,0x2039,0x203A,0xFB01,0xFB02,0x2013,0x2020,0x2021,0xB7,0xB6,0x2022,0x201A,0x201E,0x201D,0xBB,0x2026,0x2030,0xBF,0x60,0xB4,0x2C6,0x2DC,0xAF,0x2D8,0x2D9,0xA8,0x2DA,0xB8,0x2DD,0x2DB,0x2C7,0x2014,0xC6,0xAA,0x141,0xD8,0x152,0xBA,0xE6,0x131,0x142,0xF8,0x153,0xDF]
assert len(hu) == len(high)
for n, u in zip(high, hu): nm(n, u)
ru = [0xB9,0xAC,0xB5,0x2122,0xD0,0xBD,0xB1,0xDE,0xBC,0xF7,0xA6,0xB0,0xFE,0xBE,0xB2,0xAE,0x2212,0xF0,0xD7,0xB3,0xA9]
for n, u in zip(rest, ru): nm(n, u)
for n in rest[len(ru):]:
    base, mark = n[0], n[1:]
    full = "LATIN %s LETTER %s WITH %s" % ("CAPITAL" if base.isupper() else "SMALL", base.upper(), {"acute":"ACUTE","circumflex":"CIRCUMFLEX","dieresis":"DIAERESIS","grave":"GRAVE","ring":"RING ABOVE","tilde":"TILDE","cedilla":"CEDILLA","caron":"CARON"}[mark])
    nm(n, ord(unicodedata.lookup(full)))
# Latin names of the other European letters
def ord_one(c):
    if len(c) != 1: raise KeyError
    return ord(c)
marks = {"breve":"BREVE","macron":"MACRON","ogonek":"OGONEK","acute":"ACUTE","caron":"CARON","circumflex":"CIRCUMFLEX","dotaccent":"DOT ABOVE","commaaccent":"CEDILLA","cedilla":"CEDILLA","ring":"RING ABOVE","hungarumlaut":"DOUBLE ACUTE","dieresis":"DIAERESIS","tilde":"TILDE","grave":"GRAVE","slash":"STROKE"}
for base in "ACDEGHIJKLNORSTUWYZacdeghijklnorstuwyz":
    for mark, word in marks.items():
        try: nm(base + mark, ord_one(unicodedata.lookup("LATIN %s LETTER %s WITH %s" % ("CAPITAL" if base.isupper() else "SMALL", base.upper(), word))))
        except KeyError: pass
greek = "Alpha Beta Gamma Delta Epsilon Zeta Eta Theta Iota Kappa Lambda Mu Nu Xi Omicron Pi Rho Sigma Tau Upsilon Phi Chi Psi Omega".split()
codes = [c for c in range(0x391, 0x3AA) if c != 0x3A2]
for n, c in zip(greek, codes): nm(n, c); nm(n.lower(), c + 32)
nm("sigma1", 0x3C2); nm("theta1", 0x3D1); nm("phi1", 0x3D5); nm("omega1", 0x3D6); nm("Upsilon1", 0x3D2)
for n, u in {"nbspace":0xA0,"sfthyphen":0xAD,"Euro":0x20AC,"ff":0xFB00,"ffi":0xFB03,"ffl":0xFB04,"dotlessj":0x237,"quotereversed":0x201B,
    "universal":0x2200,"existential":0x2203,"suchthat":0x220B,"asteriskmath":0x2217,"congruent":0x2245,"therefore":0x2234,"perpendicular":0x22A5,"radicalex":0x203E,"similar":0x223C,"minute":0x2032,"lessequal":0x2264,"infinity":0x221E,"club":0x2663,"diamond":0x2666,"heart":0x2665,"spade":0x2660,"arrowboth":0x2194,"arrowleft":0x2190,"arrowup":0x2191,"arrowright":0x2192,"arrowdown":0x2193,"second":0x2033,"greaterequal":0x2265,"proportional":0x221D,"partialdiff":0x2202,"notequal":0x2260,"equivalence":0x2261,"approxequal":0x2248,"arrowvertex":0x23D0,"arrowhorizex":0x23AF,"carriagereturn":0x21B5,"aleph":0x2135,"Ifraktur":0x2111,"Rfraktur":0x211C,"weierstrass":0x2118,"circlemultiply":0x2297,"circleplus":0x2295,"emptyset":0x2205,"intersection":0x2229,"union":0x222A,"propersuperset":0x2283,"reflexsuperset":0x2287,"notsubset":0x2284,"propersubset":0x2282,"reflexsubset":0x2286,"element":0x2208,"notelement":0x2209,"angle":0x2220,"gradient":0x2207,"registerserif":0xAE,"copyrightserif":0xA9,"trademarkserif":0x2122,"product":0x220F,"radical":0x221A,"dotmath":0x22C5,"logicaland":0x2227,"logicalor":0x2228,"arrowdblboth":0x21D4,"arrowdblleft":0x21D0,"arrowdblup":0x21D1,"arrowdblright":0x21D2,"arrowdbldown":0x21D3,"lozenge":0x25CA,"angleleft":0x2329,"summation":0x2211,"angleright":0x232A,"integral":0x222B,"Delta":0x394,"Omega":0x3A9,
    "negationslash":0x338,"prime":0x2032,"bulletmath":0x2219,"openbullet":0x25E6,"minusplus":0x2213,"circledot":0x2299,"owner":0x220B,"mapsto":0x21A6,"asteriskcentered":0x2217,"lscript":0x2113,"triangle":0x25B3,"square":0x25A1,"filledsquare":0x25A0,"checkmark":0x2713,"nabla":0x2207}.items(): nm(n, u)
digits = "zero one two three four five six seven eight nine".split()
for i, d in enumerate(digits):
    nm(d + "oldstyle", 0x30 + i); nm(d + "superior", [0x2070,0xB9,0xB2,0xB3,0x2074,0x2075,0x2076,0x2077,0x2078,0x2079][i]); nm(d + "inferior", 0x2080 + i)

# Symbol, codes 32 to 255 (0: none)
S = "space exclam universal numbersign existential percent ampersand suchthat parenleft parenright asteriskmath plus comma minus period slash zero one two three four five six seven eight nine colon semicolon less equal greater question congruent Alpha Beta Chi Delta Epsilon Phi Gamma Eta Iota theta1 Kappa Lambda Mu Nu Omicron Pi Theta Rho Sigma Tau Upsilon sigma1 Omega Xi Psi Zeta bracketleft therefore bracketright perpendicular underscore radicalex alpha beta chi delta epsilon phi gamma eta iota phi1 kappa lambda mu nu omicron pi theta rho sigma tau upsilon omega1 omega xi psi zeta braceleft bar braceright similar".split()
H = "Euro Upsilon1 minute lessequal fraction infinity florin club diamond heart spade arrowboth arrowleft arrowup arrowright arrowdown degree plusminus second greaterequal multiply proportional partialdiff bullet divide notequal equivalence approxequal ellipsis arrowvertex arrowhorizex carriagereturn aleph Ifraktur Rfraktur weierstrass circlemultiply circleplus emptyset intersection union propersuperset reflexsuperset notsubset propersubset reflexsubset element notelement angle gradient registerserif copyrightserif trademarkserif product radical dotmath logicalnot logicaland logicalor arrowdblboth arrowdblleft arrowdblup arrowdblright arrowdbldown lozenge angleleft registersans copyrightsans trademarksans summation parenlefttp parenleftex parenleftbt bracketlefttp bracketleftex bracketleftbt bracelefttp braceleftmid braceleftbt braceex . angleright integral integraltp integralex integralbt parenrighttp parenrightex parenrightbt bracketrighttp bracketrightex bracketrightbt bracerighttp bracerightmid bracerightbt".split()
for n, u in zip("registersans copyrightsans trademarksans parenlefttp parenleftex parenleftbt bracketlefttp bracketleftex bracketleftbt bracelefttp braceleftmid braceleftbt braceex integraltp integralex integralbt parenrighttp parenrightex parenrightbt bracketrighttp bracketrightex bracketrightbt bracerighttp bracerightmid bracerightbt".split(),
    [0xAE,0xA9,0x2122,0x239B,0x239C,0x239D,0x23A1,0x23A2,0x23A3,0x23A7,0x23A8,0x23A9,0x23AA,0x2320,0x23AE,0x2321,0x239E,0x239F,0x23A0,0x23A4,0x23A5,0x23A6,0x23AB,0x23AC,0x23AD]): nm(n, u)
def uni(n): return {"comma":44,"space":32,"minus":0x2212,"radicalex":0x203E}.get(n, named.get(n, 0))
symbol = [0] * 256
for i, n in enumerate(S): symbol[32 + i] = uni(n)
for i, n in enumerate(H): symbol[160 + i] = uni(n) if n != "." else 0

standard = [0] * 256
for n, c in zip(asc, range(32, 127)): standard[c] = named[n]
for code, n in zip([161,162,163,164,165,166,167,168,169,170,171,172,173,174,175,177,178,179,180,182,183,184,185,186,187,188,189,191,193,194,195,196,197,198,199,200,202,203,205,206,207,208,225,227,232,233,234,235,241,245,248,249,250,251], high): standard[code] = named[n]
def codec(name): return [0 if c < 32 else ord(bytes([c]).decode(name, "replace")) % 0xFFFD for c in range(256)]
win = codec("cp1252"); mac = codec("mac_roman")
for c in (127, 129, 141, 143, 144, 157): win[c] = 0x2022

def rows(vals, per=16): return ",\n        ".join(", ".join(str(v) for v in vals[i:i + per]) for i in range(0, len(vals), per))
table = ";".join(f"{n} {u}" for n, u in sorted(named.items()))
out = ["// Made by tools/pdfenc.py. Do not edit. Character sets of PDF fonts. Prefix pe_.", ""]
for name, vals in (("standard", standard), ("winansi", win), ("macroman", mac), ("symbol", symbol)):
    out += [f"fn pe_{name}() -> [i64] {{", f"    return [{rows(vals)}]", "}"]
out += ["// glyph name and code point, \";\" between", "fn pe_named() -> str {"]
chunks = [table[i:i + 2000] for i in range(0, len(table), 2000)]
out += ["    let t: [str] = []"] + [f"    push(t, \"{c}\")" for c in chunks] + ["    return join(t, \"\")", "}"]
out += ["// the first names of the CFF standard strings, by their number", "fn pe_sids() -> str { return \"" + " ".join(sids) + "\" }", ""]
(root / "src/pdfenc.kry").write_text("\n".join(out), encoding="utf8", newline="\n")
print(len(named), "names")
