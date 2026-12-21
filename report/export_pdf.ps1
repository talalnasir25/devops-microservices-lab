# Opens report.docx in Word, updates the table of contents and page fields, saves report.pdf.
# (ExportAsFixedFormat hung on this PC, SaveAs2 works; the job + timeout stops a stuck Word.)
$root = Split-Path -Parent $PSScriptRoot
$docx = Join-Path $root 'report.docx'; $pdf = Join-Path $root 'report.pdf'
$job = Start-Job -ArgumentList $docx, $pdf -ScriptBlock {
  param($i, $o)
  $w = New-Object -ComObject Word.Application; $w.DisplayAlerts = 0
  try {
    $d = $w.Documents.Open($i)
    foreach ($t in $d.TablesOfContents) { $t.Update() }
    $d.Save()
    $d.SaveAs2($o, 17)
    "pages: " + $d.ComputeStatistics(2)
    $d.Close(0)
  } finally { $w.Quit() }
}
if (Wait-Job $job -Timeout 180) { Receive-Job $job; "saved $pdf" }
else { Stop-Job $job; Stop-Process -Name WINWORD -Force -ErrorAction SilentlyContinue; "TIMEOUT: Word did not finish" }
Remove-Job $job -Force
