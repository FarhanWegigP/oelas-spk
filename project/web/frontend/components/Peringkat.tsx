"use client";

import { ShieldCheck } from "lucide-react";
import type { AksiLengkap, HasilPeringkatValid, IdKriteria, Skenario } from "@/lib/api";
import { LABEL_KONTRIBUSI, NAMA_SKENARIO, RUBRIK_BIAYA, RUBRIK_TENAGA } from "@/lib/spk";
import { NAMA_ASPEK, fmt } from "@/lib/teks";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import PilihanNilai from "./PilihanNilai";
import { Kartu, Kutipan, Lipat } from "./bagian";

const KRITERIA: IdKriteria[] = ["C1", "C2", "C3", "C4", "C5", "C6"];
const SKENARIO: Skenario[] = ["S1", "S2", "S3", "S4", "S5"];
const desimal3 = new Intl.NumberFormat("id-ID", { minimumFractionDigits: 3, maximumFractionDigits: 3 });
const f3 = (n: number | null) => (n === null ? "–" : desimal3.format(n));

/** Grafik batang kecil: kontribusi tiap kriteria terhadap skor aksi. */
function GrafikAlasan({ kontribusi }: { kontribusi: Record<IdKriteria, number> }) {
  return (
    <dl className="grid grid-cols-2 gap-x-4 gap-y-1.5 sm:grid-cols-3" aria-label="Alasan urutan, porsi tiap pertimbangan">
      {KRITERIA.map((k) => (
        <div key={k} className="min-w-0">
          <dt className="flex justify-between gap-2 text-sm text-muted-foreground">
            <span className="truncate">{LABEL_KONTRIBUSI[k]}</span>
            <span className="tabular-nums">{Math.round(kontribusi[k] * 100)}%</span>
          </dt>
          <dd aria-hidden className="mt-0.5 h-1.5 overflow-hidden rounded-full bg-muted">
            <span className="block h-full rounded-full bg-primary" style={{ width: `${kontribusi[k] * 100}%` }} />
          </dd>
        </div>
      ))}
    </dl>
  );
}

export function UrutanAksi({
  peringkat,
  onNilai,
}: {
  peringkat: HasilPeringkatValid;
  onNilai: (aksi: AksiLengkap, n: { c5: number; c6: number }) => void;
}) {
  const kuat = new Set(peringkat.rekomendasi_kuat);
  return (
    <Kartu
      judul="Urutan aksi"
      keterangan="Dari yang paling perlu dikerjakan lebih dulu, menurut keluhan pelanggan dan biaya serta tenaga yang kamu isi."
      jeda={40}
    >
      {peringkat.kriteria_konstan.includes("C5") && (
        <p className="mb-3 text-sm text-muted-foreground">Semua aksi kamu beri biaya yang sama, jadi biaya tidak ikut membedakan urutan.</p>
      )}
      <ol className="border-t border-border">
        {peringkat.peringkat.map((p) => {
          const a = peringkat.aksi[p.id];
          return (
            <li key={p.id} className="grid grid-cols-[2rem_minmax(0,1fr)] gap-x-3 border-b border-border py-4">
              <Badge
                className={cn(
                  "mt-0.5 size-8 rounded-full p-0 text-sm font-semibold tabular-nums",
                  p.peringkat <= 3 ? "bg-foreground text-background" : "bg-muted text-foreground",
                )}
              >
                {p.peringkat}
              </Badge>
              <div className="min-w-0">
                <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                  <h3 className="text-base font-semibold sm:text-lg">{a.judul}</h3>
                  <span className="text-sm text-muted-foreground tabular-nums">
                    Skor <span className="text-base font-semibold text-foreground">{Math.round(p.skor * 100)}</span>/100
                  </span>
                </div>
                <div className="mt-1.5 flex flex-wrap items-center gap-2 text-sm">
                  <span className="text-muted-foreground">{NAMA_ASPEK[a.aspek]}</span>
                  {kuat.has(p.id) ? (
                    <Badge className="h-6 gap-1 rounded-sm bg-pos-soft px-1.5 text-sm text-pos-ink">
                      <ShieldCheck aria-hidden className="size-3.5" />
                      Rekomendasi kuat
                    </Badge>
                  ) : (
                    <Badge variant="outline" className="h-6 rounded-sm px-1.5 text-sm text-muted-foreground">
                      Tergantung prioritasmu
                    </Badge>
                  )}
                  {a.tambahan && <span className="text-muted-foreground">· aksi tambahanmu</span>}
                </div>
                <div className="mt-3">
                  <GrafikAlasan kontribusi={p.kontribusi} />
                </div>
                <Lipat className="mt-1" judul="Masalah, bukti, dan isian">
                  <div className="flex flex-col gap-3 pt-1 pb-1 pl-6">
                    {a.masalah && <p className="text-base text-muted-foreground">{a.masalah}</p>}
                    {a.dasar_ulasan.map((k, i) => (
                      <Kutipan key={i}>{k}</Kutipan>
                    ))}
                    {a.indikator && <p className="text-base text-muted-foreground">Cara cek: {a.indikator}</p>}
                    <div className="grid gap-4 sm:grid-cols-2">
                      <PilihanNilai label="Biaya" nilai={a.c5} rubrik={RUBRIK_BIAYA} onUbah={(c5) => onNilai(a, { c5, c6: a.c6 })} />
                      <PilihanNilai label="Tenaga/waktu" nilai={a.c6} rubrik={RUBRIK_TENAGA} onUbah={(c6) => onNilai(a, { c5: a.c5, c6 })} />
                    </div>
                  </div>
                </Lipat>
              </div>
            </li>
          );
        })}
      </ol>
      {kuat.size > 0 && (
        <p className="mt-3 text-sm text-muted-foreground">
          &ldquo;Rekomendasi kuat&rdquo; berarti aksi ini tetap masuk 3 besar di hampir semua fokus usaha yang dicoba.
        </p>
      )}
    </Kartu>
  );
}

function judul(peringkat: HasilPeringkatValid, id: string) {
  return peringkat.aksi[id]?.judul ?? id;
}

export function SeberapaYakin({ peringkat }: { peringkat: HasilPeringkatValid }) {
  const s = peringkat.sensitivitas;
  const p = s.perturbasi;
  return (
    <Lipat judul="Seberapa yakin urutan ini?" pemicu="text-lg font-semibold text-foreground hover:text-primary">
      <div className="flex flex-col gap-3 pt-2 pb-2">
        <p className="text-base text-muted-foreground">
          Urutan dihitung ulang dengan beberapa fokus usaha lain. Aksi yang posisinya mirip di semua kolom berarti tidak
          banyak bergantung pada pilihanmu.
        </p>
        <div className="overflow-x-auto">
          <Table className="text-base tabular-nums">
            <TableHeader>
              <TableRow className="hover:bg-transparent">
                <TableHead className="pl-0">Aksi</TableHead>
                {SKENARIO.map((k) => (
                  <TableHead key={k} className="text-right whitespace-nowrap">
                    {NAMA_SKENARIO[k]}
                  </TableHead>
                ))}
              </TableRow>
            </TableHeader>
            <TableBody>
              {peringkat.peringkat.map((r) => (
                <TableRow key={r.id}>
                  <TableCell className="max-w-64 pl-0 whitespace-normal">{judul(peringkat, r.id)}</TableCell>
                  {SKENARIO.map((k) => {
                    const n = s.peringkat[k][r.id];
                    return (
                      <TableCell key={k} className={cn("text-right", n <= 3 && "font-semibold")}>
                        {n}
                      </TableCell>
                    );
                  })}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
        <p className="text-base text-muted-foreground">
          Saat tiap pertimbangan dinaikkan atau diturunkan 20%, aksi teratas tetap &ldquo;{judul(peringkat, p.peringkat_1_s1)}
          &rdquo; di {fmt(p.jumlah_peringkat_1_sama)} dari {fmt(p.jumlah_variasi)} percobaan.
        </p>
        <p className="text-sm text-muted-foreground">
          &ldquo;Berdasarkan data&rdquo; memakai bobot yang dihitung dari sebaran nilai aksi saja, tanpa pilihanmu.
        </p>
      </div>
    </Lipat>
  );
}

export function DibandingCaraLama({ peringkat }: { peringkat: HasilPeringkatValid }) {
  const b = peringkat.baseline;
  const geser = b.paling_bergeser[0];
  return (
    <Lipat judul="Dibanding cara lama" pemicu="text-lg font-semibold text-foreground hover:text-primary">
      <div className="flex flex-col gap-3 pt-2 pb-2">
        <p className="text-base text-muted-foreground">
          Cara lama hanya menghitung jumlah keluhan per aspek, jadi dua aksi untuk aspek yang sama selalu berada di posisi
          yang sama. Cara baru ikut menimbang seberapa sering, tren, pengaruh ke rating, biaya, dan tenaga.
        </p>
        {geser && (
          <p className="text-base">
            Paling bergeser: &ldquo;{judul(peringkat, geser.id)}&rdquo;, dari posisi {geser.peringkat_baseline} ke{" "}
            {geser.peringkat_s1}, terutama karena &ldquo;{LABEL_KONTRIBUSI[geser.pendorong].toLowerCase()}&rdquo;.
          </p>
        )}
        <div className="overflow-x-auto">
          <Table className="text-base tabular-nums">
            <TableHeader>
              <TableRow className="hover:bg-transparent">
                <TableHead className="pl-0">Aksi</TableHead>
                <TableHead className="text-right whitespace-nowrap">Cara lama</TableHead>
                <TableHead className="pr-0 text-right whitespace-nowrap">Urutan baru</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {peringkat.peringkat.map((r) => (
                <TableRow key={r.id}>
                  <TableCell className="max-w-72 pl-0 whitespace-normal">{judul(peringkat, r.id)}</TableCell>
                  <TableCell className="text-right">{b.peringkat[r.id]}</TableCell>
                  <TableCell className="pr-0 text-right font-semibold">{r.peringkat}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
        <p className="text-sm text-muted-foreground">
          Sama di 3 besar: {b.jumlah_irisan_3_besar} aksi. Kemiripan urutan (Spearman): {f3(b.spearman)}.
        </p>
      </div>
    </Lipat>
  );
}

export function DetailPerhitungan({ peringkat }: { peringkat: HasilPeringkatValid }) {
  const w = peringkat.bobot;
  const m = peringkat.matriks;
  const per = Object.fromEntries(peringkat.peringkat.map((r) => [r.id, r]));
  return (
    <Lipat judul="Detail perhitungan" pemicu="text-lg font-semibold text-foreground hover:text-primary">
      <div className="flex flex-col gap-4 pt-2 pb-2 text-base">
        <div>
          <h4 className="font-semibold">Bobot AHP</h4>
          <p className="mt-1 text-muted-foreground tabular-nums">
            Level 1 (masalah pelanggan, kemampuan usaha): {w.lokal.level1.map(f3).join(" · ")}. Level 2a (C1–C4):{" "}
            {w.lokal.level2a.map(f3).join(" · ")}, CR = {f3(w.CR)}. Level 2b (C5, C6): {w.lokal.level2b.map(f3).join(" · ")}.
          </p>
          <p className="mt-1 text-muted-foreground tabular-nums">
            Bobot global C1–C6: {w.global.map(f3).join(" · ")}
            {w.preset ? ` (preset ${w.preset})` : " (diatur sendiri)"}.
          </p>
          <p className="mt-1 text-muted-foreground tabular-nums">
            EWM (skenario berdasarkan data): {peringkat.sensitivitas.bobot.S5.map(f3).join(" · ")}. Spearman terhadap
            pilihanmu: {SKENARIO.slice(1).map((k) => `${k} ${f3(peringkat.sensitivitas.spearman[k])}`).join(", ")}.
          </p>
        </div>
        <div>
          <h4 className="font-semibold">Matriks keputusan dan TOPSIS</h4>
          <p className="mt-1 text-sm text-muted-foreground">
            C1 keparahan, C2 volume, C3 tren, C4 dampak rating (benefit); C5 biaya, C6 usaha (cost). S = D⁻ / (D⁺ + D⁻).
          </p>
          <div className="mt-2 overflow-x-auto">
            <Table className="text-sm tabular-nums">
              <TableHeader>
                <TableRow className="hover:bg-transparent">
                  <TableHead className="pl-0">Aksi</TableHead>
                  {m.kriteria.map((k) => (
                    <TableHead key={k} className="text-right">
                      {k}
                    </TableHead>
                  ))}
                  <TableHead className="text-right">D⁺</TableHead>
                  <TableHead className="text-right">D⁻</TableHead>
                  <TableHead className="pr-0 text-right">S</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {m.ids.map((id, i) => (
                  <TableRow key={id}>
                    <TableCell className="pl-0">{id}</TableCell>
                    {m.X[i].map((x, j) => (
                      <TableCell key={j} className="text-right">
                        {j === 1 || j >= 4 ? fmt(x) : f3(x)}
                      </TableCell>
                    ))}
                    <TableCell className="text-right">{f3(per[id].D_plus)}</TableCell>
                    <TableCell className="text-right">{f3(per[id].D_min)}</TableCell>
                    <TableCell className="pr-0 text-right font-semibold">{f3(per[id].skor)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
          {peringkat.kriteria_konstan.length > 0 && (
            <p className="mt-2 text-sm text-muted-foreground">
              Kriteria yang nilainya sama untuk semua aksi (tidak membedakan): {peringkat.kriteria_konstan.join(", ")}.
            </p>
          )}
        </div>
      </div>
    </Lipat>
  );
}
