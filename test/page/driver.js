// testdriver for the page engine: turns what a test wants done into "@input" lines the test program carries out.
(function () {
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const say = s => console.log("@input " + s);
  const key = {};   // webdriver character: [key code, place on the keyboard, text]
  const add = (from, list) => list.forEach((x, i) => { if (x) key[String.fromCharCode(from + i)] = x; });
  add(0xE000, [0, [3, 326], [47, 0], [8, 14], [9, 15], [12, 76], [13, 28], [13, 284], [16, 42], [17, 29], [18, 56], [19, 69], [27, 1], [32, 57, " "], [33, 329], [34, 337], [35, 335], [36, 327], [37, 331], [38, 328], [39, 333], [40, 336], [45, 338], [46, 339], [186, 39, ";"], [187, 13, "="],
    [96, 82, "0"], [97, 79, "1"], [98, 80, "2"], [99, 81, "3"], [100, 75, "4"], [101, 76, "5"], [102, 77, "6"], [103, 71, "7"], [104, 72, "8"], [105, 73, "9"], [106, 55, "*"], [107, 78, "+"], [110, 83, ","], [109, 74, "-"], [110, 83, "."], [111, 309, "/"]]);
  add(0xE031, [[112, 59], [113, 60], [114, 61], [115, 62], [116, 63], [117, 64], [118, 65], [119, 66], [120, 67], [121, 68], [122, 87], [123, 88], [91, 347]]);
  add(0xE050, [[16, 54], [17, 285], [18, 312], [92, 348], [33, 73], [34, 81], [35, 79], [36, 71], [37, 75], [38, 72], [39, 77], [40, 80], [45, 82], [46, 83]]);
  const rows = [["1234567890-=", "!@#$%^&*()_+", 2], ["qwertyuiop[]", "QWERTYUIOP{}", 16], ["asdfghjkl;'`", "ASDFGHJKL:\"~", 30], ["\\zxcvbnm,./", "|ZXCVBNM<>?", 43]];
  const signs = { "-": 189, "=": 187, "[": 219, "]": 221, ";": 186, "'": 222, "`": 192, "\\": 220, ",": 188, ".": 190, "/": 191 };
  const shifted = {};
  for (const [low, up, place] of rows) for (let i = 0; i < low.length; i++) {
    const vk = signs[low[i]] || low[i].toUpperCase().charCodeAt(0);
    key[low[i]] = [vk, place + i, low[i]]; key[up[i]] = [vk, place + i, up[i]]; shifted[low[i]] = up[i];
  }
  key[" "] = [32, 57, " "]; key["\n"] = [13, 28]; key["\t"] = [9, 15];
  const bit = { 16: 1, 17: 2, 18: 4, 91: 8, 92: 8 };
  let mods = 0, buttons = 0, at = { x: 0, y: 0 }, last = { t: 0, x: 0, y: 0, b: -1, n: 0 };
  const press = (c, down) => {
    const k = key[c] || [231, 0, c];
    const b = bit[k[0]] || 0;
    if (down) mods |= b;
    let t = k[2] || "";
    if (mods & 1 && shifted[t]) t = shifted[t];
    say(`key ${down ? 0 : 1} ${k[0]} ${k[1]} ${mods} ${t}`);
    if (!down) mods &= ~b;
  };
  const px = v => Math.round(v * 64);
  // the same place seen from the outermost window
  const out = (win, x, y) => {
    while (win && win !== win.parent && win.frameElement) {
      const f = win.frameElement, r = f.getBoundingClientRect(), s = win.parent.getComputedStyle(f);
      x += r.left + f.clientLeft + parseFloat(s.paddingLeft); y += r.top + f.clientTop + parseFloat(s.paddingTop); win = win.parent;
    }
    return { x, y };
  };
  const move = p => { at = p; say(`mouse 0 ${px(p.x)} ${px(p.y)} 0 ${buttons} ${mods} 0`); };
  const button = (b, down) => {
    const flag = [1, 4, 2, 8, 16][b];
    if (down) {
      const now = performance.now();
      last.n = b === last.b && now - last.t < 500 && Math.abs(at.x - last.x) < 4 && Math.abs(at.y - last.y) < 4 ? last.n + 1 : 1;
      last = { t: now, x: at.x, y: at.y, b, n: last.n }; buttons |= flag;
    } else buttons &= ~flag;
    say(`mouse ${down ? 1 : 2} ${px(at.x)} ${px(at.y)} ${b} ${buttons} ${mods} ${last.n}`);
  };
  const middle = e => { const r = e.getClientRects()[0] || e.getBoundingClientRect(); return { x: (Math.max(0, r.left) + Math.min(innerWidth, r.right)) / 2, y: (Math.max(0, r.top) + Math.min(innerHeight, r.bottom)) / 2 }; };
  const place = (a, win) => {
    if (a.origin === "pointer") return { x: at.x + a.x, y: at.y + a.y };
    if (a.origin && a.origin !== "viewport") { const e = a.origin, m = middle(e); return out(e.ownerDocument.defaultView, m.x + a.x, m.y + a.y); }
    return out(win, a.x, a.y);
  };
  Object.assign(window.test_driver_internal, {
    in_automation: true,
    async click(e, p) { move(out(e.ownerDocument.defaultView, p.x, p.y)); await wait(5); button(0, true); await wait(5); button(0, false); await wait(30); },
    async send_keys(e, keys) {
      const d = e.ownerDocument;
      if (d.activeElement !== e && !(e.shadowRoot && e.shadowRoot.activeElement)) { e.focus(); if (/^(input|textarea)$/i.test(e.localName) && e.setSelectionRange) try { e.setSelectionRange(e.value.length, e.value.length); } catch (x) {} }
      const down = [];
      for (const c of keys) {
        if (c === "\uE000") { while (down.length) press(down.pop(), false); continue; }
        press(c, true);
        if (key[c] && bit[key[c][0]]) down.push(c); else press(c, false);
        await wait(2);
      }
      while (down.length) press(down.pop(), false);
      await wait(30);
    },
    async action_sequence(all, context) {
      const win = context || window;
      const n = Math.max(0, ...all.map(s => s.actions.length));
      for (let i = 0; i < n; i++) {
        let long = 0;
        for (const s of all) {
          const a = s.actions[i];
          if (!a) continue;
          long = Math.max(long, a.duration || 0);
          if (a.type === "pointerMove") move(place(a, win));
          else if (a.type === "pointerDown") button(a.button || 0, true);
          else if (a.type === "pointerUp") button(a.button || 0, false);
          else if (a.type === "keyDown") press(a.value, true);
          else if (a.type === "keyUp") press(a.value, false);
          else if (a.type === "scroll") { const p = place(a, win); say(`wheel ${px(p.x)} ${px(p.y)} ${px(a.deltaX)} ${px(a.deltaY)} ${mods}`); }
        }
        await wait(Math.max(5, Math.min(long, 500)));
      }
      await wait(30);
    },
    async minimize_window() { say("active 0"); await wait(20); return {}; },
    async set_window_rect() { say("active 1"); await wait(20); },
    async set_permission() {}, async set_storage_access() {}, async delete_all_cookies() {}
  });
})();
