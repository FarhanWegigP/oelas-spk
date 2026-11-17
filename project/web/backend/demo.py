"""Mode demo: tempat contoh dari data yang sudah ada (D1 kuliner).

Data demo masuk ke pipeline yang sama persis dengan data hasil scraping.
File sumber tidak punya kolom tanggal, jadi filter periode tidak berlaku di mode demo.
Hanya kolom text, rating, place_name yang dibaca (tidak ada identitas pengulas).
"""

from functools import lru_cache
from pathlib import Path

import pandas as pd

FILE_DEMO = Path(__file__).resolve().parents[2] / "data" / "interim" / "d1_kuliner.csv"
KOLOM = ["text", "rating", "place_name"]
MIN_ULASAN_TEMPAT = 40
JUMLAH_TERBANYAK = 3      # tempat dengan ulasan terbanyak
JUMLAH_RATING_RENDAH = 3  # tempat dengan rata-rata rating terendah (lebih banyak keluhan)

CATATAN = ("Ini tempat contoh dengan ulasan yang sudah tersimpan. "
           "Ulasannya tidak bertanggal, jadi semua ulasan ikut dianalisis.")


@lru_cache(maxsize=1)
def _data():
    if not FILE_DEMO.exists():
        raise FileNotFoundError(f"File demo tidak ditemukan: {FILE_DEMO}")
    df = pd.read_csv(FILE_DEMO, usecols=KOLOM)
    return df.dropna(subset=["text", "place_name"])


@lru_cache(maxsize=1)
def daftar_tempat():
    """Pilih tempat contoh secara tetap (tidak acak): 3 dengan ulasan terbanyak
    + 3 dengan rata-rata rating terendah, semuanya punya >= 40 ulasan."""
    df = _data()
    per_tempat = df.groupby("place_name").agg(jumlah_ulasan=("text", "size"),
                                             rata2_rating=("rating", "mean"))
    cukup = per_tempat[per_tempat["jumlah_ulasan"] >= MIN_ULASAN_TEMPAT]
    terbanyak = cukup.sort_values("jumlah_ulasan", ascending=False).head(JUMLAH_TERBANYAK)
    sisa = cukup.drop(terbanyak.index)
    rendah = sisa.sort_values(["rata2_rating", "jumlah_ulasan"],
                              ascending=[True, False]).head(JUMLAH_RATING_RENDAH)
    pilihan = pd.concat([terbanyak, rendah])
    return [
        {"nama": nama, "kategori": "kuliner", "jumlah_ulasan": int(b.jumlah_ulasan),
         "rata2_rating": round(float(b.rata2_rating), 2)}
        for nama, b in pilihan.iterrows()
    ]


def ambil_ulasan(nama_tempat):
    """Ulasan satu tempat contoh, bentuknya sama dengan keluaran scraper."""
    if nama_tempat not in {t["nama"] for t in daftar_tempat()}:
        raise KeyError(nama_tempat)
    df = _data()
    baris = df[df["place_name"] == nama_tempat]
    ulasan = [
        {"teks": str(t), "rating": int(r) if pd.notna(r) else None,
         "tanggal_relatif": None, "umur_hari": None}
        for t, r in zip(baris["text"], baris["rating"])
    ]
    return {"nama_tempat": nama_tempat, "kategori": "kuliner", "ulasan": ulasan,
            "berhenti_karena": "demo", "catatan": CATATAN}
