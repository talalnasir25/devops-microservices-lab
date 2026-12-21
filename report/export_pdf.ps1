# Opens report.docx in Word, updates the table of contents and page fields, saves report.pdf.
$root = Split-Path -Parent $PSScriptRoot
$docx = Join-Path $root 'report.docx'; $pdf = Join-Path $root 'report.pdf'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
  $d = $word.Documents.Open($docx)
  foreach ($t in $d.TablesOfContents) { $t.Update() }
  $d.Fields.Update() | Out-Null
  foreach ($t in $d.TablesOfContents) { $t.Update() }
  $d.Save()
  $d.ExportAsFixedFormat($pdf, 17)   # 17 = PDF
  "pages: " + $d.ComputeStatistics(2)
  $d.Close()
} finally { $word.Quit() }
"saved $pdf"
