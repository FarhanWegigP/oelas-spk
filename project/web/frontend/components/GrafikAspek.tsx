"use client";

import type { Aspek, Hasil } from "@/lib/api";
import { ISI_ASPEK, NAMA_ASPEK, fmt, persen } from "@/lib/teks";
import { cn } from "@/lib/utils";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { GAYA_SENTIMEN, IkonSentimen, type Sentimen } from "./bagian";

const URUTAN: Sentimen[] = ["positif", "netral", "negatif"];

/**
 * Panel sentimen per aspek (pola panel "Themes" di referensi):
 * tiap aspek = satu baris dengan bar bertumpuk tipis + persentase berlabel.
 * Kalau onPilih diberikan, baris bisa diklik untuk menyaring daftar ulasan;
 * arahkan kursor untuk melihat jumlah ulasan per sentimen (Tooltip shadcn).
 */
export default function GrafikAspek({
  hasil,
  aktif = null,
  onPilih,
}: {
  hasil: Hasil;
  aktif?: Aspek | null;
  onPilih?: (a: Aspek | null) => void;
}) {
  return (
    <div>
      <ul aria-label="Keterangan warna" className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
        {URUTAN.map((k) => (
          <li key={k} className={cn("flex items-center gap-1.5", GAYA_SENTIMEN[k].tinta)}>
            <IkonSentimen kelas={k} />
            <span className="text-muted-foreground">{GAYA_SENTIMEN[k].nama}</span>
          </li>
        ))}
      </ul>

      <ul className="-mx-2 mt-3">
        {hasil.urutan_aspek.map((a) => {
          const r = hasil.ringkasan.aspek[a];
          const cukup = hasil.cukup_data[a];
          const nilai: Record<Sentimen, number> = { positif: r.positif, netral: r.netral, negatif: r.negatif };
          const dipilih = aktif === a;
          const isi = (
            <>
              <span className="flex items-baseline justify-between gap-3">
                <span className="min-w-0">
                  <span className="block text-base font-medium text-foreground">{NAMA_ASPEK[a]}</span>
                  <span className="block text-sm text-muted-foreground">{ISI_ASPEK[a]}</span>
                </span>
                <span className="shrink-0 text-sm text-muted-foreground tabular-nums">
                  <span className="font-semibold text-foreground">{fmt(r.disebut)}</span> ulasan
                </span>
              </span>

              {cukup ? (
                <>
                  <span aria-hidden className="mt-2.5 flex h-2 gap-0.5 overflow-hidden rounded-full">
                    {URUTAN.map((k) =>
                      nilai[k] > 0 ? (
                        <span
                          key={k}
                          className={cn(GAYA_SENTIMEN[k].isi, "transition-[width] duration-500 ease-out")}
                          style={{ width: `${nilai[k] * 100}%` }}
                        />
                      ) : null,
                    )}
                  </span>
                  <span aria-hidden className="mt-1.5 flex gap-3 text-sm tabular-nums">
                    {URUTAN.map((k) => (
                      <span key={k} className={cn("flex items-center gap-1", GAYA_SENTIMEN[k].tinta)}>
                        <IkonSentimen kelas={k} className="size-3" />
                        {persen(nilai[k])}
                      </span>
                    ))}
                  </span>
                </>
              ) : (
                <span className="mt-2.5 block rounded-sm bg-muted px-2 py-1 text-sm text-muted-foreground">
                  Data belum cukup (minimal {hasil.ambang.min_disebut} ulasan)
                </span>
              )}
            </>
          );
          const labelBaca = cukup
            ? `${NAMA_ASPEK[a]}: ${persen(r.positif)} positif, ${persen(r.netral)} netral, ${persen(r.negatif)} negatif, dari ${r.disebut} ulasan`
            : `${NAMA_ASPEK[a]}: data belum cukup, ${r.disebut} ulasan`;

          if (!onPilih) {
            return (
              <li key={a}>
                <div role="img" aria-label={labelBaca} className="px-2 py-3">
                  {isi}
                </div>
              </li>
            );
          }

          return (
            <li key={a}>
              <Tooltip>
                <TooltipTrigger
                  aria-pressed={dipilih}
                  aria-label={`${labelBaca}. ${dipilih ? "Sedang menyaring ulasan." : "Saring ulasan untuk aspek ini."}`}
                  onClick={() => onPilih(dipilih ? null : a)}
                  className={cn(
                    "relative block w-full rounded-md px-2 py-3 text-left outline-none transition-colors duration-150 before:absolute before:inset-y-2 before:left-0 before:w-0.5 before:rounded-full before:transition-colors before:duration-150 focus-visible:ring-3 focus-visible:ring-ring/50",
                    dipilih ? "bg-primary-soft before:bg-primary" : "before:bg-transparent hover:bg-muted/60",
                  )}
                >
                  {isi}
                </TooltipTrigger>
                {cukup && (
                  <TooltipContent side="right" align="center" className="hidden flex-col items-stretch gap-1.5 px-3 py-2.5 sm:flex">
                    <p className="font-semibold">{NAMA_ASPEK[a]}</p>
                    <dl className="grid grid-cols-[auto_auto_auto] items-baseline gap-x-3 gap-y-0.5 tabular-nums">
                      {URUTAN.map((k) => (
                        <div key={k} className="contents">
                          <dt className="opacity-80">{GAYA_SENTIMEN[k].nama}</dt>
                          <dd className="text-right font-semibold">{persen(nilai[k])}</dd>
                          <dd className="text-right opacity-80">{fmt(Math.round(nilai[k] * r.disebut))} ulasan</dd>
                        </div>
                      ))}
                    </dl>
                  </TooltipContent>
                )}
              </Tooltip>
            </li>
          );
        })}
      </ul>
      <p className="mt-2 text-sm text-muted-foreground">
        Persentase dihitung dari ulasan yang menyebut aspek itu.
        {onPilih && " Klik aspek untuk menyaring ulasan."}
      </p>
    </div>
  );
}
