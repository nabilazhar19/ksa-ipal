"""Denah, tampak, potongan, dan isometri vektor dari model data. Bagian yang terpotong dihitung sebagai irisan, bagian di belakangnya
dari yang terdekat ke yang terjauh, jadi yang tertutup tidak ikut tergambar."""
import math
import numpy as np
from shapely.geometry import Polygon, box, LineString
from shapely.ops import unary_union, polygonize
from shapely.strtree import STRtree
from shapely import affinity, set_precision
from .kanvas import pucat, ISI, TEPI, AIR, AIR_TEMBUS, WARNA_DASAR, _poli, _garis
from .tata import WARNA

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
            F = [np.array(f, float) for f in g["muka"]]; P = np.vstack(F); o.append(dict(F=F, lo=P.min(0), hi=P.max(0), bahan=g["bahan"], tag=b["tag"], nama=b["nama"], datar=b["tag"] in BETON or b["tag"] in ("isi", "pad") or g["bahan"] in ("bata", "beton", "adukan", "beton2", "settler") or len(F) <= 6, k=None))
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


def _kurang(a, b):
    """a dikurangi b; bidang yang tepinya hampir berimpit dibulatkan dulu supaya tidak gagal"""
    try: return a.difference(b)
    except Exception: return a.buffer(0).difference(b.buffer(0), grid_size=.01)


def lihat(M, arah, potong=None, sampai=None, tag=None, buang=(), kotak=None, tembus=()):
    """-> dict(potong=[(poligon, bahan, tag, nama)], belakang=[(poligon, bahan, tag, nama)]) dalam mm asli.
    potong = koordinat bidang potong (z untuk denah, y atau x untuk potongan), kotak = batas [x0,x1,y0,y1,z0,z1]"""
    u, v, d = (np.array(q, float) for q in (ARAH[arah] if isinstance(arah, str) else arah)); buang = set(buang) | SEMBUNYI
    c0 = None if potong is None else potong * d[np.argmax(np.abs(d))]; UV = np.stack([u, v], 1); depan, iris, bidang_ = [], [], []; miring = not isinstance(arah, str); kunci_arah = arah if isinstance(arah, str) else tuple(np.round(np.concatenate(arah), 4))
    for b in _bagian(M):
        if (b["tag"] in buang and b["tag"] != "lk") or (tag is not None and b["tag"] not in tag): continue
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
                if b["bahan"] == "settler" and n @ d > 0: n = -n
                if n @ d > -1e-3: continue
                g = _pol(f @ UV)
                if g is not None: grup.setdefault(tuple(np.round(n, 2)) + (round(float(n @ f[0]) / 2),), []).append((g, float((f @ d).min()), float((f @ d).mean()), f))
            for gs in grup.values(): depan.append((sum(q[2] for q in gs) / len(gs), unary_union([q[0] for q in gs]).buffer(0), b["bahan"], b["tag"], b["nama"])); bidang_.append(_datar(gs[0][3], UV, d) if miring else None)
        else:
            k = (b["k"], kunci_arah) if b["k"] and penuh else None
            if k and k in M._silang: g, o0 = M._silang[k]; w = (b["o"] - o0) @ UV; g = affinity.translate(g, *w)
            else:
                gs = [q for q in (_pol(f @ UV) for f in F if (np.cross(f[1] - f[0], f[2] - f[1]) @ d) < 0 or len(f) > 4 or not penuh) if q is not None]
                if not gs: continue
                g = unary_union([q.buffer(.4, join_style=2) for q in gs]).simplify(.5)
                if k: M._silang[k] = (g, b["o"])
            depan.append((max(z0, c0 if c0 is not None else -1e18), g, b["bahan"], b["tag"], b["nama"])); bidang_.append(_datar(np.vstack(F), UV, d) if miring else None)
    iu = sorted(range(len(depan)), key=lambda i: depan[i][0]); depan = [depan[i] for i in iu]; bidang_ = [bidang_[i] for i in iu]; G = [q[1] for q in depan]; muka = [q[0] for q in iris]; batas = None
    if kotak is not None:
        k = np.array([[kotak[i], kotak[2 + j], kotak[4 + l]] for i in (0, 1) for j in (0, 1) for l in (0, 1)]) @ UV; batas = box(*k.min(0), *k.max(0))
    if muka: potong_u = unary_union(muka).buffer(.3)
    T = STRtree(G) if G else None; bel = []
    for i, (z, g, bh, tg, nm) in enumerate(depan):
        n = [j for j in T.query(g) if j != i and (miring or j < i) and depan[j][3] not in tembus]
        if miring: n = [j for j in n if _di_depan(G[j], bidang_[j], g, bidang_[i], j < i)]
        if n: g = _kurang(g, unary_union([G[j] for j in n]))
        if muka: g = g.difference(potong_u)
        if batas is not None: g = g.intersection(batas)
        if g.area > 60: bel.append((g, bh, tg, nm))
    if batas is not None: iris = [(g.intersection(batas), *r) for g, *r in iris]; iris = [q for q in iris if q[0].area > 20]
    return dict(potong=iris, belakang=bel, batas=batas)


def _datar(P, UV, d):
    """kedalaman sebagai fungsi letak di gambar: z = a u + b v + c, pas untuk bidang datar dan mendekati untuk pipa"""
    q = P @ UV; z = P @ d; m = q.mean(0); k, *_ = np.linalg.lstsq(np.c_[q - m, np.ones(len(q))], z, rcond=1e-6); return k[0], k[1], k[2] - k[0] * m[0] - k[1] * m[1]


def _di_depan(g, p, h, q, seri):
    """apakah bidang g (kedalaman p) menutupi h (kedalaman q) di tempat keduanya bertumpuk"""
    if not g.intersects(h): return False
    w = g.intersection(h)
    if w.area < 1: return False
    w = w.representative_point(); e = (p[0] - q[0]) * w.x + (p[1] - q[1]) * w.y + p[2] - q[2]; return seri if abs(e) < 1 else e < 0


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


def irisan(M, arah, c, tag, kotak=None):
    """irisan benda bertanda tag dengan bidang potong: [(poligon, nama)]"""
    u, v, d = (np.array(q, float) for q in (ARAH[arah] if isinstance(arah, str) else arah)); c0 = c * d[np.argmax(np.abs(d))]; UV = np.stack([u, v], 1); o = []
    for b in _bagian(M):
        if b["tag"] != tag or (kotak is not None and any(b["hi"][i] < kotak[2 * i] or b["lo"][i] > kotak[2 * i + 1] for i in range(3))): continue
        z0, z1 = float(np.minimum(b["lo"] * d, b["hi"] * d).sum()), float(np.maximum(b["lo"] * d, b["hi"] * d).sum())
        if z0 < c0 - .01 and z1 > c0 + .01:
            g = _iris(b["F"], d, c0, UV)
            if g is not None and not g.is_empty: o.append((g, b["nama"]))
    if kotak is not None:
        k = np.array([[kotak[i], kotak[2 + j], kotak[4 + l]] for i in (0, 1) for j in (0, 1) for l in (0, 1)]) @ UV; w = box(*k.min(0), *k.max(0)); o = [(g.intersection(w), n) for g, n in o]; o = [q for q in o if not q[0].is_empty]
    return o


POLA = {"bata": "bata", "sirtu": "sirtu", "adukan": "adukan", "beton2": "isian", "settler": "miring"}
JAUH = {"beton": (225, 226, 225), "beton2": (230, 231, 229), "bata": (238, 219, 211), "mediaae": (211, 224, 232), "mediaan": (221, 218, 227), "settler": (194, 221, 237), "putih": (243, 244, 244), "kuning": (241, 221, 160), "sekat": (236, 241, 240), "galv": (232, 235, 236), "frp": (170, 193, 217), "baja": (214, 218, 221), "hitam": (176, 180, 184), "karet": (190, 193, 197), "adukan": (237, 231, 221)}
def warna_benda(bh): return JAUH.get(bh) or pucat(WARNA.get(bh, "#999999"))


def gambar(l, hasil, ke, garis_belakang="tipis", antara=None, air=()):
    """tulis hasil lihat() ke lembar; ke = fungsi (u, v) -> kertas, berisi atribut s, dx, dy; air = poligon air yang digambar tembus di atas benda di belakangnya"""
    s, dx, dy = ke.s, ke.dx, ke.dy; A = lambda g: affinity.affine_transform(g, [s, 0, 0, s, dx, dy])
    for g, bh, tg, nm in reversed(hasil["belakang"]):
        g = A(g).simplify(.012)
        if bh == "settler" and g.area > .5: x0, y0, x1, y1 = g.bounds; l.bidang(g, warna_benda(bh), garis_belakang, TEPI); [l.garis(q, "tipis", (120, 158, 182), lapis="HATCH") for i in range(1, int((y1 - y0) / (100 * s)) + 1) for q in _garis(LineString([(x0, y0 + i * 100 * s), (x1, y0 + i * 100 * s)]).intersection(g))]
        elif g.area > .02: l.bidang(g, warna_benda(bh), garis_belakang, TEPI if bh not in ("mediaan", "mediaae") else (150, 166, 178))
    if antara: antara()
    # beton yang terpotong digabung supaya tidak ada garis sambungan
    kel = {}
    for g, bh, tg, nm in hasil["potong"]:
        k = "beton" if tg in BETON else nm + bh if tg not in ("media", "settler") else tg + bh; kel.setdefault(k, [[], bh, tg, nm])[0].append(g)
    P = unary_union([g for gs, *_ in kel.values() for g in gs]).buffer(.5) if kel else None
    for g in air:
        if P is not None: g = g.difference(P)
        l.bidang(A(g), AIR, 0, tembus=AIR_TEMBUS)
    if hasil.get("settler"): hasil["settler"](l, A, s, P)
    urut = sorted(kel.items(), key=lambda q: q[1][2] in BETON)
    for k, (gs, bh, tg, nm) in urut:
        g = A(unary_union([q.buffer(.6 if tg in ("media", "settler") else .05, join_style=2) for q in gs])); cor = tg in BETON or (bh == "beton" and tg != "isi"); pola = None if cor else "sirtu" if "sirtu" in bh else POLA.get(bh)
        if nm.startswith("Kerucut"):      # rolag bata setebal 11 cm di muka, di belakangnya sirtu-semen
            w = unary_union(gs); x0, y0, x1, y1 = w.bounds; kosong = box(x0 + 2, y0, x1 - 2, y1 + 800).difference(w.buffer(1)); isian = A(w.difference(kosong.buffer(110))); l.bidang(g, ISI["bata"], "sedang", WARNA_DASAR); l.arsir(g.difference(isian), "bata"); l.bidang(isian, ISI["sirtu"], "sedang", WARNA_DASAR); l.arsir(isian, "sirtu"); continue
        isi = ISI["lk"] if tg == "lk" else ISI["beton"] if cor else ISI.get(pola) or warna_benda(bh); l.bidang(g, isi, "potong" if cor else "sedang", WARNA_DASAR)
        if pola: l.arsir(g, pola)


def settler(t, arah, r):
    """tube settler di potongan: lembar miring 60 derajat bila dipotong memanjang, kotak-kotak bila melintang"""
    m = arah in ("selatan", "utara"); u = ARAH[arah][0][0 if m else 1]; a, b = sorted((t[0] * u, t[1] * u) if m else (t[2] * u, t[3] * u)); z0, z1 = t[4], t[5]
    def f(l, A, s, P):
        g = box(a, z0, b, z1)
        if r.get("batas") is not None: g = g.intersection(r["batas"])
        if g.is_empty: return
        bg = unary_union([q for q, bh, tg, nm in r["belakang"] if tg in ("limbah", "udara", "lumpur", "filter")] or [box(0, 0, 0, 0)]).buffer(0); g = g.difference(bg.intersection(g))
        if P is not None: g = g.difference(P)
        l.bidang(A(g), (188, 218, 236), "tipis", TEPI, tembus=.75); L = []; d = (z1 - z0) / math.tan(math.radians(60)) * (-u if m else 0); j = 100 if m else 120
        for i in range(int((b - a + abs(d)) / j) + 2): x = min(a, a - d) + i * j; L.append(LineString([(x, z0), (x + d, z1)]))
        if not m: L += [LineString([(a, z0 + i * 145), (b, z0 + i * 145)]) for i in range(1, 6)]
        for q in L: [l.garis(w, "tipis", (120, 158, 182), lapis="HATCH") for w in _garis(affinity.affine_transform(q.intersection(g), [s, 0, 0, s, *A(box(0, 0, 1, 1)).bounds[:2]]))]
    return f


class Ke:
    """pindah dari mm asli ke mm kertas"""
    def __init__(self, s, dx, dy): self.s, self.dx, self.dy = s, dx, dy
    def __call__(self, u, v): return self.s * u + self.dx, self.s * v + self.dy


SKALA = [5, 10, 20, 25, 50, 75, 100, 125, 150, 200, 250, 300, 400, 500]
def pas(batas, area, maks=None):
    """skala baku terbesar yang muat; gambar diletakkan di tengah area. batas (u0,v0,u1,v1) mm, area kertas"""
    w, h = batas[2] - batas[0], batas[3] - batas[1]; W, H = area[2] - area[0], area[3] - area[1]
    n = next((q for q in SKALA if w / q <= W and h / q <= H and (maks is None or q >= maks)), SKALA[-1]); s = 1 / n
    return Ke(s, (area[0] + area[2]) / 2 - s * (batas[0] + batas[2]) / 2, (area[1] + area[3]) / 2 - s * (batas[1] + batas[3]) / 2), n


def pas_bebas(batas, area):
    """skala bebas yang paling besar, untuk gambar tanpa skala"""
    s = min((area[2] - area[0]) / (batas[2] - batas[0]), (area[3] - area[1]) / (batas[3] - batas[1])); return Ke(s, (area[0] + area[2]) / 2 - s * (batas[0] + batas[2]) / 2, (area[1] + area[3]) / 2 - s * (batas[1] + batas[3]) / 2), 1 / s
