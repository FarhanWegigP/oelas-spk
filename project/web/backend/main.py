"""Backend FastAPI "Dari Ulasan ke Aksi".

Jalankan dari folder project/web/backend:
    ..\\..\\.venv-web\\Scripts\\python -m uvicorn main:app --port 8000

Pola job + polling: POST membuat job, GET /api/job/{id} dipanggil berkala oleh frontend.
Job disimpan di memori dan dijalankan di thread latar, satu per satu.
"""

import csv
import json
import os
import subprocess
import sys
import tempfile
import threading
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal, Optional
from urllib.parse import urlparse

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

REM_ULASAN = 1000
REM_DETIK = 300
MAKS_JOB_TERSIMPAN = 50

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BACKEND_DIR.parents[1]
load_dotenv(PROJECT_DIR / ".env")   # isi .env tidak pernah dicetak

import demo        # noqa: E402
import llm         # noqa: E402
import pipeline    # noqa: E402
import scraper     # noqa: E402  (hanya fungsi Chrome; scraping tetap lewat subprocess)
from tanggal import umur_hari   # noqa: E402

JOBS = {}
kunci_jobs = threading.Lock()
kunci_kerja = threading.Lock()   # hanya satu job (scraping/inferensi) berjalan pada satu waktu


@asynccontextmanager
async def lifespan(app):
    pipeline.predict(["memuat model sekali saat startup"])   # model IndoBERT dimuat sekali
    print("[startup] model siap; kunci LLM tersedia:", llm.ada_kunci(), flush=True)
    yield


app = FastAPI(title="Dari Ulasan ke Aksi", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class PermintaanAnalisis(BaseModel):
    url: str
    periode_bulan: Optional[Literal[3, 6, 12]] = None   # None = semua ulasan (maks. 1.000 terbaru); 1 ditolak (422)


class PermintaanDemo(BaseModel):
    tempat: str


class UlasanTempel(BaseModel):
    teks: str = Field(default="", max_length=8000)
    rating: Optional[int] = Field(default=None, ge=1, le=5)
    tanggal: Optional[str] = Field(default=None, max_length=80)


class PermintaanTempel(BaseModel):
    """Ulasan yang disalin pengguna sendiri dari halaman Google Maps di browsernya."""
    nama_tempat: str = Field(min_length=1, max_length=200)
    periode_bulan: Optional[Literal[1, 3, 6, 12]] = None
    ulasan: list[UlasanTempel] = Field(min_length=1, max_length=REM_ULASAN)


# ---------- job ----------

def _buat_job():
    job_id = uuid.uuid4().hex[:12]
    with kunci_jobs:
        if len(JOBS) >= MAKS_JOB_TERSIMPAN:   # buang job selesai yang paling lama
            for lama in [k for k, j in JOBS.items() if j["status"] in ("selesai", "gagal")][:10]:
                del JOBS[lama]
        JOBS[job_id] = {"status": "antre", "progres": {}, "hasil": None, "error": None}
    return job_id


def _perbarui(job_id, status=None, **progres):
    with kunci_jobs:
        job = JOBS[job_id]
        if status:
            job["status"] = status
        job["progres"].update(progres)


def _selesaikan(job_id, hasil=None, error=None):
    with kunci_jobs:
        job = JOBS[job_id]
        job["hasil"], job["error"] = hasil, error
        job["status"] = "gagal" if error else "selesai"


def _proses(job_id, data, sumber, periode_bulan):
    """Bagian yang sama untuk demo dan scraping: pipeline -> LLM -> hasil."""
    lapor = lambda status, **progres: _perbarui(job_id, status, **progres)   # noqa: E731
    hasil = pipeline.analisis(data["ulasan"], periode_bulan=periode_bulan, lapor=lapor)
    hasil.update({
        "tempat": {"nama": data["nama_tempat"], "kategori": data.get("kategori")},
        "sumber": sumber,
        "periode_bulan": periode_bulan,
        "scraping": {"berhenti_karena": data.get("berhenti_karena"), "catatan": data.get("catatan")},
    })
    _perbarui(job_id, "rekomendasi")
    hasil["rekomendasi"] = llm.buat_rekomendasi(
        data["nama_tempat"], data.get("kategori"), periode_bulan, hasil)
    return hasil


def _kerja_demo(job_id, tempat):
    with kunci_kerja:
        try:
            _selesaikan(job_id, hasil=_proses(job_id, demo.ambil_ulasan(tempat), "demo", None))
        except Exception as e:
            print(f"[job {job_id}] gagal: {type(e).__name__}: {e}", flush=True)
            _selesaikan(job_id, error=f"Analisis gagal: {e}")


def _kerja_tempel(job_id, permintaan):
    """Ulasan hasil salin-tempel: filter periode memakai tanggal relatif yang ikut tersalin."""
    with kunci_kerja:
        try:
            periode = permintaan.periode_bulan
            ulasan, di_luar, bertanggal = [], 0, 0
            for u in permintaan.ulasan:
                umur = umur_hari(u.tanggal)
                bertanggal += umur is not None
                if periode and umur is not None and umur > periode * 30:
                    di_luar += 1
                    continue
                ulasan.append({"teks": u.teks, "rating": u.rating,
                               "tanggal_relatif": u.tanggal, "umur_hari": umur})
            if not ulasan:
                raise RuntimeError(f"Semua ulasan yang ditempel lebih lama dari {periode} bulan. "
                                   "Pilih periode yang lebih panjang.")
            catatan = []
            if periode and bertanggal == 0:
                catatan.append("Ulasan yang ditempel tidak punya tanggal, jadi filter periode tidak berlaku.")
                periode = None
            elif periode:
                if di_luar:
                    catatan.append(f"{di_luar} ulasan di luar {periode} bulan terakhir tidak dipakai.")
                catatan.append("Tanggal dari Google Maps bersifat relatif, jadi batas periode hanya perkiraan.")
            data = {"nama_tempat": permintaan.nama_tempat.strip(), "kategori": None, "ulasan": ulasan,
                    "berhenti_karena": "tempel", "catatan": " ".join(catatan)}
            _selesaikan(job_id, hasil=_proses(job_id, data, "tempel", periode))
        except Exception as e:
            print(f"[job {job_id}] gagal: {type(e).__name__}: {e}", flush=True)
            _selesaikan(job_id, error=str(e))


def _scrape(job_id, url, periode_bulan):
    """Jalankan scraper.py sebagai subprocess (menghindari masalah event loop Playwright di Windows)."""
    skrip = BACKEND_DIR / "scraper.py"
    if not skrip.exists():
        raise RuntimeError("Scraper belum tersedia. Silakan pakai tab Tempat contoh.")
    with tempfile.TemporaryDirectory() as folder:
        keluaran = Path(folder) / "ulasan.json"
        proses = subprocess.Popen(
            [sys.executable, "-u", str(skrip), url, "--periode", str(periode_bulan or 0),
             "--out", str(keluaran)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
            errors="replace", cwd=str(BACKEND_DIR))
        penjaga = threading.Timer(REM_DETIK + 120, proses.kill)   # jaga-jaga kalau scraper macet
        penjaga.start()
        pesan_akhir = ""
        try:
            for baris in proses.stdout:
                baris = baris.strip()
                if baris.startswith("PROGRES "):
                    try:
                        _perbarui(job_id, ulasan_terkumpul=int(baris.split()[1]))
                    except (IndexError, ValueError):
                        pass
                elif baris.startswith("TEMPAT "):
                    _perbarui(job_id, nama_tempat=baris[7:])
                elif baris.startswith("GAGAL "):
                    pesan_akhir = baris[6:]
            proses.wait()
        finally:
            penjaga.cancel()
        if proses.returncode != 0 or not keluaran.exists():
            raise RuntimeError(
                (pesan_akhir or "Scraping gagal atau terlalu lama.")
                + ("" if "coba lagi" in pesan_akhir.lower() else " Coba lagi beberapa saat lagi."))
        return json.loads(keluaran.read_text(encoding="utf-8"))


def _kerja_analisis(job_id, url, periode_bulan):
    with kunci_kerja:
        try:
            _perbarui(job_id, "scraping", ulasan_terkumpul=0)
            data = _scrape(job_id, url, periode_bulan)
            if not data["ulasan"]:
                raise RuntimeError(
                    f"Tidak ada ulasan berteks dalam {periode_bulan} bulan terakhir untuk tempat ini. "
                    "Coba periode yang lebih panjang." if periode_bulan else
                    "Tempat ini belum punya ulasan berteks.")
            _selesaikan(job_id, hasil=_proses(job_id, data, "scraping", periode_bulan))
        except Exception as e:
            print(f"[job {job_id}] gagal: {type(e).__name__}: {e}", flush=True)
            _selesaikan(job_id, error=str(e))


def _link_maps(url):
    """Hanya terima link Google Maps (termasuk link pendek)."""
    try:
        u = urlparse(url.strip())
    except ValueError:
        return False
    host = (u.hostname or "").lower()
    if u.scheme not in ("http", "https"):
        return False
    if host in ("maps.app.goo.gl", "g.co"):
        return True
    if host == "goo.gl":
        return u.path.startswith("/maps")
    if host.startswith("maps.google."):
        return True
    return (host == "google.com" or host.startswith("www.google.")) and u.path.startswith("/maps")


# ---------- endpoint ----------

@app.post("/api/analisis")
def mulai_analisis(permintaan: PermintaanAnalisis):
    if not _link_maps(permintaan.url):
        raise HTTPException(400, "Link harus berupa link Google Maps, misalnya "
                                 "https://maps.app.goo.gl/... atau https://www.google.com/maps/place/...")
    job_id = _buat_job()
    threading.Thread(target=_kerja_analisis, daemon=True,
                     args=(job_id, permintaan.url.strip(), permintaan.periode_bulan)).start()
    return {"job_id": job_id}


@app.post("/api/demo")
def mulai_demo(permintaan: PermintaanDemo):
    if permintaan.tempat not in {t["nama"] for t in demo.daftar_tempat()}:
        raise HTTPException(404, "Tempat contoh tidak ditemukan.")
    job_id = _buat_job()
    threading.Thread(target=_kerja_demo, args=(job_id, permintaan.tempat), daemon=True).start()
    return {"job_id": job_id}


@app.post("/api/tempel")
def mulai_tempel(permintaan: PermintaanTempel):
    job_id = _buat_job()
    threading.Thread(target=_kerja_tempel, args=(job_id, permintaan), daemon=True).start()
    return {"job_id": job_id}


@app.get("/api/job/{job_id}")
def lihat_job(job_id: str):
    with kunci_jobs:
        job = JOBS.get(job_id)
        if job is None:
            raise HTTPException(404, "Job tidak ditemukan (mungkin backend baru dinyalakan ulang).")
        return {"status": job["status"], "progres": dict(job["progres"]),
                "hasil": job["hasil"], "error": job["error"]}


@app.get("/api/demo/tempat")
def tempat_demo():
    return {"tempat": demo.daftar_tempat(), "catatan": demo.CATATAN}


def _baca_csv(nama):
    with open(PROJECT_DIR / "results" / nama, encoding="utf-8") as f:
        return list(csv.DictReader(f))


@app.get("/api/info-model")
def info_model():
    """Angka batasan model. Dibaca dari file hasil evaluasi, tidak ditulis tangan."""
    info = json.loads((PROJECT_DIR / "models" / "indobert_absa_best" / "info_model.json")
                      .read_text(encoding="utf-8"))
    seed = str(info["seed"])
    model = "Model A" if info["data_latih"] == "train_A" else "Model B"

    per_aspek, baseline = {}, None
    for b in _baca_csv("evaluasi_per_run_per_aspek.csv"):
        if b["data"] != "test_maps":
            continue
        if b["model"] == model and b["seed"] == seed and b["aspek"] != "rata-rata":
            per_aspek[b["aspek"]] = round(float(b["macro_f1"]), 3)
        if b["model"] == "Baseline" and b["aspek"] == "rata-rata":
            baseline = round(float(b["macro_f1"]), 3)

    per_domain = {b["domain"]: round(float(b["macro_f1"]), 3)
                  for b in _baca_csv("evaluasi_per_run_per_domain.csv")
                  if b["model"] == model and b["seed"] == seed}

    return {
        "model": "IndoBERT (indobenchmark/indobert-base-p1), 5 kepala klasifikasi",
        "run": info["run"],
        "max_len": info["max_len"],
        "macro_f1_test_maps": round(info["macro_f1_test_maps"], 3),
        "macro_f1_baseline": baseline,
        "macro_f1_laundry": round(info["macro_f1_test_laundry"], 3),
        "per_aspek": per_aspek,
        "per_domain": per_domain,
        "aspek_terlemah": min(per_aspek, key=per_aspek.get) if per_aspek else None,
        "aspek_terkuat": max(per_aspek, key=per_aspek.get) if per_aspek else None,
        "domain_latih": ["kuliner", "wisata", "kampus"],
        "catatan": [
            "Model dilatih dengan ulasan kuliner, wisata, dan kampus. Untuk jenis usaha lain hasilnya kurang bisa diandalkan.",
            "Ulasan dipotong di 128 token; ulasan yang sangat panjang hanya terbaca bagian awalnya.",
            "Kelas netral paling sulit dikenali model. Perhatikan terutama angka positif dan negatif.",
            "Tanggal ulasan dari Google Maps bersifat relatif (misalnya \"3 bulan lalu\"), jadi batas periode hanya perkiraan.",
        ],
    }


@app.get("/api/chrome")
def status_chrome():
    """Apakah scraping otomatis siap (Chrome ada dan sesi Google admin tersimpan).

    Login Google dilakukan admin di server lewat `python scraper.py --login`, bukan dari web.
    """
    return {"siap": scraper.cari_chrome() is not None and scraper.sudah_pernah_login()}


@app.get("/api/sehat")
def sehat():
    return {"ok": True, "llm": llm.ada_kunci()}
