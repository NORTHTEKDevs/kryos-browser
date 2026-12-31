# A small DevTools client for Edge headless (standard library only).
import base64, json, os, pathlib, shutil, socket, struct, subprocess, tempfile, time, urllib.request
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

def tie(p):
    """Puts a started program into a job that ends with this script, however the script ends: no Edge stays behind."""
    import ctypes
    from ctypes import wintypes as W
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = W.HANDLE; k.CreateJobObjectW.argtypes = [ctypes.c_void_p, W.LPCWSTR]
    k.SetInformationJobObject.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]
    k.AssignProcessToJobObject.argtypes = [W.HANDLE, W.HANDLE]
    j = k.CreateJobObjectW(None, None)
    info = (ctypes.c_ulonglong * 18)()          # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, 144 bytes
    info[2] = 0x2000                            # LimitFlags: KILL_ON_JOB_CLOSE
    k.SetInformationJobObject(j, 9, info, 144)
    k.AssignProcessToJobObject(j, int(p._handle))
    return j                                    # Windows closes it with the script

class Edge:
    def __init__(self, width=800, height=600, bars=False):
        self.dir = tempfile.mkdtemp(prefix="kb-edge-")
        self.p = subprocess.Popen([EDGE, "--headless=new", "--remote-debugging-port=0", "--user-data-dir=" + self.dir,
            "--no-first-run", "--disable-gpu", "--force-device-scale-factor=1", f"--window-size={width},{height}",
            *([] if bars else ["--hide-scrollbars"]), "--allow-file-access-from-files", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.job = tie(self.p)
        f = pathlib.Path(self.dir) / "DevToolsActivePort"
        for i in range(200):
            if f.exists() and len(f.read_text().split()) > 1: break
            time.sleep(0.1)
        port = f.read_text().split()[0]
        pages = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json"))
        url = [p for p in pages if p["type"] == "page"][0]["webSocketDebuggerUrl"]
        path = url.split(port, 1)[1]
        self.s = socket.create_connection(("127.0.0.1", int(port)))
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        self.buf = b""
        while b"\r\n\r\n" not in self.buf: self.buf += self.s.recv(65536)
        self.buf = self.buf.split(b"\r\n\r\n", 1)[1]
        self.n = 0
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)
    def _read(self, n):
        while len(self.buf) < n:
            d = self.s.recv(1 << 20)
            if not d: raise RuntimeError("Edge closed")
            self.buf += d
        r, self.buf = self.buf[:n], self.buf[n:]
        return r
    def _msg(self):
        out = b""
        while True:
            a, b = self._read(2)
            n = b & 127
            if n == 126: n = struct.unpack(">H", self._read(2))[0]
            elif n == 127: n = struct.unpack(">Q", self._read(8))[0]
            out += self._read(n)
            if a & 128: return json.loads(out)
    def call(self, method, **params):
        self.n += 1
        data = json.dumps({"id": self.n, "method": method, "params": params}).encode()
        mask = os.urandom(4)
        n = len(data)
        head = bytes([129]) + (bytes([128 | n]) if n < 126 else bytes([254]) + struct.pack(">H", n) if n < 65536 else bytes([255]) + struct.pack(">Q", n))
        k = (mask * (n // 4 + 1))[:n]
        body = (int.from_bytes(data, "big") ^ int.from_bytes(k, "big")).to_bytes(n, "big") if n else b""
        self.s.sendall(head + mask + body)
        while True:
            m = self._msg()
            if m.get("id") == self.n:
                if "error" in m: raise RuntimeError(m["error"])
                return m["result"]
    def eval(self, js):
        r = self.call("Runtime.evaluate", expression=js, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in r: raise RuntimeError(r["exceptionDetails"])
        return r["result"].get("value")
    def load(self, html):
        f = pathlib.Path(self.dir) / "page.html"
        f.write_text(html, encoding="utf8")
        self.call("Page.enable")
        self.call("Page.navigate", url=f.as_uri())
        for i in range(400):
            if self.eval("location.href.endsWith('page.html') && document.readyState") == "complete": break
            time.sleep(0.01)
        self.eval("document.fonts.ready.then(()=>1)")
    def close(self):
        try: self.call("Browser.close")
        except Exception: pass
        try: self.p.wait(5)
        except Exception: self.p.kill()
        shutil.rmtree(self.dir, ignore_errors=True)
