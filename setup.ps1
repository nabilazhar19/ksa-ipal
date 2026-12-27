# Pasang atau perbarui ksa-ipal di Windows. Tidak butuh admin, aman dijalankan berulang.
# BELUM PERNAH DITES di komputer Windows.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Set-Location -LiteralPath $PSScriptRoot
$App = if ($env:KSA_IPAL_HOME) { $env:KSA_IPAL_HOME } else { Join-Path $env:LOCALAPPDATA 'ksa-ipal' }
New-Item -ItemType Directory -Force -Path (Join-Path $App 'bin') | Out-Null
$Uv = Join-Path $App 'bin\uv.exe'
$Py = Join-Path $App 'python\Scripts\python.exe'

function Siap { if (-not (Test-Path -LiteralPath $Py)) { return $false }; & $Py -c "import sys; sys.exit(sys.version_info < (3, 9))"; return ($LASTEXITCODE -eq 0) }

try {
  if (-not (Test-Path -LiteralPath $Uv)) {
    Write-Host '1/3 Mengunduh pemasang Python ...'
    $arch = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { 'aarch64' } else { 'x86_64' }
    $T = Join-Path $env:TEMP ('ksa-uv-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $T | Out-Null
    Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/astral-sh/uv/releases/latest/download/uv-$arch-pc-windows-msvc.zip" -OutFile (Join-Path $T 'uv.zip')
    Expand-Archive -LiteralPath (Join-Path $T 'uv.zip') -DestinationPath $T
    $f = Get-ChildItem -LiteralPath $T -Recurse -Filter 'uv.exe' | Select-Object -First 1
    Copy-Item -LiteralPath $f.FullName -Destination $Uv
    Remove-Item -LiteralPath $T -Recurse -Force
  }
  Write-Host '2/3 Menyiapkan Python dan library ...'
  if (-not (Siap)) {
    $V = Join-Path $App 'python'
    if (Test-Path -LiteralPath $V) { Remove-Item -LiteralPath $V -Recurse -Force }
    & $Uv venv --quiet --python 3.12 $V
    if (-not (Siap)) { throw 'Python tidak bisa dipasang.' }
  }
  & $Uv pip install --quiet --python $Py -r requirements.txt
  if ($LASTEXITCODE -ne 0) { throw 'Library tidak bisa diunduh.' }
  Write-Host '3/3 Memasang program, plugin SketchUp, dan MCP ...'
  & $Py scripts\pasang.py @args
  exit $LASTEXITCODE
} catch {
  Write-Host "GAGAL: $($_.Exception.Message)"
  Write-Host 'Cek sambungan internet, lalu jalankan lagi.'
  exit 1
}
