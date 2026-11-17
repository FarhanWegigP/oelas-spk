// Tombol "Salin ulasan Maps": dijalankan pengguna sendiri di tab Google Maps miliknya.
// Hanya membaca ulasan yang SUDAH tampil di layar: teks, rating, tanggal.
// Nama, foto, dan profil pengulas tidak dibaca.

const KODE = `(async()=>{
const K='div.jftiEf';
if(!document.querySelector(K)){alert('Buka dulu tab Ulasan sebuah tempat di Google Maps.');return}
document.querySelectorAll(K+' button.w8nwRe').forEach(b=>b.click());
await new Promise(r=>setTimeout(r,900));
const u=[...document.querySelectorAll(K)].map(k=>{
const t=k.querySelector('span.wiI7pd'),r=k.querySelector('span.kvMYJc'),a=k.querySelector('span.fzvQIb'),d=k.querySelector('span.rsqaWe,span.xRkPPb');
const m=((r&&r.getAttribute('aria-label'))||(a&&a.innerText)||'').match(/[1-5]/);
return{teks:t?t.innerText:'',rating:m?+m[0]:null,tanggal:d?d.innerText:''}});
const h=document.querySelector('h1.DUwDvf');
const s=JSON.stringify({sumber:'dari-ulasan-ke-aksi',nama_tempat:h?h.innerText:document.title.replace(' - Google Maps',''),ulasan:u});
try{await navigator.clipboard.writeText(s)}catch(e){const x=document.createElement('textarea');x.value=s;document.body.appendChild(x);x.select();document.execCommand('copy');x.remove()}
alert(u.length+' ulasan disalin. Tempel di halaman Dari Ulasan ke Aksi.')
})();`;

export const BOOKMARKLET = "javascript:" + encodeURIComponent(KODE.replace(/\n/g, ""));

export interface UlasanTempel {
  teks: string;
  rating: number | null;
  tanggal: string | null;
}

export interface Tempelan {
  nama_tempat: string | null;
  ulasan: UlasanTempel[];
  lengkap: boolean; // true = hasil tombol salin (ada rating dan tanggal)
}

const MAKS_ULASAN = 1000;

/** Terima hasil tombol salin (JSON) atau teks biasa, satu ulasan per baris. */
export function uraiTempelan(mentah: string): Tempelan {
  const teks = mentah.trim();
  if (!teks) return { nama_tempat: null, ulasan: [], lengkap: false };
  if (teks.startsWith("{")) {
    try {
      const data = JSON.parse(teks);
      if (Array.isArray(data?.ulasan)) {
        const ulasan = (data.ulasan as Record<string, unknown>[]).slice(0, MAKS_ULASAN).map((u) => {
          const rating = Number(u.rating);
          return {
            teks: typeof u.teks === "string" ? u.teks.slice(0, 8000) : "",
            rating: Number.isInteger(rating) && rating >= 1 && rating <= 5 ? rating : null,
            tanggal: typeof u.tanggal === "string" && u.tanggal ? u.tanggal.slice(0, 80) : null,
          };
        });
        return {
          nama_tempat: typeof data.nama_tempat === "string" ? data.nama_tempat.trim() : null,
          ulasan,
          lengkap: true,
        };
      }
    } catch {
      // bukan JSON yang utuh: perlakukan sebagai teks biasa
    }
  }
  const ulasan = teks
    .split(/\r?\n/)
    .map((b) => b.trim())
    .filter(Boolean)
    .slice(0, MAKS_ULASAN)
    .map((b) => ({ teks: b.slice(0, 8000), rating: null, tanggal: null }));
  return { nama_tempat: null, ulasan, lengkap: false };
}
