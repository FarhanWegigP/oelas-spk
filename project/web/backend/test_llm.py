"""Unit test validasi keluaran LLM (tanpa memanggil API). Jalankan: python -m pytest web/backend"""

import json

import pytest

import llm

MASUKAN = {
    "tempat": "Warung Contoh", "kategori": "kuliner", "periode": "3 bulan terakhir",
    "jumlah_ulasan": 40,
    "aspek_prioritas": [
        {"urutan": 1, "aspek": "pelayanan", "disebut": 15, "persen_positif": 20,
         "persen_negatif": 80, "persen_netral": 0,
         "contoh_negatif": ["Nunggu 1 jam baru dilayani, kasirnya jutek banget"]},
        {"urutan": 2, "aspek": "harga", "disebut": 10, "persen_positif": 30,
         "persen_negatif": 60, "persen_netral": 10,
         "contoh_negatif": ["Harganya mahal untuk porsi segitu"]},
        {"urutan": 3, "aspek": "lokasi", "disebut": 8, "persen_positif": 90,
         "persen_negatif": 0, "persen_netral": 10, "contoh_negatif": []},
    ],
}


def aksi(aspek, kutipan, masalah="Pelanggan mengeluh."):
    return {"prioritas": 9, "aspek": aspek, "masalah": masalah, "aksi": "Lakukan perbaikan.",
            "dasar_ulasan": kutipan, "indikator": "Keluhan berkurang."}


def keluaran(**ubah):
    data = {"ringkasan": "Banyak keluhan soal pelayanan.",
            "aksi": [aksi("harga", ["Harganya mahal untuk porsi segitu"]),
                     aksi("pelayanan", ["“kasirnya jutek banget”"])],
            "kekuatan": ["lokasi: mudah dijangkau", "tanpa nama aspek"]}
    data.update(ubah)
    return json.dumps(data)


def test_urutan_mengikuti_prioritas_kode():
    hasil = llm.validasi(keluaran(), MASUKAN)
    assert [(a["prioritas"], a["aspek"]) for a in hasil["aksi"]] == [(1, "pelayanan"), (2, "harga")]
    assert hasil["aksi"][0]["dasar_ulasan"] == ["kasirnya jutek banget"]   # potongan kutipan diterima
    assert hasil["kekuatan"] == ["lokasi: mudah dijangkau"]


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
    # angka yang ada di input boleh
    llm.validasi(keluaran(ringkasan="Sebanyak 80% ulasan pelayanan bernada negatif."), MASUKAN)


@pytest.mark.parametrize("mentah", ["bukan json", "[]", json.dumps({"ringkasan": "", "aksi": []}),
                                    json.dumps({"ringkasan": "ada", "aksi": "bukan daftar"})])
def test_bentuk_salah_ditolak(mentah):
    with pytest.raises(llm.GagalLLM):
        llm.validasi(mentah, MASUKAN)
