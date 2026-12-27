"""Gambar pratinjau 3D (PNG) langsung dari model data, tanpa SketchUp. Dipakai untuk memeriksa bentuk sebelum dan sesudah masuk SketchUp."""
import numpy as np
from .geo import normal, pindah
from .tata import WARNA


def _rgb(k): c = WARNA.get(k, "#999999"); return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float)


def muka_semua(M, buang=(), hanya=None):
    ok = lambda t: t not in buang and (hanya is None or t in hanya)
    for b in M.benda:
        if ok(b["tag"]):
            for g in b["bagian"]:
                for f in g["muka"]: yield f, g["bahan"], b["tag"]
    for q in M.pasang:
        if ok(q["tag"]):
            for bahan, muka in M.definisi[q["definisi"]]["bagian"]:
                for f in muka: yield pindah(f, q["o"], q["x"], q["z"]), bahan or q["bahan"] or "abu", q["tag"]


def gambar(M, file, mata=(-0.55, -0.72, 0.62), buang=("tanah", "air", "label", "lk"), hanya=None, lebar=1500, potong=None):
    """mata = arah dari benda ke mata; potong = (sumbu, batas, 'bawah'/'atas') membuang muka di luar batas"""
    from PIL import Image
    e = np.array(mata, float); e /= np.linalg.norm(e); kanan = np.cross([0, 0, 1], e); kanan /= np.linalg.norm(kanan); atas = np.cross(e, kanan)
    tri, warna = [], []; cahaya = np.array([-.35, -.6, .72])
    for f, b, t in muka_semua(M, buang, hanya):
        n = np.array(normal(f)); q = np.array(f, float)
        if potong is not None:
            s = "xyz".index(potong[0])
            if (q[:, s].mean() > potong[1]) == (potong[2] == "bawah"): continue
        if n @ e < 0:
            if t not in ("settler",) and potong is None: continue
            n = -n
        c = _rgb(b) * (.62 + .38 * max(0, float(n @ cahaya)))
        P = np.stack([q @ kanan, q @ atas, q @ e], 1)
        for i in range(1, len(P) - 1): tri.append(P[[0, i, i + 1]]); warna.append(c)
    T = np.array(tri); lo, hi = T[:, :, :2].min((0, 1)), T[:, :, :2].max((0, 1)); s = (lebar - 40) / (hi - lo)[0]; tinggi = int((hi - lo)[1] * s) + 40
    img = np.full((tinggi, lebar, 3), 255, np.uint8); zb = np.full((tinggi, lebar), -1e18)
    X = (T[:, :, 0] - lo[0]) * s + 20; Y = tinggi - 20 - (T[:, :, 1] - lo[1]) * s; Z = T[:, :, 2]
    x0 = np.floor(X.min(1)).astype(int); x1 = np.ceil(X.max(1)).astype(int) + 1; y0 = np.floor(Y.min(1)).astype(int); y1 = np.ceil(Y.max(1)).astype(int) + 1
    D = (Y[:, 1] - Y[:, 2]) * (X[:, 0] - X[:, 2]) + (X[:, 2] - X[:, 1]) * (Y[:, 0] - Y[:, 2])
    for i in np.nonzero(np.abs(D) > 1e-6)[0]:
        yy, xx = np.mgrid[y0[i]:y1[i], x0[i]:x1[i]]
        a = ((Y[i, 1] - Y[i, 2]) * (xx - X[i, 2]) + (X[i, 2] - X[i, 1]) * (yy - Y[i, 2])) / D[i]; b = ((Y[i, 2] - Y[i, 0]) * (xx - X[i, 2]) + (X[i, 0] - X[i, 2]) * (yy - Y[i, 2])) / D[i]; c = 1 - a - b
        z = a * Z[i, 0] + b * Z[i, 1] + c * Z[i, 2]; sl = (slice(y0[i], y1[i]), slice(x0[i], x1[i])); m = (a >= -.001) & (b >= -.001) & (c >= -.001) & (z > zb[sl])
        if m.any(): zb[sl][m] = z[m]; img[sl][m] = warna[i]
    # garis tepi dari lompatan kedalaman dan warna
    g = np.zeros_like(zb, bool); d = np.where(zb < -1e17, -1e5, zb); im = img.astype(int).sum(2)
    for ax in (0, 1):
        k = (np.abs(np.diff(d, axis=ax)) > 60) | (np.abs(np.diff(im, axis=ax)) > 45); g[(slice(1, None), slice(None)) if ax == 0 else (slice(None), slice(1, None))] |= k
    img[g] = (img[g] * .45).astype(np.uint8); Image.fromarray(img).save(file); return file
