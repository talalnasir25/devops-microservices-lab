# Runs a real command on the EC2 server in a NEW visible console window, waits, then captures
# only that window to a PNG. Usage:
#   powershell -ExecutionPolicy Bypass -File scripts\capture-terminal.ps1 -Name 06-01-k8s-resources -Command "kubectl get pods" -Wait 8
param(
  [Parameter(Mandatory)] [string]$Name,
  [Parameter(Mandatory)] [string]$Command,
  [int]$Wait = 8,
  [int]$Cols = 150,
  [int]$Lines = 45
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class Win {
  [DllImport("user32.dll", SetLastError=true)] public static extern IntPtr FindWindow(string c, string t);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("dwmapi.dll")] public static extern int DwmGetWindowAttribute(IntPtr h, int a, out RECT r, int s);
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
[Win]::SetProcessDPIAware() | Out-Null
$root = Split-Path -Parent $PSScriptRoot
$cfg = Get-Content (Join-Path $root 'infra\aws-resources.json') | ConvertFrom-Json
$key = "$env:USERPROFILE\.ssh\devops-labfinal-key.pem"
$title = "lab-capture-$Name"
# The remote command is passed base64-encoded so quoting can't break it.
$b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Command))
$inner = "`$host.UI.RawUI.WindowTitle='$title'; mode con: cols=$Cols lines=$Lines; " +
         "Write-Host ('[ran on EC2 ' + '$($cfg.eip)' + '] $ ' + [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('$b64'))) -ForegroundColor Green; " +
         "ssh -q -t -i '$key' ubuntu@$($cfg.eip) ('cd ~/lab 2>/dev/null; export TERM=xterm; echo $b64 | base64 -d | bash')"
$launched = (Get-Date).AddSeconds(-1)
$p = Start-Process conhost.exe -ArgumentList "powershell -NoExit -NoProfile -Command `"$inner`"" -PassThru
Start-Sleep -Seconds $Wait
# ssh changes the console title while it runs, so find the window by the process we started
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 30 -and $h -eq [IntPtr]::Zero; $i++) {
  $cand = Get-Process powershell -ErrorAction SilentlyContinue | Where-Object { $_.StartTime -ge $launched -and $_.MainWindowHandle -ne [IntPtr]::Zero }
  if ($cand) { $h = ($cand | Select-Object -First 1).MainWindowHandle } else { Start-Sleep -Milliseconds 300 }
}
if ($h -eq [IntPtr]::Zero) { throw "capture window not found" }
[Win]::SetForegroundWindow($h) | Out-Null; Start-Sleep -Milliseconds 700
$r = New-Object Win+RECT
[Win]::DwmGetWindowAttribute($h, 9, [ref]$r, 16) | Out-Null   # DWMWA_EXTENDED_FRAME_BOUNDS (no shadow)
$w = $r.Right - $r.Left; $hgt = $r.Bottom - $r.Top
$bmp = New-Object System.Drawing.Bitmap $w, $hgt
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
$out = Join-Path $root "screenshots\$Name.png"
$bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
Get-Process powershell -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -eq $h } | Stop-Process -Force -ErrorAction SilentlyContinue
"saved $out ($w x $hgt)"
