"""Ubah tanggal relatif Google Maps ("3 minggu lalu", "a week ago") menjadi perkiraan umur (hari).

Google Maps hanya menampilkan tanggal relatif, jadi hasilnya perkiraan:
hari = 1, minggu = 7, bulan = 30, tahun = 365. "se-" / "a" / "an" = 1.
Satuan di bawah satu hari (detik, menit, jam, "baru saja") dihitung 0 hari.
"""

import re

HARI_PER_SATUAN = {
    # Indonesia
    "detik": 0, "menit": 0, "jam": 0, "hari": 1, "minggu": 7, "bulan": 30, "tahun": 365,
    # Inggris
    "second": 0, "minute": 0, "hour": 0, "day": 1, "week": 7, "month": 30, "year": 365,
}
KATA_SATU = {"a", "an", "one", "satu"}
SEKARANG = ("baru saja", "just now", "now", "hari ini", "today")
KEMARIN = ("kemarin", "yesterday")

_POLA = re.compile(
    r"(?:(\d+)|(a|an|one|satu))?\s*(se)?"
    r"(detik|menit|jam|hari|minggu|bulan|tahun|second|minute|hour|day|week|month|year)s?\b")


def umur_hari(teks):
    """Perkiraan umur ulasan dalam hari. None kalau teks tidak dikenali."""
    if not teks:
        return None
    t = str(teks).lower().strip()
    # buang awalan seperti "Diedit 2 bulan lalu" / "Edited a week ago"
    t = re.sub(r"^(diedit|edited)\s+", "", t)
    if any(k in t for k in SEKARANG):
        return 0
    if any(k in t for k in KEMARIN):
        return 1
    cocok = _POLA.search(t)
    if not cocok:
        return None
    angka, kata_satu, se, satuan = cocok.groups()
    if angka:
        jumlah = int(angka)
    elif kata_satu or se:
        jumlah = 1
    else:
        return None   # ada satuan tapi tanpa jumlah, tidak dikenali
    return jumlah * HARI_PER_SATUAN[satuan]


def masuk_periode(umur, periode_bulan):
    """Ulasan masuk periode kalau umur_hari <= periode x 30."""
    return umur is not None and umur <= periode_bulan * 30
