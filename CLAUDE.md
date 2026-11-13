# CLAUDE.md — Dari Ulasan ke Aksi (bagian model ABSA)

Proyek lomba **Data Competition 2026** (kategori S1, karya tulis ilmiah).
Pengumpulan karya: **16 November 2026**. Utamakan hasil yang selesai dan bisa dilaporkan, bukan yang sempurna.

Repo ini hanya untuk **bagian model**: data, label, training, evaluasi. Web (scraping, dashboard, LLM rekomendasi) ada di repo/dokumen terpisah.

Bahasa komunikasi: bahasa Indonesia sederhana, langsung ke inti. Komentar kode dan nama variabel boleh bahasa Inggris.

---

## Tujuan model

Klasifikasi setiap ulasan ke **5 aspek**, tiap aspek **4 kelas** sentimen. Dilatih sekali, lalu dipakai untuk inferensi ulasan Google Maps.

Pertanyaan penelitian:
- **RQ1** — IndoBERT vs baseline TF-IDF + Logistic Regression.
- **RQ2** — Apakah data non-Google Maps (Tokopedia, TripAdvisor) membantu atau merugikan performa di ulasan Google Maps? (Model A vs Model B)
- **RQ3** — Seberapa baik model di sektor yang tidak ada di data latih (laundry)?

---

## Aturan wajib (jangan dilanggar)

1. **Semua data dari kaggle.com/datasets.** Jangan menambah sumber data lain tanpa persetujuan.
2. **Split dibuat sekali, sebelum training apa pun**, dikelompokkan per tempat (`place_name`). Ulasan dari tempat yang sama tidak boleh ada di latih dan uji sekaligus. Simpan split ke `data/splits/` dan jangan dibuat ulang.
3. **`test_maps.csv` dan `test_laundry.csv` identik untuk semua model.** Jangan dipakai untuk tuning, threshold, atau early stopping.
4. **Data non-Maps (D4 PRDECT-ID, D5 hotel) hanya masuk `train_B.csv`.** Tidak pernah masuk validasi atau uji.
5. **Laundry (D6) hanya untuk uji.** Tidak pernah masuk latih atau validasi.
6. **Model A dan Model B memakai setting identik** (arsitektur, hyperparameter, seed, jumlah epoch maksimal). Satu-satunya beda: data latih.
7. Jangan menulis ulang file di `data/raw/`. Semua olahan masuk `data/interim/` ke atas.
8. API key LLM dibaca dari environment variable (`.env`), tidak pernah ditulis di kode atau notebook. `.env`, `data/`, dan `models/` tidak di-commit.
9. Buang nama pengulas dan URL profil dari semua data olahan.
10. Angka di laporan harus berasal dari output kode yang dijalankan. Jangan menebak atau mengisi tabel hasil secara manual.

---

## Dataset

| Kode | Dataset | Sumber | Domain | Peran |
|---|---|---|---|---|
| D1 | Culinary Business Google Maps Review — Yogyakarta | Google Maps | Kuliner | Latih + uji (A, B) |
| D2 | Natural Tourist Attractions Review | Google Maps | Wisata | Latih + uji (A, B) |
| D3 | Ulasan kampus: TelU (998), UPer (803), IT PLN (539), Cyber University (78) | Google Maps | Kampus | Latih + uji (A, B) |
| D4 | PRDECT-ID | Tokopedia | Produk | Latih Model B saja |
| D5 | Pangandaran MCRS Hotel Reviews | TripAdvisor | Penginapan | Latih Model B saja + validasi label |
| D6 | Laundry Places (Indonesia) | Google Maps | Laundry | Uji sektor baru saja |

Kolom per file:

| Data | File | Teks | Rating | Tempat | Catatan |
|---|---|---|---|---|---|
| D1 | `data/processed-50k/reviews_cleaned.csv` | `text` / `text_normalized` | `rating` | `place_id` | 72% bintang 5 → perbanyak sampel ≤3★ |
| D2 | `tourist_reviews.csv` | `text` | `rating` | `location` | Ada label manusia `accessibility`, `facility`, `activity` |
| D3 | `*_reviews.csv` | `snippet` | `rating` | dari nama file | Buang `snippet` kosong |
| D4 | `PRDECT-ID Dataset.csv` | kolom ulasan | `Customer Rating` | — | |
| D5 | `Dataset_MCRS_Pangandaran_Kaggle.csv` | judul + isi | rating keseluruhan | nama hotel | Ada rating per aspek; buang ulasan bahasa Inggris |
| D6 | `laundry_clean.csv` (dari `dataset_raw_from_webscraping.csv`) | `Description` | `Rating` | `title` | Ekstrak dari JSON `user_reviews` |

Format seragam di `data/interim/` (satu file per dataset, kolom sama):

| Kolom | Isi |
|---|---|
| `text` | teks ulasan |
| `rating` | 1–5 (int) |
| `place_name` | nama tempat |
| `domain` | kuliner / wisata / kampus / produk / penginapan / laundry |
| `source` | google_maps / tokopedia / tripadvisor |

Filter umum: buang ulasan < 3 kata, duplikat teks, dan ulasan bukan bahasa Indonesia.

---

## Skema label

Lima aspek (urutan kolom selalu begini):

| Kode | Aspek | Contoh |
|---|---|---|
| `kualitas` | Kualitas produk/layanan inti | rasa, porsi, pemandangan, hasil cucian, kualitas kamar |
| `harga` | Harga | mahal, murah, worth it, tiket masuk, tarif parkir |
| `pelayanan` | Pelayanan staf | ramah, jutek, lama, cepat, antar jemput |
| `fasilitas` | Fasilitas & kebersihan | toilet, mushola, AC, bersih, kotor, parkiran becek |
| `lokasi` | Lokasi & akses | jalan rusak, susah parkir, strategis, mudah dicari |

"Parkir": ketersediaan/akses → `lokasi`; kondisi sarana → `fasilitas`.

Empat kelas: `none`, `positif`, `negatif`, `netral` (disebut tanpa penilaian jelas, atau positif dan negatif seimbang).

**Sentimen campuran** (positif dan negatif untuk aspek yang sama dalam satu ulasan):
1. Salah satu jelas dominan → pakai yang dominan. Contoh: *"pelayanannya ramah sih, tapi lama banget nunggu 1 jam, kecewa"* → `pelayanan: negatif`.
2. Seimbang → `netral`.
3. LLM juga mengisi penanda `campuran: true/false` per aspek. Penanda ini **tidak dipakai untuk melatih model**; hanya untuk menghitung jumlah kasus campuran dan analisis error.

Format label (JSON, satu objek per ulasan) yang dipakai untuk training:

```json
{"kualitas": "positif", "harga": "negatif", "pelayanan": "none", "fasilitas": "none", "lokasi": "negatif"}
```

Di CSV berlabel: satu kolom per aspek dengan nilai salah satu dari 4 kelas, plus kolom `campuran_<aspek>` (bool) yang dikecualikan dari input training. Validasi setiap label LLM terhadap skema ini; baris yang tidak valid dicatat dan dilabeli ulang, bukan dibuang diam-diam.

---

## Pelabelan

Target sampel: kuliner 600, wisata 500, kampus 400, produk 300, penginapan 300, laundry ±400 (total ±2.500).
Kuliner: stratified per rating, ≤3★ sekitar 40%, maksimal 3 ulasan per tempat.

Proses:
1. **LLM** — prompt berisi definisi aspek, definisi kelas, 5–8 contoh berlabel, output JSON. 20 ulasan per panggilan, `temperature = 0`. Simpan prompt dan respons mentah ke `data/labeled/raw_responses/` agar bisa diaudit dan dilanjutkan kalau terputus (cache per ulasan).
2. **Validasi manual** — ±150 sampel, 2 anggota tim. Hitung akurasi per aspek dan Cohen's kappa (LLM vs manusia).
3. **Validasi silang dengan label bawaan:**
   - **D2 (wisata):** `accessibility`→`lokasi`, `facility`→`fasilitas`, `activity`→`kualitas`. Label D2 hanya 3 nilai; `neutral` kemungkinan berarti "tidak disebut".
     - Cek dulu: tampilkan 20 ulasan berlabel `neutral` untuk dibaca tim. Lanjut hanya setelah tim memastikan artinya.
     - Ukur terpisah: (a) ulasan D2 `positive`/`negative` → persen label LLM sama persis (kesesuaian polaritas); (b) ulasan D2 `neutral` → persen LLM memberi `none` atau `netral`.
     - Hasil `activity`→`kualitas` dilaporkan dengan catatan (pemetaan tidak sempurna).
   - **D5 (hotel):** rating aspek ≤2 → `negatif`, ≥4 → `positif`/`none`; Cleanliness→`fasilitas`, Location→`lokasi`, Service→`pelayanan`, Value→`harga`, Rooms→`kualitas`.
4. **Koreksi** — label salah di sampel validasi diperbaiki. Akurasi satu aspek < 70% → perbaiki prompt, label ulang aspek itu.

---

## Pembagian data

| Pool | Latih | Validasi | Uji |
|---|---|---|---|
| Maps (kuliner + wisata + kampus) | 70% | 15% | 15% → `test_maps.csv` |
| D4 + D5 | 100% hanya untuk Model B | — | — |
| Laundry | — | — | 100% → `test_laundry.csv` |

Gunakan `GroupShuffleSplit` (atau sejenis) dengan grup `place_name`, stratifikasi per `domain` sebisanya, seed 42.

File output: `train_A.csv`, `train_B.csv` (= train_A + D4 + D5), `val.csv`, `test_maps.csv`, `test_laundry.csv`.

---

## Model

| Model | Data latih |
|---|---|
| Baseline TF-IDF + LR | `train_A.csv` |
| Model A — IndoBERT | `train_A.csv` |
| Model B — IndoBERT | `train_B.csv` |
| Model B′ (opsional) | jumlah total sama dengan A; sebagian Maps diganti non-Maps |

**IndoBERT:** `indobenchmark/indobert-base-p1`. Satu encoder bersama + 5 head linear (768 → 4) di atas `[CLS]`. Loss = jumlah cross-entropy 5 head.

**Bobot kelas diuji dulu, tidak langsung dipakai** (dasar: `referensi_keputusan_model.md`, K7):
1. Jalankan Model A seed 42 dua kali: dengan bobot kelas (inverse frequency) dan tanpa.
2. Pilih yang macro-F1 **validasi** lebih tinggi (bukan test).
3. Kunci pilihan itu (`use_class_weight` di config) untuk semua run berikutnya: Model A, B, B′, semua seed. Catat hasil kedua run di `results/`.

Hyperparameter:

| Parameter | Nilai |
|---|---|
| Max length | 128 (cek persentil 95; naikkan ke 256 kalau perlu) |
| Batch size | 16 |
| Learning rate | 2e-5 |
| Optimizer | AdamW, weight decay 0,01 |
| Warmup | 10% total langkah |
| Epoch | maks 6, early stopping patience 2 pada macro-F1 validasi |
| Seed | 42, 123, 2026 |
| Hardware | Google Colab T4 |

**Baseline:** TF-IDF unigram + bigram, `min_df=2`, `max_features=20000`, teks dinormalisasi; 5 Logistic Regression terpisah, `class_weight="balanced"`.

Kalau GPU habis: max length 96 atau epoch 4. Cadangan terakhir: IndoBERT sebagai feature extractor + Logistic Regression (catat di laporan).

---

## Evaluasi

Metrik utama: **macro-F1 keseluruhan** = rata-rata macro-F1 (4 kelas) dari 5 aspek.
Metrik tambahan: macro-F1 per aspek, F1 deteksi aspek (`none` vs bukan), akurasi sentimen pada aspek yang disebut, macro-F1 per domain.

Model A dan B dilaporkan sebagai **rata-rata ± standar deviasi 3 seed**.

Tabel yang harus dihasilkan otomatis ke `results/`:
1. Performa di Test-Maps (macro-F1 + per aspek) untuk Baseline, A, B.
2. Performa per domain (kuliner, wisata, kampus, laundry).
3. Kualitas label LLM (akurasi, kappa, kesesuaian dengan label bawaan D2/D5).

Cara membaca:
- **RQ2:** B dianggap lebih baik hanya kalau selisih rata-rata macro-F1 > standar deviasi antar-seed. Kalau tidak, tulis "tidak ada perbedaan berarti".
- **RQ3:** bandingkan F1 laundry dengan rata-rata F1 domain Maps; bahas per aspek kalau turun besar.
- Model terbaik di Test-Maps disimpan ke `models/indobert_absa_best/` untuk dipakai web.

---

## Output untuk web

- Simpan `model.safetensors` + tokenizer + `label_config.json` (urutan aspek dan kelas).
- Inferensi harus jalan di CPU. Sediakan fungsi `predict(texts: list[str]) -> list[dict]` dengan format label di atas.
- Agregat per tempat: proporsi positif/negatif/netral per aspek + contoh ulasan negatif per aspek (untuk LLM rekomendasi).

---

## Struktur folder

```
project/
├── data/
│   ├── raw/          # file asli Kaggle (read-only)
│   ├── interim/      # format seragam
│   ├── labeled/      # label LLM + koreksi manual (+ raw_responses/)
│   └── splits/       # train_A, train_B, val, test_maps, test_laundry
├── notebooks/
│   ├── 01_gabung_data.ipynb
│   ├── 02_label_llm.ipynb
│   ├── 03_validasi_label.ipynb
│   ├── 04_baseline_tfidf.ipynb
│   ├── 05_train_indobert.ipynb   # parameter: data=A|B, seed
│   └── 06_evaluasi.ipynb
├── src/              # fungsi yang dipakai ulang (load data, skema label, metrik, predict)
├── results/          # tabel dan grafik hasil (CSV/PNG)
└── models/
    └── indobert_absa_best/
```

Kode yang dipakai di lebih dari satu notebook dipindah ke `src/`. Notebook harus bisa dijalankan ulang dari atas ke bawah di Colab.

---

## Referensi

- Dasar setiap keputusan desain (14 keputusan, dengan DOI, indeks, dan kendala) ada di `referensi_keputusan_model.md`. Kalau ingin mengubah keputusan desain, cek file itu dulu dan sebutkan nomor keputusannya (K1–K14).
- IndoBERT: Wilie dkk. (2020), IndoNLU, AACL-IJCNLP 2020, DOI 10.18653/v1/2020.aacl-main.85.
- D4: Sutoyo dkk. (2022), PRDECT-ID, *Data in Brief*, DOI 10.1016/j.dib.2022.108554.
- D1: Yuana, A. (2026), Culinary Business Google Maps Reviews — Yogyakarta, Kaggle.
- Dataset lain: nama pengunggah, judul, tahun, URL Kaggle.

---

## Gaya kerja

- Kerjakan bertahap sesuai urutan notebook; jangan lompat ke training sebelum split tersimpan.
- Setiap selesai satu tahap, laporkan singkat: apa yang dihasilkan, jumlah baris, dan masalah yang ditemukan.
- Kalau menemukan kebocoran data (tempat sama di latih dan uji, laundry masuk latih, dll.), berhenti dan laporkan dulu.
- Jangan menambah model, dataset, atau eksperimen baru tanpa persetujuan. Waktu terbatas.