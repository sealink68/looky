# Looky scan: builds General\Upload\looky-index.json and, for each PDF, stores
# table-of-contents keywords only (field "toc"). Full text is never indexed.
# Same rules as toc_keywords.py and toc_rules.json, which must sit next to this script.
#
# Works from any folder that contains only scan.ps1 and toc_rules.json:
#   powershell -ExecutionPolicy Bypass -File C:\Users\lustjo\Looky-tools\scan.ps1
# pdftotext.exe is downloaded into .\pdftotext\ next to the script (no install).
# Cache: %LOCALAPPDATA%\Looky\toc-cache.json
# All functions are defined before the scan starts (Windows PowerShell 5.1).
# Index and cache JSON are written by this script (plain strings and numbers only).
# JavaScriptSerializer is not used: on 5.1 it loops on PSObject wrappers.
# The index file is UTF-8 without BOM. A broken toc-cache.json is ignored.
#Requires -Version 5.0
param(
  [string]$TechTipRoot = $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE "dormakaba Group\TechTip - Documenten" } else { "" }),
  [string]$EgnyteRoot = "Z:\Shared\BEBGS\Services\TECHNICAL SUPPORT\AA- HANDLEIDINGEN - MANUELS",
  [switch]$SelfTest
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
function Unwrap-Plain($v) {
  # A one-element array unrolls if it is returned or if .psobject is read, so collections go back untouched.
  if (($v -is [System.Collections.IEnumerable]) -and -not ($v -is [string]) -and -not ($v -is [System.Collections.IDictionary])) { return ,$v }
  $guard = 0
  while ($null -ne $v -and $guard -lt 6) {
    $base = $v.psobject.BaseObject
    if ($null -eq $base -or [object]::ReferenceEquals($base, $v)) { break }
    $notes = @($v.psobject.Properties | Where-Object { $_.MemberType -eq "NoteProperty" })
    if ($notes.Length -gt 0) { break }
    $v = $base
    $guard++
  }
  return $v
}
function ConvertTo-Plain($v) {
  $v = Unwrap-Plain $v
  if ($null -eq $v) { return $null }
  if ($v -is [bool]) { return [bool]$v }
  if ($v -is [string]) { return [string]$v }
  if ($v -is [byte] -or $v -is [int16] -or $v -is [uint16] -or $v -is [int] -or $v -is [uint32] -or $v -is [long] -or $v -is [uint64] -or $v -is [decimal] -or $v -is [double] -or $v -is [single]) {
    return [long]$v
  }
  if ($v -is [System.Collections.IDictionary]) {
    $h = New-Object System.Collections.Hashtable
    foreach ($k in @($v.Keys)) { $h[[string](Unwrap-Plain $k)] = ConvertTo-Plain $v[$k] }
    return ,$h
  }
  # Arrays before .psobject: a one-element array unrolls and would be written as an object.
  if (($v -is [System.Collections.IEnumerable]) -and -not ($v -is [string])) {
    $list = New-Object System.Collections.ArrayList
    foreach ($item in @($v)) { [void]$list.Add((ConvertTo-Plain $item)) }
    return ,$list.ToArray()
  }
  $notes = @($v.psobject.Properties | Where-Object { $_.MemberType -eq "NoteProperty" })
  if ($notes.Length -gt 0) {
    $h = New-Object System.Collections.Hashtable
    foreach ($p in $notes) { $h[[string]$p.Name] = ConvertTo-Plain $p.Value }
    return ,$h
  }
  return [string]$v
}
function Format-JsonString([string]$s) {
  $sb = New-Object System.Text.StringBuilder
  [void]$sb.Append('"')
  foreach ($ch in $s.ToCharArray()) {
    $code = [int]$ch
    if ($code -eq 34) { [void]$sb.Append('\"') }
    elseif ($code -eq 92) { [void]$sb.Append('\\') }
    elseif ($code -eq 8) { [void]$sb.Append('\b') }
    elseif ($code -eq 12) { [void]$sb.Append('\f') }
    elseif ($code -eq 10) { [void]$sb.Append('\n') }
    elseif ($code -eq 13) { [void]$sb.Append('\r') }
    elseif ($code -eq 9) { [void]$sb.Append('\t') }
    elseif ($code -lt 32) { [void]$sb.Append(('\u{0:x4}' -f $code)) }
    else { [void]$sb.Append($ch) }
  }
  [void]$sb.Append('"')
  return $sb.ToString()
}
function Write-JsonValue($v, $sb) {
  $v = ConvertTo-Plain $v
  if ($null -eq $v) { [void]$sb.Append("null"); return }
  if ($v -is [bool]) { if ($v) { [void]$sb.Append("true") } else { [void]$sb.Append("false") }; return }
  if ($v -is [string]) { [void]$sb.Append((Format-JsonString $v)); return }
  if ($v -is [long] -or $v -is [int] -or $v -is [double]) { [void]$sb.Append([string][long]$v); return }
  if ($v -is [System.Collections.IDictionary]) {
    [void]$sb.Append("{")
    $first = $true
    foreach ($k in @($v.Keys)) {
      if (-not $first) { [void]$sb.Append(",") }
      $first = $false
      [void]$sb.Append((Format-JsonString ([string]$k)))
      [void]$sb.Append(":")
      Write-JsonValue $v[$k] $sb
    }
    [void]$sb.Append("}")
    return
  }
  if ($v -is [System.Array] -or $v -is [System.Collections.IList]) {
    [void]$sb.Append("[")
    $first = $true
    foreach ($item in @($v)) {
      if (-not $first) { [void]$sb.Append(",") }
      $first = $false
      Write-JsonValue $item $sb
    }
    [void]$sb.Append("]")
    return
  }
  [void]$sb.Append((Format-JsonString ([string]$v)))
}
function ConvertTo-LookyJson($obj) {
  $sb = New-Object System.Text.StringBuilder
  Write-JsonValue $obj $sb
  return $sb.ToString()
}
function Json-Peek {
  if ($script:jsonPos -ge $script:jsonText.Length) { return [char]0 }
  return $script:jsonText[$script:jsonPos]
}
function Json-Skip {
  while ($script:jsonPos -lt $script:jsonText.Length) {
    $c = $script:jsonText[$script:jsonPos]
    if ($c -eq " " -or $c -eq "`t" -or $c -eq "`n" -or $c -eq "`r") { $script:jsonPos++; continue }
    break
  }
}
function Json-ReadString {
  if ((Json-Peek) -ne '"') { throw "string verwacht" }
  $script:jsonPos++
  $sb = New-Object System.Text.StringBuilder
  while ($script:jsonPos -lt $script:jsonText.Length) {
    $c = $script:jsonText[$script:jsonPos]
    $script:jsonPos++
    if ($c -eq '"') { return $sb.ToString() }
    if ($c -ne '\') { [void]$sb.Append($c); continue }
    if ($script:jsonPos -ge $script:jsonText.Length) { throw "escape afgekapt" }
    $e = $script:jsonText[$script:jsonPos]
    $script:jsonPos++
    if ($e -eq '"') { [void]$sb.Append('"') }
    elseif ($e -eq '\') { [void]$sb.Append('\') }
    elseif ($e -eq '/') { [void]$sb.Append('/') }
    elseif ($e -eq 'b') { [void]$sb.Append([char]8) }
    elseif ($e -eq 'f') { [void]$sb.Append([char]12) }
    elseif ($e -eq 'n') { [void]$sb.Append([char]10) }
    elseif ($e -eq 'r') { [void]$sb.Append([char]13) }
    elseif ($e -eq 't') { [void]$sb.Append([char]9) }
    elseif ($e -eq 'u') {
      if ($script:jsonPos + 4 -gt $script:jsonText.Length) { throw "unicode afgekapt" }
      $hex = $script:jsonText.Substring($script:jsonPos, 4)
      $script:jsonPos += 4
      [void]$sb.Append([char][Convert]::ToInt32($hex, 16))
    } else { [void]$sb.Append($e) }
  }
  throw "string niet afgesloten"
}
function Json-ReadNumber {
  $start = $script:jsonPos
  if ((Json-Peek) -eq '-') { $script:jsonPos++ }
  while ($script:jsonPos -lt $script:jsonText.Length -and [char]::IsDigit($script:jsonText[$script:jsonPos])) { $script:jsonPos++ }
  if ($script:jsonPos -eq $start -or ($script:jsonText[$start] -eq '-' -and $script:jsonPos -eq ($start + 1))) { throw "getal" }
  return [long]$script:jsonText.Substring($start, $script:jsonPos - $start)
}
function Json-ParseObject {
  $script:jsonPos++
  $h = New-Object System.Collections.Hashtable
  Json-Skip
  if ((Json-Peek) -eq '}') { $script:jsonPos++; return ,$h }
  while ($true) {
    Json-Skip
    $key = [string](Json-ReadString)
    Json-Skip
    if ((Json-Peek) -ne ':') { throw "dubbele punt ontbreekt" }
    $script:jsonPos++
    $h[$key] = Json-ParseValue
    Json-Skip
    $c = Json-Peek
    if ($c -eq ',') { $script:jsonPos++; continue }
    if ($c -eq '}') { $script:jsonPos++; break }
    throw "object niet afgesloten"
  }
  return ,$h
}
function Json-ParseArray {
  $script:jsonPos++
  $list = New-Object System.Collections.ArrayList
  Json-Skip
  if ((Json-Peek) -eq ']') { $script:jsonPos++; return ,@() }
  while ($true) {
    [void]$list.Add((Json-ParseValue))
    Json-Skip
    $c = Json-Peek
    if ($c -eq ',') { $script:jsonPos++; continue }
    if ($c -eq ']') { $script:jsonPos++; break }
    throw "array niet afgesloten"
  }
  return ,$list.ToArray()
}
function Json-ParseValue {
  Json-Skip
  $c = Json-Peek
  if ($c -eq '"') { return Json-ReadString }
  if ($c -eq '{') { $obj = Json-ParseObject; return ,$obj }
  if ($c -eq '[') { $arr = Json-ParseArray; return ,$arr }
  if ($c -eq 't') { $script:jsonPos += 4; return $true }
  if ($c -eq 'f') { $script:jsonPos += 5; return $false }
  if ($c -eq 'n') { $script:jsonPos += 4; return $null }
  if ($c -eq '-' -or [char]::IsDigit($c)) { return Json-ReadNumber }
  throw ("onverwacht teken bij " + $script:jsonPos)
}
function ConvertFrom-LookyJson([string]$text) {
  if ([string]::IsNullOrWhiteSpace($text)) { throw "leeg" }
  $script:jsonText = $text
  if ([int]$script:jsonText[0] -eq 0xFEFF) { $script:jsonText = $script:jsonText.Substring(1) }
  $script:jsonPos = 0
  $v = Json-ParseValue
  Json-Skip
  if ($script:jsonPos -lt $script:jsonText.Length) { throw "rest na JSON" }
  return $v
}
function Read-JsonFile([string]$path) {
  if (-not (Test-Path -LiteralPath $path)) { return $null }
  if (-not $script:Utf8) { $script:Utf8 = New-Object System.Text.UTF8Encoding $false }
  try {
    $text = [IO.File]::ReadAllText($path, $script:Utf8)
    $obj = ConvertFrom-LookyJson $text
    if (-not ($obj -is [System.Collections.IDictionary])) { throw "geen object" }
    return $obj
  } catch {
    Write-Host ("JSON genegeerd (ongeldig, wordt opnieuw opgebouwd): {0}" -f $path)
    return $null
  }
}
function Invoke-JsonSelfTest {
  $path = "Handleidingen - Manuels/001 Dormakaba.  ESA-ESC/a.pdf"
  $entry = New-Object System.Management.Automation.PSObject
  $entry | Add-Member -NotePropertyName share -NotePropertyValue ([psobject]"egnyte")
  $entry | Add-Member -NotePropertyName path -NotePropertyValue ([psobject]$path)
  $entry | Add-Member -NotePropertyName size -NotePropertyValue ([psobject]([int64]42))
  $entry | Add-Member -NotePropertyName lastModified -NotePropertyValue ([psobject]([int64]1700000000000))
  $entry | Add-Member -NotePropertyName toc -NotePropertyValue ([psobject]"es-200")
  $entry | Add-Member -NotePropertyName quote -NotePropertyValue ([psobject]"hij zei `"a\b`"")
  $doc = @{ app = [psobject]"looky"; version = [psobject]6; count = [psobject]1; flag = [psobject]$true; entries = @($entry) }
  $json = ConvertTo-LookyJson $doc
  if ($json.IndexOf("Dormakaba.  ESA-ESC") -lt 0) { Write-Error "dubbele spatie weg"; exit 1 }
  $back = ConvertFrom-LookyJson $json
  $entries = $back["entries"]
  if (-not ($entries -is [System.Array]) -or $entries.Length -ne 1) { Write-Error "array uit elkaar gevallen"; exit 1 }
  if ([string]$entries[0]["path"] -ne $path) { Write-Error "pad"; exit 1 }
  if ([long]$entries[0]["size"] -ne 42) { Write-Error "grootte"; exit 1 }
  if ([long]$entries[0]["lastModified"] -ne 1700000000000) { Write-Error "tijd"; exit 1 }
  if ([string]$entries[0]["quote"] -ne "hij zei `"a\b`"") { Write-Error "aanhaling"; exit 1 }
  if ($back["flag"] -ne $true) { Write-Error "bool"; exit 1 }
  $bad = Join-Path ([IO.Path]::GetTempPath()) ("looky-bad-" + [guid]::NewGuid().ToString() + ".json")
  [IO.File]::WriteAllText($bad, "{ dit is geen json", $script:Utf8)
  if ($null -ne (Read-JsonFile $bad)) { Write-Error "ongeldige cache niet genegeerd"; exit 1 }
  Remove-Item -LiteralPath $bad -Force -ErrorAction SilentlyContinue
  Write-Host ("SELFTEST_JSON=" + $json)
  Write-Host "SELFTEST_OK"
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
$script:Utf8 = New-Object System.Text.UTF8Encoding $false
if ($SelfTest) { Invoke-JsonSelfTest; exit 0 }
$RulesPath = Join-Path $PSScriptRoot "toc_rules.json"
$Rules = Get-Content -LiteralPath $RulesPath -Raw -Encoding UTF8 | ConvertFrom-Json
$script:SearchPages = [int]$Rules.searchPages
$script:MaxBytes = [int]$Rules.maxBytes
$script:Headings = @{}
$script:Stop = @{}
foreach ($h in $Rules.headings) { $script:Headings[[string]$h] = $true }
foreach ($w in $Rules.stopwords) { $script:Stop[[string]$w] = $true }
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
$prevEntries = $null
if ($prev -and (Has-Key $prev "entries")) { $prevEntries = $prev["entries"] }
if ($prevEntries -is [System.Collections.IDictionary]) { $prevEntries = @($prevEntries) }
if ($prevEntries) {
  foreach ($e in @($prevEntries)) {
    if (-not ($e -is [System.Collections.IDictionary])) { continue }
    if (-not (Has-Key $e "share") -or -not (Has-Key $e "path")) { continue }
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
if ($cache -and (Has-Key $cache "files") -and ($cache["files"] -is [System.Collections.IDictionary])) { $cacheFiles = $cache["files"] }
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
    if (($row -is [System.Collections.IDictionary]) -and (Has-Key $row "size") -and (Has-Key $row "mtime")) {
      try {
        if ([long](Unwrap-Plain $row["size"]) -eq [long]$item.size -and [long](Unwrap-Plain $row["mtime"]) -eq [long]$item.lastModified) {
          $toc = [string](Unwrap-Plain $row["toc"]); $fromCache++; $cached = $true
        }
      } catch { $cached = $false }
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
      $newCache[[string]$full] = @{ size = [long]$item.size; mtime = [long]$item.lastModified; toc = [string]$toc }
    }
  } else {
    $newCache[[string]$full] = @{ size = [long]$item.size; mtime = [long]$item.lastModified; toc = [string]$toc }
  }
  if ($toc) { $item["toc"] = $toc }
}
Write-Progress -Activity "Looky inhoudstafel" -Completed

$entries = New-Object System.Collections.ArrayList
foreach ($item in $script:list) {
  $pub = @{
    share = [string]$item.share; source = [string]$item.source; path = [string]$item.path; name = [string]$item.name
    ext = [string]$item.ext; size = [long]$item.size; lastModified = [long]$item.lastModified
  }
  foreach ($field in @("family", "submodel", "dossier", "toc")) {
    if ($item.Contains($field) -and $item[$field]) { $pub[$field] = [string](Unwrap-Plain $item[$field]) }
  }
  [void]$entries.Add($pub)
}
$doc = @{
  app = [string]"looky"; version = [int]$ver; generated = [string]([DateTime]::UtcNow.ToString("o"))
  count = [int]$entries.Count; skipped = [int]$script:skipped
  shares = @([string]"ESC_Share", [string]"ESA_Share"); sources = @([string]"techtip", [string]"egnyte"); entries = $entries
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
