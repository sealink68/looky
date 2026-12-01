/* app.js – UI wiring: language, indexes (build on PC / load on iOS), search form, results. */
"use strict";
(function (LK) {
  var C = LK.CFG, $ = function (id) { return document.getElementById(id); };
  var savedLang = LK.pref("lang");
  var lang = savedLang === "fr" || savedLang === "nl" ? savedLang : techLang(), IX = {}, HANDLES = {}, LIB = null, FS = typeof window.showDirectoryPicker === "function";
  var srcFilter = "all", egnyteCancel = false, egnyteBusy = false, lastTechSkip = 0, lastEgSkip = 0;
  function techLang() {
    try {
      var ts = window.TechSetup && TechSetup.read ? TechSetup.read() : null;
      if (ts && (ts.lang === "nl" || ts.lang === "fr")) return ts.lang;
    } catch (e) {}
    return "nl";
  }
  function t(k, a) { var s = LK.T[lang][k] || k; return a ? s.replace(/\{(\w+)\}/g, function (_, x) { return a[x] != null ? a[x] : ""; }) : s; }
  LK.t = t;
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function fmtDate(v) { var d = new Date(v); return isNaN(d) ? "?" : pad(d.getDate()) + "/" + pad(d.getMonth() + 1) + "/" + d.getFullYear() + " " + pad(d.getHours()) + ":" + pad(d.getMinutes()); }
  function fmtSize(b) { return b < 1024 ? b + " B" : b < 1048576 ? (b / 1024).toFixed(1) + " KB" : (b / 1048576).toFixed(1) + " MB"; }
  function msg(s, err) { var m = $("msg"); m.textContent = s || ""; m.className = err ? "msg err" : "msg"; }

  /* ---------- language ---------- */
  function applyLang() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-t]").forEach(function (e) { e.textContent = t(e.dataset.t); });
    document.querySelectorAll("[data-ph]").forEach(function (e) { e.placeholder = t(e.dataset.ph); });
    document.querySelectorAll("#lang button").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.l === lang)); });
    var h = $("helpBody"); h.innerHTML = "";
    t("helpTxt").forEach(function (l) { var e = document.createElement(l.indexOf("## ") === 0 ? "h3" : "p"); e.textContent = l.replace(/^## /, ""); h.appendChild(e); });
    renderTech();
    setSrc(srcFilter);
    applyAdmin();
    renderIdx(); if ($("res").dataset.done) run();
  }
  function adminOn() { return LK.pref("admin") === "1"; }
  function applyAdmin() {
    var on = adminOn();
    var b = $("btnAdmin");
    if (b) b.setAttribute("aria-pressed", String(on));
    if ($("idxInfo")) $("idxInfo").hidden = !on;
    if ($("btnUpdate")) $("btnUpdate").hidden = !FS || !on;
  }
  function setSrc(v) {
    srcFilter = v || "all";
    [["srcAll", "all"], ["srcTech", "techtip"], ["srcEgnyte", "egnyte"], ["srcEgnyteAas", "egnyte-aas"], ["srcParam", "param"]].forEach(function (p) {
      var b = $(p[0]); if (b) b.setAttribute("aria-pressed", String(srcFilter === p[1]));
    });
  }
  function egMsg(s, err) { var m = $("egnyteMsg"); if (!m) return; m.textContent = s || ""; m.className = err ? "msg err" : "msg"; }
  function renderTech() {
    var box = $("techBox");
    if (!box) return;
    box.innerHTML = "";
    var h = document.createElement("h3");
    h.textContent = t("techData");
    box.appendChild(h);
    var ts = null;
    try { ts = window.TechSetup && TechSetup.read ? TechSetup.read() : null; } catch (e) {}
    if (!ts) {
      var none = document.createElement("p");
      none.id = "techNone";
      none.textContent = t("techNone");
      box.appendChild(none);
      return;
    }
    var ul = document.createElement("ul");
    ul.id = "techData";
    function row(id, label, val) {
      var li = document.createElement("li"), b = document.createElement("b"), s = document.createElement("span");
      b.textContent = label; s.id = id; s.textContent = val || "—";
      li.appendChild(b); li.appendChild(s); ul.appendChild(li);
    }
    row("techName", t("techName"), ts.name);
    row("techEmail", t("techMail"), ts.email);
    row("techPc", t("techPc"), ts.pc);
    row("techPath", t("techPath"), ts.techtipPath || ts.profile);
    row("techType", t("techKind"), ts.techType);
    row("techDate", t("techDate"), ts.setupDate);
    box.appendChild(ul);
    var btn = document.createElement("button");
    btn.type = "button"; btn.id = "techClear"; btn.className = "sec sm";
    btn.textContent = t("techClear");
    btn.addEventListener("click", function () { if (window.TechSetup) TechSetup.clear(); renderTech(); });
    box.appendChild(btn);
  }

  /* ---------- indexes ---------- */
  function active() { return Object.keys(IX).filter(function (s) { return LK.pref("off." + s) !== "1"; }).map(function (s) { return IX[s]; }); }
  async function permOk(h, ask, mode) {
    if (!h || !h.queryPermission) return false;
    var o = { mode: mode || "readwrite" };
    if (await h.queryPermission(o) === "granted") return true;
    return ask ? (await h.requestPermission(o)) === "granted" : false;
  }
  async function renderIdx() {
    var box = $("idxList"); box.innerHTML = "";
    var shares = Object.keys(IX).sort();
    $("idxNone").hidden = shares.length > 0;
    for (var s of shares) {
      var ix = IX[s], row = document.createElement("div"); row.className = "idx"; row.dataset.share = s;
      var lab = document.createElement("label"), cb = document.createElement("input"), sp = document.createElement("span");
      cb.type = "checkbox"; cb.checked = LK.pref("off." + s) !== "1"; cb.title = t("idxUse");
      cb.addEventListener("change", (function (s, cb) { return function () { LK.pref("off." + s, cb.checked ? "0" : "1"); run(); }; })(s, cb));
      sp.textContent = t("idxInfo", { s: s === "param" ? t("srcParam") : (LK.egnyteById(s) ? t(LK.egnyteById(s).labelKey) : s), n: ix.count != null ? ix.count : ix.entries.length, d: fmtDate(ix.generated) });
      if (Date.now() - new Date(ix.generated) > 30 * 864e5) { sp.textContent += " – " + t("idxOld"); sp.className = "old"; }
      lab.appendChild(cb); lab.appendChild(sp); row.appendChild(lab);
      var egSpec = LK.egnyteById(s);
      var h = egSpec ? HANDLES[egSpec.id] : HANDLES[s];
      if (FS && (egSpec || LIB || h)) {
        var b = document.createElement("button"); b.type = "button"; b.className = "sm upd";
        var target = egSpec ? h : (LIB || h);
        var ok = target ? await permOk(target, false, egSpec ? "read" : "readwrite") : false;
        b.textContent = ok ? "🔄" : t("idxRenew", { s: egSpec ? t(egSpec.labelKey) : s }); b.title = t("idxUpdate");
        b.addEventListener("click", (function (spec, handle, granted) {
          return function () { if (spec) scanEgnyte(spec.id, granted ? handle : null); else build(LIB); };
        })(egSpec, h, ok));
        row.appendChild(b);
      }
      var d = document.createElement("button"); d.type = "button"; d.className = "sm del"; d.textContent = "✕"; d.title = t("idxDel");
      d.addEventListener("click", (function (s) { return async function () { delete IX[s]; await LK.idbDel("ix:" + s); renderIdx(); run(); }; })(s));
      row.appendChild(d); box.appendChild(row);
    }
  }
  async function store(ix) {
    ix.entries.forEach(function (e) { delete e._h; delete e._g; delete e._s; });
    IX[ix.share] = ix; await LK.idbSet("ix:" + ix.share, ix);
    renderIdx(); run();
  }
  /* Combined TechTip file (entries carry .share) is split so each share can still be switched off. */
  async function storeAll(o) {
    var by = {}, i, e, s, keys;
    for (i = 0; i < o.entries.length; i++) {
      e = o.entries[i]; s = e.share || o.share;
      if (!s) continue;
      (by[s] = by[s] || []).push(e);
    }
    keys = Object.keys(by);
    if (!keys.length) { if (o.share) { o.count = o.entries.length; return store(o); } return; }
    for (i = 0; i < keys.length; i++) {
      s = keys[i];
      await store({ app: "looky", version: o.version || C.VERSION, share: s, generated: o.generated, count: by[s].length, entries: by[s] });
    }
  }
  async function build(root) {
    try {
      if (!root) { if (!FS) { msg(t("noFs"), true); return; } root = await window.showDirectoryPicker({ id: "looky-techtip", mode: "readwrite" }); }
      if (LK.indexDirParts(root && root.name) == null) { msg(t("idxBadRoot", { name: (root && root.name) || "" }), true); return; }
      if (!(await permOk(root, true))) { msg(t("idxErr", { e: "permission" }), true); return; }
      LIB = root; await LK.hSet(C.LIB, root);
      msg(t("idxBusy", { n: 0 }));
      var ix = await LK.scanLibrary(root, function (n) { msg(t("idxBusy", { n: n })); });
      var roots = ix.roots || {}, rname;
      for (rname in roots) {
        try { HANDLES[rname] = roots[rname]; await LK.hSet(rname, roots[rname]); } catch (e) {}
      }
      var prev = [];
      Object.keys(IX).forEach(function (s) { (IX[s].entries || []).forEach(function (e) { prev.push(e); }); });
      LK.carryToc(ix.entries, prev);
      var egEntries = [];
      LK.egnyteList().forEach(function (src) { (IX[src.id] && IX[src.id].entries || []).forEach(function (e) { egEntries.push(e); }); });
      LK.carryToc(egEntries, prev);
      lastTechSkip = ix.skipped || 0;
      var packed = LK.combineIndex(ix, egEntries, lastEgSkip);
      var sum = { f: C.INDEX, n: packed.count, k: packed.skipped || 0 };
      var done = t("idxDone", sum);
      if (ix.missing && ix.missing.length) done += " " + t("idxSkipFolder", { s: ix.missing.join(", ") });
      try { await LK.writeIndex(root, packed); msg(done); }
      catch (e) { msg(t("idxWriteErr", { e: e.message || e }) + " " + t("idxSum", sum), true); }
      await storeAll(packed);
    } catch (e) { if (e && e.name === "AbortError") return; msg(t("idxErr", { e: (e && e.message) || e }), true); }
  }
  /* Names and paths only. id selects which Egnyte source; a missing id keeps the manuals source. */
  function setEgnyteBusy(on) {
    egnyteBusy = on;
    LK.egnyteList().forEach(function (src) { var b = $(src.domId); if (b) b.disabled = on; });
    if ($("btnEgnyteCancel")) $("btnEgnyteCancel").hidden = !on;
  }
  function storedEgnyte(exceptId) {
    var out = [];
    LK.egnyteList().forEach(function (src) {
      if (exceptId && src.id === exceptId) return;
      (IX[src.id] && IX[src.id].entries || []).forEach(function (e) { out.push(e); });
    });
    return out;
  }
  async function scanEgnyte(id, root) {
    var spec = LK.egnyteById(id) || LK.egnyteList()[0];
    if (!spec || egnyteBusy) return;
    try {
      if (!root) {
        if (!FS) { egMsg(t("noFs"), true); return; }
        root = await window.showDirectoryPicker({ id: "looky-" + spec.id, mode: "read" });
      }
      if (!root || root.name !== spec.folder) {
        egMsg(t("egnyteBad", { got: (root && root.name) || "", expect: spec.folder }), true);
        return;
      }
      if (!(await permOk(root, true, "read"))) { egMsg(t("idxErr", { e: "permission" }), true); return; }
      await LK.hSet(spec.key, root);
      HANDLES[spec.id] = root;
      egnyteCancel = false; setEgnyteBusy(true);
      egMsg(t("egnyteBusy", { n: 0 }));
      var ix = await LK.scan(root, function (n) { egMsg(t("egnyteBusy", { n: n })); }, spec.id, {
        namesOnly: true, source: spec.id, shouldCancel: function () { return egnyteCancel; }
      });
      if (ix.cancelled || egnyteCancel) { egMsg(t("egnyteCancelled")); return; }
      lastEgSkip = ix.skipped || 0;
      var techEntries = [];
      var prev = [];
      Object.keys(IX).forEach(function (s) {
        (IX[s].entries || []).forEach(function (e) { prev.push(e); if (!LK.isEgnyteId(s)) techEntries.push(e); });
      });
      LK.carryToc(ix.entries, prev);
      var packed = LK.combineIndex({ entries: techEntries, skipped: lastTechSkip, shares: LK.shareNames(), generated: new Date().toISOString() }, storedEgnyte(spec.id).concat(ix.entries), lastEgSkip);
      if (LIB) {
        try { await LK.writeIndex(LIB, packed); }
        catch (e) { egMsg(t("idxWriteErr", { e: e.message || e }), true); }
      }
      await storeAll(packed);
      egMsg(LIB ? t("egnyteDone", { n: ix.count, k: ix.skipped || 0 }) : t("egnyteNoLib", { n: ix.count, k: ix.skipped || 0 }));
    } catch (e) { if (e && e.name === "AbortError") return; egMsg(t("idxErr", { e: (e && e.message) || e }), true); }
    finally {
      setEgnyteBusy(false);
    }
  }
  /* On open: read looky-index.json from the stored folder. queryPermission only; a gesture is a separate button. */
  async function autoLoad() {
    if (!FS || !LIB) { msg(t("autoNoFolder"), false); return; }
    var granted = false;
    try { granted = await permOk(LIB, false, "read"); } catch (e) { granted = false; }
    if (!granted) {
      if ($("btnGrant")) $("btnGrant").hidden = false;
      msg(t("autoNeed"), false);
      return;
    }
    if ($("btnGrant")) $("btnGrant").hidden = true;
    try {
      var o = await LK.readIndex(LIB);
      if (!LK.validIndex(o)) throw new Error("bad");
      await storeAll(o);
      msg(t("autoLoaded", { n: o.entries.length }), false);
    } catch (e) {
      msg(t("autoKeep"), false);
    }
  }
  function loadFiles(files) {
    Array.prototype.forEach.call(files, function (f) {
      f.text().then(function (txt) {
        var o; try { o = JSON.parse(txt); } catch (e) { o = null; }
        if (!LK.validIndex(o)) { msg(t("idxBad"), true); return; }
        var shares = {};
        o.entries.forEach(function (e) { if (e.share || o.share) shares[e.share || o.share] = 1; });
        var names = Object.keys(shares);
        return storeAll(o).then(function () {
          msg(t("idxLoaded", { s: names.join(" + ") || o.share, n: o.entries.length, d: fmtDate(o.generated) }));
        });
      });
    });
  }

  /* ---------- form ---------- */
  /* Suggestions list only families/sub-models present in the active indexes. */
  function canonFamily(name) {
    var k = LK.key(name), hit = null;
    Object.keys(LK.MODELS).forEach(function (f) { if (LK.key(f) === k) hit = f; });
    return hit || name;
  }
  function canonSub(fam, name) {
    var k = LK.key(name), cf = canonFamily(fam || ""), hit = null;
    (LK.MODELS[cf] || []).forEach(function (m) { if (LK.key(m.id) === k) hit = m.id; });
    if (hit) return hit;
    Object.keys(LK.MODELS).forEach(function (f) { LK.MODELS[f].forEach(function (m) { if (!hit && LK.key(m.id) === k) hit = m.id; }); });
    return hit || name;
  }
  function famItems() {
    var G = LK.FAMILY_GROUP || {}, order = Object.keys(LK.MODELS), gl = {}, seen = {}, list = [];
    (LK.GROUPS || []).forEach(function (g, i) { gl[g.id] = { i: i, l: g[lang] || g.nl }; });
    active().forEach(function (ix) { ix.entries.forEach(function (e) {
      if (!e.family) return;
      var f = canonFamily(e.family);
      if (seen[LK.key(f)]) return;
      seen[LK.key(f)] = 1; list.push(f);
    }); });
    list.sort(function (a, b) {
      var ga = (gl[G[a] || "other"] || { i: 99 }).i, gb = (gl[G[b] || "other"] || { i: 99 }).i;
      if (ga !== gb) return ga - gb;
      var ia = order.indexOf(a), ib = order.indexOf(b);
      if (ia < 0) ia = 999; if (ib < 0) ib = 999;
      return ia - ib || (a < b ? -1 : 1);
    });
    return list.map(function (f) { return { v: f, l: (gl[G[f] || "other"] || {}).l || "" }; });
  }
  function subItems() {
    var seen = {}, out = [];
    active().forEach(function (ix) { ix.entries.forEach(function (e) {
      if (!e.submodel) return;
      var cf = canonFamily(e.family || ""), id = canonSub(cf, e.submodel), sk = LK.key(id);
      if (seen[sk]) return;
      seen[sk] = 1;
      out.push({ v: id, l: cf });
    }); });
    out.sort(function (a, b) { return a.v < b.v ? -1 : 1; });
    return out;
  }
  function suggestItems() { return famItems().concat(subItems()); }
  function allExts() {
    var s = [], seen = {};
    LK.EXT.param.concat(LK.EXT.office).forEach(function (x) { x = x.toLowerCase(); if (!seen[x]) { seen[x] = 1; s.push(x); } });
    return s;
  }
  function selectedExts() {
    var all = document.querySelectorAll("#extBoxes input"), on = [];
    Array.prototype.forEach.call(all, function (b) { if (b.checked) on.push(b.value); });
    if (!on.length || on.length === all.length) return null;
    return on;
  }
  var extPanel = null; // null hides the ticks; "param" or "office" shows that group
  function reveal(which) {
    extPanel = which;
    document.querySelectorAll("#extBoxes label").forEach(function (lab) {
      var v = lab.querySelector("input").value;
      var show = which === "param" ? LK.EXT.param.indexOf(v) >= 0 : which === "office" ? LK.EXT.office.indexOf(v) >= 0 : false;
      lab.hidden = !show;
    });
    $("extBoxes").hidden = !which;
    $("extParam").setAttribute("aria-expanded", String(which === "param"));
    $("extOffice").setAttribute("aria-expanded", String(which === "office"));
  }
  function syncQuick() {
    var on = [];
    document.querySelectorAll("#extBoxes input").forEach(function (b) { if (b.checked) on.push(b.value); });
    $("extAll").setAttribute("aria-pressed", String(!on.length && !extPanel));
    $("extParam").setAttribute("aria-pressed", String(extPanel === "param"));
    $("extOffice").setAttribute("aria-pressed", String(extPanel === "office"));
  }
  function panelFor(list) {
    var param = list.every(function (x) { return LK.EXT.param.indexOf(x) >= 0; });
    var office = list.every(function (x) { return LK.EXT.office.indexOf(x) >= 0; });
    if (param && !office) return "param";
    if (office && !param) return "office";
    return "param";
  }
  function setExts(list, panel) {
    // An array ticks exactly those extensions. Empty = no ticks = all types.
    var allow = (list || []).map(function (x) { return x.toLowerCase(); });
    document.querySelectorAll("#extBoxes input").forEach(function (b) { b.checked = allow.indexOf(b.value) >= 0; });
    if (panel !== undefined) reveal(panel);
    syncQuick();
  }
  function toggleGroup(which, list) {
    extAuto = false;
    if (extPanel === which) setExts([], null);
    else setExts(list, which);
    run();
  }
  function buildExt() {
    var box = $("extBoxes"); box.innerHTML = "";
    allExts().forEach(function (x) {
      var lab = document.createElement("label"), cb = document.createElement("input");
      cb.type = "checkbox"; cb.value = x; cb.checked = false;
      cb.addEventListener("change", function () { extAuto = false; syncQuick(); run(); });
      lab.appendChild(cb); lab.appendChild(document.createTextNode(x));
      box.appendChild(lab);
    });
    reveal(null);
  }
  var extAuto = false, timer = 0;
  function later() { clearTimeout(timer); timer = setTimeout(run, 150); }
  function onQuery() {
    var exts = LK.modelExtFromQuery($("q").value);
    if (exts) { setExts(exts, panelFor(exts)); extAuto = true; }
    else if (extAuto) { setExts([], null); extAuto = false; }
    later();
  }
  function q() { return { text: $("q").value, exts: selectedExts(), source: srcFilter }; }
  function run() {
    var res = $("res"), list = active(), qq = q();
    res.dataset.done = "1"; res.innerHTML = "";
    if (!list.length) { $("count").textContent = ""; return; }
    var r = LK.search(list, qq), max = C.MAX_RESULTS;
    $("count").textContent = r.length > max ? t("resultsMax", { n: r.length, m: max }) : r.length ? t("results", { n: r.length }) : t("noRes");
    r.slice(0, max).forEach(function (e) {
      var li = document.createElement("li"); li.className = "r";
      li.innerHTML = '<div class="rn"></div><div class="rp"></div><div class="rm"></div><div class="ra"></div>';
      var specEg = LK.egnyteById(e.source) || LK.egnyteById(e.share);
      li.children[0].textContent = e.name;
      if (e.tocMatch) {
        li.children[0].appendChild(document.createTextNode(" "));
        var hint = document.createElement("span"); hint.className = "toc-hint"; hint.textContent = t("tocHint");
        li.children[0].appendChild(hint);
      }
      li.children[1].textContent = specEg ? (LK.egnyteWinPath(e.path, specEg.id) || e.path) : e.share + "/" + e.path;
      li.children[2].textContent = (e.lastModified ? fmtDate(e.lastModified) + " · " : "") + (e.size ? fmtSize(e.size) : "") + [e.family, e.submodel, e.dossier].filter(Boolean).map(function (x) { return " · " + x; }).join("");
      var a = li.children[3];
      if (specEg) {
        var tag = document.createElement("span"); tag.className = "tag"; tag.textContent = t(specEg.tagKey); a.appendChild(tag);
        var eu = LK.egnyteUrl(e.path, false, specEg.id);
        if (eu) { var el = document.createElement("a"); el.className = "sm eg"; el.href = eu; el.target = "_blank"; el.rel = "noopener"; el.textContent = t("egnyteOpen"); a.appendChild(el); }
        a.appendChild(btn(t("copy"), "cpz", function (b) { copy(LK.egnyteWinPath(e.path, specEg.id), b); }));
      } else {
      if (FS && HANDLES[e.share]) {
        a.appendChild(btn(t("open"), "open", function () { openFile(e, false); }));
        a.appendChild(btn(t("download"), "dl", function () { openFile(e, true); }));
      }
      var sp = LK.sharePointUrl(e.share, e.path);
      if (sp) { var l = document.createElement("a"); l.className = "sm sp"; l.href = sp; l.target = "_blank"; l.rel = "noopener"; l.textContent = t("sharepoint"); a.appendChild(l); }
      a.appendChild(btn(t("copy"), "cp", function (b) { copy(e.share + "/" + e.path, b); }));
      }
      res.appendChild(li);
    });
  }
  function btn(txt, cls, fn) { var b = document.createElement("button"); b.type = "button"; b.className = "sm " + cls; b.textContent = txt; b.addEventListener("click", function () { fn(b); }); return b; }
  function copy(s, b) {
    var done = function () { var o = b.textContent; b.textContent = t("copied"); setTimeout(function () { b.textContent = o; }, 1500); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(s).then(done, fallback); else fallback();
    function fallback() { var ta = document.createElement("textarea"); ta.value = s; document.body.appendChild(ta); ta.select(); try { document.execCommand("copy"); } catch (x) {} ta.remove(); done(); }
    window.__copied = s;
  }
  async function openFile(e, dl) {
    try {
      var h = HANDLES[e.share]; if (!(await permOk(h, true))) return;
      var seg = e.path.split("/"), d = h;
      for (var i = 0; i < seg.length - 1; i++) d = await d.getDirectoryHandle(seg[i]);
      var f = await (await d.getFileHandle(seg[seg.length - 1])).getFile(), url = URL.createObjectURL(f);
      window.__opened = e.path;
      if (dl) { var a = document.createElement("a"); a.href = url; a.download = e.name; document.body.appendChild(a); a.click(); a.remove(); }
      else window.open(url, "_blank");
      setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
    } catch (x) { msg(t("notFound"), true); }
  }

  /* ---------- init ---------- */
  async function init() {
    document.querySelectorAll("#lang button").forEach(function (b) { b.addEventListener("click", function () { lang = b.dataset.l; LK.pref("lang", lang); applyLang(); }); });
    $("btnAdmin").addEventListener("click", function () { LK.pref("admin", adminOn() ? "0" : "1"); applyAdmin(); });
    $("btnUpdate").addEventListener("click", function () { build(null); });
    $("btnGrant").addEventListener("click", async function () {
      if (!LIB) return;
      try { if (!(await permOk(LIB, true, "read"))) { msg(t("autoNeed"), false); return; } }
      catch (e) { msg(t("autoNeed"), false); return; }
      await autoLoad();
    });
    var egHost = $("egnyteButtons");
    if (egHost) {
      LK.egnyteList().forEach(function (src) {
        var b = document.createElement("button");
        b.type = "button"; b.className = "sm"; b.id = src.domId; b.dataset.t = src.labelKey; b.hidden = !FS;
        b.addEventListener("click", function () { scanEgnyte(src.id, null); });
        egHost.appendChild(b);
      });
    }
    $("btnEgnyteCancel").hidden = true;
    $("btnEgnyteCancel").addEventListener("click", function () { egnyteCancel = true; });
    $("srcAll").addEventListener("click", function () { setSrc("all"); run(); });
    $("srcTech").addEventListener("click", function () { setSrc("techtip"); run(); });
    $("srcEgnyte").addEventListener("click", function () { setSrc("egnyte"); run(); });
    $("srcEgnyteAas").addEventListener("click", function () { setSrc("egnyte-aas"); run(); });
    $("srcParam").addEventListener("click", function () { setSrc("param"); run(); });
    $("btnLoad").addEventListener("click", function () { $("file").click(); });
    $("file").addEventListener("change", function () { loadFiles(this.files); this.value = ""; });
    $("btnHelp").addEventListener("click", function () { $("help").hidden = false; });
    $("helpClose").addEventListener("click", function () { $("help").hidden = true; });
    buildExt();
    $("clear").addEventListener("click", function () { $("q").value = ""; extAuto = false; setExts([], null); run(); });
    $("f").addEventListener("submit", function (e) { e.preventDefault(); document.activeElement && document.activeElement.blur(); run(); });
    $("extAll").addEventListener("click", function () { extAuto = false; setExts([], null); run(); });
    $("extParam").addEventListener("click", function () { toggleGroup("param", LK.EXT.param); });
    $("extOffice").addEventListener("click", function () { toggleGroup("office", LK.EXT.office); });
    LK.combo($("q"), suggestItems, function () { onQuery(); });
    function net() { $("off").hidden = navigator.onLine; }
    window.addEventListener("online", net); window.addEventListener("offline", net); net();
    try {
      var keys = await LK.idbKeys();
      for (var k of keys) {
        if (k.indexOf("ix:") === 0) { var o = await LK.idbGet(k); if (LK.validIndex(o)) IX[o.share] = o; }
      }
    } catch (e) {}
    try { LIB = await LK.hGet(C.LIB); } catch (e) {}
    try {
      var egs = LK.egnyteList(), ei;
      for (ei = 0; ei < egs.length; ei++) {
        var eh = await LK.hGet(egs[ei].key);
        if (eh) HANDLES[egs[ei].id] = eh;
      }
    } catch (e3) {}
    for (var s of LK.shareNames().concat(Object.keys(IX))) { try { var h = await LK.hGet(s); if (h && h !== LIB) HANDLES[s] = h; } catch (e2) {} }
    if ($("appVer")) $("appVer").textContent = "v" + C.VERSION;
    applyLang();
    try { await autoLoad(); } catch (e) { msg(t("autoKeep"), false); }
    run();
    document.body.dataset.ready = "1";
    if ("serviceWorker" in navigator && location.protocol !== "file:") navigator.serviceWorker.register("sw.js").catch(function () {});
  }
  document.addEventListener("DOMContentLoaded", init);
})(window.LK);
