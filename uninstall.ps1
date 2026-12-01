<#
  Removes Phone2Clip's background task and its Tailscale Funnel path.
  Your received files in Pictures\FromPhone are kept.
      powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
#>
Unregister-ScheduledTask -TaskName 'Phone2Clip' -Confirm:$false -ErrorAction SilentlyContinue
Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object CommandLine -like '*phone2clip.py*' |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -Confirm:$false }
$lnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'Phone2Clip.lnk'
if (Test-Path $lnk) { Remove-Item $lnk }
if (Get-Command tailscale -ErrorAction SilentlyContinue) { tailscale funnel --set-path /p2c off 2>$null }
Write-Host 'Phone2Clip removed. Received files are still in Pictures\FromPhone.'
