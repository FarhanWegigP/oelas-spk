import type { Aspek, KriteriaAspek, Rentang } from "./api";

export const NAMA_ASPEK: Record<Aspek, string> = {
  kualitas: "Kualitas",
  harga: "Harga",
  pelayanan: "Pelayanan",
  fasilitas: "Fasilitas & kebersihan",
  lokasi: "Lokasi & akses",
};

export const ISI_ASPEK: Record<Aspek, string> = {
  kualitas: "Produk atau layanan inti",
  harga: "Mahal, murah, sepadan",
  pelayanan: "Sikap dan kecepatan staf",
  fasilitas: "Toilet, AC, kebersihan",
  lokasi: "Akses jalan dan parkir",
};

export const BERHENTI_KARENA: Record<string, string> = {
  melewati_periode: "Semua ulasan dalam periode ini sudah terambil",
  rem_1000: "Diambil 1.000 ulasan terbaru dari periode ini",
  rem_waktu: "Batas waktu 5 menit tercapai, ulasan terbaru yang terambil dipakai",
  ulasan_habis: "Semua ulasan tempat ini sudah terambil",
};

export const ALASAN_BUANG: Record<string, string> = {
  kosong: "tanpa teks",
  kurang_3_kata: "kurang dari 3 kata",
  bukan_indonesia: "bukan bahasa Indonesia",
  duplikat: "duplikat",
};

const angka = new Intl.NumberFormat("id-ID");
const desimal1 = new Intl.NumberFormat("id-ID", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const desimal2 = new Intl.NumberFormat("id-ID", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const fmt = (n: number) => angka.format(n);
export const fmt1 = (n: number) => desimal1.format(n);
export const fmt2 = (n: number) => desimal2.format(n);
/** Proporsi 0-1 dari model menjadi persen bulat untuk ditampilkan. */
export const persen = (p: number) => `${Math.round(p * 100)}%`;

/* ---------- kalimat awam untuk kriteria C1-C4 (angka dari backend kriteria.py) ---------- */


/** "40% ulasan yang membahas pelayanan berisi keluhan" (C1, C2). */
export function kalimatKeparahan(k: KriteriaAspek, nama: string): string {
  if (k.N === 0) return `Belum ada ulasan yang mengeluhkan ${nama.toLowerCase()}.`;
  return `${persen(k.C1)} ulasan yang membahas ${nama.toLowerCase()} berisi keluhan (${fmt(k.N)} dari ${fmt(k.M)} ulasan).`;
}

/** Tren (C3): proporsi keluhan paruh awal vs paruh akhir. */
export function kalimatTren(k: KriteriaAspek): string {
  if (k.selisih_tren === null) return "Tren keluhan belum bisa dihitung karena ulasannya terlalu sedikit di salah satu paruh periode.";
  const awal = k.M1 ? k.N1 / k.M1 : 0;
  const akhir = k.M2 ? k.N2 / k.M2 : 0;
  if (persen(awal) === persen(akhir)) return `Keluhan stabil, sekitar ${persen(akhir)} di paruh awal maupun paruh akhir periode.`;
  return `Keluhan makin ${akhir > awal ? "sering" : "jarang"}: ${persen(awal)} di paruh awal, ${persen(akhir)} di paruh akhir periode.`;
}

/** Dampak rating (C4). */
export function kalimatRating(k: KriteriaAspek, nama: string): string {
  if (k.N === 0 || k.R_plus === null || k.R_minus === null)
    return `Belum bisa dilihat pengaruh keluhan ${nama.toLowerCase()} ke rating.`;
  if (k.C4 <= 0) return `Ulasan yang mengeluhkan ${nama.toLowerCase()} tidak memberi rating lebih rendah.`;
  return `Ulasan yang mengeluhkan ${nama.toLowerCase()} rata-rata ${fmt1(k.C4)} bintang lebih rendah (${fmt1(k.R_minus)} dibanding ${fmt1(k.R_plus)}).`;
}

/** Rentang ulasan yang benar-benar terambil. */
export function kalimatRentang(r: Rentang): string | null {
  if (r.umur_terlama === null) return null;
  const hari = r.umur_terlama;
  const teks = hari >= 60 ? `sekitar ${fmt(Math.round(hari / 30))} bulan` : `${fmt(hari)} hari`;
  return `Ulasan dari hari ini sampai ${teks} lalu`;
}
