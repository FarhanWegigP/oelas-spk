"""predict_proba harus memberi label yang sama dengan predict, dan proba tiap aspek berjumlah 1."""

import pipeline   # noqa: F401  (menambahkan folder project/ ke sys.path)
from src.predict import predict, predict_proba
from src.skema_label import ASPEK, KELAS

TEKS = [
    "Makanannya enak tapi parkirnya susah sekali",
    "Pelayanan lama banget, kasirnya jutek",
    "Harganya murah dan porsinya banyak",
    "Toiletnya kotor dan bau, mushola sempit",
    "Tempatnya strategis dekat jalan raya, mudah dicari",
]


def test_label_sama_dan_proba_berjumlah_satu():
    label = predict(TEKS)
    proba = predict_proba(TEKS)
    assert len(proba) == len(TEKS)
    for lab, pr in zip(label, proba):
        assert list(pr) == ASPEK
        for a in ASPEK:
            assert pr[a]["label"] == lab[a]
            assert list(pr[a]["proba"]) == KELAS
            assert abs(sum(pr[a]["proba"].values()) - 1.0) < 1e-5
            # label = kelas dengan proba tertinggi
            assert max(pr[a]["proba"], key=pr[a]["proba"].get) == pr[a]["label"]
