"""Evaluasi Oelas SPK (lapis 2 dan 3 di spesifikasi) dari hasil analisis yang tersimpan.

Sumber: results/spk/<nama_tempat>.json, ditulis backend kalau SIMPAN_HASIL_EVAL=1 di project/.env
(berisi hasil analisis, isian pemilik, dan peringkat terakhir; tanpa identitas pengulas).
Keluaran: results/spk/ringkasan_evaluasi.csv, satu baris per tempat.

Kalau file belum punya peringkat (pemilik belum menilai), peringkat dihitung dengan nilai awal C5/C6
dari LLM dan preset PRESET_EVAL; kolom `sumber_penilaian` mencatat hal ini.

Jalankan dari project/web/backend:
    ..\\..\\.venv-web\\Scripts\\python evaluasi_spk.py
"""

import csv
import json
import sys
from pathlib import Path

import spk

FOLDER = Path(__file__).resolve().parents[2] / "results" / "spk"
FILE_KELUARAN = "ringkasan_evaluasi.csv"
PRESET_EVAL = "kejar_rating"   # sama dengan pilihan awal di web
PENANDA_KUTIPAN = "tidak ada kutipan yang cocok"   # teks catatan validasi di llm.validasi

KOLOM = [
    "tempat", "periode_bulan", "ulasan_lolos", "aspek_cukup_data", "sumber_penilaian", "jumlah_aksi",
    "aksi_lolos_llm", "aksi_dibuang_kutipan", "persen_lolos_validasi_kutipan",
    "spearman_S2", "spearman_S3", "spearman_S4", "spearman_S5", "spearman_baseline",
    "peringkat_1", "perturbasi_peringkat_1_sama", "perturbasi_jumlah_variasi", "peringkat_1_stabil",
    "irisan_3_besar_baseline", "rekomendasi_kuat", "model_llm",
]


def _bulat(x, n=3):
    return "" if x is None else round(x, n)


def peringkat_dari_file(data):
    """Peringkat tersimpan, atau dihitung dari nilai awal LLM + preset kalau belum ada."""
    if data.get("peringkat") and data["peringkat"].get("valid"):
        return data["peringkat"], "pemilik"
    hasil = data["hasil"]
    aksi = [{"id": a["id"], "aspek": a["aspek"], "c5": a["c5_awal"], "c6": a["c6_awal"]}
            for a in ((hasil.get("kandidat") or {}).get("isi") or {}).get("aksi", [])]
    kriteria = {a: k for a, k in hasil["kriteria"].items() if k["cukup_data"]}
    if len(aksi) < spk.MIN_AKSI:
        return None, "aksi_kurang"
    return spk.hitung_peringkat(kriteria, aksi, {"preset": PRESET_EVAL}), f"awal_{PRESET_EVAL}"


def baris_evaluasi(nama_file, data):
    hasil = data["hasil"]
    kandidat = hasil.get("kandidat") or {}
    isi = kandidat.get("isi") or {}
    lolos = len(isi.get("aksi", []))
    dibuang = sum(PENANDA_KUTIPAN in c for c in isi.get("catatan_validasi", []))
    p, sumber = peringkat_dari_file(data)
    baris = {
        "tempat": hasil["tempat"]["nama"] or nama_file,
        "periode_bulan": hasil.get("periode_bulan") or "semua",
        "ulasan_lolos": hasil["jumlah"]["lolos"],
        "aspek_cukup_data": sum(hasil["cukup_data"].values()),
        "sumber_penilaian": sumber,
        "aksi_lolos_llm": lolos,
        "aksi_dibuang_kutipan": dibuang,
        "persen_lolos_validasi_kutipan": _bulat(100 * lolos / (lolos + dibuang), 1) if lolos + dibuang else "",
        "model_llm": kandidat.get("model") or "",
    }
    if p is None:
        return baris
    rho = p["sensitivitas"]["spearman"]
    pert = p["sensitivitas"]["perturbasi"]
    baris.update({
        "jumlah_aksi": len(p["peringkat"]),
        **{f"spearman_{s}": _bulat(rho[s]) for s in ("S2", "S3", "S4", "S5")},
        "spearman_baseline": _bulat(p["baseline"]["spearman"]),
        "peringkat_1": p["peringkat"][0]["id"],
        "perturbasi_peringkat_1_sama": pert["jumlah_peringkat_1_sama"],
        "perturbasi_jumlah_variasi": pert["jumlah_variasi"],
        "peringkat_1_stabil": pert["jumlah_peringkat_1_sama"] == pert["jumlah_variasi"],
        "irisan_3_besar_baseline": p["baseline"]["jumlah_irisan_3_besar"],
        "rekomendasi_kuat": " ".join(p["rekomendasi_kuat"]),
    })
    return baris


def main(folder=FOLDER):
    folder = Path(folder)
    berkas = sorted(f for f in folder.glob("*.json"))
    if not berkas:
        print(f"Belum ada hasil di {folder}. Nyalakan SIMPAN_HASIL_EVAL=1 lalu jalankan analisis di web.")
        return []
    semua = []
    for f in berkas:
        try:
            semua.append(baris_evaluasi(f.stem, json.loads(f.read_text(encoding="utf-8"))))
        except (KeyError, TypeError, ValueError) as e:
            print(f"[lewati] {f.name}: {type(e).__name__}: {e}")
    with open(folder / FILE_KELUARAN, "w", encoding="utf-8", newline="") as out:
        tulis = csv.DictWriter(out, fieldnames=KOLOM, extrasaction="ignore")
        tulis.writeheader()
        tulis.writerows(semua)
    print(f"{len(semua)} tempat -> {folder / FILE_KELUARAN}")
    return semua


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else FOLDER)
