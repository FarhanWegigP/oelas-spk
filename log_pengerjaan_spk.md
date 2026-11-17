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

## Tahap 6 selesai
- File diubah/dibuat/dihapus:
  - Diubah: `frontend/components/FormMasukan.tsx` (hanya link + periode 3/6/12/Semua, tanpa tab), `Aplikasi.tsx` (status `menunggu_penilaian` membuka layar penilaian), `StatusProses.tsx` (5 tahap baru), `Hasil.tsx` (wadah state penilaian → hasil, debounce 300 ms, rencana rinci), `lib/api.ts` (tipe dan endpoint baru), `lib/teks.ts` (kalimat awam C1–C4, rentang), `app/layout.tsx` (deskripsi).
  - Baru: `Penilaian.tsx`, `Peringkat.tsx` (urutan aksi, Seberapa yakin, Dibanding cara lama, Detail perhitungan), `RencanaRinci.tsx`, `PengaturBobot.tsx` (fokus usaha + 8 slider), `PilihanNilai.tsx` (pilihan 1–5 + tooltip rubrik), `DaftarUlasan.tsx` (dipindah apa adanya dari `Hasil.tsx`), `lib/spk.ts` (label awam, preset untuk slider, skala Saaty).
  - Dihapus: `PanelTempel.tsx`, `lib/salin.ts` (mode Salin dari Maps), `public/contoh/*.json` (data offline mode Tempat contoh).
- Tes: `tsc --noEmit` bersih, `eslint` bersih, `npm run build` berhasil. Tes backend tetap 102 lulus.
- Keputusan kecil yang saya ambil:
  - Fokus usaha dibuat sebagai radio (3 pilihan + keterangan), bukan segmented control, karena saat "Atur sendiri" dipakai tidak ada preset yang aktif.
  - Slider memakai `<input type="range">` 17 posisi (1/9 … 1 … 9), dengan kalimat awam "X sedikit lebih penting (3×)". Saat CR > 0,1, pasangan yang paling tidak konsisten disorot merah dan tombol "Lihat urutan aksi" nonaktif.
  - Di layar hasil, kalau perubahan slider membuat penilaian bertentangan, urutan valid terakhir tetap tampil dengan catatan; layar tidak dilempar kembali ke penilaian.
  - C5/C6 bisa diubah di layar hasil (di bagian lipat "Masalah, bukti, dan isian" tiap aksi), termasuk aksi tambahan. Tombol "Ubah pilihan aksi" kembali ke layar penilaian (hapus/tambah aksi).
  - Grafik alasan = 6 batang kecil (satu warna aksen) dengan label awam; kontribusi biaya/tenaga diberi label "Biayanya ringan"/"Tenaganya ringan" karena jaraknya dihitung dari nilai terburuk.
  - Kalimat tren menyebut persen keluhan di paruh awal dan akhir (dihitung dari N1/M1 dan N2/M2), bukan sekadar "makin sering", supaya tidak ada ambang buatan.
  - Rencana rinci diminta hanya setelah hitungan terbaru selesai (supaya isian di server sama dengan yang tampil); kunci cache di frontend = id + judul 3 aksi teratas.
  - Kandidat aksi gagal disusun → layar penilaian hanya menampilkan sentimen dan keluhan per aspek, tanpa urutan (sesuai prompt), walaupun pemilik sebenarnya bisa menambah aksi sendiri.
  - Navbar "Contoh hasil" dan gambar `contoh-hasil.webp` dipertahankan dengan TODO; keterangan gambar diberi "pada tampilan versi sebelumnya".
- Pertanyaan/masalah: tampilan belum dicek di browser pada tahap ini; dicek saat uji alur nyata setelah Tahap 7.

## Tahap 7 selesai
- File diubah/dibuat/dihapus: `catatan_sistem_spk.md` (baru, root repo), `project/web/README.md` (diperbarui), `web/backend/evaluasi_spk.py` (baru), `web/backend/test_evaluasi_spk.py` (baru), `project/web/jalankan.ps1` (port bisa diatur, bawaan 8001/3001).
- Tes: 103 lulus, 0 gagal. `npm run build` berhasil (Tahap 6).
- Keputusan kecil yang saya ambil:
  - Penyimpanan evaluasi (`SIMPAN_HASIL_EVAL=1`) menulis ulang `results/spk/<nama_tempat>.json` setiap analisis selesai dan setiap peringkat valid dihitung, jadi file berisi isian pemilik yang terakhir.
  - `evaluasi_spk.py`: file tanpa peringkat pemilik dihitung dengan nilai awal LLM + preset `kejar_rating`, dicatat di kolom `sumber_penilaian`. "% aksi lolos validasi kutipan" dihitung dari jawaban LLM yang diterima saja (jawaban yang ditolak seluruhnya karena angka asing tidak ikut).
  - `jalankan.ps1` dulu memakai 8000/3000 dan **melewati** backend kalau port sudah terpakai. Karena Oelas lama (`D:\Lomba UIN`) sedang jalan di 8000/3000, frontend SPK bisa diam-diam tersambung ke backend lama. Bawaan diganti ke 8001/3001, `BACKEND_URL` diisi otomatis, dan Funnel memakai https 8443 supaya tidak menimpa link Oelas lama.
- Pertanyaan/masalah: uji alur nyata belum berhasil, lihat ringkasan akhir.

## Ringkasan akhir

Checklist bagian 10:
- [x] Semua tes lulus: 103 (`test_proba`, `test_kriteria`, `test_pipeline`, `test_llm`, `test_spk`, `test_api`, `test_evaluasi_spk`, `test_tanggal`).
- [~] `test_spk.py` mereproduksi semua angka 6.7 **kalau aturan seri dimatikan**. Dengan aturan seri (6.3 langkah 6) Spearman S2 = 0,770, bukan 0,758 (lihat Tahap 4). Perlu keputusan.
- [ ] Satu analisis nyata sampai rencana rinci: **belum**. Backend dan frontend uji (port 8010/3010) jalan, scraper siap (Chrome + sesi login ada, kunci Groq/Gemini ada), tetapi link uji `https://www.google.com/maps/place/Warung+Kopi+Klotok/` ditolak scraper ("Halaman tempat tidak ditemukan"), karena bukan link satu tempat. Perlu link dari tombol Bagikan Google Maps.
- [x] Mode demo, salin-tempel, dan periode 1 bulan tidak bisa diakses dari UI maupun API (dites di `test_api.py`).
- [x] Tidak ada perubahan di `data/`, `models/`, `notebooks/`; di `src/` hanya penambahan `prediksi_proba` dan `predict_proba`.
- [x] `catatan_sistem_spk.md` dan README diperbarui.
- [x] `npm run build` berhasil.

Hal yang perlu dicek manual:
1. Jalankan satu analisis nyata dengan link Bagikan (`maps.app.goo.gl/...`) dan lihat tampilan layar penilaian + hasil di browser (belum saya lihat dengan data nyata).
2. Keputusan aturan seri vs angka contoh spesifikasi (Tahap 4).
3. Sumber nilai awal preset Level 2a/2b (masih "nilai sementara").
4. `public/contoh-hasil.webp` masih gambar Oelas lama (TODO).
5. `evaluasi_rekomendasi.py` (Oelas lama) tidak jalan di branch `spk`.
6. Commit pertama repo (`first init`) memuat `project/.env`. Branch ini tidak menyentuhnya, tetapi kunci di dalamnya sebaiknya diganti kalau repo pernah/akan di-push.
