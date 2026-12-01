/* File System Access mock (same idea as ESC_tool/tools/pwtest/mock.js). Tree from sessionStorage 'mocktree':
   {"ESC_Share": {"projecten": {"Kentaur": {...}}, "a.pdf": [size, minutesAgo]}} */
(function () {
  var perm = sessionStorage.getItem("perm") || "granted";
  window.__log = [];
  function nf() { return Promise.reject(Object.assign(new Error("nf"), { name: "NotFoundError" })); }
  function Dir(name) { this.kind = "directory"; this.name = name; this.c = {}; }
  function Fil(name, data, mt) { this.kind = "file"; this.name = name; this.data = data; this.mt = mt; }
  Dir.prototype.getDirectoryHandle = function (n, o) {
    var e = this.c[n];
    if (e && e.kind === "directory") return Promise.resolve(e);
    if (o && o.create) { e = this.c[n] = new Dir(n); return Promise.resolve(e); }
    return nf();
  };
  Dir.prototype.getFileHandle = function (n, o) { var e = this.c[n]; if (!e) { if (!(o && o.create)) return nf(); e = this.c[n] = new Fil(n, "", Date.now()); } return Promise.resolve(e); };
  Dir.prototype.values = async function* () {
    if (this.err) throw Object.assign(new Error("A requested file or directory could not be found at the time an operation was processed."), { name: this.err });
    if (sessionStorage.getItem("egnyteSlow") === "1" && this.name === "AA- HANDLEIDINGEN - MANUELS") {
      window.__egnyteWaiting = true;
      await new Promise(function (res) { window.__egnyteRelease = res; });
    }
    for (var k in this.c) yield this.c[k];
  };
  Dir.prototype.queryPermission = function () { return Promise.resolve(perm); };
  Dir.prototype.requestPermission = function () { window.__log.push("request"); perm = "granted"; sessionStorage.setItem("perm", "granted"); return Promise.resolve("granted"); };
  Fil.prototype.getFile = function () {
    window.__gf = (window.__gf || 0) + 1;
    if (this.err) return Promise.reject(Object.assign(new Error("A requested file or directory could not be found at the time an operation was processed."), { name: this.err }));
    return Promise.resolve(new File([this.data], this.name, { lastModified: this.mt }));
  };
  Fil.prototype.createWritable = function () { var s = this; return Promise.resolve({ write: function (d) { s.data = typeof d === "string" ? d : String(d == null ? "" : d); s.mt = Date.now(); if (s.name === "looky-index.json") sessionStorage.setItem("savedIndex", s.data); window.__log.push("write " + s.name); return Promise.resolve(); }, close: function () { return Promise.resolve(); } }); };
  function build(name, spec) {
    var d = new Dir(name);
    if (spec && typeof spec.__throw === "string") { d.err = spec.__throw; return d; }
    Object.keys(spec).forEach(function (k) {
      var v = spec[k];
      if (Array.isArray(v)) { var f = new Fil(k, "x".repeat(Math.max(0, v[0] | 0)), Date.now() - (v[1] || 0) * 60000); if (v[2]) f.err = v[2]; d.c[k] = f; }
      else d.c[k] = build(k, v);
    });
    return d;
  }
  var tree = JSON.parse(sessionStorage.getItem("mocktree") || "{}"), rn = Object.keys(tree)[0] || "ESC_Share";
  var root = window.__root = build(rn, tree[rn] || {});
  var savedIndex = sessionStorage.getItem("savedIndex");
  if (savedIndex && root.c.General && root.c.General.c.Upload) root.c.General.c.Upload.c["looky-index.json"] = new Fil("looky-index.json", savedIndex, Date.now());
  function picked() { try { var v = JSON.parse(sessionStorage.getItem("picked") || "[]"); return Array.isArray(v) ? v : []; } catch (e) { return []; } }
  window.showDirectoryPicker = function (opts) {
    window.__log.push("picker");
    if (opts && opts.id === "looky-egnyte-aas") {
      window.__log.push("picker-egnyte");
      window.__log.push("picker-aas");
      var an = sessionStorage.getItem("aasName") || "AAS";
      var aspec = {};
      try { aspec = JSON.parse(sessionStorage.getItem("mockaas") || "{}"); } catch (e2) {}
      window.__aas = build(an, aspec);
      return Promise.resolve(window.__aas);
    }
    if (opts && opts.id === "looky-egnyte") {
      window.__log.push("picker-egnyte");
      var name = sessionStorage.getItem("egnyteName") || "AA- HANDLEIDINGEN - MANUELS";
      var spec = {};
      try { spec = JSON.parse(sessionStorage.getItem("mockegnyte") || "{}"); } catch (e) {}
      window.__egnyte = build(name, spec);
      return Promise.resolve(window.__egnyte);
    }
    var want = sessionStorage.getItem("pickAs") || "";
    if (want === "General" && root.c.General) return Promise.resolve(root.c.General);
    if (want === "Upload" && root.c.General && root.c.General.c.Upload) return Promise.resolve(root.c.General.c.Upload);
    if (want === "random") {
      if (!window.__rand) window.__rand = new Dir("IetsAnders");
      return Promise.resolve(window.__rand);
    }
    return Promise.resolve(root);
  };
  window.__hGet = function (s) {
    if (picked().indexOf(s) < 0) return Promise.resolve(undefined);
    if (s === "EgnyteAAS") {
      if (!window.__aas) {
        var an = sessionStorage.getItem("aasName") || "AAS";
        var aspec = {};
        try { aspec = JSON.parse(sessionStorage.getItem("mockaas") || "{}"); } catch (e2) {}
        window.__aas = build(an, aspec);
      }
      return Promise.resolve(window.__aas);
    }
    if (s === "Egnyte") {
      if (!window.__egnyte) {
        var name = sessionStorage.getItem("egnyteName") || "AA- HANDLEIDINGEN - MANUELS";
        var spec = {};
        try { spec = JSON.parse(sessionStorage.getItem("mockegnyte") || "{}"); } catch (e) {}
        window.__egnyte = build(name, spec);
      }
      return Promise.resolve(window.__egnyte);
    }
    if (s === "param" && root.c.General && root.c.General.c.Upload && root.c.General.c.Upload.c.projecten && root.c.General.c.Upload.c.projecten.c.param)
      return Promise.resolve(root.c.General.c.Upload.c.projecten.c.param);
    if (root.c[s] && root.c[s].kind === "directory") return Promise.resolve(root.c[s]);
    return Promise.resolve(root);
  };
  window.__hSet = function (s) {
    var list = picked(); if (list.indexOf(s) < 0) list.push(s);
    sessionStorage.setItem("picked", JSON.stringify(list)); return Promise.resolve();
  };
  window.open = function (u) { window.__log.push("open " + u.slice(0, 5)); };
})();
