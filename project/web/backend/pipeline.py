"""Pipeline: saring ulasan -> predict() -> ringkas_per_tempat() -> cukup_data + skor prioritas.

Semua angka di sini dihitung dari keluaran model. Kode model TIDAK disalin:
diimpor dari project/src/predict.py lewat sys.path.
"""

import re
import sys
from pathlib import Path

from langdetect import DetectorFactory, detect

PROJECT_DIR = Path(__file__).resolve().parents[2]   # folder project/
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from src.predict import predict, ringkas_per_tempat   # noqa: E402
from src.skema_label import ASPEK, KELAS              # noqa: E402

DetectorFactory.seed = 42   # sama dengan notebook 01, supaya hasil deteksi tetap

MIN_KATA = 3            # ulasan < 3 kata dibuang
MIN_ULASAN = 10         # kurang dari ini -> peringatan
MIN_DISEBUT = 5         # aspek disebut < 5 -> "data belum cukup"
BATCH = 32
MAKS_CONTOH = 5         # contoh ulasan negatif per aspek untuk LLM
MIN_KATA_CONTOH = 5     # contoh terlalu pendek ("pelayanan kurang") tidak informatif
MAKS_MIRIP = 0.35       # Jaccard kata; di atas ini dianggap membahas hal yang sama
PANJANG_CUKUP = 80      # di atas ini, panjang tidak lagi menambah prioritas

ALASAN_BUANG = ["kosong", "kurang_3_kata", "bukan_indonesia", "duplikat"]


def _bukan_indonesia(teks):
    """Aturan yang sama dengan notebook 01: langdetect sering salah pada ulasan
    Indonesia yang pendek/gaul, jadi yang dibuang hanya yang terdeteksi bahasa Inggris."""
    try:
        return detect(teks) == "en"
    except Exception:
        return False


def saring(ulasan):
    """ulasan: list dict dengan kunci "teks" (dan bebas kunci lain).
    Hasil: (list ulasan yang lolos, dict jumlah yang dibuang per alasan).
    Teks TIDAK dinormalisasi; yang masuk model adalah teks mentah."""
    lolos = []
    dibuang = {a: 0 for a in ALASAN_BUANG}
    sudah_ada = set()
    for u in ulasan:
        teks = str(u.get("teks") or "").strip()
        if not teks:
            dibuang["kosong"] += 1
        elif len(teks.split()) < MIN_KATA:
            dibuang["kurang_3_kata"] += 1
        elif teks in sudah_ada:
            dibuang["duplikat"] += 1
        elif _bukan_indonesia(teks):
            dibuang["bukan_indonesia"] += 1
        else:
            sudah_ada.add(teks)
            lolos.append({**u, "teks": teks})
    return lolos, dibuang


def _statistik_rating(ulasan):
    """Rata-rata dan distribusi rating 1-5 dari semua ulasan yang diambil."""
    distribusi = {str(b): 0 for b in range(1, 6)}
    nilai = []
    for u in ulasan:
        try:
            r = int(u.get("rating"))
        except (TypeError, ValueError):
            continue
        if 1 <= r <= 5:
            distribusi[str(r)] += 1
            nilai.append(r)
    rata2 = round(sum(nilai) / len(nilai), 2) if nilai else None
    return {"rata2": rata2, "jumlah_berating": len(nilai), "distribusi": distribusi}


def _kata(teks):
    return set(re.findall(r"[a-z0-9]+", teks.lower()))


def _jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def pilih_contoh_negatif(ulasan, label, aspek, k=MAKS_CONTOH):
    """Pilih k contoh ulasan negatif untuk satu aspek (bahan LLM rekomendasi).

    1. Kandidat: ulasan berlabel negatif untuk aspek itu, minimal MIN_KATA_CONTOH kata
       (kalau tidak ada yang cukup panjang, semua ulasan negatif jadi kandidat).
    2. Urutan: rating terendah dulu (keluhan paling jelas), lalu teks lebih panjang
       (dibatasi PANJANG_CUKUP kata supaya cerita sangat panjang tidak diutamakan).
       Rating kosong dianggap 3.
    3. Anti-kembar (gagasan MMR, Carbonell & Goldstein 1998): lewati kandidat yang terlalu
       mirip dengan contoh yang sudah dipilih, supaya contoh mencakup keluhan yang beragam.
       Kalau slot belum penuh, sisa diisi dari kandidat yang dilewati.
    Persentase per aspek tetap dihitung dari SEMUA ulasan; fungsi ini hanya memilih kutipan.
    """
    negatif = [u for u, lab in zip(ulasan, label) if lab[aspek] == "negatif"]
    kandidat = [u for u in negatif if len(u["teks"].split()) >= MIN_KATA_CONTOH] or negatif

    def kunci(u):
        try:
            r = int(u.get("rating"))
        except (TypeError, ValueError):
            r = 3
        return (r, -min(len(u["teks"].split()), PANJANG_CUKUP))

    kandidat = sorted(kandidat, key=kunci)   # stabil: urutan asli (terbaru) jadi penentu terakhir
    dipilih, dilewati, kata_dipilih = [], [], []
    for u in kandidat:
        if len(dipilih) >= k:
            break
        kata = _kata(u["teks"])
        if any(_jaccard(kata, w) > MAKS_MIRIP for w in kata_dipilih):
            dilewati.append(u)
            continue
        dipilih.append(u)
        kata_dipilih.append(kata)
    dipilih += dilewati[:k - len(dipilih)]
    return [u["teks"] for u in dipilih]


def hitung_prioritas(ringkasan, cukup_data):
    """Skor prioritas = proporsi negatif x jumlah disebut, hanya untuk aspek yang cukup data.
    Diurutkan dari skor terbesar. Dihitung kode, bukan LLM."""
    daftar = []
    for a in ASPEK:
        if not cukup_data[a]:
            continue
        satu = ringkasan["aspek"][a]
        daftar.append({
            "aspek": a,
            "disebut": satu["disebut"],
            "negatif": satu["negatif"],
            "positif": satu["positif"],
            "skor": round(satu["negatif"] * satu["disebut"], 2),
        })
    # sorted() stabil: kalau skor sama, urutan ASPEK dipertahankan
    daftar = sorted(daftar, key=lambda d: d["skor"], reverse=True)
    for i, d in enumerate(daftar, start=1):
        d["urutan"] = i
    return daftar


def analisis(ulasan, lapor=None):
    """Jalankan pipeline untuk satu tempat.

    ulasan: list dict {"teks", "rating", "tanggal_relatif"?, "umur_hari"?}
    lapor: fungsi(status, **progres) untuk melaporkan tahap, boleh None.
    """
    lapor = lapor or (lambda status, **progres: None)

    lapor("menyaring", ulasan_terkumpul=len(ulasan))
    lolos, dibuang = saring(ulasan)
    teks = [u["teks"] for u in lolos]

    label = []
    lapor("melabeli", ulasan_lolos=len(teks), ulasan_dilabeli=0)
    for mulai in range(0, len(teks), BATCH):
        label.extend(predict(teks[mulai:mulai + BATCH]))
        lapor("melabeli", ulasan_lolos=len(teks), ulasan_dilabeli=len(label))

    ringkasan = ringkas_per_tempat(teks, label, maks_contoh=MAKS_CONTOH)   # angka model, tidak diubah
    # contoh bawaan ringkas_per_tempat = N ulasan negatif pertama (terbaru), kurang mewakili;
    # diganti pilihan berbasis rating + keragaman. Angka/proporsi tidak disentuh.
    for a in ASPEK:
        ringkasan["aspek"][a]["contoh_negatif"] = pilih_contoh_negatif(lolos, label, a)
    cukup_data = {a: ringkasan["aspek"][a]["disebut"] >= MIN_DISEBUT for a in ASPEK}

    peringatan = []
    if len(lolos) < MIN_ULASAN:
        peringatan.append(
            f"Hanya {len(lolos)} ulasan yang lolos saringan (minimal {MIN_ULASAN}). "
            "Hasil belum bisa diandalkan.")

    return {
        "jumlah": {"diambil": len(ulasan), "lolos": len(lolos), "dibuang": dibuang},
        "rating": _statistik_rating(ulasan),
        "ringkasan": ringkasan,
        "cukup_data": cukup_data,
        "prioritas": hitung_prioritas(ringkasan, cukup_data),
        "peringatan": peringatan,
        "ambang": {"min_ulasan": MIN_ULASAN, "min_disebut": MIN_DISEBUT},
        "urutan_aspek": ASPEK,
        "urutan_kelas": KELAS,
        # ulasan asli + label, supaya pengguna bisa mengecek sendiri (tanpa identitas pengulas)
        "ulasan": [
            {"teks": u["teks"], "rating": u.get("rating"),
             "tanggal_relatif": u.get("tanggal_relatif"), "label": lab}
            for u, lab in zip(lolos, label)
        ],
    }
