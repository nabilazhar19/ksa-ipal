"""Model data ke JSON untuk SketchUp, tulangan ke batang 3D, dan laporan struktur."""
import json
from . import VERSI, konteks
from .tata import TAG, WARNA, TEMBUS
from .geo import tabung, jarak
from . import tangki

_r = lambda f: [[round(float(c), 2) for c in p] for p in f]


def _besi(d, S):
    """batang dengan bentuk sama memakai satu komponen supaya SketchUp tetap ringan"""
    W = {8: "besi8", 10: "besi10", 13: "besi13", 16: "besi16"}; ada = {}
    for b in S["batang"]:
        o = b["pts"][0]; r = [[round(p[i] - o[i]) for i in range(3)] for p in b["pts"]]; k = (b["d"], str(r))
        if k not in ada: ada[k] = f"Besi D{b['d']} {len(ada) + 1:03d}"; d["definisi"][ada[k]] = dict(bagian=[[None, [_r(f) for f in tabung(r, b["d"], n=6)]]], info={"diameter": f"D{b['d']}", "panjang_mm": str(round(sum(jarak(p, q) for p, q in zip(b["pts"], b["pts"][1:]))))})
        d["pasang"].append(dict(definisi=ada[k], o=[round(float(v), 1) for v in o], x=[1, 0, 0], z=[0, 0, 1], bahan=W.get(b["d"], "besix"), grup="Tulangan " + b["elemen"].lower(), tag="besi", kode=b.get("kode", "")))


def model(M, S, file, judul, revisi, kunci="", besi=True, tapak=None):
    """satu file yang cukup untuk membangun model: SketchUp hanya menggambar, semua keputusan ada di data"""
    d = dict(format=1, skill=VERSI, judul=judul, revisi=revisi, tag=TAG, warna=WARNA, tembus=TEMBUS, luar=[round(v, 1) for v in M.luar],
             tinggi=[min(s["dasar"] - s["td"] for s in M.sel), max(s["atas"] for s in M.sel)],
             benda=[dict(nama=b["nama"], tag=b["tag"], info=str(b.get("info") or ""), bagian=[[g["bahan"], [_r(f) for f in g["muka"]]] for g in b["bagian"]]) for b in M.benda if b["bagian"]],
             definisi={n: dict(bagian=[[bh, [_r(f) for f in mk]] for bh, mk in q["bagian"]], info={k: str(v) for k, v in (q.get("info") or {}).items()}) for n, q in M.definisi.items()},
             pasang=[dict(q) for q in M.pasang], label=[dict(teks=q["teks"], p=[round(float(c), 1) for c in q["p"]]) for q in M.label], adegan=adegan(M))
    if besi and S: _besi(d, S)
    konteks.pasang(d, tapak)
    d["kunci"] = kunci
    with open(file, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    return file


def adegan(M):
    """scene standar. arah = mata ke benda; potong = (sumbu, posisi mm, sisi yang dibuang)"""
    A = [dict(nama="01 Isometri", arah=[.55, .72, -.62], tanpa=["besi", "potong", "label"]), dict(nama="02 Isometri belakang", arah=[-.55, -.72, -.62], tanpa=["besi", "potong", "label"]),
         dict(nama="03 Isi bak", arah=[.55, .72, -.75], tanpa=["besi", "potong", "tutup", "akses", "kanopi", "tanah", "air"]), dict(nama="04 Pipa dan alat", arah=[.55, .72, -.62], hanya=["alat", "limbah", "udara", "lumpur", "filter", "vent", "pad", "label"]),
         dict(nama="05 Denah", arah=[0, 0, -1], atas=[0, 1, 0], paralel=True, tanpa=["besi", "kanopi", "tanah", "tutup"])]
    for i, (n, a) in enumerate((("Tampak selatan", [0, 1, 0]), ("Tampak utara", [0, -1, 0]), ("Tampak barat", [1, 0, 0]), ("Tampak timur", [-1, 0, 0]))): A.append(dict(nama=f"{6 + i:02d} {n}", arah=a, paralel=True, tanpa=["besi", "label"]))
    n = 10; pakai = set()
    for s in M.sel:       # satu potongan memanjang tiap baris bak dan satu melintang tiap bak, yang sama posisinya digabung
        for sb, c in (("y", (s["y0"] + s["y1"]) / 2), ("x", (s["x0"] + s["x1"]) / 2)):
            k = (sb, round(c / 400))
            if k in pakai: continue
            pakai.add(k); A.append(dict(nama=f"{n:02d} Potongan {'memanjang' if sb == 'y' else 'melintang'} {s['nama'].lower()}", arah=[0, 1, 0] if sb == "y" else [1, 0, 0], paralel=True, potong=[sb, round(c, 1)], tanpa=["besi", "label", "air"])); n += 1
    A.append(dict(nama=f"{n:02d} Struktur dan tulangan", arah=[.55, .72, -.62], hanya=["besi", "dasar", "lk"])); return A


def laporan_struktur(p, M, S, judul, file):
    from .laporan import Laporan, v
    t = p["tanah"]; st = p["struktur"]; l = Laporan(judul, f"Laporan struktur, revisi {p['revisi']:02d}"); tk = bool(M.tangki)
    l.catatan("Baca ini dulu", "Hitungan ini untuk desain awal. Ahli struktur bersertifikat wajib memeriksa dan menandatanganinya sebelum dibangun." + (" Dinding dan rusuk tangki di sini ukuran awal, pabrik tangki wajib mengeluarkan hitungannya sendiri." if tk else "") + ("" if t["ada_sondir"] else " Data tanah masih asumsi, jadi hasil sondir bisa mengubah tebal pelat dan cara angkur."))
    l.h2("Data yang dipakai"); l.tabel(["Data", "Nilai"], [["Mutu beton", f"fc' {st['fc']} MPa"], ["Mutu baja ulir", f"fy {st['fy']} MPa"], ["Berat tanah", f"{v(t['berat'])} kN/m³"], ["Sudut geser tanah", f"{t['phi']}°"], ["Muka air tanah", f"{v(float(t['muka_air_tanah']))} m dari muka tanah"], ["Daya dukung izin", f"{t['izin_kpa']} kPa"], ["Beban di muka tanah", f"{t['beban_permukaan']} kPa"], ["Faktor beban", "Air 1,4 dan tanah 1,6"]] + ([["Tegangan izin dinding tangki", ", ".join(f"{q['nama']} {q['izin']:g} MPa" for n, q in tangki.BAHAN.items() if any(T["u"]["bahan"] == n for T in M.tangki))]] if tk else []), (35, 75))
    l.h2("Hitungan"); l.hitungan(S["baris"]); l.h2("Urutan kerja yang menentukan keamanan"); q = ["Sondir, lalu cocokkan daya dukung dan muka air tanah dengan data di atas."]
    if any(tangki.beton(s) for s in M.sel): q += ["Pompa pengering galian jalan terus sampai semua dinding tersambung dan beton cukup umur. Bak kosong yang berdiri sendiri bisa terangkat.", "Pasang waterstop di semua sambungan pelat dasar dan dinding, lalu pasang selongsong pipa sebelum cor.", "Uji rembes: isi air penuh 3 hari sebelum diurug dan sebelum dilapis."]
    if tk: q += ["Cor pelat dudukan rata air, tunggu cukup umur, lalu turunkan tangki di atas alas pasir atau karet tipis.", "Pasang semua angkur, isi air penuh, dan uji 24 jam. Galian tetap kering selama itu.", "Urug pasir tanpa batu tajam lapis demi lapis 30 cm di semua sisi, sambil muka air di dalam tangki dijaga lebih tinggi dari urugan.", "Jangan menguras tangki saat air tanah tinggi. Kalau harus, kuras satu ruang saja."]
    l.daftar(q, True); return l.simpan(file)
