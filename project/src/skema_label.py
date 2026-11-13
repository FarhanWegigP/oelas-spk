"""Skema label ABSA: 5 aspek x 4 kelas. Dipakai di notebook 02 ke atas."""

# urutan aspek dan kelas selalu seperti ini
ASPEK = ["kualitas", "harga", "pelayanan", "fasilitas", "lokasi"]
KELAS = ["none", "positif", "negatif", "netral"]

# penanda sentimen campuran, TIDAK dipakai untuk melatih model
KOLOM_CAMPURAN = ["campuran_" + a for a in ASPEK]


def cek_label(label):
    """Cek satu label (dict) terhadap skema.

    Return list berisi masalah yang ditemukan. List kosong berarti label valid.
    """
    masalah = []
    if not isinstance(label, dict):
        return ["bukan dict"]
    for a in ASPEK:
        if label.get(a) not in KELAS:
            masalah.append(f"{a}: nilai tidak valid ({label.get(a)!r})")
    for c in KOLOM_CAMPURAN:
        if not isinstance(label.get(c), bool):
            masalah.append(f"{c}: bukan true/false ({label.get(c)!r})")
    return masalah
