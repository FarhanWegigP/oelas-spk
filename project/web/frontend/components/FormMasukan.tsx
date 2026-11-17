"use client";

import { useEffect, useId, useState } from "react";
import { ChevronRight, CircleAlert, ServerOff } from "lucide-react";
import { api, PESAN_SERVER_MATI, type TempatDemo } from "@/lib/api";
import type { UlasanTempel } from "@/lib/salin";
import { fmt, fmt1 } from "@/lib/teks";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Field, FieldDescription, FieldGroup, FieldLabel, FieldLegend, FieldSet } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { Tabs, TabsContent, TabsIndicator, TabsList, TabsTrigger } from "@/components/ui/tabs";
import RubberSegment from "./RubberSegment";
import { TeksGanti } from "./bagian";
import PanelTempel from "./PanelTempel";

export type Permintaan =
  | { mode: "scraping"; url: string; periode: number | null }
  | { mode: "demo"; tempat: string }
  | { mode: "tempel"; nama: string; periode: number | null; ulasan: UlasanTempel[] };

// null = semua ulasan (tetap maksimal 1.000 ulasan terbaru)
const PERIODE: { nilai: number | null; pendek: string; panjang: string }[] = [
  { nilai: 1, pendek: "1 bln", panjang: "1 bulan" },
  { nilai: 3, pendek: "3 bln", panjang: "3 bulan" },
  { nilai: 6, pendek: "6 bln", panjang: "6 bulan" },
  { nilai: 12, pendek: "1 thn", panjang: "1 tahun" },
  { nilai: null, pendek: "Semua", panjang: "Semua" },
];
const TAB = [
  { id: "link", label: "Link Google Maps" },
  // Disembunyikan sementara untuk uji coba teman. Hapus komentar untuk menampilkan lagi.
  // { id: "tempel", label: "Salin dari Maps" },
  { id: "contoh", label: "Tempat contoh" },
] as const;
type IdTab = (typeof TAB)[number]["id"] | "tempel";

export default function FormMasukan({
  onMulai,
  mengirim,
  error,
}: {
  onMulai: (p: Permintaan) => void;
  mengirim: boolean;
  error?: string;
}) {
  const [tab, setTab] = useState<IdTab>("link");
  const [url, setUrl] = useState("");
  const [periode, setPeriode] = useState<number | null>(3);
  const [tempat, setTempat] = useState<TempatDemo[] | null>(null);
  const [catatanDemo, setCatatanDemo] = useState("");
  const [errorDemo, setErrorDemo] = useState("");
  const [server, setServer] = useState<"cek" | "hidup" | "mati">("cek");
  const id = useId();

  // Cek apakah server analisis (laptop) menyala; ulangi tiap 30 detik.
  // Kalau mati saat pertama dibuka, langsung arahkan ke tab Tempat contoh.
  useEffect(() => {
    let aktif = true;
    let pertama = true;
    const cek = async () => {
      const hidup = await api.cekServer();
      if (!aktif) return;
      setServer(hidup ? "hidup" : "mati");
      if (!hidup && pertama) setTab((t) => (t === "link" ? "contoh" : t));
      pertama = false;
    };
    cek();
    const jeda = setInterval(cek, 30000);
    return () => {
      aktif = false;
      clearInterval(jeda);
    };
  }, []);

  useEffect(() => {
    let aktif = true;
    api
      .tempatDemo()
      .then((d) => {
        if (!aktif) return;
        setTempat(d.tempat);
        setCatatanDemo(d.catatan);
      })
      .catch((e: Error) => aktif && setErrorDemo(e.message));
    return () => {
      aktif = false;
    };
  }, []);

  const urlKosong = url.trim() === "";

  return (
    <div className="mx-auto grid max-w-6xl gap-10 pt-10 sm:pt-16 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:gap-14 lg:pt-24">
      <div className="animate-masuk lg:pt-6">
        <h1 className="text-2xl font-semibold tracking-[-0.025em] sm:text-4xl sm:tracking-[-0.03em]">
          Ubah ulasan pelanggan jadi rencana aksi.
        </h1>
        <p className="mt-4 max-w-[34rem] text-base text-muted-foreground sm:text-lg sm:leading-relaxed">
          Tempel link Google Maps usaha Anda. Oelas membaca ulasan terbaru, menilai kualitas, harga, pelayanan,
          fasilitas, dan lokasi, lalu menyusun langkah perbaikan yang paling perlu didahulukan.
        </p>
      </div>

      <Card id="mulai" className="animate-masuk scroll-mt-24 gap-0 self-start py-0 shadow-pop ring-0 [animation-delay:80ms]">
        <Tabs value={tab} onValueChange={(v) => setTab(v as IdTab)}>
          <TabsList variant="line" aria-label="Sumber ulasan" className="relative h-auto w-full justify-start group-data-horizontal/tabs:h-12 gap-1 border-b border-border px-3 sm:px-4">
            {TAB.map((t) => (
              <TabsTrigger key={t.id} value={t.id} className="h-12 flex-none px-3 text-base after:hidden data-active:text-foreground">
                {t.label}
              </TabsTrigger>
            ))}
            <TabsIndicator />
          </TabsList>

          {server === "mati" && (
            <div className="px-5 pt-5 sm:px-6">
              <Alert className="border-transparent bg-muted">
                <ServerOff aria-hidden />
                <AlertTitle className="text-base">Server analisis sedang offline.</AlertTitle>
                <AlertDescription className="text-base">
                  Analisis dari link Google Maps belum bisa dipakai. Sementara ini, silakan coba tempat contoh di bawah.
                  Hasilnya sudah disiapkan sebelumnya.
                </AlertDescription>
              </Alert>
            </div>
          )}

          {error && !(server === "mati" && error === PESAN_SERVER_MATI) && (
            <div className="px-5 pt-5 sm:px-6">
              <Alert variant="destructive" className="border-transparent bg-neg-soft">
                <CircleAlert aria-hidden />
                <AlertTitle className="text-base">Analisis belum berhasil.</AlertTitle>
                <AlertDescription className="text-base">{error}</AlertDescription>
              </Alert>
            </div>
          )}

          <TabsContent value="tempel" className="p-5 sm:p-6">
            <PanelTempel mengirim={mengirim} onMulai={(p) => onMulai({ mode: "tempel", ...p })} />
          </TabsContent>

          <TabsContent value="link" className="p-5 sm:p-6">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (!urlKosong) onMulai({ mode: "scraping", url: url.trim(), periode });
              }}
            >
              <FieldGroup className="gap-6">
                <Field>
                  <FieldLabel htmlFor={`${id}-url`} className="label-bagian">
                    Link Google Maps
                  </FieldLabel>
                  <Input
                    id={`${id}-url`}
                    type="url"
                    inputMode="url"
                    value={url}
                    onChange={(e) => setUrl(e.target.value)}
                    placeholder="https://maps.app.goo.gl/…"
                    aria-describedby={`${id}-url-bantuan`}
                    autoComplete="off"
                    spellCheck={false}
                    className="h-12 bg-card px-3.5 text-[1rem] md:text-[1rem]"
                  />
                  <FieldDescription id={`${id}-url-bantuan`}>
                    Buka tempat usaha di Google Maps, pilih Bagikan, lalu salin linknya.
                  </FieldDescription>
                </Field>

                <FieldSet>
                  <FieldLegend variant="label" className="label-bagian">
                    Periode ulasan
                  </FieldLegend>
                  <RubberSegment
                    aria-label="Periode ulasan"
                    items={PERIODE.map((p) => ({
                      value: String(p.nilai ?? "semua"),
                      label: (
                        <>
                          <span className="sm:hidden">{p.pendek}</span>
                          <span className="hidden sm:inline">{p.panjang}</span>
                        </>
                      ),
                    }))}
                    value={String(periode ?? "semua")}
                    onChange={(v) => setPeriode(v === "semua" ? null : Number(v))}
                    size="lg"
                    equalSlots
                    radius={8}
                    inset={3}
                    trackColor="var(--muted)"
                    thumbColor="var(--card)"
                    textColor="var(--muted-foreground)"
                    activeTextColor="var(--foreground)"
                    className="w-full max-sm:[&_button]:px-1 max-sm:[&>div>span]:px-1"
                  />
                  <FieldDescription>
                    {periode === null
                      ? "Semua ulasan dianalisis, maksimal 1.000 ulasan terbaru."
                      : "Hanya ulasan dalam periode terakhir ini yang dianalisis."}
                  </FieldDescription>
                </FieldSet>

                <Separator />

                <Field orientation="responsive" className="gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <FieldDescription>Maksimal 1.000 ulasan terbaru atau 5 menit pengambilan.</FieldDescription>
                  <Button
                    type="submit"
                    size="lg"
                    disabled={mengirim || server === "mati"}
                    aria-disabled={urlKosong || mengirim || server === "mati"}
                    aria-describedby={urlKosong ? `${id}-url-bantuan` : undefined}
                    className="h-11 w-full px-5 text-base font-semibold sm:w-auto aria-disabled:opacity-50"
                  >
                    {mengirim && <Spinner data-icon="inline-start" />}
                    <TeksGanti teks={mengirim ? "Memulai…" : "Analisis ulasan"} />
                  </Button>
                </Field>
              </FieldGroup>
            </form>
          </TabsContent>

          <TabsContent value="contoh" className="p-5 sm:p-6">
            <p className="text-base text-muted-foreground">
              Lihat hasil analisis dari data contoh, tanpa mengambil ulasan dari Google Maps.
            </p>
            {errorDemo && (
              <Alert variant="destructive" className="mt-4 border-transparent bg-neg-soft">
                <CircleAlert aria-hidden />
                <AlertDescription className="text-base">{errorDemo}</AlertDescription>
              </Alert>
            )}
            {!tempat && !errorDemo && (
              <div role="status" aria-label="Memuat daftar tempat" className="mt-4 flex flex-col gap-2">
                {[0, 1, 2].map((i) => (
                  <Skeleton key={i} className="h-16 w-full" />
                ))}
              </div>
            )}
            {tempat && (
              <ul className="t-reveal mt-4 divide-y divide-border overflow-hidden rounded-lg ring-1 ring-border">
                {tempat.map((t) => (
                  <li key={t.nama}>
                    <button
                      type="button"
                      disabled={mengirim}
                      onClick={() => onMulai({ mode: "demo", tempat: t.nama })}
                      className="group flex min-h-16 w-full items-center justify-between gap-4 px-4 py-3 text-left outline-none transition-colors duration-150 hover:bg-muted/60 focus-visible:bg-muted/60 focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:ring-inset active:bg-muted disabled:opacity-50"
                    >
                      <span className="min-w-0">
                        <span className="block truncate text-base font-medium">{t.nama}</span>
                        <span className="mt-0.5 block text-sm text-muted-foreground tabular-nums">
                          {t.kategori} · {fmt(t.jumlah_ulasan)} ulasan · rating {fmt1(t.rata2_rating)}
                        </span>
                      </span>
                      <ChevronRight
                        aria-hidden
                        className="size-4 shrink-0 text-muted-foreground transition-[translate,color] duration-150 group-hover:translate-x-0.5 group-hover:text-primary"
                      />
                    </button>
                  </li>
                ))}
              </ul>
            )}
            {catatanDemo && <p className="mt-4 text-sm text-muted-foreground">{catatanDemo}</p>}
          </TabsContent>
        </Tabs>
      </Card>

      {/* Bukti produk: tangkapan layar hasil asli dari tempat contoh, bukan ilustrasi */}
      <section id="contoh-hasil" aria-labelledby={`${id}-judul-contoh`} className="scroll-mt-24 pt-6 lg:col-span-2 lg:pt-16">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 id={`${id}-judul-contoh`} className="text-2xl font-semibold tracking-[-0.02em]">
              Seperti ini hasilnya
            </h2>
            <p className="mt-2 max-w-[60ch] text-base text-muted-foreground">
              Sentimen tiap aspek, urutan keluhan yang paling sering muncul, dan rencana aksi lengkap dengan kutipan
              ulasan sebagai buktinya.
            </p>
          </div>
          <Button
            variant="outline"
            size="lg"
            onClick={() => {
              setTab("contoh");
              document.getElementById("mulai")?.scrollIntoView({ behavior: "smooth", block: "start" });
            }}
            className="h-11 shrink-0 px-4 text-base"
          >
            Coba dengan tempat contoh
          </Button>
        </div>
        <figure className="mt-6">
          <div className="overflow-hidden rounded-xl bg-card shadow-pop">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/contoh-hasil.webp"
              width={1600}
              height={864}
              loading="lazy"
              alt="Contoh hasil analisis Warung Kopi Klotok: ringkasan rating, sentimen per aspek, rencana aksi, dan urutan prioritas."
              className="h-auto w-full max-sm:aspect-[4/5] max-sm:object-cover max-sm:object-left-top"
            />
          </div>
          <figcaption className="mt-3 text-sm text-muted-foreground">
            Hasil asli dari tempat contoh Warung Kopi Klotok, 442 ulasan.
          </figcaption>
        </figure>
      </section>
    </div>
  );
}
