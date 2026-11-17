"use client";

import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { ChevronDown, Frown, Meh, Smile } from "lucide-react";
import type { Aspek, Kelas } from "@/lib/api";
import { NAMA_ASPEK } from "@/lib/teks";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";

export type Sentimen = Exclude<Kelas, "none">;

/** Kartu bagian: Card shadcn dengan judul besar (bagian utama) atau label kapital (panel samping). */
export function Kartu({
  judul,
  label,
  keterangan,
  aksi,
  children,
  className,
  jeda = 0,
  id,
}: {
  judul?: string;
  label?: string;
  keterangan?: string;
  aksi?: ReactNode;
  children: ReactNode;
  className?: string;
  jeda?: number;
  id?: string;
}) {
  const adaKepala = judul || label;
  return (
    <Card
      id={id}
      className={cn("animate-masuk gap-4 py-5 [--card-spacing:--spacing(5)] sm:[--card-spacing:--spacing(6)]", className)}
      style={{ animationDelay: `${Math.min(jeda, 150)}ms` }}
    >
      {adaKepala && (
        <CardHeader>
          <CardTitle>
            <h2 className={judul ? "text-lg font-semibold tracking-[-0.01em]" : "label-bagian"}>{judul ?? label}</h2>
          </CardTitle>
          {keterangan && <CardDescription>{keterangan}</CardDescription>}
          {aksi && <CardAction>{aksi}</CardAction>}
        </CardHeader>
      )}
      <CardContent>{children}</CardContent>
    </Card>
  );
}

export const GAYA_SENTIMEN: Record<Sentimen, { nama: string; isi: string; tinta: string; lembut: string }> = {
  positif: { nama: "Positif", isi: "bg-pos", tinta: "text-pos-ink", lembut: "bg-pos-soft" },
  netral: { nama: "Netral", isi: "bg-net", tinta: "text-muted-foreground", lembut: "bg-net-soft" },
  negatif: { nama: "Negatif", isi: "bg-neg", tinta: "text-neg-ink", lembut: "bg-neg-soft" },
};

const IKON = { positif: Smile, netral: Meh, negatif: Frown } as const;

/** Wajah lucide sebagai penanda sentimen selain warna (pola chip di referensi). */
export function IkonSentimen({ kelas, className }: { kelas: Sentimen; className?: string }) {
  const Ikon = IKON[kelas];
  return <Ikon aria-hidden className={cn("size-3.5 shrink-0", className)} />;
}

/** Chip aspek + sentimen dengan Badge shadcn. Sentimen juga dibacakan untuk pembaca layar. */
export function ChipAspek({ aspek, kelas }: { aspek: Aspek; kelas: Sentimen }) {
  const g = GAYA_SENTIMEN[kelas];
  return (
    <Badge variant="outline" className={cn("h-6 gap-1 rounded-sm border-transparent px-1.5 text-sm", g.lembut, g.tinta)}>
      <IkonSentimen kelas={kelas} />
      {NAMA_ASPEK[aspek]}
      <span className="sr-only">: {kelas}</span>
    </Badge>
  );
}

export function Kutipan({ children }: { children: ReactNode }) {
  return <blockquote className="border-l-2 border-input py-0.5 pl-3 text-base text-muted-foreground">“{children}”</blockquote>;
}

/**
 * Bagian buka-tutup: Collapsible shadcn + animasi "accordion expand" transitions.dev
 * (tinggi, opacity, blur; chevron membalik).
 */
export function Lipat({
  judul,
  children,
  className,
  pemicu,
}: {
  judul: ReactNode;
  children: ReactNode;
  className?: string;
  pemicu?: string;
}) {
  return (
    <Collapsible className={className}>
      <CollapsibleTrigger
        className={cn(
          "-ml-1 inline-flex min-h-11 items-center gap-1.5 rounded-sm px-1 text-left text-base font-medium text-primary outline-none transition-colors duration-150 hover:text-primary-hover focus-visible:ring-3 focus-visible:ring-ring/50",
          pemicu,
        )}
      >
        <ChevronDown aria-hidden className="t-acc-chevron size-4 shrink-0" />
        {judul}
      </CollapsibleTrigger>
      <CollapsibleContent className="t-acc-panel">{children}</CollapsibleContent>
    </Collapsible>
  );
}

/** "Number pop-in" transitions.dev: tiap karakter masuk dari bawah dengan blur; dua terakhir menyusul. */
export function AngkaMuncul({ teks, className }: { teks: string; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.classList.remove("is-animating");
    void el.offsetHeight;
    el.classList.add("is-animating");
  }, [teks]);
  const huruf = teks.split("");
  return (
    <span ref={ref} className={cn("t-digit-group tabular-nums", className)}>
      <span className="sr-only">{teks}</span>
      {huruf.map((h, i) => (
        <span
          key={`${i}-${h}`}
          aria-hidden
          className="t-digit"
          data-stagger={i === huruf.length - 2 ? "1" : i === huruf.length - 1 ? "2" : undefined}
        >
          {h}
        </span>
      ))}
    </span>
  );
}

/** "Text states swap" transitions.dev: teks lama naik + blur keluar, teks baru masuk dari bawah. */
export function TeksGanti({ teks }: { teks: string }) {
  const [tampil, setTampil] = useState(teks);
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    if (teks === tampil) return;
    const el = ref.current;
    if (!el) return;
    el.classList.add("is-exit");
    const t = setTimeout(() => {
      setTampil(teks);
      el.classList.remove("is-exit");
      el.classList.add("is-enter-start");
      void el.offsetHeight;
      requestAnimationFrame(() => el.classList.remove("is-enter-start"));
    }, 150);
    return () => clearTimeout(t);
  }, [teks, tampil]);
  return (
    <span ref={ref} className="t-text-swap">
      {tampil}
    </span>
  );
}

/** "Thinking states" transitions.dev: baris status berkilau dan berganti dengan gerak naik + blur. */
export function BarisBerpikir({ teks, className }: { teks: string; className?: string }) {
  const [tampil, setTampil] = useState(teks);
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    if (teks === tampil) return;
    const el = ref.current;
    if (!el) return;
    el.classList.add("is-exit");
    const t = setTimeout(() => {
      setTampil(teks);
      el.classList.remove("is-exit");
      el.classList.add("is-enter-start");
      void el.offsetHeight;
      requestAnimationFrame(() => el.classList.remove("is-enter-start"));
    }, 200);
    return () => clearTimeout(t);
  }, [teks, tampil]);
  return (
    <span className={cn("t-think", className)}>
      <span ref={ref} className="t-think-text" data-text={tampil}>
        {tampil}
      </span>
    </span>
  );
}
