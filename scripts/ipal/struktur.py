"""Struktur bak: gaya angkat, tekanan tanah, dinding, pelat dasar, lalu tulangan batang demi batang dan bar bending schedule.
Koefisien momen dinding dari model pelat jepit di dasar, bebas di atas. Hasil WAJIB diperiksa ahli struktur sebelum dibangun."""
import math
from . import tangki

# L/H: tegak dasar, mendatar sudut, mendatar tengah, geser ; masing-masing (segitiga, merata)
KOEF = [(0.426, .0124, .0163, .0098, .0165, .0073, .0158, .2486, .3162), (0.698, .0275, .0438, .0197, .0443, .0129, .0398, .3449, .514), (0.719, .0288, .0464, .0205, .047, .0133, .0418, .3509, .5285),
        (1.016, .0469, .0895, .0303, .0939, .0195, .0704, .4204, .719), (1.333, .066, .1434, .0396, .1568, .0249, .0936, .4681, .8708), (1.571, .0794, .1852, .0467, .2064, .028, .1037, .4902, 1.0161),
        (4.0, .1667, .5, .0600, .34, .028, .1037, .5, 1.05)]      # baris terakhir: kantilever, dipakai aman untuk panel sangat panjang
GW = 9.81
PILIH = [(10, 150, 0), (13, 150, 0), (13, 150, 13), (16, 150, 0), (16, 150, 13), (16, 100, 0), (19, 100, 0)]   # diameter, jarak, tambahan @300


def koef(r):
    if r <= KOEF[0][0]: return KOEF[0][1:]
    for a, b in zip(KOEF, KOEF[1:]):
        if r <= b[0]: t = (r - a[0]) / (b[0] - a[0]); return [x + (y - x) * t for x, y in zip(a[1:], b[1:])]
    return KOEF[-1][1:]


def luas(q): d, s, x = q; return math.pi / 4 * (d * d * 1000 / s + x * x * 1000 / 300)
def nama(q): return f"D{q[0]}-{q[1]}" + (f" + D{q[2]}-300" if q[2] else "")


def periksa(q, Ms, Mu, t, c, st):
    """lentur, tegangan baja layan, dan lebar retak untuk 1 m lebar (kN m)"""
    d = t - c - q[0] / 2; A = luas(q); a = A * st["fy"] / (.85 * st["fc"] * 1000); phi = .9 * A * st["fy"] * (d - a / 2) / 1e6
    s = 1000 / (1000 / q[1] + (1000 / 300 if q[2] else 0)); n = 200000 / (4700 * math.sqrt(st["fc"])); r = A / (1000 * d); k = math.sqrt(2 * r * n + (r * n) ** 2) - r * n; fs = Ms * 1e6 / (A * d * (1 - k / 3))
    dc = c + q[0] / 2; b = (t - k * d) / (d - k * d); w = 1.1e-5 * b * fs * (dc * 2 * dc * s) ** (1 / 3); izin = min(250, 45530 / (1.35 * math.sqrt(s * s + 4 * dc * dc)))
    return dict(phiMn=phi, fs=fs, izin=izin, retak=w, ok=phi >= Mu and fs <= izin and w <= .25)


def hitung(p, M):
    st, tn = p["struktur"], p["tanah"]; K0 = 1 - math.sin(math.radians(tn["phi"])); gt = tn["berat"]; mat = -abs(tn["muka_air_tanah"]) * 1000; B = []
    def b(kel, ur, v, sat="", cara="", batas="", ok=None): B.append(dict(kelompok=kel, uraian=ur, nilai=round(v, 3) if isinstance(v, float) else v, satuan=sat, cara=cara, batas=batas, status="" if ok is None else "OK" if ok else "PERIKSA")); return v
    gempa = tn["SDS"] * 1.25 / 2
    # ---- stabilitas
    vb = {}; vl = 0; sel = [s for s in M.sel if tangki.beton(s)]
    for n, q in M.beton.items(): vb[q["kelas"]] = vb.get(q["kelas"], 0) + M.volume[n]; vl += M.volume[n] if q.get("lepas") else 0
    beton = sum(v for k, v in vb.items() if k != "pad") - vl; v = M.volume; g = lambda *k: sum(x for n, x in v.items() if any(n.startswith(q) for q in k) and not n.startswith("Panjang"))
    isian = g("Kerucut rolag") * 17 + g("Isian sirtu") * 18 + g("Adukan", "Lantai miring") * 21 + g("Isian miring") * 22 + g("Sekat bata") * 18
    from .geo import isi_grid
    import numpy as np
    A = angkat = berat = tek = 0; fs = 99.0; terdalam = min(z for *_, z, _ in tangki.tapak(M)); disain = {}; pelat = {}
    if sel:
        def tapak(sel):
            ax, g_ = isi_grid([[s["x0"] - s["t"], s["x1"] + s["t"], s["y0"] - s["t"], s["y1"] + s["t"], 0, 1] for s in sel], []); return float(np.einsum("i,j,ij->", np.diff(ax[0]), np.diff(ax[1]), g_[:, :, 0].astype(float))) / 1e6
        A = tapak(sel); angkat = 0; sisa = A
        for z in sorted({s["dasar"] - s["td"] for s in sel}):      # tapak terdalam dihitung dulu, dinding bersama ikut yang dalam
            lebih = [s for s in sel if s["dasar"] - s["td"] <= z]; a = tapak(lebih) - tapak([s for s in sel if s["dasar"] - s["td"] < z]) if [s for s in sel if s["dasar"] - s["td"] < z] else tapak(lebih)
            angkat += a * GW * max(0, (mat - z) / 1000)
        berat = beton * 24 + isian; fs = berat / angkat if angkat else 99; k = "Stabilitas"
        b(k, "Beton struktur", beton, "m3", "Dari model, tanpa dudukan alat"); b(k, "Gaya angkat air tanah, semua bak kosong", angkat, "kN", f"Muka air tanah {tn['muka_air_tanah']:g} m" + ("" if tn["ada_sondir"] else ", ASUMSI"))
        b(k, "Angka aman gaya angkat", fs, "", f"Berat {berat:.0f} kN dibagi gaya angkat, gesekan tanah diabaikan", ">= 1,1", fs >= 1.1)
        air = sum((s["x1"] - s["x0"]) * (s["y1"] - s["y0"]) * (s["air"] - s["dasar"]) for s in sel if s["air"] is not None) / 1e9 - (g("Kerucut rolag", "Isian", "Adukan", "Lantai miring") - g("Isian sirtu") * 0)
        tek = (berat + max(0, air) * GW + A * 5) / A; b(k, "Tekanan ke tanah saat penuh", tek, "kPa", "Termasuk beban orang dan alat 5 kPa", f"<= {tn['izin_kpa']}" + ("" if tn["ada_sondir"] else " (asumsi)"), tek <= tn["izin_kpa"])
        qm, kapan = _tekanan_sudut(sel, berat, g("Isian sirtu", "Kerucut rolag")); b(k, "Tekanan sudut terbesar, isi bak tidak merata", qm, "kPa", f"Beban tidak di tengah pelat, terjadi saat {kapan}", f"<= {tn['izin_kpa']}" + ("" if tn["ada_sondir"] else " (asumsi)") if qm <= tn["izin_kpa"] or tn["ada_sondir"] else f"sondir harus membuktikan >= {math.ceil(qm / 5) * 5} kPa",
          True if qm <= tn["izin_kpa"] else False if tn["ada_sondir"] or qm > 1.25 * tn["izin_kpa"] else None)
        # ---- dinding
        disain = {}; k = "Dinding"
        for s in sel:
            for sisi in ("b", "t", "s", "u"):
                L = ((s["y1"] - s["y0"]) if sisi in "bt" else (s["x1"] - s["x0"])) + s["t"]; tetangga = _tetangga(M, s, sisi); kasus = []
                ha = ((s["air"] if s["air"] is not None else s["atas"]) - s["dasar"] + s["td"] / 2) / 1000; Lb = ((s["x1"] - s["x0"]) if sisi in "bt" else (s["y1"] - s["y0"])) / 1000; r = .866 * Lb / ha
                kasus.append(("bak penuh", ha, GW * ha, gempa * .5 * math.tanh(r) / r * GW * Lb + gempa * .2 * 24, 1.4, "dalam"))
                if tetangga is None and s["dasar"] < 0:
                    hs = (-s["dasar"] + s["td"] / 2) / 1000; jen = max(0, min(1, (mat - s["dasar"]) / -s["dasar"])); kasus.append(("bak kosong, tanah dan air luar", hs, (((gt - GW) * K0 + GW) * jen + gt * K0 * (1 - jen)) * hs, K0 * tn["beban_permukaan"], 1.6, "luar"))
                elif tetangga is not None and tetangga["air"] is not None:
                    hs = max(.3, (tetangga["air"] - s["dasar"] + s["td"] / 2) / 1000); kasus.append((f"bak kosong, {tetangga['nama'].lower()} penuh", hs, GW * hs, 0, 1.6, "luar"))
                for n, H, q, w, f, muka in kasus:
                    c = koef(L / 1000 / H); Mv = (c[0] * q) * H * H; Mvg = Mv + c[1] * w * H * H; Mh = c[2] * q * H * H; Mhg = Mh + c[3] * w * H * H; Mt = c[4] * q * H * H; Mtg = Mt + c[5] * w * H * H
                    V = f * ((c[6] * q + c[7] * w) * H - (q + w) * (s["td"] / 2 + s["t"] - 57) / 1000)      # geser di jarak d dari muka pelat
                    sta = 0 if muka == "dalam" else 1       # gempa tidak dipakai untuk retak
                    Muv = max(f * Mv, 1.2 * Mvg) if not sta else f * Mvg; Muh = max(f * Mh, 1.2 * Mhg) if not sta else f * Mhg
                    pv = next((x for x in PILIH if periksa(x, Mvg if sta else Mv, Muv, s["t"], 50, st)["ok"]), None); Mut = max(f * Mt, 1.2 * Mtg) if not sta else f * Mtg; L_ = _pakai_l(s)
                    # sudut dibantu batang L D13-150, tengah bentang hanya batang mendatar
                    ph = next((x for x in PILIH if not x[2] and periksa(x, Mtg if sta else Mt, Mut, s["t"], 63, st)["ok"] and periksa((x[0], x[1] / 2, 0) if L_ else x, Mhg if sta else Mh, Muh, s["t"], 63, st)["ok"]), None)
                    vc = .75 * .17 * math.sqrt(st["fc"]) * (s["t"] - 57); ok = bool(pv and ph and V <= vc); cek = periksa(pv or PILIH[-1], Mvg if sta else Mv, Muv, s["t"], 50, st)
                    b(k, f"{s['nama']} {dict(b='barat', t='timur', s='selatan', u='utara')[sisi]}, {n}", f"tegak {nama(pv) if pv else 'tidak cukup'}, mendatar {nama(ph) if ph else 'tidak cukup'}", "", f"Mu {Muv:.1f} dan {Muh:.1f} kNm/m, geser {V:.0f} dari {vc:.0f} kN/m, retak {cek['retak']:.2f} mm", "retak <= 0,25 mm", ok)
                    kunci = (s["id"], sisi, muka); lama = disain.get(kunci, (PILIH[0], PILIH[0])); disain[kunci] = (max(lama[0], pv or PILIH[-1], key=luas), max(lama[1], ph or PILIH[-1], key=luas))
        # ---- pelat dasar
        pelat = {}; k = "Pelat dasar"
        for s in sel:
            Lp, Lj = sorted(((s["x1"] - s["x0"] + s["t"]) / 1000, (s["y1"] - s["y0"] + s["t"]) / 1000)); ha = ((s["air"] or 0) - s["dasar"]) / 1000
            qu = max(0, GW * (mat - s["dasar"] + s["td"]) / 1000 - 24 * s["td"] / 1000); ql = max(0, tek - GW * ha * .5 - 24 * s["td"] / 1000); cm = min(.125, .0823 + .02 * (Lj / Lp - 1))
            # momen lapangan (gaya angkat, serat atas) dan momen jepit dinding (serat bawah); dinding menyalurkan momen kakinya
            mw = max((koef(((s["y1"] - s["y0"]) + s["t"]) / 1000 / ha)[0], koef(((s["x1"] - s["x0"]) + s["t"]) / 1000 / ha)[0])) * GW * ha ** 3 if ha > 0 else 0
            Ma, Mb = cm * qu * Lp ** 2 + mw * .5, max(cm * ql * Lp ** 2 * .7, mw)
            pa = next((x for x in PILIH if periksa(x, Ma, 1.6 * Ma, s["td"], 50, st)["ok"]), None); pb = next((x for x in PILIH if periksa(x, Mb, 1.6 * Mb, s["td"], 50, st)["ok"]), None)
            b(k, s["nama"], f"atas {nama(pa) if pa else 'tidak cukup'}, bawah {nama(pb) if pb else 'tidak cukup'}", "", f"Momen {Ma:.1f} dan {Mb:.1f} kNm/m, bentang pendek {Lp:.2f} m, tebal {s['td']:.0f} mm", "", bool(pa and pb)); m = (13, 150, 0) if s["td"] >= 250 else (10, 150, 0)
            pelat[s["id"]] = (max(pa or PILIH[-1], m, key=luas), max(pb or PILIH[-1], m, key=luas))
        k = "Pelat tutup"
        for n, q in M.beton.items():
            if q["kelas"] != "tutup" or n.startswith("Bibir") or q.get("lepas"): continue
            x0, x1, y0, y1, z0, z1 = q["tambahan"][0]; l = min(x1 - x0, y1 - y0) / 1000 + .1; t = z1 - z0; Mo = (24 * t / 1000 * 1.2 + 5 * 1.6) * l * l / 8; ck = periksa((10, 150, 0), Mo / 1.4, Mo, t, 40, st); b(k, n, "D10-150 dua arah", "", f"Mu {Mo:.1f} dari {ck['phiMn']:.1f} kNm/m, bentang {l:.2f} m, beban 5 kPa", "", ck["phiMn"] >= Mo)
    lepas, a2, t2 = tangki.struktur(p, M, b, st, periksa, PILIH, luas); fs, tek = min(fs, a2), max(tek, t2)
    T = _tulangan(M, disain, pelat, st, lepas); bbs = _bbs(T["batang"]); kg = sum(x["berat"] for x in bbs); k = "Ringkasan"
    b(k, "Berat besi", kg, "kg", "Dari bar bending schedule, belum sisa potongan"); b(k, "Rasio besi", kg / max(.01, sum(vb.values())), "kg/m3")
    if sel: b(k, "Waterstop", T["waterstop"], "m", "Kaki semua dinding kedap")
    return dict(baris=B, batang=T["batang"], bbs=bbs, waterstop=T["waterstop"], volume=vb, kg=kg, aman_angkat=fs, tekanan=tek, disain=disain, pelat=pelat, tapak=A, terdalam=terdalam, berat=berat, angkat=angkat)


def _tekanan_sudut(sel, berat, isian):
    """tekanan sudut pelat terbesar dari semua gabungan bak penuh dan kosong, pelat dianggap kaku dan persegi. -> (kPa, keterangan)"""
    from itertools import combinations
    x0, x1, y0, y1 = min(s["x0"] - s["t"] for s in sel), max(s["x1"] + s["t"] for s in sel), min(s["y0"] - s["t"] for s in sel), max(s["y1"] + s["t"] for s in sel); L, B = (x1 - x0) / 1000, (y1 - y0) / 1000; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    # titik berat bangunan: dinding dan pelat tiap bak ditimbang memakai volume luar dikurangi volume dalam
    P = [(((s["x1"] - s["x0"] + s["t"]) * (s["y1"] - s["y0"] + s["t"]) * (s["atas"] - s["dasar"] + s["td"]) - (s["x1"] - s["x0"]) * (s["y1"] - s["y0"]) * (s["atas"] - s["dasar"])), (s["x0"] + s["x1"]) / 2, (s["y0"] + s["y1"]) / 2, s) for s in sel]; T = sum(q[0] for q in P); P = [(berat * v / T, x, y, s) for v, x, y, s in P]
    air = {s["id"]: (s["x1"] - s["x0"]) * (s["y1"] - s["y0"]) * ((s["air"] if s["air"] is not None else s["dasar"]) - s["dasar"]) / 1e9 * GW for s in sel}
    for s in sel: air[s["id"]] = max(0, air[s["id"]] - (isian * GW if "sedimentasi" in s["nama"].lower() else 0))
    mati = [(w + (s["x1"] - s["x0"]) * (s["y1"] - s["y0"]) / 1e6 * 5, x, y) for w, x, y, s in P]; pilih = [q for n in range(len(P) + 1) for q in combinations(P, n)] if len(P) <= 12 else [P, []]; o = (0, "")
    for isi in pilih:
        q = mati + [(air[s["id"]], x, y) for _, x, y, s in isi]; W = sum(a[0] for a in q); ex, ey = abs(sum(a[0] * a[1] for a in q) / W - cx) / 1000, abs(sum(a[0] * a[2] for a in q) / W - cy) / 1000; v = W / (L * B) * (1 + 6 * ex / L + 6 * ey / B)
        if v > o[0]: kosong = [s["nama"].lower() for *_, s in P if s not in [i[3] for i in isi]]; o = (v, "semua bak penuh" if not kosong else "yang kosong hanya " + " dan ".join(kosong) if len(kosong) < 3 else "yang penuh hanya " + ", ".join(i[3]["nama"].lower() for i in isi))
    return o


def _pakai_l(s): return s["atas"] - s["dasar"] >= 2600 and min(s["x1"] - s["x0"], s["y1"] - s["y0"]) >= 1500


def _tetangga(M, s, sisi):
    for o in M.sel:
        if o is s: continue
        if sisi in "bt": kena = min(s["y1"], o["y1"]) - max(s["y0"], o["y0"]) > 300; g = s["x0"] - o["x1"] if sisi == "b" else o["x0"] - s["x1"]
        else: kena = min(s["x1"], o["x1"]) - max(s["x0"], o["x0"]) > 300; g = s["y0"] - o["y1"] if sisi == "s" else o["y0"] - s["y1"]
        if kena and 0 <= g <= s["t"] + 1: return o
    return None


# ====================================================================== tulangan
LEWAT_DATAR = {10: 650, 13: 850, 16: 1050, 19: 1250}


def _sudut_luar(jalur, x, y, arah, z):
    """benar kalau dinding tegak lurus di x hanya menerus ke sisi `arah` dari dinding di y, setinggi z"""
    ada = lambda t: any(lo <= x <= hi and any(q["a0"] < t < q["a1"] and q["zb"] < z < q["zt"] for q in sg) for (ax, lo, hi), sg in jalur.items() if ax == 1); return ada(y + arah * 700) and not ada(y - arah * 700)


def _pos(a, b, s): n = max(1, math.ceil((b - a) / s - 1e-6)); return [a + (b - a) * i / n for i in range(n + 1)]
def _gabung(iv):
    o = []
    for a, b in sorted(iv):
        if o and a <= o[-1][1] + 1: o[-1][1] = max(o[-1][1], b)
        else: o.append([a, b])
    return o
def _potong(iv, lub):
    for h0, h1 in lub: iv = [q for a, b in iv for q in ([[a, b]] if h1 <= a or h0 >= b else [[a, h0], [h1, b]]) if q[1] - q[0] > 100]
    return iv


def _tulangan(M, dis, pel, st, lepas=()):
    out = []; ws = 0.0
    def bar(el, d, s, pts):
        pts = [[round(float(q), 1) for q in p] for p in pts]; pj = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        if pj >= 150: out.append(dict(elemen=el, d=d, s=s, pts=pts, L=pj))
    def lewat(el, d, s, f, a, b, h0=None, h1=None):
        """batang lurus a..b (dibagi per 12 m dengan sambungan lewatan), kait h0/h1 = titik ujung kait"""
        maks = 11400; n = max(1, math.ceil((b - a) / maks)); lp = {10: 500, 13: 650, 16: 800, 19: 950}.get(d, 50 * d); step = (b - a + lp * (n - 1)) / n
        for i in range(n):
            u = a + i * (step - lp); v = u + step; p = [f(u), f(v)]
            if i == 0 and h0: p.insert(0, h0)
            if i == n - 1 and h1: p.append(h1)
            bar(el, d, s, p)
    sel = [s for s in M.sel if tangki.beton(s)]
    for q in lepas: bar(*q)
    slv = M.jar.selongsong if hasattr(M, "jar") else []
    # ---- jalur dinding: gabungkan dinding yang berimpit
    jalur = {}
    for s in sel:
        t = s["t"]
        for sisi, ax, lo, hi, a0, a1 in (("s", 0, s["y0"] - t, s["y0"], s["x0"] - t, s["x1"] + t), ("u", 0, s["y1"], s["y1"] + t, s["x0"] - t, s["x1"] + t), ("b", 1, s["x0"] - t, s["x0"], s["y0"] - t, s["y1"] + t), ("t", 1, s["x1"], s["x1"] + t, s["y0"] - t, s["y1"] + t)):
            jalur.setdefault((ax, lo, hi), []).append(dict(sel=s, sisi=sisi, a0=a0, a1=a1, zb=s["dasar"], zt=s["atas"], td=s["td"]))
    for (ax, lo, hi), sg in jalur.items():
        tt = (lo + hi) / 2; p3 = (lambda a, t, z: [a, t, z]) if ax == 0 else (lambda a, t, z: [t, a, z]); arah = {0: "x", 1: "y"}[ax]; el = "Dinding"
        ls = [q for q in slv if q["sumbu"] == (1 if ax == 0 else 0) and lo - 5 < q["p"][1 if ax == 0 else 0] < hi + 5]; ls = [(q["p"][ax], q["p"][2], q["od"] / 2 + 15, q["od"]) for q in ls]
        for a, b in _gabung([[q["a0"], q["a1"]] for q in sg]):
            iv = [q for q in sg if q["a0"] < b and q["a1"] > a]
            pot = sorted({q[k] for q in iv for k in ("a0", "a1")}); ws += (b - a) / 1000 - (0 if ax == 0 else sum(.2 for s_ in jalur if s_[0] == 0 and a - 1 < (s_[1] + s_[2]) / 2 < b + 1 and any(q["a0"] < tt < q["a1"] for q in jalur[s_])))
            for muka in ("lo", "hi"):
                sg_ = 1 if muka == "lo" else -1; f0 = lo if muka == "lo" else hi
                def rencana(q):   # muka yang menghadap ruang bak = "dalam"
                    dl = (q["sisi"] in "ub") == (muka == "lo") if ax == 0 else (q["sisi"] == "t") == (muka == "lo"); return dis.get((q["sel"]["id"], q["sisi"], "dalam" if dl else "luar"), (PILIH[0], PILIH[0])), dl
                for u, v in zip(pot, pot[1:]):
                    kena = [q for q in iv if q["a0"] <= u + 1 and q["a1"] >= v - 1]
                    if not kena or v - u < 60: continue
                    rv = max((rencana(q)[0][0] for q in kena), key=luas); rh = max((rencana(q)[0][1] for q in kena), key=luas); q0 = min(kena, key=lambda q: q["zb"]); zb, zt, td = q0["zb"], max(q["zt"] for q in kena), q0["td"]
                    d, sp, ex = rv; tv = f0 + sg_ * (50 + d / 2); u1 = u + (50 + d if u == a else sp / 2); v1 = v - (50 + d if v == b else sp / 2)
                    if v1 - u1 < 1: ps = [(u1 + v1) / 2] if u != a and v != b and v - u > 100 else []
                    else: ps = _pos(u1, v1, sp)
                    zf = zb - td + 90; kaki = tv + (-sg_ if any(q["sel"] is q0["sel"] and rencana(q)[1] for q in kena) and False else sg_) * 0
                    dalamnya = (1 if q0["sisi"] in ("u", "t") else -1); kaki = tv - dalamnya * 300       # kaki masuk ke pelat bak yang terdalam
                    for x in ps:
                        for c, zz, r, _ in ls:
                            if zb < zz < zt and abs(x - c) < r: x = c + (r if x >= c else -r)
                        bar(el, d, sp, [p3(x, kaki, zf), p3(x, tv, zf), p3(x, tv, zt - 50)])
                    if ex:
                        for x in _pos(u1 + sp / 2, v1 - sp / 2, 300) if v1 - u1 > sp else []: bar("Tambahan kaki dinding", ex, 300, [p3(x, kaki, zf), p3(x, tv, zf), p3(x, tv, zb + 1200)])
                # mendatar menerus sepanjang bagian yang ada di elevasi itu
                rh = max((rencana(q)[0][1] for q in iv), key=luas); d, sp, _ = rh; dv = max(rencana(q)[0][0][0] for q in iv); th = f0 + sg_ * (50 + dv + d / 2)
                for z in _pos(min(q["zb"] for q in iv) + 60, max(q["zt"] for q in iv) - 70, sp):
                    for c, zz, r, _ in ls:
                        if abs(z - zz) < r: z = zz + (r if z >= zz else -r)
                    for e0, e1 in _gabung([[q["a0"], q["a1"]] for q in iv if q["zb"] - q["td"] < z < q["zt"] - 40]):
                        # di sudut luar bangunan, sisi luar satu dinding dibelokkan sepanjang lewatan supaya tarikan akibat tanah tersalur
                        k0, k1 = ((LEWAT_DATAR.get(d, 65 * d), dv + d) if ax == 0 and _sudut_luar(jalur, e, tt, sg_, z) else (100, 0) for e in (e0 + 1, e1 - 1)); u, v = e0 + 50 + dv + k0[1], e1 - 50 - dv - k1[1]
                        lewat(el, d, sp, lambda x: p3(x, th, z), u, v, p3(u, th + sg_ * k0[0], z), p3(v, th + sg_ * k1[0], z))
        for c, z, r, od in ls:
            if od > 200:
                a, b = next(q for q in _gabung([[q["a0"], q["a1"]] for q in sg]) if q[0] < c < q[1]); q0 = min((q for q in sg if q["a0"] < c < q["a1"]), key=lambda q: q["zb"]); zt = max(q["zt"] for q in sg if q["a0"] < c < q["a1"])
                for th, luar in ((lo + 75, -1), (hi - 75, 1)):
                    for q in (-1, 1):
                        r = od / 2 + 32; bar("Tepi selongsong 6 inci", 13, 0, [p3(c + q * r, th, max(z - 600, q0["zb"] - q0["td"] + 60)), p3(c + q * r, th, z + min(600, max(150, zt - 50 - z)))])
                        # ujung dinding lebih dekat dari 700: sisa panjangnya dibelokkan ke dinding tegak lurus, paling sedikit sepanjang kait
                        u, v = max(c - 700, a + 75), min(c + 700, b - 75); pt = [p3(u, th, z + q * r), p3(v, th, z + q * r)]
                        for e, sisa, k in ((a, u - c + 700, 0), (b, c + 700 - v, -1)):
                            if sisa > 1:
                                ar = luar if any(l0 - 1 <= e <= l1 + 1 and any(w["a0"] < th + luar * 400 < w["a1"] and w["zb"] < z < w["zt"] for w in g_) for (x_, l0, l1), g_ in jalur.items() if x_ != ax) else -luar
                                pt.insert(0 if k == 0 else len(pt), p3(u if k == 0 else v, th + ar * max(210, sisa), z + q * r))
                        bar("Tepi selongsong 6 inci", 13, 0, pt)
    # ---- L sudut di sisi dalam tiap bak yang tinggi
    for s in sel:
        if not _pakai_l(s): continue
        for x, y, dx, dy in ((s["x0"], s["y0"], 1, 1), (s["x1"], s["y0"], -1, 1), (s["x0"], s["y1"], 1, -1), (s["x1"], s["y1"], -1, -1)):
            o = 50 + 13 + 7
            for z in _pos(s["dasar"] + 135, s["atas"] - 145, 150): bar("L sudut dinding", 13, 150, [[x + dx * 730, y - dy * o, z], [x - dx * o, y - dy * o, z], [x - dx * o, y + dy * 730, z]])
    # ---- pelat dasar per elevasi
    for z in sorted({s["dasar"] for s in sel}):
        ss = [s for s in sel if s["dasar"] == z]; dl = [s for s in sel if s["dasar"] < z]; td = ss[0]["td"]; kt = lambda s: (s["x0"] - s["t"], s["x1"] + s["t"], s["y0"] - s["t"], s["y1"] + s["t"])
        for ar in (0, 1):
            i, j = (0, 2) if ar == 0 else (2, 0); lo, hi = min(kt(s)[j] for s in ss), max(kt(s)[j + 1] for s in ss)
            for lap in ("atas", "bawah"):
                # arah pendek memikul momen, arah panjang susut
                def rcn(s): pd = ((s["x1"] - s["x0"]) <= (s["y1"] - s["y0"])) == (ar == 0); q = pel[s["id"]][0 if lap == "atas" else 1]; return q if pd else ((13, 150, 0) if lap == "atas" and td >= 250 else (10, 150 if td < 250 else 125, 0))
                q = max((rcn(s) for s in ss), key=luas); d, sp, ex = q; zz = z - 50 - d / 2 - (d if ar else 0) if lap == "atas" else z - td + 50 + d / 2 + (d if ar else 0); hk = (td - 140) * (-1 if lap == "atas" else 1)
                for x in _pos(lo + 60, hi - 60, sp):
                    iv = _gabung([[kt(s)[i], kt(s)[i + 1]] for s in ss if kt(s)[j] < x < kt(s)[j + 1]])
                    for e0, e1 in iv:
                        dekat = [kt(s) for s in dl if kt(s)[j] < x < kt(s)[j + 1]]; m0 = any(abs(k[i + 1] - s_) < 400 for k in dekat for s_ in [e0]); m1 = any(abs(k[i] - s_) < 400 for k in dekat for s_ in [e1])
                        f = (lambda u, w=zz: [u, x, w]) if ar == 0 else (lambda u, w=zz: [x, u, w]); u, v = e0 + 50, e1 - 50; lewat("Pelat dasar", d, sp, f, u, v, None if m0 else f(u, zz + hk), None if m1 else f(v, zz + hk))
    # ---- sekat, pelat tutup, dudukan, talang
    for n, q in M.beton.items():
        x0, x1, y0, y1, z0, z1 = q["tambahan"][0]; kl = q["kelas"]
        if kl == "sekat":
            ax = 0 if x1 - x0 > y1 - y0 else 1; a0, a1 = (x0, x1) if ax == 0 else (y0, y1); tm = (y0 + y1) / 2 if ax == 0 else (x0 + x1) / 2; p3 = (lambda a, t, z: [a, t, z]) if ax == 0 else (lambda a, t, z: [t, a, z]); d = 13 if "pra-sed" in n else 10
            alas = any(abs(s["dasar"] - z0) < 1 for s in sel)
            for i, x in enumerate(_pos(a0 + 75, a1 - 75, 150)): bar("Sekat", d, 150, ([p3(x, tm + (300 if i % 2 else -300), z0 - 160)] if alas else []) + [p3(x, tm, z0 - 160 if alas else z0 + 50), p3(x, tm, z1 - 50)])
            for z in _pos(z0 + 60, z1 - 70, 150): bar("Sekat", d, 150, [p3(a0 - 150, tm + d, z), p3(a1 + 150, tm + d, z)])
            if not alas:
                for o in (-25, 25): bar("Tepi lubang", 13, 0, [p3(a0 - 150, tm + o, z0 + 57), p3(a1 + 150, tm + o, z0 + 57)])
        elif kl == "tutup" and not n.startswith("Bibir") and not q.get("lepas"):
            hl = q["lubang"]
            for x in _pos(x0 + 75, x1 - 75, 150):
                for u, v in _potong([[y0 - 150, y1 + 150]], [(h[2] - 40, h[3] + 40) for h in hl if h[0] - 40 < x < h[1] + 40]): bar("Pelat tutup", 10, 150, [[x, u, z0 + 45], [x, v, z0 + 45]])
            for y in _pos(y0 + 75, y1 - 75, 150):
                for u, v in _potong([[x0 - 150, x1 + 150]], [(h[0] - 40, h[1] + 40) for h in hl if h[2] - 40 < y < h[3] + 40]): bar("Pelat tutup", 10, 150, [[u, y, z0 + 55], [v, y, z0 + 55]])
            for x in _pos(x0 + 150, x1 - 150, 300):
                for u, v in ((y0 - 150, y0 + 750), (y1 - 750, y1 + 150)):
                    for e, f_ in _potong([[u, v]], [(h[2] - 40, h[3] + 40) for h in hl if h[0] - 40 < x < h[1] + 40]): bar("Pelat tutup", 10, 300, [[x, e, z1 - 45], [x, f_, z1 - 45]])
            for h in hl:
                for k in (47, 82):
                    for x in (h[0] - k, h[1] + k): bar("Tepi lubang", 13, 0, [[x, max(y0 - 150, h[2] - 520), z0 + 46], [x, min(y1 + 150, h[3] + 520), z0 + 46]])
                    for y in (h[2] - k, h[3] + k):
                        if y0 - 150 < y < y1 + 150: bar("Tepi lubang", 13, 0, [[max(x0 - 150, h[0] - 520), y, z0 + 60], [min(x1 + 150, h[1] + 520), y, z0 + 60]])
        elif kl == "pad" and "tangga" not in n:
            zm = (z0 + z1) / 2
            for x in _pos(x0 + 60, x1 - 60, 200): bar("Dudukan alat", 10, 200, [[x, y0 + 50, zm - 5], [x, y1 - 50, zm - 5]])
            for y in _pos(y0 + 60, y1 - 60, 200): bar("Dudukan alat", 10, 200, [[x0 + 50, y, zm + 5], [x1 - 50, y, zm + 5]])
        elif kl == "talang":
            tx = (lambda v: x1 - v) if M.__dict__.get("diputar") else (lambda v: x0 + v)      # talang menempel di dinding sisi keluar
            for y in _pos(y0 + 60, y1 - 60, 150): bar("Talang", 8, 150, [[tx(-150), y, z0 + 40], [tx(230), y, z0 + 40], [tx(230), y, z0 + 185]])
            for x, z in ((tx(40), z0 + 30), (tx(215), z0 + 150)): bar("Talang", 8, 150, [[x, y0 - 120, z], [x, y1 + 120, z]])
    return dict(batang=out, waterstop=round(ws, 2))


KODE = {"Pelat dasar": "PD", "Dinding": "DD", "Tambahan kaki dinding": "DK", "L sudut dinding": "LS", "Sekat": "SK", "Pelat tutup": "PT", "Tepi lubang": "TL", "Tepi selongsong 6 inci": "TS", "Dudukan alat": "DA", "Talang": "TB"}


def _bbs(batang):
    """kelompokkan batang dengan bentuk sama. Panjang potong = jumlah kaki - susut bengkokan 2 x diameter tiap 90 derajat"""
    g = {}
    for b in batang:
        kaki = [round(math.dist(u, v) / 10) * 10 for u, v in zip(b["pts"], b["pts"][1:])]
        if len(kaki) > 1 and kaki[0] > kaki[-1]: kaki = kaki[::-1]
        g.setdefault((b["elemen"], b["d"], b["s"], tuple(kaki)), []).append(b)
    urut = list(KODE); o = []; no = {}
    for (el, d, s, kaki), q in sorted(g.items(), key=lambda x: (urut.index(x[0][0]) if x[0][0] in urut else 99, -x[0][1], x[0][3])):
        k = KODE.get(el, "XX"); no[k] = no.get(k, 0) + 1; pj = sum(kaki) - 2 * d * (len(kaki) - 1); kode = f"{k}-{no[k]:02d}"
        for b in q: b["kode"] = kode
        o.append(dict(kode=kode, elemen=el, d=d, jarak=s, bentuk={1: "Lurus", 2: "L", 3: "U"}.get(len(kaki), "Lain"), kaki=list(kaki), jumlah=len(q), potong=pj, total_m=len(q) * pj / 1000, berat=len(q) * pj / 1000 * d * d * .006165))
    return o
