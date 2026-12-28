"""Lembar pipa PL: profil hidrolis, denah tiap jenis pipa, isometri, selongsong dan penyangga, daftar alat dan bahan.
Pipa digambar dari komponen model (pipa, fitting, katup, klem), jadi jumlah dan letaknya sama dengan model 3D dan RAB."""
import math
import numpy as np
from shapely.geometry import box, LineString, Point
from . import pandang as V
from .gambar_ar import INCI
from .kanvas import WARNA_DASAR, PUTIH, TINGGI, ISI, besar, bungkus, lebar_teks, peil
from .pipa import SELONGSONG, JARAK_KLEM, UK

_n = lambda v, k=1: f"{v:,.{k}f}".replace(",", "x").replace(".", ",").replace("x", ".")
Y = lambda t: TINGGI - t
inci = lambda od: f'{INCI[od]}"' if od in INCI else f"{od} MM"
WR = {"p_limbah": (150, 112, 82), "p_filter": (70, 156, 110), "p_udara": (78, 162, 206), "p_lumpur": (208, 132, 62), "p_klorin": (208, 174, 40), "p_vent": (140, 148, 156)}
ODU = {v[0]: k for k, v in UK.items()}; AIRB = (220, 235, 243); BT = (228, 230, 232); W = WARNA_DASAR
KET = {"Pipa masuk air limbah": "MIRING MINIMAL 1% KE BAK", "Lubang udara pipa balik": "UJUNG MENGHADAP BAWAH, JANGAN DITUTUP", "Pipa boks pembagi ke pra-sedimentasi": "UJUNG BAWAH DI BAWAH MUKA AIR", "Pipa anaerob ke aerasi": "DUA UJUNG TERENDAM", "Pipa sedimentasi ke penampung 1": "DARI LANTAI TALANG", "Pipa airlift lumpur": "MIRING 2% KE BAK AEROB, CAMLOCK UNTUK SEDOT", "Pipa hisap lumpur anaerob": "CAMLOCK UNTUK TRUK SEDOT",
       "Pipa udara utama": "DARI DUA BLOWER, CHECK VALVE DAN BALL VALVE TIAP BLOWER", "Pipa turun diffuser galvanis": "SATU VALVE TIAP BARIS, DIJANGKAU DARI PELAT INJAK", "Pipa baris diffuser": "DIKLEM KE LANTAI, HARUS RATA AIR", "Pipa udara airlift": "MASUK KE PIPA NAIK AIRLIFT", "Pipa isap pompa filter": "FOOT VALVE DI UJUNG ISAP", "Pipa keluar ke drainase": "LEHER NAIK SUPAYA METER SELALU PENUH AIR", "Lubang udara pipa keluar": "UJUNG MENGHADAP BAWAH, JANGAN DITUTUP"}
SIMBOL = dict(valve="BALL VALVE", check="CHECK VALVE", union="WATER MUR", gauge="PENUNJUK TEKANAN", dop="DOP ATAU CAMLOCK", slv="SELONGSONG", meter="METER AIR")
JK = {"Ball valve": "valve", "Check valve": "check", "Foot valve": "foot", "Water mur": "union", "Flens": "union", "Pressure gauge": "gauge", "Meter air": "meter", "Dop": "dop", "Camlock dan tutup": "dop", "Selongsong": "slv"}


class Perpipaan:
    def daftar_perpipaan(self, A):
        N = self.M.jar.net
        if not N: return
        nk = [n for n in N if n["warna"] in ("p_limbah", "p_vent")]; nu = [n for n in N if n["warna"] == "p_udara"]; nl = [n for n in N if n not in nk and n not in nu]; no = [2]
        def B(j, f): A(f"PL-01{no[0]:02d}", j, f); no[0] += 1
        B("PROFIL HIDROLIS", self.pl_profil)
        if nk: B("DENAH PIPA AIR LIMBAH" + (" DAN VENTILASI" if any(n["warna"] == "p_vent" for n in nk) else ""), lambda l: self.pl_denah(l, nk, "air"))
        if nu: B("DENAH PIPA UDARA DAN DIFFUSER", lambda l: self.pl_denah(l, nu, "udara"))
        if nl: ft = self.h.get("pompa_filter") and self.batas_benda("F-30"); s = " DAN ".join((["LUMPUR"] if any(n["warna"] == "p_lumpur" for n in nl) else []) + (["OLAHAN"] if any(n["warna"] == "p_filter" for n in nl) else [])); B("DENAH PIPA LUMPUR, FILTER" + (", DAN KLORIN" if self.batas_benda("Selang") else "") if ft else f"DENAH PIPA {s or 'LAIN'}", (lambda l: self.pl_filter(l, nl)) if ft else lambda l: self.pl_denah(l, nl, "lain"))
        B("ISOMETRI PIPA", self.pl_iso)
        if self.M.jar.selongsong: B("DETAIL SELONGSONG DAN PENYANGGA PIPA", self.pl_detail)
        B("DAFTAR ALAT DAN BAHAN PIPA", self.pl_daftar)

    # ---------------------------------------------------------------- komponen pipa
    def komponen(self, nets):
        nm = {n["nama"]: n for n in nets}; o = []
        for q in self.M.pasang:
            i = self.M.definisi[q["definisi"]]["info"]
            if q["grup"] in nm and i.get("jenis"): x, z = np.array(q["x"], float), np.array(q["z"], float); od = ODU.get(i["ukuran"], 60); o.append(dict(j=i["jenis"], o=np.array(q["o"], float), x=x, y=np.cross(z, x), od=od, i=i, w=WR.get(nm[q["grup"]]["warna"], (120, 120, 120)), n=q["grup"], l=i.get("tampak_mm", 0), cb=ODU.get(i.get("cabang"), od)))
        return o

    def gpipa(self, l, K, f, sk, dalam=lambda p: p[2], sb=1.0, batas=None):
        """gambar pipa: f = titik model ke kertas, sk = skala, dalam = urutan gambar"""
        from .pipa import FT
        sg, sy = [], []; t = lambda o, d, a: o + d * a
        for q in K:
            o, x, y, od, w, j = q["o"], q["x"], q["y"], q["od"], q["w"], q["j"]; a = FT["pvc"][od][0]
            if j == "Pipa": sg.append((o, t(o, x, q["l"]), od, w))
            elif j == "Elbow 90": sg += [(o, t(o, x, a), od, w), (o, t(o, y, a), od, w)]
            elif j.startswith("Tee"): sg += [(t(o, x, -a), t(o, x, a), od, w), (o, t(o, y, FT["pvc"][q["cb"]][0] + 10), q["cb"], w)]
            elif j.startswith(("Soket", "Reducer")): sg.append((t(o, x, -45), t(o, x, 45), od, w))
            elif j.startswith("Klem"):
                if "sadel" in j: sg.append((t(o, x, -30), t(o, x, 30), od, w))
            elif j == "Selongsong": sy.append(q)
            else: h = q["i"].get("panjang_mm", 60) / 2; sg.append((t(o, x, -h), t(o, x, h), od, w)); sy.append(q)
        for a, b, od, w in sorted(sg, key=lambda s: max(dalam(s[0]), dalam(s[1]))):
            p, q = f(a), f(b); tb = max(od / sk, .35)
            if math.dist(p, q) < .25:
                if batas is None or batas.contains(Point(p)): l.lingkar(*p, max(tb / 2, .45), .18, tuple(int(v * .7) for v in w), PUTIH, "MODEL")
            else:
                g = LineString([p, q]) if batas is None else LineString([p, q]).intersection(batas)
                if g.geom_type == "LineString" and g.length > .05: self.batang_pipa(l, *g.coords, tb, w)
        for q in sy:
            if batas is None or batas.contains(Point(f(q["o"]))): self.simbol(l, q, f, sb)

    def batang_pipa(self, l, p, q, t, w):
        L = math.dist(p, q); u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L); n = (-u[1] * t / 2, u[0] * t / 2); l.garis([(p[0] + n[0], p[1] + n[1]), (q[0] + n[0], q[1] + n[1]), (q[0] - n[0], q[1] - n[1]), (p[0] - n[0], p[1] - n[1])], 0, w, isi=w, tutup=True)

    def simbol(self, l, q, f, b=1.0):
        p = f(q["o"]); t = f(q["o"] + q["x"] * 100); d = (t[0] - p[0], t[1] - p[1]); L = math.hypot(*d); dt = L < .3; u = (1, 0) if dt else (d[0] / L, d[1] / L); n = (-u[1], u[0]); r = lambda a, c: (p[0] + u[0] * a * b + n[0] * c * b, p[1] + u[1] * a * b + n[1] * c * b); g = lambda *v, t=.18, **k: l.garis([r(*c) for c in v], t, W, lapis="NOTASI", **k); j = JK.get(q["j"])
        if j in ("valve", "check", "foot"):
            if j == "foot" and dt: return
            if dt: l.lingkar(*p, 1.2 * b, .18, W, PUTIH); g((-.85, -.85), (.85, .85)); g((-.85, .85), (.85, -.85))
            else: g((-1.6, -1.1), (-1.6, 1.1), (1.6, -1.1), (1.6, 1.1), isi=PUTIH, tutup=True)
            if j == "check": l.lingkar(*p, .5 * b, 0, W, W)
        elif j == "union":
            if not dt: [g((a, -1.1), (a, 1.1), t=.2) for a in (-.35, .35)]
        elif j == "gauge": l.lingkar(*p, 1.0 * b, .18, W, (240, 214, 214))
        elif j == "meter": l.kotak_isi(p[0] - 1.8 * b, p[1] - 1.8 * b, p[0] + 1.8 * b, p[1] + 1.8 * b, .2, PUTIH); l.teks(p[0], p[1] - .7, "W", 1.7, "tengah", cek=False)
        elif j == "dop":
            if dt: l.lingkar(*p, .9 * b, .2, W, (200, 200, 200))
            else: g((0, -1.3), (0, 1.3), t=.35)
        elif j == "slv" and not dt:
            h = q["i"].get("tebal_beton_mm", 200) / 2; k = f(q["o"] + q["x"] * h); e = math.dist(k, p) / b
            if e > .4: [g((-e, s * 1.35), (e, s * 1.35), t=.25) for s in (-1, 1)]

    # ---------------------------------------------------------------- dasar denah
    def dasar_denah(self, l, f, alat=(), kode=True, sekat=True):
        M = self.M; K = lambda a, t, i, **k: l.kotak_isi(*f((a[0], a[2], 0)), *f((a[1], a[3], 0)), t, i, **k); P = [q["tambahan"][0] for n, q in M.beton.items() if q["kelas"] == "pad"]
        for s in M.sel: t = s["t"]; K((s["x0"] - t, s["x1"] + t, s["y0"] - t, s["y1"] + t), 0, BT)
        for a in P: K(a, .13, (244, 245, 246))
        X0, X1, Y0, Y1 = M.luar
        if self.p["susunan"] == "bawaan":
            for dp in (False, True):
                q = [s for s in M.sel if bool(s.get("depan")) == dp]
                if q: K((min(s["x0"] - s["t"] for s in q), max(s["x1"] + s["t"] for s in q), min(s["y0"] - s["t"] for s in q), max(s["y1"] + s["t"] for s in q)), .18, None)
        else: [K((s["x0"] - s["t"], s["x1"] + s["t"], s["y0"] - s["t"], s["y1"] + s["t"]), .13, None) for s in M.sel]
        for s in M.sel: K((s["x0"], s["x1"], s["y0"], s["y1"]), .13, PUTIH)
        if sekat:
            for q in M.beton.values():
                if q["kelas"] == "sekat": a = q["tambahan"][0]; dl = a[4] <= min(s["dasar"] for s in M.sel) + 5 or a[4] < -900; K(a, .13 if dl else .09, BT if dl else (240, 241, 242), putus=None if dl else [.9, .6])
        for k in alat:
            b = self.batas_benda(k + " ")
            if b: K(b[:4], .13, (236, 238, 240), putus=[.9, .6])
        if kode: return self.letak_kode(l, f)
        return []

    def letak_kode(self, l, f, hindar=()):
        """kode bak di ruang kosong; -> kotak teks"""
        s = f((1000, 0, 0))[0] - f((0, 0, 0))[0]; o = []; R = [LineString([f(r["a"]), f(r["c"])]).buffer(1.4) for r in hindar if math.dist(f(r["a"]), f(r["c"])) > .01]
        for r in self.ruang:
            L = lebar_teks(r["kode"], 2.0, True) / 2 + .6; best = None; w = (r["x1"] - r["x0"]) * s / 1000; h = (r["y1"] - r["y0"]) * s / 1000
            for fy in (.8, .5, .2, .65, .35, .9):
                for fx in (.5, .3, .7, .2, .8):
                    x, y = f((r["x0"] + (r["x1"] - r["x0"]) * fx, r["y0"] + (r["y1"] - r["y0"]) * fy, 0)); k = box(x - L, y - 1.4, x + L, y + 1.4); c = sum(g.intersection(k).area for g in R) + sum(q.intersection(k).area * 3 for q in o) + (3 if fx * w < L or (1 - fx) * w < L else 0)
                    if best is None or c < best[0] - .01: best = (c, x, y, k)
            _, x, y, k = best; l.teks(x, y - .8, r["kode"], 1.9, "tengah", True, latar=True); o.append(k)
        return o

    def as_denah(self, l, f, yt, xk=16, ukur=True):
        M = self.M; X0, X1, Y0, Y1 = M.luar; xs, ys = self.g["x"], self.g["y"]
        for n, v in xs: x = f((v, 0, 0))[0]; l.garis_as(x, f((0, Y0 - 150, 0))[1], x, Y(yt + 4.5)); l.sumbu(x, Y(yt), n)
        for n, v in ys: y = f((0, v, 0))[1]; l.garis_as(xk + 4.5, y, f((X1 + 150, 0, 0))[0], y); l.sumbu(xk, y, n)
        if ukur: l.rantai([f((v, 0, 0))[0] for _, v in xs], Y(yt + 8), "x", [v for _, v in xs]); l.rantai([f((0, v, 0))[1] for _, v in ys], xk + 11, "y", [v for _, v in ys])

    def nomor(self, l, f, nets, halang=(), batas=None, awal=1, ruas=None):
        """balon nomor jalur di dekat pipanya; tidak menutup teks, pipa lain, atau balon lain"""
        kt = list(halang); P = [LineString([f(r["a"]), f(r["c"])]) for r in self.M.jar.ruas if r["n"]["nama"] in {n["nama"] for n in nets} and math.dist(f(r["a"]), f(r["c"])) > .1]; gr = []; o = {}
        for i, n in enumerate(nets):
            sg = [(a, b) for j in (ruas(n) if ruas else n["jalur"]) for a, b in zip(j, j[1:])]; tk = []
            for a, b in sorted(sg, key=lambda s: -math.dist(f(s[0]), f(s[1]))): p, q = f(a), f(b); tk += [((p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u), math.dist(p, q)) for u in (.5, .3, .7, .15, .85)]
            best = None
            for (p, L) in tk[:40]:
                if batas is not None and not batas.contains(Point(p)): continue
                for R in (6.5, 8.5, 11, 14, 18, 24):
                    for k in range(24):
                        t = math.radians(k * 15 + 45); m = (p[0] + R * math.cos(t), p[1] + R * math.sin(t)); c = Point(m).buffer(2.5); g = LineString([p, m])
                        if any(c.intersects(h) for h in kt) or any(g.intersects(h) for h in kt) or any(g.crosses(h) for h in gr) or (batas is not None and not batas.contains(c)): continue
                        s = R + sum(4 for h in P if h.intersects(c)) + sum(1.5 for h in P if h.crosses(LineString([(p[0] + math.cos(t), p[1] + math.sin(t)), m]))) + (0 if L > 5 else 1)
                        if best is None or s < best[0]: best = (s, p, m, c, g)
                if best and best[0] < 9: break
            if not best: continue
            _, p, m, c, g = best; kt.append(c); gr.append(g); d = math.dist(p, m); l.garis([p, (m[0] - (m[0] - p[0]) / d * 2.2, m[1] - (m[1] - p[1]) / d * 2.2)], "tipis", W, lapis="NOTASI"); l.lingkar(*p, .4, 0, W, W); l.balon(*m, str(i + awal), 2.2); o[n["nama"]] = m
        return kt

    def arah_alir(self, l, f, nets, min_=7, batas=None):
        """panah arah aliran di ruas mendatar terpanjang tiap jalur"""
        for n in nets:
            if n["tag"] == "vent": continue
            for j in n["jalur"][:3]:
                q = max(zip(j, j[1:]), key=lambda s: math.dist(f(s[0]), f(s[1]))); a, b = f(q[0]), f(q[1]); L = math.dist(a, b)
                if L < min_: continue
                u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); m = (a[0] + (b[0] - a[0]) * .4, a[1] + (b[1] - a[1]) * .4)
                if batas is not None and not batas.contains(Point(m)): continue
                r = lambda x, y: (m[0] + u[0] * x - u[1] * y, m[1] + u[1] * x + u[0] * y); l.garis([r(1.7, 0), r(-1.1, 1.1), r(-1.1, -1.1)], .09, W, isi=W, tutup=True, lapis="NOTASI")

    def nama_net(self, n):
        ke = {r["id"]: r["kode"] for r in self.ruang}; ke |= {k: v for q in self.M.sel for k, v in ((q["id"], ", ".join(self.kode_sel(q))),) if k not in ke}; a, b = ke.get(n["dari"]), ke.get(n["ke"]); s = n["nama"].split(",")[0].upper().replace("PIPA ", "", 1).replace("CUCI BALIK", "BACKWASH").replace("PEMISAH LEMAK", "GREASE TRAP")
        if a and b and n["warna"] == "p_limbah": s = f"{a} KE {b}"
        return s

    def baris_jalur(self, nets, awal=1):
        from .pid import katup_per_jalur
        kt = {q["nama"]: [k["kode"] for k in ks if k["kode"]] for q, ks in katup_per_jalur(self.M)}; R = []
        for i, n in enumerate(nets):
            hz = [z for j in n["jalur"] for a, b in zip(j, j[1:]) if math.dist(a, b) and abs(a[2] - b[2]) / math.dist(a, b) < .2 for z in (a[2], b[2])]; pe = "TEGAK" if not hz else peil((min(hz) + max(hz)) / 2) if max(hz) - min(hz) < 12 else f"{peil(min(hz))} S/D {peil(max(hz))}"; k = [t for t in (KET.get(n["nama"], ""), ", ".join(kt.get(n["nama"], []))) if t]
            R.append([i + awal, self.nama_net(n), inci(n["od"]), "GALV" if n["b"] == "galv" else "PVC", _n(sum(n.get("potong", [n["len"]])) / 1000), pe, ". ".join(k)])
        return R

    def tabel_jalur(self, l, x, y, nets, w=(6, 44, 12, 11, 10, 36, 76), t=1.6, awal=1):
        K = [("NO", w[0], "tengah"), ("JALUR", w[1], "kiri"), ("UKURAN", w[2], "tengah"), ("BAHAN", w[3], "tengah"), ("M", w[4], "kanan"), ("PEIL AS MENDATAR", w[5], "tengah"), ("KETERANGAN", w[6], "kiri")]; i = [j for j, q in enumerate(w) if q]; return l.tabel(x, y, [K[j] for j in i], [[r[j] for j in i] for r in self.baris_jalur(nets, awal)], t)

    def legenda_simbol(self, l, x, y, K, dx=34):
        ada = {JK.get(q["j"]) for q in K}; ada = {"valve" if a == "foot" else a for a in ada}; l.sub(x, y, "SIMBOL"); ks = [k for k in SIMBOL if k in ada]; balik = {v: k for k, v in list(JK.items())[::-1]}
        for i, k in enumerate(ks):
            a, b = x + i % 2 * dx, y - 5.5 - i // 2 * 5
            if k not in ("meter", "slv"): self.batang_pipa(l, (a, b), (a + 7, b), .9, (190, 196, 202))
            if k == "slv": [l.garis([(a + 1.5, b + s), (a + 5.5, b + s)], .25, W, lapis="NOTASI") for s in (-1.35, 1.35)]
            else: self.simbol(l, dict(j=balik[k], o=np.array([a + 3.5, b, 0]), x=np.array([1.0, 0, 0]), i={}), lambda p: (p[0], p[1]))
            l.teks(a + 9.5, b - .75, SIMBOL[k], 1.7)
        return y - 5.5 - ((len(ks) - 1) // 2) * 5 - 6

    # ---------------------------------------------------------------- denah satu jenis pipa
    def pl_denah(self, l, nets, jenis):
        M = self.M; K = self.komponen(nets); X0, X1, Y0, Y1 = M.luar; nama = {n["nama"] for n in nets}; pts = np.array([p for n in nets for j in n["jalur"] for p in j]); P = [q["tambahan"][0] for q in M.beton.values() if q["kelas"] == "pad"]
        w = (min([X0] + ([] if self.p["susunan"] == "bawaan" else [a[0] for a in P] + [b[0] for b in (self.batas_benda(a["kode"] + " ") for a in M.alat) if b])), min([Y0, max(pts[:, 1].min(), Y0 - 1200)] + [a[2] for a in P]), max([X1, min(pts[:, 0].max(), X1 + 1500)] + [a[1] for a in P]), max(Y1, min(pts[:, 1].max(), Y1 + 1300))); w = (min(w[0], max(pts[:, 0].min(), X0 - 900)), *w[1:]); nb = len(nets); tb = 14 + nb * 4.1; n = self.muat(w, 236, 281 - tb - 26 - 38, self.nmin); l.skala = f"1 : {n}"; s = 1 / n; ox = 45 - w[0] * s; oy = Y(38) - w[3] * s; f = lambda p: (ox + p[0] * s, oy + p[1] * s); bt = box(*f((w[0] - 200, w[1] - 100, 0)), *f((w[2] + 200, w[3] + 200, 0)))
        alat = [a["kode"] for a in M.alat if (a["kode"].startswith(("P-101", "BX")) if jenis == "air" else a["kode"].startswith("B-") if jenis == "udara" else True)] if self.p["susunan"] == "bawaan" else [a["kode"] for a in M.alat]; self.dasar_denah(l, f, alat, False); self.as_denah(l, f, 18, ukur=True)
        if jenis == "udara":
            for q in K:
                if "sadel" in q["j"]: l.lingkar(*f(q["o"]), 115 * s, .18, W, (214, 226, 233))
        self.gpipa(l, K, f, n, batas=bt); kt = self.letak_kode(l, f, [r for r in M.jar.ruas if r["n"]["nama"] in nama]); self.arah_alir(l, f, nets, batas=bt)
        for a in alat:
            b = self.batas_benda(a + " ")
            if b and jenis != "air": x, y = f(((b[0] + b[1]) / 2, b[3], 0)); L = lebar_teks(a, 1.6) / 2; l.teks(x, y + .8, a, 1.6, "tengah", latar=True); kt.append(box(x - L, y, x + L, y + 2.6))
        yb = 38 + (w[3] - w[1]) * s; self.nomor(l, f, nets, kt, box(38, Y(yb + 4), 292, Y(24)))
        x = sorted({X0, X1} | {round(q) for v in ({p[0] for n_ in nets for j in n_["jalur"] for p, q in zip(j, j[1:]) if abs(p[0] - q[0]) < 1 and X0 <= p[0] <= w[2]},) for q in v}); o = [x[0]]
        for v in x[1:]:
            if v - o[-1] >= 4.5 * n or v == X1: o.append(v)
        o = [v for i, v in enumerate(o) if v in (X0, X1) or not (0 < X1 - v < 4.5 * n)]; l.rantai([f((v, 0, 0))[0] for v in o], Y(yb + 6), "x", o)
        y = sorted({Y0, Y1} | {round(p[1]) for n_ in nets for j in n_["jalur"] for p, q in zip(j, j[1:]) if abs(p[1] - q[1]) < 1 and Y0 <= p[1] <= Y1}); o = [y[0]]
        for v in y[1:]:
            if v - o[-1] >= 4.5 * n or v == Y1: o.append(v)
        o = [v for v in o if v in (Y0, Y1) or not (0 < Y1 - v < 4.5 * n)]; l.rantai([f((0, v, 0))[1] for v in o], f((w[2], 0, 0))[0] + 8, "y", o, -2.5)
        jd = l.judul; l.judul_gambar(18, Y(yb + 17), jd, l.skala); self.tabel_jalur(l, 18, Y(yb + 26), nets, t=1.6 if nb < 16 else 1.45)
        # kolom kanan
        xk = 298; l.utara(345, Y(24)); yy = self.legenda_simbol(l, xk, Y(44), K); wr = {"p_limbah": "PIPA AIR LIMBAH", "p_vent": "PIPA VENTILASI", "p_udara": "PIPA UDARA", "p_lumpur": "PIPA LUMPUR", "p_filter": "PIPA AIR OLAHAN"}
        for k, t in wr.items():
            if any(q["warna"] == k for q in nets): self.batang_pipa(l, (xk, yy), (xk + 8, yy), 1.2, WR[k]); l.teks(xk + 11, yy - .75, t, 1.75); yy -= 5
        if jenis == "udara" and self.h.get("diffuser"): l.lingkar(xk + 4, yy - 1, 2.3, .18, W, (214, 226, 233)); l.teks(xk + 11, yy - 1.8, f"DIFFUSER 9 INCI, {self.h['diffuser']} BUAH", 1.75); yy -= 7
        else: l.lingkar(xk + 4, yy, 1, .18, (105, 78, 57), PUTIH); l.teks(xk + 11, yy - .75, "PIPA TEGAK", 1.75); yy -= 5
        yy -= 5; h = self.h
        if jenis == "udara" and h.get("blower"):
            b = h["blower"]; ma = self.cari("AE"); r = [["UDARA PERLU", f"{_n(b['udara'], 2)} m³/menit"], ["TEKANAN BLOWER", f"{_n(b['tekanan'], 0)} mmAq"], ["MOTOR BLOWER", f"{_n(b['kw'], 2).rstrip('0').rstrip(',')} kW"]] + ([["UDARA PER DIFFUSER", f"{_n(b['udara'] * 60 / h['diffuser'], 2)} m³/jam"]] if h.get("diffuser") else []); df = self.batas_benda("DF-", "Diffuser")
            if df and ma: r += [["MUKA KARET DIFFUSER", peil(df[5])], ["AIR DI ATAS DIFFUSER", f"{_n((ma['air'] - df[5]) / 1000, 2)} m"]]
            yy = l.tabel_judul(xk, yy, "DATA UDARA", [("", 40, "kiri"), ("", 26, "tengah")], r, t=1.7) - 6; l.daftar(xk, yy, ["DUA BLOWER BERGANTIAN TIAP 12 JAM.", "BARIS DIFFUSER HARUS RATA AIR, SELISIH MAKSIMAL 5 MM.", "BALL VALVE UDARA DARI KUNINGAN, DUDUKAN PTFE.", "UJI BOCOR DENGAN AIR SABUN SEBELUM BAK DIISI."] + (["VALVE UDARA AIRLIFT DIBUKA SEDIKIT, SETEL SAMPAI LUMPUR MENGALIR PELAN."] if any("airlift" in q["nama"].lower() for q in nets) else []), 66, 1.75)
        elif jenis == "air":
            t = ["PIPA MASUK MIRING MINIMAL 1% KE BAK. LETAK DAN PEILNYA DICOCOKKAN DENGAN JARINGAN DI LAPANGAN."]
            if h.get("vnotch"): v = h["vnotch"]; q = h["qf"]; g = lambda a: v * (a / q) ** .4; l.sub(xk, yy, "CARA SETEL UMPAN"); yy -= 5; t = [f"V-101 DIBUKA SAMPAI MISTAR V-NOTCH MENUNJUK {v:.0f} MM, ITU {_n(q)} m³/jam.", f"{g(q - .5):.0f} MM = {_n(q - .5)} DAN {g(q + .5):.0f} MM = {_n(q + .5)} m³/jam.", "V-102 TERBUKA, JANGAN DITUTUP RAPAT."] + t
            l.daftar(xk, yy, t, 66, 1.75)

    # ---------------------------------------------------------------- lumpur, filter, klorin
    def pl_filter(self, l, nets):
        M = self.M; XA, X1, Y0, Y1 = M.luar; X0 = min(q["x0"] - q["t"] for q in M.sel if not q.get("depan")); pd = max((q["tambahan"][0] for q in M.beton.values() if q["kelas"] == "pad" and q["tambahan"][0][3] <= Y0 + 50), key=lambda a: a[1] - a[0]); mx = max(q["tambahan"][0][1] for q in M.beton.values() if q["kelas"] == "pad"); n = self.muat((min(0, XA), 0, mx, Y1 - pd[2]), 210, 112, 50); s = 1 / n; f = lambda p: (46 + (p[0] - (0 if XA == X0 else XA)) * s, Y(38) - (Y1 - p[1]) * s)
        K = self.komponen(nets); nm = lambda q: q["n"]; self.dasar_denah(l, f, (), False); self.as_denah(l, f, 15); atas = [q for q in K if q["w"] == WR["p_lumpur"] or "isap" in nm(q).lower() or "pancing" in nm(q).lower()]; bt = box(*f((X0 - 400, Y0 - 100, 0)), *f((X1 + 100, Y1 + 100, 0))); self.gpipa(l, atas, f, n, batas=bt); nl = [q for q in nets if q["warna"] == "p_lumpur" or "isap" in q["nama"].lower()]
        urut = sorted(nets, key=lambda q: (q["warna"] != "p_lumpur" or "buang" in q["nama"], nets.index(q))); no = {q["nama"]: i + 1 for i, q in enumerate(urut)}; kt = self.letak_kode(l, f, [r for r in M.jar.ruas if r["n"] in nl]); self.arah_alir(l, f, nl, batas=bt); yb = 38 + (Y1 - pd[2]) * s
        for q in nl: kt = self.nomor(l, f, [q], kt, box(*f((X0 - 600, Y0 + 150, 0)), *f((X1, Y1, 0))), no[q["nama"]])
        l.judul_gambar(18, Y(yb + 7), "DENAH PIPA LUMPUR DAN BUANG BACKWASH", f"1 : {n}"); xt = max(246, f((mx, 0, 0))[0] + 8); wk = 360 - xt - 64; yt = self.tabel_jalur(l, xt, Y(20), urut, (6, 42, 11, 0, 9, 0, max(24, wk - 4)), 1.5)
        # denah area filter 1:25
        ks = [self.batas_benda(a["kode"] + " ") for a in M.alat]; kr = [b for b in ks if b and b[0] > pd[0] - 50 and b[1] < pd[1] + 50 and b[3] < Y0 + 50]; xr = max(b[1] for b in kr if b) + 150 if kr else pd[1]; dk = self.batas_benda("LCP-01 "); xr = min(xr, (dk[0] - 60) if dk and dk[0] > pd[0] else xr); w = (X0 - 400, pd[2] - 330, xr, Y0 + 640); m = self.muat(w, 154, 72, 25); u = 1 / m; l.skala = f"1 : {n}, 1 : {m}"; y0 = yb + 20; g = lambda p: (24 + (p[0] - w[0]) * u, Y(y0) - (w[3] - p[1]) * u); kb = box(*g(w), *g((w[2], w[3]))); C = lambda a, t, i, **k: (lambda q: l.bidang(q, i, t, W) if not q.is_empty else None)(box(*g((a[0], a[2])), *g((a[1], a[3]))).intersection(kb))
        l.bidang(box(*g((X0, Y0)), *g((min(X1, w[2]), w[3]))).intersection(kb), BT, 0); [C((q["x0"], q["x1"], q["y0"], q["y1"]), 0, PUTIH) for q in M.sel]; [l.garis([g((q["x0"], w[3])), g((q["x0"], q["y0"])), g((min(q["x1"], w[2]), q["y0"]))] + ([g((q["x1"], w[3]))] if q["x1"] < w[2] else []), .13, W) for q in M.sel if q["y0"] < w[3] and q["x0"] < w[2]]; l.garis([g((X0, w[3])), g((X0, Y0)), g((w[2], Y0))], .18, W); C(pd, 0, (244, 245, 246)); l.garis([g((w[2], pd[3])), g((pd[0], pd[3])), g((pd[0], pd[2])), g((w[2], pd[2]))], .13, W); fl = []
        for a in M.alat:
            b = self.batas_benda(a["kode"] + " ")
            if not b or b[0] < pd[0] - 20 or b[1] > w[2] + 20 or b[3] > Y0 + 20: continue
            c = g(((b[0] + b[1]) / 2, (b[2] + b[3]) / 2)); fl.append((a["kode"], b))
            if a["kode"].startswith(("F-", "D-")): r = min(b[1] - b[0], b[3] - b[2]) / 2 * u; l.lingkar(*c, r, .13, W, (236, 238, 240))
            else: C(b[:4], .13, (236, 238, 240))
        ft = [q for q in K if q["w"] != WR["p_lumpur"] or "buang" in nm(q)]; ft += [q for q in self.komponen([q for q in M.jar.net if "keluar" in q["nama"].lower() and q not in nets]) if q]; self.gpipa(l, ft, g, m, batas=kb); sl = next((b for b in M.benda if b["nama"].startswith("Selang")), None); hal = []
        if sl: b = self.batas_benda("Selang"); d = self.batas_benda("D-401 "); p = [((d[0] + d[1]) / 2, (d[2] + d[3]) / 2), ((d[0] + d[1]) / 2, -170), (b[0] + 60, -170), (b[0] + 60, w[3])]; l.garis([g(q) for q in p], .4, WR["p_klorin"], [1.5, .9], "NOTASI")
        for k, b in fl: c = g(((b[0] + b[1]) / 2, b[2])); L = lebar_teks(k, 1.8, True) / 2; l.teks(c[0], c[1] + 1.2, k, 1.8, "tengah", True, latar=True); hal.append(box(c[0] - L, c[1], c[0] + L, c[1] + 3))
        for r in self.ruang:
            a, b = max(r["x0"], w[0]), min(r["x1"], w[2])
            if r["y0"] < w[3] - 200 and b - a > 500: c = g((a + (b - a) * .62, w[3] - 130)); l.teks(*c, r["kode"], 1.9, "tengah", True, latar=True); hal.append(box(c[0] - 4, c[1] - 1, c[0] + 4, c[1] + 3))
        kd = box(kb.bounds[0] - 6, kb.bounds[1] - 5, kb.bounds[2] + 5, kb.bounds[3] - 1)
        for q in [q for q in urut if q["warna"] != "p_lumpur" or "buang" in q["nama"]]:
            if "pancing" in q["nama"].lower(): continue
            nl_ = lambda n_: [[p for p in j] for j in n_["jalur"]]; hal = self.nomor(l, g, [q], hal, kd, no[q["nama"]])
        ax = sorted({pd[0]} | {round((b[0] + b[1]) / 2) for _, b in fl}); ye = y0 + (w[3] - w[1]) * u; o = [ax[0]] + [b for a, b in zip(ax, ax[1:]) if b - a > 90]; l.rantai([g((v, 0))[0] for v in o], Y(ye + 7), "x", o); l.judul_gambar(18, Y(min(ye + 17, 281)), "DENAH AREA FILTER DAN KLORIN" if sl else "DENAH AREA FILTER", f"1 : {m}")
        # tampak dari selatan
        zt = max([b[5] for _, b in fl] + [1900]) + 60; ox = 204; y1 = y0 + 2; e = lambda p: (ox + (p[0] - w[0]) * u, Y(y1) - (zt - p[2]) * u); R = lambda a, b, c, d, t, i: l.kotak_isi(*e((a, 0, c)), *e((b, 0, d)), t, i); R(max(pd[0], w[0]), w[2] + 60, pd[4], pd[5], .25, B2); [l.garis([e((a, 0, 0)), e((b, 0, 0))], "tanah", (178, 160, 132)) for a, b in ((w[0], pd[0]), (w[2] + 60, w[2] + 350))]
        for k, b in fl:
            c = (b[0] + b[1]) / 2; r = min(b[1] - b[0], b[3] - b[2]) / 2; z0 = pd[5]
            if k.startswith("F-"):
                H = self.h["filter"][1] * 1000; P = [(c - r, z0 + 120), (c - r + 60, z0), (c + r - 60, z0), (c + r, z0 + 120), (c + r, z0 + H - 150), (c + 130, z0 + H), (c + 90, min(b[5], z0 + H + 220)), (c - 90, min(b[5], z0 + H + 220)), (c - 130, z0 + H), (c - r, z0 + H - 150)]; l.garis([e((a, 0, z)) for a, z in P], .18, W, isi=(236, 240, 244), tutup=True, lapis="NOTASI"); q = e((c, 0, z0 + H * .5)); l.teks(q[0], q[1], k, 2.0, "tengah", True); l.teks(q[0], q[1] - 3.4, "PASIR" if k == "F-301" and self.h.get("pasir") else "KARBON", 1.7, "tengah")
            elif k.startswith("D-"): R(c - r, c + r, z0, z0 + 750, .18, (244, 238, 214)); q = e((c, 0, z0 + 400)); l.teks(*q, k, 2.0, "tengah", True); l.teks(q[0], q[1] - 3.4, "200 L", 1.7, "tengah"); R(c - 70, c + 70, z0 + 750, z0 + 1020, .18, PUTIH); q = e((c + 90, 0, z0 + 870)); l.teks(*q, "P-401A/B", 1.7)
            elif k.startswith("P-3"):
                sk = sorted({round(p[0]) for q in nets for j in q["jalur"] for p in j if "tekan" in q["nama"].lower() and p[2] < 420 and b[0] - 20 <= p[0] <= b[1] + 20}) or [c]
                for i, v in enumerate(sk): R(v - 110, v + 110, z0, z0 + 280, .18, (236, 238, 240)); q = e((v, 0, z0 + 60)); l.teks(*q, f"P-301{'AB'[i]}" if len(sk) > 1 else k, 1.5, "tengah")
        self.gpipa(l, [q for q in ft if q["o"][1] < 100 and not any(t in nm(q).lower() for t in ("keluar", "isap", "buang", "pancing"))], e, m, lambda p: -p[1]); zz = sorted({0, pd[5]} | {round(p[2]) for q in nets if q["warna"] == "p_filter" and "isap" not in q["nama"].lower() for j in q["jalur"] for p, r in zip(j, j[1:]) if abs(p[2] - r[2]) < 1 and p[2] > 600}); o = [zz[0]] + [b for a, b in zip(zz, zz[1:]) if b - a > 80]; l.rantai([e((0, 0, v))[1] for v in o], ox - 5, "y", o); yz = y1 + zt * u; l.rantai([e((v, 0, 0))[0] for v in ax], Y(yz + 6), "x", ax); l.judul_gambar(200, Y(min(yz + 17, 281)), "TAMPAK AREA FILTER DARI SELATAN", f"1 : {m}")
        yy = yt - 7; xs = xt; l.utara(357, min(yy - 4, Y(y0 - 22))) if yy > Y(y0 - 32) + 14 else None; ys = self.legenda_simbol(l, xs, yy, K, 30); yk = yy - 5.5
        for t, c in [("LUMPUR DAN BUANG BACKWASH", "p_lumpur"), ("AIR OLAHAN DAN BACKWASH", "p_filter")] + ([("SELANG KLORIN", "p_klorin")] if sl else []): self.batang_pipa(l, (xs + 63, yk), (xs + 68, yk), 1.0, WR[c]); l.teks(xs + 69.5, yk - .7, t, 1.4); yk -= 5
        l.daftar(xs, ys + 1, ["P-301B DIPAKAI UNTUK BACKWASH. TABUNG FILTER DICUCI BERGANTIAN, MASING-MASING 10 MENIT.", "KEPALA TABUNG MEMAKAI VALVE 3 ARAH: MASUK, KELUAR, BUANG."], 102, 1.6)

    # ---------------------------------------------------------------- isometri
    def pl_iso(self, l):
        l.skala = "TANPA SKALA"; c3, s3 = math.cos(math.pi / 6), .5; pr = lambda p: ((p[0] + p[1]) * c3, -(p[0] - p[1]) * s3 + p[2]); N = self.M.jar.net; kl = lambda q: "keluar" in q["nama"].lower()
        G = [("AIR LIMBAH", [q for q in N if q["warna"] in ("p_limbah", "p_vent")]), ("UDARA", [q for q in N if q["warna"] == "p_udara"]), ("FILTER DAN PIPA KELUAR", [q for q in N if q["warna"] == "p_filter" or "buang" in q["nama"].lower()]), ("LUMPUR", [q for q in N if q["warna"] == "p_lumpur" and "buang" not in q["nama"].lower()])]; G = [q for q in G if q[1]]; Z = [(14, 14, 178, 118), (194, 14, 172, 118), (14, 142, 178, 124), (194, 142, 172, 124)] if len(G) > 2 else [(14, 14, 352, 118), (14, 142, 352, 124)] if len(G) == 2 else [(14, 14, 352, 250)]
        for (nm, nets), (x0, y0, w, h) in zip(G, Z):
            P = np.array([pr(p) for q in nets for j in q["jalur"] for p in j]); a, b = P.min(0), P.max(0); sc = max((b[0] - a[0]) / (w - 66), (b[1] - a[1]) / (h - 30), 20); cx, cy = x0 + w / 2, Y(y0 + (h - 14) / 2); f = lambda p: (cx + (pr(p)[0] - (a[0] + b[0]) / 2) / sc, cy + (pr(p)[1] - (a[1] + b[1]) / 2) / sc); kt = box(x0 + 2, Y(y0 + h - 12), x0 + w - 2, Y(y0 + 1))
            for s in self.ruang:
                k = LineString([f((s["x0"], s["y0"], 0)), f((s["x1"], s["y0"], 0)), f((s["x1"], s["y1"], 0)), f((s["x0"], s["y1"], 0)), f((s["x0"], s["y0"], 0))]).intersection(kt)
                for v in getattr(k, "geoms", [k]):
                    if v.geom_type == "LineString" and v.length > 1: l.garis(list(v.coords), .13, (90, 90, 90), [.9, .6])
            K = self.komponen(nets); self.gpipa(l, [q for q in K if q["j"] != "Selongsong"], f, max(sc, 62), lambda p: p[1] - p[0] + p[2], .8)
            if nm == "UDARA":
                for q in K:
                    if "sadel" in q["j"]: o = q["o"]; l.garis([f((o[0] + 115 * math.cos(t * math.pi / 8), o[1] + 115 * math.sin(t * math.pi / 8), o[2] + 70)) for t in range(16)], .13, W, isi=(214, 226, 233), tutup=True)
            lb = []
            for q in nets:
                u, v = max(((p, r) for j in q["jalur"] for p, r in zip(j, j[1:])), key=lambda s: math.dist(f(s[0]), f(s[1]))); m = f([(u[i] + v[i]) / 2 for i in range(3)]); lb.append((*m, f"{inci(q['od'])} {self.nama_net(q)}"))
            for k in self.M.jar.katup:
                if any(min(self._ruas(k["p"], r) for r in self.M.jar.ruas if r["n"] is q) < 5 for q in nets): lb.append((*f(k["p"]), k["kode"]))
            self.label_iso(l, lb, (x0 + 1, Y(y0 + h - 11), x0 + w - 1, Y(y0 + 1)), K, f); l.judul_gambar(x0 + 4, Y(y0 + h - 4), f"ISOMETRI PIPA {nm}", "TANPA SKALA")
        if len(G) > 2: l.garis([(190, Y(14)), (190, Y(268))], "tipis", (150, 150, 150))
        if len(G) > 1: l.garis([(14, Y(138)), (366, Y(138))], "tipis", (150, 150, 150))
        p = (332, Y(276)); [(l.garis([p, (p[0] + a * 7, p[1] + b * 7)], .25, W, lapis="NOTASI"), l.teks(p[0] + a * 7 + 1, p[1] + b * 7 - .7, t, 1.6)) for a, b, t in ((c3, -s3, "TIMUR"), (c3, s3, "UTARA"), (0, 1, "ATAS"))]; l.teks(18, Y(279.5), "GARIS PUTUS-PUTUS = TEPI DALAM BAK DI ±0.000. PANJANG DAN PEIL LIHAT LEMBAR DENAH PIPA, JUMLAH BAHAN LIHAT LEMBAR DAFTAR BAHAN.", 1.8)

    def _ruas(self, p, r): from .pid import _ke_ruas; return _ke_ruas(p, r["a"], r["c"])

    def label_iso(self, l, isi, kt, K, f):
        """keterangan di sekitar isometri: letak terdekat yang kosong"""
        ambil = []; gar = []; P = [LineString([f(q["o"]), f(q["o"] + q["x"] * q["l"])]) for q in K if q["j"] == "Pipa" and math.dist(f(q["o"]), f(q["o"] + q["x"] * q["l"])) > .3]; B = box(*kt)
        for x, y, t in sorted(isi, key=lambda q: -len(q[2])):
            h = 1.75 if len(t) > 9 else 1.5; L = lebar_teks(besar(t), h) + 1.2; best = None
            for R in (5, 7, 9, 12, 15, 19, 24, 30, 38, 48):
                for a in range(0, 360, 15):
                    c = math.radians(a); m = (x + R * math.cos(c), y + R * math.sin(c)); kn = math.cos(c) >= 0; k = box(m[0] if kn else m[0] - L, m[1] - 1.3, m[0] + L if kn else m[0], m[1] + 1.3); g = LineString([(x, y), m])
                    if not B.contains(k) or any(k.intersects(q) for q in ambil) or any(g.intersects(q) for q in ambil) or any(g.crosses(q) or k.intersects(q) for q in gar): continue
                    s = R + 7 * sum(k.intersects(q) for q in P) + 1.2 * sum(g.crosses(q) for q in P) + (0 if abs(math.sin(c)) < .8 else 2)
                    if best is None or s < best[0]: best = (s, m, kn, k, g)
                if best and best[0] < R + 3: break
            if not best: continue
            _, m, kn, k, g = best; ambil.append(k); gar.append(g); l.garis([(x, y), m], "tipis", W, lapis="NOTASI"); l.lingkar(x, y, .4, 0, W, W); l.teks(m[0] + (.6 if kn else -.6), m[1] - .7, t, h, "kiri" if kn else "kanan", latar=True)

    # ---------------------------------------------------------------- selongsong dan penyangga
    def pl_detail(self, l):
        l.skala = "1 : 5"; M = self.M; sl = M.jar.selongsong; bt, bj, pc, kr = (214, 218, 220), (150, 160, 170), (226, 214, 202), (90, 98, 106); st = self.M.sel[0]["t"]; dn = [q for q in sl if q["sumbu"] != 2]; pt = [q for q in sl if q["sumbu"] == 2]; OD = {v: k for k, v in SELONGSONG.items()}; pilih = lambda q, a: min(q, key=lambda s: (abs(OD.get(s["od"], 114) - a), abs(s["tebal"] - st))) if q else None
        def sel(cx, cy, tb, od, sv, mir):
            r1, r2, t, m = sv / 2, od / 2, tb / 2, .2; P = lambda a, b: (cx + b * m, cy + a * m) if mir else (cx + a * m, cy + b * m); Q = lambda a, b, c, d, w, i: l.kotak_isi(*P(a, b), *P(c, d), w, i)
            for s in (-1, 1): Q(-t, s * r1, t, s * (r1 + 110), 0, bt); [l.garis([P(a, s * r1), P(a, s * (r1 + 110))], .3, W) for a in (-t, t)]
            Q(-t - 95, -r2, t + 95, r2, .18, pc)
            for s in (-1, 1):
                Q(-t - 12, s * r1, t + 12, s * (r1 - 4), .13, bj); Q(-3, s * r1, 3, s * (r1 + 40), .13, bj)
                for e in (-1, 1): Q(e * (t + 8), s * r2, e * (t - 42), s * (r1 - 4), .09, kr)
            l.garis_as(*P(-t - 110, 0), *P(t + 110, 0)); return P
        no = 1; q = pilih(dn, 114)
        if q:
            od = OD.get(q["od"], 114); l.judul_detail(17, Y(14), no, "SELONGSONG DI DINDING BETON", f"SKALA 1 : 5, CONTOH PIPA {inci(od)} DI DINDING {q['tebal'] / 10:.0f} CM"); P = sel(66, Y(66), q["tebal"], od, q["od"], False); t = q["tebal"] / 2; r = q["od"] / 2; l.label_tepi([(*P(t * .8, r + 60), f"DINDING BETON {q['tebal'] / 10:.0f} CM"), (*P(3, r + 34), "PELAT PENAHAN AIR 6 MM, LAS KELILING"), (*P(t * .6, r - 2), "SELONGSONG BAJA GALVANIS"), (*P(t * .85, -(r + od / 2) / 2), "KARET PENYEKAT DUA SISI, 5 CM"), (*P(t + 70, 20), "PIPA " + ("GALVANIS" if any(n["nama"] == q["pipa"] and n["b"] == "galv" for n in M.jar.net) else "PVC AW"))], (0, Y(104), 118, Y(28)), "r", 2.5, 44, 1.8); l.dimensi(66 - t / 5, 66 + t / 5, Y(66) - r / 5 - 28, "x", f"{q['tebal']:.0f}"); l.dimensi(Y(66) - r / 5, Y(66) + r / 5, 24, "y", f"Ø{q['od']}"); no += 1
        q = pilih(pt, 89)
        if q:
            od = OD.get(q["od"], 89); l.judul_detail(17, Y(119), no, "SELONGSONG DI PELAT TUTUP", f"SKALA 1 : 5, CONTOH PIPA {inci(od)}, PELAT {q['tebal'] / 10:.0f} CM"); P = sel(66, Y(165), q["tebal"], od, q["od"], True); t = q["tebal"] / 2; r = q["od"] / 2; l.label_tepi([(*P(t + 70, 15), f"PIPA {inci(od)}"), (*P(t + 8, r - 1), "SELONGSONG LEBIH 12 MM DI ATAS PELAT"), (*P(0, r + 32), f"PELAT PENAHAN AIR Ø{q['od'] + 80}"), (*P(-t * .6, r + 85), f"PELAT TUTUP {q['tebal'] / 10:.0f} CM")], (0, Y(196), 118, Y(130)), "r", 2.5, 44, 1.8); l.dimensi(Y(165) - t / 5, Y(165) + t / 5, 26, "y", f"{q['tebal']:.0f}"); no += 1
        def klem(cx, cy, od, j, lt):
            m = .2; J = j * m; R = lambda a, b, c, d, w, i: l.kotak_isi(cx + a, cy + b, cx + c, cy + d, w, i)
            if lt: R(-24, -J - 9, 24, -J, 0, bt); l.garis([(cx - 24, cy - J), (cx + 24, cy - J)], .3, W); R(-4, -J, 4, 0, .18, bj); R(-10, -J, 10, -J + 1.2, .18, bj); [l.garis([(cx + a, cy - J + 2.4), (cx + a, cy - J - 7)], .4, W, lapis="NOTASI") for a in (-7, 7)]
            else: R(-J - 9, -24, -J, 24, 0, bt); l.garis([(cx - J, cy - 24), (cx - J, cy + 24)], .3, W); R(-J, -4, 0, 4, .18, bj); R(-J, -10, -J + 1.2, 10, .18, bj); [l.garis([(cx - J + 2.4, cy + a), (cx - J - 7, cy + a)], .4, W, lapis="NOTASI") for a in (-7, 7)]
            for s in (-1, 1): a, b = s * (od / 2 + 2) * m, s * (od / 2 + 25) * m; R(a, -.8, b, .8, .13, bj) if lt else R(-.8, a, .8, b, .13, bj)
            l.lingkar(cx, cy, (od / 2 + 5) * m, .18, W, bj); l.lingkar(cx, cy, od / 2 * m, .18, W, pc); l.lingkar(cx, cy, (od / 2 - 3) * m, .13, W, PUTIH)
        l.judul_detail(17, Y(209), no, "KLEM DI DINDING", "SKALA 1 : 5, CONTOH PIPA 2 INCI"); klem(52, Y(246), 60, 80, False); l.label_tepi([(52, Y(238), "KLEM BAJA GALVANIS"), (37.6, Y(253), "ANGKUR M8 X 60, 2 BUAH"), (30, Y(265), "DINDING BETON")], (0, Y(278), 76, Y(224)), "r", 2, 34, 1.8); l.judul_detail(121, Y(209), no + 1, "KLEM DENGAN KAKI", "SKALA 1 : 5, JARAK KE LANTAI MENGIKUTI PEIL PIPA"); klem(145, Y(240), 60, 120, True); l.label_tepi([(145, Y(233), "KLEM DIBUKA DENGAN DUA BAUT"), (148, Y(254), "KAKI PIPA ATAU SIKU GALVANIS"), (152, Y(270), "ANGKUR M8 X 60, 2 BUAH")], (0, Y(278), 172, Y(224)), "r", 2, 40, 1.8)
        ke = {n["nama"]: self.nama_net(n) for n in M.jar.net}; X0, _, Y0, _ = M.luar; R = [[i + 1, ke.get(q["pipa"], q["pipa"]), inci(OD.get(q["od"], 60)), f"Ø{q['od']}", f"{q['tebal']:.0f}", f"{q['p'][0] - X0:.0f}", f"{q['p'][1] - Y0:.0f}", "PELAT" if q["sumbu"] == 2 else peil(q["p"][2])] for i, q in enumerate(sl)]; l.sub(186, Y(16), "DAFTAR SELONGSONG"); t = 1.6 if len(R) < 28 else 1.3; y = l.tabel(186, Y(19), [("NO", 7, "tengah"), ("JALUR", 64, "kiri"), ("UKURAN", 13, "tengah"), ("SELONGSONG", 20, "tengah"), ("TEBAL BETON", 20, "tengah"), ("X", 16, "tengah"), ("Y", 16, "tengah"), ("PEIL AS", 20, "tengah")], R, t) - 5
        l.daftar(186, y, ["X DIUKUR DARI TEPI LUAR DINDING BARAT KE TIMUR, Y DARI TEPI LUAR DINDING SELATAN KE UTARA.", "SELONGSONG DIPASANG DAN DIIKAT KE BESI SEBELUM COR. JANGAN MEMBOBOK BETON SETELAH JADI.", "BESI DI SEKITAR SELONGSONG LIHAT LEMBAR STANDAR PENULANGAN."], 176, 1.7); y -= 18; l.sub(186, y, "JARAK KLEM PALING JAUH"); od = sorted(JARAK_KLEM); l.tabel(186, y - 3, [("PIPA", 26, "kiri")] + [(inci(o), 16, "tengah") for o in od], [["JARAK (MM)"] + [JARAK_KLEM[o] for o in od]], 1.7)

    # ---------------------------------------------------------------- daftar
    def pl_daftar(self, l):
        l.skala = "TANPA SKALA"; M = self.M; l.catatan = ["PIPA PVC KELAS AW, PIPA UDARA DI ATAS AIR GALVANIS MEDIUM", "UKURAN FITTING DICOCOKKAN KE KATALOG SEBELUM MEMOTONG PIPA", "PANJANG PIPA = PANJANG POTONG, BELUM TERMASUK SISA", "JUMLAH DIHITUNG DARI MODEL 3D"]; l.teks(16, Y(16), "DAFTAR ALAT", 3.0)
        y = l.tabel(16, Y(20), [("KODE", 20, "tengah"), ("ALAT", 70, "kiri"), ("JML", 10, "tengah"), ("SPESIFIKASI MINIMUM", 146, "kiri"), ("MOTOR (kW)", 18, "tengah")], [[a["kode"], a["nama"], a["jumlah"], a["spek"].replace("m3", "m³").replace(".", ","), _n(a["kw"], 2) if a["kw"] else "-"] for a in M.alat], 1.7 if len(M.alat) < 20 else 1.5) - 9; R = M.rekap; uk = lambda s: '"'.join([s.replace("1-1/2", "1½").replace(" inci", "")]) + '"'
        pl = [[r["bahan"], uk(r["ukuran"]), _n(r["panjang_m"])] for r in R if r["jenis"] == "Pipa"]; kv = [r for r in R if JK.get(r["jenis"]) in ("valve", "check", "foot", "gauge", "meter", "dop")]; kl = [r for r in R if r["jenis"].startswith(("Klem", "Selongsong"))]; ft = [r for r in R if r not in kv and r not in kl and r["jenis"] != "Pipa"]; nt = max(len(pl) + len(kv) + 5, len(ft), len(kl)); t = 1.7; tb = 0
        while nt * (t * 1.5 + 1.5) > y - 22 and t > 1.0: t -= .05
        l.teks(16, y, "PIPA", 3.0); y1 = l.tabel(16, y - 4, [("BAHAN", 44, "kiri"), ("UKURAN", 16, "tengah"), ("PANJANG (M)", 22, "tengah")], pl, t) - 8; J = [("NAMA", 62, "kiri"), ("UKURAN", 16, "tengah"), ("JML", 14, "tengah")]; n = lambda r: [r["jenis"].upper() + (" " + r["bahan"].split(",")[0].upper() if r["bahan"].split(",")[0].lower() not in r["jenis"].lower() and not r["jenis"].startswith(("Klem", "Selongsong", "Meter", "Pressure")) else ""), uk(r["ukuran"]), r["jumlah"]]
        l.teks(16, y1, "VALVE DAN ALAT PIPA", 3.0); l.tabel(16, y1 - 4, J, [n(r) for r in kv], t); l.teks(116, y, "FITTING", 3.0); l.tabel(116, y - 4, J, [n(r) for r in ft], t); l.teks(216, y, "KLEM DAN SELONGSONG", 3.0); y3 = l.tabel(216, y - 4, J, [n(r) for r in kl], t) - 6; l.daftar(216, y3, ["SELANG KLORIN DAN KABEL TIDAK TERMASUK DAFTAR INI.", "PIPA MASUK DAN PIPA KELUAR DIHITUNG SAMPAI BATAS MODEL.", "MEREK BOLEH SETARA SELAMA KAPASITAS DAN UKURANNYA SAMA."], 96, 1.75)

    # ---------------------------------------------------------------- profil hidrolis
    def pl_profil(self, l):
        M, h = self.M, self.h; R = [r for r in self.ruang if r["air"] is not None]; N = M.jar.net; ada = lambda k: any(a["kode"].startswith(k) for a in M.alat); bw = self.p["susunan"] == "bawaan"; urut = []; l.catatan = ["UKURAN DALAM MM, PEIL DALAM M", "±0.000 = MUKA TANAH", "ARAH MENDATAR TANPA SKALA", "MUKA AIR DARI HITUNGAN PROSES"]
        if bw: urut = [r for r in R if r["sel"] not in ("GT", "EQ", "AN", "AE", "SD", "PN")] + [r for r in R if r["sel"] in ("GT", "EQ", "AN", "AE", "SD", "PN")]
        else: urut = R
        bx = bw and ada("BX-101"); flt = bw and h.get("pompa_filter") and len([r for r in urut if r["sel"] == "PN"]) > 1; z0, z1 = min(r["dasar"] for r in urut), max([r["atas"] for r in urut] + ([2350] if bx else []) + ([] if bw else [p[2] for q in N if q["warna"] == "p_limbah" for j in q["jalur"] for p in j])); n = next(k for k in (30, 40, 50, 60, 75, 100, 150, 200) if (z1 - z0) / k <= 168); l.skala = f"TEGAK 1 : {n}"; f = lambda z: Y(26) - (z1 - z) / n; c = len(urut); sisip = (22 if bx else 0) + (22 if flt else 0); br = min(34, (322 - sisip) / (c * 1.32)); jr = min(12, (322 - sisip - br * c) / max(c, 1)); x = 40.0; pos = {}
        l.garis([(14, f(0)), (366, f(0))], .25, (150, 132, 104), [2, 1.2]); sek = lambda a, b: a["sel"] == b["sel"] and a["sel"] == "AN"
        for i, r in enumerate(urut):
            pos[r["id"]] = (x, x + br); nx = urut[i + 1] if i + 1 < c else None; x += br
            if nx is None: break
            x += 0 if sek(r, nx) else 22 + jr / 2 if (bx and r["id"] == "EQ") or (flt and r["id"] == "PN1") else jr
        for r in urut:
            a, b = pos[r["id"]]; da, bi, ma = r["dasar"], r["atas"], r["air"]; l.kotak_isi(a, f(da) - 3, b, f(bi), 0, (222, 225, 227)); l.kotak_isi(a + 2, f(da), b - 2, f(bi) + .1, 0, PUTIH); l.kotak_isi(a + 2, f(da), b - 2, f(ma), 0, AIRB); l.garis([(a, f(bi)), (a, f(da) - 3), (b, f(da) - 3), (b, f(bi)), (b - 2, f(bi)), (b - 2, f(da)), (a + 2, f(da)), (a + 2, f(bi))], .25, W, tutup=True); l.garis([(a + 2, f(ma)), (b - 2, f(ma))], .25, WR["p_udara"]); m = (a + b) / 2; l.teks(m, f(da) - 8, r["kode"], 2.1, "tengah", True)
            for i, t in enumerate(bungkus(besar(r["nama"]), 1.6, b - a + jr - 1)[:3]): l.teks(m, f(da) - 11.2 - i * 2.8, t, 1.6, "tengah")
        P = lambda ps, w: (l.garis([(a, f(z)) for a, z in ps], .7, WR[w], lapis="NOTASI"), self.panah_ujung(l, (ps[-2][0], f(ps[-2][1])), (ps[-1][0], f(ps[-1][1])), WR[w])); tj = []; tab = []; ke = {r["id"]: r for r in urut}; ide = {r["sel"]: r["id"] for r in urut[::-1]}; ide["AN"] = "AN" if "AN" in ke else ide.get("AN"); idm = lambda s: s if s in ke else ide.get(s)
        # pipa masuk
        r0 = urut[0]; q = next((q for q in N if q["warna"] == "p_limbah" and idm(q["ke"]) == r0["id"] and idm(q["dari"]) is None), None); a, b = pos[r0["id"]]; z = max(p[2] for p in q["jalur"][0]) if q else r0["air"] + 100; ze = q["jalur"][-1][-1][2] if q else z; P([(14, z), (a + 7, z - 8)] + ([(a + 7, ze)] if ze < z - 60 else []), "p_limbah")
        for i, r in enumerate(urut[:-1]):
            t = urut[i + 1]; (a0, a1), (b0, b1) = pos[r["id"]], pos[t["id"]]; q = next((q for q in N if q["warna"] in ("p_limbah", "p_filter") and idm(q["dari"]) == r["id"] and idm(q["ke"]) == t["id"]), None); beda = r["air"] - t["air"]; cara = ""
            if sek(r, t): zb = t["dasar"] + 260; l.kotak_isi(a1 - 2.2, f(r["dasar"]), a1 + 2.2, f(r["dasar"] + 500), 0, AIRB); P([(a1 - 6, zb), (a1 + 6, zb)], "p_limbah"); cara = "BUKAAN DI BAWAH SEKAT"
            elif bx and r["id"] == "EQ":
                xm = a1 + 11; xp = a1 - 6; zp = max(p[2] for q_ in N if q_["nama"] == "Pipa tekan pompa ekualisasi" for j in q_["jalur"] for p in j); b = self.batas_benda("BX-101 "); zb0, zb1 = b[4], b[5]; P([(xp, r["dasar"] + 240), (xp, zp), (xm - 3, zp), (xm - 3, zb1 - 60)], "p_limbah"); zj = min(p[2] for q_ in N if q_["nama"] == "Pipa tekan pompa ekualisasi" for p in q_["jalur"][-1]); P([(xp, zb0 - 60), (xp - 7, zb0 - 60), (xp - 7, zj)], "p_limbah"); zm = zb0 + (zb1 - zb0) * .5; l.kotak_isi(xm - 8, f(zb0), b0 + 12, f(zb1), .25, PUTIH); l.kotak_isi(xm - 7, f(zb0) + .8, xm + 3, f(zm), 0, AIRB); l.garis([(xm - 7, f(zm)), (xm + 3, f(zm))], .2, WR["p_udara"]); l.garis([(xm + 3.4, f(zb0)), (xm + 3.4, f(zm) - 1.6)], .35, W); q2 = next(q_ for q_ in N if "boks pembagi" in q_["nama"]); P([(b0 + 8, zb0), (b0 + 8, q2["jalur"][0][-1][2])], "p_limbah"); l.teks(b0 + 14, f((zb0 + zb1) / 2), "BX-101", 2.0, tebal=True); l.teks(b0 + 14, f((zb0 + zb1) / 2) - 3.2, f"V-NOTCH 60°, {_n(h['qf'])} m³/jam", 1.6)
                l.lingkar(xp, f(r["dasar"] + 150), 2, .2, W, PUTIH); l.teks(xp - 3, f(r["dasar"] + 150) + 2.6, "P-101", 1.6, "kanan", latar=True); tj += [((xp + xm) / 2 - 1, zp, "HEAD " + _n(h["pompa_eq"]["head"]) + " m", 0, 7), (xp - 7, zj, "JATUH " + peil(zj), -9, 9)]; tab.append([r["kode"], "BX-101", peil(r["air"]), "-", "-", f"P-101, {_n(h['pompa_eq']['debit'])} m³/jam, SISANYA BALIK KE {r['kode']}"]); tab.append(["BX-101", t["kode"], "-", peil(t["air"]), "-", f"V-NOTCH 60°, JATUH BEBAS, {_n(h['qf'])} m³/jam"]); continue
            elif flt and r["id"] == "PN1":
                xm = (a1 + b0) / 2; P([(a1 - 5, r["dasar"] + 300), (a1 - 5, 800), (xm - 9.5, 800), (xm - 9.5, 270), (xm - 7, 270)], "p_filter"); l.kotak_isi(xm - 7, f(100), xm + 7, f(1900), .2, (236, 240, 244)); [l.teks(xm, f(1600 - k * 300), s, 1.8, "tengah", True) for k, s in enumerate(["P-301A"] + (["F-301"] if h.get("pasir") else []) + (["F-302"] if h.get("karbon") else []))]; l.teks(xm, f(480), "HEAD", 1.6, "tengah"); l.teks(xm, f(480) - 2.8, f"{_n(h['pompa_filter']['head'], 0)} m", 1.6, "tengah"); P([(xm + 7, 1760), (b0 + 9, 1760), (b0 + 9, 300)], "p_filter"); tab.append([r["kode"], t["kode"], peil(r["air"]), peil(t["air"]), "-", f"P-301A LEWAT FILTER, {_n(h['pompa_filter']['debit'])} m³/jam"]); continue
            elif q:
                j = q["jalur"][0]; zz = [p[2] for p in j]; hz = max(max(u[2], v[2]) for u, v in zip(j, j[1:]) if abs(u[2] - v[2]) < 60) if any(abs(u[2] - v[2]) < 60 for u, v in zip(j, j[1:])) else max(zz); ps = [(a1 - 6, zz[0])] if zz[0] < hz - 60 or zz[0] > hz + 60 else []; ps += [(a1 - 6, hz), (b0 + 6, hz)]; ps += [(b0 + 6, zz[-1])] if zz[-1] < hz - 60 else []; P(ps, q["warna"]); tj.append(((a1 + b0) / 2, hz, "AS " + peil(hz), 0, 8 if hz < 900 else 14)); cara = f"PIPA {inci(q['od'])}" + (", " + q["nama"].split(",")[1].strip().upper() if "," in q["nama"] else "") + (", GRAVITASI" if beda >= 0 else ", DIPOMPA")
            else: zz = min(r["air"], t["air"]) if beda >= 0 else r["air"]; P([(a1 - 6, zz - 100), (b0 + 6, zz - 100)], "p_limbah"); cara = "BUKAAN DI DINDING" if beda >= 0 else "DIPOMPA"
            tab.append([r["kode"], t["kode"], peil(r["air"]), peil(t["air"]), f"{beda:.0f}" if beda >= 0 else "-", cara])
        tk = next((b for b in M.beton.values() if b["kelas"] == "talang"), None)
        if tk and "SD" in pos: a, b = pos["SD"]; z = tk["tambahan"][0][5]; zt = h["E"].get("bibir_talang", 1130); l.garis([(b - 12, f(zt)), (b - 12, f(z - 70)), (b - 2, f(z - 70))], .35, W)
        ra = urut[-1]; a, b = pos[ra["id"]]; q = next((q for q in N if idm(q["dari"]) == ra["id"] and idm(q["ke"]) is None and q["tag"] == "limbah"), None); tuju = "DRAINASE" if "drainase" in h.get("dasar_baku", "") else "BADAN AIR"
        if q: j = q["jalur"][0]; zz = []; [zz.append(round(p[2])) for p in j if not zz or abs(zz[-1] - p[2]) > 60]; xx = np.linspace(b - 4, min(b + 18, 365), len(zz) + 1); ps = [(xx[0], zz[0])]; [ps.extend([(xx[i], zz[i - 1]), (xx[i], zz[i])]) for i in range(1, len(zz))]; ps.append((xx[-1], zz[-1] - 5)); ps = [p for i, p in enumerate(ps) if not i or math.dist(p, ps[i - 1]) > .1]; P(ps, "p_filter" if q["warna"] == "p_filter" else "p_limbah"); z = max(zz); tj.append((xx[zz.index(z)], z, f"PUNCAK {peil(z)}", 0, 16)); tab.append([ra["kode"], tuju, peil(ra["air"]), peil(z), f"{ra['air'] - z:.0f}" if ra["air"] >= z else "-", f"PIPA {inci(q['od'])}" + (" LEWAT METER DAN LEHER NAIK" if flt or any("Lubang udara pipa keluar" == n_["nama"] for n_ in N) else "")])
        bib = []
        for r in urut:
            a, b = pos[r["id"]]; m = (a + b) / 2; ma = r["air"]; l.muka_air(max(a + 5, m - 7) if br > 20 else a + 5, f(ma), ma); l.teks(m, f(r["dasar"]) + 1.6, "DASAR " + peil(r["dasar"]), 1.5, "tengah", latar=True); l.teks(a, f(r["atas"]) + 1.2, "BIBIR " + peil(r["atas"]), 1.5); bib.append(box(a, f(r["atas"]) + .8, a + lebar_teks("BIBIR " + peil(r["atas"]), 1.5), f(r["atas"]) + 3.2))
        for x_, z, t, dx, dy in tj:
            p = (x_, f(z)); L = lebar_teks(t, 1.6) / 2; kt = lambda v: box(x_ + dx - L, p[1] + v, x_ + dx + L, p[1] + v + 3); dy = next((v for v in (dy, dy + 4, dy + 8, dy - 4, dy + 12) if p[1] + v < Y(13) and not any(kt(v).intersects(q) for q in bib)), dy); bib.append(kt(dy)); q_ = (x_ + dx, p[1] + dy); l.garis([p, q_], "tipis", W, lapis="NOTASI"); l.lingkar(*p, .4, 0, W, W); l.teks(q_[0], q_[1] + .7, t, 1.6, "tengah", latar=True)
        v = sorted({z0, 0, max(r["atas"] for r in urut)} | {r["dasar"] for r in urut}); o = [v[0]] + [b for a, b in zip(v, v[1:]) if b - a > 150]; l.rantai([f(q) for q in o], 27, "y", o); yb = TINGGI - f(z0) + 24; dp = any(r.get("depan") for r in urut); l.judul_gambar(134 if not bw or dp or z0 < min(r["dasar"] for r in urut[2:]) - 600 else 18, Y(yb if not bw or dp else min(yb, TINGGI - f(-1500) + 34)), "PROFIL HIDROLIS", l.skala); yt = max(yb + 12, 208); t = 1.7 if len(tab) < 14 else 1.4
        l.sub(18, Y(yt), "MUKA AIR DAN KEHILANGAN TINGGI"); l.tabel(18, Y(yt + 4), [("DARI", 26, "kiri"), ("KE", 26, "kiri"), ("MA AWAL", 20, "tengah"), ("MA AKHIR", 20, "tengah"), ("BEDA (MM)", 19, "tengah"), ("CARA MENGALIR", 78, "kiri")], tab, t); lv = self.pelampung(); l.sub(220, Y(yt), "LEVEL PELAMPUNG"); y = l.tabel(220, Y(yt + 4), [("KODE", 16, "tengah"), ("PEIL", 18, "tengah"), ("KERJA", 108, "kiri")], [[k, z if isinstance(z, str) else peil(z), t_] for k, _, z, t_ in lv] or [["-", "-", "TIDAK ADA POMPA"]], 1.7) - 6
        l.daftar(220, y, ([f"MUKA AIR DI TITIK BUANG HARUS LEBIH RENDAH DARI {peil(max(zz))} SUPAYA AIR TIDAK BALIK."] if q else []) + ["LEVEL PELAMPUNG YANG BERTULISAN DISETEL DITENTUKAN SAAT UJI JALAN."], 140, 1.75)

    def panah_ujung(self, l, a, b, w):
        L = math.dist(a, b) or 1; u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); r = lambda x, y: (b[0] + u[0] * x - u[1] * y, b[1] + u[1] * x + u[0] * y); l.garis([r(1.2, 0), r(-1.8, 1.2), r(-1.8, -1.2)], .09, W, isi=w, tutup=True, lapis="NOTASI")

    def pelampung(self):
        """[(kode, id ruang, peil, kerja)] pelampung tiap bak yang berisi pompa"""
        h = self.h; o = []; r = {q["id"]: q for q in self.ruang}
        if self.p["susunan"] == "bawaan":
            if "EQ" in r: k = "LS-" + r["EQ"]["kode"][2:]; o += [(k, "EQ", r["EQ"]["dasar"] + 400, "LL: P-101 BERHENTI, POMPA TETAP TERENDAM 40 cm"), (k, "EQ", "DISETEL", f"L: P-101 JALAN. H DAN HH: ALARM, DI BAWAH {peil(r['EQ']['air'])}")]
            if h.get("pompa_filter") and "PN1" in r:
                a, b = r["PN1"], r.get("PN2"); k = "LS-" + a["kode"][2:]; o += [(k, "PN1", a["air"] - 200, "P-301A JALAN"), (k, "PN1", a["dasar"] + 1000, "P-301A BERHENTI")]
                if b: k = "LS-" + b["kode"][2:]; o += [(k, "PN2", b["air"] + 100, f"P-301A BERHENTI SAAT {b['kode']} TINGGI"), (k, "PN2", "DISETEL", f"MENCEGAH BACKWASH SAAT {b['kode']} RENDAH")]
        else:
            for a in self.M.alat:
                b = self.batas_benda(a["kode"] + " ")
                if not b or "pompa" not in a["nama"].lower(): continue
                x, y = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2; s = next((q for q in self.ruang if q["x0"] < x < q["x1"] and q["y0"] < y < q["y1"]), None)
                if s: k = "LS-" + s["kode"][2:]; o += [(k, s["id"], max(b[5] + 50, s["dasar"] + 300) if b[4] < s["air"] else "DISETEL", f"{a['kode']} BERHENTI, POMPA TETAP TERENDAM"), (k, s["id"], "DISETEL", f"{a['kode']} JALAN DI MUKA AIR TINGGI, ALARM DI ATASNYA")]
        return o


B2 = (232, 234, 236)
