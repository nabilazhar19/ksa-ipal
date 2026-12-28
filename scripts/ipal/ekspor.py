"""Model data ke JSON untuk SketchUp, tulangan ke batang 3D, dan laporan struktur."""
import datetime, json, re
from . import VERSI, konteks
from .tata import TAG, WARNA, TEMBUS
from .geo import tabung, jarak
from . import tangki
from .gambar_ar import _n
from .kanvas import peil

_lv = lambda z: peil(z).replace(".", ",")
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


def _denah(sel):
    """denah bak skala, garis vektor"""
    from reportlab.platypus import Flowable
    from .laporan import LEBAR, TINTA, REDUP, huruf
    a, b = huruf(); x0, x1, y0, y1 = min(s["x0"] - s["t"] for s in sel), max(s["x1"] + s["t"] for s in sel), min(s["y0"] - s["t"] for s in sel), max(s["y1"] + s["t"] for s in sel); W, H = x1 - x0, y1 - y0; k = min((LEBAR - 34) / max(W, 5000), 300 / H)
    class Denah(Flowable):
        def wrap(self, *_): self.width, self.height = LEBAR, H * k + 44; return self.width, self.height
        def draw(self):
            c = self.canv; X = lambda x: 32 + (x - x0) * k; Y = lambda y: 34 + (y - y0) * k
            R = lambda s, t, w, g: (c.setFillColor(w), c.rect(X(s["x0"] - t), Y(s["y0"] - t), (s["x1"] - s["x0"] + 2 * t) * k, (s["y1"] - s["y0"] + 2 * t) * k, stroke=g, fill=1))
            c.setStrokeColor(TINTA); c.setLineWidth(.6); [R(s, s["t"], "#b9c4ca", 0) for s in sel]; [R(s, 0, "#ffffff", 1) for s in sel]; c.setFillColor(TINTA)
            for s in sel:
                lb = (s["x1"] - s["x0"]) * k - 6; br = [(b, 8, q) for q in _bungkus(s["nama"], b, 8, lb)] + [(a, 7, q) for t in (f"{_n((s['x1'] - s['x0']) / 1000, 2)} x {_n((s['y1'] - s['y0']) / 1000, 2)} m", f"dasar {_lv(s['dasar'])}", f"atas {_lv(s['atas'])}") for q in _bungkus(t, a, 7, lb)]; x, y = X((s["x0"] + s["x1"]) / 2), Y((s["y0"] + s["y1"]) / 2) + len(br) * 5 - 8
                for f, u, t in br: c.setFont(f, u); c.drawCentredString(x, y, t); y -= 10
            c.setStrokeColor(REDUP); c.setLineWidth(.5); c.setFont(a, 8); c.line(X(x0), 20, X(x1), 20); c.line(18, Y(y0), 18, Y(y1)); [c.line(x, 17, x, 23) for x in (X(x0), X(x1))]; [c.line(15, y, 21, y) for y in (Y(y0), Y(y1))]
            c.drawCentredString((X(x0) + X(x1)) / 2, 9, f"{_n(W / 1000, 2)} m"); c.saveState(); c.translate(12, (Y(y0) + Y(y1)) / 2); c.rotate(90); c.drawCentredString(0, 0, f"{_n(H / 1000, 2)} m"); c.restoreState()
    return Denah()


def _bungkus(t, f, u, lebar):
    from reportlab.lib.utils import simpleSplit
    return simpleSplit(t, f, u, lebar)


def _pelat_terpasang(S, s):
    """tulangan pelat dasar yang benar-benar terpasang di bawah satu bak: (atas, bawah)"""
    a = {}
    for b in S["batang"]:
        if b["elemen"] != "Pelat dasar": continue
        u, v = max(zip(b["pts"], b["pts"][1:]), key=lambda q: jarak(*q)); z = u[2]
        if not s["dasar"] - s["td"] < z < s["dasar"]: continue
        sb = 0 if abs(u[0] - v[0]) > abs(u[1] - v[1]) else 1; k = 1 - sb; lo, hi = (s["y0"], s["y1"]) if k == 1 else (s["x0"], s["x1"]); p, q = sorted((u[sb], v[sb])); c = (s["x0"] + s["x1"]) / 2 if sb == 0 else (s["y0"] + s["y1"]) / 2
        if lo < u[k] < hi and p < c < q: a.setdefault("atas" if z > s["dasar"] - s["td"] / 2 else "bawah", {})[sb] = f"D{b['d']}-{b['s']}"
    t = lambda q: "-" if not q else f"{q[0]} dua arah" if len(set(q.values())) == 1 and len(q) == 2 else " dan ".join(f"{v} arah {'timur-barat' if i == 0 else 'utara-selatan'}" for i, v in sorted(q.items()))
    return t(a.get("atas", {})), t(a.get("bawah", {}))


def _bagian_struktur(l, M, S):
    from .laporan import e, k, v, status, MERAH
    from .struktur import nama, luas
    sel = [s for s in M.sel if tangki.beton(s)]; kel = {}; [kel.setdefault(b["kelompok"], []).append(b) for b in S["baris"]]
    if sel:
        l.i.append(_denah(sel)); l.h3("Ukuran dan tulangan tiap bak"); isi = []
        for s in sel:
            D = [q for n, q in S["disain"].items() if n[0] == s["id"]]; tg, mt = max((q[0] for q in D), key=luas), max((q[1] for q in D), key=luas); a, b = _pelat_terpasang(S, s)
            isi.append([e(s["nama"]), f"{s['td']:.0f} mm", f"Atas {a}, bawah {b}", f"{s['t']:.0f} mm", f"Tegak {nama(tg)}, mendatar {nama(mt)}, dua sisi"])
        l.tabel(["Bak", "Tebal pelat dasar", "Tulangan pelat dasar", "Tebal dinding", "Tulangan dinding"], isi, (20, 13, 32, 12, 33))
    lain = {}
    for b in S["bbs"]:
        if b["elemen"] not in ("Pelat dasar", "Dinding"): q = lain.setdefault(b["elemen"], [set(), 0]); q[0].add(f"D{b['d']}" + (f"-{b['jarak']}" if b["jarak"] else "")); q[1] += b["berat"]
    if lain: l.h3("Tulangan bagian lain"); l.tabel(["Bagian", "Tulangan", "Berat (kg)"], [[e(n), ", ".join(sorted(q[0], reverse=True)), _n(q[1], 1)] for n, q in lain.items()], (45, 45, 20), (2,))
    l.h3("Hasil pemeriksaan"); kosong = lambda b: b["nilai"] == 99 and "gaya angkat" in b["uraian"]
    l.tabel(["Stabilitas dan volume", "Nilai", "Keterangan", "Batas", ""], [[e(k(b["uraian"])), "-" if kosong(b) else e(f"{v(b['nilai'])} {k(b['satuan'])}"), "Air tanah jauh di bawah dasar bak, tidak ada gaya angkat" if kosong(b) else e(k(b["cara"])), e(k(b["batas"])), status(b["status"]) or (f"<font color='{MERAH}'><b>Tunggu sondir</b></font>" if b["batas"].startswith("sondir") else "")] for b in kel.get("Stabilitas", []) + kel.get("Ringkasan", [])], (32, 14, 34, 19, 11), (1,))
    if "Dinding" in kel:
        ps = {}
        for b in kel["Dinding"]:
            q = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", b["cara"])]; n = max((s["nama"] for s in sel if b["uraian"].startswith(s["nama"] + " ")), key=len); p = ps.setdefault(n, [0, 0, 0, 0, 0, True]); p[:5] = [max(p[0], q[0]), max(p[1], q[1]), max(p[2], q[2]), q[3], max(p[4], q[4])]; p[5] &= b["status"] == "OK"
        l.tabel(["Dinding, nilai terbesar", "Momen tegak (kNm/m)", "Momen mendatar (kNm/m)", "Geser / kemampuan (kN/m)", "Lebar retak / batas (mm)", ""], [[e(n), _n(p[0], 1), _n(p[1], 1), f"{_n(p[2], 0)} / {_n(p[3], 0)}", f"{_n(p[4], 2)} / 0,25", status("OK" if p[5] else "PERIKSA")] for n, p in ps.items()], (28, 17, 19, 20, 17, 9), (1, 2, 3, 4))
    for n in ("Pelat dasar", "Pelat tutup"):
        if n in kel: l.tabel([n, "Tulangan perlu", "Keterangan", ""], [[e(k(b["uraian"])), e(str(b["nilai"])), e(k(b["cara"])), status(b["status"])] for b in kel[n]], (26, 32, 43, 9))
    l.hitungan([b for b in S["baris"] if b["kelompok"] not in ("Stabilitas", "Ringkasan", "Dinding", "Pelat dasar", "Pelat tutup")])      # tangki pabrikan dan pelat dudukannya


def _bbs_tabel(l, S):
    l.tabel(["Kode", "Bagian", "Diameter", "Jarak (mm)", "Bentuk", "Kaki (mm)", "Jumlah", "Potong (mm)", "Berat (kg)"], [[b["kode"], b["elemen"], f"D{b['d']}", str(b["jarak"] or "-"), b["bentuk"], " / ".join(_n(q, 0) for q in b["kaki"]), _n(b["jumlah"], 0), _n(b["potong"], 0), _n(b["berat"], 1)] for b in S["bbs"]] + [["", "<b>Jumlah</b>", "", "", "", "", "", "", f"<b>{_n(S['kg'], 1)}</b>"]], (11, 25, 12, 10, 11, 22, 11, 12, 12), (6, 7, 8))


def laporan_struktur(p, M, S, judul, file, lain=(), catatan=()):
    """lain = [(nama, keterangan, M, S)] bak terpisah yang dihitung sendiri, catatan = temuan tambahan untuk halaman ringkasan"""
    from reportlab.platypus import PageBreak
    from .laporan import Laporan, e, k, v, status
    from .gambar import BULAN
    t, st, kp = p["tanah"], p["struktur"], p["kop"]; tk = bool(M.tangki); ada = any(tangki.beton(s) for s in M.sel); hari = datetime.date.today(); semua = [S] + [q[3] for q in lain]; per = [b for q in semua for b in q["baris"] if b["status"] == "PERIKSA"]
    sudut = max((b["nilai"] for q in semua for b in q["baris"] if b["uraian"].startswith("Tekanan sudut")), default=0); tunggu = sudut > t["izin_kpa"] and not per; asumsi = "" if t["ada_sondir"] else " (asumsi)"
    l = Laporan(judul, f"Laporan hitungan struktur, revisi {p['revisi']:02d}, {hari.day} {BULAN[hari.month - 1]} {hari.year}")
    l.tabel(["Proyek", ""], [[a, e(b)] for a, b in (("Lokasi", p["lokasi"]), ("Pemilik", p["pemilik"]), ("Perencana", p["perusahaan"] or kp["perusahaan"]), *((n.capitalize(), kp.get(n)) for n in ("digambar", "diperiksa", "arsitek", "struktur"))) if b], (25, 85))
    q = [(f"{_n(sum(S['volume'].values()), 1)} m³", "Beton bak utama"), (f"{_n(S['kg'], 0)} kg", "Besi bak utama"), (f"{_n(S['tekanan'], 0)}" + (f" / {_n(sudut, 0)}" if sudut else "") + " kPa", "Tekanan ke tanah" + (", rata-rata / sudut terbesar" if sudut else "") + f", izin {t['izin_kpa']}{asumsi}")]
    l.angka(q + [(f"{len(per)} periksa" if per else "Tunggu sondir" if tunggu else "Aman", "Beton dan besi aman, daya dukung tanah belum terbukti" if tunggu else "Hasil pemeriksaan" + (", dengan data tanah asumsi" if asumsi else ""))])
    l.catatan("Baca ini dulu", "Hitungan ini untuk desain awal. Ahli struktur bersertifikat wajib memeriksa dan menandatanganinya sebelum dibangun." + (" Dinding dan rusuk tangki di sini ukuran awal, pabrik tangki wajib mengeluarkan hitungannya sendiri." if tk else "") + (" Data tanah masih asumsi. Sondir harus selesai sebelum pengecoran, dan hasilnya bisa mengubah tebal pelat, cara angkur, atau cara perkuatan tanah." if asumsi else ""))
    if catatan: l.h3("Yang menentukan"); l.daftar([e(k(c)) for c in catatan])
    l.h2("Data yang dipakai"); l.tabel(["Data", "Nilai"], [["Mutu beton", f"fc' {st['fc']} MPa, kedap air"], ["Mutu baja ulir", f"fy {st['fy']} MPa"], ["Selimut beton", "50 mm untuk pelat dasar dan dinding, 40 mm untuk pelat tutup"], ["Berat tanah", f"{v(t['berat'])} kN/m³"], ["Sudut geser tanah", f"{t['phi']}°"], ["Muka air tanah", f"{v(float(t['muka_air_tanah']))} m dari muka tanah"], ["Daya dukung izin tanah", f"{t['izin_kpa']} kPa" + (", asumsi" if asumsi else "")], ["Beban di muka tanah", f"{t['beban_permukaan']} kPa, tanpa kendaraan berat"], ["Beban di pelat tutup", "5 kPa, orang dan alat ringan"], ["Gempa", f"SDS {v(t['SDS'])}, asumsi, dipakai untuk tekanan air saat gempa"], ["Faktor beban", "Air 1,4 dan tanah 1,6"]]
        + ([["Kondisi yang diperiksa", "Bak penuh tanpa tanah di luar; bak kosong dengan tekanan tanah; bak kosong dengan bak sebelah penuh"]] if ada else []) + ([["Tegangan izin dinding tangki", ", ".join(f"{q['nama']} {q['izin']:g} MPa" for n, q in tangki.BAHAN.items() if any(T["u"]["bahan"] == n for T in M.tangki))]] if tk else []), (35, 75))
    l.i.append(PageBreak()); l.h2("Bak utama"); _bagian_struktur(l, M, S)
    for n, ket, m, s in lain: l.i.append(PageBreak()); l.h2(n); l.p(e(k(ket))); _bagian_struktur(l, m, s)
    if ada:
        l.h2("Ketentuan pelaksanaan"); l.tabel(["Batang", "Lewatan tegak dan pelat", "Lewatan mendatar dinding"], [["D10", "500 mm", "650 mm"], ["D13", "650 mm", "850 mm"]], (30, 40, 40))
        l.daftar(["Tulangan tegak dinding menerus dari pelat dasar sampai atas, tanpa sambungan.", "Di sudut luar bangunan, tulangan mendatar sisi luar dibelokkan sepanjang lewatan mendatar ke dinding sebelah.", "Waterstop PVC 200 mm menerus di semua sambungan pelat dasar dan dinding.", "Selongsong pipa dipasang sebelum cor. Dinding tidak boleh dibobok sesudahnya."])
    l.h2("Urutan kerja yang menentukan keamanan"); q = ["Sondir, lalu cocokkan daya dukung dan muka air tanah dengan data di laporan ini."]
    if ada: q += ["Jaga galian tetap kering, pompa pengering jalan terus sampai semua dinding tersambung dan beton cukup umur. Bak kosong yang berdiri sendiri bisa terangkat.", "Galian di dekat bangunan atau tangki yang sudah ada perlu penahan tanah. Periksa dulu kedalaman pondasinya.", "Uji rembes: isi air penuh 3 hari sebelum diurug dan sebelum dilapis."]
    if tk: q += ["Cor pelat dudukan rata air, tunggu cukup umur, lalu turunkan tangki di atas alas pasir atau karet tipis.", "Pasang semua angkur, isi air penuh, dan uji 24 jam. Galian tetap kering selama itu.", "Urug pasir tanpa batu tajam lapis demi lapis 30 cm di semua sisi, sambil muka air di dalam tangki dijaga lebih tinggi dari urugan.", "Jangan menguras tangki saat air tanah tinggi. Kalau harus, kuras satu ruang saja."]
    l.daftar(q, True)
    l.h3("Yang tidak dihitung di sini"); l.p("Penurunan tanah, gempa rinci pada tanah, penahan galian, dan pondasi bangunan sekitar. Bagian ini untuk ahli struktur dan ahli tanah.")
    l.i.append(PageBreak()); l.h2("Daftar pembengkokan besi"); l.p("Panjang potong sudah dikurangi susut bengkokan. Berat belum termasuk sisa potongan."); l.p("<b>Bak utama</b>"); _bbs_tabel(l, S)
    for n, _, _, s in lain: l.h3(f"{n}, untuk satu bak"); _bbs_tabel(l, s)
    D = [b for b in S["baris"] if b["kelompok"] == "Dinding"]
    if D: l.i.append(PageBreak()); l.h2("Rincian tiap dinding"); l.p("Mu adalah momen yang harus ditahan, tegak lalu mendatar. Semua kondisi diperiksa satu per satu."); l.tabel(["Dinding dan kondisi", "Tulangan perlu", "Keterangan", ""], [[e(k(b["uraian"])), e(str(b["nilai"])), e(k(b["cara"])), status(b["status"])] for b in D], (32, 32, 37, 9))
    return l.simpan(file)
