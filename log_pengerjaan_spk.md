# Log pengerjaan Oelas SPK

Branch `spk`. Sebelum Tahap 1 dibuat commit baseline berisi web Oelas apa adanya (folder `project/web/` dan `catatan_sistem_web.md` sebelumnya belum pernah di-commit), supaya perubahan setiap tahap bisa dilihat dengan `git diff`.

Catatan repo: index git sudah berisi ±63.000 penghapusan ter-stage (`.venv/`, `.env`, dan lain-lain) dari sebelum pekerjaan ini. Penghapusan itu **tidak** ikut di-commit; setiap commit di branch ini hanya memuat file yang disebut eksplisit.

## Tahap 1 selesai
- File diubah/dibuat/dihapus: `project/src/model_absa.py` (tambah `prediksi_proba`), `project/src/predict.py` (tambah `predict_proba`), `project/web/backend/test_proba.py` (baru).
- Tes: 41 lulus, 0 gagal.
- Keputusan kecil yang saya ambil: `predict_proba` memakai model yang sama dengan `predict` (variabel global `_model`), jadi model tetap dimuat sekali. `prediksi()` dan `predict()` tidak disentuh. Tes juga mengecek bahwa label = kelas dengan proba tertinggi.
- Pertanyaan/masalah: tidak ada.
