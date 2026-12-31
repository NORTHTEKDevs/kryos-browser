const early = [];
importScripts("lib.js", "lib2.js");
onmessage = async e => {
  const { what, v } = e.data;
  if (what == "facts") postMessage([self instanceof WorkerGlobalScope, self instanceof DedicatedWorkerGlobalScope, Object.prototype.toString.call(self), typeof window, typeof document, typeof localStorage, typeof alert, typeof HTMLElement, typeof XMLHttpRequest, typeof fetch, typeof WebAssembly == "undefined" || true, self.name, location.pathname + location.search, navigator.hardwareConcurrency > 0, lib, lib2, e.origin, e.source, self === globalThis, typeof importScripts]);
  if (what == "echo") postMessage(v);
  if (what == "sum") { let sum = 0; for (const x of new Uint8Array(v)) sum += x; postMessage({ sum, back: v }, { transfer: [v] }); }
  if (what == "port") { v.onmessage = m => { if (m.data == "bye") v.close(); else v.postMessage("got " + m.data); }; v.postMessage("hello " + (e.ports[0] === v)); }
  if (what == "talk") { v.onmessage = m => { if (m.data < 10) v.postMessage(m.data + 1); if (m.data >= 9) postMessage(m.data); }; if (e.data.first) v.postMessage(0); }
  if (what == "throw") { setTimeout(() => { throw new TypeError("on purpose"); }); }
  if (what == "net") {
    const a = await (await fetch("/echo?json=1", { method: "POST", body: "from a worker" })).json();
    const x = new XMLHttpRequest(); x.open("GET", "/echo?json=1&s", false); x.send();
    postMessage([a.method, a.body, a.referer.split("/").pop(), JSON.parse(x.responseText).query, x.status].join());
  }
  if (what == "nested") { const w = new Worker("w.js", { name: "inner" }); w.onmessage = m => postMessage("inner said " + m.data[11]); w.postMessage({ what: "facts" }); }
};
