"""Diagram alur versi potret (lebar 14 cm, teks ~8 pt). Gaya C flowchartmaker, font Cambria.
Pakai: buat_alur_potret.py OUT.svg"""
import sys

W, H = 740, 300
NW, NH, GAP, X0 = 104, 70, 14, 40
FONT = "Cambria, Times New Roman, Liberation Serif, serif"


def cx(i):
    return X0 + i * (NW + GAP) + NW / 2


def node(i, y, utama, sub, gaya=""):
    x = X0 + i * (NW + GAP)
    if gaya == "aksen":
        rect = f'<rect x="{x}" y="{y}" width="{NW}" height="{NH}" rx="6" fill="#DCE8FB" stroke="#2F5DA8" stroke-width="1.6"/>'
    elif gaya == "putus":
        rect = f'<rect x="{x}" y="{y}" width="{NW}" height="{NH}" rx="6" fill="#FFFFFF" stroke="#3D4652" stroke-dasharray="4 3"/>'
    else:
        rect = f'<rect x="{x}" y="{y}" width="{NW}" height="{NH}" rx="6" fill="#FFFFFF" stroke="#3D4652"/>'
    tinggi = len(utama) * 17 + 15
    yy = y + NH / 2 - tinggi / 2 + 13
    tebal = ' font-weight="700"' if gaya == "aksen" else ""
    teks = []
    for baris in utama:
        teks.append(f'<text x="{cx(i)}" y="{yy:.1f}" font-size="15"{tebal}>{baris}</text>')
        yy += 17
    warna = "#2F5DA8" if gaya == "aksen" else "#5B616B"
    teks.append(f'<text x="{cx(i)}" y="{yy + 1:.1f}" font-size="12.5" fill="{warna}"{tebal}>{sub}</text>')
    return rect + "".join(teks)


def panah_baris(y_mid, n):
    out = []
    for i in range(n - 1):
        x1 = X0 + i * (NW + GAP) + NW
        out.append(f'<path d="M{x1},{y_mid} H{x1 + GAP - 1}"/>')
    return "".join(out)


Y1, Y2 = 42, 202  # atas node tiap lapis
atas = [
    (["Gabung dan", "bersihkan data"], "64.685 ulasan", ""),
    (["Ambil sampel"], "5.273 ulasan", ""),
    (["Label dengan", "LLM"], "5 aspek, 4 kelas", ""),
    (["Validasi oleh", "3 penulis"], "150 ulasan", ""),
    (["Bagi per", "tempat"], "70:15:15", ""),
    (["Latih dan uji"], "Baseline, A, B", ""),
]
bawah = [
    (["Ambil ulasan"], "link Google Maps", ""),
    (["Label per", "aspek"], "IndoBERT", "putus"),
    (["Hitung", "prioritas"], "kode", ""),
    (["Susun rencana", "aksi"], "LLM", ""),
    (["Periksa", "kutipan dan", "angka"], "kode", "aksen"),
    (["Tampilkan", "dashboard"], "web Oelas", ""),
]


def wadah(i0, n, y, judul, isi, garis):
    x = X0 + i0 * (NW + GAP) - 8
    w = n * NW + (n - 1) * GAP + 16
    return (f'<rect x="{x}" y="{y}" width="{w}" height="110" rx="8" fill="{isi}" stroke="{garis}"/>'
            f'<text x="{x + w / 2}" y="{y + 16}" font-size="13" font-weight="700">{judul}</text>')


bagian = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
    'aria-label="Model ABSA dilatih dari data Kaggle yang dilabeli LLM dan divalidasi penulis, lalu model terbaik '
    'dipakai web Oelas untuk menyusun rencana aksi yang diperiksa terhadap data." '
    f'font-family="{FONT}" fill="#1F2328" text-anchor="middle">',
    '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
    '<path d="M0,0 L10,5 L0,10 z" fill="#1F2328"/></marker></defs>',
    f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
    '<g font-weight="700" font-size="13.5">'
    f'<text transform="translate(18,{Y1 + NH / 2}) rotate(-90)" dy="0.35em">Penelitian model</text>'
    f'<text transform="translate(18,{Y2 + NH / 2}) rotate(-90)" dy="0.35em">Sistem Oelas</text></g>',
    f'<line x1="34" y1="160" x2="{W - 4}" y2="160" stroke="#1F2328" stroke-width="1.4" stroke-dasharray="7 5"/>',
    wadah(2, 2, 16, "Pelabelan", "#FBF3E4", "#C9B48A"),
    wadah(2, 3, 176, "Rekomendasi", "#F1EDFA", "#B5A8D6"),
]
bagian += [node(i, Y1, *n) for i, n in enumerate(atas)]
bagian += [node(i, Y2, *n) for i, n in enumerate(bawah)]
bagian.append('<g stroke="#1F2328" stroke-width="1.3" fill="none" marker-end="url(#a)">'
              + panah_baris(Y1 + NH / 2, 6) + panah_baris(Y2 + NH / 2, 6) + '</g>')
# model terbaik dipakai ulang: dari bawah "Latih dan uji" ke atas "Label per aspek"
bagian.append(f'<path d="M{cx(5)},{Y1 + NH} V140 H{cx(1)} V{Y2 - 2}" fill="none" stroke="#1F2328" '
              'stroke-width="1.3" stroke-dasharray="4 3" marker-end="url(#a)"/>')
bagian.append(f'<text x="{(cx(1) + cx(5)) / 2}" y="153" font-size="12.5" font-style="italic">model terbaik dipakai ulang</text>')
bagian.append("</svg>")
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(bagian))
print("ok", sys.argv[1])
