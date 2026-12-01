"""Tabel dan grafik untuk laporan/artikel Oelas SPK, dihitung dari job analisis yang tersimpan.

Sumber: backend/tmp/jobs/<job_id>.json (hasil analisis) dan <job_id>.penilaian.json (isian pemilik
terakhir: C5/C6 per aksi dan bobot). Peringkat dihitung ulang dengan spk.py yang sama dengan web,
jadi angka di laporan berasal dari kode, bukan ditulis tangan.

Keluaran: results/spk/laporan/<job_id>_*.csv dan ringkasan.json, plus contoh_spesifikasi.json
(contoh Warung Kopi X dari spesifikasi, untuk verifikasi perhitungan).

Jalankan dari project/web/backend:
    ..\\..\\.venv-web\\Scripts\\python laporan_spk.py 20956f661a8e 9ca773268323
"""

import csv
import json
import sys
from pathlib import Path

import kriteria  # noqa: F401  (menambahkan folder project/ ke sys.path)
import spk
from src.skema_label import ASPEK

BACKEND = Path(__file__).resolve().parent
FOLDER_JOB = BACKEND / "tmp" / "jobs"
KELUAR = BACKEND.parents[1] / "results" / "spk" / "laporan"


def tulis_csv(nama, baris, kolom):
    KELUAR.mkdir(parents=True, exist_ok=True)
    with open(KELUAR / nama, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=kolom, extrasaction="ignore")
        w.writeheader()
        w.writerows(baris)


def r(x, n=4):
    return None if x is None else round(float(x), n)


def satu_job(job_id):
    job = json.loads((FOLDER_JOB / f"{job_id}.json").read_text(encoding="utf-8"))
    penilaian = json.loads((FOLDER_JOB / f"{job_id}.penilaian.json").read_text(encoding="utf-8"))
    h = job["hasil"]
    kandidat = h["kandidat"]["isi"]["aksi"]
    awal = {a["id"]: a for a in kandidat}

    # 1. kriteria per aspek
    baris = []
    for a in ASPEK:
        k = h["kriteria"][a]
        s = h["ringkasan"]["aspek"][a]
        baris.append({"aspek": a, "cukup_data": k["cukup_data"], "M": k["M"], "N": k["N"],
                      "M1": k["M1"], "N1": k["N1"], "M2": k["M2"], "N2": k["N2"],
                      "persen_positif": r(100 * s["positif"], 1), "persen_netral": r(100 * s["netral"], 1),
                      "persen_negatif": r(100 * s["negatif"], 1),
                      "C1": r(k["C1"]), "C2": k["C2"], "selisih_tren": r(k["selisih_tren"]), "C3": r(k["C3"]),
                      "R_plus": r(k["R_plus"], 3), "R_minus": r(k["R_minus"], 3), "C4": r(k["C4"]),
                      "penanda": " ".join(k["penanda"])})
    tulis_csv(f"{job_id}_kriteria.csv", baris, list(baris[0]))

    # 2. peringkat dengan isian pemilik terakhir
    aksi = [{"id": a["id"], "aspek": a["aspek"], "c5": a["c5"], "c6": a["c6"]} for a in penilaian["aksi"]]
    kriteria_aspek = {a: h["kriteria"][a] for a in ASPEK if h["kriteria"][a]["cukup_data"]}
    p = spk.hitung_peringkat(kriteria_aspek, aksi, penilaian["bobot"])
    sens = p["sensitivitas"]
    per_id = {a["id"]: a for a in penilaian["aksi"]}
    baris = []
    for q in p["peringkat"]:
        a = per_id[q["id"]]
        baris.append({"peringkat": q["peringkat"], "id": q["id"], "aspek": a["aspek"], "judul": a["judul"],
                      "c5_awal_llm": awal.get(q["id"], {}).get("c5_awal"), "c6_awal_llm": awal.get(q["id"], {}).get("c6_awal"),
                      "c5": a["c5"], "c6": a["c6"], "S": r(q["skor"]), "D_plus": r(q["D_plus"]), "D_min": r(q["D_min"]),
                      **{f"rank_{s}": sens["peringkat"][s][q["id"]] for s in spk.SKENARIO},
                      "rank_baseline": p["baseline"]["peringkat"][q["id"]],
                      "rekomendasi_kuat": q["id"] in p["rekomendasi_kuat"],
                      **{f"kontribusi_{c}": r(q["kontribusi"][c]) for c in spk.KRITERIA}})
    tulis_csv(f"{job_id}_peringkat.csv", baris, list(baris[0]))

    ringkasan = {
        "job_id": job_id,
        "tempat": h["tempat"], "periode_bulan": h["periode_bulan"],
        "scraping": h["scraping"], "jumlah": h["jumlah"], "rating": h["rating"], "rentang": h["rentang"],
        "aspek_cukup_data": [a for a in ASPEK if h["cukup_data"][a]],
        "llm": {"status": h["kandidat"]["status"], "model": h["kandidat"]["model"],
                "jumlah_aksi": len(kandidat), "catatan_validasi": h["kandidat"]["isi"]["catatan_validasi"],
                "jumlah_kekuatan": len(h["kandidat"]["isi"]["kekuatan"])},
        "isian_pemilik": {"bobot": penilaian["bobot"],
                          "c5c6_diubah": [a["id"] for a in penilaian["aksi"]
                                          if a["id"] in awal and (a["c5"], a["c6"]) != (awal[a["id"]]["c5_awal"], awal[a["id"]]["c6_awal"])],
                          "aksi_tambahan": [a["id"] for a in penilaian["aksi"] if a.get("tambahan")],
                          "dihapus": [i for i in awal if i not in per_id]},
        "bobot": {k: p["bobot"][k] for k in ("global", "lokal", "CR")},
        "bobot_ewm": sens["bobot"]["S5"],
        "spearman": sens["spearman"],
        "perturbasi": {k: sens["perturbasi"][k] for k in ("jumlah_variasi", "peringkat_1_s1", "jumlah_peringkat_1_sama")},
        "perturbasi_variasi": sens["perturbasi"]["variasi"],
        "rekomendasi_kuat": p["rekomendasi_kuat"],
        "kriteria_konstan": p["kriteria_konstan"],
        "baseline": {k: p["baseline"][k] for k in ("spearman", "irisan_3_besar", "paling_bergeser", "aspek_terpisah")},
        "waktu_tahap_detik": job["progres"].get("waktu_tahap"),
    }
    (KELUAR / f"{job_id}_ringkasan.json").write_text(json.dumps(ringkasan, ensure_ascii=False, indent=1), encoding="utf-8")
    return ringkasan


def rencana_terkait(induk_ids):
    """Job rencana rinci yang terkait dengan job analisis (field induk tidak disimpan ke file,
    jadi dicocokkan lewat id aksi teratas)."""
    keluar = []
    for f in sorted(FOLDER_JOB.glob("*.json")):
        if f.name.endswith(".penilaian.json"):
            continue
        j = json.loads(f.read_text(encoding="utf-8"))
        if j["jenis"] != "rencana" or not j.get("hasil"):
            continue
        hsl = j["hasil"]
        keluar.append({"job_id": f.stem, "status": hsl["status"], "model": hsl.get("model"),
                       "aksi_teratas": hsl.get("aksi_teratas"),
                       "jumlah_langkah": [len(x["langkah"]) for x in (hsl.get("isi") or {}).get("rencana", [])],
                       "lama_detik": (j["progres"].get("waktu_tahap") or {}).get("selesai")})
    (KELUAR / "rencana_rinci.json").write_text(json.dumps(keluar, ensure_ascii=False, indent=1), encoding="utf-8")
    return keluar


def contoh_spesifikasi():
    """Contoh Warung Kopi X (spesifikasi): verifikasi rumus, dengan dan tanpa aturan seri."""
    aspek = {"pelayanan": (80, 32, 0.10, 2.2), "fasilitas": (60, 21, 0.05, 0.9), "harga": (40, 8, -0.02, 1.2),
             "kualitas": (150, 15, 0.00, 2.7), "lokasi": (30, 9, 0.01, 0.5)}
    kriteria = {a: {"C1": N / M, "C2": N, "C3": (t + 1) / 2, "C4": c4, "N": N} for a, (M, N, t, c4) in aspek.items()}
    aksi = [{"id": f"A{i}", "aspek": a, "c5": c5, "c6": c6} for i, (a, c5, c6) in enumerate([
        ("pelayanan", 3, 2), ("pelayanan", 1, 2), ("fasilitas", 5, 4), ("fasilitas", 1, 1), ("harga", 2, 2),
        ("harga", 1, 1), ("kualitas", 2, 3), ("kualitas", 1, 1), ("lokasi", 2, 1), ("lokasi", 3, 2)], start=1)]
    keluar = {}
    for nama, tol in (("dengan_aturan_seri", spk.TOLERANSI_SERI), ("tanpa_aturan_seri", 0.0)):
        lama, spk.TOLERANSI_SERI = spk.TOLERANSI_SERI, tol
        try:
            p = spk.hitung_peringkat(kriteria, aksi, {"preset": "kejar_rating"})
        finally:
            spk.TOLERANSI_SERI = lama
        keluar[nama] = {"skor": {q["id"]: r(q["skor"], 3) for q in p["peringkat"]},
                        "spearman": {k: r(v, 3) for k, v in p["sensitivitas"]["spearman"].items()},
                        "spearman_baseline": r(p["baseline"]["spearman"], 3),
                        "peringkat_S2": p["sensitivitas"]["peringkat"]["S2"],
                        "perturbasi_sama": p["sensitivitas"]["perturbasi"]["jumlah_peringkat_1_sama"],
                        "rekomendasi_kuat": p["rekomendasi_kuat"]}
    keluar["bobot_preset"] = {n: [r(x, 3) for x in spk.hitung_bobot({"preset": n})["global"]] for n in spk.PRESET}
    keluar["CR_preset"] = r(spk.hitung_bobot({"preset": "kejar_rating"})["CR"], 4)
    keluar["bobot_ewm"] = [r(x, 3) for x in spk.ewm(spk.matriks_keputusan(kriteria, aksi))]
    (KELUAR / "contoh_spesifikasi.json").write_text(json.dumps(keluar, ensure_ascii=False, indent=1), encoding="utf-8")
    return keluar


if __name__ == "__main__":
    KELUAR.mkdir(parents=True, exist_ok=True)
    semua = [satu_job(j) for j in sys.argv[1:]]
    print(json.dumps({"kasus": [{k: s[k] for k in ("job_id", "periode_bulan", "spearman", "perturbasi", "rekomendasi_kuat")}
                                for s in semua],
                      "rencana": rencana_terkait([s["job_id"] for s in semua]),
                      "contoh": contoh_spesifikasi()}, ensure_ascii=False, indent=1)[:6000])
