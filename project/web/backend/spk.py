"""Model keputusan Oelas SPK: AHP dua tingkat, TOPSIS, EWM, sensitivitas, dan baseline.

Satu sumber kode untuk web (/api/peringkat) dan skrip evaluasi. Hanya NumPy.

Alternatif = aksi perbaikan. Kriteria:
    C1 keparahan, C2 volume, C3 tren, C4 dampak rating  -> benefit, diwarisi dari aspek aksi
    C5 biaya, C6 usaha                                   -> cost, diisi pemilik per aksi
Rujukan: AHP dan CR (Saaty, 1990, DOI 10.1016/0377-2217(90)90057-I); TOPSIS (Hwang & Yoon, 1981,
DOI 10.1007/978-3-642-48318-9); EWM sebagai pembanding (Yang dkk., 2024, DOI 10.3390/app14093654).
"""

from functools import cmp_to_key
import re

import numpy as np

KRITERIA = ["C1", "C2", "C3", "C4", "C5", "C6"]
BENEFIT = np.array([True, True, True, True, False, False])   # C5, C6 = cost
KRITERIA_MASALAH = ["C1", "C2", "C3", "C4"]    # kelompok "Masalah pelanggan" (Level 2a)
KRITERIA_KEMAMPUAN = ["C5", "C6"]              # kelompok "Kemampuan usaha" (Level 2b)

# Urutan 6 pasangan Level 2a; nilai > 1 berarti elemen pertama lebih penting.
PASANGAN_2A = [("C1", "C2"), ("C1", "C3"), ("C1", "C4"), ("C2", "C3"), ("C2", "C4"), ("C3", "C4")]

# Skala Saaty 1/9 ... 1 ... 9
SKALA_SAATY = sorted({float(k) for k in range(1, 10)} | {1.0 / k for k in range(2, 10)})
RI_4 = 0.90            # random index Saaty untuk n = 4
BATAS_CR = 0.1         # CR > 0,1 -> bobot ditolak, pemilik diminta merevisi

# Nilai sementara; sumber nilai awal Level 2a/2b belum diputuskan (lihat spesifikasi bagian
# "Preset": AHP dari pemilik UMKM, aturan peneliti, atau AHP pakar). Ketiga preset hanya beda Level 1.
LEVEL2A_AWAL = [2, 3, 1 / 2, 2, 1 / 3, 1 / 4]   # C1:C2=2, C1:C3=3, C4:C1=2, C2:C3=2, C4:C2=3, C4:C3=4 (CR 0,011)
LEVEL2B_AWAL = 2                                # C5:C6 = 2
PRESET = {
    "kejar_rating": {"level1": 3, "level2a": LEVEL2A_AWAL, "level2b": LEVEL2B_AWAL},
    "seimbang": {"level1": 1, "level2a": LEVEL2A_AWAL, "level2b": LEVEL2B_AWAL},
    "hemat_biaya": {"level1": 1 / 3, "level2a": LEVEL2A_AWAL, "level2b": LEVEL2B_AWAL},
}

MIN_AKSI = 3             # kurang dari ini peringkat tidak dihitung
TOLERANSI_SERI = 0.001   # selisih skor S di bawah ini dianggap seri -> C5 lebih kecil dulu, lalu id
PERTURBASI = (1.2, 0.8)  # tiap bobot S1 dinaikkan/diturunkan 20%, lalu dinormalisasi -> 12 variasi
JUMLAH_TERATAS = 3       # "3 besar"
MIN_SKENARIO_KUAT = 4    # rekomendasi kuat: 3 besar di S1 dan di minimal 4 dari 5 skenario
SKENARIO = ["S1", "S2", "S3", "S4", "S5"]
SKENARIO_PRESET = {"S2": "seimbang", "S3": "kejar_rating", "S4": "hemat_biaya"}   # S1 = pemilik, S5 = EWM


class GagalSPK(ValueError):
    pass


# ---------- AHP ----------

def _saaty(nilai):
    """Nilai harus salah satu skala Saaty (toleransi pembulatan dari frontend)."""
    try:
        x = float(nilai)
    except (TypeError, ValueError):
        raise GagalSPK(f"nilai perbandingan bukan angka: {nilai!r}")
    for s in SKALA_SAATY:
        if abs(x - s) <= 1e-3 * s:
            return s
    raise GagalSPK(f"nilai perbandingan {nilai!r} bukan skala Saaty 1/9-9")


def matriks_perbandingan(nilai_atas, n):
    """Matriks n x n dari nilai segitiga atas (urutan baris): a_ii = 1, a_ji = 1/a_ij."""
    A = np.ones((n, n))
    k = 0
    for i in range(n):
        for j in range(i + 1, n):
            A[i, j] = nilai_atas[k]
            A[j, i] = 1.0 / nilai_atas[k]
            k += 1
    return A


def bobot_lokal(A):
    """Rata-rata geometrik baris, dinormalisasi."""
    g = np.prod(A, axis=1) ** (1.0 / len(A))
    return g / g.sum()


def konsistensi(A, w, ri=RI_4):
    """CR Level 2a dan pasangan yang paling tidak konsisten.

    lambda_max = mean((A w)_i / w_i), CI = (lambda_max - n)/(n - 1), CR = CI / RI.
    Pasangan paling tidak konsisten: (i, j) dengan max(a_ij w_j / w_i, w_i / (a_ij w_j)) terbesar.
    """
    n = len(A)
    lam = float(np.mean((A @ w) / w))
    cr = ((lam - n) / (n - 1)) / ri
    terburuk, nilai_terburuk = None, -1.0
    for i in range(n):
        for j in range(i + 1, n):
            e = A[i, j] * w[j] / w[i]
            e = max(e, 1.0 / e)
            if e > nilai_terburuk:
                terburuk, nilai_terburuk = (i, j), e
    return max(0.0, cr), terburuk


def hitung_bobot(bobot):
    """bobot: {"preset": nama} atau {"level1": x, "level2a": [6 nilai], "level2b": y}.

    Hasil: dict global (6), lokal per tingkat, CR, valid, pasangan_tidak_konsisten, nilai yang dipakai.
    """
    if not isinstance(bobot, dict):
        raise GagalSPK("bobot harus berupa objek")
    preset = bobot.get("preset")
    if preset is not None:
        if preset not in PRESET:
            raise GagalSPK(f"preset tidak dikenal: {preset!r}")
        nilai = PRESET[preset]
    else:
        nilai = {k: bobot.get(k) for k in ("level1", "level2a", "level2b")}
        if nilai["level1"] is None or nilai["level2b"] is None or not isinstance(nilai["level2a"], list):
            raise GagalSPK("bobot butuh level1, level2a (6 nilai), dan level2b")
    l1 = _saaty(nilai["level1"])
    l2b = _saaty(nilai["level2b"])
    if len(nilai["level2a"]) != len(PASANGAN_2A):
        raise GagalSPK("level2a harus berisi 6 nilai")
    l2a = [_saaty(x) for x in nilai["level2a"]]

    w1 = bobot_lokal(matriks_perbandingan([l1], 2))
    A2a = matriks_perbandingan(l2a, 4)
    w2a = bobot_lokal(A2a)
    w2b = bobot_lokal(matriks_perbandingan([l2b], 2))
    cr, (i, j) = konsistensi(A2a, w2a)
    valid = cr <= BATAS_CR
    w_global = np.concatenate([w1[0] * w2a, w1[1] * w2b])
    return {
        "preset": preset,
        "nilai": {"level1": l1, "level2a": l2a, "level2b": l2b},
        "lokal": {"level1": w1.tolist(), "level2a": w2a.tolist(), "level2b": w2b.tolist()},
        "global": w_global.tolist(),
        "CR": cr,
        "valid": valid,
        "pasangan_tidak_konsisten": None if valid else [KRITERIA_MASALAH[i], KRITERIA_MASALAH[j]],
    }


# ---------- TOPSIS ----------

def _kunci_id(id_):
    """A2 sebelum A10: urut awalan huruf lalu angka."""
    m = re.match(r"([A-Za-z]*)(\d*)", str(id_))
    return (m.group(1), int(m.group(2)) if m.group(2) else 0, str(id_))


def urutkan(S, c5, ids):
    """Indeks aksi dari skor terbesar. Seri (selisih < TOLERANSI_SERI): C5 lebih kecil, lalu id."""
    def banding(i, j):
        if abs(S[i] - S[j]) >= TOLERANSI_SERI:
            return -1 if S[i] > S[j] else 1
        if c5[i] != c5[j]:
            return -1 if c5[i] < c5[j] else 1
        ki, kj = _kunci_id(ids[i]), _kunci_id(ids[j])
        return -1 if ki < kj else (1 if ki > kj else 0)
    return sorted(range(len(S)), key=cmp_to_key(banding))


def peringkat_dari_urutan(urutan):
    r = np.empty(len(urutan), dtype=int)
    r[np.array(urutan)] = np.arange(1, len(urutan) + 1)
    return r


def topsis(X, w):
    """X: matriks m x 6, w: bobot 6. Hasil dict (array NumPy)."""
    X = np.asarray(X, dtype=float)
    w = np.asarray(w, dtype=float)
    penyebut = np.sqrt((X ** 2).sum(axis=0))
    r = np.divide(X, penyebut, out=np.zeros_like(X), where=penyebut > 0)
    v = r * w
    a_plus = np.where(BENEFIT, v.max(axis=0), v.min(axis=0))
    a_min = np.where(BENEFIT, v.min(axis=0), v.max(axis=0))
    d_plus = np.sqrt(((v - a_plus) ** 2).sum(axis=1))
    d_min = np.sqrt(((v - a_min) ** 2).sum(axis=1))
    jumlah = d_plus + d_min
    S = np.divide(d_min, jumlah, out=np.zeros_like(d_min), where=jumlah > 0)
    jarak = np.abs(v - a_min)
    total = jarak.sum(axis=1, keepdims=True)
    kontribusi = np.divide(jarak, total, out=np.zeros_like(jarak), where=total > 0)
    return {"r": r, "v": v, "A_plus": a_plus, "A_min": a_min, "D_plus": d_plus, "D_min": d_min,
            "S": S, "kontribusi": kontribusi}


def kriteria_konstan(X):
    """Kriteria yang nilainya sama untuk semua aksi (tidak membedakan)."""
    X = np.asarray(X, dtype=float)
    return [KRITERIA[j] for j in range(X.shape[1]) if np.allclose(X[:, j], X[0, j])]


# ---------- EWM ----------

def ewm(X):
    """Entropy Weight Method (Yang dkk., 2024).

    z = min-max per kolom (kolom konstan -> 0), p = z / sum z, e = -(1/ln m) sum p ln p
    (0 ln 0 = 0; kolom dengan sum z = 0 -> e = 1), d = 1 - e, w = d / sum d.
    """
    X = np.asarray(X, dtype=float)
    m = X.shape[0]
    mn, mx = X.min(axis=0), X.max(axis=0)
    rentang = mx - mn
    z = np.divide(X - mn, rentang, out=np.zeros_like(X), where=rentang > 0)
    s = z.sum(axis=0)
    p = np.divide(z, s, out=np.zeros_like(z), where=s > 0)
    plnp = np.zeros_like(p)
    np.multiply(p, np.log(p, out=np.zeros_like(p), where=p > 0), out=plnp, where=p > 0)
    e = np.where(s > 0, -plnp.sum(axis=0) / np.log(m), 1.0)
    d = 1.0 - e
    if d.sum() <= 0:
        return np.full(X.shape[1], 1.0 / X.shape[1])   # semua kolom konstan: bobot rata
    return d / d.sum()


# ---------- korelasi ----------

def spearman(r1, r2):
    """Korelasi Spearman = korelasi Pearson antar peringkat (berlaku juga untuk peringkat seri).
    None kalau salah satu peringkat konstan."""
    a = np.asarray(r1, dtype=float)
    b = np.asarray(r2, dtype=float)
    a, b = a - a.mean(), b - b.mean()
    pembagi = np.sqrt((a ** 2).sum() * (b ** 2).sum())
    return float((a * b).sum() / pembagi) if pembagi > 0 else None


# ---------- peringkat lengkap ----------

def _peringkat(X, w, c5, ids):
    hasil = topsis(X, w)
    urutan = urutkan(hasil["S"], c5, ids)
    return hasil, peringkat_dari_urutan(urutan), urutan


def sensitivitas(X, w_s1, c5, ids):
    """Peringkat di S1-S5, Spearman terhadap S1, perturbasi +-20%, dan rekomendasi kuat."""
    bobot = {"S1": np.asarray(w_s1, dtype=float)}
    for s, preset in SKENARIO_PRESET.items():
        bobot[s] = np.asarray(hitung_bobot({"preset": preset})["global"])
    bobot["S5"] = ewm(X)

    peringkat = {s: _peringkat(X, bobot[s], c5, ids)[1] for s in SKENARIO}
    korelasi = {s: spearman(peringkat["S1"], peringkat[s]) for s in SKENARIO}

    teratas_s1 = int(np.argmin(peringkat["S1"]))
    variasi = []
    for j in range(len(KRITERIA)):
        for faktor in PERTURBASI:
            w = bobot["S1"].copy()
            w[j] *= faktor
            w /= w.sum()
            r = _peringkat(X, w, c5, ids)[1]
            variasi.append({"kriteria": KRITERIA[j], "faktor": faktor,
                            "peringkat_1": ids[int(np.argmin(r))],
                            "spearman": spearman(peringkat["S1"], r)})
    sama = sum(v["peringkat_1"] == ids[teratas_s1] for v in variasi)

    kuat = []
    for i, id_ in enumerate(ids):
        masuk = sum(peringkat[s][i] <= JUMLAH_TERATAS for s in SKENARIO)
        if peringkat["S1"][i] <= JUMLAH_TERATAS and masuk >= MIN_SKENARIO_KUAT:
            kuat.append(id_)
    kuat.sort(key=lambda id_: peringkat["S1"][ids.index(id_)])

    return {
        "bobot": {s: bobot[s].tolist() for s in SKENARIO},
        "peringkat": {s: {id_: int(peringkat[s][i]) for i, id_ in enumerate(ids)} for s in SKENARIO},
        "spearman": korelasi,
        "perturbasi": {"jumlah_variasi": len(variasi), "peringkat_1_s1": ids[teratas_s1],
                       "jumlah_peringkat_1_sama": int(sama), "variasi": variasi},
        "rekomendasi_kuat": kuat,
    }


def baseline(N_aksi, aspek_aksi, peringkat_s1, ids, kontribusi):
    """Skor Oelas lama (N aspek) -> peringkat dengan rank method "min" (aksi satu aspek seri)."""
    N = np.asarray(N_aksi, dtype=float)
    r_base = np.array([1 + int((N > n).sum()) for n in N])
    selisih = r_base - np.asarray(peringkat_s1)
    teratas_base = {ids[i] for i in range(len(ids)) if r_base[i] <= JUMLAH_TERATAS}
    teratas_s1 = {ids[i] for i in range(len(ids)) if peringkat_s1[i] <= JUMLAH_TERATAS}
    maks = int(np.abs(selisih).max()) if len(selisih) else 0
    bergeser = []
    for i in np.argsort(-np.abs(selisih), kind="stable"):
        if abs(selisih[i]) != maks or maks == 0:
            continue
        # kriteria dengan kontribusi terbesar terhadap skor aksi ini (penjelas pergeseran)
        pendorong = KRITERIA[int(np.argmax(kontribusi[i]))]
        bergeser.append({"id": ids[i], "peringkat_baseline": int(r_base[i]),
                         "peringkat_s1": int(peringkat_s1[i]), "selisih": int(selisih[i]),
                         "pendorong": pendorong})
    # aspek yang aksinya tidak berurutan di S1 (tidak mungkin terjadi di baseline)
    terpisah = []
    for a in dict.fromkeys(aspek_aksi):
        posisi = sorted(int(peringkat_s1[i]) for i in range(len(ids)) if aspek_aksi[i] == a)
        if len(posisi) > 1 and posisi[-1] - posisi[0] != len(posisi) - 1:
            terpisah.append(a)
    return {
        "peringkat": {id_: int(r_base[i]) for i, id_ in enumerate(ids)},
        "spearman": spearman(r_base, peringkat_s1),
        "irisan_3_besar": sorted(teratas_base & teratas_s1, key=_kunci_id),
        "jumlah_irisan_3_besar": len(teratas_base & teratas_s1),
        "paling_bergeser": bergeser,
        "selisih": {id_: int(selisih[i]) for i, id_ in enumerate(ids)},
        "aspek_terpisah": terpisah,
    }


def matriks_keputusan(kriteria_aspek, aksi):
    """kriteria_aspek: {aspek: {"C1".."C4", "N"}}; aksi: list {id, aspek, c5, c6}. Hasil: X (m x 6)."""
    X = []
    for a in aksi:
        k = kriteria_aspek[a["aspek"]]
        X.append([k["C1"], k["C2"], k["C3"], k["C4"], a["c5"], a["c6"]])
    return np.array(X, dtype=float)


def hitung_peringkat(kriteria_aspek, aksi, bobot):
    """Hitung semua untuk /api/peringkat.

    kriteria_aspek: {aspek: {"C1", "C2", "C3", "C4", "N"}}
    aksi: list {id, aspek, c5, c6} (sudah tanpa aksi yang dihapus, termasuk aksi tambahan)
    bobot: masukan hitung_bobot.
    CR > 0,1 -> valid False, tanpa peringkat. Kurang dari MIN_AKSI aksi -> GagalSPK.
    """
    hasil_bobot = hitung_bobot(bobot)
    if not hasil_bobot["valid"]:
        a, b = hasil_bobot["pasangan_tidak_konsisten"]
        return {"valid": False, "bobot": hasil_bobot,
                "pesan": f"Penilaianmu belum konsisten (CR = {hasil_bobot['CR']:.3f} > {BATAS_CR}). "
                         f"Periksa lagi perbandingan {a} dan {b}."}
    if len(aksi) < MIN_AKSI:
        raise GagalSPK(f"Peringkat butuh minimal {MIN_AKSI} aksi; saat ini {len(aksi)}.")
    for a in aksi:
        if a["aspek"] not in kriteria_aspek:
            raise GagalSPK(f"aspek aksi {a['id']} tidak punya kriteria: {a['aspek']!r}")

    ids = [a["id"] for a in aksi]
    X = matriks_keputusan(kriteria_aspek, aksi)
    c5 = [a["c5"] for a in aksi]
    w = np.asarray(hasil_bobot["global"])
    hasil, peringkat_s1, urutan = _peringkat(X, w, c5, ids)

    daftar = []
    for posisi, i in enumerate(urutan, start=1):
        daftar.append({
            "id": ids[i], "aspek": aksi[i]["aspek"], "peringkat": posisi,
            "skor": float(hasil["S"][i]), "D_plus": float(hasil["D_plus"][i]), "D_min": float(hasil["D_min"][i]),
            "nilai": dict(zip(KRITERIA, X[i].tolist())),
            "kontribusi": dict(zip(KRITERIA, hasil["kontribusi"][i].tolist())),
        })
    sens = sensitivitas(X, w, c5, ids)
    base = baseline([kriteria_aspek[a["aspek"]]["N"] for a in aksi], [a["aspek"] for a in aksi],
                    peringkat_s1, ids, hasil["kontribusi"])
    return {
        "valid": True,
        "bobot": hasil_bobot,
        "peringkat": daftar,
        "matriks": {"kriteria": KRITERIA, "ids": ids, "X": X.tolist(), "V": hasil["v"].tolist(),
                    "A_plus": hasil["A_plus"].tolist(), "A_min": hasil["A_min"].tolist()},
        "kriteria_konstan": kriteria_konstan(X),
        "sensitivitas": sens,
        "baseline": base,
        "rekomendasi_kuat": sens["rekomendasi_kuat"],
    }
