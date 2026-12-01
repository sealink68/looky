/* core.js – pure logic: normalising, glossary expansion, path parsing, scanning a share, searching. */
"use strict";
(function (LK) {
  var C = LK.CFG;
  LK.norm = function (s) {
    return String(s == null ? "" : s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/ß/g, "ss");
  };
  LK.ext = function (name) { var m = /(\.[^.\\/]+)$/.exec(name || ""); return m ? m[1].toLowerCase() : ""; };

  /* glossary lookup: normalised word -> list of normalised variants */
  var GL = null;
  function gl() {
    if (GL) return GL; GL = {};
    LK.GLOSSARY.forEach(function (row) {
      var n = row.map(LK.norm);
      n.forEach(function (w) { var a = GL[w] || []; n.forEach(function (x) { if (a.indexOf(x) < 0) a.push(x); }); GL[w] = a; });
    });
    return GL;
  }
  /* "porte coulissante klant" -> [[variants of "porte coulissante"], [variants of "klant"]]; multi-word glossary terms first */
  LK.terms = function (text) {
    var t = LK.norm(text).replace(/[_\-.\\/,;]+/g, " ").replace(/\s+/g, " ").trim(), g = gl(), out = [];
    if (!t) return out;
    Object.keys(g).filter(function (k) { return k.indexOf(" ") > 0; }).sort(function (a, b) { return b.length - a.length; })
      .forEach(function (k) { var i = (" " + t + " ").indexOf(" " + k + " "); if (i >= 0) { out.push(g[k]); t = (t.slice(0, i) + " " + t.slice(i + k.length)).trim(); } });
    t.split(" ").filter(Boolean).forEach(function (w) { out.push(g[w] ? g[w] : [w]); });
    return out.map(function (vs) { // also match glued forms ("sliding door" ~ "sliding_door"/"slidingdoor")
      var r = []; vs.forEach(function (v) { r.push(v); if (v.indexOf(" ") > 0) { r.push(v.replace(/ /g, "_")); r.push(v.replace(/ /g, "")); r.push(v.replace(/ /g, "-")); } });
      return r;
    });
  };

  /* known families/submodels, normalised */
  var FAM = {}, SUB = {}, SUBS = [];
  function sp(s) { return LK.norm(s).replace(/[\/_\-\s.]+/g, " ").trim(); } // "ES_200-T" -> "es 200 t"
  function key(s) { return sp(s).replace(/ /g, ""); } // "ES 200" / "es-200" / "ES200" -> "es200"
  LK.sp = sp; LK.key = key;
  Object.keys(LK.MODELS).forEach(function (f) {
    FAM[LK.norm(f)] = FAM[sp(f)] = FAM[key(f)] = f;
    LK.MODELS[f].forEach(function (m) {
      var o = { f: f, id: m.id }; SUB[LK.norm(m.id)] = SUB[sp(m.id)] = SUB[key(m.id)] = o;
      SUBS.push({ k: " " + sp(m.id) + " ", g: " " + key(m.id) + " ", o: o });
    });
  });
  SUBS.sort(function (a, b) { return b.k.length - a.k.length; }); // longest first: "TS 92 XEA" before "TS 92"
  /* whole-word match, also ignoring spaces/dashes/underscores ("ES 200" = "ES200" = "es-200") */
  function hasPhrase(path, phrase) {
    var want = sp(phrase).split(" ").filter(Boolean);
    if (!want.length) return false;
    var parts = sp(path).split(" ").filter(Boolean), g = want.join(""), w = want.length, i, j, ok;
    for (i = 0; i + w <= parts.length; i++) {
      ok = true;
      for (j = 0; j < w; j++) if (parts[i + j] !== want[j]) { ok = false; break; }
      if (ok) return true;
    }
    for (i = 0; i < parts.length; i++) if (parts[i] === g) return true;
    for (w = 2; w <= 4; w++) for (i = 0; i + w <= parts.length; i++) if (parts.slice(i, i + w).join("") === g) return true;
    return false;
  }
  function word(h, q) { return hasPhrase(String(h).trim(), q); }
  LK.word = word; LK.hasPhrase = hasPhrase;
  function famOf(s) { return FAM[key(s)] || FAM[sp(s)] || FAM[LK.norm(s)] || null; }
  function subOf(s, fam) {
    var k = key(s), i, fallback = null;
    for (i = 0; i < SUBS.length; i++) {
      var o = SUBS[i].o;
      if (key(o.id) !== k) continue;
      if (fam && key(o.f) === key(fam)) return o;
      if (!fallback) fallback = o;
    }
    return fam ? null : fallback;
  }
  /* defaults for a chosen sub-model; family disambiguates "Family/Model" keys */
  LK.modelExt = function (sub, fam) {
    var map = LK.MODEL_EXT || {}, keys = Object.keys(map), i, loose = null, specific = [];
    for (i = 0; i < keys.length; i++) {
      var parts = keys[i].split("/"), ms = parts.length > 1 ? parts[1] : parts[0], fs = parts.length > 1 ? parts[0] : "";
      if (key(ms) !== key(sub)) continue;
      if (fs) specific.push({ f: fs, v: map[keys[i]] }); else loose = map[keys[i]];
    }
    if (fam) for (i = 0; i < specific.length; i++) if (key(specific[i].f) === key(fam)) return specific[i].v;
    return loose || (specific.length === 1 ? specific[0].v : null);
  };
  /* query contains a model that has default extensions (TPB-M04, "tpb m04", "kerberos tpb-m04") */
  LK.modelExtFromQuery = function (query) {
    var best = null, bestLen = 0, keys = Object.keys(LK.MODEL_EXT || {}), i;
    for (i = 0; i < keys.length; i++) {
      var ms = keys[i].split("/").pop();
      if (!hasPhrase(String(query || ""), ms)) continue;
      if (key(ms).length < bestLen) continue;
      best = LK.modelExt(ms, null); bestLen = key(ms).length;
    }
    return best;
  };
  var NAME_RE = /^(.+?)_(.+)_([^_]+)_(\d{4}-\d\d-\d\d_\d{4})(\.[^.]+)?$/; // ESC_tool: <Family>_<SubModel>_<Dossier>_<stamp>.<ext>
  var INFO_RE = /^(.+?)_(.+)_([^_]+)_info\.pdf$/i;

  /* derive {family, submodel, dossier} from path segments + file name; tolerant for unknown structures (ESA_Share) */
  /* derive {family, submodel, dossier} generically (ESC_Share and ESA_Share, other names):
     container = first folder named like "projecten" (C.CONTAINERS), else the top-level folder;
     family = folder under the container, dossier = next folder (only when the file lies inside a dossier folder).
     File names <Family>_<SubModel>_<Dossier>_<stamp>.<ext> (ESC_tool scheme) refine/override sub-model + dossier. */
  LK.parse = function (path) {
    var seg = path.split("/"), name = seg[seg.length - 1], dirs = seg.length - 1, r = {}, i, m, c = -1;
    for (i = 0; i < dirs; i++) if (C.CONTAINERS.indexOf(LK.norm(seg[i])) >= 0) { c = i; break; }
    var named = c >= 0;
    if (!named && dirs >= 3) c = 0; // no projecten-like folder: the top-level folder plays that role
    if (c >= 0 && dirs >= c + 2 && (named || dirs >= c + 3)) {
      r.family = famOf(seg[c + 1]) || seg[c + 1];
      if (dirs >= c + 3) {
        var subFolder = subOf(seg[c + 2], r.family) || (!r.family ? subOf(seg[c + 2]) : null);
        if (subFolder) {
          r.submodel = subFolder.id; if (!famOf(seg[c + 1])) r.family = subFolder.f;
          else r.family = famOf(seg[c + 1]) || r.family;
          if (dirs >= c + 4) r.dossier = seg[c + 3];
        } else r.dossier = seg[c + 2];
      }
    }
    m = NAME_RE.exec(name) || INFO_RE.exec(name);
    if (m && (famOf(m[1]) || (r.family && key(r.family) === key(m[1])))) {
      r.family = famOf(m[1]) || r.family;
      r.submodel = (subOf(m[2], r.family) || subOf(m[2]) || {}).id || m[2];
      if (!r.dossier) r.dossier = m[3];
    }
    if (!r.family) for (i = 0; i < dirs; i++) if (famOf(seg[i])) { r.family = famOf(seg[i]); break; }
    if (!r.submodel) { // known sub-model as whole words ("ES 200", "ES_200", "es200", "TPB M04")
      for (i = 0; i < SUBS.length; i++) {
        var x = SUBS[i];
        if (hasPhrase(path, x.o.id) && (!r.family || key(x.o.f) === key(r.family))) { r.submodel = x.o.id; if (!r.family) r.family = x.o.f; break; }
      }
    }
    return r;
  };

  /* A syncing library moves files mid-scan; those calls reject and must not abort the walk. */
  function skipErr(e) {
    var n = e && e.name;
    return n === "NotFoundError" || n === "NotReadableError" || n === "NotAllowedError" || n === "SecurityError";
  }
  function skipName(name) { return !name || C.SKIP.test(name); }

  /* recursive scan of one directory. shareName is stored on every entry.
     opt.namesOnly: record name and path only (no getFile — Egnyte streams content).
     opt.source: "techtip" (default) or "egnyte". opt.shouldCancel() stops the walk; partial entries are returned with cancelled:true. */
  LK.scan = async function (root, progress, shareName, opt) {
    opt = opt || {};
    var entries = [], n = 0, skipped = 0, share = shareName || root.name, source = opt.source || "techtip", cancelled = false;
    async function walk(dir, pre) {
      if (cancelled) return;
      if (opt.shouldCancel && opt.shouldCancel()) { cancelled = true; return; }
      var it;
      try { it = dir.values(); }
      catch (e) { if (skipErr(e)) { skipped++; return; } throw e; }
      while (true) {
        if (opt.shouldCancel && opt.shouldCancel()) { cancelled = true; return; }
        var step;
        try { step = await it.next(); }
        catch (e) { if (skipErr(e)) { skipped++; return; } throw e; }
        if (step.done) return;
        var ent = step.value;
        try {
          if (!ent || skipName(ent.name)) { skipped++; continue; }
          var p = pre ? pre + "/" + ent.name : ent.name;
          if (ent.kind === "directory") { await walk(ent, p); continue; }
          if (ent.name === C.INDEX) continue;
          var size = 0, lm = 0;
          if (!opt.namesOnly) {
            var f = null;
            if (typeof ent.getFile === "function") {
              try { f = await ent.getFile(); }
              catch (e) { if (skipErr(e)) { skipped++; continue; } throw e; }
            }
            if (!f) { skipped++; continue; }
            size = f.size; lm = f.lastModified;
          }
          var o = { share: share, source: source, path: p, name: ent.name, ext: LK.ext(ent.name), size: size, lastModified: lm }, d = LK.parse(p);
          if (d.family) o.family = d.family; if (d.submodel) o.submodel = d.submodel; if (d.dossier) o.dossier = d.dossier;
          entries.push(o);
          if (progress && (++n === 1 || n % 50 === 0)) progress(n);
        } catch (e) { if (skipErr(e)) { skipped++; continue; } throw e; }
      }
    }
    await walk(root, "");
    if (progress) progress(n);
    entries.sort(function (a, b) { return b.lastModified - a.lastModified; });
    return { app: "looky", version: C.VERSION, share: share, source: source, generated: new Date().toISOString(), count: entries.length, skipped: skipped, cancelled: cancelled, entries: entries };
  };
  /* Cheap change check: file count, names, size and lastModified. namesOnly skips getFile (Egnyte streams content) and records 0,0. */
  LK.dirSignature = async function (dir, opt) {
    opt = opt || {};
    var rows = [];
    async function walk(d, pre) {
      var it;
      try { it = d.values(); }
      catch (e) { if (skipErr(e)) return; throw e; }
      while (true) {
        var step;
        try { step = await it.next(); }
        catch (e) { if (skipErr(e)) return; throw e; }
        if (step.done) return;
        var ent = step.value;
        try {
          if (!ent || skipName(ent.name)) continue;
          var p = pre ? pre + "/" + ent.name : ent.name;
          if (ent.kind === "directory") { await walk(ent, p); continue; }
          if (ent.name === C.INDEX) continue;
          var size = 0, lm = 0;
          if (!opt.namesOnly) {
            var f = null;
            if (typeof ent.getFile === "function") {
              try { f = await ent.getFile(); }
              catch (e) { if (skipErr(e)) continue; throw e; }
            }
            if (!f) continue;
            size = f.size || 0; lm = f.lastModified || 0;
          }
          rows.push(p + "\t" + size + "\t" + lm);
        } catch (e) { if (skipErr(e)) continue; throw e; }
      }
    }
    await walk(dir, "");
    rows.sort();
    return rows.length + "\n" + rows.join("\n");
  };
  LK.entriesSignature = function (entries, namesOnly) {
    var rows = [];
    (entries || []).forEach(function (e) {
      if (!e || skipName(e.name) || e.name === C.INDEX) return;
      rows.push((e.path || e.name) + "\t" + (namesOnly ? 0 : (e.size || 0)) + "\t" + (namesOnly ? 0 : (e.lastModified || 0)));
    });
    rows.sort();
    return rows.length + "\n" + rows.join("\n");
  };
  /* Normalise SHARES entries: "ESC_Share" or {name, path, optional, source}. */
  LK.shareSpecs = function () {
    return (C.SHARES || []).map(function (s) {
      if (typeof s === "string") return { name: s, path: [s], optional: false, source: "techtip" };
      var path = (s.path && s.path.length) ? s.path.slice() : [s.name || s.id];
      var name = s.name || s.id || path[path.length - 1];
      return { name: name, path: path, optional: !!s.optional, source: s.source || "techtip" };
    });
  };
  LK.shareNames = function () { return LK.shareSpecs().map(function (s) { return s.name; }); };
  /* TechTip library root -> one index. Nested shares are read-only; a missing optional folder is listed, not created. */
  LK.scanLibrary = async function (root, progress) {
    var entries = [], skipped = 0, shares = [], missing = [], roots = {}, i, spec, dir, part;
    var specs = LK.shareSpecs();
    async function at(parts) {
      var d = root, j;
      for (j = 0; j < parts.length; j++) d = await d.getDirectoryHandle(parts[j]);
      return d;
    }
    for (i = 0; i < specs.length; i++) {
      spec = specs[i];
      try { dir = await at(spec.path); }
      catch (e) {
        if (skipErr(e)) { if (spec.optional) missing.push(spec.name); else skipped++; continue; }
        throw e;
      }
      part = await LK.scan(dir, progress, spec.name, { source: spec.source });
      entries = entries.concat(part.entries);
      skipped += part.skipped || 0;
      shares.push(spec.name);
      roots[spec.name] = dir;
    }
    entries.sort(function (a, b) { return b.lastModified - a.lastModified; });
    return { app: "looky", version: C.VERSION, generated: new Date().toISOString(), count: entries.length, skipped: skipped, shares: shares, missing: missing, roots: roots, entries: entries };
  };
  /* One file for TechTip shares and every Egnyte source. Entries without source stay TechTip.
     An Egnyte entry keeps its own id as share (egnyte, egnyte-aas, …) so an older manuals index still loads. */
  LK.egnyteList = function () {
    var raw = C.EGNYTE, list = [], i, s;
    if (!raw) return list;
    if (!Array.isArray(raw)) raw = [raw];
    for (i = 0; i < raw.length; i++) {
      s = raw[i] || {};
      list.push({
        id: s.id || "egnyte",
        key: s.key || s.KEY || "Egnyte",
        folder: s.folder || s.FOLDER,
        web: s.web || s.WEB || "",
        drive: s.drive || s.DRIVE || "",
        labelKey: s.labelKey || "egnytePick",
        tagKey: s.tagKey || s.labelKey || "egnyteTag",
        domId: s.domId || "btnEgnyte",
        verified: s.verified !== false
      });
    }
    return list;
  };
  LK.egnyteById = function (id) {
    var list = LK.egnyteList(), i;
    for (i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  };
  LK.isEgnyteId = function (id) { return !!LK.egnyteById(id); };
  LK.combineIndex = function (tech, egnyteEntries, egSkipped) {
    var entries = [], list = (tech && tech.entries) || [], i, c, id, sources;
    for (i = 0; i < list.length; i++) {
      id = list[i].source || list[i].share;
      if (LK.isEgnyteId(id)) continue;
      c = Object.assign({}, list[i]);
      if (!c.source) c.source = "techtip";
      entries.push(c);
    }
    list = egnyteEntries || [];
    for (i = 0; i < list.length; i++) {
      c = Object.assign({}, list[i]);
      id = LK.isEgnyteId(c.source) ? c.source : (LK.isEgnyteId(c.share) ? c.share : "egnyte");
      c.source = id;
      c.share = id;
      entries.push(c);
    }
    entries.sort(function (a, b) { return (b.lastModified || 0) - (a.lastModified || 0); });
    sources = ["techtip"];
    entries.forEach(function (e) { if (e.source && sources.indexOf(e.source) < 0) sources.push(e.source); });
    return {
      app: "looky", version: C.VERSION, generated: (tech && tech.generated) || new Date().toISOString(),
      count: entries.length, skipped: ((tech && tech.skipped) || 0) + (egSkipped || 0),
      shares: (tech && tech.shares) || LK.shareNames(), sources: sources, entries: entries
    };
  };
  /* Folder view: source web + encoded segments + "?p=". A file opens its parent folder; asFolder opens that folder. */
  LK.egnyteUrl = function (relPath, asFolder, id) {
    var spec = (id && LK.egnyteById(id)) || LK.egnyteList()[0];
    var base = spec && (spec.web || "").replace(/\/+$/, "");
    if (!base) return null;
    var parts = String(relPath || "").split("/").filter(function (s) { return s.length; });
    if (!asFolder && parts.length) parts.pop();
    var tail = parts.map(encodeURIComponent).join("/");
    return base + (tail ? "/" + tail : "") + "?p=";
  };
  LK.egnyteWinPath = function (relPath, id) {
    var spec = (id && LK.egnyteById(id)) || LK.egnyteList()[0];
    var base = spec && (spec.drive || "").replace(/\\+$/, "");
    if (!base) return null;
    if (!relPath) return base;
    return base + "\\" + String(relPath).split("/").join("\\");
  };
  /* Where to write looky-index.json, from the picked folder's leaf name. null = do not create anything. */
  LK.indexDirParts = function (name) {
    var n = LK.norm(name || "").replace(/[\s_\-]+/g, " ").trim();
    if (n === "techtip documenten" || n === "techtip documents") return (C.UPLOAD || ["General", "Upload"]).slice();
    if (n === "general") return ["Upload"];
    if (n === "upload") return [];
    return null;
  };
  /* Reads looky-index.json from the picked folder. Does not create folders. Same depth rules as writeIndex. */
  LK.readIndex = async function (root) {
    var parts = LK.indexDirParts(root && root.name);
    if (!parts) { var err = new Error("bad-root"); err.name = "BadRootError"; throw err; }
    var dir = root, i, fh, file;
    for (i = 0; i < parts.length; i++) dir = await dir.getDirectoryHandle(parts[i]);
    fh = await dir.getFileHandle(C.INDEX);
    file = await fh.getFile();
    return JSON.parse(await file.text());
  };
  LK.writeIndex = async function (root, idx) {
    var parts = LK.indexDirParts(root && root.name);
    if (!parts) { var err = new Error("bad-root"); err.name = "BadRootError"; throw err; }
    var dir = root, i;
    for (i = 0; i < parts.length; i++) dir = await dir.getDirectoryHandle(parts[i], { create: true });
    var fh = await dir.getFileHandle(C.INDEX, { create: true }), w = await fh.createWritable();
    await w.write(JSON.stringify(idx)); await w.close();
  };
  LK.validIndex = function (o) {
    if (!o || o.app !== "looky" || !Array.isArray(o.entries)) return false;
    if (typeof o.share === "string") return true;
    return o.entries.every(function (e) { return e && typeof e.share === "string"; });
  };

  /* SharePoint link: base of the share + each path segment encodeURIComponent'd; null when the share is unknown */
  LK.sharePointUrl = function (share, path) {
    var k = function (x) { return LK.norm(x).replace(/[\s_\-]+/g, "_"); }, m = C.SHAREPOINT || {}, base = null;
    Object.keys(m).forEach(function (s) { if (k(s) === k(share)) base = m[s]; });
    if (!base || !path) return null;
    return base.replace(/\/+$/, "") + "/" + String(path).split("/").filter(Boolean).map(encodeURIComponent).join("/");
  };

  /* file-type filter text -> list of extensions or null (= all) */
  LK.typeExts = function (v) {
    var n = LK.norm(v).trim(), T = LK.T;
    if (!n || n === "*" || ["nl", "fr"].some(function (l) { return LK.norm(T[l].tAll) === n; })) return null;
    if (["nl", "fr"].some(function (l) { return LK.norm(T[l].tParam) === n; }) || n === "param" || n === "parameter" || n === "firmware") return LK.EXT.param;
    if (n === "office" || ["nl", "fr"].some(function (l) { return LK.norm(T[l].tOffice) === n; })) return LK.EXT.office;
    return n.split(/[\s,;]+/).filter(Boolean).map(function (x) { return x.charAt(0) === "." ? x : "." + x; });
  };

  /* one free-text query: every word (glossary-aware) must match the name/path fields or, failing that, TOC keywords.
     TOC-only hits sort after filename hits. exts null = every extension. */
  function nameHit(e, variant) {
    if (!variant) return false;
    if (e.family && (hasPhrase(e.family, variant) || key(e.family) === key(variant))) return true;
    if (e.submodel && (hasPhrase(e.submodel, variant) || key(e.submodel) === key(variant))) return true;
    if (e.dossier && LK.norm(e.dossier).indexOf(LK.norm(variant).replace(/\s+/g, "")) >= 0) return true;
    var blob = (e.path || "") + " " + (e.name || "");
    if (hasPhrase(blob, variant)) return true;
    var v = LK.norm(variant).replace(/[\s_\-]+/g, ""), hay = LK.norm(blob).replace(/[\s_\-]+/g, "");
    return v.length >= 4 && hay.indexOf(v) >= 0;
  }
  function tocHit(e, variant) {
    if (!e.toc || !variant) return false;
    if (hasPhrase(e.toc, variant)) return true;
    var v = LK.norm(variant).replace(/[\s_\-]+/g, ""), hay = LK.norm(e.toc).replace(/[\s_\-]+/g, "");
    return v.length >= 4 && hay.indexOf(v) >= 0;
  }
  /* Keep toc from a previous index when the file is unchanged. A names-only rescan (size and time both 0) keeps it too. */
  LK.carryToc = function (entries, previous) {
    var map = {}, i, e, old;
    previous = previous || [];
    for (i = 0; i < previous.length; i++) {
      e = previous[i];
      if (e && e.path && e.toc) map[(e.share || "") + "\0" + e.path] = e;
    }
    entries = entries || [];
    for (i = 0; i < entries.length; i++) {
      e = entries[i];
      old = map[(e.share || "") + "\0" + e.path];
      if (!old) continue;
      if ((!e.size && !e.lastModified) || (e.size === old.size && e.lastModified === old.lastModified)) e.toc = old.toc;
    }
    return entries;
  };
  LK.search = function (indexes, q) {
    var text = q.text != null ? q.text : [q.family, q.submodel, q.dossier, q.customer].filter(Boolean).join(" ");
    var groups = LK.terms(text), exts = q.exts != null ? q.exts : LK.typeExts(q.type || ""), out = [];
    indexes.forEach(function (ix) {
      ix.entries.forEach(function (e) {
        if (exts && exts.indexOf((e.ext || LK.ext(e.name)).toLowerCase()) < 0) return;
        var specEg = LK.egnyteById(e.source) || LK.egnyteById(e.share);
        var es = specEg ? specEg.id : (e.source === "param" || e.share === "param" ? "param" : "techtip");
        if (q.source && q.source !== "all" && es !== q.source) return;
        var viaToc = false, i, g;
        for (i = 0; i < groups.length; i++) {
          g = groups[i];
          var inName = g.some(function (v) { return nameHit(e, v); });
          if (inName) continue;
          if (!g.some(function (v) { return tocHit(e, v); })) return;
          viaToc = true;
        }
        out.push(Object.assign({ share: ix.share, tocMatch: viaToc }, e));
      });
    });
    out.sort(function (a, b) {
      var ta = a.tocMatch ? 1 : 0, tb = b.tocMatch ? 1 : 0;
      if (ta !== tb) return ta - tb;
      return (b.lastModified || 0) - (a.lastModified || 0);
    });
    return out;
  };
})(window.LK);
