"""Tata letak: dari hasil hitungan ke model lengkap (beton, isian, alat, pipa). Susunan bawaan = dua baris bak dengan dinding
bersama. Bentuk lain cukup ditulis sebagai daftar sel bak, alat, dan pipa di proyek.json bagian "tambahan"."""
import math
from . import geo
from .geo import balok, kotak, tabung, silinder, putar, hadapkan, volume, bidang_miring
from .pipa import Jaringan, rekap
from . import tangki

TAG = {"dasar": "01 Beton - Pelat dasar", "dinding": "02 Beton - Dinding dan sekat", "tutup": "03 Beton - Pelat tutup", "lk": "04 Lantai kerja", "isi": "05 Kerucut dan adukan sudut",
       "sekat": "06 Sekat ringan dan bata", "media": "07 Media sarang tawon", "settler": "08 Tube settler", "alat": "09 Peralatan", "limbah": "10 Pipa air limbah", "udara": "11 Pipa udara dan diffuser",
       "lumpur": "12 Pipa lumpur", "filter": "13 Pipa filter dan klorin", "vent": "14 Pipa ventilasi", "manhole": "15 Manhole", "akses": "17 Tangga dan railing", "pad": "18 Dudukan alat", "kanopi": "19 Kanopi",
       "air": "20 Air rencana", "tanah": "21 Muka tanah", "label": "22 Label", "potong": "27 Bidang potong", "besi": "S1 Tulangan"}
WARNA = {"bata": "#B0573F", "sirtu": "#CDBF9F", "adukan": "#C9C2B4", "beton": "#B9B7B0", "beton2": "#A5A39B", "lk": "#8A857A", "sekat": "#D9E3E0", "mediaan": "#4B4F55", "mediaae": "#5F7F95", "settler": "#7FA9BD",
         "baja": "#8D969C", "galv": "#C2C8CB", "kuning": "#E0A91B", "biru": "#1F5E9C", "hijau": "#2F7D5B", "p_limbah": "#6B4A2F", "p_udara": "#3FA7D6", "p_lumpur": "#B5651D", "p_filter": "#2B8C5A", "p_klorin": "#E4C41C", "p_vent": "#9AA0A6",
         "p_limbah_f": "#4E3521", "p_udara_f": "#2B7FA8", "p_lumpur_f": "#8A4A12", "p_filter_f": "#1E6842", "p_vent_f": "#787E84", "merah": "#B8322A", "abu": "#7B8187", "gelap": "#4A4F55", "kuningan": "#B8923F", "frp": "#2E6DA4",
         "putih": "#EDEDEA", "air": "#4FA3D1", "tanah": "#9C8B6B", "hitam": "#1E1E1E", "karet": "#2B2B2B", "besi13": "#2F62A8", "besi10": "#2F8F5B", "besi8": "#7A5230", "besi16": "#8A5FBF", "besix": "#C8322B"}
TEMBUS = {"air": .28, "tanah": .75}


class Model:
    def __init__(self):
        self.benda, self.definisi, self.pasang, self.sel, self.alat, self.label, self.padat, self.volume = [], {}, [], [], [], [], [], {}
        self.beton, self.catatan, self.garis, self.titik, self.settler = {}, [], {}, None, None; self.tangki, self.kulit = [], []

    def tambah(self, nama, tag, bagian, info="", padat=False):
        """bagian: [(bahan, muka), ...]"""
        self.benda.append(dict(nama=nama, tag=tag, info=info, padat=padat, bagian=[dict(bahan=b, muka=m) for b, m in bagian])); return self.benda[-1]

    def solid(self, nama, tag, bahan, tambahan, lubang=(), info="", struktur=None):
        muka, v = balok(tambahan, lubang); self.tambah(nama, tag, [(bahan, muka)], info, True); self.volume[nama] = v / 1e9
        if struktur: self.beton[nama] = dict(tambahan=[list(b) for b in tambahan], lubang=[list(b) for b in lubang], kelas=struktur); self.padat.append((tambahan, lubang))
        return v / 1e9

    def polih(self, nama, tag, bahan, muka, info=""):
        m = hadapkan(muka); v = volume(m) / 1e9; self.tambah(nama, tag, [(bahan, m)], info, True); self.volume[nama] = v; return v

    def di_tapak(self, x, y): return any(s["x0"] - s["t"] < x < s["x1"] + s["t"] and s["y0"] - s["t"] < y < s["y1"] + s["t"] for s in self.sel)

    def tambah_sel(self, id, nama, x0, x1, y0, y1, dasar, atas, air, t=200, td=250, **k):
        self.sel.append(dict(id=id, nama=nama, x0=x0, x1=x1, y0=y0, y1=y1, dasar=dasar, atas=atas, air=air, t=t, td=td, **k)); return self.sel[-1]


def beton_dari_sel(M, sekat=(), tutup=(), t_tutup=120):
    """dinding, pelat dasar, dan lantai kerja dari sel mana pun. Sel yang bersebelahan dengan jarak = tebal dinding otomatis berbagi dinding."""
    semua, sel = M.sel, [s for s in M.sel if tangki.beton(s)]
    luar = lambda s: [s["x0"] - s["t"], s["x1"] + s["t"], s["y0"] - s["t"], s["y1"] + s["t"]]
    dalam = lambda s: [s["x0"], s["x1"], s["y0"], s["y1"]]
    for i, a in enumerate(semua):
        for b in semua[i + 1:]:
            if a["x0"] < b["x1"] and b["x0"] < a["x1"] and a["y0"] < b["y1"] and b["y0"] < a["y1"]: raise SystemExit(f"Sel {a['nama']} dan {b['nama']} bertumpuk.")
            dx = max(b["x0"] - a["x1"], a["x0"] - b["x1"]); dy = max(b["y0"] - a["y1"], a["y0"] - b["y1"]); g = max(dx, dy)
            if 0 <= g < min(a["t"], b["t"]) - 1: raise SystemExit(f"Dinding antara {a['nama']} dan {b['nama']} cuma {g:.0f} mm, lebih tipis dari {min(a['t'], b['t'])} mm.")
    top = max(s["atas"] for s in semua) + 1000
    for z in sorted({s["dasar"] for s in sel}, reverse=True):
        ss = [s for s in sel if s["dasar"] == z]; bawah = [luar(s) + [s["dasar"] - s["td"] - 60, top] for s in sel if s["dasar"] < z]
        M.solid(f"Pelat dasar {z / 1000:+.2f}".replace(".", ","), "dasar", "beton2", [luar(s) + [z - s["td"], z] for s in ss], bawah, "Tebal mengikuti hitungan struktur", "dasar")
        M.volume[f"Lantai kerja {z / 1000:+.2f}".replace(".", ",")] = M.solid(f"Lantai kerja {z / 1000:+.2f}".replace(".", ","), "lk", "lk", [luar(s) + [z - s["td"] - 50, z - s["td"]] for s in ss], bawah)
    lub = [dalam(s) + [s["dasar"], top] for s in sel]
    tt = [q["kotak"] for q in tutup]
    # sekat ada di dalam sel, jadi lubang sel dipecah: sekat ditulis sebagai benda sendiri
    if sel: M.solid("Dinding beton", "dinding", "beton", [luar(s) + [s["dasar"], s["atas"]] for s in sel], lub, "Tebal mengikuti hitungan struktur", "dinding")
    for q in sekat: M.solid(q["nama"], "dinding", "beton", [q["kotak"]], q.get("lubang", []), q.get("info", ""), "sekat")
    for q in tutup: M.solid(q["nama"], "tutup", "beton", [q["kotak"]], q.get("lubang", []), q.get("info", ""), "tutup")


def bangun(p, h, klem=True):
    """p = data proyek, h = hasil proses.hitung -> Model"""
    M = Model()
    if p["susunan"] == "bawaan": _bawaan(M, p, h)
    _tambahan(M, p)
    if not M.sel: raise SystemExit("Belum ada bak. Isi tambahan.sel di proyek.json untuk susunan bebas.")
    if p["susunan"] != "bawaan":
        beton_dari_sel(M, p["tambahan"].get("sekat", []), p["tambahan"].get("tutup", [])); tangki.bangun(M, p)
        M.jar = Jaringan(M, M.padat, kulit=M.kulit, klem=klem); _pipa_tambahan(M, p); M.pipa_log = M.jar.pasang()
        for s in M.sel:
            if s["air"] is not None: M.tambah("Air " + s["nama"], "air", [("air", tangki.air(s))])
            M.label.append(dict(teks=s["nama"].upper(), p=[(s["x0"] + s["x1"]) / 2, (s["y0"] + s["y1"]) / 2, s["atas"] + 1200]))
    if p["letak"].get("putar"): putar_180(M)
    M.rekap = rekap(M); M.luar = [min(s["x0"] - s["t"] for s in M.sel), max(s["x1"] + s["t"] for s in M.sel), min(s["y0"] - s["t"] for s in M.sel), max(s["y1"] + s["t"] for s in M.sel)]
    for q in M.tangki: M.luar = [min(M.luar[0], q["plat"][0]), max(M.luar[1], q["plat"][1]), min(M.luar[2], q["plat"][2]), max(M.luar[3], q["plat"][3])]
    return M


def putar_180(M):
    """putar seluruh model 180 derajat di denah: barat jadi timur, selatan jadi utara. Bentuk, volume, dan sambungan tidak berubah."""
    X = min(s["x0"] - s["t"] for s in M.sel) + max(s["x1"] + s["t"] for s in M.sel); Y = min(s["y0"] - s["t"] for s in M.sel) + max(s["y1"] + s["t"] for s in M.sel)
    t = lambda q: [X - q[0], Y - q[1], *q[2:]]; k = lambda b: [X - b[1], X - b[0], Y - b[3], Y - b[2], *b[4:]]
    for b in M.benda:
        for g in b["bagian"]: g["muka"] = [[t(q) for q in f] for f in g["muka"]]
    for q in M.pasang: q["o"] = t(q["o"]); q["x"], q["z"] = ([-v[0], -v[1], v[2]] for v in (q["x"], q["z"]))
    for s in M.sel: s["x0"], s["x1"], s["y0"], s["y1"] = X - s["x1"], X - s["x0"], Y - s["y1"], Y - s["y0"]
    for q in M.label: q["p"] = t(q["p"])
    for q in M.beton.values(): q["tambahan"], q["lubang"] = [k(b) for b in q["tambahan"]], [k(b) for b in q["lubang"]]
    M.padat[:] = [([k(b) for b in a], [k(b) for b in l]) for a, l in M.padat]
    for a, c in (("x", X), ("y", Y)):
        if a in M.garis: n = [q for q, _ in M.garis[a]]; M.garis[a] = list(zip(n, sorted(c - v for _, v in M.garis[a])))
    if M.__dict__.get("manhole"): M.manhole = [(n, X - b, X - a, Y - d, Y - c) for n, a, b, c, d in M.manhole]
    J = M.jar
    for n in J.net: n["jalur"] = [[t(q) for q in j] for j in n["jalur"]]
    for r in J.ruas:
        r["a"], r["c"] = t(r["a"]), t(r["c"])
        if "u" in r: r["u"] = [-r["u"][0], -r["u"][1], r["u"][2]]
    for q in J.alat + J.ujung + J.katup + J.selongsong: q["p"] = t(q["p"])
    M.diputar = True


def _tambahan(M, p):
    t = p["tambahan"]; st = p["struktur"]
    for s in t.get("sel", []):
        M.tambah_sel(s["id"], s["nama"], s["x0"], s["x1"], s["y0"], s["y1"], s["dasar"], s["atas"], s.get("air"), s.get("t", st["t_dinding"] if tangki.beton(s) else {"frp": 10, "baja": 8}.get(s.get("bahan"), 10)), s.get("td", st["t_dasar"]), **({} if tangki.beton(s) else dict(bahan=s["bahan"], bentuk=s.get("bentuk"), _td=s.get("td"), **{k: s[k] for k in ("lebih", "pelat_tutup") if k in s})))
        c = M.sel[-1]
        if s.get("media"): _media_sel(M, c, s["media"] if isinstance(s["media"], dict) else {})
        if s.get("diffuser"): M.alat.append(dict(kode=f"DF-{s['id']}", nama="Diffuser 9 inci EPDM", spek="Gelembung halus, pipa rata lantai", jumlah=int(s["diffuser"]), kw=0, bq="diffuser"))
    for a in t.get("alat", []):
        b = []
        for q in a["bentuk"]:
            w = q.get("bahan", "baja")
            if q["jenis"] == "kotak": b.append((w, kotak(*q["ukuran"])))
            elif q["jenis"] == "silinder": b.append((w, silinder(*q["ukuran"])))
            elif q["jenis"] == "tabung": b.append((w, tabung(q["titik"], q["od"])))
        M.tambah(f"{a['kode']} {a['nama']}", a.get("tag", "alat"), b, a.get("spek", "")); M.alat.append(dict(kode=a["kode"], nama=a["nama"], spek=a.get("spek", ""), lajur=a.get("lajur", 1), jumlah=a.get("jumlah", 1), kw=a.get("kw", 0), bq="blower_kecil" if a.get("bq") == "blower" and a.get("kw", 0) < .3 else a.get("bq"), bab=a.get("bab")))


def _media_sel(M, s, o):
    """media sarang tawon selebar bak untuk sel bebas: {x0, x1, bawah, lapis, aerob}"""
    x0, x1 = o.get("x0", s["x0"]), o.get("x1", s["x1"]); z0 = s["dasar"] + o.get("bawah", 700); z1 = z0 + 600 * o.get("lapis", 2); n = s["nama"].lower()
    
    if o.get("apung"):      # media bergerak: dihitung volumenya, digambar sebagai bidang sebar
        v = (s["x1"] - s["x0"]) * (s["y1"] - s["y0"]) * (s["air"] - s["dasar"]) / 1e9 * o["apung"]; M.volume[f"Apung {n}"] = v; M.tambah(f"Media bergerak {n}", "media", [("mediaae", kotak(x0 + 60 + (x1 - x0 - 200) * ((i * 7) % 20) / 19, x0 + 140 + (x1 - x0 - 200) * ((i * 7) % 20) / 19, s["y0"] + 60 + (s["y1"] - s["y0"] - 200) * ((i * 3) % 10) / 9, s["y0"] + 140 + (s["y1"] - s["y0"] - 200) * ((i * 3) % 10) / 9, s["dasar"] + 500 + (s["air"] - s["dasar"] - 700) * (i % 7) / 6, s["dasar"] + 580 + (s["air"] - s["dasar"] - 700) * (i % 7) / 6)) for i in range(20)], f"HDPE 500 m2/m3, isi {o['apung'] * 100:.0f}% volume, ditahan saringan di pipa keluar"); return
    if s["air"] is not None and z1 > s["air"] - 100: raise SystemExit(f"Media di {s['nama']} lebih tinggi dari muka air.")
    M.tambah(f"Media sarang tawon {n}", "media", [("mediaae" if o.get("aerob") else "mediaan", kotak(x0 + 5, x1 - 5, s["y0"] + 5, s["y1"] - 5, z0, z1))], f"PVC 225 m2/m3, {o.get('lapis', 2)} lapis"); M.volume[f"Media {n}"] = (x1 - x0) * (s["y1"] - s["y0"]) * (z1 - z0) / 1e9
    k = max(2, math.ceil((x1 - x0) / 1000) + 1); b = [("galv", kotak(x, x + 50, s["y0"], s["y1"], z0 - 50, z0)) for x in [x0 + (x1 - x0 - 50) * i / (k - 1) for i in range(k)]]; M.tambah(f"Rangka media {n}", "media", b, "Siku galvanis 50.50.5, diangkur ke dinding" if tangki.beton(s) else "Dudukan media dari pabrik tangki"); M.volume[f"Rangka media {n} (m)"] = k * (s["y1"] - s["y0"]) / 1000


def _pipa_tambahan(M, p):
    for q in p["tambahan"].get("pipa", []):
        jalur = q["jalur"] if isinstance(q["jalur"][0][0], (list, tuple)) else [q["jalur"]]     # satu garis, atau batang utama + cabang
        M.jar.pipa(q["nama"], q.get("tag", "limbah"), q.get("warna", "p_limbah"), q["od"], *jalur, bahan=q.get("bahan", "pvc"), dari=q.get("dari", ""), ke=q.get("ke", ""))
        for a in q.get("alat", []): (M.jar.uj if a.get("ujung") else M.jar.it)(a["jenis"], *a["p"], a.get("up"), a.get("kode", ""))


# ====================================================================== susunan bawaan
def _bawaan(M, p, h):
    D, E, st = h["D"], h["E"], p["struktur"]; T, S, TD, TT = st["t_dinding"], st["t_sekat"], st["t_dasar"], st["t_tutup"]
    za, zd, ze, zq, zg, zpn = E["z_atas"], E["z_dasar"], E["z_eq_atas"], E["z_eq"], E["z_gt"], E["z_pn_atas"]; W = D["W"]
    x1 = T; x2 = x1 + D["gt"]; x3 = x2 + T; x4 = x3 + D["sed"]; x5 = x4 + T; x6 = x5 + D["ps"] + S + D["an"]; x7 = x6 + T
    y1 = T; y2 = y1 + W; y3 = y2 + T; y4 = y3 + W; y5 = y4 + T; yc = (y1 + y2) / 2
    ps = (x5 + D["ps"], x5 + D["ps"] + S); ae = (x5 + D["ae"], x5 + D["ae"] + S); sd = (x4 - 1000, x4 - 1000 + S); pn = (yc - S / 2, yc + S / 2)
    M.garis = dict(x=[("1", x1 - T / 2), ("2", x2 + T / 2), ("3", x4 + T / 2), ("4", x6 + T / 2)], y=[("A", y1 - T / 2), ("B", y2 + T / 2), ("C", y4 + T / 2)])
    G = M.titik = dict(x1=x1, x2=x2, x3=x3, x4=x4, x5=x5, x6=x6, x7=x7, y1=y1, y2=y2, y3=y3, y4=y4, y5=y5, ps=ps, ae=ae, sd=sd, pn=pn, yc=yc)
    for a in (("GT", "Pemisah lemak", x1, x2, y3, y4, zg, ze, E["air_gt"], T, 200), ("EQ", "Ekualisasi", x3, x4, y3, y4, zq, ze, E["air_eq"], T, TD), ("AN", "Anaerob", x5, x6, y3, y4, zd, za, E["air_proses"], T, TD),
              ("PN", "Penampung", x1, x2, y1, y2, zd, zpn, E["air_pn"], T, TD), ("SD", "Sedimentasi", x3, x4, y1, y2, zd, za, E["air_sed"], T, TD), ("AE", "Aerasi", x5, x6, y1, y2, zd, za, E["air_aerob"], T, TD)): M.tambah_sel(*a)
    med_z = (zd + 735, zd + 1935); bawah_ae = zd + 679; bawah_ps = zd + 500
    cw = ae[0] - 650
    mh = [("Pra-sedimentasi", x5 + 50, x5 + 550, y4 - 800, y4), ("Anaerob", (ps[1] + x6) / 2 - 400, (ps[1] + x6) / 2 + 400, y3 + W * .5 - 400, y3 + W * .5 + 400)]
    sekat = [dict(nama="Sekat penampung 1 dan 2", kotak=[x1, x2, *pn, zd, zpn]), dict(nama="Sekat pra-sedimentasi", kotak=[*ps, y3, y4, bawah_ps, za - TT], info="Bukaan dasar 50 cm selebar bak"),
             dict(nama="Sekat ruang masuk aerasi", kotak=[*ae, y1, y2, bawah_ae, za], info="Menggantung, bawahnya rata dengan rangka media"), dict(nama="Sekat gantung sedimentasi", kotak=[*sd, y1, y2, -100, za])]
    tutup = [dict(nama="Pelat tutup pra-sedimentasi dan anaerob", kotak=[x5, x6, y3, y4, za - TT, za], lubang=[[a, b, c, d, za - TT, za] for _, a, b, c, d in mh]), dict(nama="Pelat injak aerasi", kotak=[cw, ae[0], y1, y2, za - TT, za], info="Dicor bersama dinding dan sekat")]
    beton_dari_sel(M, sekat, tutup, TT)
    M.solid("Bibir pelat injak", "tutup", "beton", [[cw, cw + 100, y1, y2, za, za + 100], [ae[1] - 100, ae[1], y1, y2, za, za + 100]], [], "10 x 10 cm", "tutup")
    tl = E["bibir_talang"]; zt = tl - 150
    M.solid("Talang pelimpah beton sedimentasi", "dinding", "beton", [[x3, x3 + 270, y1, y2, zt - 70, zt], [x3 + 200, x3 + 270, y1, y2, zt, tl]], [], "Tebal 7 cm, lebar dalam 20 cm; keluar dari dasar talang", "talang")

    # ---- isian: kerucut, adukan sudut, lantai miring
    t6, t5 = math.tan(math.radians(60)), math.tan(math.radians(50)); s6, s5 = math.sin(math.radians(60)), math.sin(math.radians(50))
    nk = 1; a0, a1, b0, b1 = x3 + 800, x3 + 1200, yc - 200, yc + 200
    def limas(d):
        q = dict(a=(a0 - d / s6, b0 - d / s6), c=(a1 + d / s5, b1 + d / s6)); k = lambda x, y: zd + max(0.0, (q["a"][0] - x) * t6, (x - q["c"][0]) * t5, (q["a"][1] - y) * t6, (y - q["c"][1]) * t6)
        return q, k
    def muka_limas(d):
        q, k = limas(d); (p0, r0), (p1, r1) = q["a"], q["c"]; zs = zd + (r0 - y1) * t6
        # titik pertemuan lereng di dinding: lereng 60 derajat (barat, selatan, utara) dan 50 derajat (timur)
        zw = zd + (p0 - x3) * t6; zt_ = zd + (x4 - p1) * t5; pts = {}
        def garis(x, y): return [x, y, k(x, y)]
        # poligon tiap lereng = bagian denah yang ditentukan lereng itu, dipotong batas bak
        from shapely.geometry import Polygon, box
        batas = box(x3, y1, x4, y2); B = 1e5; out = []
        f = dict(b=lambda x, y: (p0 - x) * t6, t=lambda x, y: (x - p1) * t5, s=lambda x, y: (r0 - y) * t6, u=lambda x, y: (y - r1) * t6)
        lin = dict(b=(-t6, 0, p0 * t6), t=(t5, 0, -p1 * t5), s=(0, -t6, r0 * t6), u=(0, t6, -r1 * t6), d=(0, 0, 0))
        for n, (A, C, K) in lin.items():
            pl = batas
            for m, (A2, C2, K2) in lin.items():
                if m == n: continue
                da, dc, dk = A - A2, C - C2, K - K2; ln = math.hypot(da, dc)
                if ln < 1e-9: continue
                nx, ny = da / ln, dc / ln; o = (-dk / ln * nx, -dk / ln * ny); tx, ty = -ny, nx
                pl = pl.intersection(Polygon([(o[0] + tx * B, o[1] + ty * B), (o[0] - tx * B, o[1] - ty * B), (o[0] - tx * B + nx * B, o[1] - ty * B + ny * B), (o[0] + tx * B + nx * B, o[1] + ty * B + ny * B)]))
            if pl.area > 1: out.append((n, [[round(x, 3), round(y, 3), round(zd + A * x + C * y + K, 3)] for x, y in list(pl.exterior.coords)[:-1]]))
        return out
    bata = 110
    def profil(d):   # titik tepi di dinding, urut keliling, untuk menutup sisi benda
        r = {}
        for _, f in muka_limas(d):
            for q in f:
                for n, c in (("x0", abs(q[0] - x3) < .01), ("x1", abs(q[0] - x4) < .01), ("y0", abs(q[1] - y1) < .01), ("y1", abs(q[1] - y2) < .01)):
                    if c and q not in r.setdefault(n, []): r[n].append(q)
        for n in r: r[n].sort(key=lambda q: q[1] if n[0] == "x" else q[0])
        return r
    m0, m1 = [f for _, f in muka_limas(0)], [f for _, f in muka_limas(bata)]; r0_, r1_ = profil(0), profil(bata)
    # rolag bata: antara muka jadi dan muka belakang, tidak di dasar datar; isian: di bawah muka belakang
    alas = lambda d: next(f for n, f in muka_limas(d) if n == "d")
    cin = [q for q in hadapkan([[[x3, y1, zd - 1], [x4, y1, zd - 1], [x4, y2, zd - 1], [x3, y2, zd - 1]]] + m0 + [[[*q[0][:2], zd - 1], *q, [*q[-1][:2], zd - 1]] for q in r0_.values()])]
    v_isi = volume(cin) / 1e9 - W * D["sed"] * 1 / 1e9
    luas_k = sum(geo.luas(f) for n, f in muka_limas(0) if n != "d") / 1e6; v_bata = luas_k * .11
    M.tambah("Kerucut sedimentasi, rolag bata 11 cm di atas sirtu-semen", "isi", [("bata", cin)], "Rolag bata 11 cm, plester kedap, aci licin; sisi masuk 50 derajat, sisi lain 60 derajat; belakangnya sirtu-semen padat", True)
    M.volume.update({"Kerucut rolag bata": v_bata, "Isian sirtu-semen": v_isi - v_bata, "Luas kerucut": luas_k}); M.kerucut = limas(0)[1]
    hs = 200
    def adukan(xa, xb, ya, yb, zf, nama):
        o = [(xa, ya), (xb, ya), (xb, yb), (xa, yb)]; i = [(xa + hs, ya + hs), (xb - hs, ya + hs), (xb - hs, yb - hs), (xa + hs, yb - hs)]; v = lambda q, d=0: [q[0], q[1], zf(q[0]) + d]; f = []
        for a in range(4):
            b = (a + 1) % 4; f += [[v(o[a], hs), v(o[b], hs), v(i[b]), v(i[a])], [v(o[a]), v(o[b]), v(o[b], hs), v(o[a], hs)], [v(o[a]), v(o[b]), v(i[b]), v(i[a])]]
        M.polih(nama, "isi", "adukan", f, "Adukan semen 20 x 20 cm, 45 derajat keliling bak, diaci"); M.volume["Panjang " + nama] = 2 * (xb - xa + yb - ya) / 1000
    z_an = lambda x: zd + 30 + .02 * (x - x5)
    adukan(x5, x6, y1, y2, lambda x: zd, "Adukan sudut aerasi")
    M.polih("Lantai miring 2% anaerob", "isi", "beton2", bidang_miring([(x5, y3), (x6, y3), (x6, y4), (x5, y4)], zd, lambda x, y: z_an(x)), "Beton isian halus, miring ke pipa hisap lumpur")
    adukan(x5, x6, y3, y4, z_an, "Adukan sudut anaerob")
    # isian ekualisasi miring ke coakan pompa 40 x 40 cm
    c0, c1, e0, e1 = x4 - 550, x4 - 150, y4 - 550, y4 - 150; q = lambda x, y, v: [x, y, zq + v]
    f = [[q(x3, y3, 350), q(c0, e0, 200), q(c0, e1, 200), q(c0, y4, 200), q(x3, y4, 350)], [q(x3, y3, 350), q(x4, y3, 350), q(x4, e0, 200), q(c1, e0, 200), q(c0, e0, 200)]]
    for v in (200, 0): f.append([q(c1, e0, v), q(x4, e0, v), q(x4, y4, v), q(c0, y4, v), q(c0, e1, v), q(c1, e1, v)])
    f += [[q(x3, y3, 0), q(x4, y3, 0), q(x4, e0, 0), q(c1, e0, 0), q(c0, e0, 0)], [q(x3, y3, 0), q(c0, e0, 0), q(c0, e1, 0), q(c0, y4, 0), q(x3, y4, 0)]]
    for a, b, c, d in ((c0, e0, c0, e1), (c0, e1, c1, e1), (c1, e1, c1, e0), (c1, e0, c0, e0)): f.append([q(a, b, 0), q(c, d, 0), q(c, d, 200), q(a, b, 200)])
    f += [[q(x3, y3, 0), q(x3, y4, 0), q(x3, y4, 350), q(x3, y3, 350)], [q(x3, y3, 0), q(x4, y3, 0), q(x4, y3, 350), q(x3, y3, 350)], [q(x4, y3, 0), q(x4, e0, 0), q(x4, y4, 0), q(x4, y4, 200), q(x4, e0, 200), q(x4, y3, 350)], [q(x3, y4, 0), q(c0, y4, 0), q(x4, y4, 0), q(x4, y4, 200), q(c0, y4, 200), q(x3, y4, 350)]]
    M.polih("Isian miring ekualisasi", "isi", "beton2", f, "Beton tumbuk, miring ke coakan pompa 40 x 40 x 20 cm")
    # sekat bata pemisah lemak di atas latei
    ns = h["sekat_lemak"]
    for i, y in enumerate((y4 - W * .3475, y3 + W * .3525) if ns == 2 else ((y3 + y4) / 2,)):
        yy = (y - 75, y + 75); zl = zg + 500
        M.solid(f"Balok latei sekat pemisah lemak {i + 1}", "sekat", "beton", [[x1, x2, *yy, zl, zl + 100]], [], "Beton 15 x 10 cm, 2D10, diangkur ke dinding"); M.solid(f"Sekat bata pemisah lemak {i + 1}", "sekat", "bata", [[x1, x2, *yy, zl + 100, ze]], [], "Setengah bata 1:3, plester kedap dua sisi")
    M.volume["Luas sekat bata"] = ns * D["gt"] * (ze - zg - 600) / 1e6

    # ---- media, tube settler, sekat klorin
    def media(n, xa, xb, ya, yb, w):
        z0, z1 = med_z; b = []; jm = 0; nx = math.ceil((xb - xa) / 600 - 1e-6); ny = math.ceil((yb - ya) / 1000 - 1e-6)
        for i in range(nx):
            for j in range(ny):
                for k in range(2): b.append((w, kotak(xa + 600 * i + 2, min(xa + 600 * (i + 1), xb) - 2, ya + 1000 * j + 2, min(ya + 1000 * (j + 1), yb) - 2, z0 + 600 * k + 2, z0 + 600 * (k + 1) - 2))); jm += 1
        M.tambah(f"Media sarang tawon {n}", "media", b, f"{jm} modul PVC 100 x 60 x 60 cm, 225 m2/m3, 2 lapis"); M.volume[f"Media {n}"] = (xb - xa) * (yb - ya) * 1200 / 1e9; M.volume[f"Modul media {n}"] = jm
        k = max(1, round((xb - xa) / 1000)); r = [("galv", kotak(max(xa, xa + (xb - xa) * i / k - 25) if i < k else xb - 50, (max(xa, xa + (xb - xa) * i / k - 25) if i < k else xb - 50) + 50, ya, yb, z0 - 56, z0 - 6)) for i in range(k + 1)]
        r += [("galv", kotak(xa, xb, ya + 30 + (yb - ya - 100) * i / 4, ya + 70 + (yb - ya - 100) * i / 4, z0 - 6, z0)) for i in range(5)]
        M.tambah(f"Rangka media {n}", "media", r, "Siku galvanis 50.50.5, diangkur ke dinding"); M.volume[f"Rangka media {n} (m)"] = ((k + 1) * (yb - ya) + 5 * (xb - xa)) / 1000
    media("anaerob", ps[1], x6, y3, y4, "mediaan"); media("aerasi", x5, ae[0], y1, y2, "mediaae"); M.med_z = med_z
    z0, z1 = -60, 810; s = (z1 - z0) / t6; b = []; x = x3 - s
    while x < sd[0] + s:      # lembar 60 derajat, ujung atas condong ke talang (barat)
        t0, t1 = max(0, (x - sd[0]) / s), min(1, (x - x3) / s)
        if t1 - t0 > .05: b.append([[x - s * t0, y1, z0 + (z1 - z0) * t0], [x - s * t1, y1, z0 + (z1 - z0) * t1], [x - s * t1, y2, z0 + (z1 - z0) * t1], [x - s * t0, y2, z0 + (z1 - z0) * t0]])
        x += 100
    M.tambah("Tube settler PVC 60 derajat", "settler", [("settler", b)], "Ujung atas condong ke talang; dilubangi untuk pipa airlift; jarak lembar di model hanya ilustrasi"); M.settler = (x3, sd[0], y1, y2, z0, z1)
    M.tambah("Rangka tube settler", "settler", [("galv", kotak(x3, sd[0], y1 + 150 + i * (W - 350) / 3, y1 + 200 + i * (W - 350) / 3, z0 - 50, z0)) for i in range(4)], ""); M.volume["Rangka tube settler (m)"] = 4 * (sd[0] - x3) / 1000
    xb = (x1 + x2) / 2; M.tambah("Sekat kontak klorin penampung 2", "sekat", [("sekat", kotak(xb, xb + 10, y1, pn[0], zd + 300, zpn - 120))], "Lembar PVC 10 mm")
    for n, *q in (("pemisah lemak", x1, x2, y3, y4, zg, E["air_gt"]), ("ekualisasi", x3, x4, y3, y4, zq + 350, E["air_eq"]), ("anaerob", x5, x6, y3, y4, zd + 100, E["air_proses"]), ("aerasi", x5, x6, y1, y2, zd, E["air_aerob"]), ("sedimentasi", x3, x4, y1, y2, zd + 600, E["air_sed"]), ("penampung", x1, x2, y1, y2, zd, E["air_pn"])): M.tambah("Air " + n, "air", [("air", kotak(*q))])

    alat = lambda kode, nama, bagian, spek, jumlah=1, kw=0, tag="alat", bq=None: (M.tambah(f"{kode} {nama}", tag, bagian, spek), M.alat.append(dict(kode=kode, nama=nama, spek=spek, jumlah=jumlah, kw=kw, bq=bq)))
    # ---- boks pembagi V-notch
    bx = (x5 + 60, x5 + 560, y3 + 500, y3 + 1112); z, zt_ = za + 150, za + 580; b = [("sekat", kotak(*bx, z - 4, z))]
    b += [("sekat", kotak(*q, z, zt_)) for q in ((bx[0], bx[0] + 4, bx[2], bx[3]), (bx[1] - 4, bx[1], bx[2], bx[3]), (bx[0] + 4, bx[1] - 4, bx[2], bx[2] + 4), (bx[0] + 4, bx[1] - 4, bx[3] - 4, bx[3]))]
    ys = bx[2] + 276; vt = za + 450; vu = za + 300; c = (bx[0] + bx[1]) / 2; w = 150 * math.tan(math.radians(30)); b.append(("sekat", kotak(bx[0] + 4, bx[1] - 4, ys + 120, ys + 124, z + 70, vt)))
    pv = [(bx[0] + 4, z), (bx[1] - 4, z), (bx[1] - 4, vt), (c + w, vt), (c, vu), (c - w, vt), (bx[0] + 4, vt)]; n = len(pv)
    b.append(("baja", hadapkan([[[u, ys + 5, v] for u, v in pv], [[u, ys + 9, v] for u, v in pv]] + [[[pv[i][0], ys + 5, pv[i][1]], [pv[(i + 1) % n][0], ys + 5, pv[(i + 1) % n][1]], [pv[(i + 1) % n][0], ys + 9, pv[(i + 1) % n][1]], [pv[i][0], ys + 9, pv[i][1]]] for i in range(n)])))
    b.append(("putih", kotak(c + w + 25, c + w + 55, ys + 9, ys + 11, vu, vt))); b += [("galv", kotak(x, x + 40, y, y + 40, za, z - 4)) for x in (bx[0], bx[1] - 40) for y in (bx[2], bx[3] - 40)]
    alat("BX-101", "Boks pembagi V-notch", b, f"Pelat baja 4 mm las, cat epoxy, 500 x 612 x 430 mm; pelat V 60 derajat dilas mati; mistar di angka {h['vnotch']:.0f} mm = {h['qf']:.1f} m3/jam", bq="boks")
    # ---- pompa ekualisasi
    pe, fp, bl = h["pompa_eq"], h["pompa_filter"], h["blower"]; px, py = x4 - 300, y4 - 210; y = py - 135; pz = zq + 210
    alat("P-101", "Pompa ekualisasi", [("hijau", silinder(px, y, zq + 40, zq + 180, 220)), ("hijau", silinder(px, y, zq + 180, zq + 450, 170)), ("hijau", kotak(px - 45, px + 45, y + 60, py, zq + 60, zq + 150)), ("hijau", silinder(px, py, zq + 60, pz, 90))], f"Celup {pe['debit']:g} m3/jam, head {pe['head']:g} m, {pe['kw']:g} kW, badan maksimal 30 cm; 1 jalan + 1 disimpan", 2, pe["kw"], bq="pompa_eq")
    # ---- blower
    bp = (x7 + 20, x7 + 1100, max(0, yc - 1200), max(0, yc - 1200) + 2028); M.solid("Dudukan blower", "pad", "beton", [[*bp, -50, 150]], [], "Celah 2 cm dari dinding bak", "pad")
    bxm = x7 + 550; by = (bp[2] + 550, bp[2] + 1506); bg = []
    for yb in by:
        k = lambda *q: kotak(bxm + q[2], bxm + q[3], yb + q[0], yb + q[1], 150 + q[4], 150 + q[5])
        bg += [("baja", k(-420, 420, -230, 230, 0, 80)), ("biru", tabung([[bxm, yb - 380, 380], [bxm, yb - 60, 380]], 210)), ("hijau", k(30, 330, -130, 130, 110, 370)), ("kuning", k(-40, 10, -190, 190, 90, 420)), ("putih", silinder(bxm - 125, yb + 180, 520, 770, 180))]
    alat("B-101A/B", "Roots blower", bg, f"{bl['udara']:.2f} m3/menit, {bl['tekanan']:.0f} mmAq, {bl['kw']:g} kW; 1 jalan + 1 cadangan", 2, bl["kw"], bq="blower")
    # ---- area filter di selatan
    pf_x = (300, 750); pf_y = -350; yf = -450; x2p = 947; zp = 100; d_f, h_f = h["filter"][0] * 1000, h["filter"][1] * 1000; r = d_f / 2; re = max(r, 262); nf = int(h["pasir"]) + int(h["karbon"])
    fx = [1033 + re + i * (2 * re + 297) for i in range(nf)]; ktx = (fx[-1] + re + 363) if nf else 1300; pnl = (ktx + 690, ktx + 1290, -360, -60); pad = (0, pnl[1] + 100, min(-870, yf - r - 140), -20)
    M.solid("Dudukan filter dan panel", "pad", "beton", [[*pad, zp - 150, zp]], [], "Celah 2 cm dari dinding bak", "pad"); M.pad = pad; M.pad_bl = bp
    zs = zp + h_f + 85
    for i, xx in enumerate(fx):
        b = [("karet", putar(xx, yf, [(r * .92, zp), (r * .92, zp + 90)])), ("frp", putar(xx, yf, [(r * .8, zp + 90), (r, zp + 220), (r, zp + h_f - 230), (r * .82, zp + h_f - 90), (r * .35, zp + h_f)])), ("hitam", kotak(xx - 90, xx + 90, yf - 90, yf + 90, zp + h_f, zp + h_f + 170)), ("kuning", kotak(xx - 15, xx + 85, yf - 12, yf + 12, zp + h_f + 170, zp + h_f + 182))]
        alat(("F-301", "F-302")[i], ("Filter pasir", "Filter karbon")[i], b, f"Tabung FRP {d_f:.0f} x {h_f:.0f} mm, {('pasir silika', 'karbon aktif')[i]}", bq=("filter_pasir", "filter_karbon")[i])
    if nf:
        b = []
        for xx in pf_x: b += [("baja", kotak(xx - 110, xx + 110, pf_y - 230, pf_y + 250, zp, zp + 50)), ("biru", tabung([[xx, pf_y - 60, zp + 170], [xx, pf_y + 230, zp + 170]], 170)), ("biru", tabung([[xx, pf_y - 140, zp + 170], [xx, pf_y - 60, zp + 170]], 220))]
        alat("P-301A/B", "Pompa filter dan cuci balik", b, f"{fp['debit']:g} m3/jam, head {fp['head']:g} m, {fp['kw']:g} kW; cuci balik {fp['cuci']:g} m3/jam; 1 jalan + 1 cadangan", 2, fp["kw"], bq="pompa_filter")
    if p["sistem"]["klorin"]:
        b = [("putih", silinder(ktx, yf, zp, zp + 850, 570)), ("hitam", silinder(ktx, yf, zp + 850, zp + 880, 220))] + [("kuning", kotak(ktx + e_ - 50, ktx + e_ + 50, yf - 180, yf - 40, zp + 850, zp + 1020)) for e_ in (-90, 90)]
        alat("D-401", "Tangki klorin dan pompa dosing", b, "Tangki 200 liter, 2 pompa dosing (P-401A/B), 1 jalan + 1 cadangan", 1, .05, bq="dosing")
    a, c_, d_, e_ = pnl; alat("LCP-01", "Panel kontrol", [("baja", kotak(*pnl, zp, zp + 100)), ("putih", kotak(*pnl, zp + 100, zp + 1600)), ("putih", kotak(a + 30, c_ - 30, d_ - 10, d_, zp + 140, zp + 1560))], "Tipe luar ruang minimal IP54, relay, timer, pelampung; di bawah kanopi", bq="panel")
    kx = sorted({25, round((pad[1] - 30) / 2), pad[1] - 30}); y9 = pad[2] + 35
    b = [("galv", kotak(x - 20, x + 20, y - 20, y + 20, zp, hh)) for y, hh in ((-50, 2600), (y9, 2375)) for x in kx] + [("galv", kotak(-80, pad[1] + 80, y - 20, y + 20, hh, hh + 50)) for y, hh in ((-50, 2600), (y9, 2375))]
    b.append(("galv", hadapkan([[[x, -50, 2652], [x, y9 - 265, 2351], [x, y9 - 265, 2361], [x, -50, 2662]] for x in (-100, pad[1] + 100)] + [[[-100, *u], [pad[1] + 100, *u], [pad[1] + 100, *v], [-100, *v]] for u, v in (((-50, 2652), (y9 - 265, 2351)), ((y9 - 265, 2351), (y9 - 265, 2361)), ((y9 - 265, 2361), (-50, 2662)), ((-50, 2662), (-50, 2652)))])))
    M.tambah("Kanopi filter dan panel", "kanopi", b, "Hollow galvanis dan spandek, miring keluar"); M.volume["Kanopi filter (m2)"] = (pad[1] + 200) * (-50 - y9 + 265) * 1.04 / 1e6
    # ---- diffuser
    nd = h["diffuser"] // 2; dy = (y1 + W * .25, y2 - W * .25); dz = zd + 40; dfx = [x5 + hs + (D["ae"] - hs) / nd * (i + .5) for i in range(nd)]; dfu = dfx[0] - 180
    if "Diffuser 9 inci EPDM" not in M.definisi: M.definisi["Diffuser 9 inci EPDM"] = dict(bagian=[("karet", putar(0, 0, [(35, 30), (115, 50), (115, 70), (105, 78)], 18))], info={})
    for yy in dy:
        for xx in dfx: M.pasang.append(dict(definisi="Diffuser 9 inci EPDM", o=[xx, yy, dz], x=[1, 0, 0], z=[0, 0, 1], bahan=None, grup="Diffuser", tag="udara", kode=""))
    M.alat.append(dict(kode="DF-101", nama="Diffuser 9 inci EPDM", spek="Gelembung halus, pipa rata lantai supaya tidak ada endapan di bawahnya", jumlah=2 * nd, kw=0, bq="diffuser"))

    # ================= pipa
    ry = y3 + 850
    J = M.jar = Jaringan(M, M.padat, [(x4, x5, ry - 95, ry + 115), (x7 + 300, bp[1], 0, bp[3] + 100), (-250, 0, 500, 600)]); P, it, uj = J.pipa, J.it, J.uj
    gx = (x1 + x2) / 2; ai = E["air_gt"]
    if not p["sistem"]["unit_depan"] and p["letak"].get("masuk") != "tidak ada": P("Pipa masuk air limbah", "limbah", "p_limbah", 114, [[-1200, y4 - 150, ai], [x1 + 150, y4 - 150, ai], [x1 + 150, y4 - 150, ai - 300]] if p["letak"].get("masuk") == "samping" else [[gx, y5 + 1200, ai], [gx, y4 - 150, ai], [gx, y4 - 150, ai - 300]], dari="Luar", ke="GT")
    P("Pipa pemisah lemak ke ekualisasi", "limbah", "p_limbah", 165, [[x2 - 215, y3 + 250, zg + 450], [x2 - 215, y3 + 250, ai - 50], [x3 + 150, y3 + 250, ai - 50]], dari="GT", ke="EQ")
    zb = za + 650; rb = y3 + 1010; yk = bx[2] - 130; xs = bx[0] - 70; xd = x4 - 60
    P("Pipa tekan pompa ekualisasi", "limbah", "p_limbah", 60, [[px, py, pz], [px, py, 1000], [xd, py, 1000], [xd, ry, 1000], [xd, ry, za + 45], [xs, ry, za + 45], [xs, ry, zb]], [[xs, ry, zb], [xs, yk, zb], [xs, yk, za + 45], [xd, yk, za + 45], [xd, yk, ze - 28]], dari="P-101", ke="BX-101 dan balik ke EQ")
    P("Lubang udara pipa balik", "limbah", "p_limbah", 34, [[xs, yk, zb], [xs, yk, 2500], [x4 - 70, yk, 2500], [x4 - 70, yk, 2430]], dari="Pipa balik", ke="EQ")
    P("Pipa cabang ke BX-101", "limbah", "p_limbah", 48, [[xs, ry, zb], [xs, rb, zb], [x5 + 350, rb, zb], [x5 + 350, rb, za + 480]], dari="P-101", ke="BX-101")
    uj("flens", px, py, pz); it("check", px, py, 470, kode="CV-101"); it("union", px, py, 330); it("union", xs, ry, za + 350); it("valve", xs + 180, rb, zb, kode="V-101"); it("valve", xs, ry - 190, zb, kode="V-102")
    P("Pipa boks pembagi ke pra-sedimentasi", "limbah", "p_limbah", 89, [[x5 + 243, y3 + 640, za + 150], [x5 + 243, y3 + 640, 900]], dari="BX-101", ke="PS")
    wl = E["air_aerob"]; ax = x6 - 320
    P("Pipa anaerob ke aerasi", "limbah", "p_limbah", 165, [[ax, y3 + 215, wl - 300], [ax, y3 + 215, wl - 50], [ax, y2 - 215, wl - 50], [ax, y2 - 215, wl - 400]], dari="AN", ke="AE")
    zo = 1193; P("Pipa overflow aerasi ke sedimentasi, 3 buah", "limbah", "p_limbah", 114, *[j for q_ in (.175, .5, .825) for j in ([[x5 + 155, y1 + W * q_, zo], [x4 - 100, y1 + W * q_, zo]], [[x5 + 155, y1 + W * q_, zo - 150], [x5 + 155, y1 + W * q_, zo + 150]])], dari="AE", ke="SD")
    oy = (pn[1] + y2) / 2; P("Pipa sedimentasi ke penampung 1", "limbah", "p_limbah", 114, [[x3 + 100, oy, zt], [x3 + 100, oy, 800], [x2 - 155, oy, 800], [x2 - 155, oy, 500]], dari="SD", ke="PN1")
    # lumpur
    sx, sy0, ay = x3 + 1000, yc, y2 - 70; zz = lambda x, y: 1400 - .02 * ((y - sy0) + (x - sx)); cam = x5 + 1600 if cw - x5 > 2300 else x4 - 330; vx = cw - 250
    P("Pipa airlift lumpur", "lumpur", "p_lumpur", 60, [[sx, sy0, zd + 150], [sx, sy0, 1800]], [[sx, sy0, 1400], [sx, ay, zz(sx, ay)], [ae[1] + 90, ay, zz(ae[1] + 90, ay)]], [[cam, ay, zz(cam, ay)], [cam, ay, za + 250]], dari="SD", ke="AE")
    uj("dop", sx, sy0, 1800); uj("camlock", cam, ay, za + 250); it("valve", vx, ay, zz(vx, ay), kode="V-106")
    lx, ly = x5 + min(312, D["ps"] / 2), y4 - 640; P("Pipa hisap lumpur anaerob", "lumpur", "p_lumpur", 114, [[lx, ly, round(z_an(lx) + 100)], [lx, ly, za - 60]], dari="PS dan AN", ke="Truk sedot"); uj("camlock", lx, ly, za - 60); it("valve", lx, ly, za - 215, kode="V-104")
    # udara
    cx, hh = ae[1] + 130, x6 + 100; zh = za + 60; mx = bxm + 60; my = [y + 180 for y in by]; rx = x7 + 80; zm = 520; ym_ = (my[0] + my[1]) / 2 - 78
    P("Pipa udara utama", "udara", "p_udara", 60, [[mx, my[0], zm], [mx, my[0], 900], [mx, my[1], 900], [mx, my[1], zm]], [[mx, ym_, 900], [rx, ym_, 900], [rx, ym_, zh], [hh, ym_, zh]], [[hh, dy[0], zh], [hh, dy[1], zh]], bahan="galv", dari="B-101A/B", ke="AE")
    for i, yy in enumerate(my): uj("flens", mx, yy, zm); it("check", mx, yy, zm + 82, [1, 0, 0], "CV-10" + "23"[i]); it("valve", mx, yy, zm + 200, [1, 0, 0], "V-20" + "12"[i])
    it("union", rx, ym_, 1330); it("gauge", rx, ym_, 1130, [1, 0, 0], "PI-101")
    P("Pipa turun diffuser galvanis", "udara", "p_udara", 60, *[[[hh, yy, zh], [cx, yy, zh], [cx, yy, zd + 2000]] for yy in dy], bahan="galv", dari="Pipa udara utama", ke="Diffuser")
    for i, yy in enumerate(dy): it("valve", cx + 140, yy, zh, kode="V-20" + "34"[i]); it("union", cx + 330, yy, zh)
    P("Pipa baris diffuser", "udara", "p_udara", 60, *[[[cx, yy, zd + 2000], [cx, yy, dz], [dfu, yy, dz]] for yy in dy], dari="Pipa turun", ke="Diffuser")
    for yy in dy:
        uj("dop", dfu, yy, dz)
        for xx in dfx: it("sadel", xx, yy, dz)
    sy, sz = y2 - 270, 1290; ym = (y2 + y3) / 2 - 70; zi = za + 45; xw = cw - 100; zk_ = 1230
    P("Pipa udara airlift", "udara", "p_udara", 34, [[hh, dy[1], zh], [hh, sy, zh], [cx, sy, zh], [cx, sy, sz], [xw, sy, sz], [xw, sy, zi], [xw, ym, zi], [sx - 180, ym, zi], [sx - 180, y2 - 60, zi], [sx - 180, y2 - 60, zk_], [sx - 180, sy0, zk_], [sx - 180, sy0, zd + 250], [sx, sy0, zd + 250]], bahan="galv", dari="Pipa udara utama", ke="Airlift")
    it("valve", cx + 140, sy, zh, kode="V-205"); it("union", cx + 330, sy, zh)
    b = [("galv", kotak(sx - 128, sx - 88, y1 + 8, y2 - 8, 1200, 1260))] + [("galv", tabung([[sx, sy0, 1215], [sx, sy0, 1245]], 70)), ("galv", kotak(sx - 88, sx - 33, sy0 - 15, sy0 + 15, 1225, 1235))]
    M.tambah("Penyangga pipa airlift", "lumpur", b, "Hollow galvanis 40 x 60, diangkur ke dua dinding")
    # filter
    if nf:
        z = zp + 170; hx = -80; yh = -760; xa, xb_ = pf_x; yp, yr = pf_y - 140, pf_y - 100; zt2 = z + 110; yt = pn[1] + W * .27; hd, hb = 1000, 1170; za1 = E["air_pn"]; hb_ = 1060
        P("Pipa isap pompa filter", "filter", "p_filter", 60, [[x1 + 250, yt, zd + 300], [x1 + 250, yt, za1], [hx, yt, za1], [hx, 150, za1], [hx, 150, z], [hx, yh, z], [x2p, yh, z], [x2p, y1 + 200, z], [x2p, y1 + 200, zd + 300]], [[xa, yh, z], [xa, yp, z]], [[xb_, yh, z], [xb_, yp, z]], dari="PN1 dan PN2", ke="P-301A/B")
        P("Lubang pancing pipa isap", "filter", "p_filter", 34, [[hx, yt - 290, za1], [hx, yt - 290, za1 + 130]], dari="", ke=""); uj("dop", hx, yt - 290, za1 + 130); uj("foot", x1 + 250, yt, zd + 300, kode="FV-301")
        for x in (xa, xb_): uj("union", x, yp, z)
        it("valve", (xa + xb_) / 2, yh, z, kode="V-301"); it("valve", xa, yh + 140, z, kode="V-302"); it("valve", x2p, yh + 140, z, kode="V-303")
        up = [0, -1, 0]; f1 = fx[0]; tx = f1 + re + 233; f2 = fx[1] if nf > 1 else None
        P("Pipa tekan umpan filter", "filter", "p_filter", 48, [[xa, yr, zt2], [xa, yr, hd]], dari="P-301A", ke="F-301")
        P("Pipa umpan dan cuci balik F-301", "filter", "p_filter", 60, [[xa, yr, hd], [xa, yr, zs], [f1 - 90, yf, zs]] if yr == yf else [[xa, yr, hd], [xa, yr, zs], [xa, yf, zs], [f1 - 90, yf, zs]], [[xb_, yr, hd], [xa, yr, hd]], dari="P-301A/B", ke="F-301")
        uj("union", xa, yr, zt2); it("check", xa, yr, zt2 + 130, up, "CV-301"); it("valve", xa, yr, 720, up, "V-304"); it("gauge", xa, yr, 1300, up, "PI-301"); it("valve", (xa + xb_) / 2, yr, hd, kode="V-305"); it("valve", 850, yf, zs, kode="V-306"); uj("union", f1 - 90, yf, zs)
        xo_, xk, zk = (f2 or f1) + re + 64, x2 - 250, zs - 470
        if f2:
            P("Pipa pasir ke karbon", "filter", "p_filter", 48, [[f1 + 90, yf, zs], [tx, yf, zs]], dari="F-301", ke="F-302"); uj("union", f1 + 90, yf, zs); it("valve", tx - 220, yf, zs, kode="V-307"); it("gauge", tx - 310, yf, zs, kode="PI-302") if tx - 310 - f1 > 200 else None
            P("Pipa tekan cuci balik", "filter", "p_filter", 60, [[xb_, yr, zt2], [xb_, yr, hb], [xb_, -70, hb], [tx, -70, hb], [tx, yf, hb], [tx, yf, zs], [f2 - 90, yf, zs]], dari="P-301B", ke="F-302")
            it("valve", tx, yf, round((hb + zs) / 2), up, "V-309"); uj("union", f2 - 90, yf, zs)
        else: P("Pipa tekan cuci balik", "filter", "p_filter", 60, [[xb_, yr, zt2], [xb_, yr, hd]], dari="P-301B", ke="F-301")
        uj("union", xb_, yr, zt2); it("check", xb_, yr, zt2 + 125, up, "CV-302"); it("valve", xb_, yr, 720, up, "V-308")
        fe = f2 or f1; P("Pipa hasil filter ke penampung 2", "filter", "p_filter", 48, [[fe + 90, yf, zs], [xo_, yf, zs], [xo_, yf, zk], [xo_, -130, zk], [xk, -130, zk], [xk, y1 + 400, zk], [xk, y1 + 400, 300]], dari="F-302" if f2 else "F-301", ke="PN2")
        uj("union", fe + 90, yf, zs); it("valve", xo_, yf, zs - 160, up, "V-310"); it("gauge", xo_, yf, zs - 340, up, "PI-303")
        z1_, z2_, xs2, xw_, wy = za + 60, zpn + 60, min(x2 - 80, f1 - 180), 100, y3 + 60
        P("Pipa buang cuci balik ke ekualisasi", "filter", "p_lumpur", 60, [[fe, yf + 90, zs], [fe, 60, zs], [fe, 60, z1_], [xs2, 60, z1_], [xs2, 60, z2_], [xw_, 60, z2_], [xw_, wy, z2_], [xw_, wy, ze + 150], [x3 + 420, wy, ze + 150], [x3 + 420, wy + 180, ze + 150], [x3 + 420, wy + 180, -50]], *([[[f1, yf + 90, zs], [f1, 60, zs], [f1, 60, z1_]]] if f2 else []), dari="F-301/302", ke="EQ")
        for x in fx: uj("union", x, yf + 90, zs)
        q_ = 850; b = []
        for x, s_, od in ((xa, 1, 48), (xb_, -1, 60)):
            t = x + s_ * 150; b += [("galv", kotak(t - 20, t + 20, yr - 20, yr + 20, zp, q_ + 20)), ("galv", kotak(t - 40, t + 40, yr - 60, yr + 60, zp, zp + 8)), ("galv", kotak(*sorted((x + s_ * (od / 2 + 3), t - s_ * 20)), yr - 20, yr + 20, q_ - 20, q_ + 20)), ("galv", tabung([[x, yr, q_ - 12], [x, yr, q_ + 12]], od + 10))]
        M.tambah("Penyangga pipa tegak pompa filter", "filter", b, "Hollow galvanis 40 x 40, diangkur ke dudukan filter")
    else:      # tanpa filter: penampung 1 mengalir sendiri ke penampung 2
        P("Pipa penampung 1 ke penampung 2", "limbah", "p_filter", 114, [[x1 + 300, pn[1] + 160, 500], [x1 + 300, pn[1] + 160, E["air_pn"] - 60], [x1 + 300, pn[0] - 160, E["air_pn"] - 60], [x1 + 300, pn[0] - 160, 300]], dari="PN1", ke="PN2")
    if p["sistem"]["klorin"]:
        a = ktx + 90; b_ = yf - 100; hxk = x1 + 820; M.tambah("Selang dosing klorin", "filter", [("p_klorin", tabung([[a, b_, 1110], [a, b_, 1220], [a, -15, 1220], [hxk, -15, 1220], [hxk, y1 + 600, 1220], [hxk, y1 + 600, 500]], 14, n=8))], "2 jalur, 1 jalan 1 cadangan")
        M.volume["Selang klorin (m)"] = 2 * ((abs(b_) + (a - hxk) + y1 + 600 + 830) / 1000)
    # keluar: leher naik supaya meter selalu penuh, ujung ke drainase
    ox, oy, oz, xd = x1 + 280, 550, 180, -200; y9, y8 = -675, -865
    jauh = p["letak"].get("keluar_x")      # ujung pipa keluar digeser ke x ini, ditanam di depan dudukan filter
    ekor = [[xd, y8, 150], [xd, y8 - 1500, 120]] if jauh is None else [[xd, y8, -400], [xd, pad[2] - 165, -400], [jauh, pad[2] - 165, -400], [jauh, pad[2] - 600, -400]]
    P("Pipa keluar ke drainase", "limbah", "p_filter", 60, [[ox, oy, 0], [ox, oy, oz], [xd, oy, oz], [xd, y9, oz], [xd, y9, 550], [xd, y8, 550], *ekor], dari="PN2", ke="Drainase")
    P("Lubang udara pipa keluar", "limbah", "p_filter", 34, [[xd, y9, 550], [xd, y9, 1100], [xd, y9 + 100, 1100], [xd, y9 + 100, 1030]], dari="", ke="")
    it("valve", xd, 410, oz, kode="V-401"); it("meter", xd, -120, oz, [0, 0, 1], "FQ-401")
    M.tambah("Kran sampel 1/2 inci", "limbah", [("abu", tabung([[xd, y9, 330], [xd, y9, 370]], 74)), ("kuningan", tabung([[xd - 30, y9, 350], [xd - 110, y9, 350], [xd - 110, y9, 310]], 21, 12, 8)), ("merah", kotak(xd - 105, xd - 55, y9 - 6, y9 + 6, 385, 391))], "Titik ambil contoh air")
    for n, x, y in (("pra-sedimentasi", x5 + 300, y3 + 180), ("anaerob", x6 - 600, y4 - 120)): P(f"Ventilasi {n}", "vent", "p_vent", 89, [[x, y, za - TT - 50], [x, y, za + 2200]], dari=n, ke="Udara luar"); M.tambah(f"Topi ventilasi {n}", "vent", [("p_vent", putar(x, y, [(90, za + 2200), (90, za + 2240), (20, za + 2300)], 14))])
    _depan(M, p, h, G); _pipa_tambahan(M, p); M.pipa_log = J.pasang()

    # ================= akses
    for n, a, b_, c, d in mh:
        k = [("galv", kotak(*q, za, za + 50)) for q in ((a - 50, b_ + 50, c - 50, c), (a - 50, b_ + 50, d, min(d + 50, y5)), (a - 50, a, c, d), (b_, b_ + 50, c, d))] + [("baja", kotak(a - 55, b_ + 55, c - 55, min(d + 55, y5), za + 50, za + 56))]
        k += [("kuning", tabung([[(a + b_) / 2 - 70, yy, za + 56], [(a + b_) / 2 - 70, yy, za + 90], [(a + b_) / 2 + 70, yy, za + 90], [(a + b_) / 2 + 70, yy, za + 56]], 12, 15, 8)) for yy in (c + 90, d - 90)]
        M.tambah(f"Manhole {n} {b_ - a:.0f} x {d - c:.0f}", "manhole", k)
    M.manhole = mh; depan = p["letak"].get("tangga") == "depan"; l1 = min(x5 + 2530, x7 - 300); l0 = l1 - 800; b_, d, m, q_ = x7 - 100, y5 - 75, (y2 + y3) / 2, (x4 + x5) / 2; r1, r2 = cw + 50, ae[1] - 50; g0, g1 = x3 + 50, x3 + 850
    if depan:      # bordes di depan pelat injak aerasi, turun ke arah blower
        l0, l1 = r1, r1 + 800
        if h["pasir"] and l0 < pad[1] + 50: raise SystemExit("Tangga depan menabrak dudukan filter. Pakai letak.tangga = belakang.")
    runs = ([([[r1, y1 - T / 2], [r1, m], [q_, m], [q_, d], [b_, d], [b_, m], [r2, m]], za)] if depan else [([[l1, d], [b_, d], [b_, m], [r2, m]], za), ([[r2, y1 - T / 2], [r1, y1 - T / 2], [r1, m], [q_, m], [q_, d], [l0, d]], za)]) + [ ([[x4 - 60, d], [g1, d]], ze), ([[g0, d], [75, d], [75, y3 + 160]], ze)]; k = []
    for rr, zr in runs:
        for hh_ in (1100, 550): k.append(("kuning", tabung([[x, y, zr + hh_] for x, y in rr], 42 if hh_ == 1100 else 34, 40, 10)))
        for i, (s_, e_) in enumerate(zip(rr, rr[1:])):
            ln = math.hypot(e_[0] - s_[0], e_[1] - s_[1]); nn = math.ceil(ln / 1500)
            for j in range(nn + 1):
                if j == 0 and i: continue
                x, y = s_[0] + (e_[0] - s_[0]) * j / nn, s_[1] + (e_[1] - s_[1]) * j / nn; k += [("kuning", silinder(x, y, zr, zr + 1100, 42, 10)), ("baja", kotak(x - 50, x + 50, y - 50, y + 50, zr, zr + 8))]
    M.tambah("Railing tinggi 1,10 m", "akses", k, "Hanya di tepi yang diinjak; sisi valve udara sengaja terbuka supaya operator bisa menjangkau"); M.volume["Railing (m)"] = sum(math.dist(u, v) for rr, _ in runs for u, v in zip(rr, rr[1:])) / 1000
    ht = za / 8; k = [("galv", kotak(l0, l1, y5, y5 + 800, za - 50, za))] + [("galv", kotak(x - 30, x + 30, y5 + 740, y5 + 800, 0, za - 50)) for x in (l0 + 30, l1 - 30)] + [("galv", kotak(l0 - 250 * i - 270, l0 - 250 * i, y5 + 10, y5 + 790, za - ht * (i + 1) - 40, za - ht * (i + 1))) for i in range(7)]
    pr = [(l0, za - 250), (l0, za), (l0 - 1930, 60), (l0 - 1930, 0), (l0 - 1720, 0)]
    for y in (y5, y5 + 790): k.append(("galv", hadapkan([[[u, y, v] for u, v in pr], [[u, y + 10, v] for u, v in pr]] + [[[pr[i][0], y, pr[i][1]], [pr[(i + 1) % 5][0], y, pr[(i + 1) % 5][1]], [pr[(i + 1) % 5][0], y + 10, pr[(i + 1) % 5][1]], [pr[i][0], y + 10, pr[i][1]]] for i in range(5)])))
    e_, rr = l0 - 1750, y5 + 780
    k += [("kuning", tabung([[l1 - 20, y5 + 20, za + q], [l1 - 20, rr, za + q], [l0, rr, za + q], [e_, rr, ht + q]], 38, 40, 10)) for q in (1000, 500)] + [("kuning", silinder(x, rr, a, b, 38, 10)) for x, a, b in ((l1 - 20, za, za + 1000), (l0, za, za + 1000), (e_, 0, ht + 1000))]
    kaki = [[x - 200, x + 200, y5 + 570, y5 + 970, -200, 5] for x in (l0 + 30, l1 - 30)] + [[l0 - 1980, l0 - 1670, y5, y5 + 830, -200, 5]]
    if depan: k = [(bh, [[[l0 + l1 - x, y5 - y, z] for x, y, z in f] for f in mk]) for bh, mk in k]; kaki = [[l0 + l1 - b, l0 + l1 - a, y5 - d_, y5 - c, e, f] for a, b, c, d_, e, f in kaki]
    M.tambah(f"Tangga luar ke {za / 1000:+.2f}".replace(".", ","), "akses", k, "Baja galvanis"); M.solid("Tapak kaki tangga", "pad", "beton", kaki, [], "Beton tanpa tulangan")
    for t, x, y in (("PEMISAH LEMAK", (x1 + x2) / 2, (y3 + y4) / 2), ("EKUALISASI", (x3 + x4) / 2, (y3 + y4) / 2), ("PRA-SED", (x5 + ps[0]) / 2, y3 + W * .7), ("ANAEROB", (ps[1] + x6) / 2, (y3 + y4) / 2), ("AERASI", (x5 + ae[0]) / 2, yc), ("SEDIMENTASI", (x3 + x4) / 2, yc), ("PENAMPUNG 1", (x1 + x2) / 2, (pn[1] + y2) / 2), ("PENAMPUNG 2", (x1 + x2) / 2, (y1 + pn[0]) / 2)): M.label.append(dict(teks=t, p=[x, y, za + 1300]))
    M.jangkau = dict(pijak=[(x5, x6, y3, y4, za), (cw, ae[0], y1, y2, za), (x4, x7, y2, y3, za), (-2000, pad[1] + 1500, -3000, pad[2], 0), (-2000, 0, -3000, y5 + 2000, 0), (x7, x7 + 3000, -1000, y5, 0)])


def _depan(M, p, h, G):
    """unit tambahan di depan (netralisasi, koagulasi, pemisah minyak, ...): bak berderet di barat, mengalir ke pemisah lemak"""
    us = p["sistem"]["unit_depan"]
    if not us: return
    n0 = len(M.sel); T = p["struktur"]["t_dinding"]; W = h["D"]["W"]; ai = h["E"]["air_gt"]; x = -1200 - T; k = len(us); zf = ai - 2000
    for i, u in reversed(list(enumerate(us))):
        v = u.get("volume_m3") or u.get("menit", 30) / 60 * (h["puncak"] if u.get("pakai_puncak", True) else h["qf"]); L = max(800, math.ceil(v / (W / 1000 * 2.0) * 10) * 100)
        M.tambah_sel(f"U{i + 1}", u["nama"], x - L, x, G["y3"], G["y4"], zf, h["E"]["z_eq_atas"] + 200, ai + 40 * (k - i), T, 250, depan=True); x -= L + T
    baru = sorted(M.sel[n0:], key=lambda s: s["x0"]); K = Model(); K.sel = baru; beton_dari_sel(K)
    for b in K.benda: b["nama"] += " unit depan"
    M.benda += K.benda; M.padat += K.padat; M.volume.update({a + " unit depan": v for a, v in K.volume.items()}); M.beton.update({a + " unit depan": v for a, v in K.beton.items()})
    y = (G["y3"] + G["y4"]) / 2; warna = ("limbah", "p_limbah", 114)
    a = baru[0]; M.jar.pipa("Pipa masuk air limbah", *warna, [[a["x0"] - T - 1000, y, a["air"]], [a["x0"] + 150, y, a["air"]], [a["x0"] + 150, y, a["air"] - 300]], dari="Luar", ke=a["id"])
    for a, b in zip(baru, baru[1:] + [None]):
        z = a["air"] - 60
        ujung = [[b["x0"] + 200, y, z], [b["x0"] + 200, y, z - 500]] if b else [[G["x1"] + 200, y, z], [G["x1"] + 200, y, z - 300]]
        M.jar.pipa(f"Pipa {a['nama']} ke {b['nama'] if b else 'pemisah lemak'}", *warna, [[a["x1"] - 200, y, z - 400], [a["x1"] - 200, y, z], *ujung], dari=a["id"], ke=b["id"] if b else "GT")
    for s, u in zip(baru, us):
        M.tambah("Air " + s["nama"], "air", [("air", tangki.air(s))]); M.label.append(dict(teks=s["nama"].upper(), p=[(s["x0"] + s["x1"]) / 2, y, 2800]))
        cx = (s["x0"] + s["x1"]) / 2
        if u.get("aduk"):
            M.tambah(f"MX-{s['id']} Pengaduk {s['nama']}", "alat", [("galv", kotak(cx - 60, cx + 60, s["y0"] - T, s["y1"] + T, s["atas"], s["atas"] + 100)), ("biru", silinder(cx, y, s["atas"] + 100, s["atas"] + 450, 200)), ("baja", silinder(cx, y, s["dasar"] + 400, s["atas"], 40)), ("baja", kotak(cx - 250, cx + 250, y - 40, y + 40, s["dasar"] + 400, s["dasar"] + 412))], u.get("spek_aduk", "Pengaduk, daya dari vendor"))
            M.alat.append(dict(kode=f"MX-{s['id']}", nama=f"Pengaduk {s['nama']}", spek=u.get("spek_aduk", "Daya dari vendor"), jumlah=1, kw=u.get("kw", .75), bq="mixer"))
        for j, z in enumerate(u.get("dosing", [])):
            xx = s["x0"] + 350 + 700 * j; yy = s["y1"] + T + 450
            M.tambah(f"D-{s['id']}{j + 1} Dosing {z}", "alat", [("putih", silinder(xx, yy, 0, 800, 550)), ("kuning", kotak(xx - 50, xx + 50, yy - 70, yy + 70, 800, 960)), ("p_klorin", tabung([[xx, yy, 960], [xx, yy, 1100], [xx, s["y1"] - 200, 1100], [xx, s["y1"] - 200, 200]], 14, n=8))], f"Tangki 200 liter dan pompa dosing {z}")
            M.alat.append(dict(kode=f"D-{s['id']}{j + 1}", nama=f"Dosing {z}", spek="Tangki 200 liter dan pompa dosing", jumlah=1, kw=.05, bq="dosing_kimia"))
