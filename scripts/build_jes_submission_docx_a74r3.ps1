$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$manuscript = Join-Path $root 'research\early_cycle_shift\manuscript'
$bibliography = Join-Path $manuscript '..\literature\references.bib'
$out = Join-Path $root 'research\early_cycle_shift\submission_package_a74r3'
New-Item -ItemType Directory -Force -Path $out | Out-Null

function Build-Docx([string]$source, [string]$target) {
    $sourcePath = Join-Path $manuscript $source
    $targetPath = Join-Path $out $target
    & pandoc $sourcePath -f markdown+yaml_metadata_block -t docx --citeproc --bibliography=$bibliography --resource-path=$manuscript -o $targetPath
    if ($LASTEXITCODE -ne 0) { throw "Pandoc failed for $source (exit $LASTEXITCODE)" }
    Write-Output ("built " + $targetPath)
}

Build-Docx 'LIFETWIN_JES_SUBMISSION_A74R3_20260828.md' 'LIFETWIN_JES_SUBMISSION_A74R3_20260828.docx'
Build-Docx 'LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R3_20260828.md' 'LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R3_20260828.docx'
Build-Docx 'LIFETWIN_JES_TITLE_PAGE_AND_DECLARATIONS_A74R3_20260828.md' 'LIFETWIN_JES_TITLE_PAGE_AND_DECLARATIONS_A74R3_20260828.docx'
Build-Docx 'LIFETWIN_JES_COVER_LETTER_A74R3_20260828.md' 'LIFETWIN_JES_COVER_LETTER_A74R3_20260828.docx'
Build-Docx 'LIFETWIN_JES_HIGHLIGHTS_A74R3_20260828.md' 'LIFETWIN_JES_HIGHLIGHTS_A74R3_20260828.docx'
