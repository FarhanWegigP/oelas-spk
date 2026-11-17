# Log pengerjaan Oelas SPK

Branch `spk`. Sebelum Tahap 1 dibuat commit baseline berisi web Oelas apa adanya (folder `project/web/` dan `catatan_sistem_web.md` sebelumnya belum pernah di-commit), supaya perubahan setiap tahap bisa dilihat dengan `git diff`.

Catatan repo: index git sudah berisi ±63.000 penghapusan ter-stage (`.venv/`, `.env`, dan lain-lain) dari sebelum pekerjaan ini. Penghapusan itu **tidak** ikut di-commit; setiap commit di branch ini hanya memuat file yang disebut eksplisit.

## Tahap 1 selesai
- File diubah/dibuat/dihapus: `project/src/model_absa.py` (tambah `prediksi_proba`), `project/src/predict.py` (tambah `predict_proba`), `project/web/backend/test_proba.py` (baru).
- Tes: 41 lulus, 0 gagal.
- Keputusan kecil yang saya ambil: `predict_proba` memakai model yang sama dengan `predict` (variabel global `_model`), jadi model tetap dimuat sekali. `prediksi()` dan `predict()` tidak disentuh. Tes juga mengecek bahwa label = kelas dengan proba tertinggi.
- Pertanyaan/masalah: tidak ada.

## Tahap 2 selesai
- File diubah/dibuat/dihapus: `web/backend/kriteria.py` (baru: paruh periode + C1–C4), `web/backend/pipeline.py` (pakai `predict_proba`, `pilih_kutipan` menggantikan `pilih_contoh_negatif`, `hitung_prioritas` → `hitung_baseline`, status `menghitung_kriteria`), `web/backend/test_kriteria.py` (baru), `web/backend/test_pipeline.py` (tes lama untuk urutan rating diganti tes saringan + baseline), `web/backend/main.py` (periode 1 ditolak 422, periode diteruskan ke pipeline), `web/backend/scraper.py` (pilihan `--periode 1` dihapus).
- Tes: 47 lulus, 0 gagal.
- Keputusan kecil yang saya ambil:
  - Ulasan dengan umur > T (periode 3/6/12) tidak ikut paruh mana pun; ulasan tanpa tanggal tidak ikut C3 tetapi tetap ikut C1, C2, C4.
  - Untuk periode "semua", `T_hari` = umur ulasan terlama (hanya untuk ditampilkan); batas paruh tetap 90 hari.
  - Aturan seri kutipan (selisih P(negatif) < 0,01) dibuat dengan pembanding berpasangan; urutan asli (terbaru dulu) jadi penentu terakhir.
  - Kutipan hanya dipilih untuk aspek cukup data (aspek lain tidak dikirim ke LLM). Kunci di ringkasan berganti dari `contoh_negatif` ke `kutipan`.
  - Baseline memakai `N` dari kriteria (= proporsi negatif × disebut, tanpa pembulatan).
- Pertanyaan/masalah: `llm.py` lama masih membaca `hasil["prioritas"]`, jadi alur web penuh baru jalan lagi setelah Tahap 3 dan 5.
