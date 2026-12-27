"""Cek mandiri: membandingkan hasil satu sama lain. Gagal = jangan serahkan ke user sebelum diperbaiki."""
import json, os, re
from . import pid, rab as R


def periksa(P, h, M, S, lembar=None):
    """-> [(lulus, uraian, rincian)]"""
    p = P.d; o = []; c = lambda ok, u, r="": o.append((bool(ok), u, r))
    c(not M.jar.log, "Semua pipa tersambung dan tidak menabrak beton", "; ".join(M.jar.log[:6]))
    LP = pid.gambar(p, h, M); a = set().union(*[set(q) for q in [l.katup for l in LP]]) if LP else set(); b = {k["kode"] for k in M.jar.katup if k["kode"]}
    c(a == b, f"Katup di P&ID sama dengan model ({len(b)} buah)", "beda: " + ", ".join(sorted(a ^ b)))
    n = [k["kode"] for k in M.jar.katup if k["kode"]]; c(len(n) == len(set(n)), "Kode katup tidak ada yang dobel", ", ".join(sorted({q for q in n if n.count(q) > 1})))
    if S:
        c(all(b["status"] != "PERIKSA" for b in S["baris"]), "Semua cek struktur lolos", "; ".join(b["uraian"] for b in S["baris"] if b["status"] == "PERIKSA")[:400])
        L, r = R.susun(p, h, M, S, P.folder, P.judul); N = R.nilai(L); kg = sum(b["berat"] for b in S["bbs"]); q = sum(N[("RAB", i, 4)] for i, b in enumerate(L["RAB"]["sel"]) if len(b) > 7 and b[7] == "B.03" and b[1] == "Pembesian ulir"); c(abs(kg - q) < .5, f"Besi BBS sama dengan RAB ({kg:.0f} kg)", f"RAB {q:.1f} kg")
        x = next(i for i, b in enumerate(L["Rekap"]["sel"]) if len(b) > 1 and str(b[1]).startswith("Selisih")); c(abs(N[("Rekap", x, 2)]) < 1, "Rekap sama dengan RAB")
        be = sum(v for k, v in S["volume"].items()); q = sum(v["nilai"] for v in r["volume"] if v["kode"].startswith("beton_")); c(abs(be - q) < .01, f"Volume beton struktur sama dengan BQ ({be:.2f} m3)", f"BQ {q:.2f}")
        c(not r["peringatan"], "Semua barang punya harga", "; ".join(r["peringatan"][:8])); c(not r["contoh"], "Harga sudah harga setempat, bukan harga contoh", "rab.file_harga di proyek.json masih kosong")
    pr = [b["uraian"] for b in h["baris"] if b["status"] == "PERIKSA"]; c(not pr, "Semua cek proses lolos", "; ".join(pr))
    if lembar is not None:
        r = [l.no for l in lembar if any(q["j"] == "png" for q in l.isi)]; c(not r, f"Semua {len(lembar)} lembar gambar berupa garis asli, tetap tajam saat di-zoom", "ada gambar tempelan di " + ", ".join(r)); t = [q for l in lembar for q in l.periksa()]; c(not t, "Tidak ada teks atau garis penunjuk yang bertumpuk di gambar", "; ".join(t[:6])); no = [l.no for l in lembar]; c(len(no) == len(set(no)), "Nomor lembar tidak dobel")
        j = P.judul.upper(); c(all(j in " ".join(q["s"] for q in l.isi if q["j"] == "teks" and q["lapis"] == "KOP") for l in lembar), "Judul proyek sama di semua lembar") if len(j) < 34 else None
    b = P.basi(); c(not b, "Tidak ada hasil yang ketinggalan data", ", ".join(b)); rv = {k: v["revisi"] for k, v in P.status["hasil"].items() if v["revisi"] != p["revisi"]}; c(not rv, "Semua hasil memakai nomor revisi yang sama", ", ".join(f"{k} r{v:02d}" for k, v in rv.items()))
    hl = [f for v in P.status["hasil"].values() for f in v["file"] if not os.path.exists(os.path.join(P.folder, f))]; c(not hl, "Semua file hasil ada", ", ".join(hl)); return o
