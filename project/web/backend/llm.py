"""LLM Oelas SPK: Groq (utama) -> Groq model kecil -> Gemini, dengan validasi JSON.

Dua tugas, keduanya hanya menulis teks dan selalu divalidasi kode:
1. buat_kandidat_aksi: tepat AKSI_PER_ASPEK aksi per aspek cukup data, plus usulan C5/C6.
   LLM TIDAK menentukan urutan; urutan aksi hanya dari TOPSIS (spk.py).
2. buat_rencana_rinci: rencana pelaksanaan untuk 3 aksi teratas (Tahap C).

Semua angka dihitung kode. API key dibaca dari environment (project/.env), tidak pernah dicetak.
"""

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]   # folder project/
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from src.skema_label import ASPEK   # noqa: E402

FOLDER = Path(__file__).resolve().parent
FILE_PROMPT_AKSI = FOLDER / "prompt_kandidat_aksi.md"
FILE_PROMPT_RENCANA = FOLDER / "prompt_rencana_rinci.md"

GROQ_MODEL_UTAMA = "openai/gpt-oss-120b"
GROQ_MODEL_CADANGAN = "openai/gpt-oss-20b"
GEMINI_MODEL_BAWAAN = "gemini-4-argon"   # sama dengan yang dipakai notebook 02
MODEL_TERLARANG = {"llama-3.1-8b-instant", "llama-3.3-70b-versatile"}

SUHU = 0.2
MAKS_TOKEN = 2500
MAKS_TUNGGU = 20      # detik, batas atas menunggu retry-after
BATAS_WAKTU = 60      # detik per panggilan

# Tepat 2 aksi per aspek cukup data (maks. 10 aksi). Alasan: (1) memberi pilihan nyata dalam satu
# aspek, misalnya cara murah-cepat vs cara lebih besar, sehingga biaya (C5) dan usaha (C6) berguna;
# (2) pemilik mengisi C5-C6 untuk tiap aksi, 2 x jumlah aksi isian masih ringan; (3) jauh di bawah
# ambang choice overload 24-30 pilihan (Kim dkk., 2023, DOI 10.1016/j.jretconser.2023.103494).
AKSI_PER_ASPEK = 2
NILAI_C_MIN, NILAI_C_MAKS = 1, 5
NILAI_C_GANTI = 3     # usulan C5/C6 di luar 1-5 diganti nilai tengah
MIN_KUTIPAN = 8       # kutipan lebih pendek dari ini tidak dihitung sebagai bukti
MAKS_KATA_CONTOH = 80  # kutipan panjang dipotong supaya input tidak melewati batas token/menit Groq

LANGKAH_MIN, LANGKAH_MAKS = 3, 5           # rencana rinci: jumlah langkah
# Rp|rupiah|ribu|juta, dengan batas kata supaya kata biasa seperti "terpasang" (mengandung "rp")
# tidak ikut ditolak; "ribuan"/"jutaan" tetap tertangkap.
POLA_RUPIAH = re.compile(r"\brp\b|rupiah|\bribu|\bjuta", re.IGNORECASE)

PESAN_AKSI_GAGAL = "Kandidat aksi belum bisa disusun saat ini."
PESAN_RENCANA_GAGAL = "Rencana rinci belum tersedia."

_cache = {}


class GagalLLM(Exception):
    pass


def ada_kunci():
    """Hanya mengecek ADA atau TIDAK-nya kunci. Nilainya tidak pernah dibaca ke log."""
    return {"groq": bool(os.getenv("GROQ_API_KEY")), "gemini": bool(os.getenv("GEMINI_API_KEY"))}


# ---------- bantuan teks ----------

def _potong(teks, maks=MAKS_KATA_CONTOH):
    kata = str(teks).split()
    return teks if len(kata) <= maks else " ".join(kata[:maks]) + " …"


def _rapikan(teks):
    return re.sub(r"\s+", " ", str(teks)).strip().lower()


def _bersihkan_kutipan(kutipan):
    k = str(kutipan).strip()
    k = k.strip("\"'“”‘’ ")
    k = re.sub(r"^(\.\.\.|…)\s*|\s*(\.\.\.|…)$", "", k)
    return k.strip()


def _angka(teks):
    return set(re.findall(r"\d+(?:[.,]\d+)?", str(teks)))


def _muat_json(mentah):
    try:
        data = json.loads(mentah)
    except (TypeError, ValueError) as e:
        raise GagalLLM(f"bukan JSON valid: {e}") from e
    if not isinstance(data, dict):
        raise GagalLLM("JSON bukan objek")
    return data


def _nilai_c(nilai):
    """Bilangan bulat 1-5 -> int; selain itu None."""
    if isinstance(nilai, bool):
        return None
    if isinstance(nilai, float) and nilai.is_integer():
        nilai = int(nilai)
    if isinstance(nilai, int) and NILAI_C_MIN <= nilai <= NILAI_C_MAKS:
        return nilai
    return None


# ---------- kandidat aksi: masukan ----------

def susun_masukan(nama, kategori, periode_bulan, hasil):
    """Masukan LLM: hanya aspek cukup data, urutan mengikuti ASPEK (BUKAN prioritas).

    C1-C4 sengaja tidak dikirim supaya LLM tidak tergoda menilai prioritas.
    """
    aspek = []
    for a in ASPEK:
        if not hasil["cukup_data"][a]:
            continue
        satu = hasil["ringkasan"]["aspek"][a]
        aspek.append({
            "aspek": a,
            "disebut": satu["disebut"],
            "persen_positif": round(satu["positif"] * 100),
            "persen_negatif": round(satu["negatif"] * 100),
            "persen_netral": round(satu["netral"] * 100),
            "kutipan": [_potong(c) for c in satu.get("kutipan", [])],
        })
    return {
        "tempat": nama,
        "kategori": kategori,
        "periode": f"{periode_bulan} bulan terakhir" if periode_bulan else "semua ulasan yang tersedia",
        "jumlah_ulasan": hasil["jumlah"]["lolos"],
        "aspek": aspek,
    }


# ---------- kandidat aksi: validasi ----------

def validasi(mentah, masukan):
    """Periksa keluaran LLM kandidat aksi. Hasil: dict bersih. Raise GagalLLM kalau tidak layak."""
    data = _muat_json(mentah)
    if not isinstance(data.get("ringkasan"), str) or not data["ringkasan"].strip():
        raise GagalLLM("ringkasan kosong")
    if not isinstance(data.get("aksi"), list) or not isinstance(data.get("kekuatan", []), list):
        raise GagalLLM("aksi/kekuatan bukan daftar")

    per_aspek = {a["aspek"]: a for a in masukan["aspek"]}
    angka_masukan = _angka(json.dumps(masukan, ensure_ascii=False))
    catatan = []

    per_aspek_bersih = {a: [] for a in per_aspek}
    for butir in data["aksi"]:
        if not isinstance(butir, dict):
            continue
        aspek = str(butir.get("aspek", "")).strip().lower()
        if aspek not in per_aspek:
            catatan.append(f"aksi untuk aspek tidak valid/kurang data dibuang: {aspek!r}")
            continue
        judul = str(butir.get("judul", "")).strip()
        if len(per_aspek_bersih[aspek]) >= AKSI_PER_ASPEK:
            catatan.append(f"aksi {aspek} lebih dari {AKSI_PER_ASPEK}, dibuang: {judul!r}")
            continue
        contoh = [_rapikan(c) for c in per_aspek[aspek]["kutipan"]]
        kutipan = []
        for k in butir.get("dasar_ulasan") or []:
            k = _bersihkan_kutipan(k)
            if len(k) >= MIN_KUTIPAN and any(_rapikan(k) in c for c in contoh):
                kutipan.append(k)
        if not kutipan:
            catatan.append(f"aksi {aspek} dibuang: tidak ada kutipan yang cocok dengan input ({judul!r})")
            continue
        isi = {kunci: str(butir.get(kunci, "")).strip() for kunci in ("judul", "masalah", "indikator")}
        if not isi["judul"] or not isi["masalah"]:
            catatan.append(f"aksi {aspek} dibuang: judul atau masalah kosong")
            continue
        nilai_c = {}
        for kunci in ("c5_awal", "c6_awal"):
            nilai_c[kunci] = _nilai_c(butir.get(kunci))
            if nilai_c[kunci] is None:
                catatan.append(f"{kunci} aksi {isi['judul']!r} tidak valid ({butir.get(kunci)!r}), diganti {NILAI_C_GANTI}")
                nilai_c[kunci] = NILAI_C_GANTI
        per_aspek_bersih[aspek].append({"aspek": aspek, **isi, "dasar_ulasan": kutipan, **nilai_c})

    # urutan hanya pengelompokan per aspek (mengikuti input), BUKAN prioritas; id diberi ulang
    aksi = []
    for a in per_aspek:
        if per_aspek[a]["kutipan"] and len(per_aspek_bersih[a]) < AKSI_PER_ASPEK:
            catatan.append(f"aspek {a} hanya mendapat {len(per_aspek_bersih[a])} aksi yang valid")
        aksi.extend(per_aspek_bersih[a])
    aksi = [{"id": f"A{i}", **butir} for i, butir in enumerate(aksi, start=1)]

    kekuatan = [str(k).strip() for k in data.get("kekuatan", [])
                if isinstance(k, str) and any(a in k.lower() for a in per_aspek)][:5]

    # LLM tidak boleh membuat angka: angka di teks deskriptif harus ada di input
    teks_deskriptif = [data["ringkasan"]] + [a["masalah"] for a in aksi] + kekuatan
    asing = set().union(*[_angka(t) for t in teks_deskriptif]) - angka_masukan
    if asing:
        raise GagalLLM(f"menyebut angka yang tidak ada di input: {sorted(asing)}")

    return {"ringkasan": data["ringkasan"].strip(), "aksi": aksi, "kekuatan": kekuatan,
            "catatan_validasi": catatan}


# ---------- rencana rinci ----------

def susun_masukan_rencana(nama, kategori, aksi_teratas):
    """aksi_teratas: list dict aksi (judul, aspek, masalah, dasar_ulasan, indikator, c5, c6)."""
    return {
        "tempat": nama,
        "kategori": kategori,
        "aksi": [{
            "id": a["id"], "judul": a["judul"], "aspek": a["aspek"], "masalah": a.get("masalah", ""),
            "dasar_ulasan": a.get("dasar_ulasan", []), "indikator": a.get("indikator", ""),
            "biaya_c5": a["c5"], "usaha_c6": a["c6"],
        } for a in aksi_teratas],
    }


def validasi_rencana(mentah, masukan):
    """Periksa keluaran rencana rinci. Hasil: {"rencana": [...]} untuk SEMUA id masukan."""
    data = _muat_json(mentah)
    daftar = data.get("rencana")
    if not isinstance(daftar, list):
        raise GagalLLM("rencana bukan daftar")
    id_masukan = [a["id"] for a in masukan["aksi"]]
    bersih = {}
    for butir in daftar:
        if not isinstance(butir, dict):
            raise GagalLLM("butir rencana bukan objek")
        id_ = str(butir.get("id", "")).strip()
        if id_ not in id_masukan:
            raise GagalLLM(f"id rencana tidak ada di input: {id_!r}")
        langkah = butir.get("langkah")
        if (not isinstance(langkah, list) or not LANGKAH_MIN <= len(langkah) <= LANGKAH_MAKS
                or not all(isinstance(s, str) and s.strip() for s in langkah)):
            raise GagalLLM(f"langkah {id_} harus {LANGKAH_MIN}-{LANGKAH_MAKS} kalimat")
        isi = {"id": id_, "langkah": [s.strip() for s in langkah]}
        for kunci in ("pelaksana", "perkiraan_waktu", "cek_hasil", "risiko"):
            nilai = butir.get(kunci)
            if not isinstance(nilai, str) or not nilai.strip():
                raise GagalLLM(f"{kunci} {id_} kosong")
            isi[kunci] = nilai.strip()
        teks = " ".join(isi["langkah"] + [isi[k] for k in ("pelaksana", "perkiraan_waktu", "cek_hasil", "risiko")])
        if POLA_RUPIAH.search(teks):
            raise GagalLLM(f"rencana {id_} menyebut biaya dalam rupiah")
        bersih[id_] = isi
    kurang = [i for i in id_masukan if i not in bersih]
    if kurang:
        raise GagalLLM(f"rencana untuk {kurang} tidak ada")
    return {"rencana": [bersih[i] for i in id_masukan]}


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


def _jalankan(tugas, file_prompt, masukan, validator, pesan_gagal):
    """Coba rantai model sampai ada jawaban yang lolos validator. Tidak pernah raise."""
    isi = json.dumps(masukan, ensure_ascii=False, indent=1)
    kunci_cache = hashlib.sha256(f"{tugas}|{isi}".encode("utf-8")).hexdigest()
    if kunci_cache in _cache:
        return _cache[kunci_cache]

    rantai = _rantai()
    if not rantai:
        return {"status": "tidak_tersedia", "isi": None, "model": None, "pesan": pesan_gagal}

    sistem = file_prompt.read_text(encoding="utf-8")
    riwayat = []
    for penyedia, model, percobaan in rantai:
        for ke in range(percobaan):
            try:
                panggil = _panggil_groq if penyedia == "groq" else _panggil_gemini
                bersih = validator(panggil(model, sistem, isi), masukan)
                hasil = {"status": "ok", "isi": bersih, "model": f"{penyedia}/{model}", "pesan": None}
                _cache[kunci_cache] = hasil
                return hasil
            except Exception as e:   # error API, 429, timeout, atau validasi gagal
                riwayat.append(f"{penyedia}/{model}: {type(e).__name__}")
                print(f"[llm:{tugas}] gagal {penyedia}/{model} percobaan {ke + 1}: "
                      f"{type(e).__name__}: {str(e)[:200]}", flush=True)
                if ke + 1 < percobaan:
                    time.sleep(_jeda_retry(e))
    return {"status": "tidak_tersedia", "isi": None, "model": None,
            "pesan": pesan_gagal + " Coba lagi beberapa saat lagi.", "riwayat": riwayat}


def buat_kandidat_aksi(nama, kategori, periode_bulan, hasil):
    """Hasil: {"status": "ok"|"data_belum_cukup"|"tidak_tersedia", "isi": dict|None,
               "model": str|None, "pesan": str|None}. Tidak pernah raise."""
    masukan = susun_masukan(nama, kategori, periode_bulan, hasil)
    if not any(a["kutipan"] for a in masukan["aspek"]):
        return {"status": "data_belum_cukup", "isi": None, "model": None,
                "pesan": "Ulasan belum cukup untuk disusun menjadi pilihan aksi."}
    return _jalankan("aksi", FILE_PROMPT_AKSI, masukan, validasi, PESAN_AKSI_GAGAL)


def buat_rencana_rinci(nama, kategori, aksi_teratas):
    """Rencana pelaksanaan untuk aksi teratas. Bentuk hasil sama dengan buat_kandidat_aksi."""
    masukan = susun_masukan_rencana(nama, kategori, aksi_teratas)
    return _jalankan("rencana", FILE_PROMPT_RENCANA, masukan, validasi_rencana, PESAN_RENCANA_GAGAL)
