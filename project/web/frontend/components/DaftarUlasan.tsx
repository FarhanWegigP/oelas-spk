"use client";

import { useMemo, useState } from "react";
import { SearchX, Star, X } from "lucide-react";
import type { Aspek, Hasil as TipeHasil } from "@/lib/api";
import { NAMA_ASPEK, fmt } from "@/lib/teks";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty";
import {
  Pagination,
  PaginationContent,
  PaginationEllipsis,
  PaginationItem,
  PaginationLink,
  PaginationNext,
  PaginationPrevious,
} from "@/components/ui/pagination";
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import RubberSegment from "./RubberSegment";
import { ChipAspek, GAYA_SENTIMEN, IkonSentimen, Kartu, type Sentimen } from "./bagian";

type SaringKelas = "semua" | Sentimen;

/* ---------- daftar ulasan + saringan (pola daftar feedback di referensi) ---------- */

const PER_HALAMAN = 10;
const BATAS_KATA = 60;
const SARING_KELAS: SaringKelas[] = ["semua", "positif", "netral", "negatif"];
type Urutan = "terbaru" | "rating-rendah" | "rating-tinggi";
const PILIHAN_URUTAN: { value: Urutan; label: string }[] = [
  { value: "terbaru", label: "Terbaru" },
  { value: "rating-rendah", label: "Rating terendah" },
  { value: "rating-tinggi", label: "Rating tertinggi" },
];

/** Ulasan panjang dipotong; teks lengkap tetap bisa dibuka. */
function TeksUlasan({ teks }: { teks: string }) {
  const [buka, setBuka] = useState(false);
  const kata = teks.split(/\s+/);
  const panjang = kata.length > BATAS_KATA;
  return (
    <p className="text-base text-foreground [overflow-wrap:anywhere]">
      {panjang && !buka ? kata.slice(0, BATAS_KATA).join(" ") + "…" : teks}
      {panjang && (
        <Button variant="link" onClick={() => setBuka((b) => !b)} className="ml-1 h-auto p-0 align-baseline text-sm">
          {buka ? "Ringkas" : "Baca semua"}
        </Button>
      )}
    </p>
  );
}

/** Nomor halaman yang ditampilkan: 1, …, sekitar halaman aktif, …, terakhir. */
function nomorHalaman(sekarang: number, jumlah: number): (number | "…")[] {
  const pilih = new Set([1, jumlah, sekarang - 1, sekarang, sekarang + 1]);
  const urut = [...pilih].filter((n) => n >= 1 && n <= jumlah).sort((a, b) => a - b);
  const hasil: (number | "…")[] = [];
  urut.forEach((n, i) => {
    if (i > 0 && n - urut[i - 1] > 1) hasil.push("…");
    hasil.push(n);
  });
  return hasil;
}

function Halaman({ sekarang, jumlah, onPilih }: { sekarang: number; jumlah: number; onPilih: (n: number) => void }) {
  const klik = (n: number) => (e: React.MouseEvent) => {
    e.preventDefault();
    onPilih(n);
  };
  return (
    <Pagination aria-label="Halaman ulasan" className="mt-4 border-t border-border pt-4">
      <PaginationContent className="flex-wrap justify-center gap-1">
        <PaginationItem>
          <PaginationPrevious
            href="#daftar-ulasan"
            text="Sebelumnya"
            aria-label="Halaman sebelumnya"
            aria-disabled={sekarang === 1}
            onClick={klik(sekarang - 1)}
            className={cn("h-10 text-base", sekarang === 1 && "pointer-events-none opacity-40")}
          />
        </PaginationItem>
        {nomorHalaman(sekarang, jumlah).map((n, i) =>
          n === "…" ? (
            <PaginationItem key={`jeda-${i}`}>
              <PaginationEllipsis className="size-10" />
            </PaginationItem>
          ) : (
            <PaginationItem key={n}>
              <PaginationLink
                href="#daftar-ulasan"
                isActive={n === sekarang}
                aria-label={`Halaman ${n}`}
                onClick={klik(n)}
                className="size-10 text-base tabular-nums"
              >
                {n}
              </PaginationLink>
            </PaginationItem>
          ),
        )}
        <PaginationItem>
          <PaginationNext
            href="#daftar-ulasan"
            text="Berikutnya"
            aria-label="Halaman berikutnya"
            aria-disabled={sekarang === jumlah}
            onClick={klik(sekarang + 1)}
            className={cn("h-10 text-base", sekarang === jumlah && "pointer-events-none opacity-40")}
          />
        </PaginationItem>
      </PaginationContent>
    </Pagination>
  );
}

function warnaRating(r: number) {
  return r >= 4 ? "text-pos-ink" : r <= 2 ? "text-neg-ink" : "text-muted-foreground";
}

export default function DaftarUlasan({
  hasil,
  aspek,
  onAspek,
}: {
  hasil: TipeHasil;
  aspek: Aspek | null;
  onAspek: (a: Aspek | null) => void;
}) {
  const [kelas, setKelas] = useState<SaringKelas>("semua");
  const [urutan, setUrutan] = useState<Urutan>("terbaru");
  const [halaman, setHalaman] = useState(1);

  const tersaring = useMemo(() => {
    const cocok = hasil.ulasan.filter((u) => {
      const daftar = aspek ? [aspek] : hasil.urutan_aspek;
      if (aspek && u.label[aspek] === "none") return false;
      if (kelas === "semua") return true;
      return daftar.some((a) => u.label[a] === kelas);
    });
    if (urutan === "terbaru") return cocok; // urutan asli dari Google Maps (terbaru dulu)
    const arah = urutan === "rating-rendah" ? 1 : -1;
    // sort stabil: rating sama tetap terbaru dulu; tanpa rating ditaruh paling akhir
    return [...cocok].sort((x, y) => {
      if (x.rating === null || y.rating === null) return (x.rating === null ? 1 : 0) - (y.rating === null ? 1 : 0);
      return (x.rating - y.rating) * arah;
    });
  }, [hasil, aspek, kelas, urutan]);

  // saringan atau urutan berubah -> kembali ke halaman 1
  const [kunciSaring, setKunciSaring] = useState(`${aspek}|${kelas}|${urutan}`);
  if (kunciSaring !== `${aspek}|${kelas}|${urutan}`) {
    setKunciSaring(`${aspek}|${kelas}|${urutan}`);
    setHalaman(1);
  }
  const jumlahHalaman = Math.max(1, Math.ceil(tersaring.length / PER_HALAMAN));
  const mulai = (halaman - 1) * PER_HALAMAN;
  const isiHalaman = tersaring.slice(mulai, mulai + PER_HALAMAN);

  const keHalaman = (n: number) => {
    setHalaman(Math.min(jumlahHalaman, Math.max(1, n)));
    document.getElementById("daftar-ulasan")?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  return (
    <Kartu id="daftar-ulasan" judul="Ulasan pelanggan" keterangan="Penilaian per aspek dibuat otomatis dan bisa keliru. Baca juga isi ulasannya." jeda={140}>
      <div className="flex flex-wrap items-center gap-2">
        <RubberSegment
          aria-label="Saring sentimen"
          items={SARING_KELAS.map((k) => ({
            value: k,
            label: k === "semua" ? "Semua" : GAYA_SENTIMEN[k].nama,
            icon: k === "semua" ? undefined : <IkonSentimen kelas={k} className={GAYA_SENTIMEN[k].tinta} />,
          }))}
          value={kelas}
          onChange={(v) => setKelas(v as SaringKelas)}
          size="md"
          radius={8}
          inset={3}
          trackColor="var(--muted)"
          thumbColor="var(--card)"
          textColor="var(--muted-foreground)"
          activeTextColor="var(--foreground)"
        />
        {aspek && (
          <Button variant="secondary" onClick={() => onAspek(null)} className="h-9 bg-primary-soft text-primary hover:bg-primary-soft hover:text-primary-hover">
            Aspek: {NAMA_ASPEK[aspek]}
            <X data-icon="inline-end" aria-hidden />
            <span className="sr-only">(hapus saringan aspek)</span>
          </Button>
        )}
        <div className="ml-auto flex items-center gap-3">
          <p role="status" className="text-sm text-muted-foreground tabular-nums">
            {tersaring.length === 0
              ? `0 dari ${fmt(hasil.ulasan.length)} ulasan`
              : `${fmt(mulai + 1)}–${fmt(mulai + isiHalaman.length)} dari ${fmt(tersaring.length)} ulasan`}
          </p>
          <Select items={PILIHAN_URUTAN} value={urutan} onValueChange={(v) => v && setUrutan(v as Urutan)}>
            <SelectTrigger aria-label="Urutkan ulasan" className="h-9 min-w-40 text-sm">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectGroup>
                {PILIHAN_URUTAN.map((p) => (
                  <SelectItem key={p.value} value={p.value}>
                    {p.label}
                  </SelectItem>
                ))}
              </SelectGroup>
            </SelectContent>
          </Select>
        </div>
      </div>

      {tersaring.length === 0 ? (
        <Empty className="mt-4 border border-dashed">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <SearchX aria-hidden />
            </EmptyMedia>
            <EmptyTitle>Tidak ada ulasan yang cocok</EmptyTitle>
            <EmptyDescription>Coba saringan sentimen lain atau hapus saringan aspek.</EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <ul className="mt-3 divide-y divide-border border-t border-border">
          {isiHalaman.map((u, i) => {
            const label = hasil.urutan_aspek.filter((a) => u.label[a] !== "none");
            return (
              <li key={mulai + i} className="grid grid-cols-[2.75rem_minmax(0,1fr)] gap-x-3 py-4">
                <span
                  title="Rating bintang dari pengulas"
                  className={cn(
                    "flex h-7 items-center justify-center gap-1 self-start rounded-md text-base font-semibold tabular-nums",
                    u.rating === null ? "bg-muted text-muted-foreground" : u.rating >= 4 ? "bg-pos-soft" : u.rating <= 2 ? "bg-neg-soft" : "bg-muted",
                    u.rating !== null && warnaRating(u.rating),
                  )}
                >
                  <span className="sr-only">Rating </span>
                  {u.rating ?? "–"}
                  <Star aria-hidden className="size-3.5 fill-current" />
                  <span className="sr-only"> dari 5 bintang</span>
                </span>
                <div className="min-w-0">
                  <TeksUlasan teks={u.teks} />
                  <div className="mt-2 flex flex-wrap items-center gap-1.5">
                    {label.length === 0 && <span className="text-sm text-muted-foreground">Tidak ada aspek yang disebut</span>}
                    {label.map((a) => (
                      <ChipAspek key={a} aspek={a} kelas={u.label[a] as Sentimen} />
                    ))}
                  </div>
                  {u.tanggal_relatif && <p className="mt-1.5 text-sm text-muted-foreground">{u.tanggal_relatif}</p>}
                </div>
              </li>
            );
          })}
        </ul>
      )}
      {jumlahHalaman > 1 && (
        <Halaman sekarang={halaman} jumlah={jumlahHalaman} onPilih={keHalaman} />
      )}
    </Kartu>
  );
}
