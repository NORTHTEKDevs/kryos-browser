"""Writers of the test films: MP4 (plain and in fragments), WebM, ADTS, MP3, WAV out of the streams enc.exe made.
They are our own, so what a reader has to find is known from the writing."""
import struct

def units(path):
    d = open(path, "rb").read(); out = []; p = 0
    while p + 4 <= len(d):
        n = struct.unpack_from("<I", d, p)[0]; out.append(d[p + 4:p + 4 + n]); p += 4 + n
    return out

def nals(b):
    out = []; i = 0; start = None
    while i + 3 <= len(b):
        if b[i:i + 3] == b"\0\0\1":
            if start is not None: out.append(b[start:i].rstrip(b"\0"))
            i += 3; start = i
        else: i += 1
    if start is not None: out.append(b[start:])
    return out

def avc(path):
    """(avcC, [(data, key)]) of an Annex B stream."""
    sps = pps = None; out = []
    for u in units(path):
        body = b""; key = False
        for n in nals(u):
            t = n[0] & 31
            if t == 7: sps = sps or n
            elif t == 8: pps = pps or n
            elif t == 9: pass
            else:
                key = key or t == 5; body += struct.pack(">I", len(n)) + n
        if body: out.append((body, key))
    avcc = bytes([1]) + sps[1:4] + bytes([0xFF, 0xE1]) + struct.pack(">H", len(sps)) + sps + b"\x01" + struct.pack(">H", len(pps)) + pps
    return avcc, out

def box(kind, *parts):
    b = b"".join(parts)
    return struct.pack(">I4s", len(b) + 8, kind.encode("latin1")) + b
def full(kind, version, flags, *parts): return box(kind, struct.pack(">I", version << 24 | flags), *parts)
def u32(*v): return struct.pack(">%dI" % len(v), *[x & 0xFFFFFFFF for x in v])

class Track:
    def __init__(s, kind, codec, samples, scale, dur, **kw):
        # samples: [(data, key)] or [(data, key, composition offset)]
        s.kind, s.codec, s.scale, s.dur = kind, codec, scale, dur
        s.samples = [(x[0], x[1], x[2] if len(x) > 2 else 0) for x in samples]
        s.width = kw.get("width", 0); s.height = kw.get("height", 0); s.rate = kw.get("rate", 0); s.chans = kw.get("chans", 0)
        s.conf = kw.get("conf", b""); s.shift = kw.get("shift", 0)

def desc(tag, body): return bytes([tag, 0x80, 0x80, 0x80, len(body)]) + body
def entry(t):
    if t.kind == "video":
        head = bytes(6) + struct.pack(">H", 1) + bytes(16) + struct.pack(">HH", t.width, t.height) + u32(0x480000, 0x480000, 0) + struct.pack(">H", 1) + bytes(32) + struct.pack(">Hh", 24, -1)
        if t.codec == "h264": return box("avc1", head, box("avcC", t.conf))
        if t.codec == "vp9": return box("vp09", head, full("vpcC", 1, 0, bytes([0, 10, 0x82, 2, 2, 2, 0, 0])))
        raise ValueError(t.codec)
    head = bytes(6) + struct.pack(">H", 1) + bytes(8) + struct.pack(">HHHH", t.chans, 16, 0, 0) + u32((t.rate & 0xFFFF) << 16)
    if t.codec == "aac":
        dcd = bytes([0x40, 0x15, 0, 0, 0]) + u32(128000, 128000) + desc(5, t.conf)
        es = struct.pack(">HB", 1, 0) + desc(4, dcd) + desc(6, b"\x02")
        return box("mp4a", head, full("esds", 0, 0, desc(3, es)))
    if t.codec == "mp3":
        dcd = bytes([0x6B, 0x15, 0, 0, 0]) + u32(128000, 128000)
        return box("mp4a", head, full("esds", 0, 0, desc(3, struct.pack(">HB", 1, 0) + desc(4, dcd) + desc(6, b"\x02"))))
    if t.codec == "opus":
        h = t.conf     # OpusHead
        dops = bytes([0, h[9]]) + struct.pack(">HIh", struct.unpack_from("<H", h, 10)[0], struct.unpack_from("<I", h, 12)[0], struct.unpack_from("<h", h, 16)[0]) + h[18:]
        return box("Opus", head, box("dOps", dops))
    raise ValueError(t.codec)

def stbl(t, chunks, offsets, co64):
    n = len(t.samples)
    stsd = full("stsd", 0, 0, u32(1), entry(t))
    if not chunks:
        return box("stbl", stsd, full("stts", 0, 0, u32(0)), full("stsc", 0, 0, u32(0)), full("stsz", 0, 0, u32(0, 0)), full("stco", 0, 0, u32(0)))
    runs = []
    for i, c in enumerate(chunks):
        if not runs or runs[-1][1] != c: runs.append((i + 1, c))
    parts = [stsd, full("stts", 0, 0, u32(1, n, t.dur))]
    if any(c for _, _, c in t.samples): parts.append(full("ctts", 0, 0, u32(n), *[u32(1, c) for _, _, c in t.samples]))
    parts.append(full("stsc", 0, 0, u32(len(runs)), *[u32(a, b, 1) for a, b in runs]))
    parts.append(full("stsz", 0, 0, u32(0, n), *[u32(len(d)) for d, _, _ in t.samples]))
    if co64: parts.append(full("co64", 0, 0, u32(len(offsets)), *[struct.pack(">Q", o) for o in offsets]))
    else: parts.append(full("stco", 0, 0, u32(len(offsets)), *[u32(o) for o in offsets]))
    if not all(k for _, k, _ in t.samples):
        keys = [i + 1 for i, s in enumerate(t.samples) if s[1]]
        parts.append(full("stss", 0, 0, u32(len(keys)), *[u32(k) for k in keys]))
    return box("stbl", *parts)

def trak(i, t, table, fragments):
    total = 0 if fragments else len(t.samples) * t.dur
    tkhd = full("tkhd", 0, 3, u32(0, 0, i, 0, total * 1000 // t.scale), bytes(52), u32(t.width << 16, t.height << 16))
    mdhd = full("mdhd", 0, 0, u32(0, 0, t.scale, total), struct.pack(">HH", 0x55C4, 0))
    hdlr = full("hdlr", 0, 0, u32(0), b"vide" if t.kind == "video" else b"soun", bytes(12), b"x\0")
    head = full("vmhd", 0, 1, bytes(8)) if t.kind == "video" else full("smhd", 0, 0, bytes(4))
    dinf = box("dinf", full("dref", 0, 0, u32(1), full("url ", 0, 1)))
    edts = box("edts", full("elst", 0, 0, u32(1, total * 1000 // t.scale, t.shift, 0x10000))) if t.shift else b""
    return box("trak", tkhd, edts, box("mdia", mdhd, hdlr, box("minf", head, dinf, table)))

def moov(tracks, tables, fragments=False):
    longest = 0 if fragments else max(len(t.samples) * t.dur * 1000 // t.scale for t in tracks)
    mvhd = full("mvhd", 0, 0, u32(0, 0, 1000, longest, 0x10000), bytes(10), bytes(8), u32(0x10000, 0, 0, 0, 0x10000, 0, 0, 0, 0x40000000), bytes(24), u32(len(tracks) + 1))
    parts = [mvhd] + [trak(i + 1, t, tables[i], fragments) for i, t in enumerate(tracks)]
    if fragments: parts.append(box("mvex", *[full("trex", 0, 0, u32(i + 1, 1, 0, 0, 0)) for i in range(len(tracks))]))
    return box("moov", *parts)

def mp4(tracks, moov_last=False, co64=False, per_chunk=7):
    """A plain file, chunks of the tracks by turns. Returns (bytes, [[(offset, size)] per track])."""
    ftyp = box("ftyp", b"isom", u32(512), b"isomiso2avc1mp41")
    def lay(start):
        body = bytearray(); chunks = [[] for _ in tracks]; offs = [[] for _ in tracks]; where = [[] for _ in tracks]; at = [0] * len(tracks)
        while any(at[i] < len(t.samples) for i, t in enumerate(tracks)):
            for i, t in enumerate(tracks):
                part = t.samples[at[i]:at[i] + per_chunk]
                if not part: continue
                offs[i].append(start + len(body)); chunks[i].append(len(part))
                for d, _, _ in part:
                    where[i].append((start + len(body), len(d))); body += d
                at[i] += len(part)
        return body, chunks, offs, where
    body, chunks, offs, _ = lay(0)
    head = moov(tracks, [stbl(t, chunks[i], offs[i], co64) for i, t in enumerate(tracks)])
    start = len(ftyp) + 8 + (0 if moov_last else len(head))
    body, chunks, offs, where = lay(start)
    head = moov(tracks, [stbl(t, chunks[i], offs[i], co64) for i, t in enumerate(tracks)])
    mdat = box("mdat", body)
    return (ftyp + mdat + head if moov_last else ftyp + head + mdat), where

def fragment(tracks, ranges, seq, base_is_moof=True, at=0):
    """One moof + mdat with the samples ranges[i] = (from, to) of each track. `at`: where it will lie in the file."""
    def make(data_at):
        trafs = []; off = data_at
        for i, t in enumerate(tracks):
            a, b = ranges[i]; part = t.samples[a:b]
            if not part: continue
            tfhd = full("tfhd", 0, 0x020000, u32(i + 1)) if base_is_moof else full("tfhd", 0, 0x000001, u32(i + 1), struct.pack(">Q", at))
            tfdt = full("tfdt", 1, 0, struct.pack(">Q", a * t.dur))
            trun = full("trun", 0, 0x000F01, u32(len(part), off), *[u32(t.dur, len(d), 0x02000000 if k else 0x01010000, c) for d, k, c in part])
            trafs.append(box("traf", tfhd, tfdt, trun)); off += sum(len(d) for d, _, _ in part)
        return box("moof", full("mfhd", 0, 0, u32(seq)), *trafs)
    size = len(make(0))
    m = make(size + 8)
    body = b"".join(d for i, t in enumerate(tracks) for d, _, _ in t.samples[ranges[i][0]:ranges[i][1]])
    return m + box("mdat", body), size + 8

def fmp4(tracks, seconds=1.0, base_is_moof=True):
    """(init segment, [media segments], [[(offset in the whole, size)] per track])."""
    ftyp = box("ftyp", b"iso5", u32(512), b"iso5iso6mp41")
    init = ftyp + moov(tracks, [stbl(t, [], [], False) for t in tracks], True)
    segs = []; where = [[] for _ in tracks]; done = [0] * len(tracks); seq = 1; pos = len(init)
    while any(done[i] < len(t.samples) for i, t in enumerate(tracks)):
        ranges = []
        for i, t in enumerate(tracks):
            to = min(len(t.samples), int(seq * seconds * t.scale / t.dur + 0.5))
            ranges.append((done[i], max(done[i], to)))
        seg, data = fragment(tracks, ranges, seq, base_is_moof, pos)
        off = pos + data
        for i, t in enumerate(tracks):
            a, b = ranges[i]
            for d, _, _ in t.samples[a:b]: where[i].append((off, len(d))); off += len(d)
            done[i] = b
        segs.append(seg); pos += len(seg); seq += 1
    return init, segs, where

# --- WebM -----------------------------------------------------------------

def vint(n, width=0):
    if not width:
        width = 1
        while n >= (1 << (7 * width)) - 1: width += 1
    return ((1 << (7 * width)) | n).to_bytes(width, "big")
def el(i, body): return i.to_bytes((i.bit_length() + 7) // 8, "big") + vint(len(body)) + body
def num(i, v): return el(i, v.to_bytes(max(1, (v.bit_length() + 7) // 8), "big"))

def webm(tracks, unknown=False, groups=False, lacing=0, per_cluster=1.0, cues=True):
    """tracks: Track with dur and scale. Times in ms. Returns (bytes, [[(offset, size)] per track], cluster places)."""
    head = el(0x1A45DFA3, num(0x4286, 1) + num(0x42F7, 1) + num(0x42F2, 4) + num(0x42F3, 8) + el(0x4282, b"webm") + num(0x4287, 2) + num(0x4285, 2))
    total = max(len(t.samples) * t.dur / t.scale for t in tracks) * 1000
    info = el(0x1549A966, num(0x2AD7B1, 1000000) + el(0x4489, struct.pack(">d", total)))
    names = {"vp9": b"V_VP9", "vp8": b"V_VP8", "h264": b"V_MPEG4/ISO/AVC", "av1": b"V_AV1", "opus": b"A_OPUS", "aac": b"A_AAC", "mp3": b"A_MPEG/L3"}
    entries = b""
    for i, t in enumerate(tracks):
        b = num(0xD7, i + 1) + num(0x73C5, i + 1) + num(0x83, 1 if t.kind == "video" else 2) + el(0x86, names[t.codec])
        if t.conf: b += el(0x63A2, t.conf)
        b += num(0x23E383, t.dur * 1000000000 // t.scale)
        if t.kind == "video": b += el(0xE0, num(0xB0, t.width) + num(0xBA, t.height))
        else: b += el(0xE1, el(0xB5, struct.pack(">f", t.rate)) + num(0x9F, t.chans))
        entries += el(0xAE, b)
    tr = el(0x1654AE6B, entries)
    frames = sorted(((int(j * t.dur * 1000 / t.scale + 0.5), i, j) for i, t in enumerate(tracks) for j in range(len(t.samples))))
    clusters = []
    for when, i, j in frames:
        key = tracks[i].kind == "video" and tracks[i].samples[j][1]
        if not clusters or (when - clusters[-1][0] >= per_cluster * 1000 and (key or tracks[0].kind != "video")): clusters.append((when, []))
        clusters[-1][1].append((when, i, j))
    body = info + tr
    where = [[] for _ in tracks]; places = []; spots = []
    for base, list_ in clusters:
        blocks = [num(0xE7, base)]; marks = []; inner = len(blocks[0]); k = 0
        while k < len(list_):
            when, i, j = list_[k]; t = tracks[i]; d, key, _ = t.samples[j]
            run = [(j, d)]
            if lacing and t.kind == "audio":
                while k + len(run) < len(list_) and len(run) < 4 and list_[k + len(run)][1] == i and (lacing != 2 or len(t.samples[list_[k + len(run)][2]][0]) == len(d)):
                    jj = list_[k + len(run)][2]; run.append((jj, t.samples[jj][0]))
            k += len(run)
            table = b""
            mode = lacing if len(run) > 1 else 0
            if mode:
                table = bytes([len(run) - 1])
                if mode == 1: table += b"".join(bytes([255]) * (len(x) // 255) + bytes([len(x) % 255]) for _, x in run[:-1])
                if mode == 3:
                    sizes = [len(x) for _, x in run[:-1]]
                    table += vint(sizes[0])
                    for a, b in zip(sizes, sizes[1:]): table += vint(b - a + 8191, 2)
            flag = mode << 1
            payload = vint(i + 1) + struct.pack(">h", when - base)
            if groups:
                blk = el(0xA1, payload + bytes([flag]) + table + b"".join(x for _, x in run))
                extra = b"" if key or t.kind == "audio" else el(0xFB, b"\xff")
                e = el(0xA0, blk + extra); skip = len(e) - len(extra) - sum(len(x) for _, x in run)
            else:
                e = el(0xA3, payload + bytes([flag | (0x80 if key or t.kind == "audio" else 0)]) + table + b"".join(x for _, x in run))
                skip = len(e) - sum(len(x) for _, x in run)
            off = inner + skip
            for jj, x in run: marks.append((i, off, len(x))); off += len(x)
            blocks.append(e); inner += len(e)
        content = b"".join(blocks)
        cl = b"\x1f\x43\xb6\x75" + (b"\x01\xff\xff\xff\xff\xff\xff\xff" if unknown else vint(len(content), 8)) + content
        start = len(body); at = start + len(cl) - len(content)
        for i, off, n in marks: spots.append((i, at + off, n))
        places.append((base, start)); body += cl
    if cues: body += el(0x1C53BB6B, b"".join(el(0xBB, num(0xB3, t) + el(0xB7, num(0xF7, 1) + num(0xF1, p))) for t, p in places))
    seg = b"\x18\x53\x80\x67" + (b"\x01\xff\xff\xff\xff\xff\xff\xff" if unknown else vint(len(body), 8))
    start = len(head) + len(seg)
    for i, off, n in spots: where[i].append((start + off, n))
    return head + seg + body, where, [(t, start + p) for t, p in places]

# --- sound only -----------------------------------------------------------

def adts(frames, rate=48000, chans=2):
    si = [96000, 88200, 64000, 48000, 44100, 32000, 24000, 22050, 16000, 12000, 11025, 8000, 7350].index(rate)
    out = b""; where = []
    for f in frames:
        n = len(f) + 7
        v = 0xFFF << 44 | 1 << 40 | 1 << 38 | si << 34 | chans << 30 | n << 13 | 0x7FF << 2
        out += v.to_bytes(7, "big"); where.append((len(out), len(f))); out += f
    return out, where

def mp3frames(data):
    out = []; p = 0
    while p + 4 <= len(data):
        h = int.from_bytes(data[p:p + 4], "big")
        ver, bi, si, pad = h >> 19 & 3, h >> 12 & 15, h >> 10 & 3, h >> 9 & 1
        rate = [44100, 48000, 32000][si] >> {3: 0, 2: 1, 0: 2}[ver]
        kbit = ([0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320] if ver == 3 else [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160])[bi]
        samples = 1152 if ver == 3 else 576
        n = samples // 8 * kbit * 1000 // rate + pad
        out.append((p, n, samples, rate)); p += n
    return out

def wav(pcm, rate, chans, bits=16, extra=b""):
    fmt = struct.pack("<HHIIHH", 1, chans, rate, rate * chans * bits // 8, chans * bits // 8, bits)
    body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt + extra + b"data" + struct.pack("<I", len(pcm)) + pcm
    return b"RIFF" + struct.pack("<I", len(body)) + body
