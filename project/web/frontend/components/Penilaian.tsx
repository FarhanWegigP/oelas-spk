"use client";

import { useId, useState } from "react";
import { ArrowRight, CircleAlert, Plus, RotateCcw, Trash2, TriangleAlert } from "lucide-react";
import type { Aspek, AksiTambahan, Hasil, HasilPeringkat, KandidatAksi } from "@/lib/api";
import { RUBRIK_BIAYA, RUBRIK_TENAGA } from "@/lib/spk";
import { NAMA_ASPEK, kalimatKeparahan, kalimatRating, kalimatTren } from "@/lib/teks";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Field, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Spinner } from "@/components/ui/spinner";
import GrafikAspek from "./GrafikAspek";
import PengaturBobot, { type StateBobot } from "./PengaturBobot";
import PilihanNilai from "./PilihanNilai";
import { Kartu, Kutipan, Lipat } from "./bagian";

export type NilaiAksi = Record<string, { c5: number; c6: number }>;

/** C1-C4 dalam bahasa awam, per aspek cukup data. */
export function KeluhanPerAspek({ hasil }: { hasil: Hasil }) {
  const daftar = hasil.urutan_aspek.filter((a) => hasil.cukup_data[a]);
  return (
    <ul className="divide-y divide-border border-y border-border">
      {daftar.map((a) => {
        const k = hasil.kriteria[a];
        return (
          <li key={a} className="py-3">
            <p className="text-base font-semibold">{NAMA_ASPEK[a]}</p>
            <ul className="mt-1 flex list-disc flex-col gap-0.5 pl-5 text-base text-muted-foreground marker:text-border">
              <li>{kalimatKeparahan(k, NAMA_ASPEK[a])}</li>
              {k.N > 0 && <li>{kalimatTren(k)}</li>}
              {k.N > 0 && <li>{kalimatRating(k, NAMA_ASPEK[a])}</li>}
            </ul>
          </li>
        );
      })}
      {daftar.length === 0 && <li className="py-3 text-base text-muted-foreground">Belum ada aspek dengan data yang cukup.</li>}
    </ul>
  );
}

function KartuAksi({
  aksi,
  nilai,
  onNilai,
  onHapus,
}: {
  aksi: KandidatAksi;
  nilai: { c5: number; c6: number };
  onNilai: (n: { c5: number; c6: number }) => void;
  onHapus: () => void;
}) {
  return (
    <li className="rounded-lg p-4 ring-1 ring-border">
      <div className="flex items-start justify-between gap-3">
        <h4 className="text-base font-semibold sm:text-lg">{aksi.judul}</h4>
        <Button
          variant="ghost"
          size="icon"
          onClick={onHapus}
          aria-label={`Hapus aksi ${aksi.judul}`}
          className="-mt-1 -mr-2 size-10 shrink-0 text-muted-foreground hover:text-neg-ink"
        >
          <Trash2 aria-hidden />
        </Button>
      </div>
      <p className="mt-1 text-base text-muted-foreground">{aksi.masalah}</p>
      <Lipat
        className="mt-1"
        judul={
          <>
            Bukti dan cara cek
            <span className="text-sm font-normal whitespace-nowrap text-muted-foreground tabular-nums">
              · {aksi.dasar_ulasan.length} kutipan
            </span>
          </>
        }
      >
        <div className="flex flex-col gap-3 pt-1 pb-1 pl-6">
          {aksi.indikator && <p className="text-base text-muted-foreground">Cara cek: {aksi.indikator}</p>}
          {aksi.dasar_ulasan.map((k, i) => (
            <Kutipan key={i}>{k}</Kutipan>
          ))}
        </div>
      </Lipat>
      <div className="mt-3 grid gap-4 sm:grid-cols-2">
        <PilihanNilai label="Biaya" nilai={nilai.c5} rubrik={RUBRIK_BIAYA} onUbah={(c5) => onNilai({ ...nilai, c5 })} />
        <PilihanNilai
          label="Tenaga/waktu"
          nilai={nilai.c6}
          rubrik={RUBRIK_TENAGA}
          onUbah={(c6) => onNilai({ ...nilai, c6 })}
        />
      </div>
    </li>
  );
}

function FormTambah({ aspekTersedia, onTambah }: { aspekTersedia: Aspek[]; onTambah: (t: AksiTambahan) => void }) {
  const id = useId();
  const [judul, setJudul] = useState("");
  const [aspek, setAspek] = useState<Aspek | null>(aspekTersedia[0] ?? null);
  const [c5, setC5] = useState(2);
  const [c6, setC6] = useState(2);
  const pilihan = aspekTersedia.map((a) => ({ value: a, label: NAMA_ASPEK[a] }));
  if (!aspek) return null;
  return (
    <form
      className="flex flex-col gap-4 rounded-lg bg-muted/50 p-4"
      onSubmit={(e) => {
        e.preventDefault();
        if (!judul.trim()) return;
        onTambah({ judul: judul.trim(), aspek, c5, c6 });
        setJudul("");
      }}
    >
      <div className="grid gap-4 sm:grid-cols-[minmax(0,1fr)_14rem]">
        <Field>
          <FieldLabel htmlFor={`${id}-judul`}>Aksi</FieldLabel>
          <Input
            id={`${id}-judul`}
            value={judul}
            maxLength={120}
            onChange={(e) => setJudul(e.target.value)}
            placeholder="Misalnya: pasang kipas angin di ruang makan"
            className="h-11 bg-card text-base md:text-base"
          />
        </Field>
        <Field>
          <FieldLabel>Aspek yang diperbaiki</FieldLabel>
          <Select items={pilihan} value={aspek} onValueChange={(v) => v && setAspek(v as Aspek)}>
            <SelectTrigger aria-label="Aspek yang diperbaiki" className="h-11 w-full bg-card text-base">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectGroup>
                {pilihan.map((p) => (
                  <SelectItem key={p.value} value={p.value}>
                    {p.label}
                  </SelectItem>
                ))}
              </SelectGroup>
            </SelectContent>
          </Select>
        </Field>
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <PilihanNilai label="Biaya" nilai={c5} rubrik={RUBRIK_BIAYA} onUbah={setC5} />
        <PilihanNilai label="Tenaga/waktu" nilai={c6} rubrik={RUBRIK_TENAGA} onUbah={setC6} />
      </div>
      <Button type="submit" variant="outline" size="lg" disabled={!judul.trim()} className="h-11 self-start px-4 text-base">
        <Plus data-icon="inline-start" />
        Tambahkan
      </Button>
    </form>
  );
}

export interface PropsPenilaian {
  hasil: Hasil;
  nilai: NilaiAksi;
  onNilai: (id: string, n: { c5: number; c6: number }) => void;
  dihapus: string[];
  onHapus: (id: string) => void;
  onKembalikan: (id: string) => void;
  tambahan: AksiTambahan[];
  onTambah: (t: AksiTambahan) => void;
  onHapusTambahan: (i: number) => void;
  bobot: StateBobot;
  onBobot: (b: StateBobot) => void;
  peringkat: HasilPeringkat | null;
  errorPeringkat: string | null;
  memuat: boolean;
  onLihat: () => void;
}

export default function Penilaian(p: PropsPenilaian) {
  const { hasil } = p;
  const isi = hasil.kandidat.isi;
  const kandidat = isi?.aksi ?? [];
  const aspekCukup = hasil.urutan_aspek.filter((a) => hasil.cukup_data[a]);
  const aktif = kandidat.filter((a) => !p.dihapus.includes(a.id));
  const jumlahAksi = aktif.length + p.tambahan.length;
  const bisaLihat = !!p.peringkat?.valid && !p.errorPeringkat && !p.memuat;

  return (
    <div className="flex flex-col gap-4">
      <div className="grid items-start gap-4 lg:grid-cols-[22rem_minmax(0,1fr)]">
        <Kartu label="Sentimen per aspek" jeda={40}>
          <GrafikAspek hasil={hasil} />
        </Kartu>
        <Kartu
          judul="Keluhan per aspek"
          keterangan="Dihitung dari ulasan yang sudah dibaca otomatis. Penilaian otomatis bisa keliru."
          jeda={60}
        >
          {isi?.ringkasan && <p className="mb-4 text-base text-muted-foreground">{isi.ringkasan}</p>}
          <KeluhanPerAspek hasil={hasil} />
        </Kartu>
      </div>

      {hasil.kandidat.status !== "ok" || !isi ? (
        <Alert className="border-transparent bg-warn-soft">
          <TriangleAlert aria-hidden className="text-warn-ink" />
          <AlertDescription className="text-base text-warn-ink">
            {hasil.kandidat.pesan ?? "Kandidat aksi belum bisa disusun saat ini."} Urutan aksi belum bisa dihitung,
            tetapi ringkasan keluhan di atas tetap bisa dipakai.
          </AlertDescription>
        </Alert>
      ) : (
        <>
          <Kartu
            judul="Pilihan aksi"
            keterangan="Isi perkiraan biaya dan tenaga untuk tiap aksi. Nilai awal hanya usulan; sesuaikan dengan keadaan usahamu."
            jeda={80}
          >
            <div className="flex flex-col gap-6">
              {aspekCukup
                .filter((a) => kandidat.some((k) => k.aspek === a))
                .map((a) => {
                  const daftar = aktif.filter((k) => k.aspek === a);
                  return (
                    <section key={a} aria-label={NAMA_ASPEK[a]}>
                      <h3 className="label-bagian">{NAMA_ASPEK[a]}</h3>
                      {daftar.length === 0 ? (
                        <p className="mt-2 text-base text-muted-foreground">Semua aksi untuk aspek ini dihapus.</p>
                      ) : (
                        <ul className="mt-2 flex flex-col gap-3">
                          {daftar.map((k) => (
                            <KartuAksi
                              key={k.id}
                              aksi={k}
                              nilai={p.nilai[k.id]}
                              onNilai={(n) => p.onNilai(k.id, n)}
                              onHapus={() => p.onHapus(k.id)}
                            />
                          ))}
                        </ul>
                      )}
                    </section>
                  );
                })}

              {p.tambahan.length > 0 && (
                <section aria-label="Aksi tambahanmu">
                  <h3 className="label-bagian">Aksi tambahanmu</h3>
                  <ul className="mt-2 flex flex-col gap-2">
                    {p.tambahan.map((t, i) => (
                      <li key={i} className="flex items-center justify-between gap-3 rounded-lg px-4 py-3 ring-1 ring-border">
                        <span className="min-w-0">
                          <span className="block text-base font-medium">{t.judul}</span>
                          <span className="block text-sm text-muted-foreground tabular-nums">
                            {NAMA_ASPEK[t.aspek]} · biaya {t.c5} · tenaga {t.c6}
                          </span>
                        </span>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => p.onHapusTambahan(i)}
                          aria-label={`Hapus aksi ${t.judul}`}
                          className="size-10 shrink-0 text-muted-foreground hover:text-neg-ink"
                        >
                          <Trash2 aria-hidden />
                        </Button>
                      </li>
                    ))}
                  </ul>
                </section>
              )}

              {p.dihapus.length > 0 && (
                <section aria-label="Aksi yang dihapus">
                  <h3 className="label-bagian">Dihapus</h3>
                  <ul className="mt-2 flex flex-wrap gap-2">
                    {kandidat
                      .filter((k) => p.dihapus.includes(k.id))
                      .map((k) => (
                        <li key={k.id}>
                          <Button variant="outline" onClick={() => p.onKembalikan(k.id)} className="h-9 text-sm">
                            <RotateCcw data-icon="inline-start" aria-hidden />
                            {k.judul}
                            <span className="sr-only"> (kembalikan)</span>
                          </Button>
                        </li>
                      ))}
                  </ul>
                </section>
              )}

              <Lipat judul="Tambah aksi sendiri">
                <div className="pt-2">
                  <FormTambah aspekTersedia={aspekCukup} onTambah={p.onTambah} />
                </div>
              </Lipat>
            </div>
          </Kartu>

          <Kartu
            judul="Apa fokus usahamu sekarang?"
            keterangan="Pilihan ini menentukan seberapa besar keluhan pelanggan dibanding biaya dan tenaga ikut menentukan urutan."
            jeda={100}
          >
            <PengaturBobot state={p.bobot} onUbah={p.onBobot} hasilBobot={p.peringkat?.bobot ?? null} />
          </Kartu>

          <div className="sticky bottom-0 z-10 -mx-4 border-t border-border bg-background/95 px-4 py-3 backdrop-blur-sm sm:-mx-6 sm:px-6 lg:-mx-8 lg:px-8">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <p role="status" className="text-sm text-muted-foreground">
                {p.errorPeringkat ? (
                  <span className="inline-flex items-center gap-1.5 text-neg-ink">
                    <CircleAlert aria-hidden className="size-4" />
                    {p.errorPeringkat}
                  </span>
                ) : p.peringkat && !p.peringkat.valid ? (
                  "Perbaiki dulu perbandingan yang saling bertentangan."
                ) : (
                  `${jumlahAksi} aksi akan diurutkan.`
                )}
              </p>
              <Button
                size="lg"
                onClick={p.onLihat}
                disabled={!bisaLihat}
                className="h-11 px-5 text-base font-semibold"
              >
                {p.memuat && <Spinner data-icon="inline-start" />}
                Lihat urutan aksi
                {!p.memuat && <ArrowRight data-icon="inline-end" aria-hidden />}
              </Button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
