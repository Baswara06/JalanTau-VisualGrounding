# Opens JalanTau to the internet through a free Cloudflare Quick Tunnel:
#   powershell -ExecutionPolicy Bypass -File scripts\online.ps1
# It serves a COPY of the data (outputs\publik) on port 7861, so visitors cannot touch the real data.
# -Baru makes a fresh copy. Ctrl+C closes the tunnel and the public app. The address changes every run.
param([switch]$Baru)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$data = Join-Path $root 'outputs\publik'
$port = 7861
# The project's own Python: a plain 'python' may be another install without the packages.
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { $python = 'python' }
# A window that was closed with the X leaves its app running; this copy of the app is safe to stop.
foreach ($try in 1..10) {
    $holders = @(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
    if (-not $holders) { break }
    foreach ($c in $holders) {
        $old = Get-CimInstance Win32_Process -Filter "ProcessId=$($c.OwningProcess)" -ErrorAction SilentlyContinue
        if (-not $old) { continue }  # it is closing right now
        if ($old.CommandLine -notmatch 'app\.py') { throw "Port $port dipakai program lain ($($old.Name)). Tutup program itu dulu." }
        Write-Host 'Menutup aplikasi sisa dari jendela sebelumnya ...'
        taskkill /PID $old.ProcessId /T /F | Out-Null
    }
    Start-Sleep 1
}
if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
    throw "Port $port masih dipakai. Tunggu sebentar lalu jalankan lagi."
}
if ($Baru -and (Test-Path $data)) { Remove-Item $data -Recurse -Force }
if (-not (Test-Path (Join-Path $data 'jalantau.db'))) {
    Write-Host 'Menyalin data ke outputs\publik ...'
    & $python -c "import sys, zipfile, pathlib; sys.path.insert(0, '.'); from src import db; z = db.backup(pathlib.Path('outputs/publik.zip')); zipfile.ZipFile(z).extractall('outputs/publik'); z.unlink()"
    if ($LASTEXITCODE) { throw 'Salinan data gagal dibuat.' }
}
$env:JALANTAU_DATA_DIR = $data
$env:GRADIO_SERVER_PORT = "$port"
$app = Start-Process $python -ArgumentList 'app.py' -PassThru -WindowStyle Hidden
try {
    Write-Host 'Menyalakan aplikasi ...'
    $ready = $false
    foreach ($i in 1..90) {
        if ($app.HasExited) { throw 'Aplikasi berhenti. Jalankan .venv\Scripts\python.exe app.py untuk melihat pesannya.' }
        try { Invoke-WebRequest "http://127.0.0.1:$port/api/sehat" -UseBasicParsing -TimeoutSec 2 | Out-Null; $ready = $true; break } catch { Start-Sleep 1 }
    }
    if (-not $ready) { throw 'Aplikasi tidak menjawab.' }
    Write-Host 'Alamat publik ada di baris yang memuat trycloudflare.com. Ctrl+C untuk menutup.' -ForegroundColor Yellow
    # cloudflared logs to stderr, which must not count as an error here
    $ErrorActionPreference = 'Continue'
    cloudflared tunnel --no-autoupdate --url "http://127.0.0.1:$port"
} finally {
    # the venv launcher starts a child python, so the whole tree is closed
    if (-not $app.HasExited) { taskkill /PID $app.Id /T /F | Out-Null }
}
