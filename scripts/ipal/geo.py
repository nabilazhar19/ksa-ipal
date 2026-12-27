"""Geometri dasar (mm). Semua bentuk disimpan sebagai daftar muka, jadi bisa digambar di SketchUp, PDF, dan pratinjau
tanpa menghitung ulang. X = barat ke timur, Y = selatan ke utara, Z = 0 di muka tanah."""
import math
import numpy as np


# ---------- vektor ----------
def tambah(a, b): return [a[i] + b[i] for i in range(3)]
def kurang(a, b): return [a[i] - b[i] for i in range(3)]
def kali(a, s): return [a[i] * s for i in range(3)]
def titik(a, b): return sum(a[i] * b[i] for i in range(3))
def silang(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
def panjang(a): return math.sqrt(titik(a, a))
def satuan(a):
    p = panjang(a)
    return [q / p for q in a]
def jarak(a, b): return panjang(kurang(a, b))


def normal(f):
    n = [0.0, 0.0, 0.0]
    for i in range(len(f)):
        c = silang(f[i], f[(i + 1) % len(f)])
        n = tambah(n, c)
    p = panjang(n)
    return [q / p for q in n] if p > 1e-9 else [0, 0, 0]


def luas(f):
    n = [0.0, 0.0, 0.0]
    for i in range(len(f)):
        n = tambah(n, silang(f[i], f[(i + 1) % len(f)]))
    return panjang(n) / 2


def volume(muka):
    """volume benda tertutup dengan muka menghadap keluar (mm3)"""
    v = 0.0
    for f in muka:
        for i in range(1, len(f) - 1):
            v += titik(f[0], silang(f[i], f[i + 1])) / 6
    return v


# ---------- balok gabungan ----------
def _sumbu(kotak, i): return sorted({round(float(b[2 * i + k]), 3) for b in kotak for k in (0, 1)})


def isi_grid(tambahan, lubang):
    semua = list(tambahan) + list(lubang)
    ax = [_sumbu(semua, i) for i in range(3)]
    g = np.zeros([len(a) - 1 for a in ax], bool)
    def irisan(b):
        return tuple(slice(np.searchsorted(ax[i], round(float(b[2 * i]), 3)), np.searchsorted(ax[i], round(float(b[2 * i + 1]), 3))) for i in range(3))
    for b in tambahan: g[irisan(b)] = True
    for b in lubang: g[irisan(b)] = False
    return ax, g


def balok(tambahan, lubang=()):
    """gabungan kotak [x0,x1,y0,y1,z0,z1] dikurangi kotak lain -> (muka, volume mm3)"""
    ax, g = isi_grid(tambahan, lubang)
    d = [np.diff(a) for a in ax]
    vol = float(np.einsum('i,j,k,ijk->', d[0], d[1], d[2], g.astype(float)))
    muka = []
    n = g.shape
    for i, j, k in np.argwhere(g):
        x0, x1, y0, y1, z0, z1 = ax[0][i], ax[0][i + 1], ax[1][j], ax[1][j + 1], ax[2][k], ax[2][k + 1]
        if i == 0 or not g[i - 1, j, k]: muka.append([[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]])
        if i == n[0] - 1 or not g[i + 1, j, k]: muka.append([[x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1]])
        if j == 0 or not g[i, j - 1, k]: muka.append([[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]])
        if j == n[1] - 1 or not g[i, j + 1, k]: muka.append([[x0, y1, z0], [x0, y1, z1], [x1, y1, z1], [x1, y1, z0]])
        if k == 0 or not g[i, j, k - 1]: muka.append([[x0, y0, z0], [x0, y1, z0], [x1, y1, z0], [x1, y0, z0]])
        if k == n[2] - 1 or not g[i, j, k + 1]: muka.append([[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]])
    return muka, vol


def di_dalam(p, tambahan, lubang=()):
    f = lambda b: b[0] < p[0] < b[1] and b[2] < p[1] < b[3] and b[4] < p[2] < b[5]
    return any(map(f, tambahan)) and not any(map(f, lubang))


def kotak(x0, x1, y0, y1, z0, z1): return balok([[x0, x1, y0, y1, z0, z1]])[0]


# ---------- benda bebas ----------
def _dalam_muka(q, f, n):
    u = max(range(3), key=lambda i: abs(n[i]))
    a, b = [i for i in range(3) if i != u]
    c = False
    for i in range(len(f)):
        p, s = f[i], f[(i + 1) % len(f)]
        if (p[b] > q[b]) != (s[b] > q[b]) and q[a] < (s[a] - p[a]) * (q[b] - p[b]) / (s[b] - p[b]) + p[a]: c = not c
    return c


def hadapkan(muka):
    """balik muka yang menghadap ke dalam; benda harus tertutup"""
    ar = [0.1371, 0.2913, 0.9468]
    ns = [normal(f) for f in muka]
    def dalam(q):
        c = 0
        for f, n in zip(muka, ns):
            d = titik(n, ar)
            if abs(d) < 1e-9: continue
            t = titik(n, kurang(f[0], q)) / d
            if t > 0 and _dalam_muka(tambah(q, kali(ar, t)), f, n): c += 1
        return c % 2 == 1
    out = []
    for f, n in zip(muka, ns):
        # titik di dalam segitiga pertama yang benar-benar ada di muka (muka bisa cekung)
        for i in range(len(f)):
            t = [f[i - 1], f[i], f[(i + 1) % len(f)]]
            c = [t[0][k] * .31 + t[1][k] * .42 + t[2][k] * .27 for k in range(3)]
            if luas(t) > 1 and _dalam_muka(c, f, n): break
        out.append(f[::-1] if dalam(tambah(c, kali(n, 0.5))) else f)
    return out


def bidang_miring(alas, z_bawah, z_atas):
    """prisma tegak: alas daftar [x,y] berlawanan jarum jam, z_atas fungsi atau angka"""
    za = z_atas if callable(z_atas) else (lambda x, y: z_atas)
    zb = z_bawah if callable(z_bawah) else (lambda x, y: z_bawah)
    n = len(alas)
    b = [[x, y, zb(x, y)] for x, y in alas]
    a = [[x, y, za(x, y)] for x, y in alas]
    return [b[::-1], a] + [[b[i], b[(i + 1) % n], a[(i + 1) % n], a[i]] for i in range(n)]


# ---------- pipa dan tabung ----------
def _basis(d):
    r = [1, 0, 0] if abs(d[2]) > 0.95 else [0, 0, 1]
    a = satuan(silang(d, r))
    return a, silang(d, a)


def tabung(titik2, od, radius=None, n=14):
    """sapuan lingkaran sepanjang titik; belokan dibulatkan"""
    radius = od if radius is None else radius
    p = [list(map(float, t)) for t in titik2]
    jl = [p[0]]
    for i in range(1, len(p) - 1):
        u, v = kurang(p[i - 1], p[i]), kurang(p[i + 1], p[i])
        l = min(radius, panjang(u) * .45, panjang(v) * .45)
        a, b = tambah(p[i], kali(satuan(u), l)), tambah(p[i], kali(satuan(v), l))
        for k in range(5):
            t = k / 4
            jl.append([(1 - t) ** 2 * a[c] + 2 * t * (1 - t) * p[i][c] + t * t * b[c] for c in range(3)])
    jl.append(p[-1])
    d0 = satuan(kurang(jl[1], jl[0]))
    e1, e2 = _basis(d0)
    cincin = [[[jl[0][c] + od / 2 * (math.cos(2 * math.pi * k / n) * e1[c] + math.sin(2 * math.pi * k / n) * e2[c]) for c in range(3)] for k in range(n)]]
    for i in range(1, len(jl)):
        d = satuan(kurang(jl[i], jl[i - 1]))
        nn = satuan(tambah(d, satuan(kurang(jl[i + 1], jl[i])))) if i < len(jl) - 1 else d
        cincin.append([tambah(q, kali(d, titik(kurang(jl[i], q), nn) / titik(d, nn))) for q in cincin[-1]])
    muka = []
    for a, b in zip(cincin, cincin[1:]):
        for k in range(n):
            j = (k + 1) % n
            muka.append([a[k], b[k], b[j], a[j]])
    muka.append(cincin[0]); muka.append(cincin[-1][::-1])
    return muka if volume(muka) > 0 else [f[::-1] for f in muka]


def silinder(x, y, z0, z1, d, n=24): return tabung([[x, y, z0], [x, y, z1]], d, n=n)


def putar(x, y, profil, n=24):
    """benda putar tegak dari profil [(jari-jari, z), ...]"""
    r = [[[x + q * math.cos(2 * math.pi * k / n), y + q * math.sin(2 * math.pi * k / n), z] for k in range(n)] for q, z in profil]
    m = [[a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]] for a, b in zip(r, r[1:]) for k in range(n)]
    m += [r[0][::-1], r[-1]]
    return m if volume(m) > 0 else [f[::-1] for f in m]


# ---------- transformasi: sumbu lokal x,y,z ke dunia ----------
def pindah(f, o, x=(1, 0, 0), z=(0, 0, 1)):
    y = silang(z, x)
    return [[o[c] + q[0] * x[c] + q[1] * y[c] + q[2] * z[c] for c in range(3)] for q in f]


# ---------- irisan ----------
def iris(muka, sumbu, c):
    """potongan benda pada bidang sumbu=c -> daftar segmen [(u,v),(u,v)] ; u,v = dua sumbu sisanya (urut x,y,z)"""
    s = 'xyz'.index(sumbu); u, v = [i for i in range(3) if i != s]
    seg = []
    for f in muka:
        for i in range(1, len(f) - 1):
            t = [f[0], f[i], f[i + 1]]
            d = [q[s] - c for q in t]
            d = [1e-4 if abs(q) < 1e-4 else q for q in d]
            if min(d) > 0 or max(d) < 0: continue
            r = []
            for a in range(3):
                b = (a + 1) % 3
                if d[a] * d[b] < 0:
                    k = d[a] / (d[a] - d[b])
                    r.append((round(t[a][u] + (t[b][u] - t[a][u]) * k, 2), round(t[a][v] + (t[b][v] - t[a][v]) * k, 2)))
            if len(r) == 2 and r[0] != r[1]: seg.append(r)
    return seg


def poligon(seg):
    """segmen irisan -> poligon shapely (aturan genap-ganjil)"""
    from shapely.geometry import LineString, Polygon
    from shapely.ops import polygonize, unary_union
    if not seg: return Polygon()
    hasil = []
    for p in polygonize(unary_union([LineString(s) for s in seg])):
        q = p.representative_point()
        n = sum(1 for a, b in seg if (a[1] > q.y) != (b[1] > q.y) and q.x < (b[0] - a[0]) * (q.y - a[1]) / (b[1] - a[1]) + a[0])
        if n % 2: hasil.append(p)
    return unary_union(hasil) if hasil else Polygon()
