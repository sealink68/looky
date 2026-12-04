# Looky
Static web app (dormakaba Belgium, owner Joachim) to search files in the SharePoint TechTip library, folders **ESC_Share** and **ESA_Share**.
Target: https://sealink68.github.io/looky/ · Same style/architecture as ESC_tool (separate html/css/js, offline service worker, manifest, NL/FR).
Techs sync the TechTip library themselves first, including **General**. On every PC the local folder is `dormakaba Group\TechTip - Documenten`, the same name regardless of the Windows language, because it follows the SharePoint library name.

## Files
- `index.html`, `css/app.css`
- `js/config.js` – settings, all NL/FR texts + help, file-type groups, multilingual glossary (NL/FR/EN/DE)
- `js/families.js` – product families + sub-models: ESC_tool `js/models.js` families (ids unchanged) + all dormakaba door systems verified on dormakaba.com (sources in the file header), grouped in `LK.GROUPS` / `LK.FAMILY_GROUP` (Schuifdeuren, Draaideuren, Carrouseldeuren, Vouwdeuren, Toegangscontrole, Deurdrangers, Vloerveren, Overig; NL/FR labels)
- `js/store.js` – IndexedDB (indexes, directory handles), localStorage prefs
- `js/core.js` – normalising, glossary, path parsing, share scan, index write, search
- `js/combo.js` – combobox (list + free input, iOS-friendly), `js/app.js` – UI
- `sw.js` + `tools/gen_precache.py` – offline precache (run after changing any file; `--check` in tests)
- `manifest.webmanifest`, `icons/`
- `tools/pwtest/` – Playwright tests (`/workspace/pwenv/bin/python tools/pwtest/test.py`)

## Index format (`General/Upload/looky-index.json`, one file for both shares)
Web: `https://dorma.sharepoint.com/sites/TechTip/Shared%20Documents/General/Upload/looky-index.json`
`{app:"looky", version:13, generated (ISO), count, skipped, shares, sources:["techtip","egnyte","egnyte-aas","param"], entries:[...]}`
Nothing is written inside ESC_Share or ESA_Share. Each entry keeps `share` so SharePoint links stay on the right folder. Entries without `source` are TechTip. Egnyte manuals use `source:"egnyte"` and `share:"egnyte"` (the stored folder handle key stays `Egnyte`). Egnyte AAS is a second source, `egnyte-aas`, folder `AAS`, drive `Z:\Shared\DEENN\Tecdocu\AAS`. Its web base follows the manuals folder view and is unverified. A file link opens that file's parent folder.

Automatic reindex runs only on a PC where Beheer is on and **Deze PC is de index-PC** is on (`localStorage` `looky.indexpc`, off on every device until set there). **Automatisch bijwerken** (`looky.auto`) defaults on but does nothing until that switch is on. The check uses already granted handles only (no permission prompt), every 5 minutes and when the window is focused, and compares file count, names, size and last modified. A change runs the same update as Index bijwerken. Other PCs and phones never auto-reindex; Index bijwerken under Beheer still works.

A full-screen access code is shown until `localStorage` `dk.gate.unlocked` equals `accessHash` in `js/config.js` (SHA-256 of `dk-apps-gate:` plus the trimmed code). The plain code is not in the repo. Until then Looky does not load the index, ask for folder permission, or start the reindex timer. **Vergrendelen** in the header clears the key. This only keeps other people out of this browser; it is not real security.

## Inhoudstafel (PC)

`tools/scan.ps1` walks ESC_Share, ESA_Share and `Z:\Shared\BEBGS\Services\TECHNICAL SUPPORT\AA- HANDLEIDINGEN - MANUELS`, and writes `General\Upload\looky-index.json`. For every PDF it reads only the first 10 pages, keeps the TOC page plus at most one following page, and stores distinct words (`toc`). Page numbers, dot leaders, stopwords and words shorter than 3 characters are dropped; product codes and part numbers stay. Image-only PDFs and files without a TOC keep name/path search.

```
powershell -ExecutionPolicy Bypass -File tools\scan.ps1
```

The first run downloads portable `pdftotext.exe` (Xpdf tools 4.06, GPL, official zip) into `pdftotext\` next to `scan.ps1` if it is not there. See `tools/pdftotext/README.md`. The script and `toc_rules.json` can also live alone in any folder. Progress is printed per PDF. A cache at `%LOCALAPPDATA%\Looky\toc-cache.json` skips a PDF when path, size and last-write time are unchanged. Reload the index on iPhone afterwards. The browser button “Index bijwerken” does not read PDF text; it keeps an existing `toc` when the file size and time still match.

On generated sample PDFs (no customer files) a short TOC is about 80 bytes, two pages of distinct terms about 500 bytes, and the field never exceeds 2048 bytes. A thousand PDFs of which half have a TOC add on the order of 40–250 KB, not the full text.
family/dossier derived generically: folder under the first "projecten"-like folder (projecten/projects/projets/projekte/dossiers), else under the top-level folder (only when the file sits inside a dossier folder). ESC_tool names `<Family>_<SubModel>_<Dossier>_<stamp>.<ext>` add the sub-model. Suggestions = families and models found in the loaded index.

## Logo / icons
`icons/dormakaba-logo.svg` (standard blue/red) and `icons/dormakaba-logo-black.svg` are the official wordmark taken unchanged from https://www.dormakaba.com/be-nl/icons/sprite-logos.svg. PNG icons (192/512, maskable 192/512 with 72% safe zone, apple-touch 180) and `favicon.ico` are rendered from it on white.
