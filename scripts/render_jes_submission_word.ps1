param(
  [Parameter(Mandatory=$true)][string]$InputDocx,
  [Parameter(Mandatory=$true)][string]$OutputPdf
)

$ErrorActionPreference = 'Stop'
$inputFull = [IO.Path]::GetFullPath($InputDocx)
$outputFull = [IO.Path]::GetFullPath($OutputPdf)
$outDir = Split-Path -Parent $outputFull
New-Item -ItemType Directory -Path $outDir -Force | Out-Null

$word = $null
$doc = $null
try {
  $word = New-Object -ComObject Word.Application
  $word.Visible = $false
  $word.DisplayAlerts = 0
  $doc = $word.Documents.Open($inputFull, $false, $true, $false)
  # 17 = wdExportFormatPDF; this uses the installed Word renderer.
  $doc.ExportAsFixedFormat($outputFull, 17, $false, 0, 0, 0, 0, 0, $true, $false, 0, $true, $true, $false)
  if (!(Test-Path -LiteralPath $outputFull) -or (Get-Item -LiteralPath $outputFull).Length -le 0) {
    throw "Word did not produce a non-empty PDF: $outputFull"
  }
  Write-Output "RENDERED=$outputFull"
}
finally {
  if ($doc -ne $null) { $doc.Close($false) | Out-Null }
  if ($word -ne $null) { $word.Quit() | Out-Null }
  foreach ($obj in @($doc, $word)) { if ($obj -ne $null) { [Runtime.InteropServices.Marshal]::ReleaseComObject($obj) | Out-Null } }
  [GC]::Collect(); [GC]::WaitForPendingFinalizers()
}
