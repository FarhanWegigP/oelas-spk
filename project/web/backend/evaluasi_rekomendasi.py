"""Evaluasi sistem rekomendasi end-to-end pada semua tempat contoh (mode demo).

CATATAN Oelas SPK: skrip ini milik Oelas lama dan butuh endpoint /api/demo yang sudah dihapus di
branch `spk`. Jalankan dari branch `main` kalau angka Oelas lama perlu diulang. Evaluasi SPK:
evaluasi_spk.py.

Memanggil backend yang sedang berjalan (http://127.0.0.1:8000), menjalankan analisis untuk
setiap tempat contoh, lalu mencatat angka yang bisa dihitung dari keluaran sistem:
jumlah ulasan, aspek cukup data, aksi yang lolos validasi, aksi yang dibuang, kutipan, model LLM,
dan waktu proses. Hasil: project/results/web_evaluasi_rekomendasi.csv dan
project/results/web_contoh_rekomendasi.json (isi rencana aksi untuk dibaca/dikutip di laporan).

Jalankan dari project/web/backend:
    ..\\..\\.venv-web\\Scripts\\python evaluasi_rekomendasi.py
"""

import csv
import json
import time
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8000/api"
RESULTS = Path(__file__).resolve().parents[2] / "results"


def panggil(jalur, data=None):
    req = urllib.request.Request(
        f"{API}{jalur}",
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def main():
    tempat = panggil("/demo/tempat")["tempat"]
    baris, contoh = [], {}
    for t in tempat:
        nama = t["nama"]
        mulai = time.time()
        job = panggil("/demo", {"tempat": nama})["job_id"]
        while True:
            st = panggil(f"/job/{job}")
            if st["status"] in ("selesai", "gagal"):
                break
            time.sleep(2)
        detik = round(time.time() - mulai, 1)
        if st["status"] == "gagal":
            print(f"{nama}: GAGAL {st['error']}")
            baris.append({"tempat": nama, "status": "gagal", "detik": detik})
            continue

        h = st["hasil"]
        rek = h["rekomendasi"]
        isi = rek.get("isi") or {}
        aksi = isi.get("aksi", [])
        catatan = isi.get("catatan_validasi", [])
        aspek_cukup = [a for a, ok in h["cukup_data"].items() if ok]
        baris.append({
            "tempat": nama,
            "status": rek["status"],
            "model_llm": rek.get("model"),
            "ulasan_diambil": h["jumlah"]["diambil"],
            "ulasan_lolos": h["jumlah"]["lolos"],
            "rata2_rating": h["rating"]["rata2"],
            "aspek_cukup_data": len(aspek_cukup),
            "aspek_prioritas_dikirim": len(h["prioritas"]),
            "aksi_lolos": len(aksi),
            "aksi_dibuang_validasi": len(catatan),
            "kutipan_total": sum(len(a["dasar_ulasan"]) for a in aksi),
            "kekuatan": len(isi.get("kekuatan", [])),
            "urutan_aksi_sama_prioritas": [a["aspek"] for a in aksi]
            == [p["aspek"] for p in h["prioritas"] if p["aspek"] in {x["aspek"] for x in aksi}],
            "detik": detik,
        })
        contoh[nama] = {"prioritas": h["prioritas"], "rekomendasi": rek}
        print(f"{nama}: {rek['status']}, {len(aksi)} aksi, {len(catatan)} dibuang, {detik} s")

    with open(RESULTS / "web_evaluasi_rekomendasi.csv", "w", newline="", encoding="utf-8") as f:
        kolom = list(baris[0].keys()) if baris else []
        for b in baris:
            for k in b:
                if k not in kolom:
                    kolom.append(k)
        w = csv.DictWriter(f, fieldnames=kolom)
        w.writeheader()
        w.writerows(baris)
    (RESULTS / "web_contoh_rekomendasi.json").write_text(
        json.dumps(contoh, ensure_ascii=False, indent=1), encoding="utf-8")
    print("disimpan ke", RESULTS)


if __name__ == "__main__":
    main()
