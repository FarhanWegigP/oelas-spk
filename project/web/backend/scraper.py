"""Scraper ulasan Google Maps (Playwright, bukan API).

Pemakaian:
    python scraper.py <url> --periode 3 --out hasil.json [--headful]

Yang diambil HANYA teks ulasan, rating, dan tanggal relatif.
Nama pengulas, foto, dan URL profil tidak dibaca dan tidak disimpan.

Baris yang ditulis ke stdout (dibaca backend):
    TEMPAT <nama>     nama tempat sudah diketahui
    PROGRES <n>       jumlah ulasan terkumpul sejauh ini
    GAGAL <pesan>     scraping gagal (exit code 1)
"""

import argparse
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

from tanggal import umur_hari

# ---------- Selector (sering berubah; semua dikumpulkan di sini) ----------
SEL_NAMA_TEMPAT = ["h1.DUwDvf", "div[role='main'] h1"]
SEL_KATEGORI = ["button.DkEaL", "button[jsaction*='category']"]
SEL_TAB_ULASAN = [
    "button[role='tab'][aria-label*='Ulasan']",
    "button[role='tab'][aria-label*='Reviews']",
    "button[role='tab']:has-text('Ulasan')",
    "button[role='tab']:has-text('Reviews')",
]
SEL_TOMBOL_URUTKAN = [
    "button[aria-label='Urutkan ulasan']",
    "button[aria-label='Sort reviews']",
    "button[data-value='Urutkan']",
    "button[data-value='Sort']",
    "button[aria-label*='Urutkan']",
    "button[aria-label*='Sort']",
]
SEL_PILIHAN_TERBARU = [
    "[role='menuitemradio']:has-text('Terbaru')",
    "[role='menuitemradio']:has-text('Newest')",
    "[role='menuitemradio'][data-index='1']",
]
SEL_TOLAK_COOKIE = [
    "button[aria-label='Tolak semua']",
    "button[aria-label='Reject all']",
    "button:has-text('Tolak semua')",
    "button:has-text('Reject all')",
]
# Google Maps mewajibkan login untuk mengurutkan dan membaca semua ulasan.
# Scraper TIDAK mencoba melewati dialog ini; ia berhenti dan melapor.
SEL_DIALOG_LOGIN = [
    "[role='dialog']:has-text('Login untuk')",
    "[role='dialog']:has-text('Sign in to')",
    "div:has-text('Login untuk menikmati fitur terbaik') >> nth=-1",
]
# Pesan untuk pengguna web. Login Google adalah tugas admin server (python scraper.py --login),
# bukan tugas pengguna, jadi pesan ini hanya mengarahkan ke tab cadangan.
PESAN_WAJIB_LOGIN = ("Pengambilan ulasan dari Google Maps sedang tidak tersedia. "
                     "Coba lagi nanti, atau lihat dulu hasil di tab Tempat contoh.")
COOKIE_LOGIN = ("SID", "__Secure-1PSID")
# dipakai di dalam JavaScript halaman
SEL_KARTU_ULASAN = "div.jftiEf, div[data-review-id][aria-label]"
SEL_TEKS = "span.wiI7pd"
SEL_RATING = "span.kvMYJc, span[role='img'][aria-label*='bintang'], span[role='img'][aria-label*='star']"
SEL_RATING_ANGKA = "span.fzvQIb"          # format "5/5" (hotel)
SEL_TANGGAL = "span.rsqaWe, span.xRkPPb"
SEL_LAINNYA = "button.w8nwRe, button[aria-label='Lihat lainnya'], button[aria-label='See more']"

# ---------- Batas ----------
REM_ULASAN = 1000
REM_DETIK = 300
JEDA_MIN, JEDA_MAKS = 1.0, 2.0     # jeda antar scroll/klik
MAKS_SCROLL_KOSONG = 5             # scroll tanpa ulasan baru sebelum dianggap habis

JS_BUKA_LAINNYA = """
([selKartu, selLainnya]) => {
  let n = 0;
  for (const kartu of document.querySelectorAll(selKartu)) {
    for (const b of kartu.querySelectorAll(selLainnya)) { b.click(); n++; }
  }
  return n;
}
"""

# Hanya membaca teks, rating, dan tanggal. Tidak menyentuh nama/foto/profil pengulas.
JS_AMBIL = """
([selKartu, selTeks, selRating, selRatingAngka, selTanggal, mulai]) => {
  const kartu = [...document.querySelectorAll(selKartu)]
    .filter((k) => !k.parentElement.closest(selKartu));
  return kartu.slice(mulai).map((k) => {
    const teks = k.querySelector(selTeks);
    const rating = k.querySelector(selRating);
    const ratingAngka = k.querySelector(selRatingAngka);
    const tanggal = k.querySelector(selTanggal);
    return {
      teks: teks ? teks.innerText : "",
      rating: rating ? rating.getAttribute("aria-label") : (ratingAngka ? ratingAngka.innerText : ""),
      tanggal: tanggal ? tanggal.innerText : "",
    };
  });
}
"""

JS_SCROLL = """
(selKartu) => {
  const kartu = document.querySelectorAll(selKartu);
  if (!kartu.length) return false;
  let el = kartu[kartu.length - 1].parentElement;
  while (el && el !== document.body) {
    const gaya = getComputedStyle(el);
    if ((gaya.overflowY === "auto" || gaya.overflowY === "scroll") && el.scrollHeight > el.clientHeight) {
      el.scrollTop = el.scrollHeight;   // scroll panel ulasan, bukan halaman
      return true;
    }
    el = el.parentElement;
  }
  kartu[kartu.length - 1].scrollIntoView();
  return true;
}
"""


class GagalScraping(Exception):
    pass


# Profil browser tempat sesi login Google disimpan (folder tmp/ tidak di-commit).
# Login dilakukan manual oleh pemilik akun; scraper tidak pernah membaca kata sandi
# dan tidak menyalin cookie ke mana pun.
PROFIL_DIR = Path(__file__).resolve().parent / "tmp" / "profil-browser"

# Mode utama: Chrome asli dengan profil khusus + port debugging.
# Chrome dijalankan biasa (bukan oleh Playwright), jadi login Google diterima.
# Scraper lalu menyambung ke Chrome itu lewat CDP dan membuka satu tab sendiri.
CHROME_PROFIL_DIR = Path(__file__).resolve().parent / "tmp" / "chrome-login"
CDP_PORT = int(os.environ.get("CHROME_CDP_PORT", "9222"))
CDP_URL = f"http://127.0.0.1:{CDP_PORT}"
LOKASI_CHROME = [
    Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Google/Chrome/Application/chrome.exe",
    Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Google/Chrome/Application/chrome.exe",
    Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe",
    Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
]


def cari_chrome():
    if os.environ.get("CHROME_PATH"):
        return os.environ["CHROME_PATH"]
    for p in LOKASI_CHROME:
        if p.is_file():
            return str(p)
    return None


def chrome_hidup():
    """True kalau Chrome mode-login sedang terbuka dan port debuggingnya menjawab."""
    try:
        with urllib.request.urlopen(f"{CDP_URL}/json/version", timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False


def sudah_pernah_login():
    """True kalau profil Chrome menyimpan cookie login Google.

    Hanya membaca NAMA cookie dari database cookie Chrome (nilainya terenkripsi dan tidak disentuh).
    Database disalin dulu karena Chrome bisa sedang menguncinya.
    """
    db = CHROME_PROFIL_DIR / "Default" / "Network" / "Cookies"
    if not db.exists():
        return False
    import shutil
    import sqlite3
    import tempfile
    try:
        with tempfile.TemporaryDirectory() as folder:
            salinan = Path(folder) / "Cookies"
            shutil.copyfile(db, salinan)
            con = sqlite3.connect(salinan)
            try:
                tanda = ",".join("?" * len(COOKIE_LOGIN))
                n = con.execute(f"SELECT COUNT(*) FROM cookies WHERE host_key = '.google.com' "
                                f"AND name IN ({tanda})", COOKIE_LOGIN).fetchone()[0]
            finally:
                con.close()
        return n > 0
    except Exception:
        return False


def _login_di_konteks(konteks):
    nama = {c["name"] for c in konteks.cookies(["https://www.google.com"])}
    return any(n in nama for n in COOKIE_LOGIN)


def buka_chrome(url="https://accounts.google.com/", tunggu=15, headless=False):
    """Jalankan Chrome asli dengan profil khusus dan port debugging (tidak menunggu ditutup).

    headless=True dipakai saat scraping: tidak ada jendela yang muncul di layar server.
    headless=False hanya untuk admin yang login Google (python scraper.py --login).
    """
    if chrome_hidup():
        return True
    exe = cari_chrome()
    if not exe:
        raise GagalScraping("Google Chrome tidak ditemukan. Pasang Chrome atau isi CHROME_PATH di .env.")
    CHROME_PROFIL_DIR.mkdir(parents=True, exist_ok=True)
    opsi = ["--headless=new", "--window-size=1280,900"] if headless else []
    subprocess.Popen(
        [exe, f"--remote-debugging-port={CDP_PORT}", f"--user-data-dir={CHROME_PROFIL_DIR}",
         "--no-first-run", "--no-default-browser-check", "--lang=id", *opsi, url],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
    )
    batas = time.time() + tunggu
    while time.time() < batas:
        if chrome_hidup():
            return True
        time.sleep(0.5)
    return chrome_hidup()


def _buka_profil(p, headless=False):
    """Buka browser dengan profil tersimpan. Pakai Chrome terpasang kalau ada, kalau tidak Chromium."""
    PROFIL_DIR.mkdir(parents=True, exist_ok=True)
    opsi = dict(user_data_dir=str(PROFIL_DIR), headless=headless, locale="id-ID",
                viewport={"width": 1280, "height": 900})
    try:
        return p.chromium.launch_persistent_context(channel="chrome", **opsi)
    except Exception:
        return p.chromium.launch_persistent_context(**opsi)


def _tutup_chrome(browser):
    """Tutup seluruh proses Chrome yang tersambung lewat CDP (bukan sekadar memutus koneksi)."""
    try:
        browser.new_browser_cdp_session().send("Browser.close")
    except Exception:
        pass


def jeda():
    time.sleep(random.uniform(JEDA_MIN, JEDA_MAKS))


def cari(page, daftar_selector, timeout=8000):
    """Coba selector satu per satu; kembalikan locator pertama yang terlihat, atau None."""
    batas = time.time() + timeout / 1000
    while time.time() < batas:
        for sel in daftar_selector:
            lokasi = page.locator(sel).first
            try:
                if lokasi.is_visible():
                    return lokasi
            except Exception:
                pass
        time.sleep(0.3)
    return None


def paksa_bahasa_indonesia(url):
    """Tambah hl=id supaya antarmuka (dan tanggal relatif) berbahasa Indonesia."""
    u = urlparse(url)
    q = dict(parse_qsl(u.query))
    q["hl"] = "id"
    return urlunparse(u._replace(query=urlencode(q)))


def angka_rating(teks):
    cocok = re.search(r"[1-5]", teks or "")
    return int(cocok.group()) if cocok else None


def scrape(url, periode_bulan, headful=False):
    mulai = time.time()
    # periode_bulan kosong/0 = semua ulasan; tetap dibatasi REM_ULASAN ulasan terbaru dan REM_DETIK
    batas_hari = periode_bulan * 30 if periode_bulan else None
    # Pakai sesi login admin yang tersimpan di profil Chrome. Kalau Chrome belum jalan, buka
    # (jendela biasa di komputer server, bukan di perangkat pengguna), lalu tutup lagi di akhir.
    # Catatan: mode headless tidak dipakai karena Google Maps menyembunyikan tab Ulasan di sana.
    chrome_dari_scraper = False
    if not chrome_hidup():
        if not sudah_pernah_login():
            raise GagalScraping(PESAN_WAJIB_LOGIN)
        chrome_dari_scraper = buka_chrome("about:blank")
    with sync_playwright() as p:
        pakai_cdp = chrome_hidup()
        if pakai_cdp:
            # sambung ke Chrome profil login; hanya tab yang dibuat scraper yang disentuh
            browser = p.chromium.connect_over_cdp(CDP_URL)
            konteks = browser.contexts[0] if browser.contexts else browser.new_context()
            if not _login_di_konteks(konteks):
                if chrome_dari_scraper:
                    _tutup_chrome(browser)
                raise GagalScraping(PESAN_WAJIB_LOGIN)
            page = konteks.new_page()
        elif PROFIL_DIR.exists():
            browser = konteks = _buka_profil(p)
            page = konteks.pages[0] if konteks.pages else konteks.new_page()
        else:
            browser = p.chromium.launch(headless=not headful)
            konteks = browser.new_context(locale="id-ID", viewport={"width": 1280, "height": 900})
            page = konteks.new_page()
        try:
            page.set_default_timeout(15000)

            # 1. buka halaman (link pendek ikut redirect), lalu pastikan bahasa Indonesia
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            tolak = cari(page, SEL_TOLAK_COOKIE, timeout=2500)
            if tolak:
                tolak.click()
                jeda()
            if "hl=id" not in page.url:
                try:
                    page.wait_for_url(re.compile(r"/maps/place/"), timeout=15000)
                except PlaywrightTimeout:
                    pass
                page.goto(paksa_bahasa_indonesia(page.url), wait_until="domcontentloaded", timeout=45000)

            if "/sorry/" in page.url or page.locator("form#captcha-form").count():
                raise GagalScraping("Google meminta verifikasi (captcha). Coba lagi beberapa menit lagi.")

            nama = cari(page, SEL_NAMA_TEMPAT, timeout=20000)
            if not nama:
                raise GagalScraping("Halaman tempat tidak ditemukan. Pastikan link menuju satu tempat di Google Maps.")
            nama_tempat = nama.inner_text().strip()
            print(f"TEMPAT {nama_tempat}", flush=True)
            kategori = cari(page, SEL_KATEGORI, timeout=2000)
            kategori = kategori.inner_text().strip() if kategori else None

            # 2. tab Ulasan, urutkan "Terbaru" (wajib: filter periode bergantung pada urutan ini)
            tab = cari(page, SEL_TAB_ULASAN, timeout=10000)
            if not tab:
                raise GagalScraping("Tab Ulasan tidak muncul. Mungkin tempat ini belum punya ulasan. "
                                    "Periksa linknya, lalu coba lagi.")
            tab.click()
            jeda()
            urutkan = cari(page, SEL_TOMBOL_URUTKAN, timeout=10000)
            if not urutkan:
                raise GagalScraping("Tombol urutkan ulasan tidak ditemukan (tampilan Google Maps mungkin berubah).")
            urutkan.click()
            jeda()
            terbaru = cari(page, SEL_PILIHAN_TERBARU, timeout=8000)
            if not terbaru and cari(page, SEL_DIALOG_LOGIN, timeout=1500):
                raise GagalScraping(PESAN_WAJIB_LOGIN)
            if not terbaru:
                raise GagalScraping("Pilihan urutan \"Terbaru\" tidak ditemukan.")
            terbaru.click()
            jeda()
            try:
                page.wait_for_selector(SEL_KARTU_ULASAN, timeout=15000)
            except PlaywrightTimeout:
                raise GagalScraping("Tidak ada ulasan yang bisa dimuat untuk tempat ini.")

            # 3-6. scroll panel, buka teks panjang, ambil ulasan, berhenti sesuai aturan
            ulasan = []
            sudah_dibaca = 0
            scroll_kosong = 0
            berhenti = None
            while berhenti is None:
                if page.evaluate(JS_BUKA_LAINNYA, [SEL_KARTU_ULASAN, SEL_LAINNYA]):
                    jeda()
                baru = page.evaluate(JS_AMBIL, [SEL_KARTU_ULASAN, SEL_TEKS, SEL_RATING,
                                               SEL_RATING_ANGKA, SEL_TANGGAL, sudah_dibaca])
                sudah_dibaca += len(baru)
                scroll_kosong = 0 if baru else scroll_kosong + 1

                for b in baru:
                    tanggal = (b["tanggal"] or "").strip()
                    umur = umur_hari(tanggal)
                    if batas_hari is not None and umur is not None and umur > batas_hari:
                        berhenti = "melewati_periode"
                        break
                    ulasan.append({"teks": (b["teks"] or "").strip(), "rating": angka_rating(b["rating"]),
                                   "tanggal_relatif": tanggal, "umur_hari": umur})
                    if len(ulasan) >= REM_ULASAN:
                        berhenti = "rem_1000"
                        break
                print(f"PROGRES {len(ulasan)}", flush=True)

                if berhenti:
                    break
                if time.time() - mulai > REM_DETIK:
                    berhenti = "rem_waktu"
                elif scroll_kosong >= MAKS_SCROLL_KOSONG:
                    berhenti = "ulasan_habis"
                else:
                    page.evaluate(JS_SCROLL, SEL_KARTU_ULASAN)
                    jeda()
        finally:
            if pakai_cdp:
                try:
                    page.close()      # tutup tab scraper saja
                except Exception:
                    pass
                if chrome_dari_scraper:
                    _tutup_chrome(browser)   # Chrome headless milik scraper ikut ditutup
            else:
                browser.close()

    catatan = {
        "rem_1000": (f"Diambil {REM_ULASAN:,} ulasan terbaru dari periode ini." if batas_hari is not None
                     else f"Diambil {REM_ULASAN:,} ulasan terbaru (batas maksimum).").replace(",", "."),
        "rem_waktu": f"Batas waktu {REM_DETIK // 60} menit tercapai. Dipakai {len(ulasan)} ulasan terbaru yang sempat terambil.",
    }.get(berhenti, "")
    if batas_hari is not None:
        catatan += " Tanggal ulasan di Google Maps bersifat relatif, jadi batas periode hanya perkiraan."
    catatan = catatan.strip()
    return {"nama_tempat": nama_tempat, "kategori": kategori, "ulasan": ulasan,
            "berhenti_karena": berhenti, "catatan": catatan}


def main():
    parser = argparse.ArgumentParser(description="Ambil ulasan Google Maps untuk satu tempat.")
    parser.add_argument("url", nargs="?")
    parser.add_argument("--periode", type=int, choices=[0, 1, 3, 6, 12], default=3,
                        help="bulan terakhir; 0 = semua ulasan (tetap maksimal 1.000 terbaru)")
    parser.add_argument("--out", help="file JSON keluaran")
    parser.add_argument("--headful", action="store_true", help="tampilkan jendela browser (debug)")
    parser.add_argument("--login", action="store_true",
                        help="(admin) buka Chrome untuk login Google secara manual, sekali saja")
    parser.add_argument("--cek-login", action="store_true", help="(admin) cek apakah sesi Google tersimpan")
    args = parser.parse_args()
    if args.cek_login:
        print("Sesi Google tersimpan." if sudah_pernah_login() else
              "Belum ada sesi Google. Jalankan: python scraper.py --login", flush=True)
        return
    if args.login:
        if chrome_hidup():
            print("Chrome profil login sedang berjalan (mungkin tersembunyi karena scraping). "
                  "Tunggu scraping selesai, lalu ulangi.", flush=True)
            return
        ok = buka_chrome()
        print("Chrome terbuka. Login ke akun Google di jendela itu, lalu tutup jendelanya. "
              "Setelah itu scraping berjalan tersembunyi memakai sesi ini."
              if ok else "Chrome gagal dibuka dengan port debugging.", flush=True)
        return
    if not args.url or not args.out:
        parser.error("url dan --out wajib diisi")
    try:
        hasil = scrape(args.url, args.periode, headful=args.headful)
    except GagalScraping as e:
        print(f"GAGAL {e}", flush=True)
        sys.exit(1)
    except PlaywrightTimeout:
        print("GAGAL Halaman Google Maps terlalu lama dimuat.", flush=True)
        sys.exit(1)
    except Exception as e:
        print(f"GAGAL Scraping gagal ({type(e).__name__}).", flush=True)
        print(str(e)[:500], file=sys.stderr, flush=True)
        sys.exit(1)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(hasil, f, ensure_ascii=False)
    print(f"SELESAI {len(hasil['ulasan'])} ulasan, berhenti karena {hasil['berhenti_karena']}", flush=True)


if __name__ == "__main__":
    main()
