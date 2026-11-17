/**
 * Logo Oelas (draf B1): huruf "o" = cincin sentimen hijau / abu / merah,
 * sama dengan bar sentimen di dashboard. Geometri sama dengan public/logo-draf/b1-sentimen.svg.
 */
const BUSUR: [number, number, string][] = [
  [2.5, 55, "var(--color-pos)"],
  [62.5, 10, "var(--color-net)"],
  [77.5, 20, "var(--color-neg)"],
];

export function TandaOelas({ className }: { className?: string }) {
  return (
    <svg viewBox="7 7 86 86" aria-hidden className={className}>
      {BUSUR.map(([mulai, panjang, warna]) => (
        <circle
          key={mulai}
          cx="50"
          cy="50"
          r="35"
          fill="none"
          stroke={warna}
          strokeWidth="16"
          pathLength={100}
          strokeDasharray={`${panjang} 100`}
          strokeDashoffset={-mulai}
          transform="rotate(-90 50 50)"
        />
      ))}
    </svg>
  );
}

/** Wordmark: cincin menggantikan huruf o, lalu "elas". Nama dibacakan utuh untuk pembaca layar. */
export default function LogoOelas({ className }: { className?: string }) {
  return (
    <span className={`inline-flex items-baseline font-extrabold tracking-[-0.03em] ${className ?? ""}`}>
      <span className="sr-only">Oelas</span>
      <TandaOelas className="mr-[0.05em] h-[0.7em] w-auto self-center translate-y-[0.07em]" />
      <span aria-hidden>elas</span>
    </span>
  );
}
