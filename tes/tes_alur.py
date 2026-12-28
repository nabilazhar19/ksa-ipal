"""Alur penuh lima gerbang untuk satu kasus, semua cek mandiri harus lolos (kecuali harga, karena memakai harga contoh).
Pakai: tes_alur.py 30 | tes_alur.py 30 '{"buangan":{"tujuan":"badan air"}}' | tes_alur.py contoh/makanan
| tes_alur.py pilih '{"debit":{"m3_hari":5}}' (memakai rancangan termurah dari pencari)"""
import contextlib, io, json, os, shutil, sys, tempfile
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(D, "..", "scripts"))
import importlib.util
s = importlib.util.spec_from_file_location("cli", os.path.join(D, "..", "scripts", "ipal.py")); cli = importlib.util.module_from_spec(s); s.loader.exec_module(cli)
from ipal import cek
from ipal.proyek import Proyek
f = os.path.join(tempfile.mkdtemp(), "p"); a = sys.argv[1]
if os.path.isdir(a): shutil.copytree(a, f, ignore=shutil.ignore_patterns("Hasil", "_kerja"))
else: Proyek.baru(f, {"nama": f"IPAL {a} Uji", **({} if a == "pilih" else {"debit": {"m3_hari": float(a)}}), "opsi_dicek": "uji", "pilihan": {"alasan": "" if a == "pilih" else "uji"}, "kop": {"sudah_ditanya": True}, **(json.loads(sys.argv[2]) if len(sys.argv) > 2 else {})})
K = cli.Kerja(f)
if a == "pilih":
    with contextlib.redirect_stdout(io.StringIO()) as t: K.pilih(); K.susun(1); K = cli.Kerja(f)
    print("  ", t.getvalue().splitlines()[-1])
K.P.setujui(1, "uji"); salah = []; b = io.StringIO()
with contextlib.redirect_stdout(b):
    for n in (2, 3, 4, 5):
        for q in cli.GERBANG[n - 1][2]: K.buat(q)
        if n < 5: K.P.setujui(n, "uji")
salah += [q.strip() for q in b.getvalue().splitlines() if "PERIKSA" in q or q.startswith("  dan ")]
salah += [f"{u}: {r}" for ok, u, r in cek.periksa(K.P, K.h, K.M, K.S, K.lembar) if not ok and "harga contoh" not in u]
print(("LOLOS " if not salah else "GAGAL ") + " ".join(sys.argv[1:]), len(K.lembar), "lembar", f"{K.total()[0] / 1e6:.0f} juta (harga contoh)", f"{K.S['aman_angkat']:.2f}"); [print("   ", q) for q in salah[:12]]; shutil.rmtree(os.path.dirname(f)); sys.exit(1 if salah else 0)
