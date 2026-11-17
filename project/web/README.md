# Web Oelas SPK

Link Google Maps → ulasan → label per aspek (IndoBERT) → keluhan per aspek (C1–C4) → pilihan aksi (LLM) → penilaian pemilik (biaya, tenaga, fokus usaha) → urutan aksi (AHP–TOPSIS) → rencana rinci 3 aksi teratas (LLM).

Catatan lengkap: `catatan_sistem_spk.md` di root repo (alur, rumus, AHP, TOPSIS, sensitivitas, API, aturan LLM, keterbatasan). Scraper, saringan, desain, dan cara menjalankan Oelas lama ada di `catatan_sistem_web.md`.

- `backend/`: FastAPI (Python): scraper, pipeline, kriteria, LLM, modul SPK (`spk.py`), API.
- `frontend/`: Next.js + Tailwind + shadcn/ui.

Model tidak dilatih ulang. Backend mengimpor `project/src/predict.py` (`predict` dan `predict_proba`).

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
# SIMPAN_HASIL_EVAL=1   # simpan hasil analisis + peringkat ke results/spk/ untuk evaluasi_spk.py
```

## Menjalankan

Dari folder `project\web`:

```powershell
.\jalankan.ps1            # backend :8001 + frontend :3001, masing-masing di jendela PowerShell sendiri
.\jalankan.ps1 -Build     # build ulang frontend dulu (wajib setelah kode frontend diubah)
.\jalankan.ps1 -Publik    # sekalian buka link publik lewat Tailscale Funnel (https port 8443)
```

Buka http://localhost:3001. Port 8001/3001 sengaja beda dari Oelas lama (8000/3000) supaya keduanya bisa jalan bersamaan; ganti dengan `-PortBackend` / `-PortFrontend`. Frontend memanggil `/api/...` di domain yang sama; `app/api/[...path]/route.ts` meneruskannya ke `BACKEND_URL` (diisi `jalankan.ps1`).

## Publik: spk.oelas.my.id

Oelas lama tetap di `oelas.my.id` (project Vercel `oelas`, backend port 8000 lewat ngrok). Oelas SPK terpisah:

| Bagian | Isi |
|---|---|
| Frontend | project Vercel `oelas-spk` → `https://oelas-spk.vercel.app` dan `https://spk.oelas.my.id` |
| Backend | laptop port 8001, dibuka Tailscale Funnel di `https://desktop-hi45see.tail77bb0c.ts.net:8443` (`.\jalankan.ps1 -Publik`) |
| `BACKEND_URL` (Vercel, production) | `https://desktop-hi45see.tail77bb0c.ts.net:8443` |
| DNS (Sumopod, zona `oelas.my.id`) | `CNAME spk → 165c2443947aaa3e.vercel-dns-017.com` |

Deploy ulang frontend SPK setelah kode frontend berubah (dari `project\web\frontend`). Folder `.vercel` di sini masih menunjuk project lama `oelas`, jadi project tujuan **wajib** ditentukan lewat variabel lingkungan supaya `oelas.my.id` tidak tertimpa:

```powershell
$env:VERCEL_ORG_ID = (Get-Content .vercel\project.json | ConvertFrom-Json).orgId
$env:VERCEL_PROJECT_ID = "prj_hG34uawBIkrkPxZBpmLLDN7Rh8de"   # oelas-spk
npx vercel deploy --prod --yes
```

## Tes

```powershell
# dari project\web\backend
..\..\.venv-web\Scripts\python -m pytest -q
```

`test_spk.py` mereproduksi contoh perhitungan di spesifikasi (Warung Kopi X).

## Evaluasi

```powershell
# SIMPAN_HASIL_EVAL=1 di project/.env, jalankan beberapa analisis di web, lalu dari project\web\backend:
..\..\.venv-web\Scripts\python evaluasi_spk.py    # -> project/results/spk/ringkasan_evaluasi.csv
```

## API

| Endpoint | Isi |
|---|---|
| `POST /api/analisis` `{url, periode_bulan: 3\|6\|12\|null}` | mulai job analisis → `{job_id}`; `null` = semua ulasan (maks. 1.000); periode lain → 422 |
| `GET /api/job/{job_id}` | `{status, progres, hasil, error}`; di-polling tiap 2 detik (job analisis dan job rencana) |
| `POST /api/peringkat` | sinkron (< 1 detik): `{job_id, aksi: [{id, c5, c6}], aksi_tambahan: [{judul, aspek, c5, c6}], dihapus: [id], bobot: {preset} \| {level1, level2a[6], level2b}}` → bobot, CR, peringkat TOPSIS, sensitivitas S1–S5 + perturbasi, baseline, rekomendasi kuat. CR > 0,1 → 200 dengan `valid: false` |
| `POST /api/rencana` `{job_id, aksi_teratas: [id]}` | mulai job rencana rinci (maks. 3 aksi) → `{job_id}` |
| `GET /api/chrome` | scraping otomatis siap atau tidak |
| `GET /api/sehat` | cek hidup + ada/tidaknya API key |

Status job analisis: `antre → scraping → menyaring → melabeli → menghitung_kriteria → menyusun_aksi → menunggu_penilaian | gagal`.
Status job rencana: `antre → merinci → selesai | gagal`.

**Dihapus dari Oelas lama:** periode 1 bulan, mode Tempat contoh (`/api/demo`, `/api/demo/tempat`, `demo.py`, `public/contoh/`), mode Salin dari Maps (`/api/tempel`, `PanelTempel.tsx`), dan `/api/info-model`.

## Aturan yang dijaga kode

- Scraper hanya membaca teks ulasan, rating, dan tanggal. Nama, foto, dan profil pengulas tidak dibaca.
- Semua angka (proporsi, C1–C4, bobot, skor, peringkat) dihitung kode dari keluaran model dan isian pemilik.
- LLM hanya menulis teks: kandidat aksi (tepat 2 per aspek cukup data) dan rencana rinci. Keluarannya divalidasi (aspek, kutipan, angka, jumlah aksi, nilai C5/C6, nominal uang). **LLM tidak menentukan urutan aksi.**
- Aspek dengan `disebut < 5` → "data belum cukup", tanpa aksi. Kurang dari 10 ulasan lolos saringan → peringatan. Kurang dari 3 aksi → peringkat tidak dihitung.

## Masalah yang diketahui

- **Scraping Google Maps butuh login.** Sesi Google admin disimpan di profil Chrome `backend/tmp/chrome-login/` (login sekali: `python scraper.py --login`, cek: `--cek-login`). Scraper membuka jendela Chrome biasa di server dan tidak mencoba melewati deteksi bot.
- `public/contoh-hasil.webp` di halaman awal masih tangkapan layar Oelas lama (ada TODO di `FormMasukan.tsx`).
- `backend/evaluasi_rekomendasi.py` milik Oelas lama dan butuh `/api/demo`; hanya jalan di branch `main`.
