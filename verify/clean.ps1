# Keeps first-run screens, the Start menu and stray consoles off the desktop so
# screenshots show Windows itself. Dot-source after lib.ps1.
New-Item -Force 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\OOBE' | Out-Null
Set-ItemProperty 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\OOBE' -Name DisablePrivacyExperience -Value 1 -Type DWord
Set-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\OOBE' -Name PrivacyConsentStatus -Value 1 -Type DWord -ErrorAction SilentlyContinue
function Clean-Desktop([string]$keep = '') {
  for ($try = 0; $try -lt 4; $try++) {
    $dirty = $false
    foreach ($e in $UIA::RootElement.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)) {
      try {
        $n = $e.Current.Name; $c = $e.Current.ClassName; $h = [IntPtr]$e.Current.NativeWindowHandle
        if ($keep -and $n -eq $keep) { continue }
        if ($c -match 'Shell_OOBEProxy') { $dirty = $true }
        elseif ($n -in 'Performance Options', 'System Properties', 'Virtual Memory') { $e.GetCurrentPattern([System.Windows.Automation.WindowPattern]::Pattern).Close() }
        elseif ($c -in 'ConsoleWindowClass', 'CASCADIA_HOSTING_WINDOW_CLASS') { [N]::ShowWindow($h, 6) | Out-Null }
      } catch { }
    }
    if (Get-Process WWAHost, CloudExperienceHost, CloudExperienceHostBroker -ErrorAction SilentlyContinue) { $dirty = $true }
    Get-Process WWAHost, CloudExperienceHost, CloudExperienceHostBroker, wsl -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    if (-not $dirty) { break }
    Start-Sleep 3
  }
  # Start and Search open by themselves after sign-in; restarting their hosts closes them.
  Get-Process StartMenuExperienceHost, SearchHost -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
  Start-Sleep 2
}
