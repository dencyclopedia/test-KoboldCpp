# What the telemetry tweak changes for security, measured on a real Windows
# machine (GitHub Actions runner). Reads Defender, services, scheduled tasks,
# firewall, UAC and Windows Update before the tweak, after it, and after its
# undo file, with screenshots of each state. Also asks Defender to scan the
# harmless EICAR test file in each state. Output: verify/<VERIFY_OUT>/.
$OutName = if ($env:VERIFY_OUT) { $env:VERIFY_OUT } else { 'security' }
. (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'lib.ps1')
. (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'clean.ps1')
$W = 'C:\W11D'

$os = Get-CimInstance Win32_OperatingSystem
$cv = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$facts.machine = [ordered]@{
  os = $os.Caption; edition = $cv.EditionID; build = "$($cv.CurrentBuild).$($cv.UBR)"; displayVersion = $cv.DisplayVersion
  arch = $env:PROCESSOR_ARCHITECTURE; psVersion = $PSVersionTable.PSVersion.ToString(); image = $env:ImageOS; imageVersion = $env:ImageVersion
}
Log ($facts.machine | ConvertTo-Json -Compress)
Set-Screen; Dismiss-Oobe; Clean-Desktop
Set-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize' -Name AppsUseLightTheme -Value 1 -Type DWord -ErrorAction SilentlyContinue

$rel = Invoke-RestMethod 'https://api.github.com/repos/Raphire/Win11Debloat/releases/latest' -Headers @{ 'User-Agent' = 'win11debloat.dev-verify' }
Invoke-WebRequest $rel.zipball_url -OutFile "$W.zip" -UseBasicParsing
Expand-Archive "$W.zip" -DestinationPath "$W-x" -Force
Move-Item (Get-ChildItem "$W-x" -Directory | Select-Object -First 1).FullName $W -Force
Get-ChildItem $W -Recurse -File | Unblock-File
$facts.download = [ordered]@{ releaseTag = $rel.tag_name; ps1Sha256 = (Get-FileHash "$W\Win11Debloat.ps1" -Algorithm SHA256).Hash }
$facts.release = [ordered]@{ tag = $rel.tag_name }
Log "release $($rel.tag_name)"

# The industry-standard harmless antivirus test file (eicar.org).
$eicar = 'X5O!P%@AP[4\PZX54(P^)7CC)7}' + '$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*'

# MpCmdRun with a time limit: a hung scan must not hang the whole run.
function Invoke-MpCmd([string]$mpArgs, [int]$seconds = 120) {
  $f = Join-Path $env:TEMP ("mp" + [guid]::NewGuid().ToString('n') + '.txt')
  $p = Start-Process $mpc -ArgumentList $mpArgs -PassThru -WindowStyle Hidden -RedirectStandardOutput $f; $null = $p.Handle
  if (-not $p.WaitForExit($seconds * 1000)) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue; Log "MpCmdRun $mpArgs stopped after $seconds s"; return [ordered]@{ exitCode = "stopped after $seconds s"; output = @(Get-Content $f -ErrorAction SilentlyContinue | Where-Object { $_.Trim() }) } }
  $p.WaitForExit(); return [ordered]@{ exitCode = $p.ExitCode; output = @(Get-Content $f | Where-Object { $_.Trim() }) }
}
$mpc = @(Get-ChildItem "$env:ProgramData\Microsoft\Windows Defender\Platform\*\MpCmdRun.exe" -ErrorAction SilentlyContinue | ForEach-Object FullName) + @("$env:ProgramFiles\Windows Defender\MpCmdRun.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1

function Read-Security {
  $s = [ordered]@{}
  try { $m = Get-MpPreference -ErrorAction Stop; $s.defenderPreference = [ordered]@{ SubmitSamplesConsent = "$($m.SubmitSamplesConsent)"; MAPSReporting = "$($m.MAPSReporting)"; DisableRealtimeMonitoring = "$($m.DisableRealtimeMonitoring)"; DisableBehaviorMonitoring = "$($m.DisableBehaviorMonitoring)"; ExclusionPath = @($m.ExclusionPath); PUAProtection = "$($m.PUAProtection)" } } catch { $s.defenderPreference = "error: $_" }
  try { $c = Get-MpComputerStatus -ErrorAction Stop; $s.defenderStatus = [ordered]@{ AMServiceEnabled = $c.AMServiceEnabled; AntivirusEnabled = $c.AntivirusEnabled; RealTimeProtectionEnabled = $c.RealTimeProtectionEnabled; AMRunningMode = "$($c.AMRunningMode)"; SignatureVersion = $c.AntivirusSignatureVersion; IsTamperProtected = $c.IsTamperProtected } } catch { $s.defenderStatus = "error: $_" }
  $s.defenderPolicy = [ordered]@{}
  foreach ($n in 'SubmitSamplesConsent', 'SpynetReporting') { $s.defenderPolicy[$n] = Read-RegValue 'HKLM' 'SOFTWARE\Policies\Microsoft\Windows Defender\Spynet' $n }
  $s.services = [ordered]@{}
  foreach ($n in 'DiagTrack', 'WerSvc', 'WSAIFabricSvc', 'WinDefend', 'mpssvc', 'wuauserv', 'SecurityHealthService') {
    $v = Get-Service $n -ErrorAction SilentlyContinue
    $s.services[$n] = if ($v) { [ordered]@{ display = $v.DisplayName; status = "$($v.Status)"; startType = "$($v.StartType)"; registryStart = (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\$n" -ErrorAction SilentlyContinue).Start } } else { 'not present' }
  }
  try { $s.firewall = [ordered]@{}; Get-NetFirewallProfile -ErrorAction Stop | ForEach-Object { $s.firewall[$_.Name] = "$($_.Enabled)" } } catch { $s.firewall = "error: $_" }
  $s.uac = (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System' -ErrorAction SilentlyContinue).EnableLUA
  $s.tasks = [ordered]@{}; Get-ScheduledTask -ErrorAction SilentlyContinue | ForEach-Object { $s.tasks[$_.TaskPath + $_.TaskName] = "$($_.State)" }
  # Does Defender still recognise the test file?
  $d = 'C:\scan-test'; New-Item -ItemType Directory -Force $d | Out-Null; $t = "$d\eicar.txt"
  try { [IO.File]::WriteAllText($t, $eicar) } catch { }
  Start-Sleep 3
  $e = [ordered]@{ fileStillThere = (Test-Path $t) }
  if ($mpc) { $x = Invoke-MpCmd "-Scan -ScanType 3 -File $d -DisableRemediation"; $e.exitCode = $x.exitCode; $e.output = $x.output }
  Remove-Item -Recurse -Force $d -ErrorAction SilentlyContinue
  $s.testFile = $e
  return $s
}

# A console window with the same readings, for a person to look at.
$show = Join-Path $env:TEMP 'readings.ps1'
@'
$host.UI.RawUI.WindowTitle = 'Security readings'
$m = Get-MpPreference; $c = Get-MpComputerStatus
Write-Host "`n  $env:PHASE" -ForegroundColor Cyan
Write-Host "  $((Get-CimInstance Win32_OperatingSystem).Caption)  build $([Environment]::OSVersion.Version.Build)`n"
[pscustomobject]@{ SubmitSamplesConsent = $m.SubmitSamplesConsent; MAPSReporting = $m.MAPSReporting; AntivirusEnabled = $c.AntivirusEnabled; RealTimeProtection = $c.RealTimeProtectionEnabled } | Format-List | Out-String | ForEach-Object { $_.Trim() } | Write-Host
Write-Host ''
Get-Service DiagTrack, WerSvc, WinDefend, mpssvc, wuauserv | Select-Object Name, Status, StartType, @{n='Registry Start';e={(Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\$($_.Name)").Start}} | Format-Table -AutoSize | Out-String | ForEach-Object { $_.Trim() } | Write-Host
Start-Sleep 60
'@ | Set-Content $show -Encoding UTF8

function Shoot($p, $phase) {
  Clean-Desktop
  $env:PHASE = $phase
  $c = Start-Process conhost.exe -ArgumentList "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$show`"" -PassThru
  $win = FindTopWindow 'Security readings' 25; Start-Sleep 7
  if ($win) { $h = $win.Current.NativeWindowHandle; [N]::SetForegroundWindow($h) | Out-Null; Start-Sleep 1; Shot "$p-readings" $h } else { Log 'readings window not found'; Shot "$p-readings" }
  Stop-Process -Id $c.Id -Force -ErrorAction SilentlyContinue

  Clean-Desktop
  Start-Process 'windowsdefender://threatsettings'; Start-Sleep 12
  $sw = FindTopWindow 'Windows Security' 10
  if ($sw) {
    Dump-Names $sw "names-$p-defender.txt"
    foreach ($n in 'Submit a sample manually', 'Automatic sample submission') {
      $el = FindName $n 4 $sw
      if ($el) { try { $el.GetCurrentPattern([System.Windows.Automation.ScrollItemPattern]::Pattern).ScrollIntoView() } catch { Log "scroll '$n': $_" } }
    }
    Start-Sleep 2; Shot "$p-defender" $sw.Current.NativeWindowHandle
  } else { Log 'Windows Security window not found'; Shot "$p-defender" }
  Get-Process SecHealthUI, ApplicationFrameHost -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

  Clean-Desktop
  $mmc = Start-Process mmc.exe -ArgumentList 'services.msc' -PassThru
  $sv = FindTopWindow 'Services' 30; Start-Sleep 4
  if ($sv) {
    foreach ($n in 'Connected User Experiences and Telemetry') {
      $el = FindName $n 8 $sv
      if ($el) { try { $el.GetCurrentPattern([System.Windows.Automation.ScrollItemPattern]::Pattern).ScrollIntoView() } catch { }; try { $el.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern).Select() } catch { Log "select '$n': $_" } } else { Log "service row '$n' not found" }
    }
    Start-Sleep 2; Shot "$p-services" $sv.Current.NativeWindowHandle
  } else { Log 'Services window not found' }
  Stop-Process -Id $mmc.Id -Force -ErrorAction SilentlyContinue
}

$result = [ordered]@{ machine = $facts.machine; release = $facts.release }
# The runner image ships with sample submission, cloud protection and DiagTrack
# off and drives excluded from scans. Record that, then go to Windows' defaults
# so that "before" looks like an ordinary PC.
Log 'readings of the runner image'; $result.runnerImage = Read-Security; Log 'set Windows defaults'
foreach ($x in @((Get-MpPreference).ExclusionPath)) { if ($x) { Remove-MpPreference -ExclusionPath $x -ErrorAction SilentlyContinue } }
Set-MpPreference -SubmitSamplesConsent 1 -MAPSReporting 2 -DisableRealtimeMonitoring $false -DisableBehaviorMonitoring $false -ErrorAction SilentlyContinue
Log 'start DiagTrack'; Set-Service DiagTrack -StartupType Automatic; Start-Service DiagTrack -ErrorAction SilentlyContinue
Start-Sleep 6
# Defender's own opinion of the release, with real-time and cloud protection as set above.
Log 'signature update'; Invoke-MpCmd '-SignatureUpdate' 90 | Out-Null
Log 'scan of the release'
$t0 = Get-Date; $x = Invoke-MpCmd "-Scan -ScanType 3 -File $W -DisableRemediation" 180
$result.releaseScan = [ordered]@{ path = $W; files = @(Get-ChildItem $W -Recurse -File).Count; exitCode = $x.exitCode; seconds = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1); signatures = (Get-MpComputerStatus).AntivirusSignatureVersion; output = $x.output }
$x.output | Set-Content (Join-Path $out 'defender-scan-of-release.txt') -Encoding UTF8
Log ($result.releaseScan | ConvertTo-Json -Compress)
Log 'before'; $result.before = Read-Security; Save 'security.json' $result; Shoot '1-before' "Before Win11Debloat $($rel.tag_name)"
Log 'apply -DisableTelemetry'
$t0 = Get-Date
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$W\Win11Debloat.ps1" -DisableTelemetry -Silent *> (Join-Path $out 'output-disable-telemetry.txt')
$result.applySeconds = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
Start-Sleep 5
$result.after = Read-Security; Save 'security.json' $result; Shoot '2-after' "After -DisableTelemetry ($($rel.tag_name))"
$undo = Get-ChildItem $W -Recurse -Filter 'Enable_Telemetry.reg' | Select-Object -First 1
$p = Start-Process reg.exe -ArgumentList @('import', "`"$($undo.FullName)`"") -Wait -PassThru -WindowStyle Hidden
$result.undoExitCode = $p.ExitCode; Start-Sleep 5
$result.undone = Read-Security; Save 'security.json' $result; Shoot '3-undone' 'After importing Enable_Telemetry.reg'
Save 'facts.json' $facts
Log 'done'
exit 0
