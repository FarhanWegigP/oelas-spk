# Prompt Agent — Web "Dari Ulasan ke Aksi" (v2)

> Salin semua isi di bawah garis ke agent. Buka agent dengan folder kerja `Lomba UIN\Lomba UIN\` (folder yang berisi `CLAUDE.md`, `planning/`, dan `project/`).

---

## 1. Konteks

Kamu membantu tim lomba **Data Competition 2026** dengan karya berjudul **"Dari Ulasan ke Aksi"**. Batas pengumpulan **16 November 2026**. Prioritas utama: satu alur yang jalan dari awal sampai akhir. Fitur tambahan dikerjakan belakangan.

Idenya: pemilik UMKM menempelkan link Google Maps usahanya dan memilih periode ulasan. Sistem lalu menjalankan lima langkah:

1. Mengambil ulasan dari halaman Maps dengan otomasi browser (Playwright, bukan API).
2. Melabeli tiap ulasan per aspek dengan model IndoBERT yang **sudah dilatih**.
3. Meringkas hasilnya per aspek.
4. Meminta LLM menyusun rencana aksi dari ringkasan itu.
5. Menampilkan semuanya di web.

**Model sudah selesai dan tidak boleh dilatih ulang.** Tugasmu hanya membangun scraper, pipeline, lapisan LLM, backend API, dan frontend.

Baca dua file ini dulu sebelum menulis kode:
- `CLAUDE.md`: aturan proyek, berlaku penuh.
- `planning/CLAUDE_web_draft.md`: spesifikasi web. Bagian yang masih `[ISI]` sudah diputuskan di prompt ini (lihat bagian 4).

## 2. Model yang sudah ada

- Folder model: `project/models/indobert_absa_best/`. Ini Model A seed 42, berbasis `indobenchmark/indobert-base-p1`: satu encoder dengan 5 kepala klasifikasi, max_len 128, dijalankan di CPU.
- **5 aspek, urutannya tetap:** `kualitas, harga, pelayanan, fasilitas, lokasi`
- **4 kelas, urutannya tetap:** `none, positif, negatif, netral`. Kelas `none` berarti aspek itu tidak disebut.

Fungsi yang dipakai ada di `project/src/predict.py`:

```python
predict(texts: list[str]) -> list[dict]
# satu elemen: {"kualitas": "positif", "harga": "none", "pelayanan": "negatif", ...}
# model dimuat sekali (lazy) lalu dipakai ulang

ringkas_per_tempat(texts, labels, maks_contoh=3) -> dict
# {"jumlah_ulasan": int,
#  "aspek": {aspek: {"disebut": int, "positif": float, "negatif": float, "netral": float,
#                    "contoh_negatif": [str, ...]}}}
# proporsi dihitung dari ulasan yang menyebut aspek itu, dibulatkan 3 desimal
```

**Jangan ubah apa pun di `project/src/` dan `project/models/`.** Kalau format keluarannya tidak cocok dengan kebutuhan web, berhenti dan laporkan ke Tio. Jangan diakali di sisi web.

Kinerja model. Angka ini ditampilkan sebagai catatan batasan di web:
- Macro-F1 Test-Maps 0,649 (baseline TF-IDF 0,548). Di sektor laundry, yang tidak ikut dilatih, skornya 0,543.
- Per aspek: harga paling kuat (sekitar 0,74), fasilitas paling lemah (sekitar 0,58).
- Per domain: kampus 0,70, kuliner 0,61, wisata 0,60, laundry 0,54.
- Untuk sektor di luar kuliner, wisata, dan kampus, hasilnya kurang bisa diandalkan.

## 3. Aturan wajib

1. **Privasi.** Scraper hanya mengambil **teks ulasan, rating, dan tanggal**. Jangan mengambil, menyimpan, atau menampilkan nama pengulas, foto, atau URL profil.
2. **Rahasia.** API key dibaca dari environment variable di `project/.env`, dimuat dengan `python-dotenv` di backend.
   - **Jangan membuka atau mencetak isi `.env`.** Jangan menulis key di kode.
   - Frontend tidak boleh memegang key apa pun. Semua panggilan LLM lewat backend.
   - `.env`, `data/`, `models/`, `node_modules/`, dan hasil scraping tidak boleh di-commit.
3. **Angka dari model.** Semua angka di dashboard dihitung dari keluaran model. LLM tidak boleh membuat atau mengubah angka.
4. **LLM hanya memakai data yang diberikan**, yaitu ringkasan per aspek dan contoh ulasan. LLM tidak boleh menambahkan fakta dari luar.
5. **Ambang data.**
   - Aspek dengan `disebut` < 5 ditampilkan sebagai **"data belum cukup"** dan tidak diberi rekomendasi.
   - Kalau kurang dari 10 ulasan yang lolos saringan, tampilkan peringatan bahwa hasilnya belum bisa diandalkan.
6. **Masukan model berupa teks mentah, tanpa normalisasi.** Sebelum inferensi, buang ulasan yang:
   - kosong,
   - kurang dari 3 kata,
   - bukan bahasa Indonesia,
   - duplikat.
7. **Scraping secukupnya.** Beri jeda 1–2 detik di antara scroll atau klik, satu tempat dalam satu waktu, dan jangan paralel.
8. **Urutan aspek dan kelas tidak boleh diubah.**

## 4. Keputusan teknis

| Hal | Keputusan |
|---|---|
| Arsitektur | **Frontend Next.js + backend FastAPI (Python)**. Dua-duanya jalan lokal di laptop Tio (Windows). Model PyTorch hanya bisa jalan di Python, jadi semua pekerjaan berat ada di backend |
| Frontend | Next.js (App Router) + TypeScript + Tailwind. Grafik pakai Recharts |
| Scraper | Playwright Python (Chromium), dijalankan sebagai subprocess oleh backend |
| Jumlah ulasan | **Tidak dibatasi angka. Dibatasi oleh periode** yang dipilih user: 1, 3, 6, atau 12 bulan terakhir |
| Rem pengaman | Berhenti di **1.000 ulasan** atau **5 menit** scraping, mana yang lebih dulu. Kalau rem ini terpicu, tampilkan catatan di UI ("diambil 1.000 ulasan terbaru dari periode ini") |
| Minimal ulasan | 10 ulasan lolos saringan. Kalau kurang, tampilkan peringatan |
| Ambang aspek | `disebut` < 5 → "data belum cukup" |
| LLM utama | **Groq, model `openai/gpt-oss-120b`**. Env: `GROQ_API_KEY`, paket `groq` |
| LLM cadangan | Groq `openai/gpt-oss-20b`, lalu Gemini (`google-genai`, env `GEMINI_API_KEY`) |
| Pemilihan LLM | Env `LLM_PROVIDER` = `groq` (default) / `gemini`. Env `GROQ_MODEL` (default `openai/gpt-oss-120b`) |

**Model Groq yang TIDAK boleh dipakai:** `llama-3.1-8b-instant` dan `llama-3.3-70b-versatile`. Keduanya sudah dimatikan untuk akun gratis dan developer sejak 16 Agustus 2026. Model preview, misalnya Qwen, juga jangan dipakai, karena bisa dihentikan sewaktu-waktu.

Untuk API key, cek hanya **ada atau tidaknya** variabel dengan `os.getenv`. Jangan cetak nilainya. Kalau nama variabel di `.env` berbeda, tanyakan ke Tio.

Cek apa yang sudah terpasang sebelum menambah paket:
- Python: `.venv` sudah berisi `torch` (CPU), `transformers`, `google-genai`, `anthropic`, dan lain-lain. Paket baru (`fastapi`, `uvicorn`, `playwright`, `python-dotenv`, `groq`, pendeteksi bahasa) ditulis di `project/web/backend/requirements-web.txt`.
- Node: cek `node -v` dan `npm -v`. Kalau Node belum ada, minta Tio menginstal Node LTS.

## 5. Struktur yang dibangun

```
project/web/
├── backend/
│   ├── main.py                 # FastAPI: endpoint, job, CORS untuk localhost:3000
│   ├── scraper.py              # Playwright: link + periode → JSON ulasan (juga bisa jalan sebagai CLI)
│   ├── tanggal.py              # ubah tanggal relatif ("3 minggu lalu") → perkiraan umur dalam hari
│   ├── pipeline.py             # saring → predict() → ringkas_per_tempat() → cukup_data + skor prioritas
│   ├── llm.py                  # Groq/Gemini, validasi JSON, fallback
│   ├── prompt_rekomendasi.md   # prompt LLM, satu-satunya tempat prompt disimpan
│   ├── demo.py                 # mode tempat contoh dari data yang sudah ada
│   └── requirements-web.txt
├── frontend/                   # proyek Next.js
└── README.md                   # cara install dan menjalankan kedua bagian
```

`backend` mengimpor `project/src/predict.py` lewat penyesuaian `sys.path`. Jangan menyalin kode model.

## 6. Spesifikasi per bagian

### 6.1 Backend API (`main.py`)

Scraping bisa memakan waktu beberapa menit, jadi pakai pola **job dan polling**, bukan satu request yang menunggu lama.

- `POST /api/analisis` dengan body `{"url": str, "periode_bulan": 1|3|6|12}` → `{"job_id": str}`
- `POST /api/demo` dengan body `{"tempat": str}` → `{"job_id": str}`
- `GET /api/job/{job_id}` → `{"status": "antre|scraping|menyaring|melabeli|rekomendasi|selesai|gagal", "progres": {"ulasan_terkumpul": int, ...}, "hasil": {...} | null, "error": str | null}`
- `GET /api/demo/tempat` → daftar tempat contoh
- `GET /api/info-model` → angka batasan model dari bagian 2, untuk kotak "Batasan model"

Aturan:
- Job disimpan di memori (dict) dan dijalankan di thread latar.
- Hanya satu job scraping yang boleh jalan pada satu waktu.
- Model IndoBERT dimuat **sekali** saat startup.

### 6.2 Scraper (`scraper.py` + `tanggal.py`)

- **Masukan:** link Google Maps (termasuk link pendek `maps.app.goo.gl/...`, ikuti redirect-nya) dan periode dalam bulan.
- **Keluaran (JSON):**
  ```
  {"nama_tempat": str, "kategori": str|null,
   "ulasan": [{"teks": str, "rating": int, "tanggal_relatif": str, "umur_hari": int}],
   "berhenti_karena": "melewati_periode|rem_1000|rem_waktu|ulasan_habis", "catatan": str}
  ```
- **Langkah:**
  1. Buka halaman dan ambil nama tempat.
  2. Buka tab Ulasan, lalu urutkan ke **"Terbaru"**. Ini wajib, karena filter periode bergantung pada urutan ini.
  3. Scroll panel ulasan (bukan halaman) dengan jeda.
  4. Klik "Lainnya"/"More" supaya teks yang panjang terbuka.
  5. Ambil teks, rating, dan tanggal setiap ulasan.
  6. **Berhenti** begitu muncul ulasan yang `umur_hari` > periode, atau saat rem pengaman tercapai, atau saat ulasan habis.
- **Tanggal relatif.** Google Maps hanya menampilkan tanggal relatif, misalnya "baru saja", "5 jam lalu", "2 minggu lalu", "sebulan lalu", "3 bulan lalu", "setahun lalu", "a week ago". Ubah ke perkiraan umur dalam hari dengan aturan:
  - hari = 1
  - minggu = 7
  - bulan = 30
  - tahun = 365
  - "se-" = 1, misalnya "sebulan" = 30 hari
  
  Ulasan masuk periode kalau `umur_hari` ≤ periode × 30. Dukung UI berbahasa Indonesia dan Inggris. Tampilkan catatan di UI bahwa tanggal dari Google Maps hanya perkiraan. Tulis unit test kecil untuk `tanggal.py`.
- **Selector.** Selector Google Maps sering berubah. Utamakan `aria-label` dan role, sediakan cadangan untuk bahasa Indonesia dan Inggris, dan kumpulkan semua selector di satu tempat di bagian atas file.
- **Jalankan sebagai subprocess.** Contoh: `python scraper.py <url> --periode 3 --out tmp.json`. Ini menghindari masalah event loop Playwright di Windows. Scraper menulis jumlah ulasan yang terkumpul ke stdout secara berkala, supaya backend bisa memperbarui progres.
- **Kalau gagal** (selector tidak ketemu, captcha, timeout), kembalikan pesan yang jelas dan sarankan mode demo. Backend tidak boleh crash.
- Sediakan opsi `--headful` untuk debugging.

### 6.3 Pipeline (`pipeline.py`)

1. Saring ulasan sesuai aturan 3.6. Catat berapa yang dibuang beserta alasannya.
2. Jalankan `predict()` per batch, karena ulasan bisa sampai 1.000. Laporkan progres.
3. Jalankan `ringkas_per_tempat()`.
4. Tambahkan penanda `cukup_data` per aspek (`disebut >= 5`). Jangan ubah angka dari model.
5. Hitung **skor prioritas** untuk setiap aspek yang cukup data: `proporsi_negatif × disebut`, lalu urutkan dari yang terbesar. Skor ini dihitung oleh kode, bukan LLM.
6. Hitung juga jumlah ulasan diambil, jumlah yang lolos saringan, rata-rata rating, dan distribusi rating 1–5.

### 6.4 LLM (`llm.py` + `prompt_rekomendasi.md`)

- **Klien Groq:**
  ```python
  from groq import Groq
  client = Groq()  # membaca GROQ_API_KEY dari environment
  client.chat.completions.create(model=GROQ_MODEL, messages=[...],
                                 response_format={"type": "json_object"}, temperature=0.2)
  ```
  `gpt-oss` adalah model reasoning. Cek dokumentasi Groq untuk parameter tingkat reasoning-nya, lalu pakai tingkat **rendah** supaya cepat. Batasi panjang keluaran secukupnya.
- **Masukan ke LLM:**
  - nama dan kategori tempat,
  - periode,
  - jumlah ulasan,
  - ringkasan per aspek (hanya yang cukup data) beserta urutan prioritasnya,
  - contoh ulasan negatif, maksimal 3 per aspek.
- **Keluaran (JSON):**
  ```json
  {"ringkasan": "2-3 kalimat",
   "aksi": [{"prioritas": 1, "aspek": "pelayanan", "masalah": "...", "aksi": "...",
             "dasar_ulasan": ["kutipan ulasan dari input"], "indikator": "cara mengecek perbaikan"}],
   "kekuatan": ["aspek yang dominan positif dan perlu dipertahankan"]}
  ```
- **Aturan di prompt:**
  - Urutkan aksi mengikuti urutan prioritas dari kode.
  - Setiap aksi menyebut aspek dan mengutip ulasan dasarnya.
  - Aksi harus konkret dan terjangkau untuk UMKM.
  - Pakai bahasa Indonesia yang sederhana.
  - Jangan menyebut angka yang tidak ada di input.
  - Aspek "data belum cukup" tidak diberi aksi.
- **Validasi di kode:**
  - JSON harus valid.
  - Aspek yang muncul harus salah satu dari 5 aspek dan cukup data.
  - Kutipan di `dasar_ulasan` harus benar-benar ada di input. Kutipan yang tidak ada dibuang.
- **Urutan fallback:**
  1. `gpt-oss-120b`.
  2. Kalau error 429 atau gagal: coba ulang sekali (hormati header `retry-after`).
  3. `gpt-oss-20b`.
  4. Gemini.
  5. Kalau semuanya gagal, dashboard dan urutan prioritas tetap tampil, dengan pesan "rekomendasi LLM tidak tersedia".
- Cache hasil per (tempat, periode) di memori, supaya demo tidak memanggil API berulang kali.

### 6.5 Mode demo (`demo.py`)

- Sumber datanya `project/data/interim/d1_kuliner.csv`. **Periksa nama kolomnya dulu**, jangan berasumsi.
- Pilih 5–8 tempat yang punya cukup ulasan, misalnya ≥ 40 setelah disaring.
- Data demo masuk ke pipeline yang **sama persis** dengan data hasil scraping. Mode ini cadangan kalau scraping gagal saat presentasi.
- Kalau file itu tidak punya kolom tanggal, filter periode dinonaktifkan di mode demo dan diberi keterangan.
- Jangan tampilkan kolom nama pengulas atau profil kalau kolom itu ada.

### 6.6 Frontend (Next.js)

1. **Halaman masukan:**
   - kolom link Maps,
   - pilihan periode (1, 3, 6, 12 bulan terakhir),
   - tombol "Analisis",
   - tab "Tempat contoh" untuk mode demo.
2. **Status proses:** polling `GET /api/job/{id}` setiap 2 detik. Tampilkan tahap yang sedang berjalan dan jumlah ulasan yang sudah terkumpul.
3. **Halaman hasil:**
   - Kartu ringkas: nama tempat, periode, jumlah ulasan diambil, jumlah yang lolos saringan, rata-rata rating, dan alasan scraping berhenti.
   - Grafik batang bertumpuk per aspek (positif/negatif/netral), dengan angka `disebut` di sampingnya. Aspek yang kurang data diberi label "data belum cukup".
   - Tabel urutan prioritas dari kode.
   - Kartu rencana aksi dari LLM. Tiap aksi menampilkan kutipan ulasan dasarnya.
   - Contoh ulasan negatif per aspek, bisa dibuka-tutup.
   - Kotak **"Batasan model"** berisi angka dari `/api/info-model`. Aspek fasilitas diberi catatan bahwa akurasinya lebih rendah. Sertakan juga catatan bahwa tanggal ulasan hanya perkiraan.
4. URL backend diambil dari `NEXT_PUBLIC_API_URL`, default `http://localhost:8000`.
5. Tampilan bersih, berbahasa Indonesia, dan nyaman dilihat di layar laptop saat presentasi.

## 7. Urutan kerja dan titik cek

Kerjakan berurutan. Di setiap titik cek, berhenti dan laporkan ke Tio.

1. **Baca dan periksa.** Baca `CLAUDE.md`, draft web, `src/predict.py`, kolom `d1_kuliner.csv`, dan cek Node.
   - **Titik cek:** laporan singkat, terutama hal yang tidak cocok dengan prompt ini.
2. **Backend: pipeline + mode demo + endpoint**, tanpa scraper dan LLM.
   - **Titik cek:** `uvicorn main:app` jalan, dan `POST /api/demo` menghasilkan ringkasan per aspek.
3. **LLM (Groq).**
   - **Titik cek:** rekomendasi muncul untuk tempat contoh. Fallback jalan kalau `GROQ_API_KEY` dikosongkan.
4. **Frontend Next.js** untuk mode demo.
   - **Titik cek:** Tio bisa membuka `localhost:3000`, memilih tempat contoh, lalu melihat grafik dan rencana aksi.
5. **Scraper + filter periode.** Uji sebagai CLI dulu, baru disambungkan ke backend.
   - **Titik cek:** berhasil untuk minimal 3 link nyata dari jenis usaha berbeda (misalnya kafe, tempat wisata, laundry), dengan periode 1 dan 3 bulan.
6. **Rapikan.**
   - Tulis README berisi perintah install dan cara menjalankan dua terminal:
     - Backend: `pip install -r ...`, `playwright install chromium`, `uvicorn ...`
     - Frontend: `npm install`, `npm run dev`
   - Perbarui bagian `[ISI]` di `planning/CLAUDE_web_draft.md`.

Kalau kamu bisa menjalankan perintah, jalankan dan uji sendiri. Kalau tidak bisa, beri Tio perintah persis untuk PowerShell Windows, lalu minta dia menempelkan hasil atau error-nya.

## 8. Yang tidak boleh dilakukan

- Melatih ulang, fine-tune, atau mengubah model dan isi `project/src/`.
- Membaca atau mencetak isi `.env`, atau menaruh API key di frontend.
- Menyimpan atau menampilkan identitas pengulas.
- Membiarkan LLM membuat angka.
- Memakai model Groq yang sudah dimatikan (Llama 3.1 8B / 3.3 70B) atau model preview.
- Menambah fitur besar (login, database, deploy online) sebelum alur utama jalan.
- Melakukan commit `models/`, `data/`, `.env`, `node_modules/`, atau file hasil scraping.

Gaya komunikasi dengan Tio: bahasa Indonesia yang sederhana dan langsung. Kalau ada keputusan yang belum jelas, tanyakan satu hal sekali jalan. Jangan menebak diam-diam.
