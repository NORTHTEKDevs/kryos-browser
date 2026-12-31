const r = indexedDB.open("shop");
r.onsuccess = () => {
  const t = r.result.transaction("things", "readwrite"), s = t.objectStore("things");
  s.put({ id: 9, name: "plum", tags: ["fruit"] });
  const g = s.index("by tag").count("fruit");
  t.oncomplete = () => { r.result.close(); postMessage(g.result + " " + t.db.name); };
};
r.onerror = () => postMessage(r.error.name);
