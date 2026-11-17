# Menjalankan web Oelas di komputer ini (backend + frontend), masing-masing di jendela PowerShell sendiri.
#
# Pakai (dari folder project\web):
#   .\jalankan.ps1            -> jalankan backend + frontend (build frontend hanya kalau belum ada)
#   .\jalankan.ps1 -Build     -> build ulang frontend dulu (wajib setelah kode frontend diubah)
#   .\jalankan.ps1 -Publik    -> sekalian buka link publik lewat Tailscale Funnel
#
# Menghentikan: tutup kedua jendela (atau tekan Ctrl+C di masing-masing).
# Mematikan link publik: & "C:\Program Files\Tailscale\tailscale.exe" funnel --https=443 off

param(
    [switch]$Build,
    [switch]$Publik
)

$ErrorActionPreference = "Stop"
$web = $PSScriptRoot
$backend = Join-Path $web "backend"
$frontend = Join-Path $web "frontend"
$python = Join-Path $web "..\.venv-web\Scripts\python.exe"

# npm: pakai yang ada di PATH, kalau tidak ada pakai lokasi bawaan Node.js
$npm = (Get-Command npm.cmd -ErrorAction SilentlyContinue).Source
if (-not $npm) { $npm = "C:\Program Files\nodejs\npm.cmd" }
if (-not (Test-Path $npm)) { throw "npm tidak ditemukan. Pasang Node.js LTS dulu." }
if (-not (Test-Path $python)) { throw "Python venv tidak ditemukan di $python. Lihat README bagian Pasang." }
$nodeDir = Split-Path $npm

function Port-Dipakai($port) {
    return [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
}

# 1. Backend (FastAPI + model IndoBERT), port 8000
if (Port-Dipakai 8000) {
    Write-Host "Backend sudah berjalan di port 8000, dilewati."
} else {
    $perintah = "`$host.UI.RawUI.WindowTitle = 'Oelas - backend :8000'; " +
                "Set-Location '$backend'; " +
                "& '$python' -m uvicorn main:app --host 127.0.0.1 --port 8000"
    Start-Process powershell -ArgumentList "-NoExit", "-Command", $perintah
    Write-Host "Backend dibuka di jendela baru (memuat model beberapa detik)."
}

# 2. Frontend (Next.js mode produksi), port 3000
if (Port-Dipakai 3000) {
    Write-Host "Frontend sudah berjalan di port 3000, dilewati. Tutup jendelanya dulu kalau mau build ulang."
} else {
    $perluBuild = $Build -or -not (Test-Path (Join-Path $frontend ".next\BUILD_ID"))
    $langkahBuild = if ($perluBuild) { "& '$npm' run build; if (-not `$?) { Write-Host 'Build gagal.'; return }; " } else { "" }
    $perintah = "`$host.UI.RawUI.WindowTitle = 'Oelas - frontend :3000'; " +
                "`$env:Path = '$nodeDir;' + `$env:Path; " +
                "Set-Location '$frontend'; " +
                $langkahBuild +
                "& '$npm' run start -- -p 3000"
    Start-Process powershell -ArgumentList "-NoExit", "-Command", $perintah
    if ($perluBuild) { Write-Host "Frontend dibuka di jendela baru (build dulu, sekitar 1 menit)." }
    else { Write-Host "Frontend dibuka di jendela baru." }
}

# 3. Link publik (opsional)
if ($Publik) {
    $tailscale = "C:\Program Files\Tailscale\tailscale.exe"
    if (Test-Path $tailscale) {
        & $tailscale funnel --bg 3000
    } else {
        Write-Host "Tailscale tidak ditemukan; link publik tidak dibuka."
    }
}

Write-Host ""
Write-Host "Buka http://localhost:3000 setelah jendela frontend menulis 'Ready'."
