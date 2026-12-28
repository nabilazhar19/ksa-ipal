"""Lembar arsitektur: sampul, catatan, tapak, denah, tampak, potongan, dan detail. Susunan lembar tetap, isinya mengikuti model."""
import math
import numpy as np
from shapely.geometry import box, LineString
from shapely.ops import unary_union
from shapely import affinity
from . import pandang as V
from .gambar_det import Detail
from .gambar_tk import nama_dinding
from .tangki import beton
from .kanvas import WARNA_DASAR, LEMBUT, ISI, PUTIH, TINGGI, PIPA, HURUF, besar, bungkus, lebar_teks, peil, pucat

_n = lambda v, k=1: f"{v:,.{k}f}".replace(",", "x").replace(".", ",").replace("x", ".")
Y = lambda t: TINGGI - t      # letak diukur dari tepi atas kertas
cm = lambda v: _n(v / 10, 0 if abs(v / 10 - round(v / 10)) < .05 else 1)
INCI = {21: "1/2", 34: "1", 48: "1½", 60: "2", 89: "3", 114: "4", 165: "6", 216: "8"}
inci = lambda od: f"{INCI[od]} INCI" if od in INCI else f"{od} MM"

# keterangan benda di potongan, tampak, dan detail; fungsi menerima nama benda
SEBUT = [("Pelat injak", lambda m, b: "PELAT INJAK\nBETON {tt} CM"), ("Pelat tutup", lambda m, b: "PELAT TUTUP\nBETON {tt} CM"), ("Sekat gantung", lambda m, b: "SEKAT GANTUNG BETON {ts} CM\nUJUNG BAWAH " + peil(m.M.beton[b]["tambahan"][0][4]) if b in m.M.beton else "SEKAT GANTUNG BETON {ts} CM"), ("Bibir pelat", None), ("Talang pelimpah", lambda m, b: "TALANG BETON 7 CM\nLEBAR DALAM 20 CM"), ("Sekat kontak klorin", lambda m, b: "SEKAT KONTAK KLORIN"),
         ("Kerucut", None), ("Adukan sudut", lambda m, b: "ADUKAN SUDUT\n20X20 CM"), ("Lantai miring", lambda m, b: "BETON ISIAN MIRING 2%"), ("Isian miring", lambda m, b: "BETON ISIAN MIRING\nKE COAKAN POMPA"), ("Balok latei", lambda m, b: "LATEI BETON 15X10 CM"), ("Sekat bata", lambda m, b: "SEKAT BATA MERAH\n15 CM"),
         ("Rangka media", lambda m, b: "RANGKA MEDIA\nGALVANIS"), ("Dudukan blower", lambda m, b: "DUDUKAN BLOWER\nBETON 20 CM"), ("Dudukan filter", lambda m, b: "DUDUKAN FILTER\nBETON 15 CM"), ("Kanopi", lambda m, b: b.upper()), ("Railing", lambda m, b: "RAILING 1,10 M"), ("Tangga luar", lambda m, b: "TANGGA LUAR"), ("Manhole", lambda m, b: "MANHOLE " + "X".join(str(int(q) // 10) for q in b.replace("x", " ").split() if q.isdigit()) + " CM"),
         ("Topi", None), ("Penyangga", None), ("Selang", None), ("Kran", None), ("Tapak", None), ("Media", None), ("Tube", None), ("Rangka tube", None), ("Sekat", lambda m, b: f"{b.upper()}\nBETON {{ts}} CM")]


class Arsitektur(Detail):
    # ---------------------------------------------------------------- umum
    def sampul(self, l):
        p, h = self.p, self.h; l.skala = "-"; l.teks(18.9, Y(25.5), "GAMBAR KERJA", 3.0); l.teks(18.9, Y(37.4), "INSTALASI PENGOLAHAN AIR LIMBAH", 5.6, tebal=True); Q = h["Q"]; l.teks(18.9, Y(47), f"KAPASITAS {_n(Q, 0 if Q == int(Q) else 1)} m³ PER HARI", 4.6, tebal=True)
        y = Y(55.2); s = ", ".join(q for q in (p["pemilik"], p["lokasi"]) if q) or self.judul; y = l.paragraf(18.9, y, s, 140, 2.8, jarak=1.6) + 4.5; l.garis([(18, y - 4.6), (160, y - 4.6)], "potong", WARNA_DASAR, lapis="TEKS"); y -= 10.5
        k = p["kop"]["perusahaan"] or p["perusahaan"]
        if k: l.teks(18.9, y, f"KONSULTAN : {k}", 2.2); y -= 6
        l.teks(18.9, y, f"DITERBITKAN UNTUK {p['kop']['status']}, REVISI {p['revisi']}, {self.tanggal}", 2.2)
        a = V.iso(-38, 26); r = self.lihat(a, None); b = self.batas(r); ke, n = V.pas_bebas(b, (14, Y(262), 206, y - 12)); V.gambar(l, r, ke, .07); l.teks(18.9, Y(272), "DARI SISI TENGGARA, TANPA SKALA", 1.8)
        l.teks(236, Y(17), "DAFTAR GAMBAR", 2.6); T = []; bd = ""; nama = dict(AR="ARSITEKTUR", ST="STRUKTUR", PL="PIPA DAN ALAT", EL="LISTRIK")
        for no, j, sk, _ in self.semua:
            if no[:2] != bd: bd = no[:2]; T.append(nama[bd])
            T.append([no, j.replace("\n", " "), sk])
        t = 1.45; j = len(T) * 3.85
        if j > 250: t = 1.45 * 250 / j
        l.tabel(236, Y(20.5), [("NOMOR", 18, "tengah"), ("JUDUL", 82, "kiri"), ("SKALA", 28, "tengah")], T, t); l.garis_bebas = True

    def catatan(self, l):
        l.skala = "-"; p, h, S, M = self.p, self.h, self.S, self.M; st, tn = p["struktur"], p["tanah"]; R = {q["id"]: q["kode"] for q in self.ruang}; Z = lambda *k: ", ".join(R[i] for i in k if i in R); bawaan = p["susunan"] == "bawaan"; sumber = p["limbah"]["jenis"]; adb = any(beton(s) for s in M.sel)
        G = [[("UMUM", ["GAMBAR INI DIBACA BERSAMA HITUNGAN PROSES, HITUNGAN STRUKTUR, DAN RAB.", "PAKAI ANGKA UKURAN, JANGAN MENGUKUR GAMBAR.", "±0.000 ADALAH MUKA TANAH DI LOKASI IPAL.", "KALAU ADA BEDA ANTARA GAMBAR DAN KEADAAN LAPANGAN, PEKERJAAN DI BAGIAN ITU BERHENTI DULU SAMPAI ADA KEPUTUSAN PERENCANA.", "LETAK PIPA MASUK, PIPA KELUAR, DAN SUMBER LISTRIK DIPASTIKAN DARI DATA TAPAK.", "HITUNGAN PROSES DAN STRUKTUR DIPERIKSA DAN DITANDATANGANI AHLINYA SEBELUM DIBANGUN.", "MUTU AIR KELUAR ADALAH PERKIRAAN, DIPASTIKAN DENGAN UJI LABORATORIUM 4 SAMPAI 8 MINGGU SETELAH BAKTERI DITANAM."] + (["AIR PROSES PABRIK DAN AIR HUJAN TIDAK BOLEH MASUK."] if sumber == "domestik" else [])),
              ("TANAH DAN GALIAN", ([] if tn["ada_sondir"] else ["DATA TANAH MASIH ASUMSI: AIR TANAH SETINGGI PERMUKAAN. SONDIR ATAU BOR WAJIB SEBELUM PELAT DICOR."]) + ([f"TEKANAN KE TANAH SAAT SEMUA BAK PENUH {_n(S['tekanan'], 0)} kPa."] if S and isinstance(S.get("tekanan"), (int, float)) else []) + ["DEWATERING JALAN TERUS SAMPAI SEMUA BAK MENYATU DAN DINDING SELESAI. BAK KOSONG SENDIRIAN BISA TERANGKAT AIR TANAH." if adb else "POMPA AIR GALIAN JALAN TERUS SAMPAI TANGKI TERPASANG, TERISI, DAN DIURUG. TANGKI KOSONG BISA TERANGKAT AIR TANAH.", "TURAP ATAU LERENG GALIAN DITENTUKAN SETELAH ADA HASIL SONDIR.", "URUGAN KEMBALI SIRTU DIPADATKAN TIAP 20 cm." if adb else "URUGAN PASIR TANPA BATU TAJAM, DIPADATKAN TIAP 30 cm."]),
              ("BETON DAN BESI", [f"BETON fc' {st['fc']:g} MPa KEDAP AIR, FAKTOR AIR SEMEN MAKSIMAL 0,45.", f"BESI ULIR BjTS {st['fy']:g}. SELIMUT 50 mm, PELAT TUTUP DAN PELAT INJAK 40 mm.", "LANTAI KERJA 5 cm DI BAWAH SEMUA PELAT DASAR.", *(["WATERSTOP PVC 20 cm DI SEMUA SAMBUNGAN COR. DINDING DICOR SEKALI SETINGGI DINDING.", "SELONGSONG PIPA DIPASANG SEBELUM COR. BETON JADI TIDAK BOLEH DIBOBOK."] if adb else []), "BETON DIRAWAT BASAH MINIMAL 7 HARI.", "TAHU BETON SEMUTU BETON BAK, LUBANG PENGIKAT BEKISTING DITUTUP KEDAP." if adb else "TAHU BETON SEMUTU BETON PELAT."])],
             ([("TANGKI PABRIKAN", ["UKURAN, NOSEL, DAN SYARAT PESANAN ADA DI LEMBAR PESANAN TANGKI.", "PABRIK MENYERAHKAN HITUNGAN KEKUATAN, GAMBAR, DAN HASIL UJI BAHAN SEBELUM TANGKI DIBUAT.", "TANGKI DIISI AIR PENUH 24 JAM DI PABRIK DAN SEKALI LAGI SETELAH TERPASANG, SEBELUM DIURUG.", "TANGKI TIDAK BOLEH DIKURAS SAAT AIR TANAH TINGGI DAN TIDAK BOLEH DILEWATI KENDARAAN."])] if M.tangki else []) + ([("KEDAP AIR DAN PELINDUNG", ["SEMUA MUKA DALAM BAK DILAPIS COATING SEMEN KEDAP AIR 2 LAPIS SAMPAI BIBIR."] + ([f"{Z('GT', 'PS', 'AN')} DITAMBAH EPOXY TAHAN AIR LIMBAH DARI 20 cm DI BAWAH MUKA AIR SAMPAI ATAS.", "TALANG 7 cm WAJIB DILAPIS KEDAP PENUH."] if bawaan else []) + ["SETELAH BETON 28 HARI DAN SEBELUM DILAPIS, BAK DIISI AIR PENUH 3 X 24 JAM. TURUN MAKSIMAL 0,1% ISI PER HARI, DI LUAR PENGUAPAN.", "UJI AIR DILAKUKAN SEBELUM URUGAN KEMBALI, SATU PER SATU LALU SEMUA BAK."])] if adb else [])
             + ([("PASANGAN DAN ADUKAN", [f"SEKAT {Z('GT')} BATA MERAH ADUKAN 1:3, PLESTER KEDAP DUA SISI. TEBAL JADI SEKAT 15 cm.", f"KERUCUT {Z('SD')} ROLAG BATA 11 cm DI ATAS SIRTU-SEMEN PADAT, PLESTER KEDAP DAN ACI LICIN.", f"ADUKAN SUDUT 20X20 cm KELILING LANTAI {Z('PS', 'AN', 'AE')}."])] if bawaan else [])
             + [("BAJA", ["TANGGA, KANOPI, RANGKA MEDIA, KLEM, DAN ANGKUR GALVANIS CELUP PANAS.", "BEKAS LAS DAN POTONGAN DICAT ZINC RICH 2 LAPIS.", "RAILING 1,10 m DI SEMUA TEPI YANG BISA DIINJAK, CAT KUNING."]), ("PIPA", ["PIPA CAIR PVC KELAS AW. PIPA UDARA DI ATAS AIR GALVANIS MEDIUM.", "PIPA TEKAN DIUJI 4 bar SELAMA 1 JAM, PIPA UDARA 0,6 bar DENGAN AIR SABUN.", "PIPA PVC YANG KENA MATAHARI DICAT SESUAI WARNA ISI PIPA."])] + ([("ASUMSI YANG DIPAKAI", [str(q) for q in p["asumsi"]])] if p.get("asumsi") else [])]
        for i, kol in enumerate(G):
            x, y = 17 + i * 118, Y(17.2)
            for j, isi in kol:
                l.teks(x, y, j, 2.6, tebal=True); y -= 6.4
                for n, s in enumerate(isi): l.teks(x, y, f"{n + 1}.", 2.0); y = l.paragraf(x + 6, y, s, 106, 2.0, jarak=2.25) - .9
                y -= 5
        x, y = 253, Y(17.2); l.teks(x, y, "KESELAMATAN", 2.6, tebal=True); y -= 6.4; tutup = Z("PS", "AN")
        for n, s in enumerate(([f"{tutup} RUANG TERBATAS. SEBELUM MASUK: BUKA MANHOLE, TIUP UDARA, UKUR GAS, DAN ADA PENJAGA DI ATAS."] if tutup else ["SEBELUM MASUK BAK: TIUP UDARA, UKUR GAS, DAN ADA PENJAGA DI ATAS."]) + ["BAK TERBUKA HARUS BERPAGAR SEBELUM DIISI AIR.", "KABEL POMPA DICABUT SEBELUM ORANG TURUN KE BAK."]): l.teks(x, y, f"{n + 1}.", 2.0); y = l.paragraf(x + 6, y, s, 104, 2.0, jarak=2.25) - .9
        y -= 5; l.teks(x, y, "SINGKATAN", 2.6, tebal=True); y = l.tabel(x - 1, y - 3, [("", 20, "tengah"), ("", 90, "kiri")], [["MA", "MUKA AIR RENCANA"], ["LT.", "LANTAI JADI"], ["T-", "BAK"], ["P-", "POMPA"], ["B-", "BLOWER"], ["F-", "TABUNG FILTER"], ["D-", "TANGKI LARUTAN"], ["BX-", "BOKS PEMBAGI"], ["V-, CV-, FV-", "BALL VALVE, CHECK VALVE, FOOT VALVE"], ["FQ-, PI-", "METER AIR, PENUNJUK TEKANAN"], ["LS-", "SAKLAR PELAMPUNG"]], 1.75, kepala=False)
        y = l.legenda_bahan(x - 1, y - 7.5, ["beton", "isian", "bata", "sirtu", "adukan", "lk", "tanah", "air"], 52); y -= 4; l.teks(x, y, "DATA RENCANA", 2.6, tebal=True); dl = min(M.sel, key=lambda s: s["dasar"]); X0, X1, Y0, Y1 = M.luar
        D = [["KAPASITAS", f"{_n(h['Q'], 0)} m³ PER HARI"]] + ([["UMPAN BIOFILTER", f"{_n(h['qf'])} m³/jam"]] if h.get("qf") else []) + [["UKURAN LUAR BAK", f"{_n((X1 - X0) / 1000, 2)} X {_n((Y1 - Y0) / 1000, 2)} m"], ["BAK TERDALAM", f"{self.kode(dl)}, ATAS PELAT {peil(dl['dasar'])}"], ["BIBIR TERTINGGI", peil(max(s["atas"] for s in M.sel))]]
        if S: D += [["BETON", f"{_n(sum(S['volume'].values()), 2)} m³"], ["BESI", f"{_n(S['kg'], 0)} kg"]]
        if h.get("kwh"): D.append(["LISTRIK", f"{_n(h['kwh'])} kWh PER HARI"])
        for k in ("BOD", "COD", "TSS"):
            if k in h.get("akhir", {}): D.append([f"{k} MASUK, KELUAR, BATAS", f"{_n(h['awal'][k], 0)}, {_n(h['akhir'][k])}, " + (_n(h["batas"][k], 0) if k in h["batas"] else "-") + " mg/l"])
        l.tabel(x - 1, y - 3, [("", 56, "kiri"), ("", 54, "kiri")], D, 1.75, kepala=False)

    def tapak(self, l):
        M = self.M; X0, X1, Y0, Y1 = M.luar; r = self.lihat("denah", None, buang=("limbah", "filter", "udara", "lumpur", "vent", "akses")); b = self.batas(r); L = self.p["lahan"]; w, t = b[2] - b[0] + 2000, b[3] - b[1] + 2000; ke, n = V.pas((b[0] - 3200, b[1] - 3200, b[2] + 3200, b[3] + 3200), (24, Y(250), 340, Y(62)), 100); l.skala = f"1 : {n}"
        kb = box(b[0] - 1000, b[1] - 1000, b[2] + 1000, b[3] + 1000); q = affinity.affine_transform(kb, [ke.s, 0, 0, ke.s, ke.dx, ke.dy]); x0, y0, x1, y1 = q.bounds; l.kotak_isi(x0, y0, x1, y1, "sedang", (246, 248, 243), (160, 176, 150), putus=[3, 1.4])
        bs = affinity.affine_transform(box(b[0] - 3000, b[1] - 3000, b[2] + 3000, b[3] + 3000), [ke.s, 0, 0, ke.s, ke.dx, ke.dy]).bounds; l.kotak_isi(*bs, "tipis", None, LEMBUT, putus=[7, 1.6, .6, 1.6]); l.teks((bs[0] + bs[2]) / 2, bs[3] - 3.2, "BATAS LAHAN, MENUNGGU DATA PEMILIK" if not L["panjang"] else "BATAS LAHAN, LETAK DIUKUR DI LAPANGAN", "bahan", "tengah")
        l.kotak_isi(*ke(X0 - 600, Y0 - 600), *ke(X1 + 600, Y1 + 600), "tipis", None, LEMBUT, putus=[1.4, .8]); xa, ya = ke(X1 + 600, Y1 + 600); l.teks(xa, ya + 1, "BATAS GALIAN", "kecil", "kanan")
        for k in [q for q in M.benda if q["tag"] == "pad"]:
            if k["nama"].startswith("Tapak"): continue
            P = self.titik(k); a, c = ke(P[:, 0].min(), P[:, 1].min()), ke(P[:, 0].max(), P[:, 1].max()); l.kotak_isi(*a, *c, "sedang", (240, 242, 243)); nm = k["nama"].upper().replace("DUDUKAN ", ""); tegak = c[0] - a[0] < lebar_teks(nm, 1.6) + 1; l.teks((a[0] + c[0]) / 2 + (.7 if tegak else 0), (a[1] + c[1]) / 2 - (0 if tegak else .7), nm, 1.6, "tengah", putar=90 if tegak else 0)
        for k in [q for q in M.benda if q["nama"].startswith("Tangga luar")]: P = self.titik(k); a, c = ke(P[:, 0].min(), P[:, 1].min()), ke(P[:, 0].max(), P[:, 1].max()); l.kotak_isi(*a, *c, "sedang", (246, 247, 248)); l.teks((a[0] + c[0]) / 2, (a[1] + c[1]) / 2 - .7, "TANGGA", 1.6, "tengah")
        l.kotak_isi(*ke(X0, Y0), *ke(X1, Y1), "potong", ISI["beton"])
        for s in self.ruang: l.kotak_isi(*ke(s["x0"], s["y0"]), *ke(s["x1"], s["y1"]), "tipis", (231, 240, 247))
        mx, my = ke((X0 + X1) / 2, (Y0 + Y1) / 2); l.nama_bak(mx, my, [f"IPAL {_n(self.h['Q'], 0)} m³ PER HARI", "LANTAI ±0.000 = MUKA TANAH"])
        for nm, c in (("masuk", "#6B4A2F"), ("keluar", "#2B8C5A")):
            j = next((q for q in M.jar.net if q["tag"] == "limbah" and (q["dari"] == "Luar" if nm == "masuk" else q["ke"] in ("Drainase", "Luar", "Sungai", "Badan air"))), None)
            if j:
                a, c2 = (j["jalur"][0][0], j["jalur"][0][1]) if nm == "masuk" else (j["jalur"][-1][-1], j["jalur"][-1][-2]); d = [a[i] - c2[i] for i in (0, 1)]; u = (0, 1) if abs(d[1]) >= abs(d[0]) else (1, 0); sg = 1 if d[u.index(1)] >= 0 else -1; px, py = ke(a[0], a[1]); far = (px, bs[3] if sg > 0 else bs[1]) if u[1] else (bs[2] if sg > 0 else bs[0], py)
                e = ke(c2[0], c2[1]); w_ = pucat(c); w_ = tuple(int(v * .82) for v in w_); l.garis([far, e], .45, w_, lapis="NOTASI"); m = ((far[0] + e[0]) / 2, (far[1] + e[1]) / 2); (l.panah(*far, *m, w=w_) if nm == "masuk" else l.panah(*e, *m, w=w_)); tx = f"PIPA {nm.upper()} {inci(j['od'])}" + ("" if nm == "masuk" else " KE " + (j["ke"] or "").upper()); kn = far[0] < (bs[0] + bs[2]) / 2; fy = far[1] + (-7 if sg > 0 else 4); l.teks(far[0] + (2 if u[1] else 4), fy if u[1] else far[1] + 1.4, tx, "bahan")
        yk = y1 + 5; l.rantai([x0, ke(X0, 0)[0], ke(X1, 0)[0], x1], yk, "x", [b[0] - 1000, X0, X1, b[2] + 1000]); l.rantai([y0, ke(0, Y0)[1], ke(0, Y1)[1], y1], x0 - 5, "y", [b[1] - 1000, Y0, Y1, b[3] + 1000])
        l.utara(345, Y(26)); l.teks(18, Y(17), "DATA YANG DITUNGGU DARI PEMILIK", 2.1, tebal=True)
        T = ["GAMBAR SITUASI LAHAN DENGAN BATAS DAN BANGUNAN SEKITAR", "PEIL TANAH DAN PATOK ACUAN", "LETAK DAN DASAR PIPA LIMBAH YANG ADA", "LETAK DAN MUKA AIR SALURAN BUANG", "LETAK PANEL LISTRIK DAN TEGANGANNYA", "JALAN MASUK TRUK DAN ALAT BERAT"] + ([] if self.p["tanah"]["ada_sondir"] else ["HASIL SONDIR ATAU BOR DAN MUKA AIR TANAH"]); l.tabel(18, Y(19.6), [("NO", 8, "tengah"), ("DATA", 92, "kiri")], [[i + 1, q] for i, q in enumerate(T)], 1.6)
        l.judul_gambar(18.9, Y(272), "RENCANA TAPAK SEMENTARA", l.skala); l.daftar(112, Y(268), [f"BENTUK DAN ARAH BAK SUDAH TETAP, TITIK DI LAHAN DIPASTIKAN DARI DATA PEMILIK.", f"RUANG KERJA MINIMAL {_n(w / 1000)} X {_n(t / 1000)} m, TERMASUK JALUR SERVIS 1 m DI SEKELILING." + (f" LAHAN YANG ADA {_n(L['panjang'] / (1000 if L['panjang'] > 200 else 1))} X {_n(L['lebar'] / (1000 if L['lebar'] > 200 else 1))} m." if L["panjang"] else ""), "BEBAN DI SEKELILING BAK MAKSIMAL 10 kPa, TRUK TIDAK BOLEH PARKIR MENEMPEL DINDING."], 220)

    # ---------------------------------------------------------------- denah
    def pangkas(self, r):
        """pipa yang menjulur jauh keluar dipotong 350 mm dari benda paling luar"""
        L = self.M.luar; k = [q[0].bounds for q in r["belakang"] + r["potong"] if q[2] in ("dasar", "dinding", "pad", "alat", "akses", "kanopi")] + [(L[0], L[2], L[1], L[3])]; w = box(min(q[0] for q in k) - 500, min(q[1] for q in k) - 350, max(q[2] for q in k) + 500, max(q[3] for q in k) + 350); o = {t: [(g.intersection(w), *q) for g, *q in r[t] if g.intersects(w)] for t in ("potong", "belakang")}; o = {t: [q for q in v if q[0].area > 1] for t, v in o.items()}; return {**r, **o}, self.batas(o)

    def tegak(self, a, v):
        """hasil potongan tanpa benda di belakang yang terhalang tanah"""
        lain = [q[2] for q in self.pot if q[1] == 0 and q[2] < v - 300]; r = self.lihat(a, v, sampai=max(lain) + 40 if lain else None) if a == "timur" else self.lihat(a, v); k = self.kena(a, v); m = unary_union([box(-1e6, -1, 1e6, 1e6)] + [box(self._uv(a, s)[0] - s["t"], s["dasar"] - s["td"], self._uv(a, s)[1] + s["t"], 1e6) for s in k]); o = [(g.intersection(m), *q) for g, *q in r["belakang"]]; return {**r, "belakang": [q for q in o if q[0].area > 60]}

    def titik(self, b): return np.array([q for g in b["bagian"] for f in g["muka"] for q in f], float)

    def muka_dinding(self, ax, v):
        """muka beton yang dilewati garis: ax 0 = garis mendatar di y = v (hasil koordinat x), ax 1 = garis tegak di x = v"""
        a, c = ("x0", "x1") if ax == 0 else ("y0", "y1"), ("y0", "y1") if ax == 0 else ("x0", "x1"); L = self.M.luar; o = {round(L[2 * ax]), round(L[2 * ax + 1])}
        for s in self.M.sel:
            if s[c[0]] - 1 <= v <= s[c[1]] + 1: o |= {round(s[a[0]]), round(s[a[1]])}
        for q in self.M.beton.values():
            if q["kelas"] == "sekat":
                k = q["tambahan"][0]; j = 1 - ax
                if k[2 * j] - 1 <= v <= k[2 * j + 1] + 1 and k[2 * ax + 1] - k[2 * ax] < 400: o |= {round(k[2 * ax]), round(k[2 * ax + 1])}
        return sorted(o)

    def ukur_denah(self, l, ke, b, bawah=True, rinci=True, naik=8.0, kiri=8.0):
        xs = [v for _, v in self.g["x"]]; ys = [v for _, v in self.g["y"]]; X0, X1, Y0, Y1 = self.M.luar; yt = ke(0, max(b[3], Y1))[1] + naik; xl = min(ke(b[0], 0)[0], ke(X0, 0)[0]) - kiri; tg = sorted({round((s["y0"] + s["y1"]) / 2) for s in self.M.sel}); fx = lambda q: [ke(v, 0)[0] for v in q]; fy = lambda q: [ke(0, v)[1] for v in q]
        if rinci: f = self.muka_dinding(0, tg[-1]); l.rantai(fx(f), yt, "x", f); yt += 6.5; tx = sorted({round((s["x0"] + s["x1"]) / 2) for s in self.M.sel}); f = self.muka_dinding(1, tx[0]); l.rantai(fy(f), xl, "y", f); xl -= 6.5
        l.rantai(fx(xs), yt, "x", xs); l.rantai(fy(ys), xl, "y", ys)
        if rinci: yt += 6.5; xl -= 6.5; l.rantai(fx([X0, X1]), yt, "x", [X0, X1]); l.rantai(fy([Y0, Y1]), xl, "y", [Y0, Y1])
        ya, xa = yt + 8.4, xl - 10.4; xa = max(xa, 15.4)
        for n, v in self.g["x"]: x = ke(v, 0)[0]; l.garis_as(x, ke(0, Y0 - 150)[1], x, ya - 4.5); l.sumbu(x, ya, n)
        for n, v in self.g["y"]: y = ke(0, v)[1]; l.garis_as(xa + 4.5, y, ke(X1 + 250, 0)[0], y); l.sumbu(xa, y, n)
        if bawah: f = self.muka_dinding(0, tg[0]); yb = ke(0, b[1])[1] - 8; l.rantai(fx(f), yb, "x", f, -2.5); return yb
        return ke(0, b[1])[1]

    def tanda_potong(self, l, ke, b, yb, xr):
        for q, ax, v in self.pot:
            no = self.no_pot[q]
            if ax == 1:
                y = ke(0, v)[1]; l.kepala_potong(xr, y, q, no, "atas"); x = ke(min(b[0], self.M.luar[0]), 0)[0] - 2.5
                l.garis([(x - 4, y), (x, y)], "potong", WARNA_DASAR, lapis="GARIS POTONG"); l.teks(x - 4, y + .8, q, 1.6, lapis="GARIS POTONG")
            else:
                x = ke(v, 0)[0]; l.kepala_potong(x, yb - 9.5, q, no, "kiri"); y = ke(0, max(b[3], self.M.luar[3]))[1] + 2.5; l.garis([(x, y), (x, y + 4)], "potong", WARNA_DASAR, lapis="GARIS POTONG"); l.teks(x - 1.2, y + 1.3, q, 1.6, "kanan", lapis="GARIS POTONG")

    def taruh_tag(self, l, isi, batas):
        """kode alat: di tengah alat kalau muat, kalau tidak ditarik ke tempat kosong terdekat. isi: [(kotak kertas x0,y0,x1,y1, teks, boleh_di_dalam)]"""
        ambil = [k.buffer(.4) for k, _ in l.kotak]; garis = [g for g, _ in l.penunjuk]
        for (x0, y0, x1, y1), s, dalam in isi:
            w = lebar_teks(besar(s, l.satuan), 1.6) + 1.6; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; pilih = None; K = lambda x, y: box(x - w / 2 - .3, y - 1.9, x + w / 2 + .3, y + 1.9)
            if dalam and x1 - x0 > w * .8 and y1 - y0 > 3 and not any(K(cx, cy).intersects(q) for q in ambil): l.tag(cx, cy, s); ambil.append(K(cx, cy)); continue
            for r in (7, 9, 11, 13, 16, 19, 23, 28, 34):
                for a in (90, 60, 120, 30, 150, 0, 180, -30, 210, -60, 240, -90):
                    x, y = cx + (r + w * .35) * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)); k = K(x, y); g = LineString([(cx, cy), (x, y)])
                    if x - w / 2 < batas[0] or x + w / 2 > batas[2] or y - 2 < batas[1] or y + 2 > batas[3] or any(k.intersects(q) for q in ambil) or any(g.intersects(q) for q in ambil) or any(k.intersects(q) or g.crosses(q) for q in garis): continue
                    pilih = (x, y, k, g); break
                if pilih: break
            if pilih: x, y, k, g = pilih; l.tarik(cx, cy, x, y, s); ambil.append(k); garis.append(g)

    def alat_kertas(self, ke, uv, saring=lambda q: True):
        """letak tiap alat di kertas: [(kotak, kode, boleh di dalam)]; alat A/B jadi dua tanda"""
        o = []
        for a in self.M.alat:
            for b in self.M.benda:
                if b["tag"] not in ("alat", "limbah", "filter") or not b["nama"].startswith(a["kode"] + " "): continue
                n = len(b["bagian"]); G = [b["bagian"]]; kd = [a["kode"]]
                if a["kode"].endswith("A/B") and n % 2 == 0: G = [b["bagian"][:n // 2], b["bagian"][n // 2:]]; kd = [a["kode"][:-2], a["kode"][:-3] + "B"]
                for g, k in zip(G, kd):
                    P = np.array([q for w in g for f in w["muka"] for q in f], float)
                    if not saring(P): continue
                    q = np.array([ke(*uv(v)) for v in P]); o.append(((*q.min(0), *q.max(0)), k, True))
        return o

    def denah(self, l, z, judul, bahan=("beton",)):
        M = self.M; kw = dict(buang=("akses", "kanopi")) if z is not None else dict(buang=("kanopi",)); r = self.lihat("denah", z, **kw); b = self.batas(r); X0, X1, Y0, Y1 = M.luar; r, b = self.pangkas(r)
        ke, n = V.pas((min(b[0], X0), b[1], max(b[2], X1), b[3]), (54, Y(224), 281, Y(80)), self.nmin); l.skala = f"1 : {n}"; air = [g for g, _ in V.irisan(M, "denah", z, "air")] if z is not None else []; V.gambar(l, r, ke, air=air); yb = self.ukur_denah(l, ke, b, naik=18 if any(q[1] == 0 for q in self.pot) else 8); xr = max(ke(b[2], 0)[0] + 13, ke(X1, 0)[0] + 18); xr = min(xr, 290)
        for k in [q for q in M.benda if q["tag"] == "kanopi"]: P = self.titik(k); l.kotak_isi(*ke(P[:, 0].min(), P[:, 1].min()), *ke(P[:, 0].max(), P[:, 1].max()), "sedang", None, putus=[1.6, .9]) if z is None else None
        for s in self.ruang:
            tertutup = z is None and s["id"] == "PS"
            if tertutup: continue
            w = (s["x1"] - s["x0"]) * ke.s; t = [s["kode"]] + ([peil(s["atas"])] if z is None else [*bungkus(s["nama"].split(",")[0], 1.6, max(w - 2, 8)), f"MA {peil(s['air'])}"] if z > (s["air"] or 0) - 1 or (s["air"] is not None and z > s["dasar"] + 1200) else [*bungkus(s["nama"].split(",")[0], 1.6, max(w - 2, 8)), f"LT. {peil(s['dasar'])}"])
            if (s["air"] is None) and z is not None: t = t[:-1] + [f"LT. {peil(s['dasar'])}"]
            if w < 14 and len(t) > 2: t = [t[0], t[-1]]
            x, y = self.tempat_nama(r, ke, s, 1.8, t); l.nama_bak(x, y, t, 1.8)
        q = [k for k in self.alat_kertas(ke, lambda v: (v[0], v[1]), lambda P: z is None or P[:, 2].min() < z) if z is None or not k[1].startswith("BX")]
        if z is None: q = [k for k in q if k[1] != "P-101"]
        for kd, nm in self.kode_pipa.items():
            P = self.ujung_pipa(nm, z)
            if P is not None: x, y = ke(P[0], P[1]); q.append(((x - .5, y - .5, x + .5, y + .5), kd, False))
        for k in M.benda:
            if z is None and k["nama"].startswith("Manhole"): P = self.titik(k); a, c = ke(P[:, 0].min(), P[:, 1].min()), ke(P[:, 0].max(), P[:, 1].max()); u = [str(int(v) // 10) for v in k["nama"].replace("x", " ").split() if v.isdigit()]; q.append(((*a, *c), "MANHOLE " + "X".join(u), True))
            if z is None and k["nama"].startswith("Tangga luar"): P = self.titik(k); q.append(((*ke(P[:, 0].min(), P[:, 1].min()), *ke(P[:, 0].max(), P[:, 1].max())), "TANGGA LUAR", True))
            if z is None and k["nama"].startswith("Pelat injak"): P = self.titik(k); q.append(((*ke(P[:, 0].min(), P[:, 1].min()), *ke(P[:, 0].max(), P[:, 1].max())), "PELAT INJAK", True))
            if z is not None and k["nama"].startswith("Pipa baris"): pass
        j = next((k for k in M.jar.net if k["dari"] == "Luar"), None)
        if j: a = j["jalur"][0][0]; x, y = ke(a[0], a[1]); d = [j["jalur"][0][1][i] - a[i] for i in (0, 1)]; L = math.hypot(*d) or 1; x, y = x + d[0] / L * 5, y + d[1] / L * 5; q.append(((x - .4, y - .4, x + .4, y + .4), f"PIPA MASUK {inci(j['od'])}", False))
        if z is not None and z < 0 and self.h.get("diffuser"):
            P = [k["o"] for k in M.pasang if k["definisi"].startswith("Diffuser")]
            if P: x, y = ke(*max(P, key=lambda v: v[0] + v[1])[:2]); q.append(((x - .5, y - .5, x + .5, y + .5), f"{len(P)} DIFFUSER 9 INCI", False))
        self.taruh_tag(l, sorted(q, key=lambda k: not k[2]), (50, yb + 2, 292, ke(0, b[3])[1] + 1)); self.tanda_potong(l, ke, b, yb, xr)
        j = next((k for k in M.jar.net if k["ke"] in ("Drainase", "Badan air", "Sungai", "Luar")), None)
        if j: a = j["jalur"][-1][-1]; x, y = ke(a[0], a[1]); di = X0 < a[0] < X1; y = min(max(y, yb + 3.5), Y(80)) if not di else y; l.teks(x + (0 if di else -2.6), y + (3.6 if di and a[1] > Y1 else -4.6 if di else -.6), "KE " + ("DRAINASE" if j["ke"] == "Luar" else j["ke"].upper()), 1.6, "tengah" if di else "kanan", latar=True)
        l.utara(345, Y(24)); y = Y(45.2); K = [("", 15, "tengah"), ("", 53, "kiri")]; kecil = 1.75 if len(self.ruang) + len(self.daftar_alat_nama) < 26 else 1.75 * 25 / (len(self.ruang) + len(self.daftar_alat_nama)); y = l.tabel_judul(298, y, "NOTASI BAK", K, [[s["kode"], s["nama"]] for s in self.ruang], t=kecil) - 7.5; y = l.tabel_judul(298, y, "NOTASI ALAT", K, self.daftar_alat_nama, t=kecil) - 7.5; y = l.legenda_pipa(298, y, 68, self.warna_ada) - 3; l.legenda_bahan(298, y, list(bahan))
        if z is None: l.teks(156, Y(262), "GARIS PUTUS-PUTUS = TEPI KANOPI", 1.7) if any(b["nama"].startswith("Kanopi") for b in M.benda) else None; l.teks(156, Y(266), "PEIL DI TIAP BAK = BIBIR ATAS BAK", 1.7)
        l.judul_gambar(18.9, Y(268), judul, f"1 : {n}")

    def tempat_nama(self, r, ke, s, h, baris):
        """titik paling lapang di dalam bak untuk nama bak"""
        w = max(lebar_teks(besar(q), h, True) for q in baris) + 1.6; t = len(baris) * h * 1.6 + 1; x0, y0 = ke(s["x0"], s["y0"]); x1, y1 = ke(s["x1"], s["y1"]); ram = [affinity.affine_transform(g, [ke.s, 0, 0, ke.s, ke.dx, ke.dy]) for g, bh, tg, nm in r["belakang"] + r["potong"] if tg not in ("dasar", "dinding", "isi", "media", "settler", "air") and nm[:5] != "Pelat"]; ram = [g for g in ram if g.intersects(box(x0, y0, x1, y1))]; best = None
        for i in range(9):
            for j in range(9):
                x, y = x0 + (x1 - x0) * (i + 1) / 10, y0 + (y1 - y0) * (j + 1) / 10
                if x - w / 2 < x0 + .3 or x + w / 2 > x1 - .3 or y - t / 2 < y0 + .3 or y + t / 2 > y1 - .3: continue
                k = box(x - w / 2, y - t / 2, x + w / 2, y + t / 2); c = sum(k.intersection(g).area for g in ram) + .015 * math.dist((x, y), ((x0 + x1) / 2, (y0 + y1) / 2)) ** 2
                if best is None or c < best[0]: best = (c, x, y)
        return (best[1], best[2]) if best else ((x0 + x1) / 2, (y0 + y1) / 2)

    # ---------------------------------------------------------------- tampak
    def peil_umum(self, arah=None, c=None):
        """{elevasi: nama} untuk garis peil"""
        M = self.M; ss = self.M.sel if c is None else self.kena(arah, c); o = {0: "MUKA TANAH"}; at = {}; 
        for s in ss: at.setdefault(s["atas"], []).extend(self.kode_sel(s))
        for v, k in at.items(): k = list(dict.fromkeys(k)); o[v] = "BIBIR BAK UTAMA" if v == max(s["atas"] for s in M.sel) and (len(k) > 2 or len(at) > 1) and v > 0 else "BIBIR " + (", ".join(k) if len(k) < 4 else "BAK")
        if c is not None:
            bw = {}
            for s in ss: bw.setdefault(s["dasar"], []).extend(self.kode_sel(s))
            for v, k in bw.items(): k = list(dict.fromkeys(k)); o[v] = "LANTAI " + (", ".join(k) if len(k) < 3 else "BAK")
            d = min(ss, key=lambda s: s["dasar"]); o[d["dasar"] - d["td"]] = "DASAR PELAT"
        rl = [self.titik(b)[:, 2].max() for b in M.benda if b["nama"].startswith("Railing")]; vt = [self.titik(b)[:, 2].max() for b in M.benda if b["nama"].startswith("Topi ventilasi")]
        if rl: o[round(max(s["atas"] for s in M.sel) + 1100)] = "ATAS RAILING"
        if vt: o[round(max(vt))] = "UJUNG VENTILASI"
        return o

    def terlihat(self, r, daftar):
        """buang peil railing dan ventilasi yang tidak kelihatan di gambar ini"""
        t = {j: max([g.bounds[3] for g, bh, tg, nm in r["belakang"] + r["potong"] if tg == k] or [-1e9]) for j, k in (("ATAS RAILING", "akses"), ("UJUNG VENTILASI", "vent"))}; return {z: n for z, n in daftar.items() if n not in t or t[n] > z - 60}

    def pasang_peil(self, l, ke, x, daftar):
        q = sorted(daftar.items(), reverse=True); y = [ke(0, v)[1] for v, _ in q]; t = list(y)
        for _ in range(200):
            u = False
            for i in range(len(t) - 1):
                d = t[i + 1] + 6.6 - t[i]
                if d > .001: t[i] += d / 2; t[i + 1] -= d / 2; u = True
            if not u: break
        for (v, n), a, c in zip(q, y, t): l.level(x, x + 5, a, v, n, 0 if abs(c - a) < .02 else c - a)

    def as_bawah(self, l, ke, arah, y, f=None, lagi=0):
        """rantai as dan lingkaran as di bawah gambar tegak"""
        i = 0 if arah in ("selatan", "utara") else 1; u = V.ARAH[arah][0][i]; g = sorted([(n, v * u) for n, v in self.g["xy"[i]]], key=lambda q: q[1])
        if f: g = [q for q in g if f[0] - 300 <= q[1] <= f[-1] + 300]
        if len(g) > 1: l.rantai([ke(v, 0)[0] for _, v in g], y, "x", [v for _, v in g])
        for n, v in g: x = ke(v, 0)[0]; l.garis_as(x, y + 4, x, y - 7.5 - lagi); l.sumbu(x, y - 12 - lagi, n)

    def tanah_tampak(self, l, ke, x0, x1, putus=()):
        y = ke(0, 0)[1]; g = box(x0, y - 4.5, x1, y); l.bidang(g, ISI["tanah"], 0, lapis="HATCH"); l.arsir(g, "tanah"); l.garis([(x0, y), (x1, y)], "tanah", (178, 160, 132), lapis="GARIS POTONG")

    def tampak(self, l, arah):
        M = self.M; zt = max(self.titik(b)[:, 2].max() for b in M.benda if b["tag"] not in ("tanah", "label", "air")); X0, X1, Y0, Y1 = M.luar; big = [-1e6, 1e6, -1e6, 1e6, 0, 1e6]; n = 0; R = []
        for a in arah: r = self.lihat(a, None, kotak=big); b = self.batas(r); R.append((a, r, b)); n = max(n, V.pas((b[0], 0, b[2], b[3]), (66, 0, 306, 78), self.nmin)[1])
        l.skala = f"1 : {n}"; semua = self.peil_umum()
        for i, (a, r, b) in enumerate(R):
            oy = Y(100 if i == 0 else 232); s = 1 / n; cx = 190; ke = V.Ke(s, cx - s * (b[0] + b[2]) / 2, oy); x0, x1 = ke(b[0], 0)[0], ke(b[2], 0)[0]; V.gambar(l, r, ke); self.tanah_tampak(l, ke, x0 - 9, x1 + 9); u = np.array(V.ARAH[a][0], float); self.as_bawah(l, ke, a, oy - 13)
            lv = {v: k for v, k in semua.items() if v <= b[3] + 60}; self.pasang_peil(l, ke, max(x1 + 14, 300), lv)
            besar_ = max((V._poli(g) for g, bh, tg, nm in r["belakang"] if tg == "dinding"), key=lambda q: sum(p.area for p in q), default=None)
            if besar_: self.nama_bidang(l, r, ke, max(besar_, key=lambda p: p.area), [f"DINDING BETON {cm(M.sel[0]['t'])} CM"])
            tp = self.alat_tampak(r); T = []
            for bx, kd in tp: q = (*ke(bx[0], bx[1]), *ke(bx[2], bx[3])); T.append((q, kd, True))
            atas = self.sebutan(r, ke, ("Kanopi", "Railing", "Tangga luar"), tampak=True); self.taruh_tag(l, T, (24, oy - 9, 340, oy + 78)); l.label_siku([(x, y, s_) for x, y, s_ in atas], ke(0, min(b[3], max(M.sel, key=lambda q: q["atas"])["atas"] + 1300))[1] + 4, batas=(24, 306))
            l.judul_gambar(18.9, Y(133 if i == 0 else 265), f"TAMPAK {a}", f"1 : {n}")

    def nama_bidang(self, l, r, ke, g, baris, h=1.9):
        """teks berlatar putih di bagian paling lapang sebuah bidang"""
        from shapely.ops import polylabel
        g = affinity.affine_transform(g, [ke.s, 0, 0, ke.s, ke.dx, ke.dy]); w = max(lebar_teks(besar(q), h * 1.1, True) for q in baris) + 2; t = len(baris) * h * 1.6 + 1; g2 = affinity.scale(g, 1, w / t, origin=(0, 0))
        try: q = polylabel(g2 if g2.is_valid else g2.buffer(0), .5); q = affinity.scale(q, 1, t / w, origin=(0, 0))
        except Exception: q = g.representative_point()
        l.nama_bak(q.x, q.y, baris, h)

    def alat_tampak(self, r):
        """bagian alat yang kelihatan di hasil pandangan: [(kotak dunia, kode)]"""
        o = []
        for a in self.M.alat:
            G = [g for g, bh, tg, nm in r["belakang"] + r["potong"] if nm.startswith(a["kode"] + " ")]
            if not G: continue
            u = unary_union(G)
            if u.area < 9000: continue
            bg = V._poli(u.buffer(25).buffer(-25)); bg = [q for q in bg if q.area > .3 * max(w.area for w in bg)]; bg.sort(key=lambda q: q.bounds[0]); dua = a["kode"].endswith("A/B")
            if dua and len(bg) == 2: o += [(q.bounds, a["kode"][:-3] + k) for q, k in zip(bg, "AB")]
            else: o.append((max(bg, key=lambda q: q.area).bounds, a["kode"]))
        return o

    def sebutan(self, r, ke, awal=None, tampak=False, tanpa=()):
        """keterangan benda yang kelihatan: [(x, y, teks)] di kertas"""
        st = self.p["struktur"]; o = {}; ganti = lambda s: s.format(tt=cm(st["t_tutup"]), ts=cm(st["t_sekat"]))
        for lapis, D in (("potong", r["potong"]), ("belakang", r["belakang"])):
            for g, bh, tg, nm in D:
                if awal and not nm.startswith(awal) or any(nm.startswith(t) for t in tanpa): continue
                f = next((q for q in SEBUT if nm.startswith(q[0])), None)
                if f is None or f[1] is None: continue
                if lapis == "belakang" and not tampak and tg not in ("kanopi", "akses", "pad") and not nm.startswith(("Sekat kontak",)): continue
                s = ganti(f[1](self, nm)); q = max(V._poli(g), key=lambda q: q.area); v = q.area * (100 if lapis == "potong" else 1)
                if s not in o or v > o[s][0]: o[s] = (v, q)
        T = lambda s, q: (q.centroid.x, q.bounds[1] + (.13 if "KLORIN" in s else .3) * (q.bounds[3] - q.bounds[1])) if s.startswith("SEKAT") else q.representative_point().coords[0]; return [(*ke(*T(s, q)), s) for s, (v, q) in o.items()]

    # ---------------------------------------------------------------- potongan
    def ruang_di(self, arah, c):
        """ruang yang terpotong, sebagai [(ruang, u0, u1)] di pandangan"""
        i = 1 if arah in ("selatan", "utara") else 0; a, k = ("y0", "y1") if i else ("x0", "x1"), ("x0", "x1") if i else ("y0", "y1"); u = V.ARAH[arah][0][1 - i]; o = []
        for s in self.ruang:
            if s[a[0]] < c < s[a[1]]: q = sorted((s[k[0]] * u, s[k[1]] * u)); o.append((s, *q))
        return sorted(o, key=lambda q: q[1])

    def isi_bak(self, l, r, ke, arah, c, kecil=False, ma=True, sempit=False):
        """nama bak, muka air, media, dan tube settler di potongan"""
        M = self.M; cut = r["potong"]; md = {}
        for g, bh, tg, nm in cut + r["belakang"]:
            if tg == "media" and nm.startswith("Media") or nm.startswith("Tube settler"): md.setdefault(nm, []).append(g)
        for s, u0, u1 in self.ruang_di(arah, c):
            sk = sorted({round(q * V.ARAH[arah][0][0 if arah in ("selatan", "utara") else 1]) for b in M.beton.values() if b["kelas"] == "sekat" for q in b["tambahan"][0][(0 if arah in ("selatan", "utara") else 2):(2 if arah in ("selatan", "utara") else 4)] if b["tambahan"][0][5] > (s["air"] or 0) and b["tambahan"][0][(2 if arah in ("selatan", "utara") else 0)] <= c <= b["tambahan"][0][(3 if arah in ("selatan", "utara") else 1)]}); t = [u0] + [q for q in sk if u0 < q < u1] + [u1]; rg = [(t[i], t[i + 1]) for i in range(0, len(t) - 1, 2)] or [(u0, u1)]; a, b = max(rg, key=lambda q: q[1] - q[0]); w = (b - a) * ke.s; za = s["air"] if s["air"] is not None else s["atas"]; m = [unary_union(g).intersection(box(u0, -1e5, u1, 1e5)) for n, g in md.items()]; m = [q for q in m if q.area > 1e4]; zb = max([q.bounds[3] for q in m] + [s["dasar"] + 200])
            nm = s["nama"].split(",")[0]; satu = lebar_teks(f"{s['kode']} {nm}", 1.98, True) < w * .75; t = [f"{s['kode']} {nm}"] if satu else [s["kode"], *bungkus(nm, 1.6, max(w - 3, 6))] if w > 15 else [s["kode"]]; lap = (za - zb) * ke.s; y = ke(0, (za + zb) / 2 - 120)[1]
            if lap < len(t) * 3.2 + 4: y = ke(0, (min([q.bounds[1] for q in m] + [za]) + s["dasar"]) / 2)[1] if m else ke(0, (za + s["dasar"]) / 2)[1]
            elif lap > 40: y = ke(0, za)[1] - 20
            if s["id"] == "GT": y = ke(0, s["dasar"] + 230)[1]
            l.nama_bak(ke((a + b) / 2, 0)[0], y, t, 1.8)
            if ma and s["air"] is not None: x = ke(a, 0)[0]; x += 3 if w > 26 else 2.2; l.muka_air(x, ke(0, s["air"])[1], s["air"], w > 14)
        for n, g in md.items():
            u = unary_union([q.buffer(3) for q in g])
            for q in V._poli(u):
                if q.area * ke.s ** 2 < 60: continue
                x0, y0, x1, y1 = q.bounds; w = (x1 - x0) * ke.s; T = ["TUBE SETTLER 60°"] if n.startswith("Tube") else ["SARANG TAWON 2 LAPIS, 100X60X60"]
                if lebar_teks(T[0], 1.98, True) > w - 2: T = ["TUBE", "SETTLER 60°"] if n.startswith("Tube") else ["SARANG TAWON 2 LAPIS"]
                if max(lebar_teks(v, 1.98, True) for v in T) > w - 1: T = ["SARANG", "TAWON"] if not n.startswith("Tube") else ["TUBE"]
                x, y = ke((x0 + x1) / 2, (y0 + y1) / 2)
                for i, v in enumerate(T): l.teks(x, y + ((len(T) - 1) / 2 - i) * 3.2 - .85, v, 1.98, "tengah", True, latar=True)

    def tanah(self, l, ke, arah, c, x0, x1, y0, y1=1e4, penuh=False):
        """tanah di kiri, kanan, dan bawah bak yang terpotong"""
        g = box((x0 - ke.dx) / ke.s, (y0 - ke.dy) / ke.s, (x1 - ke.dx) / ke.s, 0); i = 1 if arah in ("selatan", "utara") else 0; k = ("y0", "y1") if i else ("x0", "x1"); kt = [box(self._uv(arah, s)[0] - s["t"], s["dasar"] - s["td"] - 50, self._uv(arah, s)[1] + s["t"], 1e5) for s in self.M.sel if s[k[0]] - s["t"] <= c <= s[k[1]] + s["t"]]
        P = [self.titik(b) for b in self.M.benda if b["tag"] == "pad"]; u = np.array(V.ARAH[arah][0], float)
        for q in P:
            if q[:, i].min() < c < q[:, i].max(): w = q @ u; kt.append(box(w.min(), q[:, 2].min(), w.max(), 1e5))
        g = g.difference(unary_union(kt)).intersection(box(-1e6, -1e6, 1e6, (y1 - ke.dy) / ke.s)); A = lambda q: affinity.affine_transform(q, [ke.s, 0, 0, ke.s, ke.dx, ke.dy]); l.bidang(A(g), ISI["tanah"], 0, lapis="HATCH"); at = box(-1e6, -1e6 if penuh else -4.5 / ke.s, 1e6, 0); l.arsir(A(g.intersection(at)), "tanah")
        for q in V._poli(g):
            for a, b in zip(q.exterior.coords, q.exterior.coords[1:]):
                if abs(a[1]) < 1 and abs(b[1]) < 1: l.garis([ke(*a), ke(*b)], "tanah", (178, 160, 132), lapis="GARIS POTONG")

    def label_struktur(self, ke, arah, c):
        """keterangan dinding, pelat dasar, dan lantai kerja di ujung kiri dan kanan"""
        q = self.kena(arah, c); q = sorted([(s, *self._uv(arah, s)) for s in q], key=lambda v: v[1]); o = []
        if not q: return o
        for (s, a, b), sg in ((q[0], -1), (q[-1], 1)):
            u = a - s["t"] / 2 if sg < 0 else b + s["t"] / 2; z = -500 if s["dasar"] < -900 else (s["dasar"] + s["atas"]) / 2; v = a + 300 if sg < 0 else b - 300; o += [(*ke(u, z), nama_dinding(s), sg), (*ke(v, s["dasar"] - s["td"] / 2), f"PELAT DASAR BETON\n{cm(s['td'])} CM", sg), (*ke(v, s["dasar"] - s["td"] - 25), "LANTAI KERJA 5 CM", sg)]
        return o

    def potongan(self, l, daftar):
        (self.potongan_satu if len(daftar) == 1 else self.potongan_dua)(l, daftar)

    def ukur_tegak(self, l, ke, arah, c, xs, sisi):
        """dua rantai tegak: rinci dan pokok, untuk bak paling kiri atau kanan"""
        q = sorted([(s, *self._uv(arah, s)) for s in self.kena(arah, c)], key=lambda v: v[1])
        if not q: return
        s = q[0][0] if sisi < 0 else q[-1][0]; f = [s["dasar"] - s["td"], s["dasar"], s["atas"]]; sk = [b["tambahan"][0] for b in self.M.beton.values() if b["kelas"] == "sekat" and s["x0"] < sum(b["tambahan"][0][:2]) / 2 < s["x1"] and s["y0"] < sum(b["tambahan"][0][2:4]) / 2 < s["y1"] and b["tambahan"][0][4] > s["dasar"] + 100]
        if sisi > 0 and sk: f.append(sk[0][4])
        f = sorted(set(f)); g = sorted({s["dasar"] - s["td"], 0, s["atas"]}); bt = 2.5 if sisi < 0 else -2.5
        for x, v in zip(xs, (f, g)): l.rantai([ke(0, w)[1] for w in v], x, "y", v, bt)

    def bagi_label(self, isi, x0, x1, tepi):
        """keterangan di dekat tepi gambar ke kolom samping, sisanya ke atas atau bawah"""
        ki = [q for q in isi if q[0] < x0 + tepi]; ka = [q for q in isi if q[0] > x1 - tepi]; return ki, ka, [q for q in isi if q not in ki and q not in ka]

    def potongan_satu(self, l, daftar):
        nm, ax, v = daftar[0]; M = self.M; a = "selatan" if ax == 1 else "timur"; r = self.tegak(a, v); b = self.batas(r); ss = self.kena(a, v); zb = min([s["dasar"] - s["td"] for s in ss] or [0]) - 150; X = sorted([self._uv(a, s) for s in ss]); u0, u1 = X[0][0] - ss[0]["t"], X[-1][1] + ss[0]["t"]
        ke, n = V.pas((min(b[0], u0) - 300, zb, max(b[2], u1) + 300, b[3]), (72, Y(174), 312, Y(26)), self.nmin); l.skala = f"1 : {n}"; tb = ke(0, b[3])[1]; ke = V.Ke(ke.s, ke.dx, ke.dy + min(Y(33) - tb, 10) if tb < Y(33) else ke.dy); xl, xr = ke(b[0], 0)[0], ke(b[2], 0)[0]; yb = ke(0, zb)[1]; e0, e1 = ke(u0, 0)[0], ke(u1, 0)[0]
        self.tanah(l, ke, a, v, min(xl, e0 - 16), max(xr, e1 + 10), yb); V.gambar(l, r, ke, air=[g for g, _ in V.irisan(M, a, v, "air")]); self.isi_bak(l, r, ke, a, v)
        lb = [q[:3] for q in self.label_struktur(ke, a, v)]; lb = lb[:3] + [q for q in lb[3:]]; sb = self.sebutan(r, ke, tanpa=("Railing", "Tangga")); kl = self.ruang_di(a, v)[0]; t0 = kl[2] * ke.s + ke.dx - e0; ki, ka, tg = self.bagi_label(sb, e0, e1, 6); ki += [q for q in tg if q[0] < e0 + t0 and t0 < 34]; tg = [q for q in tg if q not in ki]; ka += [q for q in tg if q[0] > e1]; tg = [q for q in tg if q[0] <= e1]
        kr = [q for q in r["potong"] if q[3].startswith("Kerucut")]
        if kr: tg += self.label_kerucut(kr, ke)
        for g, bh, tag_, nm_ in r["belakang"]:
            pass
        for bx, kd in self.alat_tampak(r):
            nama = next((q[1] for q in self.daftar_alat_nama if q[0].split("/")[0].rstrip("AB") == kd.split("/")[0].rstrip("AB")), ""); x, y = ke((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2)
            if x > e1 - 2: ka.append((x, y, f"{kd} {nama.split(',')[0]}"))
            elif x < e0 + 2: ki.append((x, y, f"{kd} {nama.split(',')[0]}"))
            else: tg.append((x, y, kd))
        P = [k["o"] for k in M.pasang if k["definisi"].startswith("Diffuser")]; i = 1 if ax == 1 else 0
        if P and any(w[2] in ("Aerasi",) for w in [(0, 0, s["nama"]) for s in ss]) or (P and any(s["x0"] < P[0][0] < s["x1"] and s["y0"] < P[0][1] < s["y1"] for s in ss)): q = sorted(P, key=lambda w: w[1 - i])[len(P) // 2]; tg.append((*ke(q[1 - i] * V.ARAH[a][0][1 - i], q[2] + 20), f"{len(P)} DIFFUSER 9 INCI"))
        xk, xn = min(e0 - 22, xl - 2), max(xr + 3, e1 + 12); l.label_tepi([q for q in lb[:3]] + ki, (xk, yb - 6, xn, Y(34)), "l", lebar=40); l.label_tepi(lb[3:] + ka, (xk, yb - 6, xn, Y(34)), "r", lebar=32)
        zt = max(s["atas"] for s in ss); rl = max([ke(0, zt)[1] + 3] + [ke(*g.centroid.coords[0])[1] * 0 + ke(0, g.bounds[3])[1] for g, bh, t_, n_ in r["belakang"] if t_ == "akses" or n_.startswith("BX")]); sisa = l.label_siku(tg, rl + 3, yb - 3, batas=(e0 - 14, min(xn - 2, e1 + 20)), halang=[box(*ke(*g.bounds[:2]), *ke(*g.bounds[2:])).buffer(.6) for g, bh, t_, n_ in r["belakang"] if t_ in ("vent", "kanopi")], tengah=ke(0, (zt + min(s["dasar"] for s in ss)) / 2 + 300)[1]); by = [k for k, _ in l.kotak if k.bounds[3] < yb + .1 and k.bounds[0] > e0 - 16 and k.bounds[2] < e1 + 22]; y = min([yb] + [k.bounds[1] for k in by]) - 6
        self.ukur_tegak(l, ke, a, v, (30.5, 24), -1); self.ukur_tegak(l, ke, a, v, (351, 357.5), 1); c = v; f = self.muka_dinding(0 if ax == 1 else 1, c); f = sorted(q * V.ARAH[a][0][0 if ax == 1 else 1] for q in f)
        if kr and M.titik: f = sorted(set(f) | {round(q) for q in self.dasar_kerucut(kr)})
        l.rantai([ke(q, 0)[0] for q in f], y, "x", f); self.as_bawah(l, ke, a, y - 6.5, f, 6.5); l.rantai([ke(f[0], 0)[0], ke(f[-1], 0)[0]], y - 13, "x", [f[0], f[-1]])
        yt = min(y - 37, Y(205)); D = sorted(self.terlihat(r, self.peil_umum(a, v)).items(), reverse=True)
        if yt - 3 - len(D) * 4.13 < Y(268): yt = max(yt, Y(268) + 3 + len(D) * 4.13)
        l.tabel_judul(18, yt, "PEIL", [("", 16, "tengah"), ("", 48, "kiri")], [[peil(z), s] for z, s in D]); l.legenda_bahan(105, yt, self.bahan_di(r), 36); l.legenda_pipa(190, yt, 70, self.warna_ada); self.kunci(l, 296, Y(262), [nm], 52, 36); l.judul_gambar(18.9, Y(282), f"POTONGAN {nm}", f"1 : {n}")

    def label_kerucut(self, kr, ke):
        g = max(V._poli(unary_union([q[0] for q in kr])), key=lambda q: q.area); w = unary_union([q[0] for q in kr]); x0, y0, x1, y1 = w.bounds; kosong = box(x0 + 2, y0, x1 - 2, y1 + 800).difference(w.buffer(1)); isian = w.difference(kosong.buffer(110)); bata = w.difference(isian); o = []
        q = max(V._poli(isian), key=lambda q: q.area); o.append((*ke(*q.representative_point().coords[0]), "ISIAN SIRTU-SEMEN\nDIPADATKAN")); q = max(V._poli(bata), key=lambda q: q.area); m = q.representative_point(); o.append((*ke(m.x, m.y), "ROLAG BATA 11 CM\nPLESTER KEDAP")); return o

    def dasar_kerucut(self, kr):
        w = unary_union([q[0] for q in kr]); x0, y0, x1, y1 = w.bounds; g = box(x0, y0 + 1.2, x1, y0 + 1.6).difference(w); q = max(V._poli(g), key=lambda q: q.area, default=None); return [q.bounds[0], q.bounds[2]] if q is not None else []

    def bahan_di(self, r):
        o = ["beton"]; P = {(bh, nm[:7]) for g, bh, tg, nm in r["potong"]}
        if any(b == "beton2" and n[:5] != "Pelat" for b, n in P): o.append("isian")
        if any(b == "bata" for b, n in P): o.append("bata")
        if any(n == "Kerucut" for b, n in P): o.append("sirtu")
        if any(b == "adukan" for b, n in P): o.append("adukan")
        return o + ["lk", "tanah", "air"]

    def potongan_dua(self, l, daftar):
        M = self.M; n = 50; R = []
        for nm, ax, v in daftar:
            a = "selatan" if ax == 1 else "timur"; r = self.tegak(a, v); b = self.batas(r); ss = self.kena(a, v); zb = min([s["dasar"] - s["td"] for s in ss] or [0]) - 150; R.append((nm, ax, v, a, r, b, ss, zb))
        tot = sum(q[7] * -1 + q[5][3] for q in R); lb_ = max(q[5][2] - q[5][0] for q in R); n = next(q for q in (self.nmin, 50, 75, 100, 125, 150, 200) if tot / q <= 218 and lb_ / q < 142); l.skala = f"1 : {n}"; atas = Y(11); sisa = 279 - tot / n - 2 * 26
        for i, (nm, ax, v, a, r, b, ss, zb) in enumerate(R):
            s = 1 / n; X = sorted([self._uv(a, q) for q in ss]); u0, u1 = X[0][0] - ss[0]["t"], X[-1][1] + ss[0]["t"]; ke = V.Ke(s, 192 - s * (b[0] + b[2]) / 2, atas - s * b[3]); yb = ke(0, zb)[1]; e0, e1 = ke(u0, 0)[0], ke(u1, 0)[0]; xl, xr = ke(b[0], 0)[0], ke(b[2], 0)[0]
            self.tanah(l, ke, a, v, min(xl - 2, e0 - 16), max(xr + 2, e1 + 16), yb); V.gambar(l, r, ke, air=[g for g, _ in V.irisan(M, a, v, "air")]); self.isi_bak(l, r, ke, a, v)
            lb = self.label_struktur(ke, a, v); sb = self.sebutan(r, ke, tanpa=("Tangga",)); kr = [q for q in r["potong"] if q[3].startswith("Kerucut")]
            if kr: sb += self.label_kerucut(kr, ke)
            for bx, kd in self.alat_tampak(r): nama = next((q[1] for q in self.daftar_alat_nama if q[0].split("/")[0].rstrip("AB") == kd.split("/")[0].rstrip("AB")), ""); sb.append((*ke((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2), f"{kd} {nama.split(',')[0]}"))
            m = (e0 + e1) / 2; ki = [q[:3] for q in lb if q[3] < 0] + [q for q in sb if q[0] < m]; ka = [q[:3] for q in lb if q[3] > 0] + [q for q in sb if q[0] >= m]; xk, xn = min(xl - 5, e0 - 19, 121), max(xr + 5, e1 + 19, 264); batas = (xk, yb - 7, xn, atas); l.label_tepi(ki, batas, "l", 1.4, 34); l.label_tepi(ka, batas, "r", 1.4, 34)
            self.ukur_tegak(l, ke, a, v, (79, 72.5), -1); f = sorted(q * V.ARAH[a][0][0 if ax == 1 else 1] for q in self.muka_dinding(0 if ax == 1 else 1, v)); y = yb - 5.5
            if kr: f = sorted(set(f) | {round(q) for q in self.dasar_kerucut(kr)})
            l.rantai([ke(q, 0)[0] for q in f], y, "x", f); self.as_bawah(l, ke, a, y - 6, f); self.pasang_peil(l, ke, max(311, max(xr + 2, e1 + 16) + 48), self.terlihat(r, self.peil_umum(a, v))); jy = yb - 16; self.kunci(l, 24, jy + 21, [nm], 40, 24); l.judul_gambar(18.9, jy, f"POTONGAN {nm}", f"1 : {n}"); atas = yb - 26 - min(sisa, 10) / 1.0
            atas = min(atas, jy - 9)

    def kunci(self, l, x, y, tanda, wm=52, hm=36):
        """denah kunci kecil dengan garis potong; x y = kiri bawah"""
        X0, X1, Y0, Y1 = self.M.luar; s = min(wm / (X1 - X0), hm * .7 / (Y1 - Y0)); f = lambda a, b: (x + (a - X0) * s, y + 4 + (b - Y0) * s); l.kotak_isi(*f(X0, Y0), *f(X1, Y1), "tipis", (226, 229, 231))
        for q in self.ruang: l.kotak_isi(*f(q["x0"], q["y0"]), *f(q["x1"], q["y1"]), "tipis", PUTIH)
        for b in self.M.benda:
            if b["tag"] == "pad" and not b["nama"].startswith("Tapak"): P = self.titik(b); l.kotak_isi(*f(P[:, 0].min(), P[:, 1].min()), *f(P[:, 0].max(), P[:, 1].max()), "tipis", (244, 246, 248))
        for nm, ax, v in self.pot:
            if nm not in tanda: continue
            no = self.no_pot[nm]; W = WARNA_DASAR; pt = [5, 1.6, .5, 1.6]; r = 3.2
            if ax == 1: a, b = f(X0, v), f(X1, v); l.garis([(a[0] - 7, a[1]), (b[0] + 10, b[1])], "sedang", W, pt, "NOTASI"); l.garis([(b[0] + 10, b[1]), (b[0] + 10, b[1] + 2)], "sedang", W, lapis="NOTASI"); l.mata(b[0] + 10, b[1] + 6.2, nm, no, "atas"); l.garis([(a[0] - 7, a[1]), (a[0] - 7, a[1] + 5), (a[0] - 5.4, a[1])], "sedang", W, isi=(146, 152, 158), tutup=True, lapis="NOTASI")
            else: a, b = f(v, Y0), f(v, Y1); yb = min(f(0, self.batas_pad)[1], a[1]) - 5; l.garis([(a[0], yb), (b[0], b[1] + 4.5)], "sedang", W, pt, "NOTASI"); l.garis([(a[0], yb), (a[0] - 2.4, yb)], "sedang", W, lapis="NOTASI"); l.mata(a[0] - 6.6, yb, nm, no, "kiri"); l.garis([(b[0], b[1] + 4.5), (b[0] - 5, b[1] + 4.5), (b[0], b[1] + 2.9)], "sedang", W, isi=(146, 152, 158), tutup=True, lapis="NOTASI")
        l.teks(x, f(0, Y1)[1] + 6.5, "DENAH KUNCI", "label")
