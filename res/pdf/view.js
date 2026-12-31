(function () {
    "use strict";
    var pdf = window.__pdf;
    delete window.__pdf;
    var el = function (id) { return document.getElementById(id); };
    var box = el("pages"), sc = el("sc"), num = el("num"), pages = [], sizes, zoom = 1, turn = 0, fitting = false, now = 0;
    // a document this long at most keeps the text of every page, for finding; a longer one only of the pages
    // near the window, or memory would grow with every page seen
    var ALL = 40;
    var measure = document.createElement("canvas").getContext("2d");
    measure.font = "100px sans-serif";

    function name() {
        var last = location.pathname.split("/").pop() || "document.pdf";
        try { last = decodeURIComponent(last); } catch (e) {}
        return /\.pdf$/i.test(last) ? last : last + ".pdf";
    }
    function open(word) {
        var r = pdf.open(word);
        if (r === 0) { el("ask").hidden = true; start(); return; }
        if (r === 2) {
            el("wrong").textContent = word ? "That is not it." : "";
            el("ask").hidden = false;
            el("pw").focus();
            return;
        }
        el("msg").textContent = r === 3 ? "This PDF is locked in a way that cannot be opened here." : "This PDF cannot be read. The file may be damaged.";
        el("msg").hidden = false;
    }
    el("form").onsubmit = function (e) { e.preventDefault(); open(el("pw").value); };

    function start() {
        sizes = JSON.parse(pdf.sizes(turn));
        el("bar").hidden = false;
        el("count").textContent = "/ " + sizes.length;
        el("save").href = location.href;
        el("save").setAttribute("download", name());
        document.title = pdf.title() || name();
        var frag = document.createDocumentFragment();
        for (var i = 0; i < sizes.length; i++) {
            var d = document.createElement("div");
            d.className = "pg";
            pages.push({ box: d, canvas: null, at: 0, text: null, links: false, said: false });
            frag.appendChild(d);
        }
        box.appendChild(frag);
        if (pdf.outline) contents(JSON.parse(pdf.outline()));
        // a page that fits stays at its own size, a wider one is made to fit
        if (sizes[0][0] * 4 / 3 > innerWidth - 24) fit(); else layout();
        var want = /page=(\d+)/.exec(location.hash);
        if (want) show(want[1] - 1, 0);
        sc.focus();
        later();
    }
    function css() { return zoom * 4 / 3; }
    function layout() {
        var s = css();
        box.style.setProperty("--s", s);
        for (var i = 0; i < pages.length; i++) {
            var p = pages[i];
            p.box.style.width = Math.floor(sizes[i][0] * s) + "px";
            p.box.style.height = Math.floor(sizes[i][1] * s) + "px";
        }
        el("zoom").textContent = Math.round(zoom * 100) + "%";
        later();
    }
    // keeps what is at the top of the window where it is
    function rezoom(z) {
        var p = pages[now].box, was = p.getBoundingClientRect(), part = (44 - was.top) / (was.height || 1);
        zoom = Math.max(0.25, Math.min(5, z));
        layout();
        var is = p.getBoundingClientRect();
        sc.scrollBy(0, is.top + part * is.height - 44);
    }
    function fit() {
        var wide = 0;
        for (var i = 0; i < sizes.length && i < 50; i++) wide = Math.max(wide, sizes[i][0]);
        var room = sc.clientWidth - 24;
        fitting = true;
        rezoom(room / (wide * 4 / 3));
    }
    function show(i, down) {
        i = Math.max(0, Math.min(pages.length - 1, i | 0));
        var r = pages[i].box.getBoundingClientRect();
        sc.scrollBy(0, r.top - 52 + (down || 0) * css());
        later();
    }
    function current() {
        var lo = 0, hi = pages.length - 1, line = innerHeight / 3;
        while (lo < hi) {
            var m = (lo + hi + 1) >> 1;
            if (pages[m].box.getBoundingClientRect().top <= line) lo = m; else hi = m - 1;
        }
        return lo;
    }

    var waiting = false, texts = 0, textTimer = 0;
    function later() {
        if (waiting) return;
        waiting = true;
        setTimeout(work, 0);
    }
    // one page a turn, the nearest first, so that the window stays quick
    function work() {
        waiting = false;
        if (!pages.length) return;
        now = current();
        if (document.activeElement !== num) num.value = now + 1;
        var near = [now], i = now;
        while (i + 1 < pages.length && pages[i].box.getBoundingClientRect().bottom < innerHeight) near.push(++i);
        if (i + 1 < pages.length) near.push(i + 1);
        if (now > 0) near.push(now - 1);
        for (var k = 0; k < pages.length; k++) {
            var p = pages[k];
            if (p.canvas && (k < now - 4 || k > i + 4)) { p.canvas.width = p.canvas.height = 0; p.canvas.remove(); p.canvas = null; p.at = 0; }
        }
        if (pages.length > ALL) for (var t = 0; t < pages.length; t++) {
            var old = pages[t];
            if (old.text && (t < now - 6 || t > i + 6)) { old.text.remove(); old.text = null; }
        }
        var scale = css() * devicePixelRatio;
        for (var n = 0; n < near.length; n++) {
            var q = pages[near[n]], w = sizes[near[n]];
            if (q.canvas && q.at === scale) continue;
            var c = document.createElement("canvas");
            var s = Math.min(scale, Math.sqrt(16000000 / (w[0] * w[1])));
            c.width = Math.floor(w[0] * s + 0.5);
            c.height = Math.floor(w[1] * s + 0.5);
            c.getContext("2d");
            var lost = JSON.parse(pdf.draw(c, near[n], s, turn));
            if (!q.said) say(near[n], lost);
            // the new picture takes the place of the old in one step
            if (q.canvas) q.canvas.remove();
            q.box.insertBefore(c, q.box.firstChild);
            q.canvas = c;
            q.at = scale;
            dress(near[n]);
            later();
            return;
        }
        if (!textTimer && pages.length <= ALL) textTimer = setTimeout(words, 30);
    }
    function say(i, lost) {
        var p = pages[i], W = sizes[i][0], H = sizes[i][1];
        p.said = true;
        for (var k = 0; k + 3 < lost.length; k += 4) {
            var d = document.createElement("div");
            d.className = "lost";
            d.textContent = "This picture uses a format Kryos Browser cannot show yet";
            d.style.cssText = "left:" + lost[k] * 100 / W + "%;top:" + lost[k + 1] * 100 / H + "%;width:" + lost[k + 2] * 100 / W + "%;height:" + lost[k + 3] * 100 / H + "%";
            p.box.appendChild(d);
        }
    }
    // the text of all pages of a short document comes bit by bit, for selecting and for finding
    function words() {
        textTimer = 0;
        var end = performance.now() + 12;
        while (texts < pages.length && performance.now() < end) dress(texts++);
        if (texts < pages.length) textTimer = setTimeout(words, 30);
    }
    function dress(i) {
        var p = pages[i];
        if (!p.text) {
            var runs = JSON.parse(pdf.text(i, turn)), W = sizes[i][0], H = sizes[i][1];
            var t = document.createElement("div");
            t.className = "tx";
            // what is copied has a new line where the page has one, and a blank where it leaves a gap
            var last = null, endX = 0, lineY = 0;
            for (var k = 0; k < runs.length; k++) {
                var r = runs[k], x = r[0], y = r[1], wide = r[2], size = r[3], angle = r[4];
                var span = document.createElement("span");
                span.textContent = r[5];
                if (last && !angle && Math.abs(y - lineY) < size * 0.4 && x > endX - size * 0.4) {
                    if (x > endX + size * 0.15 && !/\s$/.test(last.textContent) && !/^\s/.test(r[5])) last.textContent += " ";
                } else if (last) t.appendChild(document.createElement("br"));
                last = span; endX = x + wide; lineY = y;
                var tall = measure.measureText(r[5]).width * size / 100;
                x += Math.sin(angle) * size * 0.8;
                y -= Math.cos(angle) * size * 0.8;
                span.style.cssText = "left:" + (x * 100 / W).toFixed(3) + "%;top:" + (y * 100 / H).toFixed(3) + "%;font-size:calc(var(--s) * " + size.toFixed(2) + "px);transform:" +
                    (angle ? "rotate(" + angle.toFixed(4) + "rad) " : "") + "scaleX(" + (tall > 0 && wide > 0 ? wide / tall : 1).toFixed(4) + ")";
                t.appendChild(span);
            }
            p.box.appendChild(t);
            p.text = t;
        }
        if (!p.links) {
            p.links = true;
            var links = JSON.parse(pdf.links(i, turn));
            for (var n = 0; n < links.length; n++) {
                var l = links[n], a = document.createElement("a");
                a.style.left = l[0] * 100 / sizes[i][0] + "%";
                a.style.top = l[1] * 100 / sizes[i][1] + "%";
                a.style.width = l[2] * 100 / sizes[i][0] + "%";
                a.style.height = l[3] * 100 / sizes[i][1] + "%";
                if (typeof l[4] === "string") { a.href = l[4]; a.title = l[4]; a.rel = "noreferrer"; }
                else { a.href = "#page=" + (l[4] + 1); a.onclick = go(l[4], l[5]); }
                p.box.appendChild(a);
            }
        }
    }
    function go(i, down) { return function (e) { e.preventDefault(); show(i, down); }; }
    function contents(list) {
        if (!list.length) return;
        var side = el("side");
        for (var i = 0; i < list.length; i++) {
            var d = document.createElement("div");
            d.textContent = list[i][1];
            d.style.marginLeft = list[i][0] * 12 + "px";
            if (list[i][2] >= 0) d.onclick = go(list[i][2], list[i][3]);
            side.appendChild(d);
        }
        el("out").hidden = false;
        el("out").onclick = function () {
            side.hidden = !side.hidden;
            document.body.classList.toggle("side", !side.hidden);
            // the list takes room: a page that no longer fits is made smaller
            if (fitting || sizes[now][0] * css() > sc.clientWidth - 24) fit();
        };
    }

    el("less").onclick = function () { fitting = false; rezoom(zoom / 1.2); };
    el("more").onclick = function () { fitting = false; rezoom(zoom * 1.2); };
    el("fit").onclick = fit;
    el("turn").onclick = function () {
        var at = now;
        turn = (turn + 90) % 360;
        sizes = JSON.parse(pdf.sizes(turn));
        for (var i = 0; i < pages.length; i++) {
            var p = pages[i];
            p.box.textContent = "";
            p.canvas = p.text = null;
            p.at = 0;
            p.links = p.said = false;
        }
        texts = 0;
        if (fitting) fit(); else layout();
        show(at, 0);
    };
    num.onchange = function () { show(parseInt(num.value, 10) - 1 || 0, 0); num.blur(); };
    num.onfocus = function () { num.select(); };
    sc.addEventListener("scroll", later);
    addEventListener("resize", function () { if (fitting) fit(); else later(); });
    open("");
})();
