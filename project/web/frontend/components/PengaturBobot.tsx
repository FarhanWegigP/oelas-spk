"use client";

import { useId } from "react";
import type { HasilBobot, IdKriteria, NamaPreset } from "@/lib/api";
import {
  LABEL_KRITERIA,
  NAMA_PRESET,
  PASANGAN_2A,
  POSISI_MAKS,
  PRESET,
  kalimatPerbandingan,
  nilaiKePosisi,
  posisiKeNilai,
} from "@/lib/spk";
import { cn } from "@/lib/utils";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Lipat } from "./bagian";

export interface NilaiBobot {
  level1: number;
  level2a: number[];
  level2b: number;
}

export interface StateBobot {
  preset: NamaPreset;
  /** null = memakai preset apa adanya; terisi = pemilik menggeser slider "Atur sendiri". */
  atur: NilaiBobot | null;
}

const URUTAN_PRESET: NamaPreset[] = ["seimbang", "kejar_rating", "hemat_biaya"];

function Slider({
  kiri,
  kanan,
  nilai,
  onUbah,
  sorot,
}: {
  kiri: string;
  kanan: string;
  nilai: number;
  onUbah: (n: number) => void;
  sorot?: boolean;
}) {
  const id = useId();
  const posisi = nilaiKePosisi(nilai);
  const kalimat = kalimatPerbandingan(posisi, kiri, kanan);
  return (
    <div className={cn("rounded-md px-3 py-3", sorot ? "bg-neg-soft" : "bg-muted/50")}>
      <div className="flex items-baseline justify-between gap-3 text-sm font-medium">
        <span id={`${id}-kiri`}>{kiri}</span>
        <span id={`${id}-kanan`} className="text-right">
          {kanan}
        </span>
      </div>
      <input
        type="range"
        min={-POSISI_MAKS}
        max={POSISI_MAKS}
        step={1}
        value={posisi}
        onChange={(e) => onUbah(posisiKeNilai(Number(e.target.value)))}
        aria-label={`${kiri} dibanding ${kanan}`}
        aria-valuetext={kalimat}
        className="mt-2 w-full accent-[var(--primary)]"
      />
      <p className="mt-1 text-center text-sm text-muted-foreground tabular-nums" aria-hidden>
        {kalimat}
      </p>
    </div>
  );
}

/**
 * Fokus usaha (preset AHP) + "Atur sendiri" (8 perbandingan berpasangan skala Saaty).
 * Istilah teknis (AHP, CR, bobot) tidak dipakai di teks utama.
 */
export default function PengaturBobot({
  state,
  onUbah,
  hasilBobot,
}: {
  state: StateBobot;
  onUbah: (s: StateBobot) => void;
  hasilBobot: HasilBobot | null;
}) {
  const nilai = state.atur ?? PRESET[state.preset];
  const ubahNilai = (perubahan: Partial<NilaiBobot>) =>
    onUbah({ ...state, atur: { ...nilai, level2a: [...nilai.level2a], ...perubahan } });
  const tidakKonsisten = hasilBobot && !hasilBobot.valid ? hasilBobot.pasangan_tidak_konsisten : null;
  const pasanganSorot = (a: IdKriteria, b: IdKriteria) =>
    !!tidakKonsisten && tidakKonsisten.includes(a) && tidakKonsisten.includes(b);

  return (
    <div className="flex flex-col gap-3">
      <div role="radiogroup" aria-label="Fokus usaha" className="flex flex-col gap-1.5">
        {URUTAN_PRESET.map((p) => {
          const dipilih = !state.atur && state.preset === p;
          return (
            <button
              key={p}
              type="button"
              role="radio"
              aria-checked={dipilih}
              onClick={() => onUbah({ preset: p, atur: null })}
              className={cn(
                "flex min-h-11 items-start gap-3 rounded-md px-3 py-2.5 text-left outline-none ring-1 transition-colors duration-150 focus-visible:ring-3 focus-visible:ring-ring/50",
                dipilih ? "bg-primary-soft ring-primary" : "ring-border hover:bg-muted/60",
              )}
            >
              <span
                aria-hidden
                className={cn(
                  "mt-1 flex size-4 shrink-0 items-center justify-center rounded-full ring-1",
                  dipilih ? "ring-primary" : "ring-input",
                )}
              >
                {dipilih && <span className="size-2 rounded-full bg-primary" />}
              </span>
              <span className="min-w-0">
                <span className="block text-base font-medium">{NAMA_PRESET[p].nama}</span>
                <span className="block text-sm text-muted-foreground">{NAMA_PRESET[p].ket}</span>
              </span>
            </button>
          );
        })}
      </div>
      {state.atur && (
        <p className="text-sm text-muted-foreground">
          Diatur sendiri, mulai dari pilihan {NAMA_PRESET[state.preset].nama}. Pilih salah satu fokus di atas untuk
          kembali.
        </p>
      )}

      {tidakKonsisten && (
        <Alert className="border-transparent bg-neg-soft">
          <AlertDescription className="text-base text-neg-ink">
            Penilaianmu saling bertentangan, terutama antara &ldquo;{LABEL_KRITERIA[tidakKonsisten[0]]}&rdquo; dan
            &ldquo;{LABEL_KRITERIA[tidakKonsisten[1]]}&rdquo;. Geser lagi perbandingan yang ditandai merah sampai
            pesan ini hilang.
          </AlertDescription>
        </Alert>
      )}

      {/* tidak konsisten hanya mungkin lewat slider (preset selalu konsisten), jadi bagian ini sudah terbuka */}
      <Lipat judul="Atur sendiri">
        <div className="flex flex-col gap-4 pt-2 pb-1">
          <div className="flex flex-col gap-2">
            <p className="text-sm font-semibold">Mana yang lebih penting bagimu?</p>
            <Slider
              kiri="Atasi keluhan pelanggan"
              kanan="Pilih aksi yang ringan dikerjakan"
              nilai={nilai.level1}
              onUbah={(n) => ubahNilai({ level1: n })}
            />
          </div>
          <div className="flex flex-col gap-2">
            <p className="text-sm font-semibold">Di antara keluhan pelanggan</p>
            {PASANGAN_2A.map(([a, b], i) => (
              <Slider
                key={`${a}-${b}`}
                kiri={LABEL_KRITERIA[a]}
                kanan={LABEL_KRITERIA[b]}
                nilai={nilai.level2a[i]}
                sorot={pasanganSorot(a, b)}
                onUbah={(n) => {
                  const baru = [...nilai.level2a];
                  baru[i] = n;
                  ubahNilai({ level2a: baru });
                }}
              />
            ))}
          </div>
          <div className="flex flex-col gap-2">
            <p className="text-sm font-semibold">Di antara kemampuan usaha</p>
            <Slider
              kiri={LABEL_KRITERIA.C5}
              kanan={LABEL_KRITERIA.C6}
              nilai={nilai.level2b}
              onUbah={(n) => ubahNilai({ level2b: n })}
            />
          </div>
        </div>
      </Lipat>
    </div>
  );
}
