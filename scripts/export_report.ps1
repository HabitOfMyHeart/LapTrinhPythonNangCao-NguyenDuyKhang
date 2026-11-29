$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$docx = Join-Path $root 'docs\report\2374802010212_NguyenDuyKhang_TechHubLearning_BaoCao.docx'
$pdf = Join-Path $root 'docs\report\2374802010212_NguyenDuyKhang_TechHubLearning_BaoCao.pdf'
$scratch = Join-Path $env:LOCALAPPDATA ('Temp\opencode\techhub-report-export-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force $scratch | Out-Null
$working = Join-Path $scratch '2374802010212_NguyenDuyKhang_TechHubLearning_BaoCao.docx'
$workingPdf = Join-Path $scratch '2374802010212_NguyenDuyKhang_TechHubLearning_BaoCao.pdf'
Copy-Item $docx $working -Force
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $document = $word.Documents.Open($working)
    Write-Output 'Opened working DOCX outside OneDrive'
    $document.Repaginate()
    foreach ($toc in $document.TablesOfContents) { $toc.Update() }
    $null = $document.Fields.Update()
    $document.Repaginate()
    foreach ($toc in $document.TablesOfContents) { $toc.UpdatePageNumbers() }
    $document.Save()
    Write-Output 'Updated fields and pagination'
    $pages = $document.ComputeStatistics(2)
    # SaveAs2 in local temporary directory avoids ExportAsFixedFormat hanging
    # in this machine's OneDrive-backed working directory.
    $document.SaveAs2([ref][string]$workingPdf, [ref]17)
    $document.Close(0)
    $document = $null
    Copy-Item $working $docx -Force
    Copy-Item $workingPdf $pdf -Force
    Write-Output "Exported DOCX to PDF via Microsoft Word; total pages: $pages"
} finally {
    if ($document) { $document.Close(0) }
    $word.Quit([ref]0)
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null
}
