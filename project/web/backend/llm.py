"""Rekomendasi LLM: Groq (utama) -> Groq model kecil -> Gemini, dengan validasi JSON.

LLM hanya menerima ringkasan per aspek + contoh ulasan negatif. Semua angka dihitung kode;
keluaran LLM divalidasi: aspek harus valid dan cukup data, kutipan harus ada di input,
dan angka di ringkasan/masalah/kekuatan harus berasal dari input.
API key dibaca dari environment (project/.env), tidak pernah dicetak.
"""

import hashlib
import json
import os
import re
import time
from pathlib import Path

FILE_PROMPT = Path(__file__).resolve().parent / "prompt_rekomendasi.md"

GROQ_MODEL_UTAMA = "openai/gpt-oss-120b"
GROQ_MODEL_CADANGAN = "openai/gpt-oss-20b"
GEMINI_MODEL_BAWAAN = "gemini-4-argon"   # sama dengan yang dipakai notebook 02
MODEL_TERLARANG = {"llama-3.1-8b-instant", "llama-3.3-70b-versatile"}

SUHU = 0.2
MAKS_TOKEN = 2500
MAKS_TUNGGU = 20      # detik, batas atas menunggu retry-after
BATAS_WAKTU = 60      # detik per panggilan

_cache = {}


class GagalLLM(Exception):
    pass


def _prompt_sistem():
    return FILE_PROMPT.read_text(encoding="utf-8")


def ada_kunci():
    """Hanya mengecek ADA atau TIDAK-nya kunci. Nilainya tidak pernah dibaca ke log."""
    return {"groq": bool(os.getenv("GROQ_API_KEY")), "gemini": bool(os.getenv("GEMINI_API_KEY"))}


# ---------- masukan ----------

MAKS_KATA_CONTOH = 80    # contoh panjang dipotong supaya input tidak melewati batas token/menit Groq


def _potong(teks, maks=MAKS_KATA_CONTOH):
    kata = str(teks).split()
    return teks if len(kata) <= maks else " ".join(kata[:maks]) + " …"


def susun_masukan(nama, kategori, periode_bulan, hasil):
    """Masukan LLM: hanya aspek yang cukup data, sudah berurutan prioritas."""
    aspek_prioritas = []
    for p in hasil["prioritas"]:
        satu = hasil["ringkasan"]["aspek"][p["aspek"]]
        aspek_prioritas.append({
            "urutan": p["urutan"],
            "aspek": p["aspek"],
            "disebut": satu["disebut"],
            "persen_positif": round(satu["positif"] * 100),
            "persen_negatif": round(satu["negatif"] * 100),
            "persen_netral": round(satu["netral"] * 100),
            "contoh_negatif": [_potong(c) for c in satu["contoh_negatif"]],
        })
    return {
        "tempat": nama,
        "kategori": kategori,
        "periode": f"{periode_bulan} bulan terakhir" if periode_bulan else "semua ulasan yang tersedia",
        "jumlah_ulasan": hasil["jumlah"]["lolos"],
        "aspek_prioritas": aspek_prioritas,
    }


# ---------- validasi ----------

def _rapikan(teks):
    return re.sub(r"\s+", " ", str(teks)).strip().lower()


def _bersihkan_kutipan(kutipan):
    k = str(kutipan).strip()
    k = k.strip("\"'“”‘’ ")
    k = re.sub(r"^(\.\.\.|…)\s*|\s*(\.\.\.|…)$", "", k)
    return k.strip()


def _angka(teks):
    return set(re.findall(r"\d+(?:[.,]\d+)?", str(teks)))


def validasi(mentah, masukan):
    """Periksa keluaran LLM. Hasil: dict yang sudah bersih. Raise GagalLLM kalau tidak layak."""
    try:
        data = json.loads(mentah)
    except (TypeError, ValueError) as e:
        raise GagalLLM(f"bukan JSON valid: {e}") from e
    if not isinstance(data, dict):
        raise GagalLLM("JSON bukan objek")
    if not isinstance(data.get("ringkasan"), str) or not data["ringkasan"].strip():
        raise GagalLLM("ringkasan kosong")
    if not isinstance(data.get("aksi"), list) or not isinstance(data.get("kekuatan", []), list):
        raise GagalLLM("aksi/kekuatan bukan daftar")

    per_aspek = {a["aspek"]: a for a in masukan["aspek_prioritas"]}
    angka_masukan = _angka(json.dumps(masukan, ensure_ascii=False))
    catatan = []

    aksi_bersih = {}
    for butir in data["aksi"]:
        if not isinstance(butir, dict):
            continue
        aspek = str(butir.get("aspek", "")).strip().lower()
        if aspek not in per_aspek:
            catatan.append(f"aksi untuk aspek tidak valid/kurang data dibuang: {aspek!r}")
            continue
        if aspek in aksi_bersih:
            continue
        contoh = [_rapikan(c) for c in per_aspek[aspek]["contoh_negatif"]]
        kutipan = []
        for k in butir.get("dasar_ulasan") or []:
            k = _bersihkan_kutipan(k)
            if len(k) >= 8 and any(_rapikan(k) in c for c in contoh):
                kutipan.append(k)
        if not kutipan:
            catatan.append(f"aksi {aspek} dibuang: tidak ada kutipan yang cocok dengan input")
            continue
        isi = {kunci: str(butir.get(kunci, "")).strip() for kunci in ("masalah", "aksi", "indikator")}
        if not isi["masalah"] or not isi["aksi"]:
            continue
        aksi_bersih[aspek] = {"aspek": aspek, **isi, "dasar_ulasan": kutipan}

    # urutan mengikuti prioritas dari kode, bukan dari LLM
    aksi = []
    for a in masukan["aspek_prioritas"]:
        if a["aspek"] in aksi_bersih:
            aksi.append({"prioritas": len(aksi) + 1, **aksi_bersih[a["aspek"]]})

    kekuatan = [str(k).strip() for k in data.get("kekuatan", [])
                if isinstance(k, str) and any(a in k.lower() for a in per_aspek)][:5]

    # LLM tidak boleh membuat angka: angka di teks deskriptif harus ada di input
    teks_deskriptif = [data["ringkasan"]] + [a["masalah"] for a in aksi] + kekuatan
    asing = set().union(*[_angka(t) for t in teks_deskriptif]) - angka_masukan
    if asing:
        raise GagalLLM(f"menyebut angka yang tidak ada di input: {sorted(asing)}")

    return {"ringkasan": data["ringkasan"].strip(), "aksi": aksi, "kekuatan": kekuatan,
            "catatan_validasi": catatan}


# ---------- pemanggilan ----------

def _panggil_groq(model, sistem, isi):
    from groq import BadRequestError, Groq

    if model in MODEL_TERLARANG:
        raise GagalLLM(f"model {model} sudah tidak boleh dipakai")
    client = Groq(timeout=BATAS_WAKTU, max_retries=0)   # baca GROQ_API_KEY dari environment
    argumen = dict(
        model=model,
        messages=[{"role": "system", "content": sistem}, {"role": "user", "content": isi}],
        response_format={"type": "json_object"},
        temperature=SUHU,
        max_completion_tokens=MAKS_TOKEN,
    )
    try:
        # gpt-oss adalah model reasoning; tingkat rendah supaya cepat
        jawaban = client.chat.completions.create(reasoning_effort="low", **argumen)
    except BadRequestError as e:
        if "reasoning" not in str(e).lower():
            raise
        jawaban = client.chat.completions.create(**argumen)
    return jawaban.choices[0].message.content


def _panggil_gemini(model, sistem, isi):
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    jawaban = client.models.generate_content(
        model=model,
        contents=isi,
        config=types.GenerateContentConfig(
            system_instruction=sistem,
            response_mime_type="application/json",
            temperature=SUHU,
            max_output_tokens=MAKS_TOKEN,
        ),
    )
    return jawaban.text


def _jeda_retry(error):
    """Hormati header retry-after kalau ada (dibatasi MAKS_TUNGGU detik)."""
    try:
        detik = float(error.response.headers.get("retry-after", 2))
    except Exception:
        detik = 2.0
    return max(0.0, min(detik, MAKS_TUNGGU))


def _rantai():
    """Urutan percobaan: (penyedia, model, jumlah percobaan)."""
    kunci = ada_kunci()
    groq_model = os.getenv("GROQ_MODEL") or GROQ_MODEL_UTAMA
    gemini_model = os.getenv("GEMINI_MODEL") or GEMINI_MODEL_BAWAAN
    groq = [("groq", groq_model, 2)]          # 2 = coba ulang sekali
    if groq_model != GROQ_MODEL_CADANGAN:
        groq.append(("groq", GROQ_MODEL_CADANGAN, 1))
    gemini = [("gemini", gemini_model, 1)]
    urutan = gemini + groq if (os.getenv("LLM_PROVIDER") or "groq").lower() == "gemini" else groq + gemini
    return [u for u in urutan if kunci[u[0]]]


def buat_rekomendasi(nama, kategori, periode_bulan, hasil):
    """Hasil: {"status": "ok"|"data_belum_cukup"|"tidak_tersedia", "isi": dict|None,
               "model": str|None, "pesan": str|None}. Tidak pernah raise."""
    masukan = susun_masukan(nama, kategori, periode_bulan, hasil)
    if not masukan["aspek_prioritas"]:
        return {"status": "data_belum_cukup", "isi": None, "model": None,
                "pesan": "Ulasan belum cukup banyak untuk disusun menjadi rencana aksi."}

    isi = json.dumps(masukan, ensure_ascii=False, indent=1)
    kunci_cache = hashlib.sha256(f"{nama}|{periode_bulan}|{isi}".encode("utf-8")).hexdigest()
    if kunci_cache in _cache:
        return _cache[kunci_cache]

    rantai = _rantai()
    if not rantai:
        return {"status": "tidak_tersedia", "isi": None, "model": None,
                "pesan": "Rencana aksi sedang tidak tersedia. Ringkasan aspek dan urutan prioritas tetap bisa dipakai."}

    sistem = _prompt_sistem()
    riwayat = []
    for penyedia, model, percobaan in rantai:
        for ke in range(percobaan):
            try:
                panggil = _panggil_groq if penyedia == "groq" else _panggil_gemini
                bersih = validasi(panggil(model, sistem, isi), masukan)
                hasil_llm = {"status": "ok", "isi": bersih, "model": f"{penyedia}/{model}", "pesan": None}
                _cache[kunci_cache] = hasil_llm
                return hasil_llm
            except Exception as e:   # error API, 429, timeout, atau validasi gagal
                riwayat.append(f"{penyedia}/{model}: {type(e).__name__}")
                print(f"[llm] gagal {penyedia}/{model} percobaan {ke + 1}: "
                      f"{type(e).__name__}: {str(e)[:200]}", flush=True)
                if ke + 1 < percobaan:
                    time.sleep(_jeda_retry(e))
    return {"status": "tidak_tersedia", "isi": None, "model": None,
            "pesan": "Rencana aksi belum bisa disusun saat ini. Coba lagi beberapa saat lagi; ringkasan aspek dan urutan prioritas tetap bisa dipakai.",
            "riwayat": riwayat}
