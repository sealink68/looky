# Looky scan: builds General\Upload\looky-index.json and, for each PDF, stores
# table-of-contents keywords only (field "toc"). Full text is never indexed.
# Same rules as toc_keywords.py and toc_rules.json, which must sit next to this script.
#
# Works from any folder that contains only scan.ps1 and toc_rules.json:
#   powershell -ExecutionPolicy Bypass -File C:\Users\lustjo\Looky-tools\scan.ps1
# pdftotext.exe is downloaded into .\pdftotext\ next to the script (no install).
# Cache: %LOCALAPPDATA%\Looky\toc-cache.json
# All functions are defined before the scan starts (Windows PowerShell 5.1).
#Requires -Version 5.0
param(
  [string]$TechTipRoot = $(Join-Path $env:USERPROFILE "dormakaba Group\TechTip - Documenten"),
  [string]$EgnyteRoot = "Z:\Shared\BEBGS\Services\TECHNICAL SUPPORT\AA- HANDLEIDINGEN - MANUELS"
)

function Join-Under([string]$root, [string[]]$parts) {
  $p = $root
  foreach ($part in $parts) { $p = Join-Path $p $part }
  return $p
}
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
  $line = $script:LeadRe.Replace($line, " ")
  $line = $script:TrailRe.Replace($line, "")
  $line = $script:CleanRe.Replace((Fold $line), " ")
  return $script:SpaceRe.Replace($line, " ").Trim()
}
function Test-TocPage([string]$text) {
  foreach ($line in ($text -split "`n")) { if ($script:Headings.ContainsKey((Clean-Line $line))) { return $true } }
  return $false
}
function Test-Continues([string]$text) {
  if (Test-TocPage $text) { return $true }
  $hits = 0
  foreach ($line in ($text -split "`n")) {
    if (-not $line.Trim()) { continue }
    if ($script:LeadRe.IsMatch($line) -or $line -match '\d{1,4}\s*$') { $hits++ }
  }
  return $hits -ge 2
}
function Get-Keywords([string]$text) {
  $text = $script:LeadRe.Replace($text, " ")
  $seen = @{}
  $out = New-Object System.Collections.Generic.List[string]
  $size = 0
  foreach ($m in $script:TokenRe.Matches($text)) {
    $raw = $m.Value
    if ($script:PageNumRe.IsMatch($raw)) { continue }
    $folded = Fold $raw
    if (-not $folded -or $script:Stop.ContainsKey($folded) -or $seen.ContainsKey($folded)) { continue }
    if ($folded.Length -lt 3 -and $raw -notmatch '\d') { continue }
    $extra = $script:Utf8.GetByteCount($folded) + $(if ($out.Count) { 1 } else { 0 })
    if ($size + $extra -gt $script:MaxBytes) { break }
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
  $limit = [Math]::Min($parts.Count, $script:SearchPages)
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
function Skip-Name([string]$name) {
  return [string]::IsNullOrEmpty($name) -or $script:SkipRe.IsMatch($name)
}
function Get-Ext([string]$name) {
  $m = [regex]::Match($name, '(\.[^./\\]+)$')
  if ($m.Success) { return $m.Groups[1].Value.ToLower() }
  return ""
}
function Get-Rel([string]$root, [string]$full) {
  $sep = [IO.Path]::DirectorySeparatorChar
  $r = [IO.Path]::GetFullPath($root).TrimEnd('\', '/')
  $p = [IO.Path]::GetFullPath($full)
  if ($p.StartsWith($r + $sep, [StringComparison]::OrdinalIgnoreCase)) { $p = $p.Substring($r.Length + 1) }
  return ($p -replace '\\', '/')
}
function New-JsSer {
  Add-Type -AssemblyName System.Web.Extensions
  $ser = New-Object System.Web.Script.Serialization.JavaScriptSerializer
  $ser.MaxJsonLength = 67108864
  return $ser
}
function ConvertTo-LookyJson($obj) {
  if ($PSVersionTable.PSVersion.Major -ge 6) {
    return (ConvertTo-Json -InputObject $obj -Depth 8 -Compress)
  }
  return (New-JsSer).Serialize($obj)
}
function Read-JsonFile([string]$path) {
  if (-not (Test-Path -LiteralPath $path)) { return $null }
  $text = [IO.File]::ReadAllText($path, $script:Utf8)
  if ($PSVersionTable.PSVersion.Major -ge 6) { return ($text | ConvertFrom-Json -AsHashtable) }
  return (New-JsSer).DeserializeObject($text)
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
  $zip = Join-Path ([IO.Path]::GetTempPath()) "xpdf-tools-win-4.06.zip"
  $unpack = Join-Path ([IO.Path]::GetTempPath()) "xpdf-tools-win-4.06-unpack"
  try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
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
function Quote-Arg([string]$s) {
  if ($s -match '[\s"]') { return '"' + ($s -replace '"', '\"') + '"' }
  return $s
}
function Read-PdfText([string]$exe, [string]$pdf) {
  $out = Join-Path ([IO.Path]::GetTempPath()) ("looky-toc-" + [guid]::NewGuid().ToString() + ".txt")
  $argList = @("-f", "1", "-l", [string]($script:SearchPages + 1), "-enc", "Latin1", "-q", "-eol", "unix", $pdf, $out)
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = $exe
  $psi.Arguments = (($argList | ForEach-Object { Quote-Arg $_ }) -join " ")
  $psi.UseShellExecute = $false
  $psi.CreateNoWindow = $true
  try {
    $proc = [Diagnostics.Process]::Start($psi)
    if (-not $proc.WaitForExit(45000)) { try { $proc.Kill() } catch {}; return $null }
    if ($proc.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $out)) { return $null }
    return [IO.File]::ReadAllText($out, [Text.Encoding]::GetEncoding(28591))
  } catch { return $null } finally {
    if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out -Force -ErrorAction SilentlyContinue }
  }
}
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
    if ($script:old.ContainsKey($prevKey)) {
      foreach ($field in @("family", "submodel", "dossier")) {
        if (Has-Key $script:old[$prevKey] $field) {
          $val = $script:old[$prevKey][$field]
          if ($val) { $item[$field] = [string]$val }
        }
      }
    }
    [void]$script:list.Add($item)
  }
}

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$RulesPath = Join-Path $PSScriptRoot "toc_rules.json"
$Rules = Get-Content -LiteralPath $RulesPath -Raw -Encoding UTF8 | ConvertFrom-Json
$script:SearchPages = [int]$Rules.searchPages
$script:MaxBytes = [int]$Rules.maxBytes
$script:Headings = @{}
$script:Stop = @{}
foreach ($h in $Rules.headings) { $script:Headings[[string]$h] = $true }
foreach ($w in $Rules.stopwords) { $script:Stop[[string]$w] = $true }
$script:Utf8 = New-Object System.Text.UTF8Encoding $false
$script:LeadRe = [regex]'(?:\s*[.\u00b7…]{2,}\s*)+'
$script:TrailRe = [regex]'\s+\d{1,4}\s*$'
$script:CleanRe = [regex]'[^a-z0-9 ]+'
$script:SpaceRe = [regex]'\s+'
$script:TokenRe = [regex]'[0-9A-Za-zÀ-ÖØ-öø-ÿ]+(?:[-_/][0-9A-Za-zÀ-ÖØ-öø-ÿ]+)*'
$script:PageNumRe = [regex]'^\d{1,4}$'
$script:SkipRe = New-Object System.Text.RegularExpressions.Regex '^(?:~\$|\.|desktop\.ini$|thumbs\.db$)|(?:\.tmp(?:\.drivedownload|\.driveupload)?$)', 'IgnoreCase'
$script:skipped = 0
$script:list = New-Object System.Collections.ArrayList
$script:old = @{}

if (-not (Test-Path -LiteralPath $TechTipRoot)) {
  Write-Host "TechTip-map niet gevonden: $TechTipRoot"
  Write-Host "Synchroniseer eerst de bibliotheek, of geef -TechTipRoot op."
  exit 1
}
$outFile = Join-Under $TechTipRoot @("General", "Upload", "looky-index.json")
$prev = Read-JsonFile $outFile
if ($prev -and $prev["entries"]) {
  foreach ($e in $prev["entries"]) {
    $script:old[[string]$e["share"] + "`0" + [string]$e["path"]] = $e
  }
}
$ver = 6
$cfg = Join-Under (Split-Path -Parent $PSScriptRoot) @("js", "config.js")
if (Test-Path -LiteralPath $cfg) {
  $m = [regex]::Match([IO.File]::ReadAllText($cfg), 'VERSION:\s*(\d+)')
  if ($m.Success) { $ver = [int]$m.Groups[1].Value }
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

$pdfs = @($script:list | Where-Object { $_.ext -eq ".pdf" })
$localApp = $env:LOCALAPPDATA
if (-not $localApp) { $localApp = [IO.Path]::GetTempPath() }
$cachePath = Join-Under $localApp @("Looky", "toc-cache.json")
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
  Write-Progress -Activity "Looky inhoudstafel" -Status $item.path -PercentComplete ([int](100 * $i / [Math]::Max(1, $pdfs.Count)))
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
foreach ($item in $script:list) {
  $pub = @{
    share = $item.share; source = $item.source; path = $item.path; name = $item.name
    ext = $item.ext; size = $item.size; lastModified = $item.lastModified
  }
  foreach ($field in @("family", "submodel", "dossier", "toc")) {
    if ($item.Contains($field) -and $item[$field]) { $pub[$field] = $item[$field] }
  }
  [void]$entries.Add($pub)
}
$doc = @{
  app = "looky"; version = $ver; generated = [DateTime]::UtcNow.ToString("o")
  count = $entries.Count; skipped = $script:skipped
  shares = @("ESC_Share", "ESA_Share"); sources = @("techtip", "egnyte"); entries = $entries
}
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outFile) | Out-Null
$json = ConvertTo-LookyJson $doc
$tmp = $outFile + ".tmp"
[IO.File]::WriteAllText($tmp, $json, $script:Utf8)
Move-Item -LiteralPath $tmp -Destination $outFile -Force
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $cachePath) | Out-Null
[IO.File]::WriteAllText($cachePath, (ConvertTo-LookyJson @{ version = 1; files = $newCache }), $script:Utf8)
Write-Host ("Klaar. {0} bestanden, {1} PDF. Inhoudstafel opnieuw gelezen: {2}, uit cache: {3}, overgeslagen: {4}." -f $entries.Count, $pdfs.Count, $reread, $fromCache, $script:skipped)
Write-Host ("Index: " + $outFile)
Write-Host "Laad looky-index.json opnieuw op iPhone (Index laden)."
