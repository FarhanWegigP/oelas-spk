"use client";

import { useEffect, useId, useMemo, useRef, useState } from "react";
import { BOOKMARKLET, uraiTempelan, type UlasanTempel } from "@/lib/salin";
import { fmt } from "@/lib/teks";

const PERIODE: { nilai: number | null; label: string }[] = [
  { nilai: null, label: "Semua" },
  { nilai: 1, label: "1 bulan" },
  { nilai: 3, label: "3 bulan" },
  { nilai: 6, label: "6 bulan" },
  { nilai: 12, label: "12 bulan" },
];

export default function PanelTempel({
  onMulai,
  mengirim,
}: {
  onMulai: (p: { nama: string; periode: number | null; ulasan: UlasanTempel[] }) => void;
  mengirim: boolean;
}) {
  const id = useId();
  const [mentah, setMentah] = useState("");
  const [nama, setNama] = useState("");
  const [periode, setPeriode] = useState<number | null>(3);
  const tombolSalin = useRef<HTMLAnchorElement>(null);

  // React menolak href "javascript:" di JSX, jadi dipasang langsung ke elemen
  useEffect(() => {
    tombolSalin.current?.setAttribute("href", BOOKMARKLET);
  }, []);

  const tempelan = useMemo(() => uraiTempelan(mentah), [mentah]);
  const berteks = tempelan.ulasan.filter((u) => u.teks.trim()).length;
  const siap = berteks > 0 && nama.trim() !== "";

  return (
    <div className="space-y-6">
      <ol className="space-y-3 text-[15px] leading-relaxed text-muted-foreground">
        <li className="flex gap-3">
          <span className="w-4 shrink-0 font-medium text-muted-foreground tabular-nums">1</span>
          <span>
            Seret tombol ini ke bilah bookmark browser Anda (cukup sekali):{" "}
            <a
              ref={tombolSalin}
              onClick={(e) => e.preventDefault()}
              draggable
              title="Seret ke bilah bookmark"
              className="inline-flex min-h-9 cursor-grab items-center gap-1.5 rounded-lg bg-foreground px-3 align-middle text-sm font-semibold text-background active:cursor-grabbing"
            >
              <svg aria-hidden viewBox="0 0 16 16" className="size-3.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M4 2.5h8v11l-4-3-4 3z" />
              </svg>
              Salin ulasan Maps
            </a>
            <span className="mt-1 block text-sm text-muted-foreground">
              Bilah bookmark belum terlihat? Tekan Ctrl + Shift + B.
            </span>
          </span>
        </li>
        <li className="flex gap-3">
          <span className="w-4 shrink-0 font-medium text-muted-foreground tabular-nums">2</span>
          <span>
            Buka tempat usaha di Google Maps, pilih tab Ulasan, urutkan &ldquo;Terbaru&rdquo;, lalu gulir ke bawah
            sampai ulasan yang ingin dianalisis tampil.
          </span>
        </li>
        <li className="flex gap-3">
          <span className="w-4 shrink-0 font-medium text-muted-foreground tabular-nums">3</span>
          <span>Klik bookmark &ldquo;Salin ulasan Maps&rdquo;, lalu tempel hasilnya di kotak di bawah.</span>
        </li>
      </ol>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (siap) onMulai({ nama: nama.trim(), periode, ulasan: tempelan.ulasan });
        }}
        className="space-y-6"
      >
        <div>
          <label htmlFor={`${id}-ulasan`} className="text-[15px] font-medium">
            Ulasan
          </label>
          <textarea
            id={`${id}-ulasan`}
            value={mentah}
            onChange={(e) => {
              const isi = e.target.value;
              setMentah(isi);
              const hasil = uraiTempelan(isi);
              if (hasil.nama_tempat) setNama(hasil.nama_tempat);
            }}
            rows={5}
            spellCheck={false}
            placeholder="Tempel di sini (Ctrl + V)"
            aria-describedby={`${id}-ulasan-status`}
            className="mt-2 w-full resize-y rounded-xl bg-card px-4 py-3 text-[15px] leading-relaxed shadow-[0_0_0_1px_var(--color-border)] transition-shadow duration-150 placeholder:text-muted-foreground/70 hover:shadow-[0_0_0_1px_var(--color-muted-foreground)] focus:shadow-[0_0_0_2px_var(--color-foreground)] focus:outline-none"
          />
          <p id={`${id}-ulasan-status`} role="status" className="mt-2 text-sm text-muted-foreground tabular-nums">
            {tempelan.ulasan.length === 0
              ? "Bisa juga mengetik atau menempel teks biasa, satu ulasan per baris."
              : tempelan.lengkap
                ? `${fmt(tempelan.ulasan.length)} ulasan terbaca (${fmt(berteks)} berisi teks), lengkap dengan rating dan tanggal.`
                : `${fmt(berteks)} ulasan terbaca, tanpa rating dan tanggal.`}
          </p>
        </div>

        <div>
          <label htmlFor={`${id}-nama`} className="text-[15px] font-medium">
            Nama tempat
          </label>
          <input
            id={`${id}-nama`}
            type="text"
            value={nama}
            onChange={(e) => setNama(e.target.value)}
            maxLength={200}
            autoComplete="off"
            placeholder="Terisi otomatis dari hasil salin"
            className="mt-2 h-12 w-full rounded-xl bg-card px-4 text-base shadow-[0_0_0_1px_var(--color-border)] transition-shadow duration-150 placeholder:text-muted-foreground/70 hover:shadow-[0_0_0_1px_var(--color-muted-foreground)] focus:shadow-[0_0_0_2px_var(--color-foreground)] focus:outline-none"
          />
        </div>

        <fieldset>
          <legend className="text-[15px] font-medium">Periode ulasan</legend>
          <div className="mt-2 grid grid-cols-3 gap-2 sm:grid-cols-5">
            {PERIODE.map((p) => (
              <label
                key={p.label}
                className="relative flex min-h-12 cursor-pointer items-center justify-center rounded-xl text-[15px] font-medium text-muted-foreground shadow-[0_0_0_1px_var(--color-border)] transition-[background-color,color,box-shadow] duration-150 hover:shadow-[0_0_0_1px_var(--color-muted-foreground)] has-checked:bg-foreground has-checked:text-background has-checked:shadow-none has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring"
              >
                <input
                  type="radio"
                  name={`${id}-periode`}
                  checked={periode === p.nilai}
                  onChange={() => setPeriode(p.nilai)}
                  className="sr-only"
                />
                {p.label}
              </label>
            ))}
          </div>
        </fieldset>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-sm text-muted-foreground">
            Yang disalin hanya teks, rating, dan tanggal. Nama pengulas tidak ikut.
          </p>
          <button
            type="submit"
            disabled={mengirim}
            aria-disabled={!siap || mengirim}
            className={`min-h-12 rounded-xl bg-foreground px-6 text-base font-semibold text-background transition-[scale,opacity] duration-150 active:scale-[0.96] ${
              !siap || mengirim ? "opacity-40" : ""
            }`}
          >
            {mengirim ? "Memulai…" : "Analisis"}
          </button>
        </div>
      </form>
    </div>
  );
}
