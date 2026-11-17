"""Unit test validasi keluaran LLM kandidat aksi (tanpa memanggil API)."""

import json

import pytest

import llm

MASUKAN = {
    "tempat": "Warung Contoh", "kategori": "kuliner", "periode": "3 bulan terakhir",
    "jumlah_ulasan": 40,
    "aspek": [
        {"aspek": "harga", "disebut": 10, "persen_positif": 30, "persen_negatif": 60, "persen_netral": 10,
         "kutipan": ["Harganya mahal untuk porsi segitu", "Parkir saja bayar dua kali, mahal"]},
        {"aspek": "pelayanan", "disebut": 15, "persen_positif": 20, "persen_negatif": 80, "persen_netral": 0,
         "kutipan": ["Nunggu 1 jam baru dilayani, kasirnya jutek banget"]},
        {"aspek": "lokasi", "disebut": 8, "persen_positif": 90, "persen_negatif": 0, "persen_netral": 10,
         "kutipan": []},
    ],
}


def aksi(aspek, kutipan, judul="Lakukan perbaikan kecil", masalah="Pelanggan mengeluh.", c5=2, c6=1):
    return {"id": "X", "aspek": aspek, "judul": judul, "masalah": masalah, "dasar_ulasan": kutipan,
            "indikator": "Keluhan berkurang.", "c5_awal": c5, "c6_awal": c6}


def keluaran(**ubah):
    data = {"ringkasan": "Banyak keluhan soal pelayanan.",
            "aksi": [aksi("pelayanan", ["“kasirnya jutek banget”"], judul="Latih sikap ramah kasir"),
                     aksi("harga", ["Harganya mahal untuk porsi segitu"], judul="Tampilkan daftar harga jelas"),
                     aksi("pelayanan", ["Nunggu 1 jam baru dilayani"], judul="Tambah kasir jam ramai", c5=3, c6=2),
                     aksi("harga", ["Harganya mahal untuk porsi segitu"], judul="Buat paket hemat")],
            "kekuatan": ["lokasi: mudah dijangkau", "tanpa nama aspek"]}
    data.update(ubah)
    return json.dumps(data)


def test_dikelompokkan_per_aspek_dan_id_diberi_ulang():
    hasil = llm.validasi(keluaran(), MASUKAN)
    # urutan = pengelompokan mengikuti input (harga lalu pelayanan), bukan urutan prioritas
    assert [(a["id"], a["aspek"], a["judul"]) for a in hasil["aksi"]] == [
        ("A1", "harga", "Tampilkan daftar harga jelas"), ("A2", "harga", "Buat paket hemat"),
        ("A3", "pelayanan", "Latih sikap ramah kasir"), ("A4", "pelayanan", "Tambah kasir jam ramai")]
    assert hasil["aksi"][2]["dasar_ulasan"] == ["kasirnya jutek banget"]   # potongan kutipan diterima
    assert (hasil["aksi"][3]["c5_awal"], hasil["aksi"][3]["c6_awal"]) == (3, 2)
    assert hasil["kekuatan"] == ["lokasi: mudah dijangkau"]
    assert hasil["catatan_validasi"] == []


def test_lebih_dari_dua_aksi_diambil_dua_pertama():
    data = json.loads(keluaran())
    data["aksi"].append(aksi("harga", ["Parkir saja bayar dua kali, mahal"], judul="Aksi ketiga"))
    hasil = llm.validasi(json.dumps(data), MASUKAN)
    assert [a["judul"] for a in hasil["aksi"] if a["aspek"] == "harga"] == [
        "Tampilkan daftar harga jelas", "Buat paket hemat"]
    assert any("lebih dari 2" in c for c in hasil["catatan_validasi"])


def test_kurang_dari_dua_dicatat():
    hasil = llm.validasi(keluaran(aksi=[aksi("harga", ["Harganya mahal untuk porsi segitu"])]), MASUKAN)
    assert len(hasil["aksi"]) == 1
    assert any("harga hanya mendapat 1" in c for c in hasil["catatan_validasi"])
    assert any("pelayanan hanya mendapat 0" in c for c in hasil["catatan_validasi"])


@pytest.mark.parametrize("nilai", [0, 6, "3", None, 2.5, True])
def test_c5_c6_tidak_valid_diganti_3(nilai):
    hasil = llm.validasi(keluaran(aksi=[aksi("harga", ["Harganya mahal untuk porsi segitu"], c5=nilai, c6=nilai)]),
                         MASUKAN)
    assert (hasil["aksi"][0]["c5_awal"], hasil["aksi"][0]["c6_awal"]) == (3, 3)
    assert any("c5_awal" in c for c in hasil["catatan_validasi"])


def test_kutipan_karangan_dan_aspek_asing_dibuang():
    hasil = llm.validasi(keluaran(aksi=[
        aksi("pelayanan", ["Pelayannya melempar piring ke pelanggan"]),   # tidak ada di input
        aksi("fasilitas", ["Harganya mahal untuk porsi segitu"]),         # aspek tidak cukup data
        aksi("harga", ["Harganya mahal untuk porsi segitu", "kutipan palsu yang panjang"]),
    ]), MASUKAN)
    assert [a["aspek"] for a in hasil["aksi"]] == ["harga"]
    assert hasil["aksi"][0]["dasar_ulasan"] == ["Harganya mahal untuk porsi segitu"]


def test_angka_karangan_ditolak():
    with pytest.raises(llm.GagalLLM):
        llm.validasi(keluaran(ringkasan="Sebanyak 95% pelanggan kecewa."), MASUKAN)
    with pytest.raises(llm.GagalLLM):
        llm.validasi(keluaran(aksi=[aksi("harga", ["Harganya mahal untuk porsi segitu"],
                                         masalah="Harga naik 25 persen.")]), MASUKAN)
    # angka yang ada di input boleh
    llm.validasi(keluaran(ringkasan="Sebanyak 80% ulasan pelayanan bernada negatif."), MASUKAN)


@pytest.mark.parametrize("mentah", ["bukan json", "[]", json.dumps({"ringkasan": "", "aksi": []}),
                                    json.dumps({"ringkasan": "ada", "aksi": "bukan daftar"})])
def test_bentuk_salah_ditolak(mentah):
    with pytest.raises(llm.GagalLLM):
        llm.validasi(mentah, MASUKAN)


def test_masukan_tanpa_c1_c4_dan_urut_aspek():
    hasil = {
        "cukup_data": {"kualitas": True, "harga": False, "pelayanan": True, "fasilitas": False, "lokasi": False},
        "jumlah": {"lolos": 50},
        "ringkasan": {"aspek": {
            "kualitas": {"disebut": 20, "positif": 0.5, "negatif": 0.25, "netral": 0.25, "kutipan": ["a b c d e"]},
            "pelayanan": {"disebut": 10, "positif": 0.1, "negatif": 0.9, "netral": 0.0, "kutipan": []},
        }},
    }
    m = llm.susun_masukan("X", "kuliner", 3, hasil)
    assert [a["aspek"] for a in m["aspek"]] == ["kualitas", "pelayanan"]
    assert "C1" not in json.dumps(m) and "urutan" not in json.dumps(m)
    assert m["aspek"][0]["persen_negatif"] == 25
