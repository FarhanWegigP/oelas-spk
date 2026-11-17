"""Tes spk.py: wajib mereproduksi contoh perhitungan di spesifikasi (Warung Kopi X, preset Kejar rating)."""

import numpy as np
import pytest

import spk

TOL = 1e-3

ASPEK = {   # M, N, selisih tren, C4
    "pelayanan": (80, 32, 0.10, 2.2),
    "fasilitas": (60, 21, 0.05, 0.9),
    "harga": (40, 8, -0.02, 1.2),
    "kualitas": (150, 15, 0.00, 2.7),
    "lokasi": (30, 9, 0.01, 0.5),
}
KRITERIA_ASPEK = {a: {"C1": N / M, "C2": N, "C3": (t + 1) / 2, "C4": c4, "N": N}
                  for a, (M, N, t, c4) in ASPEK.items()}
AKSI = [{"id": f"A{i}", "aspek": a, "c5": c5, "c6": c6} for i, (a, c5, c6) in enumerate([
    ("pelayanan", 3, 2), ("pelayanan", 1, 2), ("fasilitas", 5, 4), ("fasilitas", 1, 1), ("harga", 2, 2),
    ("harga", 1, 1), ("kualitas", 2, 3), ("kualitas", 1, 1), ("lokasi", 2, 1), ("lokasi", 3, 2)], start=1)]


@pytest.fixture(scope="module")
def hasil():
    return spk.hitung_peringkat(KRITERIA_ASPEK, AKSI, {"preset": "kejar_rating"})


@pytest.mark.parametrize("preset,harapan", [
    ("kejar_rating", [0.208, 0.120, 0.071, 0.350, 0.167, 0.083]),
    ("seimbang", [0.139, 0.080, 0.048, 0.233, 0.333, 0.167]),
    ("hemat_biaya", [0.069, 0.040, 0.024, 0.117, 0.500, 0.250]),
])
def test_bobot_preset(preset, harapan):
    b = spk.hitung_bobot({"preset": preset})
    assert np.allclose(b["global"], harapan, atol=TOL)
    assert b["CR"] == pytest.approx(0.011, abs=TOL)
    assert b["valid"]
    assert sum(b["global"]) == pytest.approx(1.0)


def test_skor_topsis_kejar_rating(hasil):
    harapan = {"A2": 0.826, "A1": 0.725, "A8": 0.693, "A7": 0.656, "A4": 0.494,
               "A6": 0.478, "A5": 0.418, "A9": 0.365, "A3": 0.307, "A10": 0.300}
    assert [p["id"] for p in hasil["peringkat"]] == list(harapan)
    for p in hasil["peringkat"]:
        assert p["skor"] == pytest.approx(harapan[p["id"]], abs=TOL)
        assert sum(p["kontribusi"].values()) == pytest.approx(1.0)


def test_d_plus_d_min_contoh(hasil):
    a2 = next(p for p in hasil["peringkat"] if p["id"] == "A2")
    assert a2["D_plus"] == pytest.approx(0.0347, abs=TOL)
    assert a2["D_min"] == pytest.approx(0.1648, abs=TOL)
    assert np.allclose(hasil["matriks"]["A_plus"], [0.0906, 0.0635, 0.0242, 0.1748, 0.0217, 0.0124], atol=TOL)


def test_ewm(hasil):
    assert np.allclose(hasil["sensitivitas"]["bobot"]["S5"], [0.098, 0.183, 0.148, 0.137, 0.223, 0.211], atol=TOL)


@pytest.fixture
def hasil_tanpa_seri(monkeypatch):
    """Angka spesifikasi dihitung dari skor mentah, tanpa aturan seri (toleransi 0,001)."""
    monkeypatch.setattr(spk, "TOLERANSI_SERI", 0.0)
    return spk.hitung_peringkat(KRITERIA_ASPEK, AKSI, {"preset": "kejar_rating"})


def test_spearman_skenario_dan_baseline_angka_spesifikasi(hasil_tanpa_seri):
    rho = hasil_tanpa_seri["sensitivitas"]["spearman"]
    assert rho["S1"] == pytest.approx(1.0)
    assert rho["S2"] == pytest.approx(0.758, abs=TOL)
    assert rho["S3"] == pytest.approx(1.0)      # S3 = preset kejar_rating = S1
    assert rho["S4"] == pytest.approx(0.455, abs=TOL)
    assert rho["S5"] == pytest.approx(0.818, abs=TOL)
    assert hasil_tanpa_seri["baseline"]["spearman"] == pytest.approx(0.591, abs=TOL)
    p = hasil_tanpa_seri["sensitivitas"]["peringkat"]
    assert [p["S2"][f"A{i}"] for i in range(1, 11)] == [7, 1, 10, 4, 6, 3, 5, 2, 8, 9]


def test_aturan_seri_mengubah_s2(hasil):
    """Di S2, S(A6) = 0,7105 dan S(A4) = 0,7098 (selisih < 0,001), C5 keduanya 1 -> seri dipecah id:
    A4 naik ke 3, A6 turun ke 4, sehingga Spearman S2 = 0,770 (spesifikasi: 0,758 tanpa aturan seri)."""
    p = hasil["sensitivitas"]["peringkat"]
    assert [p["S2"][f"A{i}"] for i in range(1, 11)] == [7, 1, 10, 3, 6, 4, 5, 2, 8, 9]
    rho = hasil["sensitivitas"]["spearman"]
    assert rho["S2"] == pytest.approx(0.770, abs=TOL)
    assert rho["S4"] == pytest.approx(0.455, abs=TOL)
    assert rho["S5"] == pytest.approx(0.818, abs=TOL)
    assert hasil["baseline"]["spearman"] == pytest.approx(0.591, abs=TOL)


def test_peringkat_skenario_sesuai_tabel(hasil):
    p = hasil["sensitivitas"]["peringkat"]
    assert [p["S4"][f"A{i}"] for i in range(1, 11)] == [8, 4, 10, 3, 6, 2, 7, 1, 5, 9]
    assert [p["S5"][f"A{i}"] for i in range(1, 11)] == [4, 1, 10, 2, 8, 5, 7, 3, 6, 9]


def test_perturbasi_dan_rekomendasi_kuat(hasil):
    pert = hasil["sensitivitas"]["perturbasi"]
    assert pert["jumlah_variasi"] == 12
    assert pert["peringkat_1_s1"] == "A2"
    assert pert["jumlah_peringkat_1_sama"] == 12
    assert set(hasil["rekomendasi_kuat"]) == {"A8", "A2"}


def test_baseline_peringkat_min_dan_irisan(hasil):
    b = hasil["baseline"]
    assert [b["peringkat"][f"A{i}"] for i in range(1, 11)] == [1, 1, 3, 3, 9, 9, 5, 5, 7, 7]
    assert b["irisan_3_besar"] == ["A1", "A2"]
    assert b["paling_bergeser"][0]["id"] == "A3"   # baseline 3 -> S1 9
    assert "fasilitas" in b["aspek_terpisah"]


def test_cr_tidak_konsisten_ditolak():
    # C1>C2 (9), C2>C3 (9), tapi C3>C1 (9): sangat tidak konsisten
    hasil = spk.hitung_peringkat(KRITERIA_ASPEK, AKSI,
                                 {"level1": 1, "level2a": [9, 1 / 9, 1, 9, 1, 1], "level2b": 1})
    assert not hasil["valid"]
    assert hasil["bobot"]["CR"] > 0.1
    assert hasil["bobot"]["pasangan_tidak_konsisten"] is not None
    assert "peringkat" not in hasil


def test_atur_sendiri_sama_dengan_preset():
    b = spk.hitung_bobot({"level1": 3, "level2a": [2, 3, 0.5, 2, 0.3333, 0.25], "level2b": 2})
    assert np.allclose(b["global"], spk.hitung_bobot({"preset": "kejar_rating"})["global"], atol=1e-6)


@pytest.mark.parametrize("bobot", [{"preset": "asal"}, {"level1": 10, "level2a": [1] * 6, "level2b": 1},
                                   {"level1": 1, "level2a": [1] * 5, "level2b": 1}, {"level1": 1}])
def test_bobot_tidak_valid(bobot):
    with pytest.raises(spk.GagalSPK):
        spk.hitung_bobot(bobot)


def test_kurang_dari_tiga_aksi():
    with pytest.raises(spk.GagalSPK):
        spk.hitung_peringkat(KRITERIA_ASPEK, AKSI[:2], {"preset": "seimbang"})


def test_seri_c5_lebih_kecil_dulu_dan_kriteria_konstan():
    aksi = [{"id": "A1", "aspek": "harga", "c5": 2, "c6": 2}, {"id": "A2", "aspek": "harga", "c5": 2, "c6": 2},
            {"id": "A10", "aspek": "harga", "c5": 2, "c6": 2}]
    hasil = spk.hitung_peringkat(KRITERIA_ASPEK, aksi, {"preset": "seimbang"})
    assert [p["id"] for p in hasil["peringkat"]] == ["A1", "A2", "A10"]   # semua seri -> urut id alami
    assert hasil["kriteria_konstan"] == spk.KRITERIA
    assert all(p["skor"] == 0 for p in hasil["peringkat"])   # penyebut 0 -> S = 0


def test_ewm_kolom_konstan_bobot_nol():
    X = np.array([[1, 2, 5], [2, 2, 3], [3, 2, 1]], dtype=float)
    w = spk.ewm(X)
    assert w[1] == 0 and w.sum() == pytest.approx(1.0)
