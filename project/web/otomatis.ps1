# Menjalankan web Oelas otomatis setiap kali login Windows, tanpa jendela, dan menyalakan ulang
# backend/frontend kalau salah satunya mati (dicek tiap menit).
#
# Pakai (dari folder project\web):
#   .\otomatis.ps1 -Pasang   -> daftarkan ke Startup Windows + langsung jalankan sekarang
#   .\otomatis.ps1 -Copot    -> hapus dari Startup + hentikan backend, frontend, dan penjaga
#   .\otomatis.ps1 -Status   -> cek apa yang sedang jalan
#   .\otomatis.ps1           -> jalankan penjaga (ini yang dipanggil Startup; biasanya tidak perlu manual)
#
# Log: project\web\log\  (backend.log, frontend.log, penjaga.log)
# Setelah kode frontend diubah: .\otomatis.ps1 -Copot, lalu .\jalankan.ps1 -Build sekali, lalu .\otomatis.ps1 -Pasang.

param(
    [switch]$Pasang,
    [switch]$Copot,
    [switch]$Status
)

$web = $PSScriptRoot
$backend = Join-Path $web "backend"
$frontend = Join-Path $web "frontend"
$python = (Resolve-Path (Join-Path $web "..\.venv-web\Scripts\python.exe")).Path
$log = Join-Path $web "log"
$tailscale = "C:\Program Files\Tailscale\tailscale.exe"
# ngrok: jembatan tetap dari Vercel (oelas.vercel.app) ke backend laptop. Token ada di ngrok.yml.
$ngrok = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Recurse -Filter ngrok.exe -ErrorAction SilentlyContinue |
    Select-Object -First 1 -ExpandProperty FullName
$ngrokDomain = "aforementioned-untailed-nydia.ngrok-free.dev"
$startup = [Environment]::GetFolderPath("Startup")
$pintasan = Join-Path $startup "Oelas otomatis.vbs"
New-Item -ItemType Directory -Force $log | Out-Null

$npm = (Get-Command npm.cmd -ErrorAction SilentlyContinue).Source
if (-not $npm) { $npm = "C:\Program Files\nodejs\npm.cmd" }
$env:Path = (Split-Path $npm) + ";" + $env:Path

function Tulis($pesan) {
    $baris = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $pesan"
    Add-Content -Path (Join-Path $log "penjaga.log") -Value $baris -Encoding utf8
}

function Port-Dipakai($port) {
    return [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
}

function Pemilik-Port($port) {
    Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique
}

function Hentikan-Pohon($id) {
    # hentikan proses beserta anak-anaknya (npm -> node)
    Get-CimInstance Win32_Process -Filter "ParentProcessId=$id" -ErrorAction SilentlyContinue |
        ForEach-Object { Hentikan-Pohon $_.ProcessId }
    Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
}

function Penjaga-Lain {
    Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -like "*otomatis.ps1*" -and $_.CommandLine -notlike "*-Pasang*" -and
                       $_.CommandLine -notlike "*-Copot*" -and $_.CommandLine -notlike "*-Status*" -and
                       $_.ProcessId -ne $PID }
}

function Ngrok-Jalan {
    return [bool](Get-CimInstance Win32_Process -Filter "Name='ngrok.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -like "*$ngrokDomain*" })
}

# ------------------------------------------------------------------ -Status
if ($Status) {
    "Penjaga     : " + $(if (Penjaga-Lain) { "jalan" } else { "tidak jalan" })
    "Backend 8000: " + $(if (Port-Dipakai 8000) { "jalan" } else { "mati" })
    "Frontend 3000: " + $(if (Port-Dipakai 3000) { "jalan" } else { "mati" })
    "ngrok       : " + $(if (Ngrok-Jalan) { "jalan (https://$ngrokDomain)" } else { "mati" })
    "Startup     : " + $(if (Test-Path $pintasan) { "terpasang ($pintasan)" } else { "belum dipasang" })
    if (Test-Path $tailscale) { & $tailscale funnel status }
    return
}

# ------------------------------------------------------------------ -Copot
if ($Copot) {
    if (Test-Path $pintasan) { Remove-Item $pintasan -Force; "Dihapus dari Startup." }
    Penjaga-Lain | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    foreach ($port in 8000, 3000) { Pemilik-Port $port | ForEach-Object { Hentikan-Pohon $_ } }
    Get-Process ngrok -ErrorAction SilentlyContinue | Stop-Process -Force
    "Penjaga, backend, dan frontend dihentikan. Link publik Tailscale masih aktif; matikan dengan:"
    "  & '$tailscale' funnel --https=443 off"
    return
}

# ------------------------------------------------------------------ -Pasang
if ($Pasang) {
    # .vbs supaya PowerShell jalan tanpa jendela sama sekali saat login
    $skrip = Join-Path $web "otomatis.ps1"
    $vbs = "CreateObject(""WScript.Shell"").Run ""powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """"$skrip"""""", 0, False"
    Set-Content -Path $pintasan -Value $vbs -Encoding ascii
    "Terpasang di Startup: $pintasan"
    if (-not (Penjaga-Lain)) {
        Start-Process wscript.exe -ArgumentList "`"$pintasan`""
        "Penjaga dijalankan sekarang. Cek beberapa saat lagi dengan: .\otomatis.ps1 -Status"
    } else {
        "Penjaga sudah jalan."
    }
    return
}

# ------------------------------------------------------------------ penjaga
if (Penjaga-Lain) { return }   # sudah ada penjaga lain, cukup satu
Tulis "penjaga mulai"

function Masih-Hidup($proses) {
    return ($null -ne $proses) -and (-not $proses.HasExited)
}

function Nyalakan-Backend {
    $script:prosesBackend = Start-Process -PassThru -FilePath $python -WorkingDirectory $backend -WindowStyle Hidden `
        -ArgumentList "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000" `
        -RedirectStandardOutput (Join-Path $log "backend.log") -RedirectStandardError (Join-Path $log "backend.err.log")
    Tulis "backend dinyalakan"
}

function Nyalakan-Frontend {
    if (-not (Test-Path (Join-Path $frontend ".next\BUILD_ID"))) {
        Tulis "frontend belum di-build, build dulu"
        Start-Process -FilePath $npm -WorkingDirectory $frontend -WindowStyle Hidden -Wait `
            -ArgumentList "run", "build" `
            -RedirectStandardOutput (Join-Path $log "build.log") -RedirectStandardError (Join-Path $log "build.err.log")
    }
    $script:prosesFrontend = Start-Process -PassThru -FilePath $npm -WorkingDirectory $frontend -WindowStyle Hidden `
        -ArgumentList "run", "start", "--", "-p", "3000" `
        -RedirectStandardOutput (Join-Path $log "frontend.log") -RedirectStandardError (Join-Path $log "frontend.err.log")
    Tulis "frontend dinyalakan"
}

$publikSudah = $false
$prosesBackend = $null
$prosesFrontend = $null
while ($true) {
    try {
        # nyalakan ulang hanya kalau port mati DAN proses yang dulu dinyalakan sudah berhenti
        # (supaya backend yang masih memuat model tidak dinyalakan dua kali)
        if (-not (Port-Dipakai 8000) -and -not (Masih-Hidup $prosesBackend)) { Nyalakan-Backend }
        if (-not (Port-Dipakai 3000) -and -not (Masih-Hidup $prosesFrontend)) { Nyalakan-Frontend }
        if ($ngrok -and -not (Ngrok-Jalan)) {
            # satu string dengan tanda kutip: PowerShell 5.1 tidak mengutip argumen ber-spasi ("Lomba UIN")
            Start-Process -FilePath $ngrok -WindowStyle Hidden `
                -ArgumentList "http 8000 --domain $ngrokDomain --log `"$(Join-Path $log 'ngrok.log')`" --log-format logfmt"
            Tulis "ngrok dinyalakan (https://$ngrokDomain)"
        }
        if (-not $publikSudah -and (Test-Path $tailscale)) {
            Start-Sleep -Seconds 20   # beri waktu Tailscale tersambung setelah login
            & $tailscale funnel --bg 3000 *> (Join-Path $log "tailscale.log")
            Tulis "link publik Tailscale dibuka (kode keluar $LASTEXITCODE)"
            $publikSudah = $true
        }
    } catch {
        Tulis "galat: $($_.Exception.Message)"
    }
    Start-Sleep -Seconds 60
}
