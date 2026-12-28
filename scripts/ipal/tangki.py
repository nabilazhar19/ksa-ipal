"""Tangki pabrikan (FRP atau baja): bentuk, pelat dudukan, gaya angkat air tanah, dan ukuran awal dinding.
Bak dengan "bahan" selain beton dikelompokkan: bak yang sekatnya berimpit menjadi satu tangki. Pelat dudukan, pelebaran pelat, dan
pelat tutup dipilih sendiri dari yang betonnya paling sedikit dan masih aman. Ukuran dinding dan rusuk di sini ukuran awal untuk
pesanan; pabrik tetap mengeluarkan hitungan dan sertifikatnya."""
import math
from .geo import balok, kotak, silinder

GW = 9.81
# tegangan lentur izin (MPa), modulus jangka panjang (MPa), berat (kN/m3), tambahan tebal karat (mm)
BAHAN = {"frp": dict(nama="FRP", izin=14.0, E=4000.0, berat=17.0, karat=0.0), "baja": dict(nama="Baja", izin=140.0, E=200000.0, berat=78.5, karat=1.5)}
AMAN = 1.2
beton = lambda s: s.get("bahan", "beton") == "beton"


def isi(s, air=None, dasar=None):
    """isi air (m3) sebuah bak menurut bentuknya"""
    air = s.get("air") if air is None else air; z0 = s["dasar"] if dasar is None else dasar
    if air is None: return 0.0
    L, W, h = (s["x1"] - s["x0"]) / 1000, (s["y1"] - s["y0"]) / 1000, max(0, air - z0) / 1000
    if s.get("bentuk") == "tegak": return math.pi / 4 * min(L, W) ** 2 * h
    if s.get("bentuk") == "rebah":
        r = W / 2; f = lambda q: r * r * math.acos(1 - q / r) - (r - q) * math.sqrt(max(0, 2 * r * q - q * q)); a = (z0 - s["dasar"]) / 1000
        return L * (f(min(2 * r, a + h)) - f(max(0, a)))
    return L * W * h


def luas(s):
    """luas muka air (m2)"""
    L, W = (s["x1"] - s["x0"]) / 1000, (s["y1"] - s["y0"]) / 1000
    if s.get("bentuk") == "tegak": return math.pi / 4 * min(L, W) ** 2
    if s.get("bentuk") == "rebah" and s.get("air") is not None: h = min(W, max(0, (s["air"] - s["dasar"]) / 1000)); return L * 2 * math.sqrt(max(0, h * (W - h)))
    return L * W


def kelompok(sel):
    """[[bak, ...], ...] bak pabrikan yang menempel menjadi satu tangki"""
    sisa = [s for s in sel if not beton(s)]; o = []
    while sisa:
        g = [sisa.pop(0)]; i = 0
        while i < len(g):
            a = g[i]; i += 1
            for b in list(sisa):
                dx = max(b["x0"] - a["x1"], a["x0"] - b["x1"]); dy = max(b["y0"] - a["y1"], a["y0"] - b["y1"])
                if a.get("bentuk") != "tegak" and max(dx, dy) <= a["t"] + 1 and min(dx, dy) < 0 and b.get("bentuk") == a.get("bentuk"): g.append(b); sisa.remove(b)
        o.append(sorted(g, key=lambda s: (s["x0"], s["y0"])))
    return o


def ukuran(g):
    """batas luar satu tangki dan isinya kalau tenggelam (m3), luas laminasi (m2)"""
    s = g[0]; t = s["t"]; X = [min(q["x0"] for q in g) - t, max(q["x1"] for q in g) + t, min(q["y0"] for q in g) - t, max(q["y1"] for q in g) + t]; zb, zt = min(q["dasar"] for q in g) - t, max(q["atas"] for q in g) + t
    L, W, H = (X[1] - X[0]) / 1000, (X[3] - X[2]) / 1000, (zt - zb) / 1000; b = s.get("bentuk")
    if b == "rebah": V = math.pi / 4 * W * W * L; A = math.pi * W * L + (len(g) + 1) * math.pi / 4 * W * W
    elif b == "tegak": V = math.pi / 4 * W * W * H; A = math.pi * W * H + math.pi / 2 * W * W
    else: V = L * W * H; A = 2 * (L * W + L * H + W * H) + sum((q["y1"] - q["y0"]) * (q["atas"] - q["dasar"]) for q in g[1:]) / 1e6
    return dict(x=X, zb=zb, zt=zt, L=L, W=W, H=H, V=V, A=A, t=t, bentuk=b or "kotak", bahan=s["bahan"])


def dinding(p, g, u=None):
    """tegangan dinding dan rusuk untuk tekanan terbesar dari luar (tangki kosong) dan dari dalam (tangki penuh)"""
    u = u or ukuran(g); m = BAHAN[u["bahan"]]; tn = p["tanah"]; K0 = 1 - math.sin(math.radians(tn["phi"])); mat = -abs(tn["muka_air_tanah"]); zb = u["zb"] / 1000; d = max(0, -zb); ha = max(0, mat - zb); t = max(.1, u["t"] - m["karat"])
    luar = K0 * (tn["berat"] * (d - ha) + (tn["berat"] - GW) * ha + tn["beban_permukaan"]) + GW * ha if d else 0; dalam = GW * max(((q["air"] if q["air"] is not None else q["atas"]) - q["dasar"]) / 1000 for q in g); q = max(luar, dalam)
    o = dict(tekanan=q, luar=luar, dalam=dalam)
    if u["bentuk"] == "kotak":
        bentang = min(max((s["x1"] - s["x0"]) for s in g), u["H"] * 1000); jr = [b for b in range(150, 651, 50) if q / 1000 * b * b / (2 * t * t) <= m["izin"] and q / 1000 * b ** 3 / (32 * m["E"] * t ** 3) <= .01]; b = max(jr, default=None); o["rusuk"] = b
        if b: o.update(tegangan=q / 1000 * b * b / (2 * t * t), modulus=q * (b / 1000) * (bentang / 1000) ** 2 / 10 / m["izin"] * 1000, bentang=bentang)
        else: b = 150; o.update(tegangan=q / 1000 * b * b / (2 * t * t), modulus=None, bentang=bentang)
        o["ok"] = o["rusuk"] is not None; o["izin"] = m["izin"]
    else:
        r = u["W"] * 500; ls = [s["x1"] - s["x0"] for s in g] if u["bentuk"] == "rebah" else [u["H"] * 1000]; pcr = lambda l: .92 * m["E"] * (t / r) ** 2.5 / (l / r) * 1000 / 3
        jr = [b for b in range(250, 2001, 50) if pcr(b) >= luar]; o["rusuk"] = min(max(jr), round(max(ls))) if jr else None; o.update(tegangan=q / 1000 * r / t, izin=m["izin"], tekuk=pcr(o["rusuk"] or 250), ok=bool(jr) and q / 1000 * r / t <= m["izin"], modulus=None, bentang=max(ls))
    o["kg"] = u["A"] * u["t"] / 1000 * m["berat"] * 1000 / GW * (1.3 if u["bentuk"] == "kotak" else 1.12); return o


def angkat(p, u, kg, td, lebih, tt):
    """imbangan angkat satu tangki kosong: berat dalam air dibagi gaya angkat tangki. Tanah hanya yang tepat di atas pelat"""
    tn = p["tanah"]; mat = -abs(tn["muka_air_tanah"]) * 1000; A = (u["L"] + 2 * lebih / 1000) * (u["W"] + 2 * lebih / 1000); T = u["L"] * u["W"] if u["bentuk"] != "tegak" else math.pi / 4 * u["W"] ** 2
    def berat(a, z0, z1, g):      # berat lapisan z0..z1, bagian di bawah muka air dikurangi berat air
        if z1 <= z0: return 0
        b = max(0, min(z1, mat) - z0); return a * (g * (z1 - z0) - GW * b) / 1000
    atas = u["zt"] + tt if tt else u["zt"]; W = berat(A, u["zb"] - td, u["zb"], 24) + (berat(A, u["zt"], u["zt"] + tt, 24) if tt else 0) + berat(A - T, u["zb"], min(0, u["zt"]), tn["berat"]) + (berat(A, atas, 0, tn["berat"]) if tt else berat(A, atas, 0, tn["berat"]))
    n = max(0, min(1, (mat - u["zb"]) / (u["zt"] - u["zb"]))); F = u["V"] * n * GW - kg * GW / 1000
    beton_ = A * (td + tt) / 1000; penuh = A * td / 1000 * 24 + A * tt / 1000 * 24 + kg * GW / 1000 + max(0, A - T) * max(0, min(0, u["zt"]) - u["zb"]) / 1000 * tn["berat"] + A * max(0, -atas) / 1000 * tn["berat"]
    return dict(berat=W, angkat=max(0, F), aman=W / F if F > .1 else 99.0, beton=beton_, A=A, mati=penuh)


def rencana(p, g):
    """pelat dudukan paling hemat yang aman: tebal, pelebaran, dan pelat tutup"""
    u = ukuran(g); kg = dinding(p, g, u)["kg"]; o = p.get("tangki") or {}; s = g[0]; pil = lambda k, d: [s[k]] if s.get(k) is not None else [o[k]] if o.get(k) is not None else d
    terkubur = u["zt"] < -100; maks = o.get("lebih_maks", 600); best = None; tetap = s.get("_td")
    for tt in pil("pelat_tutup", [0, 120, 150, 200] if terkubur else [0]):
        for td in ([tetap] if tetap else pil("tebal_pelat", range(200, 651, 50))):
            for l in pil("lebih", range(150, maks + 1, 50)):
                a = angkat(p, u, kg, td, l, tt); n = a["beton"] + .05 * a["A"] + (.25 if tt else 0); n = n if a["aman"] >= AMAN else 1e6 - a["aman"]
                if best is None or n < best[0]: best = (n, dict(a, td=td, lebih=l, tutup=tt))
    return dict(best[1], u=u, kg=kg)


# ====================================================================== bentuk
def _cincin(x0, x1, yc, zc, ro, ri, n=32):
    P = lambda x, r, i: [x, yc + r * math.cos(2 * math.pi * i / n), zc + r * math.sin(2 * math.pi * i / n)]; f = []
    for i in range(n):
        j = i + 1; f += [[P(x0, ro, i), P(x0, ro, j), P(x1, ro, j), P(x1, ro, i)][::-1], [P(x0, ri, i), P(x0, ri, j), P(x1, ri, j), P(x1, ri, i)], [P(x0, ro, i), P(x0, ro, j), P(x0, ri, j), P(x0, ri, i)], [P(x1, ro, i), P(x1, ro, j), P(x1, ri, j), P(x1, ri, i)][::-1]]
    from .geo import volume
    return f if volume(f) > 0 else [q[::-1] for q in f]


def _cakram(x0, x1, yc, zc, r, n=32):
    P = lambda x, i: [x, yc + r * math.cos(2 * math.pi * i / n), zc + r * math.sin(2 * math.pi * i / n)]; f = [[P(x0, i) for i in range(n)][::-1], [P(x1, i) for i in range(n)]] + [[P(x0, i), P(x0, i + 1), P(x1, i + 1), P(x1, i)] for i in range(n)]
    from .geo import volume
    return f if volume(f) > 0 else [q[::-1] for q in f]


def _pipa_tegak(x, y, z0, z1, d, t, n=32):
    c = _cincin(z0, z1, 0, 0, d / 2, d / 2 - t, n); return [[[x + q[1], y + q[2], q[0]] for q in f] for f in c]


def bangun(M, p):
    """badan tangki, leher manhole, pelat dudukan, lantai kerja, dan angkur untuk semua bak pabrikan"""
    M.tangki = []; M.kulit = []
    for i, g in enumerate(kelompok(M.sel)):
        s = g[0]
        if s["bahan"] not in BAHAN: raise SystemExit(f"Bahan bak '{s['bahan']}' tidak dikenal. Pilihan: beton, {', '.join(BAHAN)}")
        r = rencana(p, g); u = r["u"]; X = u["x"]; t = u["t"]; nm = f"Tangki {BAHAN[s['bahan']]['nama']} {i + 1}"; w = "frp" if s["bahan"] == "frp" else "baja"; l = r["lebih"]; kode = f"TK-{i + 1:02d}"; mh = []
        naik = max(100, u["zt"] + 150) if u["zt"] < 100 else u["zt"] + 100
        for q in g:
            q["td"] = r["td"]; q["lebih"] = l; q["tangki"] = kode; cx, cy = (q["x0"] + q["x1"]) / 2, (q["y0"] + q["y1"]) / 2; d = min(600, q["x1"] - q["x0"] - 40, q["y1"] - q["y0"] - 200); d = d if d >= 250 else 250
            tg = [a[:2] for n in p["tambahan"].get("pipa", []) for j in (n["jalur"] if isinstance(n["jalur"][0][0], list) else [n["jalur"]]) for a, b in zip(j, j[1:]) if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 1 and min(a[2], b[2]) < u["zt"] < max(a[2], b[2])]      # pipa tegak yang menembus atap tangki; lubang orang digeser supaya tidak bertabrakan
            bebas = lambda x, y, d: all(math.hypot(x - a, y - b) > d / 2 + 90 for a, b in tg); cal = [(x, y, e) for e in ([d, 500, 450] if d >= 500 else [d]) for fy in (0, .5, -.5) for fx in (0, -1, 1, -.5, .5) for x, y in [(cx + fx * max(0, (q["x1"] - q["x0"]) / 2 - e / 2 - 30), cy + fy * max(0, (q["y1"] - q["y0"]) / 2 - e / 2 - 60) * (0 if u["bentuk"] == "rebah" else 1))]]; mh.append(next((c for c in cal if bebas(*c)), (cx, cy, d)))
        if u["bentuk"] == "rebah":
            yc, zc, ro = (X[2] + X[3]) / 2, (u["zb"] + u["zt"]) / 2, (X[3] - X[2]) / 2; bg = [(w, _cincin(X[0], X[1], yc, zc, ro, ro - t))] + [(w, _cakram(a, a + t, yc, zc, ro - t)) for a in [X[0]] + [q["x1"] for q in g]]
        elif u["bentuk"] == "tegak":
            cx, cy = (X[0] + X[1]) / 2, (X[2] + X[3]) / 2; d = X[1] - X[0]; bg = [(w, _pipa_tegak(cx, cy, u["zb"], u["zt"], d, t)), (w, silinder(cx, cy, u["zb"], u["zb"] + t, d - 2 * t, 32))]
        else: bg = [(w, balok([X + [u["zb"], u["zt"]]], [[q["x0"], q["x1"], q["y0"], q["y1"], q["dasar"], q["atas"]] for q in g] + [[a - d / 2, a + d / 2, b - d / 2, b + d / 2, q["atas"] - 1, u["zt"]] for (a, b, d), q in zip(mh, g)])[0])]
        M.tambah(f"{nm}, badan dan sekat", "tangki", bg, f"Tebal {t:g} mm, {len(g)} ruang", True)
        M.tambah(f"{nm}, leher dan tutup manhole", "tangki", [(w, _pipa_tegak(a, b, u["zt"] - 5, naik, d, 8, 20)) for a, b, d in mh] + [("gelap", silinder(a, b, naik, naik + 20, d + 40, 20)) for a, b, d in mh], "Tutup rapat, dikunci"); M.leher = getattr(M, "leher", []) + mh
        S = [X[0] - l, X[1] + l, X[2] - l, X[3] + l]; pd = f"Pelat dudukan tangki {i + 1}"; M.solid(pd, "dasar", "beton2", [S + [u["zb"] - r["td"], u["zb"]]], [], "Tebal dan lebar dari hitungan gaya angkat", "dasar"); M.beton[pd]["lepas"] = True
        M.solid(f"Lantai kerja tangki {i + 1}", "lk", "lk", [S + [u["zb"] - r["td"] - 50, u["zb"] - r["td"]]], [])
        if r["tutup"]:
            pt = f"Pelat tutup tangki {i + 1}"; M.solid(pt, "tutup", "beton", [S + [u["zt"], u["zt"] + r["tutup"]]], [[a - d / 2 - 20, a + d / 2 + 20, b - d / 2 - 20, b + d / 2 + 20, u["zt"], u["zt"] + r["tutup"]] for a, b, d in mh], "Menahan tangki dan beban di atasnya", "tutup"); M.beton[pt]["lepas"] = True
        F = r["angkat"] * AMAN; kn = (p.get("tangki") or {}).get("angkur_kn") or 10; n = max(4, 2 * math.ceil(F / kn / 2)) if F else 4; b = []; xa = []
        for k in range(n // 2):
            x = X[0] + u["L"] * 1000 * (k + .5) / (n // 2); lh = 60; x = next((x + e for e in sorted(range(-600, 601, 20), key=abs) if X[0] + 60 < x + e < X[1] - 60 and all(abs(x + e - a) > d / 2 + 60 for a, _, d in mh) and all(abs(x + e - v) > 90 for v in xa)), x); xa.append(x)
            for y0, y1 in ((X[2] - 12, X[2] - 2), (X[3] + 2, X[3] + 12)): b.append(("galv", kotak(x - lh / 2, x + lh / 2, y0, y1, u["zb"], u["zt"] + 10 if not r["tutup"] else u["zt"] - 2)))
            if not r["tutup"]: b.append(("galv", kotak(x - lh / 2, x + lh / 2, X[2] - 12, X[3] + 12, u["zt"] + 2, u["zt"] + 12)))
        M.tambah(f"{nm}, angkur", "tangki", b, f"{n} titik angkur, masing-masing minimal {max(kn, math.ceil(F / n)):g} kN")
        M.tangki.append(dict(r, kode=kode, nama=nm, sel=g, plat=S, dinding=dinding(p, g, u), angkur=n, angkur_x=xa, angkur_kn=max(kn, math.ceil(F / n)), pelat=pd, pelat_tutup=f"Pelat tutup tangki {i + 1}" if r["tutup"] else None))
        k = X + [u["zb"], u["zt"]]; M.kulit.append(([k], [[q["x0"], q["x1"], q["y0"], q["y1"], q["dasar"], q["atas"]] for q in g] if u["bentuk"] == "kotak" else [[X[0] + t, X[1] - t, X[2] + t, X[3] - t, u["zb"] + t, u["zt"] - t]]))


# ====================================================================== hitungan dan tulangan
def struktur(p, M, b, st, periksa, PILIH, luas_besi):
    """baris hitungan tiap tangki -> [batang tulangan]"""
    tn = p["tanah"]; asumsi = "" if tn["ada_sondir"] else ", ASUMSI"; out = []; min_aman = 99; tek_maks = 0
    nm = lambda q: f"D{q[0]}-{q[1]}"
    for T in M.tangki:
        u, d = T["u"], T["dinding"]; k = f"{T['nama']} ({T['kode']})"; m = BAHAN[u["bahan"]]; air = sum(isi(s) for s in T["sel"]) * GW
        b(k, "Gaya angkat air tanah, tangki kosong", T["angkat"], "kN", f"Isi tenggelam {u['V']:.2f} m3 dikurangi berat tangki, muka air tanah {tn['muka_air_tanah']:g} m{asumsi}")
        b(k, "Angka aman gaya angkat", T["aman"], "", f"Berat dalam air {T['berat']:.0f} kN: pelat {T['td']} mm, lebih {T['lebih']} mm keliling" + (f", pelat tutup {T['tutup']} mm" if T["tutup"] else "") + ", dan tanah di atas pelat", f">= {AMAN:g}".replace(".", ","), T["aman"] >= AMAN); min_aman = min(min_aman, T["aman"])
        tek = (T["mati"] + air) / T["A"] + 5; tek_maks = max(tek_maks, tek); b(k, "Tekanan ke tanah saat penuh", tek, "kPa", "Termasuk beban orang dan alat 5 kPa", f"<= {tn['izin_kpa']}{' (asumsi)' if asumsi else ''}", tek <= tn["izin_kpa"])
        b(k, "Tegangan dinding", d["tegangan"], "MPa", f"Tebal {u['t']:g} mm" + (f" dikurangi karat {m['karat']:g} mm" if m["karat"] else "") + f", tekanan {d['tekanan']:.0f} kPa" + (f", rusuk tiap {d['rusuk']} mm" if d["rusuk"] else ", jarak rusuk 150 mm pun belum cukup"), f"<= {d['izin']:g}", d["ok"])
        if d["modulus"]: b(k, "Rusuk dinding, modulus penampang minimal", d["modulus"], "cm3", f"Bentang {d['bentang'] / 1000:.2f} m, jarak {d['rusuk']} mm. Syarat pesanan ke pabrik")
        elif u["bentuk"] != "kotak": b(k, "Tekanan luar yang aman dari tekuk", d.get("tekuk", 0), "kPa", f"Cincin penguat tiap {d['rusuk'] or '-'} mm, angka aman 3", f">= {d['luar']:.0f}", d["ok"])
        b(k, "Angkur", T["angkur"], "titik", f"Masing-masing minimal {T['angkur_kn']} kN" + (", tangki ditahan pelat tutup" if T["tutup"] else ", sabuk ke pelat dudukan"))
        # pelat dudukan: saat terangkat ditahan angkur di tepi, saat penuh memikul tekanan tanah di bagian yang menjorok
        l = T["lebih"] / 1000; Ma = max(tek * l * l / 2, .1); w = (24 - GW) * T["td"] / 1000 + (T["angkat"] / T["A"]); Mb = max(w * u["W"] ** 2 / 8, tek * l * l / 2); pil = [q for q in PILIH if not q[2]]
        a = next((q for q in pil if periksa(q, Mb, 1.6 * Mb, T["td"], 50, st)["ok"]), None); bw = next((q for q in pil if periksa(q, Mb, 1.6 * Mb, T["td"], 50, st)["ok"]), None); b(k, "Tulangan pelat dudukan", f"dua lapis {nm(a) if a else 'tidak cukup'}", "", f"Momen {Mb:.1f} kNm/m, tebal {T['td']} mm", "", bool(a)); a = a or PILIH[-1]; X = T["plat"]; z0, z1 = u["zb"] - T["td"], u["zb"]
        out += _jala("Pelat dasar", X, z0, z1, a[0], a[1], 50, [], kait=True)
        if T["tutup"]:
            q = M.beton[T["pelat_tutup"]]; L_ = u["W"] + .1; q0 = max(T["angkat"] / T["A"], 5 * 1.6 + 24 * T["tutup"] / 1000 * 1.2); Mo = q0 * L_ * L_ / 8; c = next((x for x in pil if periksa(x, Mo / 1.4, Mo, T["tutup"], 40, st)["phiMn"] >= Mo), None); b(k, "Tulangan pelat tutup", nm(c) if c else "tidak cukup", "", f"Momen {Mo:.1f} kNm/m, beban orang 5 kPa. Tidak untuk kendaraan", "", bool(c)); c = c or PILIH[-1]
            x0, x1, y0, y1, a0, a1 = q["tambahan"][0]; out += _jala("Pelat tutup", [x0, x1, y0, y1], a0, a1, c[0], c[1], 40, q["lubang"], lapis=("bawah",))
            for h in q["lubang"]:
                for z in (a0 + 60,):
                    for x in (h[0] - 47, h[1] + 47): out.append(("Tepi lubang", 13, 0, [[x, max(y0 + 50, h[2] - 500), z], [x, min(y1 - 50, h[3] + 500), z]]))
                    for y in (h[2] - 47, h[3] + 47): out.append(("Tepi lubang", 13, 0, [[max(x0 + 50, h[0] - 500), y, z + 14], [min(x1 - 50, h[1] + 500), y, z + 14]]))
    return out, min_aman, tek_maks


def _jala(el, X, z0, z1, d, s, c, lub, kait=False, lapis=("atas", "bawah")):
    o = []; pos = lambda a, b: [a + (b - a) * i / max(1, math.ceil((b - a) / s)) for i in range(max(1, math.ceil((b - a) / s)) + 1)]
    for ar in (0, 1):
        i, j = (0, 2) if ar == 0 else (2, 0)
        for lp in lapis:
            z = z1 - c - d / 2 - (d if ar else 0) if lp == "atas" else z0 + c + d / 2 + (d if ar else 0); hk = (z1 - z0 - 2 * c - 2 * d) * (-1 if lp == "atas" else 1)
            for v in pos(X[j] + c + 10, X[j + 1] - c - 10):
                iv = [[X[i] + c, X[i + 1] - c]]
                for h in lub:
                    if h[j] - 40 < v < h[j + 1] + 40: iv = [q for a, b in iv for q in ([[a, b]] if h[i + 1] + 40 <= a or h[i] - 40 >= b else [[a, h[i] - 40], [h[i + 1] + 40, b]]) if q[1] - q[0] > 100]
                for a, b in iv:
                    n = max(1, math.ceil((b - a) / 11400)); lp_ = 50 * d; st = (b - a + lp_ * (n - 1)) / n
                    for k in range(n):
                        e0 = a + k * (st - lp_); e1 = e0 + st; f = (lambda u, w=z: [u, v, w]) if ar == 0 else (lambda u, w=z: [v, u, w]); P = [f(e0), f(e1)]
                        if kait and k == 0: P.insert(0, f(e0, z + hk))
                        if kait and k == n - 1: P.append(f(e1, z + hk))
                        o.append((el, d, s, P))
    return o


def air(s, n=24):
    """muka-muka volume air sebuah bak menurut bentuknya"""
    if s.get("bentuk") == "tegak": return silinder((s["x0"] + s["x1"]) / 2, (s["y0"] + s["y1"]) / 2, s["dasar"], s["air"], s["x1"] - s["x0"], n)
    if s.get("bentuk") != "rebah": return kotak(s["x0"], s["x1"], s["y0"], s["y1"], s["dasar"], s["air"])
    r = (s["y1"] - s["y0"]) / 2; y, z = (s["y0"] + s["y1"]) / 2, s["dasar"] + r; a = math.asin(max(-1, min(1, (s["air"] - z) / r))); P = [(y + r * math.cos(q), z + r * math.sin(q)) for q in [-math.pi - a + (math.pi + 2 * a) * i / n for i in range(n + 1)]]
    f = [[[s["x0"], *q] for q in P], [[s["x1"], *q] for q in P][::-1]] + [[[s["x0"], *P[i]], [s["x1"], *P[i]], [s["x1"], *P[(i + 1) % (n + 1)]], [s["x0"], *P[(i + 1) % (n + 1)]]][::-1] for i in range(n + 1)]
    from .geo import volume
    return f if volume(f) > 0 else [q[::-1] for q in f]


def tapak(M):
    """kotak pelat dasar semua bak, beton maupun pabrikan: (x0, x1, y0, y1, bawah pelat, atas bak)"""
    return [(s["x0"] - s["t"], s["x1"] + s["t"], s["y0"] - s["t"], s["y1"] + s["t"], s["dasar"] - s["td"], s["atas"]) for s in M.sel if beton(s)] + [(*T["plat"], T["u"]["zb"] - T["td"], T["u"]["zt"]) for T in M.tangki]
