"""Model IndoBERT untuk ABSA: satu encoder bersama + 5 head linear (768 -> 4) di atas [CLS].

Dipakai notebook 05 (training), 06 (evaluasi), dan fungsi predict untuk web.
"""

import json
import os

import torch
from torch import nn
from safetensors.torch import load_file, save_file
from transformers import AutoConfig, AutoModel, AutoTokenizer

from src.skema_label import ASPEK, KELAS


class IndoBertABSA(nn.Module):
    def __init__(self, encoder):
        super().__init__()
        self.encoder = encoder
        self.dropout = nn.Dropout(0.1)
        # satu head per aspek, urutannya sama dengan ASPEK
        self.heads = nn.ModuleList([nn.Linear(encoder.config.hidden_size, len(KELAS)) for _ in ASPEK])

    def forward(self, input_ids, attention_mask):
        keluaran = self.encoder(input_ids=input_ids, attention_mask=attention_mask)
        cls = self.dropout(keluaran.last_hidden_state[:, 0])   # vektor token [CLS]
        # hasil: (jumlah ulasan, 5 aspek, 4 kelas)
        return torch.stack([head(cls) for head in self.heads], dim=1)


def buat_model(nama_model):
    """Model baru: encoder dari bobot pralatih, head masih acak."""
    return IndoBertABSA(AutoModel.from_pretrained(nama_model))


def simpan_model(model, tokenizer, folder):
    """Simpan model.safetensors + config encoder + tokenizer + label_config.json."""
    os.makedirs(folder, exist_ok=True)
    bobot = {nama: isi.detach().cpu().contiguous() for nama, isi in model.state_dict().items()}
    save_file(bobot, os.path.join(folder, "model.safetensors"))
    model.encoder.config.save_pretrained(folder)
    tokenizer.save_pretrained(folder)
    with open(os.path.join(folder, "label_config.json"), "w", encoding="utf-8") as f:
        json.dump({"aspek": ASPEK, "kelas": KELAS}, f, indent=2)


def muat_model(folder, device="cpu"):
    """Baca model yang disimpan simpan_model(). Tidak perlu internet."""
    with open(os.path.join(folder, "label_config.json"), encoding="utf-8") as f:
        label_config = json.load(f)
    assert label_config["aspek"] == ASPEK and label_config["kelas"] == KELAS, "urutan label berbeda"

    encoder = AutoModel.from_config(AutoConfig.from_pretrained(folder))
    model = IndoBertABSA(encoder)
    model.load_state_dict(load_file(os.path.join(folder, "model.safetensors")))
    model.to(device)
    model.eval()
    tokenizer = AutoTokenizer.from_pretrained(folder)
    return model, tokenizer


def prediksi(model, tokenizer, daftar_teks, max_len=128, batch_size=64):
    """Prediksi label untuk daftar teks. Hasil: list of list nama kelas, urutan aspek = ASPEK."""
    device = next(model.parameters()).device
    model.eval()
    hasil = []
    with torch.no_grad():
        for mulai in range(0, len(daftar_teks), batch_size):
            teks = [str(t) for t in daftar_teks[mulai:mulai + batch_size]]
            token = tokenizer(teks, padding=True, truncation=True, max_length=max_len, return_tensors="pt")
            logits = model(token["input_ids"].to(device), token["attention_mask"].to(device))
            for baris in logits.argmax(dim=-1).cpu().tolist():
                hasil.append([KELAS[k] for k in baris])
    return hasil


def prediksi_proba(model, tokenizer, daftar_teks, max_len=128, batch_size=64):
    """Seperti prediksi(), tapi ikut mengembalikan probabilitas softmax per aspek.

    Hasil: list dict, satu per teks:
        {aspek: {"label": kelas_argmax, "proba": {kelas: float}}}
    Urutan aspek = ASPEK, urutan kelas = KELAS. Label = argmax logits (sama dengan prediksi()).
    """
    device = next(model.parameters()).device
    model.eval()
    hasil = []
    with torch.no_grad():
        for mulai in range(0, len(daftar_teks), batch_size):
            teks = [str(t) for t in daftar_teks[mulai:mulai + batch_size]]
            token = tokenizer(teks, padding=True, truncation=True, max_length=max_len, return_tensors="pt")
            logits = model(token["input_ids"].to(device), token["attention_mask"].to(device))
            label = logits.argmax(dim=-1).cpu().tolist()
            proba = torch.softmax(logits, dim=-1).cpu().tolist()
            for lab_baris, p_baris in zip(label, proba):
                hasil.append({
                    a: {"label": KELAS[lab_baris[i]],
                        "proba": {k: float(p_baris[i][j]) for j, k in enumerate(KELAS)}}
                    for i, a in enumerate(ASPEK)
                })
    return hasil
