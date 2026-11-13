"""Normalisasi teks ulasan (dipakai baseline TF-IDF)."""

import re


def normalisasi(teks):
    teks = str(teks).lower()
    teks = re.sub(r"http\S+|www\.\S+", " ", teks)   # buang URL
    teks = re.sub(r"[^a-z0-9\s]", " ", teks)        # buang tanda baca dan emoji
    teks = re.sub(r"(.)\1{2,}", r"\1", teks)        # "enaaaak" -> "enak"
    teks = re.sub(r"\s+", " ", teks).strip()
    return teks
