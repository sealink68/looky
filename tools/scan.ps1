# Looky scan: builds General\Upload\looky-index.json and, for each PDF, stores
# table-of-contents keywords only (field "toc"). Full text is never indexed.
# Same rules as tools\toc_keywords.py and tools\toc_rules.json.
#
# Run on the PC where TechTip is synced and Z: is the Egnyte drive:
#   powershell -ExecutionPolicy Bypass -File tools\scan.ps1
# First run downloads portable pdftotext.exe (Xpdf, GPL) into tools\pdftotext\ if it
# is not already there. Later runs re-read a PDF only when path, size or last-write
# time changed. Cache: %LOCALAPPDATA%\Looky\toc-cache.json
#Requires -Version 5.0
param(
  [string]$TechTipRoot = $(Join-Path $env:USERPROFILE "dormakaba Group\TechTip - Documenten"),
  [string]$EgnyteRoot = "Z:\Shared\BEBGS\Services\TECHNICAL SUPPORT\AA- HANDLEIDINGEN - MANUELS"
)
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$RulesPath = Join-Path $PSScriptRoot "toc_rules.json"
$Rules = Get-Content -LiteralPath $RulesPath -Raw -Encoding UTF8 | ConvertFrom-Json
$SearchPages = [int]$Rules.searchPages
$MaxBytes = [int]$Rules.maxBytes
$Headings = @{}
$Stop = @{}
foreach ($h in $Rules.headings) { $Headings[[string]$h] = $true }
foreach ($w in $Rules.stopwords) { $Stop[[string]$w] = $true }
$Utf8 = New-Object System.Text.UTF8Encoding $false
$LeadRe = [regex]'(?:\s*[.\u00b7…]{2,}\s*)+'
$TrailRe = [regex]'\s+\d{1,4}\s*$'
$CleanRe = [regex]'[^a-z0-9 ]+'
$SpaceRe = [regex]'\s+'
$TokenRe = [regex]'[0-9A-Za-zÀ-ÖØ-öø-ÿ]+(?:[-_/][0-9A-Za-zÀ-ÖØ-öø-ÿ]+)*'
$PageNumRe = [regex]'^\d{1,4}$'
$SkipRe = New-Object System.Text.RegularExpressions.Regex '^(?:~\$|\.|desktop\.ini$|thumbs\.db$)|(?:\.tmp(?:\.drivedownload|\.driveupload)?$)', 'IgnoreCase'
$script:skipped = 0

function Fold([string]$s) {
  if ($null -eq $s) { return "" }
  $d = $s.Normalize([Text.NormalizationForm]::FormD)
  $sb = New-Object System.Text.StringBuilder
  foreach ($ch in $d.ToCharArray()) {
    if ([Globalization.CharUnicodeInfo]::GetUnicodeCategory($ch) -ne 'NonSpacingMark') { [void]$sb.Append($ch) }
  }
  return $sb.ToString().ToLower().Replace([string][char]0x00DF, "ss")
}
function Clean-Line([string]$line) {
  $line = $LeadRe.Replace($line, " ")
  $line = $TrailRe.Replace($line, "")
  $line = $CleanRe.Replace((Fold $line), " ")
  return $SpaceRe.Replace($line, " ").Trim()
}
function Test-TocPage([string]$text) {
  foreach ($line in ($text -split "`n")) { if ($Headings.ContainsKey((Clean-Line $line))) { return $true } }
  return $false
}
function Test-Continues([string]$text) {
  if (Test-TocPage $text) { return $true }
  $hits = 0
  foreach ($line in ($text -split "`n")) {
    if (-not $line.Trim()) { continue }
    if ($LeadRe.IsMatch($line) -or $line -match '\d{1,4}\s*$') { $hits++ }
  }
  return $hits -ge 2
}
function Get-Keywords([string]$text) {
  $text = $LeadRe.Replace($text, " ")
  $seen = @{}
  $out = New-Object System.Collections.Generic.List[string]
  $size = 0
  foreach ($m in $TokenRe.Matches($text)) {
    $raw = $m.Value
    if ($PageNumRe.IsMatch($raw)) { continue }
    $folded = Fold $raw
    if (-not $folded -or $Stop.ContainsKey($folded) -or $seen.ContainsKey($folded)) { continue }
    if ($folded.Length -lt 3 -and $raw -notmatch '\d') { continue }
    $extra = $Utf8.GetByteCount($folded) + $(if ($out.Count) { 1 } else { 0 })
    if ($size + $extra -gt $MaxBytes) { break }
    $seen[$folded] = $true
    $out.Add($folded)
    $size += $extra
  }
  return ($out -join " ")
}
function Get-TocText([string]$raw) {
  $parts = [regex]::Split($raw, "`f")
  if ($parts.Count -gt 0 -and -not ([string]$parts[$parts.Count - 1]).Trim()) {
    if ($parts.Count -eq 1) { $parts = @() } else { $parts = $parts[0..($parts.Count - 2)] }
  }
  $idx = -1
  $limit = [Math]::Min($parts.Count, $SearchPages)
  for ($i = 0; $i -lt $limit; $i++) { if (Test-TocPage $parts[$i]) { $idx = $i; break } }
  if ($idx -lt 0) { return "" }
  $chunk = [string]$parts[$idx]
  $nxt = $idx + 1
  if ($nxt -lt $parts.Count -and (Test-Continues $parts[$nxt])) { $chunk = $chunk + "`n" + [string]$parts[$nxt] }
  return Get-Keywords $chunk
}
function Has-Key($obj, [string]$key) {
  if ($obj -is [System.Collections.IDictionary]) { return ([System.Collections.IDictionary]$obj).Contains($key) }
  return $false
}
function Get-Ext([string]$name) {
  $m = [regex]::Match($name, '(\.[^./\\]+)$')
  if ($m.Success) { return $m.Groups[1].Value.ToLower() }
  return ""
}
function Get-Rel([string]$root, [string]$full) {
  $r = [IO.Path]::GetFullPath($root).TrimEnd('\')
  $p = [IO.Path]::GetFullPath($full)
  if ($p.StartsWith($r + '\', [StringComparison]::OrdinalIgnoreCase)) { $p = $p.Substring($r.Length + 1) }
  return ($p -replace '\\', '/')
}
function New-Serializer {
  Add-Type -AssemblyName System.Web.Extensions
  $ser = New-Object System.Web.Script.Serialization.JavaScriptSerializer
  $ser.MaxJsonLength = 67108864
  return $ser
}
function Read-JsonFile([string]$path) {
  if (-not (Test-Path -LiteralPath $path)) { return $null }
  return (New-Serializer).DeserializeObject([IO.File]::ReadAllText($path, $Utf8))
}
function Ensure-PdfToText {
  $dir = Join-Path $PSScriptRoot "pdftotext"
  $exe = Join-Path $dir "pdftotext.exe"
  if (Test-Path -LiteralPath $exe) { return $exe }
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  $url = "https://dl.xpdfreader.com/xpdf-tools-win-4.06.zip"
  Write-Host "pdftotext.exe ontbreekt."
  Write-Host "Download van de officiele Xpdf-bron (GPL, portable, geen installatie):"
  Write-Host $url
  $zip = Join-Path $env:TEMP "xpdf-tools-win-4.06.zip"
  $unpack = Join-Path $env:TEMP "xpdf-tools-win-4.06-unpack"
  try {
    Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
    if (Test-Path -LiteralPath $unpack) { Remove-Item -LiteralPath $unpack -Recurse -Force }
    Expand-Archive -LiteralPath $zip -DestinationPath $unpack -Force
    $found = Get-ChildItem -LiteralPath $unpack -Recurse -Filter pdftotext.exe | Where-Object { $_.FullName -match 'bin64' } | Select-Object -First 1
    if (-not $found) { throw "pdftotext.exe niet in de zip" }
    Copy-Item -LiteralPath $found.FullName -Destination $exe -Force
  } catch {
    Write-Host "Download mislukt: $($_.Exception.Message)"
    Write-Host "Plaats zelf bin64\pdftotext.exe in: $dir"
    Write-Host "Bron: https://www.xpdfreader.com/download.html (Xpdf command line tools, Windows)."
    exit 1
  }
  Write-Host "pdftotext.exe staat in $dir"
  return $exe
}
function Read-PdfText([string]$exe, [string]$pdf) {
  $out = Join-Path $env:TEMP ("looky-toc-" + [guid]::NewGuid().ToString() + ".txt")
  try {
    $p = Start-Process -FilePath $exe -ArgumentList @("-f", "1", "-l", [string]($SearchPages + 1), "-enc", "Latin1", "-q", "-eol", "unix", $pdf, $out) -PassThru -WindowStyle Hidden
    if (-not $p.WaitForExit(45000)) {
      try { $p.Kill() } catch {}
      return $null
    }
    if ($p.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $out)) { return $null }
    return [IO.File]::ReadAllText($out, [Text.Encoding]::GetEncoding(28591))
  } catch { return $null } finally { if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out -Force -ErrorAction SilentlyContinue } }
}

if (-not (Test-Path -LiteralPath $TechTipRoot)) {
  Write-Host "TechTip-map niet gevonden: $TechTipRoot"
  Write-Host "Synchroniseer eerst de bibliotheek, of geef -TechTipRoot op."
  exit 1
}
$outFile = Join-Path $TechTipRoot "General\Upload\looky-index.json"
$old = @{}
$prev = Read-JsonFile $outFile
if ($prev -and $prev["entries"]) {
  foreach ($e in $prev["entries"]) {
    $old[[string]$e["share"] + "`0" + [string]$e["path"]] = $e
  }
}
$ver = 6
$cfg = Join-Path $PSScriptRoot "..\js\config.js"
if (Test-Path -LiteralPath $cfg) {
  $m = [regex]::Match([IO.File]::ReadAllText($cfg), 'VERSION:\s*(\d+)')
  if ($m.Success) { $ver = [int]$m.Groups[1].Value }
}
$list = New-Object System.Collections.ArrayList
function Add-Tree([string]$root, [string]$share, [string]$source) {
  Get-ChildItem -LiteralPath $root -Recurse -Force -File -ErrorAction SilentlyContinue | ForEach-Object {
    if (Skip-Name $_.Name) { $script:skipped++; return }
    if ($_.Name -eq "looky-index.json") { return }
    $rel = Get-Rel $root $_.FullName
    $item = @{
      share = $share; source = $source; path = $rel; name = $_.Name; ext = (Get-Ext $_.Name)
      size = [int64]$_.Length
      lastModified = [int64]([DateTimeOffset]::new($_.LastWriteTimeUtc).ToUnixTimeMilliseconds())
      full = $_.FullName
    }
    $prevKey = $share + "`0" + $rel
    if ($old.ContainsKey($prevKey)) {
      foreach ($f in @("family", "submodel", "dossier")) {
      if (Has-Key $old[$prevKey] $f) {
      $val = $old[$prevKey][$f]
      if ($val) { $item[$f] = [string]$val }
    }
      }
    }
    [void]$list.Add($item)
  }
}
foreach ($share in @("ESC_Share", "ESA_Share")) {
  $dir = Join-Path $TechTipRoot $share
  if (Test-Path -LiteralPath $dir) { Add-Tree $dir $share "techtip" } else { Write-Host "Overgeslagen, map ontbreekt: $dir" }
}
$egnyteName = "AA- HANDLEIDINGEN - MANUELS"
if (-not (Test-Path -LiteralPath $EgnyteRoot)) {
  Write-Host "Egnyte-map niet gevonden, overgeslagen: $EgnyteRoot"
} elseif ((Split-Path -Leaf $EgnyteRoot) -ne $egnyteName) {
  Write-Host "Egnyte-map heet niet exact '$egnyteName'. Niet gescand: $EgnyteRoot"
} else {
  Add-Tree $EgnyteRoot "egnyte" "egnyte"
}

$pdfs = @($list | Where-Object { $_.ext -eq ".pdf" })
$cachePath = Join-Path $env:LOCALAPPDATA "Looky\toc-cache.json"
$cache = Read-JsonFile $cachePath
$cacheFiles = @{}
if ($cache -and (Has-Key $cache "files") -and $cache["files"]) { $cacheFiles = $cache["files"] }
$newCache = @{}
$exe = $null
$reread = 0
$fromCache = 0
if ($pdfs.Count -gt 0) { $exe = Ensure-PdfToText }
$i = 0
foreach ($item in $pdfs) {
  $i++
  $full = [string]$item.full
  Write-Progress -Activity "Looky inhoudstafel" -Status $item.path -PercentComplete ([int](100 * $i / $pdfs.Count))
  Write-Host ("Inhoudstafel {0}/{1} {2}" -f $i, $pdfs.Count, $item.path)
  $toc = $null
  $cached = $false
  if (Has-Key $cacheFiles $full) {
    $row = $cacheFiles[$full]
    if ([int64]$row["size"] -eq [int64]$item.size -and [int64]$row["mtime"] -eq [int64]$item.lastModified) {
      $toc = [string]$row["toc"]; $fromCache++; $cached = $true
    }
  }
  if (-not $cached) {
    $reread++
    $raw = Read-PdfText $exe $full
    if ($null -eq $raw) {
      Write-Host ("  geen tekst, volgende scan opnieuw: {0}" -f $item.path)
      $toc = ""
    } else {
      $toc = Get-TocText $raw
      $newCache[$full] = @{ size = $item.size; mtime = $item.lastModified; toc = [string]$toc }
    }
  } else {
    $newCache[$full] = @{ size = $item.size; mtime = $item.lastModified; toc = [string]$toc }
  }
  if ($toc) { $item["toc"] = $toc }
}
Write-Progress -Activity "Looky inhoudstafel" -Completed

$entries = New-Object System.Collections.ArrayList
foreach ($item in $list) {
  $pub = @{
    share = $item.share; source = $item.source; path = $item.path; name = $item.name
    ext = $item.ext; size = $item.size; lastModified = $item.lastModified
  }
  foreach ($f in @("family", "submodel", "dossier", "toc")) { if ($item.Contains($f) -and $item[$f]) { $pub[$f] = $item[$f] } }
  [void]$entries.Add($pub)
}
$doc = @{
  app = "looky"; version = $ver; generated = [DateTime]::UtcNow.ToString("o")
  count = $entries.Count; skipped = $script:skipped
  shares = @("ESC_Share", "ESA_Share"); sources = @("techtip", "egnyte"); entries = $entries
}
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outFile) | Out-Null
$json = (New-Serializer).Serialize($doc)
$tmp = $outFile + ".tmp"
[IO.File]::WriteAllText($tmp, $json, $Utf8)
Move-Item -LiteralPath $tmp -Destination $outFile -Force
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $cachePath) | Out-Null
$cacheDoc = @{ version = 1; files = $newCache }
[IO.File]::WriteAllText($cachePath, (New-Serializer).Serialize($cacheDoc), $Utf8)
Write-Host ("Klaar. {0} bestanden, {1} PDF. Inhoudstafel opnieuw gelezen: {2}, uit cache: {3}, overgeslagen: {4}." -f $entries.Count, $pdfs.Count, $reread, $fromCache, $script:skipped)
Write-Host ("Index: " + $outFile)
Write-Host "Laad looky-index.json opnieuw op iPhone (Index laden)."
