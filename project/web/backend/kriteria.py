"""Kriteria C1-C4 per aspek, dihitung kode dari label IndoBERT, rating, dan umur ulasan.

    C1 keparahan     = N / M
    C2 volume        = N
    C3 tren          = ((N2/M2) - (N1/M1) + 1) / 2      rentang 0-1, 0,5 = stabil
    C4 dampak rating = max(0, R_plus - R_minus)         rentang 0-4

M = ulasan yang menyebut aspek (label != none), N = ulasan berlabel negatif,
indeks 1 = paruh awal periode, 2 = paruh akhir periode. Semua kriteria benefit.
Rujukan: C1 = kriteria proporsi negatif Yang dkk. (2024), DOI 10.3390/app14093654;
C4 = dampak asimetris atribut pada kepuasan (Tourism 71(1), DOI 10.37741/t.71.1.1).
"""

import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]   # folder project/
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from src.skema_label import ASPEK   # noqa: E402

HARI_PER_BULAN = 30          # sama dengan scraper.py dan tanggal.py
MIN_PARUH = 5                # M1 atau M2 < 5 -> tren belum bisa dihitung, C3 = 0,5
C3_STABIL = 0.5              # nilai C3 kalau tren tidak bisa dihitung
BATAS_PARUH_SEMUA = 90       # periode "semua": paruh akhir = umur <= 90 hari, paruh awal = > 90 hari


def bagi_paruh(ulasan, periode_bulan):
    """Batas paruh untuk C3 dari umur ulasan yang benar-benar terambil.

    periode 3/6/12: T = min(periode x 30, umur terbesar); paruh akhir 0 <= umur <= T/2,
    paruh awal T/2 < umur <= T. Periode None (semua): batas tetap 90 hari.
    Hasil dict: T_hari, batas_hari (pemisah paruh), umur_terlama, jumlah_bertanggal.
    """
    umur = [u.get("umur_hari") for u in ulasan if u.get("umur_hari") is not None]
    terlama = max(umur) if umur else None
    if periode_bulan:
        T = min(periode_bulan * HARI_PER_BULAN, terlama) if terlama is not None else None
        batas = T / 2 if T is not None else None
    else:
        T = terlama
        batas = BATAS_PARUH_SEMUA
    return {"T_hari": T, "batas_hari": batas, "umur_terlama": terlama,
            "jumlah_bertanggal": len(umur), "periode_bulan": periode_bulan}


def paruh_ulasan(umur, rentang):
    """1 = paruh awal, 2 = paruh akhir, None = tidak ikut C3 (tanpa tanggal / di luar T)."""
    if umur is None or rentang["batas_hari"] is None:
        return None
    if umur <= rentang["batas_hari"]:
        return 2
    if rentang["periode_bulan"] and rentang["T_hari"] is not None and umur > rentang["T_hari"]:
        return None
    return 1


def _rating(u):
    try:
        r = int(u.get("rating"))
    except (TypeError, ValueError):
        return None
    return r if 1 <= r <= 5 else None


def _rata(nilai):
    return sum(nilai) / len(nilai) if nilai else None


def hitung_satu_aspek(ulasan, label, aspek, rentang, min_disebut):
    """Besaran dan kriteria C1-C4 untuk satu aspek. label: list dict {aspek: kelas}."""
    M = N = M1 = N1 = M2 = N2 = 0
    rating_plus, rating_minus = [], []
    for u, lab in zip(ulasan, label):
        kelas = lab[aspek]
        if kelas == "none":
            continue
        negatif = kelas == "negatif"
        M += 1
        N += negatif
        r = _rating(u)
        if r is not None:
            (rating_minus if negatif else rating_plus).append(r)
        paruh = paruh_ulasan(u.get("umur_hari"), rentang)
        if paruh == 1:
            M1 += 1
            N1 += negatif
        elif paruh == 2:
            M2 += 1
            N2 += negatif

    penanda = []
    c1 = N / M if M else 0.0

    if M1 >= MIN_PARUH and M2 >= MIN_PARUH:
        selisih = N2 / M2 - N1 / M1
        c3 = (selisih + 1) / 2
    else:
        selisih, c3 = None, C3_STABIL
        penanda.append("tren_belum_bisa_dihitung")

    R_plus, R_minus = _rata(rating_plus), _rata(rating_minus)
    if N == 0 or R_plus is None or R_minus is None:
        c4 = 0.0
    else:
        c4 = max(0.0, R_plus - R_minus)

    cukup = M >= min_disebut
    if not cukup:
        penanda.append("data_belum_cukup")

    return {
        "aspek": aspek, "cukup_data": cukup,
        "M": M, "N": N, "M1": M1, "N1": N1, "M2": M2, "N2": N2,
        "R_plus": None if R_plus is None else round(R_plus, 4),
        "R_minus": None if R_minus is None else round(R_minus, 4),
        "selisih_tren": None if selisih is None else round(selisih, 4),
        "C1": round(c1, 4), "C2": N, "C3": round(c3, 4), "C4": round(c4, 4),
        "penanda": penanda,
    }


def hitung_kriteria(ulasan, label, periode_bulan, min_disebut):
    """Hasil: (dict aspek -> hasil hitung_satu_aspek, dict rentang paruh)."""
    rentang = bagi_paruh(ulasan, periode_bulan)
    kriteria = {a: hitung_satu_aspek(ulasan, label, a, rentang, min_disebut) for a in ASPEK}
    return kriteria, rentang
