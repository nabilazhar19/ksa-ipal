"""P&ID dari data yang sama dengan model: tiap simbol katup diambil dari daftar katup jaringan pipa. Katup yang tidak punya tempat di
diagram bawaan otomatis ditulis di baris jalur, jadi jumlah katup di P&ID selalu sama dengan model."""
import math
from .kanvas import Lembar, WARNA_DASAR, HUBUNG, LEMBUT
from ..geo import jarak

WP = dict(limbah=(120, 88, 62), udara=(58, 140, 178), lumpur=(176, 104, 40), filter=(52, 128, 88), klorin=(190, 160, 30), vent=(130, 136, 142))
UK = {21: '1/2"', 34: '1"', 48: '1-1/2"', 60: '2"', 89: '3"', 114: '4"', 165: '6"', 216: '8"'}
JENIS = {"valve": "Ball valve", "check": "Check valve", "gauge": "Manometer", "meter": "Meter air", "foot": "Foot valve"}


def _ke_ruas(p, a, c):
    d = [c[i] - a[i] for i in range(3)]; L = sum(q * q for q in d) or 1; t = max(0, min(1, sum((p[i] - a[i]) * d[i] for i in range(3)) / L)); return jarak(p, [a[i] + d[i] * t for i in range(3)])


def katup_per_jalur(M):
    """[(jalur, [katup...])] katup dipasangkan ke ruas pipa terdekat"""
    o = {id(n): (n, []) for n in M.jar.net}
    for k in M.jar.katup: r = min(M.jar.ruas, key=lambda r: _ke_ruas(k["p"], r["a"], r["c"])); o[id(r["n"])][1].append(k)
    return list(o.values())


def _simbol(l, j, x, y, tegak=False, sisi=1):
    W = WARNA_DASAR; P = (lambda a, b: (x + b, y + a)) if tegak else (lambda a, b: (x + a, y + b)); putih = (255, 255, 255)
    if j == "valve": l.garis([P(-1.9, 1.1), P(1.9, -1.1), P(1.9, 1.1), P(-1.9, -1.1)], "sedang", W, isi=putih, tutup=True); l.lingkar(x, y, .6, "sedang", W, W)
    elif j in ("check", "foot"): l.garis([P(-1.7, 1.1), P(1.7, 1.1), P(1.7, -1.1), P(-1.7, -1.1)], "sedang", W, isi=putih, tutup=True); l.garis([P(-1.7, -1.1), P(1.7, 1.1)], "sedang", W)
    elif j == "gauge": l.garis([(x, y), P(0, 3 * sisi)], "tipis", W); l.lingkar(*P(0, 5 * sisi), 2.2, "sedang", W, putih); l.teks(P(0, 5 * sisi)[0], P(0, 5 * sisi)[1] - .6, "PI", "kecil", "tengah", cek=False)
    elif j == "meter": l.lingkar(x, y, 2.6, "sedang", W, putih); l.teks(x, y - .6, "FQ", "kecil", "tengah", cek=False)


def _legenda(P, x, y):
    """arti simbol, kode, dan warna garis"""
    l = P.l; T = 5.6; l.garis([(x, y - 39), (x + 190, y - 39), (x + 190, y), (x, y)], "tipis", LEMBUT, tutup=True); l.teks(x + 3, y - 4.6, "LEGENDA", "label", tebal=True); tulis = lambda i, k, s: l.teks(x + (12, 75, 140)[k], y - 11 - i * T, s, "kecil")
    for i, (j, s) in enumerate((("valve", "V, ball valve: buka dan tutup aliran"), ("check", "CV, check valve: aliran satu arah"), ("foot", "FV, foot valve: klep di ujung pipa isap"), ("gauge", "PI, manometer: menunjukkan tekanan"), ("meter", "FQ, meter air: mencatat jumlah air"))): _simbol(l, j, x + (3 if j == "gauge" else 6), y - 10.4 - i * T, j == "gauge"); tulis(i, 0, s)
    X = x + 69; W = WARNA_DASAR; Y = lambda i: y - 10.4 - i * T
    l.lingkar(X, Y(0), 2.2, "sedang", W, (255, 255, 255)); l.garis([(X + 2, Y(0)), (X - 1, Y(0) + 1.7), (X - 1, Y(0) - 1.7)], "sedang", W, tutup=True)
    l.lingkar(X, Y(1), 2.2, "sedang", W, (255, 255, 255)); l.garis([(X - 1.55, Y(1) - 1.55), (X + 1.55, Y(1) + 1.55)], "sedang", W); l.garis([(X - 1.55, Y(1) + 1.55), (X + 1.55, Y(1) - 1.55)], "sedang", W)
    l.garis([(X - 4, Y(2) - .5), (X + 4, Y(2) - .5)], .3, WP["udara"]); [l.garis([(X + q - 1.4, Y(2) + .5), (X + q + 1.4, Y(2) + .5)], .45, W) for q in (-2.2, 2.2)]
    l.garis([(X - 4, Y(3) - 1.6), (X + 4, Y(3) - 1.6), (X + 4, Y(3) + 1.6), (X - 4, Y(3) + 1.6)], "tipis", LEMBUT, isi=(210, 216, 221), tutup=True); l.garis([(X - 4, Y(4)), (X + 4, Y(4))], "tipis", (120, 160, 185), [1.2, .8])
    for i, s in enumerate(("P, pompa", "B, blower: memasok udara", "DF, diffuser: gelembung udara di dasar bak", "Media sarang tawon: tempat tumbuh bakteri", "Muka air")): tulis(i, 1, s)
    for i, (w, s) in enumerate((("limbah", "Pipa air limbah"), ("udara", "Pipa udara"), ("lumpur", "Pipa lumpur"), ("filter", "Pipa filter dan cuci balik"), ("klorin", "Pipa klorin"))): P.pipa(w, (x + 128, Y(i)), (x + 137, Y(i))); tulis(i, 2, s)


class _P:
    def __init__(self, l, M): self.l, self.M = l, M; self.k = {q["kode"]: q for q in M.jar.katup}; self.pakai = []
    def pipa(self, tag, *pts, uk=None, panah=True, putus=None):
        w = WP[tag]; self.l.garis(pts, .3, w, putus, "MODEL")
        if panah:
            (x0, y0), (x1, y1) = pts[-2:]; L = math.dist((x0, y0), (x1, y1)); u, v = (x1 - x0) / L, (y1 - y0) / L; self.l.garis([(x1, y1), (x1 - 2.4 * u - .9 * v, y1 - 2.4 * v + .9 * u), (x1 - 2.4 * u + .9 * v, y1 - 2.4 * v - .9 * u)], 0, w, isi=w, tutup=True)
        if uk: x, y, s = uk; self.l.teks(x, y, s, "kecil", w=w)
    def katup(self, kode, x, y, tegak=False, sisi=1):
        """gambar simbol katup kalau katup itu memang ada di model"""
        if kode not in self.k: return False
        l = self.l; j = self.k[kode]["jenis"]; _simbol(l, j, x, y, tegak, sisi)
        d = 7.6 if j == "gauge" else 2.0 if j != "meter" else 3.4; t = "kecil"
        if tegak: l.teks(x + d * sisi, y - .6, kode, t, "kiri" if sisi > 0 else "kanan")
        else: l.teks(x, y + (d if sisi > 0 else -d - (2.4 if j == "gauge" else 1.2)), kode, t, "tengah")
        self.pakai.append(kode); return True
    def bak(self, x, y, w, h, nama, ket="", air=.82, sekat=None, xt=None):
        l = self.l; l.garis([(x, y), (x + w, y), (x + w, y + h * air), (x, y + h * air)], 0, isi=(222, 237, 246), tutup=True); l.garis([(x, y + h * air), (x + w, y + h * air)], "tipis", (120, 160, 185), [1.2, .8]); l.garis([(x, y + h), (x, y), (x + w, y), (x + w, y + h)], .3, WARNA_DASAR)
        yy = y + h + 6.2; xt = xt or x + w / 2
        l.teks(xt, yy, nama.upper(), "sub", "tengah", True)
        if ket: l.teks(xt, yy - 3, ket, "kecil", "tengah")
        if sekat:
            for f, a, b in sekat: l.garis([(x + w * f, y + h * a), (x + w * f, y + h * b)], .3, WARNA_DASAR)
    def alat(self, x, y, jenis, kode, ket="", r=3.2):
        l = self.l; W = WARNA_DASAR; putih = (255, 255, 255)
        if jenis == "pompa": l.lingkar(x, y, r, .2, W, putih); l.garis([(x + r * .9, y), (x - r * .45, y + r * .78), (x - r * .45, y - r * .78)], "sedang", W, tutup=True)
        elif jenis == "blower": l.lingkar(x, y, r, .2, W, putih); l.garis([(x - r * .7, y - r * .7), (x + r * .7, y + r * .7)], "sedang", W); l.garis([(x - r * .7, y + r * .7), (x + r * .7, y - r * .7)], "sedang", W)
        elif jenis == "tabung": l.garis([(x - r, y), (x + r, y), (x + r, y + 20), (x + r * .6, y + 22.5), (x - r * .6, y + 22.5), (x - r, y + 20)], .2, W, isi=(222, 231, 240), tutup=True); l.garis([(x - r, y + 5), (x + r, y + 5)], "tipis", W); l.garis([(x - r, y + 14), (x + r, y + 14)], "tipis", W)
        elif jenis == "tangki": l.garis([(x - r, y), (x + r, y), (x + r, y + 12), (x - r, y + 12)], .2, W, isi=(246, 242, 222), tutup=True)
        l.teks(x, y - (r + 2.6 if jenis in ("pompa", "blower") else 2.8), kode, "label", "tengah", True)
        if ket:
            for i, t in enumerate(ket.split("\n")): l.teks(x, y - (r + 5.4 if jenis in ("pompa", "blower") else 5.6) - i * 2.6, t, "kecil", "tengah")


def _f(v, n=1): return f"{v:.{n}f}".replace(".", ",")


def gambar(p, h, M):
    """-> daftar Lembar"""
    l = Lembar("PL-0101", "Diagram pipa dan instrumen (P&ID)", "Tanpa skala"); P = _P(l, M); E, V, A = h["E"], h["vol"], {a["kode"]: a for a in M.alat}
    if p["susunan"] == "bawaan": _bawaan(P, p, h, M, V)
    sisa = [(n, [k for k in ks if k["kode"] and k["kode"] not in P.pakai]) for n, ks in katup_per_jalur(M)]; bebas = p["susunan"] != "bawaan"
    if not bebas: sisa = [(n, ks) for n, ks in sisa if ks or n["nama"] in {q["nama"] for q in p["tambahan"].get("pipa", [])}]
    L = [l] if not bebas else []
    if not bebas and p["sistem"]["unit_depan"]: L.append(_unit_depan(p, h))
    if bebas: L.append(l); _alir(P, p, h, M)
    if sisa: L += _baris(p, M, sisa, P, "PL-0101A")
    L[0].teks(16, 14, "Garis cokelat: air limbah, oranye: lumpur, biru: udara, hijau: filter, kuning: klorin, abu: ventilasi. Panah = arah aliran." + ("" if bebas else f" Aliran {_f(h['Q'], 0) if h['Q'] == int(h['Q']) else _f(h['Q'])} m³/hari."), "label")
    for q in L: q.katup = sorted(P.pakai)
    return L


def _bawaan(P, p, h, M, V):
    l = P.l; D = h["D"]; Y = 196; H = 46; ada = lambda k: k in P.k; y0 = Y
    depan = p["sistem"]["unit_depan"]; x = 38
    P.pipa("limbah", (14, Y + 38), (x, Y + 38), uk=(14, Y + 39.2, "Dari unit depan, PL-0100" if depan else "Dari pipa tekan" if p["letak"].get("masuk") == "tidak ada" else "Air limbah masuk " + UK.get(p["pipa_masuk"].get("od", 114), '4"')))
    P.bak(38, Y, 24, H, "Pemisah lemak", f"{_f(V['gt'])} m³", sekat=[(.33, .25, 1), (.66, .25, 1)] if h["sekat_lemak"] == 2 else [(.5, .25, 1)]); P.pipa("limbah", (59, Y + 15), (59, Y + 35), (70, Y + 35), uk=(62.6, Y + 36, '6"'))
    P.bak(68, Y, 36, H, "Ekualisasi", f"{_f(V['eq'])} m³"); P.alat(96, Y + 6, "pompa", "", r=2.6); l.teks(91, Y + 5.4, "P-101", "label", "kanan", True)
    # tekan ke boks pembagi
    P.pipa("limbah", (96, Y + 8.6), (96, Y + 62), (104, Y + 62), panah=False); P.katup("CV-101", 96, Y + 20, True, -1); P.pipa("limbah", (104, Y + 62), (115, Y + 62), (115, Y + 57)); P.katup("V-101", 106, Y + 62)
    P.pipa("limbah", (96, Y + 62), (76, Y + 62), (76, Y + 40), uk=(77, Y + 58, "Balik ke ekualisasi")); P.katup("V-102", 86, Y + 62)
    l.garis([(108, Y + 58), (108, Y + 50), (126, Y + 50), (126, Y + 58)], .3, WARNA_DASAR); l.garis([(120, Y + 56), (120, Y + 50)], .2, WARNA_DASAR); l.teks(121.6, Y + 47, "BX-101", "kecil", "kanan"); l.teks(137, Y + 62.4, "BX-101 boks V-notch 60°", "label", tebal=True); l.teks(137, Y + 59.6, f"Setel air {h['vnotch']:.0f} mm di V = {_f(h['qf'])} m³/jam", "kecil")
    X = 112
    P.pipa("limbah", (123, Y + 50), (123, Y + 34)); P.bak(X, Y, 84, H, "Pra-sedimentasi dan anaerob", f"{_f(V['ps'])} m³ dan {_f(V['an'])} m³", .84, [(.29, .18, 1)], X + 58)
    l.garis([(X + 28, Y + 10), (X + 82, Y + 10), (X + 82, Y + 26), (X + 28, Y + 26)], "tipis", LEMBUT, isi=(206, 208, 210), tutup=True); l.teks(X + 55, Y + 17, "MEDIA SARANG TAWON", "kecil", "tengah")
    P.pipa("lumpur", (X + 18, Y + 3), (X + 18, Y + 72), (X + 26, Y + 72), uk=(X + 27, Y + 71.4, "Sedot truk tinja")); P.katup("V-104", X + 18, Y + 67, True)
    P.pipa("vent", (X + 30, Y + 40), (X + 30, Y + 56), uk=(X + 31.4, Y + 44, "Ventilasi"))
    Z = 208
    P.pipa("limbah", (X + 80, Y + 32), (X + 80, Y + 37), (Z + 5, Y + 37), (Z + 5, Y + 28), uk=(X + 85.2, Y + 38, '6"')); P.bak(Z, Y, 84, H, "Aerasi", f"{_f(V['ae'])} m³, {_f(h['blower']['udara'], 2)} m³ udara/menit", .8, [(.14, .22, 1)])
    l.garis([(Z + 16, Y + 12), (Z + 74, Y + 12), (Z + 74, Y + 26), (Z + 16, Y + 26)], "tipis", LEMBUT, isi=(214, 223, 230), tutup=True); l.teks(Z + 45, Y + 18, "MEDIA SARANG TAWON", "kecil", "tengah")
    S = 304
    P.pipa("limbah", (Z + 80, Y + 33.5), (S + 4, Y + 33.5), uk=(Z + 85.6, Y + 34.6, '4"')); P.bak(S, Y, 44, H, "Sedimentasi", f"{_f(V['sed'])} m³, tube settler", .78)
    l.garis([(S, Y + 16), (S + 16, Y), (S + 26, Y), (S + 44, Y + 16)], .2, WARNA_DASAR); [l.garis([(S + 16 + i * 3, Y + 20), (S + 19 + i * 3, Y + 27)], "tipis", WARNA_DASAR) for i in range(8)]
    # airlift
    P.pipa("lumpur", (S + 20, Y + 3), (S + 20, Y + 41), (Z + 8.8, Y + 41), (Z + 8.8, Y + 37)); P.katup("V-106", Z + 78, Y + 41); l.teks(S + 21.4, Y + 9, "Airlift 2\"", "kecil", w=WP["lumpur"])
    # udara
    B = 178; katA = [k for k in ("V-203", "V-204", "V-206", "V-207") if ada(k)]
    P.alat(330, B - 22, "blower", "B-101A"); P.alat(346, B - 22, "blower", "B-101B"); l.teks(338, B - 33.4, f"{_f(h['blower']['udara'], 2)} m³/menit, {h['blower']['tekanan']:.0f} mmAq, {_f(h['blower']['kw'])} kW", "kecil", "tengah")
    for xx, c, v in ((330, "CV-102", "V-201"), (346, "CV-103", "V-202")): P.pipa("udara", (xx, B - 18.8), (xx, B), panah=False); P.katup(c, xx, B - 13.5, True); P.katup(v, xx, B - 7, True)
    P.pipa("udara", (346, B), (Z + 24, B), panah=False); P.katup("PI-101", 312, B, False, -1); l.teks(312, B - 12.8, "Tekanan udara", "kecil", "tengah")
    for i, k in enumerate(katA): xx = Z + 24 + i * 24; P.pipa("udara", (xx, B), (xx, Y + 4), panah=False); P.katup(k, xx, B + 12, True); l.garis([(xx - 9, Y + 4), (xx + 9, Y + 4)], .3, WP["udara"]); [l.garis([(xx + q - 1.4, Y + 5), (xx + q + 1.4, Y + 5)], .45, WARNA_DASAR) for q in (-7, -2.4, 2.4, 7)]
    l.teks(Z + 41, Y + 7, f"DF-101, {h['diffuser']} buah", "kecil", "tengah"); P.pipa("udara", (300, B), (300, B + 6), (S + 24, B + 6), (S + 24, Y + 5), (S + 20.6, Y + 5)); P.katup("V-205", S + 24, B + 12, True)
    # ---- baris bawah: penampung, filter, klorin
    b = 88; P.pipa("limbah", (S + 40, Y + 31), (358, Y + 31), (358, 142), (30, 142), (30, b + 34), uk=(190, 143.2, 'Air dari talang sedimentasi 4"')); P.bak(18, b, 50, H - 2, "Penampung 1, 2", f"{_f(V['pn'])} m³ tiap ruang", .74, [(.5, 0, 1)], 47); l.teks(22, b + 3, "PN1", "kecil"); l.teks(47, b + 3, "PN2", "kecil")
    pasir, karbon = h["pasir"], h["karbon"]; yk = b + 12
    if pasir or karbon:
        ys = b - 14; P.pipa("filter", (28, b + 5), (28, b + 38), (12.5, b + 38), (12.5, ys), (84, ys), panah=False); P.katup("FV-301", 28, b + 9, True); l.garis([(56, b + 5), (56, ys - 10), (112, ys - 10)], .3, WP["filter"]); P.katup("V-303", 80, ys - 10, False, -1)
        P.pipa("filter", (84, ys), (96, ys)); P.katup("V-302", 74, ys); P.alat(99, ys, "pompa", "P-301A"); P.pipa("filter", (112, ys - 10), (117, ys - 10)); P.alat(120, ys - 10, "pompa", "P-301B"); l.garis([(88, ys), (88, ys - 10)], .3, WP["filter"]); P.katup("V-301", 88, ys - 5.2, True, -1)
        l.teks(126, ys - 19.8, f"{_f(h['pompa_filter']['debit'])} m³/jam, head {_f(h['pompa_filter']['head'])} m, {_f(h['pompa_filter']['kw'], 2)} kW", "kecil", "tengah")
        yt = b + 40; P.pipa("filter", (99, ys + 3.2), (99, yt), (150, yt), panah=False); P.katup("CV-301", 99, ys + 9, True, -1); P.katup("V-304", 99, ys + 16, True, -1); P.katup("PI-301", 99, ys + 38, True, -1)
        P.pipa("filter", (120, ys - 6.8), (120, b + 16), panah=False); P.katup("CV-302", 120, ys + 9, True); P.katup("V-308", 120, ys + 16, True); l.garis([(99, b + 16), (120, b + 16)], .3, WP["filter"]); P.katup("V-305", 109, b + 16)
        f1, f2 = 158, 206; xa = 150; P.pipa("filter", (xa, yt), (f1 - 2, yt), (f1 - 2, b + 36.5)); P.katup("V-306", 138, yt); P.alat(f1, b + 14, "tabung", "F-301" if pasir else "F-302", ("Filter pasir" if pasir else "Filter karbon") + f"\nFRP {h['filter'][0] * 1000:.0f} x {h['filter'][1] * 1000:.0f}", 6)
        akhir = f1
        if pasir and karbon: P.pipa("filter", (f1 + 2, b + 36.5), (f1 + 2, yt), (f2 - 2, yt), (f2 - 2, b + 36.5)); P.katup("V-307", 176, yt); P.alat(f2, b + 14, "tabung", "F-302", f"Filter karbon\nFRP {h['filter'][0] * 1000:.0f} x {h['filter'][1] * 1000:.0f}", 6); akhir = f2
        if ada("V-309"): P.pipa("filter", (120, b + 16), (140, b + 16), (140, b + 3.4), (190, b + 3.4), (190, yt), panah=False, uk=(141, b + 4.4, "Cuci balik")); P.katup("V-309", 190, b + 24, True)
        P.pipa("filter", (akhir + 2, b + 36.5), (akhir + 2, yt), (akhir + 24, yt), (akhir + 24, b + 42 + 4.6), (62, b + 46.4), (62, b + 30), uk=(75, b + 43.6, "Hasil filter ke PN2")); P.katup("V-310", akhir + 14, yt); P.katup("PI-303", akhir + 20, yt, False, -1)
        for f in ([f1, f2] if akhir == f2 else [f1]): P.pipa("filter", (f + 6, b + 32), (f + 11, b + 32), (f + 11, b - 1), panah=False)
        P.pipa("filter", (akhir + 11, b - 1), (150, b - 1), (150, b - 6), uk=(152, b - 4, "Buang cuci balik ke ekualisasi"))
    # klorin
    if p["sistem"]["klorin"]:
        P.alat(262, b + 14, "tangki", "D-401", "200 liter, P-401A/B", 7); P.pipa("klorin", (262, b + 26), (262, b + 49), (65, b + 49), (65, b + 30), uk=(240, b + 50, "Kaporit cair ke PN2"))
    # keluar
    yo = b + 24; xk = 290
    P.pipa("limbah", (66, b), (66, b - 38), (290, b - 38), (290, b + 10), (346, b + 10), panah=False); l.garis([(66, b), (66, b + 8)], .3, WP["limbah"])
    P.katup("V-401", 266, b - 38); P.katup("FQ-401", 290, b - 12, True, 1); l.teks(296, b - 16.4, "Meter model PDAM, water mur", "kecil"); P.pipa("limbah", (346, b + 10), (346, b - 10), (356, b - 10)); l.teks(356, b - 14, "KE BAK SIRAM" if p["buangan"]["tujuan"] == "irigasi" else "KE DRAINASE" if h["dasar_baku"].find("drainase") >= 0 else "KE BADAN AIR", "label", "kanan", True)
    l.garis([(330, b + 10), (330, b + 18), (326, b + 18), (326, b + 16)], .2, WP["limbah"]); l.teks(318, b + 20, "Lubang udara", "kecil"); l.garis([(312, b + 10), (312, b + 6)], .3, WP["limbah"]); l.teks(306, b + 3, "Kran sampel", "kecil"); l.teks(296, b + 12, "Leher naik, meter selalu penuh air", "kecil")
    _legenda(P, 16, 190)
    # mutu
    y = l.tabel(150, 42, [("Parameter", 26, "kiri"), ("Masuk", 18, "kanan"), ("Keluar (perkiraan)", 26, "kanan"), ("Batas", 16, "kanan")], [[k, _f(h["awal"].get(k, 0), 0), _f(h["akhir"].get(k, 0)), _f(h["batas"][k], 0) if k in h["batas"] else "-"] for k in ("BOD", "COD", "TSS", "NH3") if k in h["akhir"]], "kecil", 3.6)
    k = {"valve": 0, "check": 0, "foot": 0, "gauge": 0, "meter": 0}
    for q in M.jar.katup: k[q["jenis"]] = k.get(q["jenis"], 0) + 1
    l.tabel(256, 42, [("Simbol", 30, "kiri"), ("Jumlah", 16, "kanan")], [[JENIS.get(a, a), n] for a, n in k.items() if n], "kecil", 3.6)


def _alir(P, p, h, M):
    """diagram alir susunan bebas: bak berurutan dari kiri ke kanan, pipa bersebelahan langsung, sisanya lewat jalur di atas bak"""
    l = P.l; n = len(M.sel); kol = 5 if n <= 10 else 7 if n <= 14 else math.ceil(n / 2); W = 332 / kol; w = W * .66; H = 40; X0 = 40; Y = (186, 84) if n > kol else (150,)
    di = {s["id"]: i for i, s in enumerate(M.sel)}; pos = lambda i: (X0 + (i % kol) * W, Y[i // kol]); atas = {}; bawah = {}; slot = {}
    def tepi(i):
        k = slot[i] = slot.get(i, -1) + 1; x, _ = pos(i); return x + 2.2 + (k // 2) * 2.6 if k % 2 == 0 else x + w - 2.2 - (k // 2) * 2.6
    for i, s in enumerate(M.sel):
        x, y = pos(i); v = h["vol"].get(s["id"]); P.bak(x, y, w, H, s["nama"][:int(w / 1.75)], f"{_f(v)} m³" if v else "", .8 if s["air"] is not None else .02)
        if any(b["nama"] == f"Media sarang tawon {s['nama'].lower()}" for b in M.benda):
            l.garis([(x + 4, y + 11), (x + w - 4, y + 11), (x + w - 4, y + 22), (x + 4, y + 22)], "tipis", LEMBUT, isi=(210, 216, 221), tutup=True); l.teks(x + w / 2, y + 16, "MEDIA", "kecil", "tengah")
        dalam = []
        for a in p["tambahan"].get("alat", []):
            q = a["bentuk"][0]; u = q.get("ukuran"); c = u[:2] if q["jenis"] == "silinder" else ((u[0] + u[1]) / 2, (u[2] + u[3]) / 2) if q["jenis"] == "kotak" else q["titik"][0][:2]
            if s["x0"] < c[0] < s["x1"] and s["y0"] < c[1] < s["y1"]: dalam.append(a)
        for j, a in enumerate(dalam[:2]): l.lingkar(x + 9 + j * 16, y + 4.4, 2.4, .2, WARNA_DASAR, (255, 255, 255)); l.teks(x + 12.4 + j * 16, y + 3.6, a["kode"], "kecil")
    for q, ks in katup_per_jalur(M):
        A, B = di.get(q["dari"]), di.get(q["ke"]); t = q["tag"] if q["tag"] in WP else "vent"; ks = [k["kode"] for k in ks if k["kode"]]; uk = UK.get(q["od"], f"{q['od']} mm")
        def taruh(tetap, a, b, tegak=False):
            for j, k in enumerate(ks): z = a + (b - a) * (j + 1) / (len(ks) + 1); P.katup(k, *((tetap, z) if tegak else (z, tetap)), tegak)
        if t == "udara" and B is not None:
            x, y = pos(B); k = bawah[B] = bawah.get(B, -1) + 1; X = x + w * .5 + k * 9; P.pipa(t, (X, y - 24), (X, y + 4), panah=False, uk=(X + 1.2, y - 24, f"{q['dari'] or 'Blower'}, {uk}")); l.garis([(X - 8, y + 4), (X + 8, y + 4)], .35, WP[t]); taruh(X, y - 21, y - 1, True)
        elif A is not None and B == A + 1 and A // kol == B // kol and len(ks) <= 2:
            (xa, y), (xb, _) = pos(A), pos(B); m = slot[("c", A)] = slot.get(("c", A), -1) + 1; Z = y + H * .74 - m * 7; P.pipa(t, (xa + w - 2, Z), (xb + 3, Z), uk=(xa + w + 1, Z - 3, uk)); taruh(Z, xa + w, xb)
        elif A is not None and B is not None:
            xa, xb = tepi(A), tepi(B); ra, rb = Y[A // kol], Y[B // kol]; ka = atas[ra] = atas.get(ra, -1) + 1; Z = ra + H + 13 + ka * 7
            if ra == rb: P.pipa(t, (xa, ra + H * .7), (xa, Z), (xb, Z), (xb, ra + H * .7)); taruh(Z, min(xa, xb), max(xa, xb)); l.teks(min(xa, xb) + 1.4, Z + 1.2, uk, "kecil", w=WP[t])
            else:
                kb = atas[rb] = atas.get(rb, -1) + 1; zb = rb + H + 13 + kb * 7; mg = X0 + 332 - W + w + 8 + ka * 3; P.pipa(t, (xa, ra + H * .7), (xa, Z), (mg, Z), (mg, zb), (xb, zb), (xb, rb + H * .7)); l.teks(xb + 1.4, zb + 1.2, uk, "kecil", w=WP[t])
                if abs(mg - xa) > 12 * len(ks): taruh(Z, xa, mg)
                else: taruh(zb, xb, mg)
        elif B is not None:
            x, y = pos(B)
            if B % kol == 0: Z = y + H * .86; P.pipa(t, (15, Z), (x + 3, Z)); l.teks(15, Z + 1.4, (q["dari"] or q["nama"])[:14], "kecil", w=WP[t]); l.teks(15, Z - 3, uk, "kecil", w=WP[t]); taruh(Z, 15, x)
            else: X = tepi(B); P.pipa(t, (X, y + H + 16), (X, y + H * .7), uk=(X + 1.2, y + H + 14, (q["dari"] or q["nama"])[:18])); taruh(X, y + H, y + H + 14, True)
        elif A is not None:
            x, y = pos(A)
            if A % kol == kol - 1 or A == n - 1: Z = y + H * .5; xx = min(x + w + 24, 366); P.pipa(t, (x + w - 2, Z), (xx, Z)); l.teks(x + w + 1.2, Z - 4.6, f"{q['ke'] or q['nama']}, {uk}"[:16], "kecil", w=WP[t]); taruh(Z, x + w, xx)
            else: X = x + w * .8; P.pipa(t, (X, y + 4), (X, y - 18), uk=(X + 1.2, y - 17, (q["ke"] or q["nama"])[:18])); taruh(X, y - 14, y, True)
    bt = h["batas"]; l.tabel(16, 52, [("Parameter (mg/l)", 26, "kiri"), ("Masuk", 16, "kanan"), ("Keluar (perkiraan)", 26, "kanan"), ("Batas", 14, "kanan")], [[k, _f(h["awal"][k], 0), _f(h["akhir"][k]), _f(bt[k], 0) if k in bt else "-"] for k in list(h["awal"])[:7]], "kecil", 3.6)
    l.tabel(110, 52, [("Kode", 18, "kiri"), ("Alat", 46, "kiri"), ("Spesifikasi", 74, "kiri"), ("Jumlah", 14, "kanan")], [[a["kode"], a["nama"][:32], a["spek"][:50], a["jumlah"]] for a in M.alat[:9]], "kecil", 3.6)


def _unit_depan(p, h):
    """lembar sendiri untuk unit tambahan sebelum pemisah lemak (limbah non-domestik)"""
    l = Lembar("PL-0100", "P&ID unit depan", "Tanpa skala"); P = _P(l, type("K", (), {"jar": type("J", (), {"katup": []})})); U = p["sistem"]["unit_depan"]; W = 320 / len(U); w = min(60, W * .66); y = 150; H = 46; Z = y + 34
    P.pipa("limbah", (15, Z), (39, Z), uk=(15, Z + 1.4, "Air limbah masuk"))
    for i, u in enumerate(U):
        x = 36 + i * W; P.bak(x, y, w, H, u["nama"][:int(w / 1.75)], f"{u.get('menit', 0)} menit")
        if u.get("aduk"): m = x + w / 2; l.garis([(m, y + H + 2), (m, y + 12)], "sedang", WARNA_DASAR); l.garis([(m - 6, y + 12), (m + 6, y + 12)], .35, WARNA_DASAR); l.teks(m + 1.5, y + 22, f"MX-U{i + 1}", "kecil")
        for j, z in enumerate(u.get("dosing", [])): q = x + w * .3 + j * 12; P.pipa("klorin", (q, y - 14 - j * 6), (q, y + 6), uk=(q + 1.2, y - 14 - j * 6, f"D-U{i + 1}{j + 1} dosing {z}"))
        akhir = i == len(U) - 1; P.pipa("limbah", (x + w - 2, Z), ((x + W + 3) if not akhir else min(x + w + 24, 366), Z))
        if akhir: l.teks(x + w + 1.2, Z - 4.6, "Ke pemisah lemak", "kecil", w=WP["limbah"])
    b = h["baris"]; l.tabel(16, 90, [("Unit", 50, "kiri"), ("Waktu tinggal", 24, "kanan"), ("Pengaduk", 20, "tengah"), ("Dosing", 60, "kiri"), ("Penyisihan (asumsi)", 90, "kiri")], [[u["nama"], f"{u.get('menit', 0)} menit", "ya" if u.get("aduk") else "-", ", ".join(u.get("dosing", [])) or "-", ", ".join(f"{k} {v * 100:.0f}%" for k, v in u.get("sisih", {}).items()) or "-"] for u in U], "kecil", 3.8); return l


def _baris(p, M, jalur, P, no):
    """diagram per jalur: dipakai untuk susunan bebas dan jalur tambahan"""
    L = []; y = 0
    for i, (n, ks) in enumerate(jalur):
        if not L or y < 34:
            l = Lembar(no[:-1] + chr(65 + len(L)), "Diagram pipa per jalur", "Tanpa skala"); L.append(l); P.l = l; y = 268; l.teks(16, 280, "DIAGRAM PIPA PER JALUR", "judul", tebal=True)
        w = WP.get(n["tag"], (90, 90, 90)); l.teks(16, y + 1.4, n["nama"], "label", tebal=True); l.teks(16, y - 1.6, f"{UK.get(n['od'], str(n['od']) + ' mm')}, {n['len'] / 1000:.1f} m".replace(".", ","), "kecil")
        nm = {s["id"]: s["nama"] for s in M.sel}
        for x, s in ((92, n["dari"]), (300, n["ke"])): l.garis([(x, y - 3), (x + 50, y - 3), (x + 50, y + 3.6), (x, y + 3.6)], .2, WARNA_DASAR, tutup=True, isi=(236, 240, 243)); l.teks(x + 25, y - .4, (nm.get(s, s) or "-")[:34], "label", "tengah")
        P.pipa(n["tag"] if n["tag"] in WP else "vent", (142, y), (300, y))
        for j, k in enumerate(ks): P.katup(k["kode"], 142 + 158 * (j + 1) / (len(ks) + 1), y)
        y -= 12.5
    return L
