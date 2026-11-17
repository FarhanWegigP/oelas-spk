"use client";

import { TriangleAlert } from "lucide-react";
import type { HasilPeringkatValid, HasilRencana } from "@/lib/api";
import { NAMA_ASPEK } from "@/lib/teks";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Skeleton } from "@/components/ui/skeleton";
import { Kartu } from "./bagian";

export type StateRencana = { status: "memuat" } | { status: "ok"; data: HasilRencana } | { status: "gagal"; pesan: string };

/** Rencana pelaksanaan untuk 3 aksi teratas. Disusun setelah urutan keluar, jadi muncul belakangan. */
export default function RencanaRinci({
  peringkat,
  rencana,
}: {
  peringkat: HasilPeringkatValid;
  rencana: StateRencana | undefined;
}) {
  const teratas = peringkat.peringkat.slice(0, 3);
  const isi = rencana?.status === "ok" && rencana.data.status === "ok" ? rencana.data.isi : null;
  const pesanGagal =
    rencana?.status === "gagal"
      ? rencana.pesan
      : rencana?.status === "ok" && rencana.data.status !== "ok"
        ? (rencana.data.pesan ?? "Rencana rinci belum tersedia.")
        : null;

  return (
    <Kartu judul="Rencana untuk 3 aksi teratas" keterangan="Langkah pelaksanaan, siapa yang mengerjakan, dan cara mengecek hasilnya." jeda={60}>
      {pesanGagal && (
        <Alert className="mb-4 border-transparent bg-warn-soft">
          <TriangleAlert aria-hidden className="text-warn-ink" />
          <AlertDescription className="text-base text-warn-ink">{pesanGagal}</AlertDescription>
        </Alert>
      )}
      <ol className="flex flex-col gap-4">
        {teratas.map((p) => {
          const a = peringkat.aksi[p.id];
          const r = isi?.rencana.find((x) => x.id === p.id);
          return (
            <li key={p.id} className="rounded-lg p-4 ring-1 ring-border">
              <p className="text-sm text-muted-foreground tabular-nums">
                {p.peringkat}. {NAMA_ASPEK[a.aspek]}
              </p>
              <h3 className="mt-0.5 text-base font-semibold sm:text-lg">{a.judul}</h3>
              {rencana?.status === "memuat" ? (
                <div role="status" aria-label="Menyusun rencana" className="mt-3 flex flex-col gap-2">
                  <Skeleton className="h-4 w-11/12" />
                  <Skeleton className="h-4 w-4/5" />
                  <Skeleton className="h-4 w-3/5" />
                </div>
              ) : r ? (
                <div className="t-reveal mt-3 flex flex-col gap-3 text-base">
                  <ol className="flex list-decimal flex-col gap-1 pl-5 marker:text-muted-foreground">
                    {r.langkah.map((l, i) => (
                      <li key={i}>{l}</li>
                    ))}
                  </ol>
                  <dl className="grid gap-x-4 gap-y-2 sm:grid-cols-[9rem_minmax(0,1fr)]">
                    <dt className="font-medium">Dikerjakan oleh</dt>
                    <dd className="text-muted-foreground">{r.pelaksana}</dd>
                    <dt className="font-medium">Perkiraan waktu</dt>
                    <dd className="text-muted-foreground">{r.perkiraan_waktu}</dd>
                    <dt className="font-medium">Cara mengecek</dt>
                    <dd className="text-muted-foreground">{r.cek_hasil}</dd>
                    <dt className="font-medium">Yang perlu diwaspadai</dt>
                    <dd className="text-muted-foreground">{r.risiko}</dd>
                  </dl>
                </div>
              ) : (
                !pesanGagal && <p className="mt-2 text-base text-muted-foreground">Rencana rinci belum tersedia.</p>
              )}
            </li>
          );
        })}
      </ol>
    </Kartu>
  );
}
