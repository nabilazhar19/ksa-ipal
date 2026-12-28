"""Lembar listrik EL: denah titik dan jalur kabel, diagram satu garis panel. Arus dihitung dari daya motor; pengaman dan kabel berupa usulan
yang dicocokkan lagi dengan pelat nama motor."""
import math
from shapely.geometry import box, LineString
from .kanvas import WARNA_DASAR, PUTIH, TINGGI, besar, bungkus, lebar_teks, peil

_n = lambda v, k=1: f"{v:,.{k}f}".replace(",", "x").replace(".", ",").replace("x", ".")
_s = lambda v: _n(v, 2).rstrip("0").rstrip(",")
Y = lambda t: TINGGI - t
WE = dict(daya=(196, 104, 92), ktrl=(92, 132, 184), lampu=(206, 172, 40), bumi=(84, 158, 108)); W = WARNA_DASAR
MPCB = [(1, 1.6), (1.6, 2.5), (2.5, 4), (4, 6.3), (6.3, 10), (9, 14), (13, 18), (17, 23), (20, 25), (24, 32), (32, 40), (40, 50), (50, 63)]
SAMBUNG = [1.3, 2.2, 3.5, 4.4, 5.5, 6.6, 11, 13.2, 16.5, 23, 33, 41.5, 53, 66, 82.5, 105, 131, 164, 197]
DARURAT = {"P-101": "POMPA EKUALISASI CELUP", "B-101": "ROOTS BLOWER", "P-301A": "POMPA FILTER", "P-301B": "POMPA BACKWASH, CADANGAN", "P-401": "POMPA DOSING"}


class Listrik:
    def daftar_listrik(self, A): A("EL-0101", "DENAH TITIK LISTRIK DAN JALUR KABEL", self.el_denah); A("EL-0102", "DIAGRAM SATU GARIS PANEL LCP-01", self.el_garis)

    def sirkit(self):
        """[dict(no, kode, uraian, tiga, kw, arus, pengaman, kontaktor, kabel, motor)]"""
        o = []; f3 = self.p["listrik"]["fasa"] == 3; urut = sorted(self.h["beban"], key=lambda b: -b[2])
        def tambah(kode, ur, kw, motor=True, tiga=None, ket=None):
            tiga = (f3 and kw >= .75) if tiga is None else tiga; i = kw * 1000 / (math.sqrt(3) * 380 * .8 * .8) if tiga else kw * 1000 / (220 * .7 * .75) if motor else kw * 1000 / (220 * .75); mm = next(q for q, a in ((1.5, 4), (2.5, 16), (4, 25), (6, 32), (10, 45), (16, 63)) if (i <= a and (q > 1.5 or kw < .2)) or q == 16)
            pg = next(f"MPCB {_s(a)}-{_s(b)} A" for a, b in MPCB if i * 1.05 <= b or b == 63) if tiga else f"RCBO {next(q for q in (6, 10, 16, 20, 25, 32, 40) if i * 1.4 <= q or q == 40)} A, 30 mA"
            o.append(dict(no=f"K{len(o) + 1}", kode=kode, uraian=ur, tiga=tiga, kw=kw, arus=i, pengaman=pg, kontaktor=f"KONTAKTOR {next(q for q in (9, 12, 18, 25, 32, 40, 50, 65) if i * 1.2 <= q or q == 65)} A" if motor else "", kabel=ket or f"NYY {4 if tiga else 3}X{_s(mm)} mm²", motor=motor))
        for k, n, kw, j, c, _ in urut:
            jm = j + c; n = DARURAT.get(k, n.upper())
            if k == "P-101": tambah(k, n, kw)
            elif kw < .2 and jm > 1: tambah(f"{k}A/{'ABCDEF'[jm - 1]}", f"{n}, {jm} STOP KONTAK", kw)
            else: [tambah(k + ("ABCDEF"[i] if jm > 1 else ""), DARURAT.get(k + "ABCDEF"[i], n + ("" if i < j else ", CADANGAN")), kw) for i in range(jm)]
        self.lampu = sum(2 if a[1] - a[0] > 3000 or a[3] - a[2] > 3000 else 1 for a in self.pads()) or 1; tambah("LAMPU", f"{self.lampu} LAMPU LED 20 W, SAKLAR CAHAYA", .02 * self.lampu, False, False); tambah("KONTROL", "RELAY, TIMER, ALARM", .2, False, False, "DI DALAM PANEL"); o[-1]["pengaman"] = "MCB 4 A"; return o

    def pads(self): return [q["tambahan"][0] for n, q in self.M.beton.items() if q["kelas"] == "pad" and "tangga" not in n.lower()]
    def utama(self):
        q = self.sirkit(); f3 = self.p["listrik"]["fasa"] == 3; kw = sum(s["kw"] for s in q); jl = sum(b[2] * b[3] for b in self.h["beban"]) + .02 * self.lampu + .2; i = kw * 1000 / (math.sqrt(3) * 380 * .64) if f3 else kw * 1000 / (220 * .7); a = next(v for v in (10, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200) if v >= i or v == 200); mm = next(m for m, v in ((4, 25), (6, 32), (10, 50), (16, 63), (25, 80), (35, 100), (50, 125), (70, 160), (95, 200)) if a <= v)
        return dict(kw=kw, jalan=jl, mcb=a, kabel=f"NYY {5 if f3 else 3}X{mm} mm²", kva=next(v for v in SAMBUNG if v >= jl / .64 * 1.5 or v == SAMBUNG[-1]), tiga=f3, sumber="3 X 380 V, 50 Hz" if f3 else "1 X 220 V, 50 Hz")

    # ---------------------------------------------------------------- denah
    def el_denah(self, l):
        M = self.M; X0, X1, Y0, Y1 = M.luar; P = self.pads(); bd = [b for b in (self.batas_benda(a["kode"] + " ") for a in M.alat) if b] + P; w = (min([X0] + [a[0] for a in bd]), min([Y0] + [a[2] for a in bd]) - 500, max([X1] + [a[1] for a in bd]), max([Y1] + [a[3] for a in bd])); S = self.sirkit(); U = self.utama(); n = self.muat(w, 236, 150, self.nmin); l.skala = f"1 : {n}"; s = 1 / n; f = lambda p: (45 + (p[0] - w[0]) * s, Y(42) - (w[3] - p[1]) * s); alat = [a["kode"] for a in M.alat if not a["kode"].startswith("DF")]; self.dasar_denah(l, f, alat, False); self.as_denah(l, f, 18); hal = []; ABU = (244, 245, 246)
        pn = self.batas_benda("LCP-01 "); tmp = pn is None; pn = pn or [X1 + 300, X1 + 900, Y0, Y0 + 300, 0, 0]; px, py = (pn[0] + pn[1]) / 2, (pn[2] + pn[3]) / 2; jalur = []; T = self.M.sel[0]["t"]
        def garis(ps, w_, putus=None): q = [f(p) for i, p in enumerate(ps) if not i or p != ps[i - 1]]; l.garis(q, .4, WE[w_], putus, "NOTASI"); jalur.append(LineString(q)); return q
        def pusat(k):
            b = self.batas_benda(k + " ")
            return b and ((b[0] + b[1]) / 2, (b[2] + b[3]) / 2, b)
        def rute(tx, ty, geser=0):
            """jalur kabel siku: menyusur dinding terdekat, lalu ke alat"""
            if ty < Y0: return [(px + geser, pn[3] if py < Y0 else py), (px + geser, Y0 - 5), (tx, Y0 - 5), (tx, ty)]
            yw = Y0 + 60 + geser * .3; a = (px + geser, pn[3] if py < Y0 else py)
            if tx > X1: xw = min(X1 + 210, tx - 60); return [a, (a[0], yw), (xw, yw), (xw, ty), (tx, ty)]
            xs = [v for _, v in self.g["x"]]; xw = min(xs, key=lambda v: abs(v - tx)) + geser * .3; return [a, (a[0], yw), (xw, yw), (xw, ty), (tx, ty)]
        nm = []; dt = {}
        for q in S:
            k = q["kode"].rstrip("AB"); c = pusat(q["kode"]) or pusat(k + "A/B") or pusat(k) or (pusat("D-401") if k.startswith("P-401") else None)
            if q["kode"].startswith(("LAMPU", "KONTROL")) or not c: continue
            x, y, b = c; ab = pusat(q["kode"]) is None and q["kode"][-1] in "AB" and "/" not in q["kode"]
            if ab: i = q["kode"].endswith("B"); L = (b[1] - b[0], b[3] - b[2]); x, y = (x + (L[0] / 4 if i else -L[0] / 4), y) if L[0] > L[1] else (x, y + (L[1] / 4 if i else -L[1] / 4)); x, y = ((c[0] + (x - c[0]) * max(1, 26 * n / L[0]), y) if L[0] > L[1] else (x, c[1] + (y - c[1]) * max(1, 13 * n / L[1]))); l.teks(*[f((x, y))[0], f((x, y))[1] - .7], q["kode"], 1.5, "tengah", latar=True); hal.append(box(f((x, y))[0] - 5, f((x, y))[1] - 1.5, f((x, y))[0] + 5, f((x, y))[1] + 1.5))
            elif q["kode"] != "LCP-01": l.teks(*[f((x, y))[0], f((x, y))[1] - .7], c and (q["kode"] if not k.startswith("P-401") else "D-401"), 1.5, "tengah", latar=True); hal.append(box(f((x, y))[0] - 5, f((x, y))[1] - 1.5, f((x, y))[0] + 5, f((x, y))[1] + 1.5))
            r = rute(b[0] if x > X1 else x, b[3] if y < Y0 else y, 150 if X0 < x < X1 and y > Y0 else 40); p = garis(r, "daya"); nm.append((q["no"], p))
        for a in alat:
            if a.startswith(("F-", "BX")): c = pusat(a); p = f(c[:2]) if c else None; (l.teks(p[0], p[1] - .7, a, 1.6, "tengah", latar=True), hal.append(box(p[0] - 4, p[1] - 1.5, p[0] + 4, p[1] + 1.5))) if c else None
        ls = {}; [ls.setdefault(i, k) for k, i, _, _ in self.pelampung()]; ns = 0
        for i, k in ls.items():
            r = self.cari(i); bp = next((self.batas_benda(a["kode"] + " ") for a in M.alat if "pompa" in a["nama"].lower() and self.batas_benda(a["kode"] + " ") and r["x0"] < self.batas_benda(a["kode"] + " ")[0] < r["x1"] and r["y0"] < self.batas_benda(a["kode"] + " ")[2] < r["y1"]), None); x, y = ((bp[0] - 220, (bp[2] + bp[3]) / 2 - 150) if bp and bp[0] - 500 > r["x0"] else (r["x1"] - 200, (r["y0"] + r["y1"]) / 2)); ns += 1; p = garis(rute(x, y, -60 * ns), "ktrl", [1.3, .8]); nm.append((f"S{ns}", p)); c = f((x, y)); l.lingkar(*c, 2.6, .18, WE["ktrl"], PUTIH); l.teks(c[0], c[1] + .3, "LS", 1.3, "tengah", cek=False); l.teks(c[0], c[1] - 1.6, k[3:], 1.2, "tengah", cek=False); hal.append(box(c[0] - 3, c[1] - 3, c[0] + 3, c[1] + 3))
        lp = []
        for a in P or [[pn[0] - 500, pn[1] + 500, pn[2] - 600, pn[3] + 100]]:
            pj = a[1] - a[0] >= a[3] - a[2]; k = 2 if max(a[1] - a[0], a[3] - a[2]) > 3000 else 1; lp.append([(a[0] + (a[1] - a[0]) * (i + .5) / k, a[2] + 170) if pj else (a[1] - 130, a[2] + (a[3] - a[2]) * (i + .5) / k) for i in range(k)])
        nl = 0
        for j, q in enumerate(lp):
            dekat = min(abs(x - px) + abs(y - py) for x, y in q) < 5000 and q[0][1] < Y0 or tmp; r = [(px - 250, pn[2]), (px - 250, q[0][1]), *q[::-1]] if dekat else rute(q[0][0] if q[0][0] <= X1 else q[0][0], q[0][1], 80) + q[1:]; p = garis(r, "lampu"); nm.append(("K" + str(next(i + 1 for i, v in enumerate(S) if v["kode"] == "LAMPU")), p)) if j == 0 else None
            for x, y in q: nl += 1; c = f((x, y)); l.lingkar(*c, 1.7, .18, W, (252, 236, 170)); [l.garis([(c[0] - 1.2, c[1] - 1.2 * t), (c[0] + 1.2, c[1] + 1.2 * t)], .13, W, lapis="NOTASI") for t in (1, -1)]; l.teks(c[0] + 2.4, c[1] - 2.4, f"L{nl}", 1.5); hal.append(box(c[0] - 2, c[1] - 2.6, c[0] + 5, c[1] + 2))
        l.kotak_isi(*f((pn[0], pn[2])), *f((pn[1], pn[3])), .3, (236, 214, 208)); c = f((px, py)); l.teks(c[0], c[1] - .7, "LCP-01", 1.5 if (pn[1] - pn[0]) * s > 10 else 1.2, "tengah", True, cek=False); a, b = f((pn[0], pn[2])), f((pn[1], pn[3])); hal.append(box(a[0], a[1], b[0], b[1])); kn = min([b[0] - pn[1] for a in M.alat for b in [self.batas_benda(a["kode"] + " ")] if b and b[0] > pn[1] and b[2] < pn[2] + 100 and b[3] > pn[2] - 400] or [9e9]); jb = min(650, max(120, kn / 2)); e = f((pn[1] + jb, pn[2] + 80)); garis([(pn[1], pn[2] + 80), (pn[1] + jb, pn[2] + 80)], "bumi"); tb = "PEMBUMIAN MAKS 5 OHM" if kn * s > 45 else ""; l.garis([e, (e[0], e[1] - 2)], .3, WE["bumi"], lapis="NOTASI"); [l.garis([(e[0] - v, e[1] - 2 - i * .8), (e[0] + v, e[1] - 2 - i * .8)], .3, WE["bumi"], lapis="NOTASI") for i, v in enumerate((2, 1.3, .6))]; l.teks(e[0] + 3.5, e[1] - 3, tb, 1.7) if tb else None; hal.append(box(e[0] - 3, e[1] - 5, e[0] + (36 if tb else 3), e[1]))
        p = garis([(px, pn[2]), (px, pn[2] - 1100)], "daya", [2.2, 1.2]); nm.append(("K0", p)); l.teks(p[1][0] + 2, p[1][1] + .5, "DARI SUMBER LISTRIK", 1.7); hal.append(box(p[1][0] + 1, p[1][1] - 1, p[1][0] + 34, p[1][1] + 3)); u = ((p[0][0] + p[1][0]) / 2, (p[0][1] + p[1][1]) / 2); l.garis([(u[0], u[1] + 1.7), (u[0] - 1.1, u[1] - 1.1), (u[0] + 1.1, u[1] - 1.1)], 0, W, isi=W, tutup=True, lapis="NOTASI"); sk = f((pn[0] - 200, pn[2] + 60)); l.kotak_isi(sk[0] - 1.5, sk[1] - 1.1, sk[0] + 1.5, sk[1] + 1.1, .18, PUTIH); l.teks(sk[0], sk[1] - .6, "SK", 1.2, "tengah", cek=False); hal.append(box(sk[0] - 2, sk[1] - 2, sk[0] + 2, sk[1] + 2))
        for r in self.ruang:
            best = None; L = lebar_teks(r["kode"], 1.9, True) / 2 + .6
            for fy in (.75, .5, .25):
                for fx in (.5, .25, .75): c = f((r["x0"] + (r["x1"] - r["x0"]) * fx, r["y0"] + (r["y1"] - r["y0"]) * fy)); k = box(c[0] - L, c[1] - 1.4, c[0] + L, c[1] + 1.4); v = sum(k.intersects(q) for q in jalur + hal); best = (v, c, k) if best is None or v < best[0] else best
            l.teks(best[1][0], best[1][1] - .8, r["kode"], 1.9, "tengah", True, latar=True); hal.append(best[2])
        # nomor jalur
        for no, q in nm:
            tk = sorted(zip(q, q[1:]), key=lambda v: -math.dist(*v)); best = None
            for a, b in tk:
                for u in (.5, .3, .7, .85, .15):
                    p = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
                    for R in (6.5, 9, 12, 16):
                        for t in range(0, 360, 30):
                            c = (p[0] + R * math.cos(math.radians(t)), p[1] + R * math.sin(math.radians(t))); k = box(c[0] - 2.5, c[1] - 2.5, c[0] + 2.5, c[1] + 2.5); g = LineString([p, c])
                            if any(k.intersects(v) or g.intersects(v) for v in hal): continue
                            v = R + 5 * sum(k.intersects(j) for j in jalur) + 2 * (sum(g.intersects(j) for j in jalur) - 1)
                            if best is None or v < best[0]: best = (v, p, c, k)
            if best: _, p, c, k = best; d = math.dist(p, c); l.garis([p, (c[0] - (c[0] - p[0]) / d * 2.2, c[1] - (c[1] - p[1]) / d * 2.2)], "tipis", W, lapis="NOTASI"); l.lingkar(*p, .4, 0, W, W); l.balon(*c, no, 2.2); hal.append(k)
        yb = 42 + (w[3] - w[1]) * s; l.judul_gambar(18, Y(yb + 12), "DENAH TITIK LISTRIK DAN JALUR KABEL", l.skala); G = {}
        for q in S:
            k = q["kode"].rstrip("AB").rstrip("/").rstrip("A")
            if q["kode"] not in ("LAMPU", "KONTROL"): G.setdefault((k, q["kabel"]), []).append(q["no"])
        R = [["K0", "LCP-01", U["kabel"], "DARI SUMBER LISTRIK, DITANAM 60 cm DI BAWAH TANAH, PIPA HDPE 2\". UKURAN DICEK LAGI KALAU LEBIH DARI 50 m"]]; DL = lambda k: "DI SISI DINDING BAK, KOTAK SAMBUNG IP66 DI ATAS MUKA AIR, LALU KABEL BAWAAN POMPA" if (c := pusat(k)) and X0 < c[0] < X1 and Y0 < c[1] < Y1 else "SISI LUAR DINDING BAK, PIPA GALVANIS 1\", KLEM TIAP 1 m"
        R += [[", ".join(v), k, (f"{len(v)} X " if len(v) > 1 else "") + kb, DL(k) if not k.startswith(("P-30", "P-40")) else "DI RANGKA KANOPI, TURUN KE TIAP ALAT, PIPA CONDUIT 3/4\""] for (k, kb), v in G.items()]; R += ([[", ".join(f"S{i + 1}" for i in range(ns)), "PELAMPUNG", "NYYHY 4X0,75 mm²", "PIPA CONDUIT 3/4\" TERPISAH DARI KABEL DAYA"]] if ns else []) + [[next(q["no"] for q in S if q["kode"] == "LAMPU"), "LAMPU, SK", "NYY 3X1,5 mm²", "LAMPU DI KANOPI ATAU TIANG, SK STOP KONTAK LUAR RUANG DI SAMPING PANEL"]]; l.tabel(18, Y(yb + 21), [("NO", 14, "tengah"), ("KE", 20, "tengah"), ("KABEL", 38, "kiri"), ("JALUR DAN PELINDUNG", 128, "kiri")], R, 1.65 if len(R) < 12 else 1.35)
        x, yy = 298, Y(44); l.utara(345, Y(24)); l.sub(x, yy, "NOTASI")
        for i, (t, w_, p) in enumerate((("KABEL DAYA", "daya", None), ("KABEL PELAMPUNG", "ktrl", [1.3, .8]), ("KABEL LAMPU", "lampu", None), ("KABEL PEMBUMIAN, MAKS 5 OHM", "bumi", None))): b = yy - 6 - i * 5; l.garis([(x, b), (x + 10, b)], .5, WE[w_], p, "NOTASI"); l.teks(x + 13, b - .75, t, 1.75)
        b = yy - 28; l.lingkar(x + 5, b, 2.6, .18, WE["ktrl"], PUTIH); l.teks(x + 5, b - .6, "LS", 1.4, "tengah"); l.teks(x + 13, b - .75, "SAKLAR PELAMPUNG", 1.75); b -= 6.5; l.lingkar(x + 5, b, 1.7, .18, W, (252, 236, 170)); [l.garis([(x + 3.8, b - 1.2 * t), (x + 6.2, b + 1.2 * t)], .13, W, lapis="NOTASI") for t in (1, -1)]; l.teks(x + 13, b - .75, "LAMPU LED 20 W", 1.75); b -= 5.8; l.kotak_isi(x + 3.5, b - 1.2, x + 6.5, b + 1.2, .18, PUTIH); l.teks(x + 5, b - .6, "SK", 1.3, "tengah"); l.teks(x + 13, b - .75, "STOP KONTAK LUAR RUANG", 1.75); b -= 12; l.sub(x, b, "YANG HARUS DIBUMIKAN"); l.daftar(x, b - 5, ["RANGKA PANEL DAN SEMUA RANGKA MOTOR.", "RAILING, TANGGA, DAN TIANG KANOPI.", "PIPA UDARA GALVANIS."], 68, 1.75)

    # ---------------------------------------------------------------- diagram satu garis
    def el_garis(self, l):
        l.skala = "TANPA SKALA"; S = self.sirkit(); U = self.utama(); g = lambda *p, t=.25: l.garis([(a, Y(b)) for a, b in p], t, W, lapis="NOTASI"); K = lambda a, b, c, d, isi=PUTIH, t=.2: l.kotak_isi(a, Y(d), c, Y(b), t, isi); T = lambda x, y, s, h=1.8, r="kiri", b=False: l.teks(x, Y(y) - h * .43, s, h, r, b); l.kotak_isi(18, Y(128), 362, Y(34), .25, None, putus=[2.4, 1.4]); T(21, 38, "LCP-01", 2.6, b=True); T(21, 42, "PANEL LUAR RUANG IP55", 1.7)
        def mcb(a, b): g((a, b), (a, b + 3)); g((a, b + 7), (a - 2, b + 3.4), t=.35); g((a - .8, b + 2.2), (a + .8, b + 3.8), t=.2); g((a - .8, b + 3.8), (a + .8, b + 2.2), t=.2); g((a, b + 7), (a, b + 10))
        def ktk(a, b): g((a, b + 7), (a - 2, b + 3.4), t=.35); g(*[(a + .9 * math.cos(t * math.pi / 8), b + 2.4 - .9 * math.sin(t * math.pi / 8)) for t in range(9)], t=.2); g((a, b), (a, b + 1.8)); g((a, b + 7), (a, b + 10))
        g((80, 14), (80, 40)); T(83, 15, f"DARI SUMBER LISTRIK, {U['sumber']}", 1.9); T(83, 18.5, U["kabel"]); mcb(80, 40); T(83, 44, "MCB UTAMA"); T(83, 47, f"{'4P' if U['tiga'] else '2P'} {U['mcb']} A, 6 kA"); g((80, 50), (80, 62)); g((30, 62), (350, 62), t=.8); T(262, 59.3, "REL 3 FASA + N + PE" if U["tiga"] else "REL FASA + N + PE")
        for a, t, s in ((120, "SPD", "ARESTER TIPE 2"), (170, "VM / A", "VOLT, AMPERE")) + (((215, "PFR", "URUTAN FASA"),) if U["tiga"] else ()): g((a, 62), (a, 54)); K(a - 6, 48, a + 6, 54); T(a, 51, t, 1.7, "tengah"); T(a, 45.5, s, 1.6, "tengah")
        dx = min(41, 320 / len(S)); h = 1.6 if dx > 26 else 1.3
        for i, q in enumerate(S):
            a = 40 + i * dx; akhir = q["kode"] == "KONTROL"; g((a, 62), (a, 66)); mcb(a, 66); T(a + 2.5, 66, q["no"], 1.9, b=True); [T(a + 2.5, 70 + j * 2.7, t, h) for j, t in enumerate(bungkus(q["pengaman"], h, dx - 6))]
            if q["kontaktor"]: ktk(a, 76); g((a, 86), (a, 88)); [T(a + 2.5, 81 + j * 2.6, t, h) for j, t in enumerate(bungkus(q["kontaktor"], h, dx - 6))]
            else: g((a, 76), (a, 88))
            g((a, 88), (a, 100 if akhir else 132))
            if akhir: r = min(13, dx / 2 - 1); K(a - r, 100, a + r, 116, (238, 243, 248)); [T(a, 103.5 + j * 4.2, t, 1.5 if dx > 30 else 1.0, "tengah") for j, t in enumerate(("RELAY PELAMPUNG", "TIMER 24 JAM", "ALARM LAMPU, SIRENE"))]; continue
            if q["tiga"]: [g((a + d - .8, 121.5), (a + d + .2, 119), t=.13) for d in (-2, 0, 2)]
            [T(a + 3.5, 119 + j * 2.7, t, h) for j, t in enumerate(bungkus(q["kabel"], h, dx - 6))]
            if not q["motor"]: l.lingkar(a, Y(136), 4, .25, W, (252, 240, 196)); g((a - 2.8, 133.2), (a + 2.8, 138.8), t=.18); g((a - 2.8, 138.8), (a + 2.8, 133.2), t=.18)
            else: l.lingkar(a, Y(136.5), 4.5, .25, W, PUTIH); T(a, 135.6, "M", 2.4, "tengah", True); T(a, 138.8, "3~" if q["tiga"] else "1~", 1.5, "tengah")
            T(a, 144.5, q["kode"], 2.1 if dx > 26 else 1.6, "tengah", True); T(a, 148, f"{_s(q['kw'])} kW", 1.7, "tengah")
        l.judul_gambar(18, Y(158), "DIAGRAM SATU GARIS LCP-01", "TANPA SKALA"); t = 1.65 if len(S) < 12 else 1.4
        y = l.tabel(18, Y(168), [("NO", 8, "tengah"), ("ALAT", 18, "tengah"), ("URAIAN", 52, "kiri"), ("FASA", 18, "tengah"), ("KW", 10, "tengah"), ("ARUS (A)", 14, "tengah"), ("PENGAMAN", 28, "kiri"), ("KABEL", 26, "kiri")], [[q["no"], q["kode"], q["uraian"], "3 X 380 V" if q["tiga"] else "1 X 220 V", _s(q["kw"]), _n(q["arus"]), q["pengaman"], q["kabel"]] for q in S] + [f"BEBAN TERPASANG {_n(U['kw'])} kW, JALAN BERSAMA {_n(U['jalan'])} kW, PEMAKAIAN {_n(self.h['kwh'])} kWh PER HARI"], t) - 6
        ab = {q["kode"] for q in S}; l.daftar(18, y, ["ARUS DIHITUNG DARI DAYA MOTOR: 3 FASA FAKTOR DAYA 0,8 DAN EFISIENSI 80%, 1 FASA 0,7 DAN 75%.", f"DAYA SAMBUNG MINIMAL {_s(U['kva'])} kVA. MOTOR DIHIDUPKAN LANGSUNG (DOL).", "TIAP MOTOR PUNYA SAKLAR AUTO-0-MANUAL, LAMPU JALAN, DAN LAMPU GANGGUAN. ADA TOMBOL STOP DARURAT DI PINTU."] + (["BLOWER B-101A DAN B-101B SALING MENGUNCI."] if "B-101B" in ab else []) + (["P-301A DAN P-301B BOLEH JALAN BERSAMA HANYA SAAT MANUAL."] if "P-301B" in ab else []), 172, 1.7)
        lv = self.pelampung(); z = {(i, n): p for n, (_, i, p, _) in enumerate(lv)}; fz = lambda p: p if isinstance(p, str) else peil(p); R = []; bw = self.p["susunan"] == "bawaan"; d = {}; [d.setdefault(i, []).append((k, p, t_)) for k, i, p, t_ in lv]
        if bw:
            if "EQ" in d: k = d["EQ"][0]; R.append(["P-101", f"{k[0]} L: JALAN. LL ({fz(k[1])}): BERHENTI. H: ALARM LAMPU. HH: ALARM SIRENE"])
            R.append(["B-101A/B" if "B-101B" in ab else "B-101", "JALAN 24 JAM" + (", BERGANTIAN TIAP 12 JAM LEWAT TIMER. SATU GANGGUAN, YANG LAIN LANGSUNG JALAN DAN ALARM" if "B-101B" in ab else "")])
            if "PN1" in d: k = d["PN1"]; R.append(["P-301A", f"{k[0][0]} {fz(k[0][1])}: JALAN. {fz(k[1][1])}: BERHENTI" + (f". {d['PN2'][0][0]} {fz(d['PN2'][0][1])}: BERHENTI" if "PN2" in d else "")]); R.append(["P-301B", "BACKWASH, MANUAL 10 MENIT TIAP TABUNG" + (f". {d['PN2'][0][0]} RENDAH: BERHENTI" if "PN2" in d else "") + ". BISA MENGGANTIKAN P-301A"])
            if self.p["sistem"]["klorin"]: R.append(["P-401A/B", "JALAN HANYA SAAT P-301A JALAN. SATU DIPAKAI, SATU CADANGAN"])
        else: R += [[b[0], "; ".join(t_ for k, p, t_ in [v for q in d.values() for v in q] if t_.startswith(b[0])) or ("JALAN 24 JAM" if b[5] >= 23.9 else f"JALAN {_n(b[5], 0)} JAM PER HARI LEWAT TIMER")] for b in self.h["beban"]]
        R += [[b[0], "IKUT ALIRAN MASUK UNIT DEPAN"] for b in self.h["beban"] if bw and b[0].startswith(("MX-", "D-U"))] + [["LAMPU", "SAKLAR CAHAYA, BISA DIPAKSA NYALA DARI PINTU PANEL"], ["LISTRIK PADAM", "SEMUA KEMBALI KE AUTO" + (", BLOWER JALAN LEBIH DULU, POMPA MENYUSUL 30 DETIK" if any("blower" in b[1].lower() for b in self.h["beban"]) else "")]]; l.sub(204, Y(164), "URUTAN KERJA OTOMATIS"); y = l.tabel(204, Y(168), [("ALAT", 20, "tengah"), ("SYARAT", 138, "kiri")], R, t) - 9
        if d: nm = {r["id"]: f"{r['kode']} {r['nama']}" for r in self.ruang}; l.sub(204, y, "PELAMPUNG"); l.tabel(204, y - 4, [("KODE", 20, "tengah"), ("BAK", 50, "kiri"), ("JUMLAH", 18, "tengah"), ("TITIK", 70, "kiri")], [[q[0][0], nm[i], 4 if i == "EQ" else 2, "LL, L, H, HH" if i == "EQ" else " DAN ".join(fz(v[1]) for v in q)] for i, q in d.items()], t)
