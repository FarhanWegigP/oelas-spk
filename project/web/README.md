# Web Oelas ("Dari Ulasan ke Aksi")

Link Google Maps → ulasan → label per aspek (IndoBERT) → ringkasan → rencana aksi (LLM) → dashboard.

Catatan lengkap (tech stack, pipeline, sistem rekomendasi, desain, keterbatasan): `catatan_sistem_web.md` di root repo.

- `backend/`: FastAPI (Python): scraper, pipeline, LLM, API.
- `frontend/`: Next.js + Tailwind + shadcn/ui.

Model dan `src/` tidak diubah. Backend mengimpor `project/src/predict.py` apa adanya.

## Pasang (sekali saja)

Jalankan di PowerShell dari folder `project/`.

```powershell
# Backend
python -m venv .venv-web
.\.venv-web\Scripts\python -m pip install -r web\backend\requirements-web.txt
.\.venv-web\Scripts\python -m playwright install chromium

# Frontend (butuh Node LTS)
cd web\frontend
npm install
```

Isi `project/.env` (file ini tidak di-commit):

```
GROQ_API_KEY=...        # LLM utama
GEMINI_API_KEY=...      # cadangan
# opsional:
# LLM_PROVIDER=groq     # groq (default) atau gemini
# GROQ_MODEL=openai/gpt-oss-120b
# GEMINI_MODEL=gemini-4-argon
```

## Menjalankan

Dari folder `project\web`:

```powershell
.\jalankan.ps1            # backend + frontend, masing-masing di jendela PowerShell sendiri
.\jalankan.ps1 -Build     # build ulang frontend dulu (wajib setelah kode frontend diubah)
.\jalankan.ps1 -Publik    # sekalian buka link publik lewat Tailscale Funnel
```

Kalau skrip ditolak: `powershell -ExecutionPolicy Bypass -File .\jalankan.ps1`. Buka http://localhost:3000. Backend memuat model sekali saat startup (beberapa detik). Menghentikan: tutup kedua jendela.

Frontend memanggil `/api/...` di domain yang sama; Next meneruskannya ke `127.0.0.1:8000` (`next.config.ts`).

## Tes

```powershell
# dari project\web\backend
..\..\.venv-web\Scripts\python -m pytest -q
```

Scraper bisa dijalankan sendiri:

```powershell
..\..\.venv-web\Scripts\python scraper.py "<link maps>" --periode 3 --out tmp\hasil.json --headful
```

## API

| Endpoint | Isi |
|---|---|
| `POST /api/analisis` `{url, periode_bulan: 1\|3\|6\|12\|null}` | mulai job scraping → `{job_id}`; `null` = semua ulasan (maks. 1.000) |
| `POST /api/tempel` | mulai job dari ulasan yang disalin pengguna (tab-nya sedang disembunyikan) |
| `GET /api/chrome` | scraping otomatis siap atau tidak |
| `POST /api/demo` `{tempat}` | mulai job dari tempat contoh → `{job_id}` |
| `GET /api/job/{job_id}` | `{status, progres, hasil, error}`; di-polling tiap 2 detik |
| `GET /api/demo/tempat` | daftar tempat contoh |
| `GET /api/info-model` | angka evaluasi model (tidak dipakai web lagi) |

Status job: `antre → scraping → menyaring → melabeli → rekomendasi → selesai | gagal`.

## Aturan yang dijaga kode

- Scraper hanya membaca teks ulasan, rating, dan tanggal. Nama, foto, dan profil pengulas tidak dibaca.
- Semua angka (proporsi, skor prioritas, rating) dihitung kode dari keluaran model.
- Keluaran LLM divalidasi: aspek harus valid dan cukup data, kutipan harus ada di input, angka di ringkasan/masalah/kekuatan harus berasal dari input. Urutan aksi diatur ulang mengikuti prioritas dari kode.
- Aspek dengan `disebut < 5` → "data belum cukup". Kurang dari 10 ulasan lolos saringan → peringatan.
- Saringan sebelum model: kosong, < 3 kata, duplikat, bukan bahasa Indonesia (aturan sama dengan notebook 01: yang dibuang hanya yang terdeteksi bahasa Inggris). Teks tidak dinormalisasi.

## Masalah yang diketahui

- **Scraping Google Maps butuh login.** Sesi Google admin disimpan di profil Chrome `backend/tmp/chrome-login/` (login sekali: `python scraper.py --login`, cek: `--cek-login`). Scraper membuka jendela Chrome biasa di server dan tidak mencoba melewati deteksi bot. Kalau sesi habis, web menyarankan tab "Tempat contoh".
- Mode demo memakai `data/interim/d1_kuliner.csv` yang tidak punya tanggal, jadi filter periode tidak berlaku di mode demo.
