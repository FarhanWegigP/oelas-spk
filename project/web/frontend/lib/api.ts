// Tipe data dan pemanggilan backend. Frontend tidak memegang API key apa pun.

// Kosong = lewat proxy /api di next.config.ts (cocok untuk lokal maupun tunnel).
export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "";

export type Aspek = "kualitas" | "harga" | "pelayanan" | "fasilitas" | "lokasi";
export type Kelas = "none" | "positif" | "negatif" | "netral";
export type Label = Record<Aspek, Kelas>;

export interface RingkasanAspek {
  disebut: number;
  positif: number;
  negatif: number;
  netral: number;
  contoh_negatif: string[];
}

export interface Prioritas {
  urutan: number;
  aspek: Aspek;
  disebut: number;
  negatif: number;
  positif: number;
  skor: number;
}

export interface Aksi {
  prioritas: number;
  aspek: Aspek;
  masalah: string;
  aksi: string;
  indikator: string;
  dasar_ulasan: string[];
}

export interface Rekomendasi {
  status: "ok" | "data_belum_cukup" | "tidak_tersedia";
  isi: { ringkasan: string; aksi: Aksi[]; kekuatan: string[] } | null;
  model: string | null;
  pesan: string | null;
}

export interface UlasanBerlabel {
  teks: string;
  rating: number | null;
  tanggal_relatif: string | null;
  label: Label;
}

export interface Hasil {
  tempat: { nama: string; kategori: string | null };
  sumber: "demo" | "scraping" | "tempel";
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
  prioritas: Prioritas[];
  peringatan: string[];
  ambang: { min_ulasan: number; min_disebut: number };
  urutan_aspek: Aspek[];
  ulasan: UlasanBerlabel[];
  rekomendasi: Rekomendasi;
}

export type StatusJob =
  | "antre"
  | "scraping"
  | "menyaring"
  | "melabeli"
  | "rekomendasi"
  | "selesai"
  | "gagal";

export interface Job {
  status: StatusJob;
  progres: {
    ulasan_terkumpul?: number;
    ulasan_lolos?: number;
    ulasan_dilabeli?: number;
    nama_tempat?: string;
  };
  hasil: Hasil | null;
  error: string | null;
}

export interface TempatDemo {
  nama: string;
  kategori: string;
  jumlah_ulasan: number;
  rata2_rating: number;
}

export interface InfoModel {
  model: string;
  macro_f1_test_maps: number;
  macro_f1_baseline: number | null;
  macro_f1_laundry: number;
  per_aspek: Record<string, number>;
  per_domain: Record<string, number>;
  aspek_terlemah: string | null;
  aspek_terkuat: string | null;
  catatan: string[];
}

export const PESAN_SERVER_MATI =
  "Server analisis sedang offline. Sementara ini, silakan coba tab Tempat contoh. Hasilnya sudah disiapkan sebelumnya.";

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
  // 502/503/504 = proxy (Vercel/Next) tidak bisa menjangkau laptop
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
  // Tempat contoh: hasil sudah disiapkan (public/contoh/*.json, dibuat oleh
  // backend/buat_contoh_offline.py), jadi tidak butuh backend maupun LLM.
  mulaiDemo: async (tempat: string) => {
    const { tempat: daftar } = await ambilContoh<{ tempat: TempatDemo[] }>("index.json");
    const i = daftar.findIndex((t) => t.nama === tempat);
    if (i < 0) throw new Error("Tempat contoh tidak ditemukan.");
    return { job_id: PREFIX_CONTOH + i };
  },
  mulaiTempel: (
    nama_tempat: string,
    periode_bulan: number | null,
    ulasan: { teks: string; rating: number | null; tanggal: string | null }[],
  ) =>
    panggil<{ job_id: string }>("/api/tempel", {
      method: "POST",
      body: JSON.stringify({ nama_tempat, periode_bulan, ulasan }),
    }),
  job: async (id: string): Promise<Job> => {
    if (!id.startsWith(PREFIX_CONTOH)) return panggil<Job>(`/api/job/${id}`);
    const hasil = await ambilContoh<Hasil>(`${id.slice(PREFIX_CONTOH.length)}.json`);
    return { status: "selesai", progres: {}, hasil, error: null };
  },
  tempatDemo: async () => {
    const d = await ambilContoh<{ tempat: TempatDemo[] }>("index.json");
    return {
      tempat: d.tempat,
      catatan:
        "Hasil tempat contoh sudah disiapkan sebelumnya dari ulasan yang tersimpan, jadi langsung tampil " +
        "dan tetap bisa dibuka saat server analisis offline.",
    };
  },
  infoModel: () =>
    panggil<InfoModel>("/api/info-model").catch(() => ambilContoh<InfoModel>("info-model.json")),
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

const PREFIX_CONTOH = "contoh:";

async function ambilContoh<T>(file: string): Promise<T> {
  const r = await fetch(`/contoh/${file}`);
  if (!r.ok) throw new Error("Data tempat contoh tidak ditemukan.");
  return (await r.json()) as T;
}
