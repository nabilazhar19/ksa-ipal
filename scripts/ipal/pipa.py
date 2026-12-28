"""Pipa jadi komponen nyata: potongan pipa, elbow, tee, reducer, valve, water mur, klem, dan selongsong tembus dinding.
Jalur cukup ditulis sebagai deret titik; sambungan dicari sendiri dari titik temunya. Ukuran fitting indikatif."""
import math
from .geo import tabung, putar, kotak, pindah, tambah, kurang, kali, titik, silang, panjang, satuan, jarak, di_dalam

UK = {34: ("1 inci", 25), 48: ("1-1/2 inci", 40), 60: ("2 inci", 50), 89: ("3 inci", 80), 114: ("4 inci", 100), 165: ("6 inci", 150), 216: ("8 inci", 200)}
BHN = {"pvc": "PVC AW", "galv": "galvanis medium"}
STOK = {"pvc": 4000, "galv": 6000}
FT = {"pvc": {34: (45, 25), 48: (66, 36), 60: (80, 44), 89: (112, 60), 114: (138, 72), 165: (196, 100), 216: (250, 125)}, "galv": {34: (38, 17), 48: (50, 20), 60: (58, 25), 89: (80, 32), 114: (98, 38), 165: (140, 45), 216: (180, 55)}}
LEN = {"valve": {34: 60, 48: 90, 60: 110, 89: 150, 114: 180, 165: 230, 216: 290}, "check": {34: 70, 48: 90, 60: 100, 89: 140, 114: 190, 165: 260, 216: 330}, "union": {34: 45, 48: 55, 60: 60, 89: 80, 114: 95}, "flens": {48: 24, 60: 24, 89: 30, 114: 40, 165: 44, 216: 48},
       "dop": {34: 35, 48: 40, 60: 45, 89: 60, 114: 70, 165: 90, 216: 110}, "meter": {48: 300, 60: 450, 89: 500, 114: 550, 165: 600}, "foot": {48: 120, 60: 130, 89: 160, 114: 190}, "gauge": {34: 30, 48: 40, 60: 40, 89: 50}, "sadel": {48: 50, 60: 50, 89: 60}, "camlock": {60: 60, 89: 60, 114: 60}}
NAMA = {"valve": "Ball valve", "check": "Check valve", "union": "Water mur", "flens": "Flens", "dop": "Dop", "meter": "Meter air", "foot": "Foot valve", "gauge": "Pressure gauge", "sadel": "Klem sadel diffuser", "camlock": "Camlock dan tutup"}
SELONGSONG = {34: 48, 48: 76, 60: 89, 89: 114, 114: 165, 165: 216, 216: 267}
JARAK_KLEM = {34: 1300, 48: 1200, 60: 1300, 89: 1500, 114: 1800, 165: 2000, 216: 2300}


def _w(od, b): return od * .055 + 2 if b == "galv" else od * .045 + 2
def _aksen(v):
    i = max(range(3), key=lambda k: abs(v[k])); r = [0, 0, 0]; r[i] = 1 if v[i] > 0 else -1; return r
def _tegak(v): return [0, -1, 0] if abs(v[2]) > .5 else [0, 0, 1]
def _basis(u):
    z = _tegak(_aksen(u)); d = titik(z, u); z = [z[k] - d * u[k] for k in range(3)]; return u, satuan(z)


class Jaringan:
    def __init__(self, model, padat, hindar=(), kulit=(), klem=True):
        self.m, self.padat, self.hindar = model, padat, hindar   # padat: [(tambahan, lubang), ...]
        self.kulit, self.padat_klem = list(kulit), list(padat) + list(kulit)      # kulit = dinding tangki pabrikan: ditembus lewat nosel, bukan selongsong
        self.nosel, self.pakai_klem = [], klem
        self.net, self.ruas, self.alat, self.ujung, self.log, self.selongsong, self.katup, self.catatan = [], [], [], [], [], [], [], []

    def pipa(self, nama, tag, warna, od, *jalur, bahan="pvc", dari="", ke=""):
        n = dict(nama=nama, tag=tag, warna=warna, od=od, b=bahan, len=0.0, dari=dari, ke=ke, jalur=[[list(map(float, t)) for t in j] for j in jalur]); self.net.append(n)
        for j in n["jalur"]:
            for a, c in zip(j, j[1:]):
                if jarak(a, c) < 1: continue
                self.ruas.append(dict(n=n, a=a, c=c))
        return n

    def it(self, jenis, x, y, z, up=None, kode=""): self.alat.append(dict(k=jenis, p=[float(x), float(y), float(z)], up=up, kode=kode, ok=False))
    def uj(self, jenis, x, y, z, up=None, kode=""): self.ujung.append(dict(k=jenis, p=[float(x), float(y), float(z)], up=up, kode=kode, ok=False))

    # ---- bentuk komponen
    def _def(self, nama, jenis, od, bahan, buat, **info):
        if nama not in self.m.definisi:
            bg = []; buat(bg)
            self.m.definisi[nama] = dict(bagian=bg, info=dict(jenis=jenis, ukuran=UK[od][0], DN=UK[od][1], bahan=bahan, **info))
        return nama

    def _psg(self, n, d, o, x, z, warna=None, kode=""):
        s = sum(x[i] * z[i] for i in range(3)); x = [x[i] - s * z[i] for i in range(3)]; L = sum(q * q for q in x) ** .5; x = [q / L for q in x]      # klem di pipa miring: sumbu tetap siku
        self.m.pasang.append(dict(definisi=d, o=[round(q, 2) for q in o], x=[round(q, 6) for q in x], z=[round(q, 6) for q in z], bahan=warna, grup=n["nama"], tag=n["tag"], kode=kode))

    def _lengan(self, e, od, b, arah, t, dl):
        w = _w(od, b); e.append((None, tabung([kali(arah, t - dl), kali(arah, t)], od + 4 * w)))
        if b == "galv": e.append((None, tabung([kali(arah, t - 9), kali(arah, t)], od + 6.5 * w)))

    def _elbow(self, od, b):
        t, dl = FT[b][od]
        def f(e):
            e.append((None, tabung([[t, 0, 0], [0, 0, 0], [0, t, 0]], od + 2 * _w(od, b), t * .9)))
            self._lengan(e, od, b, [1, 0, 0], t, dl); self._lengan(e, od, b, [0, 1, 0], t, dl)
        return self._def(f"Elbow 90 {BHN[b]} {UK[od][0]}", "Elbow 90", od, BHN[b], f)

    def _t_lurus(self, od, ob, b): return FT[b][od][0] - od / 2 + min(ob, od) / 2, FT[b][od][1]
    def _t_cabang(self, od, ob, b): q = FT[b][ob]; return od / 2 + q[0] - ob / 2, q[1]

    def _tee(self, o1, o2, ob, b):
        om = max(o1, o2); sama = o1 == o2 == ob; p = lambda q: UK[q][0].replace(" inci", "")
        def f(e):
            t, c = self._t_lurus(om, ob, b), self._t_cabang(om, ob, b); w = _w(om, b)
            e.append((None, tabung([[-t[0], 0, 0], [t[0], 0, 0]], om + 2 * w))); e.append((None, tabung([[0, 0, 0], [0, c[0], 0]], ob + 2 * _w(ob, b))))
            for d, o in (([1, 0, 0], o1), ([-1, 0, 0], o2)): self._lengan(e, om if o == om else om - 8, b, d, *t)
            self._lengan(e, ob, b, [0, 1, 0], *c)
        j = "Tee" if sama else "Tee reducing"
        return self._def(f"{j} {BHN[b]} " + (UK[om][0] if sama else f"{p(o1)} x {p(o2)} x {p(ob)} inci"), j, om, BHN[b], f, cabang=UK[ob][0])

    def _sambung(self, o1, o2, b1, b2):
        j = "Reducer" if o1 != o2 else "Soket transisi galvanis ke PVC" if b1 != b2 else "Soket"
        def f(e):
            k = 3 if o1 == o2 else 24; self._lengan(e, o1, b1, [1, 0, 0], FT[b1][o1][1] + k, FT[b1][o1][1]); self._lengan(e, o2, b2, [-1, 0, 0], FT[b2][o2][1] + k, FT[b2][o2][1])
            if o1 == o2: e.append((None, tabung([[-3, 0, 0], [3, 0, 0]], o1 + 1)))
            else:
                r1, r2 = o1 / 2 + 2 * _w(o1, b1), o2 / 2 + 2 * _w(o2, b2)
                m = putar(0, 0, [(r2, -24), (r2, -18), (r1, 18), (r1, 24)], 18); e.append((None, [pindah(q, [0, 0, 0], (0, 1, 0), (1, 0, 0)) for q in m]))
        nm = UK[o1][0] if o1 == o2 else UK[o1][0].replace(" inci", "") + " x " + UK[o2][0]
        return self._def(f"{j} " + (BHN[b1] + " " if b1 == b2 else "") + nm, j, o1, BHN[b1] if b1 == b2 else "PVC, drat dalam", f, cabang=UK[o2][0])

    def _alat(self, k, od, b):
        if od not in LEN[k]: raise SystemExit(f"Ukuran {k} OD {od} belum ada di tabel LEN (scripts/ipal/pipa.py).")
        l = LEN[k][od]; h = l / 2; pv = b == "pvc"
        bh = {"valve": "PVC" if pv else "Kuningan", "check": "PVC" if pv else "Kuningan", "union": BHN[b], "flens": "PVC" if pv else "Baja galvanis", "dop": BHN[b], "meter": "Kuningan, model meter PDAM, water mur", "foot": "Kuningan", "gauge": "Glycerine 2,5 inci", "sadel": "PVC", "camlock": "Aluminium"}[k]
        def f(e):
            cx = lambda x0, x1, d, m, n=14: e.append((m, tabung([[x0, 0, 0], [x1, 0, 0]], d, n=n)))
            cz = lambda z0, z1, d, m, n=12: e.append((m, tabung([[0, 0, z0], [0, 0, z1]], d, n=n)))
            bx = lambda *q: e.append((q[6], kotak(*q[:6])))
            if k == "valve":
                cx(-h * .55, h * .55, od * 1.42, "abu" if pv else "kuningan")
                for s in (-1, 1): cx(s * h * .5, s * h, od * (1.72 if pv else 1.5), "gelap" if pv else "kuningan", 10 if pv else 6)
                cz(0, od * .98, od * .4, "gelap"); bx(-od * .35, od * 1.45, -od * .17, od * .17, od * .98, od * .98 + 9, "merah")
            elif k == "check":
                m = "abu" if pv else "kuningan"; cx(-h * .6, h * .6, od * 1.5, m)
                for s in (-1, 1): cx(s * h * .55, s * h, od * 1.6, "gelap" if pv else m, 10)
                cz(0, od * .95, od * .95, m); cz(od * .95, od * 1.08, od * 1.1, m, 6)
            elif k == "union": cx(-h, h, od * 1.3, "abu" if pv else "galv", 8); cx(-h * .45, h * .45, od * 1.62, "gelap" if pv else "baja", 8)
            elif k == "flens":
                cx(-h, -1, od * 1.95, "baja", 20); cx(1, h, od * 1.95, "baja", 20)
                for i in range(4):
                    q = math.pi / 2 * (i + .5); y, z = od * .78 * math.cos(q), od * .78 * math.sin(q); e.append(("galv", tabung([[-h - 9, y, z], [h + 9, y, z]], 14, n=6)))
            elif k == "foot": cx(-h, 0, od * 1.4, "kuningan", 18); cx(0, h, od * 1.25, "galv", 18)
            elif k == "dop": cx(-h, h, od * 1.2, None); cx(-h, -h + 8, od * 1.28, None)
            elif k == "meter":
                cx(-h * .7, h * .7, od * 1.15, "kuningan", 18)
                for q in (-1, 1): cx(q * h * .66, q * h * .9, od * 1.6, "kuningan", 6); cx(q * h * .9, q * h, od * 1.2, None)
                cz(-od * .62, od * .75, od * 2.0, "kuningan", 22); cz(od * .75, od * 1.15, od * 1.85, "biru", 22); cz(od * 1.15, od * 1.2, od * 1.55, "putih", 22)
            elif k == "gauge":
                cx(-h, h, od * 1.22, None); cz(0, od / 2 + 75, 16, "kuningan", 8); z = od / 2 + 105; e.append(("gelap", tabung([[0, -16, z], [0, 16, z]], 66, n=18))); e.append(("putih", tabung([[0, -18, z], [0, -16, z]], 56, n=18)))
            elif k == "sadel": cx(-h, h, od * 1.2, None); cz(0, od / 2 + 6, 34, None)
            elif k == "camlock":
                cx(-h, 0, od * 1.25, "baja"); cx(0, h, od * 1.4, "abu")
                for s in (-1, 1): y = sorted((s * od * .68, s * od * .8)); bx(-8, h, y[0], y[1], -10, 10, "baja")
        return self._def(f"{NAMA[k]} {UK[od][0]}" + (" " + bh if k in ("valve", "check", "union", "flens", "dop") else ""), NAMA[k], od, bh, f, panjang_mm=l)

    def _batang(self, n, a, u, l0, l1, ta, tb):
        od, b = n["od"], n["b"]; l = l1 - l0
        if l < 3: return
        n["len"] += l; k = math.ceil(l / STOK[b]); s = l / k
        for i in range(k):
            pot = s + (ta if i == 0 else FT[b][od][1]) + (tb if i == k - 1 else FT[b][od][1])
            d = self._def(f"Pipa {BHN[b]} {UK[od][0]} L={round(s)}", "Pipa", od, BHN[b], lambda e: e.append((None, tabung([[0, 0, 0], [s, 0, 0]], od, n=18))), tampak_mm=round(s), potong_mm=round(pot))
            o = tambah(a, kali(u, l0 + i * s)); self._psg(n, d, o, *_basis(u), n["warna"]); n.setdefault("potong", []).append(pot)
            if i > 0: self._psg(n, self._sambung(od, od, b, b), o, *_basis(u), n["warna"] + "_f")
            self.pot.append(dict(n=n, a=o, u=u, l=s))

    def _isi(self, p): return any(di_dalam(p, a, s) for a, s in self.padat)
    def _dekat(self, daftar, a, c, r=1000):
        """hanya kotak yang bisa menyentuh jalur a-c (jarak r), supaya pencarian cepat di model besar"""
        lo = [min(a[i], c[i]) - r for i in range(3)]; hi = [max(a[i], c[i]) + r for i in range(3)]; k = lambda b: b[0] < hi[0] and b[1] > lo[0] and b[2] < hi[1] and b[3] > lo[1] and b[4] < hi[2] and b[5] > lo[2]
        o = [([b for b in t if k(b)], [b for b in l if k(b)]) for t, l in daftar]; return [q for q in o if q[0]]
    def _pegang(self, p): return any(di_dalam(p, a, s) for a, s in self.padat_klem)
    def _tanah(self, p): return p[2] < 0 and not self.m.di_tapak(p[0], p[1])

    def pasang(self):
        self.pot = []; ujg = [q for r in self.ruas for q in (r["a"], r["c"])]; sisi = []
        for r in self.ruas:
            l = jarak(r["a"], r["c"]); u = kali(kurang(r["c"], r["a"]), 1 / l); t = set()
            for p in ujg:
                w = kurang(p, r["a"]); s = titik(w, u)
                if 1 < s < l - 1 and panjang(kurang(w, kali(u, s))) < 1.5: t.add(round(s, 1))
            tt = [0, *sorted(t), l]
            for s0, s1 in zip(tt, tt[1:]): sisi.append(dict(n=r["n"], a=tambah(r["a"], kali(u, s0)), c=tambah(r["a"], kali(u, s1)), u=u, l=s1 - s0, ta=0.0, tb=0.0, da=0, db=0))
        simpul = {}
        for s in sisi:
            simpul.setdefault(tuple(round(q / 2) for q in s["a"]), []).append((s, "a", s["u"])); simpul.setdefault(tuple(round(q / 2) for q in s["c"]), []).append((s, "c", kali(s["u"], -1)))
        def amb(q, t, dl): q[0]["t" + ("a" if q[1] == "a" else "b")] = t; q[0]["d" + ("a" if q[1] == "a" else "b")] = dl
        OD = lambda q: q[0]["n"]["od"]; BB = lambda q: q[0]["n"]["b"]
        for qs in simpul.values():
            p = qs[0][0][qs[0][1]]; nt = max((q[0]["n"] for q in qs), key=lambda n: n["od"]); b = nt["b"]; wf = nt["warna"] + "_f"; ar = [_aksen(q[2]) for q in qs]; di = [round(v) for v in p]
            if len(qs) == 1:
                e = next((x for x in self.ujung if jarak(x["p"], p) < 3), None)
                if not e: continue
                d = self._alat(e["k"], OD(qs[0]), b); l = LEN[e["k"]][OD(qs[0])]; amb(qs[0], l, 0); e["ok"] = True; u = qs[0][2]
                self._psg(nt, d, tambah(p, kali(u, l / 2)), kali(u, -1) if e["k"] == "camlock" else u, e["up"] or _tegak(ar[0]), wf if e["k"] == "dop" else None, e["kode"])
            elif len(qs) == 2:
                if titik(*ar) < -.9:
                    x, y = sorted(qs, key=lambda q: (-OD(q), 0 if BB(q) == "galv" else 1)); a0 = _aksen(x[2])
                    self._psg(nt, self._sambung(OD(x), OD(y), BB(x), BB(y)), p, a0, _tegak(a0), wf)
                    for s, t in ((x, y), (y, x)): amb(s, FT[BB(s)][OD(s)][1] + (3 if OD(s) == OD(t) else 24), FT[BB(s)][OD(s)][1])
                elif abs(titik(*ar)) < .1:
                    if OD(qs[0]) != OD(qs[1]): self.log.append(f"elbow beda ukuran di {di}")
                    self._psg(nt, self._elbow(nt["od"], b), p, ar[0], silang(ar[0], ar[1]), wf)
                    for q in qs: amb(q, *FT[b][nt["od"]])
                else: self.log.append(f"sudut pipa tidak wajar di {di}")
            elif len(qs) == 3:
                ij = next(((i, j) for i, j in ((0, 1), (0, 2), (1, 2)) if titik(ar[i], ar[j]) < -.9), None)
                if not ij: self.log.append(f"cabang tiga arah tanpa jalur lurus di {di}"); continue
                i, j = ij; k = 3 - i - j
                if OD(qs[j]) > OD(qs[i]): i, j = j, i
                om, ob, bb = OD(qs[i]), OD(qs[k]), BB(qs[i]); self._psg(nt, self._tee(om, OD(qs[j]), ob, bb), p, ar[i], silang(ar[i], ar[k]), wf)
                for q in (i, j): amb(qs[q], *self._t_lurus(om, ob, bb))
                amb(qs[k], *self._t_cabang(om, ob, bb))
            else: self.log.append(f"simpul {len(qs)} arah di {di}")
        for s in sisi:
            n = s["n"]; di = f"{n['nama']} {[round(q) for q in s['a']]} ke {[round(q) for q in s['c']]}"
            if s["ta"] + s["tb"] > s["l"] + 1: self.log.append(f"ruas terlalu pendek untuk fitting, kurang {s['ta'] + s['tb'] - s['l']:.0f} mm: {di}")
            al = []
            for a in self.alat:
                w = kurang(a["p"], s["a"]); t = titik(w, s["u"])
                if a["ok"] or t < 0 or t > s["l"] or panjang(kurang(w, kali(s["u"], t))) > 3: continue
                a["ok"] = True; al.append((t, a, LEN[a["k"]][n["od"]] if n["od"] in LEN[a["k"]] else 0))
            c0, d0 = s["ta"], s["da"]
            for t, a, l in sorted(al, key=lambda q: q[0]):
                d = self._alat(a["k"], n["od"], n["b"])
                if t - l / 2 < c0 - 1: self.log.append(f"{NAMA[a['k']]} {a['kode']} bertumpuk {c0 - t + l / 2:.0f} mm: {di}")
                self._batang(n, s["a"], s["u"], c0, t - l / 2, d0, l / 4); c0, d0 = t + l / 2, l / 4; ax = _aksen(s["u"])
                self._psg(n, d, tambah(s["a"], kali(s["u"], t)), ax, a["up"] or _tegak(ax), n["warna"] + "_f" if a["k"] in ("gauge", "sadel") else None, a["kode"])
            if al and c0 > s["l"] - s["tb"] + 1: self.log.append(f"alat terakhir bertumpuk: {di}")
            self._batang(n, s["a"], s["u"], c0, s["l"] - s["tb"], d0, s["db"])
        for a in self.alat + self.ujung:
            if not a["ok"]: self.log.append(f"{NAMA[a['k']]} {a['kode']} tidak ada di jalur pipa: {a['p']}")
            elif a["kode"]: self.katup.append(dict(kode=a["kode"], jenis=a["k"], p=a["p"]))
        for s in sisi: self._tembus(s)
        if self.pakai_klem: self._klem(sisi)
        return self.log

    def _tembus(self, s):
        od, n = s["n"]["od"], s["n"]; padat = self._dekat(self.padat, s["a"], s["c"], 50); f = lambda t: tambah(s["a"], kali(s["u"], t)); t, m0, iv = 5.0, None, []
        while t < s["l"]:
            q = f(t); d = any(di_dalam(q, a, l) for a, l in padat)
            if d and m0 is None: m0 = t
            if not d and m0 is not None: iv.append((m0, t)); m0 = None
            t += 10
        if m0 is not None: self.log.append(f"ujung pipa di dalam beton: {n['nama']} {[round(q) for q in s['c']]}")
        for tb, lb in self.kulit:      # tiap kali jalur pipa keluar atau masuk tangki = satu nosel, rapat dari pabrik
            lama = None; t = 2.0
            while t < s["l"]:
                k = di_dalam(f(t), tb, ()); k2 = k if lama is None else lama
                if k != k2: self.nosel.append(dict(pipa=n["nama"], od=od, p=[round(q, 1) for q in f(t)])); ax = _aksen(s["u"]); d = self._def(f"Nosel tangki {UK[od][0]}", "Nosel tangki", od, "pabrik tangki", lambda e: e.append(("gelap", tabung([[-20, 0, 0], [20, 0, 0]], od * 1.5, n=18)))); self._psg(n, d, f(t), ax, _tegak(ax))
                lama = k; t += 4
        for a, b in iv:
            l = b - a
            if l > 400: self.log.append(f"pipa tertanam {l:.0f} mm di beton: {n['nama']} {[round(q) for q in f(a)]}"); continue
            l = min((120, 150, 200, 250, 300), key=lambda q: abs(q - l)); sv = SELONGSONG[od]; ax = _aksen(s["u"]); o = f((a + b) / 2 - 5)
            d = self._def(f"Selongsong {UK[od][0]} tebal beton {l}", "Selongsong", od, "Baja galvanis dan pelat penahan air", lambda e: e.extend([("galv", tabung([[-l / 2 - 12, 0, 0], [l / 2 + 12, 0, 0]], sv, n=18)), ("galv", tabung([[-3, 0, 0], [3, 0, 0]], sv + 80, n=18))]), tebal_beton_mm=l)
            self.selongsong.append(dict(pipa=n["nama"], sumbu=next(i for i in range(3) if ax[i]), p=[round(q, 1) for q in o], tebal=l, od=sv)); self._psg(n, d, o, ax, _tegak(ax))

    def _klem(self, sisi):
        for s in sisi:
            if s["l"] < 450: continue
            semua, klem = self.padat, self.padat_klem; self.padat, self.padat_klem = self._dekat(semua, s["a"], s["c"]), self._dekat(klem, s["a"], s["c"])
            try: self._klem_ruas(s)
            finally: self.padat, self.padat_klem = semua, klem

    def _klem_ruas(self, s):
        n, od = s["n"], s["n"]["od"]; hp = 28 if od < 40 else 40; u = _aksen(s["u"]); k = max(1, math.ceil(s["l"] / JARAK_KLEM[od]))
        dr = [d for d in ([1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, -1], [0, 0, 1]) if titik(d, u) == 0]
        ps = []
        for q in self.pot:
            if q["n"] is not n or titik(q["u"], s["u"]) < .99: continue
            w = kurang(q["a"], s["a"]); t = titik(w, s["u"])
            if -1 < t < s["l"] + 1 and panjang(kurang(w, kali(s["u"], t))) < 2: ps.append((t, t + q["l"]))
        for i in range(k):
            m, r, best = s["l"] * (i + .5) / k, s["l"] * .5 / k, None
            for g0 in sorted((j * 40.0 for j in range(-int(r / 40), int(r / 40) + 1)), key=abs):
                if best and abs(g0) * .5 > best[0]: break
                t = m + g0
                if not any(a + 28 < t < b - 28 for a, b in ps): continue
                p = tambah(s["a"], kali(s["u"], t))
                if p[2] < -150 and not self.m.di_tapak(p[0], p[1]): continue      # pipa tertanam di luar bak tidak butuh klem
                if self._isi(p) or any(h[0] < p[0] < h[1] and h[2] < p[1] < h[3] for h in self.hindar): continue
                for d in dr:
                    lim = 900 if d[2] == -1 else 340; g = math.ceil(od / 2)
                    while g < lim and not (self._pegang(tambah(p, kali(d, g))) or self._tanah(tambah(p, kali(d, g)))): g += 5
                    if g >= lim: continue
                    q = tambah(p, kali(d, g + 5)); sisi2 = [e for e in dr if titik(e, d) == 0]
                    if not all(self._pegang(w) or self._tanah(w) for w in (tambah(q, kali(e, hp)) for e in sisi2)): continue
                    sc = g * (.6 if d[2] == -1 else 1) + abs(g0) * .5
                    if not best or sc < best[0]: best = (sc, p, g, d)
            if not best: self.catatan.append(f"perlu penyangga tambahan: {n['nama']} sekitar {[round(q) for q in tambah(s['a'], kali(s['u'], m))]}"); continue
            _, p, g, d = best; kaki = d[2] == -1
            def f(e):
                e.append(("galv", tabung([[-15, 0, 0], [15, 0, 0]], od + 10, n=18)))
                if g > od / 2 + 12: e.append(("galv", kotak(-20, 20, -20, 20, -g, -od / 2 - 4)))
                e.append(("galv", kotak(-50, 50, -max(hp, 28) - 10 * (hp >= 40), max(hp, 28) + 10 * (hp >= 40), -g, -g + 6)))
            nm = self._def(f"Klem {UK[od][0]} {'kaki' if kaki else 'dinding'} jarak {g}", "Klem dengan kaki" if kaki else "Klem dinding", od, "Baja galvanis", f, jarak_mm=g)
            self._psg(n, nm, p, s["u"], kali(d, -1))


def rekap(model):
    """jumlah dan panjang potong tiap jenis komponen, bahan BQ dan daftar pipa"""
    r = {}
    for q in model.pasang:
        i = model.definisi[q["definisi"]]["info"]
        if i.get("jenis") is None: continue
        if i["jenis"] == "Pipa": k = ("Pipa", i["bahan"], i["ukuran"])
        elif i["jenis"].startswith("Klem d"): k = ("Klem", "Baja galvanis", i["ukuran"])
        else: k = (i["jenis"], i["bahan"], i["ukuran"] + (" x " + i["cabang"] if i.get("cabang") not in (None, i["ukuran"]) else ""))
        c = r.setdefault(k, [0, 0.0]); c[0] += 1; c[1] += i.get("potong_mm", 0) / 1000
    return [dict(jenis=k[0], bahan=k[1], ukuran=k[2], jumlah=v[0], panjang_m=round(v[1], 2)) for k, v in sorted(r.items())]
