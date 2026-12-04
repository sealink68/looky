"""Looky Playwright tests: PC (FS Access mock), iPhone + iPad (no FS Access, file input), offline, language.
Run: /workspace/pwenv/bin/python tools/pwtest/test.py"""
import json, os, sys, threading, http.server, functools, subprocess, tempfile, base64
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools"))
import toc_keywords as TOC
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MOCK = os.path.join(ROOT, "tools/pwtest/mock.js")
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8766), functools.partial(Q, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:8766/index.html"
res = []
def ok(n, c): res.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n)
ok("sw.js precache up to date", subprocess.run([sys.executable, os.path.join(ROOT, "tools/gen_precache.py"), "--check"]).returncode == 0)
def toc_cases():
    import os as _os
    short = ["ES200 user manual",
             "Inhoudsopgave\nMontage schuifdeur ........ 4\nSensor ES-200 ............. 9\nOnderhoud 255166-02650 .... 12\nDe en van het een ......... 3",
             "Kalibratie ................ 14\nVeiligheid ................ 18",
             "Dit hoofdstuk beschrijft de installatie van de uniekkern volledig."]
    fd, path = tempfile.mkstemp(suffix=".pdf"); _os.close(fd)
    TOC.write_text_pdf(path, [p.split("\n") for p in short])
    got = TOC.extract_pdf(path)
    _os.remove(path)
    ok("toc: short PDF keeps codes, drops stopwords and body", got == TOC.extract(short) and "es-200" in got and "255166-02650" in got and "kalibratie" in got and "uniekkern" not in got and " de " not in (" " + got + " ") and len(got.encode()) == 77)
    med = ["Couverture", "Table des matières\nReglage parametre capteur ........ 4", "Chapitre sans sommaire uniekkern."]
    fd, path = tempfile.mkstemp(suffix=".pdf"); _os.close(fd)
    TOC.write_text_pdf(path, [p.split("\n") for p in med])
    medgot = TOC.extract_pdf(path); _os.remove(path)
    ok("toc: accented heading, no full text", "capteur" in medgot and "uniekkern" not in medgot and "matieres" not in medgot)
    late = ["intro"] * 10 + ["Inhoudsopgave\nSensor ........ 4"]
    ok("toc: heading after page 10 is ignored", TOC.extract(late) == "")
    ok("toc: Inhalt inside a sentence is not a heading", TOC.extract(["Der Inhalt dieser Anleitung steht hier."]) == "")
    ok("toc: blank and no-heading PDFs stay empty", TOC.extract(["", ""]) == "" and TOC.extract(["Installation manual\nNo heading here."]) == "")
    huge = TOC.keywords("\n".join("onderdeel%04d" % i for i in range(400)))
    ok("toc: keyword field stays within 2 KB", 0 < len(huge.encode()) <= 2048 and "onderdeel0399" not in huge)
    words = ["klem%02d" % i for i in range(70)]
    p1 = "Inhoudsopgave\n" + "\n".join("%s ........ %d" % (words[i], i + 1) for i in range(34))
    p2 = "\n".join("%s ........ %d" % (words[i], i + 1) for i in range(34, 68))
    fd, path = tempfile.mkstemp(suffix=".pdf"); _os.close(fd)
    TOC.write_text_pdf(path, [x.split("\n") for x in ["cover", p1, p2, "Hoofdstuk uniekkern hoort niet in de index."]])
    busy = TOC.extract_pdf(path); _os.remove(path)
    ok("toc: two distinct pages stay compact", "klem00" in busy and "klem67" in busy and "uniekkern" not in busy and len(busy.encode()) < 600)
toc_cases()
def scan_ps1_case():
    import shutil
    pwsh = shutil.which("pwsh")
    if not pwsh:
        ok("scan.ps1: pwsh available", False)
        return
    work = tempfile.mkdtemp()
    try:
        script_dir = os.path.join(work, "Looky-tools")
        os.makedirs(script_dir)
        shutil.copy(os.path.join(ROOT, "tools/scan.ps1"), os.path.join(script_dir, "scan.ps1"))
        shutil.copy(os.path.join(ROOT, "tools/toc_rules.json"), os.path.join(script_dir, "toc_rules.json"))
        exe_dir = os.path.join(script_dir, "pdftotext")
        os.makedirs(exe_dir)
        shutil.copy(shutil.which("pdftotext"), os.path.join(exe_dir, "pdftotext.exe"))
        os.chmod(os.path.join(exe_dir, "pdftotext.exe"), 0o755)
        tech = os.path.join(work, "TechTip - Documenten")
        esc = os.path.join(tech, "ESC_Share", "Algemeen")
        os.makedirs(esc)
        open(os.path.join(esc, "notes.tmp"), "w").write("x")
        open(os.path.join(tech, "ESC_Share", "~$lock.docx"), "w").write("x")
        open(os.path.join(esc, "readme.txt"), "w").write("hello")
        TOC.write_text_pdf(os.path.join(esc, "handleiding.pdf"), [
            ["ES200 user manual"],
            ["Inhoudsopgave", "Montage schuifdeur ........ 4", "Sensor ES-200 ............. 9"],
            ["Kalibratie ................ 14"],
            ["Dit hoofdstuk noemt uniekkern en hoort niet in de index."],
        ])
        os.makedirs(os.path.join(tech, "ESA_Share"))
        open(os.path.join(tech, "ESA_Share", "leeg.txt"), "w").write("y")
        eg = os.path.join(work, "AA- HANDLEIDINGEN - MANUELS", "Handleidingen - Manuels", "001 Dormakaba.  ESA-ESC")
        os.makedirs(eg)
        TOC.write_text_pdf(os.path.join(eg, "manual.pdf"), [
            ["Cover"],
            ["Inhoudsopgave", "Sensor ES-200 ............. 3", "Onderhoud 255166-02650 .... 8"],
            ["Volledige tekst uniekkern staat hier."],
        ])
        TOC.write_text_pdf(os.path.join(eg, "notoc.pdf"), [["Installation manual", "No heading here."]])
        local_app = os.path.join(work, "localapp")
        os.makedirs(os.path.join(local_app, "Looky"))
        open(os.path.join(local_app, "Looky", "toc-cache.json"), "w", encoding="utf-8").write("{ dit is geen json")
        env = os.environ.copy()
        env["LOCALAPPDATA"] = local_app
        rs = subprocess.run([pwsh, "-NoProfile", "-File", os.path.join(script_dir, "scan.ps1"), "-SelfTest"], capture_output=True, text=True, cwd=work)
        if rs.returncode != 0:
            print(rs.stdout)
            print(rs.stderr)
        line = next((ln.split("=", 1)[1] for ln in rs.stdout.splitlines() if ln.startswith("SELFTEST_JSON=")), "")
        data = json.loads(line) if line else {}
        ent = (data.get("entries") or [{}])[0]
        ok("scan.ps1: JSON writer round-trips PSObject values", rs.returncode == 0 and "SELFTEST_OK" in rs.stdout and isinstance(data.get("entries"), list) and len(data.get("entries") or []) == 1 and ent.get("path") == "Handleidingen - Manuels/001 Dormakaba.  ESA-ESC/a.pdf" and ent.get("size") == 42 and ent.get("quote") == 'hij zei "a\\b"' and data.get("flag") is True and "ongeldig" in rs.stdout)
        cmd = [pwsh, "-NoProfile", "-File", os.path.join(script_dir, "scan.ps1"), "-TechTipRoot", tech, "-EgnyteRoot", os.path.join(work, "AA- HANDLEIDINGEN - MANUELS")]
        r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=work)
        if r.returncode != 0:
            print(r.stdout)
            print(r.stderr)
        idx_path = os.path.join(tech, "General", "Upload", "looky-index.json")
        idx = json.load(open(idx_path, encoding="utf-8")) if os.path.isfile(idx_path) else {}
        entries = idx.get("entries") or []
        by = {e["share"] + "/" + e["path"]: e for e in entries}
        eg_key = "egnyte/Handleidingen - Manuels/001 Dormakaba.  ESA-ESC/manual.pdf"
        eg_hit = by.get(eg_key, {})
        esc_hit = by.get("ESC_Share/Algemeen/handleiding.pdf", {})
        raw_idx = open(idx_path, "rb").read() if os.path.isfile(idx_path) else b""
        ok("scan.ps1: runs standalone and writes one index", r.returncode == 0 and "ongeldig" in r.stdout and idx.get("app") == "looky" and idx.get("version") == 6 and isinstance(entries, list) and not raw_idx.startswith(b"\xef\xbb\xbf") and "Dormakaba.  ESA-ESC".encode("utf-8") in raw_idx)
        ok("scan.ps1: skips temps, keeps double-space path, TOC only",
           "notes.tmp" not in json.dumps(entries) and "~$lock.docx" not in json.dumps(entries)
           and eg_hit.get("path", "").count("Dormakaba.  ESA-ESC") == 1
           and "es-200" in eg_hit.get("toc", "") and "255166-02650" in eg_hit.get("toc", "") and "uniekkern" not in eg_hit.get("toc", "")
           and "sensor" in esc_hit.get("toc", "") and "uniekkern" not in esc_hit.get("toc", "")
           and by.get("egnyte/Handleidingen - Manuels/001 Dormakaba.  ESA-ESC/notoc.pdf") and "toc" not in by["egnyte/Handleidingen - Manuels/001 Dormakaba.  ESA-ESC/notoc.pdf"]
           and "ESC_Share/Algemeen/readme.txt" in by and idx.get("skipped", 0) >= 2)
        r2 = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=work)
        if r2.returncode != 0:
            print(r2.stdout)
            print(r2.stderr)
        ok("scan.ps1: second run uses the TOC cache", r2.returncode == 0 and "opnieuw gelezen: 0" in r2.stdout and "uit cache: 3" in r2.stdout)
    finally:
        shutil.rmtree(work, ignore_errors=True)
scan_ps1_case()
TREE = {"TechTip - Documenten": {
  "ESC_Share": {
    "projecten": {
      "Kentaur": {"D12345": {"Kentaur_FTS-E01_D12345_2026-01-02_1030.xml": [10, 300], "Kentaur_FTS-E01_D12345_2026-01-05_0900.PRD": [12, 100],
                             "Kentaur_FTS-E01_D12345_info.pdf": [2000, 200], "Schuifdeur handleiding Janssens.PDF": [5000, 50]}},
      "Kerberos": {"D777": {"Kerberos_TPB-E01_D777_2026-02-01_1200.dat": [7, 20], "Klant Dupont – Motor schéma.vsdx": [900, 10]},
                   "TPB-M04": {"D900": {"config.kmc": [20, 4000], "params.eep": [15, 4100], "handleiding.pdf": [100, 4200], "extra.xml": [8, 4300]}}},
      "Gallenschütz": {"ETS21": {"board.pdf": [30, 4400]}},
      "ESC-param": {}},
    "Algemeen": {"Firmware": {"ctrl_v2.mot": [100, 5], "readme.txt": [3, 1000]}, "~$lock.docx": [1, 1], "Thumbs.db": [1, 1],
                 "notes.tmp": [1, 1], "upload.bin.tmp.driveupload": [2, 1], "download.bin.tmp.drivedownload": [2, 1], "desktop.ini": [1, 1],
                 "vanished.pdf": [4, 10, "NotFoundError"], "locked.docx": [4, 10, "NotReadableError"], "denied.xlsx": [4, 10, "NotAllowedError"]},
    "gone-dir": {"__throw": "NotFoundError"}},
  "ESA_Share": {
    "Klanten": {"Peeters": {"Porte coulissante manuel.pdf": [1000, 40], "param.eep": [10, 8000]}},
    "Projecten": {"Revolving": {"E555": {"Revolving_KTV-4_E555_2026-03-01_0800.xml": [5, 3000]}}}},
  "General": {"Upload": {}}}}
VP = {"pc": dict(viewport={"width": 1366, "height": 800}),
      "iphone": dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=3,
                     user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"),
      "ipad": dict(viewport={"width": 820, "height": 1180}, is_mobile=True, has_touch=True, device_scale_factor=2,
                   user_agent="Mozilla/5.0 (iPad; CPU OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1")}
NOFS = "delete window.showDirectoryPicker; window.open=function(){};"
GATE_HASH = "c501cc5bc08c04549037c86cfb1a344305446ff5e5fcd1801f8ae7d14b216b59"
def unlock(pg):
    pg.add_init_script("localStorage.setItem('dk.gate.unlocked','%s')" % GATE_HASH)
def names(pg): return pg.eval_on_selector_all("#res .rn", "e=>e.map(x=>x.textContent)")
def show_admin(pg):
    if pg.get_attribute("#btnAdmin", "aria-pressed") != "true":
        pg.click("#btnAdmin")
def set_exts(pg, ft):
    if ft in ("Alle", "Tous", "all", "", None): pg.click("#extAll"); return
    if ft in ("Parameter/Firmware", "param"):
        if pg.get_attribute("#extParam", "aria-expanded") != "true": pg.click("#extParam")
        return
    if ft == "Office":
        if pg.get_attribute("#extOffice", "aria-expanded") != "true": pg.click("#extOffice")
        return
    want = [("." + x if not str(x).startswith(".") else x) for x in str(ft).replace(" ", "").split(",") if x]
    param = {".xml", ".prd", ".dat", ".kmc", ".eep", ".mot"}
    if any(w in param for w in want):
        if pg.get_attribute("#extParam", "aria-expanded") != "true": pg.click("#extParam")
    elif pg.get_attribute("#extOffice", "aria-expanded") != "true":
        pg.click("#extOffice")
    for b in pg.query_selector_all("#extBoxes label:not([hidden]) input"):
        if b.is_checked() != (b.get_attribute("value") in want): b.click()
def setq(pg, **kw):
    if "q" in kw: text = kw["q"]
    else: text = " ".join(kw.get(k, "") for k in ("family", "submodel", "dossier", "customer") if kw.get(k))
    pg.fill("#q", text)
    pg.evaluate("() => { var u = document.querySelector('#q ~ .cbl'); if (u) u.hidden = true; }")
    pg.wait_for_timeout(220)
    if "ftype" in kw: set_exts(pg, kw["ftype"])
    elif not pg.evaluate("t => !!LK.modelExtFromQuery(t)", text):
        for b in pg.query_selector_all("#extBoxes input:checked"): b.click()
    pg.wait_for_timeout(250)
written = None
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True)
    # ---------------- PC ----------------
    ctx = b.new_context(service_workers="block", **VP["pc"]); pg = ctx.new_page(); unlock(pg)
    pg.add_init_script("if(!sessionStorage.getItem('mocktree'))sessionStorage.setItem('mocktree',%s);" % json.dumps(json.dumps(TREE)))
    pg.add_init_script(path=MOCK)
    pg.goto(URL); pg.wait_for_selector("body[data-ready='1']")
    ok("pc: Index bijwerken and index info hidden until Beheer", not pg.is_visible("#btnUpdate") and not pg.is_visible("#idxInfo") and not pg.is_visible("#idxNone") and not pg.is_visible("#msg") and pg.is_visible("#btnEgnyte") and pg.inner_text("#btnEgnyte") == "Egnyte Handleidingen" and pg.is_visible("#btnEgnyteAas") and pg.inner_text("#btnEgnyteAas") == "Egnyte AAS" and pg.inner_text("#btnAdmin") == "Beheer" and pg.get_attribute("#btnAdmin", "aria-pressed") == "false")
    show_admin(pg); ok("pc: Beheer shows index info and Index bijwerken", pg.is_visible("#idxInfo") and pg.is_visible("#idxNone") and pg.is_visible("#btnUpdate") and "Index bijwerken" in pg.inner_text("#btnUpdate") and "blijft beschikbaar" in pg.inner_text("#msg") and pg.is_visible("#btnEgnyte") and pg.get_attribute("#btnAdmin", "aria-pressed") == "true")
    show_admin(pg); pg.click("#btnUpdate"); pg.wait_for_selector(".idx")
    ok("pc: picker used + index written", "picker" in pg.evaluate("__log") and "write looky-index.json" in pg.evaluate("__log"))
    ok("pc: index only in General/Upload", pg.evaluate("!__root.c.ESC_Share.c['looky-index.json'] && !__root.c.ESA_Share.c['looky-index.json'] && !!__root.c.General.c.Upload.c['looky-index.json']"))
    written = json.loads(pg.evaluate("__root.c.General.c.Upload.c['looky-index.json'].data"))
    paths = {e["share"] + "/" + e["path"]: e for e in written["entries"]}
    ok("pc: combined index version, both shares, per-entry share", written["version"] == 13 and written["count"] == 16 and set(written["shares"]) == {"ESC_Share", "ESA_Share"} and all(e.get("share") in ("ESC_Share", "ESA_Share") for e in written["entries"]))
    ok("pc: skips ~$, Thumbs.db, index file", not any("~$" in x or "Thumbs" in x or x.endswith("looky-index.json") for x in paths))
    ok("pc: skips sync temps and entries that throw", written["skipped"] == 10 and not any(x.endswith(".tmp") or "drivedownload" in x or "driveupload" in x or x.endswith("desktop.ini") or "vanished.pdf" in x or x.endswith("locked.docx") or "denied.xlsx" in x or "gone-dir" in x for x in paths))
    ok("pc: summary after a partial scan", "16 bestanden geïndexeerd, 10 overgeslagen" in pg.inner_text("#msg") and "General\\Upload\\looky-index.json" in pg.inner_text("#msg") and "Map param niet gevonden, overgeslagen." in pg.inner_text("#msg") and pg.evaluate("!__root.c.General.c.Upload.c.projecten") and "fichiers indexés" in pg.evaluate("LK.T.fr.idxDone") and "ignorés" in pg.evaluate("LK.T.fr.idxSum"))
    ok("pc: version shown", pg.inner_text("#appVer") == "v13")
    e = paths["ESC_Share/projecten/Kerberos/TPB-M04/D900/config.kmc"]
    ok("pc: TPB-M04 folder stored as sub-model", (e.get("family"), e.get("submodel"), e.get("dossier"), e["ext"]) == ("Kerberos", "TPB-M04", "D900", ".kmc"))
    e = paths["ESC_Share/projecten/Gallenschütz/ETS21/board.pdf"]
    ok("pc: Gallenschütz ETS21 stored", (e.get("family"), e.get("submodel")) == ("Gallenschütz", "ETS21"))
    e = paths["ESC_Share/projecten/Kentaur/D12345/Kentaur_FTS-E01_D12345_2026-01-05_0900.PRD"]
    ok("pc: family/submodel/dossier from ESC_tool name", (e.get("family"), e.get("submodel"), e.get("dossier"), e["ext"]) == ("Kentaur", "FTS-E01", "D12345", ".prd"))
    e = paths["ESC_Share/projecten/Kentaur/D12345/Schuifdeur handleiding Janssens.PDF"]
    ok("pc: family/dossier from folder projecten/<F>/<D>", (e.get("family"), e.get("dossier"), e.get("submodel")) == ("Kentaur", "D12345", None))
    e = paths["ESC_Share/Algemeen/Firmware/ctrl_v2.mot"]; ok("pc: tolerant for unknown structure", "family" not in e and e["size"] == 100 and e["share"] == "ESC_Share")
    e = paths["ESA_Share/Klanten/Peeters/param.eep"]; ok("pc: ESA entry keeps its share", e["share"] == "ESA_Share" and e["ext"] == ".eep")
    ok("pc: index info row", "ESC_Share: 13 bestanden" in pg.inner_text("#idxList"))
    pg.click("#btnAdmin")
    ok("index info hides again, Egnyte stays", not pg.is_visible("#idxInfo") and not pg.is_visible("#idxList") and not pg.is_visible("#msg") and not pg.is_visible("#btnUpdate") and pg.is_visible("#btnEgnyte") and pg.is_visible("#btnLoad"))
    pg.click("#btnAdmin")
    ok("index info returns with Beheer", pg.is_visible("#idxList") and "ESC_Share: 13 bestanden" in pg.inner_text("#idxList"))
    P = lambda x: pg.evaluate("p=>LK.parse(p)", x)
    ok("parse: generic projecten-like (ESA names)", P("Projecten/Revolving/E555/sub/plan.pdf") == {"family": "Revolving", "dossier": "E555"})
    ok("parse: no container -> top-level folder", P("Klanten/Peeters/2024/x.pdf") == {"family": "Peeters", "dossier": "2024"} and P("Algemeen/Firmware/a.mot") == {})
    ok("parse: ESA name scheme", P("projets/Revolving/E9/Revolving_KTV-4_E9_2026-03-01_0800.xml") == {"family": "Revolving", "dossier": "E9", "submodel": "KTV 4"})
    ok("parse: file directly in projecten/<F>", P("projecten/Argus/x.pdf") == {"family": "Argus"})
    ok("parse: multi-word sub-model ES 200 T from file name", P("projecten/ES 200/D9/plan ES_200_T.pdf") == {"family": "ES 200", "dossier": "D9", "submodel": "ES 200 T"})
    ok("parse: longest sub-model wins + glued form", P("Docs/TS92XEA manual.pdf") == {"family": "TS", "submodel": "TS 92 XEA"} or P("Docs/ts 92 xea manual.pdf") == {"family": "TS", "submodel": "TS 92 XEA"})
    ok("parse: no false sub-model inside words", P("Docs/costs.pdf") == {})
    ok("parse: TPB M04 = TPB-M04", P("projecten/Kerberos/D1/TPB M04 setup.eep") == {"family": "Kerberos", "dossier": "D1", "submodel": "TPB-M04"})
    ok("parse: es-200 = ES 200", P("projecten/es-200/D1/a.pdf")["family"] == "ES 200" and P("projecten/ES200/a.pdf")["family"] == "ES 200")
    ok("norm: search ignores spaces and dashes", pg.evaluate("""() => {
      var ix = {share:"t", entries:[{path:"projecten/ES 200/a.pdf", name:"a.pdf", ext:".pdf", family:"ES 200", submodel:"ES 200", size:1, lastModified:2},
        {path:"x.kmc", name:"x.kmc", ext:".kmc", family:"Kerberos", submodel:"TPB-M04", size:1, lastModified:1}]};
      return LK.search([ix], {family:"es200", submodel:"", dossier:"", customer:"", exts:null}).length === 1
        && LK.search([ix], {family:"", submodel:"TPB M04", dossier:"", customer:"", exts:[".kmc"]}).length === 1
        && LK.key("ES-200") === "es200" && LK.modelExt("tpb m04", "kerberos").join() === ".kmc,.eep";
    }"""))
    ok("title: binoculars stand in for the o's", pg.get_attribute("h1.looky", "aria-label") == "Looky" and pg.locator("h1 .bino").count() == 1 and pg.get_attribute("h1 .bino", "viewBox") == "0 0 220 120" and "L" in pg.inner_text("h1.looky") and "ky" in pg.inner_text("h1.looky"))
    ok("pc: extensions off and hidden by default", pg.locator("#extBoxes").is_hidden() and pg.locator("#extBoxes input:checked").count() == 0)
    pg.click("#extParam")
    shown = pg.eval_on_selector_all("#extBoxes label:not([hidden]) input", "e=>e.map(x=>x.value)")
    ticked = pg.eval_on_selector_all("#extBoxes input:checked", "e=>e.map(x=>x.value)")
    ok("pc: Parameter reveals only its extensions, all ticked", pg.locator("#extBoxes").is_visible() and shown == pg.evaluate("() => LK.EXT.param.slice()") and ticked == shown and pg.locator("#extBoxes input[value='.pdf']").is_hidden())
    pg.click("#extParam")
    ok("pc: Parameter collapses and clears ticks", pg.locator("#extBoxes").is_hidden() and pg.locator("#extBoxes input:checked").count() == 0)
    ok("pc: all results newest first", names(pg)[:2] == ["readme.txt", "ctrl_v2.mot"][::-1] or names(pg)[0] == "ctrl_v2.mot")
    lm = pg.evaluate("Array.from(document.querySelectorAll('#res .rm')).map(x=>x.textContent)")
    ok("pc: result has date+size", "/2026" in lm[0] and "B" in lm[0])
    # one search field: suggestions are families + models from the index
    pg.click("#q"); items = pg.eval_on_selector_all("#q ~ .cbl li b", "e=>e.map(x=>x.textContent)")
    ok("pc: suggestions list families found in the index", [x for x in items if x in ("Kerberos", "Kentaur", "Gallenschütz")] == ["Kerberos", "Kentaur", "Gallenschütz"])
    ok("pc: suggestions list models found in the index", "TPB-M04" in items and "FTS-E01" in items and "ETS21" in items and "ES PROLINE" not in items)
    gl = pg.eval_on_selector_all("#q ~ .cbl li", "e=>e.map(x=>x.dataset.v+'|'+(x.querySelector('small')||{}).textContent)")
    ok("pc: family suggestions show NL group label", "Kentaur|Toegangscontrole / sensorbarrières" in gl and "Gallenschütz|Toegangscontrole / sensorbarrières" in gl)
    pg.fill("#q", "sensor"); fl2 = pg.eval_on_selector_all("#q ~ .cbl li b", "e=>e.map(x=>x.textContent)")
    pg.keyboard.press("Escape"); ok("pc: typing a group name filters suggestions", fl2 == ["Kerberos", "Kentaur", "Gallenschütz"])
    pg.fill("#q", ""); pg.click("#q"); pg.click("#q ~ .cbl li[data-v=Kentaur]"); pg.wait_for_timeout(250)
    ok("pc: pick family Kentaur -> filtered", set(names(pg)) == {"Kentaur_FTS-E01_D12345_2026-01-02_1030.xml", "Kentaur_FTS-E01_D12345_2026-01-05_0900.PRD", "Kentaur_FTS-E01_D12345_info.pdf", "Schuifdeur handleiding Janssens.PDF"})
    pg.fill("#q", "fts-e0"); subs2 = pg.eval_on_selector_all("#q ~ .cbl li b", "e=>e.map(x=>x.textContent)")
    ok("pc: typing filters model suggestions", subs2 and all(s.startswith("FTS-E0") for s in subs2))
    pg.keyboard.press("ArrowDown"); pg.keyboard.press("Enter")
    ok("pc: keyboard pick from list", pg.input_value("#q") == subs2[0])
    setq(pg, q="Kentaur FTS-E01"); ok("pc: multi-word family+model", len(names(pg)) == 3)
    setq(pg, q="kentaur fts-e01", ftype="Parameter/Firmware")
    ok("pc: free input case-insensitive + Param filter (.PRD,.xml)", sorted(names(pg)) == ["Kentaur_FTS-E01_D12345_2026-01-02_1030.xml", "Kentaur_FTS-E01_D12345_2026-01-05_0900.PRD"])
    ok("pc: newest first", names(pg)[0].endswith(".PRD"))
    setq(pg, ftype="Office"); ok("pc: Office filter (.PDF .pdf .vsdx .txt .xml excluded)", set(names(pg)) == {"Kentaur_FTS-E01_D12345_info.pdf", "Schuifdeur handleiding Janssens.PDF", "Klant Dupont – Motor schéma.vsdx", "readme.txt", "handleiding.pdf", "board.pdf", "Porte coulissante manuel.pdf"})
    setq(pg, ftype="mot"); ok("pc: free typed extension", names(pg) == ["ctrl_v2.mot"])
    setq(pg, q="TS"); ok("pc: family TS is whole-word (no match in FTS-E01)", names(pg) == [])
    setq(pg, q="d777"); ok("pc: dossier in the one search field", len(names(pg)) == 2)
    pg.fill("#q", "tpb"); subs = pg.eval_on_selector_all("#q ~ .cbl li b", "e=>e.map(x=>x.textContent)")
    ok("pc: Kerberos models suggested from the index", "TPB-E01" in subs and "TPB-M04" in subs and "FTS-E01" not in subs)
    pg.click("#q ~ .cbl li[data-v='TPB-M04']"); pg.wait_for_timeout(300)
    checked = pg.eval_on_selector_all("#extBoxes input:checked", "e=>e.map(x=>x.value).sort()")
    ok("pc: TPB-M04 auto-selects .kmc and .eep", checked == [".eep", ".kmc"] and pg.locator("#extBoxes").is_visible() and pg.get_attribute("#extParam", "aria-expanded") == "true" and pg.locator("#extBoxes input[value='.pdf']").is_hidden())
    ok("pc: TPB-M04 lists matching files at once", set(names(pg)) == {"config.kmc", "params.eep"})
    pg.fill("#q", "tpb-m04 d900"); pg.wait_for_timeout(250); ok("pc: dossier narrows TPB-M04 live", set(names(pg)) == {"config.kmc", "params.eep"})
    pg.fill("#q", "tpb-m04 d900 config"); pg.wait_for_timeout(250); ok("pc: klant narrows TPB-M04 live", names(pg) == ["config.kmc"])
    pg.fill("#q", "tpb-m04 d900"); pg.evaluate("() => { var u = document.querySelector('#q ~ .cbl'); if (u) u.hidden = true; }"); pg.click("#extBoxes input[value='.xml']"); pg.wait_for_timeout(200)
    ok("pc: user can add a tick inside the open group", ".xml" in pg.eval_on_selector_all("#extBoxes input:checked", "e=>e.map(x=>x.value)") and "extra.xml" in names(pg) and "config.kmc" in names(pg))
    pg.fill("#q", "tpb m04"); pg.wait_for_timeout(300)
    ok("pc: typed TPB M04 matches TPB-M04 defaults", pg.eval_on_selector_all("#extBoxes input:checked", "e=>e.map(x=>x.value).sort()") == [".eep", ".kmc"])
    pg.fill("#q", "kentaur"); pg.evaluate("() => { var u = document.querySelector('#q ~ .cbl'); if (u) u.hidden = true; }"); pg.click("#extParam"); pg.click("#clear"); pg.wait_for_timeout(200)
    ok("pc: Wissen clears the query and unticks extensions", pg.input_value("#q") == "" and pg.locator("#extBoxes input:checked").count() == 0)
    setq(pg, customer="porte"); ok("glossary: porte -> Schuifdeur (deur)", "Schuifdeur handleiding Janssens.PDF" in names(pg))
    setq(pg, customer="sliding door"); ok("glossary: 'sliding door' -> Schuifdeur and porte coulissante", set(names(pg)) == {"Schuifdeur handleiding Janssens.PDF", "Porte coulissante manuel.pdf"})
    setq(pg, customer="Tür manual"); ok("glossary: 'Tür manual' -> deur + handleiding", set(names(pg)) == {"Schuifdeur handleiding Janssens.PDF", "Porte coulissante manuel.pdf"})
    setq(pg, customer="moteur schema dupont"); ok("glossary+accents: moteur schema -> Motor schéma", names(pg) == ["Klant Dupont – Motor schéma.vsdx"])
    setq(pg, customer="JANSSENS"); ok("customer free text case-insensitive", names(pg) == ["Schuifdeur handleiding Janssens.PDF"])
    setq(pg, customer="xyzzy"); ok("no results message", "Geen resultaten" in pg.inner_text("#count"))
    setq(pg, customer="janssens"); pg.click("#res .open"); pg.wait_for_timeout(200)
    ok("pc: open file via handle", pg.evaluate("__opened") == "projecten/Kentaur/D12345/Schuifdeur handleiding Janssens.PDF")
    ok("pc: result has Open, Download, SharePoint and copy", all(pg.locator("#res li.r").first.locator(c).count() == 1 for c in [".open", ".dl", "a.sp", ".cp"]) and pg.inner_text("#res a.sp") == "Openen in SharePoint")
    pg.click("#res .dl"); pg.wait_for_timeout(200); ok("pc: download button works", pg.evaluate("__opened").endswith("Janssens.PDF"))
    # language memory
    pg.click("#lang button[data-l=fr]"); ok("lang: FR labels", "Mettre à jour l'index" in pg.inner_text("#btnUpdate") and pg.inner_text("#extAll") == "Tous" and pg.inner_text("#clear") == "Réinitialiser")
    pg.evaluate("sessionStorage.setItem('perm','prompt')"); pg.reload(); pg.wait_for_selector("body[data-ready='1']")
    ok("lang: FR remembered after reload", pg.evaluate("document.documentElement.lang") == "fr" and "modèle" in pg.get_attribute("#q", "placeholder"))
    ok("pc: index cached in IndexedDB after reload", "ESC_Share : 13 fichiers" in pg.inner_text("#idxList"))
    ok("pc: permission prompt -> one-click renew button", "Autoriser l'accès : ESC_Share" in pg.inner_text("#idxList"))
    ok("auto: missing permission shows one grant button and does not ask yet", pg.is_visible("#btnGrant") and pg.inner_text("#btnGrant") == "Accès requis" and "request" not in pg.evaluate("__log") and pg.is_visible("#btnUpdate"))
    pg.evaluate("__root.c.ESC_Share.c.Algemeen.c['nieuw.docx']={kind:'file',name:'nieuw.docx',data:'abc',mt:Date.now(),getFile:__root.c.ESC_Share.c.Algemeen.c.Firmware.c['readme.txt'].getFile}")
    pg.locator(".idx[data-share=ESC_Share] .upd").click(); pg.wait_for_timeout(500)
    ok("pc: renew asks permission + rescans", "request" in pg.evaluate("__log") and "ESC_Share : 14 fichiers" in pg.inner_text("#idxList"))
    pg.click("#btnHelp"); ok("help FR", "Charger l'index" in pg.inner_text("#helpBody") and "TechTip - Documenten" in pg.inner_text("#helpBody") and "TechTip - Documents" not in pg.inner_text("#helpBody") and "directement" in pg.inner_text("#helpBody") and "OneDrive aan" in pg.inner_text("#helpBody") and "Partagé/Bibliothèques" in pg.inner_text("#helpBody") and "30 jours" in pg.inner_text("#helpBody") and "Manuels Egnyte" in pg.inner_text("#helpBody") and "Paramtool" in pg.inner_text("#helpBody") and "Egnyte AAS" in pg.inner_text("#helpBody") and "trouvé dans le sommaire" in pg.inner_text("#helpBody") and "PC d'index" in pg.inner_text("#helpBody") and "Verrouiller" in pg.inner_text("#helpBody"))
    pg.click("#helpClose"); pg.click("#lang button[data-l=nl]"); pg.click("#btnHelp"); ok("help NL", "Index laden" in pg.inner_text("#helpBody") and "elke pc" in pg.inner_text("#helpBody") and "TechTip - Documenten" in pg.inner_text("#helpBody") and "TechTip - Documents" not in pg.inner_text("#helpBody") and "rechtstreeks" in pg.inner_text("#helpBody") and "Beheer" in pg.inner_text("#helpBody") and "OneDrive aan" in pg.inner_text("#helpBody") and "Gedeeld/Bibliotheken" in pg.inner_text("#helpBody") and "30 dagen" in pg.inner_text("#helpBody") and "Egnyte Handleidingen" in pg.inner_text("#helpBody") and "Paramtool" in pg.inner_text("#helpBody") and "Egnyte AAS" in pg.inner_text("#helpBody") and "gevonden in inhoudstafel" in pg.inner_text("#helpBody") and "index-PC" in pg.inner_text("#helpBody") and "Vergrendelen" in pg.inner_text("#helpBody")); pg.click("#helpClose")
    pg.screenshot(path="/workspace/looky_pc.png", full_page=True); ctx.close()
    tmp = tempfile.mkdtemp(); f1 = os.path.join(tmp, "looky-index.json"); bad = os.path.join(tmp, "bad.json")
    json.dump(written, open(f1, "w")); open(bad, "w").write("{\"x\":1}")
    # ---------------- iPhone ----------------
    ctx = b.new_context(service_workers="block", **VP["iphone"]); pg = ctx.new_page(); unlock(pg); pg.add_init_script(NOFS)
    pg.goto(URL); pg.wait_for_selector("body[data-ready='1']")
    ok("iphone: no update button (no FS Access)", not pg.is_visible("#btnUpdate") and not pg.is_visible("#btnEgnyte") and not pg.is_visible("#btnEgnyteAas") and pg.is_visible("#btnLoad"))
    pg.set_input_files("#file", bad); pg.wait_for_timeout(300); ok("iphone: invalid file rejected", "geen geldig" in pg.evaluate("document.getElementById('msg').textContent") and not pg.is_visible("#msg"))
    pg.set_input_files("#file", f1); pg.wait_for_function("document.querySelectorAll('.idx').length==2")
    ok("iphone: index info hidden until Beheer, load stays", not pg.is_visible("#idxList") and pg.is_visible("#btnLoad") and not pg.is_visible("#btnEgnyte"))
    show_admin(pg)
    ok("iphone: no index-PC switch without FS Access", not pg.is_visible("#btnIndexPc") and not pg.is_visible("#btnAuto") and not pg.is_visible("#btnUpdate") and pg.evaluate("localStorage.getItem('looky.indexpc')") is None)
    ok("iphone: combined General/Upload index loads both shares", "ESA_Share: 3" in pg.inner_text("#idxList") and "ESC_Share: 13" in pg.inner_text("#idxList"))
    setq(pg, customer="sliding door"); ok("iphone: search across ESC+ESA (glossary)", set(names(pg)) == {"Schuifdeur handleiding Janssens.PDF", "Porte coulissante manuel.pdf"})
    setq(pg, ftype="Parameter/Firmware", customer="peeters"); ok("iphone: .eep in param group", names(pg) == ["param.eep"])
    ok("iphone: no open button, copy button", pg.locator("#res .open").count() == 0 and pg.locator("#res .cp").count() == 1)
    od = pg.get_attribute("#res a.sp", "href"); ok("iphone: SharePoint link on result (_blank, noopener)", od == "https://dorma.sharepoint.com/sites/TechTip/Shared%20Documents/ESA_Share/Klanten/Peeters/param.eep" and pg.get_attribute("#res a.sp", "target") == "_blank" and pg.get_attribute("#res a.sp", "rel") == "noopener" and pg.inner_text("#res a.sp") == "Openen in SharePoint")
    U = lambda sh, p: pg.evaluate("a=>LK.sharePointUrl(a[0],a[1])", [sh, p])
    ok("sharepoint url: spaces/accents/#/% encoded per segment", U("ESC_Share", "projecten/Kentaur/D1/Klant Dupont – schéma #2 100%.pdf") == "https://dorma.sharepoint.com/sites/TechTip/Shared%20Documents/ESC_Share/projecten/Kentaur/D1/Klant%20Dupont%20%E2%80%93%20sch%C3%A9ma%20%232%20100%25.pdf")
    ok("sharepoint url: share name case/dash tolerant", U("esc-share", "a b/c.txt") == "https://dorma.sharepoint.com/sites/TechTip/Shared%20Documents/ESC_Share/a%20b/c.txt" and U("ESA SHARE", "x") == "https://dorma.sharepoint.com/sites/TechTip/Shared%20Documents/ESA_Share/x")
    ok("sharepoint url: unknown share -> none", U("Other_Share", "x.pdf") is None)
    pg.click("#res .cp"); ok("iphone: copy path", pg.evaluate("__copied") == "ESA_Share/Klanten/Peeters/param.eep")
    pg.uncheck(".idx[data-share=ESA_Share] input"); setq(pg, customer="sliding door"); ok("iphone: disable ESA index", names(pg) == ["Schuifdeur handleiding Janssens.PDF"])
    pg.check(".idx[data-share=ESA_Share] input"); pg.click("#q"); fl = pg.eval_on_selector_all("#q ~ .cbl li b", "e=>e.map(x=>x.textContent)")
    ok("iphone: suggestions learn ESA family and model from index", "Revolving" in fl and "Kentaur" in fl and "KTV 4" in fl)
    setq(pg, q="Revolving e555"); ok("iphone: learned family + dossier search", names(pg) == ["Revolving_KTV-4_E555_2026-03-01_0800.xml"])
    pg.uncheck(".idx[data-share=ESA_Share] input"); pg.fill("#q", ""); pg.click("#q"); fl = pg.eval_on_selector_all("#q ~ .cbl li b", "e=>e.map(x=>x.textContent)")
    ok("iphone: learned values disappear when ESA index disabled", "Revolving" not in fl and "KTV 4" not in fl)
    pg.keyboard.press("Escape"); pg.tap("#q"); ok("iphone: suggestions open on tap", pg.is_visible("#q ~ .cbl"))
    w = pg.evaluate("document.documentElement.scrollWidth"); ok("iphone: no horizontal overflow", w <= 390)
    pg.reload(); pg.wait_for_selector("body[data-ready='1']"); ok("iphone: indexes + ESA off remembered", pg.locator(".idx").count() == 2 and not pg.is_checked(".idx[data-share=ESA_Share] input"))
    pg.screenshot(path="/workspace/looky_iphone.png", full_page=True); ctx.close()
    # ---------------- iPad + offline (service worker) ----------------
    ctx = b.new_context(**VP["ipad"]); pg = ctx.new_page(); unlock(pg); pg.add_init_script(NOFS)
    pg.goto(URL); pg.wait_for_selector("body[data-ready='1']")
    pg.wait_for_function("navigator.serviceWorker.ready.then(()=>true)", timeout=10000); pg.reload(); pg.wait_for_function("!!navigator.serviceWorker.controller", timeout=10000)
    pg.set_input_files("#file", f1); pg.wait_for_function("document.querySelectorAll('.idx').length>=1")
    ok("ipad: index info hidden until Beheer", not pg.is_visible("#idxList"))
    show_admin(pg)
    pg.wait_for_selector(".idx")
    n = pg.evaluate("caches.keys().then(k=>caches.open(k[0])).then(c=>c.keys()).then(r=>r.length)"); ok("ipad: precache filled (%d)" % n, n >= 17)
    ctx.set_offline(True); pg.reload(); pg.wait_for_selector("body[data-ready='1']", timeout=10000)
    ok("ipad offline: app loads, Offline badge", pg.is_visible("#off"))
    ok("ipad offline: cached index available", "ESA_Share: 3" in pg.inner_text("#idxList"))
    setq(pg, customer="porte"); ok("ipad offline: search works", set(names(pg)) == {"Porte coulissante manuel.pdf", "Schuifdeur handleiding Janssens.PDF"})
    w = pg.evaluate("document.documentElement.scrollWidth"); ok("ipad: no horizontal overflow", w <= 820)
    pg.screenshot(path="/workspace/looky_ipad.png", full_page=True); ctx.close()
    def b64url(obj):
        raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    good = {"v": 1, "lang": "fr", "name": "Test Tech", "email": "test.tech@example.com", "pc": "TEST-PC",
            "techtipPath": "C:\\Users\\test\\dormakaba Group\\TechTip - Documenten", "techType": "ESC", "setupDate": "2026-11-29", "winUser": "testtech"}
    ctx = b.new_context(service_workers="block", **VP["pc"]); pg = ctx.new_page(); unlock(pg)
    pg.goto(URL + "?setup=" + b64url(good)); pg.wait_for_selector("body[data-ready='1']")
    stored = json.loads(pg.evaluate("localStorage.getItem('sealink68.techSetup')"))
    ok("techsetup: valid stored and URL cleaned", stored["v"] == 1 and stored["name"] == "Test Tech" and stored["techtipPath"].endswith("TechTip - Documenten") and "setup" not in pg.url and "updated" in stored)
    ok("techsetup: lang default fr when user has not chosen", pg.evaluate("document.documentElement.lang") == "fr" and pg.evaluate("localStorage.getItem('looky.lang')") is None)
    pg.click("#btnHelp"); pg.wait_for_selector("#techPath")
    ok("techsetup: path shown in help", pg.inner_text("#techPath") == good["techtipPath"] and pg.inner_text("#techClear") == "Effacer")
    pg.click("#techClear"); ok("techsetup: Wissen clears stored data", pg.evaluate("localStorage.getItem('sealink68.techSetup')") is None and pg.inner_text("#techNone") == "Pas de configuration TechTip")
    ctx.close()
    ctx = b.new_context(service_workers="block", **VP["pc"]); pg = ctx.new_page(); unlock(pg)
    pg.goto(URL + "?setup=" + b64url(good)); pg.wait_for_selector("body[data-ready='1']")
    pg.goto(URL + "?setup=bm90anNvbg"); pg.wait_for_selector("body[data-ready='1']")
    kept = json.loads(pg.evaluate("localStorage.getItem('sealink68.techSetup')"))
    ok("techsetup: invalid ignored", kept["name"] == "Test Tech" and "setup" in pg.url)
    pg.evaluate("localStorage.setItem('looky.lang','nl')")
    pg.goto(URL + "?setup=" + b64url({"v": 1, "lang": "fr", "name": "Test Tech"})); pg.wait_for_selector("body[data-ready='1']")
    ok("techsetup: chosen language wins over setup lang", pg.evaluate("document.documentElement.lang") == "nl")
    ctx.close()
    REL = "Handleidingen - Manuels/001 Dormakaba.  ESA-ESC/ESA/ES200 Serie/ES200 standard/255166-02650_220914_ES-200_user-man_de-en.pdf"
    PDF = "255166-02650_220914_ES-200_user-man_de-en.pdf"
    EG = {"Handleidingen - Manuels": {"001 Dormakaba.  ESA-ESC": {"ESA": {"ES200 Serie": {"ES200 standard": {PDF: [10, 10]}}}}},
          "Ombouwlijst ES200 naar Proline": {"lijst.pdf": [4, 20]}}
    FOLDER = "Handleidingen - Manuels/001 Dormakaba.  ESA-ESC/ESA/ES200 Serie/ES200 standard"
    EXPECTED_URL = "https://dormakabaint.egnyte.com/app/index.do#storage/files/1/Shared/BEBGS/Services/TECHNICAL%20SUPPORT/AA-%20HANDLEIDINGEN%20-%20MANUELS/Handleidingen%20-%20Manuels/001%20Dormakaba.%20%20ESA-ESC/ESA/ES200%20Serie/ES200%20standard?p="
    EXPECTED_Z = "Z:\\Shared\\BEBGS\\Services\\TECHNICAL SUPPORT\\AA- HANDLEIDINGEN - MANUELS\\Handleidingen - Manuels\\001 Dormakaba.  ESA-ESC\\ESA\\ES200 Serie\\ES200 standard\\255166-02650_220914_ES-200_user-man_de-en.pdf"
    ctx = b.new_context(service_workers="block", **VP["pc"]); pg = ctx.new_page(); unlock(pg)
    pg.add_init_script("sessionStorage.setItem('mocktree', %s); sessionStorage.setItem('mockegnyte', %s); sessionStorage.setItem('egnyteName', 'Wrong Folder');" % (json.dumps(json.dumps(TREE)), json.dumps(json.dumps(EG))))
    pg.add_init_script(path=MOCK)
    pg.goto(URL); pg.wait_for_selector("body[data-ready='1']")
    ok("egnyte: pick button", pg.is_visible("#btnEgnyte") and pg.inner_text("#btnEgnyte") == "Egnyte Handleidingen")
    show_admin(pg); pg.click("#btnUpdate"); pg.wait_for_selector(".idx")
    gf = pg.evaluate("__gf")
    pg.click("#btnEgnyte"); pg.wait_for_timeout(400)
    ok("egnyte: wrong folder warns, no scan", "AA- HANDLEIDINGEN - MANUELS" in pg.inner_text("#egnyteMsg") and "Wrong Folder" in pg.inner_text("#egnyteMsg") and pg.evaluate("__gf") == gf and "egnyte:" not in pg.inner_text("#idxList").lower())
    pg.evaluate("sessionStorage.setItem('egnyteName','AA- HANDLEIDINGEN - MANUELS'); sessionStorage.setItem('egnyteSlow','1');")
    pg.click("#btnEgnyte"); pg.wait_for_function("window.__egnyteWaiting===true")
    ok("egnyte: progress can be cancelled without blocking TechTip", pg.is_enabled("#q") and pg.is_enabled("#btnUpdate") and pg.is_visible("#btnEgnyteCancel"))
    pg.click("#btnEgnyteCancel"); pg.evaluate("window.__egnyteRelease && window.__egnyteRelease()")
    pg.wait_for_function("document.getElementById('egnyteMsg').textContent.indexOf('geannuleerd')>=0")
    setq(pg, customer="janssens")
    ok("egnyte: cancel keeps TechTip results", names(pg) == ["Schuifdeur handleiding Janssens.PDF"] and pg.evaluate("__gf") == gf)
    pg.evaluate("sessionStorage.removeItem('egnyteSlow')")
    pg.click("#btnEgnyte"); pg.wait_for_function("document.getElementById('egnyteMsg').textContent.indexOf('geïndexeerd')>=0")
    ok("egnyte: names only, getFile not called", pg.evaluate("__gf") == gf and "picker-egnyte" in pg.evaluate("__log"))
    packed = json.loads(pg.evaluate("__root.c.General.c.Upload.c['looky-index.json'].data"))
    eg_entries = [e for e in packed["entries"] if e.get("source") == "egnyte"]
    hit = next(e for e in eg_entries if e["name"] == PDF)
    ok("egnyte: combined index keeps TechTip and the double-space path", len([e for e in packed["entries"] if e.get("source") == "techtip"]) == 16 and len(eg_entries) == 2 and hit["share"] == "egnyte" and hit["path"] == REL and "Dormakaba.  ESA-ESC" in hit["path"] and hit["size"] == 0 and not pg.evaluate("__root.c.ESC_Share.c['looky-index.json']"))
    built = pg.evaluate("p => ({file: LK.egnyteUrl(p[0]), folder: LK.egnyteUrl(p[1], true), z: LK.egnyteWinPath(p[0])})", [REL, FOLDER])
    ok("egnyte: ES200 standard folder URL", built["file"] == EXPECTED_URL and built["folder"] == EXPECTED_URL and "Dormakaba.%20%20ESA-ESC" in built["file"])
    ok("egnyte: Z: path keeps backslashes and the double space", built["z"] == EXPECTED_Z)
    setq(pg, q=PDF)
    row = pg.locator("#res li.r").first
    ok("egnyte: label, folder link, copy path, no local open", row.locator(".tag").inner_text() == "Egnyte" and row.locator("a.eg").inner_text() == "Map openen in Egnyte" and row.locator("a.eg").get_attribute("href") == EXPECTED_URL and row.locator("a.eg").get_attribute("target") == "_blank" and row.locator("a.eg").get_attribute("rel") == "noopener" and row.locator(".open").count() == 0 and row.locator(".cpz").count() == 1)
    row.locator(".cpz").click(); ok("egnyte: copy path", pg.evaluate("__copied") == EXPECTED_Z)
    pg.fill("#q", ""); pg.evaluate("() => { var u = document.querySelector('#q ~ .cbl'); if (u) u.hidden = true; }"); pg.wait_for_timeout(250)
    pg.click("#srcTech"); pg.wait_for_timeout(200)
    ok("egnyte: filter TechTip", PDF not in names(pg) and "Schuifdeur handleiding Janssens.PDF" in names(pg) and "lijst.pdf" not in names(pg))
    pg.click("#srcEgnyte"); pg.wait_for_timeout(200)
    ok("egnyte: filter Egnyte", set(names(pg)) == {PDF, "lijst.pdf"})
    pg.click("#srcAll"); pg.wait_for_timeout(200)
    ok("egnyte: filter all", PDF in names(pg) and "Schuifdeur handleiding Janssens.PDF" in names(pg))
    show_admin(pg); pg.click("#btnUpdate"); pg.wait_for_function("document.getElementById('msg').textContent.indexOf('18 bestanden')>=0")
    again = json.loads(pg.evaluate("__root.c.General.c.Upload.c['looky-index.json'].data"))
    ok("egnyte: TechTip rescan keeps Egnyte entries", any(e.get("path") == REL and e.get("source") == "egnyte" for e in again["entries"]) and sum(1 for e in again["entries"] if e.get("share") == "ESC_Share") == 13)
    compat = pg.evaluate("""() => {
      function oldValid(o) { return !!(o && o.app === 'looky' && Array.isArray(o.entries) && (typeof o.share === 'string' || o.entries.every(function (e) { return typeof e.share === 'string'; }))); }
      var oldIx = {app:'looky', version:2, generated:'2026-01-01T00:00:00.000Z', share:'ESC_Share', entries:[{share:'ESC_Share', path:'oud.pdf', name:'oud.pdf', ext:'.pdf', size:1, lastModified:1}]};
      var file = JSON.parse(__root.c.General.c.Upload.c['looky-index.json'].data);
      return {oldOk: LK.validIndex(oldIx), oldTech: LK.search([{share:'ESC_Share', entries: oldIx.entries}], {text:'oud.pdf', source:'techtip'}).length, oldEg: LK.search([{share:'ESC_Share', entries: oldIx.entries}], {text:'oud.pdf', source:'egnyte'}).length, newOk: oldValid(file), shares: file.entries.every(function (e) { return typeof e.share === 'string'; })};
    }""")
    ok("egnyte: old index still loads as TechTip; new file still valid for old Looky", compat["oldOk"] and compat["oldTech"] == 1 and compat["oldEg"] == 0 and compat["newOk"] and compat["shares"])
    ctx.close()
    both_path = os.path.join(tmp, "both.json")
    json.dump({"app": "looky", "version": 5, "generated": "2026-11-29T12:00:00.000Z", "entries": [
        {"share": "ESC_Share", "path": "a.pdf", "name": "a.pdf", "ext": ".pdf", "size": 3, "lastModified": 5},
        {"share": "egnyte", "source": "egnyte", "path": REL, "name": PDF, "ext": ".pdf", "size": 0, "lastModified": 0}]}, open(both_path, "w"))
    ctx = b.new_context(service_workers="block", **VP["iphone"]); pg = ctx.new_page(); unlock(pg); pg.add_init_script(NOFS)
    pg.goto(URL); pg.wait_for_selector("body[data-ready='1']")
    pg.set_input_files("#file", both_path); pg.wait_for_function("document.querySelector('.idx[data-share=egnyte]')")
    setq(pg, q=PDF)
    irow = pg.locator("#res li.r").first
    ok("iphone: Egnyte result is web link and copy only", irow.locator(".open").count() == 0 and irow.locator(".dl").count() == 0 and irow.locator("a.eg").count() == 1 and irow.locator(".cpz").count() == 1 and irow.locator("a.eg").get_attribute("href") == EXPECTED_URL)
    irow.locator(".cpz").click(); ok("iphone: copy Z: path", pg.evaluate("__copied") == EXPECTED_Z)
    pg.fill("#q", ""); pg.evaluate("() => { var u = document.querySelector('#q ~ .cbl'); if (u) u.hidden = true; }"); pg.wait_for_timeout(250)
    pg.click("#srcTech"); pg.wait_for_timeout(200); ok("iphone: source TechTip hides Egnyte", names(pg) == ["a.pdf"])
    pg.click("#srcEgnyte"); pg.wait_for_timeout(200); ok("iphone: source Egnyte hides TechTip", names(pg) == [PDF])
    ctx.close()
    toc_path = os.path.join(tmp, "toc.json")
    json.dump({"app": "looky", "version": 6, "generated": "2026-11-29T12:00:00.000Z", "entries": [
        {"share": "ESC_Share", "source": "techtip", "path": "Algemeen/schuifdeur.pdf", "name": "schuifdeur.pdf", "ext": ".pdf", "size": 20, "lastModified": 100},
        {"share": "egnyte", "source": "egnyte", "path": "Handleidingen - Manuels/001 Dormakaba.  ESA-ESC/manual.pdf", "name": "manual.pdf", "ext": ".pdf", "size": 30, "lastModified": 9000, "toc": "montage schuifdeur sensor es-200 kalibratie"},
        {"share": "ESC_Share", "source": "techtip", "path": "Algemeen/oud.pdf", "name": "oud.pdf", "ext": ".pdf", "size": 10, "lastModified": 50}
    ]}, open(toc_path, "w"))
    ctx = b.new_context(service_workers="block", **VP["iphone"]); pg = ctx.new_page(); unlock(pg); pg.add_init_script(NOFS)
    pg.goto(URL); pg.wait_for_selector("body[data-ready='1']")
    pg.set_input_files("#file", toc_path); pg.wait_for_function("document.querySelectorAll('.idx').length>=1")
    def raw_names(page):
        return page.evaluate("() => Array.prototype.map.call(document.querySelectorAll('#res .rn'), function (e) { return (e.childNodes[0] ? e.childNodes[0].textContent : '').trim(); })")
    setq(pg, q="schuifdeur")
    ok("toc: filename match ranks above a newer TOC match", raw_names(pg) == ["schuifdeur.pdf", "manual.pdf"] and pg.locator("#res li.r").nth(1).locator(".toc-hint").inner_text() == "gevonden in inhoudstafel" and pg.locator("#res li.r").nth(0).locator(".toc-hint").count() == 0)
    setq(pg, q="sensor")
    ok("toc: keyword search hits contents only", raw_names(pg) == ["manual.pdf"] and pg.locator(".toc-hint").inner_text() == "gevonden in inhoudstafel" and pg.locator("#res a.eg").count() == 1)
    pg.click("#srcTech"); pg.wait_for_timeout(200); ok("toc: TechTip filter hides an Egnyte TOC hit", raw_names(pg) == [])
    pg.click("#srcEgnyte"); pg.wait_for_timeout(200); ok("toc: Egnyte filter keeps the TOC hit", raw_names(pg) == ["manual.pdf"])
    pg.click("#lang button[data-l=fr]"); pg.wait_for_timeout(200); ok("toc: FR hint", pg.locator(".toc-hint").inner_text() == "trouvé dans le sommaire")
    kept = pg.evaluate("""() => {
      var prev = [{share:'egnyte', path:'a.pdf', size:5, lastModified:9, toc:'sensor es-200'}];
      var same = LK.carryToc([{share:'egnyte', path:'a.pdf', size:5, lastModified:9, name:'a.pdf'}], prev);
      var changed = LK.carryToc([{share:'egnyte', path:'a.pdf', size:6, lastModified:9, name:'a.pdf'}], prev);
      var names = LK.carryToc([{share:'egnyte', path:'a.pdf', size:0, lastModified:0, name:'a.pdf'}], prev);
      return {same: same[0].toc, changed: changed[0].toc || '', names: names[0].toc};
    }""")
    ok("toc: unchanged and names-only scans keep toc, a changed file drops it", kept["same"] == "sensor es-200" and kept["changed"] == "" and kept["names"] == "sensor es-200")
    ctx.close()
    ctx = b.new_context(service_workers="block", **VP["pc"]); pg = ctx.new_page(); unlock(pg)
    pg.add_init_script("sessionStorage.setItem('mocktree', %s);" % json.dumps(json.dumps(TREE)))
    pg.add_init_script(path=MOCK)
    pg.goto(URL); pg.wait_for_selector("body[data-ready='1']")
    parts = pg.evaluate("""() => ({
      lib: LK.indexDirParts("TechTip - Documenten"),
      docs: LK.indexDirParts("TECHTIP - DOCUMENTS"),
      gen: LK.indexDirParts("General"),
      up: LK.indexDirParts("UPLOAD"),
      no: LK.indexDirParts("Bureaublad")
    })""")
    ok("index path: leaf name picks the depth", parts["lib"] == ["General", "Upload"] and parts["docs"] == ["General", "Upload"] and parts["gen"] == ["Upload"] and parts["up"] == [] and parts["no"] is None)
    show_admin(pg); pg.click("#btnUpdate"); pg.wait_for_selector(".idx")
    ok("index path: library writes General/Upload", pg.evaluate("!!__root.c.General.c.Upload.c['looky-index.json'] && !__root.c.General.c.General"))
    pg.evaluate("sessionStorage.setItem('pickAs','General')")
    show_admin(pg); pg.click("#btnUpdate"); pg.wait_for_timeout(400)
    ok("index path: General appends only Upload", pg.evaluate("!!__root.c.General.c.Upload.c['looky-index.json'] && !__root.c.General.c.General"))
    pg.evaluate("sessionStorage.setItem('pickAs','Upload')")
    show_admin(pg); pg.click("#btnUpdate"); pg.wait_for_timeout(400)
    ok("index path: Upload writes the file itself", pg.evaluate("!!__root.c.General.c.Upload.c['looky-index.json'] && !__root.c.General.c.Upload.c.General"))
    pg.evaluate("__root.name='TechTip - Documents'; sessionStorage.removeItem('pickAs')")
    show_admin(pg); pg.click("#btnUpdate"); pg.wait_for_timeout(400)
    ok("index path: TechTip - Documents is the library", pg.evaluate("__root.name==='TechTip - Documents' && !!__root.c.General.c.Upload.c['looky-index.json'] && !__root.c['General'] === false && !__root.c.General.c.General"))
    pg.evaluate("sessionStorage.setItem('pickAs','random')")
    show_admin(pg); pg.click("#btnUpdate"); pg.wait_for_timeout(300)
    ok("index path: unknown folder creates nothing", "TechTip - Documenten" in pg.inner_text("#msg") and "niet gebruikt" in pg.inner_text("#msg") and pg.evaluate("!!__rand && Object.keys(__rand.c).length===0"))
    pg.click("#lang button[data-l=fr]"); show_admin(pg); pg.click("#btnUpdate"); pg.wait_for_timeout(300)
    ok("index path: unknown folder message FR", "TechTip - Documenten" in pg.inner_text("#msg") and "n'est pas utilisé" in pg.inner_text("#msg") and pg.evaluate("Object.keys(__rand.c).length===0"))
    ctx.close()
    ctx = b.new_context(service_workers="block", **VP["pc"]); pg = ctx.new_page(); unlock(pg)
    pg.add_init_script("sessionStorage.setItem('mocktree', %s);" % json.dumps(json.dumps(TREE)))
    pg.add_init_script(path=MOCK)
    pg.goto(URL); pg.wait_for_selector("body[data-ready='1']")
    show_admin(pg); pg.click("#btnUpdate"); pg.wait_for_selector(".idx")
    pg.evaluate("""() => {
      var f = __root.c.General.c.Upload.c['looky-index.json'];
      var o = JSON.parse(f.data);
      o.entries.push({share:'ESC_Share', source:'techtip', path:'auto-marker.txt', name:'auto-marker.txt', ext:'.txt', size:3, lastModified:Date.now()});
      f.data = JSON.stringify(o);
      sessionStorage.setItem('savedIndex', f.data);
    }""")
    pg.reload(); pg.wait_for_selector("body[data-ready='1']")
    setq(pg, q="auto-marker")
    ok("auto: opening reads looky-index.json from the stored folder", names(pg) == ["auto-marker.txt"] and "gelezen uit de map" in pg.inner_text("#msg"))
    pg.evaluate("sessionStorage.setItem('perm','prompt')");     pg.reload(); pg.wait_for_selector("body[data-ready='1']")
    setq(pg, q="auto-marker")
    ok("auto: prompt waits for the grant button", pg.is_visible("#btnGrant") and "request" not in pg.evaluate("__log") and names(pg) == ["auto-marker.txt"])
    pg.click("#btnAdmin")
    ok("auto: grant stays while index info is hidden", pg.is_visible("#btnGrant") and not pg.is_visible("#idxInfo") and pg.is_visible("#btnEgnyte"))
    pg.click("#btnAdmin")
    pg.click("#btnGrant"); pg.wait_for_timeout(400)
    setq(pg, q="auto-marker")
    ok("auto: grant button then loads the file", "request" in pg.evaluate("__log") and names(pg) == ["auto-marker.txt"] and not pg.is_visible("#btnGrant"))
    pg.evaluate("sessionStorage.removeItem('savedIndex'); sessionStorage.setItem('perm','granted'); delete __root.c.General.c.Upload.c['looky-index.json']")
    pg.reload(); pg.wait_for_selector("body[data-ready='1']")
    setq(pg, q="auto-marker")
    ok("auto: missing file keeps the cached index", names(pg) == ["auto-marker.txt"] and "niet gevonden" in pg.inner_text("#msg") and "blijft beschikbaar" in pg.inner_text("#msg"))
    ctx.close()
    PT = json.loads(json.dumps(TREE))
    PT["TechTip - Documenten"]["General"]["Upload"]["projecten"] = {"param": {
        "Kentaur_FTS-E01_D555_2026-04-01_0900.xml": [20, 30],
        "Schuifdeur handleiding_ES 200_D9_info.pdf": [100, 40],
        "Kentaur_FTS-E01_D555_esc_info.json": [8, 20],
        "~$lock.docx": [1, 1],
        "looky-index.json": [10, 1]}}
    ctx = b.new_context(service_workers="block", **VP["pc"]); pg = ctx.new_page(); unlock(pg)
    pg.add_init_script("sessionStorage.setItem('mocktree', %s);" % json.dumps(json.dumps(PT)))
    pg.add_init_script(path=MOCK)
    pg.goto(URL); pg.wait_for_selector("body[data-ready='1']")
    show_admin(pg); pg.click("#btnUpdate"); pg.wait_for_selector(".idx[data-share=param]")
    packed = json.loads(pg.evaluate("__root.c.General.c.Upload.c['looky-index.json'].data"))
    param_entries = [e for e in packed["entries"] if e.get("share") == "param"]
    ok("param: indexed beside ESC/ESA, index file and junk excluded", packed["count"] == 19 and set(packed["shares"]) == {"ESC_Share", "ESA_Share", "param"} and {e["name"] for e in param_entries} == {"Kentaur_FTS-E01_D555_2026-04-01_0900.xml", "Schuifdeur handleiding_ES 200_D9_info.pdf", "Kentaur_FTS-E01_D555_esc_info.json"} and all(e.get("source") == "param" for e in param_entries) and "niet gevonden" not in pg.inner_text("#msg") and "Param:" in pg.inner_text("#idxList"))
    setq(pg, q="")
    pg.click("#srcParam"); pg.wait_for_timeout(200)
    row = pg.locator("#res li.r").filter(has_text="Schuifdeur handleiding_ES 200_D9_info.pdf")
    ok("param: filter, copy path and SharePoint link", set(names(pg)) == {"Kentaur_FTS-E01_D555_2026-04-01_0900.xml", "Schuifdeur handleiding_ES 200_D9_info.pdf", "Kentaur_FTS-E01_D555_esc_info.json"} and row.locator("a.sp").get_attribute("href") == "https://dorma.sharepoint.com/sites/TechTip/Shared%20Documents/General/Upload/projecten/param/Schuifdeur%20handleiding_ES%20200_D9_info.pdf" and row.locator("a.sp").inner_text() == "Openen in SharePoint")
    row.locator(".cp").click()
    ok("param: copy path", pg.evaluate("__copied") == "param/Schuifdeur handleiding_ES 200_D9_info.pdf")
    pg.click("#srcTech"); pg.wait_for_timeout(200)
    ok("param: TechTip filter hides Paramtool files", "D555" not in "".join(names(pg)) and "Schuifdeur handleiding Janssens.PDF" in names(pg))
    ctx.close()
    AAS = {"map": {"tekening a.pdf": [4, 5]}}
    MAN = {"Handleidingen - Manuels": {"lijst.pdf": [4, 8]}}
    ctx = b.new_context(service_workers="block", **VP["pc"]); pg = ctx.new_page(); unlock(pg)
    pg.add_init_script("sessionStorage.setItem('mocktree', %s); sessionStorage.setItem('mockegnyte', %s); sessionStorage.setItem('mockaas', %s); sessionStorage.setItem('aasName', 'Wrong');" % (json.dumps(json.dumps(TREE)), json.dumps(json.dumps(MAN)), json.dumps(json.dumps(AAS))))
    pg.add_init_script(path=MOCK)
    pg.goto(URL); pg.wait_for_selector("body[data-ready='1']")
    ok("aas: both Egnyte buttons visible without Beheer", pg.is_visible("#btnEgnyte") and pg.is_visible("#btnEgnyteAas") and not pg.is_visible("#idxInfo"))
    pg.click("#btnEgnyteAas"); pg.wait_for_timeout(300)
    ok("aas: wrong folder warns", "AAS" in pg.inner_text("#egnyteMsg") and "Wrong" in pg.inner_text("#egnyteMsg"))
    show_admin(pg); pg.click("#btnUpdate"); pg.wait_for_selector(".idx")
    pg.evaluate("sessionStorage.setItem('aasName','AAS')")
    pg.click("#btnEgnyteAas"); pg.wait_for_function("document.getElementById('egnyteMsg').textContent.indexOf('geïndexeerd')>=0")
    pg.evaluate("sessionStorage.setItem('egnyteName','AA- HANDLEIDINGEN - MANUELS')")
    pg.click("#btnEgnyte"); pg.wait_for_function("document.getElementById('egnyteMsg').textContent.indexOf('geïndexeerd')>=0")
    both = json.loads(pg.evaluate("__root.c.General.c.Upload.c['looky-index.json'].data"))
    ok("aas: manuals index kept and AAS added", any(e.get("source") == "egnyte" and e.get("name") == "lijst.pdf" for e in both["entries"]) and any(e.get("source") == "egnyte-aas" and e.get("path") == "map/tekening a.pdf" for e in both["entries"]) and pg.evaluate("JSON.parse(sessionStorage.getItem('picked')).indexOf('Egnyte')>=0 && JSON.parse(sessionStorage.getItem('picked')).indexOf('EgnyteAAS')>=0"))
    urls = pg.evaluate("""() => ({
      old: LK.egnyteUrl('Handleidingen - Manuels/lijst.pdf'),
      aas: LK.egnyteUrl('map/tekening a.pdf', false, 'egnyte-aas'),
      z: LK.egnyteWinPath('map/tekening a.pdf', 'egnyte-aas')
    })""")
    ok("aas: unverified URL and exact Z path", urls["aas"] == "https://dormakabaint.egnyte.com/app/index.do#storage/files/1/Shared/DEENN/Tecdocu/AAS/map?p=" and urls["z"] == "Z:\\Shared\\DEENN\\Tecdocu\\AAS\\map\\tekening a.pdf" and "HANDLEIDINGEN" in urls["old"])
    setq(pg, q="tekening")
    pg.click("#srcEgnyteAas"); pg.wait_for_timeout(200)
    arow = pg.locator("#res li.r").first
    ok("aas: filter, label, folder link and copy", names(pg) == ["tekening a.pdf"] and arow.locator(".tag").inner_text() == "Egnyte AAS" and arow.locator("a.eg").get_attribute("href") == urls["aas"] and arow.locator(".open").count() == 0)
    arow.locator(".cpz").click(); ok("aas: copy Z path", pg.evaluate("__copied") == urls["z"])
    setq(pg, q=""); pg.click("#srcEgnyte"); pg.wait_for_timeout(200)
    ok("aas: manuals filter does not show AAS", names(pg) == ["lijst.pdf"])
    pg.reload(); pg.wait_for_selector("body[data-ready='1']")
    show_admin(pg)
    before = pg.evaluate("__log.filter(x => x.indexOf('picker')===0).length")
    pg.locator(".idx[data-share=egnyte] .upd").click(); pg.wait_for_timeout(500)
    ok("aas: stored manuals handle is reused", pg.evaluate("__log.filter(x => x.indexOf('picker')===0).length") == before and "lijst.pdf" in pg.evaluate("__root.c.General.c.Upload.c['looky-index.json'].data"))
    ctx.close()
    def writes(p):
        return p.evaluate("(__log||[]).filter(x => String(x).indexOf('write ')===0).length")
    ctx = b.new_context(service_workers="block", **VP["pc"]); pg = ctx.new_page(); unlock(pg)
    pg.add_init_script("sessionStorage.setItem('mocktree', %s); sessionStorage.setItem('mockegnyte', %s); sessionStorage.setItem('mockaas', %s);" % (json.dumps(json.dumps(TREE)), json.dumps(json.dumps(MAN)), json.dumps(json.dumps(AAS))))
    pg.add_init_script(path=MOCK)
    pg.goto(URL); pg.wait_for_selector("body[data-ready='1']")
    ok("reindex: interval is 5 minutes", pg.evaluate("LK.CFG.REINDEX_MS") == 300000 and pg.evaluate("LK.CFG.REINDEX_SLOW_MS") == 60000)
    ok("reindex: switches hidden until Beheer", not pg.is_visible("#btnIndexPc") and not pg.is_visible("#btnAuto") and not pg.is_visible("#idxInfo"))
    show_admin(pg)
    ok("reindex: index-PC off and auto on by default", pg.is_visible("#btnIndexPc") and pg.inner_text("#btnIndexPc") == "Deze PC is de index-PC" and pg.get_attribute("#btnIndexPc", "aria-pressed") == "false" and pg.evaluate("localStorage.getItem('looky.indexpc')") is None and pg.is_visible("#btnAuto") and pg.inner_text("#btnAuto") == "Automatisch bijwerken" and pg.get_attribute("#btnAuto", "aria-pressed") == "true" and pg.evaluate("localStorage.getItem('looky.auto')") is None)
    pg.click("#btnUpdate"); pg.wait_for_selector(".idx")
    pg.evaluate("sessionStorage.setItem('egnyteName','AA- HANDLEIDINGEN - MANUELS')")
    pg.click("#btnEgnyte"); pg.wait_for_function("document.getElementById('egnyteMsg').textContent.indexOf('geïndexeerd')>=0")
    pg.click("#btnEgnyteAas"); pg.wait_for_function("document.getElementById('egnyteMsg').textContent.indexOf('geïndexeerd')>=0")
    base_writes = writes(pg)
    pg.evaluate("() => { var f=__root.c.ESC_Share.c.Algemeen.c.Firmware.c['readme.txt']; f.mt=Date.now()+60000; f.data='changed'; }")
    pg.evaluate("() => LK.checkChanges()")
    ok("reindex: other PC does not auto-update", writes(pg) == base_writes and "Wijziging gevonden" not in pg.inner_text("#msg") and "request" not in pg.evaluate("__log"))
    pg.click("#btnUpdate"); pg.wait_for_function("document.getElementById('msg').textContent.indexOf('bestanden')>=0")
    ok("reindex: manual Index bijwerken still works when this PC is not the index-PC", writes(pg) > base_writes and pg.get_attribute("#btnIndexPc", "aria-pressed") == "false")
    pg.click("#btnIndexPc")
    ok("reindex: index-PC switch is stored on this device", pg.get_attribute("#btnIndexPc", "aria-pressed") == "true" and pg.evaluate("localStorage.getItem('looky.indexpc')") == "1")
    pg.evaluate("() => { var f=__root.c.ESC_Share.c.Algemeen.c.Firmware.c['readme.txt']; f.mt=Date.now()+120000; }")
    pg.evaluate("() => LK.checkChanges()")
    ok("reindex: index-PC rewrites the index and shows the notice", "Wijziging gevonden, index bijgewerkt" in pg.inner_text("#msg") and "readme.txt" in pg.evaluate("__root.c.General.c.Upload.c['looky-index.json'].data"))
    same = writes(pg)
    pg.evaluate("() => { document.getElementById('msg').textContent=''; return LK.checkChanges(); }")
    ok("reindex: unchanged folders are not rewritten", writes(pg) == same and pg.inner_text("#msg") == "")
    pg.evaluate("""() => {
      window.__egGf = 0;
      function wrap(dir) {
        Object.keys(dir.c).forEach(function (k) {
          var e = dir.c[k];
          if (!e) return;
          if (e.kind === 'directory') wrap(e);
          else if (e.getFile) { var g = e.getFile.bind(e); e.getFile = function () { window.__egGf++; return g(); }; }
        });
      }
      wrap(__egnyte); wrap(__aas);
      function fil(name) { return { kind:'file', name:name, data:'z', mt:1, getFile: function () { window.__egGf++; return Promise.resolve(new File(['z'], name, { lastModified: 1 })); } }; }
      __egnyte.c['extra manual.pdf'] = fil('extra manual.pdf');
      __aas.c['extra a.pdf'] = fil('extra a.pdf');
    }""")
    picks = pg.evaluate("(__log||[]).filter(x => String(x).indexOf('picker')===0).length")
    pg.evaluate("() => { document.getElementById('msg').textContent=''; return LK.checkChanges(); }")
    both = json.loads(pg.evaluate("__root.c.General.c.Upload.c['looky-index.json'].data"))
    ok("reindex: Egnyte folders update from the stored handle, names only", pg.evaluate("__egGf") == 0 and pg.evaluate("(__log||[]).filter(x => String(x).indexOf('picker')===0).length") == picks and any(e.get("name")=="extra manual.pdf" and e.get("source")=="egnyte" for e in both["entries"]) and any(e.get("name")=="extra a.pdf" and e.get("source")=="egnyte-aas" for e in both["entries"]) and "request" not in pg.evaluate("__log"))
    pg.click("#btnAuto")
    ok("reindex: auto switch off is stored", pg.get_attribute("#btnAuto", "aria-pressed") == "false" and pg.evaluate("localStorage.getItem('looky.auto')") == "0")
    held = writes(pg)
    pg.evaluate("() => { var f=__root.c.ESC_Share.c.Algemeen.c.Firmware.c['readme.txt']; f.mt=Date.now()+180000; document.getElementById('msg').textContent=''; return LK.checkChanges(); }")
    ok("reindex: auto switch off skips the check", writes(pg) == held and pg.inner_text("#msg") == "")
    pg.click("#btnAuto")
    pg.evaluate("() => { var f=__root.c.ESC_Share.c.Algemeen.c.Firmware.c['readme.txt']; f.mt=Date.now()+240000; document.getElementById('msg').textContent=''; window.dispatchEvent(new Event('focus')); }")
    pg.wait_for_function("document.getElementById('msg').textContent.indexOf('Wijziging gevonden')>=0")
    ok("reindex: window focus runs the check", "Wijziging gevonden, index bijgewerkt" in pg.inner_text("#msg"))
    pg.evaluate("() => { var f=__root.c.ESC_Share.c.Algemeen.c.Firmware.c['readme.txt']; f.mt=Date.now()+300000; document.getElementById('msg').textContent=''; LK.CFG.REINDEX_MS=300; LK.armAuto(); }")
    pg.wait_for_function("document.getElementById('msg').textContent.indexOf('Wijziging gevonden')>=0", timeout=5000)
    ok("reindex: timer runs the check", "Wijziging gevonden, index bijgewerkt" in pg.inner_text("#msg"))
    pg.evaluate("() => { LK.CFG.REINDEX_MS = 300000; LK.armAuto(); }")
    ctx.set_offline(True)
    off_writes = writes(pg)
    pg.evaluate("() => { var f=__root.c.ESC_Share.c.Algemeen.c.Firmware.c['readme.txt']; f.mt=Date.now()+360000; document.getElementById('msg').textContent=''; return LK.checkChanges(); }")
    ok("reindex: offline does not scan", writes(pg) == off_writes and pg.inner_text("#msg") == "")
    ctx.set_offline(False)
    pg.evaluate("sessionStorage.setItem('egnyteSlow','1')")
    pg.locator(".idx[data-share=egnyte] .upd").click()
    pg.wait_for_function("window.__egnyteWaiting===true")
    busy_writes = writes(pg)
    pg.evaluate("() => { var f=__root.c.ESC_Share.c.Algemeen.c.Firmware.c['readme.txt']; f.mt=Date.now()+420000; return LK.checkChanges(); }")
    ok("reindex: skips while a scan is running", writes(pg) == busy_writes)
    pg.evaluate("sessionStorage.removeItem('egnyteSlow')")
    pg.evaluate("() => { if (window.__egnyteRelease) window.__egnyteRelease(); }")
    pg.wait_for_function("document.getElementById('egnyteMsg').textContent.indexOf('geïndexeerd')>=0", timeout=5000)
    pg.evaluate("() => { LK.CFG.REINDEX_SLOW_MS=0; LK.CFG.REINDEX_BACKOFF_MS=600000; var f=__root.c.ESC_Share.c.Algemeen.c.Firmware.c['readme.txt']; f.mt=Date.now()+480000; document.getElementById('msg').textContent=''; return LK.checkChanges(); }")
    backed = writes(pg)
    pg.evaluate("() => { var f=__root.c.ESC_Share.c.Algemeen.c.Firmware.c['readme.txt']; f.mt=Date.now()+540000; document.getElementById('msg').textContent=''; return LK.checkChanges(); }")
    ok("reindex: a long scan backs off the next check", "Wijziging gevonden" not in pg.inner_text("#msg") and writes(pg) == backed)
    pg.evaluate("sessionStorage.setItem('perm','prompt')")
    pg.reload(); pg.wait_for_selector("body[data-ready='1']")
    show_admin(pg)
    ok("reindex: index-PC stays on after reload", pg.get_attribute("#btnIndexPc", "aria-pressed") == "true" and pg.evaluate("localStorage.getItem('looky.indexpc')") == "1")
    before_idx = pg.evaluate("__root.c.General.c.Upload.c['looky-index.json'].data")
    pg.evaluate("() => { var f=__root.c.ESC_Share.c.Algemeen.c.Firmware.c['readme.txt']; f.mt=Date.now()+600000; return LK.checkChanges(); }")
    ok("reindex: no permission prompt in the background", "request" not in pg.evaluate("__log") and pg.evaluate("__root.c.General.c.Upload.c['looky-index.json'].data") == before_idx)
    pg.click("#lang button[data-l=fr]")
    ok("reindex: FR labels", pg.inner_text("#btnIndexPc") == "Ce PC est le PC d'index" and pg.inner_text("#btnAuto") == "Mise à jour automatique")
    ctx.close()
    ctx = b.new_context(service_workers="block", **VP["pc"]); pg = ctx.new_page()
    pg.add_init_script("sessionStorage.setItem('mocktree', %s); sessionStorage.setItem('perm','prompt');" % json.dumps(json.dumps(TREE)))
    pg.add_init_script(path=MOCK)
    pg.goto(URL); pg.wait_for_function("document.body.dataset.ready==='1'")
    ok("gate: code screen before the app", pg.is_visible("#gate") and pg.is_visible("#gateCode") and pg.inner_text("#gateOpen") == "Openen" and not pg.is_visible("main") and not pg.is_visible("header") and pg.evaluate("localStorage.getItem('dk.gate.unlocked')") is None and pg.evaluate("LK.CFG.accessHash") == GATE_HASH)
    ok("gate: no folder permission before unlock", "request" not in pg.evaluate("__log") and "picker" not in pg.evaluate("__log"))
    pg.fill("#gateCode", "nope"); pg.click("#gateOpen"); pg.wait_for_timeout(200)
    ok("gate: wrong code stays locked", "niet juist" in pg.inner_text("#gateErr") and pg.is_visible("#gate") and pg.evaluate("localStorage.getItem('dk.gate.unlocked')") is None and "request" not in pg.evaluate("__log"))
    pg.click("#gateLang button[data-l=fr]")
    ok("gate: FR labels", pg.inner_text("#gateOpen") == "Ouvrir" and pg.inner_text("#gateErr") == "Code incorrect.")
    pg.click("#gateLang button[data-l=nl]")
    pg.evaluate("localStorage.setItem('dk.gate.unlocked', LK.CFG.accessHash)")
    pg.reload(); pg.wait_for_selector("body[data-ready='1']")
    ok("gate: stored hash skips the screen", not pg.is_visible("#gate") and pg.is_visible("main") and pg.is_visible("#btnLock") and pg.inner_text("#appVer") == "v13" and pg.get_attribute("#btnLock", "title") == "Vergrendelen")
    pg.click("#btnLock")
    ok("gate: lock clears the key and shows the screen", pg.is_visible("#gate") and not pg.is_visible("main") and pg.evaluate("localStorage.getItem('dk.gate.unlocked')") is None)
    pg.evaluate("window.dispatchEvent(new Event('focus'))"); pg.wait_for_timeout(200)
    ok("gate: locked screen does not ask for permission", "request" not in pg.evaluate("__log") and "picker" not in pg.evaluate("__log"))
    ctx.close()
    b.close()
fail = [n for n, c in res if not c]
print("\n%d/%d passed" % (len(res) - len(fail), len(res))); sys.exit(1 if fail else 0)
