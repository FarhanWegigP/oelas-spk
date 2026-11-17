"""Fungsi untuk web: prediksi label ulasan dan ringkasan per tempat. Jalan di CPU.

Contoh:
    from src.predict import predict, ringkas_per_tempat
    label = predict(["Makanannya enak tapi parkirnya susah"])
    ringkasan = ringkas_per_tempat(daftar_teks, predict(daftar_teks))
"""

import os

from src.model_absa import muat_model, prediksi, prediksi_proba
from src.skema_label import ASPEK

FOLDER_MODEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "models", "indobert_absa_best")
MAX_LEN = 128   # sama dengan saat training

_model = None
_tokenizer = None


def predict(texts, folder=FOLDER_MODEL):
    """texts: list teks ulasan. Hasil: list dict, contoh
    {"kualitas": "positif", "harga": "negatif", "pelayanan": "none", "fasilitas": "none", "lokasi": "negatif"}
    """
    global _model, _tokenizer
    if _model is None:   # model dimuat sekali saja
        _model, _tokenizer = muat_model(folder, device="cpu")
    hasil = prediksi(_model, _tokenizer, list(texts), max_len=MAX_LEN)
    return [dict(zip(ASPEK, baris)) for baris in hasil]


def predict_proba(texts, folder=FOLDER_MODEL):
    """Seperti predict(), plus probabilitas softmax per aspek. Hasil: list dict, contoh
    {"kualitas": {"label": "positif", "proba": {"none": 0.01, "positif": 0.95, ...}}, ...}
    Label sama dengan predict() (argmax).
    """
    global _model, _tokenizer
    if _model is None:   # model dimuat sekali saja, dipakai bersama predict()
        _model, _tokenizer = muat_model(folder, device="cpu")
    return prediksi_proba(_model, _tokenizer, list(texts), max_len=MAX_LEN)


def ringkas_per_tempat(texts, labels, maks_contoh=3):
    """Ringkasan satu tempat dari teks ulasan dan label hasil predict().

    Per aspek: jumlah ulasan yang menyebut aspek itu, proporsi positif/negatif/netral
    (dihitung dari ulasan yang menyebut aspek itu), dan contoh ulasan negatif.
    """
    ringkasan = {"jumlah_ulasan": len(texts), "aspek": {}}
    for a in ASPEK:
        nilai = [label[a] for label in labels]
        disebut = sum(1 for n in nilai if n != "none")
        satu = {"disebut": disebut}
        for kelas in ["positif", "negatif", "netral"]:
            satu[kelas] = round(nilai.count(kelas) / disebut, 3) if disebut > 0 else 0.0
        satu["contoh_negatif"] = [t for t, n in zip(texts, nilai) if n == "negatif"][:maks_contoh]
        ringkasan["aspek"][a] = satu
    return ringkasan
