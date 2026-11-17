"use client";

import { useEffect, useId, useState } from "react";
import { CircleAlert, ServerOff } from "lucide-react";
import { api, PESAN_SERVER_MATI } from "@/lib/api";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Field, FieldDescription, FieldGroup, FieldLabel, FieldLegend, FieldSet } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import { Spinner } from "@/components/ui/spinner";
import RubberSegment from "./RubberSegment";
import { TeksGanti } from "./bagian";

export interface Permintaan {
  url: string;
  periode: number | null;
}

// null = semua ulasan (tetap maksimal 1.000 ulasan terbaru). Periode 1 bulan dihapus supaya
// tren keluhan (dua paruh periode) selalu punya cukup ulasan untuk dihitung.
const PERIODE: { nilai: number | null; pendek: string; panjang: string }[] = [
  { nilai: 3, pendek: "3 bln", panjang: "3 bulan" },
  { nilai: 6, pendek: "6 bln", panjang: "6 bulan" },
  { nilai: 12, pendek: "1 thn", panjang: "1 tahun" },
  { nilai: null, pendek: "Semua", panjang: "Semua" },
];

export default function FormMasukan({
  onMulai,
  mengirim,
  error,
}: {
  onMulai: (p: Permintaan) => void;
  mengirim: boolean;
  error?: string;
}) {
  const [url, setUrl] = useState("");
  const [periode, setPeriode] = useState<number | null>(3);
  const [server, setServer] = useState<"cek" | "hidup" | "mati">("cek");
  const id = useId();

  // Cek apakah server analisis (laptop) menyala; ulangi tiap 30 detik.
  useEffect(() => {
    let aktif = true;
    const cek = async () => {
      const hidup = await api.cekServer();
      if (aktif) setServer(hidup ? "hidup" : "mati");
    };
    cek();
    const jeda = setInterval(cek, 30000);
    return () => {
      aktif = false;
      clearInterval(jeda);
    };
  }, []);

  const urlKosong = url.trim() === "";

  return (
    <div className="mx-auto grid max-w-6xl gap-10 pt-10 sm:pt-16 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:gap-14 lg:pt-24">
      <div className="animate-masuk lg:pt-6">
        <h1 className="text-2xl font-semibold tracking-[-0.025em] sm:text-4xl sm:tracking-[-0.03em]">
          Tentukan perbaikan mana yang dikerjakan dulu.
        </h1>
        <p className="mt-4 max-w-[34rem] text-base text-muted-foreground sm:text-lg sm:leading-relaxed">
          Tempel link Google Maps usaha Anda. Oelas membaca ulasan terbaru, menyusun pilihan aksi perbaikan untuk
          kualitas, harga, pelayanan, fasilitas, dan lokasi, lalu mengurutkannya sesuai keluhan pelanggan serta biaya
          dan tenaga yang Anda punya.
        </p>
      </div>

      <Card id="mulai" className="animate-masuk scroll-mt-24 gap-0 self-start py-0 shadow-pop ring-0 [animation-delay:80ms]">
        {server === "mati" && (
          <div className="px-5 pt-5 sm:px-6">
            <Alert className="border-transparent bg-muted">
              <ServerOff aria-hidden />
              <AlertTitle className="text-base">Server analisis sedang offline.</AlertTitle>
              <AlertDescription className="text-base">
                Analisis belum bisa dipakai saat ini. Coba lagi beberapa saat lagi.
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

        <form
          className="p-5 sm:p-6"
          onSubmit={(e) => {
            e.preventDefault();
            if (!urlKosong) onMulai({ url: url.trim(), periode });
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
                  : "Hanya ulasan dalam periode terakhir ini yang dianalisis. Paruh awal dan paruh akhirnya dibandingkan untuk melihat apakah keluhan makin sering."}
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
      </Card>

      {/* TODO: ganti public/contoh-hasil.webp dengan tangkapan layar dashboard Oelas SPK setelah jadi.
          Gambar sekarang masih tampilan Oelas versi sebelumnya. */}
      <section id="contoh-hasil" aria-labelledby={`${id}-judul-contoh`} className="scroll-mt-24 pt-6 lg:col-span-2 lg:pt-16">
        <div>
          <h2 id={`${id}-judul-contoh`} className="text-2xl font-semibold tracking-[-0.02em]">
            Seperti ini hasilnya
          </h2>
          <p className="mt-2 max-w-[60ch] text-base text-muted-foreground">
            Sentimen tiap aspek, keluhan yang paling sering muncul, dan aksi perbaikan lengkap dengan kutipan ulasan
            sebagai buktinya.
          </p>
        </div>
        <figure className="mt-6">
          <div className="overflow-hidden rounded-xl bg-card shadow-pop">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/contoh-hasil.webp"
              width={1600}
              height={864}
              loading="lazy"
              alt="Contoh hasil analisis Warung Kopi Klotok: ringkasan rating, sentimen per aspek, rencana aksi, dan urutan keluhan."
              className="h-auto w-full max-sm:aspect-[4/5] max-sm:object-cover max-sm:object-left-top"
            />
          </div>
          <figcaption className="mt-3 text-sm text-muted-foreground">
            Hasil asli dari Warung Kopi Klotok, 442 ulasan, pada tampilan versi sebelumnya.
          </figcaption>
        </figure>
      </section>
    </div>
  );
}
