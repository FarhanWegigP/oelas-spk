// Tipe data dan pemanggilan backend. Frontend tidak memegang API key apa pun.

// Kosong = lewat proxy /api di next.config.ts (cocok untuk lokal maupun tunnel).
export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "";

export type Aspek = "kualitas" | "harga" | "pelayanan" | "fasilitas" | "lokasi";
export type Kelas = "none" | "positif" | "negatif" | "netral";
export type Label = Record<Aspek, Kelas>;
export type IdKriteria = "C1" | "C2" | "C3" | "C4" | "C5" | "C6";
export type NamaPreset = "seimbang" | "kejar_rating" | "hemat_biaya";
export type Skenario = "S1" | "S2" | "S3" | "S4" | "S5";

export interface RingkasanAspek {
  disebut: number;
  positif: number;
  negatif: number;
  netral: number;
  kutipan: string[];
}

/** C1-C4 dan besaran mentah per aspek (backend kriteria.py). */
export interface KriteriaAspek {
  aspek: Aspek;
  cukup_data: boolean;
  M: number;
  N: number;
  M1: number;
  N1: number;
  M2: number;
  N2: number;
  R_plus: number | null;
  R_minus: number | null;
  selisih_tren: number | null;
  C1: number;
  C2: number;
  C3: number;
  C4: number;
  penanda: string[];
}

export interface Rentang {
  T_hari: number | null;
  batas_hari: number | null;
  umur_terlama: number | null;
  jumlah_bertanggal: number;
  periode_bulan: number | null;
}

export interface KandidatAksi {
  id: string;
  aspek: Aspek;
  judul: string;
  masalah: string;
  dasar_ulasan: string[];
  indikator: string;
  c5_awal: number;
  c6_awal: number;
}

export interface Kandidat {
  status: "ok" | "data_belum_cukup" | "tidak_tersedia";
  isi: { ringkasan: string; aksi: KandidatAksi[]; kekuatan: string[]; catatan_validasi: string[] } | null;
  model: string | null;
  pesan: string | null;
}

export interface UlasanBerlabel {
  teks: string;
  rating: number | null;
  tanggal_relatif: string | null;
  umur_hari: number | null;
  label: Label;
}

export interface Hasil {
  tempat: { nama: string; kategori: string | null };
  sumber: "scraping";
  periode_bulan: number | null;
  scraping: { berhenti_karena: string | null; catatan: string | null };
  jumlah: { diambil: number; lolos: number; dibuang: Record<string, number> };
  rating: {
    rata2: number | null;
    jumlah_berating: number;
    distribusi: Record<string, number>;
  };
  ringkasan: { jumlah_ulasan: number; aspek: Record<Aspek, RingkasanAspek> };
  cukup_data: Record<Aspek, boolean>;
  kriteria: Record<Aspek, KriteriaAspek>;
  rentang: Rentang;
  baseline: { aspek: Aspek; disebut: number; negatif: number; skor: number; urutan: number }[];
  peringatan: string[];
  ambang: { min_ulasan: number; min_disebut: number };
  urutan_aspek: Aspek[];
  ulasan: UlasanBerlabel[];
  kandidat: Kandidat;
}

export type StatusJob =
  | "antre"
  | "scraping"
  | "menyaring"
  | "melabeli"
  | "menghitung_kriteria"
  | "menyusun_aksi"
  | "menunggu_penilaian"
  | "merinci"
  | "selesai"
  | "gagal";

export interface Job<T = Hasil> {
  status: StatusJob;
  progres: {
    ulasan_terkumpul?: number;
    ulasan_lolos?: number;
    ulasan_dilabeli?: number;
    nama_tempat?: string;
  };
  hasil: T | null;
  error: string | null;
}

/* ---------- peringkat ---------- */

export type MasukanBobot =
  | { preset: NamaPreset }
  | { level1: number; level2a: number[]; level2b: number };

export interface AksiTambahan {
  judul: string;
  aspek: Aspek;
  c5: number;
  c6: number;
}

export interface PermintaanPeringkat {
  job_id: string;
  aksi: { id: string; c5: number; c6: number }[];
  aksi_tambahan: AksiTambahan[];
  dihapus: string[];
  bobot: MasukanBobot;
}

export interface AksiLengkap {
  id: string;
  aspek: Aspek;
  judul: string;
  masalah: string;
  dasar_ulasan: string[];
  indikator: string;
  c5: number;
  c6: number;
  tambahan: boolean;
}

export interface HasilBobot {
  preset: NamaPreset | null;
  nilai: { level1: number; level2a: number[]; level2b: number };
  lokal: { level1: number[]; level2a: number[]; level2b: number[] };
  global: number[];
  CR: number;
  valid: boolean;
  pasangan_tidak_konsisten: [IdKriteria, IdKriteria] | null;
}

export interface BarisPeringkat {
  id: string;
  aspek: Aspek;
  peringkat: number;
  skor: number;
  D_plus: number;
  D_min: number;
  nilai: Record<IdKriteria, number>;
  kontribusi: Record<IdKriteria, number>;
}

export interface HasilPeringkatValid {
  valid: true;
  bobot: HasilBobot;
  peringkat: BarisPeringkat[];
  matriks: { kriteria: IdKriteria[]; ids: string[]; X: number[][]; V: number[][]; A_plus: number[]; A_min: number[] };
  kriteria_konstan: IdKriteria[];
  sensitivitas: {
    bobot: Record<Skenario, number[]>;
    peringkat: Record<Skenario, Record<string, number>>;
    spearman: Record<Skenario, number | null>;
    perturbasi: {
      jumlah_variasi: number;
      peringkat_1_s1: string;
      jumlah_peringkat_1_sama: number;
      variasi: { kriteria: IdKriteria; faktor: number; peringkat_1: string; spearman: number | null }[];
    };
    rekomendasi_kuat: string[];
  };
  baseline: {
    peringkat: Record<string, number>;
    spearman: number | null;
    irisan_3_besar: string[];
    jumlah_irisan_3_besar: number;
    paling_bergeser: {
      id: string;
      peringkat_baseline: number;
      peringkat_s1: number;
      selisih: number;
      pendorong: IdKriteria;
    }[];
    selisih: Record<string, number>;
    aspek_terpisah: Aspek[];
  };
  rekomendasi_kuat: string[];
  aksi: Record<string, AksiLengkap>;
}

export interface HasilPeringkatTidakValid {
  valid: false;
  bobot: HasilBobot;
  pesan: string;
  aksi: Record<string, AksiLengkap>;
}

export type HasilPeringkat = HasilPeringkatValid | HasilPeringkatTidakValid;

/* ---------- rencana rinci ---------- */

export interface Rencana {
  id: string;
  langkah: string[];
  pelaksana: string;
  perkiraan_waktu: string;
  cek_hasil: string;
  risiko: string;
}

export interface HasilRencana {
  status: "ok" | "tidak_tersedia";
  isi: { rencana: Rencana[] } | null;
  model: string | null;
  pesan: string | null;
  aksi_teratas: string[];
}

export const PESAN_SERVER_MATI = "Server analisis sedang offline. Coba lagi beberapa saat lagi.";

// Batas tunggu: kalau server mati, jangan biarkan pengguna menunggu lama.
const BATAS_TUNGGU_MS = 15000;

async function panggil<T>(path: string, init?: RequestInit): Promise<T> {
  let respons: Response;
  try {
    respons = await fetch(API_URL + path, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
      cache: "no-store",
      signal: AbortSignal.timeout(BATAS_TUNGGU_MS),
    });
  } catch {
    throw new Error(PESAN_SERVER_MATI);
  }
  // 502/503/504 = proxy tidak bisa menjangkau laptop
  if ([502, 503, 504].includes(respons.status)) throw new Error(PESAN_SERVER_MATI);
  const data = await respons.json().catch(() => null);
  if (!respons.ok) {
    const detail = data?.detail;
    throw new Error(
      typeof detail === "string" ? detail : "Permintaan tidak valid. Periksa lagi isian Anda.",
    );
  }
  return data as T;
}

export const api = {
  mulaiAnalisis: (url: string, periode_bulan: number | null) =>
    panggil<{ job_id: string }>("/api/analisis", {
      method: "POST",
      body: JSON.stringify({ url, periode_bulan }),
    }),
  job: <T = Hasil>(id: string) => panggil<Job<T>>(`/api/job/${id}`),
  peringkat: (permintaan: PermintaanPeringkat) =>
    panggil<HasilPeringkat>("/api/peringkat", { method: "POST", body: JSON.stringify(permintaan) }),
  mulaiRencana: (job_id: string, aksi_teratas: string[]) =>
    panggil<{ job_id: string }>("/api/rencana", {
      method: "POST",
      body: JSON.stringify({ job_id, aksi_teratas }),
    }),
  /** true kalau backend (laptop) bisa dijangkau. */
  cekServer: async () => {
    try {
      const r = await fetch(API_URL + "/api/sehat", { cache: "no-store", signal: AbortSignal.timeout(8000) });
      return r.ok && (await r.json().catch(() => null))?.ok === true;
    } catch {
      return false;
    }
  },
};
