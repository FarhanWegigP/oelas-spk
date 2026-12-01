# Catatan Bahan LKTI: Dari Ulasan ke Aksi (Oelas)

Bahan lengkap untuk mengisi `LKTI.docx`. Disusun 15 November 2026 dari file hasil yang benar-benar ada di repo.
**Semua angka di catatan ini disalin dari `project/results/*.csv`** (nama file disebut di tiap tabel), sesuai aturan CLAUDE.md nomor 10. Jangan mengubah angka secara manual; kalau perlu angka baru, jalankan ulang notebook/skripnya.

Konvensi penulisan di LKTI: desimal memakai koma (0,651), angka dibulatkan 3 desimal untuk F1/kappa dan 1 desimal untuk persen.

Bagian yang ditandai **[TIM]** butuh keputusan atau data dari tim.

---

## 0. Koreksi atas draf LKTI.docx yang sudah ada

Bagian I–III di LKTI.docx ditulis sebelum eksperimen selesai. Beberapa kalimat tidak lagi sesuai dengan yang benar-benar dikerjakan:

| Bagian | Draf menulis | Yang sebenarnya (sumber) | Perbaikan |
|---|---|---|---|
| Ringkasan, 3.2 | validasi manual oleh **dua** anggota tim | **tiga** anotator, label manusia = suara terbanyak (notebook 03, `kesepakatan_antar_anotator.csv`) | ganti jadi tiga anotator |
| 3.2 | LLM dengan **temperature 0** | model `gemini-4-argon`; Gemini 3.6 ke atas mengabaikan temperature sehingga tidak dikirim (notebook 02). Keluaran dipaksa lewat skema JSON | hapus "temperature 0", sebut skema JSON |
| 3.2 | **lima sampai delapan** contoh berlabel | **8** contoh buatan sendiri (bukan dari dataset) | tulis 8 contoh |
| 3.2 | aspek < 70% diperbaiki promptnya | tidak ada aspek di bawah 70% (terendah 79,3%), jadi tidak ada pelabelan ulang | tambahkan kalimat ini |
| 2.2 | tahap 3 kata dibuang di pembersihan | filter < 3 kata dijalankan saat pengambilan sampel (notebook 02), bukan notebook 01 | sesuaikan urutan |
| 2.3 | target sampel kuliner 600, wisata 500, ... | sampel awal notebook 02 (2.488, `sampel.csv`) **tidak dipakai**. Data berlabel final **5.273** berasal dari `interim/sample_to_label.csv`: 977 per domain + 388 laundry (aturan sampling lengkap di bagian 2.3) | ganti target lama dengan aturan di 2.3 |
| 2.2 | sampel kuliner ≤3★ sekitar 40%, maks. 3 per tempat | aturan 40% ≤3★ ternyata dipakai di kuliner, wisata, dan produk (tepat 391 dari 977); maks. 3 per tempat di kuliner, 45 per lokasi di wisata | pakai aturan di 2.3 |
| 3.2 | model, prompt, 20 ulasan per panggilan dari notebook 02 | label final (`labels.jsonl`, `labeled_reviews.csv`, punya kolom `catatan`) dibuat oleh proses di luar notebook 02; folder `raw_responses/` kosong | **[TIM]** konfirmasi model, prompt, dan ukuran batch yang dipakai anggota yang menjalankan pelabelan 5.273 ulasan |
| 3.4 | Tabel hyperparameter belum lengkap | lihat Tabel 3.1 di bawah (`config_training.json`) | isi |
| 3.4 | belum ada uji bobot kelas | sudah diuji: tanpa bobot kelas lebih baik (bagian 3.4 di bawah) | tambahkan |
| judul + Bab I | rekomendasi berbasis LLM disebut di judul | Bab III belum punya subbab sistem rekomendasi | tambahkan 3.6 dan 4.5 (bahan di bawah) |
| 3.1 | "dibahas sebagai keterbatasan pada Bab 6" | Bab keterbatasan di template = 6.2 | tetap, sudah benar |

---

## 1. Identitas dan Ringkasan Eksekutif

- Judul tetap. Nama produk web: **Oelas** (ejaan lama "oe" = "u", *oelas* = *ulas*).
- Tim (sementara): **Regina, Althafino, Farha**. Institusi: Universitas Sebelas Maret. Kategori: S1.

Angka untuk mengisi [ISI] di Ringkasan Eksekutif:
- N ulasan berlabel = **5.273** (5.123 dilabeli LLM, 150 diganti label manusia).
- n validasi manual = **150** (30 per domain: kuliner, wisata, kampus, laundry, penginapan), 3 anotator.
- kappa LLM vs manusia per aspek: **0,646–0,918**; akurasi **79,3–95,3%**.
- RQ1: macro-F1 Test-Maps IndoBERT (Model A) **0,651 ± 0,018** vs baseline **0,548** (selisih 0,103).
- RQ2: Model B **0,644 ± 0,002**; selisih B − A = **−0,008**, lebih kecil dari SD antar-seed Model A (0,018) → tidak ada perbedaan berarti.
- RQ3: laundry Model A **0,545 ± 0,005** vs rata-rata domain Maps **0,635** (turun 0,090).
- Kalimat untuk tim web: "Pada enam tempat contoh, sistem rekomendasi menghasilkan 26 rencana aksi yang seluruh kutipan buktinya terverifikasi berasal dari ulasan asli; satu usulan aksi dibuang otomatis karena kutipannya tidak cocok."

---

## 2. Bab II Deskripsi Sumber Data

### 2.1 Sumber (Tabel 2.1, lengkapi kolom pengunggah dan URL)

| Kode | Dataset | Pengunggah Kaggle | URL | Lisensi |
|---|---|---|---|---|
| D1 | Culinary Business Google Maps Review – Yogyakarta | Andhika Yuana (Yuana, 2026) | kaggle.com/datasets/andhikayuana/culinary-business-google-maps-review-yogyakarta | MIT |
| D2 | Natural Tourist Attractions Review Dataset | dzzlr07 | kaggle.com/datasets/dzzlr07/absa-natural-tourist-attractions-review | CC0 |
| D3 | TelU, UPer, IT PLN, Cyber University Reviews | onydrive | kaggle.com/datasets/onydrive/telkom-university-bandung-telu-reviews-dataset (dan dataset sejenis dari pengunggah yang sama) | CC BY-NC 4.0 |
| D4 | PRDECT-ID | jocelyndumlao; publikasi Sutoyo dkk. (2022), *Data in Brief*, DOI 10.1016/j.dib.2022.108554 | kaggle.com/datasets/jocelyndumlao/prdect-id-indonesian-emotion-classification | CC0 |
| D5 | Pangandaran MCRS Hotel Reviews | andreputrapratama | kaggle.com/datasets/andreputrapratama/pangandaran-mcrs-hotel-reviews-dataset | Open Database |
| D6 | Laundry Places (Indonesia) | andri04 | kaggle.com/datasets/andri04/laundry-places-from-5-biggest-citiesindonesia | MIT |

Periode ulasan (dihitung dari kolom tanggal di file mentah, 15 Nov 2026):

| Kode | Periode ulasan | Cara menghitung |
|---|---|---|
| D1 | sampai ±11 tahun sebelum pengambilan; diambil pengunggah 7 Juni 2026 (nama file `20260607_raw_reviews_100k.csv`) | tanggal relatif Google Maps ("3 bulan lalu"), terlama ±4.015 hari |
| D2 | 15 Februari 2019 s.d. 21 Februari 2023 | kolom `datetime` |
| D3 | sampai ±13 tahun sebelum pengambilan; tanggal pengambilan tidak dicantumkan | tanggal relatif, terlama ±4.745 hari |
| D4 | tidak ada kolom tanggal | – |
| D5 | 16 Juli 2012 s.d. 28 Oktober 2026 | kolom `publishedDate` |
| D6 | sampai ±7 tahun sebelum pengambilan; tanggal pengambilan tidak dicantumkan | tanggal relatif, terlama ±2.555 hari |

Tanggal relatif dikonversi dengan aturan yang sama dengan web (hari = 1, minggu = 7, bulan = 30, tahun = 365), jadi hanya perkiraan.

### 2.2 Pembersihan (Tabel 2.2, dari keluaran notebook 01)

| Dataset | Awal | Setelah buang teks kosong | Setelah buang duplikat | Setelah buang bahasa Inggris (akhir) |
|---|---|---|---|---|
| D1 kuliner | 46.348 | 46.348 | 46.347 | 46.131 |
| D2 wisata | 11.620 | 11.620 | 11.604 | 11.542 |
| D3 kampus | 2.418 | 1.446 | 1.370 | 1.193 |
| D4 produk | 5.400 | 5.400 | 5.305 | 5.248 |
| D5 penginapan | 2.640 | 2.640 | 1.320 | 1.317 |
| D6 laundry | 445 | 445 | 445 | 418 |

Catatan:
- D1 berangkat dari file `processed-50k/reviews_cleaned.csv` (46.348 baris), bukan 100.041 ulasan mentah.
- D3: teks kosong banyak di UPer (554 dari 803) dan IT PLN (352 dari 539).
- D5: separuh baris duplikat (judul + isi yang sama). Bahasa terdeteksi: 2.640 Indonesia, 516 Inggris, sisanya bahasa lain; yang dipakai baris berbahasa Indonesia.
- Aturan bahasa: yang dibuang hanya yang terdeteksi bahasa Inggris oleh `langdetect` (seed 42), karena langdetect sering salah pada ulasan Indonesia yang pendek atau informal.
- Filter < 3 kata dijalankan saat pengambilan sampel pelabelan (notebook 02).

Ringkasan rating setelah pembersihan (`ringkasan_data.csv`):

| Dataset | Ulasan | Tempat | ★1 | ★2 | ★3 | ★4 | ★5 |
|---|---|---|---|---|---|---|---|
| D1 | 46.131 | 4.988 | 2.657 | 932 | 2.143 | 7.486 | 32.913 |
| D2 | 11.542 | 25 | 205 | 172 | 828 | 2.755 | 7.582 |
| D3 | 1.193 | 4 | 97 | 20 | 43 | 159 | 874 |
| D4 | 5.248 | 1.300 | 1.750 | 557 | 458 | 392 | 2.091 |
| D5 | 1.317 | 17 | 4 | 11 | 48 | 163 | 1.091 |
| D6 | 418 | 71 | 51 | 2 | 10 | 22 | 333 |

D1: 71,3% ulasan bintang 5 (32.913/46.131), alasan sampling bertingkat per rating.

### 2.3 Data berlabel dan pembagian

Data berlabel final (`labeled_final.csv`): **5.273 ulasan** = 977 × 5 domain + 388 laundry. Sumber label: 5.123 LLM, 150 manual (sampel validasi diganti label manusia).

Cara sampel diambil (disimpulkan dari data `interim/sample_to_label.csv`, `interim/all_reviews.csv`, dan `labeled_reviews.csv`):
- Kumpulan awal: `all_reviews.csv`, **64.685 ulasan** gabungan semua domain setelah pembersihan dan pembuangan ulasan < 3 kata (kuliner 45.826, wisata 11.105, produk 5.072, penginapan 1.317, kampus 977, laundry 388).
- **977 per domain** = seluruh ulasan kampus setelah penyaringan (domain Google Maps terkecil). Domain lain disamakan ke jumlah ini supaya tiap domain berbobot sama. Kampus dan laundry diambil semua.
- **40% ulasan bintang ≤ 3** di kuliner, wisata, dan produk (tepat 391 dari 977), untuk menambah ulasan bernada negatif. Penginapan hanya punya 63 ulasan ≤ 3 bintang, jadi semuanya diambil dan sisanya dari 4–5 bintang.
- **Batas per tempat**: maks. 3 ulasan per tempat di kuliner (977 ulasan dari 791 tempat) dan maks. 45 per lokasi di wisata.

Sebaran rating sampel berlabel (`labeled_reviews.csv`):

| Domain | ★1 | ★2 | ★3 | ★4 | ★5 |
|---|---|---|---|---|---|
| Kuliner | 170 | 66 | 155 | 101 | 485 |
| Wisata | 67 | 48 | 276 | 149 | 437 |
| Kampus | 91 | 18 | 34 | 139 | 695 |
| Produk | 252 | 88 | 51 | 88 | 498 |
| Penginapan | 4 | 11 | 48 | 120 | 794 |
| Laundry | 51 | 2 | 9 | 17 | 309 |

Pembagian (`ringkasan_split.csv`), dikelompokkan per tempat:

| File | Kuliner | Wisata | Kampus | Produk | Penginapan | Laundry | Total |
|---|---|---|---|---|---|---|---|
| train_A | 683 (556 tempat) | 636 (16) | 683 (1) | | | | 2.002 |
| train_B | 683 | 636 | 683 | 977 (602) | 977 (17) | | 3.956 |
| val | 147 (115) | 166 (4) | 145 (1) | | | | 458 |
| test_maps | 147 (120) | 175 (5) | 149 (2) | | | | 471 |
| test_laundry | | | | | | 388 (70) | 388 |

Catatan penting untuk keterbatasan: data kampus hanya berasal dari 4 kampus, sehingga train_A kampus berasal dari **satu** kampus saja dan uji dari dua kampus lain.

Sebaran label pada seluruh data berlabel (`sebaran_label_llm.csv`, n = 5.273 per aspek):

| Kelas | Kualitas | Harga | Pelayanan | Fasilitas | Lokasi |
|---|---|---|---|---|---|
| none | 839 | 4.300 | 3.244 | 3.490 | 4.357 |
| positif | 3.395 | 602 | 1.386 | 1.213 | 506 |
| negatif | 804 | 235 | 604 | 488 | 291 |
| netral | 235 | 136 | 39 | 82 | 119 |
| (penanda campuran) | 251 | 16 | 67 | 165 | 45 |

Kalimat untuk 2.3: kelas `none` dominan pada empat aspek (61,5–82,6% pada harga, pelayanan, fasilitas, lokasi), dan kelas `netral` paling jarang (39 ulasan pada pelayanan). Ketidakseimbangan ini alasan macro-F1 dipakai sebagai metrik utama.

Panjang ulasan (`panjang_token.csv`, token IndoBERT): median 21 (train_A), 26 (train_B), 28 (val); persentil 95: 111, 105, 132; terpotong pada 128 token: 3,7%, 3,2%, 5,7%. Max length 128 dipertahankan karena persentil 95 ≤ 132 dan yang terpotong < 6%.

---

## 3. Bab III Metode (tambahan dan perbaikan)

### 3.2 Pelabelan LLM (versi benar)
Catatan: rincian di bawah berasal dari notebook 02. Label final 5.273 ulasan dibuat di luar notebook itu, jadi **[TIM]** pastikan rinciannya sama.
- Model `gemini-4-argon`, thinking `medium`, 20 ulasan per panggilan, keluaran dipaksa sesuai **skema JSON** (nilai aspek pasti salah satu dari 4 kelas), lalu dicek lagi dengan fungsi `cek_label`.
- Prompt: definisi aspek, definisi kelas, aturan sentimen campuran, **8 contoh buatan sendiri**. Dua aturan tambahan: pujian/keluhan umum tanpa aspek spesifik masuk `kualitas`; saran perbaikan yang menyiratkan kekurangan dihitung `negatif`.
- Prompt dan respons mentah disimpan per panggilan (`raw_responses/`), label per ulasan di-cache, label tidak valid dicatat dan otomatis dilabeli ulang.
- Validasi manual: 150 ulasan (30 per domain), **3 anotator mengisi lembar terpisah tanpa melihat label LLM dan tanpa saling melihat**. Label manusia = suara terbanyak; bila ketiganya berbeda, diputuskan bersama. Kappa dihitung per pasangan anotator lalu dirata-rata.
- Label LLM pada 150 sampel itu kemudian diganti label manusia sebelum data dipakai.

### 3.4 Model: Tabel hyperparameter (`config_training.json`)

| Parameter | Nilai |
|---|---|
| Model dasar | indobenchmark/indobert-base-p1 |
| Panjang maksimum | 128 token |
| Ukuran batch | 16 |
| Laju pembelajaran | 2 × 10⁻⁵ |
| Optimizer | AdamW, weight decay 0,01 |
| Warmup | 10% total langkah |
| Epoch | maksimal 6, early stopping patience 2 pada macro-F1 validasi |
| Bobot kelas | tidak dipakai (hasil uji di bawah) |
| Seed | 42, 123, 2026 |
| Perangkat | Google Colab T4 |

Uji bobot kelas (`uji_bobot_kelas.csv`), Model A seed 42, dipilih dari macro-F1 **validasi**:

| Run | Bobot kelas | Epoch terbaik | Macro-F1 validasi |
|---|---|---|---|
| A_seed42_cw | ya | 6 | 0,631 |
| A_seed42_nocw | tidak | 5 | 0,646 |

Pilihan "tanpa bobot kelas" dikunci untuk semua run berikutnya. Temuan ini sejalan dengan studi JUTIF (2026) pada ulasan Google Maps (IndoBERT biasa 0,598 vs berbobot kelas 0,582).

Ringkasan run (`indobert_ringkasan_run.csv`):

| Run | Data latih | Seed | Epoch terbaik | Macro-F1 val | Menit |
|---|---|---|---|---|---|
| A | 2.002 | 42 / 123 / 2026 | 5 / 4 / 6 | 0,646 / 0,634 / 0,642 | 0,8 |
| B | 3.956 | 42 / 123 / 2026 | 5 / 6 / 4 | 0,637 / 0,639 / 0,641 | 1,3–1,5 |

Model yang dipakai web (`info_model.json`): run **A_seed42_nocw** (jenis model dipilih dari rata-rata Test-Maps, seed dipilih dari macro-F1 validasi), macro-F1 Test-Maps 0,649 dan laundry 0,543.

### 3.6 (BARU) Sistem rekomendasi berbasis LLM
Bahan lengkap ada di `catatan_sistem_web.md` bagian 4–6. Ringkasnya untuk LKTI:
1. **Pengambilan ulasan**: scraper Playwright membuka Google Maps dengan sesi login admin, urutan "Terbaru", berhenti di batas periode (1, 3, 6, 12 bulan, atau semua), 1.000 ulasan, atau 5 menit. Hanya teks, rating, dan tanggal relatif yang dibaca; nama dan foto pengulas tidak.
2. **Saringan** sama dengan pembersihan data latih (kosong, < 3 kata, duplikat, bahasa Inggris).
3. **Pelabelan** dengan model terbaik, per batch 32.
4. **Ringkasan per aspek**: proporsi positif/negatif/netral dari ulasan yang menyebut aspek. Aspek yang disebut < 5 ulasan diberi status "data belum cukup".
5. **Skor prioritas** = proporsi negatif × jumlah ulasan yang menyebut aspek (≈ jumlah keluhan). Dihitung kode, bukan LLM.
6. **Pemilihan kutipan keluhan** (K15): maks. 5 ulasan negatif per aspek, rating terendah dulu, anti-kembar Jaccard > 0,35 (gagasan MMR, Carbonell & Goldstein, 1998; Lappas dkk., 2012).
7. **LLM penyusun rencana aksi**: Groq `openai/gpt-oss-120b` (cadangan `gpt-oss-20b`, lalu Gemini), suhu 0,2, keluaran JSON. LLM menerima hanya aspek yang cukup data, persentase, dan kutipan.
8. **Validasi keluaran** (inti kontribusi teknis): (a) bentuk JSON, (b) aspek harus valid dan cukup data, (c) setiap kutipan bukti harus benar-benar ada di ulasan input, aksi tanpa kutipan cocok dibuang, (d) angka di ringkasan, masalah, dan kekuatan harus ada di input, (e) urutan aksi diatur ulang mengikuti skor prioritas dari kode.

Prinsip yang bisa dijadikan kalimat kunci: *angka berasal dari model dan kode, kalimat berasal dari LLM, dan setiap kalimat LLM diperiksa terhadap data*.

---

## 4. Bab IV Hasil

### 4.1 Kualitas label LLM (`tabel3_kualitas_label_llm.csv`, `kesepakatan_antar_anotator.csv`, `validasi_manual_per_domain.csv`)

Tabel 4.1 Kualitas label LLM per aspek

| Aspek | Akurasi vs manusia | Kappa vs manusia | Kappa antar-anotator (rata-rata) | D2 polaritas | D2 neutral → none/netral | D5 kesesuaian |
|---|---|---|---|---|---|---|
| Kualitas | 79,3% | 0,646 | 0,826 | 90,1% (n=593) | 46,1% (n=384) | 94,5% |
| Harga | 94,7% | 0,861 | 0,891 | – | – | 98,7% |
| Pelayanan | 95,3% | 0,918 | 0,968 | – | – | 96,6% |
| Fasilitas | 82,7% | 0,689 | 0,743 | 64,7% (n=286) | 78,9% (n=691) | 91,6% |
| Lokasi | 89,3% | 0,723 | 0,666 | 83,2% (n=161) | 85,9% (n=816) | 99,7% |

Poin pembacaan:
- Tidak ada aspek di bawah ambang 70%, jadi tidak ada pelabelan ulang.
- Aspek terlemah sama di dua pengukuran: **kualitas** (kappa 0,646) dan **fasilitas** (0,689). Aspek yang sulit bagi LLM juga sulit bagi manusia: kappa antar-anotator terendah di lokasi (0,666) dan fasilitas (0,743). Ketiga anotator berbeda semua pada 1 ulasan (fasilitas) dan 3 ulasan (lokasi).
- Per domain (Tabel 4.2): kuliner 90,0% (κ 0,844), wisata 88,0% (0,789), kampus 83,3% (0,609), laundry 96,0% (0,913), penginapan 84,0% (0,724).
- D2: `neutral` di D2 memang berarti "tidak disebut" (dicek tim pada 20 ulasan). Pemetaan activity → kualitas tidak sempurna sehingga kesesuaian neutral-nya rendah (46,1%): banyak ulasan yang menurut D2 tidak membahas "aktivitas" tetap memuji pemandangan atau tempat secara umum, yang di skema kita termasuk `kualitas`.
- D5: rating aspek ≤ 2 sangat sedikit (1–5 ulasan per aspek), jadi kesesuaian terutama mencerminkan ulasan rating tinggi.
- Pola kesalahan (88 dari 750 pasangan ulasan-aspek berbeda, `label_llm_berbeda_dengan_manusia.csv`): LLM positif sedangkan manusia none (21), LLM none sedangkan manusia positif (16), LLM negatif sedangkan manusia netral (14), LLM negatif sedangkan manusia none (11). Kesalahan terbanyak pada kualitas (31) dan fasilitas (26). Artinya kesalahan utama adalah **apakah aspek disebut**, bukan polaritasnya terbalik (LLM positif vs manusia negatif hanya 4, LLM negatif vs manusia positif 0).

### 4.2 Perbandingan model pada Test-Maps (`tabel1_test_maps.csv`, `tabel1_metrik_tambahan_angka.csv`)

Tabel 4.3 Macro-F1 per aspek pada Test-Maps (n = 471; IndoBERT rata-rata ± SD 3 seed)

| Model | Kualitas | Harga | Pelayanan | Fasilitas | Lokasi | Rata-rata |
|---|---|---|---|---|---|---|
| Baseline TF-IDF + LR | 0,524 | 0,589 | 0,525 | 0,520 | 0,583 | 0,548 |
| Model A (IndoBERT, Maps) | 0,648 ± 0,021 | 0,737 ± 0,039 | 0,632 ± 0,015 | 0,576 ± 0,010 | 0,663 ± 0,019 | 0,651 ± 0,018 |
| Model B (IndoBERT, Maps + non-Maps) | 0,641 ± 0,017 | 0,708 ± 0,046 | 0,617 ± 0,007 | 0,574 ± 0,019 | 0,678 ± 0,041 | 0,644 ± 0,002 |

Tabel 4.4 Metrik tambahan Test-Maps

| Model | Macro-F1 | F1 deteksi aspek | Akurasi sentimen (aspek yang disebut) |
|---|---|---|---|
| Baseline | 0,548 | 0,753 | 0,633 |
| Model A | 0,651 ± 0,018 | 0,840 ± 0,007 | 0,699 ± 0,011 |
| Model B | 0,644 ± 0,002 | 0,848 ± 0,003 | 0,702 ± 0,006 |

F1 rata-rata per kelas (`f1_per_kelas_test_maps.csv`, rata-rata 5 aspek):

| Kelas | Baseline | Model A | Model B |
|---|---|---|---|
| none | 0,817 | 0,877 | 0,883 |
| positif | 0,681 | 0,782 | 0,793 |
| negatif | 0,570 | 0,707 | 0,690 |
| netral | 0,124 | 0,238 | 0,209 |

Kelas netral pada pelayanan bernilai F1 0 untuk ketiga model (kelas ini hanya 39 ulasan di seluruh data berlabel).

Kesimpulan per RQ (`ringkasan_rq.csv`):
- **RQ1**: Model A − Baseline = **+0,103**, jauh lebih besar dari SD antar-seed (0,018) → IndoBERT lebih baik. Keunggulan terbesar pada harga (+0,148) dan kualitas (+0,124); terkecil pada fasilitas (+0,056).
- **RQ2**: Model B − Model A = **−0,008**, lebih kecil dari SD (0,018) → **tidak ada perbedaan berarti**. Rincian (`rq2_a_vs_b_rinci.csv`): perbedaan yang melebihi SD hanya pelayanan (−0,015) dan domain kampus (−0,031), keduanya lebih rendah pada Model B.

### 4.3 Performa per domain dan sektor baru (`tabel2_per_domain.csv`, `rq3_laundry_vs_maps.csv`, `per_domain_per_aspek.csv`)

Tabel 4.5 Macro-F1 per domain

| Domain | n | Baseline | Model A | Model B |
|---|---|---|---|---|
| Kuliner | 147 | 0,522 | 0,609 ± 0,035 | 0,623 ± 0,007 |
| Wisata | 175 | 0,502 | 0,600 ± 0,016 | 0,598 ± 0,017 |
| Kampus | 149 | 0,512 | 0,696 ± 0,009 | 0,665 ± 0,016 |
| Laundry (tidak dilatih) | 388 | 0,436 | 0,545 ± 0,005 | 0,564 ± 0,023 |

Tabel 4.6 RQ3: Rata-rata domain Maps vs laundry

| Model | Rata-rata 3 domain Maps | Laundry | Turun |
|---|---|---|---|
| Baseline | 0,512 | 0,436 | 0,075 |
| Model A | 0,635 | 0,545 | 0,090 |
| Model B | 0,629 | 0,564 | 0,064 |

Catatan: "rata-rata domain Maps" adalah rata-rata macro-F1 tiga domain (kuliner, wisata, kampus), berbeda dengan macro-F1 Test-Maps gabungan (0,651) karena dihitung per domain lalu dirata-rata.

Penurunan per aspek di laundry (Model A, Maps → laundry): fasilitas **0,560 → 0,327 (−0,233)**, kualitas 0,580 → 0,481 (−0,099), harga 0,761 → 0,709 (−0,052), lokasi 0,659 → 0,613 (−0,046), pelayanan 0,616 → 0,593 (−0,023). Fasilitas turun paling besar pada ketiga model (baseline −0,215, Model B −0,242). Di Model B, lokasi justru naik sedikit (+0,006).

Bahan pembahasan RQ3: penurunan terbesar ada di aspek yang kosakatanya paling khas per sektor. "Fasilitas" laundry (mesin, setrika, plastik, tempat antre) jauh berbeda dari toilet/mushola/parkiran di data latih. Aspek pelayanan (ramah, cepat, tepat waktu) kosakatanya umum lintas sektor dan hampir tidak turun.

### 4.4 Analisis error (`analisis_campuran.csv`, `f1_per_kelas_test_maps.csv`, `panjang_token.csv`)

- **Sentimen campuran**: pada Test-Maps ada 41 pasangan ulasan-aspek yang ditandai campuran. Akurasi Model A pada kasus campuran **0,520** vs **0,738** pada kasus tidak campuran (Model B 0,537 vs 0,740; baseline 0,537 vs 0,666).
- **Kelas netral** paling sulit (F1 rata-rata Model A 0,238). Penyebab: sangat jarang di data (39–235 per aspek dari 5.273) dan definisinya mencakup "disebut tanpa penilaian" serta "positif-negatif seimbang".
- **Aspek fasilitas** paling lemah di semua model (0,576 Model A) dan paling tidak konsisten dilabeli manusia (kappa antar-anotator 0,743).
- **Pemotongan 128 token**: 3,2–5,7% ulasan terpotong; ulasan sangat panjang hanya terbaca bagian awalnya.
- **Kata penting baseline** (`baseline_kata_penting.csv`) menunjukkan baseline bergantung pada kata kunci permukaan, misalnya harga negatif: "mahal, tp, lain, biaya, harganya"; kualitas negatif: "kurang, panas, tapi, tidak". Kata seperti "tapi" dan "mahasiswa" ikut menjadi penanda, contoh pola yang tidak menggeneralisasi.
- **[TIM, opsional]** Ambil 3–5 contoh ulasan Test-Maps yang salah diprediksi dari `results/prediksi/A_seed42_nocw_test_maps.csv` untuk contoh kualitatif.

### 4.5 (BARU) Evaluasi sistem rekomendasi (`web_evaluasi_rekomendasi.csv`, `web_contoh_rekomendasi.json`)

Dijalankan 15 November 2026 dengan `project/web/backend/evaluasi_rekomendasi.py` pada keenam tempat contoh (data D1, tanpa scraping).

| Tempat | Ulasan | Rating | Aspek cukup data | Aksi lolos | Aksi dibuang | Kutipan | Model LLM | Detik |
|---|---|---|---|---|---|---|---|---|
| Warung Kopi Klotok | 442 | 4,64 | 5 | 5 | 0 | 6 | gpt-oss-120b | 36,5 |
| Ayam Pedas Artomoro | 269 | 4,44 | 5 | 4 | 1 | 6 | gpt-oss-120b | 26,5 |
| Warung Makan Bakso Sapen | 198 | 4,63 | 5 | 5 | 0 | 13 | gpt-oss-120b | 26,5 |
| Gudeg Koyor Yu'Par Imogiri | 48 | 2,79 | 5 | 4 | 0 | 8 | gpt-oss-120b | 4,2 |
| Rocket Chicken Nangka | 45 | 2,91 | 4 | 4 | 0 | 4 | gpt-oss-20b (cadangan) | 18,2 |
| Pecel Lele Lebay Kotagede | 47 dari 49 | 3,18 | 4 | 4 | 0 | 7 | gpt-oss-120b | 28,2 |
| **Total** | | | **28** | **26** | **1** | **44** | | 4,2–36,5 |

Pembacaan:
- 26 dari 27 aksi yang diusulkan LLM lolos validasi (96,3%). Satu aksi (harga, Ayam Pedas Artomoro) dibuang karena tidak ada kutipan yang cocok dengan ulasan input. Ini contoh validasi kutipan bekerja sesuai rancangan.
- Seluruh 44 kutipan bukti terverifikasi sebagai potongan ulasan asli (dicek kode dengan pencocokan teks).
- Urutan aksi pada keenam tempat sesuai urutan prioritas yang dihitung kode.
- Satu tempat memakai model cadangan (`gpt-oss-20b`) karena model utama gagal; sistem tetap menghasilkan rencana aksi.
- Ada 1 aspek "cukup data" yang tidak mendapat aksi (28 aspek = 26 aksi lolos + 1 dibuang + 1 tanpa aksi), yaitu lokasi di Gudeg Koyor Yu'Par. Proporsi negatif lokasi di sana 0% (6 ulasan, semuanya tidak negatif), sehingga tidak ada keluhan untuk dijadikan aksi. Ini perilaku yang benar: prompt melarang aksi tanpa contoh negatif.
- Contoh keluaran (Gudeg Koyor Yu'Par Imogiri, prioritas 1, kualitas). Masalah: "Rasa dan tekstur gudeg koyor tidak sesuai harapan, ada bau tidak sedap pada nasi, serta krecek yang terasa apek." Kutipan bukti antara lain: "nasi ambil tapi nasi sudah bau, pas buka termos nasi, langsung kecium baunya."
- **Keterbatasan yang ditemukan**: kolom `indikator` boleh memuat angka target dari LLM (contoh: "90% pelanggan memberi nilai rasa ≥4 dari 5") karena validasi angka hanya diterapkan pada ringkasan, masalah, dan kekuatan. Angka ini target usulan, bukan klaim data, tetapi perlu ditulis sebagai keterbatasan.
- Evaluasi ini mengukur **kepatuhan dan kebertelusuran** keluaran (kutipan valid, urutan benar). Kualitas isi saran belum dinilai oleh pemilik usaha atau ahli; tulis sebagai keterbatasan dan pengembangan lanjutan.

---

## 5. Bab V Pembahasan (bahan per RQ)

- **RQ1**: IndoBERT unggul 0,103 macro-F1, konsisten dengan Bahri & Suadaa (2023) yang juga mendapati IndoBERT mengungguli Logistic Regression pada ulasan Google Maps. Keunggulan terbesar pada kelas negatif (0,570 → 0,707) dan netral (0,124 → 0,238), yaitu kelas yang butuh pemahaman konteks ("enak sih, tapi..."), sementara kelas `none` sudah cukup ditangani kata kunci.
- **RQ2**: menambah 1.954 ulasan non-Maps (hampir dua kali lipat data latih) tidak menaikkan performa di Google Maps. Interpretasi: perbedaan gaya bahasa dan topik (pengiriman/packing di Tokopedia, hotel di TripAdvisor) membuat data tambahan tidak setara dengan data domain target, sejalan dengan konsep *domain shift* (Alqahtani dkk., 2023). Model B sedikit lebih stabil antar-seed (SD 0,002 vs 0,018) dan sedikit lebih baik di laundry (0,564 vs 0,545), tetapi selisih laundry (0,020) tidak melebihi SD Model B (0,023). Implikasi praktis: untuk ulasan Google Maps, data dari platform lain tidak perlu ditambahkan; data Maps berlabel lebih berharga.
- **RQ3**: model tetap jauh di atas baseline pada laundry (0,545 vs 0,436) meski turun 0,090 dari rata-rata Maps. Skema aspek umum masih bisa dipakai di sektor baru, dengan catatan aspek fasilitas tidak bisa diandalkan tanpa data sektor itu.
- **Kualitas label LLM**: kappa 0,646–0,918 menunjukkan label LLM layak dipakai sebagai data latih, mendukung temuan Gilardi dkk. (2023) dan Nasution & Onan (2024). Aspek yang sulit bagi LLM juga aspek yang paling tidak disepakati manusia, jadi sebagian "kesalahan" LLM adalah ambiguitas definisi aspek. Plafon performa model dibatasi kualitas label: kualitas dan fasilitas adalah aspek dengan kappa label terendah sekaligus F1 model yang lemah.
- **Sistem rekomendasi**: arsitektur "angka dari kode, kalimat dari LLM, lalu divalidasi" mencegah dua risiko LLM, yaitu angka karangan dan kutipan karangan. Bukti: 1 aksi dibuang otomatis, 44 kutipan valid.

---

## 6. Bab VI Rekomendasi

### 6.1 Rekomendasi dan solusi (bahan)
- **Untuk pemilik UMKM**: web Oelas (link Google Maps → dashboard + rencana aksi). Pakai urutan prioritas (jumlah keluhan) untuk memilih masalah yang dikerjakan dulu, bukan rating rata-rata. Cek kutipan bukti sebelum bertindak.
- **Contoh rencana aksi nyata** dari evaluasi 4.5 (ambil 1–2 dari `web_contoh_rekomendasi.json`).
- **Untuk pengembang/peneliti**: data latih sebaiknya diperbanyak dari Google Maps lintas sektor, bukan dari platform lain (hasil RQ2); prioritaskan pelabelan aspek fasilitas per sektor (hasil RQ3); pelabelan LLM + validasi 3 anotator bisa direplikasi untuk sektor baru.
- **Untuk pemerintah daerah/pendamping UMKM [opsional]**: dashboard per tempat bisa dipakai pendamping UMKM untuk memetakan keluhan yang paling sering. **[TIM]** sesuaikan dengan tema lomba.

### 6.2 Keterbatasan
1. Domain latih hanya kuliner, wisata, kampus; kampus hanya 4 kampus (latih dari 1 kampus).
2. Kelas netral dan sentimen campuran sulit (F1 netral 0,238; akurasi campuran 0,520). Campuran digabung ke netral.
3. Label latih berasal dari LLM; plafon performa mengikuti kualitas label (kappa terendah 0,646).
4. Pemotongan 128 token (3,2–5,7% ulasan).
5. Tanggal Google Maps relatif, batas periode hanya perkiraan.
6. Scraping bergantung pada struktur halaman Google Maps dan sesi login admin.
7. Evaluasi rekomendasi baru mengukur kepatuhan pada data (kutipan, angka, urutan), belum menilai kegunaan saran oleh pemilik usaha; dilakukan pada 6 tempat dari satu kota dan satu sektor.
8. Indikator keberhasilan dari LLM bisa memuat angka target yang tidak diverifikasi.
9. Pemilihan kutipan berbasis rating bisa mengangkat keluhan ekstrem yang jarang.
10. Uji pada tiga seed; SD Model A (0,018) cukup besar sehingga selisih kecil tidak bisa disimpulkan.

### 6.3 Risiko dan pertimbangan etika
- **Privasi**: nama, foto, dan profil pengulas tidak dibaca dan tidak disimpan, baik di data latih maupun di web.
- **Ketentuan platform**: pengambilan ulasan Google Maps memakai sesi login biasa dan jendela browser biasa, tanpa mengelabui deteksi bot. **[TIM]** sebut bahwa penggunaan skala besar perlu memperhatikan ketentuan layanan Google; untuk lomba, mode tempat contoh tersedia tanpa scraping.
- **Kesalahan model**: web menampilkan peringatan bahwa penilaian otomatis bisa keliru dan menampilkan ulasan asli untuk dicek.
- **Halusinasi LLM**: dicegah lewat validasi kutipan dan angka; aksi tanpa bukti dibuang.
- **Bias data**: ulasan bintang 5 dominan; ulasan palsu/promosi tidak dideteksi.
- **Keamanan**: API key hanya di `.env`, tidak pernah ditampilkan.
- **Penggunaan AI dalam penelitian**: LLM dipakai untuk pelabelan (divalidasi manusia) dan penyusunan rencana aksi. **[TIM]** cek aturan lomba soal pernyataan penggunaan AI dalam penulisan.

---

## 7. Kesimpulan (bahan)
1. IndoBERT mengungguli baseline TF-IDF + LR (0,651 vs 0,548 macro-F1 di Test-Maps).
2. Menambah data Tokopedia dan TripAdvisor tidak memberi perbedaan berarti di Google Maps (selisih −0,008 < SD 0,018).
3. Pada sektor laundry yang tidak dilatih, macro-F1 turun 0,090 dari rata-rata domain Maps, terutama pada aspek fasilitas, tetapi tetap di atas baseline.
4. Label LLM layak sebagai data latih (kappa 0,646–0,918 terhadap 3 anotator).
5. Sistem Oelas mengubah ulasan menjadi rencana aksi yang tertelusur ke ulasan asli; pada 6 tempat contoh, 26 aksi lolos validasi dengan 44 kutipan terverifikasi.

---

## 8. Daftar Pustaka

Diambil dari `referensi_keputusan_model.md`. Format APA 7. Tanda **(cek)** = penulis/DOI belum terverifikasi, wajib dicek sebelum dikumpulkan.

1. Alqahtani, Y., Al-Twairesh, N., & Alsanad, A. (2023). A comparative study of effective domain adaptation approaches for Arabic sentiment classification. *Applied Sciences, 13*(3), 1387. https://doi.org/10.3390/app13031387
2. Bahri, C. A., & Suadaa, L. H. (2023). Aspect-based sentiment analysis in Bromo Tengger Semeru National Park Indonesia based on Google Maps user reviews. *IJCCS, 17*(1), 79–90. https://doi.org/10.22146/ijccs.77354
3. Carbonell, J., & Goldstein, J. (1998). The use of MMR, diversity-based reranking for reordering documents and producing summaries. *Proceedings of SIGIR '98*, 335–336. https://doi.org/10.1145/290941.291025
4. Chatterjee, S., Ghatak, A., Nikte, R., Gupta, S., & Kumar, A. (2023). Measuring SERVQUAL dimensions and their importance for customer-satisfaction using online reviews: A text mining approach. *Journal of Enterprise Information Management, 36*(1), 22–44. https://doi.org/10.1108/JEIM-06-2021-0252
5. Cristina, M., Lee, H., Braet, J., & Springael, J. (2024). Performance metrics for multilabel emotion classification: Comparing micro, macro, and weighted F1-scores. *Applied Sciences, 14*(21). https://doi.org/10.3390/app14219863 **(cek urutan penulis)**
6. Gilardi, F., Alizadeh, M., & Kubli, M. (2023). ChatGPT outperforms crowd workers for text-annotation tasks. *PNAS, 120*(30), e2305016120. https://doi.org/10.1073/pnas.2305016120
7. Ihtada, F. K., Alfianita, R., & Aziz, O. Q. (2025). Aspect-based multilabel classification of e-commerce reviews using fine-tuned IndoBERT. *Kinetik, 10*(1). https://doi.org/10.22219/kinetik.v10i1.2088
8. Jazuli, A., Widowati, & Kusumaningrum, R. (2025). Optimizing aspect-based sentiment analysis using BERT for comprehensive analysis of Indonesian student feedback. *Applied Sciences, 15*(1), 172. https://doi.org/10.3390/app15010172
9. Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns, 4*(9), 100804. https://doi.org/10.1016/j.patter.2023.100804
10. **(cek penulis)** Labeling consistency test of multi-label data for aspect and sentiment classification using the Cohen kappa method. (2024). *Ingénierie des Systèmes d'Information, 29*(1), 161–167. https://doi.org/10.18280/isi.290118
11. Lappas, T., Crovella, M., & Terzi, E. (2012). Selecting a characteristic set of reviews. *Proceedings of KDD '12*, 832–840. https://doi.org/10.1145/2339530.2339663
12. Nasution, A. H., & Onan, A. (2024). ChatGPT label: Comparing the quality of human-generated and LLM-generated annotations in low-resource language NLP tasks. *IEEE Access, 12*, 71876–71900. https://doi.org/10.1109/ACCESS.2024.3402809
13. Suhariyanto, Sarno, R., Fatichah, C., & Abdullah, R. (2024). Aspect-based sentiment analysis: Natural language understanding for implicit review. *IJECE, 14*(6), 6711–6722. https://doi.org/10.11591/ijece.v14i6.pp6711-6722
14. Sutoyo, R., dkk. (2022). PRDECT-ID: Indonesian product reviews dataset for emotions classification tasks. *Data in Brief*. https://doi.org/10.1016/j.dib.2022.108554 **(cek judul dan penulis lengkap)**
15. **(cek penulis)** Comparative analysis of baseline IndoBERT, class-weighted IndoBERT, and SMOTE with support vector machine for handling imbalanced sentiment classification in Indonesian. (2026). *JUTIF, 7*(3). https://doi.org/10.52436/1.jutif.2026.7.3.5692
16. Wilie, B., Vincentio, K., Winata, G. I., Cahyawijaya, S., Li, X., Lim, Z. Y., Soleman, S., Mahendra, R., Fung, P., Bahar, S., & Purwarianti, A. (2020). IndoNLU: Benchmark and resources for evaluating Indonesian natural language understanding. *Proceedings of AACL-IJCNLP 2020*, 843–857. https://doi.org/10.18653/v1/2020.aacl-main.85
17. Yulianti, E., & Nissa, N. K. (2024). ABSA of Indonesian customer reviews using IndoBERT: Single-sentence and sentence-pair classification approaches. *Bulletin of Electrical Engineering and Informatics, 13*(5), 3579–3589. https://doi.org/10.11591/eei.v13i5.8032
18. Zhang, W., Li, X., Deng, Y., Bing, L., & Lam, W. (2023). A survey on aspect-based sentiment analysis: Tasks, methods, and challenges. *IEEE TKDE, 35*(11), 11019–11038. https://doi.org/10.1109/TKDE.2022.3230975

Sumber data: tulis keenam dataset Kaggle (bagian 2.1) dengan format "Pengunggah. (Tahun). *Judul* [Data set]. Kaggle. URL".

---

## 9. Lampiran (usulan isi)
- L1. Prompt pelabelan LLM (notebook 02) dan prompt rekomendasi (`project/web/backend/prompt_rekomendasi.md`).
- L2. Grafik: `grafik_test_maps_per_aspek.png`, `grafik_per_domain.png`, `grafik_kurva_validasi.png`.
- L3. Tangkapan layar web Oelas (halaman awal, proses, hasil). `project/web/frontend/public/contoh-hasil.webp` bisa dipakai.
- L4. Contoh rencana aksi lengkap satu tempat (`web_contoh_rekomendasi.json`).
- L5. Tautan repositori kode dan link demo **[TIM]**.

---

## 10. Daftar [TIM] yang harus diisi sebelum dikumpulkan
1. Nama anggota tim final (sementara: Regina, Althafino, Farha).
2. **Konfirmasi model, prompt, dan ukuran batch** pelabelan 5.273 ulasan final. Prosesnya tidak tercatat di repo (`raw_responses/` kosong, label final punya kolom `catatan` yang tidak ada di notebook 02). Tanyakan ke anggota yang menjalankannya.
3. Referensi bertanda **(cek)**: dipakai seadanya dulu sesuai keputusan tim.
5. Contoh ulasan salah prediksi untuk 4.4 (opsional).
6. Aturan lomba soal pernyataan penggunaan AI, batas halaman, dan format.
