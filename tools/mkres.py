"""mkres.py OUT.res [version]: what Windows reads from the program file: icon, version, what it expects from
Windows (manifest), and the data files the browser needs while it runs (RCDATA under their names)."""
import pathlib, struct, sys
root = pathlib.Path(__file__).resolve().parents[1]; out = bytearray(); num = "1.0.1.0"
if len(sys.argv) > 2: num = ".".join((sys.argv[2].split(".") + ["0"] * 4)[:4])
FILES = ["brotli.bin", "encodings.bin", "suffix.txt", "licences.txt", "roots.bin"]


def key(k): return struct.pack("<HH", 0xFFFF, k) if isinstance(k, int) else (k + "\0").encode("utf-16-le")
def pad(b): return b + b"\0" * (-len(b) % 4)
def add(kind, name, data, flags=0x1030, lang=1033):
    head = pad(key(kind) + key(name)) + struct.pack("<IHHII", 0, flags, lang, 0, 0)
    out.extend(struct.pack("<II", len(data), len(head) + 8) + head + pad(data))


out.extend(struct.pack("<IIHHHHIHHII", 0, 32, 0xFFFF, 0, 0xFFFF, 0, 0, 0, 0, 0, 0))
ico = (root / "res/icon.ico").read_bytes(); n = struct.unpack_from("<H", ico, 4)[0]; group = ico[:6]
for i in range(n):
    e = ico[6 + i * 16:22 + i * 16]; size, at = struct.unpack_from("<II", e, 8)
    add(3, i + 1, ico[at:at + size]); group += e[:12] + struct.pack("<H", i + 1)
add(14, 1, group)
for f in FILES: add(10, f.upper(), (root / "res" / f).read_bytes(), 0x30, 0)
add(24, 1, b'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
<assemblyIdentity type="win32" name="Kryos.Browser" version="''' + num.encode() + b'''" processorArchitecture="amd64"/>
<trustInfo xmlns="urn:schemas-microsoft-com:asm.v3"><security><requestedPrivileges><requestedExecutionLevel level="asInvoker" uiAccess="false"/></requestedPrivileges></security></trustInfo>
<compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1"><application><supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/></application></compatibility>
<application xmlns="urn:schemas-microsoft-com:asm.v3"><windowsSettings>
<dpiAwareness xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">PerMonitorV2</dpiAwareness>
<longPathAware xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">true</longPathAware>
</windowsSettings></application></assembly>''')


def block(name, value=b"", kids=b"", text=False):
    head = pad(b"\0" * 6 + (name + "\0").encode("utf-16-le"))
    body = head + (pad(value) if kids else value) + kids
    return struct.pack("<HHH", len(body), len(value) // 2 if text else len(value), int(text)) + body[6:]


v = [int(x) for x in num.split(".")]; ms, ls = v[0] << 16 | v[1], v[2] << 16 | v[3]
fixed = struct.pack("<13I", 0xFEEF04BD, 0x10000, ms, ls, ms, ls, 0x3F, 0, 0x40004, 1, 0, 0, 0); short = ".".join(num.split(".")[:3])
words = {"CompanyName": "Kryos", "FileDescription": "Kryos Browser", "FileVersion": short, "InternalName": "Kryos Browser", "OriginalFilename": "Kryos Browser.exe", "ProductName": "Kryos Browser", "ProductVersion": short, "LegalCopyright": "Written in the Kryos language"}
strings = b"".join(pad(block(k, (t + "\0").encode("utf-16-le"), text=True)) for k, t in words.items())
info = pad(block("StringFileInfo", kids=block("040904b0", kids=strings, text=True), text=True)) + block("VarFileInfo", kids=block("Translation", struct.pack("<HH", 0x409, 1200)), text=True)
add(16, 1, block("VS_VERSION_INFO", fixed, info))
pathlib.Path(sys.argv[1]).write_bytes(out)
