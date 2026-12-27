"""Set gambar kerja A3 dari model data. Daftar lembar disusun otomatis dari bak, alat, dan pipa yang ada, jadi susunan apa pun
mendapat denah, tampak, potongan, detail, struktur, pipa, dan listrik yang lengkap."""
import datetime, math, os, tempfile
import numpy as np
from shapely.geometry import box, Point, Polygon
from shapely.ops import unary_union
from shapely import affinity
from . import pandang as V, pid
from .kanvas import Lembar, WARNA_DASAR, HUBUNG, LEMBUT, TEPI, ISI, HURUF, kop, tulis_pdf, tulis_json, bungkus, pucat
from ..pipa import rekap

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
AREA = (20.0, 34.0, 360.0, 284.0)
_n = lambda v, k=1: f"{v:,.{k}f}".replace(",", "x").replace(".", ",").replace("x", ".")
_lv = lambda z: ("±" if abs(z) < .5 else "+" if z > 0 else "-") + f"{abs(z) / 1000:.3f}".replace(".", ",")
LEWATI = ("Selang", "Penyangga", "Topi", "Balok latei", "Rangka tube")
SINGKAT = {"Kerucut sedimentasi, rolag bata 11 cm di atas sirtu-semen": "Kerucut: rolag bata 11 cm, plester kedap, di atas sirtu-semen", "Tube settler PVC 60 derajat": "Tube settler PVC 60°", "Air": ""}


def garis_as(M):
    """as dinding: dari susunan bawaan, atau dikumpulkan dari dinding bak untuk susunan bebas"""
    if M.garis: return M.garis
    def kumpul(q):
        o = []
        for v in sorted(q):
            if not o or v - o[-1] > 250: o.append(v)
        return o
    x = kumpul([v for s in M.sel for v in (s["x0"] - s["t"] / 2, s["x1"] + s["t"] / 2)]); y = kumpul([v for s in M.sel for v in (s["y0"] - s["t"] / 2, s["y1"] + s["t"] / 2)])
    return dict(x=[(str(i + 1), v) for i, v in enumerate(x)], y=[(chr(65 + i) if i < 26 else f"A{i - 25}", v) for i, v in enumerate(y)])


def garis_potong(M, p):
    """bidang potong yang melewati semua bak, menghindari sekat dan dinding"""
    o = []
    for ax, a0, a1 in ((1, "y0", "y1"), (0, "x0", "x1")):
        sisa = list(M.sel); n = []; halang = [(q["tambahan"][0][2 * ax] - 60, q["tambahan"][0][2 * ax + 1] + 60) for q in M.beton.values() if q["kelas"] in ("sekat", "talang") and q["tambahan"][0][2 * ax + 1] - q["tambahan"][0][2 * ax] < 700]
        while sisa:
            s = max(sisa, key=lambda s: (s["x1"] - s["x0"]) * (s["y1"] - s["y0"])); L = s[a1] - s[a0]; best = None
            for f in (.35, .4, .3, .45, .25, .55, .6, .65, .7, .2, .5):
                v = s[a0] + L * f
                if any(a < v < b for a, b in halang): continue
                k = sum(1 for q in sisa if q[a0] < v < q[a1])
                if best is None or k > best[0]: best = (k, v)
            v = best[1] if best else s[a0] + L * .5; n.append(v); sisa = [q for q in sisa if not q[a0] < v < q[a1]]
        if ax == 0:      # potongan melintang tambahan lewat ruang yang dibatasi sekat
            for s in M.sel:
                sk = sorted([q["tambahan"][0] for q in M.beton.values() if q["kelas"] == "sekat" and q["tambahan"][0][1] - q["tambahan"][0][0] < 300 and s["x0"] < q["tambahan"][0][0] < s["x1"] and q["tambahan"][0][2] < s["y1"] and q["tambahan"][0][3] > s["y0"]], key=lambda q: q[0]); t = [s["x0"]] + [v for q in sk for v in (q[0], q[1])] + [s["x1"]]
                for u, v in zip(t[::2], t[1::2]):
                    if v - u > 350 and not any(u < c < v for c in n) and len(n) < 6: n.append((u + v) / 2)
        o += [(ax, v) for v in sorted(n)]
    for q in p["gambar"].get("potongan", []): o.append((0 if q["sumbu"] == "x" else 1, q["posisi"]))
    return [(chr(65 + i), ax, v) for i, (ax, v) in enumerate(o)]


class Set:
    def __init__(self, p, h, M, S, judul, png=None):
        self.p, self.h, self.M, self.S, self.judul, self.png = p, h, M, S, judul, png; self.g = garis_as(M); self.pot = garis_potong(M, p); self.cache = {}; self.no_det = 0
        self.zmin = min(s["dasar"] - s["td"] for s in M.sel) - 50; self.zmax = max(s["atas"] for s in M.sel); self.L = M.luar

    # ---- alat gambar
    def lihat(self, *a, **k):
        key = repr((a, sorted(k.items())))
        if key not in self.cache: self.cache[key] = V.lihat(self.M, *a, **k)
        return self.cache[key]

    def batas(self, r, tambah=()):
        b = [q[0].bounds for q in r["belakang"] + r["potong"]] + list(tambah); return (min(q[0] for q in b), min(q[1] for q in b), max(q[2] for q in b), max(q[3] for q in b))

    def label(self, r, ke, lebih=(), maks=18, tanpa=(), pipa=False, hanya=None):
        """satu label tiap jenis benda yang kelihatan, di titik tengah bagian terbesarnya"""
        b = {}
        for g, bh, tg, nm in r["potong"] + r["belakang"]:
            if tg in ("dasar", "dinding", "tutup", "vent") and not nm.startswith(("Sekat", "Talang", "Bibir", "Pelat injak")) or any(nm.startswith(q) for q in LEWATI): continue
            if nm.startswith("#"):
                if "Diffuser" not in nm: continue
                nm = "Diffuser 9 inci EPDM"
            if nm.startswith("@"):
                if not pipa: continue
                nm = nm[1:]
            if tg in tanpa or (hanya and tg not in hanya): continue
            nm = SINGKAT.get(nm, nm)
            if not nm: continue
            q = max(V._poli(g), key=lambda q: q.area)
            if q.buffer(-.45 / ke.s).is_empty: continue
            if nm not in b or q.area > b[nm].area: b[nm] = q
        o = sorted(b.items(), key=lambda q: -q[1].area)[:maks]; self.bentuk = {n: affinity.affine_transform(q, [ke.s, 0, 0, ke.s, ke.dx, ke.dy]) for n, q in o}
        return [(*ke(q.representative_point().x, q.representative_point().y), n) for n, q in o] + list(lebih)

    def panel(self, l, area, arah, potong, no, nama, maks=None, cat=None, jt=None, tepi=(0, 0, 0, 0), tanah=False, **k):
        """gambar satu pandangan di dalam area; tepi = ruang kosong (kiri, bawah, kanan, atas) untuk ukuran dan label"""
        r = self.lihat(arah, potong, **k); b = self.batas(r); a = (area[0] + tepi[0], area[1] + tepi[1], area[2] - tepi[2], area[3] - tepi[3]); ke, n = V.pas(b, a, maks); antara = None
        if potong is not None and arah != "denah" and "kotak" not in k and tanah: antara = lambda: self.tanah(l, ke, arah, potong, b)
        V.gambar(l, r, ke, antara=antara); x, y = jt or (area[0], area[1] - 5); l.judul_gambar(x, y, no, nama, f"1:{n}" if n else ""); l.n = n
        if not l.skala: l.skala = f"1:{n}"
        elif f"1:{n}" not in l.skala: l.skala += f", 1:{n}"
        return r, ke, b, n

    def _uv(self, arah, s):   # batas sel di pandangan
        u = np.array(V.ARAH[arah][0], float); q = [np.array([a, b, 0]) @ u for a in (s["x0"], s["x1"]) for b in (s["y0"], s["y1"])]; return min(q), max(q)

    def kena(self, arah, c):
        i = 1 if arah in ("selatan", "utara") else 0; k = ("x0", "x1") if i == 0 else ("y0", "y1"); return [s for s in self.M.sel if s[k[0]] < c < s[k[1]]]

    def tanah(self, l, ke, arah, c, b):
        i = 1 if arah in ("selatan", "utara") else 0; k = ("x0", "x1") if i == 0 else ("y0", "y1"); s = [q for q in self.M.sel if q[k[0]] - q["t"] <= c <= q[k[1]] + q["t"]]; kt = []
        for q in s: u0, u1 = self._uv(arah, q); kt.append(box(u0 - q["t"], q["dasar"] - q["td"] - 50, u1 + q["t"], q["atas"]))
        g = box(b[0] - 300, b[1] - 300, b[2] + 300, 0).difference(unary_union(kt)); g = affinity.affine_transform(g, [ke.s, 0, 0, ke.s, ke.dx, ke.dy]); l.bidang(g, ISI["tanah"], 0); l.arsir(g, "tanah")
        y = ke(0, 0)[1]; t = g.intersection(box(-1e3, y - .05, 1e4, y + 1))
        for q in V._poli(t): x0, _, x1, _ = q.bounds; l.garis([(x0, y), (x1, y)], "tanah", (120, 104, 80)) if x1 - x0 > .3 else None

    def air(self, l, ke, arah, c, hanya=None):
        for s in ([hanya] if hanya else self.kena(arah, c)):
            u0, u1 = self._uv(arah, s); x0, y = ke(u0, s["air"] if s["air"] is not None else 0); x1, _ = ke(u1, 0); xb, yb = ke((u0 + u1) / 2, s["atas"]); nm = s["nama"].upper()
            if s["air"] is not None: l.garis([(x0, y), (x1, y)], .18, (90, 150, 190), [1.6, .7], "NOTASI"); q = x0 + min(4, (x1 - x0) * .2); l.garis([(q, y), (q + .9, y + 1.4), (q - .9, y + 1.4)], "tipis", (90, 150, 190), tutup=True, isi=(255, 255, 255), lapis="NOTASI")
            t = bungkus(nm, HURUF["label"], max(12, x1 - x0 - 1), True)
            from .kanvas import lebar_teks
            for i, w in enumerate(t): z = lebar_teks(w, HURUF["label"], True) / 2 + .7; l.garis([(xb - z, y - 4.3 - i * 2.9), (xb + z, y - 4.3 - i * 2.9), (xb + z, y - 1.4 - i * 2.9), (xb - z, y - 1.4 - i * 2.9)], 0, isi=(255, 255, 255), tutup=True, lapis="TEKS"); l.teks(xb, y - 3.6 - i * 2.9, w, "label", "tengah", True)

    def ukur_denah(self, l, ke, b, kanan=False, bawah=True, rinci=True):
        """as, rantai ukuran as, dan rantai muka dinding di atas dan kiri"""
        xs = [v for _, v in self.g["x"]]; ys = [v for _, v in self.g["y"]]; yt = ke(0, b[3])[1]; xl = ke(b[0], 0)[0]
        if rinci:
            f = sorted({round(v) for s in self.M.sel for v in (s["x0"] - s["t"], s["x0"], s["x1"], s["x1"] + s["t"])}); l.rantai([ke(v, 0)[0] for v in f], yt, yt + 5.5, "x", f)
            f = sorted({round(v) for s in self.M.sel for v in (s["y0"] - s["t"], s["y0"], s["y1"], s["y1"] + s["t"])}); l.rantai([ke(0, v)[1] for v in f], xl, xl - 5.5, "y", f)
        k = 12.5 if rinci else 6; l.rantai([ke(v, 0)[0] for v in xs], yt + (6 if rinci else 0), yt + k, "x", xs); l.rantai([ke(0, v)[1] for v in ys], xl - (6 if rinci else 0), xl - k, "y", ys)
        for n, v in self.g["x"]: x = ke(v, 0)[0]; l.garis([(x, ke(0, self.L[2] - 200)[1]), (x, yt + k + 4)], "tipis", LEMBUT, [3, .8, .6, .8], "AS"); l.sumbu(x, yt + k + 7, n)
        for n, v in self.g["y"]: y = ke(0, v)[1]; l.garis([(xl - k - 4, y), (ke(self.L[1] + 200, 0)[0], y)], "tipis", LEMBUT, [3, .8, .6, .8], "AS"); l.sumbu(xl - k - 7, y, n)

    def ukur_tegak(self, l, ke, b, arah, c=None, level=True):
        """rantai mendatar di bawah, rantai tegak di kiri, dan elevasi di kanan"""
        ss = self.kena(arah, c) if c is not None else self.M.sel; f = sorted({round(v) for s in ss for u in [self._uv(arah, s)] for v in (u[0] - s["t"], u[0], u[1], u[1] + s["t"])}); yb = ke(0, b[1])[1]; yb -= 300 * ke.s; l.rantai([ke(v, 0)[0] for v in f], yb, yb - 5.5, "x", f)
        g = self.g["x" if arah in ("selatan", "utara") else "y"]; u = np.array(V.ARAH[arah][0], float); i = 0 if arah in ("selatan", "utara") else 1; g = sorted([(n, v * u[i]) for n, v in g], key=lambda q: q[1]); g = [q for q in g if f[0] - 300 <= q[1] <= f[-1] + 300]
        if len(g) > 1: l.rantai([ke(v, 0)[0] for _, v in g], yb - 6, yb - 12, "x", [v for _, v in g])
        for n, v in g: x = ke(v, 0)[0]; l.garis([(x, yb), (x, yb - 16)], "tipis", LEMBUT, [3, .8, .6, .8], "AS"); l.sumbu(x, yb - 19, n)
        z = sorted({s["dasar"] - s["td"] for s in ss} | {s["dasar"] for s in ss} | {s["atas"] for s in ss} | {0}); xl = ke(f[0], 0)[0] - 2; bersih = [z[0]]
        for q in z[1:]:
            if q - bersih[-1] > 60: bersih.append(q)
        xk = ke(b[0] - 300, 0)[0]; l.rantai([ke(0, q)[1] for q in bersih], xk + 1, xk - 4, "y", bersih)
        if level:
            xr = ke(b[2] + 300, 0)[0] + 1; lv = {}
            for s in ss:
                lv.setdefault(s["atas"], "atas " + s["nama"].lower()); lv.setdefault(s["dasar"], "dasar " + s["nama"].lower())
                if s["air"] is not None: lv.setdefault(s["air"], "air " + s["nama"].lower())
            lv[0] = "muka tanah"; ys = []
            for q, t in sorted(lv.items(), reverse=True):
                y = ke(0, q)[1]
                if ys and ys[-1] - y < 3.4: continue
                ys.append(y); l.level(xr + 1.5, y, q, True, t)

    # ---- lembar
    def daftar(self):
        """[(nomor, judul, fungsi)]"""
        d = []; A = lambda n, j, f: d.append((n, j, f)); M = self.M
        A("AR-0101", "Sampul dan daftar gambar", self.sampul); A("AR-0102", "Catatan umum dan data desain", self.catatan); A("AR-0103", "Rencana tapak", self.tapak)
        A("AR-0201", "Denah atas", lambda l: self.denah(l, None, "Denah atas")); z = self.tingkat()
        for i, (v, n) in enumerate(z): A(f"AR-02{i + 2:02d}", f"Denah potong {n}", lambda l, v=v, n=n: self.denah(l, v, f"Denah potong elevasi {n}"))
        A("AR-0301", "Tampak selatan dan utara", lambda l: self.tampak(l, ("selatan", "utara"))); A("AR-0302", "Tampak timur dan barat", lambda l: self.tampak(l, ("timur", "barat")))
        pj = [q for q in self.pot if q[1] == 1]; ln = [q for q in self.pot if q[1] == 0]; k = 1
        for q in pj: A(f"AR-04{k:02d}", f"Potongan {q[0]}", lambda l, q=q: self.potongan(l, [q])); k += 1
        for i in range(0, len(ln), 2): t = ln[i:i + 2]; A(f"AR-04{k:02d}", "Potongan " + " dan ".join(q[0] for q in t), lambda l, t=t: self.potongan(l, t)); k += 1
        db = self.detail_bak()
        for i, t in enumerate(db): A(f"AR-05{i + 1:02d}", "Detail bak " + t["nama"].lower(), lambda l, t=t: self.bak(l, t))
        for i, (j, kt) in enumerate(self.detail_alat()): A(f"AR-05{len(db) + i + 1:02d}", j, lambda l, j=j, kt=kt: self.detail(l, j, kt))
        if self.S:
            A("ST-0101", "Denah pelat dasar dan dinding", lambda l: self.denah(l, max(s["dasar"] for s in M.sel) + 120, "Denah pelat dasar dan dinding", struktur=True)); A("ST-0102", "Penulangan pelat dasar, lapis bawah", lambda l: self.pelat(l, "bawah")); A("ST-0103", "Penulangan pelat dasar, lapis atas", lambda l: self.pelat(l, "atas"))
            if any(b["elemen"] == "Pelat tutup" for b in self.S["batang"]): A("ST-0104", "Penulangan pelat tutup", lambda l: self.pelat(l, "tutup"))
            n = 5 if d[-1][0] == "ST-0104" else 4
            for i in range(0, len(self.pot), 2): t = self.pot[i:i + 2]; A(f"ST-01{n:02d}", "Potongan penulangan " + " dan ".join(q[0] for q in t), lambda l, t=t: self.potongan_besi(l, t)); n += 1
            w = self.jalur_dinding()
            for i in range(0, len(w), 2): A(f"ST-01{n:02d}", "Penulangan dinding " + " dan ".join(q[0] for q in w[i:i + 2]), lambda l, t=w[i:i + 2]: self.dinding(l, t)); n += 1
            A(f"ST-01{n:02d}", "Detail standar tulangan", self.detail_besi); m = math.ceil(len(self.S["bbs"]) / 61)
            for i in range(m): A(f"ST-02{i + 1:02d}", "Bar bending schedule" + (f" {i + 1}/{m}" if m > 1 else ""), lambda l, i=i: self.bbs(l, i))
        A("PL-0101", "Diagram pipa dan instrumen (P&ID)", None); A("PL-0102", "Profil hidrolis", self.profil); n = 3
        ada = {q["tag"] for q in M.jar.net}
        for t, j in ((("limbah", "vent"), "Pipa air limbah dan ventilasi"), (("udara",), "Pipa udara dan diffuser"), (("lumpur",), "Pipa lumpur"), (("filter",), "Pipa filter dan klorin")):
            if ada & set(t): A(f"PL-01{n:02d}", j, lambda l, t=t, j=j: self.pipa(l, t, j)); n += 1
        if M.jar.selongsong: A(f"PL-01{n:02d}", "Selongsong pipa di beton", self.selongsong); n += 1
        A(f"PL-01{n:02d}", "Daftar alat dan katup", self.daftar_alat); n += 1; A(f"PL-01{n:02d}", "Daftar pipa dan fitting", self.daftar_pipa); n += 1
        if self.h.get("beban"): A("EL-0101", "Diagram satu garis dan daftar beban", self.listrik); A("EL-0102", "Kendali dan urutan kerja", self.kendali)
        return [q for q in d if q[0] not in self.p["gambar"].get("tanpa", [])]

    def tingkat(self):
        M = self.M; at = sorted({s["atas"] for s in M.sel}); o = []; tinggi = [s for s in M.sel if s["atas"] == at[-1]]; ma = [s["air"] for s in tinggi if s["air"] is not None]
        z1 = min([at[-1] - 300] + [a - 500 for a in ma]); o.append(z1); rendah = min(at[0], 0) - 700; z2 = max(max(s["dasar"] for s in M.sel) + 150, rendah)
        if z1 - z2 > 500: o.append(z2)
        z3 = max(s["dasar"] for s in M.sel) - 0; dl = min(s["dasar"] for s in M.sel)
        if z3 - dl > 800 and False: o.append(dl + 300)
        return [(z, _lv(z)) for z in o]

    def sampul(self, l):
        l.skala = "-"; l.teks(24, 270, "GAMBAR KERJA", 4.2, tebal=True, w=(120, 130, 140)); y = l.paragraf(24, 258, self.judul.upper(), 170, 7, True, jarak=1.4); l.teks(24, y - 1, self.p["lokasi"], 3)
        a = V.iso(-128, 30); r = V.lihat(self.M, a); T = self.tanah_iso(a, self.batas(V.lihat(self.M, "denah"))); ke, _ = V.pas(self.batas(r, [T.bounds]), (16, 40, 196, y - 14), 5); V.gambar(l, r, ke); self.gambar_tanah_iso(l, r, ke, T)
        d = [(n, j) for n, j, _ in self.semua]; l.teks(204, 278, "DAFTAR GAMBAR", "judul", tebal=True); tg = min(5.0, 250 / (len(d) + 1)); l.tabel(204, 274, [("No.", 18, "kiri"), ("Judul", 138, "kiri")], d, "label" if tg > 4 else "dimensi", tg)

    def tanah_iso(self, a, b, m=700):
        """bidang tanah +-0 yang terlihat di isometri: berlubang di tapak bak dan tertutup benda di atas tanah. b = batas denah"""
        UV = np.stack([np.array(q, float) for q in a[:2]], 1); L = self.L; kotak = lambda x0, x1, y0, y1: Polygon(np.array([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], float) @ UV); S = [kotak(*L[:4])]
        for q in V._bagian(self.M):
            if q["hi"][2] <= 1 or q["tag"] in ("air", "lk"): continue
            for f in q["F"]:
                k = V._klip(f, np.array([0, 0, 1.]), 0.); g = None if k is None else V._pol(k @ UV)
                if g is not None: S.append(g.buffer(.5))
        return kotak(b[0] - m, b[2] + m, b[1] - m, b[3] + m).difference(unary_union(S))

    def gambar_tanah_iso(self, l, r, ke, T, w=(166, 124, 82), op=.6):
        """tanah cokelat 60%: warnanya dicampur langsung, jadi tetap garis asli dan tajam saat di-zoom"""
        cam = lambda c: tuple(round(op * p + (1 - op) * q) for p, q in zip(w, c)); skl = lambda g: affinity.affine_transform(g, [ke.s, 0, 0, ke.s, ke.dx, ke.dy]); t = skl(T); l.bidang(t, cam((255, 255, 255)), "tipis", (120, 90, 60))
        for g, bh, tg, nm in reversed(r["belakang"]):
            g = skl(g).intersection(t)
            if g.area > .03: l.bidang(g, cam((214, 218, 221) if bh in ("beton", "beton2") else ISI["bata"] if bh == "bata" else pucat(V.WARNA.get(bh, "#999999"))), "tipis", cam(TEPI))
        l.bidang(t, None, "tipis", (120, 90, 60))

    def catatan(self, l):
        l.skala = "-"; p, h, S = self.p, self.h, self.S; st, tn = p["struktur"], p["tanah"]; l.teks(18, 279, "CATATAN UMUM", "judul", tebal=True); y = 272
        C = ["Semua ukuran dalam milimeter, elevasi dalam meter dari muka tanah (±0,000). Ukuran tertulis yang dipakai.",
             "Hitungan proses dan struktur di set ini adalah hasil desain awal. Ahli proses dan ahli struktur bersertifikat wajib memeriksa dan menandatangani sebelum dibangun.",
             "Mutu air keluar adalah perkiraan. Kepastian didapat dari uji laboratorium setelah masa pembiakan bakteri 4 sampai 8 minggu.",
             "Lakukan sondir minimal 2 titik dan ukur muka air tanah sebelum pelat dasar dicor." + ("" if tn["ada_sondir"] else " Data tanah di gambar ini masih asumsi."),
             "Pompa pengering galian tidak boleh berhenti sebelum semua dinding dan pelat dasar tersambung dan berumur minimal 7 hari, karena bak kosong bisa terangkat air tanah.",
             f"Beton fc' {st['fc']:g} MPa kedap air, fas maksimum 0,45, waterstop PVC 200 mm di setiap sambungan pelat dan dinding. Baja tulangan fy {st['fy']:g} MPa ulir.",
             "Selimut beton 50 mm untuk pelat dasar dan dinding, 40 mm untuk pelat tutup. Sambungan lewatan minimum D10 500 mm, D13 650 mm.",
             "Uji kebocoran: isi penuh 3 x 24 jam sebelum urugan samping, penurunan maksimal sesuai pemeriksa struktur. Isi bak bertahap dan berselang.",
             "Pipa yang menembus beton memakai selongsong berflens yang dipasang sebelum pengecoran. Dilarang membobok dinding bak.",
             "Pipa ditempel ke dinding atau lantai, klem maksimal tiap 1,2 m untuk pipa sampai 2 inci dan 1,8 m untuk pipa lebih besar. Semua katup harus bisa dijangkau dari tempat berpijak.",
             "Bak terbuka dipagari dan diberi tanda bahaya. Masuk bak wajib dengan uji gas, kipas, tali pengaman, dan orang jaga."] + [f"Asumsi: {a}" for a in p.get("asumsi", [])]
        for i, c in enumerate(C):
            if y < 40: break
            l.teks(18, y, f"{i + 1}.", "sub"); y = l.paragraf(24, y, c, 150, "sub") - 1.2
        x = 190; l.teks(x, 279, "DATA DESAIN", "judul", tebal=True); pilih = [b for b in h["baris"] if b["kelompok"] not in ("Listrik",) and b["nilai"] not in (None, "")]; baris = [(b["uraian"], (_n(b["nilai"], 2 if abs(b["nilai"]) < 10 else 1) if isinstance(b["nilai"], (int, float)) else str(b["nilai"])) + " " + b["satuan"], b["batas"], b["status"]) for b in pilih]
        muat = int(228 / 4.0); y = l.tabel(x, 274, [("Uraian", 74, "kiri"), ("Nilai", 40, "kanan"), ("Batas", 36, "kiri"), ("Cek", 20, "tengah")], baris[:muat - 2], "kecil", 3.55)

    def tapak(self, l):
        r, ke, b, n = self.panel(l, AREA, "denah", None, 1, "Rencana tapak", 50, tepi=(62, 24, 40, 28)); self.ukur_denah(l, ke, b, rinci=False); q = [ke(*v) for v in ((b[0] - 1000, b[1] - 1000), (b[2] + 1000, b[1] - 1000), (b[2] + 1000, b[3] + 1000), (b[0] - 1000, b[3] + 1000))]
        l.garis(q, "sedang", (150, 110, 60), [2, 1], "NOTASI", tutup=True); l.teks(q[0][0] + 2, q[0][1] + 1.2, "Batas kerja minimal 1 m di sekeliling", "label"); L = self.p["lahan"]; w = b[2] - b[0] + 2000; t = b[3] - b[1] + 2000
        l.dimensi(q[0], q[1], q[0][1] - 6, "x", f"{w:.0f}"); l.dimensi(q[1], q[2], q[1][0] + 6, "y", f"{t:.0f}"); y = 34; l.teks(110, y - 6, f"Lahan yang dibutuhkan {_n(w / 1000)} x {_n(t / 1000)} m termasuk jalur kerja 1 m.", "sub")
        if L["panjang"]: l.teks(110, y - 10, f"Lahan tersedia menurut pemilik {_n(L['panjang'] / (1000 if L['panjang'] > 200 else 1))} x {_n(L['lebar'] / (1000 if L['lebar'] > 200 else 1))} m.", "sub")
        else: l.teks(110, y - 10, "Batas lahan, bangunan sekitar, dan arah utara belum diukur. Lengkapi dari hasil ukur lapangan.", "sub")
        x, yy = 345, 268; l.garis([(x, yy), (x + 3, yy - 9), (x, yy - 6.5), (x - 3, yy - 9)], "sedang", WARNA_DASAR, isi=(255, 255, 255), tutup=True); l.teks(x, yy + 1.4, "U*", "sumbu", "tengah", True); l.teks(x, yy - 13, "*arah gambar", "kecil", "tengah")
        l.label_tepi(self.label(r, ke, maks=14, tanpa=("akses",)), (AREA[0] + 46, 80, q[1][0] + 9, 250), "r", lebar=36)      # di luar garis ukuran jalur kerja

    def denah(self, l, z, nama, struktur=False):
        kw = dict(buang=("akses",)) if z is not None else {}
        if struktur: kw = dict(tag=("dasar", "dinding", "tutup"))
        r, ke, b, n = self.panel(l, AREA, "denah", z, 1, nama, 25, tepi=(68, 26, 48, 26), **kw); self.ukur_denah(l, ke, b)
        for s in self.M.sel:
            x, y = ke((s["x0"] + s["x1"]) / 2, (s["y0"] + s["y1"]) / 2); t = bungkus(s["nama"].upper(), HURUF["sub"], (s["x1"] - s["x0"]) * ke.s - 1, True); H = len(t) * 3.2 + 2.6; w = max(8, max(__import__("ipal.lama.kanvas", fromlist=["x"]).lebar_teks(q, HURUF["sub"], True) for q in t)) + 1.6
            l.garis([(x - w / 2, y - H / 2 - .6), (x + w / 2, y - H / 2 - .6), (x + w / 2, y + H / 2 + .8), (x - w / 2, y + H / 2 + .8)], 0, isi=(255, 255, 255), tutup=True, lapis="TEKS")
            for i, q in enumerate(t): l.teks(x, y + H / 2 - 2 - i * 3.2, q, "sub", "tengah", True)
            l.teks(x, y - H / 2 + .3, _lv(s["dasar"]), "dimensi", "tengah")
        if z is None or not struktur:
            for q, ax, v in self.pot:
                for e in (0, 1):
                    if ax == 1: x, y = ke(self.L[e] + (-150 if e == 0 else 150), v); u, w = (0, 1); x += -2 if e == 0 else 2
                    else: x, y = ke(v, self.L[2 + e] + (-150 if e == 0 else 150)); u, w = (-1, 0); y += -2 if e == 0 else 2
                    if ax == 1 and e == 0 or ax == 0 and e == 1: continue
                    l.garis([(x, y), (x + u * 4, y + w * 4)], "potong", (170, 70, 60), lapis="GARIS POTONG"); l.garis([(x, y), (x + (-5 if ax else 0), y + (0 if ax else 5))], "potong", (170, 70, 60), lapis="GARIS POTONG"); l.teks(x + (1 if ax else 1), y - 3.2 if ax else y - 2.6, q, "sumbu", tebal=True, w=(170, 70, 60), lapis="GARIS POTONG")
        lb = self.label(r, ke, maks=20)
        if not struktur: l.label_tepi(lb, (AREA[0] + 48, 62, ke(b[2], 0)[0] + 9, 252), "r", lebar=40)
        else:
            T = [f"{s['nama']}: pelat {s['td']:.0f} mm, dinding {s['t']:.0f} mm, dasar {_lv(s['dasar'])}, atas {_lv(s['atas'])}" for s in self.M.sel]
            for i, t in enumerate(T): l.teks(24, 60 - i * 3.4, t, "label")

    def tampak(self, l, arah):
        H = (AREA[3] - AREA[1]) / 2
        for i, a in enumerate(arah):
            y0 = AREA[1] + (H + 2) * (1 - i); big = [-1e6, 1e6, -1e6, 1e6, 0, 1e6]; r, ke, b, n = self.panel(l, (AREA[0], y0, AREA[2], y0 + H - 4), a, None, i + 1, f"Tampak {a}", 40, tepi=(66, 18, 62, 2), kotak=big); x0, y = ke(b[0], 0); x1 = ke(b[2], 0)[0]; l.garis([(x0 - 8, y), (x1 + 8, y)], "tanah", (120, 104, 80))
            for s in self.M.sel: u0, u1 = self._uv(a, s); p0, p1 = ke(u0 - s["t"], max(s["dasar"] - s["td"], -99999)), ke(u1 + s["t"], 0); yb = max(p0[1], y - 9); [l.garis([(xx, y), (xx, yb)], "tipis", LEMBUT, [1.2, .8]) for xx in (p0[0], p1[0])]
            z = sorted({s["atas"] for s in self.M.sel} | {0, b[3]}); q = [z[0]]
            for v in z[1:]:
                if (v - q[-1]) * ke.s > 3.6: q.append(v)
            for v in q: l.level(x1 + 10, ke(0, v)[1], v)
            l.rantai([ke(0, v)[1] for v in q], x0, x0 - 7, "y", q); l.label_tepi([t for t in self.label(r, ke, maks=9) if t[1] > y + 1], (x0 - 12, y + 2, x1 + 24, y0 + H - 6), "lr", lebar=36)

    def potongan(self, l, daftar):
        n = len(daftar); W = (AREA[2] - AREA[0]) / n
        for i, (nm, ax, v) in enumerate(daftar):
            a = "selatan" if ax == 1 else "barat"; x0 = AREA[0] + W * i; tepi = (52, 40, 44, 6) if n == 1 else (18, 40, 30, 56); r, ke, b, q = self.panel(l, (x0, AREA[1], x0 + W, AREA[3]), a, v, i + 1, f"Potongan {nm}", 25, tepi=tepi, tanah=True); self.air(l, ke, a, v); self.ukur_tegak(l, ke, b, a, v)
            lb = self.label(r, ke, maks=16 if n == 1 else 12, tanpa=("akses",))
            if n == 1:
                xa, ya = ke(b[0], b[1]); xb, yb = ke(b[2], b[3]); self.label_atas(l, lb, xa - 30, xb + 34, yb + 8)
            else: self.label_atas(l, lb, x0 + 2, x0 + W - 3, ke(0, b[3])[1] + 8)

    def label_atas(self, l, isi, x0, x1, y, h=2.0):
        """label berjajar di atas gambar, urut kiri ke kanan, garis penunjuk tidak bersilang"""
        if not isi: return
        isi = sorted(isi, key=lambda q: q[0]); n = len(isi); baris = 1 if (x1 - x0) / n > 24 else 2; w = (x1 - x0) / n * baris - 2; pos = []
        for i, q in enumerate(isi): pos.append(x0 + (x1 - x0) * (i + .5) / n)
        from shapely.geometry import LineString
        for _ in range(80):
            u = False
            for i in range(n):
                for j in range(i + 1, n):
                    f = lambda a, k: LineString([(isi[a][0], isi[a][1]), (pos[k], y)])
                    if f(i, i).crosses(f(j, j)): isi[i], isi[j] = isi[j], isi[i]; u = True
            if not u: break
        tg = [bungkus(q[2], h, w) for q in isi]; naik = max(len(t) for i, t in enumerate(tg) if i % 2 == 0) * 2.8 + 3 if baris == 2 else 0
        for i, (px, py, _) in enumerate(isi):
            yy = y + (naik if baris == 2 and i % 2 else 0); l.garis([(px, py), (pos[i], y), (pos[i], yy)], "tipis", HUBUNG, lapis="NOTASI"); l.lingkar(px, py, .42, .05, HUBUNG, HUBUNG); l.penunjuk.append((LineString([(px, py), (pos[i], y)]), isi[i][2]))
            for k, t in enumerate(tg[i]): l.teks(pos[i], yy + .8 + (len(tg[i]) - 1 - k) * 2.8, t, h, "tengah")

    # ---- detail
    def detail_alat(self):
        """daerah detail: tiap kelompok alat berdekatan, ditambah detail yang diminta di proyek.json"""
        o = []; M = self.M; kode = [a["kode"] for a in M.alat]; bd = []; polos = {a["kode"] for a in self.p["tambahan"].get("alat", []) if len(a["bentuk"]) < 3}      # alat yang cuma digambar kotak tidak perlu detail
        kode = [k for k in kode if k not in polos]
        for b in M.benda:
            if b["tag"] in ("alat",) and any(b["nama"].startswith(k + " ") for k in kode):
                P = np.array([q for g in b["bagian"] for f in g["muka"] for q in f]); bd.append([b["nama"], *[float(v) for i in range(3) for v in (P[:, i].min(), P[:, i].max())]])
        while bd:
            g = [bd.pop(0)]; ubah = True
            while ubah:
                ubah = False
                for q in list(bd):
                    if any(all(q[1 + 2 * i] - 450 < w[2 + 2 * i] and w[1 + 2 * i] - 450 < q[2 + 2 * i] for i in range(3)) for w in g) and max(max(w[2] for w in g + [q]) - min(w[1] for w in g + [q]), max(w[4] for w in g + [q]) - min(w[3] for w in g + [q])) < 4200: g.append(q); bd.remove(q); ubah = True
            k = [min(q[1 + i] for q in g) if i % 2 == 0 else max(q[1 + i] for q in g) for i in range(6)]; m = 280; k = [k[0] - m, k[1] + m, k[2] - m, k[3] + m, k[4] - 160, k[5] + 380]; nm = [q[0].split(" ")[0] if q[0].split(" ")[0] in kode else q[0] for q in g]; nm = list(dict.fromkeys(nm)); besar = max(k[1] - k[0], k[3] - k[2])
            j = "Detail " + (", ".join(nm) if len(nm) < 4 else f"{nm[0]} sampai {nm[-1]}"); o.append((j, k))
        return o + [("Detail " + q["judul"], q["kotak"]) for q in self.p["gambar"].get("detail", [])]

    def detail_bak(self):
        """bak yang punya isian, sekat, atau media di dalamnya"""
        o = []
        for s in self.M.sel:
            for b in V._bagian(self.M):
                c = (b["lo"] + b["hi"]) / 2
                if b["tag"] in ("isi", "sekat", "settler", "media") and s["x0"] < c[0] < s["x1"] and s["y0"] < c[1] < s["y1"]: o.append(s); break
        return o

    def bak(self, l, s):
        """denah, potongan memanjang, dan potongan melintang satu bak dengan skala besar"""
        t = s["t"]; k = [s["x0"] - t, s["x1"] + t, s["y0"] - t, s["y1"] + t, s["dasar"] - s["td"], s["atas"] + 60]; W, H = (AREA[2] - AREA[0]) / 2, (AREA[3] - AREA[1]) / 2; lx, ly = s["x1"] - s["x0"], s["y1"] - s["y0"]; bebas = lambda ax, v: not any(q["tambahan"][0][2 * ax] - 30 < v < q["tambahan"][0][2 * ax + 1] + 30 and q["kelas"] in ("sekat", "talang") and q["tambahan"][0][0] < s["x1"] and q["tambahan"][0][1] > s["x0"] and q["tambahan"][0][2] < s["y1"] and q["tambahan"][0][3] > s["y0"] for q in self.M.beton.values())
        yc = next((s["y0"] + ly * f for f in (.42, .6, .3, .7) if bebas(1, s["y0"] + ly * f)), s["y0"] + ly * .42); xc = next((s["x0"] + lx * f for f in (.4, .3, .55, .65) if bebas(0, s["x0"] + lx * f)), s["x0"] + lx * .4); zc = (s["air"] if s["air"] is not None else s["atas"]) + 5
        for i, (a, c, n, ar) in enumerate((("denah", zc, "Denah", (AREA[0], AREA[1] + H + 4, AREA[0] + W - 6, AREA[3])), ("selatan", yc, "Potongan memanjang", (AREA[0], AREA[1], AREA[0] + W - 6, AREA[1] + H - 6)), ("barat", xc, "Potongan melintang", (AREA[0] + W, AREA[1], AREA[2], AREA[1] + H - 6)))):
            r, ke, b, _ = self.panel(l, ar, a, c, i + 1, n, 20, tepi=(16, 16, 46, 6), kotak=k); u = np.array(V.ARAH[a][0], float); yb = ke(0, b[1])[1]; xl = ke(b[0], 0)[0]
            sk = [q["tambahan"][0] for q in self.M.beton.values() if q["kelas"] == "sekat" and s["x0"] <= q["tambahan"][0][0] and q["tambahan"][0][1] <= s["x1"] and s["y0"] <= q["tambahan"][0][2] and q["tambahan"][0][3] <= s["y1"]]
            def rantai_uv(v, kiri):
                v = sorted({round(q) for q in v})
                if len(v) > 1: l.rantai([ke(0, q)[1] for q in v] if kiri else [ke(q, 0)[0] for q in v], xl if kiri else yb, (xl - 6) if kiri else (yb - 6), "y" if kiri else "x", v)
            ux = lambda v: v * u[0] if a != "barat" else v * u[1]
            if a == "barat": rantai_uv([ux(v) for v in [k[2], s["y0"], s["y1"], k[3]] + [w for q in sk if q[3] - q[2] < 400 for w in q[2:4]]], False)
            else: rantai_uv([k[0], s["x0"], s["x1"], k[1]] + [w for q in sk if q[1] - q[0] < 400 for w in q[:2]], False)
            if a == "denah": rantai_uv([k[2], s["y0"], s["y1"], k[3]] + [w for q in sk if q[3] - q[2] < 400 for w in q[2:4]], True)
            else: rantai_uv([k[4], s["dasar"], s["atas"]] + ([s["air"]] if s["air"] is not None else []), True); self.air(l, ke, a, c, s)
            l.label_tepi(self.label(r, ke, maks=9, pipa=False), (ar[0], ar[1] + 16, ke(b[2], 0)[0] + 2, ar[3] - 4), "r", lebar=38)
        x, y = AREA[0] + W + 6, AREA[3] - 6; l.teks(x, y, s["nama"].upper(), "judul", tebal=True); B = [["Ukuran dalam", f"{lx:.0f} x {ly:.0f} mm"], ["Elevasi dasar", _lv(s["dasar"])], ["Elevasi atas", _lv(s["atas"])]] + ([["Muka air", _lv(s["air"])], ["Dalam air", f"{s['air'] - s['dasar']:.0f} mm"], ["Volume kotor sampai muka air", f"{_n(lx * ly * (s['air'] - s['dasar']) / 1e9)} m³"]] if s["air"] is not None else []) + [["Tebal dinding dan pelat dasar", f"{t:.0f} dan {s['td']:.0f} mm"]]
        y = l.tabel(x, y - 5, [("Data", 60, "kiri"), ("Nilai", 50, "kanan")], B, "label"); inf = [(b["nama"], b["info"]) for b in self.M.benda if b["info"] and b["tag"] in ("isi", "sekat", "settler", "media") and b["bagian"] and b["bagian"][0]["muka"] and s["x0"] <= np.mean([q[0] for g in b["bagian"] for f in g["muka"] for q in f]) <= s["x1"] and s["y0"] <= np.mean([q[1] for g in b["bagian"] for f in g["muka"] for q in f]) <= s["y1"]]; y -= 7
        for n, i in inf:
            if y > AREA[1] + H + 6: y = l.paragraf(x, y, f"{n}: {i}.", 140, "label") - .8

    def detail(self, l, judul, k):
        w = (AREA[2] - AREA[0]) / 2; m = [(k[i] + k[i + 1]) / 2 for i in (0, 2, 4)]; H = (AREA[3] - AREA[1]) / 2; pk = [("denah", k[5] + 1, "Denah", (AREA[0], AREA[1] + H + 4, AREA[0] + w - 6, AREA[3])), (*(("utara", k[3] + 1) if (k[2] + k[3]) / 2 > self.L[3] or k[5] < 500 else ("selatan", k[2] - 1)), "Tampak depan", (AREA[0], AREA[1], AREA[0] + w - 6, AREA[1] + H - 6)), ("timur", k[1] + 1, "Tampak samping", (AREA[0] + w, AREA[1], AREA[2], AREA[1] + H - 6))]
        for i, (a, c, n, ar) in enumerate(pk):
            bg = ("akses", "media", "sekat", "settler", "Tapak kaki tangga", "Railing tinggi 1,10 m") if any(kode in judul for kode in ("B-101", "F-30", "P-301", "D-401", "P-101")) else ()
            r = self.lihat(a, c, kotak=k, buang=bg)
            if not r["belakang"]: continue
            r, ke, b, q = self.panel(l, ar, a, c, i + 1, n, 5, tepi=(12, 14, 40, 6), kotak=k, buang=bg); u = np.array(V.ARAH[a][0], float)
            al = [g for g, bh, tg, nm in r["belakang"] if tg == "alat"] or [g for g, bh, tg, nm in r["belakang"] if tg in ("settler", "sekat")]
            if al:
                B = unary_union(al).bounds; y = ke(0, b[1])[1] - 5; x = ke(b[0], 0)[0] - 5; l.dimensi(ke(B[0], B[1]), ke(B[2], B[1]), y, "x", f"{B[2] - B[0]:.0f}"); l.dimensi(ke(B[0], B[1]), ke(B[0], B[3]), x, "y", f"{B[3] - B[1]:.0f}")
            l.label_tepi(self.label(r, ke, maks=9, pipa=True), (ar[0], ar[1] + 14, ke(b[2], 0)[0] + 2, ar[3] - 4), "r", lebar=32)
        self.isometri(l, (AREA[0] + w, AREA[1] + H + 4, AREA[2], AREA[3]), 4, "Isometri", kotak=k)
    
    def isometri(self, l, ar, no, nama, kotak=None, tag=None, maks=5):
        a = V.iso(-128, 30); r = V.lihat(self.M, a, None, kotak=None if kotak is None else [kotak[0], kotak[1], kotak[2], kotak[3], kotak[4], kotak[5]], tag=tag, buang=("dasar", "dinding", "tutup", "isi", "akses", "media", "settler", "sekat", "Tapak kaki tangga") if kotak or tag else ())
        if not r["belakang"]: return None
        b = self.batas(r); ke, n = V.pas(b, (ar[0] + 4, ar[1] + 6, ar[2] - 4, ar[3] - 2), maks); V.gambar(l, r, ke); l.judul_gambar(ar[0], ar[1] - 5, no, nama, "tanpa skala"); return r, ke, b

    # ---- struktur
    def pelat(self, l, lapis):
        M = self.M; z = {s["id"]: s["dasar"] for s in M.sel}; T = [b for b in self.S["batang"] if b["elemen"] == ("Pelat tutup" if lapis == "tutup" else "Pelat dasar")]
        if lapis != "tutup":
            def atas(b):
                m = b["pts"][len(b["pts"]) // 2 - (1 if len(b["pts"]) == 2 else 0)]; zz = b["pts"][1][2] if len(b["pts"]) > 2 else b["pts"][0][2]; d = min((s for s in M.sel), key=lambda s: abs((s["dasar"] - s["td"] / 2) - zz)); return zz > d["dasar"] - d["td"] / 2
            T = [b for b in T if atas(b) == (lapis == "atas")]
        else: T = T + [b for b in self.S["batang"] if b["elemen"] == "Tepi lubang" and abs(b["pts"][0][2] - b["pts"][-1][2]) < 1]
        r, ke, b, n = self.panel(l, AREA, "denah", max(s["dasar"] for s in M.sel) + 120 if lapis != "tutup" else None, 1, f"Penulangan pelat {'tutup' if lapis == 'tutup' else 'dasar, lapis ' + lapis}", 25, tepi=(68, 40, 52, 26), tag=("dasar", "dinding") if lapis != "tutup" else ("dasar", "dinding", "tutup")); self.ukur_denah(l, ke, b, rinci=False); self.batang(l, T, ke, lambda q: (q[0], q[1]), (AREA[0] + 48, 70, ke(b[2], 0)[0] + 9, 252))

    def batang(self, l, T, ke, uv, area, maks=18, arah="r", titik=None, hitung=True):
        """garis tulangan + label kode BBS; titik = fungsi yang menentukan batang yang terlihat sebagai titik"""
        W = {8: (120, 90, 60), 10: (70, 130, 95), 13: (60, 100, 165), 16: (130, 95, 175), 19: (180, 70, 60)}; k = {}
        for b in T:
            q = [ke(*uv(p)) for p in b["pts"]]; w = W.get(b["d"], (90, 90, 90)); t = .1 + b["d"] * .008; B = [q[0]]
            for c in q[1:]:
                if math.dist(c, B[-1]) > .25: B.append(c)
            if len(B) == 1: l.lingkar(*B[0], max(.28, b["d"] * ke.s * .7), .05, w, w, "MODEL")
            else: l.garis(B, t, w, lapis="MODEL"); k.setdefault(b["kode"], []).append((math.dist(*max(zip(B, B[1:]), key=lambda s: math.dist(*s))), B, b))
        lb = []
        for kd, q in sorted(k.items(), key=lambda q: -len(q[1]))[:maks]:
            _, B, b = q[len(q) // 2]; a, c = max(zip(B, B[1:]), key=lambda s: math.dist(*s)); f = .5 + .3 * math.sin(len(lb) * 2.4); lb.append((a[0] + (c[0] - a[0]) * f, a[1] + (c[1] - a[1]) * f, (f"{kd}  {len(q)} D{b['d']}" if hitung else f"{kd}  D{b['d']}") + (f"-{b['s']}" if b["s"] else "")))
        if arah == "atas": self.label_atas(l, lb, area[0], area[2], area[3])
        else: l.label_tepi(lb, area, arah, lebar=40)

    def potongan_besi(self, l, daftar):
        n = len(daftar); lebar = [sum(q["x1"] - q["x0"] if ax else q["y1"] - q["y0"] for q in self.kena("selatan" if ax else "barat", v)) + 800 for _, ax, v in daftar]; tegak = n == 2 and sum(lebar) > 11000
        for i, (nm, ax, v) in enumerate(daftar):
            a = "selatan" if ax == 1 else "barat"; W, H = AREA[2] - AREA[0], AREA[3] - AREA[1]; ar = (AREA[0], AREA[1] + (H / 2 + 2) * (n - 1 - i), AREA[2], AREA[1] + (H / 2 + 2) * (n - 1 - i) + H / 2 - 4) if tegak else (AREA[0] + W / n * i, AREA[1], AREA[0] + W / n * (i + 1) - 4, AREA[3])
            r, ke, b, q = self.panel(l, ar, a, v, i + 1, f"Penulangan {nm}", 20, tepi=(16, 14, 50, 4) if tegak or n == 1 else (12, 20, 46, 20), tag=("dasar", "dinding", "tutup", "pad"), sampai=v - 1 if a == "selatan" else v + 1); s = 1 if ax else 0; u = np.array(V.ARAH[a][0], float)
            T = []
            for t in self.S["batang"]:
                c = [p[s] for p in t["pts"]]; lo, hi = min(c), max(c); j = 75
                if hi - lo < 60: 
                    if abs((lo + hi) / 2 - v) <= j: T.append(t)
                elif lo < v < hi:
                    for p0, p1 in zip(t["pts"], t["pts"][1:]):
                        if min(p0[s], p1[s]) <= v <= max(p0[s], p1[s]) and abs(p1[s] - p0[s]) > 60: f = (v - p0[s]) / (p1[s] - p0[s]); m = [p0[k] + (p1[k] - p0[k]) * f for k in range(3)]; T.append({**t, "pts": [m, m]}); break
            self.batang(l, T, ke, lambda p: (p[0] * u[0] + p[1] * u[1], p[2]), (ar[0], ar[1] + 14, ke(b[2], 0)[0] + 5, ar[3] - 3), 14, hitung=False)

    def jalur_dinding(self):
        o = []
        for ax, k in ((1, "y"), (0, "x")):
            for n, v in self.g[k]: o.append((f"as {n}", ax, v))
        return o

    def dinding(self, l, daftar):
        n = len(daftar); H = (AREA[3] - AREA[1]) / 2
        for i, (nm, ax, v) in enumerate(daftar):
            y0 = AREA[1] + (H + 2) * (1 - i); a = "selatan" if ax == 1 else "barat"; u = np.array(V.ARAH[a][0], float); T = []
            for t in self.S["batang"]:
                if t["elemen"] not in ("Dinding", "Tambahan kaki dinding", "Tepi selongsong 6 inci", "L sudut dinding"): continue
                p0, p1 = max(zip(t["pts"], t["pts"][1:]), key=lambda s: math.dist(*s))      # batang milik dinding ini kalau bagian terpanjangnya ada di bidang dinding
                if abs(p0[ax] - v) < 110 and abs(p1[ax] - v) < 110 and (t["elemen"] != "L sudut dinding"): T.append(t)
            r, ke, b, q = self.panel(l, (AREA[0], y0, AREA[2], y0 + H - 4), a, v, i + 1, f"Dinding {nm}", 25, tepi=(16, 20, 56, 4), tag=("dasar", "dinding"), sampai=v + (-1 if ax else 1)); self.batang(l, T, ke, lambda p: (p[0] * u[0] + p[1] * u[1], p[2]), (AREA[0], y0 + 12, ke(b[2], 0)[0] + 6, y0 + H - 6), 10)
            g = self.g["x" if ax == 1 else "y"]; w = sorted([(t, q_ * (u[0] if ax == 1 else u[1])) for t, q_ in g], key=lambda q: q[1]); yb = ke(0, b[1])[1]; w = [t for t in w if b[0] - 200 < t[1] < b[2] + 200]
            if len(w) > 1: l.rantai([ke(t[1], 0)[0] for t in w], yb, yb - 5, "x", [t[1] for t in w])
            for t, q_ in w: l.sumbu(ke(q_, 0)[0], yb - 11, t, 2.6)
        l.teks(24, 14 + 4, "Dua lapis (muka dalam dan muka luar) digambar bersamaan. Tulangan tegak di sudut terlihat di dua dinding, jadi jumlah pesan memakai bar bending schedule. Jumlah dan panjang tiap kode ada di bar bending schedule.", "label")

    def detail_besi(self, l):
        l.skala = "Tanpa skala"; st = self.p["struktur"]; W = (60, 100, 165); B = ISI["beton"]
        def judul(x, y, n, t): l.judul_gambar(x, y, n, t)
        # 1 kaki dinding
        x, y = 50, 180; l.bidang(box(x, y, x + 90, y + 20), B, "potong"); l.bidang(box(x + 35, y + 20, x + 51, y + 85), B, "potong")
        for s in (39.5, 46.5): l.garis([(x + s + (-18 if s > 43 else 18), y + 6), (x + s, y + 6), (x + s, y + 82)], .5, W)
        for q in range(8): [l.lingkar(x + s, y + 25 + q * 8, .6, .1, W, W) for s in (41, 45)]
        for q in (y + 4, y + 16): l.garis([(x + 4, q), (x + 86, q)], .5, W); [l.lingkar(x + 8 + i * 10.5, q + (1.2 if q > y + 8 else -0 + 1.2), .6, .1, W, W) for i in range(8)]
        l.garis([(x + 43, y + 14), (x + 43, y + 27)], 1.2, (60, 60, 60)); l.lingkar(x + 43, y + 20.5, 1.1, .3, (60, 60, 60), (255, 255, 255)); judul(24, 168, 1, "Kaki dinding dan pelat dasar")
        l.label_tepi([(x + 43, y + 24, "Waterstop PVC 200 mm menerus di sambungan cor"), (x + 46.5, y + 70, "Tulangan tegak, kaki masuk pelat 300 mm"), (x + 45, y + 49, "Tulangan mendatar di sisi dalam tulangan tegak"), (x + 80, y + 16, "Tulangan atas pelat"), (x + 80, y + 4, "Tulangan bawah pelat"), (x + 51, y + 60, "Selimut beton 50 mm")], (x, y, x + 94, y + 84), "r", lebar=42)
        # 2 sudut dinding (denah)
        x, y = 226, 190; l.bidang(unary_union([box(x, y, x + 18, y + 70), box(x, y + 52, x + 80, y + 70)]), B, "potong"); 
        for a, b, o in ((2, 58, 3.5), (12, 78, 5)): l.garis([(x + o, y + a), (x + o, y + 70 - o), (x + b, y + 70 - o)], .5, W)      # sisi luar: dibelokkan 650 mm ke dinding sebelah
        l.garis([(x + 14.5, y + 2), (x + 14.5, y + 63), (x + 7, y + 63)], .5, W); l.garis([(x + 78, y + 55.5), (x + 7.5, y + 55.5), (x + 7.5, y + 61.5)], .5, W); l.garis([(x + 12.6, y - 0 + 8), (x + 12.6, y + 57.4), (x + 62, y + 57.4)], .6, (180, 70, 60)); judul(214, 168, 2, "Sudut dinding (denah)")
        l.label_tepi([(x + 50, y + 57.5, "Batang L D13-150, kaki 800 mm, di sisi dalam bak"), (x + 70, y + 66.5, "Tulangan mendatar sisi luar menerus di sudut, lewatan 650 mm (D10)"), (x + 74, y + 55.5, "Tulangan mendatar sisi dalam, kait 100 mm di ujung")], (x, y, x + 84, y + 70), "r", lebar=40)
        # 3 tepi lubang
        x, y = 50, 60; l.bidang(box(x, y, x + 90, y + 72).difference(box(x + 30, y + 24, x + 60, y + 48)), B, "potong")
        for q in range(9):
            X = x + 5 + q * 10; [l.garis([(X, y + a), (X, y + b)], .3, (70, 130, 95)) for a, b in (((2, 22), (50, 70)) if x + 29 < X < x + 61 else ((2, 70),))]
        for q in range(7):
            Y = y + 6 + q * 10; [l.garis([(x + a, Y), (x + b, Y)], .3, (70, 130, 95)) for a, b in (((2, 28), (62, 88)) if y + 23 < Y < y + 49 else ((2, 88),))]
        for a in (26.5, 23.5, 63.5, 66.5): l.garis([(x + a, y + 6), (x + a, y + 66)], .55, (180, 70, 60))
        for a in (20.5, 17.5, 51.5, 54.5): l.garis([(x + 8, y + a), (x + 82, y + a)], .55, (180, 70, 60))
        judul(24, 46, 3, "Penguat tepi lubang"); l.label_tepi([(x + 66.5, y + 62, "2D13 tiap sisi, lewat tepi lubang 520 mm"), (x + 75, y + 36, "Tulangan pelat berhenti di tepi lubang")], (x, y, x + 94, y + 72), "r", lebar=42)
        l.teks(214, 144, "PANJANG STANDAR", "judul", tebal=True); l.tabel(214, 139, [("Diameter", 24, "tengah"), ("Lewatan", 28, "tengah"), ("Lewatan mendatar", 34, "tengah"), ("Kait 90°", 26, "tengah")], [["D10", "500 mm", "650 mm", "160 mm"], ["D13", "650 mm", "850 mm", "210 mm"], ["D16", "800 mm", "1.050 mm", "260 mm"], ["D19", "950 mm", "1.250 mm", "310 mm"]])
        l.paragraf(214, 104, f"Beton fc' {st['fc']:g} MPa, baja fy {st['fy']:g} MPa. Tulangan tegak menerus dari pelat dasar sampai atas dinding tanpa stek. Lewatan tidak boleh di satu garis, geser minimal 1 kali panjang lewatan. Tahu beton 50 mm maksimal tiap 1 m. Kepala semua tie bekisting ditambal grout kedap.", 130, "sub")

    def bbs(self, l, i):
        l.skala = "-"; q = self.S["bbs"][i * 61:(i + 1) * 61]; l.teks(18, 281, "BAR BENDING SCHEDULE", "judul", tebal=True); f = lambda b: [b["kode"], b["elemen"], f"D{b['d']}", b["jarak"] or "-", b["bentuk"], " + ".join(f"{k:.0f}" for k in b["kaki"]), b["jumlah"], f"{b['potong']:.0f}", _n(b["total_m"]), _n(b["berat"])]
        y = l.tabel(18, 277, [("Kode", 18, "kiri"), ("Elemen", 44, "kiri"), ("Dia.", 14, "tengah"), ("Jarak", 16, "tengah"), ("Bentuk", 18, "tengah"), ("Kaki (mm)", 58, "kiri"), ("Jumlah", 18, "kanan"), ("Potong (mm)", 26, "kanan"), ("Total (m)", 24, "kanan"), ("Berat (kg)", 24, "kanan")], [f(b) for b in q], "dimensi", 4.0)
        if (i + 1) * 61 >= len(self.S["bbs"]):
            t = {}
            for b in self.S["bbs"]: t[b["d"]] = t.get(b["d"], 0) + b["berat"]
            s = "Jumlah: " + ", ".join(f"D{d} {_n(v, 0)} kg" for d, v in sorted(t.items())) + f". Total {_n(self.S['kg'], 0)} kg. Panjang potong sudah dikurangi susut bengkokan 2 x diameter tiap bengkokan 90 derajat."; l.teks(18, max(y - 5, 13), s, "sub", tebal=True) if y > 20 else None

    # ---- pipa
    def profil(self, l):
        l.skala = "Tegak 1:40, mendatar tanpa skala"; M = self.M; urut = [s for s in self.urut_aliran()]; n = len(urut); w = 300 / n; z0, z1 = self.zmin, self.zmax + 500; sk = min(1 / 25, 180 / (z1 - z0)); q = next(v for v in V.SKALA if 1 / v <= sk); f = lambda z: 66 + (z - z0) / q; l.skala = f"Tegak 1:{q}"
        l.garis([(24, f(0)), (362, f(0))], "tanah", (120, 104, 80)); l.teks(16, f(0) + 1, "±0,000", "dimensi"); lama = None
        for i, s in enumerate(urut):
            x = 42 + i * w; b = w - 16; a = s["air"]; l.garis([(x, f(s["dasar"])), (x + b, f(s["dasar"])), (x + b, f(a if a is not None else s["dasar"])), (x, f(a if a is not None else s["dasar"]))], 0, isi=(222, 237, 246), tutup=True); l.garis([(x, f(s["atas"])), (x, f(s["dasar"])), (x + b, f(s["dasar"])), (x + b, f(s["atas"]))], .3, WARNA_DASAR)
            if a is not None:
                l.garis([(x, f(a)), (x + b, f(a))], .2, (90, 150, 190), [1.5, .8]); l.teks(x + b / 2, f(a) - 3.4, "Air " + _lv(a), "label", "tengah", True, w=(50, 110, 150))
                if lama is not None: xx = x - 8; t = lama - a; l.teks(xx, f(max(a, lama)) + 5.4, ("Turun " if t >= 0 else "Dipompa ") + f"{abs(t):.0f}", "kecil", "tengah"); l.garis([(x - 14, f(lama)), (x - 8, f(lama)), (x - 8, f(a)), (x, f(a))], .2, (120, 88, 62))
                lama = a
            t = bungkus(s["nama"].upper(), 2.3, b + 10, True); [l.teks(x + b / 2, f(z1) + 8 - k * 3.2, v, "sub", "tengah", True) for k, v in enumerate(t)]; l.teks(x + b / 2, f(s["dasar"]) - 3.4, "Dasar " + _lv(s["dasar"]), "dimensi", "tengah"); l.teks(x + b / 2, f(s["atas"]) + 1.2, "Atas " + _lv(s["atas"]), "dimensi", "tengah")
        kunci = [(k, v) for k, v in self.h["E"].items()] if self.p["susunan"] == "bawaan" else []; l.judul_gambar(20, 44, 1, "Profil hidrolis", f"tegak 1:{q}"); l.paragraf(24, 34, "Air mengalir sendiri dari pra-sedimentasi sampai penampung karena tiap muka air lebih rendah dari sebelumnya. Elevasi ini dikunci lebih dulu; pipa dan pelimpah mengikuti." if self.p["susunan"] == "bawaan" else "Turun = mengalir sendiri. Dipompa = muka air berikutnya lebih tinggi, jadi perlu pompa.", 300, "sub")

    def urut_aliran(self):
        """urutan bak menurut arah aliran pipa limbah"""
        M = self.M
        if self.p["susunan"] == "bawaan": k = ["GT", "EQ", "AN", "AE", "SD", "PN"]; d = {s["id"]: s for s in M.sel}; return [s for s in M.sel if s["id"] not in k] + [d[i] for i in k if i in d]
        k = {s["id"]: s for s in M.sel}; e = {n["dari"]: n["ke"] for n in M.jar.net if n["tag"] == "limbah" and n["dari"] in k and n["ke"] in k}; mulai = [i for i in k if i not in e.values()] or list(k); o = []
        for m in mulai:
            while m in k and k[m] not in o: o.append(k[m]); m = e.get(m)
        return o + [s for s in M.sel if s not in o]

    def pipa(self, l, tag, judul):
        t = tuple(tag) + ("dasar", "dinding", "tutup", "pad", "alat"); z = None; w = (AREA[2] - AREA[0]); H = (AREA[3] - AREA[1]) / 2
        r, ke, b, n = self.panel(l, (AREA[0], AREA[1] + H + 2, AREA[2], AREA[3]), "denah", None, 1, "Denah " + judul.lower(), 40, tepi=(62, 6, 62, 6), tag=t, tembus=("dasar", "dinding", "tutup"), jt=(AREA[0], AREA[1] + H - 3)); r2 = self.lihat("denah", None, tag=tag); V.gambar(l, r2, ke)
        lb = self.label(r2, ke, maks=16, pipa=True, hanya=tag); l.label_tepi(lb, (AREA[0] + 44, AREA[1] + H + 6, AREA[2] - 46, AREA[3] - 2), "lr", lebar=40)
        q = self.isometri(l, (AREA[0], AREA[1] + 4, AREA[2] - 124, AREA[1] + H - 10), 2, "Isometri " + judul.lower(), tag=tag, maks=20)
        if q:
            r3, k3, _ = q; kt = [k for n_, ks in pid.katup_per_jalur(self.M) if n_["tag"] in tag for k in ks if k["kode"]]; a = V.iso(-128, 30); f = lambda p: k3(sum(p[i] * a[0][i] for i in range(3)), sum(p[i] * a[1][i] for i in range(3))); l.label_tepi([(*f(k["p"]), k["kode"]) for k in kt], (AREA[0] + 14, AREA[1] + 8, AREA[2] - 138, AREA[1] + H - 14), "lr", jarak=3.4, lebar=12)
        T = [[n_["nama"], pid.UK.get(n_["od"], n_["od"]), "PVC AW" if n_["b"] == "pvc" else "Galvanis", _n(n_["len"] / 1000)] for n_ in self.M.jar.net if n_["tag"] in tag]; l.tabel(AREA[2] - 114, AREA[1] + H - 8, [("Jalur", 58, "kiri"), ("Ukuran", 16, "tengah"), ("Bahan", 20, "kiri"), ("Panjang as (m)", 22, "kanan")], T, "dimensi", 4.2)

    def selongsong(self, l):
        t = ("dasar", "dinding", "tutup"); r, ke, b, n = self.panel(l, (AREA[0], AREA[1] + 80, AREA[2], AREA[3]), "denah", None, 1, "Letak selongsong", 40, tepi=(62, 8, 40, 26), tag=t, jt=(AREA[0], AREA[1] + 82)); self.ukur_denah(l, ke, b, rinci=False); T = []; lb = []
        for i, s in enumerate(self.M.jar.selongsong):
            p = s["p"]; T.append([f"S{i + 1}", s["pipa"], f"{s['od']} mm", {0: "Dinding, arah X", 1: "Dinding, arah Y", 2: "Pelat"}[s["sumbu"]], f"{p[0]:.0f}", f"{p[1]:.0f}", _lv(p[2]), f"{s['tebal']:.0f}"]); lb.append((*ke(p[0], p[1]), f"S{i + 1}"))
        l.label_tepi(lb, (ke(b[0], 0)[0] - 20, AREA[1] + 90, ke(b[2], 0)[0] + 10, AREA[3] - 20), "r", jarak=3.5, lebar=10); k = math.ceil(len(T) / 2); kol = [("No.", 9, "tengah"), ("Pipa", 52, "kiri"), ("Diameter", 16, "tengah"), ("Letak", 26, "kiri"), ("X", 14, "kanan"), ("Y", 14, "kanan"), ("Elevasi", 16, "kanan"), ("Tebal", 13, "kanan")]
        for i, c in enumerate((T[:k], T[k:])):
            if c: l.tabel(16 + i * 173, AREA[1] + 70, kol, c, "dimensi", 4)

    def daftar_alat(self, l):
        l.skala = "-"; l.teks(18, 279, "DAFTAR ALAT", "judul", tebal=True); y = l.tabel(18, 275, [("Kode", 22, "kiri"), ("Nama", 48, "kiri"), ("Spesifikasi minimum", 150, "kiri"), ("Jumlah", 18, "tengah"), ("kW", 16, "kanan")], [[a["kode"], a["nama"], __import__("re").sub(r"(?<=\d)\.(?=\d)", ",", a["spek"]).replace("60 derajat", "60°"), a["jumlah"], _n(a["kw"], 2) if a["kw"] else "-"] for a in self.M.alat]); l.teks(18, y - 8, "DAFTAR KATUP DAN ALAT UKUR", "judul", tebal=True)
        T = [[k["kode"], pid.JENIS.get(k["jenis"], k["jenis"]), pid.UK.get(n["od"], n["od"]), n["nama"], _lv(k["p"][2])] for n, ks in pid.katup_per_jalur(self.M) for k in ks]; T.sort(key=lambda q: (q[0].split("-")[-1], q[0])); m = math.ceil(len(T) / 2); kol = [("Kode", 18, "kiri"), ("Jenis", 26, "kiri"), ("Ukuran", 16, "tengah"), ("Jalur", 74, "kiri"), ("Elevasi", 20, "kanan")]
        for i, c in enumerate((T[:m], T[m:])):
            if c: l.tabel(18 + i * 162, y - 12, kol, c, "dimensi", 4)

    def daftar_pipa(self, l):
        l.skala = "-"; R = self.M.rekap; l.teks(18, 279, "DAFTAR PIPA, FITTING, DAN KLEM", "judul", tebal=True); T = [[r["jenis"], r["bahan"], r["ukuran"], r["jumlah"], _n(r["panjang_m"], 2) if r["panjang_m"] else "-"] for r in R]; m = 56; kol = [("Jenis", 44, "kiri"), ("Bahan", 54, "kiri"), ("Ukuran", 30, "kiri"), ("Jumlah", 16, "kanan"), ("Panjang (m)", 20, "kanan")]
        for i in range(0, len(T), m): l.tabel(18 + i // m * 172, 275, kol, T[i:i + m], "dimensi", 4)
        l.teks(18, 14, "Panjang = panjang potong bersih di antara fitting, belum termasuk sisa potongan.", "label")

    # ---- listrik
    def listrik(self, l):
        l.skala = "Tanpa skala"; B = self.h["beban"]; W = WARNA_DASAR; l.garis([(60, 262), (60, 240)], .3, W); l.teks(63, 256, "Sumber PLN atau panel gedung " + ("3 fasa 380 V" if self.p["listrik"]["fasa"] == 3 else "1 fasa 220 V"), "sub"); l.garis([(56, 236), (64, 240)], .3, W); l.teks(66, 236.6, f"MCCB utama, daya jalan {_n(self.h['daya'], 1)} kVA", "sub"); l.garis([(60, 236), (60, 222)], .3, W); it = [(f"{k}{'AB'[i] if j + c > 1 else ''}", n, kw, "jalan" if i < j else "cadangan") for k, n, kw, j, c, _ in B for i in range(j + c if k != "P-101" else j)] + [("PJU", "Lampu dan stopkontak", .1, "jalan"), ("SP", "Cadangan", 0, "kosong")]; s = 320 / len(it); l.garis([(26, 222), (26 + s * len(it) - 6, 222)], .7, W); l.teks(26, 224.4, "LCP-01", "sub", tebal=True)
        for i, (k, n, kw, j) in enumerate(it):
            x = 32 + i * s; l.garis([(x, 222), (x, 212)], .25, W); l.garis([(x - 3, 208), (x, 212)], .25, W); l.garis([(x, 208), (x, 198)], .25, W); motor = kw >= .2
            if motor: l.garis([(x - 3.4, 198), (x + 3.4, 198), (x + 3.4, 190), (x - 3.4, 190)], .25, W, tutup=True); l.teks(x, 193, "K+OL", "kecil", "tengah"); l.garis([(x, 190), (x, 178)], .25, W); l.lingkar(x, 173.5, 4.5, .25, W); l.teks(x, 172.6, "M", "sumbu", "tengah", True)
            else: l.garis([(x, 198), (x, 178)], .25, W); l.lingkar(x, 175.6, 2.4, .25, W)
            l.teks(x, 164, k, "label", "tengah", True); [l.teks(x, 160 - q * 2.8, t, "dimensi", "tengah") for q, t in enumerate(bungkus(n, 1.8, s - 1.5) + ([f"{_n(kw, 2)} kW"] if kw else []) + [j])]
        l.judul_gambar(20, 138, 1, "Diagram satu garis"); T = [[k, n, _n(kw, 2), j, c, _n(jam, 1), _n(kw * j * jam * .75, 1)] for k, n, kw, j, c, jam in B]; y = l.tabel(24, 122, [("Kode", 22, "kiri"), ("Beban", 60, "kiri"), ("kW per unit", 26, "kanan"), ("Jalan", 18, "tengah"), ("Cadangan", 22, "tengah"), ("Jam/hari", 22, "kanan"), ("kWh/hari", 24, "kanan")], T, "sub", 5.4)
        l.paragraf(24, y - 8, f"Daya jalan bersamaan sekitar {_n(self.h['daya'], 1)} kVA dan energi sekitar {_n(self.h['kwh'], 0)} kWh per hari. Ukuran kabel, pengaman, dan pembumian maksimal 5 ohm ditetapkan pelaksana listrik sesuai PUIL dan panjang kabel di lapangan. Semua sirkuit di area basah memakai ELCB 30 mA.", 300, "sub")

    def kendali(self, l):
        l.skala = "-"; h = self.h; l.teks(18, 279, "KENDALI DAN URUTAN KERJA", "judul", tebal=True); f = h.get("pompa_filter"); T = [["P-101", "Pelampung di ekualisasi", "Jalan di muka air sedang, mati di muka air rendah, alarm di muka air tinggi. Kelebihan aliran kembali lewat V-102.", "Beban lebih, air rendah"],
             ["B-101A/B", "Timer bergantian", "Satu jalan terus 24 jam, bergantian tiap 6 sampai 12 jam. Jangan dimatikan lebih dari 4 jam karena bakteri mati.", "Beban lebih, pindah otomatis ke cadangan"]] if any(b[0] == "P-101" for b in h["beban"]) else []
        if f: T += [["P-301A/B", "Pelampung di penampung 1", "Jalan saat penampung 1 penuh, mati saat rendah. Cuci balik filter tiap hari 10 menit atau saat selisih PI-301 dan PI-303 melewati 0,5 bar.", "Beban lebih, air rendah"], ["P-401A/B", "Ikut pompa filter", "Hanya membubuhkan klorin saat pompa filter jalan. Sisa klorin di titik keluar 0,5 sampai 1 mg/l.", "Tangki kosong"]]
        T += [[b[0], "Lihat outline", b[1], "Beban lebih"] for b in h["beban"] if not any(b[0].split("/")[0] in q[0] or q[0].startswith(b[0]) for q in T)]
        y = l.tabel(18, 274, [("Alat", 24, "kiri"), ("Pengendali", 46, "kiri"), ("Cara kerja", 200, "kiri"), ("Pengaman", 62, "kiri")], T, "sub", 7); l.teks(18, y - 10, "MENYALAKAN PERTAMA KALI", "judul", tebal=True); y -= 17
        for i, t in enumerate(["Isi semua bak dengan air bersih sampai muka air rencana, periksa kebocoran dan arah aliran.", "Nyalakan blower, atur katup tiap baris diffuser sampai gelembungnya merata.", "Masukkan bibit lumpur aktif dari IPAL lain sebanyak 5 sampai 10 persen volume aerasi.", f"Alirkan air limbah bertahap: 25 persen di minggu pertama sampai penuh di minggu keempat." + (f" Setel katup boks pembagi sampai mistar V-notch menunjuk {h['vnotch']:.0f} mm." if h.get("vnotch") else ""), "Ambil contoh air masuk dan keluar tiap minggu. Kirim ke laboratorium terakreditasi setelah hasil stabil.", "Sedot lumpur bak anaerob dan pemisah lemak sesuai jadwal perawatan."]): l.teks(18, y, f"{i + 1}.", "sub"); y = l.paragraf(24, y, t, 300, "sub") - 1

    # ---- semua
    def buat(self, hanya=None):
        self.semua = self.daftar(); o = []; info = dict(judul=self.judul, tanggal=(lambda t: f"{t.day} {BULAN[t.month - 1]} {t.year}")(datetime.date.today())); log = []
        for no, j, f in self.semua:
            if hanya and no not in hanya: continue
            if f is None:
                q = pid.gambar(self.p, self.h, self.M)
            else: l = Lembar(no, j); f(l); q = [l]
            for l in q: kop(l, self.p, info); log += l.periksa(); o.append(l)
        return o, log
