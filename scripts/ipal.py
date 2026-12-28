#!/usr/bin/env python3
"""Satu pintu semua perintah ksa-ipal. Semua hasil dibaca dari proyek.json di folder proyek.

  ipal.py baru FOLDER --nama "IPAL ..." --debit 30     bikin proyek
  ipal.py status FOLDER                                gerbang, hasil yang harus dibuat ulang, data yang kurang
  ipal.py hitung|outline|pid|model|rab|struktur|gambar|cek FOLDER
  ipal.py pilih FOLDER                                 cari rancangan paling murah yang aman untuk proyek ini
  ipal.py susun FOLDER --pilih 1                       pakai rancangan nomor itu, lalu boleh diubah tangan
  ipal.py gambar FOLDER --daftar                       daftar lembar tanpa menggambar
  ipal.py tahap FOLDER 2|3|4|5                         semua hasil satu gerbang
  ipal.py setujui FOLDER 2 --kata "oke lanjut"         catat persetujuan user, kata-katanya apa adanya
  ipal.py revisi FOLDER --alasan "..."                 naikkan nomor revisi sebelum mengubah desain yang sudah dilihat user
  ipal.py skp FOLDER                                   bangun model di SketchUp yang sedang terbuka
  ipal.py periksa                                      cek pemasangan di komputer ini
  ipal.py layout FOLDER                                tulis file LayOut dari gambar kerja"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace"); sys.stderr.reconfigure(encoding="utf-8", errors="replace")
from ipal.proyek import Proyek, GERBANG

BUTUH = {"outline": 2, "pid": 2, "model": 3, "rab": 3, "struktur": 4, "gambar": 5, "skp": 3, "layout": 5}


class Kerja:
    def __init__(self, folder): self.P = Proyek(folder); self.p = self.P.d; self._h = self._M = self._S = None
    @property
    def h(self):
        from ipal import proses
        if self._h is None: self._h = proses.hitung(self.p)
        return self._h
    @property
    def M(self):
        from ipal import tata
        if self._M is None: self._M = tata.bangun(self.p, self.h)
        return self._M
    @property
    def S(self):
        from ipal import struktur
        if self._S is None: self._S = struktur.hitung(self.p, self.M)
        return self._S

    def izin(self, hasil):
        n = BUTUH[hasil]
        if hasil in ("rab", "outline", "pid") and "5" not in self.P.status["gerbang"] and self.P.boleh(n): pass
        if not self.P.boleh(n): raise SystemExit(f"Belum boleh: gerbang {n - 1} ({GERBANG[n - 2][1]}) belum disetujui user. Tunjukkan hasilnya dulu, lalu catat dengan 'setujui'.")
        l = self.p["limbah"]
        if n >= 3 and l["jenis"] != "domestik" and (not l["hasil_lab"] or not (self.p["baku_mutu_khusus"] or {}).get("batas")): raise SystemExit("Limbah non-domestik berhenti di outline sampai ada hasil lab dan baku mutu sektor atau izin (limbah.hasil_lab, limbah.mutu, baku_mutu_khusus).")

    # ---- hasil
    def png_iso(self, nama="Pratinjau 3D", **k):
        from ipal import pratinjau
        return pratinjau.gambar(self.M, self.P.nama_file(nama, ".png"), **k)
    def pid(self):
        from ipal import pid, kanvas
        L = pid.gambar(self.p, self.h, self.M); info = self.info(); [(l.rapikan(), kanvas.kop(l, self.p, info)) for l in L]; f = self.P.nama_file("P&ID", ".pdf"); kanvas.tulis_pdf(L, f, self.P.judul); o = [f]
        for i, l in enumerate(L): o.append(kanvas.tulis_dxf(l, self.P.nama_file("P&ID" + (f" {i + 1}" if len(L) > 1 else ""), ".dxf")))
        self.lapor([q for l in L for q in l.periksa()]); return o
    def info(self):
        import datetime
        return dict(judul=self.P.judul, tanggal=f"{datetime.date.today():%d-%m-%Y}")
    def lapor(self, log):
        for q in log[:20]: print("  PERIKSA:", q)
        if len(log) > 20: print(f"  dan {len(log) - 20} lagi")
    def total(self):
        from ipal import rab
        L, r = rab.susun(self.p, self.h, self.M, self.S, self.P.folder, self.P.judul); N = rab.nilai(L); i = next(i for i, b in enumerate(L["Rekap"]["sel"]) if len(b) > 1 and str(b[1]).startswith("Total")); return N[("Rekap", i, 2)], r["contoh"], L, r
    def outline(self):
        from ipal import outline
        T, contoh, *_ = self.total(); return [outline.tulis(self.p, self.h, self.M, self.S, self.P.judul, self.P.nama_file("Outline", ".pdf"), self.png_iso(), T, contoh, self.pilihan(), self.operasi(T))]
    # ---- mencari rancangan
    def pilihan(self):
        """hasil pencarian terakhir, kalau datanya belum berubah"""
        f = self.P.path("_kerja", "pilihan.json")
        if not os.path.exists(f): return None
        with open(f, encoding="utf-8") as g: d = json.load(g)
        return d if d["sidik"] == self.P.sidik_pilihan() else None
    def operasi(self, total):
        from ipal import pilih
        return pilih.operasi(self.p, self.h, {"alat": self.M.alat}, None, total * .25)
    def pilih(self):
        from ipal import pilih
        t = time.time(); d = pilih.cari(self.p, self.P.folder, self.P.judul, kabar=lambda q: print(f"  lolos: {q['nama']}", flush=True)); d["andai"] = pilih.andai(self.p, self.P.folder, d); d["sidik"] = self.P.sidik_pilihan()
        with open(self.P.path("_kerja", "pilihan.json"), "w", encoding="utf-8") as g: json.dump(d, g, ensure_ascii=False)
        if not d["peringkat"]: print("Tidak ada rancangan yang lolos. Alasannya:"); [print(f"  {a}: {b}") for a, b in d["ditolak"]]; return
        jt = lambda v: f"{v / 1e6:,.1f}".replace(",", " ").replace(".", ","); print(f"{len(d['peringkat'])} rancangan lolos semua cek, {time.time() - t:.0f} detik. Juta rupiah" + ("" if self.p["rab"]["file_harga"] else ", HARGA CONTOH"))
        for i, q in enumerate(d["peringkat"], 1): print(f"  {i:>2}. {q['nama']}: bangun {jt(q['bangun'])}, jalan {jt(q['tahun'])}/tahun, {d['tahun']} tahun {jt(q['total'])}, lahan {q['kaki'][0]} x {q['kaki'][1]} m, {q['kwh']} kWh/hari")
        [print(f"  Kalau {a['kalau']}: {a['hasil']}") for a in d["andai"]]; [print(f"  tidak dipakai: {a} ({b})") for a, b in d["ditolak"]]
    def susun(self, n):
        d = self.pilihan()
        if not d: raise SystemExit("Jalankan 'ipal pilih FOLDER' dulu, atau ulangi karena datanya sudah berubah.")
        if not n or not 1 <= n <= len(d["peringkat"]): raise SystemExit(f"Pilih nomor 1 sampai {len(d['peringkat'])}.")
        q = d["peringkat"][n - 1]
        if (self.p["tambahan"]["sel"] or self.P.status["hasil"]) and not self.timpa: raise SystemExit("Proyek ini sudah punya rancangan. Naikkan revisi dulu kalau sudah dilihat user, lalu ulangi dengan --timpa.")
        self.P.asli.update(susunan=q["susunan"], tambahan=q["tambahan"], struktur=q["struktur"]); self.P.simpan(); print(f"Dipakai: {q['nama']}. Lanjut 'ipal tahap FOLDER 2'.")
    timpa = False
    def model(self):
        from ipal import ekspor
        f = ekspor.model(self.M, self.S, self.P.path("_kerja", "model.json"), self.P.judul, self.p["revisi"], self.P.kunci, tapak=self.p.get("konteks")); self.lapor(self.M.jar.log)
        return [f, self.png_iso(), self.png_iso("Pratinjau 3D isi bak", buang=("tanah", "air", "label", "lk", "tutup", "akses", "kanopi"))]
    def rab(self):
        from ipal import rab
        T, contoh, L, r = self.total(); f = rab.tulis_xlsx(L, self.P.nama_file("RAB dan BQ", ".xlsx"), (f"Revisi {self.p['revisi']:02d}", self.info()["tanggal"])); self.lapor(r["peringatan"]); print(f"  total {T:,.0f}".replace(",", ".") + (" (HARGA CONTOH, belum boleh dipakai menawar)" if contoh else "")); return [f]
    def struktur(self):
        from ipal import ekspor
        self.lapor([f"{b['uraian']}: {b['nilai']} {b['satuan']}, batas {b['batas']}" for b in self.S["baris"] if b["status"] == "PERIKSA"]); lain = []
        for q in self.p.get("bak_lain", []): k = Kerja(os.path.join(self.P.folder, q["folder"])); lain.append((q["nama"], q.get("keterangan", ""), k.M, k.S)); self.lapor([f"{q['nama']}, {b['uraian']}" for b in k.S["baris"] if b["status"] == "PERIKSA"])
        return [ekspor.laporan_struktur(self.p, self.M, self.S, self.P.judul, self.P.nama_file("Laporan struktur", ".pdf"), lain, self.p.get("catatan_struktur", []))]
    def set_gambar(self):
        if self.p["letak"]["putar"]:      # susunan yang diputar masih memakai format gambar 1.0
            from ipal.lama import gambar
            from PIL import Image
            f = self.png_iso(); w, t = Image.open(f).size; return gambar.Set(self.p, self.h, self.M, self.S, self.P.judul, (f, t / w))
        from ipal import gambar
        return gambar.Set(self.p, self.h, self.M, self.S, self.P.judul)
    def gambar(self, hanya=None):
        if self.p["letak"]["putar"]: from ipal.lama import kanvas
        else: from ipal import kanvas
        if not self.p["kop"]["sudah_ditanya"]: raise SystemExit("KOP belum ditanyakan ke user. Tanya enam hal di references/gambar-kerja.md, isi bagian kop, lalu kop.sudah_ditanya = true.")
        L, log = self.set_gambar().buat(hanya); self.lapor(log); self.lembar = L
        if hanya: return [kanvas.tulis_pdf(L, self.P.path("_kerja", "gambar-sebagian.pdf"), self.P.judul)]
        return [kanvas.tulis_pdf(L, self.P.nama_file("Gambar kerja", ".pdf"), self.P.judul), kanvas.tulis_json(L, self.P.path("_kerja", "gambar.json"))]
    def cek(self):
        from ipal import cek
        L = getattr(self, "lembar", None)
        if L is None and "gambar" in self.P.status["hasil"]: L, _ = self.set_gambar().buat()
        o = cek.periksa(self.P, self.h, self.M, self.S, L)
        for ok, u, r in o: print(("  lolos  " if ok else "  GAGAL  ") + u + ("" if ok or not r else f" ({r})"))
        return all(q[0] for q in o)

    def buat(self, hasil, **k):
        self.izin(hasil); t = time.time(); f = getattr(self, hasil)(**k)
        if not k.get("hanya"): self.P.catat(hasil, f)
        print(f"{hasil}: {time.time() - t:.0f} detik"); [print("  " + q) for q in f]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("perintah"); a.add_argument("folder", nargs="?"); a.add_argument("nomor", nargs="?", type=int)
    a.add_argument("--nama"); a.add_argument("--debit", type=float); a.add_argument("--orang", type=int); a.add_argument("--jenis"); a.add_argument("--kata"); a.add_argument("--alasan"); a.add_argument("--daftar", action="store_true"); a.add_argument("--hanya"); a.add_argument("--pilih", type=int); a.add_argument("--timpa", action="store_true"); a.add_argument("--di-model-ini", action="store_true"); a = a.parse_args(); c = a.perintah
    if c in ("periksa", "versi"):
        import periksa
        sys.exit(periksa.main())
    if not a.folder: raise SystemExit("Tulis folder proyeknya.")
    if c == "baru":
        P = Proyek.baru(a.folder, {"nama": a.nama or (f"IPAL {a.debit:g} m3 per hari" if a.debit else "IPAL"), "debit": {"m3_hari": a.debit, "orang": a.orang}, "limbah": {"jenis": a.jenis or "domestik"}}); print(P.file); print(P.ringkas()); return
    K = Kerja(a.folder)
    if c == "status": print(K.P.ringkas())
    elif c == "hitung":
        for b in K.h["baris"]: print(f"  {b['status'] or '-':8}{b['kelompok']} | {b['uraian']}: {b['nilai']} {b['satuan']}" + (f" (batas {b['batas']})" if b["batas"] else ""))
        if K.p["susunan"] == "bawaan" or K.p["tambahan"]["sel"]: print("  pipa:", "tidak ada masalah" if not K.M.jar.log else ""); K.lapor(K.M.jar.log)
    elif c == "pilih": K.pilih()
    elif c == "susun": K.timpa = a.timpa; K.susun(a.pilih)
    elif c == "setujui":
        if a.nomor == 2 and not K.p["opsi_dicek"]: raise SystemExit("Belum ada riset pilihan yang lebih efektif. Cari dulu, tulis di opsi dan opsi_dicek, kabari user, baru catat persetujuan (references/opsi.md).")
        K.P.setujui(a.nomor, a.kata); print(K.P.ringkas())
        if a.nomor in (2, 3, 4):
            per = [b["uraian"] for b in K.h["baris"] + K.S["baris"] if b["status"] == "PERIKSA"]
            if per: print("  PERHATIAN: masih ada yang PERIKSA, pastikan user sudah diberi tahu: " + "; ".join(per))
    elif c == "revisi":
        if not a.alasan: raise SystemExit("Tulis --alasan.")
        K.P.asli["revisi"] = K.p["revisi"] + 1; K.P.asli.setdefault("riwayat", []).append({"revisi": K.p["revisi"] + 1, "alasan": a.alasan}); K.P.simpan(); print(f"Sekarang revisi {K.p['revisi'] + 1:02d}. Ubah proyek.json, lalu buat ulang hasil yang ditandai 'status'.")
    elif c == "gambar" and a.daftar: [print(f"  {q[0]}  {q[1]}") for q in K.set_gambar().daftar()]
    elif c == "gambar": K.buat("gambar", **({"hanya": a.hanya.split(",")} if a.hanya else {}))
    elif c == "tahap":
        if a.nomor not in (2, 3, 4, 5): raise SystemExit("Tahap 2 sampai 5.")
        for q in GERBANG[a.nomor - 1][2]: K.buat(q)
        sys.exit(0 if K.cek() else 2)
    elif c == "cek": sys.exit(0 if K.cek() else 2)
    elif c in ("skp", "layout"):
        import jembatan
        K.izin(c); jembatan.perintah_cli(c, K.P, a.timpa, a.di_model_ini)
    elif c in BUTUH: K.buat(c)
    else: raise SystemExit("Perintah tidak dikenal. Jalankan dengan -h.")


if __name__ == "__main__": main()
