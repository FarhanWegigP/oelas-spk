# Catatan Sistem Oelas SPK (AHP–TOPSIS)

Catatan teknis web **Oelas SPK**: sistem pendukung keputusan prioritas aksi perbaikan layanan UMKM dari ulasan Google Maps. Dokumen ini melengkapi `catatan_sistem_web.md` (Oelas lama; scraper, saringan, desain, dan cara menjalankan tetap sama kecuali disebut di sini). Bagian model ABSA ada di `CLAUDE.md`; model **tidak** dilatih ulang.

Semua angka di catatan ini adalah konstanta di kode (lokasinya disebut), bukan hasil evaluasi.

---

## 1. Gambaran singkat

```
TAHAP A  job latar, POST /api/analisis
  link Maps + periode (3 / 6 / 12 bulan / semua)
  -> scraping (scraper.py, tidak berubah)
  -> saring (pipeline.saring, tidak berubah)
  -> IndoBERT: label + probabilitas softmax per aspek       (src/predict.predict_proba)
  -> C1-C4 per aspek + 5 kutipan per aspek                  (kriteria.py, pipeline.pilih_kutipan)
  -> LLM: tepat 2 kandidat aksi per aspek cukup data         (llm.buat_kandidat_aksi)
  -> status "menunggu_penilaian"
TAHAP B  sinkron, POST /api/peringkat (diulang tiap pemilik mengubah isian, debounce 300 ms)
  C5 biaya + C6 usaha per aksi (pemilik) + fokus usaha / 8 slider AHP
  -> AHP dua tingkat -> TOPSIS -> sensitivitas S1-S5 + perturbasi -> baseline   (spk.py)
TAHAP C  job latar, POST /api/rencana
  LLM: rencana pelaksanaan untuk 3 aksi teratas             (llm.buat_rencana_rinci)
```

Pembagian kerja: **semua angka dihitung kode**; LLM hanya menulis teks dan selalu divalidasi; **LLM tidak pernah menentukan urutan aksi** (urutan hanya dari TOPSIS).

Yang dihapus dari Oelas lama: periode 1 bulan, mode Tempat contoh (`demo.py`, `buat_contoh_offline.py`, `/api/demo`, `/api/demo/tempat`, `public/contoh/`), mode Salin dari Maps (`/api/tempel`, `PanelTempel.tsx`, `lib/salin.ts`), `/api/info-model`, dan `prompt_rekomendasi.md`. Skor prioritas lama tetap dihitung, tetapi hanya sebagai **baseline**.

---

## 2. Lapisan data

### 2.1 Periode dan paruh untuk C3 (`backend/kriteria.py`, `bagi_paruh`)

| Periode | T (hari) | Paruh akhir | Paruh awal |
|---|---|---|---|
| 3 / 6 / 12 bulan | `min(periode × 30, umur ulasan terlama)` | `0 ≤ umur ≤ T/2` | `T/2 < umur ≤ T` |
| Semua (`null`) | umur ulasan terlama (hanya ditampilkan) | `umur ≤ 90` | `umur > 90` |

Konstanta: `HARI_PER_BULAN = 30`, `BATAS_PARUH_SEMUA = 90`. Ulasan tanpa tanggal (`umur_hari = None`) tetap ikut C1, C2, C4, tetapi tidak ikut C3. `T`, batas paruh, dan umur terlama disimpan di `hasil.rentang` dan ditampilkan di dashboard. Periode 1 ditolak API (HTTP 422, `main.PermintaanAnalisis`) dan dihapus dari pilihan `--periode` scraper.

### 2.2 Probabilitas model

`src/model_absa.prediksi_proba` dan `src/predict.predict_proba` (fungsi baru; `prediksi`/`predict` tidak berubah). Hasil per ulasan: `{aspek: {"label": argmax, "proba": softmax(logits)}}`. Label sama dengan `predict()`, jadi C1–C4 tidak berubah dibanding label Oelas. Probabilitas hanya dipakai untuk memilih kutipan.

### 2.3 Besaran per aspek

| Nama | Arti |
|---|---|
| `M` | ulasan yang menyebut aspek (label ≠ none) |
| `N` | ulasan berlabel negatif |
| `M1, N1` / `M2, N2` | M dan N di paruh awal / paruh akhir |
| `R_plus` | rata-rata bintang ulasan yang menyebut aspek dengan label positif atau netral |
| `R_minus` | rata-rata bintang ulasan berlabel negatif pada aspek |

Aspek dengan `M < MIN_DISEBUT = 5` (`pipeline.py`) → `cukup_data = False`: tidak dikirim ke LLM, tidak menghasilkan aksi.

### 2.4 Pemilihan kutipan (`pipeline.pilih_kutipan`)

1. Kandidat: ulasan negatif pada aspek, minimal `MIN_KATA_CONTOH = 5` kata (kalau kosong, semua ulasan negatif).
2. Urutan: `P(negatif | aspek)` terbesar dulu. Selisih < `SELISIH_SERI = 0,01` → rating lebih rendah dulu (kosong = `RATING_KOSONG = 3`), lalu umur lebih kecil, lalu urutan asli.
3. Lewati kandidat dengan Jaccard kata > `MAKS_MIRIP = 0,35` terhadap kutipan terpilih (MMR, Carbonell & Goldstein, 1998); slot sisa diisi dari yang dilewati.
4. Maks. `MAKS_KUTIPAN = 5` kutipan. Saat dikirim ke LLM dipotong `MAKS_KATA_CONTOH = 80` kata (`llm.py`).

---

## 3. Kriteria C1–C6

| Kode | Nama | Rumus / sumber | Jenis | Lokasi |
|---|---|---|---|---|
| C1 | Keparahan | `N / M` | benefit | `kriteria.hitung_satu_aspek` |
| C2 | Volume | `N` | benefit | idem |
| C3 | Tren | `((N2/M2) − (N1/M1) + 1) / 2`; `M1 < 5` atau `M2 < 5` → `0,5` + penanda `tren_belum_bisa_dihitung` (`MIN_PARUH = 5`, `C3_STABIL = 0,5`) | benefit | idem |
| C4 | Dampak rating | `max(0, R_plus − R_minus)`; `N = 0` atau salah satu kelompok tanpa rating → 0 | benefit | idem |
| C5 | Biaya | pemilik, 1–5 (usulan awal LLM) | cost | per aksi |
| C6 | Usaha / waktu | pemilik, 1–5 (usulan awal LLM) | cost | per aksi |

C1–C4 diwarisi dari aspek aksi, jadi aksi satu aspek hanya dibedakan oleh C5–C6. Nilai mentah (`selisih_tren`, `R_plus`, `R_minus`) ikut disimpan.

Rubrik C5/C6 (sama di `prompt_kandidat_aksi.md`, `prompt_rencana_rinci.md`, dan `frontend/lib/spk.ts`):

| Nilai | C5 Biaya | C6 Usaha / waktu |
|---|---|---|
| 1 | Hampir tanpa biaya | Selesai < 1 minggu, tanpa orang tambahan |
| 2 | Kecil, cukup dari kas harian | 1–2 minggu |
| 3 | Sedang, perlu dianggarkan bulan itu | Sekitar 1 bulan |
| 4 | Besar, perlu menabung beberapa bulan | 1–3 bulan, atau butuh pihak luar |
| 5 | Sangat besar, investasi atau pinjaman | > 3 bulan, atau renovasi besar |

---

## 4. AHP dua tingkat (`backend/spk.py`)

```
Bobot akhir
├── Masalah pelanggan: C1, C2, C3, C4   (Level 2a, 4×4, 6 perbandingan)
└── Kemampuan usaha:   C5, C6           (Level 2b, 2×2, 1 perbandingan)
Level 1: Masalah pelanggan vs Kemampuan usaha (2×2, 1 perbandingan)
```

- Skala Saaty 1/9 … 9 (`SKALA_SAATY`); nilai > 1 = elemen pertama lebih penting. Nilai dari frontend diterima dengan toleransi pembulatan 0,1%; nilai lain ditolak (422).
- Urutan 6 pasangan Level 2a (`PASANGAN_2A`): (C1,C2), (C1,C3), (C1,C4), (C2,C3), (C2,C4), (C3,C4).
- Bobot lokal = rata-rata geometrik baris dinormalisasi (`bobot_lokal`). Bobot global = bobot kelompok × bobot lokal.
- Konsistensi hanya Level 2a: `λmax = mean((A·w)_i / w_i)`, `CI = (λmax − 4)/3`, `CR = CI / RI_4` dengan `RI_4 = 0,90`. `CR > BATAS_CR = 0,1` → `valid = false` dan pasangan paling tidak konsisten = (i, j) dengan `max(a_ij·w_j/w_i, w_i/(a_ij·w_j))` terbesar.

**Preset** (`PRESET`, nilai sementara; sumber nilai awal Level 2a/2b belum diputuskan). Level 2a sama untuk ketiganya: `[2, 3, 1/2, 2, 1/3, 1/4]` (CR = 0,011); Level 2b `C5:C6 = 2`.

| Preset | Level 1 | C1 | C2 | C3 | C4 | C5 | C6 |
|---|---|---|---|---|---|---|---|
| `kejar_rating` (bawaan web) | 3 | 0,208 | 0,120 | 0,071 | 0,350 | 0,167 | 0,083 |
| `seimbang` | 1 | 0,139 | 0,080 | 0,048 | 0,233 | 0,333 | 0,167 |
| `hemat_biaya` | 1/3 | 0,069 | 0,040 | 0,024 | 0,117 | 0,500 | 0,250 |

Bobot di tabel ini direproduksi `test_spk.py::test_bobot_preset`. Nilai preset disalin di `frontend/lib/spk.ts` hanya untuk mengisi slider; backend tetap sumber kebenaran.

---

## 5. TOPSIS (`spk.topsis`, `spk.urutkan`)

1. `r_ij = x_ij / sqrt(Σ_k x_kj²)` (penyebut 0 → 0).
2. `v_ij = w_j · r_ij`.
3. `A+` = maks untuk benefit, min untuk cost; `A−` kebalikannya.
4. `D+_i`, `D−_i` = jarak Euclid ke `A+` dan `A−`.
5. `S_i = D−_i / (D+_i + D−_i)` (penyebut 0 → 0). Di dashboard ditampilkan sebagai skor `round(S × 100)`.
6. Urutkan S menurun; selisih < `TOLERANSI_SERI = 0,001` → C5 lebih kecil dulu, lalu id (urutan alami, A2 sebelum A10).
7. Kontribusi per kriteria (grafik "alasan"): `|v_ij − A−_j| / Σ_j |v_ij − A−_j|`.
8. Kriteria yang nilainya sama untuk semua aksi dicatat di `kriteria_konstan`.

Minimal `MIN_AKSI = 3` aksi; kurang dari itu `/api/peringkat` membalas 422.

---

## 6. Sensitivitas, EWM, dan baseline

| Skenario | Bobot | Label di web |
|---|---|---|
| S1 | AHP pemilik | Pilihanmu |
| S2 | preset `seimbang` | Seimbang |
| S3 | preset `kejar_rating` | Kejar rating |
| S4 | preset `hemat_biaya` | Hemat biaya |
| S5 | EWM dari matriks X | Berdasarkan data |

- **EWM** (`spk.ewm`, Yang dkk., 2024): `z` = min-max per kolom (kolom konstan → 0), `p = z / Σz`, `e = −(1/ln m) Σ p ln p` (0·ln0 = 0; Σz = 0 → e = 1), `d = 1 − e`, `w = d / Σd`. Kalau semua kolom konstan, bobot dibuat rata.
- **Perturbasi**: tiap bobot S1 dikali 1,2 dan 0,8 (`PERTURBASI`), lalu dinormalisasi → 12 variasi. Dicatat berapa variasi yang peringkat 1-nya sama dengan S1.
- **Spearman** (`spk.spearman`): korelasi Pearson antar-peringkat (benar juga untuk peringkat seri). `scipy` tidak dipakai karena tidak terpasang di `.venv-web`.
- **Rekomendasi kuat**: aksi di 3 besar S1 **dan** di 3 besar minimal `MIN_SKENARIO_KUAT = 4` dari 5 skenario (S1 ikut dihitung).
- **Baseline** (`spk.baseline`): skor Oelas lama per aspek = `N` (`pipeline.hitung_baseline`), aksi mewarisi peringkat aspeknya dengan rank `min` (aksi satu aspek seri). Keluaran: Spearman baseline vs S1, irisan 3 besar, aksi paling bergeser (+ kriteria dengan kontribusi terbesar sebagai penjelas), dan aspek yang aksinya terpisah peringkat di TOPSIS.

**Catatan aturan seri.** Pada contoh spesifikasi (Warung Kopi X), skenario S2 memiliki S(A6) = 0,7105 dan S(A4) = 0,7098 (selisih < 0,001, C5 keduanya 1), sehingga aturan seri menaruh A4 di atas A6 dan Spearman S2 vs S1 menjadi 0,770. Angka 0,758 di spesifikasi dihitung dari skor mentah. `test_spk.py` mengecek keduanya (toleransi 0 → semua angka spesifikasi; aturan seri → 0,770). Angka lain sama.

---

## 7. API (`backend/main.py`)

| Endpoint | Isi |
|---|---|
| `POST /api/analisis` `{url, periode_bulan: 3\|6\|12\|null}` | job latar → `{job_id}`; periode lain → 422 |
| `GET /api/job/{job_id}` | `{status, progres, hasil, error}`; dipakai untuk job analisis dan job rencana. `progres.waktu_tahap` = detik sejak job dibuat saat tiap status dimulai |
| `POST /api/peringkat` | sinkron, tanpa `kunci_kerja` (lihat di bawah) |
| `POST /api/rencana` `{job_id, aksi_teratas: [1-3 id]}` | job latar rencana rinci → `{job_id}` |
| `GET /api/chrome`, `GET /api/sehat` | tidak berubah |

Status job analisis: `antre → scraping → menyaring → melabeli → menghitung_kriteria → menyusun_aksi → menunggu_penilaian | gagal`. Job rencana: `antre → merinci → selesai | gagal`. Job disimpan di memori (`MAKS_JOB_TERSIMPAN = 50`) dan, setelah mencapai status akhir, juga sebagai file JSON di `backend/tmp/jobs/<job_id>.json` (tidak di-commit; isian pemilik terakhir di `<job_id>.penilaian.json`). Kalau job tidak ada di memori (mis. backend dinyalakan ulang), file dibaca lagi (`main._ambil_job`); id harus 12 karakter hex. File lebih tua dari `SIMPAN_JOB_HARI = 30` hari dibuang saat startup. Job latar berjalan satu per satu (`kunci_kerja`).

`hasil` analisis berisi: `tempat`, `periode_bulan`, `scraping`, `jumlah` (diambil/lolos/dibuang), `rating`, `rentang`, `ringkasan` (proporsi + `kutipan` per aspek), `cukup_data`, `kriteria` (C1–C4 + nilai mentah + `penanda`), `baseline`, `kandidat` (`status`, `isi.ringkasan`, `isi.aksi[]` dengan `c5_awal`/`c6_awal`, `isi.kekuatan`, `isi.catatan_validasi`, `model`, `pesan`), `peringatan`, dan `ulasan` (teks, rating, tanggal relatif, umur, label; tanpa identitas pengulas).

**`POST /api/peringkat`** masukan: `{job_id, aksi: [{id, c5, c6}], aksi_tambahan: [{judul, aspek, c5, c6}], dihapus: [id], bobot: {"preset": ...} | {"level1", "level2a": [6], "level2b"}}`.
- C5/C6 harus bilangan bulat 1–5 (`StrictInt`) → selain itu 422. Aksi yang tidak dikirim memakai `c5_awal`/`c6_awal`.
- Aksi tambahan diberi id `P1, P2, …` dan mewarisi C1–C4 aspeknya; aspek harus cukup data (422 kalau tidak). Maks. `MAKS_AKSI_TAMBAHAN = 10`.
- `CR > 0,1` → 200 dengan `valid: false`, `bobot`, dan `pesan`, tanpa peringkat.
- Keluaran valid: `bobot` (global, lokal, CR), `peringkat[]` (skor, D+, D−, nilai, kontribusi), `matriks`, `kriteria_konstan`, `sensitivitas`, `baseline`, `rekomendasi_kuat`, dan `aksi` (detail aksi lengkap per id).
- Isian valid terakhir disimpan di job (`penilaian_terakhir`) dan dipakai `/api/rencana`, karena `/api/rencana` hanya menerima id.

---

## 8. LLM (`backend/llm.py`)

Rantai model, suhu, token, reasoning, timeout, retry, dan model terlarang sama dengan Oelas (`catatan_sistem_web.md` bagian 6.3). Fungsi pemanggil umum `_jalankan` dipakai dua tugas; hasil yang lolos validasi di-cache di memori (kunci = hash nama tugas + isi masukan).

### 8.1 Kandidat aksi (`prompt_kandidat_aksi.md`, `validasi`)

- Masukan: tempat, kategori, periode, jumlah ulasan, dan per aspek cukup data (urutan `ASPEK`, **bukan** prioritas): `disebut`, persen positif/negatif/netral (bulat), `kutipan`. C1–C4 **tidak** dikirim.
- `AKSI_PER_ASPEK = 2` untuk setiap aspek yang punya kutipan. Alasan: pilihan nyata dalam satu aspek (murah-cepat vs lebih besar), beban isian pemilik ringan, dan jauh di bawah ambang choice overload 24–30 pilihan (Kim dkk., 2023, DOI 10.1016/j.jretconser.2023.103494).
- Aturan prompt: hanya data masukan; tanpa angka di luar masukan; dua aksi dengan cara berbeda; `judul` 3–8 kata kalimat perintah; kutipan disalin persis; `c5_awal`/`c6_awal` 1–5 sesuai rubrik; **tanpa skor, peringkat, atau urutan**.
- Validasi kode: (1) bentuk JSON; (2) aspek harus ada di masukan; (3) kutipan ≥ 8 karakter harus ada di kutipan masukan, aksi tanpa kutipan cocok dibuang; (4) angka di `ringkasan`, `masalah`, `kekuatan` harus ada di masukan, satu angka asing = jawaban ditolak dan model berikutnya dicoba; (5) > 2 aksi per aspek → 2 pertama, < 2 → dicatat; (6) C5/C6 bukan bulat 1–5 → 3 dan dicatat; (7) id diberi ulang A1, A2, … (dikelompokkan per aspek). Langkah lama "urutkan menurut prioritas" dihapus.
- Gagal semua model → `status = tidak_tersedia`, pesan "Kandidat aksi belum bisa disusun saat ini"; dashboard tetap menampilkan sentimen dan C1–C4, peringkat tidak dihitung. Tidak ada aspek dengan kutipan → LLM tidak dipanggil (`data_belum_cukup`).

### 8.2 Rencana rinci (`prompt_rencana_rinci.md`, `validasi_rencana`)

- Masukan per aksi teratas: id, judul, aspek, masalah, dasar_ulasan, indikator, C5, C6 (dari pemilik), nama dan kategori tempat.
- Keluaran per aksi: `langkah` (3–5), `pelaksana`, `perkiraan_waktu` (sesuai skala C6), `cek_hasil` (boleh menyarankan analisis ulang di Oelas SPK 1 bulan kemudian), `risiko`.
- Validasi: skema benar, id sama dengan masukan dan lengkap, `LANGKAH_MIN = 3` sampai `LANGKAH_MAKS = 5` langkah, tidak ada nominal uang (`POLA_RUPIAH = \brp\b|rupiah|\bribu|\bjuta`, abaikan huruf besar/kecil; batas kata supaya kata seperti "terpasang" tidak ikut ditolak).
- Dipanggil frontend saat layar hasil pertama dibuka dan setiap kali 3 aksi teratas berubah; gagal → "Rencana rinci belum tersedia".

---

## 9. Frontend

Mengikuti sistem desain Oelas (`catatan_sistem_web.md` bagian 8): satu aksen biru `#2451c7`, warna sentimen + ikon wajah, Plus Jakarta Sans, shadcn/ui, aturan antislop. Istilah teknis (C1–C6, AHP, TOPSIS, CR, bobot) hanya muncul di bagian terlipat "Detail perhitungan".

| Layar | Isi | Komponen |
|---|---|---|
| Halaman awal | link Maps + periode 3 bulan / 6 bulan / 1 tahun / Semua; "Seperti ini hasilnya" (gambar lama, ada TODO) | `FormMasukan.tsx` |
| Proses | Mengambil ulasan, Menyaring, Membaca ulasan, Menghitung keluhan per aspek, Menyusun pilihan aksi | `StatusProses.tsx` |
| Penilaian | sentimen per aspek; keluhan per aspek dalam kalimat awam (C1, C3 sebagai persen paruh awal vs akhir, C4 dalam bintang); aksi per aspek dengan pilihan Biaya dan Tenaga/waktu 1–5 + tooltip rubrik, hapus/kembalikan, tambah aksi sendiri; fokus usaha (Seimbang / Kejar rating (bawaan) / Hemat biaya); "Atur sendiri" 8 slider; tombol "Lihat urutan aksi" (nonaktif kalau CR > 0,1 atau aksi < 3) | `Penilaian.tsx`, `PengaturBobot.tsx`, `PilihanNilai.tsx` |
| Hasil | urutan aksi (skor 0–100, "Rekomendasi kuat"/"Tergantung prioritasmu", grafik alasan 6 batang, C5/C6 bisa diubah); rencana untuk 3 teratas (skeleton saat disusun); terlipat: Seberapa yakin, Detail perhitungan (perbandingan dengan baseline tidak ditampilkan di web, tetap ada di keluaran API dan `evaluasi_spk.py`); daftar ulasan; panel samping fokus usaha + sentimen | `Hasil.tsx` (wadah state), `Peringkat.tsx`, `RencanaRinci.tsx`, `DaftarUlasan.tsx` |

Refresh tidak menghilangkan hasil: id analisis disimpan di alamat halaman (`?job=<id>`) dan isian pemilik (biaya, tenaga, aksi dihapus/tambahan, fokus usaha, layar) di `localStorage` browser dengan kunci `oelas-spk:isian:<id>`. Setiap perubahan isian memanggil `/api/peringkat` lagi (debounce `JEDA_HITUNG_MS = 300`); jawaban untuk isian lama diabaikan. Kalau perubahan slider di layar hasil membuat penilaian bertentangan, urutan valid terakhir tetap tampil dengan catatan.

---

## 10. Evaluasi

- `SIMPAN_HASIL_EVAL=1` di `project/.env` → backend menyimpan hasil analisis, isian pemilik, peringkat terakhir, dan waktu tiap tahap ke `results/spk/<nama_tempat>.json` (`main._simpan_eval`).
- `backend/evaluasi_spk.py` membaca semua JSON itu dan menulis `results/spk/ringkasan_evaluasi.csv`: jumlah aksi, % aksi lolos validasi kutipan (aksi lolos ÷ (lolos + aksi dibuang karena kutipan), dari jawaban LLM yang diterima), Spearman S2–S5 dan baseline terhadap S1, peringkat 1 stabil di perturbasi, irisan 3 besar dengan baseline, rekomendasi kuat. File tanpa peringkat pemilik dihitung dengan nilai awal LLM + preset `kejar_rating` (kolom `sumber_penilaian`).
- `backend/evaluasi_rekomendasi.py` milik Oelas lama (butuh `/api/demo`), hanya jalan di branch `main`.

Tes: dari `project\web\backend`, `..\..\.venv-web\Scripts\python -m pytest -q` (`test_proba`, `test_kriteria`, `test_pipeline`, `test_llm`, `test_spk`, `test_api`, `test_evaluasi_spk`, `test_tanggal`).

---

## 11. Keterbatasan

- Aksi satu aspek mewarisi C1–C4 yang sama; pembedanya hanya C5–C6, jadi urutan dalam satu aspek sepenuhnya bergantung pada penilaian pemilik.
- Satu aksi hanya terikat ke satu aspek.
- C4 mengukur asosiasi, bukan sebab-akibat.
- Tanggal Google Maps relatif, jadi pembagian paruh C3 adalah perkiraan.
- Error model ABSA terbawa ke C1–C4; macro-F1 di sektor di luar data latih (laundry) lebih rendah. Kelas netral paling sulit dikenali.
- C5–C6 subjektif. Nilai awal Level 2a/2b preset baru dibuat peneliti (belum dari pemilik UMKM atau pakar).
- EWM kurang stabil pada sedikit alternatif (4–10 aksi), karena itu hanya dipakai sebagai pembanding.
- Aturan seri TOPSIS (selisih < 0,001) bisa mengubah posisi aksi yang skornya hampir sama (lihat bagian 6).
- Keterbatasan teknis Oelas tetap berlaku: scraping bergantung pada sesi login admin dan struktur halaman Maps, satu job latar dalam satu waktu (job rencana ikut antre di belakang scraping pengguna lain), cache LLM di memori (job sudah disimpan ke file), server laptop, ulasan dipotong 128 token, hasil LLM bisa sedikit berbeda antar-panggilan.
