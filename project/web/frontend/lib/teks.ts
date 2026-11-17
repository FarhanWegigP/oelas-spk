import type { Aspek } from "./api";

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
  tempel: "Disalin dari halaman Google Maps",
  demo: "Data contoh, bukan hasil pengambilan langsung",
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
