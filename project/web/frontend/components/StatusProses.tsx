"use client";

import { ArrowLeft } from "lucide-react";
import type { Job, StatusJob } from "@/lib/api";
import { fmt } from "@/lib/teks";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import LatticeLoader from "./LatticeLoader";
import StatusMark from "./StatusMark";
import { BarisBerpikir } from "./bagian";

interface Tahap {
  id: StatusJob;
  judul: string;
  rincian: (job: Job | null) => string;
}

const TAHAP: Tahap[] = [
  {
    id: "scraping",
    judul: "Mengambil ulasan dari Google Maps",
    rincian: (job) => {
      const n = job?.progres.ulasan_terkumpul ?? 0;
      return n > 0 ? `${fmt(n)} ulasan terkumpul` : "Membuka halaman tempat…";
    },
  },
  {
    id: "menyaring",
    judul: "Menyaring ulasan",
    rincian: () => "Membuang ulasan kosong, terlalu pendek, duplikat, dan bukan bahasa Indonesia",
  },
  {
    id: "melabeli",
    judul: "Membaca tiap ulasan per aspek",
    rincian: (job) => {
      const total = job?.progres.ulasan_lolos;
      const sudah = job?.progres.ulasan_dilabeli ?? 0;
      return total ? `${fmt(sudah)} dari ${fmt(total)} ulasan` : "Bersiap…";
    },
  },
  {
    id: "rekomendasi",
    judul: "Menyusun rencana aksi",
    rincian: () => "Merangkum keluhan utama menjadi langkah perbaikan",
  },
];

export default function StatusProses({
  mode,
  judul,
  job,
  onBatal,
}: {
  mode: "demo" | "scraping";
  judul: string;
  job: Job | null;
  onBatal: () => void;
}) {
  const tahap = mode === "demo" ? TAHAP.filter((t) => t.id !== "scraping") : TAHAP;
  const status = job?.status ?? "antre";
  const posisi = tahap.findIndex((t) => t.id === status); // -1 = masih antre
  const nama = job?.progres.nama_tempat ?? judul;

  // progres pasti hanya ada saat melabeli (jumlah ulasan yang sudah dilabeli)
  const progresLabel =
    status === "melabeli" && job?.progres.ulasan_lolos
      ? (job.progres.ulasan_dilabeli ?? 0) / job.progres.ulasan_lolos
      : undefined;

  return (
    <div className="mx-auto max-w-xl pt-12 sm:pt-20">
      <p className="label-bagian">Sedang dianalisis</p>
      <h1 className="mt-2 text-2xl font-semibold tracking-[-0.025em]">{nama}</h1>

      <Card className="animate-masuk mt-6 gap-0 py-0">
        <CardHeader className="py-4">
          <LatticeLoader
            label={posisi === -1 ? "Menunggu giliran" : "Menganalisis"}
            pattern="ripple"
            color="var(--primary)"
            fontSize={15}
          />
        </CardHeader>
        <Separator />
        <CardContent className="py-5">
          <p role="status" aria-live="polite" className="sr-only">
            {posisi === -1 ? "Menunggu giliran" : `${tahap[posisi].judul}. ${tahap[posisi].rincian(job)}`}
          </p>
          <ol className="flex flex-col gap-5">
            {tahap.map((t, i) => {
              const selesai = posisi > i;
              const aktif = posisi === i;
              return (
                <li key={t.id} className="flex flex-col gap-1" aria-current={aktif ? "step" : undefined}>
                  <StatusMark
                    status={selesai ? "done" : aktif ? "running" : "pending"}
                    progress={aktif ? progresLabel : undefined}
                    label={t.judul}
                    strike={false}
                    size={22}
                    fontSize={15}
                    color={selesai || aktif ? "var(--foreground)" : "var(--muted-foreground)"}
                    doneColor="var(--color-pos-ink)"
                    errorColor="var(--destructive)"
                    className="gap-2.5 font-medium"
                  />
                  {aktif && (
                    <BarisBerpikir teks={t.rincian(job)} className="pl-8 text-sm tabular-nums" />
                  )}
                </li>
              );
            })}
          </ol>
        </CardContent>
      </Card>

      <div className="mt-6 flex items-center justify-between gap-4">
        <p className="text-sm text-muted-foreground">
          {posisi === -1
            ? "Menunggu giliran…"
            : mode === "scraping"
              ? "Jangan tutup halaman ini. Proses bisa memakan beberapa menit."
              : "Biasanya selesai dalam kurang dari satu menit."}
        </p>
        <Button variant="outline" size="lg" onClick={onBatal} className="h-11 shrink-0 px-3.5 text-base">
          <ArrowLeft data-icon="inline-start" />
          Kembali
        </Button>
      </div>
    </div>
  );
}
