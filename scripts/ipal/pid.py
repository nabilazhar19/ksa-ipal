"""P&ID dari data yang sama dengan model: tiap simbol katup diambil dari daftar katup jaringan pipa. Katup yang tidak punya tempat di
diagram bawaan otomatis ditulis di baris jalur, jadi jumlah katup di P&ID selalu sama dengan model."""
import math
from .kanvas import Lembar, WARNA_DASAR, LEMBUT, PUTIH, ISI, TINGGI, besar, bungkus
from .geo import jarak

WP = dict(limbah=(150, 112, 82), udara=(84, 166, 208), lumpur=(205, 132, 66), filter=(72, 156, 112), klorin=(206, 172, 40), vent=(130, 136, 142))
UK = {21: '1/2"', 34: '1"', 48: '1-1/2"', 60: '2"', 89: '3"', 114: '4"', 165: '6"', 216: '8"'}
JENIS = {"valve": "Ball valve", "check": "Check valve", "gauge": "Manometer", "meter": "Meter air", "foot": "Foot valve"}


def _ke_ruas(p, a, c):
    d = [c[i] - a[i] for i in range(3)]; L = sum(q * q for q in d) or 1; t = max(0, min(1, sum((p[i] - a[i]) * d[i] for i in range(3)) / L)); return jarak(p, [a[i] + d[i] * t for i in range(3)])


def katup_per_jalur(M):
    """[(jalur, [katup...])] katup dipasangkan ke ruas pipa terdekat"""
    o = {id(n): (n, []) for n in M.jar.net}
    for k in M.jar.katup: r = min(M.jar.ruas, key=lambda r: _ke_ruas(k["p"], r["a"], r["c"])); o[id(r["n"])][1].append(k)
    return list(o.values())


class _P:
    def __init__(self, l, M): self.l, self.M = l, M; self.k = {q["kode"]: q for q in M.jar.katup}; self.pakai = []
    def pipa(self, tag, *pts, uk=None, panah=True, putus=None):
        w = WP[tag]; self.l.garis(pts, .35, w, putus, "MODEL")
        if panah:
            (x0, y0), (x1, y1) = pts[-2:]; L = math.dist((x0, y0), (x1, y1)); u, v = (x1 - x0) / L, (y1 - y0) / L; self.l.garis([(x1, y1), (x1 - 2.4 * u - .9 * v, y1 - 2.4 * v + .9 * u), (x1 - 2.4 * u + .9 * v, y1 - 2.4 * v - .9 * u)], 0, w, isi=w, tutup=True)
        if uk: x, y, s = uk; self.l.teks(x, y, s, 1.6)
    def katup(self, kode, x, y, tegak=False, sisi=1):
        """gambar simbol katup kalau katup itu memang ada di model"""
        if kode not in self.k: return False
        q = self.k[kode]; l = self.l; j = q["jenis"]; W = WARNA_DASAR; P = (lambda a, b: (x + b, y + a)) if tegak else (lambda a, b: (x + a, y + b))
        if j in ("valve", "check", "foot"):
            l.garis([P(-1.7, 1.2), P(-1.7, -1.2), P(1.7, 1.2), P(1.7, -1.2)], .18, W, isi=PUTIH, tutup=True, lapis="NOTASI")
            if j != "valve": l.lingkar(x, y, .5, .13, W, W)
        elif j == "gauge": l.garis([(x, y), P(0, 3 * sisi)], "tipis", (186, 120, 120), lapis="NOTASI"); m = P(0, 5 * sisi); l.lingkar(*m, 2.2, .18, (186, 120, 120), PUTIH); l.teks(m[0], m[1] - .6, "PI", 1.5, "tengah", cek=False)
        elif j == "meter": l.lingkar(x, y, 2.6, .18, W, PUTIH); l.teks(x, y - .8, "W", 1.9, "tengah", cek=False)
        d = 7.6 if j == "gauge" else 2.0 if j != "meter" else 3.4
        if tegak: l.teks(x + d * sisi, y - .6, kode, 1.45, "kiri" if sisi > 0 else "kanan")
        else: l.teks(x, y + (d if sisi > 0 else -d - 1.2), kode, 1.45, "tengah")
        self.pakai.append(kode); return True
    def bak(self, x, y, w, h, nama, ket="", air=.82, sekat=None, xt=None):
        """bak gaya P&ID: air biru muda, kode tebal dan nama di bawah bak (nama ditulis "KODE|Nama")"""
        l = self.l; l.garis([(x, y), (x + w, y), (x + w, y + h * air), (x, y + h * air)], 0, isi=(226, 238, 244), tutup=True); l.garis([(x, y + h * air), (x + w, y + h * air)], "sedang", WP["udara"]); l.garis([(x, y + h), (x, y), (x + w, y), (x + w, y + h)], .4, WARNA_DASAR, lapis="GARIS POTONG")
        kode, _, nm = nama.rpartition("|"); xt = xt or x + w / 2; l.teks(xt, y - 4, kode or nm, 2.2, "tengah", True); b = (bungkus(nm, 1.75, w + 14) if kode else []) + ([ket] if ket else []); [l.teks(xt, y - 7.4 - i * 2.9, t, 1.75, "tengah") for i, t in enumerate(b)]
        if sekat:
            for f, a, b in sekat: l.garis([(x + w * f, y + h * a), (x + w * f, y + h * b)], .3, WARNA_DASAR)
    def alat(self, x, y, jenis, kode, ket="", r=3.2):
        l = self.l; W = WARNA_DASAR; putih = (255, 255, 255)
        if jenis == "pompa": l.lingkar(x, y, r, .2, W, putih); l.garis([(x + r * .9, y), (x - r * .45, y + r * .78), (x - r * .45, y - r * .78)], "sedang", W, tutup=True)
        elif jenis == "mixer": l.lingkar(x, y, r, .2, W, putih)
        elif jenis == "blower": l.lingkar(x, y, r, .2, W, putih); l.garis([(x - r * .7, y - r * .7), (x + r * .7, y + r * .7)], "sedang", W); l.garis([(x - r * .7, y + r * .7), (x + r * .7, y - r * .7)], "sedang", W)
        elif jenis == "tabung": l.garis([(x - r, y), (x + r, y), (x + r, y + 20), (x + r * .6, y + 22.5), (x - r * .6, y + 22.5), (x - r, y + 20)], .2, W, isi=(222, 231, 240), tutup=True); l.garis([(x - r, y + 5), (x + r, y + 5)], "tipis", W); l.garis([(x - r, y + 14), (x + r, y + 14)], "tipis", W)
        elif jenis == "tangki": l.garis([(x - r, y), (x + r, y), (x + r, y + 12), (x - r, y + 12)], .2, W, isi=(246, 242, 222), tutup=True)
        if not kode: return
        l.teks(x, y - (r + 2.6 if jenis in ("pompa", "blower") else 2.8), kode, "label", "tengah", True)
        if ket:
            for i, t in enumerate(ket.split("\n")): l.teks(x, y - (r + 5.4 if jenis in ("pompa", "blower") else 5.6) - i * 2.6, t, "kecil", "tengah")


def _f(v, n=1): return f"{v:.{n}f}".replace(".", ",")


def gambar(p, h, M):
    """-> daftar Lembar"""
    l = Lembar("PL-0101", "Diagram pipa dan instrumen (P&ID)", "Tanpa skala"); P = _P(l, M); E, V, A = h["E"], h["vol"], {a["kode"]: a for a in M.alat}
    from .gambar_pl import Perpipaan; from .gambar import susun_ruang; S = type("R", (Perpipaan,), {})(); S.p, S.h, S.M, S.ruang = p, h, M, susun_ruang(p, M)
    if p["susunan"] == "bawaan": _bawaan(P, p, h, M, V, S)
    sisa = [(n, [k for k in ks if k["kode"] and k["kode"] not in P.pakai]) for n, ks in katup_per_jalur(M)]; bebas = p["susunan"] != "bawaan"
    if not bebas: sisa = [(n, ks) for n, ks in sisa if ks or n["nama"] in {q["nama"] for q in p["tambahan"].get("pipa", [])}]
    L = [l] if not bebas else []
    if not bebas and p["sistem"]["unit_depan"]: L.append(_unit_depan(p, h, {r["nama"].upper(): r["kode"] for r in S.ruang}))
    if bebas: L.append(l); _alir(P, p, h, M, {r["id"]: r["kode"] for r in S.ruang}); sisa = [(n, k2) for n, ks in sisa if (k2 := [k for k in ks if k["kode"] not in P.pakai])]
    if sisa: L += _baris(p, M, sisa, P, "PL-0101A")
    for q in L: q.katup = sorted(P.pakai)
    return L


def _bawaan(P, p, h, M, V, S):
    """diagram susunan bawaan: letak tetap, isi mengikuti alat, katup, dan angka yang ada"""
    l = P.l; W = WARNA_DASAR; WU, WS_ = WP["udara"], (186, 120, 120); si = p["sistem"]; G = l.garis; K = lambda *a, t=.13, isi=None, w=W: G(a, t, w, isi=isi, tutup=True, lapis="HATCH"); R = {r["id"]: r for r in S.ruang}; ada = lambda k: k in P.k; X = 6; uk = lambda n: UK.get(next((q["od"] for q in M.jar.net if n in q["nama"].lower()), 0), "").replace("1-1/2", "1½"); T = lambda x, y, s, t=1.8, r="kiri", b=False, **k: l.teks(x + X, y, s, t, r, b, **k); pipa = lambda tag, *pts, panah=True, putus=None: P.pipa(tag, *[(a + X, b) for a, b in pts], panah=panah, putus=putus); kt = lambda k, x, y, **o: P.katup(k, x + X, y, **o); kode = lambda i: R[i]["kode"][2:] if i in R else ""
    # isi bak
    B = dict(GT=(20, 42, 145, 182, 176), EQ=(54, 94, 120, 182, 174), PS=(118, 134, 140, 206, 200), AN=(140, 188, 140, 206, 200), AE=(198, 248, 140, 206, 198.5), SD=(260, 316, 140, 206, 197), PN1=(308, 340, 62, 104, 98), PN2=(66, 104, 62, 104, 98)); id_ = {"PN1": "PN1" if "PN1" in R else None, "PN2": "PN2" if "PN2" in R else "PN"}
    B = {k: v for k, v in B.items() if (id_[k] if k in id_ else k) in R}; q4 = lambda a, b, c, d: ((a + X, c), (b + X, c), (b + X, d), (a + X, d)); tri = lambda *t: [(a + X, b) for a, b in t]
    for k, (a, b, c, d, m) in B.items(): K(*q4(a, b, c, m), t=0, isi=(226, 238, 244))
    K(*tri((54, 127), (82, 123.5), (82, 120), (54, 120)), t=0, isi=ISI["isian"]); K(*tri((91.5, 123.5), (94, 123.5), (94, 120), (91.5, 120)), t=0, isi=ISI["isian"]); K(*tri((260, 181), (295, 140), (260, 140)), t=0, isi=ISI["sirtu"]); K(*tri((316, 168), (301, 140), (316, 140)), t=0, isi=ISI["sirtu"])
    [K(*tri(*t), t=0, isi=ISI["adukan"]) for t in (((188, 144), (184, 140), (188, 140)), ((198, 144), (202, 140), (198, 140)), ((248, 144), (244, 140), (248, 140)))]
    for a, b, w, v in ((140.6, 187.4, (219, 214, 226), h["media"][0]), (200, 246, (205, 222, 232), h["media"][1])):
        K(*q4(a, b, 158, 180), t="arsir", isi=w); n = 16; [G([(a + X + (b - a) * i / n, 158), (a + X + (b - a) * i / n, 180)], "arsir", (130, 136, 150), lapis="HATCH") for i in range(1, n)]; G([(a + X, 169), (b + X, 169)], "arsir", (110, 116, 130), lapis="HATCH")
    if M.settler: K(*tri((279, 172), (314, 172), (314, 186), (279, 186)), t="arsir", isi=(196, 219, 233)); [G([(279 + X + i * 3.5, 172), (279 + X + i * 3.5 + 7, 186)], "arsir", (110, 130, 150), lapis="HATCH") for i in range(9)]; T(287.5, 187.6, "TUBE SETTLER", 1.6, "tengah", latar=True)
    for k, (a, b, c, d, m) in B.items():
        G([(a + X, m), (b + X, m)], "sedang", WU); G([(a + X, d), (a + X, c), (b + X, c), (b + X, d)], .4, W, lapis="GARIS POTONG"); r = R[id_.get(k) or k]; T((a + b) / 2, c - 4, r["kode"], 2.2, "tengah", True)
        for i, t in enumerate(bungkus(r["nama"], 1.75, b - a + 12)): T((a + b) / 2, c - 7.4 - i * 2.9, t, 1.75, "tengah")
    g = lambda *t, w=.25: G([(a + X, b) for a, b in t], w, W, lapis="GARIS POTONG"); g((277, 206), (277, 168)); g((316, 168), (301, 140)); g((260, 181), (295, 140)); g((188, 144), (184, 140)); g((198, 144), (202, 140)); g((248, 144), (244, 140)); g((54, 127), (82, 123.5), (82, 120)); g((91.5, 120), (91.5, 123.5), (94, 123.5))
    [K(*q4(a, a + 1.6, 157, 182), isi=ISI["bata"], t=.25) for a in ((29.5, 35) if h["sekat_lemak"] == 2 else (30.2,))]; T(33, 184, "SEKAT BATA", 1.5, "tengah")
    # air masuk, ekualisasi, boks pembagi
    pipa("limbah", (10, 187), (26, 187), (26, 177)); dp = si["unit_depan"]; [T(8, 192 - i * 3.1, t, 1.8) for i, t in enumerate(("DARI UNIT DEPAN,", "LIHAT PL-0100") if dp else ("DARI PIPA TEKAN",) if p["letak"].get("masuk") == "tidak ada" else ("AIR LIMBAH", "MASUK " + UK.get(p["pipa_masuk"].get("od", 114), '4"')))]; pipa("limbah", (42, 174.8), (54, 174.8)); T(48, 176.4, uk("pemisah lemak"), 1.6, "tengah"); pipa("limbah", (87, 126.8), (87, 216), (120, 216)); pompa = lambda x, y, r=2.8, s=1: (l.lingkar(x + X, y, r, .18, W, PUTIH), G([(x + X - s * r * .5, y - r * .8), (x + X + s * r, y), (x + X - s * r * .5, y + r * .8)], .18, W, isi=PUTIH, tutup=True, lapis="NOTASI")); pompa(87, 124); T(83, 128, "P-101", 1.7, "kanan"); kt("CV-101", 87, 186, tegak=True, sisi=-1); T(89, 217.6, uk("tekan pompa eku") + "-AL-101", 1.7)
    K(*q4(120, 136, 211, 221), t=.18, isi=PUTIH); g((125, 218), (128, 213), (131, 218), w=.18); kt("V-101", 111, 216); T(138, 217, "BX-101", 1.8, b=True); T(138, 214, "V-NOTCH 60°", 1.7); pipa("limbah", (131, 211), (131, 201)); T(132.6, 207.6, f"{_f(h['qf'])} m³/jam", 1.7); pipa("limbah", (102, 216), (102, 189), (58, 189), (58, 178.5)); kt("V-102", 102, 210.5, tegak=True, sisi=-1); T(60, 190.8, f"KEMBALI KE {R['EQ']['kode']}", 1.7)
    if any("Lubang udara pipa balik" == n["nama"] for n in M.jar.net): pipa("limbah", (102, 203.5), (98.5, 203.5), (98.5, 206.5), panah=False); T(97, 203.6, "VENT 1\"", 1.5, "kanan")
    pipa("limbah", (128, 152), (128, 143.5), (158, 143.5), (158, 152)); pipa("lumpur", (121, 143), (121, 209), (109, 209), panah=False); kt("V-104", 114.5, 209); T(108, 204.6, f"{uk('hisap lumpur')}-LP-{kode('AN')}", 1.6)
    if any("entilasi" in n["nama"] for n in M.jar.net): pipa("vent", (172, 200.6), (172, 214)); T(172, 215.4, "VENT", 1.7, "tengah")
    pipa("limbah", (188, 199.3), (198, 199.3)); T(193, 201, uk("anaerob ke aerasi"), 1.6, "tengah"); [pipa("limbah", (248, v), (260, v)) for v in (193.6, 196.3, 199)]; n = next((n for n in M.jar.net if "aerasi ke sedimentasi" in n["nama"]), None)
    if n: jm = "".join(c for c in n["nama"].split(",")[-1] if c.isdigit()); T(254, 190, f"{jm + ' X ' if jm else ''}{UK.get(n['od'], '')}", 1.6, "tengah"); T(254, 187.2, f"AL-{kode('AE')}", 1.6, "tengah")
    # udara
    for y, c, v, nm in ((242, "CV-102", "V-201", "B-101A"), (256, "CV-103", "V-202", "B-101B")):
        if ada(v): K(*q4(20, 30, y - 4, y + 4), t=.18, isi=PUTIH); [l.lingkar(x + X, y, 2, .18, W, PUTIH) for x in (23, 27)]; T(20, y + 5, nm, 1.8); pipa("udara", (30, y), (50, y), panah=False); kt(c, 36, y); kt(v, 44, y)
    if ada("V-202"): pipa("udara", (50, 256), (50, 242), panah=False)
    al = si.get("airlift", True) and ada("V-205"); br = [k for k in ("V-203", "V-204", "V-206", "V-207", "V-208") if ada(k)]; ub = 303 if al else 230; pipa("udara", (50, 242), (ub, 242), panah=False); T(100, 243.6, f"{uk('udara utama')}-UD-101  {_f(h['blower']['udara'], 2)} m³/menit, {h['blower']['tekanan']:.0f} mmAq, {_f(h['blower']['kw'])} kW", 1.8); w = 44 / max(1, len(br)); nd = max(1, round(h["diffuser"] / max(1, len(br))))
    for i, k in enumerate(br):
        m = 201 + w * (i + .5); pipa("udara", (m, 242), (m, 143), panah=False); kt(k, m, 234, tegak=True); a, b = m - w / 2 + 1, m + w / 2 - 1; pipa("udara", (a, 143), (b, 143), panah=False); e = min(nd, int((b - a) // 3.4)); [K(*[(a + (b - a) * (j + .5) / e + X + 1.4 * math.cos(t * math.pi / 6), 144 + .5 * math.sin(t * math.pi / 6)) for t in range(12)], isi=(150, 160, 168)) for j in range(e)]
    T(223, 147, f"{len(br)} BARIS, TOTAL {h['diffuser']} DIFFUSER, NEMPEL LANTAI", 1.45, "tengah", latar=True)
    if ada("V-106"):
        pipa("lumpur", (298, 142), (298, 234), panah=False); pipa("lumpur", (298, 226), (202, 226), (202, 192)); kt("V-106", 254, 226, sisi=1); pipa("lumpur", (268, 226), (268, 231), panah=False); pipa("lumpur", (265.8, 231), (270.2, 231), panah=False); T(271.5, 230.4, "CAMLOCK 2\"", 1.5); T(256, 222.6, f"{uk('airlift lumpur')}-LP-{kode('SD')} KE {R['AE']['kode']}, MIRING 2%", 1.6); pipa("lumpur", (295.5, 234), (300.5, 234), panah=False); T(306, 214, f"ALP-{kode('SD')}", 1.7); T(306, 211.2, "AIRLIFT", 1.7)
        if al: pipa("udara", (303, 242), (303, 147), (298, 147)); kt("V-205", 303, 236, tegak=True)
    for m, v in ((164, h["media"][0]), (223, h["media"][1])): T(m, 181.6, f"SARANG TAWON 2 LAPIS, {_f(v)} m³", 1.6, "tengah", latar=True)
    # keluar sedimentasi
    g((311, 192), (311, 190), (316, 190)); g((311, 190), (311, 196)); f1 = h["pasir"] or h["karbon"]; pf = h.get("pompa_filter"); PL = B.get("PN1")
    if PL: pipa("limbah", (313.5, 190), (313.5, 187.5), (330, 187.5), (330, 99))
    else: pipa("limbah", (313.5, 190), (313.5, 187.5), (330, 187.5), (330, 112), (96, 112), (96, 99))
    T(331.5, 150, f"{uk('sedimentasi ke')}-AL-{kode('SD')}", 1.7)
    # filter
    if f1 and pf and PL:
        A = "filter"; pipa(A, (316, 66), (316, 72), (290, 72), panah=False); kt("FV-301", 316, 66, tegak=True); pipa(A, (290, 72), (290, 82), (276.2, 82)); pipa(A, (290, 72), (290, 58), (276.2, 58)); kt("V-302", 283, 82); kt("V-301", 290, 66, tegak=True); pompa(273, 82, 3.2, -1); pompa(273, 58, 3.2, -1); T(273, 87, "P-301A", 1.8, "tengah"); T(273, 52, "P-301B", 1.8, "tengah")
        pipa(A, (269.8, 82), (240, 82), (240, 100), (222, 100), (222, 96)); kt("CV-301", 264, 82); kt("V-304", 257, 82, sisi=-1); kt("V-306", 240, 91, tegak=True); T(249, 78.4, f"{_f(pf['debit'])} m³/jam", 1.6, "kanan"); pipa(A, (269.8, 58), (250, 58), panah=False); kt("CV-302", 264, 58); kt("V-308", 257, 58, sisi=-1); pipa(A, (250, 58), (250, 82), putus=[1.6, 1]); kt("V-305", 250, 70, tegak=True); dua = h["pasir"] and h["karbon"]; isi = [(222, "F-301" if h["pasir"] else "F-302", "PASIR" if h["pasir"] else "KARBON")] + ([(170, "F-302", "KARBON")] if dua else [])
        for c, nm, m in isi:
            ps = [(c + X + 8 * math.cos(t * math.pi / 24), 92 + 4 * math.sin(t * math.pi / 24)) for t in range(25)] + [(c + X + 8 * math.cos(math.pi + t * math.pi / 24), 62 + 4 * math.sin(math.pi + t * math.pi / 24)) for t in range(25)]; K(*ps, t=.2, isi=(214, 226, 238)); K(*q4(c - 7, c + 7, 66, 82), t=0, isi=(236, 226, 196) if m == "PASIR" else (198, 203, 206)); T(c, 77, nm, 2.2, "tengah", True, latar=True); T(c, 71.4, f"{m} {h['filter'][0] / .0254:.0f}\"", 1.5, "tengah", latar=True)
        c = isi[-1][0]
        if dua: pipa(A, (222, 58), (222, 54), (198, 54), (198, 100), (170, 100), (170, 96)); kt("V-307", 198, 78, tegak=True)
        pipa(A, (c, 58), (c, 54), (146, 54), (146, 100), (96, 100)); kt("V-310", 146, 78, tegak=True, sisi=-1); T(107, 101.6, f"{uk('hasil filter')}-AO-302", 1.7)
        pipa(A, (104, 66), (118, 66), (118, 42), (296, 42), (296, 58), (290, 58), putus=[1.6, 1]); kt("V-303", 296, 50, tegak=True); T(200, 43.6, f"{uk('isap pompa')}-BW-401  ISAP BACKWASH DARI {R['PN2']['kode']}, {_f(pf['cuci'])} m³/jam", 1.7)
        if ada("V-309"): pipa(A, (250, 58), (250, 48), (186, 48), (186, 100), putus=[1.6, 1]); kt("V-309", 186, 62, tegak=True)
        pipa("lumpur", (222 + 6, 95), (222 + 6, 121), (100, 121), (100, 170), (94, 170), putus=[1.6, 1]); [pipa("lumpur", (176, 95), (176, 121), panah=False, putus=[1.6, 1])] if dua else None; T(104, 122.6, f"{uk('buang cuci')}-BW-301  BUANG BACKWASH KE {R['EQ']['kode']}", 1.7)
    elif PL and "PN2" in B: pipa("limbah", (308, 70), (104, 70)); T(200, 71.6, f"KE {R['PN2']['kode']}", 1.7, "tengah")
    if "PN2" in B and si["klorin"]:
        g((85, 104), (85, 68)); K(*q4(118, 134, 14, 30), t=.18, isi=PUTIH); K(*q4(118, 134, 14, 27), t=0, isi=(246, 238, 204)); K(*q4(118, 134, 14, 30), t=.18); T(126, 20, "D-401", 2.0, "tengah", True); T(126, 16.6, "200 L", 1.7, "tengah")
        for y in (18, 26): pipa("klorin", (118, y), (111.6, y), panah=False); pompa(109, y, 2.6, -1); pipa("klorin", (106.4, y), (98, y), panah=False)
        T(109, 10.6, "P-401A/B", 1.8, "tengah"); pipa("klorin", (98, 18), (98, 46), (110, 46), (110, 94), (101, 94)); T(96, 36, "LARUTAN KLORIN", 1.7, "kanan")
    # keluar
    tg = "BAK SIRAM" if p["buangan"]["tujuan"] == "irigasi" else "DRAINASE" if "drainase" in h["dasar_baku"] else "BADAN AIR"; A = "filter" if f1 else "limbah"; pipa(A, (66, 78), (22, 78), (22, 88), (9, 88)); kt("V-401", 53, 78, sisi=-1); T(8, 84, tg, 1.6); FQ = ada("FQ-401")
    if FQ: l.lingkar(42 + X, 78, 2.6, .18, W, PUTIH); T(42, 77.1, "W", 1.9, "tengah", cek=False); P.pakai.append("FQ-401")
    pipa(A, (32, 78), (32, 73.5), panah=False); G([(30.3 + X, 72.3), (30.3 + X, 74.7), (33.7 + X, 72.3), (33.7 + X, 74.7)], .18, W, isi=PUTIH, tutup=True, lapis="NOTASI"); T(32, 68.6, "SP-401", 1.7, "tengah"); T(32, 65.8, "KRAN SAMPEL 1/2\"", 1.7, "tengah")
    if any("Lubang udara pipa keluar" == n["nama"] for n in M.jar.net): pipa(A, (22, 88), (22, 96), panah=False); T(22, 97.5, "VENT 1\"", 1.6, "tengah")
    # instrumen
    def ins(x, y, a, b, *sin, r=4.0): G([(q + X, v) for q, v in sin], "sedang", WS_, [.8, .6], "NOTASI") if sin else None; l.lingkar(x + X, y, r, .18, WS_, PUTIH); G([(x + X - r, y), (x + X + r, y)], "sedang", WS_, lapis="NOTASI"); T(x, y + .8, a, 1.8, "tengah", w=(140, 76, 76)); T(x, y - 2.5, b, 1.8, "tengah", w=(140, 76, 76))
    lv = {}; [lv.setdefault(i, k[3:]) for k, i, _, _ in S.pelampung()]
    if "EQ" in lv: ins(46, 140, "LS", lv["EQ"], (50, 140), (54, 140)); T(46, 132.6, "LL/L/H/HH", 1.6, "tengah")
    if "PN1" in lv: ins(346, 86, "LS", lv["PN1"], (342, 86), (340, 86))
    if "PN2" in lv: ins(52, 106, "LS", lv["PN2"], (55.6, 106), (61, 106), (61, 90), (66, 90), r=3.6)
    if FQ: ins(42, 90, "FQ", "401", (42, 86), (42, 80.6))
    for k, x, y, sg in (("PI-101", 66, 250, ((66, 246), (66, 242))), ("PI-301", 247, 112, ((247, 108), (247, 82))), ("PI-302", 208, 112, ((208, 108), (208, 100))), ("PI-303", 156, 112, ((156, 108), (156, 104), (146, 104), (146, 98)))):
        if ada(k): ins(x, y, "PI", k[3:], *sg); P.pakai.append(k)
    ins(240, 214, "DO", kode("AE"), (240, 210), (240, 190)); _catatan(l, p, h, S, R, lv, tg); _legenda(l, P, M)


def _catatan(l, p, h, S, R, lv, tg):
    pf, k = h.get("pompa_filter"), lambda i: R[i]["kode"] if i in R else "-"; v, q = h["vnotch"], h["qf"]; g = lambda a: v * (a / q) ** .4; lvl = {(i, j): z for j, (_, i, z, _) in enumerate(S.pelampung())}
    t = [f"P-101 {_f(h['pompa_eq']['debit'])} m³/jam. V-101 DISETEL SAMPAI MISTAR V-NOTCH {v:.0f} MM, YAITU {_f(q)} m³/jam ({g(q - .5):.0f} MM = {_f(q - .5)}; {g(q + .5):.0f} MM = {_f(q + .5)}). V-102 TERBUKA, JANGAN TUTUP RAPAT.", f"LS-{lv.get('EQ', '')}: LL STOP, L JALAN, H DAN HH ALARM. SATU POMPA TERPASANG, CADANGAN DI GUDANG.", "BLOWER BERGANTIAN OTOMATIS TIAP 12 JAM. UDARA HANYA UNTUK " + k("AE") + " DAN AIRLIFT.", f"LUMPUR {k('PS')} DAN {k('AN')} DISEDOT TRUK LEWAT V-104 SESUAI JADWAL DI OUTLINE.", f"LUMPUR {k('SD')} DIANGKAT AIRLIFT KE {k('AE')}. LUMPUR LEBIH DISEDOT LEWAT CAMLOCK.", "TIAP BARIS DIFFUSER PUNYA VALVE SENDIRI DI ATAS MUKA AIR."]
    if pf and h.get("pasir") or h.get("karbon"): t += [f"P-301A {_f(pf['debit'])} m³/jam, HEAD {_f(pf['head'])} m. JALAN DAN STOP MENURUT LS-{lv.get('PN1', '')}.", f"BACKWASH BERGANTIAN MEMAKAI P-301B, {_f(pf['cuci'])} m³/jam, 10 MENIT TIAP TABUNG.", "KEPALA TABUNG FILTER MEMAKAI VALVE 3 ARAH (MASUK, KELUAR, BUANG)."]
    if p["sistem"]["klorin"]: t += [f"P-401 JALAN BERSAMA P-301A. {k('PN2')} BERSEKAT UNTUK KONTAK KLORIN."]
    t += [f"PIPA KELUAR KE {tg}. LEHER NAIK MEMBUAT METER SELALU PENUH AIR.", "SEMUA VALVE TANGAN BALL VALVE.", "AIR PROSES PABRIK TIDAK BOLEH MASUK TANPA PERHITUNGAN ULANG."] if not p["sistem"]["unit_depan"] else ["SEMUA VALVE TANGAN BALL VALVE."]
    b = [bungkus(besar(q), 1.5, 65) for q in t]; tot = sum(map(len, b)); l.sub(78, TINGGI - 12.6, "CATATAN P&ID"); ko = n = 0
    for i, q in enumerate(b):
        if n + len(q) > math.ceil(tot / 4) + 1 and ko < 3: ko += 1; n = 0
        x = 78 + ko * 72.5; l.teks(x, TINGGI - 17 - n * 2.75, f"{i + 1}.", 1.5); [l.teks(x + 4.2, TINGGI - 17 - (n + j) * 2.75, s, 1.5, asli=True) for j, s in enumerate(q)]; n += len(q)


def _legenda(l, P, M):
    """judul, warna pipa, dan simbol di bawah gambar"""
    y = lambda t: TINGGI - t; W = WARNA_DASAR; PU = [1.6, 1]; ada = {n["warna"] for n in M.jar.net}; it = [("PIPA AIR LIMBAH (AL)", "limbah", None, "p_limbah"), ("PIPA AIR OLAHAN (AO)", "filter", None, "p_filter"), ("PIPA BACKWASH, ISAP DAN TEKAN", "filter", PU, "p_filter"), ("PIPA BUANG BACKWASH", "lumpur", PU, "p_filter"), ("PIPA UDARA (UD)", "udara", None, "p_udara"), ("PIPA LUMPUR (LP)", "lumpur", None, "p_lumpur"), ("LARUTAN KLORIN", "klorin", None, None), ("SINYAL INSTRUMEN", None, [.8, .6], None)]; l.sub(172, y(263), "WARNA PIPA")
    for i, (t, w, pu, k) in enumerate([q for q in it if q[3] is None or q[3] in ada]): a, b = 172 + i // 4 * 62, y(268 + i % 4 * 4.6); l.garis([(a, b), (a + 11, b)], .4, WP[w] if w else (186, 120, 120), pu, "NOTASI"); l.teks(a + 13.5, b - .7, t, 1.7)
    l.sub(296, y(263), "SIMBOL"); kv = lambda a, b: l.garis([(a - 1.7, b - 1.2), (a - 1.7, b + 1.2), (a + 1.7, b - 1.2), (a + 1.7, b + 1.2)], .18, W, isi=PUTIH, tutup=True, lapis="NOTASI"); kv(299, y(268)); l.teks(304, y(268.7), "BALL VALVE", 1.7); kv(299, y(272.6)); l.lingkar(299, y(272.6), .5, 0, W, W); l.teks(304, y(273.3), "CHECK VALVE", 1.7); l.lingkar(299, y(277.6), 2.2, .18, W, PUTIH); l.garis([(297.9, y(275.8)), (301.2, y(277.6)), (297.9, y(279.4))], .18, W, isi=PUTIH, tutup=True, lapis="NOTASI"); l.teks(304, y(278.3), "POMPA", 1.7)
    for i, (k, t) in enumerate((("LS", "PELAMPUNG"), ("PI", "PENUNJUK TEKANAN"), ("FQ", "METER AIR (W)"), ("DO", "OKSIGEN, ALAT PORTABEL"))): b = y(267 + i * 4.8); l.lingkar(329, b, 2.0, .18, (186, 120, 120), PUTIH); l.teks(329, b - .6, k, 1.4, "tengah", w=(140, 76, 76)); l.teks(333, b - .7, t, 1.6)
    l.judul_gambar(18, y(268), "P&ID", "TANPA SKALA")


def _alir(P, p, h, M, KD):
    """diagram alir susunan bebas: bak berurutan dari kiri ke kanan, pipa bersebelahan langsung, sisanya lewat jalur di atas bak"""
    l = P.l; ramai = max(s.get("lajur", 1) for s in M.sel) > 2; sel = [s for s in M.sel if not ramai or s.get("lajur", 1) == 1]; lain = {s["id"] for s in M.sel} - {s["id"] for s in sel} | {a["kode"] for a in M.alat if ramai and a.get("lajur", 1) > 1}; id_ = {s["id"] for s in M.sel}; N = [n for n in M.jar.net if n["dari"] not in lain and n["ke"] not in lain]
    # alat di luar bak yang dilewati air (filter, pompa permeat, UV) ikut menjadi simpul di antara bak
    simpul = [("bak", s) for s in sel]; keluar = {n["dari"] for n in N}
    for q in N:
        k = q["ke"]
        if k and k in keluar and k not in id_ and k not in [v[1]["kode"] for v in simpul if v[0] == "alat"]:
            al = next((a for a in M.alat if a["kode"] == k or a["nama"].lower().startswith(k.lower())), dict(kode=k, nama=k)); i = next((i for i, v in enumerate(simpul) if v[1].get("id", v[1].get("kode")) == q["dari"]), len(simpul) - 1); simpul.insert(i + 1, ("alat", dict(al, kode=k, tulis=al["kode"])))
    n = len(simpul); kol = 5 if n <= 10 else 7 if n <= 14 else math.ceil(n / 2); W = 332 / kol; w = W * .66; H = 36; X0 = 40; Y = (208, 122) if n > kol else (172,)
    di = {v[1]["id"] if v[0] == "bak" else v[1]["kode"]: i for i, v in enumerate(simpul)}; luar = {i for i, v in enumerate(simpul) if v[0] == "alat"}; pos = lambda i: (X0 + (i % kol) * W, Y[i // kol]); atas = {}; bawah = {}; slot = {}
    def tepi(i):
        k = slot[i] = slot.get(i, -1) + 1; x, _ = pos(i)
        if i in luar: return x + w / 2 + (k // 2 + 1) * (2.2 if k % 2 else -2.2)
        return x + 2.2 + (k // 2) * 2.6 if k % 2 == 0 else x + w - 2.2 - (k // 2) * 2.6
    for i in luar:
        x, y = pos(i); a = simpul[i][1]; pm = "pompa" in a["nama"].lower(); P.alat(x + w / 2, y + H * .74 if pm else y + 6, "pompa" if pm else "tabung", "", r=4 if pm else 6.5); l.teks(x + w / 2, y - 4, a["tulis"], 2.2, "tengah", True); [l.teks(x + w / 2, y - 7.4 - j * 2.9, t, 1.75, "tengah") for j, t in enumerate(bungkus(a["nama"], 1.75, w + 14))]
    if lain: l.teks(18, 262, f"GAMBAR INI JALUR 1. {max(s.get('lajur', 1) for s in M.sel) - 1} JALUR LAIN SAMA PERSIS, KATUPNYA DI LEMBAR PL-0101A.", 1.9, tebal=True)
    for i, (jenis_, s) in enumerate(simpul):
        if jenis_ != "bak": continue
        x, y = pos(i); v = h["vol"].get(s["id"]); P.bak(x, y, w, H, f"{KD.get(s['id'], '')}|{s['nama']}", f"{_f(v)} m³" if v else "", .8 if s["air"] is not None else .02)
        if any(b["nama"] == f"Media sarang tawon {s['nama'].lower()}" for b in M.benda):
            a, b = x + .6, x + w - .6; an = "naer" in s["nama"].lower(); l.garis([(a, y + 10), (b, y + 10), (b, y + 21), (a, y + 21)], "arsir", (130, 136, 150), isi=(219, 214, 226) if an else (205, 222, 232), tutup=True, lapis="HATCH"); [l.garis([(a + (b - a) * j / 14, y + 10), (a + (b - a) * j / 14, y + 21)], "arsir", (130, 136, 150), lapis="HATCH") for j in range(1, 14)]; l.garis([(a, y + 15.5), (b, y + 15.5)], "arsir", (110, 116, 130), lapis="HATCH"); l.teks(x + w / 2, y + 22.4, "SARANG TAWON", 1.5, "tengah", latar=True)
        dalam = []
        for a in p["tambahan"].get("alat", []):
            q = a["bentuk"][0]; u = q.get("ukuran"); c = u[:2] if q["jenis"] == "silinder" else ((u[0] + u[1]) / 2, (u[2] + u[3]) / 2) if q["jenis"] == "kotak" else q["titik"][0][:2]
            if s["x0"] < c[0] < s["x1"] and s["y0"] < c[1] < s["y1"]: dalam.append(a)
        for j, a in enumerate([a for a in dalam if "diffuser" not in a["nama"].lower()][:2]): P.alat(x + 7 + j * 16, y + 4.4, "pompa" if "pompa" in a["nama"].lower() else "mixer", "", r=2.8); l.teks(x + 10.6 + j * 16, y + 3.7, a["kode"], 1.7)
    for q, ks in katup_per_jalur(M):
        if not any(q is v for v in N): continue
        A, B = di.get(q["dari"]), di.get(q["ke"]); t = q["tag"] if q["tag"] in WP else "vent"; ks = [k["kode"] for k in ks if k["kode"]]; uk = UK.get(q["od"], f"{q['od']} mm")
        def taruh(tetap, a, b, tegak=False):
            for j, k in enumerate(ks): z = a + (b - a) * (j + 1) / (len(ks) + 1); P.katup(k, *((tetap, z) if tegak else (z, tetap)), tegak)
        if t == "udara" and B is not None:
            x, y = pos(B); k = bawah[B] = bawah.get(B, -1) + 1; X = x + w * .62 + k * 7; hb = max(10, 5 + len(ks) * 3.6); P.pipa(t, (X, y + H + hb), (X, y + 3.4), panah=False); P.pipa(t, (x + 4, y + 3.4), (x + w - 4, y + 3.4), panah=False); [l.garis([(x + 7 + (w - 14) * j / 4 + 1.6 * math.cos(m * math.pi / 6), y + 4.4 + .5 * math.sin(m * math.pi / 6)) for m in range(12)], .13, WARNA_DASAR, isi=(150, 160, 168), tutup=True, lapis="HATCH") for j in range(5)] if not k else None; P.alat(X, y + H + hb + 2.6, "blower", "", r=2.6); l.teks(X + 4, y + H + hb + 1.9, f"{q['dari'] or 'Blower'}, {uk}", 1.6, latar=True); taruh(X, y + H - 2, y + H + hb, True)
        elif A is not None and B == A + 1 and A // kol == B // kol and len(ks) <= (4 if A in luar or B in luar else 2):
            (xa, y), (xb, _) = pos(A), pos(B); m = slot[("c", A)] = slot.get(("c", A), -1) + 1; Z = y + H * .74 - m * 7; P.pipa(t, (xa + (w / 2 + 6.5 if A in luar else w - 2), Z), (xb + (w / 2 - 6.5 if B in luar else 3), Z), uk=(xa + w + 1, Z - 3, uk)); taruh(Z, xa + (w / 2 + 6 if A in luar else w), xb + (w / 2 - 6 if B in luar else 0))
        elif A is not None and B is not None:
            xa, xb = tepi(A), tepi(B); ra, rb = Y[A // kol], Y[B // kol]; ka = atas[ra] = atas.get(ra, -1) + 1; Z = ra + H + 13 + ka * 7
            if ra == rb: P.pipa(t, (xa, ra + H * .7), (xa, Z), (xb, Z), (xb, ra + H * .7)); taruh(Z, min(xa, xb), max(xa, xb)); l.teks(min(xa, xb) + 1.4, Z + 1.2, uk, 1.6)
            else:
                kb = atas[rb] = atas.get(rb, -1) + 1; zb = rb + H + 13 + kb * 7; mg = min(X0 + 332 - W + w + 4 + ka * 2.5, 367 - .5 * ka); P.pipa(t, (xa, ra + H * .7), (xa, Z), (mg, Z), (mg, zb), (xb, zb), (xb, rb + H * .7)); l.teks(xb + 1.4, zb + 1.2, uk, 1.6)
                if abs(mg - xa) > 12 * len(ks): taruh(Z, xa, mg)
                else: taruh(zb, xb, mg)
        elif B is not None:
            x, y = pos(B)
            if B % kol == 0: Z = y + H * .86; P.pipa(t, (15, Z), (x + 3, Z)); l.teks(15, Z + 1.4, (q["dari"] or q["nama"])[:14], 1.6); l.teks(15, Z - 3, uk, 1.6); taruh(Z, 15, x)
            else: X = tepi(B); P.pipa(t, (X, y + H + 16), (X, y + H * .7), uk=(X + 1.2, y + H + 14, (q["dari"] or q["nama"])[:18])); taruh(X, y + H, y + H + 14, True)
        elif A is not None:
            x, y = pos(A)
            if A % kol == kol - 1 or A == n - 1: Z = y + H * .5; xx = min(x + w + 24, 366); P.pipa(t, (x + w - 2, Z), (xx, Z)); l.teks(x + w + 1.2, Z - 4.6, f"{q['ke'] or q['nama']}, {uk}"[:16], 1.6); taruh(Z, x + w, xx)
            elif t == "vent": X = x + w * .84; P.pipa(t, (X, y + H * .9), (X, y + H + 16), uk=(X + 1.2, y + H + 14, (q["ke"] or q["nama"])[:18])); taruh(X, y + H, y + H + 14, True)
            else: X = x + w + 6; P.pipa(t, (x + w - 2, y + H * .5), (X, y + H * .5), (X, y - 18), uk=(X + 1.2, y - 17, (q["ke"] or q["nama"])[:18])); taruh(X, y - 14, y, True)
    # udara bersama dan pipa keluar bersama: satu jalur di model, beberapa bak di diagram
    ud = {q["ke"] for q in N if q["tag"] == "udara"}; ub = next((q["dari"] for q in N if q["tag"] == "udara" and q["dari"]), "Blower"); air_ = {q["dari"] for q in N if q["tag"] in ("limbah", "filter")}
    ASL = {s["id"]: s for s in p["tambahan"]["sel"]}; masuk = {q["ke"] for q in N if q["tag"] in ("limbah", "filter", "lumpur")}; pl = next((a["kode"] for a in M.alat if "lumpur" in a["nama"].lower()), "")
    for i, (jenis_, s) in enumerate(simpul):
        if jenis_ != "bak": continue
        x, y = pos(i); fs = ASL.get(s["id"], {})
        if fs.get("diffuser") and s["id"] not in ud:
            X = x + w * .62; P.pipa("udara", (X, y + H + 7), (X, y + 3.4), panah=False); P.pipa("udara", (x + 4, y + 3.4), (x + w - 4, y + 3.4), panah=False); [l.garis([(x + 7 + (w - 14) * j / 4 + 1.6 * math.cos(m * math.pi / 6), y + 4.4 + .5 * math.sin(m * math.pi / 6)) for m in range(12)], .13, WARNA_DASAR, isi=(150, 160, 168), tutup=True, lapis="HATCH") for j in range(5)]; l.teks(X, y + H + 8, f"DARI {ub}", 1.6, "tengah")
        if fs.get("fungsi") == "lumpur":
            if s["id"] not in masuk: P.pipa("lumpur", (x + w / 2, y + H + 7), (x + w / 2, y + H * .7)); l.teks(x + w / 2, y + H + 8, f"LUMPUR LEBIH{' DARI ' + pl if pl else ''}", 1.6, "tengah")
        elif s["id"] not in air_ and s["id"] in masuk: Z = y + H * .5; xx = min(x + w + 14, 366); P.pipa("limbah", (x + w - 2, Z), (xx, Z)); l.teks(min(x + w + 1.2, 351), Z - 3.4, "KE PIPA KELUAR", 1.45)
    bt = h["batas"]; yt = 100 if n > kol else 140; l.sub(18, yt, "MUTU AIR"); l.tabel(18, yt - 4, [("PARAMETER (mg/l)", 26, "kiri"), ("MASUK", 16, "tengah"), ("KELUAR (PERKIRAAN)", 28, "tengah"), ("BATAS", 14, "tengah")], [[k, _f(h["awal"][k], 0), _f(h["akhir"][k]), _f(bt[k], 0) if k in bt else "-"] for k in list(h["awal"])[:8]], 1.65)
    l.sub(116, yt, "ALAT"); l.tabel(116, yt - 4, [("KODE", 16, "tengah"), ("ALAT", 62, "kiri"), ("SPESIFIKASI", 92, "kiri"), ("JML", 12, "tengah")], [[a["kode"], a["nama"], a["spek"], a["jumlah"]] for a in M.alat[:15]], 1.65 if len(M.alat) <= 10 else 1.35); _legenda(l, P, M)


def _unit_depan(p, h, KD):
    """lembar sendiri untuk unit tambahan sebelum pemisah lemak (limbah non-domestik)"""
    l = Lembar("PL-0100", "P&ID unit depan", "Tanpa skala"); P = _P(l, type("K", (), {"jar": type("J", (), {"katup": []})})); U = p["sistem"]["unit_depan"]; W = 320 / len(U); w = min(60, W * .66); y = 160; H = 46; Z = y + 34
    P.pipa("limbah", (15, Z), (39, Z), uk=(15, Z + 1.4, "Air limbah masuk"))
    for i, u in enumerate(U):
        x = 36 + i * W; P.bak(x, y, w, H, f"{KD.get(u['nama'].upper(), f'UNIT {i + 1}')}|{u['nama']}", f"{u.get('menit', 0)} menit")
        if u.get("aduk"): m = x + w / 2; l.garis([(m, y + H + 2), (m, y + 12)], "sedang", WARNA_DASAR); l.garis([(m - 6, y + 12), (m + 6, y + 12)], .35, WARNA_DASAR); l.teks(m + 1.5, y + 22, f"MX-U{i + 1}", "kecil")
        for j, z in enumerate(u.get("dosing", [])): q = x + w * .2 + j * 9; v = y + H + 12 + j * 5; P.pipa("klorin", (q, v), (q, y + H * .7)); l.teks(q + 1.2, v - 1.4, f"D-U{i + 1}{j + 1} DOSING {z}", 1.6)
        akhir = i == len(U) - 1; P.pipa("limbah", (x + w - 2, Z), ((x + W + 3) if not akhir else min(x + w + 24, 366), Z))
        if akhir: l.teks(x + w + 1.2, Z - 4.6, "Ke pemisah lemak", "kecil", w=WP["limbah"])
    l.sub(18, 124, "DATA UNIT DEPAN"); l.judul_gambar(18, 30, "P&ID UNIT DEPAN", "TANPA SKALA"); l.tabel(18, 120, [("UNIT", 50, "kiri"), ("WAKTU TINGGAL", 28, "tengah"), ("PENGADUK", 22, "tengah"), ("DOSING", 60, "kiri"), ("PENYISIHAN (ASUMSI)", 90, "kiri")], [[u["nama"], f"{u.get('menit', 0)} menit", "ya" if u.get("aduk") else "-", ", ".join(u.get("dosing", [])) or "-", ", ".join(f"{k} {v * 100:.0f}%" for k, v in u.get("sisih", {}).items()) or "-"] for u in U], 1.65); return l


def _baris(p, M, jalur, P, no):
    """diagram per jalur: dipakai untuk susunan bebas dan jalur tambahan"""
    L = []; y = 0
    for i, (n, ks) in enumerate(jalur):
        if not L or y < 44:
            l = Lembar(no[:-1] + chr(65 + len(L)), "Diagram pipa per jalur", "Tanpa skala"); L.append(l); P.l = l; y = 268; l.judul_gambar(18, 24, "DIAGRAM PIPA PER JALUR", "TANPA SKALA")
        w = WP.get(n["tag"], (90, 90, 90)); l.teks(18, y + 1.4, n["nama"], 1.8, tebal=True); l.teks(18, y - 1.6, f"{UK.get(n['od'], str(n['od']) + ' mm')}, {n['len'] / 1000:.1f} m".replace(".", ","), "kecil")
        nm = {s["id"]: s["nama"] for s in M.sel}
        for x, s in ((92, n["dari"]), (300, n["ke"])): l.garis([(x, y - 3), (x + 50, y - 3), (x + 50, y + 3.6), (x, y + 3.6)], .2, WARNA_DASAR, tutup=True, isi=PUTIH); l.teks(x + 25, y - .4, (nm.get(s, s) or "-")[:34], 1.8, "tengah")
        P.pipa(n["tag"] if n["tag"] in WP else "vent", (142, y), (300, y))
        for j, k in enumerate(ks): P.katup(k["kode"], 142 + 158 * (j + 1) / (len(ks) + 1), y)
        y -= 12.5
    return L
