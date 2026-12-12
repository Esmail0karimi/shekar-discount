# راه‌اندازی OCR: دانلود داده آموزشی فارسی برای Tesseract
# پیش‌نیاز: نصب Tesseract (winget install tesseract-ocr.tesseract)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$tessdata = Join-Path $root 'backend\vendor\tessdata'
New-Item -ItemType Directory -Path $tessdata -Force | Out-Null

$files = @{
    'fas.traineddata' = 'https://github.com/tesseract-ocr/tessdata_fast/raw/main/fas.traineddata'
    'eng.traineddata' = 'https://github.com/tesseract-ocr/tessdata_fast/raw/main/eng.traineddata'
    'osd.traineddata' = 'https://github.com/tesseract-ocr/tessdata_fast/raw/main/osd.traineddata'
}

foreach ($name in $files.Keys) {
    $path = Join-Path $tessdata $name
    if (Test-Path $path) {
        Write-Output "exists: $name"
    } else {
        Write-Output "downloading $name ..."
        Invoke-WebRequest -Uri $files[$name] -OutFile $path -TimeoutSec 180 -UseBasicParsing
        Write-Output "done: $name ($([Math]::Round((Get-Item $path).Length/1MB,2)) MB)"
    }
}

Write-Output "tessdata ready at $tessdata"
