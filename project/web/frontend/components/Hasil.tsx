"use client";

import { useMemo, useRef, useState } from "react";
import { ArrowLeft, SearchX, Star, TriangleAlert, X } from "lucide-react";
import type { Aspek, Hasil as TipeHasil } from "@/lib/api";
import { ALASAN_BUANG, BERHENTI_KARENA, NAMA_ASPEK, fmt, fmt2, persen } from "@/lib/teks";
import { cn } from "@/lib/utils";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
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
import { Progress } from "@/components/ui/progress";
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import RubberSegment from "./RubberSegment";
import { AngkaMuncul, ChipAspek, GAYA_SENTIMEN, IkonSentimen, Kartu, Kutipan, Lipat, type Sentimen } from "./bagian";
import GrafikAspek from "./GrafikAspek";

type SaringKelas = "semua" | Sentimen;

/* ---------- ringkasan angka (satu strip) ---------- */

function Ringkas({ hasil }: { hasil: TipeHasil }) {
  const { jumlah, rating, scraping } = hasil;
  const dibuang = Object.entries(jumlah.dibuang).filter(([, n]) => n > 0);
  const maks = Math.max(1, ...Object.values(rating.distribusi));
  return (
    <Card
      aria-label="Ringkasan angka"
      className="animate-masuk grid gap-0 py-0 [animation-delay:40ms] sm:grid-cols-2 lg:grid-cols-[1fr_1fr_1.3fr_1fr]"
    >
      <div className="border-b border-border p-5 sm:border-r lg:border-b-0">
        <p className="label-bagian">Ulasan dianalisis</p>
        <p className="mt-2 text-2xl font-semibold">
          <AngkaMuncul teks={fmt(jumlah.lolos)} />
        </p>
        <p className="mt-1 text-sm text-muted-foreground tabular-nums">
          dari {fmt(jumlah.diambil)} diambil
          {dibuang.length > 0 && <> · dibuang {dibuang.map(([k, n]) => `${fmt(n)} ${ALASAN_BUANG[k] ?? k}`).join(", ")}</>}
        </p>
      </div>
      <div className="border-b border-border p-5 lg:border-r lg:border-b-0">
        <p className="label-bagian">Rata-rata rating</p>
        <p className="mt-2 text-2xl font-semibold">
          {rating.rata2 === null ? "Belum ada" : <AngkaMuncul teks={fmt2(rating.rata2)} />}
          <span className="ml-1 text-base font-medium text-muted-foreground">/ 5</span>
        </p>
        <p className="mt-1 text-sm text-muted-foreground tabular-nums">dari {fmt(rating.jumlah_berating)} ulasan berating</p>
      </div>
      <div className="border-b border-border p-5 sm:border-r sm:border-b-0">
        <p className="label-bagian">Sebaran rating</p>
        <ul className="mt-2 flex flex-col gap-1" aria-label="Sebaran rating bintang 5 sampai 1">
          {[5, 4, 3, 2, 1].map((b) => {
            const n = rating.distribusi[String(b)] ?? 0;
            return (
              <li key={b} className="flex items-center gap-2 text-sm tabular-nums">
                <span className="w-3 text-muted-foreground">{b}</span>
                <Progress
                  value={n}
                  max={maks}
                  aria-label={`Bintang ${b}: ${n} ulasan`}
                  className="flex-1 [&_[data-slot=progress-indicator]]:bg-chart-4 [&_[data-slot=progress-track]]:h-1.5"
                />
                <span className="w-9 text-right text-muted-foreground">{fmt(n)}</span>
              </li>
            );
          })}
        </ul>
      </div>
      <div className="p-5">
        <p className="label-bagian">Pengambilan</p>
        <p className="mt-2 text-base text-muted-foreground">{BERHENTI_KARENA[scraping.berhenti_karena ?? ""] ?? "Tidak tercatat"}</p>
      </div>
    </Card>
  );
}

/* ---------- rencana aksi ---------- */

function pisahKekuatan(teks: string): { aspek: Aspek | null; isi: string } {
  const i = teks.indexOf(":");
  const kunci = i > 0 ? (teks.slice(0, i).trim().toLowerCase() as Aspek) : null;
  if (kunci && kunci in NAMA_ASPEK) return { aspek: kunci, isi: teks.slice(i + 1).trim() };
  return { aspek: null, isi: teks };
}

function RencanaAksi({ hasil }: { hasil: TipeHasil }) {
  const r = hasil.rekomendasi;
  if (r.status !== "ok" || !r.isi) {
    return (
      <Kartu judul="Rencana aksi" jeda={80}>
        <Alert className="border-transparent bg-warn-soft text-warn-ink">
          <TriangleAlert aria-hidden />
          <AlertDescription className="text-base text-warn-ink">{r.pesan ?? "Rencana aksi belum bisa disusun saat ini."}</AlertDescription>
        </Alert>
      </Kartu>
    );
  }
  return (
    <Kartu
      judul="Rencana aksi"
      keterangan="Langkah perbaikan dari keluhan pelanggan, dimulai dari yang paling perlu ditangani."
      jeda={80}
    >
      <p className="text-base text-muted-foreground">{r.isi.ringkasan}</p>

      {r.isi.aksi.length === 0 ? (
        <p className="mt-5 text-base text-muted-foreground">Tidak ada keluhan yang cukup kuat untuk dijadikan aksi.</p>
      ) : (
        <ol className="mt-5 border-t border-border">
          {r.isi.aksi.map((a) => (
            <li key={a.aspek} className="grid grid-cols-[1.75rem_minmax(0,1fr)] gap-x-3 border-b border-border py-4">
              <Badge className="mt-0.5 size-7 rounded-full bg-foreground p-0 text-sm font-semibold text-background tabular-nums">
                {a.prioritas}
              </Badge>
              <div className="min-w-0">
                <p className="label-bagian">{NAMA_ASPEK[a.aspek]}</p>
                <h3 className="mt-1 text-base font-semibold sm:text-lg">{a.aksi}</h3>
                <p className="mt-1.5 text-base text-muted-foreground">
                  <span className="font-medium text-foreground">Masalah: </span>
                  {a.masalah}
                </p>
                <Lipat
                  className="mt-2"
                  judul={
                    <>
                      {a.indikator ? "Bukti & cara cek" : "Bukti ulasan"}
                      <span className="text-sm font-normal whitespace-nowrap text-muted-foreground tabular-nums">
                        · {a.dasar_ulasan.length} kutipan
                      </span>
                    </>
                  }
                >
                  <div className="flex flex-col gap-4 pt-1 pb-1 pl-6">
                    {a.indikator && (
                      <div>
                        <p className="label-bagian">Cara mengecek perbaikan</p>
                        <p className="mt-1 text-base text-muted-foreground">{a.indikator}</p>
                      </div>
                    )}
                    <div>
                      <p className="label-bagian">Dasar dari ulasan</p>
                      <div className="mt-2 flex flex-col gap-2">
                        {a.dasar_ulasan.map((k, i) => (
                          <Kutipan key={i}>{k}</Kutipan>
                        ))}
                      </div>
                    </div>
                  </div>
                </Lipat>
              </div>
            </li>
          ))}
        </ol>
      )}

      {r.isi.kekuatan.length > 0 && (
        <div className="mt-5">
          <h3 className="label-bagian">Yang perlu dipertahankan</h3>
          <ul className="mt-2 flex flex-col gap-2">
            {r.isi.kekuatan.map((k, i) => {
              const { aspek, isi } = pisahKekuatan(k);
              return (
                <li key={i} className="flex flex-wrap items-baseline gap-x-2 gap-y-1 text-base text-muted-foreground">
                  {aspek ? <ChipAspek aspek={aspek} kelas="positif" /> : <IkonSentimen kelas="positif" className="text-pos-ink" />}
                  <span className="min-w-0 flex-1">{isi}</span>
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </Kartu>
  );
}

/* ---------- urutan prioritas (Table shadcn) ---------- */

function TabelPrioritas({ hasil }: { hasil: TipeHasil }) {
  const maks = Math.max(0.0001, ...hasil.prioritas.map((p) => p.skor));
  return (
    <Kartu
      label="Urutan prioritas"
      keterangan="Aspek dengan keluhan terbanyak ada di urutan teratas."
      jeda={120}
    >
      {hasil.prioritas.length === 0 ? (
        <p className="text-base text-muted-foreground">Belum ada aspek dengan data yang cukup.</p>
      ) : (
        <Table className="text-base tabular-nums">
          <TableHeader>
            <TableRow className="hover:bg-transparent">
              <TableHead className="h-8 pl-0 text-xs font-semibold tracking-wide text-muted-foreground uppercase">Aspek</TableHead>
              <TableHead className="h-8 text-right text-xs font-semibold tracking-wide text-muted-foreground uppercase">Negatif</TableHead>
              <TableHead className="h-8 pr-0 text-right text-xs font-semibold tracking-wide text-muted-foreground uppercase">Keluhan</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {hasil.prioritas.map((p) => (
              <TableRow key={p.aspek}>
                <TableCell className="py-2.5 pl-0 whitespace-normal">
                  <span className="flex items-baseline gap-2.5">
                    <span className="w-3 text-sm font-semibold text-muted-foreground">{p.urutan}</span>
                    <span className="min-w-0 flex-1">
                      <span className="block font-medium">{NAMA_ASPEK[p.aspek]}</span>
                      <Progress
                        value={p.skor}
                        max={maks}
                        aria-label={`Jumlah keluhan relatif ${NAMA_ASPEK[p.aspek]}`}
                        className="mt-1.5 [&_[data-slot=progress-indicator]]:bg-neg"
                      />
                    </span>
                  </span>
                </TableCell>
                <TableCell className="py-2.5 text-right align-top text-sm text-neg-ink">{persen(p.negatif)}</TableCell>
                {/* skor = proporsi negatif × jumlah yang menyebut = perkiraan jumlah ulasan yang mengeluhkan aspek ini */}
                <TableCell className="py-2.5 pr-0 text-right align-top font-semibold">{fmt(Math.round(p.skor))}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </Kartu>
  );
}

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

function DaftarUlasan({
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

/* ---------- contoh keluhan per aspek ---------- */

function ContohNegatif({ hasil }: { hasil: TipeHasil }) {
  const daftar = hasil.urutan_aspek.filter((a) => hasil.ringkasan.aspek[a].contoh_negatif.length > 0);
  return (
    <Kartu
      judul="Kutipan keluhan per aspek"
      keterangan="Contoh keluhan pelanggan yang paling jelas untuk tiap aspek."
      jeda={150}
    >
      {daftar.length === 0 ? (
        <p className="text-base text-muted-foreground">Tidak ada ulasan negatif yang terdeteksi.</p>
      ) : (
        <div className="divide-y divide-border border-y border-border">
          {daftar.map((a) => (
            <Lipat
              key={a}
              pemicu="ml-0 flex min-h-12 w-full px-0 text-foreground hover:text-primary"
              judul={
                <>
                  {NAMA_ASPEK[a]}
                  <span className="ml-auto text-sm font-normal text-muted-foreground tabular-nums">
                    {hasil.ringkasan.aspek[a].contoh_negatif.length} kutipan
                  </span>
                </>
              }
            >
              <div className="flex flex-col gap-2.5 pb-4 pl-6">
                {hasil.ringkasan.aspek[a].contoh_negatif.map((t, i) => (
                  <Kutipan key={i}>{t}</Kutipan>
                ))}
              </div>
            </Lipat>
          ))}
        </div>
      )}
    </Kartu>
  );
}

/* ---------- halaman ---------- */

export default function Hasil({ hasil, onKembali }: { hasil: TipeHasil; onKembali: () => void }) {
  const peringatan = [...hasil.peringatan];
  if (hasil.scraping.catatan) peringatan.push(hasil.scraping.catatan);

  const [aspek, setAspek] = useState<Aspek | null>(null);
  const refDaftar = useRef<HTMLDivElement>(null);

  // Pilih aspek di panel -> saring daftar ulasan; kalau daftarnya di luar layar, gulir ke sana
  const pilihAspek = (a: Aspek | null) => {
    setAspek(a);
    const el = refDaftar.current;
    if (a && el && el.getBoundingClientRect().top > window.innerHeight) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  return (
    <div className="pt-6">
      <Button variant="ghost" size="lg" onClick={onKembali} className="-ml-2.5 h-11 px-2.5 text-base text-muted-foreground">
        <ArrowLeft data-icon="inline-start" />
        Analisis tempat lain
      </Button>

      <header className="animate-masuk mt-3">
        <p className="label-bagian">
          {[
            hasil.tempat.kategori,
            hasil.periode_bulan ? `${hasil.periode_bulan} bulan terakhir` : "Semua ulasan yang tersedia",
            hasil.sumber === "demo" ? "Tempat contoh" : "Google Maps",
          ]
            .filter(Boolean)
            .join(" · ")}
        </p>
        <h1 className="mt-1.5 text-2xl font-semibold tracking-[-0.025em]">{hasil.tempat.nama}</h1>
      </header>

      {peringatan.length > 0 && (
        <div className="animate-masuk mt-4 flex flex-col gap-2 [animation-delay:40ms]">
          {peringatan.map((p, i) => (
            <Alert key={i} className="border-transparent bg-warn-soft">
              <TriangleAlert aria-hidden className="text-warn-ink" />
              <AlertDescription className="text-base text-warn-ink">{p}</AlertDescription>
            </Alert>
          ))}
        </div>
      )}

      <div className="mt-5">
        <Ringkas hasil={hasil} />
      </div>

      {/*
        Mobile: aspek -> isi utama -> panel samping.
        lg (2 kolom): isi utama kiri; aspek + panel samping bertumpuk di kanan.
        xl (3 kolom, pola referensi): aspek kiri (menempel) | isi utama | prioritas & batasan kanan.
      */}
      <div className="mt-4 grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_22.5rem] lg:grid-rows-[auto_1fr] xl:grid-cols-[21rem_minmax(0,1fr)_22.5rem] xl:grid-rows-none">
        <div className="lg:col-start-2 lg:row-start-1 xl:sticky xl:top-[4.5rem] xl:col-start-1 xl:row-start-1">
          <Kartu
            label="Sentimen per aspek"
            jeda={60}
            aksi={
              aspek && (
                <Button variant="link" size="sm" onClick={() => setAspek(null)} className="h-7 px-1">
                  Reset
                </Button>
              )
            }
          >
            <GrafikAspek hasil={hasil} aktif={aspek} onPilih={pilihAspek} />
          </Kartu>
        </div>
        <div className="flex flex-col gap-4 lg:col-start-1 lg:row-span-2 lg:row-start-1 xl:col-start-2 xl:row-span-1">
          <RencanaAksi hasil={hasil} />
          <div ref={refDaftar} className="scroll-mt-20">
            <DaftarUlasan hasil={hasil} aspek={aspek} onAspek={setAspek} />
          </div>
          <ContohNegatif hasil={hasil} />
        </div>
        <aside className="flex flex-col gap-4 lg:col-start-2 lg:row-start-2 xl:sticky xl:top-[4.5rem] xl:col-start-3 xl:row-start-1">
          <TabelPrioritas hasil={hasil} />
        </aside>
      </div>
    </div>
  );
}
