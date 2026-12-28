"""Lembar detail AR-05: bak, sekat, manhole, tangga, railing, kanopi, rangka media, dan daerah alat. Jendela detail diambil dari model,
sambungan kecil yang tidak ada di model digambar menurut ukuran baku."""
import math
import numpy as np
from shapely.geometry import box, Polygon
from shapely.ops import unary_union
from shapely import affinity
from . import pandang as V
from .gambar_tk import nama_dinding
from .kanvas import WARNA_DASAR, ISI, PUTIH, TINGGI, besar, lebar_teks, peil

Y = lambda t: TINGGI - t
BT, BJ, KN = (214, 218, 220), (190, 198, 206), (232, 206, 128)
TINGKAT = [10, 20, 25, 30, 40, 50, 75, 100]
cm = lambda v: f"{v / 10:.1f}".rstrip("0").rstrip(".").replace(".", ",")


class Detail:
    def muat(self, w, lebar, tinggi, mulai=25): return next((n for n in TINGKAT if n >= mulai and (w[2] - w[0]) / n <= lebar + .01 and (w[3] - w[1]) / n <= tinggi + .01), TINGKAT[-1])

    def jendela(self, l, arah, c, w, x, y, n, dalam=900, air=True, tanah=True, buang=(), tag=None):
        """gambar bagian model di jendela w (u0, v0, u1, v1) dengan skala 1:n; x y = kiri atas kertas, y dari atas. -> fungsi letak kertas"""
        i = {"selatan": 1, "utara": 1, "timur": 0, "barat": 0, "denah": 2}[arah]; d = V.ARAH[arah][2][i]; s = 1 / n; ke = V.Ke(s, x - w[0] * s, Y(y) - w[3] * s); k = [0] * 6
        ju = 0 if arah in ("selatan", "utara", "denah") else 1; u = V.ARAH[arah][0][ju]; k[2 * ju], k[2 * ju + 1] = sorted((w[0] * u, w[2] * u)); jv = 1 if arah == "denah" else 2; k[2 * jv], k[2 * jv + 1] = w[1], w[3]; k[2 * i], k[2 * i + 1] = sorted((c - .5 * d, c + dalam * d)); r = self.lihat(arah, c, kotak=k, buang=buang, tag=tag); A = lambda g: affinity.affine_transform(g, [s, 0, 0, s, ke.dx, ke.dy]); kt = box(*w)
        if tanah and arah != "denah" and w[1] < 0: self.tanah(l, ke, arah, c, x, x + (w[2] - w[0]) * s, ke(0, w[1])[1], ke(0, w[3])[1])
        a = [g.intersection(kt) for g, _ in V.irisan(self.M, arah, c, "air")] if air and arah != "denah" else []; V.gambar(l, r, ke, air=[g for g in a if not g.is_empty]); return ke

    def ukur(self, l, ke, sumbu, v, di, bantu=2.5):
        """rantai ukuran di garis kertas di (x untuk tegak, y dari atas untuk mendatar)"""
        v = sorted({round(q, 1) for q in v}); l.rantai([ke(q, 0)[0] if sumbu == "x" else ke(0, q)[1] for q in v], Y(di) if sumbu == "x" else di, sumbu, v, bantu)

    def sebut(self, l, ke, isi, sisi, x, atas, bawah, lebar=34): l.label_tepi([(*ke(u, v), t) for u, v, t in isi], (x if sisi == "l" else 0, Y(bawah), x if sisi == "r" else 400, Y(atas)), sisi, lebar=lebar)
    def ma(self, l, ke, u, z): l.muka_air(*ke(u, z), z)
    def bak_kode(self, *id): return [q["kode"] for q in self.ruang if q["id"] in id]
    def batas_benda(self, *awal):
        P = [self.titik(b) for b in self.M.benda if b["nama"].startswith(awal) and b["bagian"] and b["bagian"][0]["muka"]]
        if not P: return None
        P = np.vstack(P); return [float(v) for i in range(3) for v in (P[:, i].min(), P[:, i].max())]

    def daftar_detail(self):
        o = []; b = self.p["susunan"] == "bawaan"
        if b: o += [("DETAIL KERUCUT, TALANG, DAN TUBE SETTLER", self.dt_kerucut), ("DETAIL SEKAT, MANHOLE, DAN LANTAI", self.dt_sekat)]
        else: o += [(f"DETAIL {s['nama'].upper()}", lambda l, s=s: self.dt_bak(l, s)) for s in self.bak_berisi()]
        if self.batas_benda("Tangga luar") or self.batas_benda("Railing"): o.append(("DETAIL TANGGA LUAR DAN RAILING" if self.batas_benda("Tangga luar") else "DETAIL RAILING", self.dt_tangga))
        if b: o.append(("DETAIL KANOPI DAN RANGKA MEDIA", self.dt_kanopi))
        return o + [(j.upper(), lambda l, j=j, k=k: self.dt_daerah(l, j, k)) for j, k in self.detail_alat(b)]

    # ---------------------------------------------------------------- bak sedimentasi
    def dt_kerucut(self, l):
        M, G, E = self.M, self.M.titik, self.h["E"]; x3, x4, y1, y2, T, zd, za, tl, ma = G["x3"], G["x4"], G["y1"], G["y2"], G["x1"], E["z_dasar"], E["z_atas"], E["bibir_talang"], E["air_sed"]; td = M.sel[-1]["td"]; a0, a1, b0, b1 = x3 + 800, x3 + 1200, G["yc"] - 200, G["yc"] + 200; t6, t5 = math.tan(math.radians(60)), math.tan(math.radians(50)); s0, s1 = M.settler[4:6]; sg = G["sd"]
        c1 = next((q for q in self.pot if q[1] == 1 and y1 < q[2] < y2), ("", 1, G["yc"])); c4 = next((q for q in self.pot if q[1] == 0 and x3 < q[2] < sg[0]), ("", 0, a0 + 100)); w = (x3 - T, zd - td - 50, x4 + T, za + 100); n = self.muat(w, 142, 138); f = self.jendela(l, "selatan", c1[2], w, 66, 14, n, 1600); yb = 14 + (w[3] - w[1]) / n; xr = 66 + (w[2] - w[0]) / n
        self.ma(l, f, x3 + 1200, ma); l.nama_bak(*f((x3 + 200 + sg[0]) / 2, (s0 + s1) / 2), ["TUBE SETTLER 60°"], 1.8); r5 = min((x4 - a1) * t5, 9e9)
        for u, t in ((a0 - 310, "60°"), (a1 + 480, "50°")): l.teks(f(u, 0)[0], f(0, zd + 320)[1] - .85, t, 2.0, "tengah", latar=True)
        self.sebut(l, f, [(x3 + 235, tl - 80, "TALANG BETON\nTEBAL 7 CM"), (x3 + 80, zd + 300, "ISIAN SIRTU-SEMEN\nDIPADATKAN"), (x3 + 150, zd + 1050, "ROLAG BATA 11 CM"), (x3 + 100, zd - td / 2, f"PELAT DASAR\nBETON {cm(td)} CM")], "l", 46, 18, yb); k = .75 * (x4 - a1)
        self.sebut(l, f, [((sg[0] + sg[1]) / 2, (tl + s0) / 2 + 60, f"SEKAT GANTUNG\nBETON {cm(sg[1] - sg[0])} CM"), (sg[0] - 250, s0 - 25, "RANGKA GALVANIS\n4 BATANG 50X50"), (a1 + .82 * (x4 - a1), zd + .82 * (x4 - a1) * t5 - 60, "PLESTER KEDAP\nDAN ACI LICIN"), (x4 - 200, zd + 500, "ISIAN SIRTU-SEMEN"), ((a0 + a1) / 2, zd + 40, "TITIK KUMPUL\nLUMPUR 40X40 CM")], "r", xr + 4, 18, yb)
        self.ukur(l, f, "y", [zd, s0 - 50, s1, tl, za], 60); self.ukur(l, f, "x", [x3, a0, a1, *sg, x4], yb + 5, 2); l.judul_gambar(18.9, Y(yb + 15), f"POTONGAN {c1[0]} BAK SEDIMENTASI", f"1 : {n}"); l.skala = f"1 : {n}, 1 : 10"
        w4 = (0, w[1], G["y3"], w[3]); g = self.jendela(l, "timur", c4[2], w4, 254, 14, n, 900); [l.teks(g(v, 0)[0], g(0, zd + 320)[1] - .85, "60°", 2.0, "tengah", latar=True) for v in (b0 - 310, b1 + 310)]; self.ukur(l, g, "x", [y1, b0, b1, y2], yb + 5, 2); l.judul_gambar(251, Y(yb + 15), f"POTONGAN {c4[0]}", f"1 : {n}")
        # denah kerucut
        t0 = yb + 22; w = (x3 - T, 0, x4 + T, G["y3"]); m = self.muat(w, 142, 276 - t0 - 14, n); s = 1 / m; h = V.Ke(s, 66 - w[0] * s, Y(t0) - w[3] * s); K = lambda a, b, c, d, t, isi, **k: l.kotak_isi(*h(a, c), *h(b, d), t, isi, **k); K(w[0], w[2], w[1], w[3], 0, BT); K(x3, x4, y1, y2, "potong", (244, 234, 228)); K(a0, a1, b0, b1, "sedang", PUTIH)
        re = (b0 - y1) * t6 / t5; ru = b0 - y1; pt = [(a0, b0, max(x3, a0 - ru), max(y1, b0 - 800)), (a0, b1, max(x3, a0 - ru), min(y2, b1 + 800))]; e = min(re, x4 - a1); dy = e * t5 / t6; pt += [(a1, b0, a1 + e, b0 - dy), (a1, b1, a1 + e, b1 + dy)]
        for a, b, c, d in pt: l.garis([h(a, b), h(c, d)], "tipis", WARNA_DASAR, lapis="GARIS POTONG")
        for v in sg: l.garis([h(v, y1), h(v, y2)], "tipis", WARNA_DASAR, [1.4, .8], "NOTASI")
        yc = G["yc"]
        for a, b, c, d, q in ((x3 + 200, yc, a0 - 90, yc, "60°"), (min(a1 + 700, x4 - 60), yc, a1 + 200, yc, "50°"), (a0 + 200, y1 + 200, a0 + 200, b0 - 90, "60°"), (a0 + 200, y2 - 200, a0 + 200, b1 + 90, "60°")): l.panah(*h(a, b), *h(c, d), q)
        l.teks(*h((a0 + a1) / 2, b0 - 45 * m / 25), f"DASAR {peil(zd)}", 1.6, "tengah", latar=True) if 0 else None; l.lingkar(*h((a0 + a1) / 2, yc), 1.2, "sedang", WARNA_DASAR, PUTIH); q = h((sg[0] + sg[1]) / 2, y1 + 130); l.teks(*q, "SEKAT GANTUNG", 1.6, "tengah", latar=True)
        yk = t0 + w[3] / m; self.ukur(l, h, "x", sorted({x3, a0, a1, round(a1 + e), x4}), yk + 4.5, 2); self.ukur(l, h, "y", [y1, b0, b1, y2], 60); l.judul_gambar(18.9, Y(min(yk + 12, 281)), "DENAH KERUCUT", f"1 : {m}")
        # talang
        w = (x3 - T, tl - 350, x3 + 550, tl + 380); t = self.jendela(l, "selatan", c1[2], w, 236, t0 + 10, 10, 900); yb = t0 + 10 + 73; self.ma(l, t, x3 + 380, ma); zt = tl - 150
        self.sebut(l, t, [(x3 + 235, tl - 15, f"BIBIR PELIMPAH {peil(tl)}\nRATA AIR ± 2 MM"), (x3 + 140, zt + 20, f"LANTAI TALANG {peil(zt)}"), (x3 + 140, zt - 130, f"PIPA KE {(self.bak_kode('PN1') or self.bak_kode('PN') or ['PENAMPUNG'])[0]}"), (x3 + 250, zt - 35, "BETON 7 CM")], "r", 315, t0 + 12, yb)
        self.ukur(l, t, "x", [x3 - T, x3, x3 + 200, x3 + 270], yb + 4.5, 2); self.ukur(l, t, "y", [zt - 70, zt, tl], 230); l.judul_gambar(230, Y(yb + 13), "TALANG PELIMPAH", "1 : 10"); l.daftar(290, Y(yb + 9), [f"TUBE SETTLER {(M.settler[1] - M.settler[0]) / 1000:.2f} X {(y2 - y1) / 1000:.2f} m, UJUNG ATAS CONDONG KE TALANG.".replace(".", ",", 2).replace(" m,", " m,"), "TUBE SETTLER DILUBANGI UNTUK PIPA AIRLIFT DAN PIPA UDARA.", "TALANG WAJIB COATING KEDAP."], 74, 1.6)

    # ---------------------------------------------------------------- sekat, coakan, lantai, manhole
    def dt_sekat(self, l):
        M, G, E = self.M, self.M.titik, self.h["E"]; T, td = G["x1"], 250; x1, x2, y1, y2, y3, y4 = (G[k] for k in ("x1", "x2", "y1", "y2", "y3", "y4")); zg, ze, zq, zd, zp = E["z_gt"], E["z_eq_atas"], E["z_eq"], E["z_dasar"], E["z_pn_atas"]; gt = next(s for s in M.sel if s["id"] == "GT"); td = next(s for s in M.sel if s["id"] == "PN")["td"]; tq = next(s for s in M.sel if s["id"] == "EQ")["td"]; kd = lambda *i: " DAN ".join(self.bak_kode(*i))
        cp = lambda ax, a, b, d: next((q for q in self.pot if q[1] == ax and a < q[2] < b), ("", ax, d)); pt = lambda q: f", POTONGAN {q[0]}" if q[0] else ""
        # 1 sekat grease trap
        c = cp(0, x1, x2, (x1 + x2) / 2 + 50); sk = sorted([tuple(self.batas_benda(f"Sekat bata pemisah lemak {i}")[2:4]) for i in (1, 2) if self.batas_benda(f"Sekat bata pemisah lemak {i}")]); w = (y3 - T, zg - gt["td"] - 60, y4 + T + 100, ze + 200); n = self.muat(w, 128, 101, 20); f = self.jendela(l, "timur", c[2], w, 50, 14, n, 500, buang=("akses",)); yb = 14 + (w[3] - w[1]) / n; xr = 50 + (w[2] - w[0]) / n; self.ma(l, f, y3 + 130, E["air_gt"])
        lt = zg + 500; b = [((sk[-1][0] + sk[-1][1]) / 2, ze - 120, "SEKAT BATA MERAH,\nJADI 15 CM, PLESTER\nKEDAP DUA SISI"), ((sk[-1][0] + sk[-1][1]) / 2, lt + 50, "BALOK LATEI BETON\n15X10 CM, 2D10"), ((sk[-1][0] + sk[-1][1]) / 2 - 200, zg + 280, "CELAH BAWAH\n50 CM")] if sk else []; self.sebut(l, f, b + [(y4 - 300, zg - gt["td"] / 2, f"PELAT DASAR {cm(gt['td'])} CM")], "r", xr + 4, 14, yb + 2); self.ukur(l, f, "y", [zg] + ([lt, lt + 100] if sk else []) + [ze], 44); self.ukur(l, f, "x", [y3, *[v for q in sk for v in q], y4], yb + 5); l.judul_detail(21, Y(yb + 14), 1, f"SEKAT GREASE TRAP {kd('GT')}", f"SKALA 1 : {n}{pt(c)}"); a2 = yb + 27; l.skala = f"1 : {n}, 1 : 10"
        # 2 sekat kontak klorin
        k = self.batas_benda("Sekat kontak klorin"); c = cp(1, y1, G["pn"][0], (y1 + G["pn"][0]) / 2); w = (0, zd - td - 60, x2 + T + 50, zp + 150); n = self.muat(w, 74, 150, 20); f = self.jendela(l, "selatan", c[2], w, 252, 14, n, 500, buang=("akses",)); yb = 14 + (w[3] - w[1]) / n; xr = 252 + (w[2] - w[0]) / n; self.ma(l, f, x1 + 130, E["air_pn"]); l.nama_bak(*f((x1 + (k[0] if k else x2)) / 2, (zd + zp) / 2), [self.bak_kode("PN2", "PN")[0]], 1.9)
        self.sebut(l, f, ([(k[0] + 5, .5 * (zd + zp) + 300, "SEKAT KONTAK\nKLORIN, LEMBAR\nPVC 10 MM"), (k[0] + 5, k[4] - 20, f"CELAH BAWAH\n{cm(k[4] - zd)} CM")] if k else []) + [(x2 - 200, zd - td / 2, f"PELAT DASAR\n{cm(td)} CM")], "r", xr + 4, 18, yb + 2, 28); self.ukur(l, f, "y", [zd, zp] + ([k[4], k[5]] if k else []), 246); self.ukur(l, f, "x", [0, x1, x2, x2 + T] + ([k[0]] if k else []), yb + 5); l.judul_detail(243, Y(yb + 14), 2, f"SEKAT KONTAK KLORIN {self.bak_kode('PN2', 'PN')[0]}" if k else f"PENAMPUNG {kd('PN1', 'PN2', 'PN')}", f"SKALA 1 : {n}{pt(c)}"); b2 = yb + 27
        # 3 coakan pompa
        x4 = G["x4"]; c = cp(0, x4 - 200, x4 - 155, x4 - 160); w = (y4 - 1400, zq - tq - 60, y4 + T + 100, zq + 600); f = self.jendela(l, "timur", c[2], w, 50, a2, 20, 500); yb = a2 + (w[3] - w[1]) / 20; xr = 50 + (w[2] - w[0]) / 20; self.sebut(l, f, [(y4 - 350, zq + 350, "P-101 DI COAKAN\n40X40X20 CM"), (y4 - 900, zq + 110, "BETON ISIAN MIRING\n20 S/D 35 CM, DIACI"), (y4 - 700, zq - tq / 2, f"PELAT DASAR {cm(tq)} CM"), (y4 + T / 2, zq + 60, f"DINDING BETON {cm(T)} CM")], "r", xr + 4, a2, yb + 2)
        self.ukur(l, f, "x", [y4 - 550, y4 - 150, y4, y4 + T], yb + 5); self.ukur(l, f, "y", [zq - tq, zq, zq + 200], 44); l.judul_detail(21, Y(yb + 14), 3, f"COAKAN POMPA {kd('EQ')}", f"SKALA 1 : 20{pt(c)}"); a3 = yb + 26
        # 4 lantai miring
        x5, x6, ps = G["x5"], G["x6"], G["ps"]; c = cp(1, y3, y4, G["y3"] + 700); w = (x5 - T, zd - td - 60, x6 + T, zd + 560); n = self.muat(w, 128, 24, 50); f = self.jendela(l, "selatan", c[2], w, 50, a3, n, 300); yb = a3 + (w[3] - w[1]) / n; m = f(x6 - 500, zd + 280), f(ps[1] + 700, zd + 280); l.panah(*m[0], *m[1], "2%"); self.ukur(l, f, "x", [x5, *ps, x6], yb + 5); self.ukur(l, f, "y", [zd, zd + 500], 44); l.judul_detail(21, Y(yb + 14), 4, f"LANTAI MIRING {kd('PS', 'AN')}", f"SKALA 1 : {n}{pt(c)}")
        l.daftar(18, Y(yb + 22), [f"BETON ISIAN HALUS DI ATAS PELAT, TEBAL 3 cm DI BARAT NAIK KE {cm(30 + .02 * (x6 - x5))} cm DI TIMUR, DIACI.", f"BUKAAN BAWAH SEKAT {_m(G['y4'] - G['y3'])} X 0,50 m HARUS BERSIH DARI SISA COR.", "PASIR DAN SISA ADUKAN DIBERSIHKAN SEBELUM UJI AIR."], 150)
        self.tutup_manhole(l, 5, 200, min(b2 + 26, 218)); self.adukan_sudut(l, 6, 200, min(b2 + 66, 252), kd("PS", "AN", "AE").replace(" DAN ", ", "))

    def poli(self, l, m, pts, t="sedang", isi=None, w=WARNA_DASAR, tutup=True, lapis="GARIS POTONG"): l.garis([m(*q) for q in pts], t, w, None, lapis, isi, tutup)

    def tutup_manhole(self, l, no, x, y):
        """potongan tutup manhole 1:10; x y (dari atas) = muka atas pelat di kiri"""
        tt = self.p["struktur"]["t_tutup"]; m = V.Ke(.1, x, Y(y)); lw = 500; K = lambda a, b, c, d, t="tipis", isi=None: self.poli(l, m, [(a, c), (b, c), (b, d), (a, d)], t, isi); K(0, 200, -tt, 0, 0, BT); K(200 + lw, 400 + lw, -tt, 0, 0, BT); [self.poli(l, m, q, "potong", None, tutup=False) for q in ([(0, 0), (200, 0), (200, -tt), (0, -tt)], [(400 + lw, 0), (200 + lw, 0), (200 + lw, -tt), (400 + lw, -tt)])]
        for v, s in ((200, -1), (200 + lw, 1)):
            K(*sorted((v, v + s * 50)), 0, 5, "tipis", BJ); K(*sorted((v, v + s * 5)), 0, 50, "tipis", BJ); self.poli(l, m, [(v + s * 32, 18), (v + s * 32, -65)], "potong", tutup=False)
        K(145, 255 + lw, 50, 56, "tipis", (170, 180, 190)); c = 200 + lw / 2; self.poli(l, m, [(c - 70, 56), (c - 70, 92), (c + 70, 92), (c + 70, 56)], .4, None, (190, 150, 50), False)
        l.label_tepi([(*m(lw + 220, 53), "PELAT BORDES 6 MM"), (*m(lw + 224, 3), "SIKU 50X50X5 KELILING,\nDIANGKUR M8"), (*m(lw + 330, -tt / 2), f"PELAT TUTUP {cm(tt)} CM")], (0, Y(y + 16), x + 98, Y(y - 14)), "r", lebar=40)
        mh = [[int(q) for q in b["nama"].replace("x", " ").split() if q.isdigit()] for b in self.M.benda if b["nama"].startswith("Manhole")]; s = " ATAU ".join(str(q) for q in sorted({q[0] for q in mh if q})) or "SESUAI DENAH"; l.dimensi(m(200, 0)[0], m(200 + lw, 0)[0], Y(y + tt / 10 + 6), "x", s, 2); l.teks(*m(c, 120), "PEGANGAN BESI Ø12", 1.7, "tengah"); l.judul_detail(x - 4, Y(y + tt / 10 + 15), no, "TUTUP MANHOLE", "SKALA 1 : 10")

    def adukan_sudut(self, l, no, x, y, bak=""):
        m = V.Ke(.1, x + 8, Y(y + 24)); self.poli(l, m, [(-80, 260), (0, 260), (0, 0), (380, 0), (380, -60), (-80, -60)], 0, BT); t = Polygon([m(0, 0), m(200, 0), m(0, 200)]); l.bidang(t, ISI["adukan"], "tipis", WARNA_DASAR); l.arsir(t, "adukan"); self.poli(l, m, [(0, 260), (0, 0), (380, 0)], "potong", tutup=False); l.dimensi(m(0, 0)[1], m(0, 200)[1], x - 4, "y", "200", 2); l.label_tepi([(*m(70, 60), "ADUKAN SEMEN 1:3\n20X20 CM, DIACI")], (0, 0, x + 50, 297), "r", lebar=40); l.judul_detail(x + 84, Y(y + 18), no, "ADUKAN SUDUT", "SKALA 1 : 10" + (f"\nKELILING {bak}" if bak else ""))

    # ---------------------------------------------------------------- tangga dan railing
    def dt_tangga(self, l):
        t = self.batas_benda("Tangga luar"); no = 1; l.skala = "1 : 10"; X, yr = 262, 262
        if t:
            b = next(q for q in self.M.benda if q["nama"].startswith("Tangga luar")); q = [np.array([v for f in g["muka"] for v in f], float) for g in b["bagian"]]; bd = q[0]; bx0, bx1, by0, by1, zb = bd[:, 0].min(), bd[:, 0].max(), bd[:, 1].min(), bd[:, 1].max(), bd[:, 2].max(); inj = sum(1 for g in q[3:] if 25 < g[:, 2].max() - g[:, 2].min() < 60 and g[:, 0].max() - g[:, 0].min() < 400); xb = t[0]; utara = by0 > self.M.luar[3] - 60; ab = "utara" if utara else "selatan"; u = -1 if utara else 1; cl = by1 + 400 if utara else by0 - 400
            w = tuple(sorted((u * (xb - 300), u * (bx1 + 200)))); w = (w[0], -330, w[1], t[5] + 180); n = self.muat(w, 154, 152, 20); f = self.jendela(l, ab, cl, w, 66, 12, n, 1900); yb = 12 + (w[3] - w[1]) / n; xr = 66 + (w[2] - w[0]) / n; P = lambda x, z, s: (u * x, z, s)
            for a in (bx0 + 30, bx1 - 30, xb + 160):
                lg = 155 if a == xb + 160 else 200; a0, a1 = sorted((u * (a - lg), u * (a + lg))); l.kotak_isi(*f(a0, -200), *f(a1, 5), "sedang", BT); l.kotak_isi(*f(a0, -300), *f(a1, -200), "tipis", ISI["sirtu"])
            ki = [P(bx1 - 20, t[5] - 60, "PIPA GALVANIS 1¼ INCI\nCAT KUNING"), P(bx1 - 200, zb - 25, f"BORDES {cm(bx1 - bx0)}X{cm(by1 - by0)} CM,\nPELAT BORDES"), P(bx1 - 30, zb * .45, "TIANG HOLLOW\n60X60"), P(bx1 - 60, -90, "TAPAK BETON\n40X40X20 CM"), P(bx1 - 60, -250, "SIRTU PADAT 10 CM")]
            if u > 0: ki = [(a, z, s) for a, z, s in ki]
            self.sebut(l, f, ki, "l" if utara else "r", 46 if utara else xr + 20, 16, yb); tj = inj + 1; self.ukur(l, f, "y", [zb * i / tj for i in range(tj + 1)], xr + 5, -2); self.ukur(l, f, "y", [0, zb, zb + 1000], xr + 11.5, -2); self.ukur(l, f, "x", sorted((u * bx1, u * bx0, u * (xb))), yb + 5); l.teks(66, Y(yb + 12), f"{tj} TANJAKAN {_k(zb / tj)} MM, {inj} INJAKAN, JARAK 250 MM, LEBAR INJAKAN 270 MM", 1.8); l.judul_detail(21, Y(yb + 20), 1, f"TAMPAK {ab.upper()} TANGGA", f"SKALA 1 : {n}")
            w2 = (by0 - (150 if utara else 300), -330, by1 + (300 if utara else 150), w[3]); g = self.jendela(l, "timur", bx1 + 200, w2, 256, 12, n, 3200); x2 = 256 + (w2[2] - w2[0]) / n; dn = by0 if utara else by1; lr = by1 if utara else by0; s = 1 if utara else -1; a0, a1 = lr - 30 * s - 200, lr - 30 * s + 200; l.kotak_isi(*g(a0, -200), *g(a1, 5), "sedang", BT); l.kotak_isi(*g(a0, -300), *g(a1, -200), "tipis", ISI["sirtu"])
            self.sebut(l, g, [(lr - 20 * s, zb + 1000, "PEGANGAN\n+1,00 M"), ((by0 + by1) / 2, zb - 25, f"BORDES {peil(zb)}"), (dn + 15 * s, zb - 110, "2 ANGKUR KIMIA\nM12 KE DINDING"), (lr - 30 * s, 9, "PELAT KAKI\n150X150X8, 2 M12"), (lr - 30 * s, -100, "TAPAK BETON")], "r", x2 + 4, 16, yb); self.ukur(l, g, "x", [by0, by1], yb + 5); l.judul_detail(246, Y(yb + 20), 2, "TAMPAK TIMUR TANGGA", f"SKALA 1 : {n}")
            t0 = yb + 30; w3 = (xb - 300, (by0 - 250) if utara else by0 - 250, bx1 + 250, by1 + 220); d = self.jendela(l, "denah", zb + 1300, w3, 66, t0, n, 3000, buang=("tanah",)); ye = t0 + (w3[3] - w3[1]) / n; m = (by0 + by1) / 2; q0, q1 = d(xb + 250, m), d(bx0 - 200, m); l.panah(*q0, *q1); l.teks(q0[0] - 1, q0[1] - .7, "NAIK", 1.7, "kanan", latar=True); l.teks(d((bx0 + bx1) / 2, 0)[0], q0[1] - .7, "BORDES", 1.8, "tengah", latar=True); self.ukur(l, d, "x", [xb, bx0, bx1], ye + 4.5, 2); self.ukur(l, d, "y", [by0, by1], 60); l.judul_detail(21, Y(min(ye + 13, 281)), 3, "DENAH TANGGA", f"SKALA 1 : {n}"); no = 4; l.skala = f"1 : {n}, 1 : 10"; yr = max(262, t0 + 58)
        else: X, yr = 120, 170
        T = self.M.sel[0]["t"]; r = V.Ke(.1, X, Y(yr)); K = lambda a, b, c, e, t="tipis", isi=None: self.poli(l, r, [(a, c), (b, c), (b, e), (a, e)], t, isi, lapis="NOTASI"); K(-T / 2, T / 2, -130, 0, 0, BT); self.poli(l, r, [(-T / 2, -130), (-T / 2, 0), (T / 2, 0), (T / 2, -130)], "potong", tutup=False)
        for v in (-35, 35): self.poli(l, r, [(v, 22), (v, -80)], .45, tutup=False)
        K(-50, 50, 0, 8, isi=BJ); K(-21, 21, 8, 280, isi=KN); self.poli(l, r, [(-26, 281), (-8, 291), (8, 275), (26, 285)], "tipis", tutup=False); K(-21, 21, 300, 520, isi=KN)
        for z, q in ((400, 1.7), (540, 2.1)): l.lingkar(*r(0, z), q, "tipis", WARNA_DASAR, (240, 224, 170))
        l.label_tepi([(*r(0, 540), "PIPA ATAS 1¼ INCI, DI +1,10 M"), (*r(0, 400), "PIPA TENGAH 1 INCI, DI +0,55 M"), (*r(21, 180), "TIANG PIPA 1¼ INCI, JARAK MAKSIMAL 1,50 M"), (*r(50, 4), "PELAT 100X100X8, LAS KELILING"), (*r(35, -60), "ANGKUR M10, 2 BUAH, DALAM 8 CM"), (*r(70, -110), f"BIBIR DINDING {cm(T)} CM")], (0, Y(yr + 14), X + 18, Y(yr - 58)), "r", lebar=60); l.judul_detail(X - 16, Y(min(yr + 19, 281)), no, "RAILING DI ATAS DINDING", "SKALA 1 : 10, SEMUA PIPA GALVANIS MEDIUM")

    # ---------------------------------------------------------------- kanopi dan rangka media
    def dt_kanopi(self, l):
        M, G, E = self.M, self.M.titik, self.h["E"]; no = 1; k = self.batas_benda("Kanopi filter"); d = self.batas_benda("Dudukan filter"); l.skala = "1 : 25, 1 : 10"; t0 = 12; al = lambda *awal: [(a["kode"], self.batas_benda(a["kode"] + " ")) for a in M.alat if a["kode"].startswith(awal) and self.batas_benda(a["kode"] + " ")]; yb = 12
        q = k or d
        if q and d:
            w = (min(q[0], d[0]) - 100, -120, max(q[1], d[1]) + 100, max(q[5], 2000) + 130); n = self.muat(w, 190, 120); f = self.jendela(l, "selatan", min(q[2], d[2]) - 100, w, 60, t0, n, 1500, tanah=False); yb = t0 + (w[3] - w[1]) / n; self.tanah_tampak(l, f, 60, f(d[0], 0)[0]); self.tanah_tampak(l, f, f(d[1], 0)[0], f(w[2], 0)[0])
            tk = [np.array([v for ff in g["muka"] for v in ff], float) for b in M.benda if b["nama"].startswith("Kanopi filter") for g in b["bagian"]]; tk = [g for g in tk if g[:, 0].max() - g[:, 0].min() < 80]; xt = sorted({round(float(g[:, 0].mean())) for g in tk}); yt = sorted({round(float(g[:, 1].mean())) for g in tk}); zt = sorted({round(float(g[:, 2].max())) for g in tk})
            self.ukur(l, f, "x", xt or [d[0], d[1]], yb + 5); self.ukur(l, f, "y", [0, d[5]] + ([zt[0], k[5]] if k else []), 54); [l.tag(*f((a[0] + a[1]) / 2, a[4] + .45 * (a[5] - a[4])), c.replace("P-301A/B", "P-301A/B")) for c, a in al("F-", "D-4", "LCP")]; l.judul_detail(21, Y(yb + 14), no, ("KANOPI " if k else "DAERAH ") + "FILTER DAN PANEL, TAMPAK SELATAN", f"SKALA 1 : {n}"); no += 1; l.skala = f"1 : {n}, 1 : 10"
            w2 = (-120, -120, -(min(q[2], d[2]) - 120), w[3]); g = self.jendela(l, "barat", d[0] - 700, w2, 268, t0, n, 1700 + 2600, tanah=False, buang=("udara",)); self.tanah_tampak(l, g, g(-d[2], 0)[0], g(w2[2], 0)[0]); xr = 268 + (w2[2] - w2[0]) / n
            if k and yt:
                mr = math.degrees(math.atan2(zt[-1] - zt[0], yt[-1] - yt[0])); self.sebut(l, g, [(-k[2] - 90, zt[0] - 30 + 12, f"ATAP SPANDEK 0,40 MM\nMIRING {mr:.0f}°"), (-yt[0], zt[0] + 25, "GORDING HOLLOW\n40X40X2"), (-yt[0], zt[0] * .65, f"TIANG HOLLOW\n40X40X2, {len(tk)} BUAH"), (-yt[0], d[5] + 5, "PELAT KAKI 100X100X6,\n2 ANGKUR M10"), (-(d[2] + 150), d[5] - 60, "DUDUKAN FILTER")], "r", xr + 4, 14, yb + 2); self.ukur(l, g, "x", [-yt[-1], -yt[0], -k[2]], yb + 5)
            l.judul_detail(262, Y(yb + 14), no, "TAMPAK BARAT", f"SKALA 1 : {n}"); no += 1; t0 = yb + 27
        b = self.batas_benda("Dudukan blower"); kb = self.batas_benda("Kanopi blower")
        if b:
            zt = kb[5] + 150 if kb else 2050; w = (b[2] - 200, -120, b[3] + 200, zt); n = self.muat(w, 100, 262 - t0); f = self.jendela(l, "timur", b[1] + 250, w, 60, t0, n, 2300, tanah=False); yb = t0 + (w[3] - w[1]) / n; self.tanah_tampak(l, f, 60, f(b[2], 0)[0]); self.tanah_tampak(l, f, f(b[3], 0)[0], f(w[2], 0)[0]); a = self.batas_benda("B-101"); [l.tag(*f(a[2] + (a[3] - a[2]) * v, a[4] + 130), c) for v, c in ((.25, "B-101A"), (.75, "B-101B"))]; self.ukur(l, f, "x", [b[2], b[3]], yb + 5); self.ukur(l, f, "y", [0, b[5]] + ([kb[5]] if kb else [M.luar and E["z_atas"]]), 54); l.judul_detail(21, Y(yb + 14), no, "KANOPI BLOWER, TAMPAK TIMUR" if kb else "DUDUKAN BLOWER, TAMPAK TIMUR", f"SKALA 1 : {n}"); no += 1
            w = (b[0] - 120, -120, b[1] + 250, zt); g = self.jendela(l, "selatan", b[2] - 100, w, 172, t0, n, 2300, tanah=False); self.tanah_tampak(l, g, g(b[1], 0)[0], g(w[2], 0)[0]); self.ukur(l, g, "x", [b[0], b[1]], yb + 5); xr = 172 + (w[2] - w[0]) / n; self.sebut(l, g, [(b[1] - 100, b[5] - 60, f"DUDUKAN BETON\n{cm(b[5] - b[4])} CM"), (a[1] - 80, a[5] - 250, "B-101A/B DIANGKUR\nDENGAN BANTALAN KARET")] + ([(kb[1] - 100, kb[5] - 60, "ATAP SPANDEK")] if kb else []), "r", xr + 4, t0 + 6, yb); l.judul_detail(168, Y(yb + 14), no, "TAMPAK SELATAN", f"SKALA 1 : {n}"); no += 1
        # rangka media
        m = self.batas_benda("Rangka media aerasi") or self.batas_benda("Rangka media")
        if m:
            c = next((q for q in self.pot if q[1] == 1 and m[2] < q[2] < m[3]), ("", 1, (m[2] + m[3]) / 2)); w = (m[0] - 20, m[4] - 140, m[0] + 820, m[4] + 230); f = self.jendela(l, "selatan", c[2], w, 268, t0 + 4, 10, 300, air=True); yb = t0 + 4 + 37; l.teks(*f(m[0] + 420, m[4] + 170), "MEDIA SARANG TAWON, LAPIS BAWAH", 1.7, "tengah", latar=True); l.tarik(*f(m[0] + 28, m[4] + 26), *f(m[0] + 420, m[4] - 80), "SIKU 50X50X5 MELINTANG BAK, TIAP ± 1,00 M"); l.dimensi(f(0, m[4])[1], f(0, m[4] + 56)[1], 264, "y", "56", 2); l.judul_detail(262, Y(yb + 8), no, "RANGKA MEDIA", f"SKALA 1 : 10" + (f", POTONGAN {c[0]}" if c[0] else "")); no += 1
            n = self.muat((0, 0, m[1] - m[0], m[3] - m[2]), 84, 44, 40); s = 1 / n; y0 = yb + 24; e = V.Ke(s, 272 - m[0] * s, Y(y0) - m[3] * s); l.kotak_isi(*e(m[0], m[2]), *e(m[1], m[3]), .3, (236, 242, 246)); B = [np.array([v for ff in g["muka"] for v in ff], float) for bb in M.benda if bb["nama"].startswith("Rangka media aerasi") for g in bb["bagian"]]; xs = []
            for g in sorted(B, key=lambda g: g[:, 1].max() - g[:, 1].min()):
                a, b_ = g.min(0), g.max(0); l.kotak_isi(*e(a[0], a[1]), *e(b_[0], b_[1]), .1, BJ if b_[0] - a[0] < 100 else (214, 220, 226))
                if b_[0] - a[0] < 100: xs.append(min(max((a[0] + b_[0]) / 2, m[0]), m[1]))
            xs = sorted(xs); xs[0], xs[-1] = m[0], m[1]; l.teks(272, Y(y0 - 1.6), "PELAT STRIP 40X6 MEMANJANG, 5 BARIS", 1.6); yb = y0 + (m[3] - m[2]) / n; self.ukur(l, e, "x", xs, yb + 4.5, 2); k = self.bak_kode("AE", "AN"); l.judul_detail(262, Y(min(yb + 13, 281)), no, f"DENAH RANGKA MEDIA {k[-1]}", f"SKALA 1 : {n}" + (f", {k[0]} SAMA" if len(k) > 1 else ""))

    # ---------------------------------------------------------------- umum: satu bak, dan daerah alat
    def bak_berisi(self):
        o = []
        for s in self.M.sel:
            for b in V._bagian(self.M):
                c = (b["lo"] + b["hi"]) / 2
                if b["tag"] in ("isi", "sekat", "settler", "media") and s["x0"] < c[0] < s["x1"] and s["y0"] < c[1] < s["y1"]: o.append(s); break
        return o

    def dt_bak(self, l, s):
        """denah, potongan memanjang, dan potongan melintang satu bak"""
        M = self.M; t, td = s["t"], s["td"]; lx, ly = s["x1"] - s["x0"], s["y1"] - s["y0"]; sk = [q["tambahan"][0] for q in M.beton.values() if q["kelas"] in ("sekat", "talang") and s["x0"] - 5 <= q["tambahan"][0][0] and q["tambahan"][0][1] <= s["x1"] + 5 and s["y0"] - 5 <= q["tambahan"][0][2] and q["tambahan"][0][3] <= s["y1"] + 5]; bebas = lambda ax, v: not any(q[2 * ax] - 30 < v < q[2 * ax + 1] + 30 for q in sk)
        yc = next((s["y0"] + ly * f for f in (.42, .6, .3, .7) if bebas(1, s["y0"] + ly * f)), s["y0"] + ly * .42); xc = next((s["x0"] + lx * f for f in (.4, .3, .55, .65) if bebas(0, s["x0"] + lx * f)), s["x0"] + lx * .4); za = s["air"] if s["air"] is not None else s["atas"] - 100; zb, zt = s["dasar"] - td - 60, s["atas"] + 120; H = zt - zb; w = [(s["x0"] - t, s["y0"] - t, s["x1"] + t, s["y1"] + t), (s["x0"] - t, zb, s["x1"] + t, zt), (s["y0"] - t, zb, s["y1"] + t, zt)]
        n = max(self.muat(w[0], 132, 92), self.muat(w[1], 132, 118), self.muat(w[2], 100, 118)); l.skala = f"1 : {n}"; kode = " DAN ".join(self.kode_sel(s)); f = self.jendela(l, "denah", za + 5, w[0], 40, 26, n, 9000); yb = 26 + (w[0][3] - w[0][1]) / n; v = lambda i: [w_ for q in sk if q[2 * i + 1] - q[2 * i] < 400 for w_ in q[2 * i:2 * i + 2]]; self.ukur(l, f, "x", [s["x0"] - t, s["x0"], s["x1"], s["x1"] + t] + v(0), 20, -2.5); self.ukur(l, f, "y", [s["y0"] - t, s["y0"], s["y1"], s["y1"] + t] + v(1), 33); l.nama_bak(*self.tempat_nama(self.lihat("denah", za + 5, buang=("akses", "kanopi")), f, s, 1.8, [kode]), [kode], 1.8); l.judul_gambar(18.9, Y(yb + 9), f"DENAH {s['nama']}", f"1 : {n}")
        t0 = max(yb + 22, 135)
        for a, c, ww, x, j in (("selatan", yc, w[1], 66, "POTONGAN MEMANJANG"), ("timur", xc, w[2], 252, "POTONGAN MELINTANG")):
            g = self.jendela(l, a, c, ww, x, t0, n, 9000, buang=("akses", "kanopi")); yb = t0 + H / n; xr = x + (ww[2] - ww[0]) / n; k = 0 if a == "selatan" else 1; r = self.lihat(a, c); m = [box(*ww)]; r = {q: [(z.intersection(m[0]), *o) for z, *o in r[q] if z.intersects(m[0])] for q in ("potong", "belakang")}; r = {q: [z for z in r[q] if z[0].area > 100] for q in r}
            L = [(*g(ww[2] - t / 2, (s["dasar"] + s["atas"]) / 2 - 300), nama_dinding(s)), (*g(ww[2] - t - 250, s["dasar"] - td / 2), f"PELAT DASAR BETON\n{cm(td)} CM"), (*g(ww[2] - t - 250, s["dasar"] - td - 25), "LANTAI KERJA 5 CM")] + self.sebutan(r, g, tanpa=("Railing", "Tangga", "Kanopi", "Dudukan")); l.label_tepi(L, (0, Y(yb + 4), xr + 4, Y(t0)), "r", lebar=32)
            if s["air"] is not None: self.ma(l, g, ww[0] + t + 120, s["air"])
            self.ukur(l, g, "x", [ww[0], ww[0] + t, ww[2] - t, ww[2]] + v(k), yb + 5); self.ukur(l, g, "y", [s["dasar"] - td, s["dasar"], s["atas"]] + ([s["air"]] if s["air"] is not None else []), x - 6); l.judul_gambar(x if k else 18.9, Y(min(yb + 15, 280)), j, f"1 : {n}")
        B = [["UKURAN DALAM", f"{lx:.0f} X {ly:.0f} MM"], ["LANTAI", peil(s["dasar"])], ["BIBIR ATAS", peil(s["atas"])]] + ([["MUKA AIR", peil(s["air"])], ["DALAM AIR", f"{s['air'] - s['dasar']:.0f} MM"], ["ISI KOTOR SAMPAI MUKA AIR", f"{lx * ly * (s['air'] - s['dasar']) / 1e9:.1f} m³".replace(".", ",")]] if s["air"] is not None else []) + [["TEBAL DINDING, PELAT DASAR", f"{t:.0f}, {td:.0f} MM"]]
        y = l.tabel_judul(215, Y(20), f"DATA {kode}", [("", 60, "kiri"), ("", 50, "kiri")], B) - 8; inf = [f"{b['nama']}: {b['info']}." for b in M.benda if b["info"] and b["tag"] in ("isi", "sekat", "settler", "media") and b["bagian"] and b["bagian"][0]["muka"] and s["x0"] <= self.titik(b)[:, 0].mean() <= s["x1"] and s["y0"] <= self.titik(b)[:, 1].mean() <= s["y1"]]
        if inf: l.sub(215, y, "KETERANGAN"); l.daftar(215, y - 5, inf[:9], 140)

    def detail_alat(self, bawaan):
        """daerah alat yang berdekatan untuk susunan bebas, ditambah detail yang diminta di proyek.json"""
        o = []; M = self.M; polos = {a["kode"] for a in self.p["tambahan"].get("alat", []) if len(a["bentuk"]) < 3}; kode = [a["kode"] for a in M.alat if a["kode"] not in polos]; bd = []; tb = {a["kode"] for a in self.p["tambahan"].get("alat", [])}
        if bawaan: kode = [k for k in kode if k in tb]
        for b in M.benda:
            if b["tag"] == "alat" and any(b["nama"].startswith(k + " ") for k in kode): P = self.titik(b); bd.append([b["nama"], *[float(v) for i in range(3) for v in (P[:, i].min(), P[:, i].max())]])
        while bd:
            g = [bd.pop(0)]; ubah = True
            while ubah:
                ubah = False
                for q in list(bd):
                    if any(all(q[1 + 2 * i] - 450 < w[2 + 2 * i] and w[1 + 2 * i] - 450 < q[2 + 2 * i] for i in range(3)) for w in g) and max(max(w[2] for w in g + [q]) - min(w[1] for w in g + [q]), max(w[4] for w in g + [q]) - min(w[3] for w in g + [q])) < 4200: g.append(q); bd.remove(q); ubah = True
            k = [min(q[1 + i] for q in g) if i % 2 == 0 else max(q[1 + i] for q in g) for i in range(6)]; k = [k[0] - 280, k[1] + 280, k[2] - 280, k[3] + 280, k[4] - 160, k[5] + 380]; nm = list(dict.fromkeys(q[0].split(" ")[0] for q in g)); o.append(("Detail " + (", ".join(nm) if len(nm) < 4 else f"{nm[0]} sampai {nm[-1]}"), k))
        return o + [("Detail " + q["judul"], q["kotak"]) for q in self.p["gambar"].get("detail", [])]

    def dt_daerah(self, l, judul, k):
        """denah, tampak depan, tampak samping, dan isometri satu daerah"""
        n = max(self.muat((k[0], k[2], k[1], k[3]), 120, 100, 10), self.muat((k[0], k[4], k[1], k[5]), 120, 104, 10), self.muat((k[2], k[4], k[3], k[5]), 90, 104, 10)); l.skala = f"1 : {n}"; T = [k[1] - k[0], k[3] - k[2], k[5] - k[4]]; t0 = 24; t1 = max(t0 + T[1] / n + 26, 150)
        for i, (a, c, w, x, y, nm, d) in enumerate((("denah", k[5] + 1, (k[0], k[2], k[1], k[3]), 40, t0, "DENAH", T[2]), ("selatan", k[2] - 1, (k[0], k[4], k[1], k[5]), 40, t1, "TAMPAK SELATAN", T[1]), ("timur", k[1] + 1, (k[2], k[4], k[3], k[5]), 226, t1, "TAMPAK TIMUR", T[0]))):
            f = self.jendela(l, a, c, w, x, y, n, d, air=False, tanah=False); yb = y + (w[3] - w[1]) / n; xr = x + (w[2] - w[0]) / n; r = self.lihat(a, c); kt = box(*w); B = [(g, nm_) for g, bh, tg, nm_ in r["belakang"] if tg in ("alat", "pad") and g.intersects(kt) and kt.buffer(200).contains(g)]
            if B: b = unary_union([g for g, _ in B]).bounds; self.ukur(l, f, "x", [b[0], b[2]], yb + 5); self.ukur(l, f, "y", [b[1], b[3]], x - 6)
            o = {}
            for g, nm_ in B: o.setdefault(nm_, []).append(g)
            l.label_tepi([(*f(*unary_union(g).representative_point().coords[0]), q) for q, g in o.items()], (0, Y(yb), xr + 4, Y(y)), "r", lebar=36); l.judul_detail(21, Y(min(yb + 14, 281)), i + 1, nm, f"SKALA 1 : {n}") if x == 40 else l.judul_detail(x - 6, Y(min(yb + 14, 281)), i + 1, nm, f"SKALA 1 : {n}")
        a = V.iso(-50, 30); r = V.lihat(self.M, a, None, kotak=k, buang=("dasar", "dinding", "tutup", "isi", "akses"))
        if r["belakang"]: b = self.batas(r); ke, _ = V.pas_bebas(b, (230, Y(t1 - 24), 350, Y(t0))); V.gambar(l, r, ke, .07); l.judul_detail(226, Y(t1 - 14), 4, "ISOMETRI", "TANPA SKALA")


_m = lambda v: f"{v / 1000:.2f}".replace(".", ",")
_k = lambda v: f"{v:.1f}".rstrip("0").rstrip(".").replace(".", ",")
