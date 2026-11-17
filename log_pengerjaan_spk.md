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

## Tahap 3 selesai
- File diubah/dibuat/dihapus: `web/backend/llm.py` (diubah), `web/backend/prompt_kandidat_aksi.md` (baru), `web/backend/prompt_rekomendasi.md` (dihapus), `web/backend/test_llm.py` (ditulis ulang untuk skema baru).
- Tes: 56 lulus, 0 gagal.
- Keputusan kecil yang saya ambil:
  - Aspek cukup data tetapi tanpa kutipan negatif (N = 0) tetap dikirim ke LLM (supaya bisa masuk `kekuatan`), tetapi tidak diminta aksi; prompt aturan 3 menyebut ini. Kalau tidak ada satu pun aspek dengan kutipan, LLM tidak dipanggil (`status = data_belum_cukup`).
  - Persen di masukan dibulatkan ke bilangan bulat (sama dengan Oelas) supaya pengecekan angka tetap ketat.
  - Urutan aksi setelah validasi = dikelompokkan per aspek mengikuti urutan `ASPEK`, lalu urutan LLM di dalam aspek. Ini hanya pengelompokan, bukan prioritas; id A1, A2, … diberi ulang.
  - C5/C6 berbentuk float bulat (mis. 3.0) diterima; string, bool, pecahan, dan nilai di luar 1–5 diganti 3 dan dicatat.
  - Aksi tanpa `judul` atau `masalah` dibuang dan dicatat.
  - Fungsi pemanggil LLM dibuat umum (`_jalankan`) supaya dipakai juga oleh rencana rinci di Tahap 5. Kunci cache = hash nama tugas + isi masukan (isi masukan sudah memuat nama tempat dan periode).
- Pertanyaan/masalah: tidak ada.

## Tahap 4 selesai
- File diubah/dibuat/dihapus: `web/backend/spk.py` (baru: AHP dua tingkat, TOPSIS, EWM, sensitivitas, baseline), `web/backend/test_spk.py` (baru).
- Tes: 76 lulus, 0 gagal.
- Keputusan kecil yang saya ambil:
  - `scipy` tidak terpasang di `.venv-web`, jadi Spearman ditulis sendiri sebagai korelasi Pearson antar-peringkat (benar juga untuk peringkat seri seperti baseline).
  - Nilai perbandingan AHP harus skala Saaty (1/9–9); nilai dari frontend diterima dengan toleransi pembulatan 0,1% (mis. 0,3333 = 1/3). Nilai lain → error (jadi 422 di API).
  - Seri id dipecah dengan urutan alami (A2 sebelum A10).
  - "Aksi paling bergeser" dilengkapi kriteria dengan kontribusi terbesar sebagai penjelas (`pendorong`), dan ditambah daftar aspek yang aksinya terpisah peringkat di TOPSIS (`aspek_terpisah`).
  - EWM: kalau semua kolom konstan, bobot dibuat rata (kasus tepi, tidak disebut di prompt).
- Pertanyaan/masalah: **satu angka di 6.7 tidak sama kalau aturan seri dipakai.** Di skenario S2 (Seimbang), S(A6) = 0,7105 dan S(A4) = 0,7098, selisih 0,0007 < 0,001, C5 keduanya 1, jadi aturan seri (6.3 langkah 6) memecahnya dengan id: A4 peringkat 3, A6 peringkat 4. Hasilnya Spearman S2 vs S1 = **0,770**, bukan 0,758. Angka 0,758 di spesifikasi dihitung dari skor mentah tanpa aturan seri. Saya **tidak** mengubah angka harapan: `test_spk.py` mengecek bahwa dengan toleransi seri 0 semua angka 6.7 (termasuk 0,758 dan tabel S2) keluar persis, dan dengan aturan seri S2 = 0,770. Angka lain (bobot, CR, skor S, EWM, S4, S5, baseline 0,591, perturbasi 12/12, rekomendasi kuat A2 + A8) sama di kedua cara. Perlu diputuskan: pertahankan aturan seri (perlu perbarui tabel contoh di spesifikasi) atau pakai skor mentah untuk skenario sensitivitas.

## Tahap 5 selesai
- File diubah/dibuat/dihapus: `web/backend/main.py` (ditulis ulang: status baru, `/api/peringkat`, `/api/rencana`), `web/backend/llm.py` (validasi rencana rinci), `web/backend/prompt_rencana_rinci.md` (baru), `web/backend/test_api.py` (baru), `web/backend/demo.py` dan `web/backend/buat_contoh_offline.py` (dihapus), `web/backend/evaluasi_rekomendasi.py` (hanya diberi catatan di docstring).
- Tes: 102 lulus, 0 gagal.
- Keputusan kecil yang saya ambil:
  - `/api/peringkat` menyimpan isian terakhir (aksi lengkap + bobot) di job. `/api/rencana` hanya menerima `{job_id, aksi_teratas}` seperti di prompt, jadi C5/C6 dan aksi tambahan (P1, …) diambil dari isian terakhir itu. Belum ada peringkat → 409.
  - Aksi yang tidak dikirim di `aksi[]` memakai `c5_awal`/`c6_awal` dari LLM.
  - Aksi tambahan hanya boleh untuk aspek cukup data (kalau tidak, C1–C4 tidak ada) → 422. Kurang dari 3 aksi → 422 dengan pesan. Bobot tidak valid → 422. CR > 0,1 → 200, `valid: false`.
  - C5/C6 divalidasi `StrictInt` 1–5: `"3"` dan `2.5` ditolak (422).
  - Regex rupiah memakai batas kata (`\brp\b|rupiah|\bribu|\bjuta`), karena regex polos `rp` akan menolak kata biasa seperti "terpasang".
  - `progres.waktu_tahap` mencatat detik sejak job dibuat saat tiap status dimulai (untuk laporan lama tiap tahap).
  - `buat_contoh_offline.py` (pembuat data offline mode Tempat contoh) ikut dihapus sebagai bagian mode demo. `evaluasi_rekomendasi.py` tidak dihapus karena tidak disebut di prompt; skrip ini sekarang tidak bisa jalan di branch `spk` (butuh `/api/demo`), dan sudah diberi catatan.
  - Penyimpanan untuk evaluasi (`SIMPAN_HASIL_EVAL=1`) sekalian dipasang di `main.py`; skrip pembacanya dibuat di Tahap 7.
- Pertanyaan/masalah: tidak ada.
