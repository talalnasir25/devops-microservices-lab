# Opens report.docx in a NEW Word instance, updates the table of contents and page fields, saves report.pdf.
# Only the Word process started here is ever stopped (the user's own Word windows are never touched).
$root = Split-Path -Parent $PSScriptRoot
$docx = Join-Path $root 'report.docx'; $pdf = Join-Path $root 'report.pdf'
$before = @(Get-Process WINWORD -ErrorAction SilentlyContinue | ForEach-Object Id)
$job = Start-Job -ArgumentList $docx, $pdf -ScriptBlock {
  param($i, $o)
  $w = New-Object -ComObject Word.Application; $w.DisplayAlerts = 0
  try {
    $d = $w.Documents.Open($i)
    foreach ($t in $d.TablesOfContents) { $t.Update() }
    $d.Save()
    $d.SaveAs2($o, 17)          # 17 = PDF (ExportAsFixedFormat hung on this PC)
    "pages: " + $d.ComputeStatistics(2)
    $d.Close(0)
  } finally { $w.Quit() }
}
Start-Sleep -Seconds 3
$mine = @(Get-Process WINWORD -ErrorAction SilentlyContinue | Where-Object { $before -notcontains $_.Id } | ForEach-Object Id)
if (Wait-Job $job -Timeout 180) { Receive-Job $job; "saved $pdf" }
else {
  Stop-Job $job
  foreach ($id in $mine) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
  "TIMEOUT: Word did not finish (stopped only Word PID(s) $($mine -join ','))"
}
Remove-Job $job -Force
