"""Alat tulis laporan PDF A4: judul, tabel, catatan, dan gambar. Tanpa peramban, hurufnya ditanam di dalam file."""
import html, os, re
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, ListFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from .gambar_ar import _n

TINTA, REDUP, GARIS, ALAS = colors.HexColor("#26323A"), colors.HexColor("#65727B"), colors.HexColor("#DFE4E7"), colors.HexColor("#F3F6F7"); HIJAU, MERAH = "#2B6A4F", "#A63D2F"; LEBAR = A4[0] - 36 * mm
_font = None


def huruf():
    global _font
    if _font is None:
        from reportlab.pdfbase import pdfmetrics; from reportlab.pdfbase.ttfonts import TTFont
        _font = ("Helvetica", "Helvetica-Bold"); w = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts")
        for d, a, b in (("/System/Library/Fonts/Supplemental", "Arial.ttf", "Arial Bold.ttf"), (w, "arial.ttf", "arialbd.ttf"), ("/usr/share/fonts/truetype/liberation", "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"), ("/usr/share/fonts/truetype/dejavu", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf")):
            if os.path.exists(os.path.join(d, a)) and os.path.exists(os.path.join(d, b)):
                try: pdfmetrics.registerFont(TTFont("LAP", os.path.join(d, a))); pdfmetrics.registerFont(TTFont("LAP-B", os.path.join(d, b))); pdfmetrics.registerFontFamily("LAP", normal="LAP", bold="LAP-B", italic="LAP", boldItalic="LAP-B"); _font = ("LAP", "LAP-B"); break
                except Exception: pass
    return _font


def k(s):
    """angka di kalimat memakai koma, satuan dan tanda batas dirapikan"""
    s = re.sub(r"(?<=\d)\.(?=\d{1,2}(?!\d))", ",", str(s)).replace("m3", "m³").replace("m2", "m²").replace("cm3", "cm³")
    return s.replace(">=", "≥").replace("<=", "≤") if huruf()[0] == "LAP" else s
def v(x):
    if isinstance(x, float) and x == int(x) and abs(x) < 1000: return _n(x, 0)
    return _n(x, 2 if abs(x) < 10 else 1 if abs(x) < 1000 else 0) if isinstance(x, (int, float)) else k(x)
def juta(x): return f"Rp{_n(x / 1e6, 1 if x < 2e7 else 0)} juta"
def e(s): return html.escape(str(s))


class Laporan:
    def __init__(self, judul, anak):
        a, b = huruf(); S = lambda n, **q: ParagraphStyle(n, **{**dict(fontName=a, fontSize=9.2, leading=13, textColor=TINTA), **q}); self.judul, self.i = judul, []
        self.g = dict(isi=S("isi"), kecil=S("kecil", fontSize=7.8, leading=10.4), kanan=S("kanan", fontSize=7.8, leading=10.4, alignment=2), kepala=S("kepala", fontSize=7.8, leading=10.4, fontName=b, textColor=REDUP), kepala_kanan=S("kepala_kanan", fontSize=7.8, leading=10.4, fontName=b, textColor=REDUP, alignment=2), redup=S("redup", textColor=REDUP), h1=S("h1", fontName=b, fontSize=19, leading=23), h2=S("h2", fontName=b, fontSize=13, leading=17, spaceBefore=14, spaceAfter=4), h3=S("h3", fontName=b, fontSize=10, leading=13, spaceBefore=8, spaceAfter=2), besar=S("besar", fontName=b, fontSize=12.5, leading=15))
        self.p(e(judul), "h1"); self.p(e(anak), "redup"); self.i.append(Spacer(1, 6))
    def p(self, t, g="isi"): self.i.append(Paragraph(t, self.g[g]))
    def h2(self, t): self.i.append(Paragraph(e(t), self.g["h2"])); self.i[-1].keepWithNext = 1
    def h3(self, t): self.i.append(Paragraph(e(t), self.g["h3"])); self.i[-1].keepWithNext = 1
    def daftar(self, q, nomor=False): self.i.append(ListFlowable([Paragraph(t, self.g["isi"]) for t in q], bulletType="1" if nomor else "bullet", bulletFontName=huruf()[0], bulletFontSize=8, start=None if nomor else "•", leftIndent=14))
    def catatan(self, judul, t):
        w = Table([[[Paragraph(f"<b>{e(judul)}</b>", self.g["isi"]), Paragraph(t, self.g["isi"])]]], [LEBAR]); w.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), ALAS), ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)])); self.i += [Spacer(1, 6), w, Spacer(1, 4)]
    def angka(self, q):
        """baris angka utama: [(nilai, keterangan)]"""
        n = min(4, len(q)); br = [q[i:i + n] for i in range(0, len(q), n)]; br = [r + [("", "")] * (n - len(r)) for r in br]; w = Table([[[Paragraph(e(a), self.g["besar"]), Paragraph(e(b), self.g["kecil"])] for a, b in r] for r in br], [LEBAR / n] * n); w.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), .5, GARIS), ("INNERGRID", (0, 0), (-1, -1), .5, GARIS), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)])); self.i += [Spacer(1, 4), w, Spacer(1, 6)]
    def tabel(self, kepala, isi, lebar, angka=(), tebal=()):
        """lebar = perbandingan tiap kolom; isi boleh memuat tanda <b>"""
        j = sum(lebar); d = [[Paragraph(e(q), self.g["kepala_kanan" if i in angka else "kepala"]) for i, q in enumerate(kepala)]] + [[Paragraph(str(c), self.g["kanan" if i in angka else "kecil"]) for i, c in enumerate(b)] for b in isi]; w = Table(d, [LEBAR * q / j for q in lebar], repeatRows=1)
        w.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), .4, GARIS), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5)] + [("BACKGROUND", (0, i + 1), (-1, i + 1), ALAS) for i in tebal])); self.i += [w, Spacer(1, 4)]
    def hitungan(self, B):
        kel = {}; [kel.setdefault(b["kelompok"], []).append(b) for b in B]
        for n, q in kel.items(): self.h3(k(n)); self.tabel(["Uraian", "Nilai", "Cara hitung", "Batas", ""], [[e(k(b["uraian"])), e(f"{v(b['nilai'])} {k(b['satuan'])}"), e(k(b["cara"])), e(k(b["batas"])), status(b["status"])] for b in q], (30, 20, 36, 15, 9))
    def gambar(self, f, tinggi=None):
        from PIL import Image as I
        with I.open(f) as q: a, b = q.size
        l = LEBAR; t = l * b / a; m = (tinggi or 235) * mm
        if t > m: l, t = l * m / t, m
        self.i += [Spacer(1, 4), Image(f, l, t), Spacer(1, 4)]
    def simpan(self, file):
        f = huruf()[0]
        def kaki(c, d): c.saveState(); c.setFont(f, 7.5); c.setFillColor(REDUP); c.drawString(18 * mm, 10 * mm, self.judul[:100]); c.drawRightString(A4[0] - 18 * mm, 10 * mm, str(d.page)); c.restoreState()
        SimpleDocTemplate(file, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=18 * mm, title=self.judul, author="ksa-ipal").build(self.i, onFirstPage=kaki, onLaterPages=kaki); return file


def status(s): return f"<font color='{HIJAU if s == 'OK' else MERAH}'>{'Aman' if s == 'OK' else '<b>Periksa</b>'}</font>" if s else ""
