"""Tes saringan dan baseline (skor prioritas Oelas lama). Tes kutipan ada di test_kriteria.py."""

from pipeline import hitung_baseline, saring


def test_saring():
    lolos, dibuang = saring([
        {"teks": ""},
        {"teks": "enak"},
        {"teks": "makanannya enak sekali dan murah"},
        {"teks": "makanannya enak sekali dan murah"},
    ])
    assert [u["teks"] for u in lolos] == ["makanannya enak sekali dan murah"]
    assert dibuang["kosong"] == 1 and dibuang["kurang_3_kata"] == 1 and dibuang["duplikat"] == 1


def test_baseline_skor_n_dan_aspek_kurang_data_dilewati():
    kriteria = {
        "kualitas": {"cukup_data": True, "M": 150, "N": 15},
        "harga": {"cukup_data": True, "M": 40, "N": 8},
        "pelayanan": {"cukup_data": True, "M": 80, "N": 32},
        "fasilitas": {"cukup_data": False, "M": 3, "N": 3},
        "lokasi": {"cukup_data": True, "M": 30, "N": 8},
    }
    hasil = hitung_baseline(kriteria)
    assert [(d["urutan"], d["aspek"], d["skor"]) for d in hasil] == [
        (1, "pelayanan", 32), (2, "kualitas", 15), (3, "harga", 8), (4, "lokasi", 8)]
