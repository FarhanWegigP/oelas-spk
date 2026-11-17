"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, type Hasil as TipeHasil, type Job } from "@/lib/api";
import FormMasukan, { type Permintaan } from "./FormMasukan";
import Hasil from "./Hasil";
import StatusProses from "./StatusProses";
import { Button, buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import LogoOelas from "./Logo";

type Tampilan =
  | { jenis: "masukan"; error?: string }
  | { jenis: "proses"; jobId: string; mode: "demo" | "scraping"; judul: string; job: Job | null }
  | { jenis: "hasil"; hasil: TipeHasil };

const JEDA_POLLING = 2000;
const BATAS_GAGAL_POLLING = 8; // ±30 detik koneksi putus sebelum dianggap gagal

export default function Aplikasi() {
  const [tampilan, setTampilan] = useState<Tampilan>({ jenis: "masukan" });
  const [mengirim, setMengirim] = useState(false);
  const atas = useRef<HTMLDivElement>(null);

  const jobId = tampilan.jenis === "proses" ? tampilan.jobId : null;

  // Polling status job setiap 2 detik selama tampilan proses terbuka
  useEffect(() => {
    if (!jobId) return;
    let aktif = true;
    let pengatur: ReturnType<typeof setTimeout>;
    let gagalBeruntun = 0;

    const cek = async () => {
      try {
        const job = await api.job(jobId);
        gagalBeruntun = 0;
        if (!aktif) return;
        if (job.status === "selesai" && job.hasil) {
          setTampilan({ jenis: "hasil", hasil: job.hasil });
          return;
        }
        if (job.status === "gagal") {
          setTampilan({ jenis: "masukan", error: job.error ?? "Analisis gagal. Coba lagi." });
          return;
        }
        setTampilan((t) => (t.jenis === "proses" && t.jobId === jobId ? { ...t, job } : t));
        pengatur = setTimeout(cek, JEDA_POLLING);
      } catch (e) {
        if (!aktif) return;
        // koneksi ke laptop bisa putus sebentar; job tetap jalan di backend, jadi coba lagi dulu
        gagalBeruntun += 1;
        if (gagalBeruntun < BATAS_GAGAL_POLLING) {
          pengatur = setTimeout(cek, JEDA_POLLING * 2);
          return;
        }
        setTampilan({ jenis: "masukan", error: e instanceof Error ? e.message : "Terjadi kesalahan." });
      }
    };
    cek();
    return () => {
      aktif = false;
      clearTimeout(pengatur);
    };
  }, [jobId]);

  // Pindah tampilan: kembali ke atas halaman
  useEffect(() => {
    atas.current?.scrollIntoView({ block: "start" });
  }, [tampilan.jenis]);

  const mulai = useCallback(
    async (permintaan: Permintaan) => {
      setMengirim(true);
      try {
        const { job_id } =
          permintaan.mode === "demo"
            ? await api.mulaiDemo(permintaan.tempat)
            : permintaan.mode === "tempel"
              ? await api.mulaiTempel(permintaan.nama, permintaan.periode, permintaan.ulasan)
              : await api.mulaiAnalisis(permintaan.url, permintaan.periode);
        setTampilan({
          jenis: "proses",
          jobId: job_id,
          // hanya mode link yang punya tahap pengambilan ulasan
          mode: permintaan.mode === "scraping" ? "scraping" : "demo",
          judul:
            permintaan.mode === "demo"
              ? permintaan.tempat
              : permintaan.mode === "tempel"
                ? permintaan.nama
                : "Tempat dari link Google Maps",
          job: null,
        });
      } catch (e) {
        setTampilan({ jenis: "masukan", error: e instanceof Error ? e.message : "Terjadi kesalahan." });
      } finally {
        setMengirim(false);
      }
    },
    [],
  );

  const kembali = useCallback(() => setTampilan({ jenis: "masukan" }), []);

  // Navigasi ke bagian di halaman awal. Dari halaman lain: kembali ke awal dulu, lalu gulir setelah render.
  const pergiKe = (id: string) => {
    const gulir = () => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
    if (tampilan.jenis === "masukan") {
      gulir();
    } else {
      setTampilan({ jenis: "masukan" });
      setTimeout(gulir, 60);
    }
  };

  return (
    <div ref={atas} className="flex min-h-full flex-1 flex-col">
      <header className="sticky top-0 z-20 border-b border-border bg-background/90 backdrop-blur-sm">
        {/* Lebar isi navbar mengikuti halaman: halaman awal/proses dibatasi max-w-6xl (+ padding 2 x 2rem)
            supaya logo dan tombol sejajar dengan konten; halaman hasil (dashboard) tetap lebar penuh. */}
        <nav
          aria-label="Utama"
          className={cn(
            "mx-auto flex h-16 w-full items-center gap-2 px-4 sm:px-6 lg:px-8",
            tampilan.jenis !== "hasil" && "max-w-[76rem]",
          )}
        >
          <button
            type="button"
            onClick={kembali}
            aria-label="Oelas, ke halaman awal"
            className="-ml-1.5 flex min-h-11 items-center rounded-md px-1.5 outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
          >
            <LogoOelas className="text-[1.5rem]" />
          </button>

          <div className="ml-auto flex items-center gap-1 sm:gap-2">
            <a
              href="#contoh-hasil"
              onClick={(e) => {
                e.preventDefault();
                pergiKe("contoh-hasil");
              }}
              className={cn(
                buttonVariants({ variant: "ghost", size: "lg" }),
                "hidden h-10 px-3 text-base text-muted-foreground hover:text-foreground sm:inline-flex",
              )}
            >
              Contoh hasil
            </a>
            <Button
              size="lg"
              onClick={() => pergiKe("mulai")}
              className="h-10 px-4 text-base font-semibold"
            >
              Analisis tempat
            </Button>
          </div>
        </nav>
      </header>

      <main className="w-full flex-1 px-4 pb-24 sm:px-6 lg:px-8">
        {tampilan.jenis === "masukan" && (
          <FormMasukan onMulai={mulai} mengirim={mengirim} error={tampilan.error} />
        )}
        {tampilan.jenis === "proses" && (
          <StatusProses mode={tampilan.mode} judul={tampilan.judul} job={tampilan.job} onBatal={kembali} />
        )}
        {tampilan.jenis === "hasil" && <Hasil hasil={tampilan.hasil} onKembali={kembali} />}
      </main>
    </div>
  );
}
