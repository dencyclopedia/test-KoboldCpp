# Before and after photos of the tweaks you can see. Each one starts from
# Windows' default (its undo file), is applied with the official release, is
# photographed, and is undone again. Output: verify/<VERIFY_OUT>/.
$OutName = if ($env:VERIFY_OUT) { $env:VERIFY_OUT } else { 'visual' }
. (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'lib.ps1')
. (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'clean.ps1')
$W = 'C:\W11D'
$os = Get-CimInstance Win32_OperatingSystem; $cv = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$facts.machine = [ordered]@{ os = $os.Caption; edition = $cv.EditionID; build = "$($cv.CurrentBuild).$($cv.UBR)"; displayVersion = $cv.DisplayVersion; arch = $env:PROCESSOR_ARCHITECTURE; imageVersion = $env:ImageVersion }
Set-Screen; Dismiss-Oobe; Clean-Desktop
$rel = Invoke-RestMethod 'https://api.github.com/repos/Raphire/Win11Debloat/releases/latest' -Headers @{ 'User-Agent' = 'win11debloat.dev-verify' }
Invoke-WebRequest $rel.zipball_url -OutFile "$W.zip" -UseBasicParsing
Expand-Archive "$W.zip" -DestinationPath "$W-x" -Force
Move-Item (Get-ChildItem "$W-x" -Directory | Select-Object -First 1).FullName $W -Force
Get-ChildItem $W -Recurse -File | Unblock-File
$facts.download = [ordered]@{ releaseTag = $rel.tag_name; ps1Sha256 = (Get-FileHash "$W\Win11Debloat.ps1" -Algorithm SHA256).Hash }
Save 'facts.json' $facts; Log "release $($rel.tag_name)"

$demo = 'C:\Demo'; New-Item -ItemType Directory -Force $demo, "$demo\Holiday" | Out-Null
foreach ($n in 'Budget.xlsx', 'Invoice.pdf', 'Letter.docx', 'Notes.txt', 'Photo.jpg') { Set-Content "$demo\$n" 'demo' }
$hid = New-Item -ItemType Directory -Force "$demo\Hidden folder"; $hid.Attributes = 'Directory, Hidden'

function Close-Folders { try { (New-Object -ComObject Shell.Application).Windows() | ForEach-Object { $_.Quit() } } catch { } }
function Open-Demo {
  Start-Process explorer.exe $demo; $w = FindTopWindow 'Demo - File Explorer' 12; if (-not $w) { $w = FindTopWindow 'Demo' 3 }
  Start-Sleep 3
  if ($w) { $h = [IntPtr]$w.Current.NativeWindowHandle; [N]::ShowWindow($h, 9) | Out-Null; [N]::SetForegroundWindow($h) | Out-Null; Start-Sleep 1 }
  return $w
}
function View($name, $kind) {
  Clean-Desktop
  switch ($kind) {
    'desktop' { Shot $name }
    'start' { Key @(0x5B); Start-Sleep 4; Shot $name; Key @(0x1B); Start-Sleep 1 }
    'folder' { $w = Open-Demo; Shot $name $(if ($w) { $w.Current.NativeWindowHandle } else { 0 }); Close-Folders }
    'menu' {
      $w = Open-Demo
      $el = $null; if ($w) { foreach ($n in 'Letter.docx', 'Letter') { $el = FindName $n 4 $w; if ($el) { break } } }
      if ($el) {
        $r = $el.Current.BoundingRectangle; $x = [int]($r.X + 40); $y = [int]($r.Y + $r.Height / 2)
        Click $x $y; Start-Sleep 1; [N]::mouse_event(0x08, 0, 0, 0, [IntPtr]::Zero); [N]::mouse_event(0x10, 0, 0, 0, [IntPtr]::Zero); Start-Sleep 3
      } else { Log "file row not found for $name" }
      Shot $name; Key @(0x1B); Start-Sleep 1; Close-Folders
    }
  }
}
function Restart-Shell { Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue; Start-Sleep 6; if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer.exe; Start-Sleep 4 }; Close-Folders }

$features = (Get-Content (Join-Path $repo 'src/data/features.json') -Raw | ConvertFrom-Json).features
$list = @(@('RevertContextMenu', 'menu'), @('ShowKnownFileExt', 'folder'), @('ShowHiddenFolders', 'folder'), @('TaskbarAlignLeft', 'desktop'), @('HideSearchTb', 'desktop'), @('HideTaskview', 'desktop'),
  @('EnableDarkMode', 'folder'), @('DisableStartRecommended', 'start'), @('DisableStartAllApps', 'start'), @('HideHome', 'folder'), @('HideGallery', 'folder'), @('CombineTaskbarNever', 'folder'))
$done = [ordered]@{}
foreach ($t in $list) {
  $id = $t[0]; $f = $features | Where-Object id -eq $id
  try {
    Log $id
    if ($f.undo) { Start-Process reg.exe -ArgumentList @('import', "`"$(Join-Path $W $f.undo.file)`"") -Wait -WindowStyle Hidden }
    Restart-Shell; View "$id-before" $t[1]
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$W\Win11Debloat.ps1" "-$id" -Silent -SkipRegistryBackup *> (Join-Path $out "$id.txt")
    Start-Sleep 5; View "$id-after" $t[1]
    if ($f.undo) { Start-Process reg.exe -ArgumentList @('import', "`"$(Join-Path $W $f.undo.file)`"") -Wait -WindowStyle Hidden }
    $done[$id] = $t[1]
  } catch { Log "$id FAILED: $_" }
}
$facts.shots = $done; Save 'facts.json' $facts
Log 'done'
exit 0
