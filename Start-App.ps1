$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$runtime=Join-Path $PSScriptRoot 'python312'
$python=Join-Path $runtime 'python.exe'
if(-not (Test-Path -LiteralPath $python)){
  Write-Host 'Menyiapkan Python 3.12 portable di folder toolkit...'
  New-Item -ItemType Directory -Path $runtime -Force | Out-Null
  $archive=Join-Path $env:TEMP 'python-3.12.10-embed-amd64.zip'
  Invoke-WebRequest 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip' -OutFile $archive
  Expand-Archive -LiteralPath $archive -DestinationPath $runtime -Force
  Remove-Item -LiteralPath $archive -Force
  $pth=Join-Path $runtime 'python312._pth'
  $lines=Get-Content -LiteralPath $pth
  $lines=$lines -replace '^#import site','import site'
  Set-Content -LiteralPath $pth -Value $lines -Encoding ascii
  $getpip=Join-Path $runtime 'get-pip.py'
  Invoke-WebRequest 'https://bootstrap.pypa.io/get-pip.py' -OutFile $getpip
  & $python $getpip
  if($LASTEXITCODE -ne 0){throw 'Instalasi pip gagal.'}
  Remove-Item -LiteralPath $getpip -Force
}
& $python -c 'import PIL, rembg' *> $null
if($LASTEXITCODE -ne 0){
  Write-Host 'Memasang dependensi (proses pertama dapat memakan waktu)...' -ForegroundColor Cyan
  & $python -m pip install -r (Join-Path $PSScriptRoot 'requirements.txt')
  if($LASTEXITCODE -ne 0){throw 'Pemasangan dependensi gagal.'}
}
$env:PORT='8765'
Write-Host 'Menjalankan Background & Full HD Toolkit...'
Write-Host 'Alamat: http://127.0.0.1:8765'
Write-Host 'Biarkan jendela PowerShell ini tetap terbuka. Tekan Ctrl+C untuk berhenti.'
& $python -u (Join-Path $PSScriptRoot 'app.py')

