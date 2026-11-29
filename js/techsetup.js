/* techsetup.js – shared TechTip setup (v1). No dependencies. Copy this file unchanged into another app.
   The Windows setup script opens the app as ?setup=<base64url(JSON UTF-8), no padding>.
   A valid payload (v === 1) is merged into localStorage "sealink68.techSetup" and the query is removed.
   Anything invalid is ignored (console.warn only). Nothing is sent over the network.
   window.TechSetup.read() / .clear() / .consume() */
"use strict";
(function (w) {
  var KEY = "sealink68.techSetup";
  function read() {
    try {
      var o = JSON.parse(w.localStorage.getItem(KEY) || "");
      return o && typeof o === "object" ? o : null;
    } catch (e) { return null; }
  }
  function b64urlToUtf8(s) {
    var b = String(s).replace(/-/g, "+").replace(/_/g, "/");
    var pad = b.length % 4;
    if (pad) b += "====".slice(pad);
    var bin = w.atob(b), bytes = new Uint8Array(bin.length), i;
    for (i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    if (typeof TextDecoder !== "undefined") return new TextDecoder("utf-8").decode(bytes);
    var hex = "";
    for (i = 0; i < bytes.length; i++) hex += "%" + (bytes[i] < 16 ? "0" : "") + bytes[i].toString(16);
    return decodeURIComponent(hex);
  }
  function merge(prev, data) {
    var next = {}, k, v;
    function copy(src) {
      if (!src) return;
      Object.keys(src).forEach(function (key) {
        if (key === "updated") return;
        v = src[key];
        if (typeof v === "string" || typeof v === "number" || typeof v === "boolean") next[key] = v;
      });
    }
    copy(prev); copy(data); next.v = 1; next.updated = new Date().toISOString();
    return next;
  }
  function strip() {
    try {
      var u = new URL(w.location.href);
      if (!u.searchParams.has("setup")) return;
      u.searchParams.delete("setup");
      w.history.replaceState(w.history.state, "", u.pathname + u.search + u.hash);
    } catch (e) {}
  }
  function consume() {
    var q = "";
    try { q = new URL(w.location.href).searchParams.get("setup") || ""; } catch (e) { return read(); }
    if (!q) return read();
    var data = null;
    try { data = JSON.parse(b64urlToUtf8(q)); } catch (e) { w.console.warn("tech setup ignored"); return read(); }
    if (!data || typeof data !== "object" || data.v !== 1) { w.console.warn("tech setup ignored"); return read(); }
    var next = merge(read(), data);
    try { w.localStorage.setItem(KEY, JSON.stringify(next)); } catch (e) { w.console.warn("tech setup ignored"); return read(); }
    strip();
    return next;
  }
  function clear() { try { w.localStorage.removeItem(KEY); } catch (e) {} }
  w.TechSetup = { KEY: KEY, read: read, consume: consume, clear: clear };
  consume();
})(window);
