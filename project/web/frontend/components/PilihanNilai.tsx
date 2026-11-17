"use client";

import { useRef, type KeyboardEvent } from "react";
import { Info } from "lucide-react";
import { cn } from "@/lib/utils";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

/**
 * Pilihan 1-5 (biaya atau tenaga/waktu) sebagai radiogroup kecil.
 * Rubrik tampil sebagai tooltip pada ikon info dan sebagai title tiap tombol.
 */
export default function PilihanNilai({
  label,
  nilai,
  onUbah,
  rubrik,
  ringkas = false,
}: {
  label: string;
  nilai: number;
  onUbah: (n: number) => void;
  rubrik: string[];
  ringkas?: boolean;
}) {
  const grup = useRef<HTMLDivElement>(null);

  const tombol = (e: KeyboardEvent<HTMLDivElement>) => {
    const arah = e.key === "ArrowRight" || e.key === "ArrowUp" ? 1 : e.key === "ArrowLeft" || e.key === "ArrowDown" ? -1 : 0;
    if (!arah) return;
    e.preventDefault();
    const baru = Math.min(5, Math.max(1, nilai + arah));
    onUbah(baru);
    grup.current?.querySelector<HTMLButtonElement>(`[data-nilai="${baru}"]`)?.focus();
  };

  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-center gap-1 text-sm font-medium text-foreground">
        {label}
        <Tooltip>
          <TooltipTrigger
            aria-label={`Arti nilai ${label.toLowerCase()}`}
            className="inline-flex size-6 items-center justify-center rounded-sm text-muted-foreground outline-none hover:text-foreground focus-visible:ring-3 focus-visible:ring-ring/50"
          >
            <Info aria-hidden className="size-3.5" />
          </TooltipTrigger>
          <TooltipContent side="top" className="flex-col items-stretch gap-1 px-3 py-2.5 text-left">
            <p className="font-semibold">{label}</p>
            <ol className="flex flex-col gap-0.5">
              {rubrik.map((r, i) => (
                <li key={i} className="tabular-nums">
                  <span className="font-semibold">{i + 1}</span> {r}
                </li>
              ))}
            </ol>
          </TooltipContent>
        </Tooltip>
        {!ringkas && <span className="ml-1 font-normal text-muted-foreground">{rubrik[nilai - 1]}</span>}
      </div>
      <div
        ref={grup}
        role="radiogroup"
        aria-label={`${label}, 1 paling ringan sampai 5 paling berat`}
        onKeyDown={tombol}
        className="inline-flex w-fit gap-1 rounded-lg bg-muted p-[3px]"
      >
        {[1, 2, 3, 4, 5].map((n) => {
          const dipilih = n === nilai;
          return (
            <button
              key={n}
              type="button"
              role="radio"
              aria-checked={dipilih}
              tabIndex={dipilih ? 0 : -1}
              data-nilai={n}
              title={rubrik[n - 1]}
              onClick={() => onUbah(n)}
              className={cn(
                "size-9 rounded-md text-sm font-semibold tabular-nums outline-none transition-colors duration-150 focus-visible:ring-3 focus-visible:ring-ring/50",
                dipilih ? "bg-card text-foreground shadow-pop" : "text-muted-foreground hover:text-foreground",
              )}
            >
              {n}
            </button>
          );
        })}
      </div>
    </div>
  );
}
