"""Set gambar kerja A3 dari model data. Format, kop, dan susunan lembarnya tetap; isinya mengikuti bak, alat, dan pipa yang ada, jadi
susunan apa pun mendapat denah, tampak, potongan, detail, struktur, pipa, dan listrik yang lengkap. Semua isi berupa garis dan bidang
asli (vektor), tidak ada gambar tempelan."""
import datetime
import numpy as np
from . import pandang as V, pid
from .kanvas import Lembar, PIPA, kop, peil
from .gambar_ar import Arsitektur, inci
from .gambar_st import Struktur
from .gambar_pl import Perpipaan
from .gambar_el import Listrik
from .gambar_tk import TangkiPabrik
from .tangki import beton

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
NAMA_BAK = {"GT": "GREASE TRAP", "EQ": "EKUALISASI", "AN": "BIOFILTER ANAEROB", "AE": "BIOFILTER AEROB", "SD": "SEDIMENTASI", "PN": "PENAMPUNG"}


def susun_ruang(p, M):
    """ruang di dalam bak dengan kode T-101 dan seterusnya; bak yang dibagi sekat penuh dihitung per ruang"""
    o = []; d = {s["id"]: s for s in M.sel}
    if p["susunan"] == "bawaan":
        sk = {n: q["tambahan"][0] for n, q in M.beton.items() if q["kelas"] == "sekat"}; ps, pn = sk.get("Sekat pra-sedimentasi"), sk.get("Sekat penampung 1 dan 2"); R = lambda i, n, **k: o.append({**d[i], "sel": i, "nama": n, **k})
        depan = [s for s in M.sel if s["id"] not in NAMA_BAK]
        for i in ("GT", "EQ"):
            if i in d: R(i, NAMA_BAK[i])
        if "AN" in d and ps: R("AN", "PRA-SEDIMENTASI", id="PS", x1=ps[0]); R("AN", NAMA_BAK["AN"], x0=ps[1])
        elif "AN" in d: R("AN", NAMA_BAK["AN"])
        for i in ("AE", "SD"):
            if i in d: R(i, NAMA_BAK[i])
        if "PN" in d and pn: kl = p["sistem"]["klorin"]; R("PN", "PENAMPUNG 1", id="PN1", y0=pn[3]); R("PN", "PENAMPUNG 2" + (", KONTAK KLORIN" if kl else ""), id="PN2", y1=pn[2])
        elif "PN" in d: R("PN", NAMA_BAK["PN"])
        for s in sorted(depan, key=lambda s: s["x0"]): o.append({**s, "sel": s["id"], "nama": s["nama"].upper()})
    else:
        k = d; e = {n["dari"]: n["ke"] for n in M.jar.net if n["tag"] == "limbah" and n["dari"] in k and n["ke"] in k}; urut = []
        for m in [i for i in k if i not in e.values()] or list(k):
            while m in k and m not in urut: urut.append(m); m = e.get(m)
        for i in urut + [i for i in k if i not in urut]: o.append({**k[i], "sel": i, "nama": k[i]["nama"].upper()})
    for i, q in enumerate(o): q["kode"] = f"T-{101 + i}"
    return o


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
        if ax == 0 and M.titik:      # lewat coakan pompa ekualisasi, bukan lewat badan pompanya
            c = M.titik["x4"]; n = [c - 160 if c - 1000 < v < c - 100 else v for v in n]
        o += [(ax, v) for v in sorted(n)]
    for q in p["gambar"].get("potongan", []): o.append((0 if q["sumbu"] == "x" else 1, q["posisi"]))
    return [(str(i + 1), ax, v) for i, (ax, v) in enumerate(o)]


class Set(Arsitektur, Struktur, TangkiPabrik, Perpipaan, Listrik):
    def __init__(self, p, h, M, S, judul):
        self.p, self.h, self.M, self.S, self.judul = p, h, M, S, judul; self.g = garis_as(M); self.pot = garis_potong(M, p); self.cache = {}; self.L = M.luar; self.nmin = 25 if M.luar[1] - M.luar[0] < 4800 and M.luar[3] - M.luar[2] < 2600 else 50; self.ruang = susun_ruang(p, M)
        t = datetime.date.today(); self.tanggal = f"{t.day} {BULAN[t.month - 1]} {t.year}"; self.tgl = f"{t:%d-%m-%Y}"; self.no_pot = {}; self.lembar_pot = []; k = 1
        for q in [q for q in self.pot if q[1] == 1]: self.lembar_pot.append((f"AR-04{k:02d}", [q])); k += 1
        ln = [q for q in self.pot if q[1] == 0]
        for i in range(0, len(ln), 2): self.lembar_pot.append((f"AR-04{k:02d}", ln[i:i + 2])); k += 1
        for no, d in self.lembar_pot:
            for q in d: self.no_pot[q[0]] = no
        P = [self.titik(b)[:, 1].min() for b in M.benda if b["tag"] == "pad" and not b["nama"].startswith("Tapak")]; self.batas_pad = min(P + [M.luar[2]])
        ada = {n["tag"] for n in M.jar.net}; w = dict(limbah=0, filter=1, udara=2, lumpur=3, vent=5); self.warna_ada = [PIPA[w[t]][0] for t in w if t in ada] + ([PIPA[4][0]] if any(b["nama"].startswith("Selang") for b in M.benda) else [])
        self.kode_pipa = {}; ke = {q["id"]: q["kode"][-3:] for q in self.ruang}
        for n in M.jar.net:
            if "airlift" in n["nama"].lower() and n["tag"] == "lumpur": self.kode_pipa["ALP-" + ke.get(n["dari"], "101")] = n["nama"]
            if "hisap lumpur" in n["nama"].lower(): self.kode_pipa["LP-" + ke.get("AN", "101")] = n["nama"]
        ganti = {"Boks pembagi V-notch": "BOKS PEMBAGI V-NOTCH 60°", "Pompa ekualisasi": "POMPA EKUALISASI CELUP", "Roots blower": "ROOTS BLOWER, 1 JALAN 1 CADANGAN", "Pompa filter dan cuci balik": "POMPA FILTER DAN BACKWASH", "Tangki klorin dan pompa dosing": "TANGKI KLORIN 200 L + POMPA DOSING"}
        self.daftar_alat_nama = [[a["kode"], ganti.get(a["nama"], a["nama"].upper()) + (f" FRP {h['filter'][0] * 1000:.0f}X{h['filter'][1] * 1000:.0f}" if a["kode"] in ("F-301", "F-302") and h.get("filter") else "")] for a in M.alat]
        for k, n in self.kode_pipa.items(): od = next(q["od"] for q in M.jar.net if q["nama"] == n); self.daftar_alat_nama.append([k, ("AIRLIFT LUMPUR " if k.startswith("ALP") else "PIPA ISAP LUMPUR ANAEROB ") + inci(od)])

    # ---- alat bantu bersama
    def lihat(self, *a, **k):
        key = repr((a, sorted(k.items())))
        if key not in self.cache:
            r = self.cache[key] = V.lihat(self.M, *a, **k); c = a[1] if len(a) > 1 else None; t = self.M.settler
            if t and c is not None and a[0] in ("selatan", "utara", "timur", "barat") and (t[2] < c < t[3] if a[0] in ("selatan", "utara") else t[0] < c < t[1]): r["settler"] = V.settler(t, a[0], r)
        return self.cache[key]

    def batas(self, r, tambah=()):
        b = [q[0].bounds for q in r["belakang"] + r["potong"]] + list(tambah); return (min(q[0] for q in b), min(q[1] for q in b), max(q[2] for q in b), max(q[3] for q in b))

    def _uv(self, arah, s):   # batas sel di pandangan
        u = np.array(V.ARAH[arah][0], float); q = [np.array([a, b, 0]) @ u for a in (s["x0"], s["x1"]) for b in (s["y0"], s["y1"])]; return min(q), max(q)

    def kena(self, arah, c): k = ("y0", "y1") if arah in ("selatan", "utara") else ("x0", "x1"); return [s for s in self.M.sel if s[k[0]] < c < s[k[1]]]
    def kode(self, sel): return self.kode_sel(sel)[0]
    def kode_sel(self, sel): return [q["kode"] for q in self.ruang if q["sel"] == sel["id"]]
    def cari(self, id): return next((q for q in self.ruang if q["id"] == id), None)
    def ujung_pipa(self, nama, z=None):
        """titik pipa yang tegak, untuk menunjuk pipa di denah"""
        n = next((q for q in self.M.jar.net if q["nama"] == nama), None)
        if n is None: return None
        q = [(abs(a[2] - b[2]), a, b) for j in n["jalur"] for a, b in zip(j, j[1:]) if z is None or min(a[2], b[2]) < z]; return max(q, key=lambda v: v[0])[1] if q else None

    # ---- susunan lembar
    def daftar(self):
        """[(nomor, judul, fungsi)]"""
        d = []; A = lambda n, j, f: d.append((n, j, f)); M = self.M
        A("AR-0101", "SAMPUL DAN DAFTAR GAMBAR", self.sampul); A("AR-0102", "CATATAN UMUM DAN SPESIFIKASI BAHAN", self.catatan); A("AR-0103", "RENCANA TAPAK (SEMENTARA)", self.tapak)
        A("AR-0201", "DENAH ATAS", lambda l: self.denah(l, None, "DENAH ATAS")); z = self.tingkat(); bh = ["beton"] + (["bata", "sirtu"] if any(b["nama"].startswith("Kerucut") for b in M.benda) else [])
        for i, (v, j) in enumerate(z): A(f"AR-02{i + 2:02d}", j, lambda l, v=v, j=j, i=i: self.denah(l, v, f"{j} (POTONG DI {peil(v)})", bh if i else ("beton",)))
        A("AR-0301", "TAMPAK SELATAN DAN UTARA", lambda l: self.tampak(l, ("selatan", "utara"))); A("AR-0302", "TAMPAK TIMUR DAN BARAT", lambda l: self.tampak(l, ("timur", "barat")))
        for no, q in self.lembar_pot: A(no, "POTONGAN " + " DAN ".join(v[0] for v in q), lambda l, q=q: self.potongan(l, q))
        for i, (j, f) in enumerate(self.daftar_detail()): A(f"AR-05{i + 1:02d}", j, f)
        if self.S: self.daftar_struktur(A)
        A("PL-0101", "DIAGRAM PIPA DAN INSTRUMEN (P&ID)", None); self.daftar_perpipaan(A)
        if self.h.get("beban"): self.daftar_listrik(A)
        return [q for q in d if q[0] not in self.p["gambar"].get("tanpa", [])]

    def tingkat(self):
        M = self.M; at = sorted({s["atas"] for s in M.sel}); o = []; tinggi = [s for s in M.sel if s["atas"] == at[-1]]; ma = [s["air"] for s in tinggi if s["air"] is not None]; z1 = min([at[-1] - 250] + [a + 50 for a in ma if a + 50 < at[-1]] or [at[-1] - 300]); o.append((z1, "DENAH BAK")); z2 = max(max(s["dasar"] for s in M.sel) + 400, min(at[0], 0) - 900)
        if z1 - z2 > 500: o.append((z2, "DENAH DASAR BAK"))
        return o

    # ---- semua
    def buat(self, hanya=None):
        """-> (daftar Lembar, catatan pemeriksaan)"""
        info = dict(judul=self.judul, tanggal=self.tgl); L = {}; log = []; d = self.daftar(); self.semua = [(n, j, "", f) for n, j, f in d]; tunda = []
        for no, j, f in d:
            if hanya and no not in hanya: continue
            if no == "AR-0101": tunda.append((no, j, f)); L[no] = []; continue
            if f is None: q = pid.gambar(self.p, self.h, self.M)
            else: l = Lembar(no, j); f(l); q = [l]
            L[no] = q
        for no, j, f in tunda:
            self.semua = []
            for n, jd, f_ in d:
                q = L.get(n) or []
                if n == no or not q: self.semua.append((n, jd, "TANPA SKALA" if n == no or n == "AR-0102" else "", f_))
                for w in q: self.semua.append((w.no, w.judul, "TANPA SKALA" if w.skala in ("", "-") else w.skala.replace(" : ", ":"), f_))
            l = Lembar(no, j); f(l); L[no] = [l]
        o = [l for q in L.values() for l in q]
        for l in o: l.rapikan(); kop(l, self.p, info); log += l.periksa()
        return o, log



