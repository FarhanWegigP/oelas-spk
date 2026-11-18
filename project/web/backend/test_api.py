"""Tes endpoint tanpa scraping, model, atau LLM sungguhan (job analisis dibuat langsung di memori)."""

import json
import time

import pytest
from fastapi.testclient import TestClient

import llm
import main

client = TestClient(main.app)   # tanpa "with": lifespan (memuat model) tidak dijalankan

KRITERIA = {   # contoh spesifikasi + satu aspek kurang data
    "pelayanan": (80, 32, 0.10, 2.2), "fasilitas": (60, 21, 0.05, 0.9), "harga": (40, 8, -0.02, 1.2),
    "kualitas": (150, 15, 0.00, 2.7),
}


def _hasil():
    kriteria = {a: {"cukup_data": a in KRITERIA, "C1": 0.0, "C2": 0, "C3": 0.5, "C4": 0.0, "N": 0, "M": 0}
                for a in main.ASPEK}
    for a, (M, N, t, c4) in KRITERIA.items():
        kriteria[a].update({"M": M, "N": N, "C1": N / M, "C2": N, "C3": (t + 1) / 2, "C4": c4})
    aksi = []
    for a, (c5, c6), (d5, d6) in [("pelayanan", (3, 2), (1, 2)), ("fasilitas", (5, 4), (1, 1)),
                                  ("harga", (2, 2), (1, 1)), ("kualitas", (2, 3), (1, 1))]:
        for n5, n6 in ((c5, c6), (d5, d6)):
            aksi.append({"id": f"A{len(aksi) + 1}", "aspek": a, "judul": f"Aksi {a} {len(aksi) + 1}",
                         "masalah": "m", "dasar_ulasan": ["kutipan"], "indikator": "i",
                         "c5_awal": n5, "c6_awal": n6})
    return {"tempat": {"nama": "Warung Uji", "kategori": "kuliner"},
            "cukup_data": {a: a in KRITERIA for a in main.ASPEK}, "kriteria": kriteria,
            "kandidat": {"status": "ok", "isi": {"ringkasan": "r", "aksi": aksi, "kekuatan": [],
                                                 "catatan_validasi": []}}}


@pytest.fixture(autouse=True)
def folder_job(tmp_path, monkeypatch):
    """File job ditulis ke folder sementara, bukan backend/tmp/jobs."""
    monkeypatch.setattr(main, "FOLDER_JOB", tmp_path / "jobs")
    return tmp_path / "jobs"


@pytest.fixture
def job_id():
    jid = main._buat_job("analisis")
    main._selesaikan(jid, hasil=_hasil(), status="menunggu_penilaian")
    return jid


def test_periode_1_ditolak():
    r = client.post("/api/analisis", json={"url": "https://maps.app.goo.gl/x", "periode_bulan": 1})
    assert r.status_code == 422


@pytest.mark.parametrize("jalur,metode", [("/api/demo", "post"), ("/api/tempel", "post"),
                                          ("/api/demo/tempat", "get"), ("/api/info-model", "get")])
def test_endpoint_lama_dihapus(jalur, metode):
    r = getattr(client, metode)(jalur, json={}) if metode == "post" else client.get(jalur)
    assert r.status_code in (404, 405)


def test_peringkat_preset_dengan_nilai_awal(job_id):
    r = client.post("/api/peringkat", json={"job_id": job_id, "bobot": {"preset": "kejar_rating"}})
    assert r.status_code == 200
    d = r.json()
    assert d["valid"] and len(d["peringkat"]) == 8
    assert d["peringkat"][0]["id"] == "A2"   # pelayanan murah
    assert d["aksi"]["A1"]["c5"] == 3        # tanpa isian -> c5_awal


def test_peringkat_isian_hapus_dan_tambahan(job_id):
    r = client.post("/api/peringkat", json={
        "job_id": job_id, "aksi": [{"id": "A1", "c5": 1, "c6": 1}], "dihapus": ["A2"],
        "aksi_tambahan": [{"judul": "Pasang kipas angin", "aspek": "fasilitas", "c5": 2, "c6": 1}],
        "bobot": {"level1": 1, "level2a": [2, 3, 0.5, 2, 0.3333, 0.25], "level2b": 2}})
    assert r.status_code == 200
    d = r.json()
    ids = {p["id"] for p in d["peringkat"]}
    assert "A2" not in ids and "P1" in ids
    p1 = next(p for p in d["peringkat"] if p["id"] == "P1")
    assert p1["nilai"]["C1"] == pytest.approx(21 / 60)   # mewarisi C1-C4 aspek fasilitas
    assert d["aksi"]["A1"]["c5"] == 1


@pytest.mark.parametrize("ubah", [
    {"aksi": [{"id": "A1", "c5": 6, "c6": 1}]},
    {"aksi": [{"id": "A1", "c5": 2.5, "c6": 1}]},
    {"aksi": [{"id": "A1", "c5": "3", "c6": 1}]},
    {"aksi": [{"id": "A99", "c5": 1, "c6": 1}]},
    {"aksi_tambahan": [{"judul": "x", "aspek": "lokasi", "c5": 1, "c6": 1}]},   # lokasi kurang data
    {"bobot": {"preset": "tidak_ada"}},
    {"bobot": {"level1": 11, "level2a": [1] * 6, "level2b": 1}},
    {"dihapus": [f"A{i}" for i in range(1, 7)]},                                  # sisa 2 aksi
])
def test_peringkat_422(job_id, ubah):
    data = {"job_id": job_id, "bobot": {"preset": "seimbang"}, **ubah}
    assert client.post("/api/peringkat", json=data).status_code == 422


def test_cr_tinggi_balas_200_tanpa_peringkat(job_id):
    r = client.post("/api/peringkat", json={
        "job_id": job_id, "bobot": {"level1": 1, "level2a": [9, 1 / 9, 1, 9, 1, 1], "level2b": 1}})
    assert r.status_code == 200
    d = r.json()
    assert d["valid"] is False and "peringkat" not in d and d["pesan"]


def test_job_tidak_ada_atau_belum_selesai():
    assert client.post("/api/peringkat", json={"job_id": "zzz", "bobot": {"preset": "seimbang"}}).status_code == 404
    jid = main._buat_job("analisis")
    assert client.post("/api/peringkat", json={"job_id": jid, "bobot": {"preset": "seimbang"}}).status_code == 409


def test_rencana(job_id, monkeypatch):
    def palsu(nama, kategori, aksi):
        assert [a["id"] for a in aksi] == ["A2", "A1", "A8"] and aksi[1]["c5"] == 3
        return {"status": "ok", "isi": {"rencana": []}, "model": "uji", "pesan": None}
    monkeypatch.setattr(llm, "buat_rencana_rinci", palsu)
    # belum ada peringkat -> 409
    assert client.post("/api/rencana", json={"job_id": job_id, "aksi_teratas": ["A2"]}).status_code == 409
    client.post("/api/peringkat", json={"job_id": job_id, "bobot": {"preset": "kejar_rating"}})
    assert client.post("/api/rencana", json={"job_id": job_id, "aksi_teratas": ["A2", "Z1"]}).status_code == 422
    r = client.post("/api/rencana", json={"job_id": job_id, "aksi_teratas": ["A2", "A1", "A8"]})
    assert r.status_code == 200
    rid = r.json()["job_id"]
    for _ in range(50):
        job = client.get(f"/api/job/{rid}").json()
        if job["status"] in ("selesai", "gagal"):
            break
        time.sleep(0.05)
    assert job["status"] == "selesai" and job["hasil"]["aksi_teratas"] == ["A2", "A1", "A8"]


# ---------- validasi rencana rinci ----------

MASUKAN_RENCANA = {"tempat": "X", "kategori": None, "aksi": [{"id": "A2"}, {"id": "A8"}]}


def _rencana(id_, **ubah):
    r = {"id": id_, "langkah": ["Kumpulkan staf", "Jelaskan keluhan", "Latih sapaan"],
         "pelaksana": "pemilik", "perkiraan_waktu": "kurang dari 1 minggu",
         "cek_hasil": "Analisis ulang di Oelas SPK 1 bulan lagi", "risiko": "Staf lupa; tempel pengingat."}
    r.update(ubah)
    return r


def test_validasi_rencana_lolos_dan_urut_masukan():
    hasil = llm.validasi_rencana(json.dumps({"rencana": [_rencana("A8"), _rencana("A2", pelaksana="kasir terpasang")]}),
                                 MASUKAN_RENCANA)
    assert [r["id"] for r in hasil["rencana"]] == ["A2", "A8"]


@pytest.mark.parametrize("rencana", [
    [_rencana("A2")],                                                   # A8 tidak ada
    [_rencana("A2"), _rencana("A9")],                                   # id asing
    [_rencana("A2", langkah=["a", "b"]), _rencana("A8")],                # < 3 langkah
    [_rencana("A2", langkah=["a"] * 6), _rencana("A8")],                 # > 5 langkah
    [_rencana("A2", risiko="Biaya sekitar Rp 500.000"), _rencana("A8")],
    [_rencana("A2", langkah=["Siapkan dana dua juta", "b", "c"]), _rencana("A8")],
    [_rencana("A2", pelaksana=""), _rencana("A8")],
])
def test_validasi_rencana_ditolak(rencana):
    with pytest.raises(llm.GagalLLM):
        llm.validasi_rencana(json.dumps({"rencana": rencana}), MASUKAN_RENCANA)


# ---------- job tersimpan ke file (tetap ada setelah backend dinyalakan ulang) ----------

def test_job_dimuat_ulang_dari_file_setelah_restart(job_id, folder_job):
    client.post("/api/peringkat", json={"job_id": job_id, "bobot": {"preset": "kejar_rating"}})
    assert (folder_job / f"{job_id}.json").exists()
    assert (folder_job / f"{job_id}.penilaian.json").exists()
    main.JOBS.clear()   # seperti backend baru dinyalakan ulang
    r = client.get(f"/api/job/{job_id}")
    assert r.status_code == 200 and r.json()["status"] == "menunggu_penilaian"
    assert r.json()["hasil"]["tempat"]["nama"] == "Warung Uji"
    main.JOBS.clear()
    # isian terakhir ikut dimuat, jadi rencana bisa diminta tanpa menghitung ulang
    assert main._ambil_job(job_id)["penilaian_terakhir"]["aksi"]


def test_job_belum_selesai_tidak_disimpan(folder_job):
    jid = main._buat_job("analisis")
    main._perbarui(jid, "scraping")
    assert not (folder_job / f"{jid}.json").exists()


@pytest.mark.parametrize("jid", ["../../etc", "abc", "ZZZZZZZZZZZZ", "0123456789abX"])
def test_id_aneh_ditolak(jid):
    assert client.get(f"/api/job/{jid}").status_code == 404
