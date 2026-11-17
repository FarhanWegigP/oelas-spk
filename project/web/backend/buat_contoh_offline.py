"""Simpan hasil analisis tempat contoh sebagai file statis untuk frontend (mode offline).

Dipakai saat frontend di-hosting terpisah (mis. Vercel) dan laptop/backend sedang mati:
frontend lalu menampilkan hasil yang sudah disiapkan ini, bukan hasil analisis langsung.

Syarat: backend sedang berjalan di http://127.0.0.1:8000.
Pakai:  python buat_contoh_offline.py
Hasil:  frontend/public/contoh/index.json, info-model.json, 0.json, 1.json, ...
"""

import json
import time
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8000/api"
OUT = Path(__file__).resolve().parents[1] / "frontend" / "public" / "contoh"


def minta(path, data=None):
    req = urllib.request.Request(
        API + path,
        data=None if data is None else json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def simpan(nama, isi):
    (OUT / nama).write_text(json.dumps(isi, ensure_ascii=False), encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    daftar = minta("/demo/tempat")
    simpan("info-model.json", minta("/info-model"))

    for i, tempat in enumerate(daftar["tempat"]):
        job_id = minta("/demo", {"tempat": tempat["nama"]})["job_id"]
        while True:
            job = minta(f"/job/{job_id}")
            if job["status"] in ("selesai", "gagal"):
                break
            time.sleep(2)
        if job["status"] == "gagal":
            raise SystemExit(f"Gagal untuk {tempat['nama']}: {job['error']}")
        rek = job["hasil"]["rekomendasi"]["status"]
        simpan(f"{i}.json", job["hasil"])
        print(f"{i}: {tempat['nama']} ({len(job['hasil']['ulasan'])} ulasan, rekomendasi={rek})")

    daftar["dibuat"] = time.strftime("%Y-%m-%d %H:%M")
    simpan("index.json", daftar)
    print("tersimpan di", OUT)


if __name__ == "__main__":
    main()
