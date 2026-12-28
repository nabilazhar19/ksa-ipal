"""Lembar gambar dalam mm kertas (0,0 di kiri bawah). Isi lembar disimpan sebagai daftar bentuk sederhana, lalu ditulis ke PDF
vektor, DXF, atau JSON untuk LayOut. Satu sumber, jadi ketiganya selalu sama. Semua warna dan arsir berupa bidang dan garis, tidak
pernah gambar tempelan, supaya tetap tajam waktu diperbesar."""
import json, math, os, re, sys
from shapely import affinity
from shapely.geometry import LineString, MultiLineString, Polygon, box, Point
from shapely.ops import unary_union
from shapely.strtree import STRtree

A3 = (420.0, 297.0); BINGKAI = (10.0, 6.5, 413.5, 290.5); KOP_X = 370.0; TINGGI = 297.0
TEBAL = dict(arsir=.05, tipis=.09, sedang=.13, potong=.25, tanah=.35)
HURUF = dict(kecil=1.6, tabel=1.75, bahan=1.7, dimensi=1.8, tunjuk=1.9, label=2.0, sub=2.3, sumbu=2.8, judul=3.5)      # tinggi huruf besar, mm
WARNA_DASAR = (74, 86, 97); TEPI = (92, 108, 122); LEMBUT = (120, 130, 140); HUBUNG = WARNA_DASAR; GELAP = (146, 152, 158); PUTIH = (255, 255, 255)
ISI = dict(beton=(207, 211, 214), lk=(221, 216, 206), bata=(236, 214, 204), sirtu=(243, 235, 217), adukan=(230, 224, 213), isian=(226, 229, 228), tanah=(247, 242, 233), air=(226, 240, 249))
AIR = (140, 200, 230); AIR_TEMBUS = .27      # air digambar tembus di atas benda di belakangnya
PIPA = [("PIPA AIR LIMBAH", "#6B4A2F"), ("PIPA FILTER, AIR OLAHAN, ISAP BACKWASH", "#2B8C5A"), ("PIPA UDARA", "#3FA7D6"), ("PIPA LUMPUR DAN BUANG BACKWASH", "#B5651D"), ("SELANG KLORIN", "#E4C41C"), ("PIPA VENTILASI", "#9AA0A6")]
BAHAN = dict(beton="BETON BERTULANG", isian="BETON ISIAN", bata="BATA MERAH", sirtu="SIRTU-SEMEN PADAT", adukan="ADUKAN SEMEN", lk="LANTAI KERJA", tanah="TANAH", air="AIR")
SEMPIT = .82; BESAR_HURUF = 1.396


def pucat(hexa):
    c = [int(hexa[i:i + 2], 16) for i in (1, 3, 5)]; g = sum(c) / 3
    return tuple(round((g + (v - g) * .85) * .42 + 255 * .58) for v in c)


_huruf = None
def huruf():
    """(biasa, tebal, faktor lebar). Arial Narrow milik komputer dipakai dan ditanam kalau ada, kalau tidak Helvetica yang dirapatkan"""
    global _huruf
    if _huruf is None:
        from reportlab.pdfbase import pdfmetrics; from reportlab.pdfbase.ttfonts import TTFont
        _huruf = ("Helvetica", "Helvetica-Bold", SEMPIT)
        for map_, a, b in (("/System/Library/Fonts/Supplemental", "Arial Narrow.ttf", "Arial Narrow Bold.ttf"), ("/Library/Fonts", "Arial Narrow.ttf", "Arial Narrow Bold.ttf"), (os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts"), "ARIALN.TTF", "ARIALNB.TTF")):
            if os.path.exists(os.path.join(map_, a)) and os.path.exists(os.path.join(map_, b)):
                try: pdfmetrics.registerFont(TTFont("KSA", os.path.join(map_, a))); pdfmetrics.registerFont(TTFont("KSA-B", os.path.join(map_, b))); _huruf = ("KSA", "KSA-B", 1.0); break
                except Exception: pass
    return _huruf


def lebar_teks(s, t, tebal=False):
    from reportlab.pdfbase.pdfmetrics import stringWidth
    f = huruf(); return stringWidth(s, f[1] if tebal else f[0], t * BESAR_HURUF) * f[2]


_SATUAN = {q.upper(): q for q in ("m³/jam", "m³/hari", "m³/menit", "m²/m³", "m³/m²", "mmAq", "kWh", "kW", "kVA", "kPa", "MPa", "Hz", "mA", "kA", "mg/l", "ml", "kg", "mm", "cm", "mm²", "m²", "m³", "m", "L/jam", "bar")}
_POLA = re.compile(r"(?<=\d)( ?)(" + "|".join(sorted(map(re.escape, _SATUAN), key=len, reverse=True)) + r")(?![A-Z0-9²³])")
def besar(s, satuan=True):
    """huruf besar semua; satuan di belakang angka tetap huruf kecil di lembar teknis"""
    s = str(s).replace("fc'", "\x01").replace("BjTS", "\x02").upper().replace("\x01", "fc'").replace("\x02", "BjTS")
    return _POLA.sub(lambda m: m[1] + _SATUAN[m[2]], s.replace("(KW)", "(kW)")) if satuan else s


def peil(z): return ("±" if abs(z) < .5 else "+" if z > 0 else "-") + f"{abs(z) / 1000:.3f}"


def bungkus(s, t, lebar, tebal=False):
    o = []
    for baris in str(s).split("\n"):
        k = ""
        for w in baris.split(" "):
            if k and lebar_teks(k + " " + w, t, tebal) > lebar: o.append(k); k = w
            else: k = (k + " " + w) if k else w
        o.append(k)
    return o


def _acak(i, j, k=0): v = math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453; return v - math.floor(v)


class Lembar:
    def __init__(self, no, judul, skala="", ukuran=A3):
        self.no, self.judul, self.skala, self.ukuran = no, judul, skala, ukuran; self.isi = []; self.kotak = []; self.berlatar = set(); self.butir = []; self.penunjuk = []; self.catatan = None; self.satuan = no[:2] in ("PL", "EL") or no in ("AR-0101", "AR-0102")

    # ---- bentuk dasar
    def garis(self, pts, t="tipis", w=TEPI, putus=None, lapis="MODEL", isi=None, tutup=False):
        if len(pts) >= 2: self.isi.append(dict(j="garis", p=[(round(x, 3), round(y, 3)) for x, y in pts], t=TEBAL.get(t, t), w=w, putus=putus, lapis=lapis, isi=isi, tutup=tutup))

    def kotak_isi(self, x0, y0, x1, y1, t="tipis", isi=None, w=WARNA_DASAR, lapis="NOTASI", putus=None): self.garis([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], t, w, putus, lapis, isi, True)

    def bidang(self, g, isi, t="tipis", w=TEPI, lapis="MODEL", tembus=None):
        """poligon shapely, boleh berlubang; tembus = kepekatan 0 sampai 1"""
        for p in _poli(g):
            q = dict(j="bidang", luar=[(round(x, 3), round(y, 3)) for x, y in p.exterior.coords], lubang=[[(round(x, 3), round(y, 3)) for x, y in r.coords] for r in p.interiors], isi=isi, t=TEBAL.get(t, t) if t else 0, w=w, lapis=lapis)
            if tembus: q["tembus"] = tembus
            self.isi.append(q)

    def lingkar(self, x, y, r, t="tipis", w=TEPI, isi=None, lapis="NOTASI"): self.isi.append(dict(j="lingkar", p=(x, y), r=r, t=TEBAL.get(t, t), w=w, isi=isi, lapis=lapis))

    def teks(self, x, y, s, t="label", rata="kiri", tebal=False, w=WARNA_DASAR, lapis="TEKS", putar=0, cek=True, asli=False, latar=False):
        """y = garis dasar huruf; latar = kotak putih di belakang huruf"""
        s = str(s) if asli else besar(s, self.satuan); h = HURUF.get(t, t)
        if not s: return 0
        L = lebar_teks(s, h, tebal); x0 = {"kiri": x, "tengah": x - L / 2, "kanan": x - L}[rata]; k = (x0, y - h * .1, x0 + L, y + h * .85) if not putar else (x - h * .85, y - L / 2 if rata == "tengah" else y, x + h * .1, y + L / 2 if rata == "tengah" else y + L)
        if latar: self.garis([(k[0] - .5, k[1] - .35), (k[2] + .5, k[1] - .35), (k[2] + .5, k[3] + .55), (k[0] - .5, k[3] + .55)], 0, isi=PUTIH, tutup=True, lapis=lapis)
        self.isi.append(dict(j="teks", p=(round(x, 3), round(y, 3)), s=s, h=h, rata=rata, tebal=tebal, w=w, lapis=lapis, putar=putar))
        if cek: self.butir.append((len(self.isi) - 1, latar)); self.kotak.append((box(*k), s)); self.berlatar |= {len(self.kotak) - 1} if latar else set()
        return L

    def paragraf(self, x, y, s, lebar, t="label", tebal=False, jarak=1.75, **k):
        h = HURUF.get(t, t)
        for b in bungkus(besar(s, self.satuan), h, lebar, tebal): self.teks(x, y, b, h, tebal=tebal, asli=True, **k); y -= h * jarak
        return y

    def daftar(self, x, y, isi, lebar, t="tabel", jarak=2.05, tanda="- "):
        """baris catatan bertanda; -> y berikutnya"""
        h = HURUF.get(t, t)
        for s in isi:
            for i, b in enumerate(bungkus(besar(tanda + s, self.satuan), h, lebar)): self.teks(x, y, b, h, asli=True); y -= h * jarak
        return y

    # ---- arsir
    def arsir(self, g, jenis):
        W = (166, 172, 177)
        def tulis(L, p, t="arsir", w=W):
            for q in _garis(MultiLineString(L).intersection(p)): self.garis(q, t, w, lapis="HATCH")
        for p in _poli(g):
            x0, y0, x1, y1 = p.bounds
            if p.area < .15: continue
            def diag(j, s):
                h = y1 - y0; n = int((x1 - x0 + h) / j) + 2; b = math.floor((x0 - h) / j) * j
                return [LineString([(b + i * j, y0), (b + i * j + h, y1)] if s > 0 else [(b + i * j + h, y0), (b + i * j, y1)]) for i in range(n + 1)]
            if jenis == "bata": tulis(diag(1.0 * 1.414, 1) + diag(1.0 * 1.414, -1), p, .06, (190, 152, 138))
            elif jenis == "tanah":      # anyaman 45 derajat
                s, n, k = 3.2, 4, math.sqrt(.5); c = [((x + y) * k, (y - x) * k) for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))]; R = lambda u, v: ((u - v) * k, (u + v) * k); L = []
                for a in range(math.floor(min(q[0] for q in c) / s), math.ceil(max(q[0] for q in c) / s) + 1):
                    for b in range(math.floor(min(q[1] for q in c) / s), math.ceil(max(q[1] for q in c) / s) + 1):
                        for i in range(n):
                            q = (i + .5) * s / n; u = [(a * s + .2, b * s + q), ((a + 1) * s - .2, b * s + q)] if (a + b) % 2 == 0 else [(a * s + q, b * s + .2), (a * s + q, (b + 1) * s - .2)]; L.append(LineString([R(*u[0]), R(*u[1])]))
                tulis(L, p, .06, (170, 160, 145))
            elif jenis == "miring": tulis(diag(2.6, -1), p, "tipis", (120, 158, 182))
            elif jenis in ("sirtu", "adukan", "isian"):
                j = dict(sirtu=.95, adukan=.7, isian=.85)[jenis]; from shapely.prepared import prep
                P = prep(p); W2 = dict(sirtu=(186, 166, 126), adukan=(160, 148, 128), isian=(150, 158, 162))[jenis]
                for b in range(math.floor(y0 / j), math.ceil(y1 / j) + 1):
                    for a in range(math.floor(x0 / j), math.ceil(x1 / j) + 1):
                        x, y = (a + _acak(a, b)) * j, (b + _acak(a, b, 2)) * j
                        if P.contains(Point(x, y)): self.garis([(x, y), (x + .12, y)], .1, W2, lapis="HATCH")

    # ---- ukuran
    def _tanda(self, x, y): self.garis([(x - 1.13, y - 1.13), (x + 1.13, y + 1.13)], "sedang", WARNA_DASAR, lapis="DIMENSI")

    def dimensi(self, a, b, geser, sumbu, teks="", bantu=2.5, t="dimensi", lewat=2.2):
        """garis ukur antara a dan b di posisi geser; sumbu 'x' atau 'y'; teks = angka asli dalam mm; bantu = panjang garis bantu"""
        a, b = sorted((a, b)); h = HURUF[t]; W = WARNA_DASAR
        for v in (a, b):
            q = [(v, geser - bantu), (v, geser + 1.4)] if sumbu == "x" else [(geser + bantu, v), (geser - 1.4, v)]; self.garis(q, "arsir", W, lapis="DIMENSI"); self._tanda(*((v, geser) if sumbu == "x" else (geser, v)))
        self.garis([(a - lewat, geser), (b + lewat, geser)] if sumbu == "x" else [(geser, a - lewat), (geser, b + lewat)], "tipis", W, lapis="DIMENSI")
        if teks != "":
            if sumbu == "x": self.teks((a + b) / 2, geser + .75, teks, h, "tengah", lapis="DIMENSI")
            else: self.teks(geser - .75, (a + b) / 2, teks, h, "tengah", lapis="DIMENSI", putar=90)

    def rantai(self, titik, garis_ukur, sumbu, asli, bantu=2.5):
        """rantai ukuran; angka di ruas yang sempit digeser berselang supaya tidak bertumpuk"""
        h = HURUF["dimensi"]; q = sorted(zip(titik, asli)); titik = [a for a, _ in q]; asli = [b for _, b in q]; akhir = -1e9; turun = -1e9
        for i in range(len(titik) - 1):
            a, b = titik[i], titik[i + 1]
            if b - a < .05: continue
            self.dimensi(a, b, garis_ukur, sumbu, "", bantu); s = f"{abs(asli[i + 1] - asli[i]):.0f}"; L = lebar_teks(s, h); m = (a + b) / 2; g = .75
            if m - L / 2 < akhir + .5: g = -h - .75 if m - L / 2 > turun + .5 else .75 + h + .9
            if g > 0 and g < 1: akhir = m + L / 2
            elif g < 0: turun = m + L / 2
            if sumbu == "x": self.teks(m, garis_ukur + g, s, h, "tengah", lapis="DIMENSI")
            else: self.teks(garis_ukur - g, m, s, h, "tengah", lapis="DIMENSI", putar=90)

    # ---- notasi
    def level(self, x0, x, y, m, nama, dy=0, lebar=27):
        """garis peil dengan lingkaran seperempat, nama di atas garis dan angka di bawahnya; dy = geser label supaya tidak bertumpuk"""
        W = WARNA_DASAR; self.garis([(x0, y), (x, y)], "tipis", W, [3, .8, .4, .8], "NOTASI"); ty = y + dy; cx = x + 1.8
        if abs(dy) > .01: self.garis([(x, y), (x + 4, ty), (x + 6, ty)], "tipis", W, lapis="NOTASI"); cx = x + 7.8
        self.lingkar(cx, ty, 1.8, "tipis", W, PUTIH)
        for a in (90, 270): self.garis([(cx, ty)] + [(cx + 1.8 * math.cos(math.radians(a + i * 15)), ty + 1.8 * math.sin(math.radians(a + i * 15))) for i in range(7)], 0, isi=GELAP, tutup=True, lapis="NOTASI")
        L = self.teks(cx + 3, ty + .75, nama, "label", lapis="NOTASI"); self.garis([(cx + 1.8, ty), (cx + max(lebar, L + 4), ty)], "tipis", W, lapis="NOTASI"); self.teks(cx + 3, ty - 2.7, peil(m), "label", lapis="NOTASI")

    def muka_air(self, x, y, m=None, teks=True):
        W = WARNA_DASAR; self.garis([(x, y), (x - 1.2, y + 1.8), (x + 1.2, y + 1.8)], "tipis", W, isi=(178, 216, 240), tutup=True, lapis="NOTASI"); self.garis([(x - 1.6, y - .7), (x + 1.6, y - .7)], "tipis", W, lapis="NOTASI"); self.garis([(x - .9, y - 1.3), (x + .9, y - 1.3)], "tipis", W, lapis="NOTASI")
        if teks and m is not None: self.teks(x + 2.4, y + .3, "MA " + peil(m), "kecil", lapis="NOTASI", latar=True)

    def nama_bak(self, x, y, baris, h=2.0):
        """kode bak tebal dan keterangan di bawahnya, berlatar putih"""
        n = len(baris)
        for i, t in enumerate(baris): k = h * 1.1 if i == 0 else h * .88; self.teks(x, y + ((n - 1) / 2 - i) * h * 1.6 - k * .42, t, k, "tengah", i == 0, latar=True)

    def tag(self, x, y, s): w = lebar_teks(besar(s, self.satuan), 1.6) + 1.6; self.kotak_isi(x - w / 2, y - 1.6, x + w / 2, y + 1.6, "tipis", PUTIH); self.teks(x, y - .75, s, 1.6, "tengah", lapis="NOTASI"); return w
    def tarik(self, px, py, x, y, s): self.garis([(px, py), (x, y)], "tipis", WARNA_DASAR, lapis="NOTASI"); self.lingkar(px, py, .4, 0, WARNA_DASAR, WARNA_DASAR); self.penunjuk.append((LineString([(px, py), (x, y)]), s)); return self.tag(x, y, s)

    def garis_as(self, x0, y0, x1, y1): self.garis([(x0, y0), (x1, y1)], "tipis", LEMBUT, [4.5, 1.1, .5, 1.1], "AS")
    def sumbu(self, x, y, s, r=4.5): self.lingkar(x, y, r, "tipis", WARNA_DASAR, PUTIH, "AS"); self.teks(x, y - HURUF["sumbu"] * .43 * r / 4.5, s, HURUF["sumbu"] * min(1, r / 4.2), "tengah", lapis="AS")
    def balon(self, x, y, s, r=2.6): self.lingkar(x, y, r, "sedang", WARNA_DASAR, PUTIH); self.teks(x, y - .75, s, 1.7, "tengah", True, lapis="NOTASI")

    def mata(self, x, y, kode, lembar, arah):
        r = 4.2; vx, vy = {"atas": (0, 1), "bawah": (0, -1), "kiri": (-1, 0), "kanan": (1, 0)}[arah]; nx, ny = -vy, vx; k = r * 1.414; W = WARNA_DASAR
        self.garis([(x + vx * k, y + vy * k), (x + nx * k, y + ny * k), (x - nx * k, y - ny * k)], "tipis", W, isi=GELAP, tutup=True, lapis="NOTASI"); self.lingkar(x, y, r, "sedang", W, PUTIH); self.garis([(x - r, y), (x + r, y)], "tipis", W, lapis="NOTASI"); self.teks(x, y + .75, kode, 2.4, "tengah", lapis="NOTASI"); self.teks(x, y - 2.2, lembar, 1.45, "tengah", lapis="NOTASI")

    def kepala_potong(self, x, y, kode, lembar, arah, sumbu="y"):
        """kepala tanda potongan: mata dengan nomor lembar, siku, dan bendera arah pandang; (x, y) = pangkal di dekat gambar"""
        W = WARNA_DASAR; vx, vy = {"atas": (0, 1), "bawah": (0, -1), "kiri": (-1, 0), "kanan": (1, 0)}[arah]; mx, my = x + vx * 7, y + vy * 7; self.garis([(mx - vx * 4.2, my - vy * 4.2), (x, y), (x + (-6 if vy else 0), y + (6 if vx else 0))], "potong", W, lapis="GARIS POTONG")
        fx, fy = (x - 6, y) if vy else (x, y + 6); s = (1, 0) if vy else (0, -1); self.garis([(fx, fy), (fx + vx * 6, fy + vy * 6), (fx + s[0] * 1.9, fy + s[1] * 1.9)], "sedang", W, isi=GELAP, tutup=True, lapis="GARIS POTONG"); self.mata(mx, my, kode, lembar, arah)

    def utara(self, x, y, r=7, ket="U"):
        W = WARNA_DASAR; self.lingkar(x, y, r, "sedang", W)
        for s, i in ((-1, (110, 120, 130)), (1, PUTIH)): self.garis([(x, y + r), (x + s * r * .5, y - r * .78), (x, y - r * .42)], "tipis", W, isi=i, tutup=True, lapis="NOTASI")
        self.teks(x, y + r + 1.0, ket, 3.0, "tengah", True, lapis="NOTASI")

    def panah(self, x0, y0, x1, y1, s="", t="sedang", w=WARNA_DASAR):
        L = math.dist((x0, y0), (x1, y1))
        if L < .5: return
        u, v = (x1 - x0) / L, (y1 - y0) / L; self.garis([(x0, y0), (x1, y1)], t, w, lapis="NOTASI"); self.garis([(x1, y1), (x1 - 2 * u - .7 * v, y1 - 2 * v + .7 * u), (x1 - 2 * u + .7 * v, y1 - 2 * v - .7 * u)], 0, w, isi=w, tutup=True, lapis="NOTASI")
        if s: self.teks((x0 + x1) / 2 + (-1.6 if abs(v) > .5 else 0), (y0 + y1) / 2 + (-.7 if abs(v) > .5 else 1), s, "kecil", "kanan" if abs(v) > .5 else "tengah")

    def putusan(self, x, y, tegak, L=3):      # tanda potongan yang diteruskan
        self.garis([(x, y - L), (x, y - .6), (x - .8, y - .3), (x + .8, y + .3), (x, y + .6), (x, y + L)] if tegak else [(x - L, y), (x - .6, y), (x - .3, y + .8), (x + .3, y - .8), (x + .6, y), (x + L, y)], "sedang", WARNA_DASAR, lapis="NOTASI")

    def judul_gambar(self, x, y, nama, skala="", garis_min=0):
        """judul gambar: nama, garis bawah, skala; y = garis dasar huruf"""
        L = self.teks(x, y, nama, "judul"); self.garis([(x - .9, y - 1.6), (x + max(L + 3, garis_min), y - 1.6)], .2, WARNA_DASAR, lapis="TEKS"); self.teks(x, y - 4.6, f"SKALA {skala}" if skala[:1].isdigit() else skala, "label")
    def judul_detail(self, x, y, no, nama, ket=""):
        """judul gambar detail: nomor dalam lingkaran; y = titik tengah lingkaran"""
        self.lingkar(x, y, 3.1, "sedang", WARNA_DASAR, PUTIH); self.teks(x, y - 1, no, 2.3, "tengah", True); self.teks(x + 6, y + .6, nama, 2.1, tebal=True)
        for i, k in enumerate(ket.split("\n") if ket else []): self.teks(x + 6, y - 2.7 - i * 2.9, k, 1.8)
    def sub(self, x, y, s): self.teks(x, y, s + " :", "sub")

    def label_tepi(self, isi, area, arah="lr", jarak=1.7, lebar=36, h=1.9):
        """isi: [(x, y, teks)] titik yang ditunjuk; keterangan disusun di kiri dan kanan area (x0,y0,x1,y1), garis penunjuk mendatar dan tidak bersilang"""
        x0, y0, x1, y1 = area; kol = {"l": [], "r": []}; tengah = (x0 + x1) / 2; jr = h * 1.5
        for q in sorted(isi, key=lambda q: q[0]): kol[arah if len(arah) == 1 else ("l" if q[0] < tengah else "r")].append(q)
        for k, L in kol.items():
            if not L: continue
            b = [(q, bungkus(besar(q[2], self.satuan), h, lebar)) for q in sorted(L, key=lambda q: -q[1])]; xs = x0 if k == "l" else x1; s = -1 if k == "l" else 1; urut = list(range(len(b)))
            def letak():
                """tarik tiap keterangan sedekat mungkin ke tinggi titiknya, tetap berurutan"""
                t = [len(b[i][1]) * jr for i in urut]; ys = [b[i][0][1] for i in urut]
                for _ in range(300):
                    ubah = False
                    for n in range(len(ys) - 1):
                        d = ys[n + 1] + t[n + 1] / 2 + jarak + t[n] / 2 - ys[n]
                        if d > .001: ys[n] += d / 2; ys[n + 1] -= d / 2; ubah = True
                    if not ubah: break
                a = y1
                for n in range(len(ys)): ys[n] = min(ys[n], a - t[n] / 2); a = ys[n] - t[n] / 2 - jarak
                a = y0
                for n in range(len(ys) - 1, -1, -1): ys[n] = max(ys[n], a + t[n] / 2); a = ys[n] + t[n] / 2 + jarak
                return ys
            ys = letak()
            for _ in range(120):   # tukar urutan bila garis penunjuk bersilang
                R = [LineString([b[i][0][:2], (xs, y)]) for i, y in zip(urut, ys)]; t = next(((m, n) for m in range(len(R)) for n in range(m + 1, len(R)) if R[m].crosses(R[n])), None)
                if t is None: break
                urut[t[0]], urut[t[1]] = urut[t[1]], urut[t[0]]; ys = letak()
            for n, i in enumerate(urut):
                (px, py, _), bar = b[i]; yy = ys[n]; self.garis([(px, py), (xs, yy), (xs + s * 3.2, yy)], "tipis", WARNA_DASAR, lapis="NOTASI"); self.lingkar(px, py, .42, 0, WARNA_DASAR, WARNA_DASAR); self.penunjuk.append((LineString([(px, py), (xs, yy)]), b[i][0][2]))
                for r, t in enumerate(bar): self.teks(xs + s * 4.6, yy + ((len(bar) - 1) / 2 - r) * jr - h * .42, t, h, "kanan" if k == "l" else "kiri", asli=True)

    def label_siku(self, isi, atas, bawah=None, lebar=34, h=1.9, batas=None, tengah=None, halang=()):
        """keterangan di atas atau di bawah gambar dengan garis penunjuk siku: tegak dari titik, lalu mendatar pendek ke teks. atas dan bawah = tinggi baris pertama"""
        jr = h * 1.5; x0, x1 = batas or (BINGKAI[0] + 6, KOP_X - 6); taken = []; garis = []; o = []
        for px, py, s in sorted(isi, key=lambda q: q[0]):
            t = bungkus(besar(s, self.satuan), h, lebar); L = max(lebar_teks(q, h) for q in t); H = len(t) * jr; pilih = None; ke = "a" if bawah is None else ("a" if tengah is None or py >= tengah else "b")
            for n in range(16):
                y = atas + H / 2 + n * 3.6 if ke == "a" else bawah - H / 2 - n * 3.6
                for sisi in (1, -1):
                    a = px + sisi * 3.2 + (0 if sisi > 0 else -L); k = box(a - .8, y - H / 2 - .5, a + L + .8, y + H / 2 + .5); g = LineString([(px, py), (px, y), (px + sisi * 2.6, y)])
                    if a < x0 or a + L > x1 or any(k.intersects(q) for q in taken) or any(k.intersects(q) for q in garis) or any(k.intersects(q) for q in halang) or any(g.intersects(q) for q in taken) or any(abs(px - q.coords[0][0]) < .8 for q in garis): continue
                    pilih = (y, sisi, t, k, g); break
                if pilih: break
            if not pilih: o.append((px, py, s)); continue
            y, sisi, t, k, g = pilih; taken.append(k); garis.append(g); self.garis(list(g.coords), "tipis", WARNA_DASAR, lapis="NOTASI"); self.lingkar(px, py, .42, 0, WARNA_DASAR, WARNA_DASAR)
            for r, q in enumerate(t): self.teks(px + sisi * 3.4, y + ((len(t) - 1) / 2 - r) * jr - h * .42, q, h, "kiri" if sisi > 0 else "kanan", asli=True)
        return o

    def tabel(self, x, y, kolom, baris, t="tabel", tinggi=0, kepala=True, tebal_baris=()):
        """kolom: [(judul, lebar, rata)]; baris: daftar teks, atau satu teks untuk baris pemisah. -> y bawah"""
        h = HURUF.get(t, t); L = sum(k[1] for k in kolom); y0 = y; jr = h * 1.5; W = WARNA_DASAR; xs = [x]
        for k in kolom: xs.append(xs[-1] + k[1])
        def tulis(q, yy, tb, rata=None):
            sel = [bungkus(besar("" if v is None else v, self.satuan), h, k[1] - 2.2, tb) for v, k in zip(q, kolom)]; H = max(tinggi, max(len(s) for s in sel) * jr + 1.5)
            for i, (s, k) in enumerate(zip(sel, kolom)):
                r = rata or k[2]; xx = {"kiri": xs[i] + 1.1, "tengah": (xs[i] + xs[i + 1]) / 2, "kanan": xs[i + 1] - 1.1}[r]
                for n, b in enumerate(s): self.teks(xx, yy - H / 2 + ((len(s) - 1) / 2 - n) * jr - h * .43, b, h, r, tb, asli=True)
            return yy - H
        if kepala:
            H = max(len(bungkus(besar(k[0]), h, k[1] - 1, True)) for k in kolom) * jr + 1.5; self.garis([(x, y), (x + L, y), (x + L, y - H), (x, y - H)], "sedang", W, isi=(233, 235, 237), tutup=True, lapis="TEKS"); y = tulis([k[0] for k in kolom], y, True, "tengah")
        seg = y
        def tegak(yy):
            if yy < seg: [self.garis([(q, seg), (q, yy)], "tipis", W, lapis="TEKS") for q in xs[1:-1]]
        for i, q in enumerate(baris):
            if isinstance(q, str):
                tegak(y); H = jr + 1.7; self.garis([(x, y), (x + L, y), (x + L, y - H), (x, y - H)], "tipis", W, isi=(246, 246, 247), tutup=True, lapis="TEKS"); self.teks(x + 1.1, y - H / 2 - h * .43, q, h, tebal=True); y -= H; seg = y; continue
            yb = tulis(q, y, i in tebal_baris); self.garis([(x, yb), (x + L, yb)], "tipis", W, lapis="TEKS"); y = yb
        tegak(y); self.garis([(x, y0), (x + L, y0), (x + L, y), (x, y)], "sedang", W, tutup=True, lapis="TEKS"); return y

    def tabel_judul(self, x, y, judul, kolom, baris, **k): self.sub(x, y, judul); return self.tabel(x, y - 3, kolom, baris, kepala=False, **k)

    def legenda_pipa(self, x, y, lebar=60, hanya=None):
        self.sub(x, y, "WARNA PIPA"); y -= 5
        for n, c in PIPA:
            if hanya and n not in hanya: continue
            self.kotak_isi(x, y - 1, x + 9, y + 1, "tipis", pucat(c)); b = bungkus(n, 1.75, lebar - 12); [self.teks(x + 11.5, y + ((len(b) - 1) / 2 - i) * 2.7 - .75, s, 1.75) for i, s in enumerate(b)]; y -= max(4.6, len(b) * 2.7 + 1.6)
        return y - 2

    def legenda_bahan(self, x, y, kunci, dx=36, n=2):
        self.sub(x, y, "NOTASI BAHAN"); y -= 3.4
        for i, k in enumerate(kunci):
            a, b = x + i % n * dx, y - i // n * 5.6; g = box(a, b - 4, a + 9, b); self.bidang(g, ISI[k], 0, lapis="NOTASI"); self.arsir(g, k); self.bidang(g, None, "sedang", WARNA_DASAR, "NOTASI"); self.teks(a + 11, b - 2.75, BAHAN[k], "bahan")
        return y - math.ceil(len(kunci) / n) * 5.6 - 3

    # ---- pemeriksaan tumpang tindih
    def rapikan(self, jauh=9):
        """geser sedikit tulisan yang masih bertumpuk atau keluar bingkai ke tempat kosong terdekat; dipanggil sebelum kop digambar"""
        W, H = self.ukuran; tepi = box(BINGKAI[0], BINGKAI[1], W - 50.5, H - 6.5); pipa = [LineString(q["p"]) for q in self.isi if q["j"] == "garis" and q["t"] == .35 and not q["isi"]] if self.no.startswith(("PL-0100", "PL-0101")) else []
        g = [k[0].buffer(-.12) for k in self.kotak]; langkah = sorted(((x * .7, y * .7) for x in range(-int(jauh / .7), int(jauh / .7) + 1) for y in range(-int(jauh / .7), int(jauh / .7) + 1)), key=lambda q: abs(q[0]) + abs(q[1])); T = STRtree(g) if g else None
        tindih = lambda a, lain: any(a.intersects(q) and a.intersection(q).area > .15 for q in lain); kena = lambda i, a: not tepi.covers(a) or (i not in self.berlatar and any(a.intersects(q) for q in pipa))
        def geser(i):
            a = g[i]; dekat = [g[j] for j in range(len(g)) if j != i and g[j].distance(a) < jauh * 1.5]
            for dx, dy in langkah:
                b = affinity.translate(a, dx, dy)
                if not kena(i, b) and not tindih(b, dekat): return abs(dx) + abs(dy), dx, dy
        def pakai(i, q):
            _, dx, dy = q; n, latar = self.butir[i]; g[i] = affinity.translate(g[i], dx, dy); self.kotak[i] = (affinity.translate(self.kotak[i][0], dx, dy), self.kotak[i][1]); t = self.isi[n]; t["p"] = (round(t["p"][0] + dx, 3), round(t["p"][1] + dy, 3))
            if latar: self.isi[n - 1]["p"] = [(round(x + dx, 3), round(y + dy, 3)) for x, y in self.isi[n - 1]["p"]]
        for i in range(len(g)):
            if kena(i, g[i]) and (q := geser(i)): pakai(i, q)
        for i in range(len(g)):
            for j in T.query(g[i]) if T else ():
                if j > i and tindih(g[i], [g[j]]):
                    q = [(v, k) for k in (i, j) if (v := geser(k))]
                    if q: v, k = min(q, key=lambda q: q[0][0]); pakai(k, v)
    def periksa(self):
        o = []; g = [k[0].buffer(-.12) for k in self.kotak]; T = STRtree(g) if g else None
        for i, a in enumerate(g):
            for j in T.query(a):
                if j > i and a.intersects(g[j]) and a.intersection(g[j]).area > .15: o.append(f"{self.no}: teks '{self.kotak[i][1]}' bertumpuk dengan '{self.kotak[j][1]}'")
        for i, (a, s) in enumerate(self.penunjuk):
            for b, r in self.penunjuk[i + 1:]:
                if a.crosses(b): o.append(f"{self.no}: garis '{s}' bersilang dengan '{r}'")
        pipa = [LineString(q["p"]) for q in self.isi if q["j"] == "garis" and q["t"] == .35 and not q["isi"]] if self.no.startswith(("PL-0100", "PL-0101")) else []      # garis pipa P&ID tidak boleh melewati teks
        for i, (k, s) in enumerate(self.kotak):
            if i not in self.berlatar and any(k.buffer(-.15).intersects(q) for q in pipa): o.append(f"{self.no}: garis pipa melewati teks '{s}'")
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
CATATAN = {
    "AR": ["UKURAN DALAM MM, PEIL DALAM M", "±0.000 = MUKA TANAH", "PAKAI ANGKA UKURAN, JANGAN MENGUKUR GAMBAR", "TEBAL BETON DIHITUNG DENGAN DATA TANAH ASUMSI, MENUNGGU HASIL SONDIR", "MA = MUKA AIR RENCANA"],
    "DETAIL": ["UKURAN DALAM MM, PEIL DALAM M", "±0.000 = MUKA TANAH", "PAKAI ANGKA UKURAN, JANGAN MENGUKUR GAMBAR", "SEMUA BAJA DI LUAR DAN DI DALAM BAK GALVANIS CELUP PANAS", "UKURAN DICEK DI LAPANGAN SEBELUM FABRIKASI"],
    "ST": ["UKURAN DALAM MM, PEIL DALAM M", "±0.000 = MUKA TANAH", "BETON fc' {fc} MPa KEDAP AIR, BESI ULIR BjTS {fy}", "SELIMUT BETON 50 MM, PELAT TUTUP DAN PELAT INJAK 40 MM", "KODE BATANG SAMA DENGAN BAR BENDING SCHEDULE", "KAIT DAN SAMBUNGAN LEWATAN LIHAT STANDAR PENULANGAN", "DATA TANAH MASIH ASUMSI, MENUNGGU HASIL SONDIR"],
    "BBS": ["PANJANG POTONG SUDAH DIKURANGI SUSUT BENGKOKAN", "UKURAN BENTUK DIUKUR DI SISI LUAR BATANG", "PERIKSA UKURAN BEKISTING SEBELUM MEMOTONG BESI", "BELUM TERMASUK SISA POTONGAN DAN KAWAT IKAT"],
    "PL": ["UKURAN DALAM MM, PEIL DALAM M", "±0.000 = MUKA TANAH", "PEIL PIPA = AS PIPA", "PIPA PVC KELAS AW, PIPA UDARA DI ATAS AIR GALVANIS MEDIUM", "UKURAN FITTING DICOCOKKAN KE KATALOG SEBELUM MEMOTONG PIPA"],
    "PID": ["DIAGRAM TANPA SKALA, LETAK DAN PANJANG PIPA TIDAK SESUAI UKURAN", "KODE KATUP SAMA DENGAN MODEL 3D DAN DAFTAR BAHAN", "ANGKA DEBIT DAN TEKANAN DARI HITUNGAN PROSES", "PEIL DALAM M, ±0.000 = MUKA TANAH"],
    "EL": ["LISTRIK MENGIKUTI PUIL (SNI 0225)", "TEGANGAN DAN LETAK SUMBER MENUNGGU DATA PEMILIK", "JENIS KABEL DAN PENGAMAN USULAN, DICOCOKKAN LAGI DENGAN PELAT NAMA MOTOR", "SEMUA ALAT DI LUAR RUANG MINIMAL IP55"]}


def catatan_lembar(l, d):
    if l.catatan is not None: c = l.catatan
    elif l.no in ("AR-0101", "AR-0102") or not l.skala: c = []
    else: c = CATATAN["DETAIL" if l.no.startswith("AR-05") else "BBS" if l.no.startswith("ST-02") else "PID" if l.no.startswith(("PL-0100", "PL-0101")) else l.no[:2]] if l.no[:2] in CATATAN else []
    s = d["struktur"]; ada = d["tanah"]["ada_sondir"]; return [q.replace("{fc}", f"{s['fc']:g}").replace("{fy}", f"{s['fy']:g}") for q in c if not (ada and "SONDIR" in q)]


def kop(l, d, info):
    """kop strip kanan: catatan, perbaikan, proyek, pemilik, konsultan, arsitek, struktur, kontraktor, judul, skala, nomor"""
    W, H = l.ukuran; X0, Y0, Y1 = BINGKAI[0], BINGKAI[1], H - 6.5; k = W - 50; R = W - 6.5; b = WARNA_DASAR; y = lambda mm: Y0 + mm; P = lambda a, t="tipis": l.garis(a, t, b, lapis="KOP"); T = lambda x, yy, s, h, r="kiri", **o: l.teks(x, yy, s, h, r, lapis="KOP", asli=True, **o)
    l.garis([(X0, Y0), (R, Y0), (R, Y1), (X0, Y1)], "potong", b, tutup=True, lapis="KOP"); P([(k, Y0), (k, Y1)], "potong")
    for h in (13.3, 26.0, 44.0, 72.0, 85.3, 96.4, 137.8, 151.5, 168.5, 200.4): P([(k, y(h)), (R, y(h))], "potong")
    P([(k, y(10.1)), (R, y(10.1))])
    for i in range(8): P([(k, y(200.4 - (i + 1) * 3.2)), (R, y(200.4 - (i + 1) * 3.2))])
    for x in (24.2, 35.5): P([(k + x, y(200.4)), (k + x, y(168.5))])
    for s, x in (("PERBAIKAN", 12.1), ("TGL", 29.85), ("PARAF", 39.5)): T(k + x, y(170.7), s, 1.6, "tengah")
    T(k + 1.9, Y1 - 3.1, "CATATAN :", 1.6)
    for s, h in (("PROYEK :", 168.5), ("PEMILIK :", 151.5), ("KONSULTAN :", 137.8), ("ARSITEK :", 96.4), ("STRUKTUR :", 85.3), ("KONTRAKTOR :", 72.0), ("JUDUL GAMBAR :", 44.0), ("SKALA", 26.0)): T(k + 1.9, y(h - 2.8), s, 1.6)
    for x in (28, 32.5): P([(k + x, y(26)), (k + x, y(13.3))])
    for i in range(4):
        if i: P([(k + 28, y(26 - i * 3.175)), (R, y(26 - i * 3.175))])
        T(k + 30.25, y(26 - i * 3.175 - 2.2), "TGL", 1.2, "tengah")
    for x in (17.5, 30.5): P([(k + x, y(13.3)), (k + x, y(0))])
    for s, x in (("DIKELUARKAN UNTUK", 8.75), ("KODE GAMBAR", 24), ("NO. GAMBAR", 37)): T(k + x, y(11.1), s, 1.3, "tengah")
    P([(k, y(3.3)), (k + 17.5, y(3.3))]); P([(k + 30.5, y(3.3)), (R, y(3.3))]); T(k + 1.9, y(1.0), f"TGL  {info['tanggal']}", 1.4); T(k + 32.1, y(.9), f"REV. : {d['revisi']}", 1.5)
    c = (k + R) / 2
    def m(s, tengah, h, jr=1.62, tinggi=None):
        if not s: return
        t = bungkus(besar(s, False), h, 40)
        while tinggi and len(t) * h * jr > tinggi: h *= .92; t = bungkus(besar(s, False), h, 40)
        for i, q in enumerate(t): T(c, y(tengah) + ((len(t) - 1) / 2 - i) * h * jr - h * .43, q, h, "tengah")
    kp = d["kop"]; pr = [info["judul"]] + [s for s in (d["pemilik"], d["lokasi"]) if s and s.lower() not in info["judul"].lower()]
    m("\n".join(pr), 158.4, 2.0, tinggi=13.4); m(d["pemilik"], 143.6, 2.6, 1.6, 11); m(kp["perusahaan"] or d["perusahaan"], 117.5, 2.5); m(kp.get("arsitek"), 90, 2.1); m(kp.get("struktur"), 78, 2.1); m(kp.get("kontraktor"), 57, 2.1); m(l.judul, 33.2, 3.0, 1.55, 14.5)
    s = l.skala if l.skala and l.skala != "-" else "TANPA SKALA"; h = 2.4
    while lebar_teks(besar(s, False), h) > 24.5 and h > 1.3: h -= .1
    T(k + 14, y(18.4), besar(s, False), h, "tengah"); T(k + 37, y(5.8), l.no, 2.1 if len(l.no) < 8 else 1.9, "tengah"); T(k + 8.75, y(5.9), besar(kp["status"], False), 1.6, "tengah"); T(k + 24, y(5.2), l.no[:2], 2.0, "tengah"); yy = Y1 - 7.2
    for i, s in enumerate(catatan_lembar(l, d)):
        for n, q in enumerate(bungkus(f"{i + 1}. {besar(s)}", 1.45, 38.5)): T(k + (1.9 if n == 0 else 3.9), yy, q, 1.45); yy -= 3.4


# ====================================================================== penulis
def tulis_pdf(lembar, file, judul=""):
    from reportlab.pdfgen import canvas
    M = 72 / 25.4; c = canvas.Canvas(file, pageCompression=1); c.setTitle(judul); c.setAuthor(""); F = huruf()
    for l in lembar:
        c.setPageSize((l.ukuran[0] * M, l.ukuran[1] * M)); c.scale(M, M); c.setLineCap(1); c.setLineJoin(1); c.bookmarkPage(l.no); c.addOutlineEntry(f"{l.no} {l.judul}", l.no)
        for q in l.isi:
            j = q["j"]
            if j != "teks":
                c.setLineWidth(q["t"]); c.setStrokeColorRGB(*[v / 255 for v in q["w"]])
                if q["isi"]: c.setFillColorRGB(*[v / 255 for v in q["isi"]])
            if j == "garis":
                c.setDash(*(q["putus"], 0) if q["putus"] else ([], 0)); p = c.beginPath(); p.moveTo(*q["p"][0])
                for a in q["p"][1:]: p.lineTo(*a)
                if q["tutup"]: p.close()
                c.drawPath(p, stroke=1 if q["t"] else 0, fill=1 if q["isi"] else 0)
                if q["putus"]: c.setDash([], 0)
            elif j == "bidang":
                p = c.beginPath()
                if q.get("tembus"): c.saveState(); c.setFillAlpha(q["tembus"])
                for r in [q["luar"]] + q["lubang"]:
                    p.moveTo(*r[0])
                    for a in r[1:]: p.lineTo(*a)
                    p.close()
                c.drawPath(p, stroke=1 if q["t"] else 0, fill=1 if q["isi"] else 0, fillMode=0)
                if q.get("tembus"): c.restoreState()
            elif j == "lingkar": c.circle(*q["p"], q["r"], stroke=1 if q["t"] else 0, fill=1 if q["isi"] else 0)
            else:
                c.setFillColorRGB(*[v / 255 for v in q["w"]]); L = lebar_teks(q["s"], q["h"], q["tebal"]); c.saveState(); c.translate(*q["p"]); c.rotate(q["putar"]); t = c.beginText({"kiri": 0, "tengah": -L / 2, "kanan": -L}[q["rata"]], 0); t.setFont(F[1] if q["tebal"] else F[0], q["h"] * BESAR_HURUF); t.setHorizScale(F[2] * 100); t.textOut(q["s"]); c.drawText(t); c.restoreState()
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
