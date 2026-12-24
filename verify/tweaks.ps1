# Per-tweak verification on a real Windows machine (GitHub Actions runner).
# Applies every Win11Debloat tweak on its own with the official release, and
# records exactly what each one changed: registry values (from its own .reg
# file and its undo file), service start types, scheduled tasks and app
# packages, plus the script's own output and timing. Then it imports the
# tweak's undo file and records whether each value went back to how it was.
# Visible tweaks also get a screenshot. Output: verify/<VERIFY_OUT>/.
$OutName = if ($env:VERIFY_OUT) { $env:VERIFY_OUT } else { 'tweaks' }
. (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'lib.ps1')
$W = 'C:\W11D'
$HIVES = @{ HKLM = 'HKEY_LOCAL_MACHINE'; HKCU = 'HKEY_CURRENT_USER'; HKU = 'HKEY_USERS'; HKCR = 'HKEY_CLASSES_ROOT' }

# ── machine and release ─────────────────────────────────────────────────
$os = Get-CimInstance Win32_OperatingSystem
$cv = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$facts.machine = [ordered]@{
  os = $os.Caption; edition = $cv.EditionID; build = "$($cv.CurrentBuild).$($cv.UBR)"; displayVersion = $cv.DisplayVersion
  arch = $env:PROCESSOR_ARCHITECTURE; psVersion = $PSVersionTable.PSVersion.ToString(); image = $env:ImageOS; imageVersion = $env:ImageVersion
}
Log ($facts.machine | ConvertTo-Json -Compress)
Set-Screen
Dismiss-Oobe
Hide-Consoles
Set-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize' -Name AppsUseLightTheme -Value 1 -Type DWord -ErrorAction SilentlyContinue

$rel = Invoke-RestMethod 'https://api.github.com/repos/Raphire/Win11Debloat/releases/latest' -Headers @{ 'User-Agent' = 'win11debloat.dev-verify' }
Invoke-WebRequest $rel.zipball_url -OutFile "$W.zip" -UseBasicParsing
Expand-Archive "$W.zip" -DestinationPath "$W-x" -Force
Move-Item (Get-ChildItem "$W-x" -Directory | Select-Object -First 1).FullName $W -Force
Get-ChildItem $W -Recurse -File | Unblock-File
$facts.release = [ordered]@{ tag = $rel.tag_name; ps1Sha256 = (Get-FileHash "$W\Win11Debloat.ps1" -Algorithm SHA256).Hash }
Log "release $($rel.tag_name)"

# ── helpers ─────────────────────────────────────────────────────────────
$features = (Get-Content (Join-Path $repo 'src/data/features.json') -Raw | ConvertFrom-Json).features
$skip = @('EnableWindowsSandbox', 'EnableWindowsSubsystemForLinux')   # optional features: need a reboot
$tweaks = @($features | Where-Object { $_.categoryId -and $skip -notcontains $_.id })

function Read-Ops($f) {
  $vals = [ordered]@{}
  foreach ($set in @($f.reg, $f.undo)) {
    if (-not $set) { continue }
    foreach ($op in $set.ops) {
      if ($op.delete) { $id = "$($op.key)\*"; if (-not $vals.Contains($id)) { $vals[$id] = @{ key = (Test-Path -LiteralPath "Registry::$($op.key)") } }; continue }
      foreach ($v in $op.values) { $id = "$($op.key)\$($v.name)"; if (-not $vals.Contains($id)) { $vals[$id] = Read-RegValue $op.hive $op.path $v.name } }
    }
  }
  return $vals
}
function Get-State {
  $s = @{}
  $s.svc = @{}; Get-Service -ErrorAction SilentlyContinue | ForEach-Object { $s.svc[$_.Name] = "$($_.StartType)" }
  $s.tasks = @{}; Get-ScheduledTask -ErrorAction SilentlyContinue | ForEach-Object { $s.tasks[$_.TaskPath + $_.TaskName] = "$($_.State)" }
  $s.appx = @(Get-AppxPackage -AllUsers -ErrorAction SilentlyContinue | ForEach-Object { $_.Name } | Sort-Object -Unique)
  return $s
}
function Compare-Map($a, $b) {
  $d = [ordered]@{}
  foreach ($k in $b.Keys) { if ($a[$k] -ne $b[$k]) { $d[$k] = @{ before = $a[$k]; after = $b[$k] } } }
  return $d
}
function Same($x, $y) { ($x | ConvertTo-Json -Compress -Depth 4) -eq ($y | ConvertTo-Json -Compress -Depth 4) }
function Close-Explorers { try { (New-Object -ComObject Shell.Application).Windows() | ForEach-Object { $_.Quit() } } catch { } }
function Visual-Shot($name, $cat) {
  Start-Sleep 4; Hide-Consoles
  switch ($cat) {
    'StartMenuSearch' { Key @(0x5B); Start-Sleep 3; Shot $name; Key @(0x1B); Start-Sleep 1 }
    'FileExplorer' { Start-Process explorer.exe 'C:\Users'; Start-Sleep 4; Shot $name; Close-Explorers; Start-Sleep 1 }
    default { Shot $name }
  }
}
$visualCats = @('Taskbar', 'StartMenuSearch', 'FileExplorer', 'Appearance')
New-Item -ItemType Directory -Force -Path (Join-Path $out 'output') | Out-Null

# Baseline screenshots, one per kind of view.
foreach ($c in @('Taskbar', 'StartMenuSearch', 'FileExplorer')) { Visual-Shot "base-$c" $c }

# ── one tweak at a time ─────────────────────────────────────────────────
$results = [ordered]@{}
$i = 0
foreach ($f in $tweaks) {
  $i++
  Log "[$i/$($tweaks.Count)] $($f.id)"
  $r = [ordered]@{ category = $f.categoryId }
  $regBefore = Read-Ops $f
  $stBefore = Get-State
  $visual = $visualCats -contains $f.categoryId
  $psArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "$W\Win11Debloat.ps1", "-$($f.id)", '-Silent', '-SkipRegistryBackup')
  if (-not $visual) { $psArgs += '-SkipExplorerRestart' }
  $t0 = Get-Date
  $txt = & powershell.exe @psArgs 2>&1 | ForEach-Object { "$_" }
  $r.seconds = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
  $txt | Set-Content -Path (Join-Path $out "output\$($f.id).txt") -Encoding UTF8
  $r.output = @($txt | Where-Object { $_ -match '^\s*>|\b(error|failed|skipp|not supported|unable|warning)\b' -and $_ -notmatch 'Please check above for any errors' } | ForEach-Object { $_.Trim() } | Select-Object -First 25)
  $regAfter = Read-Ops $f
  $stAfter = Get-State
  $r.registry = [ordered]@{}
  foreach ($k in $regAfter.Keys) { if (-not (Same $regBefore[$k] $regAfter[$k])) { $r.registry[$k] = @{ before = $regBefore[$k]; after = $regAfter[$k] } } }
  $r.regFileValues = @($regAfter.Keys).Count
  $r.services = Compare-Map $stBefore.svc $stAfter.svc
  $r.tasks = Compare-Map $stBefore.tasks $stAfter.tasks
  $r.appxRemoved = @($stBefore.appx | Where-Object { $stAfter.appx -notcontains $_ })
  $r.appxAdded = @($stAfter.appx | Where-Object { $stBefore.appx -notcontains $_ })
  if ($visual) { Visual-Shot "t-$($f.id)" $f.categoryId }

  # Undo: import the tweak's own undo file, as the project's docs describe.
  if ($f.undo) {
    $undoFile = Join-Path $W $f.undo.file
    $p = Start-Process reg.exe -ArgumentList @('import', "`"$undoFile`"") -Wait -PassThru -WindowStyle Hidden
    $regUndo = Read-Ops $f
    $back = 0; $notBack = [ordered]@{}
    foreach ($k in $r.registry.Keys) {
      if (Same $regBefore[$k] $regUndo[$k]) { $back++ } else { $notBack[$k] = @{ before = $regBefore[$k]; afterUndo = $regUndo[$k] } }
    }
    $r.undo = [ordered]@{ file = $f.undo.file; exitCode = $p.ExitCode; restored = $back; notRestored = $notBack }
    if ($visual) { Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue; Start-Sleep 5; if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer.exe }; Start-Sleep 3; Close-Explorers }
  }
  $results[$f.id] = $r
  Log ("  {0}s, {1} registry values changed, {2} services, {3} tasks, {4} packages removed{5}" -f $r.seconds, $r.registry.Count, $r.services.Count, $r.tasks.Count, $r.appxRemoved.Count, $(if ($r.undo) { ", undo restored $($r.undo.restored)/$($r.registry.Count)" } else { '' }))
  Save 'tweaks.json' ([ordered]@{ machine = $facts.machine; release = $facts.release; skipped = $skip; results = $results })
}
# 2026.10.30 and later write logs to %LOCALAPPDATA%\Win11Debloat\Logs; older releases to a Logs folder next to the script.
$logSrc = @((Join-Path $env:LOCALAPPDATA 'Win11Debloat\Logs'), "$W\Logs") | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($logSrc) { Copy-Item $logSrc (Join-Path $out 'Logs') -Recurse -ErrorAction SilentlyContinue }
Log 'done'
