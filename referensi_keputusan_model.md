# Referensi untuk Setiap Keputusan Desain Model

**Dari Ulasan ke Aksi** — pendamping `desain_model_absa.md`
Dicek 13 November 2026

Kriteria: jurnal **SINTA 1–2** atau **terindeks Scopus**, terbit **≤5 tahun** (2021 ke atas). Paper di luar kriteria itu diberi tanda ⚠️ beserta alasannya.

Keterangan kolom **Indeks**:
- **S2 ✔** / **S1-Scopus ✔** = status akreditasi dicek langsung di situs jurnal atau daftar akreditasi saat pencarian.
- **Scopus** = jurnal/penerbit internasional yang umum diketahui terindeks Scopus; belum dicek satu per satu di scopus.com.

Catatan: sebagian besar paper hanya dibaca abstrak/halaman jurnalnya, belum teks lengkap. Sebelum dikutip di laporan, buka PDF-nya dan pastikan kalimat yang dikutip memang ada.

---

## Ringkasan

| # | Keputusan | Jumlah referensi | Status |
|---|---|---|---|
| K1 | Memakai IndoBERT (fine-tune) untuk ABSA bahasa Indonesia | 3 | ✅ |
| K2 | ABSA pada ulasan Google Maps + skema 5 aspek umum | 4 | ✅ |
| K3 | Formulasi multi-label: satu encoder, satu head per aspek | 3 | ✅ (1 DOI belum dicek) |
| K4 | Pelabelan data latih dengan LLM | 4 | ✅ |
| K5 | Validasi label LLM dengan Cohen's kappa | 1 | ✅ |
| K6 | Baseline TF-IDF + Logistic Regression | 2 | ✅ |
| K7 | Bobot kelas pada loss + macro-F1 sebagai metrik utama | 2 | ✅ ⚠️ lihat catatan |
| K8 | Split data dikelompokkan per tempat (cegah leakage) | 1 | ✅ |
| K9 | Eksperimen lintas platform (Model A vs B) dan uji sektor baru (laundry) | 3 | ✅ |
| K10 | Menjalankan 3 seed dan melaporkan rata-rata ± SD | 1 | ⚠️ tidak ada yang memenuhi kriteria |
| K11 | Hyperparameter fine-tuning (learning rate, warmup, dll.) | 1 | ⚠️ paper lebih tua dari 5 tahun |
| K12 | Model dasar `indobert-base-p1` | 1 | ⚠️ paper lebih tua dari 5 tahun |
| K13 | Pemilihan 5 aspek umum | 6 | ✅ (lewat irisan aspek per domain + SERVQUAL) |
| K14 | Empat kelas per aspek | 6 | ✅ tidak langsung; rujukan paling persis terbit 2020 |
| K15 | (Web) Pemilihan contoh ulasan negatif untuk LLM rekomendasi | 2 | ⚠️ paper lebih tua dari 5 tahun (karya klasik) |

---

## K1 — Memakai IndoBERT (fine-tune) untuk ABSA bahasa Indonesia

| Referensi | Indeks | Dipakai untuk |
|---|---|---|
| Yulianti, E., & Nissa, N. K. (2024). ABSA of Indonesian customer reviews using IndoBERT: single-sentence and sentence-pair classification approaches. *Bulletin of Electrical Engineering and Informatics, 13*(5), 3579–3589. **DOI: 10.11591/eei.v13i5.8032** | S1-Scopus ✔ | Membandingkan tiga cara memakai IndoBERT untuk ABSA. Fine-tuned IndoBERT untuk klasifikasi kalimat tunggal dinilai terbaik bila efektivitas dan efisiensi dipertimbangkan bersama, sehingga mendukung pilihan fine-tuning end-to-end. |
| Jazuli, A., Widowati, & Kusumaningrum, R. (2025). Optimizing Aspect-Based Sentiment Analysis Using BERT for Comprehensive Analysis of Indonesian Student Feedback. *Applied Sciences, 15*(1), 172. **DOI: 10.3390/app15010172** | Scopus | ABSA IndoBERT pada 10.000 ulasan mahasiswa dengan aspek pengajaran, fasilitas, dan layanan. Sekaligus mendukung pemakaian **data kampus** sebagai domain latih. |
| Ihtada, F. K., Alfianita, R., & Aziz, O. Q. (2025). Aspect-based Multilabel Classification of E-commerce Reviews Using Fine-tuned IndoBERT. *Kinetik, 10*(1). **DOI: 10.22219/kinetik.v10i1.2088** | S2 ✔ | Fine-tuned IndoBERT untuk klasifikasi aspek multilabel; dipakai juga di K3. |

---

## K2 — ABSA pada ulasan Google Maps dan skema 5 aspek umum

| Referensi | Indeks | Dipakai untuk |
|---|---|---|
| Bahri, C. A., & Suadaa, L. H. (2023). Aspect-Based Sentiment Analysis in Bromo Tengger Semeru National Park Indonesia Based on Google Maps User Reviews. *IJCCS, 17*(1), 79–90. **DOI: 10.22146/ijccs.77354** | S2 ✔ | ABSA ulasan Google Maps dengan aspek **atraksi, fasilitas, akses, harga**. IndoBERT terbaik (akurasi 91,48%, F1 71,56%) dibanding SVM, Complement NB, Logistic Regression, dan mBERT. Mendukung aspek `kualitas`, `fasilitas`, `lokasi`, `harga`, serta baseline LR (K6). |
| *Domain-Specific Fine-Tuning of IndoBERT for Aspect-Based Sentiment Analysis in Indonesian Travel User-Generated Content.* (2025). *Journal of Information Systems Engineering and Business Intelligence (JISEBI), 11*(1), 30–40. **DOI: 10.20473/jisebi.11.1.30-40** | S1-Scopus ✔ | Fine-tuning IndoBERT untuk ABSA ulasan wisata dari Google Reviews. *Nama penulis belum terverifikasi; cek di halaman artikel.* |
| Suhariyanto, Sarno, R., Fatichah, C., & Abdullah, R. (2024). Aspect-based sentiment analysis: natural language understanding for implicit review. *International Journal of Electrical and Computer Engineering (IJECE), 14*(6), 6711–6722. **DOI: 10.11591/ijece.v14i6.pp6711-6722** | S1-Scopus ✔ | Kategori aspek restoran **ambiance, food, service, price**. Mendukung aspek `kualitas`, `pelayanan`, `harga`, `fasilitas` di domain kuliner. |
| ⚠️ Amalia, P. R., & Winarko, E. (2021). Aspect-Based Sentiment Analysis on Indonesian Restaurant Review Using a Combination of Convolutional Neural Network and Contextualized Word Embedding. *IJCCS, 15*(3), 285–294. **DOI: 10.22146/ijccs.67306** | S2 ✔ | Aspek ulasan restoran berbahasa Indonesia: **food, service, price, place**. *Terbit Juli 2021, sedikit lewat dari batas 5 tahun; dipakai karena menjadi salah satu rujukan ABSA restoran berbahasa Indonesia di jurnal SINTA 2. Opsional — bisa dihapus karena Suhariyanto (2024) sudah menutup poin yang sama.* |

**Catatan:** belum ditemukan paper yang memakai **satu skema aspek umum lintas beberapa domain** seperti desain kita. Ini justru bisa diklaim sebagai kebaruan. Di laporan, tunjukkan bahwa aspek-aspek kita adalah irisan dari skema domain-spesifik di paper-paper di atas.

---

## K3 — Formulasi multi-label: satu encoder, satu head per aspek

| Referensi | Indeks | Dipakai untuk |
|---|---|---|
| Zhang, W., Li, X., Deng, Y., Bing, L., & Lam, W. (2023). A Survey on Aspect-Based Sentiment Analysis: Tasks, Methods, and Challenges. *IEEE Transactions on Knowledge and Data Engineering, 35*(11), 11019–11038. **DOI: 10.1109/TKDE.2022.3230975** | Scopus | Taksonomi tugas ABSA, termasuk *aspect category sentiment analysis* (jenis tugas yang kita kerjakan), peran model pralatih, dan tantangan lintas domain (K9). |
| Ihtada dkk. (2025), *Kinetik* — lihat K1 | S2 ✔ | Klasifikasi aspek multilabel dengan IndoBERT fine-tuned. |
| *Multi-Label Aspect-Sentiment Classification on Indonesian Cosmetic Product Reviews with IndoBERT.* (2024). *International Journal of Advanced Computer Science and Applications (IJACSA), 15*(11), 712–. | Scopus | Membandingkan IndoBERT end-to-end multi-label dengan baseline Word2Vec; pendekatan multi-label lebih efektif untuk aspek yang sudah ditentukan. ⚠️ *DOI dan nama penulis belum terverifikasi; ambil dari halaman artikel di thesai.org.* |

---

## K4 — Pelabelan data latih dengan LLM

| Referensi | Indeks | Dipakai untuk |
|---|---|---|
| Gilardi, F., Alizadeh, M., & Kubli, M. (2023). ChatGPT outperforms crowd workers for text-annotation tasks. *PNAS, 120*(30), e2305016120. **DOI: 10.1073/pnas.2305016120** | Scopus | Dasar umum bahwa LLM bisa dipakai sebagai anotator. Akurasi zero-shot ChatGPT lebih tinggi dari crowd worker di sebagian besar tugas, dengan biaya jauh lebih murah. |
| Nasution, A. H., & Onan, A. (2024). ChatGPT Label: Comparing the Quality of Human-Generated and LLM-Generated Annotations in Low-Resource Language NLP Tasks. *IEEE Access, 12*, 71876–71900. **DOI: 10.1109/ACCESS.2024.3402809** | Scopus | Membandingkan label manusia dan label LLM pada bahasa **Indonesia**, Turki, dan Minangkabau. Mendukung pelabelan LLM untuk bahasa Indonesia sekaligus perlunya validasi manusia. |
| *ChatGPT's performance evaluation for annotating multi-label text in Indonesian language.* (2024). *AIP Conference Proceedings.* **DOI: 10.1063/5.0210320** | Scopus | ChatGPT-3.5 diuji melabeli **ABSA multi-label bahasa Indonesia** (dataset CASA, 1.080 baris). Hasilnya menekankan perlunya eksplorasi prompt; ini mendukung langkah validasi dan perbaikan prompt kita. *Nama penulis belum terverifikasi.* |
| Hellwig, N. C., Fehle, J., Kruschwitz, U., & Wolff, C. (2026). LLM-as-an-Annotator: Training Lightweight Models with LLM-Annotated Examples for Aspect Sentiment Tuple Prediction. *Proceedings of LREC 2026*, 7955–7972. **DOI: 10.63317/43srcdyc52cd** | ⚠️ Scopus belum dipastikan | Paling mirip dengan alur kita: LLM melabeli data ABSA, lalu model ringan dilatih dari label itu. *Status Scopus prosiding LREC 2026 belum bisa dipastikan; pakai sebagai pendukung tambahan saja.* |

---

## K5 — Validasi label LLM dengan Cohen's kappa

| Referensi | Indeks | Dipakai untuk |
|---|---|---|
| *Labeling Consistency Test of Multi-Label Data for Aspect and Sentiment Classification Using the Cohen Kappa Method.* (2024). *Ingénierie des Systèmes d'Information, 29*(1), 161–167. **DOI: 10.18280/isi.290118** | Scopus | Uji konsistensi label ABSA multi-label pada 4.307 ulasan marketplace Indonesia dengan Cohen's kappa (deteksi aspek κ=0,909; sentimen κ=0,893). Rujukan langsung untuk prosedur validasi kita. *Nama penulis lengkap perlu diambil dari halaman artikel (penulis korespondensi dari Universitas Diponegoro/UMK).* |

---

## K6 — Baseline TF-IDF + Logistic Regression

| Referensi | Indeks | Dipakai untuk |
|---|---|---|
| Bahri & Suadaa (2023), *IJCCS* — lihat K2 | S2 ✔ | Logistic Regression dipakai sebagai salah satu pembanding IndoBERT pada ABSA ulasan Google Maps. |
| Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns, 4*(9), 100804. **DOI: 10.1016/j.patter.2023.100804** | Scopus | Setelah kebocoran data diperbaiki, model kompleks dalam studi kasus mereka tidak lagi unggul dari Logistic Regression. Ini alasan pentingnya baseline klasik yang adil. Dipakai juga di K8. |

---

## K7 — Bobot kelas pada loss dan macro-F1 sebagai metrik utama

| Referensi | Indeks | Dipakai untuk |
|---|---|---|
| *Comparative Analysis of Baseline IndoBERT, Class-Weighted IndoBERT, and SMOTE with Support Vector Machine for Handling Imbalanced Sentiment Classification in Indonesian.* (2026). *Jurnal Teknik Informatika (JUTIF), 7*(3). **DOI: 10.52436/1.jutif.2026.7.3.5692** | S2 ✔ | Data **ulasan Google Maps**, membandingkan IndoBERT biasa, IndoBERT dengan bobot kelas, dan SMOTE+SVM, dinilai dengan macro-F1. **Hasilnya: IndoBERT biasa (macro-F1 0,598) sedikit di atas IndoBERT berbobot kelas (0,582).** Lihat catatan di bawah. *Nama penulis belum terverifikasi.* |
| Cristina, M., Lee, H., Braet, J., & Springael, J. (2024). Performance Metrics for Multilabel Emotion Classification: Comparing Micro, Macro, and Weighted F1-Scores. *Applied Sciences, 14*(21). **DOI: 10.3390/app14219863** | Scopus | Membandingkan micro, macro, dan weighted F1 pada klasifikasi multilabel. Dasar pemilihan macro-F1 untuk data tidak seimbang. *Nama penulis diambil dari daftar pustaka paper lain; cek ulang.* |

⚠️ **Catatan penting untuk desain:** paper JUTIF di atas menunjukkan bobot kelas **tidak selalu** menaikkan macro-F1 pada ulasan Google Maps. Jadi bobot kelas sebaiknya tidak dianggap pasti membantu. Saran: jalankan Model A sekali **dengan** dan sekali **tanpa** bobot kelas (seed 42 saja), lalu pakai yang lebih baik untuk semua eksperimen.

---

## K8 — Split data dikelompokkan per tempat

| Referensi | Indeks | Dipakai untuk |
|---|---|---|
| Kapoor & Narayanan (2023), *Patterns* — lihat K6 | Scopus | Taksonomi 8 jenis kebocoran data, termasuk data latih dan uji yang tidak benar-benar independen. Dasar untuk memisahkan latih/uji per tempat, sehingga ulasan dari tempat yang sama tidak muncul di keduanya. |

---

## K9 — Eksperimen lintas platform (Model A vs B) dan uji sektor baru (laundry)

| Referensi | Indeks | Dipakai untuk |
|---|---|---|
| Santin, R. V., & Rezende, S. O. (2026). Systematic review on aspect-based sentiment analysis in cross-domain. *Artificial Intelligence Review, 59*, 37. **DOI: 10.1007/s10462-025-11437-x** | Scopus | Tinjauan sistematis ABSA lintas domain: memanfaatkan data domain sumber untuk domain target yang datanya terbatas. Dasar untuk uji laundry sebagai domain target. |
| Alqahtani, Y., Al-Twairesh, N., & Alsanad, A. (2023). A Comparative Study of Effective Domain Adaptation Approaches for Arabic Sentiment Classification. *Applied Sciences, 13*(3), 1387. **DOI: 10.3390/app13031387** | Scopus | Menjelaskan *domain shift*: classifier yang dilatih pada ulasan produk turun performanya pada ulasan restoran, dan banyak metode mengalami *negative transfer*. Dasar hipotesis bahwa data Tokopedia/TripAdvisor bisa membantu atau justru merugikan Model B. |
| Zhang dkk. (2023), *IEEE TKDE* — lihat K3 | Scopus | Bagian tentang ABSA lintas domain dan lintas bahasa. |

---

## K10 — Menjalankan 3 seed dan melaporkan rata-rata ± SD

⚠️ **Kendala: tidak ditemukan referensi yang memenuhi kriteria SINTA 2/Scopus dan ≤5 tahun.** Rujukan utama untuk topik ini ada di konferensi ML yang tidak terindeks Scopus atau hanya di arXiv:

| Referensi | Indeks | Catatan |
|---|---|---|
| Mosbach, M., Andriushchenko, M., & Klakow, D. (2021). On the Stability of Fine-tuning BERT: Misconceptions, Explanations, and Strong Baselines. *ICLR 2021.* arXiv: 2006.04884, **DOI: 10.48550/arXiv.2006.04884** | ❌ (ICLR, bukan Scopus) | Menunjukkan bahwa fine-tuning BERT dengan seed berbeda dapat memberi variasi performa yang besar. Ini rujukan paling kuat untuk topik ini, tetapi tidak memenuhi kriteria indeks. |

Pilihan: (a) tetap kutip Mosbach dkk. dengan catatan bahwa ICLR adalah konferensi utama ML, atau (b) jangan beri sitasi khusus dan sebut multi-seed sebagai praktik pelaporan yang lebih ketat.

---

## K11 — Hyperparameter fine-tuning

| Referensi | Indeks | Catatan |
|---|---|---|
| ⚠️ Sun, C., Qiu, X., Xu, Y., & Huang, X. (2019). How to Fine-Tune BERT for Text Classification? Dalam *Chinese Computational Linguistics (CCL 2019)*, Lecture Notes in Computer Science, hlm. 194–206. Springer. | Scopus (seri LNCS) | Kajian sistematis strategi fine-tuning BERT untuk klasifikasi teks, termasuk pemilihan learning rate dan *catastrophic forgetting*. *Terbit 2019 (lebih tua dari 5 tahun); dipakai karena menjadi rujukan baku untuk konfigurasi fine-tuning BERT dan belum ada pengganti yang setara. DOI belum terverifikasi; ambil dari halaman Springer.* |

Saran: setelah membaca PDF Yulianti & Nissa (2024) dan Jazuli dkk. (2025), cek apakah mereka mencantumkan hyperparameter. Kalau ya, kutip mereka sebagai rujukan utama (lebih baru dan konteksnya bahasa Indonesia), dan Sun dkk. sebagai rujukan pendukung.

---

## K12 — Model dasar `indobenchmark/indobert-base-p1`

| Referensi | Indeks | Catatan |
|---|---|---|
| ⚠️ Wilie, B., Vincentio, K., Winata, G. I., Cahyawijaya, S., Li, X., Lim, Z. Y., Soleman, S., Mahendra, R., Fung, P., Bahar, S., & Purwarianti, A. (2020). IndoNLU: Benchmark and Resources for Evaluating Indonesian Natural Language Understanding. *Proceedings of AACL-IJCNLP 2020*, 843–857. **DOI: 10.18653/v1/2020.aacl-main.85** | Prosiding ACL (Scopus belum dipastikan) | Publikasi asli model IndoBERT yang kita pakai. *Terbit 2020 (lebih tua dari 5 tahun); wajib dikutip karena merupakan sumber asli model, sehingga tidak bisa diganti dengan paper lain.* |

---

## K13 — Pemilihan 5 aspek umum

Belum ada paper yang memakai 5 aspek ini persis untuk lintas domain. Dasarnya adalah **irisan** aspek dari paper per domain, ditambah teori dimensi kualitas layanan (SERVQUAL) yang sudah diterapkan pada ulasan online.

| Aspek kita | Padanan di literatur | Referensi |
|---|---|---|
| `kualitas` | attractions (wisata); food (kuliner); teaching (kampus) | Bahri & Suadaa (2023) — S2 ✔; Suhariyanto dkk. (2024) — S1-Scopus ✔; Jazuli dkk. (2025) — Scopus |
| `harga` | price | Bahri & Suadaa (2023); Suhariyanto dkk. (2024) |
| `pelayanan` | service (kuliner, kampus); dimensi *responsiveness/empathy* SERVQUAL | Suhariyanto dkk. (2024); Jazuli dkk. (2025); Chatterjee dkk. (2023) |
| `fasilitas` | facilities (wisata, kampus); ambiance (kuliner); dimensi *tangibles* SERVQUAL | Bahri & Suadaa (2023); Suhariyanto dkk. (2024); Jazuli dkk. (2025); Chatterjee dkk. (2023) |
| `lokasi` | access (wisata); accessibility (dataset D2) | Bahri & Suadaa (2023) |

Referensi tambahan:

| Referensi | Indeks | Dipakai untuk |
|---|---|---|
| Chatterjee, S., Ghatak, A., Nikte, R., Gupta, S., & Kumar, A. (2023). Measuring SERVQUAL dimensions and their importance for customer-satisfaction using online reviews: a text mining approach. *Journal of Enterprise Information Management, 36*(1), 22–44. **DOI: 10.1108/JEIM-06-2021-0252** | Scopus | Dimensi SERVQUAL bisa diukur langsung dari teks ulasan online. Dasar teoretis bahwa `pelayanan` dan `fasilitas` adalah dimensi kualitas layanan yang berlaku lintas jenis usaha. |
| *Hospitality service quality dimensions from user-generated content (ABSA, 9.257 ulasan hotel dari 148 negara).* (2022). *Electronic Markets.* **DOI: 10.1007/s12525-022-00545-z** | Scopus | ABSA pada ulasan menghasilkan tiga dimensi layanan: adaptability (peran staf), reliable delivery, dan tangibles. Mendukung pemisahan `pelayanan` dan `fasilitas`. *Judul lengkap dan nama penulis belum terverifikasi.* |

---

## K14 — Empat kelas per aspek (`none` / `positif` / `negatif` / `netral`)

Skema ini adalah gabungan dua tugas yang umum dalam ABSA: **deteksi aspek** (disebut atau tidak → `none`) dan **klasifikasi sentimen tiga kelas** (positif/negatif/netral).

| Referensi | Indeks | Dipakai untuk |
|---|---|---|
| Jazuli dkk. (2025), *Applied Sciences* — lihat K1 | Scopus | ABSA IndoBERT dibagi menjadi deteksi aspek dan klasifikasi sentimen positif/negatif/netral. Dasar bahwa kelas `none` (deteksi) dan tiga polaritas adalah dua bagian standar ABSA. |
| *Labeling Consistency Test…* (2024), *ISI* — lihat K5 | Scopus | Label ABSA multi-label bahasa Indonesia juga dipisah menjadi deteksi aspek dan klasifikasi sentimen. |
| Zhang dkk. (2023), *IEEE TKDE* — lihat K3 | Scopus | Membahas beberapa cara memformulasikan *aspect category sentiment analysis*, termasuk menggabungkan deteksi kategori dan polaritas dalam satu keluaran (pendekatan yang kita pakai). |
| ⚠️ Wilie dkk. (2020), IndoNLU — lihat K12 | Prosiding ACL | Dataset CASA: tiap aspek diberi satu label sentimen dengan tiga nilai (positif, negatif, netral). Dataset HoASA: empat kelas (positif, negatif, netral, positif-negatif). Paling dekat dengan skema kita, tetapi terbit 2020. |
| ⚠️ Azhar, A. N., & Khodra, M. L. (2020). Fine-tuning Pretrained Multilingual BERT Model for Indonesian Aspect-based Sentiment Analysis. *ICAICTA 2020* (IEEE). arXiv: 2103.03732 | Prosiding IEEE; Scopus belum dipastikan; terbit 2020 | Memakai kelas **`none`** untuk pasangan aspek yang tidak muncul di ulasan. Rujukan langsung untuk kelas `none`. |
| *Domain-Specific Fine-Tuning of IndoBERT…* (2025), *JISEBI* — lihat K2 | S1-Scopus ✔ | Model kesulitan membedakan sentimen netral dan campuran (mixed). Dasar keputusan untuk **menggabungkan sentimen campuran ke `netral`** agar kelas tidak terlalu jarang, sekaligus dibahas sebagai keterbatasan. |

**Keputusan yang perlu disadari:** HoASA memisahkan kelas "positif-negatif" (campuran), sedangkan kita menggabungkannya ke `netral`. Alasannya data latih kita kecil (±1.500 ulasan Maps), sehingga kelas campuran akan sangat jarang. Ini perlu ditulis sebagai pilihan desain di Metodologi.

**Peringatan untuk validasi silang dengan dataset wisata (D2):** label bawaan D2 hanya punya tiga nilai (positif/negatif/netral), dan nilai `neutral` sangat dominan (88% pada `accessibility`). Kemungkinan besar `neutral` di sana juga berarti "tidak disebut". Saat membandingkan dengan label LLM kita, `neutral` D2 harus dicocokkan dengan gabungan `none` + `netral` kita.

---

## K15 — (Web) Pemilihan contoh ulasan negatif untuk LLM rekomendasi

Ditambahkan 15 November 2026. Keputusan ini ada di sisi web (`project/web/backend/pipeline.py`, fungsi `pilih_contoh_negatif`), bukan di model.

**Masalah:** LLM rekomendasi hanya menerima persentase per aspek dan beberapa kutipan ulasan negatif. Cara lama mengambil 3 ulasan negatif **terbaru** per aspek. Kutipan itu sering kurang mewakili, misalnya ulasan ★5 yang hampir seluruhnya memuji.

**Keputusan:** per aspek dipilih 5 kutipan.
1. Kandidat: ulasan berlabel negatif untuk aspek itu, minimal 5 kata.
2. Urutan: rating terendah dulu, lalu teks lebih panjang (preferensi panjang dibatasi 80 kata).
3. Anti-kembar: kandidat yang terlalu mirip dengan kutipan yang sudah dipilih (Jaccard kata > 0,35) dilewati; slot kosong diisi dari kandidat yang dilewati.
4. Untuk input LLM, tiap kutipan dipotong maksimal 80 kata (batas token per menit Groq). Dashboard tetap menampilkan teks lengkap.

Persentase per aspek tetap dihitung dari **semua** ulasan; yang berubah hanya kutipan.

| Referensi | Indeks | Dipakai untuk |
|---|---|---|
| ⚠️ Lappas, T., Crovella, M., & Terzi, E. (2012). Selecting a Characteristic Set of Reviews. *Proceedings of the 18th ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (KDD '12)*, 832–840. **DOI: 10.1145/2339530.2339663** | Prosiding ACM (Scopus); terbit 2012 | Memilih sedikit ulasan yang tetap mewakili sebaran opini keseluruhan. Dasar gagasan bahwa kutipan untuk LLM harus *mewakili*, bukan sekadar terbaru. PDF: https://cs-web.bu.edu/fac/crovella/paper-archive/kdd12-reviews.pdf |
| ⚠️ Carbonell, J., & Goldstein, J. (1998). The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries. *Proceedings of the 21st Annual International ACM SIGIR Conference (SIGIR '98)*, 335–336. **DOI: 10.1145/290941.291025** | Prosiding ACM (Scopus); terbit 1998 | *Maximal Marginal Relevance*: pilih item yang relevan tetapi tidak mirip dengan item yang sudah dipilih. Dasar langkah anti-kembar. |
| Tsaparas, P., Ntoulas, A., & Terzi, E. (2011). Selecting a Comprehensive Set of Reviews. *KDD '11*. | Prosiding ACM; terbit 2011 | (Opsional) Pemilihan ulasan berdasarkan cakupan aspek. *DOI belum dicek.* |

**Hasil percobaan (dijalankan 15 November 2026, data demo Warung Kopi Klotok dan Ayam Pedas Artomoro):**
- **Cara lama (3 terbaru):** banyak kutipan berasal dari ulasan ★4–5 yang dominan memuji.
- **Opsi "beragam/mewakili" murni** (TF-IDF + *facility location*, gagasan Lappas dkk.) **gagal**: yang terpilih ulasan sangat panjang (150–290 kata) berating ★4–5, dan kemiripan antar-ulasan sangat rendah (cakupan rata-rata ±0,08–0,10). Ulasan Indonesia informal tidak bisa dikelompokkan dengan baik berdasarkan kata pada tingkat ulasan utuh.
- **Pilihan akhir (rating rendah + anti-kembar)** menghasilkan kutipan keluhan yang jelas, misalnya "ada telur lalatnya", "order ngga dilayani sama karyawan". Rencana aksi Ayam Pedas Artomoro naik dari 3 aspek (2 aksi dibuang validasi karena kutipan tidak cocok) menjadi 5 aspek. Pada Warung Kopi Klotok, 4 dari 5 aspek lolos validasi (aksi `lokasi` dibuang karena kutipan LLM tidak cocok dengan input).

**Keterbatasan (untuk laporan):** pemilihan berbasis rating bisa mengangkat keluhan ekstrem yang jarang terjadi. Pengelompokan keluhan per kalimat per aspek (misalnya dengan embedding kalimat) adalah pengembangan lanjutan.

---

## Daftar kendala

1. **K10 (multi-seed):** tidak ada referensi yang memenuhi kriteria. Pilih opsi (a) atau (b) di bagian K10.
2. **K11 dan K12:** paper rujukannya lebih tua dari 5 tahun. Alasannya sudah ditulis di masing-masing bagian; untuk K12 memang tidak bisa diganti.
3. **Data yang belum terverifikasi:** DOI paper IJACSA (K3) dan Sun dkk. (K11); nama penulis paper JISEBI (K2), AIP (K4), ISI (K5), JUTIF (K7); serta urutan nama penulis Cristina dkk. (K7). Semuanya perlu dicek di halaman artikel sebelum masuk Daftar Pustaka.
4. **Status Scopus prosiding LREC 2026 dan AACL 2020** belum bisa dipastikan.
5. **Temuan yang memengaruhi desain (K7):** bobot kelas tidak selalu membantu pada ulasan Google Maps. Disarankan menambah satu run pembanding dengan/tanpa bobot kelas.
6. **Belum ada paper dengan skema aspek umum lintas domain (K2).** Ini kesenjangan yang bisa diangkat sebagai kebaruan di Pendahuluan.
7. **Sebagian besar sumber baru dibaca abstraknya.** Buka teks lengkapnya sebelum mengutip angka atau klaim spesifik.
8. **K14:** rujukan yang paling persis untuk kelas `none` (Azhar & Khodra) dan skema per-aspek (IndoNLU) sama-sama terbit 2020. Rujukan ≤5 tahun hanya mendukung secara tidak langsung (deteksi aspek + 3 polaritas).
9. **K13:** judul dan penulis paper *Electronic Markets* (2022) belum terverifikasi.
10. **K15:** kedua rujukan utama lebih tua dari 5 tahun. Keduanya karya klasik yang menjadi asal metodenya, jadi tetap dipakai dengan catatan.
