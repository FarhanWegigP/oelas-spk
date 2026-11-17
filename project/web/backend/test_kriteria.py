"""Tes kriteria C1-C4 dan pemilihan kutipan dengan data buatan yang bisa dihitung tangan."""

import pytest

from kriteria import bagi_paruh, hitung_kriteria
from pipeline import pilih_kutipan

NONE = {"kualitas": "none", "harga": "none", "pelayanan": "none", "fasilitas": "none", "lokasi": "none"}


def _u(umur, rating, **label):
    return {"teks": "ulasan contoh", "rating": rating, "umur_hari": umur}, {**NONE, **label}


def _data():
    baris = []
    # pelayanan, paruh awal (umur 60): 5 ulasan, 1 negatif -> N1/M1 = 0,2
    baris += [_u(60, 1, pelayanan="negatif")] + [_u(60, r, pelayanan="positif") for r in (5, 4, 5, 4)]
    # pelayanan, paruh akhir (umur 10): 5 ulasan, 3 negatif -> N2/M2 = 0,6
    baris += [_u(10, r, pelayanan="negatif") for r in (2, 1, 2)] + [_u(10, r, pelayanan="netral") for r in (5, 4)]
    # harga: 7 ulasan positif, 5 di paruh awal dan 2 di paruh akhir -> tren tidak bisa dihitung
    baris += [_u(50, 4, harga="positif") for _ in range(5)] + [_u(5, 5, harga="positif") for _ in range(2)]
    # lokasi: 3 ulasan saja -> data belum cukup
    baris += [_u(5, 3, lokasi="negatif") for _ in range(3)]
    ulasan = [b[0] for b in baris]
    label = [b[1] for b in baris]
    return ulasan, label


def test_c1_sampai_c4_dihitung_tangan():
    ulasan, label = _data()
    kriteria, rentang = hitung_kriteria(ulasan, label, periode_bulan=3, min_disebut=5)
    assert rentang["T_hari"] == 60 and rentang["batas_hari"] == 30   # T = min(90, umur terlama 60)
    p = kriteria["pelayanan"]
    assert (p["M"], p["N"], p["M1"], p["N1"], p["M2"], p["N2"]) == (10, 4, 5, 1, 5, 3)
    assert p["C1"] == pytest.approx(0.4)
    assert p["C2"] == 4
    assert p["selisih_tren"] == pytest.approx(0.4)
    assert p["C3"] == pytest.approx(0.7)                 # (0,6 - 0,2 + 1) / 2
    assert p["R_minus"] == pytest.approx(1.5)            # rating 1, 2, 1, 2
    assert p["R_plus"] == pytest.approx(4.5)             # positif + netral: 5, 4, 5, 4, 5, 4
    assert p["C4"] == pytest.approx(3.0)
    assert p["cukup_data"] and p["penanda"] == []


def test_c3_stabil_kalau_paruh_kurang_dari_5_dan_c4_nol_kalau_tanpa_keluhan():
    ulasan, label = _data()
    kriteria, _ = hitung_kriteria(ulasan, label, periode_bulan=3, min_disebut=5)
    h = kriteria["harga"]
    assert (h["M1"], h["M2"]) == (5, 2)
    assert h["C3"] == 0.5 and h["selisih_tren"] is None
    assert "tren_belum_bisa_dihitung" in h["penanda"]
    assert h["N"] == 0 and h["C4"] == 0.0 and h["C1"] == 0.0


def test_data_belum_cukup():
    ulasan, label = _data()
    kriteria, _ = hitung_kriteria(ulasan, label, periode_bulan=3, min_disebut=5)
    assert not kriteria["lokasi"]["cukup_data"]
    assert "data_belum_cukup" in kriteria["lokasi"]["penanda"]
    # C4 tetap 0 kalau salah satu kelompok rating kosong (semua ulasan lokasi negatif)
    assert kriteria["lokasi"]["C4"] == 0.0


def test_c4_tidak_negatif():
    baris = [_u(1, 1, kualitas="positif") for _ in range(3)] + [_u(1, 5, kualitas="negatif") for _ in range(3)]
    kriteria, _ = hitung_kriteria([b[0] for b in baris], [b[1] for b in baris], 3, 5)
    assert kriteria["kualitas"]["C4"] == 0.0


def test_paruh_periode_semua_dan_tanpa_tanggal():
    ulasan = [{"umur_hari": 400}, {"umur_hari": 10}, {"umur_hari": None}]
    r = bagi_paruh(ulasan, None)
    assert r["batas_hari"] == 90 and r["T_hari"] == 400 and r["jumlah_bertanggal"] == 2
    r = bagi_paruh([{"umur_hari": None}], 6)
    assert r["T_hari"] is None and r["batas_hari"] is None
    r = bagi_paruh([{"umur_hari": 500}], 12)
    assert r["T_hari"] == 360 and r["batas_hari"] == 180


# ---------- kutipan ----------

def _kutipan(baris):
    """baris: list (teks, rating, umur, label_pelayanan, P_negatif)"""
    ulasan = [{"teks": t, "rating": r, "umur_hari": u} for t, r, u, _, _ in baris]
    label = [{**NONE, "pelayanan": lab} for _, _, _, lab, _ in baris]
    proba = [{a: {"none": 0.0, "positif": 0.0, "negatif": 0.0, "netral": 0.0} for a in NONE} for _ in baris]
    for p, b in zip(proba, baris):
        p["pelayanan"]["negatif"] = b[4]
    return ulasan, label, proba


def test_kutipan_urut_probabilitas_bukan_rating():
    ulasan, label, proba = _kutipan([
        ("kasirnya jutek dan membentak pembeli tadi", 1, 3, "negatif", 0.60),
        ("pelayan lupa pesanan kami dua kali", 5, 3, "negatif", 0.95),
        ("nunggu pesanan hampir satu jam lamanya", 3, 3, "negatif", 0.80),
        ("pelayanannya ramah sekali dan cepat", 5, 3, "positif", 0.01),
    ])
    assert pilih_kutipan(ulasan, label, proba, "pelayanan") == [
        "pelayan lupa pesanan kami dua kali",
        "nunggu pesanan hampir satu jam lamanya",
        "kasirnya jutek dan membentak pembeli tadi",
    ]


def test_kutipan_seri_rating_rendah_lalu_lebih_baru():
    ulasan, label, proba = _kutipan([
        ("pelayan lupa pesanan kami dua kali", 4, 3, "negatif", 0.900),
        ("kasirnya jutek dan membentak pembeli tadi", 1, 30, "negatif", 0.904),
        ("nunggu pesanan hampir satu jam lamanya", 1, 2, "negatif", 0.896),
    ])
    assert pilih_kutipan(ulasan, label, proba, "pelayanan") == [
        "nunggu pesanan hampir satu jam lamanya",        # rating 1, umur 2
        "kasirnya jutek dan membentak pembeli tadi",     # rating 1, umur 30
        "pelayan lupa pesanan kami dua kali",            # rating 4
    ]


def test_kutipan_mirip_dilewati_lalu_mengisi_sisa():
    ulasan, label, proba = _kutipan([
        ("nunggu pesanan satu jam lebih lama sekali", 1, 1, "negatif", 0.99),
        ("nunggu pesanan satu jam lebih lama sekali kecewa", 1, 1, "negatif", 0.98),
        ("kasirnya jutek waktu ditanya soal menu", 2, 1, "negatif", 0.50),
    ])
    assert pilih_kutipan(ulasan, label, proba, "pelayanan", k=2) == [
        "nunggu pesanan satu jam lebih lama sekali", "kasirnya jutek waktu ditanya soal menu"]
    assert len(pilih_kutipan(ulasan, label, proba, "pelayanan", k=5)) == 3


def test_kutipan_pendek_hanya_kalau_tidak_ada_yang_panjang():
    ulasan, label, proba = _kutipan([
        ("pelayanan kurang", 1, 1, "negatif", 0.99),
        ("nunggu pesanan hampir satu jam lamanya", 3, 1, "negatif", 0.50),
    ])
    assert pilih_kutipan(ulasan, label, proba, "pelayanan") == ["nunggu pesanan hampir satu jam lamanya"]
    ulasan, label, proba = _kutipan([("pelayanan kurang", 1, 1, "negatif", 0.99)])
    assert pilih_kutipan(ulasan, label, proba, "pelayanan") == ["pelayanan kurang"]
