# Catatan Sistem Web Oelas (Dari Ulasan ke Aksi)

Catatan teknis bagian **web**: pengambilan ulasan, pipeline analisis, sistem rekomendasi LLM, tampilan, dan cara menjalankan.
Bagian model (data, label, training, evaluasi) ada di `CLAUDE.md` dan `referensi_keputusan_model.md`.

Terakhir diperbarui: 15 November 2026. Semua angka di catatan ini adalah konstanta yang tertulis di kode (lokasinya disebut), bukan hasil evaluasi.

---

## 1. Gambaran singkat

Oelas adalah web untuk pemilik UMKM. Pengguna menempelkan link Google Maps usahanya, lalu sistem:

```
link Google Maps
  -> ambil ulasan terbaru (scraper, maks. 1.000 ulasan / 5 menit)
  -> saring (kosong, < 3 kata, duplikat, bahasa Inggris)
  -> label 5 aspek x 4 kelas per ulasan (IndoBERT, hasil bagian model)
  -> ringkasan per aspek + skor prioritas (dihitung kode)
  -> rencana aksi (LLM, divalidasi kode)
  -> dashboard
```

Pembagian kerja yang dijaga ketat: **semua angka dihitung kode**, LLM hanya menulis kalimat (ringkasan, aksi, cara mengecek) dari data yang sudah dihitung, dan keluarannya diperiksa sebelum ditampilkan.

Nama produk: **Oelas** (ejaan lama "oe" = "u", jadi *oelas* = *ulas*). Nama lama "Dari Ulasan ke Aksi" dipakai sebagai tagline.

---

## 2. Tech stack

| Lapisan | Teknologi | Versi / catatan | Lokasi |
|---|---|---|---|
| API | FastAPI + Uvicorn | versi terbaru saat dipasang | `project/web/backend/main.py` |
| Model ABSA | IndoBERT (`indobenchmark/indobert-base-p1`), 5 kepala klasifikasi | torch 2.15.0+cpu, transformers 5.22.2, safetensors 0.8.0; jalan di CPU | diimpor dari `project/src/predict.py` (tidak disalin) |
| Deteksi bahasa | langdetect | 1.0.9, `DetectorFactory.seed = 42` | `backend/pipeline.py` |
| Scraper | Playwright (Python) ke Chrome asli lewat CDP | port CDP 9222 | `backend/scraper.py` |
| LLM utama | Groq `openai/gpt-oss-120b` | SDK `groq` | `backend/llm.py` |
| LLM cadangan | Groq `openai/gpt-oss-20b`, lalu Gemini `gemini-4-argon` | SDK `google-genai` 2.x | `backend/llm.py` |
| Frontend | Next.js 16.4.6 (App Router), React 19.3.0, TypeScript 5 | mode produksi (`next build` + `next start`) | `project/web/frontend/` |
| Styling | Tailwind CSS 4.3.3 | token warna di `app/globals.css` | |
| Komponen UI | shadcn/ui (style `base-nova`) di atas Base UI (`@base-ui/react`) | Card, Tabs, Field, Input, Button, Alert, Badge, Table, Progress, Collapsible, Tooltip, Select, Pagination, Skeleton, Spinner, Empty, Separator | `frontend/components/ui/` |
| Komponen interaksi | React Bits: RubberSegment, StatusMark, LatticeLoader | butuh `motion` 12 | `frontend/components/*.tsx` |
| Transisi | transitions.dev (7 transisi gratis, ditulis sebagai CSS) | number pop-in, tabs sliding, accordion, skeleton reveal, text swap, thinking states, tooltip | `app/globals.css`, spesifikasi di `frontend/transitions/` |
| Ikon | lucide-react | | |
| Font | Plus Jakarta Sans (Tokotype, SIL OFL) | dimuat lewat `next/font/google` | `app/layout.tsx` |
| Link publik | Tailscale Funnel ke port 3000 | `https://desktop-hi45see.tail77bb0c.ts.net` | |

Rahasia (API key) hanya di `project/.env`: `GROQ_API_KEY`, `GEMINI_API_KEY`, opsional `LLM_PROVIDER`, `GROQ_MODEL`, `GEMINI_MODEL`. Tidak pernah ditulis di kode dan tidak di-commit.

---

## 3. Arsitektur dan API

**Pola job + polling.** Frontend mengirim permintaan, backend membuat job dan langsung membalas `job_id`. Pekerjaan berjalan di thread latar, **satu per satu** (kunci `kunci_kerja`). Frontend menanyakan status tiap 2 detik.

- Job disimpan di memori (maks. 50 job terakhir, `MAKS_JOB_TERSIMPAN`). Backend dinyalakan ulang = job lama hilang.
- Model IndoBERT dimuat sekali saat backend menyala.
- Status job: `antre -> scraping -> menyaring -> melabeli -> rekomendasi -> selesai | gagal`. Mode contoh dan salin-tempel melewati tahap `scraping`.

**Satu link untuk semuanya.** Browser hanya memanggil `/api/...` di domain yang sama; Next.js meneruskannya ke `127.0.0.1:8000` (`next.config.ts`, `rewrites`). Jadi cukup satu tunnel publik untuk frontend dan backend.

| Endpoint | Isi |
|---|---|
| `POST /api/analisis` `{url, periode_bulan}` | mulai analisis dari link Maps. `periode_bulan`: 1, 3, 6, 12, atau `null` (= semua ulasan, tetap maks. 1.000) |
| `POST /api/demo` `{tempat}` | mulai analisis tempat contoh |
| `POST /api/tempel` `{nama_tempat, periode_bulan, ulasan[]}` | mulai analisis dari ulasan yang disalin pengguna (tab ini sedang disembunyikan) |
| `GET /api/job/{job_id}` | `{status, progres, hasil, error}` |
| `GET /api/demo/tempat` | daftar tempat contoh |
| `GET /api/chrome` | `{siap}`: scraping otomatis siap atau tidak (Chrome ada + sesi Google admin tersimpan) |
| `GET /api/sehat` | cek hidup + ada/tidaknya API key (nilainya tidak pernah dikirim) |
| `GET /api/info-model` | angka evaluasi model; **tidak lagi dipakai web** (lihat bagian 9) |

---

## 4. Pengambilan ulasan (scraper)

`backend/scraper.py`, dijalankan sebagai subprocess oleh backend (menghindari masalah event loop Playwright di Windows).

**Kenapa butuh login.** Google Maps menyembunyikan tab Ulasan untuk browser yang belum login atau headless. Solusinya: sesi login Google **milik admin server** disimpan di profil Chrome `backend/tmp/chrome-login/` (tidak di-commit).
- Login dilakukan admin sekali: `python scraper.py --login`. Cek sesi: `python scraper.py --cek-login` (hanya memeriksa **nama** cookie `SID` / `__Secure-1PSID`, nilainya tidak pernah dibaca).
- Pengguna web tidak pernah melihat atau mengurus login.
- Scraper membuka **jendela Chrome biasa** di komputer server, lalu menutupnya lagi. Mode headless tidak dipakai karena Maps menyembunyikan tab Ulasan. Scraper **tidak** mencoba mengelabui deteksi bot (misalnya memalsukan user agent).

**Urutan kerja:** buka link, ambil nama dan kategori tempat, buka tab Ulasan, urutkan "Terbaru", gulir panel, buka teks "Lainnya", ambil ulasan, berhenti sesuai aturan.

**Aturan berhenti** (yang tercapai lebih dulu):
- ulasan lebih tua dari periode yang dipilih (`periode_bulan x 30` hari); tidak berlaku kalau periode = semua,
- 1.000 ulasan (`REM_ULASAN`),
- 5 menit (`REM_DETIK = 300`),
- 5 kali gulir tanpa ulasan baru (`MAKS_SCROLL_KOSONG`) = ulasan habis.

**Data yang diambil hanya:** teks ulasan, rating, tanggal relatif. Nama, foto, dan URL profil pengulas tidak dibaca sama sekali.

**Tanggal relatif** ("3 minggu lalu", "a week ago") diubah jadi perkiraan umur dalam hari oleh `backend/tanggal.py`: hari = 1, minggu = 7, bulan = 30, tahun = 365. Karena Google hanya memberi tanggal relatif, batas periode selalu **perkiraan**.

---

## 5. Pipeline analisis

`backend/pipeline.py`, fungsi `analisis()`.

1. **Saring** (`saring`): buang ulasan kosong, kurang dari 3 kata (`MIN_KATA`), duplikat persis, dan yang terdeteksi bahasa Inggris. Aturan sama dengan notebook 01. Teks **tidak** dinormalisasi; yang masuk model adalah teks asli.
2. **Label**: `predict()` dari `src/predict.py`, per batch 32 ulasan (`BATCH`). Hasil: 5 aspek (kualitas, harga, pelayanan, fasilitas, lokasi) x 4 kelas (none, positif, negatif, netral).
3. **Ringkas per aspek** (`ringkas_per_tempat` dari `src/predict.py`): jumlah ulasan yang menyebut aspek + proporsi positif / negatif / netral. Proporsi dihitung dari ulasan yang **menyebut** aspek itu, bukan dari semua ulasan.
4. **Cukup data**: aspek yang disebut kurang dari 5 ulasan (`MIN_DISEBUT`) ditandai "data belum cukup" dan tidak masuk prioritas maupun rencana aksi. Kurang dari 10 ulasan lolos saringan (`MIN_ULASAN`) memunculkan peringatan.
5. **Skor prioritas** (`hitung_prioritas`): `skor = proporsi negatif x jumlah ulasan yang menyebut aspek`. Artinya kira-kira **jumlah keluhan** untuk aspek itu; di web ditampilkan sebagai kolom "Keluhan" (dibulatkan). Diurutkan dari skor terbesar. Dihitung kode, bukan LLM.
6. **Pilih contoh keluhan** (`pilih_contoh_negatif`, keputusan K15 di `referensi_keputusan_model.md`): maks. 5 ulasan negatif per aspek untuk bahan LLM.
   - kandidat: ulasan berlabel negatif untuk aspek itu, minimal 5 kata (`MIN_KATA_CONTOH`),
   - urutan: rating terendah dulu, lalu teks lebih panjang (dibatasi 80 kata, `PANJANG_CUKUP`),
   - anti-kembar: lewati kandidat yang terlalu mirip dengan contoh yang sudah terpilih (kemiripan Jaccard kata > 0,35, `MAKS_MIRIP`), supaya keluhan yang terpilih beragam,
   - proporsi tetap dihitung dari **semua** ulasan; fungsi ini hanya memilih kutipan.

---

## 6. Sistem rekomendasi (LLM)

`backend/llm.py` + `backend/prompt_rekomendasi.md`.

### 6.1 Peran LLM
LLM berperan sebagai **konsultan usaha** yang menulis:
- `ringkasan`: 2-3 kalimat gambaran umum ulasan,
- `aksi[]`: per aspek prioritas, berisi `masalah`, `aksi` (langkah konkret dan murah), `dasar_ulasan` (1-3 kutipan), `indikator` (cara mengecek perbaikan berhasil),
- `kekuatan[]`: aspek yang perlu dipertahankan.

LLM **tidak** menentukan angka, urutan prioritas, atau label. Semua itu sudah dihitung kode.

### 6.2 Input yang dikirim (`susun_masukan`)
Satu objek JSON berisi nama tempat, kategori, periode, jumlah ulasan, dan `aspek_prioritas`: **hanya aspek yang cukup data**, sudah terurut prioritas. Per aspek: urutan, jumlah yang menyebut, persen positif / negatif / netral, dan hingga 5 `contoh_negatif`.
- Tiap contoh dipotong maks. 80 kata (`MAKS_KATA_CONTOH`) supaya input tidak melewati batas token per menit Groq. Dashboard tetap menampilkan teks lengkap.
- Nama pengulas tidak pernah ada di input (memang tidak diambil scraper).

### 6.3 Model, urutan cadangan, parameter
Urutan percobaan (`_rantai`): Groq `gpt-oss-120b` (dicoba 2 kali) -> Groq `gpt-oss-20b` -> Gemini `gemini-4-argon`. Kalau `LLM_PROVIDER=gemini`, Gemini dicoba lebih dulu. Model yang hanya ada kuncinya saja yang dipakai.

| Parameter | Nilai |
|---|---|
| Suhu | 0,2 (`SUHU`) |
| Maks. token keluaran | 2.500 (`MAKS_TOKEN`) |
| Format | JSON wajib (`response_format=json_object` / `application/json`) |
| Reasoning gpt-oss | `low` (supaya cepat) |
| Batas waktu per panggilan | 60 detik |
| Tunggu sebelum coba ulang | mengikuti header `retry-after`, maks. 20 detik |
| Model yang dilarang | `llama-3.1-8b-instant`, `llama-3.3-70b-versatile` |

### 6.4 Aturan prompt (ringkas)
Dari `prompt_rekomendasi.md`: pakai hanya data input; tidak boleh menulis angka yang tidak ada di input; aksi hanya untuk aspek yang punya contoh negatif; urutan mengikuti input; maks. satu aksi per aspek; kutipan **disalin persis** dari `contoh_negatif`; dahulukan keluhan yang berulang; aksi harus konkret, murah, dan bisa dikerjakan UMKM dalam beberapa minggu; bahasa Indonesia sederhana tanpa istilah teknis.

### 6.5 Validasi keluaran (`validasi`)
Keluaran LLM tidak ditampilkan mentah. Kode memeriksa:
1. **Bentuk**: harus JSON objek dengan `ringkasan` tidak kosong, `aksi` dan `kekuatan` berupa daftar.
2. **Aspek**: aksi untuk aspek yang tidak ada di input (tidak valid atau kurang data) dibuang.
3. **Kutipan**: tiap kutipan (minimal 8 karakter) harus benar-benar ada di contoh input. Aksi tanpa satu pun kutipan yang cocok **dibuang**.
4. **Angka**: angka di `ringkasan`, `masalah`, dan `kekuatan` harus ada di input. Satu angka asing = seluruh jawaban ditolak, lalu dicoba ulang atau pindah ke model berikutnya (sama seperti saat API gagal atau JSON rusak).

Setelah itu urutan aksi **diatur ulang mengikuti prioritas dari kode**, bukan urutan dari LLM. Catatan validasi (aksi yang dibuang) ikut tersimpan di hasil.

### 6.6 Cache dan kegagalan
- Hasil yang lolos validasi disimpan di cache memori, kuncinya hash dari nama tempat + periode + isi input. Input sama = tidak memanggil LLM lagi. Cache hilang saat backend dinyalakan ulang.
- Kalau semua model gagal, web tetap menampilkan ringkasan aspek dan urutan prioritas, dengan pesan "Rencana aksi belum bisa disusun saat ini". Tidak pernah membuat web error.

---

## 7. Mode lain

- **Tempat contoh** (`backend/demo.py`): ulasan dari `data/interim/d1_kuliner.csv`. Dipilih tempat dengan minimal 40 ulasan: 3 tempat ulasan terbanyak + 3 tempat rata-rata rating terendah (lebih banyak keluhan). Data ini tidak bertanggal, jadi semua ulasan dianalisis tanpa filter periode.
- **Salin dari Maps** (`/api/tempel`, `PanelTempel.tsx`): pengguna menyalin sendiri halaman ulasan dari browsernya. Cadangan kalau scraping tidak tersedia. **Tab ini sedang disembunyikan** (dikomentari di `FormMasukan.tsx`); hapus komentarnya untuk menampilkan lagi.

---

## 8. Frontend dan keputusan desain

### 8.1 Tampilan
- **Halaman awal**: judul + satu kalimat cara kerja, form (tab Link Google Maps / Tempat contoh, pilihan periode 1 bulan / 3 bulan / 6 bulan / 1 tahun / Semua), dan bagian "Seperti ini hasilnya" berisi tangkapan layar hasil asli tempat contoh (`public/contoh-hasil.webp`, statis; ambil ulang kalau tampilan hasil berubah).
- **Layar proses**: tahap-tahap dengan StatusMark (cincin, progres, centang; saat melabeli menunjukkan progres sebenarnya), baris status dengan timer (LatticeLoader).
- **Halaman hasil** (pola dashboard referensi Dribbble):
  - strip ringkas: ulasan dianalisis, rata-rata rating, sebaran rating, cara pengambilan,
  - layar lebar 3 kolom: sentimen per aspek (kiri, menempel saat digulir) | rencana aksi + ulasan (tengah) | urutan prioritas (kanan); layar menengah 2 kolom; HP 1 kolom,
  - klik aspek = saring daftar ulasan; tooltip menunjukkan jumlah ulasan per sentimen,
  - daftar ulasan: saring sentimen, urutkan (Terbaru / Rating terendah / Rating tertinggi), 10 per halaman dengan pagination, ulasan panjang dipotong 60 kata dengan "Baca semua",
  - rating tiap ulasan tampil sebagai badge bintang berwarna.

### 8.2 Keputusan desain dan alasannya
| Keputusan | Alasan |
|---|---|
| Produk jadi, tanpa istilah riset | Pengguna pemilik usaha, bukan juri. Akurasi model, nama model, kode dataset, kata "AI/LLM" tidak ditampilkan. Skor prioritas ditampilkan sebagai "jumlah keluhan". Peringatan "penilaian otomatis bisa keliru" tetap ada dengan bahasa awam. |
| Satu aksen biru `#2451c7` | Hanya untuk tombol utama, tab aktif, tautan, fokus. Sisanya netral. |
| Warna data terpisah dari aksen | Positif hijau-teal `#14875c`, netral abu `#b9c0ca`, negatif merah-magenta `#d13a5a`, selalu dengan ikon wajah supaya tidak bergantung pada warna saja. |
| Kontras diukur | Semua pasangan teks lulus WCAG AA (terendah 4,70:1). |
| Font Plus Jakarta Sans | Menggantikan Geist (bawaan template Next/Vercel, sering dipakai web buatan AI). Buatan Indonesia, lisensi terbuka, cocok untuk produk UMKM. |
| Logo B1 | Huruf "o" = cincin sentimen hijau / abu / merah, sama dengan bar sentimen di dashboard. Draf lain ada di `public/logo-draf/`. |
| Navbar | Logo + dua aksi nyata (Contoh hasil, Analisis tempat). Tidak ada tautan ke halaman yang tidak ada. |
| Lebar penuh | Dashboard memakai seluruh lebar layar seperti web app; halaman awal dibatasi lebar baca. |
| Aturan antislop | Tanpa label di atas judul, tanpa template "3 langkah", tanpa em dash, tanpa klaim atau angka tanpa sumber. |

---

## 9. Menjalankan

**Cara biasa (jendela terminal sendiri, bukan di dalam Claude Code)**, dari folder `project\web`:

```powershell
.\jalankan.ps1            # backend + frontend
.\jalankan.ps1 -Build     # build ulang frontend dulu (wajib setelah kode frontend diubah)
.\jalankan.ps1 -Publik    # sekalian buka link publik Tailscale Funnel
```

Skrip membuka dua jendela PowerShell: `Oelas - backend :8000` dan `Oelas - frontend :3000`. Menghentikan = tutup kedua jendela. Kalau PowerShell menolak menjalankan skrip, pakai `powershell -ExecutionPolicy Bypass -File .\jalankan.ps1`.

- Lokal: http://localhost:3000
- Publik: https://desktop-hi45see.tail77bb0c.ts.net (aktif selama laptop menyala, kedua jendela berjalan, dan Funnel menyala)
- Matikan link publik: `& "C:\Program Files\Tailscale\tailscale.exe" funnel --https=443 off`
- Scraping butuh sesi Google admin (bagian 4). Kalau sesi habis, web menyarankan tab Tempat contoh.

Tes backend (dari `project\web\backend`): `..\..\.venv-web\Scripts\python -m pytest -q`.

---

## 10. Aturan yang dijaga kode

- API key hanya dari `project/.env`.
- `.env`, `data/`, `models/`, `backend/tmp/` (profil Chrome login) tidak di-commit.
- Scraper hanya membaca teks, rating, tanggal. Nilai cookie tidak pernah dibaca atau dicetak.
- Tidak mengelabui deteksi bot Google.
- Semua angka di dashboard dihitung kode dari keluaran model.
- Keluaran LLM selalu divalidasi; urutan aksi dari kode.

---

## 11. Keterbatasan (untuk laporan)

- Model dilatih dengan ulasan kuliner, wisata, dan kampus; untuk jenis usaha lain hasilnya kurang bisa diandalkan (lihat RQ3 di `CLAUDE.md`).
- Ulasan dipotong 128 token oleh model; ulasan sangat panjang hanya terbaca bagian awalnya.
- Kelas netral paling sulit dikenali model.
- Tanggal Google Maps relatif, jadi batas periode hanya perkiraan.
- Scraping bergantung pada struktur halaman Google Maps (selektor CSS di `scraper.py`) dan sesi login admin; bisa rusak kalau Google mengubah halaman.
- Satu job berjalan dalam satu waktu; pengguna lain menunggu giliran.
- Job dan cache LLM disimpan di memori; hilang saat backend dinyalakan ulang.
- Server = laptop pengembang lewat Tailscale Funnel; web mati kalau laptop mati.
- Hasil LLM bisa sedikit berbeda antar-panggilan (suhu 0,2), walau kutipan dan angkanya selalu tervalidasi.
- Pemilihan contoh keluhan (K15) baru dibandingkan pada 2 tempat contoh; belum dievaluasi sistematis.
