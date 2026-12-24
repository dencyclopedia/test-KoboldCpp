# Hands-on verification of Win11Debloat on a real Windows machine (GitHub
# Actions runner). Downloads the official release exactly like the one-liner
# does, walks through the GUI with screenshots, applies Default mode, and
# records what changed: apps, registry values, services, tasks, memory, logs,
# backups and the network hosts it contacted. Output: verify/<VERIFY_OUT>/.
$OutName = if ($env:VERIFY_OUT) { $env:VERIFY_OUT } else { 'results' }
. (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'lib.ps1')
. (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'clean.ps1')
$W = 'C:\W11D'

# ── 1. Machine ───────────────────────────────────────────────────────────
Log 'Machine info'
$os = Get-CimInstance Win32_OperatingSystem
$cv = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$facts.machine = [ordered]@{
  os = $os.Caption; edition = $cv.EditionID; build = "$($cv.CurrentBuild).$($cv.UBR)"; displayVersion = $cv.DisplayVersion
  arch = $env:PROCESSOR_ARCHITECTURE; ramGB = [math]::Round($os.TotalVisibleMemorySize / 1MB, 1); cpus = (Get-CimInstance Win32_Processor | Measure-Object NumberOfLogicalProcessors -Sum).Sum
  psVersion = $PSVersionTable.PSVersion.ToString(); user = "$env:USERDOMAIN\$env:USERNAME"; isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
  session = (Get-Process -Id $PID).SessionId; explorerSessions = @(Get-Process explorer -ErrorAction SilentlyContinue | ForEach-Object { $_.SessionId })
  executionPolicy = (Get-ExecutionPolicy).ToString(); runner = $env:RUNNER_NAME; image = $env:ImageOS; imageVersion = $env:ImageVersion
}
Log ($facts.machine | ConvertTo-Json -Compress)
Set-Screen
Dismiss-Oobe
Clean-Desktop
Set-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize' -Name AppsUseLightTheme -Value 1 -Type DWord -ErrorAction SilentlyContinue

# ── 2. Download chain (what the one-liner fetches) ───────────────────────
Log 'Download chain'
$chain = [ordered]@{}
try {
  $req = [System.Net.HttpWebRequest]::Create('https://debloat.raphi.re/'); $req.AllowAutoRedirect = $false; $req.UserAgent = 'WindowsPowerShell/5.1'
  $resp = $req.GetResponse(); $chain.firstStatus = [int]$resp.StatusCode; $chain.firstLocation = $resp.Headers['Location']; $chain.server = $resp.Headers['Server']; $resp.Close()
} catch [System.Net.WebException] { $r = $_.Exception.Response; if ($r) { $chain.firstStatus = [int]$r.StatusCode; $chain.firstLocation = $r.Headers['Location']; $chain.server = $r.Headers['Server'] } else { $chain.error = "$_" } }
try {
  Invoke-WebRequest 'https://debloat.raphi.re/' -OutFile (Join-Path $out 'Get.ps1.txt') -UseBasicParsing
  $chain.getPs1Sha256 = (Get-FileHash (Join-Path $out 'Get.ps1.txt') -Algorithm SHA256).Hash
  $chain.getPs1Bytes = (Get-Item (Join-Path $out 'Get.ps1.txt')).Length
} catch { $chain.getPs1Error = "$_" }
try {
  $rel = Invoke-RestMethod 'https://api.github.com/repos/Raphire/Win11Debloat/releases/latest' -Headers @{ 'User-Agent' = 'win11debloat.dev-verify' }
  $chain.releaseTag = $rel.tag_name; $chain.zipballUrl = $rel.zipball_url
  Invoke-WebRequest $rel.zipball_url -OutFile "$W.zip" -UseBasicParsing
  $chain.zipSha256 = (Get-FileHash "$W.zip" -Algorithm SHA256).Hash; $chain.zipBytes = (Get-Item "$W.zip").Length
  Expand-Archive "$W.zip" -DestinationPath "$W-x" -Force
  $inner = Get-ChildItem "$W-x" -Directory | Select-Object -First 1
  Move-Item $inner.FullName $W -Force
  $chain.zipTopFolder = $inner.Name
  $chain.files = @(Get-ChildItem $W -Recurse -File).Count
  $chain.ps1Sha256 = (Get-FileHash "$W\Win11Debloat.ps1" -Algorithm SHA256).Hash
  Get-ChildItem $W -Recurse -File | Unblock-File
} catch { $chain.releaseError = "$_" }
$facts.download = $chain
Log ($chain | ConvertTo-Json -Compress)

# ── 3. Before ────────────────────────────────────────────────────────────
$before = Get-SystemSnapshot 'before'
Save 'snapshot-before.json' $before
Shot 'b01-desktop'
Key @(0x5B); Start-Sleep 3; Shot 'b02-start-menu'; Key @(0x1B); Start-Sleep 1

# ── 3b. Dry run: -WhatIf shows every change without making it ──────────
Log 'WhatIf dry run'
$t0 = Get-Date
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$W\Win11Debloat.ps1" -RunDefaults -Silent -WhatIf *> (Join-Path $out 'whatif-rundefaults.txt')
$facts.whatIf = [ordered]@{ seconds = [int]((Get-Date) - $t0).TotalSeconds; lines = @(Get-Content (Join-Path $out 'whatif-rundefaults.txt') | Where-Object { $_ -match '\[WhatIf\]' }).Count }
$whatIfCheck = Get-RegSnapshot
$facts.whatIf.registryUnchanged = (($whatIfCheck | ConvertTo-Json -Depth 5 -Compress) -eq ($before.registry | ConvertTo-Json -Depth 5 -Compress))
Log ($facts.whatIf | ConvertTo-Json -Compress)

# ── 4. GUI tour (no changes applied) ─────────────────────────────────────
function Start-Gui([string[]]$extra = @()) {
  Clean-Desktop
  $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "$W\Win11Debloat.ps1") + $extra
  $p = Start-Process powershell.exe -ArgumentList $argList -PassThru
  $win = FindTopWindow 'Win11Debloat' 40
  if (-not $win -and -not $p.HasExited) {
    # Win11Debloat waits at a console prompt when WinGet is missing or outdated.
    $p.Refresh()
    if ($p.MainWindowHandle -ne 0) {
      [N]::ShowWindow($p.MainWindowHandle, 9) | Out-Null; [N]::SetForegroundWindow($p.MainWindowHandle) | Out-Null; Start-Sleep 1
      if (-not $script:wingetShot) { Shot 'w01-winget-warning' $p.MainWindowHandle; $script:wingetShot = $true }
      Key @(0x0D); Log 'pressed Enter in the Win11Debloat console (prompt before the GUI)'
    }
    $win = FindTopWindow 'Win11Debloat' 300
  }
  Hide-Consoles
  # The GUI runs inside powershell.exe: make sure it is restored, not minimized.
  if ($win) { $hw = [IntPtr]$win.Current.NativeWindowHandle; [N]::ShowWindow($hw, 9) | Out-Null; [N]::SetForegroundWindow($hw) | Out-Null; Start-Sleep 2 }
  else {
    Shot "gui-missing-$($p.Id)"
    $tops = $UIA::RootElement.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition) | ForEach-Object { "$($_.Current.ClassName) | $($_.Current.Name)" }
    $tops | Set-Content (Join-Path $out "gui-missing-windows-$($p.Id).txt")
    Get-Process powershell, pwsh -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Id) | $($_.MainWindowTitle) | exited=$($_.HasExited)" } | Add-Content (Join-Path $out "gui-missing-windows-$($p.Id).txt")
    Log "GUI process exited: $($p.HasExited) code: $(if ($p.HasExited) { $p.ExitCode })"
  }
  Log "GUI started (pid $($p.Id)) window found: $([bool]$win)"
  return @{ proc = $p; win = $win }
}
$gui = Start-Gui
$facts.gui = [ordered]@{ windowFound = [bool]$gui.win }
if ($gui.win) {
  $h = $gui.win.Current.NativeWindowHandle
  $t0 = Get-Date
  # Wait until the app list has loaded (the search box is enabled late on slow machines).
  Start-Sleep 8
  Shot 'g01-home' $h; Dump-Names $gui.win 'names-g01-home.txt'
  # Renamed from 'Custom Setup' in release 2026.12.09.
  if (-not (Press 'Custom Mode' 8)) { Press 'Custom Setup' 8 | Out-Null }; Start-Sleep 6
  Shot 'g02-apps' $h; Dump-Names $gui.win 'names-g02-apps.txt'
  Press 'Only show installed apps' | Out-Null; Start-Sleep 10
  Shot 'g03-apps-installed' $h
  Press 'Only show installed apps' | Out-Null; Start-Sleep 3
  Press 'Next' | Out-Null; Start-Sleep 4
  Shot 'g04-tweaks' $h; Dump-Names $gui.win 'names-g04-tweaks.txt'
  $r = $gui.win.Current.BoundingRectangle
  for ($i = 0; $i -lt 6; $i++) { Wheel ([int]($r.X + $r.Width / 2)) ([int]($r.Y + $r.Height / 2)) -480; Start-Sleep -Milliseconds 300 }
  Start-Sleep 1; Shot 'g04b-tweaks-scrolled' $h
  Press 'Next' | Out-Null; Start-Sleep 4
  Shot 'g05-deployment' $h; Dump-Names $gui.win 'names-g05-deployment.txt'
  Press 'Review selected changes' | Out-Null; Start-Sleep 4
  Shot 'g06-review'
  $rv = FindTopWindow 'Review Changes' 5; if ($rv) { Dump-Names $rv 'names-g06-review.txt' }
  Key @(0x1B); Start-Sleep 2
  Press 'Options' 5 $gui.win | Out-Null; Start-Sleep 2; Shot 'g07-options-menu' $h; Key @(0x1B); Start-Sleep 1
  $facts.gui.tourSeconds = [int]((Get-Date) - $t0).TotalSeconds
  Stop-Process -Id $gui.proc.Id -Force -ErrorAction SilentlyContinue
  Get-Process powershell -ErrorAction SilentlyContinue | Where-Object { $_.Id -ne $PID -and $_.MainWindowTitle -eq 'Win11Debloat' } | Stop-Process -Force -ErrorAction SilentlyContinue
  Start-Sleep 3
}

# ── 5. Apply Default mode through the GUI ────────────────────────────────
Log 'Default mode via GUI'
$gui = Start-Gui
$apply = [ordered]@{ path = 'gui' }
if ($gui.win) {
  $h = $gui.win.Current.NativeWindowHandle
  Start-Sleep 8
  Press 'Default Mode' | Out-Null; Start-Sleep 6
  Shot 'g08-default-mode' $h; Dump-Names $gui.win 'names-g08-default.txt'
  Press 'Review selected changes' | Out-Null; Start-Sleep 4; Shot 'g09-default-review'
  $rv = FindTopWindow 'Review Changes' 5; if ($rv) { Dump-Names $rv 'names-g09-default-review.txt' }
  Key @(0x1B); Start-Sleep 2
  $t0 = Get-Date
  $pressed = Press 'Apply Changes'
  $apply.pressed = $pressed
  Start-Sleep 3; Shot 'g10-applying'
  $doneTexts = @('Changes Applied', 'Your system is ready. Thanks for using Win11Debloat!', 'A reboot is required for these changes to take effect:', 'Changes Applied with Errors', 'Cancelled')
  $done = $null; $mid = $false; $answered = @()
  while (((Get-Date) - $t0).TotalMinutes -lt 25 -and -not $done) {
    # Questions the apply flow can ask: answer like a user who wants to go on.
    $q = FindVisible 'Restore Point Creation Failed' 1
    if ($q -and $answered -notcontains 'restore') { Shot 'g10b-restore-point-failed'; Dump-Names $UIA::RootElement 'names-g10b-dialog.txt'; Press 'Yes' 5 | Out-Null; $answered += 'restore'; $apply.restorePointDialog = 'answered Yes (continue without a restore point)'; Start-Sleep 3; continue }
    foreach ($t in $doneTexts) { if (FindVisible $t 1) { $done = $t; break } }
    if (-not $mid -and ((Get-Date) - $t0).TotalSeconds -gt 12) { Shot 'g11-applying-later'; $mid = $true }
    Start-Sleep 3
  }
  $apply.seconds = [int]((Get-Date) - $t0).TotalSeconds
  $apply.result = $done
  Start-Sleep 2
  Shot 'g12-done'
  $cw = FindTopWindow 'Applying Changes' 3; if (-not $cw) { $cw = $gui.win }
  Dump-Names $UIA::RootElement 'names-g12-done.txt'
  Press 'Close' 5 | Out-Null
  Start-Sleep 5
  Stop-Process -Id $gui.proc.Id -Force -ErrorAction SilentlyContinue
} else {
  Log 'GUI not found; falling back to the CLI'
  $apply.path = 'cli'
  $t0 = Get-Date
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$W\Win11Debloat.ps1" -RunDefaults -Silent *> (Join-Path $out 'cli-rundefaults.txt')
  $apply.seconds = [int]((Get-Date) - $t0).TotalSeconds
}
$facts.apply = $apply
Log ($apply | ConvertTo-Json -Compress)

# ── 6. After ─────────────────────────────────────────────────────────────
Start-Sleep 15
Clean-Desktop
Shot 'a01-desktop'
Key @(0x5B); Start-Sleep 3; Shot 'a02-start-menu'; Key @(0x1B); Start-Sleep 1
Start-Process 'ms-settings:privacy-feedback'; Start-Sleep 8; Shot 'a03-settings-diagnostics'
$sw = FindTopWindow 'Settings' 3; if ($sw) { Dump-Names $sw 'names-a03-settings.txt' }
Get-Process SystemSettings -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Process 'ms-settings:taskbar'; Start-Sleep 6; Shot 'a04-settings-taskbar'
Get-Process SystemSettings -ErrorAction SilentlyContinue | Stop-Process -Force
$after = Get-SystemSnapshot 'after'
Save 'snapshot-after.json' $after

# Diff
$diff = [ordered]@{}
$diff.appxRemovedCurrentUser = @($before.appxCurrentUser | Where-Object { $after.appxCurrentUser -notcontains $_ })
$diff.appxRemovedAllUsers = @($before.appxAllUsers | Where-Object { $after.appxAllUsers -notcontains $_ })
$diff.provisionedRemoved = @($before.provisioned | Where-Object { $after.provisioned -notcontains $_ })
$diff.servicesNoLongerAuto = @($before.servicesAuto | Where-Object { $after.servicesAuto -notcontains $_ })
$diff.tasksNewlyDisabled = @($after.tasksDisabled | Where-Object { $before.tasksDisabled -notcontains $_ })
$diff.processesBefore = $before.processes; $diff.processesAfter = $after.processes
$diff.memoryBeforeMB = $before.memory.medianMB; $diff.memoryAfterMB = $after.memory.medianMB
$diff.windowsAppsMBBefore = $before.windowsApps; $diff.windowsAppsMBAfter = $after.windowsApps
$changed = [ordered]@{}
foreach ($k in $after.registry.Keys) {
  $b = $before.registry[$k] | ConvertTo-Json -Compress; $a = $after.registry[$k] | ConvertTo-Json -Compress
  if ($a -ne $b) { $changed[$k] = [ordered]@{ before = $before.registry[$k]; after = $after.registry[$k] } }
}
$diff.registryChanged = $changed
$diff.registryChangedCount = $changed.Count
Save 'diff.json' $diff
Log "diff: $($changed.Count) registry values changed, $($diff.appxRemovedAllUsers.Count) packages removed (all users)"

# ── 7. Files Win11Debloat wrote ──────────────────────────────────────────
$files = Join-Path $out 'files'; New-Item -ItemType Directory -Force -Path $files | Out-Null
# Release 2026.10.30 and later keep logs, backups and settings in %LOCALAPPDATA%\Win11Debloat; older releases kept them next to the script.
$UD = Join-Path $env:LOCALAPPDATA 'Win11Debloat'
foreach ($d in 'Logs', 'Backups') {
  $srcDir = @("$UD\$d", "$W\$d") | Where-Object { Test-Path $_ } | Select-Object -First 1
  if ($srcDir) { Copy-Item $srcDir (Join-Path $files $d) -Recurse -Force }
}
foreach ($f in "$W\Config\LastUsedSettings.json", "$UD\LastUsedSettings.json", "$UD\Preferences.json") { if (Test-Path $f) { Copy-Item $f $files -Force } }
$facts.userDataFiles = @(Get-ChildItem $UD -Recurse -File -ErrorAction SilentlyContinue | ForEach-Object { "$($_.FullName.Replace($UD, '%LOCALAPPDATA%\Win11Debloat')) ($($_.Length) bytes)" })
$facts.writtenFiles = @(Get-ChildItem $W -Recurse -File | Where-Object { $_.LastWriteTime -gt (Get-Date).AddHours(-2) -and $_.FullName -notmatch '\\(Regfiles|Scripts|Schemas|Assets)\\' } | ForEach-Object { "$($_.FullName.Replace($W, 'Win11Debloat')) ($($_.Length) bytes)" })
try { $facts.restorePoints = @(Get-ComputerRestorePoint -ErrorAction Stop | ForEach-Object { "$($_.SequenceNumber) $($_.Description)" }) } catch { $facts.restorePoints = "unavailable: $($_.Exception.Message)" }

# ── 8. Command-line menu ─────────────────────────────────────────────────
Log 'CLI menu'
$p = Start-Process powershell.exe -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "$W\Win11Debloat.ps1", '-CLI') -PassThru
Start-Sleep 14
[N]::ShowWindow($p.MainWindowHandle, 3) | Out-Null; [N]::SetForegroundWindow($p.MainWindowHandle) | Out-Null; Start-Sleep 2
Shot 'c01-cli-menu' $p.MainWindowHandle
Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue

# ── 9. The official one-liner, and the hosts it contacts ─────────────────
Log 'One-liner'
Clear-DnsClientCache
$t0 = Get-Date
$ol = Start-Process powershell.exe -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', '& ([scriptblock]::Create((irm "https://debloat.raphi.re/"))) -Silent -ShowKnownFileExt -SkipRegistryBackup') -PassThru
Start-Sleep 12
[N]::ShowWindow($ol.MainWindowHandle, 3) | Out-Null; [N]::SetForegroundWindow($ol.MainWindowHandle) | Out-Null; Start-Sleep 1
Shot 'l01-oneliner' $ol.MainWindowHandle
$ol | Wait-Process -Timeout 300 -ErrorAction SilentlyContinue
$facts.oneLiner = [ordered]@{
  seconds = [int]((Get-Date) - $t0).TotalSeconds; exited = $ol.HasExited
  dns = @(Get-DnsClientCache -ErrorAction SilentlyContinue | Where-Object { $_.Type -in 1, 5, 28 } | ForEach-Object { $_.Entry } | Select-Object -Unique | Sort-Object)
  tempFolder = @(Get-ChildItem "$env:TEMP\Win11Debloat" -ErrorAction SilentlyContinue | ForEach-Object { $_.Name })
  localAppDataFolder = @(Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Win11Debloat') -ErrorAction SilentlyContinue | ForEach-Object { $_.Name })
}
Log ($facts.oneLiner | ConvertTo-Json -Compress)

Save 'facts.json' $facts
Log 'done'
