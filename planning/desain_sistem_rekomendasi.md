# Desain Sistem Rekomendasi — Dari Ulasan ke Aksi

**Web analisis ulasan Google Maps + rencana aksi untuk UMKM**
Data Competition 2026 · versi 15 November 2026

Dokumen ini fokus pada **bagian web**: pengambilan ulasan, pipeline, LLM rekomendasi, backend, dan dashboard. Bagian model (data, label, training, evaluasi) ada di `desain_model_absa.md`. Dasar ilmiah keputusan ada di `referensi_keputusan_model.md` (K15 untuk pemilihan contoh ulasan).

Isi dokumen ini ditulis dari kode yang ada di `project/web/` per 15 November 2026. Kalau kode berubah, perbarui dokumen ini.

---

## 1. Ringkasan

Pemilik usaha memasukkan link Google Maps tempat usahanya. Sistem:

1. mengambil ulasan terbaru sesuai periode yang dipilih,
2. menyaring ulasan yang tidak layak,
3. melabeli tiap ulasan dengan model IndoBERT ABSA (5 aspek × 4 kelas),
4. menghitung proporsi sentimen dan **urutan prioritas** per aspek (dihitung kode),
5. meminta LLM menyusun **rencana aksi** dari ringkasan itu (LLM tidak boleh membuat angka),
6. menampilkan semuanya di dashboard, termasuk ulasan asli dan batasan model.

Prinsip utama: **angka dari model dan kode, kata-kata dari LLM.** Semua persentase, jumlah, dan urutan prioritas dihitung sebelum LLM dipanggil. LLM hanya menulis ringkasan, masalah, aksi, dan indikator, lalu keluarannya divalidasi.

---

## 2. Tech stack

| Lapisan | Teknologi | Versi | Alasan |
|---|---|---|---|
| Model | IndoBERT ABSA (`indobenchmark/indobert-base-p1`, 5 head) | `models/indobert_absa_best/` | Hasil bagian model; dipakai apa adanya, tidak dilatih ulang |
| Inferensi | PyTorch CPU + Transformers + safetensors | torch 2.15.0+cpu, transformers 5.22.2, safetensors 0.8.0 | Disamakan dengan versi saat training; jalan tanpa GPU |
| Backend | Python 3.12, FastAPI, Uvicorn | — | Satu bahasa dengan model; model dimuat sekali saat startup |
| Scraper | Playwright (Python) + Google Chrome via CDP | — | Google Maps tidak punya API ulasan lengkap yang gratis |
| Saringan bahasa | langdetect | 1.0.9 | Sama dengan notebook 01 (seed 42) |
| LLM utama | Groq `openai/gpt-oss-120b` | SDK `groq` | Cepat, gratis untuk skala lomba, mendukung keluaran JSON |
| LLM cadangan | Groq `openai/gpt-oss-20b`, lalu Gemini `gemini-4-argon` | SDK `google-genai` 2.x | Tetap jalan kalau kuota/limit model utama habis |
| Konfigurasi | python-dotenv, `project/.env` | — | API key tidak pernah ditulis di kode |
| Frontend | Next.js (App Router, Turbopack), React, TypeScript | Next 16.4.6, React 19.3.0 | Dashboard interaktif, mudah dijalankan lokal |
| Gaya | Tailwind CSS 4 (token `@theme`), shadcn/ui (`base-nova`, Base UI), lucide-react | Tailwind 4.3.3 | Komponen aksesibel siap pakai |
| Grafik | Recharts (dimuat `next/dynamic`, tanpa SSR) | 3.10 | Grafik batang bertumpuk per aspek |
| Animasi | motion, tw-animate-css | motion 12 | Transisi tab, status proses |
| Tes | pytest | — | 40 tes lolos (15 Nov 2026) |

Lingkungan: venv `project/.venv-web` (terpisah dari venv model), Node di `project/web/frontend/node_modules`. Semuanya berjalan lokal di satu komputer (backend `:8000`, frontend `:3000`). Belum ada deploy, database, atau login pengguna.

---

## 3. Arsitektur dan alur

```
Browser (Next.js :3000)
   │  POST /api/analisis {url, periode_bulan}
   ▼
FastAPI (:8000) ── buat job ──► thread latar (satu job dalam satu waktu)
                                   │
                                   ├─ 1. scraper.py (subprocess) ──► Chrome profil login (CDP)
                                   │        stdout: TEMPAT / PROGRES / GAGAL → progres job
                                   ├─ 2. pipeline.saring()
                                   ├─ 3. src.predict.predict()  (batch 32)
                                   ├─ 4. ringkas_per_tempat() + cukup_data + prioritas
                                   └─ 5. llm.buat_rekomendasi() ──► Groq / Gemini
   ▲
   │  GET /api/job/{id} tiap 2 detik (polling)
Browser menampilkan status, lalu hasil
```

**Pola job + polling.** POST mengembalikan `job_id`. Job disimpan di memori (dict, maks. 50) dan dijalankan di thread latar. Kunci global `kunci_kerja` memastikan hanya satu scraping/inferensi berjalan pada satu waktu (aturan "satu tempat dalam satu waktu, tidak paralel").

**Status job:** `antre` → `scraping` → `menyaring` → `melabeli` → `rekomendasi` → `selesai` / `gagal`. Progres yang dilaporkan: `nama_tempat`, `ulasan_terkumpul`, `ulasan_lolos`, `ulasan_dilabeli`.

**Scraper sebagai subprocess.** Playwright sync tidak cocok dengan event loop Uvicorn di Windows, jadi scraper dijalankan sebagai proses terpisah. Hasilnya ditulis ke file JSON sementara. Ada penjaga waktu (5 menit + 2 menit) yang mematikan proses kalau macet.

**Model dimuat sekali** di `lifespan` FastAPI, bukan per permintaan. Kode model diimpor dari `project/src/predict.py` lewat `sys.path`, tidak disalin. `project/src/` dan `project/models/` tidak diubah sama sekali.

---

## 4. Sumber ulasan

| Mode | Endpoint | Status di UI | Keterangan |
|---|---|---|---|
| **Link Google Maps** | `POST /api/analisis` | Tab utama | Scraping otomatis lewat Chrome profil login |
| **Tempat contoh** | `POST /api/demo` | Tab kedua | 6 tempat dari D1 kuliner, tanpa scraping |
| **Salin dari Maps** | `POST /api/tempel` | Disembunyikan (kode masih ada) | Bookmarklet di browser pengguna menyalin ulasan yang tampil, lalu ditempel |

### 4.1 Mode demo

- Sumber: `project/data/interim/d1_kuliner.csv` (kolom `text`, `rating`, `place_name` saja).
- Pilihan tetap, tidak acak: 3 tempat dengan ulasan terbanyak + 3 tempat dengan rata-rata rating terendah, semuanya ≥ 40 ulasan.
- Data ini tidak punya tanggal, jadi filter periode tidak berlaku.
- Masuk ke pipeline yang sama persis dengan hasil scraping.

### 4.2 Mode salin (cadangan)

Bookmarklet `Salin ulasan Maps` (`frontend/lib/salin.ts`) dijalankan pengguna di halaman Google Maps miliknya. Bookmarklet membaca teks, rating, dan tanggal dari kartu ulasan yang sedang tampil (maks. 1.000), lalu menyalin JSON ke clipboard. Nama pengulas tidak dibaca. Backend menerapkan filter periode memakai tanggal relatif yang ikut tersalin.

---

## 5. Scraper (`backend/scraper.py`)

### 5.1 Masalah login Google

Sejak 2025/2026, Google Maps membatasi tampilan untuk browser yang belum login:
- mode headless tidak menampilkan tab Ulasan,
- tanpa login, mengurutkan ke "Terbaru" memunculkan dialog "Login untuk…",
- Google menolak login dari browser yang dijalankan Playwright ("Browser atau aplikasi ini mungkin tidak aman").

**Solusi yang dipakai:** Chrome asli dijalankan dengan profil khusus (`backend/tmp/chrome-login/`) dan `--remote-debugging-port=9222`. Admin login Google **sekali** secara manual di jendela itu. Scraper lalu menyambung lewat CDP (`connect_over_cdp`), membuka satu tab, mengambil ulasan, dan menutup tabnya. Cookie tetap di komputer server, tidak disalin atau dikirim ke mana pun. Folder `tmp/` tidak di-commit.

Perintah admin (dari `project/web/backend`):

```
..\..\.venv-web\Scripts\python scraper.py --login       # buka Chrome untuk login (sekali)
..\..\.venv-web\Scripts\python scraper.py --cek-login   # cek apakah sesi Google tersimpan
```

`sudah_pernah_login()` membaca **nama** cookie `SID` / `__Secure-1PSID` dari salinan database cookie Chrome (nilainya terenkripsi dan tidak disentuh). Kalau sesi tidak ada, pengguna web hanya melihat pesan umum ("Pengambilan ulasan sedang tidak tersedia…"); login tetap tugas admin, bukan pengguna.

### 5.2 Langkah scraping

1. Buka link (link pendek diikuti), tolak cookie banner, paksa `hl=id` supaya tanggal relatif berbahasa Indonesia.
2. Ambil nama tempat dan kategori.
3. Buka tab Ulasan → Urutkan → **Terbaru** (wajib, filter periode bergantung pada urutan ini).
4. Ulangi: klik "Lainnya" pada ulasan panjang, baca kartu baru, scroll panel ulasan.
5. Berhenti kalau salah satu terpenuhi:

| Alasan (`berhenti_karena`) | Kondisi |
|---|---|
| `melewati_periode` | Ulasan pertama yang lebih tua dari periode ditemukan |
| `rem_1000` | 1.000 ulasan terkumpul |
| `rem_waktu` | 300 detik (5 menit) berlalu |
| `ulasan_habis` | 5 kali scroll tanpa ulasan baru |

- Jeda acak **1–2 detik** di antara scroll/klik. Satu tempat dalam satu waktu, tidak paralel.
- Periode: 1, 3, 6, 12 bulan, atau **Semua** (`0`/kosong = semua, tetap maks. 1.000 ulasan terbaru).
- Tanggal relatif ("3 minggu lalu") diubah ke umur hari oleh `tanggal.py` (bulan = 30 hari, tahun = 365 hari), jadi batas periode hanya perkiraan.
- Semua selector dikumpulkan di bagian atas file karena tampilan Google Maps sering berubah.

### 5.3 Privasi

Yang dibaca **hanya** teks ulasan, rating, dan tanggal relatif. Nama pengulas, foto, dan URL profil tidak dibaca, tidak disimpan, dan tidak ditampilkan.

### 5.4 Protokol ke backend

Scraper menulis baris ke stdout: `TEMPAT <nama>`, `PROGRES <n>`, `GAGAL <pesan>`, `SELESAI …`. Backend membacanya untuk memperbarui progres job dan menampilkan pesan gagal yang bisa dimengerti pengguna.

---

## 6. Pipeline (`backend/pipeline.py`)

### 6.1 Saringan

| Alasan dibuang | Aturan |
|---|---|
| `kosong` | Teks kosong (ulasan hanya bintang) |
| `kurang_3_kata` | < 3 kata |
| `duplikat` | Teks persis sama dengan ulasan sebelumnya |
| `bukan_indonesia` | langdetect (seed 42) mendeteksi `en`. Bahasa lain tidak dibuang karena langdetect sering salah pada ulasan Indonesia yang pendek atau gaul (aturan sama dengan notebook 01) |

**Teks masuk model apa adanya, tanpa normalisasi** (sesuai cara model dilatih).

### 6.2 Pelabelan dan ringkasan

- `predict(texts)` dipanggil per batch 32; progres dilaporkan per batch.
- `ringkas_per_tempat()` dari bagian model menghasilkan `disebut`, `positif`, `negatif`, `netral` (proporsi dari ulasan yang menyebut aspek) per aspek. Angka ini **tidak diubah**.
- Urutan aspek (`kualitas, harga, pelayanan, fasilitas, lokasi`) dan kelas (`none, positif, negatif, netral`) tidak diubah.

### 6.3 Ambang data

| Parameter | Nilai | Akibat |
|---|---|---|
| `MIN_ULASAN` | 10 | Kurang dari ini → peringatan "hasil belum bisa diandalkan" |
| `MIN_DISEBUT` | 5 | Aspek disebut < 5 → "data belum cukup", tanpa prioritas dan tanpa rekomendasi |

### 6.4 Skor prioritas

```
skor = proporsi_negatif × jumlah_disebut
```

Hanya untuk aspek yang cukup data, diurutkan dari skor terbesar (urutan aspek baku sebagai penentu kalau skor sama). Dihitung kode, bukan LLM. Rumus ini mengutamakan keluhan yang **sering** muncul, bukan sekadar persentase tinggi dari sedikit ulasan.

### 6.5 Contoh ulasan negatif untuk LLM (K15)

Per aspek dipilih 5 kutipan (`pilih_contoh_negatif`):
1. kandidat = ulasan berlabel negatif untuk aspek itu, ≥ 5 kata,
2. urut rating terendah dulu, lalu teks lebih panjang (dibatasi 80 kata),
3. anti-kembar: lewati kandidat dengan kemiripan Jaccard kata > 0,35 terhadap kutipan yang sudah dipilih (gagasan MMR).

Persentase tetap dihitung dari **semua** ulasan; yang dipilih hanya kutipan. Alasan dan hasil percobaannya ada di K15.

### 6.6 Bentuk hasil

`jumlah` (diambil/lolos/dibuang per alasan), `rating` (rata-rata dan distribusi 1–5), `ringkasan`, `cukup_data`, `prioritas`, `peringatan`, `ambang`, `ulasan` (teks + rating + tanggal + label, tanpa identitas pengulas), ditambah `tempat`, `sumber`, `periode_bulan`, `scraping`, dan `rekomendasi` dari backend.

---

## 7. LLM rekomendasi (`backend/llm.py`, `backend/prompt_rekomendasi.md`)

### 7.1 Rantai model

| Urutan | Penyedia / model | Percobaan |
|---|---|---|
| 1 | Groq `openai/gpt-oss-120b` | 2 (coba ulang sekali, menghormati `retry-after` maks. 20 detik) |
| 2 | Groq `openai/gpt-oss-20b` | 1 |
| 3 | Gemini `gemini-4-argon` (sama dengan notebook 02) | 1 |

Penyedia tanpa API key dilewati. Urutan bisa dibalik dengan `LLM_PROVIDER=gemini`; model bisa diganti lewat `GROQ_MODEL` / `GEMINI_MODEL` di `.env`.
**Tidak boleh dipakai:** `llama-3.1-8b-instant`, `llama-3.3-70b-versatile`, dan model preview. Dua model llama itu diblokir di kode (`MODEL_TERLARANG`); model preview cukup tidak dipilih.

Parameter: `temperature 0.2`, keluaran `json_object`, `reasoning_effort="low"` (gpt-oss adalah model reasoning), maks. 2.500 token, batas waktu 60 detik per panggilan.

### 7.2 Masukan LLM

Hanya aspek yang cukup data, sudah berurutan prioritas. Per aspek: `urutan`, `aspek`, `disebut`, `persen_positif/negatif/netral` (dibulatkan), dan `contoh_negatif` (dipotong maks. 80 kata per kutipan karena batas token per menit Groq). Ditambah nama tempat, kategori, periode, dan jumlah ulasan.

### 7.3 Aturan di prompt (ringkas)

Pakai hanya data di input; tidak menulis angka baru; satu aksi per aspek, hanya untuk aspek yang punya contoh negatif; urutan mengikuti input; `dasar_ulasan` 1–3 kutipan disalin persis; aksi konkret, murah, bisa dikerjakan UMKM dalam beberapa minggu; ada indikator keberhasilan; `kekuatan` untuk aspek yang banyak dipuji; bahasa sederhana tanpa istilah teknis.

Format keluaran: `{ringkasan, aksi[{prioritas, aspek, masalah, aksi, dasar_ulasan, indikator}], kekuatan[]}`.

### 7.4 Validasi keluaran

| Pemeriksaan | Kalau gagal |
|---|---|
| JSON valid, `ringkasan` tidak kosong, `aksi`/`kekuatan` berupa daftar | Coba model berikutnya |
| Aspek harus ada di input (valid dan cukup data) | Aksi itu dibuang |
| Kutipan `dasar_ulasan` harus substring dari `contoh_negatif` aspek itu (≥ 8 karakter) | Kutipan dibuang; kalau tidak ada yang cocok, aksinya dibuang |
| Urutan aksi | Diatur ulang mengikuti prioritas dari kode |
| Angka di `ringkasan`, `masalah`, `kekuatan` harus ada di input | Seluruh jawaban ditolak, coba model berikutnya |

### 7.5 Cache dan kegagalan

- Cache di memori per hash (nama tempat + periode + masukan): hasil sama tidak memanggil LLM lagi.
- Hasil selalu salah satu dari `ok`, `data_belum_cukup` (tidak ada aspek cukup data), atau `tidak_tersedia` (semua model gagal / tidak ada key). Fungsi tidak pernah melempar error; dashboard tetap menampilkan ringkasan aspek dan prioritas walau rencana aksi gagal.

---

## 8. API backend

| Method | Path | Isi |
|---|---|---|
| POST | `/api/analisis` | `{url, periode_bulan: 1/3/6/12/null}` → `{job_id}`. Hanya link Google Maps (`maps.app.goo.gl`, `goo.gl/maps`, `google.*/maps`, `maps.google.*`) |
| POST | `/api/demo` | `{tempat}` → `{job_id}` |
| POST | `/api/tempel` | `{nama_tempat, periode_bulan, ulasan[{teks, rating, tanggal}]}` (maks. 1.000) → `{job_id}` |
| GET | `/api/job/{id}` | `{status, progres, hasil, error}` |
| GET | `/api/demo/tempat` | Daftar tempat contoh + catatan |
| GET | `/api/info-model` | Angka batasan model, dibaca dari `results/*.csv` dan `info_model.json` (tidak ditulis tangan) |
| GET | `/api/chrome` | `{siap}`: Chrome ada dan sesi Google tersimpan |
| GET | `/api/sehat` | `{ok, llm: {groq, gemini}}` (hanya ada/tidaknya key) |

CORS hanya untuk `localhost:3000` / `127.0.0.1:3000`.

---

## 9. Frontend (`project/web/frontend`)

### 9.1 Tiga tampilan (satu halaman)

| Tampilan | Komponen | Isi |
|---|---|---|
| Masukan | `FormMasukan` | Tab Link Google Maps (link + periode 1/3/6/12 bulan/Semua) dan Tempat contoh |
| Proses | `StatusProses` (+ `LatticeLoader`, `StatusMark`) | Tahap job dan progres, polling tiap 2 detik, tombol batal |
| Hasil | `Hasil` | Lihat 9.2 |

### 9.2 Isi halaman hasil

1. **Ringkas:** nama tempat, jumlah ulasan diambil/lolos/dibuang, rating rata-rata, alasan berhenti scraping, peringatan.
2. **Rencana aksi:** ringkasan LLM, aksi per prioritas (masalah, aksi, kutipan dasar, indikator), "Yang perlu dipertahankan". Nama model LLM ditampilkan.
3. **Sentimen per aspek:** grafik batang bertumpuk positif/netral/negatif (`GrafikAspek`).
4. **Tabel prioritas:** skor, jumlah disebut, % negatif; aspek kurang data ditandai.
5. **Kutipan keluhan per aspek.**
6. **Ulasan pelanggan:** daftar ulasan asli dengan label per aspek, dibagi per halaman, supaya pengguna bisa mengecek sendiri.
7. **Batasan model:** angka dari `/api/info-model` dan catatan (domain latih, potongan 128 token, kelas netral sulit, tanggal relatif).

### 9.3 Prinsip desain

- UI netral terang; **warna hanya untuk data**: positif `#2a78d6`, negatif `#e34948`, netral `#c3c2b7` (divalidasi untuk buta warna dengan validator palet skill dataviz).
- Label selalu ada di samping warna (tidak mengandalkan warna saja); angka memakai `tabular-nums` dan format `id-ID`.
- Tab ARIA dengan navigasi panah, radio native untuk periode, `prefers-reduced-motion` dihormati, umpan balik tekan `scale(0.96)`.
- Bahasa antarmuka Indonesia sederhana, tanpa istilah teknis.
- Frontend tidak memegang API key apa pun; semua panggilan LLM lewat backend.

---

## 10. Aturan wajib yang dijaga kode

| Aturan | Di mana dijaga |
|---|---|
| `project/src/` dan `project/models/` tidak diubah | Diimpor lewat `sys.path` di `pipeline.py` |
| Privasi: hanya teks, rating, tanggal | `scraper.py` (`JS_AMBIL`), `lib/salin.ts`, bentuk hasil `pipeline.py` |
| API key dari `project/.env`, tidak dicetak | `main.py` (`load_dotenv`), `llm.ada_kunci()` hanya cek ada/tidak |
| Angka dari model, LLM tidak membuat angka | `pipeline.py` menghitung; `llm.validasi()` menolak angka asing |
| Aspek disebut < 5 → tanpa rekomendasi | `cukup_data` di `pipeline.py`, `susun_masukan()` di `llm.py` |
| Scraping secukupnya | Jeda 1–2 detik, rem 1.000 ulasan / 5 menit, `kunci_kerja` |
| Tidak di-commit | `.gitignore`: `.env`, `.venv*`, `project/data/`, `project/models/`, `node_modules/`, `.next/`, `backend/tmp/` |

---

## 11. Pengujian

| Jenis | Isi | Hasil |
|---|---|---|
| Unit (pytest) | `test_tanggal.py` (tanggal relatif ID/EN), `test_llm.py` (validasi keluaran LLM), `test_pipeline.py` (pemilihan contoh negatif) | **40 lolos** (dijalankan 15 November 2026) |
| Ujung ke ujung, demo | 6 tempat contoh → hasil + rencana aksi Groq | Jalan |
| Ujung ke ujung, salin | Warung Kopi Klotok, 5 ulasan tanpa login → rencana aksi | Jalan |
| Scraper lewat Chrome CDP | Menyambung, menemukan tempat, membuka tab Ulasan | Jalan; tanpa login berhenti di dialog login (sesuai rancangan) |
| Scraping dengan akun login | 3 link nyata, jenis usaha berbeda | **Belum diuji** |

Perintah: dari `project/web/backend`, `..\..\.venv-web\Scripts\python -m pytest -q`.

---

## 12. Batasan dan masalah terbuka

1. **Ketergantungan pada login Google.** Scraping hanya jalan kalau admin sudah login di Chrome profil khusus. Kalau Google mengubah tampilan atau mengakhiri sesi, scraping berhenti dan perlu login ulang. Selector juga bisa berubah sewaktu-waktu.
2. **Jendela Chrome muncul di server** saat scraping (mode headless tidak dipakai karena Google Maps menyembunyikan tab Ulasan di sana).
3. **`/api/chrome` hanya mengecek nama cookie**, bukan apakah sesi masih berlaku.
4. **Tanggal relatif** membuat batas periode hanya perkiraan.
5. **Indikator dari LLM** masih boleh berisi angka target buatan (validasi angka hanya untuk ringkasan, masalah, kekuatan). Belum diputuskan apakah ini dilarang.
6. **Aksi bisa dibuang validasi** kalau LLM mengubah kutipan; hasilnya jumlah aksi bisa lebih sedikit dari aspek yang bermasalah.
7. **Job di memori:** hilang kalau backend dinyalakan ulang; tidak ada riwayat analisis.
8. **Satu job dalam satu waktu:** pengguna kedua harus menunggu.
9. **Batasan model ikut terbawa:** domain di luar kuliner/wisata/kampus kurang andal, teks dipotong 128 token, kelas netral paling sulit.
10. **Pemilihan kutipan berbasis rating** bisa mengangkat keluhan ekstrem yang jarang terjadi (K15).

---

## 13. Struktur folder

```
project/web/
├── README.md                   # cara pasang, jalankan, API
├── backend/
│   ├── main.py                 # FastAPI: endpoint, job, polling
│   ├── scraper.py              # Playwright + Chrome CDP
│   ├── pipeline.py             # saringan, predict, ringkasan, prioritas, contoh negatif
│   ├── llm.py                  # rantai Groq/Gemini, validasi, cache
│   ├── prompt_rekomendasi.md   # prompt sistem LLM
│   ├── tanggal.py              # tanggal relatif -> umur hari
│   ├── demo.py                 # tempat contoh dari D1
│   ├── test_*.py               # pytest
│   ├── requirements-web.txt
│   └── tmp/                    # profil Chrome login (tidak di-commit)
└── frontend/
    ├── app/                    # layout, halaman, globals.css (token warna)
    ├── components/             # Aplikasi, FormMasukan, StatusProses, Hasil, GrafikAspek, ui/ (shadcn)
    └── lib/                    # api.ts (tipe + pemanggilan), teks.ts, salin.ts
```

---

## 14. Menjalankan

Rincian ada di `project/web/README.md`. Singkatnya, dua terminal:

```
# backend, dari project\web\backend
..\..\.venv-web\Scripts\python -m uvicorn main:app --port 8000

# frontend, dari project\web\frontend
npm run dev
```

Lalu buka `http://localhost:3000`. Sebelum scraping pertama, admin menjalankan `python scraper.py --login` sekali.
