"""Backend FastAPI Oelas SPK.

Jalankan dari folder project/web/backend:
    ..\\..\\.venv-web\\Scripts\\python -m uvicorn main:app --port 8000

Tiga panggilan untuk satu analisis:
  A. POST /api/analisis  -> job latar: scraping, saring, label, C1-C4, kandidat aksi
                            -> status "menunggu_penilaian"
  B. POST /api/peringkat -> sinkron (< 1 detik): AHP, TOPSIS, sensitivitas, baseline;
                            dipanggil ulang setiap pemilik mengubah C5/C6 atau bobot
  C. POST /api/rencana   -> job latar: rencana rinci 3 aksi teratas
Job disimpan di memori; job latar dijalankan satu per satu (kunci_kerja).
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal, Optional
from urllib.parse import urlparse

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, StrictInt

REM_ULASAN = 1000
REM_DETIK = 300
MAKS_JOB_TERSIMPAN = 50
MAKS_AKSI_TAMBAHAN = 10        # batas aksi buatan pemilik per permintaan
MAKS_AKSI_RENCANA = 3          # rencana rinci hanya untuk 3 aksi teratas

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BACKEND_DIR.parents[1]
load_dotenv(PROJECT_DIR / ".env")   # isi .env tidak pernah dicetak

import llm         # noqa: E402
import pipeline    # noqa: E402
import scraper     # noqa: E402  (hanya fungsi Chrome; scraping tetap lewat subprocess)
import spk         # noqa: E402

ASPEK = pipeline.ASPEK
STATUS_AKHIR = ("selesai", "gagal", "menunggu_penilaian")

# SIMPAN_HASIL_EVAL=1 di project/.env -> hasil analisis + peringkat terakhir disimpan ke
# results/spk/<nama_tempat>.json untuk evaluasi_spk.py (tanpa identitas pengulas).
FOLDER_EVAL = PROJECT_DIR / "results" / "spk"

# Job yang sudah selesai disimpan sebagai file JSON supaya hasil tetap bisa dibuka setelah backend
# dinyalakan ulang (tanpa database). backend/tmp/ tidak di-commit. Isinya tanpa identitas pengulas.
FOLDER_JOB = BACKEND_DIR / "tmp" / "jobs"
SIMPAN_JOB_HARI = 30                          # file job lebih tua dari ini dibuang saat startup
POLA_JOB_ID = re.compile(r"^[0-9a-f]{12}$")   # id dari uuid4().hex[:12]; mencegah path aneh

JOBS = {}
kunci_jobs = threading.Lock()
kunci_kerja = threading.Lock()   # hanya satu job latar (scraping/inferensi/rencana) pada satu waktu


@asynccontextmanager
async def lifespan(app):
    _bersihkan_job_lama()
    pipeline.predict(["memuat model sekali saat startup"])   # model IndoBERT dimuat sekali
    print("[startup] model siap; kunci LLM tersedia:", llm.ada_kunci(), flush=True)
    yield


app = FastAPI(title="Oelas SPK", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ---------- model permintaan ----------

class PermintaanAnalisis(BaseModel):
    url: str
    periode_bulan: Optional[Literal[3, 6, 12]] = None   # None = semua ulasan (maks. 1.000 terbaru); 1 ditolak (422)


NilaiC = StrictInt   # C5/C6: bilangan bulat 1-5; selain itu 422


class AksiNilai(BaseModel):
    id: str = Field(min_length=1, max_length=10)
    c5: NilaiC = Field(ge=1, le=5)
    c6: NilaiC = Field(ge=1, le=5)


class AksiTambahan(BaseModel):
    judul: str = Field(min_length=1, max_length=120)
    aspek: Literal["kualitas", "harga", "pelayanan", "fasilitas", "lokasi"]
    c5: NilaiC = Field(ge=1, le=5)
    c6: NilaiC = Field(ge=1, le=5)


class PermintaanPeringkat(BaseModel):
    job_id: str
    aksi: list[AksiNilai] = Field(default_factory=list, max_length=20)
    aksi_tambahan: list[AksiTambahan] = Field(default_factory=list, max_length=MAKS_AKSI_TAMBAHAN)
    dihapus: list[str] = Field(default_factory=list, max_length=20)
    bobot: dict


class PermintaanRencana(BaseModel):
    job_id: str
    aksi_teratas: list[str] = Field(min_length=1, max_length=MAKS_AKSI_RENCANA)


# ---------- job ----------

def _buat_job(jenis, **tambahan):
    job_id = uuid.uuid4().hex[:12]
    with kunci_jobs:
        if len(JOBS) >= MAKS_JOB_TERSIMPAN:   # buang job selesai yang paling lama
            for lama in [k for k, j in JOBS.items() if j["status"] in STATUS_AKHIR][:10]:
                del JOBS[lama]
        JOBS[job_id] = {"jenis": jenis, "status": "antre", "progres": {}, "hasil": None, "error": None,
                        "mulai": time.time(), **tambahan}
    return job_id


def _perbarui(job_id, status=None, **progres):
    with kunci_jobs:
        job = JOBS[job_id]
        if status:
            if status != job["status"]:
                # catat waktu mulai tiap tahap (detik sejak job dibuat), untuk laporan lama tiap tahap
                job["progres"].setdefault("waktu_tahap", {})[status] = round(time.time() - job["mulai"], 1)
            job["status"] = status
        job["progres"].update(progres)


def _selesaikan(job_id, hasil=None, error=None, status="selesai"):
    with kunci_jobs:
        job = JOBS[job_id]
        job["hasil"], job["error"] = hasil, error
        job["status"] = "gagal" if error else status
        job["progres"].setdefault("waktu_tahap", {})[job["status"]] = round(time.time() - job["mulai"], 1)
    _simpan_job(job_id)


# ---------- simpan job ke file ----------

KUNCI_SIMPAN = ("jenis", "status", "progres", "hasil", "error", "mulai", "induk")


def _file_job(job_id, akhiran=""):
    return FOLDER_JOB / f"{job_id}{akhiran}.json"


def _tulis_json(path, data):
    """Tulis ke file sementara dulu lalu ganti nama, supaya file tidak setengah jadi kalau terputus."""
    path.parent.mkdir(parents=True, exist_ok=True)
    sementara = path.with_suffix(".tmp")
    sementara.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    os.replace(sementara, path)


def _simpan_job(job_id):
    """Simpan job yang sudah selesai (status akhir). Gagal menyimpan tidak membuat job gagal."""
    try:
        with kunci_jobs:
            job = JOBS[job_id]
            if job["status"] not in STATUS_AKHIR:
                return
            data = {k: job.get(k) for k in KUNCI_SIMPAN}
        _tulis_json(_file_job(job_id), data)
    except Exception as e:
        print(f"[job {job_id}] gagal disimpan ke file: {type(e).__name__}: {e}", flush=True)


def _simpan_penilaian(job_id, penilaian):
    """Isian pemilik terakhir disimpan terpisah (kecil), dipakai /api/rencana setelah restart."""
    try:
        _tulis_json(_file_job(job_id, ".penilaian"), penilaian)
    except Exception as e:
        print(f"[job {job_id}] isian gagal disimpan: {type(e).__name__}: {e}", flush=True)


def _ambil_job(job_id):
    """Job dari memori; kalau tidak ada (mis. backend baru dinyalakan ulang), baca dari file."""
    if not POLA_JOB_ID.match(job_id):
        return None
    with kunci_jobs:
        if job_id in JOBS:
            return JOBS[job_id]
    try:
        job = json.loads(_file_job(job_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    try:
        job["penilaian_terakhir"] = json.loads(_file_job(job_id, ".penilaian").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    with kunci_jobs:
        return JOBS.setdefault(job_id, job)


def _bersihkan_job_lama():
    batas = time.time() - SIMPAN_JOB_HARI * 86400
    for f in FOLDER_JOB.glob("*.json") if FOLDER_JOB.exists() else []:
        try:
            if f.stat().st_mtime < batas:
                f.unlink()
        except OSError:
            pass


def _scrape(job_id, url, periode_bulan):
    """Jalankan scraper.py sebagai subprocess (menghindari masalah event loop Playwright di Windows)."""
    skrip = BACKEND_DIR / "scraper.py"
    if not skrip.exists():
        raise RuntimeError("Scraper belum tersedia.")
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


def proses_ulasan(data, periode_bulan, lapor):
    """Tahap A setelah scraping: pipeline -> kandidat aksi LLM. Dipakai juga oleh skrip evaluasi."""
    hasil = pipeline.analisis(data["ulasan"], periode_bulan=periode_bulan, lapor=lapor)
    hasil.update({
        "tempat": {"nama": data["nama_tempat"], "kategori": data.get("kategori")},
        "sumber": "scraping",
        "periode_bulan": periode_bulan,
        "scraping": {"berhenti_karena": data.get("berhenti_karena"), "catatan": data.get("catatan")},
    })
    lapor("menyusun_aksi")
    hasil["kandidat"] = llm.buat_kandidat_aksi(data["nama_tempat"], data.get("kategori"), periode_bulan, hasil)
    return hasil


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
            lapor = lambda status, **progres: _perbarui(job_id, status, **progres)   # noqa: E731
            hasil = proses_ulasan(data, periode_bulan, lapor)
            _selesaikan(job_id, hasil=hasil, status="menunggu_penilaian")
            _simpan_eval(job_id)
        except Exception as e:
            print(f"[job {job_id}] gagal: {type(e).__name__}: {e}", flush=True)
            _selesaikan(job_id, error=str(e))


def _kerja_rencana(job_id, nama, kategori, aksi_teratas):
    with kunci_kerja:
        try:
            _perbarui(job_id, "merinci")
            hasil = llm.buat_rencana_rinci(nama, kategori, aksi_teratas)
            hasil["aksi_teratas"] = [a["id"] for a in aksi_teratas]
            _selesaikan(job_id, hasil=hasil)
        except Exception as e:
            print(f"[job {job_id}] gagal: {type(e).__name__}: {e}", flush=True)
            _selesaikan(job_id, error=f"Rencana rinci gagal: {e}")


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


# ---------- simpan untuk evaluasi ----------

def _nama_file(nama):
    return re.sub(r"[^a-z0-9]+", "_", str(nama).lower()).strip("_")[:60] or "tempat"


def _simpan_eval(job_id):
    """Kalau SIMPAN_HASIL_EVAL=1: simpan hasil analisis (+ peringkat terakhir) ke results/spk/."""
    if os.getenv("SIMPAN_HASIL_EVAL") != "1":
        return
    try:
        with kunci_jobs:
            job = JOBS[job_id]
            data = {"hasil": job["hasil"], "peringkat": job.get("peringkat_terakhir"),
                    "penilaian": job.get("penilaian_terakhir"), "waktu_tahap": job["progres"].get("waktu_tahap")}
        FOLDER_EVAL.mkdir(parents=True, exist_ok=True)
        nama = _nama_file(data["hasil"]["tempat"]["nama"])
        (FOLDER_EVAL / f"{nama}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1),
                                                  encoding="utf-8")
    except Exception as e:   # menyimpan evaluasi tidak boleh membuat analisis gagal
        print(f"[eval] gagal menyimpan: {type(e).__name__}: {e}", flush=True)


# ---------- endpoint ----------

@app.post("/api/analisis")
def mulai_analisis(permintaan: PermintaanAnalisis):
    if not _link_maps(permintaan.url):
        raise HTTPException(400, "Link harus berupa link Google Maps, misalnya "
                                 "https://maps.app.goo.gl/... atau https://www.google.com/maps/place/...")
    job_id = _buat_job("analisis")
    threading.Thread(target=_kerja_analisis, daemon=True,
                     args=(job_id, permintaan.url.strip(), permintaan.periode_bulan)).start()
    return {"job_id": job_id}


@app.get("/api/job/{job_id}")
def lihat_job(job_id: str):
    job = _ambil_job(job_id)
    if job is None:
        raise HTTPException(404, "Hasil analisis tidak ditemukan atau sudah dihapus. Silakan analisis ulang.")
    with kunci_jobs:
        return {"status": job["status"], "progres": dict(job["progres"]),
                "hasil": job["hasil"], "error": job["error"]}


def _job_analisis(job_id):
    job = _ambil_job(job_id)
    if job is None or job["jenis"] != "analisis":
        raise HTTPException(404, "Hasil analisis tidak ditemukan atau sudah dihapus. Silakan analisis ulang.")
    if job["status"] != "menunggu_penilaian" or not job["hasil"]:
        raise HTTPException(409, "Analisis belum selesai.")
    return job


def susun_aksi(hasil, aksi_nilai, aksi_tambahan, dihapus):
    """Gabungkan kandidat LLM + isian pemilik menjadi daftar aksi lengkap. Raise HTTPException 422."""
    kandidat = ((hasil.get("kandidat") or {}).get("isi") or {}).get("aksi") or []
    per_id = {a["id"]: a for a in kandidat}
    nilai = {}
    for a in aksi_nilai:
        if a.id not in per_id:
            raise HTTPException(422, f"Aksi {a.id} tidak ada di kandidat.")
        nilai[a.id] = a
    hapus = set(dihapus)
    aksi = []
    for k in kandidat:
        if k["id"] in hapus:
            continue
        isian = nilai.get(k["id"])
        aksi.append({**k, "c5": isian.c5 if isian else k["c5_awal"],
                     "c6": isian.c6 if isian else k["c6_awal"], "tambahan": False})
    for i, t in enumerate(aksi_tambahan, start=1):
        if not hasil["cukup_data"].get(t.aspek):
            raise HTTPException(422, f"Aspek {t.aspek} belum punya data cukup, jadi aksi tidak bisa dinilai.")
        aksi.append({"id": f"P{i}", "aspek": t.aspek, "judul": t.judul.strip(), "masalah": "",
                     "dasar_ulasan": [], "indikator": "", "c5": t.c5, "c6": t.c6, "tambahan": True})
    return aksi


@app.post("/api/peringkat")
def peringkat(permintaan: PermintaanPeringkat):
    """Sinkron dan murah: dipanggil ulang setiap pemilik mengubah input. Tanpa kunci_kerja."""
    job = _job_analisis(permintaan.job_id)
    hasil = job["hasil"]
    aksi = susun_aksi(hasil, permintaan.aksi, permintaan.aksi_tambahan, permintaan.dihapus)
    kriteria_aspek = {a: hasil["kriteria"][a] for a in ASPEK if hasil["kriteria"][a]["cukup_data"]}
    try:
        keluaran = spk.hitung_peringkat(kriteria_aspek, aksi, permintaan.bobot)
    except spk.GagalSPK as e:
        raise HTTPException(422, str(e))
    keluaran["aksi"] = {a["id"]: a for a in aksi}
    if keluaran["valid"]:
        with kunci_jobs:
            job["penilaian_terakhir"] = {"aksi": aksi, "bobot": permintaan.bobot}
            job["peringkat_terakhir"] = keluaran
        _simpan_penilaian(permintaan.job_id, job["penilaian_terakhir"])
        _simpan_eval(permintaan.job_id)
    return keluaran


@app.post("/api/rencana")
def mulai_rencana(permintaan: PermintaanRencana):
    job = _job_analisis(permintaan.job_id)
    penilaian = job.get("penilaian_terakhir")
    if not penilaian:
        raise HTTPException(409, "Hitung urutan aksi dulu sebelum meminta rencana rinci.")
    per_id = {a["id"]: a for a in penilaian["aksi"]}
    if len(set(permintaan.aksi_teratas)) != len(permintaan.aksi_teratas):
        raise HTTPException(422, "Id aksi tidak boleh berulang.")
    tidak_ada = [i for i in permintaan.aksi_teratas if i not in per_id]
    if tidak_ada:
        raise HTTPException(422, f"Aksi tidak ditemukan: {', '.join(tidak_ada)}.")
    tempat = job["hasil"]["tempat"]
    aksi_teratas = [per_id[i] for i in permintaan.aksi_teratas]
    job_id = _buat_job("rencana", induk=permintaan.job_id)
    threading.Thread(target=_kerja_rencana, daemon=True,
                     args=(job_id, tempat["nama"], tempat.get("kategori"), aksi_teratas)).start()
    return {"job_id": job_id}


@app.get("/api/chrome")
def status_chrome():
    """Apakah scraping otomatis siap (Chrome ada dan sesi Google admin tersimpan).

    Login Google dilakukan admin di server lewat `python scraper.py --login`, bukan dari web.
    """
    return {"siap": scraper.cari_chrome() is not None and scraper.sudah_pernah_login()}


@app.get("/api/sehat")
def sehat():
    return {"ok": True, "llm": llm.ada_kunci()}
