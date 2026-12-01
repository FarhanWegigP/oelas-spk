# CLAUDE.md — Dari Ulasan ke Aksi (bagian web)

Proyek lomba **Data Competition 2026** (kategori S1, karya tulis ilmiah).
Pengumpulan karya: **16 November 2026**. Utamakan sistem yang jalan dari awal sampai akhir, bukan yang sempurna.

Repo ini hanya untuk **bagian web**: scraping ulasan, menjalankan model, dashboard, dan rekomendasi LLM.
Pelatihan model ada di repo terpisah (bagian model) dan **tidak dikerjakan di sini**.

Bahasa komunikasi: bahasa Indonesia sederhana, langsung ke inti. Komentar kode dan nama variabel boleh bahasa Inggris.

> Bagian bertanda **[ISI]** sudah diputuskan (15 November 2026). Keputusannya ditulis di tempat masing-masing dan dirangkum di bawah. Kode ada di `project/web/`, cara menjalankan ada di `project/web/README.md`.
>
> | Hal | Keputusan |
> |---|---|
> | Backend | FastAPI (Python), jalan lokal, pola job + polling |
> | Frontend | Next.js (App Router) + TypeScript + Tailwind + Recharts, jalan lokal |
> | Deploy | Tidak ada; dijalankan di laptop saat presentasi |
> | Scraper | Playwright Python (Chromium), dijalankan sebagai subprocess |
> | Batas ulasan | Berdasarkan periode (1/3/6/12 bulan). Rem pengaman 1.000 ulasan atau 5 menit |
> | Minimal ulasan | 10 ulasan lolos saringan; kurang dari itu diberi peringatan |
> | LLM | Groq `openai/gpt-oss-120b`, cadangan `openai/gpt-oss-20b`, lalu Gemini |
> | `src/predict.py` | Sudah ada: `predict()` dan `ringkas_per_tempat()` |
> | Angka performa | Dibaca backend dari `results/evaluasi_per_run_*.csv` dan `info_model.json` |
>
> **Masalah terbuka:** Google Maps mewajibkan login untuk mengurutkan dan membaca semua ulasan, jadi scraper belum bisa mengambil ulasan terbaru tanpa akun Google. Mode "Tempat contoh" jalan penuh.

---

## Alur sistem

1. Pengguna memasukkan link Google Maps suatu tempat.
2. Scraper mengambil ulasan tempat itu.
3. Model ABSA melabeli tiap ulasan, lalu hasilnya diringkas per aspek (summary).
4. LLM membaca ringkasan itu dan menulis rekomendasi aksi untuk pemilik tempat.

---

## Yang sudah kamu terima dari bagian model

| Barang | Isi | Catatan |
|---|---|---|
| Folder `indobert_absa_best/` | `model.safetensors`, `config.json`, file tokenizer, `label_config.json` | ±500 MB, dikirim lewat Google Drive. **Jangan di-commit.** |
| `src/skema_label.py` | Urutan 5 aspek dan 4 kelas | Jangan diubah urutannya. |
| `src/model_absa.py` | `muat_model(folder)` dan `prediksi(model, tokenizer, daftar_teks)` | Jalan di CPU, tidak butuh internet. |
| `src/predict.py` **[ISI: belum dikirim]** | `predict(texts: list[str]) -> list[dict]` dan fungsi ringkasan per tempat | Kalau belum ada, pakai `model_absa.py` langsung (contoh di bawah). |
| Angka performa model **[ISI: belum dikirim]** | Macro-F1 per aspek dan per domain | Diambil dari hasil evaluasi bagian model. Jangan mengarang angka. |

Model: IndoBERT (`indobenchmark/indobert-base-p1`) dengan 5 head, satu per aspek. Dilatih dengan ulasan Google Maps kuliner, wisata, dan kampus.

Library yang dibutuhkan untuk menjalankan model: `torch` (versi CPU cukup), `transformers`, `safetensors`.

### Cara memakai model

```python
from src.skema_label import ASPEK
from src.model_absa import muat_model, prediksi

model, tokenizer = muat_model("models/indobert_absa_best")   # muat sekali saat aplikasi mulai

teks = ["Makanannya enak tapi parkirnya susah", "Pelayanan lama banget"]
hasil = prediksi(model, tokenizer, teks)        # list of list, urutan = ASPEK
label = [dict(zip(ASPEK, baris)) for baris in hasil]
```

Model dimuat **sekali** saat aplikasi mulai, bukan setiap ada permintaan.

---

## Format data (kesepakatan dengan bagian model)

### Lima aspek

| Kode | Aspek | Contoh |
|---|---|---|
| `kualitas` | Kualitas produk/layanan inti | rasa, porsi, pemandangan, hasil cucian |
| `harga` | Harga | mahal, murah, worth it, tiket masuk |
| `pelayanan` | Pelayanan staf | ramah, jutek, lama, cepat |
| `fasilitas` | Fasilitas & kebersihan | toilet, mushola, AC, bersih, kotor |
| `lokasi` | Lokasi & akses | jalan rusak, susah parkir, strategis |

### Empat kelas

`none` (aspek tidak disebut), `positif`, `negatif`, `netral`.

### Masukan ke model

Daftar teks ulasan **mentah**. Jangan dinormalisasi (jangan diubah huruf kecil, jangan dibuang tanda bacanya); tokenizer sudah mengurusnya.

Sebelum masuk model, buang:
- ulasan kosong (hanya bintang tanpa teks),
- ulasan kurang dari 3 kata,
- ulasan bukan bahasa Indonesia,
- ulasan dengan teks yang persis sama (duplikat).

### Keluaran model, per ulasan

```json
{"kualitas": "positif", "harga": "negatif", "pelayanan": "none", "fasilitas": "none", "lokasi": "negatif"}
```

### Ringkasan per tempat (masukan dashboard dan LLM)

Bentuk yang dipakai = keluaran `ringkas_per_tempat()`. Bedanya dengan contoh di bawah: tidak ada kunci `tempat` (nama tempat ditambahkan backend di luar ringkasan), dan `contoh_negatif` paling banyak 3.

```json
{
  "tempat": "Nama tempat",
  "jumlah_ulasan": 120,
  "aspek": {
    "pelayanan": {
      "disebut": 45,
      "positif": 0.40,
      "negatif": 0.53,
      "netral": 0.07,
      "contoh_negatif": ["Nunggu 1 jam baru dilayani", "Kasirnya jutek"]
    }
  }
}
```

- `disebut` = jumlah ulasan yang labelnya bukan `none` untuk aspek itu.
- Proporsi dihitung dari ulasan yang **menyebut** aspek itu, bukan dari semua ulasan.
- `contoh_negatif` paling banyak 3–5 ulasan per aspek.

---

## Aturan wajib (jangan dilanggar)

1. **Jangan menyimpan atau menampilkan nama pengulas, foto, dan URL profil.** Yang diambil dari scraper hanya teks ulasan, rating, dan tanggal.
2. **API key dibaca dari `.env`**, tidak pernah ditulis di kode. `.env` dan folder model tidak di-commit.
3. **Jangan melatih ulang atau mengubah model.** Kalau hasil model terasa salah, catat contohnya dan laporkan ke bagian model.
4. **Jangan mengubah urutan aspek dan kelas.** Selalu ambil dari `skema_label.py` atau `label_config.json`.
5. **LLM hanya boleh memakai isi ringkasan dan contoh ulasan yang diberikan.** Rekomendasi tidak boleh menyebut hal yang tidak ada di ulasan.
6. **Angka di dashboard harus dihitung dari keluaran model**, bukan diisi manual atau dibuat LLM.
7. **Jangan menampilkan aspek yang datanya terlalu sedikit sebagai kesimpulan.** Kalau `disebut` < 5, tulis "data belum cukup".
8. **Scraping seperlunya.** Batasi jumlah ulasan per permintaan **[ISI: misalnya 100–200 ulasan terbaru]** dan beri jeda antar permintaan.

---

## Batasan model yang harus diperhitungkan di sistem

- Teks dipotong di 128 token. Ulasan yang sangat panjang hanya terbaca bagian awalnya.
- Kelas `netral` lemah. Jangan dijadikan angka utama di dashboard; tonjolkan positif dan negatif.
- Model dilatih dengan kuliner, wisata, dan kampus. Untuk jenis tempat lain hasilnya kurang akurat. Tampilkan catatan ini di halaman hasil.
- Model hanya untuk bahasa Indonesia.
- Model bisa salah. Dashboard menampilkan ulasan aslinya di samping label, supaya pengguna bisa mengecek sendiri.

---

## Yang harus dikerjakan

Kerjakan berurutan. Setiap tahap harus bisa dicoba sebelum lanjut.

### 1. Kerangka sistem
- Tentukan teknologi: **[ISI: backend, frontend, tempat deploy]**.
- Buat satu endpoint/fungsi utama: terima link Google Maps → kembalikan ringkasan + rekomendasi.
- Model dimuat sekali saat aplikasi mulai.

### 2. Scraper
- Masukan: link Google Maps. Tolak link yang bukan Google Maps dengan pesan yang jelas.
- Keluaran: nama tempat + daftar ulasan (teks, rating, tanggal).
- Cara scraping: **[ISI: library/layanan yang dipakai]**.
- Tangani kasus: tempat tanpa ulasan, ulasan tanpa teks, scraping gagal atau terlalu lama.

### 3. Menjalankan model dan ringkasan
- Saring ulasan (lihat "Masukan ke model").
- Jalankan model per batch, lalu hitung ringkasan per tempat.
- Kalau ulasan yang lolos saringan terlalu sedikit (**[ISI: misalnya < 10]**), beri tahu pengguna bahwa hasilnya belum bisa dipercaya.

### 4. Rekomendasi LLM
- LLM yang dipakai: **[ISI: penyedia dan model]**.
- Masukan: ringkasan per tempat (JSON di atas). Keluaran: daftar aksi, tiap aksi menyebut aspeknya dan ulasan yang menjadi dasarnya.
- Urutkan aksi dari aspek yang proporsi negatifnya paling besar dan paling sering disebut.
- Simpan prompt di satu file supaya bisa ditulis di laporan.

### 5. UI/UX
- Halaman masukan: satu kolom link + tombol.
- Halaman proses: tampilkan tahap yang sedang berjalan (scraping → analisis → rekomendasi), karena prosesnya bisa lama.
- Halaman hasil: ringkasan per aspek (grafik positif/negatif), contoh ulasan negatif, daftar rekomendasi, dan catatan batasan model.
- Pesan error yang jelas untuk setiap kegagalan di tahap 2–4.

### 6. Uji coba
- Coba minimal 3 tempat: satu kuliner, satu wisata, satu sektor lain.
- Simpan tangkapan layar dan contoh keluaran untuk laporan.

---

## Gaya kerja

- Mulai dengan data contoh (keluaran model yang ditulis tangan sesuai format di atas) supaya UI bisa dikerjakan tanpa menunggu scraper selesai.
- Setiap selesai satu tahap, laporkan singkat: apa yang sudah jalan dan apa masalahnya.
- Jangan menambah fitur di luar alur 4 langkah tanpa persetujuan tim. Waktu terbatas.
- Kalau format keluaran model tidak cocok dengan kebutuhan web, jangan diakali di sisi web; minta bagian model mengubahnya.
