# Does the Copilot tweak also remove the Microsoft 365 Copilot (Office hub) app?
# Watches the app packages while idle, then runs only -DisableCopilot, and asks
# WinGet what the Store ID it uninstalls matches. Output: verify/<VERIFY_OUT>/.
$OutName = if ($env:VERIFY_OUT) { $env:VERIFY_OUT } else { 'copilot' }
. (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'lib.ps1')
$W = 'C:\W11D'
$cv = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$r = [ordered]@{ os = (Get-CimInstance Win32_OperatingSystem).Caption; build = "$($cv.CurrentBuild).$($cv.UBR)"; imageVersion = $env:ImageVersion }
$rel = Invoke-RestMethod 'https://api.github.com/repos/Raphire/Win11Debloat/releases/latest' -Headers @{ 'User-Agent' = 'win11debloat.dev-verify' }
Invoke-WebRequest $rel.zipball_url -OutFile "$W.zip" -UseBasicParsing
Expand-Archive "$W.zip" -DestinationPath "$W-x" -Force
Move-Item (Get-ChildItem "$W-x" -Directory | Select-Object -First 1).FullName $W -Force
Get-ChildItem $W -Recurse -File | Unblock-File
$r.release = $rel.tag_name
function Copilots { @(Get-AppxPackage -AllUsers | Where-Object { $_.Name -match 'Copilot|OfficeHub' } | ForEach-Object { "$($_.Name) $($_.Version) $(@($_.PackageUserInformation | ForEach-Object { $_.InstallState }) -join '/')" } | Sort-Object -Unique) }
$r.start = Copilots
for ($i = 1; $i -le 2; $i++) { Start-Sleep 30; $r["idle$($i*30)s"] = Copilots }
function WG($a) { try { @(& winget @a --accept-source-agreements --disable-interactivity 2>&1 | ForEach-Object { "$_".Trim() } | Where-Object { $_ -match '[A-Za-z]{3}|^v?\d' }) } catch { "error: $_" } }
Add-AppxPackage -RegisterByFamilyName -MainPackage Microsoft.DesktopAppInstaller_8wekyb3d8bbwe -ErrorAction SilentlyContinue
$env:PATH += ";$env:LOCALAPPDATA\Microsoft\WindowsApps"
for ($i = 0; $i -lt 12 -and -not (Get-Command winget -ErrorAction SilentlyContinue); $i++) { Start-Sleep 10 }
$r.wingetVersion = WG @('--version')
$r.wingetListStoreId = WG @('list', '--id', 'XP9CXNGPPJ97XX')
$r.wingetListCopilot = WG @('list', 'Copilot')
$r.beforeTweak = Copilots
$r.output = @(& powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$W\Win11Debloat.ps1" -DisableCopilot -Silent -SkipRegistryBackup -SkipExplorerRestart 2>&1 | ForEach-Object { "$_" } | Where-Object { $_ -match '^>|Remov|rror|ninstall' })
$r.afterTweak = Copilots
Start-Sleep 60; $r.after60s = Copilots
$r.wingetListCopilotAfter = WG @('list', 'Copilot')
Save 'copilot.json' $r
Log ($r | ConvertTo-Json -Depth 5)
exit 0
