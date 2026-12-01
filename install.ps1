<#
  Phone2Clip installer for Windows 10/11.
  Run from this folder:
      powershell -ExecutionPolicy Bypass -File .\install.ps1
  Options:
      -LanOnly   Don't publish through Tailscale Funnel (phone must be on the same Wi-Fi/hotspot).
      -NewKey    Replace the secret key (use if it leaked). Then re-copy the link to your phone.
#>
param([switch]$LanOnly, [switch]$NewKey)
$ErrorActionPreference = 'Stop'
$Here = $PSScriptRoot
$Port = 8765

$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py) { throw 'Python 3.10+ was not found. Install it (python.org, or: winget install Python.Python.3.13), then run this again.' }
$pyw = & $py -c "import sys,os;print(os.path.join(os.path.dirname(sys.executable),'pythonw.exe'))"
if (-not (Test-Path $pyw)) { throw "pythonw.exe was not found next to $py" }

Write-Host '1/5  Installing Python packages (Pillow, pillow-heif)...'
& $py -m pip install --disable-pip-version-check -q -r "$Here\requirements.txt"
if ($LASTEXITCODE) { throw 'pip install failed (see the message above).' }

Write-Host '2/5  Secret key...'
$tokenFile = Join-Path $Here 'token.txt'
if ($NewKey -and (Test-Path $tokenFile)) { Remove-Item $tokenFile }
if (-not (Test-Path $tokenFile)) { & $py -c "import secrets;open(r'$tokenFile','w').write(secrets.token_urlsafe(16))" }
$key = (Get-Content $tokenFile -Raw).Trim()

Write-Host '3/5  Background task (starts at login and after unlock)...'
$action = New-ScheduledTaskAction -Execute $pyw -Argument "`"$Here\phone2clip.py`"" -WorkingDirectory $Here
$logon = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$cls = Get-CimClass -Namespace Root/Microsoft/Windows/TaskScheduler -ClassName MSFT_TaskSessionStateChangeTrigger
$unlock = New-CimInstance -CimClass $cls -ClientOnly -Property @{ StateChange = [uint32]8; UserId = "$env:USERDOMAIN\$env:USERNAME"; Enabled = $true }
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName 'Phone2Clip' -Action $action -Trigger @($logon, $unlock) -Settings $settings `
    -Description 'Phone2Clip: receives items from your phone and puts them on the clipboard' -Force | Out-Null
Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object CommandLine -like '*phone2clip.py*' |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -Confirm:$false }
Start-ScheduledTask -TaskName 'Phone2Clip'

Write-Host '4/5  Address your phone will use...'
$base = $null
if (-not $LanOnly) {
    if (Get-Command tailscale -ErrorAction SilentlyContinue) {
        $dns = ((tailscale status --json | ConvertFrom-Json).Self.DNSName).TrimEnd('.')
        tailscale funnel --bg --set-path /p2c "http://127.0.0.1:$Port"
        if ($LASTEXITCODE -eq 0 -and $dns) { $base = "https://$dns/p2c" }
        else { Write-Warning 'Tailscale Funnel could not be turned on (see the message above). Falling back to Wi-Fi only.' }
    } else {
        Write-Warning 'Tailscale is not installed, so this only works when the phone is on the same network. See README: "Works from anywhere".'
    }
}
if (-not $base) {
    $ip = (Get-NetIPConfiguration | Where-Object IPv4DefaultGateway | Select-Object -First 1).IPv4Address.IPAddress
    $base = "http://${ip}:$Port"
}

Write-Host '5/5  Setup page with QR codes...'
$shortcutUrl = "$base/up?k=$key&name="
$pageUrl = "$base/?k=$key"
@"
<!doctype html><html><head><meta charset=utf-8><title>Phone2Clip setup</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js"></script>
<style>body{font-family:Segoe UI,sans-serif;margin:32px;color:#111;background:#fff}
.row{display:flex;gap:56px;flex-wrap:wrap}.c{max-width:320px}h1{font-size:22px}h2{font-size:17px}
p{font-size:14px;color:#444}code{font-size:12px;word-break:break-all;background:#f3f3f3;padding:2px 4px}</style></head><body>
<h1>Phone2Clip setup</h1><p>Keep this page private: it contains your secret key.</p>
<div class=row>
<div class=c><h2>1. Shortcut URL</h2><div id=a></div>
<p>Scan with the iPhone Camera and open it. Safari shows a page; tap the address bar, select all, Copy. Paste it into the Shortcut's <b>Get Contents of URL</b>, then add the <b>Name</b> variable at the very end (after <code>name=</code>).</p>
<code>$shortcutUrl</code></div>
<div class=c><h2>2. Web page (any phone)</h2><div id=b></div>
<p>Opens the upload page. Add it to your Home Screen. Works on Android too.</p>
<code>$pageUrl</code></div></div>
<script>new QRCode(document.getElementById('a'),{text:"$shortcutUrl",width:260,height:260});
new QRCode(document.getElementById('b'),{text:"$pageUrl",width:260,height:260});</script></body></html>
"@ | Set-Content -Path "$Here\setup.html" -Encoding UTF8
Start-Process "$Here\setup.html"

Write-Host ''
Write-Host "Done. Phone2Clip is running and will start automatically." -ForegroundColor Green
Write-Host "Phone address: $base"
Write-Host 'Next: follow "Set up the iPhone Shortcut" in README.md, using the QR codes on the page that just opened.'
