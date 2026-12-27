"""Denah, tampak, potongan, dan isometri vektor dari model data. Bagian yang terpotong dihitung sebagai irisan, bagian di belakangnya
dari yang terdekat ke yang terjauh, jadi yang tertutup tidak ikut tergambar."""
import math
import numpy as np
from shapely.geometry import Polygon, box, LineString
from shapely.ops import unary_union, polygonize
from shapely.strtree import STRtree
from shapely import affinity, set_precision
from .kanvas import pucat, ISI, TEPI, _poli
from ..tata import WARNA

ARAH = {  # (u, v, kedalaman menjauhi mata)
    "denah": ((1, 0, 0), (0, 1, 0), (0, 0, -1)), "selatan": ((1, 0, 0), (0, 0, 1), (0, 1, 0)), "utara": ((-1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "timur": ((0, 1, 0), (0, 0, 1), (-1, 0, 0)), "barat": ((0, -1, 0), (0, 0, 1), (1, 0, 0))}
def iso(az=-135, el=30):
    a, e = math.radians(az), math.radians(el); m = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]); u = np.cross([0, 0, 1], m); u /= np.linalg.norm(u); return tuple(u), tuple(np.cross(m, u)), tuple(-m)

BETON = {"dasar", "dinding", "tutup"}
SEMBUNYI = {"tanah", "air", "label", "potong", "lk"}
_LUBANG_KECIL = 1e-6


def _bagian(M):
    """potongan model yang digambar sendiri-sendiri; dihitung sekali per model"""
    if hasattr(M, "_bagian"): return M._bagian
    o = []
    for b in M.benda:
        if b["tag"] in ("tanah", "label"): continue
        for g in b["bagian"]:
            if not g["muka"]: continue
            F = [np.array(f, float) for f in g["muka"]]; P = np.vstack(F); o.append(dict(F=F, lo=P.min(0), hi=P.max(0), bahan=g["bahan"], tag=b["tag"], nama=b["nama"], datar=b["tag"] in BETON or b["tag"] in ("isi", "pad") or g["bahan"] in ("bata", "beton", "adukan", "beton2") or len(F) <= 6, k=None))
    D = {n: [(bh, [np.array(f, float) for f in mk]) for bh, mk in d["bagian"] if mk] for n, d in M.definisi.items()}
    for q in M.pasang:
        x, z = np.array(q["x"], float), np.array(q["z"], float); R = np.stack([x, np.cross(z, x), z], 0); ob = np.array(q["o"], float)
        for i, (bh, mk) in enumerate(D[q["definisi"]]):
            F = [f @ R + ob for f in mk]; P = np.vstack(F); o.append(dict(F=F, lo=P.min(0), hi=P.max(0), bahan=bh or q["bahan"] or "abu", tag=q["tag"], nama="@" + (q.get("grup") or q["definisi"]) if q["definisi"].startswith("Pipa") else "#" + q["definisi"], datar=False, o=ob, k=(q["definisi"], i, tuple(np.round(R, 4).ravel()))))
    M._bagian = o; M._silang = {}; return o


def _klip(f, d, c):
    s = f @ d - c; o = []
    for i in range(len(f)):
        a, b = s[i - 1], s[i]
        if (a >= 0) != (b >= 0): o.append(f[i - 1] + (f[i] - f[i - 1]) * a / (a - b))
        if b >= 0: o.append(f[i])
    return np.array(o) if len(o) >= 3 else None


def _pol(P):
    try: g = Polygon(P)
    except Exception: return None
    if g.area < 1: return None
    return g if g.is_valid else g.buffer(0)


def lihat(M, arah, potong=None, sampai=None, tag=None, buang=(), kotak=None, tembus=()):
    """-> dict(potong=[(poligon, bahan, tag, nama)], belakang=[(poligon, bahan, tag, nama)]) dalam mm asli.
    potong = koordinat bidang potong (z untuk denah, y atau x untuk potongan), kotak = batas [x0,x1,y0,y1,z0,z1]"""
    u, v, d = (np.array(q, float) for q in (ARAH[arah] if isinstance(arah, str) else arah)); buang = set(buang) | SEMBUNYI
    c0 = None if potong is None else potong * d[np.argmax(np.abs(d))]; UV = np.stack([u, v], 1); depan, iris = [], []; kunci_arah = arah if isinstance(arah, str) else tuple(np.round(np.concatenate(arah), 4)); miring = not isinstance(arah, str); muka3 = []
    for b in _bagian(M):
        if (b["tag"] in buang and b["tag"] != "lk") or (tag is not None and b["tag"] not in tag): continue
        if b["nama"] in buang: continue
        if kotak is not None and not isinstance(arah, str) and (b["hi"] - b["lo"]).max() < 400 and any(not kotak[2 * i] <= (b["lo"][i] + b["hi"][i]) / 2 <= kotak[2 * i + 1] for i in range(3)): continue
        if kotak is not None and any(b["hi"][i] < kotak[2 * i] or b["lo"][i] > kotak[2 * i + 1] for i in range(3)): continue
        z0 = float(np.minimum(b["lo"] * d, b["hi"] * d).sum()); z1 = float(np.maximum(b["lo"] * d, b["hi"] * d).sum()); F = b["F"]
        if c0 is not None:
            if z1 <= c0 + .01: continue
            if z0 < c0 - .01:
                g = _iris(F, d, c0, UV)
                if g is not None and not g.is_empty: iris.append((g, b["bahan"], b["tag"], b["nama"]))
                F = [q for q in (_klip(f, d, c0) for f in F) if q is not None]; penuh = False
            else: penuh = True
        else: penuh = True
        if b["tag"] == "lk": continue
        if sampai is not None and z0 > sampai * d[np.argmax(np.abs(d))]: continue
        if b["datar"]:      # tiap bidang sendiri, yang sebidang digabung
            grup = {}
            for f in F:
                n = np.cross(f[1] - f[0], f[2] - f[1]) if len(f) > 2 else np.zeros(3); L = np.linalg.norm(n)
                if L < 1e-6: 
                    n = sum(np.cross(f[i], f[(i + 1) % len(f)]) for i in range(len(f))); L = np.linalg.norm(n)
                    if L < 1e-6: continue
                n = n / L
                if n @ d > -1e-3: continue
                g = _pol(f @ UV)
                if g is not None: grup.setdefault(tuple(np.round(n, 2)) + (round(float(n @ f[0]) / 2),), []).append((g, float((f @ d).min()), float((f @ d).mean()), (n, f[0])))
            for gs in grup.values(): depan.append((min(q[1] for q in gs) * .0 + sum(q[2] for q in gs) / len(gs), unary_union([q[0] for q in gs]).buffer(0), b["bahan"], b["tag"], b["nama"])); muka3.append([(q[0], *q[3]) for q in gs])
        else:
            k = (b["k"], kunci_arah) if b["k"] and penuh else None
            if k and k in M._silang: g, o0 = M._silang[k]; w = (b["o"] - o0) @ UV; g = affinity.translate(g, *w)
            else:
                gs = [q for q in (_pol(f @ UV) for f in F if (np.cross(f[1] - f[0], f[2] - f[1]) @ d) < 0 or len(f) > 4 or not penuh) if q is not None]
                if not gs: continue
                g = unary_union([q.buffer(.4, join_style=2) for q in gs]).simplify(.5)
                if k: M._silang[k] = (g, b["o"])
            if miring: muka3.append(_muka_depan(F, d, UV))
            depan.append((max(z0, c0 if c0 is not None else -1e18), g, b["bahan"], b["tag"], b["nama"]))
    if miring: return _isometri(depan, muka3, kotak, UV)
    depan.sort(key=lambda q: q[0]); G = [q[1] for q in depan]; muka = [q[0] for q in iris]; batas = None
    if kotak is not None:
        k = np.array([[kotak[i], kotak[2 + j], kotak[4 + l]] for i in (0, 1) for j in (0, 1) for l in (0, 1)]) @ UV; batas = box(*k.min(0), *k.max(0))
    if muka: potong_u = unary_union(muka).buffer(.3)
    T = STRtree(G) if G else None; bel = []
    for i, (z, g, bh, tg, nm) in enumerate(depan):
        n = [j for j in T.query(g) if j < i and depan[j][3] not in tembus]
        if n: g = g.difference(unary_union([G[j] for j in n]))
        if muka: g = g.difference(potong_u)
        if batas is not None: g = g.intersection(batas)
        if g.area > 60: bel.append((g, bh, tg, nm))
    if batas is not None: iris = [(g.intersection(batas), *r) for g, *r in iris]; iris = [q for q in iris if q[0].area > 20]
    return dict(potong=iris, belakang=bel)


def _muka_depan(F, d, UV):
    o = []
    for f in F:
        n = sum(np.cross(f[i], f[(i + 1) % len(f)]) for i in range(len(f))); L = np.linalg.norm(n)
        if L < 1e-6 or n @ d / L > -1e-3: continue
        g = _pol(f @ UV)
        if g is not None: o.append((g, n / L, f[0]))
    return o


def _isometri(depan, muka3, kotak, UV):
    """isometri: mana yang di depan diperiksa di tiap daerah tumpang tindih memakai kedalaman bidang yang sebenarnya"""
    from shapely.geometry import Point
    from shapely import contains_xy
    d = np.cross(UV[:, 1], UV[:, 0]); G = [q[1] for q in depan]; T = STRtree(G); bel = []
    def dalam(i, x, y):      # titik di kertas -> kedalaman permukaan terdekat
        z = [(p @ d + (n @ (p - UV @ np.array([x, y]) - d * (p @ d))) / (n @ d)) for g, n, p in muka3[i] if contains_xy(g, x, y)]
        return min(z) if z else None
    for i, (z, g, bh, tg, nm) in enumerate(depan):
        a = g; tutup = []
        for j in T.query(g):
            if j == i: continue
            for t in _poli(g.intersection(G[j])):
                if t.area < 20: continue
                p = t.representative_point(); zi, zj = dalam(i, p.x, p.y), dalam(j, p.x, p.y)
                if zi is None: zi = z
                if zj is None: zj = depan[j][0]
                if zj < zi - .5 or abs(zj - zi) <= .5 and j < i: tutup.append(t.buffer(.05))
        if tutup: a = a.difference(unary_union(tutup))
        bel.append((float(z), a, bh, tg, nm))
    if kotak is not None:
        k = np.array([[kotak[i], kotak[2 + j], kotak[4 + l]] for i in (0, 1) for j in (0, 1) for l in (0, 1)]) @ UV; b = box(*k.min(0), *k.max(0)); bel = [(z, a.intersection(b), *r) for z, a, *r in bel]
    return dict(potong=[], belakang=[(a, *r) for z, a, *r in sorted(bel, key=lambda q: q[0]) if a.area > 60])


def _iris(F, d, c, UV):
    seg = []
    for f in F:
        s = f @ d - c
        if s.min() >= 0 or s.max() <= 0:
            continue
        p = [f[i - 1] + (f[i] - f[i - 1]) * s[i - 1] / (s[i - 1] - s[i]) for i in range(len(f)) if (s[i - 1] > 0) != (s[i] > 0)]
        w = [q @ UV for q in p]; w.sort(key=lambda q: (q[0], q[1]))
        for a, b in zip(w[::2], w[1::2]): seg.append((np.round(a, 1), np.round(b, 1)))
    if len(seg) < 3: return None
    L = unary_union([LineString([a, b]) for a, b in seg if tuple(a) != tuple(b)]); P = list(polygonize(L))
    if not P: return None
    # titik di dalam = jumlah lintasan ganjil
    A = np.array([[*a, *b] for a, b in seg]); o = []
    for p in P:
        q = p.representative_point(); y = q.y + .0137; k = ((A[:, 1] > y) != (A[:, 3] > y)); B = A[k]
        if len(B) and ((B[:, 0] + (y - B[:, 1]) * (B[:, 2] - B[:, 0]) / (B[:, 3] - B[:, 1])) > q.x).sum() % 2: o.append(p)
    return unary_union(o) if o else None


POLA = {"beton": "beton", "beton2": "beton", "bata": "bata", "sirtu": "sirtu", "adukan": "adukan", "lk": "lk"}


def gambar(l, hasil, ke, garis_belakang="tipis", antara=None):
    """tulis hasil lihat() ke lembar; ke = fungsi (u, v) -> kertas, berisi atribut s, dx, dy, cermin"""
    s, dx, dy = ke.s, ke.dx, ke.dy; A = lambda g: affinity.affine_transform(g, [s, 0, 0, s, dx, dy])
    for g, bh, tg, nm in reversed(hasil["belakang"]):
        g = A(g).simplify(.02)
        if g.area > .03: l.bidang(g, ISI["beton"] and (214, 218, 221) if bh in ("beton", "beton2") else ISI["bata"] if bh == "bata" else pucat(WARNA.get(bh, "#999999")), garis_belakang, TEPI if bh not in ("mediaan", "mediaae") else (110, 118, 126))
    if antara: antara()
    # beton yang terpotong digabung supaya tidak ada garis sambungan
    kel = {}
    for g, bh, tg, nm in hasil["potong"]:
        k = "beton" if tg in BETON else nm + bh; kel.setdefault(k, [[], bh, tg, nm])[0].append(g)
    urut = sorted(kel.items(), key=lambda q: q[1][2] in BETON)
    for k, (gs, bh, tg, nm) in urut:
        g = A(unary_union([q.buffer(.05, join_style=2) for q in gs]))
        pola = POLA.get(bh); warna = ISI["beton"] if tg in BETON else ISI["isian"] if bh == "beton2" else ISI.get(pola) or pucat(WARNA.get(bh, "#999999")); 
        if "sirtu" in nm.lower() and bh == "bata": warna = ISI["bata"]
        l.bidang(g, warna, "potong" if tg in BETON or pola in ("beton",) else "sedang")
        if pola: l.arsir(g, "beton" if tg in BETON else "isian" if bh == "beton2" else pola)


class Ke:
    """pindah dari mm asli ke mm kertas"""
    def __init__(self, s, dx, dy): self.s, self.dx, self.dy = s, dx, dy
    def __call__(self, u, v): return self.s * u + self.dx, self.s * v + self.dy


SKALA = [5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 100, 125, 150, 200, 250, 300, 400, 500]
def pas(batas, area, maks=None):
    """skala baku terbesar yang muat; gambar diletakkan di tengah area. batas (u0,v0,u1,v1) mm, area kertas"""
    w, h = batas[2] - batas[0], batas[3] - batas[1]; W, H = area[2] - area[0], area[3] - area[1]
    n = next((q for q in SKALA if w / q <= W and h / q <= H and (maks is None or q >= maks)), SKALA[-1]); s = 1 / n
    return Ke(s, (area[0] + area[2]) / 2 - s * (batas[0] + batas[2]) / 2, (area[1] + area[3]) / 2 - s * (batas[1] + batas[3]) / 2), n
