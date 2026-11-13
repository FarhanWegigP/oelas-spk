# Desain Model — Dari Ulasan ke Aksi

**ABSA IndoBERT untuk ulasan usaha (Google Maps)**
Data Competition 2026 · versi 13 November 2026

Dokumen ini fokus pada **bagian model**: data, label, eksperimen, dan evaluasi. Bagian web (scraping, dashboard, LLM rekomendasi) dibahas di dokumen terpisah.

---

## 1. Ringkasan

Model mengklasifikasikan setiap ulasan ke **5 aspek umum**. Tiap aspek diberi **4 kelas sentimen**. Model dilatih sekali, lalu dipakai untuk inferensi pada ulasan Google Maps yang di-scrape oleh web.

Pertanyaan yang dijawab eksperimen:

| Kode | Pertanyaan |
|---|---|
| **RQ1** | Seberapa jauh IndoBERT mengungguli baseline klasik (TF-IDF + Logistic Regression)? |
| **RQ2** | Apakah menambah data ulasan **non-Google Maps** (Tokopedia, TripAdvisor) membantu atau merugikan performa pada ulasan Google Maps? |
| **RQ3** | Seberapa baik model bekerja pada **sektor usaha yang tidak ada di data latih** (laundry)? |

---

## 2. Dataset

Semua dataset diambil dari **kaggle.com/datasets**, sesuai aturan lomba. Status di bawah sudah dicek langsung di halaman Kaggle pada 13 November 2026.

### 2.1 Daftar dataset

| # | Dataset | Link | Sumber ulasan | Domain | Ukuran | Lisensi | Peran |
|---|---|---|---|---|---|---|---|
| D1 | Culinary Business Google Maps Review — Yogyakarta (Andhika Yuana) | https://www.kaggle.com/datasets/andhikayuana/culinary-business-google-maps-review-yogyakarta | Google Maps | Kuliner | 100.041 ulasan mentah, 5.376 tempat | MIT | Latih + uji (A, B) |
| D2 | Natural Tourist Attractions Review Dataset (dzzlr07) | https://www.kaggle.com/datasets/dzzlr07/absa-natural-tourist-attractions-review | Google Maps | Wisata | 11.620 ulasan | CC0 | Latih + uji (A, B) |
| D3a | Telkom University Bandung (TelU) Reviews | https://www.kaggle.com/datasets/onydrive/telkom-university-bandung-telu-reviews-dataset | Google Maps | Kampus | 998 ulasan | CC BY-NC 4.0 | Latih + uji (A, B) |
| D3b | Universitas Pertamina (UPer) Reviews | https://www.kaggle.com/datasets/onydrive/universitas-pertamina-uper-reviews-dataset | Google Maps | Kampus | ±700 ulasan | CC BY-NC 4.0* | Latih + uji (A, B) |
| D3c | Institute Teknologi PLN Reviews | https://www.kaggle.com/datasets/onydrive/institute-teknologi-pln-reviews-dataset | Google Maps | Kampus | 539 ulasan | CC BY-NC 4.0* | Latih + uji (A, B) |
| D3d | STIMLOG Reviews & Cyber University Reviews | https://www.kaggle.com/onydrive/datasets | Google Maps | Kampus | kecil (<200) | CC BY-NC 4.0* | Latih + uji (A, B) |
| D4 | PRDECT-ID: Indonesian Emotion Classification | https://www.kaggle.com/datasets/jocelyndumlao/prdect-id-indonesian-emotion-classification | Tokopedia | Produk | 5.400 ulasan | CC0 | Latih Model B saja |
| D5 | Pangandaran MCRS Hotel Reviews Dataset | https://www.kaggle.com/datasets/andreputrapratama/pangandaran-mcrs-hotel-reviews-dataset | TripAdvisor | Penginapan | 3.196 ulasan | Open Database | Latih Model B saja + validasi label |
| D6 | Laundry Places (Indonesia) (andri04) | https://www.kaggle.com/datasets/andri04/laundry-places-from-5-biggest-citiesindonesia | Google Maps | Laundry (jasa) | 445 ulasan unik dengan teks, 74 tempat | MIT | **Uji sektor baru saja** |

\* Lisensi dicek di halaman TelU. Dataset kampus lain dari pengunggah yang sama perlu dicek ulang saat download.

### 2.2 Kolom yang dipakai per dataset

| Dataset | File | Kolom teks | Kolom rating | Kolom ID tempat | Catatan |
|---|---|---|---|---|---|
| D1 | `data/processed-50k/reviews_cleaned.csv` | `text` (atau `text_normalized`) | `rating` | `place_id` | 72% ulasan bintang 5, jadi sampling negatif diperbanyak |
| D2 | `tourist_reviews.csv` | `text` | `rating` | `location` | Ada label manusia `accessibility`, `facility`, `activity` |
| D3 | `*_reviews.csv` | `snippet` | `rating` | nama kampus (dari nama file) | Buang baris dengan `snippet` kosong |
| D4 | `PRDECT-ID Dataset.csv` | kolom teks ulasan | `Customer Rating` | — | Topik pengiriman/packing tidak masuk 5 aspek |
| D5 | `Dataset_MCRS_Pangandaran_Kaggle.csv` | judul + isi ulasan | rating keseluruhan | nama hotel | Ada rating per aspek; buang ulasan berbahasa Inggris |
| D6 | `dataset_raw_from_webscraping.csv` | `user_reviews[].Description` (JSON) | `user_reviews[].Rating` | `title` | Sudah diekstrak ke `laundry_clean.csv` (nama pengulas dibuang) |

### 2.3 Hasil cek data laundry (D6)

| Item | Nilai |
|---|---|
| Tempat | 82 (74 punya ulasan; 79 di Bandung, 2 Surabaya) |
| Ulasan dengan teks, unik | 445 |
| Ulasan per tempat | median 8 (scraper hanya menyimpan ulasan teratas) |
| Panjang teks | median 77 karakter |
| Rating | 5★ 428 · 4★ 26 · 3★ 14 · 2★ 5 · 1★ 64 (mentah, sebelum dedup) |
| Kemungkinan berbahasa Inggris/campuran | ±50, dibuang sebelum pelabelan |

---

## 3. Skema label

### 3.1 Lima aspek

| Kode | Aspek | Definisi | Contoh kata kunci |
|---|---|---|---|
| `kualitas` | Kualitas produk/layanan inti | Mutu hal utama yang dijual atau ditawarkan | rasa, porsi, menu, pemandangan, hasil cucian, kualitas kamar, kualitas pengajaran |
| `harga` | Harga | Harga, biaya, tiket, kesesuaian harga dengan nilai | mahal, murah, worth it, tiket masuk, tarif parkir |
| `pelayanan` | Pelayanan | Sikap dan kinerja staf, kecepatan, respons | ramah, jutek, lama, cepat, tanggung jawab, antar jemput |
| `fasilitas` | Fasilitas & kebersihan | Sarana pendukung dan kebersihan tempat | toilet, mushola, AC, tempat duduk, bersih, kotor, bau |
| `lokasi` | Lokasi & akses | Kemudahan dicapai dan dijangkau | jalan rusak, parkir susah, mudah dicari, strategis, petunjuk arah |

Catatan: "parkir" masuk ke `lokasi` kalau soal akses dan ketersediaan ("susah parkir"), dan ke `fasilitas` kalau soal kondisi sarananya ("parkiran becek").

### 3.2 Empat kelas per aspek

| Kelas | Arti |
|---|---|
| `none` | Aspek tidak disebut |
| `positif` | Aspek disebut dengan penilaian baik |
| `negatif` | Aspek disebut dengan penilaian buruk |
| `netral` | Aspek disebut tanpa penilaian jelas, atau positif dan negatif seimbang |

Contoh: *"Kopinya enak tapi mahal, parkirnya susah"*

```json
{"kualitas": "positif", "harga": "negatif", "pelayanan": "none", "fasilitas": "none", "lokasi": "negatif"}
```

---

## 4. Pelabelan

### 4.1 Jumlah sampel

| Domain | Sumber | Dilabeli | Strategi sampling |
|---|---|---|---|
| Kuliner | D1 | 600 | Stratified per rating, ulasan ≤3★ diperbanyak hingga ±40%; maksimal 3 ulasan per tempat |
| Wisata | D2 | 500 | Stratified per rating dan lokasi |
| Kampus | D3 | 400 | Proporsional per kampus; buang teks kosong |
| Produk | D4 | 300 | Stratified per rating |
| Penginapan | D5 | 300 | Hanya ulasan berbahasa Indonesia; stratified per rating |
| Laundry | D6 | ±400 | Semua ulasan berbahasa Indonesia |
| **Total** | | **±2.500** | |

Semua sampel: buang ulasan di bawah 3 kata, buang duplikat teks.

### 4.2 Proses

1. **Pelabelan oleh LLM.** Prompt berisi definisi aspek (bagian 3.1), definisi kelas (bagian 3.2), 5–8 contoh berlabel, dan output JSON seperti contoh di atas. Kirim 20 ulasan per panggilan, `temperature = 0`.
2. **Validasi manual.** Cek ±150 sampel (±30 per domain Maps + laundry + hotel) oleh 2 anggota tim. Laporkan akurasi per aspek dan Cohen's kappa antara label LLM dan label manusia.
3. **Validasi silang dengan label bawaan dataset:**
   - D2 (wisata): `accessibility` → `lokasi`, `facility` → `fasilitas`, `activity` → `kualitas`. Hitung kesesuaian label LLM dengan label manusia bawaan.
   - D5 (hotel): rating per aspek ≤2 seharusnya berlabel `negatif`, ≥4 berlabel `positif` atau `none`. Pemetaan: Cleanliness → `fasilitas`, Location → `lokasi`, Service → `pelayanan`, Value → `harga`, Rooms → `kualitas`.
4. **Koreksi.** Label yang salah di sampel validasi diperbaiki. Kalau akurasi satu aspek di bawah 70%, perbaiki prompt dan label ulang aspek itu.

---

## 5. Pembagian data

Pembagian dilakukan **sebelum** training apa pun, dan dikelompokkan per tempat (`place_id`/lokasi/kampus) supaya ulasan dari tempat yang sama tidak muncul di latih sekaligus uji.

| Pool | Latih | Validasi | Uji |
|---|---|---|---|
| Maps (kuliner + wisata + kampus) | 70% | 15% | 15% → **Test-Maps** |
| PRDECT-ID + hotel | 100% (hanya untuk Model B) | — | — |
| Laundry | — | — | 100% → **Test-Laundry** |

Aturan penting:
- **Test-Maps dan Test-Laundry dipakai identik oleh semua model.**
- Data non-Maps tidak pernah masuk validasi atau uji.
- Validasi (15% Maps) dipakai untuk early stopping dan pemilihan threshold.

---

## 6. Model

### 6.1 Daftar model

| Model | Data latih | Tujuan |
|---|---|---|
| **Baseline** — TF-IDF + Logistic Regression | Maps (sama dengan Model A) | Pembanding klasik (RQ1) |
| **Model A** — IndoBERT, Maps-only | Kuliner + wisata + kampus | Model utama (RQ1, RQ3) |
| **Model B** — IndoBERT, lintas platform | Data Model A + PRDECT-ID + hotel | Uji pengaruh data non-Maps (RQ2, RQ3) |
| *Model B′ (opsional)* — IndoBERT, lintas platform, jumlah sama | Jumlah total sama dengan A; sebagian data Maps diganti data non-Maps | Memisahkan efek *platform* dari efek *jumlah data* |

### 6.2 Arsitektur IndoBERT

- **Pretrained model:** `indobenchmark/indobert-base-p1` — https://huggingface.co/indobenchmark/indobert-base-p1
- **Struktur:** satu encoder IndoBERT bersama, lalu 5 head klasifikasi (satu per aspek). Tiap head adalah linear layer 768 → 4 kelas, di atas representasi token `[CLS]`.
- **Loss:** jumlah cross-entropy dari 5 head. Pakai bobot kelas (inverse frequency) karena kelas `none` mendominasi.

### 6.3 Hyperparameter awal

| Parameter | Nilai |
|---|---|
| Max sequence length | 128 token (cek persentil 95 panjang ulasan; naikkan ke 256 kalau perlu) |
| Batch size | 16 |
| Learning rate | 2e-5 |
| Optimizer | AdamW, weight decay 0,01 |
| Warmup | 10% dari total langkah |
| Epoch | maksimal 6, early stopping (patience 2) berdasarkan macro-F1 validasi |
| Seed | 3 seed (42, 123, 2026) untuk Model A dan B |
| Hardware | Google Colab GPU (T4) |

**Semua setting identik antara Model A dan Model B.** Satu-satunya perbedaan adalah data latih.

### 6.4 Baseline TF-IDF + LR

- TF-IDF unigram + bigram, `min_df = 2`, `max_features = 20.000`, teks sudah dinormalisasi (lowercase, normalisasi slang).
- 5 classifier Logistic Regression terpisah (satu per aspek), `class_weight = "balanced"`.

---

## 7. Evaluasi

### 7.1 Metrik

| Metrik | Penjelasan |
|---|---|
| **Macro-F1 per aspek** | F1 rata-rata 4 kelas pada satu aspek |
| **Macro-F1 keseluruhan** | Rata-rata macro-F1 kelima aspek. Ini **metrik utama** |
| F1 deteksi aspek | Benar/salah mendeteksi aspek disebut atau tidak (`none` vs selain `none`) |
| Akurasi sentimen | Akurasi kelas sentimen, hanya pada aspek yang benar-benar disebut |
| F1 per domain | Macro-F1 dipisah per kuliner / wisata / kampus / laundry |

Model A dan B dilaporkan sebagai **rata-rata ± standar deviasi dari 3 seed**.

### 7.2 Set uji

| Set uji | Isi | Menjawab |
|---|---|---|
| **Test-Maps** | 15% data Maps yang disisihkan (kuliner, wisata, kampus) | RQ1, RQ2 |
| **Test-Laundry** | ±400 ulasan laundry | RQ3 |

### 7.3 Tabel hasil yang disiapkan

**Tabel 1 — Performa di Test-Maps**

| Model | Macro-F1 | kualitas | harga | pelayanan | fasilitas | lokasi |
|---|---|---|---|---|---|---|
| TF-IDF + LR | | | | | | |
| Model A | ± | | | | | |
| Model B | ± | | | | | |

**Tabel 2 — Performa per domain**

| Model | Kuliner | Wisata | Kampus | Laundry (sektor baru) |
|---|---|---|---|---|
| TF-IDF + LR | | | | |
| Model A | | | | |
| Model B | | | | |

**Tabel 3 — Kualitas label LLM**

| Domain | Akurasi vs manual | Kappa | Kesesuaian dengan label bawaan |
|---|---|---|---|
| Kuliner | | | — |
| Wisata | | | vs `accessibility`/`facility`/`activity` |
| Kampus | | | — |
| Hotel | | | vs rating per aspek |
| Laundry | | | — |

### 7.4 Cara membaca hasil

- **RQ2:** Model B dianggap lebih baik hanya kalau selisih rata-rata macro-F1 di Test-Maps lebih besar dari standar deviasi antar-seed. Kalau selisihnya di bawah itu, kesimpulannya "tidak ada perbedaan berarti".
- **RQ3:** Bandingkan F1 laundry dengan rata-rata F1 domain Maps. Penurunan kecil berarti model bisa dipakai lintas sektor. Penurunan besar dibahas per aspek, untuk melihat aspek mana yang paling bergantung pada domain.
- **Model terbaik** di Test-Maps menjadi model yang dipakai di web.

---

## 8. Pemakaian model di web

- Model terbaik disimpan (`model.safetensors` + tokenizer), lalu di-load sekali saat server menyala.
- Inferensi berjalan di CPU. Untuk 150 ulasan per tempat, waktunya beberapa detik.
- Output per ulasan: 5 label aspek. Output agregat per tempat: proporsi positif/negatif/netral tiap aspek, plus contoh ulasan negatif per aspek untuk diteruskan ke LLM rekomendasi.

---

## 9. Risiko dan mitigasi

| Risiko | Mitigasi |
|---|---|
| Label LLM kurang akurat | Validasi manual 150 sampel + validasi silang dengan label bawaan D2 dan D5; laporkan akurasinya apa adanya |
| Data sangat positif (72% bintang 5 di kuliner) | Sampling negatif diperbanyak, bobot kelas pada loss |
| Kelas `none` mendominasi | Bobot kelas; metrik utama macro-F1 (bukan akurasi) |
| Model B unggul hanya karena datanya lebih banyak | Model B′ dengan jumlah sama, atau tulis sebagai keterbatasan |
| Ulasan berbahasa Inggris (hotel, laundry) | Filter deteksi bahasa sebelum pelabelan |
| GPU Colab habis | Kurangi max length ke 96 atau epoch ke 4; cadangan: IndoBERT sebagai feature extractor + Logistic Regression |
| Lisensi kampus non-komersial | Aman untuk lomba/riset; dikeluarkan kalau web dikomersialkan |

---

## 10. Struktur folder

```
project/
├── data/
│   ├── raw/                 # file asli dari Kaggle
│   ├── interim/             # sudah diseragamkan: text, rating, place, domain, source
│   ├── labeled/             # hasil label LLM + koreksi manual
│   └── splits/              # train_A.csv, train_B.csv, val.csv, test_maps.csv, test_laundry.csv
├── notebooks/
│   ├── 01_gabung_data.ipynb
│   ├── 02_label_llm.ipynb
│   ├── 03_validasi_label.ipynb
│   ├── 04_baseline_tfidf.ipynb
│   ├── 05_train_indobert.ipynb   # parameter: data=A|B, seed
│   └── 06_evaluasi.ipynb
└── models/
    └── indobert_absa_best/
```

Format seragam di `data/interim/`:

| Kolom | Isi |
|---|---|
| `text` | teks ulasan |
| `rating` | 1–5 |
| `place_name` | nama tempat |
| `domain` | kuliner / wisata / kampus / produk / penginapan / laundry |
| `source` | google_maps / tokopedia / tripadvisor |

---

## 11. Referensi

- Wilie, B., dkk. (2020). *IndoNLU: Benchmark and Resources for Evaluating Indonesian Natural Language Understanding.* arXiv:2009.05387. — Sumber model IndoBERT. *Catatan: paper ini lebih tua dari 5 tahun, tetapi tetap dipakai karena merupakan publikasi asli model IndoBERT yang digunakan; belum ada pengganti yang menjadi rujukan utama untuk model ini.*
- Sutoyo, R., dkk. (2022). PRDECT-ID: Indonesian product reviews dataset for emotions classification tasks. *Data in Brief.* DOI: 10.1016/j.dib.2022.108554 — Sumber D4.
- Yuana, A. (2026). *Culinary Business Google Maps Reviews — Yogyakarta.* Kaggle Dataset. — Sumber D1 (sitasi sesuai permintaan pembuat dataset).
- Dataset D2, D3, D5, D6: sitasi menggunakan nama pengunggah, judul, tahun, dan URL Kaggle pada bagian 2.1.
