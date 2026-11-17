// Konstanta tampilan SPK. Nilai preset SAMA dengan PRESET di backend/spk.py (sumber kebenaran);
// di sini hanya dipakai untuk mengisi slider "Atur sendiri" sebelum dikirim ke backend.
import type { IdKriteria, NamaPreset, Skenario } from "./api";

export const LEVEL2A_AWAL = [2, 3, 1 / 2, 2, 1 / 3, 1 / 4];
export const LEVEL2B_AWAL = 2;
export const PRESET: Record<NamaPreset, { level1: number; level2a: number[]; level2b: number }> = {
  kejar_rating: { level1: 3, level2a: LEVEL2A_AWAL, level2b: LEVEL2B_AWAL },
  seimbang: { level1: 1, level2a: LEVEL2A_AWAL, level2b: LEVEL2B_AWAL },
  hemat_biaya: { level1: 1 / 3, level2a: LEVEL2A_AWAL, level2b: LEVEL2B_AWAL },
};
export const PRESET_AWAL: NamaPreset = "kejar_rating";

export const NAMA_PRESET: Record<NamaPreset, { nama: string; ket: string }> = {
  seimbang: { nama: "Seimbang", ket: "Keluhan pelanggan dan kemampuan usaha sama penting" },
  kejar_rating: { nama: "Kejar rating", ket: "Utamakan keluhan yang paling menurunkan bintang" },
  hemat_biaya: { nama: "Hemat biaya", ket: "Utamakan aksi yang murah dan cepat" },
};

/** Urutan 6 pasangan Level 2a, sama dengan PASANGAN_2A di backend. */
export const PASANGAN_2A: [IdKriteria, IdKriteria][] = [
  ["C1", "C2"],
  ["C1", "C3"],
  ["C1", "C4"],
  ["C2", "C3"],
  ["C2", "C4"],
  ["C3", "C4"],
];

/** Label awam kriteria untuk slider perbandingan. */
export const LABEL_KRITERIA: Record<IdKriteria, string> = {
  C1: "Keluhan yang sering muncul",
  C2: "Banyak orang mengeluh",
  C3: "Keluhan makin sering",
  C4: "Keluhan yang bikin rating turun",
  C5: "Biaya",
  C6: "Tenaga/waktu",
};

/** Label awam kontribusi kriteria terhadap skor aksi (grafik "alasan"). */
export const LABEL_KONTRIBUSI: Record<IdKriteria, string> = {
  C1: "Sering dikeluhkan",
  C2: "Banyak yang mengeluh",
  C3: "Keluhan makin sering",
  C4: "Menurunkan rating",
  C5: "Biayanya ringan",
  C6: "Tenaganya ringan",
};

export const NAMA_SKENARIO: Record<Skenario, string> = {
  S1: "Pilihanmu",
  S2: "Seimbang",
  S3: "Kejar rating",
  S4: "Hemat biaya",
  S5: "Berdasarkan data",
};

/** Rubrik C5/C6 (sama dengan prompt_kandidat_aksi.md). */
export const RUBRIK_BIAYA = [
  "Hampir tanpa biaya",
  "Kecil, cukup dari kas harian",
  "Sedang, perlu dianggarkan bulan itu",
  "Besar, perlu menabung beberapa bulan",
  "Sangat besar, investasi atau pinjaman",
];
export const RUBRIK_TENAGA = [
  "Selesai kurang dari 1 minggu, tanpa orang tambahan",
  "1–2 minggu",
  "Sekitar 1 bulan",
  "1–3 bulan, atau butuh pihak luar",
  "Lebih dari 3 bulan, atau renovasi besar",
];

/* ---------- skala Saaty untuk slider ---------- */

export const POSISI_MAKS = 8; // posisi -8..8; 0 = sama penting

/** Posisi slider -> nilai Saaty. Negatif = elemen kiri lebih penting (nilai > 1). */
export function posisiKeNilai(posisi: number): number {
  return posisi <= 0 ? 1 - posisi : 1 / (1 + posisi);
}

export function nilaiKePosisi(nilai: number): number {
  return nilai >= 1 ? -Math.round(nilai - 1) : Math.round(1 / nilai - 1);
}

export function kataSaaty(k: number): string {
  if (k <= 1) return "sama penting";
  if (k <= 3) return "sedikit lebih penting";
  if (k <= 5) return "lebih penting";
  if (k <= 7) return "jauh lebih penting";
  return "mutlak lebih penting";
}

/** Kalimat awam untuk posisi slider. */
export function kalimatPerbandingan(posisi: number, kiri: string, kanan: string): string {
  if (posisi === 0) return "Sama penting";
  const k = Math.abs(posisi) + 1;
  return `${posisi < 0 ? kiri : kanan} ${kataSaaty(k)} (${k}×)`;
}
