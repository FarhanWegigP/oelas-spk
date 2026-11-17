"""evaluasi_spk.py membaca JSON hasil analisis dan menulis ringkasan CSV."""

import csv
import json

import evaluasi_spk
import test_api


def test_ringkasan_dari_file(tmp_path):
    hasil = test_api._hasil()
    hasil.update({"periode_bulan": 3, "jumlah": {"lolos": 200}})
    hasil["kandidat"]["isi"]["catatan_validasi"] = ["aksi harga dibuang: tidak ada kutipan yang cocok dengan input ('x')"]
    (tmp_path / "warung_uji.json").write_text(json.dumps({"hasil": hasil, "peringkat": None}), encoding="utf-8")
    (tmp_path / "rusak.json").write_text(json.dumps({"hasil": {}}), encoding="utf-8")

    baris = evaluasi_spk.main(tmp_path)
    assert len(baris) == 1
    b = baris[0]
    assert b["sumber_penilaian"] == "awal_kejar_rating"
    assert b["jumlah_aksi"] == 8 and b["aksi_lolos_llm"] == 8 and b["aksi_dibuang_kutipan"] == 1
    assert b["persen_lolos_validasi_kutipan"] == round(100 * 8 / 9, 1)
    assert b["peringkat_1"] == "A2"
    with open(tmp_path / "ringkasan_evaluasi.csv", encoding="utf-8") as f:
        assert [r["tempat"] for r in csv.DictReader(f)] == ["Warung Uji"]
