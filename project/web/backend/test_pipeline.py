from pipeline import pilih_contoh_negatif

ASPEK_LAIN = {"kualitas": "none", "harga": "none", "fasilitas": "none", "lokasi": "none"}


def _data(baris):
    """baris: list (teks, rating, label_pelayanan)"""
    ulasan = [{"teks": t, "rating": r} for t, r, _ in baris]
    label = [{**ASPEK_LAIN, "pelayanan": lab} for _, _, lab in baris]
    return ulasan, label


def test_rating_rendah_didahulukan():
    ulasan, label = _data([
        ("enak tapi pelayanannya agak lama sedikit", 5, "negatif"),
        ("kasirnya jutek dan membentak pembeli tadi", 1, "negatif"),
        ("pelayan lupa pesanan kami dua kali", 2, "negatif"),
    ])
    assert pilih_contoh_negatif(ulasan, label, "pelayanan", k=2) == [
        "kasirnya jutek dan membentak pembeli tadi", "pelayan lupa pesanan kami dua kali"]


def test_hanya_negatif_dan_buang_yang_terlalu_pendek():
    ulasan, label = _data([
        ("pelayanan kurang", 1, "negatif"),
        ("pelayanannya ramah sekali dan cepat", 5, "positif"),
        ("nunggu pesanan hampir satu jam lamanya", 3, "negatif"),
    ])
    assert pilih_contoh_negatif(ulasan, label, "pelayanan") == ["nunggu pesanan hampir satu jam lamanya"]


def test_semua_pendek_tetap_dipakai():
    ulasan, label = _data([("pelayanan kurang", 1, "negatif")])
    assert pilih_contoh_negatif(ulasan, label, "pelayanan") == ["pelayanan kurang"]


def test_kembar_dilewati_kalau_ada_alternatif():
    ulasan, label = _data([
        ("nunggu pesanan satu jam lebih lama sekali", 1, "negatif"),
        ("nunggu pesanan satu jam lebih lama sekali kecewa", 1, "negatif"),
        ("kasirnya jutek waktu ditanya soal menu", 2, "negatif"),
    ])
    hasil = pilih_contoh_negatif(ulasan, label, "pelayanan", k=2)
    assert hasil == ["nunggu pesanan satu jam lebih lama sekali kecewa", "kasirnya jutek waktu ditanya soal menu"]


def test_kembar_tetap_mengisi_slot_sisa():
    ulasan, label = _data([
        ("nunggu pesanan satu jam lebih lama sekali", 1, "negatif"),
        ("nunggu pesanan satu jam lebih lama sekali kecewa", 1, "negatif"),
    ])
    assert len(pilih_contoh_negatif(ulasan, label, "pelayanan", k=5)) == 2
