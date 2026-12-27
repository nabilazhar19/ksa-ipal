"""Model data ke JSON untuk SketchUp, tulangan ke batang 3D, dan laporan struktur."""
import datetime, html, json
from . import VERSI, konteks
from .tata import TAG, WARNA, TEMBUS
from .geo import tabung, jarak
from .outline import GAYA, _k, _tabel, _v
from .gambar import BULAN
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


def _denah(M):
    """denah bak skala, garis vektor"""
    x0, x1, y0, y1 = min(s["x0"] - s["t"] for s in M.sel), max(s["x1"] + s["t"] for s in M.sel), min(s["y0"] - s["t"] for s in M.sel), max(s["y1"] + s["t"] for s in M.sel); W, H = x1 - x0, y1 - y0; f = max(W, H, 6000) / 50; m = f * 4; o = []
    R = lambda a, b, c, d, w: o.append(f"<rect x='{a - x0:.0f}' y='{y1 - d:.0f}' width='{b - a:.0f}' height='{d - c:.0f}' fill='{w}'{" stroke='#26323a' stroke-width='%.0f'" % (f * .07) if w == '#ffffff' else ''}/>")
    T = lambda x, y, s, u=1, b=0, r=0: o.append(f"<text x='{x - x0:.0f}' y='{y1 - y:.0f}' font-size='{f * u:.0f}' text-anchor='middle' fill='#26323a'{' font-weight=\'700\'' if b else ''}{f' transform=\'rotate(-90 {x - x0:.0f} {y1 - y:.0f})\'' if r else ''}>{html.escape(s)}</text>")
    for s in M.sel: R(s["x0"] - s["t"], s["x1"] + s["t"], s["y0"] - s["t"], s["y1"] + s["t"], "#b9c4ca")
    for s in M.sel:
        R(s["x0"], s["x1"], s["y0"], s["y1"], "#ffffff"); x, y = (s["x0"] + s["x1"]) / 2, (s["y0"] + s["y1"]) / 2; T(x, y + f * 1.5, s["nama"], 1, 1); T(x, y + f * .3, f"{_n((s['x1'] - s['x0']) / 1000, 2)} x {_n((s['y1'] - s['y0']) / 1000, 2)} m", .85); T(x, y - f * .9, f"dasar {_lv(s['dasar'])}", .8); T(x, y - f * 2, f"atas {_lv(s['atas'])}", .8)
    G = lambda a, b, c, d: o.append(f"<path d='M{a - x0:.0f} {y1 - b:.0f}L{c - x0:.0f} {y1 - d:.0f}' stroke='#5d6b74' stroke-width='{f * .06:.0f}'/>")
    yb, xb = y0 - f * 1.4, x0 - f * 1.4; G(x0, yb, x1, yb); G(xb, y0, xb, y1); [G(x, yb - f * .4, x, yb + f * .4) for x in (x0, x1)]; [G(xb - f * .4, y, xb + f * .4, y) for y in (y0, y1)]; T((x0 + x1) / 2, yb - f * 1.2, f"{_n(W / 1000, 2)} m"); T(xb - f * .5, (y0 + y1) / 2, f"{_n(H / 1000, 2)} m", r=1)
    return f"<svg class=dn viewBox='{-m:.0f} {-f * .5:.0f} {W + m + f * .5:.0f} {H + m + f * .5:.0f}' style='max-width:{min(100, 100 * W / 6000):.0f}%' font-family='Arial,Liberation Sans,sans-serif' role=img aria-label='Denah bak'>" + "".join(o) + "</svg>"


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


def _bagian_struktur(M, S, w):
    from .struktur import nama, luas
    ya = lambda s: f"<span class={'ok' if s == 'OK' else 'no'}>{'Aman' if s == 'OK' else 'Periksa'}</span>" if s else ""; e = html.escape; isi = []
    w(_denah(M)); w("<h3>Ukuran dan tulangan tiap bak</h3>")
    for s in M.sel:
        D = [v for k, v in S["disain"].items() if k[0] == s["id"]]; tg, mt = max((q[0] for q in D), key=luas), max((q[1] for q in D), key=luas); a, b = _pelat_terpasang(S, s)
        isi.append([e(s["nama"]), f"{s['td']:.0f} mm", f"Atas {a}, bawah {b}", f"{s['t']:.0f} mm", f"Tegak {nama(tg)}, mendatar {nama(mt)}, dua sisi"])
    w(_tabel(["Bak", "Tebal pelat dasar", "Tulangan pelat dasar", "Tebal dinding", "Tulangan dinding"], isi))
    lain = {}
    for b in S["bbs"]:
        if b["elemen"] not in ("Pelat dasar", "Dinding"): lain.setdefault(b["elemen"], [set(), 0]); lain[b["elemen"]][0].add(f"D{b['d']}" + (f"-{b['jarak']}" if b["jarak"] else "")); lain[b["elemen"]][1] += b["berat"]
    if lain: w("<h3>Tulangan bagian lain</h3>" + _tabel(["Bagian", "Tulangan", "Berat (kg)"], [[e(n), ", ".join(sorted(q[0], reverse=True)), _n(q[1], 1)] for n, q in lain.items()], (2,)))
    w("<h3>Hasil pemeriksaan</h3>"); kel = {}
    for b in S["baris"]: kel.setdefault(b["kelompok"], []).append(b)
    satuan = lambda b: "-" if b["nilai"] == 99 and "gaya angkat" in b["uraian"] else f"{_v(b['nilai'])} {e(_k(b['satuan']))}"; ket = lambda b: "Air tanah jauh di bawah dasar bak, tidak ada gaya angkat" if satuan(b) == "-" else _k(b["cara"])
    w(_tabel(["Stabilitas dan volume", "Nilai", "Keterangan", "Batas", ""], [[e(b["uraian"]), satuan(b), e(ket(b)), e(_k(b["batas"])), ya(b["status"]) or ("<span class=no>Tunggu sondir</span>" if b["batas"].startswith("sondir") else "")] for b in kel["Stabilitas"] + kel["Ringkasan"]], (1,)))
    B = kel["Dinding"]; ps = {}
    for b in B:
        q = [float(x) for x in __import__("re").findall(r"\d+(?:\.\d+)?", b["cara"].replace("kNm/m", ""))]; n = next(s["nama"] for s in M.sel if b["uraian"].startswith(s["nama"] + " ")); p = ps.setdefault(n, [0, 0, 0, 0, 0, True]); p[:5] = [max(p[0], q[0]), max(p[1], q[1]), max(p[2], q[2]), q[3], max(p[4], q[4])]; p[5] &= b["status"] == "OK"
    w(_tabel(["Dinding, nilai terbesar", "Momen tegak (kNm/m)", "Momen mendatar (kNm/m)", "Geser / kemampuan (kN/m)", "Lebar retak / batas (mm)", ""], [[e(n), _n(p[0], 1), _n(p[1], 1), f"{_n(p[2], 0)} / {_n(p[3], 0)}", f"{_n(p[4], 2)} / 0,25", ya("OK" if p[5] else "PERIKSA")] for n, p in ps.items()], (1, 2, 3, 4)))
    for n in ("Pelat dasar", "Pelat tutup"):
        if n in kel: w(_tabel([n, "Tulangan perlu", "Keterangan", ""], [[e(b["uraian"]), e(str(b["nilai"])), e(_k(b["cara"])), ya(b["status"])] for b in kel[n]]))


def _bbs_tabel(S): return _tabel(["Kode", "Bagian", "Diameter", "Jarak (mm)", "Bentuk", "Kaki (mm)", "Jumlah", "Potong (mm)", "Berat (kg)"], [[b["kode"], html.escape(b["elemen"]), f"D{b['d']}", b["jarak"] or "-", b["bentuk"], " / ".join(_n(q, 0) for q in b["kaki"]), _n(b["jumlah"], 0), _n(b["potong"], 0), _n(b["berat"], 1)] for b in S["bbs"]] + [["", "<b>Jumlah</b>", "", "", "", "", "", "", f"<b>{_n(S['kg'], 1)}</b>"]], (6, 7, 8))


def laporan_struktur(p, M, S, judul, file, lain=(), catatan=()):
    """lain = [(nama, keterangan, M, S)] bak terpisah yang dihitung sendiri, catatan = temuan tambahan untuk halaman ringkasan"""
    e = html.escape; o = []; w = o.append; t = p["tanah"]; st = p["struktur"]; hari = datetime.date.today(); semua = [(S, M)] + [(q[3], q[2]) for q in lain]; per = [b for q, _ in semua for b in q["baris"] if b["status"] == "PERIKSA"]
    bt = sum(S["volume"].values()); sudut = next(b for b in S["baris"] if b["uraian"].startswith("Tekanan sudut"))
    w(f"<section><h1>{e(judul)}</h1><p class=jenis>Laporan hitungan struktur</p><table class=id>" + "".join(f"<tr><td>{a}</td><td>{e(b)}</td></tr>" for a, b in (("Lokasi", p["lokasi"]), ("Pemilik", p["pemilik"]), ("Perencana", p["perusahaan"] or p["kop"]["perusahaan"]), *((n.capitalize(), p["kop"].get(n)) for n in ("digambar", "diperiksa", "arsitek", "struktur")), ("Revisi", f"{p['revisi']:02d}"), ("Tanggal", f"{hari.day} {BULAN[hari.month - 1]} {hari.year}")) if b) + "</table>")
    k = [(f"{_n(bt, 1)} m³", "Beton bak utama"), (f"{_n(S['kg'], 0)} kg", "Besi bak utama"), (f"{_n(S['tekanan'], 0)} kPa", f"Tekanan rata-rata ke tanah, izin {t['izin_kpa']}" + ("" if t["ada_sondir"] else " (asumsi)")), (f"{_n(sudut['nilai'], 0)} kPa", "Tekanan sudut terbesar"), (f"{len(per)} periksa" if per else "Tunggu sondir" if sudut["nilai"] > t["izin_kpa"] else "Aman", "Beton dan besi aman, daya dukung tanah belum terbukti" if not per and sudut["nilai"] > t["izin_kpa"] else "Hasil pemeriksaan" + ("" if t["ada_sondir"] else ", dengan data tanah asumsi"))]
    w(f"<div class=k style='--n:{len(k)}'>" + "".join(f"<div><b>{a}</b><span>{e(b)}</span></div>" for a, b in k) + "</div>")
    w("<div class=pr><p>Baca ini dulu</p><p>Hitungan ini untuk desain awal. Ahli struktur bersertifikat wajib memeriksa dan menandatanganinya sebelum dibangun." + ("" if t["ada_sondir"] else " Data tanah masih asumsi. Sondir harus selesai sebelum pengecoran, dan hasilnya bisa mengubah tebal pelat atau cara perkuatan tanah.") + "</p></div>")
    if catatan: w("<h3>Yang menentukan</h3><ul>" + "".join(f"<li>{e(c)}</li>" for c in catatan) + "</ul>")
    w("</section><h2>Data yang dipakai</h2>" + _tabel(["Data", "Nilai"], [["Mutu beton", f"fc' {st['fc']} MPa, kedap air"], ["Mutu baja ulir", f"fy {st['fy']} MPa"], ["Selimut beton", "50 mm untuk pelat dasar dan dinding, 40 mm untuk pelat tutup"], ["Berat tanah", f"{_v(t['berat'])} kN/m³"], ["Sudut geser tanah", f"{t['phi']}°"], ["Muka air tanah", f"{_v(t['muka_air_tanah'])} m dari muka tanah"], ["Daya dukung izin tanah", f"{t['izin_kpa']} kPa" + ("" if t["ada_sondir"] else ", asumsi")], ["Beban di muka tanah", f"{t['beban_permukaan']} kPa, tanpa kendaraan berat"], ["Beban di pelat tutup", "5 kPa, orang dan alat ringan"], ["Gempa", f"SDS {_v(t['SDS'])}, asumsi, dipakai untuk tekanan air saat gempa"], ["Faktor beban", "Air 1,4 dan tanah 1,6"], ["Kondisi yang diperiksa", "Bak penuh tanpa tanah di luar; bak kosong dengan tekanan tanah; bak kosong dengan bak sebelah penuh"]]))
    w("<h3>Yang tidak dihitung di sini</h3><p>Penurunan tanah, gempa rinci pada tanah, penahan galian, dan pondasi bangunan sekitar. Bagian ini untuk ahli struktur dan ahli tanah.</p>")
    w("<h2 class=baru>Bak utama</h2>"); _bagian_struktur(M, S, w)
    for n, ket, m, s in lain: w(f"<h2>{e(n)}</h2><p>{e(ket)}</p>"); _bagian_struktur(m, s, w)
    L = [["D10", "500 mm", "650 mm"], ["D13", "650 mm", "850 mm"]]
    w("<h2>Ketentuan pelaksanaan</h2>" + _tabel(["Batang", "Lewatan tegak dan pelat", "Lewatan mendatar dinding"], L) + "<ul><li>Tulangan tegak dinding menerus dari pelat dasar sampai atas, tanpa sambungan.</li><li>Di sudut luar bangunan, tulangan mendatar sisi luar dibelokkan sepanjang lewatan mendatar ke dinding sebelah.</li><li>Waterstop PVC 200 mm menerus di semua sambungan pelat dasar dan dinding.</li><li>Selongsong pipa dipasang sebelum cor. Dinding tidak boleh dibobok sesudahnya.</li></ul>")
    w("<h3>Urutan kerja yang menentukan keamanan</h3><ol><li>Sondir, lalu cocokkan daya dukung dan muka air tanah dengan data di laporan ini.</li><li>Jaga galian tetap kering sampai semua dinding tersambung dan beton cukup umur. Bak kosong yang berdiri sendiri bisa terangkat.</li><li>Galian di dekat bangunan atau tangki yang sudah ada perlu penahan tanah. Periksa dulu kedalaman pondasinya.</li><li>Uji rembes: isi air penuh 3 hari sebelum diurug dan sebelum dilapis.</li></ol>")
    w("<h2 class=baru>Daftar pembengkokan besi</h2><p>Panjang potong sudah dikurangi susut bengkokan. Berat belum termasuk sisa potongan.</p><h3>Bak utama</h3>" + _bbs_tabel(S)); [w(f"<h3>{e(n)}, untuk satu bak</h3>" + _bbs_tabel(s)) for n, _, _, s in lain]
    w("<h2 class=baru>Rincian tiap dinding</h2><p>Mu adalah momen yang harus ditahan, tegak lalu mendatar. Semua kondisi diperiksa satu per satu.</p>"); ya = lambda s: f"<span class={'ok' if s == 'OK' else 'no'}>{'Aman' if s == 'OK' else 'Periksa'}</span>"
    w(_tabel(["Dinding dan kondisi", "Tulangan perlu", "Keterangan", ""], [[e(b["uraian"]), e(str(b["nilai"])), e(_k(b["cara"])), ya(b["status"])] for b in S["baris"] if b["kelompok"] == "Dinding"]))
    with open(file, "w", encoding="utf-8") as f: f.write(f"<!DOCTYPE html><html lang=id><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{e(judul)} - Laporan struktur</title><style>{GAYA}.dn{{display:block;break-inside:avoid;margin:14px 0;width:100%}}</style></head><body><main>" + "\n".join(o) + "</main></body></html>")
    return file
