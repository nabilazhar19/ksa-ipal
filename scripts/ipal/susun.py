"""Menggambar satu rangkaian pengolahan menjadi bak, alat, dan pipa (isi "tambahan" di proyek.json). Bak berderet searah aliran dengan
dasar sama tinggi supaya pelatnya satu dan galiannya sederhana; debit besar dibagi menjadi beberapa jalur sejajar yang berbagi dinding.
Hasilnya data biasa: boleh digeser, diubah, atau ditambah tangan sesudahnya."""
import math
from . import tangki
from .pipa import FT, LEN

TERTUTUP = ("prasedimentasi", "anaerob", "septik", "abr", "uasb", "pemisah_minyak", "lumpur", "ekualisasi", "anoksik")
BERGAS = ("anaerob", "septik", "abr", "uasb")
AERASI = ("aerasi", "lumpur_aktif", "mbbr", "sbr", "mbr")
SISI = {48: 110, 60: 120, 89: 130, 114: 110, 165: 160, 216: 210}


def od_alir(q): return 114 if q <= 9 else 165 if q <= 30 else 216          # m3/jam, mengalir sendiri
def od_tekan(q): return 48 if q <= 3 else 60 if q <= 7 else 89 if q <= 18 else 114
def od_udara(u): d = math.sqrt(4 * u / 60 / 12 / math.pi) * 1000; return next(o for o, i in ((34, 28), (48, 42), (60, 53), (89, 80), (114, 105), (165, 150), (216, 1e9)) if d <= i)


def bak(p, R, g):
    """ukuran tiap bak satu jalur. R = daftar unit (id, nama, fungsi, V m3, A m2, min mm), g = bahan, bentuk, W, dasar, t, td, F"""
    zi = p["pipa_masuk"]["dasar"]; zi = zi * 1000 if abs(zi) < 20 else zi; t = g["t"]; tk = g["bahan"] != "beton"; pompa = any(u["fungsi"] == "ekualisasi" for u in R)
    a0 = zi - 100; atas = -250 if tk and not pompa and a0 <= -600 else g.get("atas") or 300; x = t; o = []; naik = False; air = a0
    if not pompa and atas - a0 < 300: atas = a0 + 300
    for i, u in enumerate(R):
        if i: air = atas - 400 if R[i - 1]["fungsi"] == "ekualisasi" else air - 50
        naik = naik or i > 0 and R[i - 1]["fungsi"] == "ekualisasi"; s = dict(id=u["id"], nama=u["nama"], fungsi=u["fungsi"], x0=0, x1=1000, y0=t, y1=t + g["W"], dasar=g["dasar"], atas=atas, air=air, t=t)
        if tk: s.update(bahan=g["bahan"], **({"bentuk": g["bentuk"]} if g.get("bentuk") else {}), pelat_tutup=g.get("pelat_tutup") or 0)
        elif g.get("td"): s["td"] = g["td"]
        if u["fungsi"] == "ekualisasi": v1 = tangki.isi(s) - tangki.isi(s, g["dasar"] + 400)
        else: v1 = tangki.isi(s)
        if v1 <= 0: return None
        L = max(u["V"] / v1, u.get("A", 0) / max(.01, tangki.luas(s))) * 1000; L = max(u.get("min", 0), 320 if tk else 700, L); L = math.ceil(L / 50 - 1e-6) * 50; s["x0"], s["x1"] = x, x + L; x += L + t; h = air - g["dasar"]
        if u.get("media"):
            if u["media"] == "apung": s["media"] = {"apung": .4}
            else:
                bw = 500 if h < 2300 else 700; n = min(3, int((h - bw - 120) / 600))
                if n < 1: return None
                s["media"] = {"lapis": n, "bawah": bw, "aerob": u["fungsi"] == "aerasi"}
        s.update(u.get("lain", {})); o.append(s)
    return o


def buat(p, R, g, h=None):
    """-> isi "tambahan". h = hasil hitung sebelumnya (untuk jumlah diffuser dan ukuran blower), boleh kosong"""
    S1 = bak(p, R, g)
    if not S1: return None
    nl = g.get("lajur", 1); tk = g["bahan"] != "beton"; t, W, D = g["t"], g["W"], g["dasar"]; Q = h["Q"] if h else p["debit"]["m3_hari"]; qf = (h["qf"] if h else Q / 20) / nl; pk = (h["puncak"] if h else Q / 8) / nl; sel, sekat, tutup, alat, pipa = [], [], [], [], []; atas = S1[0]["atas"]; geser = W + (t if not tk else 2 * t + 700); kv = [0, 0, 0]
    ada = [i for i, s in enumerate(S1) if s["fungsi"] == "ekualisasi"]; ie = ada[0] if ada else None; zt = atas - 270 if ie is not None else None; tt = g.get("tt", 120); buried = atas < 0; zp = atas + (g.get("pelat_tutup") or 0) + 90 if buried else atas + 150; zA = max(atas, 0) + 1050; zh = max(atas, 0) + 300; oa, of = od_alir(pk), od_alir(qf); ot = od_tekan(qf * 1.2); tuj = p["buangan"]["tujuan"] or "saluran"; tuj = tuj[0].upper() + tuj[1:]
    def V(j="V", s=1): i = {"V": 0, "CV": 1}[j]; kv[i] += 1; return f"{j}-{s}{kv[i]:02d}"
    P = lambda nama, od, jalur, dari, ke, tag="limbah", warna="p_limbah", **k: pipa.append(dict(nama=nama, tag=tag, warna=warna, od=od, jalur=jalur, dari=dari, ke=ke, **k))
    kap = lambda j, q, kode, up=None: dict(jenis=j, p=q, kode=kode)
    if h: ud = h["blower"]["udara"] if h.get("blower") else 0
    else: ud = Q * .012
    ou = od_udara(ud); aer = [s for s in S1 if s["fungsi"] in AERASI]
    for l in range(nl):
        dy = l * geser; sf = "" if l == 0 else chr(65 + l); S = [dict(s, id=s["id"] + sf, nama=s["nama"] + (f" {chr(65 + l)}" if nl > 1 else ""), y0=s["y0"] + dy, y1=s["y1"] + dy, **({"lajur": l + 1} if nl > 1 else {})) for s in S1]; y0, y1 = S[0]["y0"], S[0]["y1"]; yc = (y0 + y1) / 2; k = .2 if g.get("bentuk") == "rebah" else .22 if W < 1300 else .28; ya, yb = yc - W * k, yc + W * k; yl = y0 + (170 if g.get("bentuk") != "rebah" else W * .3); N = f" {chr(65 + l)}" if nl > 1 else ""
        # ---- pipa masuk
        a = S[0]; z = a["air"] + 100; xm = min(a["x1"] - 60, a["x0"] + 120 + oa)
        if l == 0 and nl == 1: P("Air limbah masuk", oa, [[-1700, yb, z], [xm, yb, z]], "Sumber", a["id"])
        elif l == 0: P("Air limbah masuk", oa, [[[-2400, (y0 + y1) / 2 + geser * (nl - 1) / 2 + .5, z], [-1700, (y0 + y1) / 2 + geser * (nl - 1) / 2 + .5, z]]] + [[[-1700, S1[0]["y0"] + W / 2 + W * k, z], [-1700, S1[0]["y0"] + W / 2 + W * k + geser * (nl - 1), z]]], "Sumber", "Pembagi")
        if nl > 1: P(f"Air limbah masuk{N}", oa, [[-1700, yb, z], [xm, yb, z]], "Sumber", a["id"], alat=[kap("valve", [-900, yb, z], V())])
        # ---- antar bak
        akhir = None
        for i, (a, b) in enumerate(zip(S, S[1:])):
            if b["fungsi"] == "lumpur": akhir = a; continue
            y = ya if i % 2 == 0 else yb; o = oa if ie is None or i < ie else of; e = SISI[o]; dalam = b["fungsi"] in BERGAS or a["fungsi"] in BERGAS and False; nama = f"{a['nama']} ke {b['nama'].lower()}"
            if a["fungsi"] == "ekualisasi":
                xp = a["x1"] - 350; r = min(300, W * .22); z = zt; kode = f"P-10{1 + l}"; q = [[xp, yc - r, D + 450], [xp, yc - r, z], [xp, yc + r, z], [xp, yc + r, D + 450]]; xt = b["x0"] + SISI[ot] + (0 if not dalam else 40); m = [[xp, yc, z], [xt, yc, z]] + ([[xt, yc, D + 350]] if dalam else [])
                kt = []
                for s_ in (-r, r): kt += [kap("valve", [xp, yc + s_, z - 330], V()), kap("check", [xp, yc + s_, z - 620], V("CV"))]
                P(f"Tekan {nama}", ot, [q, m], a["id"], b["id"], alat=kt); kc = qf < 1.5; kw = .25 if qf < 1.5 else .4 if qf < 4 else .75 if qf < 9 else 1.5 if qf < 20 else 2.2
                alat.append(dict(kode=kode, nama="Pompa celup ekualisasi", spek=f"{max(1, qf * 1.2):.1f} m3/jam, head 6 m, pelampung".replace(".", ","), jumlah=2, jalan=1, kw=kw, jam=round(Q / nl / (qf * 1.2), 1), bq="pompa_kecil" if kc else "pompa_eq", bentuk=[dict(jenis="silinder", ukuran=[xp, yc + s_, D, D + 400, 200], bahan="biru") for s_ in (-r, r)])); continue
            if b.get("_filter"):  # diolah alat di luar bak, disambung di bawah
                continue
            zz = b["air"] + 30; xa_ = a["x1"] - e; xb_ = b["x0"] + e + (60 if dalam else 0); q = [[xa_, y, zz - (350 if a["fungsi"] not in ("saringan",) else 200)], [xa_, y, zz], [xb_, y, zz]]
            if dalam: q.append([xb_, y, D + 350])
            P(nama, o, q, a["id"], b["id"])
        # ---- pompa ke filter atau membran, tabung di sisi selatan
        for i, (a, b) in enumerate(zip(S, S[1:])):
            jn = b.get("_filter")
            if not jn: continue
            zh = max(atas, 0) + 300 + 420 * l; xp = (a["x0"] + a["x1"]) / 2; yp = yc; r = 260; ky = y0 - 1300 - dy - l * 1900; dia = 0; kc = qf < 1.5
            if jn == "membran":
                m2 = math.ceil(Q / nl / 24 * 1000 / 15 / 10) * 10; alat.append(dict(kode=f"M-40{1 + l}", nama="Modul membran ultrafiltrasi", spek=f"{m2} m2, PVDF 0,1 mikron atau lebih kecil, fluks 15 liter/m2 jam", jumlah=m2, jalan=0, kw=0, m2=1, bq="membran", bentuk=[dict(jenis="kotak", ukuran=[xp - 300, xp + 300, yc - W * .3, yc + W * .3, D + 450, D + 1450], bahan="putih")]))
                P(f"Hisap permeat{N}", 48 if qf < 4 else 60 if qf < 9 else 89, [[xp, yc, D + 1500], [xp, yc, zh], [xp, ky, zh], [xp, ky, 600]], a["id"], "Pompa permeat", "filter", "p_filter", alat=[kap("valve", [xp, ky + 500, zh], V())])
                o = 48 if qf < 4 else 60 if qf < 9 else 89; alat.append(dict(kode=f"P-20{1 + l}", nama="Pompa hisap permeat", spek=f"{qf * 1.3:.1f} m3/jam, hisap 4 m, jalan 8 menit berhenti 2 menit".replace(".", ","), jumlah=2, jalan=1, kw=.4 if qf < 5 else .75, jam=20, bq="pompa_kecil" if kc else "pompa_filter", bentuk=[dict(jenis="kotak", ukuran=[xp - 200, xp + 200, ky - 250, ky + 150, 100, 560], bahan="biru")])); ax, zk = xp + 200, 300
            else:
                o = ot; dia = max(300, math.ceil(math.sqrt(4 * qf * 1.1 / 8 / math.pi) * 20) * 50); R_ = dia / 2; q = [[xp - r, yp, D + 450], [xp - r, yp, zh], [xp + r, yp, zh], [xp + r, yp, D + 450]]; kt = []
                for s_ in (-r, r): kt += [kap("valve", [xp + s_, yp, atas - tt - 200 if not tk else atas - 200], V(s=3)), kap("check", [xp + s_, yp, atas - tt - 480 if not tk else atas - 480], V("CV", 3))]
                tb = []; nt = ["pasir"] + (["karbon"] if jn == "karbon" else [])
                P(f"Tekan ke filter{N}", o, [q, [[xp, yp, zh], [xp, ky + R_, zh]]], a["id"], f"F-31{1 + l}", "filter", "p_filter", alat=kt); alat.append(dict(kode=f"P-30{1 + l}", nama="Pompa filter", spek=f"{qf * 1.2:.1f} m3/jam, head 15 m".replace(".", ","), jumlah=2, jalan=1, kw=.4 if qf < 1.5 else .75 if qf < 5 else 1.5, jam=20, bq="pompa_kecil" if kc else "pompa_filter", bentuk=[dict(jenis="silinder", ukuran=[xp + s_, yp, D, D + 400, 200], bahan="biru") for s_ in (-r, r)])); ax = xp + R_; zk = 350
                for j, n in enumerate(nt):
                    cx = xp + j * (dia + 700); alat.append(dict(kode=f"F-3{j + 1}{1 + l}", nama=f"Filter {n} aktif" if n == "karbon" else "Filter pasir", spek=f"Tabung FRP diameter {dia} mm, 8 m/jam, katup putar", jumlah=1, kw=0, lajur=l + 1, bq=f"filter_{n}", sisih=dict(BOD=.35, COD=.3, TSS=.65) if n == "pasir" else dict(BOD=.25, COD=.3, TSS=.1), bentuk=[dict(jenis="silinder", ukuran=[cx, ky, 100, max(atas, 0) + 500, dia], bahan="frp")]))
                    if j: P(f"Filter pasir ke filter karbon{N}", o, [[ax, ky, zk], [cx - R_, ky, zk]], f"F-31{1 + l}", f"F-32{1 + l}", "filter", "p_filter"); ax = cx + R_
                xe = S[ie]["x0"] + 300 + 160 * l if ie is not None else S[0]["x1"] - 90; zb = zh + 210; P(f"Buang cuci balik{N}", o, [[xp - R_, ky, zb], [xe, ky, zb], [xe, y0 + 200, zb], [xe, y0 + 200, atas - 200]], f"F-31{1 + l}", (S[ie] if ie is not None else S[0])["id"], "filter", "p_filter", alat=[kap("valve", [(xp - R_ + xe) / 2, ky, zb], V(s=3))])
            xk = max(ax + 450, b["x0"] + 150) + 160 * l; xk = min(max(xk, b["x0"] + 150), max(b["x1"] - 150, ax + 450)); P(f"Air olahan ke {b['nama'].lower()}", o, [[ax, ky, zk], [xk, ky, zk], [xk, ky, zh], [xk, yl, zh], [xk, yl, atas - 200]] if b["x0"] < xk < b["x1"] else [[ax, ky, zk], [ax + 450, ky, zk], [ax + 450, ky, zh], [ax + 450, ky + 600, zh], [b["x0"] + 200, ky + 600, zh], [b["x0"] + 200, yl, zh], [b["x0"] + 200, yl, atas - 200]], (f"F-3{len(nt)}{1 + l}" if jn != "membran" else "Pompa permeat"), b["id"], "filter", "p_filter", alat=[kap("valve", [ax + 200, ky, zk], V(s=3))])
        # ---- keluar
        a = akhir or S[-1]; z = a["air"] - 50; o = of if ie is not None else oa
        if a is S[-1] and nl == 1: P("Air keluar", o, [[a["x1"] - 160, yc, z], [a["x1"] + t + 1200, yc, z]], a["id"], tuj, alat=[kap("check", [a["x1"] + t + 700, yc, z], V("CV", 4))])
        elif l == nl - 1:      # satu pipa pengumpul melewati bak akhir semua jalur, tiap jalur masuk lewat tee
            x_ = a["x1"] - 200; o = o if nl == 1 else od_alir((qf if ie is not None else pk) * nl); J = [[[x_, S1[0]["y0"] + 200 if nl > 1 else y1 - 300, z], [x_, y1 + t + 1100, z]]] + [[[x_, S1[0]["y0"] + W * .6 + k_ * geser, z], [x_ - 320, S1[0]["y0"] + W * .6 + k_ * geser, z]] for k_ in range(nl) if nl > 1]
            if nl > 1: J[0][0][1] = J[1][0][1]; J[1] = [[x_ - 320, J[1][0][1], z], J[1][0]]
            P("Air keluar", o, J, a["id"], tuj, alat=[kap("check", [x_, y1 + t + 550, z], V("CV", 4))])
        # ---- lumpur balik dan buang
        d = {s["fungsi"]: s for s in S}; sd = d.get("sedimentasi") or d.get("mbr") or d.get("sbr"); lp = d.get("lumpur"); balik = d.get("lumpur_aktif") or d.get("prasedimentasi") or (d.get("anoksik") if d.get("mbr") else None)
        if sd and zt is not None and (lp or d.get("lumpur_aktif") or Q > 10):
            xp = sd["x0"] + 420 if sd["fungsi"] == "sedimentasi" else sd["x1"] - 300; o = 60 if qf < 15 else 89; J = [[[xp, yl, D + 420], [xp, yl, zt]]]; kt = [kap("check", [xp, yl, zt - 350], V("CV", 5))]; q = []
            if balik and balik is not sd and balik["x0"] < sd["x0"]: q.append([balik["x1"] - 200, yl, zt]); kt.append(kap("valve", [xp - 250, yl, zt], V(s=5)))
            if lp: q.append([lp["x0"] + 200, yl, zt]); kt.append(kap("valve", [xp + 250, yl, zt], V(s=5)))
            if q:
                if len(q) == 2: J.append(q)
                else: J[0].append(q[0])
                P(f"Lumpur dari {sd['nama'].lower()}", o, J, sd["id"], (balik if balik and balik is not sd else lp)["id"], "lumpur", "p_lumpur", alat=kt); alat.append(dict(kode=f"P-50{1 + l}", nama="Pompa lumpur celup", spek=f"{max(3, qf):.0f} m3/jam, head 5 m, diatur timer", jumlah=1, jalan=1, kw=.4 if qf < 10 else .75, jam=6 if d.get("lumpur_aktif") or d.get("mbr") else 1, bq="pompa_kecil", bentuk=[dict(jenis="silinder", ukuran=[xp, yl, D, D + 380, 180], bahan="biru")]))
        # ---- hawa
        gs = next((s for s in S if s["fungsi"] in BERGAS), None)
        if gs: x_ = gs["x1"] - 200; yv = yl if g.get("bentuk") != "rebah" else yc; tepi = -250 if l == 0 else -250 - 0 * l; P(f"Pipa hawa{N}", 60, [[x_ - l * 0, yv, atas - 180], [x_, yv, zp], [x_, y0 - t - 120 if l == 0 else yv + .1, zp], [x_, y0 - t - 120, 2800]] if l == 0 else [[x_, yv, atas - 180], [x_, yv, 2800]], gs["id"], "Udara luar", "vent", "p_vent")
        # ---- pelat tutup beton dengan manhole di sudut barat laut
        if not tk:
            for s in S:
                if s["fungsi"] == "lahan_basah": continue
                L = s["x1"] - s["x0"]; m = min(700, L - 200, W - 300); tutup.append(dict(nama=f"Pelat tutup {s['nama'].lower()}", kotak=[s["x0"], s["x1"], y0, y1, atas - tt, atas], lubang=[[s["x0"] + 80, s["x0"] + 80 + m, y1 - 80 - m, y1 - 80, atas - tt, atas]], info="Tutup manhole dikunci"))
        sel += S
    # ---- udara
    if aer:
        kw = (h["blower"]["kw"] if h and h.get("blower") else .75); kecil = kw < .3; bh = "pvc" if ou <= 34 else "galv"; ft, lc, lv = FT[bh][ou][0], LEN["check"][ou], LEN["valve"][ou]; yh = -450 if ou < 80 else -450 - ft - lv; xb = -1050; zb = 500; ujg = max(s["x1"] for s in aer); bx = [(yh, "A"), (yh - 850, "B")]; xd = {}
        for s in aer: L = s["x1"] - s["x0"]; xd[s["id"]] = s["x1"] - (450 if L >= 1300 else 180)
        X = sorted(xd.values()); kt = []
        for y, _ in bx: kt += [kap("check", [xb, y, zb + 30 + lc / 2], V("CV", 2)), kap("valve", [xb, y, zb + 60 + lc + lv / 2], V(s=2))]
        zA = max(zA, zb + 90 + lc + lv + ft, zp + 2 * ft + 80); J = [[[xb, yh, zb], [xb, yh, zA], [X[-1], yh, zA], [X[-1], yh, zp]], [[xb, yh - 850, zb], [xb, yh - 850, zA], [xb + 450, yh - 850, zA], [xb + 450, yh, zA]]]
        for x in X[:-1]: J.append([[x, yh, zA], [x, yh, zp]])
        P("Udara utama", ou, J, "Blower B-201", aer[0]["id"], "udara", "p_udara", bahan=bh, alat=kt)
        alat.append(dict(kode="B-201", nama="Blower linear atau diafragma" if kecil else "Roots blower", spek=(f"{ud * 1000:.0f} liter/menit" if kecil else f"{ud:.2f} m3/menit".replace(".", ",")) + f" di {h['blower']['tekanan'] if h and h.get('blower') else 3000:.0f} mmAq", jumlah=2, jalan=1, kw=kw, jam=24, bq="blower", bentuk=[dict(jenis="kotak", ukuran=[xb - 250, xb + 250, y - 200, y + 200, 100, zb], bahan="biru") for y, _ in bx]))
        for s in aer:
            x = xd[s["id"]]; L = s["x1"] - s["x0"]; nd = max(2, math.ceil(ud / nl * (1 if len(aer) == 1 else .6) / .045)); ys = [q for q in sel if q["id"].startswith(s["id"]) and q["fungsi"] == s["fungsi"]]; J = [[[x, yh, zp], [x, ys[-1]["y0"] + (170 if g.get("bentuk") != "rebah" else W / 2), zp]]]; J[0].append([x, J[0][-1][1], D + 110]); kt = [kap("valve", [x, yh + ft + lv / 2 + 25, zp], V(s=2))]
            for i, q in enumerate(ys):
                yd = q["y0"] + (170 if g.get("bentuk") != "rebah" else W / 2); yc = (q["y0"] + q["y1"]) / 2; q["diffuser"] = nd
                if i < len(ys) - 1: J.append([[x, yd, zp], [x, yd, D + 110]])
                if L >= 1300:
                    if yd != yc: J.append([[x, yd, D + 110], [x, yc, D + 110]])
                    J.append([[q["x0"] + 150, yc, D + 110], [q["x1"] - 150, yc, D + 110]])
            J = [_rapat(j) for j in J]; pipa[-1 if len(aer) == 1 else next(i for i, q in enumerate(pipa) if q["nama"] == "Udara utama")]["jalur"] += J; next(q for q in pipa if q["nama"] == "Udara utama")["alat"] += kt
    # ---- klorin dan panel
    if any(s["fungsi"] == "disinfeksi" for s in S1):
        c = next(s for s in S1 if s["fungsi"] == "disinfeksi"); tb = Q <= 10; x = c["x0"] + 300; alat.append(dict(kode="D-601", nama="Tabung klorin tablet" if tb else "Tangki klorin dan pompa dosing", spek="Kaporit tablet 90%, diisi tiap minggu" if tb else "Tangki 200 liter, 2 pompa dosing", jumlah=1, jalan=1, kw=0 if tb else .05, jam=20, bq="klorin_tablet" if tb else "dosing", bentuk=[dict(jenis="silinder", ukuran=[x, nl * geser + t + 600, 0, 800, 550 if not tb else 160], bahan="putih")]))
    for u in R:
        for a in u.get("alat", []):
            s = next(q for q in S1 if q["id"] == u["id"]); x, y = (s["x0"] + s["x1"]) / 2, (s["y0"] + s["y1"]) / 2; b = [dict(jenis="silinder", ukuran=[x, y, D + 300, atas + 500, 60], bahan="galv")] if a.get("bq") == "mixer" else [dict(jenis="silinder", ukuran=[x, nl * geser + t + 600, 0, 800, 500], bahan="putih")]; alat.append({**a, "bentuk": b})
    if alat and any(a.get("kw") for a in alat) and Q > 3: alat.append(dict(kode="LCP-01", nama="Panel kontrol", spek="IP65, pompa dan blower bergantian otomatis, alarm muka air", jumlah=1, kw=0, bq="panel", bentuk=[dict(jenis="kotak", ukuran=[-2500, -1900, -500, -250, 600, 1500], bahan="abu")]))
    for s in sel: s.pop("_filter", None)
    return dict(sel=sel, sekat=sekat, tutup=tutup, alat=alat, pipa=pipa)


def _rapat(j):
    o = [j[0]]
    for q in j[1:]:
        if math.dist(q, o[-1]) > 1: o.append(q)
    return o
