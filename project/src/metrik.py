"""Metrik evaluasi ABSA. Dipakai notebook 04, 05, dan 06 supaya semua model dihitung dengan cara yang sama."""

import pandas as pd
from sklearn.metrics import f1_score

from src.skema_label import ASPEK, KELAS


def metrik_per_aspek(y_true, y_pred):
    """y_true dan y_pred: DataFrame dengan kolom ASPEK, urutan baris sama.

    Hasil: tabel satu baris per aspek + baris "rata-rata".
    - macro_f1         : macro-F1 atas kelas yang ada di label asli (kelas yang tidak muncul
                         sama sekali di data uji tidak ikut dirata-rata, supaya tidak jadi nol palsu)
    - f1_deteksi       : F1 untuk "aspek disebut" (bukan none) vs none
    - akurasi_sentimen : akurasi pada ulasan yang label aslinya bukan none
    """
    baris = []
    for a in ASPEK:
        asli = y_true[a].to_numpy()
        pred = y_pred[a].to_numpy()
        kelas_ada = [k for k in KELAS if (asli == k).any()]
        disebut = asli != "none"
        baris.append({
            "aspek": a,
            "macro_f1": f1_score(asli, pred, labels=kelas_ada, average="macro", zero_division=0),
            "f1_deteksi": f1_score(disebut, pred != "none", zero_division=0),
            "akurasi_sentimen": (pred[disebut] == asli[disebut]).mean() if disebut.any() else float("nan"),
            "jumlah_disebut": int(disebut.sum()),
            "jumlah_kelas": len(kelas_ada),
        })
    tabel = pd.DataFrame(baris)
    rata = {"aspek": "rata-rata"}
    for kolom in ["macro_f1", "f1_deteksi", "akurasi_sentimen"]:
        rata[kolom] = tabel[kolom].mean()
    return pd.concat([tabel, pd.DataFrame([rata])], ignore_index=True)


def macro_f1_keseluruhan(y_true, y_pred):
    """Metrik utama: rata-rata macro-F1 dari 5 aspek."""
    tabel = metrik_per_aspek(y_true, y_pred)
    return float(tabel.loc[tabel["aspek"] == "rata-rata", "macro_f1"].iloc[0])


def metrik_per_domain(data, y_pred):
    """data: DataFrame berisi kolom domain + ASPEK (label asli). y_pred: DataFrame prediksi, urutan baris sama."""
    y_pred = y_pred.set_axis(data.index)
    baris = []
    for domain, isi in data.groupby("domain"):
        tabel = metrik_per_aspek(isi[ASPEK], y_pred.loc[isi.index])
        satu = {"domain": domain, "jumlah_ulasan": len(isi)}
        for _, r in tabel.iterrows():
            nama = "macro_f1" if r["aspek"] == "rata-rata" else "f1_" + r["aspek"]
            satu[nama] = r["macro_f1"]
        baris.append(satu)
    return pd.DataFrame(baris)
