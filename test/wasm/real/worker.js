onmessage = e => {
  const ok = e.data instanceof WebAssembly.Module;
  postMessage("worker: " + (ok ? WebAssembly.Module.exports(e.data).length + " exports" : "not a module"));
};
