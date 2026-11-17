"""Pipeline: saring ulasan -> predict_proba() -> ringkasan per aspek -> kriteria C1-C4 + kutipan.

Semua angka di sini dihitung dari keluaran model. Kode model TIDAK disalin:
diimpor dari project/src/predict.py lewat sys.path.
"""

import re
import sys
from functools import cmp_to_key
from pathlib import Path

from langdetect import DetectorFactory, detect

PROJECT_DIR = Path(__file__).resolve().parents[2]   # folder project/
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from src.predict import predict, predict_proba, ringkas_per_tempat   # noqa: E402,F401
from src.skema_label import ASPEK, KELAS              # noqa: E402

from kriteria import hitung_kriteria                  # noqa: E402

DetectorFactory.seed = 42   # sama dengan notebook 01, supaya hasil deteksi tetap

MIN_KATA = 3            # ulasan < 3 kata dibuang
MIN_ULASAN = 10         # kurang dari ini -> peringatan
MIN_DISEBUT = 5         # aspek disebut < 5 -> "data belum cukup" (tidak dikirim ke LLM, tanpa aksi)
BATCH = 32
MAKS_KUTIPAN = 5        # kutipan ulasan negatif per aspek untuk LLM
MIN_KATA_CONTOH = 5     # kutipan terlalu pendek ("pelayanan kurang") tidak informatif
MAKS_MIRIP = 0.35       # Jaccard kata; di atas ini dianggap membahas hal yang sama
SELISIH_SERI = 0.01     # selisih P(negatif) di bawah ini dianggap seri -> rating lalu umur
RATING_KOSONG = 3       # rating kosong dianggap 3 saat memecah seri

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


def _rating_urut(u):
    try:
        r = int(u.get("rating"))
    except (TypeError, ValueError):
        return RATING_KOSONG
    return r if 1 <= r <= 5 else RATING_KOSONG


def pilih_kutipan(ulasan, label, proba, aspek, k=MAKS_KUTIPAN):
    """Pilih maks. k kutipan ulasan negatif untuk satu aspek (bahan LLM kandidat aksi).

    1. Kandidat: ulasan berlabel negatif pada aspek itu, minimal MIN_KATA_CONTOH kata
       (kalau tidak ada yang cukup panjang, semua ulasan negatif jadi kandidat).
    2. Urutan utama: keyakinan model P(negatif | aspek) dari IndoBERT, terbesar dulu.
       Rating tidak lagi jadi urutan utama karena rating berlaku untuk seluruh ulasan,
       bukan per aspek. Kalau selisih P < SELISIH_SERI: rating lebih rendah dulu
       (kosong = 3), lalu umur lebih kecil (lebih baru), lalu urutan asli.
    3. Anti-kembar (maximal marginal relevance, Carbonell & Goldstein 1998,
       DOI 10.1145/290941.291025): lewati kandidat dengan Jaccard kata > MAKS_MIRIP terhadap
       kutipan yang sudah dipilih. Kalau slot belum penuh, sisa diisi dari yang dilewati.
    Pemilihan kutipan tidak memengaruhi C1-C4; fungsi ini hanya memilih teks.
    proba: list dict {aspek: {kelas: float}} sejajar dengan ulasan.
    """
    negatif = [(i, u) for i, (u, lab) in enumerate(zip(ulasan, label)) if lab[aspek] == "negatif"]
    kandidat = [(i, u) for i, u in negatif if len(u["teks"].split()) >= MIN_KATA_CONTOH] or negatif

    def banding(x, y):
        (i, u), (j, v) = x, y
        pu, pv = proba[i][aspek]["negatif"], proba[j][aspek]["negatif"]
        if abs(pu - pv) >= SELISIH_SERI:
            return -1 if pu > pv else 1
        ru, rv = _rating_urut(u), _rating_urut(v)
        if ru != rv:
            return ru - rv
        uu = u.get("umur_hari") if u.get("umur_hari") is not None else float("inf")
        uv = v.get("umur_hari") if v.get("umur_hari") is not None else float("inf")
        if uu != uv:
            return -1 if uu < uv else 1
        return i - j

    kandidat = sorted(kandidat, key=cmp_to_key(banding))
    dipilih, dilewati, kata_dipilih = [], [], []
    for _, u in kandidat:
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


def hitung_baseline(kriteria):
    """Skor prioritas Oelas lama = proporsi negatif x jumlah disebut (= N), hanya aspek cukup data.

    Di Oelas SPK skor ini TIDAK lagi menentukan urutan; dipakai hanya sebagai pembanding
    (baseline) untuk peringkat TOPSIS. Diurutkan dari skor terbesar; seri -> urutan ASPEK.
    """
    daftar = []
    for a in ASPEK:
        k = kriteria[a]
        if not k["cukup_data"]:
            continue
        daftar.append({"aspek": a, "disebut": k["M"],
                       "negatif": round(k["N"] / k["M"], 3) if k["M"] else 0.0, "skor": k["N"]})
    daftar = sorted(daftar, key=lambda d: d["skor"], reverse=True)
    for i, d in enumerate(daftar, start=1):
        d["urutan"] = i
    return daftar


def analisis(ulasan, periode_bulan=None, lapor=None):
    """Jalankan pipeline untuk satu tempat (tahap A sampai sebelum LLM).

    ulasan: list dict {"teks", "rating", "tanggal_relatif"?, "umur_hari"?}
    periode_bulan: 3/6/12 atau None (semua); dipakai untuk membagi paruh C3.
    lapor: fungsi(status, **progres) untuk melaporkan tahap, boleh None.
    """
    lapor = lapor or (lambda status, **progres: None)

    lapor("menyaring", ulasan_terkumpul=len(ulasan))
    lolos, dibuang = saring(ulasan)
    teks = [u["teks"] for u in lolos]

    hasil_model = []
    lapor("melabeli", ulasan_lolos=len(teks), ulasan_dilabeli=0)
    for mulai in range(0, len(teks), BATCH):
        hasil_model.extend(predict_proba(teks[mulai:mulai + BATCH]))
        lapor("melabeli", ulasan_lolos=len(teks), ulasan_dilabeli=len(hasil_model))
    label = [{a: h[a]["label"] for a in ASPEK} for h in hasil_model]
    proba = [{a: h[a]["proba"] for a in ASPEK} for h in hasil_model]

    lapor("menghitung_kriteria")
    ringkasan = ringkas_per_tempat(teks, label, maks_contoh=0)   # proporsi dari model, tidak diubah
    kriteria, rentang = hitung_kriteria(lolos, label, periode_bulan, MIN_DISEBUT)
    for a in ASPEK:
        ringkasan["aspek"][a].pop("contoh_negatif", None)
        ringkasan["aspek"][a]["kutipan"] = (pilih_kutipan(lolos, label, proba, a)
                                            if kriteria[a]["cukup_data"] else [])
    cukup_data = {a: kriteria[a]["cukup_data"] for a in ASPEK}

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
        "kriteria": kriteria,
        "rentang": rentang,
        "baseline": hitung_baseline(kriteria),
        "peringatan": peringatan,
        "ambang": {"min_ulasan": MIN_ULASAN, "min_disebut": MIN_DISEBUT},
        "urutan_aspek": ASPEK,
        "urutan_kelas": KELAS,
        # ulasan asli + label, supaya pengguna bisa mengecek sendiri (tanpa identitas pengulas)
        "ulasan": [
            {"teks": u["teks"], "rating": u.get("rating"), "tanggal_relatif": u.get("tanggal_relatif"),
             "umur_hari": u.get("umur_hari"), "label": lab}
            for u, lab in zip(lolos, label)
        ],
    }
