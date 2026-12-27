"""Lembar gambar dalam mm kertas (0,0 di kiri bawah). Isi lembar disimpan sebagai daftar bentuk sederhana, lalu ditulis ke PDF
vektor, DXF, atau JSON untuk LayOut. Satu sumber, jadi ketiganya selalu sama."""
import re
import json, math
from shapely.geometry import LineString, MultiLineString, Polygon, box, Point
from shapely.ops import unary_union
from shapely.strtree import STRtree

from reportlab.pdfbase import pdfmetrics as _pm
from reportlab.pdfbase.ttfonts import TTFont as _TT
HB, HT = "Helvetica", "Helvetica-Bold"      # Arial ditanam di PDF kalau ada di komputer ini
for _D, _a, _b in (("/System/Library/Fonts/Supplemental/", "Arial.ttf", "Arial Bold.ttf"), ("C:/Windows/Fonts/", "arial.ttf", "arialbd.ttf"), ("/usr/share/fonts/truetype/liberation/", "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf")):
    try: _pm.registerFont(_TT("KSA", _D + _a)); _pm.registerFont(_TT("KSA-B", _D + _b)); HB, HT = "KSA", "KSA-B"; break
    except Exception: pass
A3 = (420.0, 297.0); BINGKAI = (10.0, 6.5, 413.5, 290.5); KOP_X = 370.0
TEBAL = dict(arsir=.07, tipis=.13, sedang=.18, potong=.4, tanah=.5)
HURUF = dict(kecil=1.75, dimensi=1.8, label=2.0, sub=2.3, sumbu=2.8, judul=3.5)
WARNA_DASAR = (22, 28, 34); TEPI = (48, 56, 64); LEMBUT = (105, 113, 121); HUBUNG = (75, 84, 93)
ISI = dict(beton=(184, 190, 195), lk=(206, 196, 176), bata=(226, 160, 136), sirtu=(236, 220, 182), adukan=(216, 202, 176), isian=(206, 211, 212), tanah=(240, 228, 204), air=(214, 234, 246))
SEMPIT = .82


def pucat(hexa):
    c = [int(hexa[i:i + 2], 16) for i in (1, 3, 5)]; g = sum(c) / 3
    return tuple(round((g + (v - g) * 1.0) * .78 + 255 * .22) for v in c)


def lebar_teks(s, t, tebal=False):
    from reportlab.pdfbase.pdfmetrics import stringWidth
    return stringWidth(s, HT if tebal else HB, t * 1.38) * SEMPIT


def bungkus(s, t, lebar, tebal=False):
    o = []
    for baris in str(s).split("\n"):
        k = ""
        for w in baris.split(" "):
            if k and lebar_teks(k + " " + w, t, tebal) > lebar: o.append(k); k = w
            else: k = (k + " " + w) if k else w
        o.append(k)
    return o


class Lembar:
    def __init__(self, no, judul, skala="", ukuran=A3):
        self.no, self.judul, self.skala, self.ukuran = no, judul, skala, ukuran; self.isi = []; self.kotak = []; self.penunjuk = []; self.gambar_png = []

    # ---- bentuk dasar
    def garis(self, pts, t="tipis", w=TEPI, putus=None, lapis="MODEL", isi=None, tutup=False):
        if len(pts) >= 2: self.isi.append(dict(j="garis", p=[(round(x, 3), round(y, 3)) for x, y in pts], t=TEBAL.get(t, t), w=w, putus=putus, lapis=lapis, isi=isi, tutup=tutup))

    def bidang(self, g, isi, t="tipis", w=TEPI, lapis="MODEL"):
        """poligon shapely, boleh berlubang"""
        for p in _poli(g): self.isi.append(dict(j="bidang", luar=[(round(x, 3), round(y, 3)) for x, y in p.exterior.coords], lubang=[[(round(x, 3), round(y, 3)) for x, y in r.coords] for r in p.interiors], isi=isi, t=TEBAL.get(t, t) if t else 0, w=w, lapis=lapis))

    def lingkar(self, x, y, r, t="tipis", w=TEPI, isi=None, lapis="NOTASI"): self.isi.append(dict(j="lingkar", p=(x, y), r=r, t=TEBAL.get(t, t), w=w, isi=isi, lapis=lapis))

    def teks(self, x, y, s, t="label", rata="kiri", tebal=False, w=WARNA_DASAR, lapis="TEKS", putar=0, cek=True):
        """y = garis dasar huruf"""
        s = re.sub(r"(?<![A-Za-z0-9])m([23])\b", lambda q: "m" + "²³"[int(q[1]) - 2], str(s)); h = HURUF.get(t, t)
        if not s: return 0
        self.isi.append(dict(j="teks", p=(round(x, 3), round(y, 3)), s=s, h=h, rata=rata, tebal=tebal, w=w, lapis=lapis, putar=putar)); L = lebar_teks(s, h, tebal)
        if cek:
            x0 = {"kiri": x, "tengah": x - L / 2, "kanan": x - L}[rata]; k = (x0, y - h * .1, x0 + L, y + h * .85) if not putar else (x - h * .85, y - L / 2 if rata == "tengah" else y, x + h * .1, y + L / 2 if rata == "tengah" else y + L)
            self.kotak.append((box(*k), s))
        return L

    def paragraf(self, x, y, s, lebar, t="label", tebal=False, jarak=1.75, **k):
        h = HURUF.get(t, t)
        for b in bungkus(s, h, lebar, tebal): self.teks(x, y, b, h, tebal=tebal, **k); y -= h * jarak
        return y

    # ---- arsir
    def arsir(self, g, jenis):
        W = (105, 112, 118)
        for p in _poli(g):
            x0, y0, x1, y1 = p.bounds
            if (x1 - x0) * (y1 - y0) < .2: continue
            def diag(j, s): 
                h = y1 - y0; n = int((x1 - x0 + h) / j) + 2; b = math.floor((x0 - h) / j) * j
                return [LineString([(b + i * j, y0), (b + i * j + h, y1)] if s > 0 else [(b + i * j + h, y0), (b + i * j, y1)]) for i in range(n + 1)]
            if jenis in ("beton", "bata", "tanah"):
                L = diag(1.6 if jenis == "beton" else 1.3, 1) + (diag(1.3, -1) if jenis == "bata" else [])
                if jenis == "tanah": L = [q for i, q in enumerate(diag(1.1, 1)) if i % 5 < 3]
                for q in _garis(MultiLineString(L).intersection(p)): self.garis(q, "arsir", W, lapis="HATCH")
            elif jenis in ("sirtu", "adukan", "lk", "isian"):
                j = 1.5 if jenis != "lk" else 1.1; k = 0; y = math.floor(y0 / j) * j
                from shapely.prepared import prep
                P = prep(p)
                while y < y1:
                    x = math.floor(x0 / j) * j + (j / 2 if k % 2 else 0)
                    while x < x1:
                        if P.contains(Point(x, y)): self.garis([(x - .11, y), (x + .11, y)], .18, W, lapis="HATCH")
                        x += j
                    y += j; k += 1

    # ---- notasi
    def dimensi(self, a, b, geser, sumbu, teks=None, satuan=1.0, t="dimensi"):
        """garis ukur dari a ke b (mm kertas); sumbu 'x' atau 'y'; geser = posisi garis ukur; teks = mm asli"""
        h = HURUF[t]; s = teks if teks is not None else ""
        if sumbu == "x":
            (xa, ya), (xb, yb) = sorted([a, b]); y = geser; 
            for x, y_ in ((xa, ya), (xb, yb)): d = 1 if y > y_ else -1; self.garis([(x, y_ + d * 1), (x, y + d * 1)], "arsir", HUBUNG, lapis="DIMENSI"); self.garis([(x - .7, y - .7), (x + .7, y + .7)], "sedang", WARNA_DASAR, lapis="DIMENSI")
            self.garis([(xa, y), (xb, y)], "tipis", HUBUNG, lapis="DIMENSI"); L = lebar_teks(s, h); self.teks((xa + xb) / 2, y + .6, s, h, "tengah", lapis="DIMENSI")
        else:
            (ya, xa), (yb, xb) = sorted([(a[1], a[0]), (b[1], b[0])]); x = geser
            for x_, y in ((xa, ya), (xb, yb)): d = 1 if x > x_ else -1; self.garis([(x_ + d * 1, y), (x + d * 1, y)], "arsir", HUBUNG, lapis="DIMENSI"); self.garis([(x - .7, y - .7), (x + .7, y + .7)], "sedang", WARNA_DASAR, lapis="DIMENSI")
            self.garis([(x, ya), (x, yb)], "tipis", HUBUNG, lapis="DIMENSI"); self.teks(x - .6, (ya + yb) / 2, s, h, "tengah", lapis="DIMENSI", putar=90)

    def rantai(self, titik, tepi, garis_ukur, sumbu, asli):
        """rantai ukuran; yang sempit teksnya digeser berselang supaya tidak bertumpuk"""
        h = HURUF["dimensi"]; naik = 0
        for i in range(len(titik) - 1):
            a, b = titik[i], titik[i + 1]; s = f"{abs(asli[i + 1] - asli[i]):.0f}"; L = lebar_teks(s, h); sempit = b - a < L + .8
            naik = (naik + 1 if sempit else 0); t = "" if sempit else s
            if sumbu == "x": self.dimensi((a, tepi), (b, tepi), garis_ukur, "x", t)
            else: self.dimensi((tepi, a), (tepi, b), garis_ukur, "y", t)
            if sempit:
                g = [0, 2.3, -2.3 - h][naik % 3] if naik else 0; arah = 1
                if sumbu == "x": self.teks((a + b) / 2, garis_ukur + [2.9, -2.4][naik % 2], s, h, "tengah", lapis="DIMENSI")
                else: self.teks(garis_ukur + [2.9, -.9][0 if naik % 2 else 1] + (0 if naik % 2 else -2), (a + b) / 2, s, h, "tengah", lapis="DIMENSI", putar=90)

    def level(self, x, y, m, kanan=True, teks=""):
        s = 1 if kanan else -1; self.garis([(x, y), (x + s * 1.1, y + 1.7), (x - s * 1.1, y + 1.7)], "tipis", WARNA_DASAR, tutup=True, lapis="NOTASI"); self.garis([(x - s * 1.6, y), (x + s * 9, y)], "tipis", WARNA_DASAR, lapis="NOTASI")
        t = ("±" if abs(m) < 1e-6 else "+" if m > 0 else "-") + f"{abs(m) / 1000:.3f}".replace(".", ","); self.teks(x + s * 1.8, y + .7, t + (" " + teks if teks else ""), "dimensi", "kiri" if kanan else "kanan", lapis="NOTASI")

    def sumbu(self, x, y, s, r=3.1): self.lingkar(x, y, r, "sedang", WARNA_DASAR, (255, 255, 255), "AS"); self.teks(x, y - 1.0, s, "sumbu", "tengah", True, lapis="AS")

    def judul_gambar(self, x, y, no, nama, skala=""):
        self.lingkar(x + 3.6, y, 3.4, "sedang", WARNA_DASAR, (255, 255, 255)); self.teks(x + 3.6, y - 1.1, str(no), "sumbu", "tengah", True); L = self.teks(x + 8.6, y + .7, nama.upper(), "judul" if len(nama) < 45 else 2.8, tebal=True)
        self.garis([(x + 7.2, y), (x + 9 + max(L, 24), y)], "sedang", WARNA_DASAR, lapis="NOTASI")
        if skala: self.teks(x + 8.6, y - 2.9, "Tanpa skala" if skala.lower() == "tanpa skala" else f"SKALA {skala}", "label")

    def label_tepi(self, isi, area, arah="lr", jarak=3.7, lebar=46, turun=None):
        """isi: [(x, y, teks)] titik yang ditunjuk; label disusun di kolom kiri dan kanan area (x0,y0,x1,y1) tanpa garis bersilang"""
        x0, y0, x1, y1 = area; h = HURUF["label"]; kol = {"l": [], "r": []}; tengah = (x0 + x1) / 2
        for q in sorted(isi, key=lambda q: q[0]):
            k = arah if len(arah) == 1 else ("l" if q[0] < tengah else "r"); kol[k].append(q)
        if len(arah) == 2:      # seimbangkan jumlah kiri dan kanan
            while len(kol["l"]) > len(kol["r"]) + 2: kol["r"].insert(0, kol["l"].pop())
            while len(kol["r"]) > len(kol["l"]) + 2: kol["l"].append(kol["r"].pop(0))
        for k, L in kol.items():
            if not L: continue
            b = [(q, bungkus(q[2], h, lebar)) for q in sorted(L, key=lambda q: -q[1])]; xs = x0 if k == "l" else x1; s = -1 if k == "l" else 1; urut = list(range(len(b)))
            def letak():
                """tarik tiap label sedekat mungkin ke tinggi titiknya, tetap berurutan"""
                tg = [len(b[i][1]) * 2.9 + jarak - 2.9 for i in urut]; ys = []; atas = y1
                for i, t in zip(urut, tg): v = min(b[i][0][1], atas); ys.append(v); atas = v - t
                bawah = y0
                for n in range(len(ys) - 1, -1, -1): ys[n] = max(ys[n], bawah + (tg[n] - jarak if n == len(ys) - 1 else 0)); bawah = ys[n] + (tg[n - 1] if n else 0)
                return ys
            ys = letak()
            for _ in range(120):   # tukar urutan bila garis penunjuk bersilang
                R = [LineString([b[i][0][:2], (xs + s * 2, y)]) for i, y in zip(urut, ys)]; t = next(((m, n) for m in range(len(R)) for n in range(m + 1, len(R)) if R[m].crosses(R[n])), None)
                if t is None: break
                urut[t[0]], urut[t[1]] = urut[t[1]], urut[t[0]]; ys = letak()
            for n, i in enumerate(urut):
                (px, py, _), bar = b[i]; yy = ys[n]; self.garis([(px, py), (xs + s * 2, yy), (xs + s * 4, yy)], "tipis", HUBUNG, lapis="NOTASI"); self.lingkar(px, py, .42, .05, HUBUNG, HUBUNG); self.penunjuk.append((LineString([(px, py), (xs + s * 2, yy)]), b[i][0][2]))
                for r, t in enumerate(bar): self.teks(xs + s * 4.8, yy - .7 - r * 2.9, t, h, "kanan" if k == "l" else "kiri")

    def tabel(self, x, y, kolom, baris, t="label", tinggi=4.4, kepala=True, tebal_baris=()):
        """kolom: [(judul, lebar, rata)]; baris: daftar daftar teks. Baris otomatis lebih tinggi bila teks dibungkus. -> y bawah"""
        h = HURUF.get(t, t); L = sum(k[1] for k in kolom); y0 = y
        def gambar(q, yy, tb, isi=None):
            sel = [bungkus("" if v is None else v, h, k[1] - 2, tb) for v, k in zip(q, kolom)]; H = max(tinggi, max(len(s) for s in sel) * h * 1.45 + tinggi - h * 1.45)
            if isi: self.garis([(x, yy), (x + L, yy), (x + L, yy - H), (x, yy - H)], 0, TEPI, isi=isi, tutup=True, lapis="TEKS")
            xx = x
            for s, k in zip(sel, kolom):
                for i, b in enumerate(s):
                    yb = yy - (H - (len(s) - 1) * h * 1.45) / 2 - h * .36 - i * h * 1.45; r = "tengah" if yy == y0 and kepala else k[2]; self.teks({"kiri": xx + 1, "tengah": xx + k[1] / 2, "kanan": xx + k[1] - 1}[r], yb, b, h, r, tb)
                xx += k[1]
            self.garis([(x, yy - H), (x + L, yy - H)], "arsir" if not tb else "tipis", LEMBUT, lapis="TEKS"); return yy - H
        self.garis([(x, y), (x + L, y)], "sedang", WARNA_DASAR, lapis="TEKS")
        if kepala: y = gambar([k[0] for k in kolom], y, True, (232, 236, 239))
        for i, q in enumerate(baris): y = gambar(q, y, i in tebal_baris, (243, 245, 247) if i in tebal_baris else None)
        xx = x
        for k in [(0, 0)] + kolom: xx += k[1]; self.garis([(xx, y0), (xx, y)], "arsir", LEMBUT, lapis="TEKS")
        self.garis([(x, y), (x + L, y)], "sedang", WARNA_DASAR, lapis="TEKS"); return y

    def png(self, file, x, y, w, h): self.isi.append(dict(j="png", file=file, p=(x, y), ukuran=(w, h), lapis="MODEL"))

    # ---- pemeriksaan tumpang tindih
    def periksa(self):
        o = []; g = [k[0].buffer(-.12) for k in self.kotak]; T = STRtree(g) if g else None
        for i, a in enumerate(g):
            for j in T.query(a):
                if j > i and a.intersects(g[j]) and a.intersection(g[j]).area > .15: o.append(f"{self.no}: teks '{self.kotak[i][1]}' bertumpuk dengan '{self.kotak[j][1]}'")
        for i, (a, s) in enumerate(self.penunjuk):
            for b, r in self.penunjuk[i + 1:]:
                if a.crosses(b): o.append(f"{self.no}: garis '{s}' bersilang dengan '{r}'")
        pipa = [LineString(q["p"]) for q in self.isi if q["j"] == "garis" and q["t"] == .3]      # garis pipa P&ID tidak boleh melewati teks
        for k, s in self.kotak:
            if any(k.buffer(-.15).intersects(q) for q in pipa): o.append(f"{self.no}: garis pipa melewati teks '{s}'")
        W, H = self.ukuran; tepi = box(BINGKAI[0], BINGKAI[1], W - 6.5, H - 6.5)
        for k, s in self.kotak:
            if not tepi.covers(k.buffer(-.12)): o.append(f"{self.no}: teks '{s}' keluar bingkai")
        return o


def _poli(g):
    if g is None or g.is_empty: return []
    if g.geom_type == "Polygon": return [g]
    return [p for q in getattr(g, "geoms", []) for p in _poli(q)]
def _garis(g):
    if g.is_empty: return []
    if g.geom_type == "LineString": return [list(g.coords)]
    return [p for q in getattr(g, "geoms", []) for p in _garis(q)]


# ====================================================================== KOP
def kop(l, d, info):
    W, H = l.ukuran; x0, y0, x1, y1 = BINGKAI[0], BINGKAI[1], W - 6.5, H - 6.5; k = W - 50; b = WARNA_DASAR
    l.garis([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], "potong", b, tutup=True, lapis="KOP"); l.garis([(k, y0), (k, y1)], "sedang", b, lapis="KOP"); w = x1 - k - 4; y = y1
    def kotak(judul, isi, tinggi, t="label", tebal=False):
        nonlocal y
        l.teks(k + 2, y - 3, judul, "kecil", w=(85, 94, 103), lapis="KOP"); yy = y - 7
        for s in bungkus(isi or "-", HURUF.get(t, t), w, tebal): l.teks(k + 2, yy, s, t, tebal=tebal, lapis="KOP"); yy -= HURUF.get(t, t) * 1.6
        y = min(y - tinggi, yy + HURUF.get(t, t) * 1.6 - 2.5); l.garis([(k, y), (x1, y)], "tipis", b, lapis="KOP")
    kp = d["kop"]; kotak("PERENCANA", (kp["perusahaan"] or d["perusahaan"]).upper(), 24, 2.6, True); kotak("PROYEK", info["judul"].upper(), 22, 2.6, True); kotak("LOKASI", d["lokasi"].upper(), 14); kotak("PEMILIK", d["pemilik"].upper(), 14)
    y = min(y, y0 + 150)
    kotak("CATATAN", "Ukuran dalam mm, elevasi dalam m dari muka tanah. Jangan mengukur dengan skala. Hitungan proses dan struktur wajib diperiksa ahlinya sebelum dibangun.", 24, "dimensi")
    for n, i in (("DIGAMBAR", kp.get("digambar", "")), ("DIPERIKSA", kp.get("diperiksa", "")), ("DISETUJUI", kp.get("disetujui", ""))): kotak(n, i, 13)
    kotak("STATUS", kp["status"], 10, 2.3, True); kotak("TANGGAL", info["tanggal"], 10); kotak("JUDUL GAMBAR", l.judul.upper(), 24, 2.5, True)
    l.teks(k + 2, y - 3, "SKALA", "kecil", w=(85, 94, 103), lapis="KOP"); l.teks(k + 2, y - 7, l.skala or "-", "label", lapis="KOP"); l.teks(k + 24, y - 3, "REVISI", "kecil", w=(85, 94, 103), lapis="KOP"); l.teks(k + 24, y - 7, f"{d['revisi']:02d}", "label", lapis="KOP")
    l.garis([(k, y - 9.5), (x1, y - 9.5)], "tipis", b, lapis="KOP"); l.teks(k + 2, y - 12.5, "NOMOR LEMBAR", "kecil", w=(85, 94, 103), lapis="KOP"); l.teks((k + x1) / 2, max(y0 + 3, y - 21), l.no, 5.2, "tengah", True, lapis="KOP")


# ====================================================================== penulis
LEMBUTKAN = True      # warna isian kontras rendah saat PDF ditulis; garis, arsir, panah, dan teks tetap tegas


def lembut(isi, garis):
    """isian jadi pucat dan kurang jenuh. Isian yang sewarna garisnya (panah, titik) atau yang gelap adalah notasi, jadi tetap"""
    if not LEMBUTKAN or tuple(isi) == tuple(garis) or min(isi) > 250 or max(isi) < 90: return isi
    g = sum(isi) / 3; return tuple((v + (g - v) * .3) * .5 + 127.5 for v in isi)


def tulis_pdf(lembar, file, judul=""):
    from reportlab.pdfgen import canvas
    M = 72 / 25.4; c = canvas.Canvas(file, pageCompression=1); c.setTitle(judul); c.setAuthor("")
    for l in lembar:
        c.setPageSize((l.ukuran[0] * M, l.ukuran[1] * M)); c.scale(M, M); c.setLineCap(1); c.setLineJoin(1); c.bookmarkPage(l.no); c.addOutlineEntry(f"{l.no} {l.judul}", l.no)
        for q in l.isi:
            j = q["j"]
            if j != "png" and j != "teks":
                c.setLineWidth(q["t"]); c.setStrokeColorRGB(*[v / 255 for v in q["w"]])
                if q["isi"]: c.setFillColorRGB(*[v / 255 for v in lembut(q["isi"], q["w"])])
            if j == "garis":
                c.setDash(*(q["putus"], 0) if q["putus"] else ([], 0)); p = c.beginPath(); p.moveTo(*q["p"][0])
                for a in q["p"][1:]: p.lineTo(*a)
                if q["tutup"]: p.close()
                c.drawPath(p, stroke=1 if q["t"] else 0, fill=1 if q["isi"] else 0)
                if q["putus"]: c.setDash([], 0)
            elif j == "bidang":
                p = c.beginPath()
                for r in [q["luar"]] + q["lubang"]:
                    p.moveTo(*r[0])
                    for a in r[1:]: p.lineTo(*a)
                    p.close()
                c.drawPath(p, stroke=1 if q["t"] else 0, fill=1 if q["isi"] else 0, fillMode=0)
            elif j == "lingkar": c.circle(*q["p"], q["r"], stroke=1, fill=1 if q["isi"] else 0)
            elif j == "png": c.drawImage(q["file"], *q["p"], *q["ukuran"])
            else:
                c.setFillColorRGB(*[v / 255 for v in q["w"]]); L = lebar_teks(q["s"], q["h"], q["tebal"]); c.saveState(); c.translate(*q["p"]); c.rotate(q["putar"]); t = c.beginText({"kiri": 0, "tengah": -L / 2, "kanan": -L}[q["rata"]], 0); t.setFont(HT if q["tebal"] else HB, q["h"] * 1.38); t.setHorizScale(SEMPIT * 100); t.textOut(q["s"]); c.drawText(t); c.restoreState()
        c.showPage()
    c.save(); return file


def tulis_dxf(l, file):
    import ezdxf
    from ezdxf.enums import TextEntityAlignment as A
    d = ezdxf.new("R2010", setup=True); d.units = 4; m = d.modelspace(); d.styles.add("KSA", font="arialn.ttf")
    for q in l.isi:
        if q["lapis"] not in d.layers: d.layers.add(q["lapis"])
        at = dict(layer=q["lapis"]); 
        if q["j"] == "garis": m.add_lwpolyline(q["p"], close=q["tutup"], dxfattribs={**at, "true_color": ezdxf.colors.rgb2int(q["w"]), "linetype": "DASHED" if q["putus"] else "CONTINUOUS", "ltscale": .15})
        elif q["j"] == "bidang":
            for r in [q["luar"]] + q["lubang"]: m.add_lwpolyline(r, close=True, dxfattribs={**at, "true_color": ezdxf.colors.rgb2int(q["w"])})
        elif q["j"] == "lingkar": m.add_circle(q["p"], q["r"], dxfattribs={**at, "true_color": ezdxf.colors.rgb2int(q["w"])})
        elif q["j"] == "teks": m.add_text(q["s"], height=q["h"], rotation=q["putar"], dxfattribs={**at, "style": "KSA"}).set_placement(q["p"], align={"kiri": A.LEFT, "tengah": A.CENTER, "kanan": A.RIGHT}[q["rata"]])
    d.saveas(file); return file


def tulis_json(lembar, file):
    with open(file, "w", encoding="utf-8") as f: json.dump([dict(no=l.no, judul=l.judul, ukuran=l.ukuran, isi=l.isi) for l in lembar], f, ensure_ascii=False, separators=(",", ":"))
    return file
