# Menjalankan web Oelas SPK di komputer ini (backend + frontend), masing-masing di jendela PowerShell sendiri.
#
# Pakai (dari folder project\web):
#   .\jalankan.ps1            -> backend :8001 + frontend :3001 (build frontend hanya kalau belum ada)
#   .\jalankan.ps1 -Build     -> build ulang frontend dulu (wajib setelah kode frontend diubah)
#   .\jalankan.ps1 -Publik    -> sekalian buka backend ke internet lewat Tailscale Funnel (https port 8443),
#                               dipakai frontend Vercel spk.oelas.my.id sebagai BACKEND_URL
#   .\jalankan.ps1 -PortBackend 8000 -PortFrontend 3000   -> pakai port lain
#
# Port bawaan 8001/3001 sengaja berbeda dari Oelas lama (8000/3000), supaya keduanya bisa
# berjalan bersamaan dan frontend SPK tidak tersambung ke backend Oelas lama.
#
# Menghentikan: tutup kedua jendela (atau tekan Ctrl+C di masing-masing).
# Mematikan link publik: & "C:\Program Files\Tailscale\tailscale.exe" funnel --https=8443 off

param(
    [switch]$Build,
    [switch]$Publik,
    [int]$PortBackend = 8001,
    [int]$PortFrontend = 3001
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

# 1. Backend (FastAPI + model IndoBERT)
if (Port-Dipakai $PortBackend) {
    Write-Host "Port $PortBackend sudah dipakai, backend dilewati. Pastikan itu backend Oelas SPK, bukan Oelas lama."
} else {
    $perintah = "`$host.UI.RawUI.WindowTitle = 'Oelas SPK - backend :$PortBackend'; " +
                "Set-Location '$backend'; " +
                "& '$python' -m uvicorn main:app --host 127.0.0.1 --port $PortBackend"
    Start-Process powershell -ArgumentList "-NoExit", "-Command", $perintah
    Write-Host "Backend dibuka di jendela baru (memuat model beberapa detik)."
}

# 2. Frontend (Next.js mode produksi); /api/... diteruskan ke BACKEND_URL (app/api/[...path]/route.ts)
if (Port-Dipakai $PortFrontend) {
    Write-Host "Port $PortFrontend sudah dipakai, frontend dilewati. Tutup jendelanya dulu kalau mau build ulang."
} else {
    $perluBuild = $Build -or -not (Test-Path (Join-Path $frontend ".next\BUILD_ID"))
    $langkahBuild = if ($perluBuild) { "& '$npm' run build; if (-not `$?) { Write-Host 'Build gagal.'; return }; " } else { "" }
    $perintah = "`$host.UI.RawUI.WindowTitle = 'Oelas SPK - frontend :$PortFrontend'; " +
                "`$env:Path = '$nodeDir;' + `$env:Path; " +
                "`$env:BACKEND_URL = 'http://127.0.0.1:$PortBackend'; " +
                "Set-Location '$frontend'; " +
                $langkahBuild +
                "& '$npm' run start -- -p $PortFrontend"
    Start-Process powershell -ArgumentList "-NoExit", "-Command", $perintah
    if ($perluBuild) { Write-Host "Frontend dibuka di jendela baru (build dulu, sekitar 1 menit)." }
    else { Write-Host "Frontend dibuka di jendela baru." }
}

# 3. Backend publik (opsional) untuk frontend di Vercel (spk.oelas.my.id).
#    Port https 8443 supaya tidak menimpa Funnel Oelas lama di 443.
if ($Publik) {
    $tailscale = "C:\Program Files\Tailscale\tailscale.exe"
    if (Test-Path $tailscale) {
        & $tailscale funnel --bg --https=8443 $PortBackend
    } else {
        Write-Host "Tailscale tidak ditemukan; link publik tidak dibuka."
    }
}

Write-Host ""
Write-Host "Buka http://localhost:$PortFrontend setelah jendela frontend menulis 'Ready'."
