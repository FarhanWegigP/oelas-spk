"""Grafik tambahan untuk LKTI. Angka dibaca dari CSV di folder ini, tidak ditulis tangan.

Keluaran:
- grafik_sebaran_label.png  (Gambar 2.1, dari sebaran_label_llm.csv)
Diagram alur (Gambar 3.1) dibuat terpisah sebagai SVG: grafik_alur_sistem.svg -> grafik_alur_sistem.png
- grafik_f1_per_kelas.png   (Gambar 4.3, dari f1_per_kelas_test_maps.csv)

Jalankan dari folder project/results:  python buat_grafik_laporan.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

DIR = Path(__file__).resolve().parent
LATAR = "#fbfbf9"
TINTA = "#1f2328"
ABU = "#5b6370"
WARNA_MODEL = {"Baseline": "#2a78d6", "Model A": "#e8693a", "Model B": "#1aae7a"}
WARNA_KELAS = {"none": "#c9cfd8", "positif": "#14875c", "negatif": "#d13a5a", "netral": "#8a94a6"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": "#c9cfd8",
    "axes.labelcolor": ABU, "xtick.color": ABU, "ytick.color": ABU,
    "figure.facecolor": LATAR, "axes.facecolor": LATAR,
})


def sebaran_label():
    df = pd.read_csv(DIR / "sebaran_label_llm.csv", index_col=0)
    df = df.loc[["none", "positif", "negatif", "netral"]]
    total = df.sum()
    fig, ax = plt.subplots(figsize=(10, 4.2))
    kiri = pd.Series(0, index=df.columns, dtype=float)
    for kelas in df.index:
        nilai = df.loc[kelas] / total * 100
        ax.barh(df.columns, nilai, left=kiri, color=WARNA_KELAS[kelas], label=kelas, height=0.62)
        for aspek in df.columns:
            if nilai[aspek] >= 6:
                ax.text(kiri[aspek] + nilai[aspek] / 2, aspek, f"{int(df.loc[kelas, aspek]):,}".replace(",", "."),
                        ha="center", va="center", fontsize=9,
                        color="white" if kelas in ("positif", "negatif", "netral") else TINTA)
        kiri += nilai
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("persen ulasan (angka di dalam batang = jumlah ulasan)")
    ax.set_title("Sebaran kelas per aspek pada data berlabel (n = 5.273)", loc="left", color=TINTA, fontsize=13)
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.22), frameon=False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(DIR / "grafik_sebaran_label.png", dpi=200)
    plt.close(fig)


def f1_per_kelas():
    df = pd.read_csv(DIR / "f1_per_kelas_test_maps.csv")
    rata = df.pivot_table(index="kelas", columns="model", values="f1", aggfunc="mean").loc[
        ["none", "positif", "negatif", "netral"]]
    fig, ax = plt.subplots(figsize=(10, 4.4))
    lebar = 0.26
    for i, model in enumerate(["Baseline", "Model A", "Model B"]):
        x = [k + (i - 1) * lebar for k in range(len(rata))]
        b = ax.bar(x, rata[model], width=lebar, color=WARNA_MODEL[model], label=model)
        ax.bar_label(b, labels=[f"{v:.2f}".replace(".", ",") for v in rata[model]], fontsize=9, padding=2)
    ax.set_xticks(range(len(rata)), rata.index)
    ax.set_ylim(0, 1)
    ax.set_ylabel("F1 (rata-rata 5 aspek)")
    ax.set_title("F1 per kelas pada data uji Google Maps", loc="left", color=TINTA, fontsize=13)
    ax.legend(ncol=3, loc="upper right", frameon=False)
    ax.grid(axis="y", color="#e2e5ea")
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(DIR / "grafik_f1_per_kelas.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    sebaran_label()
    f1_per_kelas()
    print("selesai")
