"""Table-of-contents keywords for Looky.

Reads only a TOC page (first 10 pages) plus at most one continuation page.
Stores distinct words, never the full text. tools/scan.ps1 uses the same
toc_rules.json and the same rules.
"""
import os, re, subprocess, unicodedata, json

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "toc_rules.json"), encoding="utf-8") as f:
    RULES = json.load(f)
HEADINGS = set(RULES["headings"])
STOP = set(RULES["stopwords"])
MAX_BYTES = int(RULES["maxBytes"])
SEARCH_PAGES = int(RULES["searchPages"])

_LEAD = re.compile(r"(?:\s*[.\u00b7…]{2,}\s*)+")
_TRAIL = re.compile(r"\s+\d{1,4}\s*$")
_CLEAN = re.compile(r"[^a-z0-9 ]+")
_TOKEN = re.compile(r"[0-9A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u00ff]+(?:[-_/][0-9A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u00ff]+)*")


def fold(s):
    s = unicodedata.normalize("NFD", "" if s is None else str(s))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return s.replace("ß", "ss").lower()


def clean_line(line):
    line = _LEAD.sub(" ", line or "")
    line = _TRAIL.sub("", line)
    line = _CLEAN.sub(" ", fold(line))
    return re.sub(r"\s+", " ", line).strip()


def is_toc_page(text):
    for line in (text or "").splitlines():
        if clean_line(line) in HEADINGS:
            return True
    return False


def continues(text):
    if is_toc_page(text):
        return True
    hits = 0
    for line in (text or "").splitlines():
        if not line.strip():
            continue
        if _LEAD.search(line) or re.search(r"\d{1,4}\s*$", line):
            hits += 1
    return hits >= 2


def keywords(text):
    text = _LEAD.sub(" ", text or "")
    seen, out, size = set(), [], 0
    for raw in _TOKEN.findall(text):
        if re.fullmatch(r"\d{1,4}", raw):
            continue
        folded = fold(raw)
        if not folded or folded in STOP or folded in seen:
            continue
        if len(folded) < 3 and not re.search(r"\d", raw):
            continue
        extra = len(folded.encode("utf-8")) + (1 if out else 0)
        if size + extra > MAX_BYTES:
            break
        seen.add(folded)
        out.append(folded)
        size += extra
    return " ".join(out)


def extract(pages):
    """pages: text of each PDF page, in order. Empty string when there is no TOC."""
    pages = list(pages or [])
    idx = None
    for i in range(min(len(pages), SEARCH_PAGES)):
        if is_toc_page(pages[i]):
            idx = i
            break
    if idx is None:
        return ""
    chunk = pages[idx] or ""
    nxt = idx + 1
    if nxt < len(pages) and continues(pages[nxt]):
        chunk += "\n" + (pages[nxt] or "")
    return keywords(chunk)


def pages_from_pdftext(path, exe="pdftotext"):
    """First 11 pages (10 searched + 1 possible continuation). Never raises on a bad PDF."""
    try:
        proc = subprocess.run(
            [exe, "-f", "1", "-l", str(SEARCH_PAGES + 1), "-enc", "UTF-8", "-q", path, "-"],
            check=False, capture_output=True)
    except OSError:
        return []
    text = (proc.stdout or b"").decode("utf-8", "replace")
    parts = text.split("\f")
    if parts and not parts[-1].strip():
        parts = parts[:-1]
    return parts


def extract_pdf(path, exe="pdftotext"):
    return extract(pages_from_pdftext(path, exe))


def write_text_pdf(path, pages):
    """Minimal text PDF. pages is a list of line lists. ASCII / WinAnsi only."""
    def esc(s):
        return str(s).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    streams = []
    for lines in pages:
        ops = ["BT", "/F1 11 Tf"]
        for n, line in enumerate(lines):
            if n == 0:
                ops.append("72 760 Td (%s) Tj" % esc(line))
            else:
                ops.append("0 -14 Td (%s) Tj" % esc(line))
        ops.append("ET")
        streams.append("\n".join(ops).encode("latin1", "replace"))
    n = len(streams)
    font = 3 + 2 * n
    kids = " ".join("%d 0 R" % (3 + 2 * i) for i in range(n))
    objs = ["<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Count %d /Kids [%s] >>" % (n, kids)]
    for i, data in enumerate(streams):
        objs.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents %d 0 R /Resources << /Font << /F1 %d 0 R >> >> >>" % (4 + 2 * i, font))
        objs.append("<< /Length %d >>\nstream\n%s\nendstream" % (len(data), data.decode("latin1")))
    objs.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    blob = "%PDF-1.4\n"
    offsets = []
    for i, body in enumerate(objs, 1):
        offsets.append(len(blob.encode("latin1")))
        blob += "%d 0 obj\n%s\nendobj\n" % (i, body)
    xref_at = len(blob.encode("latin1"))
    blob += "xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for off in offsets:
        blob += "%010d 00000 n \n" % off
    blob += "trailer << /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref_at)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(blob.encode("latin1"))
