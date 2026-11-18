"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft, Pencil, TriangleAlert } from "lucide-react";
import {
  api,
  type AksiLengkap,
  type AksiTambahan,
  type Aspek,
  type Hasil as TipeHasil,
  type HasilPeringkat,
  type HasilRencana,
  type MasukanBobot,
} from "@/lib/api";
import { PRESET_AWAL } from "@/lib/spk";
import { ALASAN_BUANG, BERHENTI_KARENA, fmt, fmt2, kalimatRentang } from "@/lib/teks";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import DaftarUlasan from "./DaftarUlasan";
import GrafikAspek from "./GrafikAspek";
import PengaturBobot, { type StateBobot } from "./PengaturBobot";
import Penilaian, { KeluhanPerAspek, type NilaiAksi } from "./Penilaian";
import { DetailPerhitungan, SeberapaYakin, UrutanAksi } from "./Peringkat";
import RencanaRinci, { type StateRencana } from "./RencanaRinci";
import { AngkaMuncul, Kartu, Lipat } from "./bagian";

const JEDA_HITUNG_MS = 300; // debounce /api/peringkat saat pemilik menggeser slider atau mengubah isian
const JEDA_POLLING_RENCANA = 1500;

/* ---------- ringkasan angka (satu strip) ---------- */

function Ringkas({ hasil }: { hasil: TipeHasil }) {
  const { jumlah, rating, scraping } = hasil;
  const dibuang = Object.entries(jumlah.dibuang).filter(([, n]) => n > 0);
  const maks = Math.max(1, ...Object.values(rating.distribusi));
  const rentang = kalimatRentang(hasil.rentang);
  return (
    <Card
      aria-label="Ringkasan angka"
      className="animate-masuk grid gap-0 py-0 [animation-delay:40ms] sm:grid-cols-2 lg:grid-cols-[1fr_1fr_1.3fr_1fr]"
    >
      <div className="border-b border-border p-5 sm:border-r lg:border-b-0">
        <p className="label-bagian">Ulasan dianalisis</p>
        <p className="mt-2 text-2xl font-semibold">
          <AngkaMuncul teks={fmt(jumlah.lolos)} />
        </p>
        <p className="mt-1 text-sm text-muted-foreground tabular-nums">
          dari {fmt(jumlah.diambil)} diambil
          {dibuang.length > 0 && <> · dibuang {dibuang.map(([k, n]) => `${fmt(n)} ${ALASAN_BUANG[k] ?? k}`).join(", ")}</>}
        </p>
      </div>
      <div className="border-b border-border p-5 lg:border-r lg:border-b-0">
        <p className="label-bagian">Rata-rata rating</p>
        <p className="mt-2 text-2xl font-semibold">
          {rating.rata2 === null ? "Belum ada" : <AngkaMuncul teks={fmt2(rating.rata2)} />}
          <span className="ml-1 text-base font-medium text-muted-foreground">/ 5</span>
        </p>
        <p className="mt-1 text-sm text-muted-foreground tabular-nums">dari {fmt(rating.jumlah_berating)} ulasan berating</p>
      </div>
      <div className="border-b border-border p-5 sm:border-r sm:border-b-0">
        <p className="label-bagian">Sebaran rating</p>
        <ul className="mt-2 flex flex-col gap-1" aria-label="Sebaran rating bintang 5 sampai 1">
          {[5, 4, 3, 2, 1].map((b) => {
            const n = rating.distribusi[String(b)] ?? 0;
            return (
              <li key={b} className="flex items-center gap-2 text-sm tabular-nums">
                <span className="w-3 text-muted-foreground">{b}</span>
                <Progress
                  value={n}
                  max={maks}
                  aria-label={`Bintang ${b}: ${n} ulasan`}
                  className="flex-1 [&_[data-slot=progress-indicator]]:bg-chart-4 [&_[data-slot=progress-track]]:h-1.5"
                />
                <span className="w-9 text-right text-muted-foreground">{fmt(n)}</span>
              </li>
            );
          })}
        </ul>
      </div>
      <div className="p-5">
        <p className="label-bagian">Pengambilan</p>
        <p className="mt-2 text-base text-muted-foreground">{BERHENTI_KARENA[scraping.berhenti_karena ?? ""] ?? "Tidak tercatat"}</p>
        {rentang && <p className="mt-1 text-sm text-muted-foreground">{rentang}.</p>}
      </div>
    </Card>
  );
}

/* ---------- isian pemilik di browser (localStorage) ---------- */

interface Isian {
  layar: "penilaian" | "hasil";
  nilai: NilaiAksi;
  dihapus: string[];
  tambahan: AksiTambahan[];
  bobot: StateBobot;
}

const KUNCI_ISIAN = (jobId: string) => `oelas-spk:isian:${jobId}`;

/** Bisa gagal (mode privat, penyimpanan diblokir): halaman tetap jalan dengan nilai awal. */
function bacaIsian(jobId: string): Isian | null {
  try {
    const teks = window.localStorage.getItem(KUNCI_ISIAN(jobId));
    return teks ? (JSON.parse(teks) as Isian) : null;
  } catch {
    return null;
  }
}

function simpanIsian(jobId: string, isian: Isian) {
  try {
    window.localStorage.setItem(KUNCI_ISIAN(jobId), JSON.stringify(isian));
  } catch {
    // penyimpanan tidak tersedia; isian hanya hilang saat refresh
  }
}

/* ---------- wadah state: penilaian -> hasil ---------- */

export default function Hasil({ jobId, hasil, onKembali }: { jobId: string; hasil: TipeHasil; onKembali: () => void }) {
  const kandidat = useMemo(() => hasil.kandidat.isi?.aksi ?? [], [hasil]);
  const bisaDinilai = hasil.kandidat.status === "ok" && kandidat.length > 0;

  // Isian pemilik disimpan di browser per analisis, supaya refresh tidak menghapusnya.
  const [tersimpan] = useState(() => bacaIsian(jobId));
  const [layar, setLayar] = useState<"penilaian" | "hasil">(tersimpan?.layar ?? "penilaian");
  const [nilai, setNilai] = useState<NilaiAksi>(() => ({
    ...Object.fromEntries(kandidat.map((a) => [a.id, { c5: a.c5_awal, c6: a.c6_awal }])),
    ...Object.fromEntries(Object.entries(tersimpan?.nilai ?? {}).filter(([id]) => kandidat.some((a) => a.id === id))),
  }));
  const [dihapus, setDihapus] = useState<string[]>(tersimpan?.dihapus ?? []);
  const [tambahan, setTambahan] = useState<AksiTambahan[]>(tersimpan?.tambahan ?? []);
  const [bobot, setBobot] = useState<StateBobot>(tersimpan?.bobot ?? { preset: PRESET_AWAL, atur: null });
  useEffect(() => {
    simpanIsian(jobId, { layar, nilai, dihapus, tambahan, bobot });
  }, [jobId, layar, nilai, dihapus, tambahan, bobot]);

  const [peringkat, setPeringkat] = useState<HasilPeringkat | null>(null);
  // Urutan valid terakhir: kalau penilaian sementara bertentangan (CR > 0,1), layar hasil tetap
  // menampilkan urutan sebelumnya sampai pemilik memperbaikinya.
  const [valid, setValid] = useState<Extract<HasilPeringkat, { valid: true }> | null>(null);
  const [errorPeringkat, setErrorPeringkat] = useState<string | null>(null);
  const [kunciTerjawab, setKunciTerjawab] = useState<string | null>(null);
  const [rencana, setRencana] = useState<Record<string, StateRencana>>({});
  const [aspekAktif, setAspekAktif] = useState<Aspek | null>(null);

  const permintaan = useMemo(() => {
    const masukanBobot: MasukanBobot = bobot.atur ?? { preset: bobot.preset };
    return {
      job_id: jobId,
      aksi: kandidat.filter((a) => !dihapus.includes(a.id)).map((a) => ({ id: a.id, ...nilai[a.id] })),
      aksi_tambahan: tambahan,
      dihapus,
      bobot: masukanBobot,
    };
  }, [jobId, kandidat, nilai, dihapus, tambahan, bobot]);

  // Hitung ulang urutan setiap isian berubah (debounce 300 ms). Jawaban untuk isian lama diabaikan.
  // "memuat" = isian sekarang belum dijawab backend.
  const kunciPermintaan = useMemo(() => JSON.stringify(permintaan), [permintaan]);
  const memuat = bisaDinilai && kunciTerjawab !== kunciPermintaan;
  const kunciTerbaru = useRef(kunciPermintaan);
  useEffect(() => {
    kunciTerbaru.current = kunciPermintaan;
    if (!bisaDinilai) return;
    const t = setTimeout(async () => {
      let jawaban: HasilPeringkat | null = null;
      let error: string | null = null;
      try {
        jawaban = await api.peringkat(JSON.parse(kunciPermintaan));
      } catch (e) {
        error = e instanceof Error ? e.message : "Urutan belum bisa dihitung.";
      }
      if (kunciTerbaru.current !== kunciPermintaan) return;
      if (jawaban) {
        setPeringkat(jawaban);
        if (jawaban.valid) setValid(jawaban);
      }
      setErrorPeringkat(error);
      setKunciTerjawab(kunciPermintaan);
    }, JEDA_HITUNG_MS);
    return () => clearTimeout(t);
  }, [kunciPermintaan, bisaDinilai]);

  // Rencana rinci: diminta saat layar hasil terbuka dan setiap kali 3 aksi teratas berubah.
  // Menunggu sampai tidak ada hitungan yang berjalan, supaya isian di server sama dengan yang tampil.
  const kunciRencana = valid
    ? valid.peringkat
        .slice(0, 3)
        .map((p) => `${p.id}:${valid.aksi[p.id].judul}`)
        .join("|")
    : "";
  const sudahDiminta = useRef(new Set<string>());
  const terpasang = useRef(true);
  useEffect(() => {
    terpasang.current = true;
    return () => {
      terpasang.current = false;
    };
  }, []);
  useEffect(() => {
    if (layar !== "hasil" || !kunciRencana || memuat || sudahDiminta.current.has(kunciRencana)) return;
    const kunci = kunciRencana;
    sudahDiminta.current.add(kunci);
    const ids = kunci.split("|").map((s) => s.split(":")[0]);
    const simpan = (s: StateRencana) => terpasang.current && setRencana((r) => ({ ...r, [kunci]: s }));
    simpan({ status: "memuat" });
    (async () => {
      try {
        const { job_id } = await api.mulaiRencana(jobId, ids);
        for (let gagal = 0; terpasang.current && gagal < 8; ) {
          await new Promise((ok) => setTimeout(ok, JEDA_POLLING_RENCANA));
          try {
            const job = await api.job<HasilRencana>(job_id);
            if (job.status === "selesai" && job.hasil) return simpan({ status: "ok", data: job.hasil });
            if (job.status === "gagal") return simpan({ status: "gagal", pesan: job.error ?? "Rencana rinci belum tersedia." });
          } catch {
            gagal += 1;
          }
        }
        simpan({ status: "gagal", pesan: "Rencana rinci belum tersedia." });
      } catch (e) {
        simpan({ status: "gagal", pesan: e instanceof Error ? e.message : "Rencana rinci belum tersedia." });
      }
    })();
  }, [layar, kunciRencana, memuat, jobId]);

  const ubahNilaiAksi = (a: AksiLengkap, n: { c5: number; c6: number }) => {
    if (a.tambahan) {
      const i = Number(a.id.slice(1)) - 1;
      setTambahan((t) => t.map((x, j) => (j === i ? { ...x, ...n } : x)));
    } else {
      setNilai((v) => ({ ...v, [a.id]: n }));
    }
  };

  const peringatan = [...hasil.peringatan];
  if (hasil.scraping.catatan) peringatan.push(hasil.scraping.catatan);

  return (
    <div className="pt-6">
      <div className="flex flex-wrap items-center gap-2">
        <Button variant="ghost" size="lg" onClick={onKembali} className="-ml-2.5 h-11 px-2.5 text-base text-muted-foreground">
          <ArrowLeft data-icon="inline-start" />
          Analisis tempat lain
        </Button>
        {layar === "hasil" && (
          <Button variant="outline" size="lg" onClick={() => setLayar("penilaian")} className="ml-auto h-11 px-3.5 text-base">
            <Pencil data-icon="inline-start" aria-hidden />
            Ubah pilihan aksi
          </Button>
        )}
      </div>

      <header className="animate-masuk mt-3">
        <h1 className="text-2xl font-semibold tracking-[-0.025em]">{hasil.tempat.nama}</h1>
        <p className="mt-1 text-base text-muted-foreground">
          {[hasil.tempat.kategori, hasil.periode_bulan ? `${hasil.periode_bulan} bulan terakhir` : "Semua ulasan yang tersedia"]
            .filter(Boolean)
            .join(" · ")}
        </p>
      </header>

      {peringatan.length > 0 && (
        <div className="animate-masuk mt-4 flex flex-col gap-2 [animation-delay:40ms]">
          {peringatan.map((p, i) => (
            <Alert key={i} className="border-transparent bg-warn-soft">
              <TriangleAlert aria-hidden className="text-warn-ink" />
              <AlertDescription className="text-base text-warn-ink">{p}</AlertDescription>
            </Alert>
          ))}
        </div>
      )}

      <div className="mt-5">
        <Ringkas hasil={hasil} />
      </div>

      <div className="mt-4">
        {layar === "penilaian" || !valid ? (
          <Penilaian
            hasil={hasil}
            nilai={nilai}
            onNilai={(id, n) => setNilai((v) => ({ ...v, [id]: n }))}
            dihapus={dihapus}
            onHapus={(id) => setDihapus((d) => [...d, id])}
            onKembalikan={(id) => setDihapus((d) => d.filter((x) => x !== id))}
            tambahan={tambahan}
            onTambah={(t) => setTambahan((x) => [...x, t])}
            onHapusTambahan={(i) => setTambahan((x) => x.filter((_, j) => j !== i))}
            bobot={bobot}
            onBobot={setBobot}
            peringkat={peringkat}
            errorPeringkat={errorPeringkat}
            memuat={memuat}
            onLihat={() => setLayar("hasil")}
          />
        ) : (
          <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_22.5rem]">
            <div className="flex flex-col gap-4">
              {errorPeringkat && (
                <Alert className="border-transparent bg-neg-soft">
                  <TriangleAlert aria-hidden className="text-neg-ink" />
                  <AlertDescription className="text-base text-neg-ink">{errorPeringkat}</AlertDescription>
                </Alert>
              )}
              <div className={memuat ? "opacity-60 transition-opacity" : "transition-opacity"} aria-busy={memuat}>
                <UrutanAksi peringkat={valid} onNilai={ubahNilaiAksi} />
              </div>
              <RencanaRinci peringkat={valid} rencana={rencana[kunciRencana]} />
              <Card className="gap-0 px-5 py-2 sm:px-6">
                <div className="divide-y divide-border">
                  <div className="py-2">
                    <SeberapaYakin peringkat={valid} />
                  </div>
                  <div className="py-2">
                    <DetailPerhitungan peringkat={valid} />
                  </div>
                </div>
              </Card>
              <DaftarUlasan hasil={hasil} aspek={aspekAktif} onAspek={setAspekAktif} />
            </div>
            {/* Layar lebar: kolom samping menempel dan punya gulir sendiri (tidak ikut halaman). */}
            <aside
              aria-label="Pengaturan dan ringkasan"
              className="flex flex-col gap-4 lg:sticky lg:top-[4.5rem] lg:-mx-1 lg:max-h-[calc(100dvh-5.5rem)] lg:overflow-y-auto lg:overscroll-contain lg:px-1 lg:pb-2"
            >
              <Kartu label="Fokus usaha" jeda={60}>
                {/* Layar sempit: isi Fokus usaha digulir di dalam kartu supaya tidak mendorong konten lain. */}
                <div className="-mx-1 max-h-[70dvh] overflow-y-auto overscroll-contain px-1 lg:max-h-none lg:overflow-visible">
                  <PengaturBobot state={bobot} onUbah={setBobot} hasilBobot={peringkat?.bobot ?? null} />
                  {peringkat && !peringkat.valid && (
                    <p className="mt-3 text-sm text-neg-ink">Urutan di samping masih memakai penilaian sebelumnya.</p>
                  )}
                </div>
              </Kartu>
              <Kartu label="Sentimen per aspek" jeda={80}>
                <GrafikAspek hasil={hasil} aktif={aspekAktif} onPilih={setAspekAktif} />
              </Kartu>
              <Kartu label="Keluhan per aspek" jeda={100}>
                <Lipat judul="Lihat rinciannya">
                  <div className="pt-1">
                    <KeluhanPerAspek hasil={hasil} />
                  </div>
                </Lipat>
              </Kartu>
            </aside>
          </div>
        )}
      </div>
    </div>
  );
}
