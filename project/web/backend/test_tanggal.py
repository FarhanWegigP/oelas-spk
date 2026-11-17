"""Unit test tanggal.py. Jalankan: python -m pytest web/backend/test_tanggal.py"""

import pytest

from tanggal import masuk_periode, umur_hari


@pytest.mark.parametrize("teks, harapan", [
    ("baru saja", 0),
    ("5 jam lalu", 0),
    ("30 menit lalu", 0),
    ("sehari lalu", 1),
    ("kemarin", 1),
    ("3 hari lalu", 3),
    ("seminggu lalu", 7),
    ("2 minggu lalu", 14),
    ("sebulan lalu", 30),
    ("3 bulan lalu", 90),
    ("setahun lalu", 365),
    ("2 tahun lalu", 730),
    ("Diedit 2 bulan lalu", 60),
    ("just now", 0),
    ("an hour ago", 0),
    ("a day ago", 1),
    ("4 days ago", 4),
    ("a week ago", 7),
    ("3 weeks ago", 21),
    ("a month ago", 30),
    ("11 months ago", 330),
    ("a year ago", 365),
    ("Edited 2 years ago", 730),
])
def test_umur_hari(teks, harapan):
    assert umur_hari(teks) == harapan


@pytest.mark.parametrize("teks", ["", None, "tidak jelas", "lalu"])
def test_tidak_dikenali(teks):
    assert umur_hari(teks) is None


def test_masuk_periode():
    assert masuk_periode(30, 1)
    assert not masuk_periode(60, 1)
    assert masuk_periode(90, 3)
    assert not masuk_periode(365, 6)
    assert masuk_periode(360, 12)
    assert not masuk_periode(None, 12)
