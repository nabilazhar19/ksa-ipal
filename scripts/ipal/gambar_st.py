"""Lembar struktur ST: galian dan urutan cor, penulangan pelat dan dinding, standar penulangan, dudukan, dan bar bending schedule.
Batang digambar dari daftar tulangan yang sama dengan BBS dan RAB."""
import math
import numpy as np
from shapely.geometry import box, LineString
from shapely.ops import unary_union
from shapely import affinity
from . import pandang as V
from .tangki import beton
from .kanvas import WARNA_DASAR, ISI, PUTIH, TINGGI, besar, bungkus, lebar_teks, peil

_n = lambda v, k=1: f"{v:,.{k}f}".replace(",", "x").replace(".", ",").replace("x", ".")
Y = lambda t: TINGGI - t
B2 = (232, 234, 236); WS = (70, 120, 170); GELAP = (70, 74, 80)
WB = {(13, 150): (66, 104, 158), (10, 150): (74, 142, 102), (10, 125): (52, 150, 156), (10, 300): (138, 108, 176), (10, 200): (122, 138, 56), (8, 150): (138, 98, 66)}
WE = {"Tambahan kaki dinding": (190, 88, 80), "L sudut dinding": (214, 146, 58), "Tepi lubang": (196, 84, 154), "Tepi selongsong 6 inci": (196, 84, 154)}
WD = {8: (138, 98, 66), 10: (74, 142, 102), 13: (66, 104, 158), 16: (120, 92, 170), 19: (176, 92, 60), 22: (90, 90, 100)}
AWAL = {"Pelat dasar": "PELAT DASAR", "Dinding": "DINDING", "Tambahan kaki dinding": "TAMBAHAN DI KAKI DINDING", "L sudut dinding": "L DI SUDUT DINDING", "Sekat": "SEKAT", "Pelat tutup": "PELAT TUTUP", "Tepi lubang": "TEPI LUBANG DAN TEPI SEKAT", "Tepi selongsong 6 inci": "TEPI SELONGSONG 6 INCI", "Dudukan alat": "DUDUKAN ALAT", "Talang": "TALANG"}
warna = lambda b: WE.get(b["elemen"]) or WB.get((b["d"], b["s"])) or WD.get(b["d"], (90, 90, 90))
def nama_besi(b): j = f"D{b['d']}" + (f"-{b['s']}" if b["s"] else ""); return {"Tambahan kaki dinding": "TAMBAHAN " + j, "L sudut dinding": "L SUDUT " + j, "Tepi lubang": "TEPI LUBANG", "Tepi selongsong 6 inci": "TEPI SELONGSONG"}.get(b["elemen"], j)


class Struktur:
    def daftar_struktur(self, A0):
        """lembar beton dibuat dari bak beton dan pelat dudukan tangki; lembar tangki pabrikan menyusul"""
        S = self.S; b = self.p["susunan"] == "bawaan"; adb = any(beton(s) for s in self.M.sel); tk = bool(self.M.tangki)
        def A(no, j, f, pelat=True):
            def g(l):
                with self.sel_beton(pelat): f(l)
            A0(no, j, g if tk else f)
        if adb: A("ST-0101", "DENAH GALIAN DAN URUTAN COR", self.st_galian)
        A("ST-0102", "PENULANGAN PELAT DASAR" if adb else "PENULANGAN PELAT DUDUKAN", self.st_dasar); n = 3
        if adb:
            with self.sel_beton(False): D = self.lembar_dinding(b)
            for j, q in D: A(f"ST-01{n:02d}", j, lambda l, q=q: self.st_dinding(l, *q), False); n += 1
        if any(t["elemen"] in ("Sekat", "Pelat tutup") for t in S["batang"]): A(f"ST-01{n:02d}", "PENULANGAN SEKAT, PELAT TUTUP, DAN PELAT INJAK" if b else "PENULANGAN SEKAT DAN PELAT TUTUP" if adb else "PENULANGAN PELAT TUTUP", self.st_tutup); n += 1
        if adb: A(f"ST-01{n:02d}", "STANDAR PENULANGAN", self.st_standar, False); n += 1
        if any(t["elemen"] == "Dudukan alat" for t in S["batang"]): A(f"ST-01{n:02d}", "DUDUKAN FILTER, PANEL, DAN BLOWER" if b else "DUDUKAN ALAT", self.st_dudukan)
        m = 40; k = math.ceil(len(S["bbs"]) / m)
        for i in range(k): A(f"ST-02{i + 1:02d}", "BAR BENDING SCHEDULE" + (f" {i + 1}" if k > 1 else ""), lambda l, i=i: self.st_bbs(l, i, m))
        if tk: self.daftar_tangki(A0)

    # ---------------------------------------------------------------- alat bantu
    def beton(self, l, arah, c, w, x, y, n, tanah=True):
        """beton yang terpotong saja, tanpa benda di belakangnya; -> fungsi letak kertas"""
        s = 1 / n; ke = V.Ke(s, x - w[0] * s, Y(y) - w[3] * s); kt = box(*w); A = lambda g: affinity.affine_transform(g, [s, 0, 0, s, ke.dx, ke.dy]); r = self.lihat(arah, c); G = {}
        for g, bh, tg, nm in r["potong"]:
            if tg in ("dasar", "dinding", "tutup", "pad") or tg == "lk" or bh == "beton2" or nm.startswith("Balok latei"): G.setdefault("lk" if tg == "lk" else "isian" if bh == "beton2" else "beton", []).append(g.intersection(kt))
        if tanah and arah != "denah" and w[1] < 0: self.tanah(l, ke, arah, c, x, x + (w[2] - w[0]) * s, ke(0, w[1])[1], ke(0, w[3])[1], penuh=True)
        for k in ("lk", "isian", "beton"):
            if k in G:
                g = A(unary_union([q.buffer(.05) for q in G[k]])); l.bidang(g, {"beton": B2, "lk": ISI["lk"], "isian": ISI["isian"]}[k], .3 if k == "beton" else "tipis", WARNA_DASAR)
                if k == "isian": l.arsir(g, "isian")
        return ke

    def tulang(self, l, arah, c, w, ke, saring=lambda b: True, tol=76, tipis=False):
        """batang di bidang potong. -> {kode: [(x, y kertas, batang)]} titik yang bisa diberi keterangan"""
        s = {"selatan": 1, "utara": 1, "timur": 0, "barat": 0, "denah": 2}[arah]; u, v = (np.array(q, float) for q in V.ARAH[arah][:2]); kt = box(*w); gr, ti, o = {}, {}, {}
        for b in self.S["batang"]:
            if not saring(b): continue
            for p, q in zip(b["pts"], b["pts"][1:]):
                p, q = np.array(p, float), np.array(q, float)
                if abs(p[s] - c) <= tol and abs(q[s] - c) <= tol:
                    a, z = (p @ u, p @ v), (q @ u, q @ v)
                    if abs(a[0] - z[0]) + abs(a[1] - z[1]) < 20: continue
                    g = LineString([a, z]).intersection(kt)
                    if g.geom_type != "LineString" or g.length < 5: continue
                    k = tuple(sorted((round(t[0] / 3), round(t[1] / 3)) for t in g.coords)); gr[(k, warna(b))] = ([ke(*t) for t in g.coords], b)
                elif (p[s] - c) * (q[s] - c) < 0:
                    m = p + (q - p) * (c - p[s]) / (q[s] - p[s]); m = (m @ u, m @ v)
                    if w[0] < m[0] < w[2] and w[1] < m[1] < w[3]: ti[(round(m[0] / 3), round(m[1] / 3), warna(b))] = (ke(*m), b)
        for (_, wr), (g, b) in gr.items():
            l.garis(g, .07 if tipis else max(b["d"] * ke.s, .2), tuple(int(t * .55 + 115) for t in wr) if tipis else wr, lapis="TULANGAN"); L = math.dist(*g)
            if L > 4: o.setdefault(b["kode"], []).append((g, b))
        for (_, _, wr), (m, b) in ti.items(): l.lingkar(*m, max(b["d"] * ke.s / 2, .3), 0, wr, wr, "TULANGAN"); o.setdefault(b["kode"], []).append(([m, m], b))
        return o

    def beri_kode(self, l, o, kiri, kanan, atas, bawah, lebih=(), maks=26):
        """keterangan kode batang di kiri dan kanan; tiap kode ditunjuk sekali di tempat yang paling dekat ke tepi"""
        tg = (kiri + kanan) / 2; K = {"l": [], "r": []}; dipakai = []
        for x, y, t in lebih: K["l" if x < tg else "r"].append((x, y, t))
        for kd, q in sorted(o.items(), key=lambda q: len(q[1])):
            best = None
            for (a, z), b in q:
                for f in ((.25, .5, .75) if math.dist(a, z) > 8 else (.5,)):
                    x, y = a[0] + (z[0] - a[0]) * f, a[1] + (z[1] - a[1]) * f; d = min(x - kiri, kanan - x); sisi = "l" if x - kiri < kanan - x else "r"; dekat = sum(6 for u, v in dipakai if abs(v - y) < 3 and (u < tg) == (x < tg)); s = d + dekat + 3.2 * len(K[sisi])
                    if best is None or s < best[0]: best = (s, x, y, sisi, b)
            _, x, y, sisi, b = best; dipakai.append((x, y)); K[sisi].append((x, y, f"{kd}  D{b['d']}" + (f"-{b['s']}" if b["s"] else "")))
        for s in "lr":
            q = K[s]; g = 1.7 if len(q) * 4.6 < (bawah - atas) else .35; l.label_tepi(q, (kiri, Y(bawah), kanan, Y(atas)), s, g, 38, 1.8)

    def waterstop(self, l, arah, c, w, ke):
        i = 0 if arah in ("selatan", "utara") else 1; ada = set()
        for s in self.kena(arah, c):
            a, b = self._uv(arah, s)
            for u in (a - s["t"] / 2, b + s["t"] / 2):
                k = (round(u), s["dasar"])
                if k in ada or not (w[0] < u < w[2] and w[1] < s["dasar"] < w[3]): continue
                ada.add(k); l.garis([ke(u, s["dasar"] - 100), ke(u, s["dasar"] + 100)], max(.5, 8 * ke.s + .3), GELAP, lapis="NOTASI")
        return [ke(u, z + 60) for u, z in sorted(ada)]

    def putus(self, l, ke, w, arah, c):
        """tanda potongan di tepi jendela tempat betonnya masih berlanjut"""
        r = self.lihat(arah, c); g = unary_union([q[0] for q in r["potong"] if q[2] in ("dasar", "dinding", "tutup")] or [box(0, 0, 0, 0)])
        for sisi, q in (("b", LineString([(w[0] + 1, w[1]), (w[0] + 1, w[3])])), ("t", LineString([(w[2] - 1, w[1]), (w[2] - 1, w[3])])), ("s", LineString([(w[0], w[1] + 1), (w[2], w[1] + 1)])), ("u", LineString([(w[0], w[3] - 1), (w[2], w[3] - 1)]))):
            if not self.lanjut(g, sisi, w): continue
            e = q.intersection(g)
            for p in getattr(e, "geoms", [e]):
                if p.geom_type == "LineString" and p.length > 60: m = p.interpolate(.5, True); l.putusan(*ke(m.x, m.y), sisi in "bt", p.length * ke.s / 2 + 2)
    def lanjut(self, g, sisi, w): e = {"b": box(w[0] - 30, w[1], w[0] - 5, w[3]), "t": box(w[2] + 5, w[1], w[2] + 30, w[3]), "s": box(w[0], w[1] - 30, w[2], w[1] - 5), "u": box(w[0], w[3] + 5, w[2], w[3] + 30)}[sisi]; return g.intersects(e)

    def letak(self, kode):
        """keterangan letak dan posisi satu kode batang, dari letak batangnya sendiri"""
        if not hasattr(self, "_letak"): self._letak = {}
        if kode in self._letak: return self._letak[kode]
        q = [b for b in self.S["batang"] if b["kode"] == kode]; el = q[0]["elemen"]; pj = lambda b: max(zip(b["pts"], b["pts"][1:]), key=lambda s: math.dist(*s)); ar = {max(range(3), key=lambda i: abs(pj(b)[0][i] - pj(b)[1][i])) for b in q}; A = " DAN ".join({0: "X", 1: "Y", 2: "TEGAK"}[i] for i in sorted(ar)); tg = [np.mean(pj(b), axis=0) for b in q]
        def ruang():
            k = []
            for s in self.M.sel:
                if any(s["x0"] - s["t"] < t[0] < s["x1"] + s["t"] and s["y0"] - s["t"] < t[1] < s["y1"] + s["t"] and abs(t[2] - s["dasar"] + s["td"] / 2) < s["td"] for t in tg) : k += self.kode_sel(s)
            return ", ".join(sorted(dict.fromkeys(k))) if len(k) <= 4 else f"{min(k)} S/D {max(k)}"
        def dinding():
            k = {}
            for b in q:
                a, z = b["pts"][0], b["pts"][1]; i = max((0, 1), key=lambda i: abs(a[i] - z[i])) if len(b["pts"]) > 1 and (abs(a[0] - z[0]) + abs(a[1] - z[1])) > 1 else 0; p = pj(b); m = (p[0][i] + p[1][i]) / 2; n, v = min(self.g["xy"[i]], key=lambda g: abs(g[1] - m)); k[(i, n)] = 1
            return "AS " + ", ".join(n for _, n in sorted(k))
        if el == "Pelat dasar":
            up = {("ATAS" if t[2] > min((s for s in self.M.sel if s["x0"] - s["t"] <= t[0] <= s["x1"] + s["t"] and s["y0"] - s["t"] <= t[1] <= s["y1"] + s["t"]), key=lambda s: abs(s["dasar"] - s["td"] / 2 - t[2]), default=self.M.sel[0])["dasar"] - 125 else "BAWAH") for t in tg}; o = "PELAT " + ruang(), " DAN ".join(sorted(up)) + f", ARAH {A}"
        elif el in ("Dinding", "Tambahan kaki dinding"): o = "DINDING " + dinding(), ("TEGAK" if ar == {2} else "MENDATAR") + (", TAMBAHAN DI KAKI" if el != "Dinding" else ", DUA MUKA")
        elif el == "L sudut dinding": o = "SUDUT DALAM BAK", "MENDATAR, L DI SISI DALAM"
        elif el == "Sekat":
            k = []
            for n, v in self.M.beton.items():
                a = v["tambahan"][0]
                if v["kelas"] == "sekat" and any(a[0] - 160 < t[0] < a[1] + 160 and a[2] - 160 < t[1] < a[3] + 160 and min(a[1] - a[0], a[3] - a[2]) > 0 and (abs(t[0] - (a[0] + a[1]) / 2) < 30 or a[1] - a[0] > 400) and (abs(t[1] - (a[2] + a[3]) / 2) < 30 or a[3] - a[2] > 400) for t in tg): k.append(n.upper().replace("SEKAT ", ""))
            o = "SEKAT " + ", ".join(k), ("TEGAK" if ar == {2} else "MENDATAR") + ", SATU LAPIS"
        elif el == "Pelat tutup": o = "PELAT TUTUP DAN PELAT INJAK" if any("injak" in n.lower() for n in self.M.beton) else "PELAT TUTUP", ("ATAS DI TEPI" if q[0]["s"] == 300 else "BAWAH") + f", ARAH {A}"
        elif el == "Tepi lubang": z = {round(t[2], -2) for t in tg}; o = "LUBANG PELAT TUTUP" if all(any(abs(t[2] - v["tambahan"][0][4]) < 90 for v in self.M.beton.values() if v["kelas"] == "tutup") for t in tg) else "TEPI BAWAH SEKAT, TEPI LUBANG", "2D13 TIAP SISI"
        elif el.startswith("Tepi sel"): o = "SELONGSONG PIPA 6 INCI", "TIAP SISI, DUA MUKA"
        elif el == "Dudukan alat":
            k = [n.upper().replace("DUDUKAN ", "") for n, v in self.M.beton.items() if v["kelas"] == "pad" and any(v["tambahan"][0][0] < t[0] < v["tambahan"][0][1] and v["tambahan"][0][2] < t[1] < v["tambahan"][0][3] for t in tg)]; o = "DUDUKAN " + ", ".join(k), f"ARAH {A}, SATU LAPIS"
        elif el == "Talang": o = "TALANG PELIMPAH", "MEMANJANG" if q[0]["pts"] and len(q[0]["pts"]) == 2 else "MELINTANG, STEK KE DINDING"
        else: o = el.upper(), f"ARAH {A}"
        self._letak[kode] = o; return o

    def tabel_besi(self, l, x, y, kode, lebar=74, maks=0):
        B = {b["kode"]: b for b in self.S["bbs"]}; r = [[k, ", ".join(self.letak(k)), f"D{B[k]['d']}" + (f"-{B[k]['jarak']}" if B[k]["jarak"] else ""), " + ".join(f"{v:.0f}" for v in B[k]["kaki"]), B[k]["jumlah"]] for k in kode]; t = 1.6; H = lambda h: sum(max(1, len(bungkus(besar(q[1]), h, lebar - 2.2))) * h * 1.5 + 1.5 for q in r) + 5
        while maks and H(t) > maks and t > 1.15: t -= .05
        return l.tabel(x, y, [("KODE", 12, "tengah"), ("LETAK DAN POSISI", lebar, "kiri"), ("BESI", 15, "tengah"), ("BENTUK", 26, "tengah"), ("BTG", 9, "tengah")], r, t)

    def legenda_besi(self, l, x, y, kode, n=2, dx=46):
        o = {}
        for b in self.S["batang"]:
            if b["kode"] in kode: o.setdefault(nama_besi(b), warna(b))
        l.sub(x, y, "WARNA BESI")
        for i, (k, w) in enumerate(o.items()): a, b = x + (i % n) * dx, y - 5.6 - i // n * 4.6; l.garis([(a, b), (a + 8, b)], .5, w, lapis="NOTASI"); l.lingkar(a + 10, b, .6, 0, w, w); l.teks(a + 13, b - .75, k, 1.75)
        return y - 5.6 - ((len(o) - 1) // n) * 4.6 - 3

    # ---------------------------------------------------------------- galian
    def st_galian(self, l):
        M, S = self.M, self.S; X0, X1, Y0, Y1 = M.luar; r = 600; n = self.muat((X0 - r, Y0 - r, X1 + r, Y1 + r), 222, 122, self.nmin); l.skala = f"1 : {n}"; s = 1 / n; f = V.Ke(s, 50 - (X0 - r) * s, Y(38) - (Y1 + r) * s); K = lambda a, b, c, d, t, isi, **k: l.kotak_isi(*f(a, c), *f(b, d), t, isi, **k); K(X0 - r, X1 + r, Y0 - r, Y1 + r, .3, ISI["tanah"]); z = sorted({q["dasar"] - q["td"] for q in M.sel}); w = {v: tuple(int(200 + (i * 26 / max(1, len(z) - 1))) - d for d in (0, 4, 14)) for i, v in enumerate(z)}; w = {v: (max(200, 226 - 13 * (len(z) - 1 - i)), max(196, 222 - 13 * (len(z) - 1 - i)), max(186, 212 - 13 * (len(z) - 1 - i))) for i, v in enumerate(z)}
        for q in sorted(M.sel, key=lambda q: -(q["dasar"] - q["td"])): t = q["t"]; K(q["x0"] - t, q["x1"] + t, q["y0"] - t, q["y1"] + t, .2, w[q["dasar"] - q["td"]])
        for q in M.sel: K(q["x0"], q["x1"], q["y0"], q["y1"], "tipis", None, putus=[1, .7])
        for q in M.sel:
            t = q["t"] / 2; [l.garis([f(*a), f(*b)], .35, WS, [4, .9, .7, .9], "NOTASI") for a, b in (((q["x0"] - t, q["y0"] - t), (q["x1"] + t, q["y0"] - t)), ((q["x0"] - t, q["y1"] + t), (q["x1"] + t, q["y1"] + t)), ((q["x0"] - t, q["y0"] - t), (q["x0"] - t, q["y1"] + t)), ((q["x1"] + t, q["y0"] - t), (q["x1"] + t, q["y1"] + t)))]
        tahap = {v: i + 1 for i, v in enumerate(z)}; ny = len(z)
        for q in M.sel:
            v = q["dasar"] - q["td"]; x, y = f((q["x0"] + q["x1"]) / 2, (q["y0"] + q["y1"]) / 2); lb = (q["x1"] - q["x0"]) * s; kd = self.kode_sel(q); t = [f"DASAR GALIAN {peil(v - 50)}", "PELAT " + ", ".join(kd)] if lb > 34 else [peil(v - 50)]; l.lingkar(x, y + 5, 2.6, "sedang", WARNA_DASAR, PUTIH); l.teks(x, y + 4, tahap[v], 2.3, "tengah", True); [l.teks(x, y - .8 - i * 3, k, 1.8, "tengah", latar=True) for i, k in enumerate(t)]
        xs, ys = [v for _, v in self.g["x"]], [v for _, v in self.g["y"]]; fx = lambda v: [f(q, 0)[0] for q in v]; fy = lambda v: [f(0, q)[1] for q in v]; e = [X0 - r, X0, X1, X1 + r]; l.rantai(fx([X0 - r, X1 + r]), Y(23), "x", [X0 - r, X1 + r]); e = [X0 - r, *xs, X1 + r]; l.rantai(fx(e), Y(29.5), "x", e); e = [Y0 - r, Y1 + r]; l.rantai(fy(e), 27, "y", e); e = [Y0 - r, *ys, Y1 + r]; l.rantai(fy(e), 33.5, "y", e)
        for k, v in self.g["x"]: x = f(v, 0)[0]; l.garis_as(x, f(0, Y0 - 200)[1], x, Y(18.5)); l.sumbu(x, Y(14), k)
        for k, v in self.g["y"]: y = f(0, v)[1]; l.garis_as(20.5, y, f(X1 + 200, 0)[0], y); l.sumbu(16, y, k)
        yb = 38 + (Y1 - Y0 + 2 * r) / n; l.judul_gambar(18.9, Y(yb + 10), "DENAH GALIAN DAN SAMBUNGAN COR", l.skala)
        # potongan galian: bidang memanjang yang paling banyak beda dalamnya
        c = max((q for q in self.pot if q[1] == 1), key=lambda q: (len({k["dasar"] for k in self.kena("selatan", q[2])}), len(self.kena("selatan", q[2]))), default=("", 1, (Y0 + Y1) / 2))[2]; ss = sorted(self.kena("selatan", c), key=lambda q: q["x0"]); zb = min(q["dasar"] - q["td"] for q in ss) - 50; ztop = max(q["atas"] for q in ss); wz = (X0 - 1300, zb - 300, X1 + 1150, ztop); t0 = yb + 24; m = max(n, self.muat(wz, 262, 268 - t0, n)); g = V.Ke(1 / m, 50 - (X0 - 1300 + 700) / m, Y(t0) - ztop / m); P = lambda pts, t, isi, **k: l.garis([g(*q) for q in pts], t, k.pop("w", WARNA_DASAR), None, "GARIS POTONG", isi, k.pop("tutup", True)); bw = lambda q: q["dasar"] - q["td"] - 50
        a = [(X0 - r, 0)]; h = bw(ss[0]); a.append((X0 - r, h))
        for q, p in zip(ss, ss[1:]):
            if bw(p) < bw(q): x = p["x0"] - p["t"] - r; a += [(x, bw(q)), (x, bw(p))]
            elif bw(p) > bw(q): x = q["x1"] + q["t"] + r; a += [(x, bw(q)), (x, bw(p))]
        a += [(X1 + r, bw(ss[-1])), (X1 + r, 0)]; from shapely.geometry import Polygon
        tn = Polygon([g(X0 - 1300, 0), *[g(*q) for q in a], g(X1 + 1150, 0), g(X1 + 1150, zb - 300), g(X0 - 1300, zb - 300)]); tn = tn if tn.is_valid else tn.buffer(0); l.bidang(tn, ISI["tanah"], 0); l.arsir(tn, "tanah"); P(a, .35, None, w=(150, 132, 104), tutup=False); ur = []
        for q, p in zip(ss, ss[1:]):
            if bw(p) < bw(q): u = (p["x0"] - p["t"] - r, p["x0"] - p["t"], bw(p), bw(q))
            elif bw(p) > bw(q): u = (q["x1"] + q["t"], q["x1"] + q["t"] + r, bw(q), bw(p))
            else: continue
            P([(u[0], u[2]), (u[1], u[2]), (u[1], u[3]), (u[0], u[3])], .1, ISI["sirtu"]); ur.append(u)
        for q in sorted(ss, key=lambda q: -q["dasar"]): t = q["t"]; b0, b1 = q["x0"] - t, q["x1"] + t; P([(b0, bw(q)), (b1, bw(q)), (b1, bw(q) + 50), (b0, bw(q) + 50)], .13, ISI["lk"]); P([(b0, bw(q) + 50), (b1, bw(q) + 50), (b1, q["dasar"]), (b0, q["dasar"])], .3, ISI["beton"])
        dd = {}
        for q in ss:
            for u in (q["x0"] - q["t"], q["x1"]): k = round(u); o = dd.get(k); dd[k] = (min(o[0], q["dasar"]), max(o[1], q["atas"]), min(o[2], tahap[q["dasar"] - q["td"]])) if o else (q["dasar"], q["atas"], tahap[q["dasar"] - q["td"]])
        nd = []; urutan = ny > 1
        for k, (z0, z1, th) in dd.items(): t = ss[0]["t"]; P([(k, z0), (k + t, z0), (k + t, z1), (k, z1)], .3, (214, 218, 220)); nd.append((k + t / 2, (z0 + z1) / 2, 1 if th == 1 and urutan else ny + 1)); p = g(k + t / 2, z0); l.garis([(p[0], p[1] - 2), (p[0], p[1] + 2)], .45, WS, lapis="NOTASI")
        nd += [((q["x0"] + q["x1"]) / 2, q["dasar"] - q["td"] / 2, tahap[q["dasar"] - q["td"]]) for q in ss]
        for n_, q in M.beton.items():
            a_ = q["tambahan"][0]
            if q["kelas"] == "sekat" and a_[2] < c < a_[3] and a_[1] - a_[0] < 400: P([(a_[0], a_[4]), (a_[1], a_[4]), (a_[1], a_[5]), (a_[0], a_[5])], .13, (240, 241, 242)); nd.append(((a_[0] + a_[1]) / 2, (a_[4] + a_[5]) / 2, ny + 2))
        for x, z_, t in nd: p = g(x, z_); l.lingkar(*p, 1.7, "tipis", WARNA_DASAR, PUTIH); l.teks(p[0], p[1] - .75, t, 1.7, "tengah", True)
        nb = [box(p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2) for p in (g(x, z_) for x, z_, _ in nd)]
        for u in ur[:2]:
            p = g((u[0] + u[1]) / 2, (u[2] + u[3]) / 2); ka = u[0] > (X0 + X1) / 2 or u is not ur[0]; kt = lambda k, v: box(p[0] + (14 if k else -34), p[1] - v - 3, p[0] + (34 if k else -14), p[1] - v + 3); ka, v = next(((k, v) for v in (4, 9, 14) for k in (ka, not ka) if not any(kt(k, v).intersects(q) for q in nb)), (ka, 4)); nb.append(kt(ka, v)); l.garis([p, (p[0] + (14 if ka else -14), p[1] - v)], "tipis", WARNA_DASAR, lapis="NOTASI"); l.lingkar(*p, .4, 0, WARNA_DASAR, WARNA_DASAR); [l.teks(p[0] + (15 if ka else -15), p[1] - v + .6 - i * 2.8, t, 1.8, "kiri" if ka else "kanan", latar=True) for i, t in enumerate(("URUGAN SIRTU", "DIPADATKAN"))]
        v = sorted({0, bw(ss[0]), zb}); l.rantai([g(0, q)[1] for q in v], g(X0 - 1300, 0)[0] - 4, "y", v); v = sorted({0, bw(ss[-1]), zb}); l.rantai([g(0, q)[1] for q in v], g(X1 + 1150, 0)[0] + 5, "y", v, -2.5); l.judul_gambar(18.9, Y(min(t0 + (ztop - zb + 300) / m + 10, 281)), "POTONGAN GALIAN LEWAT " + ", ".join(k for q in ss for k in self.kode_sel(q)), f"1 : {m}")
        # urutan dan catatan
        x = 286; l.sub(x, Y(45), "URUTAN KERJA"); kd = lambda v: ", ".join(k for q in M.sel if q["dasar"] - q["td"] == v for k in self.kode_sel(q)); U = []
        for i, v in enumerate(z):
            if i == 0: U.append(f"GALI {kd(v) if ny > 1 else 'SEMUA BAK'} SAMPAI {peil(v - 50)}. DEWATERING JALAN TERUS. LANTAI KERJA 5 CM, PELAT DASAR" + (f" {kd(v)}, LALU DINDINGNYA." if ny > 1 else " DICOR MENYATU."))
            else: U.append(f"URUG DAN PADATKAN SISI BAK YANG LEBIH DALAM SAMPAI {peil(v - 50)}. COR PELAT {kd(v)} MENYATU DENGAN DINDING BAK SEBELAHNYA LEWAT WATERSTOP DAN BESI TERUSAN.")
        U += ["COR SEMUA DINDING LUAR DAN DINDING ANTARBAK, SEKALI COR SETINGGI DINDING.", "COR SEKAT, PELAT TUTUP, DAN PELAT INJAK.", "UJI BOCOR, LALU URUG KEMBALI. POMPA DEWATERING BARU BOLEH MATI SETELAH SEMUA BAK MENYATU."]; y = l.tabel(x, Y(48), [("NO", 8, "tengah"), ("PEKERJAAN", 74, "kiri")], [[i + 1, u] for i, u in enumerate(U)], 1.7) - 7; l.garis([(x, y), (x + 11, y)], .35, WS, [4, .9, .7, .9], "NOTASI"); l.teks(x + 14, y - .75, "WATERSTOP PVC 20 CM DI SAMBUNGAN COR", 1.8); y -= 8
        A = lambda q: (q["x1"] - q["x0"] + 2 * q["t"]) * (q["y1"] - q["y0"] + 2 * q["t"]) / 1e6; gl = ((X1 - X0 + 2 * r) * (Y1 - Y0 + 2 * r)) / 1e6; lk = unary_union([box(q["x0"] - q["t"], q["y0"] - q["t"], q["x1"] + q["t"], q["y1"] + q["t"]) for q in M.sel]).area / 1e6
        l.sub(x, y, "CATATAN GALIAN"); l.daftar(x, y - 5, ["DINDING GALIAN DIGAMBAR TEGAK, RUANG KERJA 60 CM DI SEKELILING", f"LUAS MULUT GALIAN {_n(gl)} m²", f"LANTAI KERJA {_n(lk * .05, 2)} m³", f"WATERSTOP {_n(S['waterstop'])} m", f"ANGKA AMAN ANGKAT SEMUA BAK MENYATU DAN KOSONG {_n(S['aman_angkat'], 2)}. SELAMA BELUM MENYATU, AIR TANAH HARUS TETAP DIPOMPA", "TURAP ATAU LERENG GALIAN DITENTUKAN SETELAH ADA HASIL SONDIR", "VOLUME GALIAN DAN URUGAN ADA DI RAB"], 80, 1.7)

    # ---------------------------------------------------------------- pelat dasar
    def st_dasar(self, l):
        M = self.M; X0, X1, Y0, Y1 = M.luar; w = (X0, Y0, X1, Y1); n = self.muat(w, 192, 100, self.nmin); l.skala = f"1 : {n}"; s = 1 / n; T = [b for b in self.S["batang"] if b["elemen"] == "Pelat dasar"]; semua = set(); fl = {}
        for b in T:
            m = np.mean(max(zip(b["pts"], b["pts"][1:]), key=lambda q: math.dist(*q)), axis=0); q = min((k for k in M.sel if k["x0"] - k["t"] - 1 <= m[0] <= k["x1"] + k["t"] + 1 and k["y0"] - k["t"] - 1 <= m[1] <= k["y1"] + k["t"] + 1), key=lambda k: abs(k["dasar"] - k["td"] / 2 - m[2]), default=M.sel[0]); fl[id(b)] = "a" if m[2] > q["dasar"] - q["td"] / 2 else "b"
        for sisi, t0, jd in (("a", 14, "TULANGAN ATAS PELAT DASAR"), ("b", 14 + max((Y1 - Y0) / n + 43, 136), "TULANGAN BAWAH PELAT DASAR")):
            f = V.Ke(s, 44 - X0 * s, Y(t0 + 24) - Y1 * s); K = lambda a, b, c, d, t, isi, **k: l.kotak_isi(*f(a, c), *f(b, d), t, isi, **k); dl = sorted({q["dasar"] for q in M.sel}, reverse=True)
            for q in sorted(M.sel, key=lambda q: -q["dasar"]): t = q["t"]; v = 238 - 8 * dl.index(q["dasar"]); K(q["x0"] - t, q["x1"] + t, q["y0"] - t, q["y1"] + t, .3, (v, v + 2, min(v + 4, 255)))
            for q in M.sel: K(q["x0"], q["x1"], q["y0"], q["y1"], "tipis", None, putus=[.9, .6])
            o = {}
            for b in T:
                if fl[id(b)] != sisi: continue
                p, q = max(zip(b["pts"], b["pts"][1:]), key=lambda k: math.dist(*k)); w_ = warna(b); l.garis([f(*p[:2]), f(*q[:2])], .07, tuple(int(k * .55 + 115) for k in w_), lapis="TULANGAN"); o.setdefault((b["kode"], abs(p[0] - q[0]) > abs(p[1] - q[1]), min(p[2], q[2]) // 200), []).append((p, q, b))
            taruh = [box(*f((k["x0"] + k["x1"]) / 2 - 9 * n, k["y1"] - 11 * n), *f((k["x0"] + k["x1"]) / 2 + 9 * n, k["y1"] - 2 * n)) for k in self.ruang]
            for (kd, dx, _), q in sorted(o.items(), key=lambda q: q[0]):
                semua.add(kd); q.sort(key=lambda k: k[0][1 if dx else 0]); best = cad = None; tx = f"{kd} D{q[0][2]['d']}-{q[0][2]['s']}"; L = lebar_teks(tx, 1.6) + 1.2
                for i in sorted(range(len(q)), key=lambda i: abs(i - len(q) * .42)):
                    a, z = f(*q[i][0][:2]), f(*q[i][1][:2])
                    for u in (.5, .35, .65, .22, .78, .12, .88):
                        x, y = a[0] + (z[0] - a[0]) * u, a[1] + (z[1] - a[1]) * u; k = box(x - L / 2, y - .2, x + L / 2, y + 2.8) if dx else box(x - 2.8, y - L / 2, x + .2, y + L / 2)
                        v = sum(k.intersection(j).area for j in taruh)
                        if v == 0: best = (i, a, z, x, y, k); break
                        if cad is None or v < cad[0]: cad = (v, i, a, z, x, y, k)
                    if best: break
                if not best: i = len(q) // 2; a, z = f(*q[i][0][:2]), f(*q[i][1][:2]); best = cad[1:]
                i, a, z, x, y, k = best; w_ = warna(q[i][2]); l.garis([a, z], .4, w_, lapis="TULANGAN"); pt = q[i][2]["pts"]
                for e, h in ((a, 1), (z, -1)):
                    if (h == 1 and pt[0] != q[i][0]) or (h == -1 and pt[-1] != q[i][1]): l.garis([e, (e[0] + (h * 1.1 if dx else 1.1), e[1] + (1.1 if dx else h * 1.1))], .4, w_, lapis="TULANGAN")
                if k is not None: taruh.append(k)
                l.teks(x, y + .7, tx, 1.6, "tengah", latar=True) if dx else l.teks(x - .7, y, tx, 1.6, "tengah", latar=True, putar=90)
            for k in self.ruang:
                if k["id"] == "PN2": continue
                q = [k["kode"]] if k["id"] != "PN1" else [f"{k['kode']}/{next(j['kode'] for j in self.ruang if j['id'] == 'PN2')[2:]}"]; x, y = f((k["x0"] + k["x1"]) / 2, k["y1"] - 6.5 * n); l.nama_bak(x, y, q + [f"ATAS {peil(k['dasar'])}"], 1.8)
            xs, ys = [v for _, v in self.g["x"]], [v for _, v in self.g["y"]]; e = [X0, X1]; l.rantai([f(v, 0)[0] for v in e], Y(t0 + 10), "x", e); l.rantai([f(v, 0)[0] for v in xs], Y(t0 + 17), "x", xs); e = [Y0, Y1]; l.rantai([f(0, v)[1] for v in e], 27, "y", e); l.rantai([f(0, v)[1] for v in ys], 33.5, "y", ys)
            for k, v in self.g["x"]: x = f(v, 0)[0]; l.garis_as(x, f(0, Y0 - 100)[1], x, Y(t0 + 5)); l.sumbu(x, Y(t0 + .5), k)
            for k, v in self.g["y"]: y = f(0, v)[1]; l.garis_as(20.5, y, f(X1 + 100, 0)[0], y); l.sumbu(16, y, k)
            l.judul_gambar(44, Y(t0 + 24 + (Y1 - Y0) / n + 7), jd, l.skala)
        kode = sorted(semua); y = self.tabel_besi(l, 240, Y(22), kode, 62, 150) - 8; y = self.legenda_besi(l, 243, y, kode); td = sorted({q["td"] for q in M.sel}, reverse=True)
        l.daftar(243, y - 4, ["GARIS TEBAL = BATANG WAKIL TIAP KODE, GARIS TIPIS = SEMUA BATANG.", "TEBAL PELAT " + ", ".join(f"{t / 10:.0f} CM" + ("" if len(td) == 1 else " DI " + ", ".join(k for q in M.sel if q["td"] == t for k in self.kode_sel(q))) for t in td) + ".", "JALA ATAS DITOPANG KAKI AYAM D10, 1 BUAH TIAP m².", "BATANG YANG BERTEMU BAK YANG LEBIH DALAM MASUK KE DALAM DINDINGNYA."], 114, 1.7)

    # ---------------------------------------------------------------- dinding
    def lembar_dinding(self, bawaan):
        """[(judul, ([(judul gambar, arah, c, jendela, penyaring)], jendela denah))]"""
        M = self.M; o = []; p = {q[0]: q for q in self.pot}; ln = [q for q in self.pot if q[1] == 0]; z = lambda ss: (min(s["dasar"] - s["td"] for s in ss) - 110, max(s["atas"] for s in ss) + 60)
        if bawaan and M.titik:
            G = M.titik; s = {q["id"]: q for q in M.sel}; T = G["x1"]; w0 = lambda a, b: next((q for q in ln if a < q[2] < b), None); e, a, g = w0(G["x3"] + 300, G["x4"] - 800), w0(G["ps"][1] + 100, G["x6"] - 700), w0(G["x1"], G["x2"]); pj = next((q for q in self.pot if q[1] == 1 and G["y1"] < q[2] < G["y2"]), None)
            if e: o.append(("PENULANGAN DINDING EKUALISASI", ([(f"POTONGAN DINDING EKUALISASI (POTONGAN {e[0]})", "timur", e[2], (G["y2"] - 150, z([s["EQ"]])[0], G["y5"] + 150, max(s["EQ"]["atas"], s["SD"]["atas"]) + 60))], (G["x2"] - 150, G["y2"] - 150, G["x5"] + 150, G["y5"] + 0))))
            if a: o.append(("PENULANGAN DINDING PANJANG DAN TENGAH", ([(f"POTONGAN DINDING PANJANG DAN TENGAH (POTONGAN {a[0]})", "timur", a[2], (-120, z([s["AE"], s["AN"]])[0], G["y5"] + 120, s["AE"]["atas"] + 60))], (G["x4"] - 150, 0, G["x7"], G["y5"]))))
            if g: o.append(("PENULANGAN DINDING LINTANG, PENAMPUNG, GREASE TRAP", ([(f"POTONGAN PENAMPUNG DAN GREASE TRAP (POTONGAN {g[0]})", "timur", g[2], (-15, z([s["PN"], s["GT"]])[0], G["y5"] + 120, s["PN"]["atas"] + 60))] + ([(f"POTONGAN DINDING BARAT PENAMPUNG (POTONGAN {pj[0]})", "selatan", pj[2], (-120, z([s["PN"]])[0], G["x3"] + 150, 300))] if pj else []), None)))
            if o: return o
        for i, q in enumerate(q for q in self.pot if self.kena("selatan" if q[1] == 1 else "timur", q[2])):
            ar = "selatan" if q[1] == 1 else "timur"; ss = self.kena(ar, q[2]); uv = [self._uv(ar, s) for s in ss]; t = ss[0]["t"]; w = (min(u for u, _ in uv) - t - 120, z(ss)[0], max(v for _, v in uv) + t + 120, z(ss)[1]); o.append((f"PENULANGAN DINDING, POTONGAN {q[0]}", ([(f"PENULANGAN POTONGAN {q[0]}", ar, q[2], w)], (*np.array(M.luar)[[0, 2]], *np.array(M.luar)[[1, 3]]) if i == 0 else None)))
        return o

    def st_dinding(self, l, gambar, denah):
        M = self.M; kode = set(); t0 = 14; ns = []; satu = len(gambar) == 1; besar_ = max(q[3][2] - q[3][0] for q in gambar)
        lebar_ = 178 if satu and besar_ > 3800 else 112 if satu else 178; XT = 60 + lebar_ + 44; sela = []
        for i, (jd, ar, c, w) in enumerate(gambar):
            n = self.muat(w, 192 if satu and besar_ > 3800 else 104 if satu else 184, (204 if satu and besar_ <= 3800 else 140) if satu else (112 if i == 0 else 88), 25); ns.append(n); x = 66; f = self.beton(l, ar, c, w, x, t0, n); o = self.tulang(l, ar, c, w, f, lambda b: b["elemen"] not in ("Dudukan alat",)); wsp = self.waterstop(l, ar, c, w, f); self.putus(l, f, w, ar, c); yb = t0 + (w[3] - w[1]) / n; xr = x + (w[2] - w[0]) / n; ss = self.kena(ar, c); lb = [(*q, "WATERSTOP PVC 20 CM") for q in wsp[:1]]; s0 = max(ss, key=lambda s: self._uv(ar, s)[1]); u = self._uv(ar, s0)[1]
            if u + 100 < w[2]: lb.append((*f(u - 300, s0["dasar"] - s0["td"] - 25), "LANTAI KERJA 5 CM"))
            kode |= set(o); self.beri_kode(l, o, x - 5, xr + 5, t0, yb + 4, lb); sela.append((xr, yb))
            v = sorted({q for s in ss for u in [self._uv(ar, s)] for q in (u[0] - s["t"], u[0], u[1], u[1] + s["t"]) if w[0] - 1 <= q <= w[2] + 1}); l.rantai([f(q, 0)[0] for q in v], Y(yb + 7), "x", v); l.rantai([f(v[0], 0)[0], f(v[-1], 0)[0]], Y(yb + 13.5), "x", [v[0], v[-1]]); s1 = min(ss, key=lambda s: self._uv(ar, s)[0]); s1 = min(ss, key=lambda s: s["dasar"]); v = sorted({s1["dasar"] - s1["td"], s1["dasar"], max(s["atas"] for s in ss)} | ({0} if w[1] < 0 < w[3] else set())); v = [q for q in v if q <= w[3]]; l.rantai([f(0, q)[1] for q in v], 19, "y", v)
            for r in self.ruang:
                if r["sel"] in {s["id"] for s in ss} and (r["x0"] < c < r["x1"] if ar == "timur" else r["y0"] < c < r["y1"]):
                    a, b = self._uv(ar, r); a, b = max(a, w[0]), min(b, w[2])
                    if b - a > 400: nm = f"{r['kode']} {r['nama'].split(',')[0]}"; l.nama_bak(*f((a + b) / 2, (r["dasar"] + min(r["atas"], w[3])) / 2), [nm] if lebar_teks(nm, 2.0, True) < (b - a) / n - 14 else [r["kode"]], 2.0)
            l.judul_gambar(18.9, Y(yb + 23), jd, f"1 : {n}"); t0 = yb + 36
        l.skala = ", ".join(f"1 : {n}" for n in dict.fromkeys(ns)); x = max(q[0] for q in sela) + 46; y = 18; samping = x < 230 and satu and besar_ <= 3800
        if denah:
            z = -900 if min(s["dasar"] for s in M.sel) < -1000 else (max(s["dasar"] for s in M.sel) + min(s["atas"] for s in M.sel)) / 2; w = denah
            if samping: x0, y0, W, H = x + 6, 26, 350 - x - 8, 112
            else: x0, y0, W, H = 42, t0 + 2, 104, 264 - t0
            n = self.muat(w, W, H, 25); f = self.beton(l, "denah", z, w, x0, y0, n); o = self.tulang(l, "denah", z, w, f, lambda b: b["elemen"] in ("Dinding", "L sudut dinding", "Tambahan kaki dinding", "Sekat")); self.putus(l, f, w, "denah", z); kode |= set(o); yb = y0 + (w[3] - w[1]) / n; xr = x0 + (w[2] - w[0]) / n; ln = [q for q in dict.fromkeys(ns + [n])]; l.skala = ", ".join(f"1 : {q}" for q in ln)
            for ax, a, b, di in (("x", w[0], w[2], y0 - 6), ("y", w[1], w[3], x0 - 6)):
                k = ("x0", "x1") if ax == "x" else ("y0", "y1"); v = sorted({q for s in M.sel for q in (s[k[0]] - s["t"], s[k[0]], s[k[1]], s[k[1]] + s["t"]) if a - 1 <= q <= b + 1}); self.ukur(l, f, ax, v, di, -2.5 if ax == "x" else 2.5)
            for r in self.ruang:
                if w[0] < (r["x0"] + r["x1"]) / 2 < w[2] and w[1] < (r["y0"] + r["y1"]) / 2 < w[3]: l.nama_bak(*f((r["x0"] + r["x1"]) / 2, (r["y0"] + r["y1"]) / 2), [r["kode"]], 1.9)
            # tiap kode ditunjuk sekali, keterangan di dalam ruang kosong
            isi = []; [isi.append((k, max(q, key=lambda j: math.dist(*j[0])))) for k, q in sorted(o.items())]; ambil = [k for k, _ in l.kotak]; gar = []
            for k, ((a, e), b) in isi:
                p = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2); tx = f"{k}  D{b['d']}-{b['s']}"; L = lebar_teks(tx, 1.7) + 1; best = None
                for (g1, g2), _ in sorted(o[k], key=lambda q: -math.dist(*q[0]))[:14]:
                    for u in (.5, .3, .7):
                        q = (g1[0] + (g2[0] - g1[0]) * u, g1[1] + (g2[1] - g1[1]) * u)
                        for R in (7, 10, 13, 17, 22):
                            for t in range(0, 360, 30):
                                m = (q[0] + R * math.cos(math.radians(t)), q[1] + R * math.sin(math.radians(t))); kn = m[0] >= q[0]; kt = box(m[0] if kn else m[0] - L, m[1] - 1.4, m[0] + L if kn else m[0], m[1] + 1.4); wx = ((m[0] + (L / 2 if kn else -L / 2)) - f.dx) / f.s, (m[1] - f.dy) / f.s; rg = next((j for j in self.ruang if j["x0"] + 100 < wx[0] - L * n / 2 and wx[0] + L * n / 2 < j["x1"] - 60 and j["y0"] + 120 < wx[1] < j["y1"] - 120), None); gl = LineString([q, m])
                                if rg is None or any(kt.intersects(j) for j in ambil) or any(gl.crosses(j) or kt.intersects(j) for j in gar) or any(gl.intersects(j) for j in ambil): continue
                                best = (q, m, kn, kt, gl); break
                            if best: break
                        if best: break
                    if best: break
                if best: q, m, kn, kt, gl = best; ambil.append(kt); gar.append(gl); l.garis([q, m], "tipis", WARNA_DASAR, lapis="NOTASI"); l.lingkar(*q, .4, 0, WARNA_DASAR, WARNA_DASAR); l.teks(m[0] + (.8 if kn else -.8), m[1] - .7, tx, 1.7, "kiri" if kn else "kanan", latar=True)
            l.judul_gambar(x0 - 4 if samping else 18.9, Y(min(yb + 10, 281)), f"DENAH TULANGAN DINDING, POTONG DI {peil(z)}", f"1 : {n}"); y = yb + 24 if samping else y; x2 = xr
        kode = sorted(kode)
        if samping: X, y = x, y; lb = 350 - X - 64
        else:
            X = max(sela[-1][0] + 48 if not satu else 0, 200 if denah else 200); y = (sela[0][1] + 34) if True else 18; lb = 350 - X - 64
            if not satu: y = sela[0][1] + 34
        lb = max(40, min(lb, 88)); b = self.tabel_besi(l, X, Y(y), kode, lb, 281 - y - 34); b = self.legenda_besi(l, X, b - 7, kode, 3, 46)
        if b > 28: l.daftar(X, b - 3, ["BATANG TEGAK DINDING MENERUS DARI PELAT SAMPAI BIBIR, TANPA STEK.", "KAIT BAWAH DIDUDUKKAN DI ATAS JALA BAWAH PELAT DAN DIIKAT SEBELUM PELAT DICOR.", "AS = SUMBU DI DENAH, SEMUA DINDING DUA LAPIS."], lb + 60, 1.7)

    # ---------------------------------------------------------------- sekat dan pelat tutup
    def st_tutup(self, l):
        M = self.M; B = M.beton; sk = [(n, q["tambahan"][0]) for n, q in B.items() if q["kelas"] == "sekat"]; tt = [(n, q["tambahan"][0]) for n, q in B.items() if q["kelas"] == "tutup" and not n.startswith("Bibir")]; kode = set(); ns = []; yb = 14; TT = lambda b: b["elemen"] in ("Pelat tutup", "Tepi lubang", "Sekat", "Dinding", "Talang")
        if tt:      # potongan lewat pelat tutup terbesar
            n0, a = max(tt, key=lambda q: (q[1][1] - q[1][0]) * (q[1][3] - q[1][2])); c = next((q for q in self.pot if q[1] == 1 and a[2] < q[2] < a[3]), ("", 1, (a[2] + a[3]) / 2)); t = M.sel[0]["t"]; bw = min([k[4] for _, k in sk if a[0] - 1 < k[0] < a[1] and k[2] < c[2] < k[3]] + [a[4] - 1400]) - 150; w = (a[0] - t, bw, a[1] + t + 150, a[5] + 60); n = self.muat(w, 196, 112, 25); f = self.beton(l, "selatan", c[2], w, 60, 16, n, False); o = self.tulang(l, "selatan", c[2], w, f, TT, 90); self.putus(l, f, w, "selatan", c[2]); kode |= set(o); yb = 16 + (w[3] - w[1]) / n; xr = 60 + (w[2] - w[0]) / n; self.beri_kode(l, o, 55, xr + 5, 16, yb); ns.append(n)
            v = sorted({a[0] - t, a[0], a[1], a[1] + t} | {q for _, k in sk if a[0] < k[0] < a[1] and k[2] < c[2] < k[3] for q in k[:2]}); self.ukur(l, f, "x", v, yb + 6); self.ukur(l, f, "y", sorted({a[4], a[5]} | {k[4] for _, k in sk if a[0] < k[0] < a[1] and k[2] < c[2] < k[3]}), 20); [l.nama_bak(*f((max(r["x0"], w[0]) + min(r["x1"], w[2])) / 2, (w[1] + w[3]) / 2 - 200), [r["kode"]], 1.9) for r in self.ruang if a[0] - 5 <= r["x0"] and r["x1"] <= a[1] + 5 and r["y0"] < c[2] < r["y1"]]; l.judul_gambar(18.9, Y(yb + 15), "POTONGAN PELAT TUTUP" + (f" (POTONGAN {c[0]})" if c[0] else ""), f"1 : {n}"); yb += 30
            # denah pelat tutup
            q = [k for _, k in tt]; w = (min(k[0] for k in q) - t, min(k[2] for k in q) - t, max(k[1] for k in q) + t, max(k[3] for k in q) + t); n = self.muat(w, 118, 258 - yb, 40); s = 1 / n; f = V.Ke(s, 46 - w[0] * s, Y(yb + 8) - w[3] * s); K = lambda a, b, c, d, t, isi, **k: l.kotak_isi(*f(a, c), *f(b, d), t, isi, **k); K(w[0], w[2], w[1], w[3], .3, B2); ns.append(n)
            for r in M.sel:
                a, b_, c_, d = max(r["x0"], w[0]), min(r["x1"], w[2]), max(r["y0"], w[1]), min(r["y1"], w[3])
                if b_ > a and d > c_: K(a, b_, c_, d, "tipis", PUTIH)
            for nm, k in tt: K(k[0], k[1], k[2], k[3], "tipis", (240, 242, 243))
            o = {}
            for b in self.S["batang"]:
                if b["elemen"] == "Pelat tutup" or b["elemen"] == "Tepi lubang" and any(abs(b["pts"][0][2] - k[4]) < 90 for _, k in tt): l.garis([f(*p[:2]) for p in b["pts"]], .13 if b["elemen"] == "Pelat tutup" else .3, warna(b), lapis="TULANGAN"); o.setdefault(b["kode"], []).append(([f(*b["pts"][0][:2]), f(*b["pts"][-1][:2])], b))
            for nm, k in tt:
                for h in B[nm]["lubang"]: K(h[0], h[1], h[2], h[3], .3, PUTIH); l.garis([f(h[0], h[2]), f(h[1], h[3])], "tipis", WARNA_DASAR, lapis="NOTASI"); l.garis([f(h[0], h[3]), f(h[1], h[2])], "tipis", WARNA_DASAR, lapis="NOTASI")
            kode |= set(o); xr = 46 + (w[2] - w[0]) / n; b2 = yb + 8 + (w[3] - w[1]) / n; self.beri_kode(l, o, 5, xr + 5, yb + 4, b2 + 3) if 0 else l.label_tepi([(*((q[len(q) // 2][0][0][0] + q[len(q) // 2][0][1][0]) / 2 if j % 2 else max(q, key=lambda z: max(z[0][0][0], z[0][1][0]))[0][1][0], (q[len(q) // 2][0][0][1] + q[len(q) // 2][0][1][1]) / 2), kd) for j, (kd, q) in enumerate(sorted(o.items()))], (0, Y(b2 + 2), xr + 5, Y(yb + 4)), "r", .5, 20, 1.7)
            xs = sorted({w[0], w[2]} | {v for _, k in tt for v in k[:2]} | {v for nm, _ in tt for h in B[nm]["lubang"] for v in h[:2]}); self.ukur(l, f, "x", xs, b2 + 5, 2); self.ukur(l, f, "y", sorted({w[1], w[3]} | {v for _, k in tt for v in k[2:4]}), 40); l.judul_gambar(18.9, Y(min(b2 + 14, 281)), "DENAH TULANGAN PELAT TUTUP" + (" DAN PELAT INJAK" if any("injak" in q[0] for q in tt) else ""), f"1 : {n}")
        # sekat yang berdiri di luar potongan tadi, satu per satu
        x = 160; y0 = yb + 6 if tt else 18; atas = 281 - y0 - 14
        lain = [q for q in sk if not tt or q[0] != "Sekat pra-sedimentasi"][:1 if tt else 3]
        for nm, k in sorted(lain, key=lambda q: "aerasi" not in q[0]) if not tt else [next((q for q in sk if "aerasi" in q[0]), lain[0])] if lain else []:
            tx = k[1] - k[0] < k[3] - k[2]; ar = "selatan" if tx else "timur"; c = (k[2] + k[3]) / 2 if tx else (k[0] + k[1]) / 2; a, b = (k[0], k[1]) if tx else (k[2], k[3]); w = (a - (760 if tt else 250), k[4] - 60, b + 150, k[5] + 130); n = self.muat(w, 46, atas, 25); f = self.beton(l, ar, c, w, x, y0, n, False); o = self.tulang(l, ar, c, w, f, lambda b: b["elemen"] in ("Sekat", "Tepi lubang", "Pelat tutup"), 90); kode |= set(o); ye = y0 + (w[3] - w[1]) / n; ns.append(n); xr = x + (w[2] - w[0]) / n; self.beri_kode(l, o, x - 200, xr + 2, y0, ye); self.ukur(l, f, "y", [k[4], k[5]], x - 5); l.judul_gambar(x - 8, Y(min(ye + 10, 281)), nm, f"1 : {n}"); x = xr + 42
        tl = next((q["tambahan"] for q in B.values() if q["kelas"] == "talang"), None); X = 274
        if tl:
            a = tl[0]; w = (a[0] - 220, a[4] - 120, a[1] + 60, tl[-1][5] + 60); c = (a[2] + a[3]) / 2; f = self.beton(l, "selatan", c, w, 300, 18, 20, False); o = self.tulang(l, "selatan", c, w, f, lambda b: b["elemen"] in ("Talang", "Dinding"), 90); kode |= {k for k in o if k.startswith("TB")}; self.beri_kode(l, {k: q for k, q in o.items() if k.startswith("TB")}, -200, 330, 18, 40); l.judul_detail(300, Y(48), 1, "TALANG SEDIMENTASI", "SKALA 1 : 20")
        if any(b["nama"].startswith("Balok latei") for b in M.benda): x, y = 300, 66; l.kotak_isi(x, Y(y + 10), x + 15, Y(y), .3, B2); [l.lingkar(x + q, Y(y + 5), .6, 0, WD[10], WD[10]) for q in (5, 10)]; l.dimensi(x, x + 15, Y(y - 3), "x", "150", -2); l.dimensi(Y(y + 10), Y(y), x - 3, "y", "100", 2); l.teks(x + 18, Y(y + 5.7), "2D10 PER LATEI", 1.8); l.judul_detail(x, Y(y + 17), 2, "LATEI SEKAT GREASE TRAP", "SKALA 1 : 10")
        kode |= {b["kode"] for b in self.S["batang"] if b["elemen"] in ("Sekat", "Pelat tutup", "Tepi lubang", "Talang")}; kode = sorted(k for k in kode if not k.startswith("DD")); y = max(yb, 96 if tl or tt else 20); X = 250; b = self.tabel_besi(l, X, Y(y), kode, 40, 281 - y - 26); self.legenda_besi(l, X, b - 6, kode, 3, 40); l.skala = ", ".join(f"1 : {n}" for n in dict.fromkeys(ns + ([20] if tl else [])))

    # ---------------------------------------------------------------- standar
    def st_standar(self, l):
        st = self.p["struktur"]; T, td = self.M.sel[0]["t"], max(s["td"] for s in self.M.sel); l.skala = "1 : 10, 1 : 20"; ka, kb, kc = 17, 137, 257; ra, rb, rc = 14, 106, 200; J = lambda x, y, n, t, s: l.judul_detail(x, Y(y), n, t, s); G = lambda q, d, w=None, tb=None: l.garis([(x, Y(y)) for x, y in q], tb or d / 10, w or WD[d], lapis="TULANGAN"); D = lambda q, d, r=.6: [l.lingkar(x, Y(y), r, 0, WD[d], WD[d]) for x, y in q]; TX = lambda x, y, s, h=1.7: [l.teks(x, Y(y + i * 3.5), t, h) for i, t in enumerate(s)]; UH = lambda y, a, b, s: l.dimensi(a, b, Y(y), "x", s, 1.5); UV = lambda x, a, b, s: l.dimensi(Y(b), Y(a), x, "y", s, 1.5); KB = lambda a, b, c, d, isi=B2, t=0: l.kotak_isi(a, Y(d), c, Y(b), t, isi); GP = lambda q, t=.3: l.garis([(x, Y(y)) for x, y in q], t, WARNA_DASAR, lapis="GARIS POTONG")
        J(ka, ra, 1, "KAIT STANDAR 90°", "SKALA 1 : 10")
        for x, L, d, mm in ((24, 21, 13, 210), (66, 16, 10, 160)):
            r = d * .35; y = 58; G([(x, 28), (x, y - r)] + [(x + r - r * math.cos(math.pi / 12 * i), y - r + r * math.sin(math.pi / 12 * i)) for i in range(1, 7)] + [(x + L, y)], d); UH(64, x, x + L, str(mm)); l.teks(x + 3, Y(33), f"D{d}", 2.0, tebal=True); TX(x + 5.5, 48, [f"JARI-JARI DALAM {3 * d}", f"EKOR LURUS 12D = {12 * d}"], 1.6)
        l.tabel(18, Y(70), [("BATANG", 30, "kiri"), ("D10", 14, "tengah"), ("D13", 14, "tengah"), ("D16", 14, "tengah")], [["KAIT DARI TEPI LUAR", 160, 210, 260], ["KAKI TEGAK DI PELAT", 300, 300, 300]], 1.65)
        J(kb, ra, 2, "SAMBUNGAN LEWATAN, HANYA BILA TERPAKSA", "TANPA SKALA"); [G(q, 13, tb=.5) for q in ([(140, 32), (196, 32)], [(176, 33.6), (240, 33.6)], [(140, 44), (218, 44)], [(198, 45.6), (240, 45.6)])]; UH(29, 176, 196, "L"); UH(41, 198, 218, "L")
        l.tabel(140, Y(52), [("LETAK BATANG", 42, "kiri"), ("D10", 16, "tengah"), ("D13", 16, "tengah"), ("D16", 16, "tengah")], [["TEGAK DAN JALA BAWAH, L", 500, 650, 800], ["MENDATAR DINDING, L", 650, 850, "1050"]], 1.7); TX(140, 74, ["SELANG-SELING, TIDAK DI SUDUT DAN TIDAK DI KAKI DINDING.", "BATANG LEBIH PANJANG DARI 12 M DISAMBUNG DENGAN LEWATAN,", "SISANYA DIPOTONG UTUH."])
        # 3 sudut
        J(kc, ra, 3, "SUDUT DINDING BAK, DILIHAT DARI ATAS", "SKALA 1 : 20"); x, y = 262, 26; t = T / 20; KB(x, y, x + 52, y + t); KB(x + 52 - t, y, x + 52, y + 54); GP([(x, y), (x + 52, y), (x + 52, y + 54)]); GP([(x, y + t), (x + 52 - t, y + t), (x + 52 - t, y + 54)]); a, b = 3.1, t - 3.1
        for o in (a, b): G([(x, y + o), (x + 52 - o, y + o), (x + 52 - o, y + 54)], 10, tb=.4)
        G([(x + 52 - t - 25, y + b - .9), (x + 52 - b + .9, y + b - .9), (x + 52 - b + .9, y + b + 39)], 13, WE["L sudut dinding"], .6); l.label_tepi([(x + 52 - a, Y(y + 30), "KAIT 90° TIAP MUKA,\n650 (D10) DI SUDUT LUAR"), (x + 52 - t / 2, Y(y + 44), f"DINDING {T / 10:.0f} CM"), (x + 52 - b + .9, Y(y + 20), "L SUDUT D13-150\nL 800 + 800")], (0, Y(y + 52), x + 58, Y(y + 6)), "r", lebar=28); l.teks(x + 6, Y(y + 34), "SISI DALAM BAK", 1.7)
        # 4 kaki dinding
        J(ka, rb, 4, "KAKI DINDING DAN SELIMUT BETON", "SKALA 1 : 10"); t, h = T / 10, td / 10; x, y = 38, 118 - min(6, max(0, h - 25)); KB(x - 4, y + 36, x, y + 40 + h + 5, ISI["tanah"]); KB(x, y + 40 + h, x + 74, y + 40 + h + 5, ISI["lk"], "tipis"); KB(x, y, x + t, y + 40 + h); KB(x, y + 40, x + 74, y + 40 + h); GP([(x, y), (x, y + 40 + h), (x + 74, y + 40 + h)]); GP([(x + t, y), (x + t, y + 40), (x + 74, y + 40)]); l.putusan(x + t / 2, Y(y), False, t / 2 + 2); l.putusan(x + 74, Y(y + 40 + h / 2), True, h / 2 + 2)
        for o in (5.6, t - 5.6): G([(x + o, y), (x + o, y + 40 + h - 8.4), (x + o + 30, y + 40 + h - 8.4)], 13); D([(x + o + (-1.3 if o < t / 2 else 1.3) * -1, y + 6 + i * 10) for i in range(4)], 10, .5)
        for yy in (y + 45.6, y + 40 + h - 5.6): G([(x + 5, yy), (x + 74, yy)], 13); D([(x + 12 + i * 15, yy + (1.2 if yy < y + 50 else -1.2)) for i in range(5)], 13, .65)
        l.garis([(x + t / 2, Y(y + 30)), (x + t / 2, Y(y + 50))], .9, GELAP, lapis="NOTASI"); l.label_tepi([(x + t - 5.6, Y(y + 10), "BATANG TEGAK MENERUS"), (x + t / 2, Y(y + 32), "WATERSTOP PVC 20 CM")], (0, Y(y + 38), x + t + 10, Y(y + 4)), "r", lebar=44); UV(x - 7, y + 40, y + 40 + h, f"{td:.0f}"); UH(y + 40 + h + 10, x, x + t, f"{T:.0f}"); l.teks(x + 76, Y(y + 43.5), "SELIMUT 50", 1.6); l.teks(x + 76, Y(y + 39 + h), "SELIMUT 50", 1.6)
        # 5 pelat ke dinding bak dalam
        J(kb, rb, 5, "PELAT SEBELAH KE DINDING BAK LEBIH DALAM", "SKALA 1 : 10"); x, y = 141, 118; KB(x, y + 25 + h, x + 45, y + 30 + h, ISI["lk"], "tipis"); KB(x, y + 25, x + 45, y + 25 + h); KB(x + 45, y, x + 45 + t, y + 68); GP([(x + 45, y), (x + 45, y + 25), (x, y + 25)]); GP([(x, y + 25 + h), (x + 45, y + 25 + h), (x + 45, y + 68)]); GP([(x + 45 + t, y), (x + 45 + t, y + 68)]); l.putusan(x, Y(y + 25 + h / 2), True, h / 2 + 2); l.putusan(x + 45 + t / 2, Y(y), False, t / 2 + 2); l.putusan(x + 45 + t / 2, Y(y + 68), False, t / 2 + 2)
        for o in (5.6, t - 5.6): G([(x + 45 + o, y), (x + 45 + o, y + 68)], 13); D([(x + 45 + o + (1.2 if o < t / 2 else -1.2), y + 6 + i * 11) for i in range(6)], 13)
        for yy, s in ((y + 30.6, 1), (y + 19.4 + h, -1)): G([(x, yy), (x + 45 + t - 7, yy)], 13); D([(x + 8 + i * 15, yy + s * 1.2) for i in range(3)], 13)
        l.garis([(x + 35, Y(y + 25 + h / 2)), (x + 55, Y(y + 25 + h / 2))], .9, GELAP, lapis="NOTASI"); l.label_tepi([(x + 45 + t - 7.5, Y(y + 30.6), "BESI PELAT MASUK\nKE DINDING"), (x + 54, Y(y + 25 + h / 2), "WATERSTOP PVC 20 CM\nDI TENGAH PELAT"), (x + 45 + t - 5.6, Y(y + 12), "BATANG TEGAK\nMENERUS")], (0, Y(y + 60), x + 52 + t, Y(y + 4)), "r", lebar=34)
        # 6 selongsong
        J(kc, rb, 6, "SELONGSONG PIPA DI DINDING", "SKALA 1 : 20, DILIHAT TEGAK LURUS DINDING"); x, y = 262, 118; KB(x, y, x + 55, y + 50); GP([(x, y), (x + 55, y)]); cx, cy, rr = x + 29, y + 20, 5.4
        for i in range(8):
            a = x + 2.5 + i * 7.2; a = cx - rr - 3 if cx - rr - 2 < a < cx else cx + rr + 3 if cx <= a < cx + rr + 2 else a; G([(a, y + 2.5), (a, y + 50)], 13, tb=.3)
        for i in range(7):
            a = y + 4 + i * 7.3; a = cy - rr - 3 if cy - rr - 2 < a < cy else cy + rr + 3 if cy <= a < cy + rr + 2 else a; G([(x, a), (x + 55, a)], 10, tb=.3)
        [G(q, 13, WE["Tepi lubang"], .6) for o in (-1, 1) for q in ([(cx + o * (rr + 1.6), y + 2.5), (cx + o * (rr + 1.6), cy + 22)], [(cx - 25, cy + o * (rr + 1.6)), (cx + 25, cy + o * (rr + 1.6))])]; l.lingkar(cx, Y(cy), rr, .25, WARNA_DASAR, PUTIH); l.teks(cx, Y(cy + .7), "SELONGSONG", 1.3, "tengah"); l.label_tepi([(cx + rr + 1.6, Y(cy + 16), "1D13 TIAP SISI,\nTIAP MUKA"), (x + 50, Y(y + 44), "BATANG LAIN\nDIGESER")], (0, Y(y + 50), x + 60, Y(y + 10)), "r", lebar=28); TX(258, 176, ["PIPA 6 INCI KE ATAS: PENGUAT 1D13 TIAP SISI DAN TIAP MUKA.", "PIPA 4 INCI KE BAWAH: BATANG DIGESER, TIDAK DIPOTONG."])
        # 7 sekat
        J(ka, rc, 7, "SEKAT SATU LAPIS KE DINDING", "SKALA 1 : 10, DILIHAT DARI ATAS"); x, y = 40, 214; ts = st["t_sekat"] / 10; m = y + 25; KB(x, y, x + t, y + 50); KB(x + t, m - ts / 2, x + t + 42, m + ts / 2); GP([(x, y), (x, y + 50)]); GP([(x + t, y), (x + t, m - ts / 2), (x + t + 42, m - ts / 2)]); GP([(x + t, y + 50), (x + t, m + ts / 2), (x + t + 42, m + ts / 2)]); [G([(x + o, y), (x + o, y + 50)], 10, tb=.7) for o in (6.3, t - 6.3)]; G([(x + 5, m), (x + t + 42, m)], 10, tb=.7); D([(x + t + 10 + i * 15, m + 1.1) for i in range(3)], 10, .55); D([(x + o, y + v) for v in (5, 20, 35, 47) for o in (5.2, t - 5.2)], 10, .55); UH(y - 3, x, x + t, f"{T:.0f}"); TX(x + t + 4, m - ts / 2 - 2, [f"SEKAT {ts:.0f} CM, SATU LAPIS DUA ARAH"]); TX(x + t + 4, m + ts / 2 + 5, ["MASUK DINDING 15 CM"]); TX(24, 270, ["TEPI BAWAH SEKAT GANTUNG: 2D13 DI UJUNG BAWAH."])
        # 8 kaki ayam
        J(kb, rc, 8, "KAKI AYAM", "SKALA 1 : 10"); x, y = 141, 222; GP([(x, y), (x + 92, y)]); GP([(x, y + h), (x + 92, y + h)]); G([(x, y + 5.6), (x + 92, y + 5.6)], 13, tb=.9); G([(x, y + h - 5.6), (x + 92, y + h - 5.6)], 13, tb=.9); D([(x + 6 + i * 15, y + 6.9) for i in range(6)], 13); D([(x + 6 + i * 12.5, y + h - 6.8) for i in range(7)], 10, .5); G([(x + 20, y + h - 7.6), (x + 35, y + h - 7.6), (x + 40, y + 8), (x + 55, y + 8), (x + 60, y + h - 7.6), (x + 75, y + h - 7.6)], 10, (110, 100, 130), .8); UV(x - 2, y, y + h, f"{td:.0f}"); TX(x, y + h + 8, ["D10, POTONG 900 MM (300 + 300 + 300), 1 BUAH TIAP m².", "BERDIRI DI ATAS JALA BAWAH, MENOPANG JALA ATAS.", "TIDAK DIHITUNG DI BAR BENDING SCHEDULE."])
        J(kc, rc, 9, "SELIMUT BETON DAN BAHAN", "TANPA SKALA"); y = l.tabel(258, Y(209), [("BAGIAN", 66, "kiri"), ("SELIMUT", 28, "tengah")], [["DINDING, DUA SISI", "50 MM"], ["PELAT DASAR, ATAS DAN BAWAH", "50 MM"], ["PELAT TUTUP DAN PELAT INJAK", "40 MM"]] + ([["TALANG 7 CM (WAJIB COATING KEDAP)", "± 31 MM"]] if any(q["kelas"] == "talang" for q in self.M.beton.values()) else []) + [["DUDUKAN ALAT", "DI TENGAH TEBAL"]], 1.7); y -= 6
        for t in (f"BETON fc' {st['fc']:g} MPa KEDAP AIR, FAKTOR AIR SEMEN MAKS 0,45.", f"BESI ULIR BjTS {st['fy']:g}, fy {st['fy']:g} MPa.", "TAHU BETON SEMUTU BETON BAK, TIDAK MEMAKAI KAYU.", "LANTAI KERJA 5 cm DI BAWAH SEMUA PELAT DASAR."): l.teks(258, y, t, 1.7); y -= 3.5

    # ---------------------------------------------------------------- dudukan
    def st_dudukan(self, l):
        P = [(n, q["tambahan"][0]) for n, q in self.M.beton.items() if q["kelas"] == "pad" and "tangga" not in n]; P.sort(key=lambda q: -(q[1][1] - q[1][0])); y = 24; kode = set(); ns = []; al = [(a["kode"], self.batas_benda(a["kode"] + " ")) for a in self.M.alat]; X2 = 246; yk = 24
        for i, (nm, a) in enumerate(P):
            lb = a[1] - a[0] >= a[3] - a[2]; w = (a[0], a[2], a[1], a[3]); n = self.muat(w, 172 if lb else 60, 60 if lb else 96, 25); x, y0 = (44, y) if lb else (X2 + 22, yk); s = 1 / n; f = V.Ke(s, x - a[0] * s, Y(y0) - a[3] * s); l.kotak_isi(*f(a[0], a[2]), *f(a[1], a[3]), .3, B2); L = self.M.luar; o = {}; ns.append(n)
            for b in self.S["batang"]:
                p = b["pts"]
                if b["elemen"] == "Dudukan alat" and a[0] < p[0][0] < a[1] and a[2] < p[0][1] < a[3]: g = [f(*q[:2]) for q in p]; l.garis(g, .3, warna(b), lapis="TULANGAN"); o.setdefault(b["kode"], []).append((g, b))
            for k, b in al:
                if b and a[0] - 5 <= b[0] and b[1] <= a[1] + 5 and a[2] - 5 <= b[2] and b[3] <= a[3] + 5: l.kotak_isi(*f(b[0], b[2]), *f(b[1], b[3]), "tipis", None, putus=[1.2, .7]); l.teks(*[f((b[0] + b[1]) / 2, 0)[0], f(0, (b[2] + b[3]) / 2)[1] - .7], k, 1.6, "tengah", latar=True)
            if lb and 0 < L[2] - a[3] < 60: l.kotak_isi(*f(a[0], L[2]), *f(a[1], L[2] + 200), 0, (214, 218, 220)); l.teks(f((a[0] + a[1]) / 2, 0)[0], f(0, L[2] + 130)[1], "DINDING BAK", 1.7, "tengah")
            if not lb and 0 < a[0] - L[1] < 60: l.kotak_isi(*f(L[1] - 180, a[2]), *f(L[1], a[3]), 0, (214, 218, 220))
            kode |= set(o); ye = y0 + (a[3] - a[2]) / n; xr = x + (a[1] - a[0]) / n; self.ukur(l, f, "x", [a[0], a[1]], ye + 5); self.ukur(l, f, "y", [a[2], a[3]], x - 6 if lb or not (0 < a[0] - L[1] < 60) else x - 12); lt = [(max(z[0][0], z[1][0]) - 3 if abs(z[0][0] - z[1][0]) > 1 else z[0][0], (z[0][1] + z[1][1]) / 2 + (0 if abs(z[0][0] - z[1][0]) > 1 else 6), f"{k}  D{b['d']}-{b['s']}") for k, q in o.items() for z, b in [q[-2 if abs(q[0][0][0][0] - q[0][0][1][0]) < 1 else len(q) // 2]]]; l.label_tepi(lt, (0, Y(ye), xr + 5, Y(y0)), "r", lebar=34); l.judul_gambar(18.9 if lb else X2, Y(ye + 14), f"DENAH TULANGAN {nm}", f"1 : {n}")
            if lb: y = ye + 32
            else: yk = ye + 34
        for i, (nm, a) in enumerate(P[:3]):
            if y > 215: break
            k = min(a[1] - a[0], a[3] - a[2]); h = a[5] - a[4]; n = 10 if k < 1700 else 20; x = 50; ns.append(n); s = 1 / n; f = V.Ke(s, x, Y(y) - a[5] * s); wd = 220; tn = unary_union([box(*f(-wd, a[4] - 250), *f(k + wd, 0))]).difference(box(*f(0, a[4] - 100), *f(k, 1e4))); l.bidang(tn, ISI["tanah"], 0); l.arsir(tn, "tanah"); l.garis([f(-wd, 0), f(0, 0)], "tanah", (178, 160, 132)); l.garis([f(k, 0), f(k + wd, 0)], "tanah", (178, 160, 132)); l.kotak_isi(*f(0, a[4] - 100), *f(k, a[4]), 0, ISI["sirtu"]); l.kotak_isi(*f(0, a[4]), *f(k, a[5]), .3, B2); m = (a[4] + a[5]) / 2; w = WB[(10, 200)]; l.garis([f(50, m), f(k - 50, m)], .8, w, lapis="TULANGAN"); [l.lingkar(*f(60 + j * 200, m + 11), .6, 0, w, w) for j in range(int((k - 120) / 200) + 1)]
            xr = f(k + wd, 0)[0] + 4; l.label_tepi([(*f(k * .6, m), f"D10-200 DUA ARAH, SATU LAPIS,\nTEBAL {h / 10:.0f} CM"), (*f(k * .8, a[4] - 50), "URUGAN SIRTU PADAT 10 CM")], (0, Y(y + (a[5] - a[4] + 250) / n), xr, Y(y - 4)), "r", lebar=46); self.ukur(l, f, "x", [0, k], y - 6, -2.5); self.ukur(l, f, "y", sorted({a[4], 0, a[5]}), 40); y += (h + 250) / n + 7; l.judul_gambar(18.9, Y(y), f"POTONGAN {nm}", f"1 : {n}"); y += 22
        kode = sorted(kode); yt = max(y - 4, yk) if yk > 200 else yk; yt = max(yk, 160); b = self.tabel_besi(l, X2 - 6, Y(yt), kode, 52, 70); b = self.legenda_besi(l, X2 - 6, b - 7, kode); l.sub(X2 - 6, b - 5, "CATATAN DUDUKAN"); l.daftar(X2 - 6, b - 10, ["TANAH DI BAWAH DUDUKAN DIURUG SIRTU DAN DIPADATKAN, DAYA DUKUNG IZIN MINIMAL 25 kPa.", "DUDUKAN TERPISAH DARI BAK SUPAYA GETARAN TIDAK MASUK KE DINDING. CELAH DIISI BAHAN LENTUR.", "LETAK DAN UKURAN ANGKUR MENGIKUTI LUBANG DUDUKAN ALAT DARI PABRIK, DIPASANG SETELAH ALAT DATANG.", "GARIS PUTUS-PUTUS = LETAK ALAT."], 112, 1.7); l.skala = ", ".join(f"1 : {n}" for n in dict.fromkeys(ns))

    # ---------------------------------------------------------------- bar bending schedule
    def st_bbs(self, l, i, m):
        l.skala = "-"; S = self.S["bbs"]; q = S[i * m:(i + 1) * m]; els = list(dict.fromkeys(AWAL.get(b["elemen"], b["elemen"].upper()) for b in q)); jd = ", ".join(els); h = 2.6 if lebar_teks(jd, 2.6) < 178 else 2.0; l.teks(17, Y(17), jd if lebar_teks(jd, h) < 180 else bungkus(jd, h, 180)[0], h); l.teks(248, Y(18), f"BERAT DI LEMBAR INI {_n(sum(b['berat'] for b in q))} KG", 1.8, "kanan"); K = [("KODE", 13, "tengah"), ("LETAK", 56, "kiri"), ("POSISI", 47, "kiri"), ("BESI", 15, "tengah"), ("BENTUK DAN UKURAN", 46, "tengah"), ("POTONG (M)", 15, "tengah"), ("TOTAL", 12, "tengah"), ("PANJANG (M)", 14, "kanan"), ("BERAT (KG)", 14, "kanan")]; R = []
        for b in q: a, p = self.letak(b["kode"]); R.append([b["kode"], a, p, f"D{b['d']}" + (f"-{b['jarak']}" if b["jarak"] else ""), "", _n(b["potong"] / 1000, 2), b["jumlah"], _n(b["total_m"]), _n(b["berat"])])
        t = 1.55; jr = 5.7; R = [[(bungkus(besar(str(v)), t, K[j][1] - 2.4) + [""])[0] if j in (1, 2) and len(bungkus(besar(str(v)), t, K[j][1] - 2.4)) > 1 and False else v for j, v in enumerate(r)] for r in R]; y0 = Y(22); y1 = l.tabel(16, y0, K, R, t, jr); H = [max(jr, max(len(bungkus(besar("" if v is None else v), t, k[1] - 2.2)) for v, k in zip(r, K)) * t * 1.5 + 1.5) for r in R]; yy = y1 + sum(H); x0 = 16 + 13 + 56 + 47 + 15
        for b, d in zip(q, H): self.sketsa(l, x0 + 23, yy - d / 2, b); yy -= d
        # rekap semua lembar
        x = 256; l.sub(x, Y(20), "REKAP BERAT BESI SEMUA LEMBAR"); D = sorted({b["d"] for b in S}, reverse=True); G = {}
        for b in S: G.setdefault(b["elemen"], {}); G[b["elemen"]][b["d"]] = G[b["elemen"]].get(b["d"], 0) + b["berat"]
        r = [[next(b["kode"] for b in S if b["elemen"] == e)[:2], AWAL.get(e, e.upper()), *[_n(v[d]) if d in v else "-" for d in D], _n(sum(v.values()))] for e, v in G.items()] + [["", "JUMLAH (KG)", *[_n(sum(b["berat"] for b in S if b["d"] == d)) for d in D], _n(self.S["kg"])]]; w = min(15, (100 - 10 - 38) / (len(D) + 1)); y = l.tabel(x, Y(23), [("KODE", 10, "tengah"), ("BAGIAN", 100 - 10 - w * (len(D) + 1), "kiri"), *[(f"D{d}", w, "kanan") for d in D], ("JUMLAH", w, "kanan")], r, 1.6) - 9
        l.sub(x, y, "ARTI BENTUK"); y -= 9
        for n, b in (("LURUS", dict(kaki=[1400], d=13)), ("KAIT 90° SATU UJUNG", dict(kaki=[300, 3110], d=13)), ("KAIT 90° DUA UJUNG", dict(kaki=[110, 2300, 110], d=13))): self.sketsa(l, x + 23, y, b); l.teks(x + 52, y - .8, n, 1.7); y -= 8
        l.daftar(x, y - 3, [f"TOTAL BESI {_n(self.S['kg'], 0)} KG, BELUM TERMASUK SISA POTONGAN, KAWAT IKAT, DAN KAKI AYAM.", "AS = SUMBU DI DENAH. LETAK TIAP KODE ADA DI LEMBAR PENULANGAN.", "KODE BATANG SAMA DENGAN TAB BAR BENDING SCHEDULE DI RAB."], 98, 1.7)

    def sketsa(self, l, x, y, b):
        """gambar kecil bentuk batang dengan ukuran tiap kaki"""
        k = b["kaki"]; w = WD.get(b["d"], (90, 90, 90)); L = 11; g = lambda *q: l.garis(list(q), .35, w, lapis="TULANGAN"); a = max(k) if len(k) < 3 else k[1]; l.teks(x, y - .3, f"{a:.0f}", 1.5, "tengah"); y -= 1.3
        if len(k) == 1: g((x - L, y), (x + L, y))
        elif len(k) == 2: g((x - L, y + 2.6), (x - L, y), (x + L, y)); l.teks(x - L - 1, y + .7, f"{min(k):.0f}", 1.5, "kanan")
        else: g((x - L, y + 2.6), (x - L, y), (x + L, y), (x + L, y + 2.6)); l.teks(x - L - 1, y + .7, f"{k[0]:.0f}", 1.5, "kanan"); l.teks(x + L + 1, y + .7, f"{k[-1]:.0f}", 1.5)
