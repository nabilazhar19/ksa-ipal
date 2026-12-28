"""Lembar tangki pabrikan: galian dan urutan pasang, gambar pesanan tiap tangki, dan standar pelat dudukan. Dipakai kalau ada bak FRP
atau baja; ukurannya dari hitungan yang sama dengan laporan struktur dan RAB."""
import contextlib, copy
import numpy as np
from shapely.geometry import box
from . import pandang as V, tangki
from .kanvas import WARNA_DASAR, ISI, PUTIH, TINGGI, peil

Y = lambda t: TINGGI - t
_n = lambda v, k=1: f"{v:,.{k}f}".replace(",", "x").replace(".", ",").replace("x", ".")
B2, BAJA, FRP = (232, 234, 236), (150, 160, 170), (120, 160, 205)
INCI = {21: "1/2", 34: "1", 48: "1½", 60: "2", 89: "3", 114: "4", 165: "6", 216: "8"}


def nama_dinding(s):
    """tulisan dinding di gambar menurut bahan baknya"""
    return f"DINDING BETON {_n(s['t'] / 10, 0 if s['t'] % 10 < .5 else 1)} CM" if tangki.beton(s) else f"DINDING {tangki.BAHAN[s['bahan']]['nama'].upper()} {s['t']:g} MM"


class TangkiPabrik:
    def tb(self, l, x, y, judul, kolom, baris, t): l.sub(x, y, judul); return l.tabel(x, y - 3, kolom, baris, t, kepala=any(k[0] for k in kolom))

    @contextlib.contextmanager
    def sel_beton(self, pelat=True):
        """selama lembar struktur dibuat, bak pabrikan diganti pelat dudukannya (atau dihilangkan)"""
        M, R = self.M, self.ruang; m = copy.copy(M); m.sel = [s for s in M.sel if tangki.beton(s)]; id_ = {s["id"] for s in m.sel}; r = [q for q in R if q["sel"] in id_]
        if pelat:
            for T in M.tangki: q = dict(id=T["kode"], sel=T["kode"], kode=T["kode"], nama=T["nama"], x0=T["plat"][0], x1=T["plat"][1], y0=T["plat"][2], y1=T["plat"][3], t=0, td=T["td"], dasar=T["u"]["zb"], atas=T["u"]["zt"], air=None); m.sel.append(q); r.append(q)
        self.M, self.ruang = m, r
        try: yield
        finally: self.M, self.ruang = M, R

    def daftar_tangki(self, A):
        A("ST-0301", "GALIAN, PELAT DUDUKAN, DAN PEMASANGAN TANGKI", self.tk_galian); n = 2; lihat = set()
        for T in self.M.tangki:
            k = (T["u"]["bahan"], T["u"]["bentuk"], *(round(T["u"][q], 2) for q in "LWH"), tuple(round(s["x1"] - s["x0"]) for s in T["sel"]), tuple(s["nama"].split(" jalur")[0] for s in T["sel"]))
            if k in lihat: continue
            lihat.add(k); A(f"ST-03{n:02d}", f"PESANAN TANGKI {T['kode']}", lambda l, T=T: self.tk_pesanan(l, T)); n += 1
        A(f"ST-03{n:02d}", "DETAIL PELAT DUDUKAN DAN ANGKUR", self.tk_detail)

    # ---------------------------------------------------------------- galian dan urutan
    def tk_galian(self, l):
        M = self.M; P = [T["plat"] for T in M.tangki]; X = [min(p[0] for p in P), max(p[1] for p in P), min(p[2] for p in P), max(p[3] for p in P)]; r = 600; w = (X[0] - r, X[2] - r, X[1] + r, X[3] + r); n = self.muat(w, 185, 105, 25); l.skala = f"1 : {n}"; s = 1 / n; f = V.Ke(s, 50 - w[0] * s, Y(32) - w[3] * s); K = lambda a, b, c, d, t, isi, **k: l.kotak_isi(*f(a, c), *f(b, d), t, isi, **k); K(w[0], w[2], w[1], w[3], .3, ISI["tanah"])
        for T in M.tangki:
            p, u = T["plat"], T["u"]["x"]; K(*p, .3, B2); K(*u, .3, PUTIH)
            for q in T["sel"]: K(q["x0"], q["x1"], q["y0"], q["y1"], "tipis", (226, 238, 244))
            for x in T["angkur_x"]:
                for y in ((p[2] + u[2]) / 2, (p[3] + u[3]) / 2): l.lingkar(*f(x, y), .9, .2, WARNA_DASAR, BAJA)
            l.teks(*f((u[0] + u[1]) / 2, (u[2] + u[3]) / 2 - .4 * n), T["kode"], 2.4, "tengah", True, latar=True)
        T = M.tangki[0]; p, u = T["plat"], T["u"]["x"]; e = [w[0], p[0], u[0], u[1], p[1]] + ([w[2]] if len(M.tangki) == 1 else [q for a in M.tangki[1:] for q in a["plat"][:2]] + [w[2]]); e = sorted(set(round(q) for q in e)); l.rantai([f(q, 0)[0] for q in e], Y(25), "x", e); e = [w[0], w[2]]; l.rantai([f(q, 0)[0] for q in e], Y(18), "x", e); e = [w[1], p[2], u[2], u[3], p[3]] + ([w[3]] if p[3] + 1 > X[3] else [X[3], w[3]]); e = sorted(set(round(q) for q in e)); l.rantai([f(0, q)[1] for q in e], 38, "y", e); e = [w[1], w[3]]; l.rantai([f(0, q)[1] for q in e], 31, "y", e)
        yb = 32 + (w[3] - w[1]) / n; l.judul_gambar(18.9, Y(yb + 10), "DENAH GALIAN, PELAT DUDUKAN, DAN ANGKUR", f"1 : {n}")
        # potongan lewat tangki pertama
        c = (u[2] + u[3]) / 2; zb = T["u"]["zb"] - T["td"] - 50; ztop = max(0, T["u"]["zt"]) + 350; v = (p[0] - r - 700, zb - 250, p[1] + r + 700, ztop); t0 = yb + 22; m = max(n, self.muat(v, 185, 268 - t0, 25)); g = V.Ke(1 / m, 50 - v[0] / m, Y(t0) - v[3] / m); Q = lambda a, b, z0, z1, t, isi: l.kotak_isi(*g(a, z0), *g(b, z1), t, isi)
        tn = box(*g(v[0], v[1]), *g(v[2], 0)).difference(box(*g(p[0] - r, zb), *g(p[1] + r, 1))); l.bidang(tn, ISI["tanah"], 0); l.arsir(tn, "tanah"); Q(p[0] - r, p[1] + r, zb, 0, .2, ISI["sirtu"]); Q(p[0], p[1], zb, zb + 50, .13, ISI["lk"]); Q(p[0], p[1], zb + 50, T["u"]["zb"], .3, B2); Q(u[0], u[1], T["u"]["zb"], T["u"]["zt"], .35, FRP if T["u"]["bahan"] == "frp" else BAJA)
        for q in T["sel"]:
            Q(q["x0"], q["x1"], q["dasar"], q["atas"], "tipis", PUTIH)
            if q["air"] is not None: Q(q["x0"], q["x1"], q["dasar"], q["air"], 0, (226, 238, 244))
        if T["tutup"]: Q(p[0], p[1], T["u"]["zt"], T["u"]["zt"] + T["tutup"], .3, B2)
        xr = g(v[2], 0)[0]; l.label_tepi([(*g(p[1] + r / 2, T["u"]["zb"] / 2), "PASIR URUG TANPA\nBATU TAJAM, TIAP 30 CM"), (*g(p[1] - 60, T["u"]["zb"] - T["td"] / 2), f"PELAT DUDUKAN {T['td'] / 10:.0f} CM"), (*g(p[1] - 60, zb + 25), "LANTAI KERJA 5 CM")] + ([(*g(p[1] - 60, T["u"]["zt"] + T["tutup"] / 2), f"PELAT TUTUP {T['tutup'] / 10:.0f} CM")] if T["tutup"] else []), (0, Y(275), xr + 3, Y(t0)), "r", lebar=28)
        z = sorted({0, round(T["u"]["zt"]), round(T["u"]["zb"]), round(T["u"]["zb"] - T["td"]), round(zb)}); l.rantai([g(0, q)[1] for q in z], 42, "y", z); mat = -abs(self.p["tanah"]["muka_air_tanah"]) * 1000
        if mat > zb: a, b = g(v[0], mat); l.garis([(a, b), (a + 14, b)], .3, (70, 120, 170), [3, 1], "NOTASI"); l.teks(a + 1, b + 1, "MUKA AIR TANAH", 1.6, latar=True)
        l.judul_gambar(18.9, Y(min(t0 + (v[3] - v[1]) / m + 9, 281)), f"POTONGAN GALIAN {T['kode']}", f"1 : {m}")
        x = 281; l.sub(x - 14, Y(20), "URUTAN KERJA"); U = [f"GALI SAMPAI {peil(zb)}. POMPA AIR GALIAN JALAN TERUS.", "LANTAI KERJA 5 CM, BESI PELAT, DAN BATANG ANGKUR DIPASANG, LALU PELAT DICOR.", "TUNGGU PELAT MINIMAL 14 HARI. RATAKAN DENGAN PASIR HALUS ATAU KARET 5 MM.", "TURUNKAN TANGKI KOSONG MEMAKAI SABUK KAIN DI TITIK ANGKAT PABRIK.", "PASANG DAN KENCANGKAN SEMUA ANGKUR.", "ISI AIR PENUH SEMUA RUANG BERSAMAAN, TUNGGU 24 JAM, PERIKSA BOCOR.", "URUG TIAP 30 CM KELILING. MUKA AIR DI DALAM TANGKI SELALU LEBIH TINGGI DARI URUGAN.", "SAMBUNG PIPA SETELAH URUGAN SAMPAI DI BAWAH PIPA, LALU LANJUT URUG."] + (["COR PELAT TUTUP SETELAH URUGAN PADAT SAMPAI ATAS TANGKI."] if T["tutup"] else []) + ["POMPA AIR GALIAN BARU MATI SETELAH URUGAN SELESAI DAN TANGKI TERISI."]
        y = l.tabel(x - 15, Y(23), [("NO", 7, "tengah"), ("PEKERJAAN", 77, "kiri")], [[i + 1, q] for i, q in enumerate(U)], 1.65) - 7
        l.sub(x - 14, y, "DAFTAR TANGKI"); y = l.tabel(x - 15, y - 3, [("KODE", 14, "tengah"), ("PELAT (MM)", 34, "tengah"), ("TEBAL", 13, "tengah"), ("ANGKUR", 14, "tengah"), ("AMAN", 12, "tengah")], [[q["kode"], f"{q['plat'][1] - q['plat'][0]:.0f} X {q['plat'][3] - q['plat'][2]:.0f}", q["td"], q["angkur"], _n(q["aman"], 2)] for q in M.tangki], 1.65) - 7
        l.sub(x - 14, y, "CATATAN"); l.daftar(x - 14, y - 5, ["AMAN = BERAT DIBAGI GAYA ANGKAT AIR TANAH SAAT TANGKI KOSONG, MINIMAL 1,2.", "TANGKI TIDAK BOLEH DIKURAS SAAT AIR TANAH TINGGI.", "TIDAK UNTUK DILEWATI KENDARAAN.", "TURAP ATAU LERENG GALIAN DITENTUKAN SETELAH ADA HASIL SONDIR.", "BESI PELAT DI LEMBAR PENULANGAN PELAT DASAR."], 80, 1.65)

    # ---------------------------------------------------------------- pesanan
    def tk_nosel(self, T):
        X = T["u"]["x"]; o = []; nm = {n["nama"]: self.nama_net(n) for n in self.M.jar.net}; kulit = 40
        for q in self.M.jar.nosel:
            x, y, z = q["p"]
            if X[0] - kulit <= x <= X[1] + kulit and X[2] - kulit <= y <= X[3] + kulit and T["u"]["zb"] - kulit <= z <= T["u"]["zt"] + kulit:
                s = min((("BARAT", abs(x - X[0])), ("TIMUR", abs(x - X[1])), ("SELATAN", abs(y - X[2])), ("UTARA", abs(y - X[3])), ("ATAS", abs(z - T["u"]["zt"]))), key=lambda v: v[1]); o.append((x, y, z, "SEKAT" if s[1] > 45 else s[0], q["od"], nm.get(q["pipa"], q["pipa"])))
        return [q for i, q in enumerate(sorted(o)) if not any(abs(q[0] - v[0]) + abs(q[1] - v[1]) + abs(q[2] - v[2]) < 60 for v in sorted(o)[:i])]

    def tk_pesanan(self, l, T):
        u, X, d = T["u"], T["u"]["x"], T["dinding"]; t = u["t"]; w = (X[0] - 60, X[2] - 60, X[1] + 60, X[3] + 60); v = (X[0] - 60, u["zb"] - 40, X[1] + 60, u["zt"] + 330); n = max(self.muat(w, 185, 88, 20), self.muat(v, 185, 128, 20)); l.skala = f"1 : {n}"; f = self.jendela(l, "denah", max([s["air"] for s in T["sel"] if s["air"] is not None] or [u["zt"] - 100]) + 20, w, 48, 30, n, 9000, tanah=False); xs = sorted({round(q) for s in T["sel"] for q in (s["x0"], s["x1"])} | {round(X[0]), round(X[1])}); self.ukur(l, f, "x", [q for i, q in enumerate(xs) if i in (0, len(xs) - 1) or q - xs[i - 1] > 30], 24, -2.5); self.ukur(l, f, "x", [X[0], X[1]], 18, -2.5); self.ukur(l, f, "y", [X[2], X[3]], 40)
        for s in T["sel"]: l.nama_bak(*f((s["x0"] + s["x1"]) / 2, s["y0"] + .24 * (s["y1"] - s["y0"])), [self.kode(s)], 1.7)
        ns = self.tk_nosel(T); yb = 30 + (w[3] - w[1]) / n
        for i, q in enumerate(ns): a, b = f(q[0], q[1]); l.lingkar(a, b, 1.7, "tipis", WARNA_DASAR, PUTIH); l.teks(a, b - .7, str(i + 1), 1.5, "tengah", True, cek=False)
        l.judul_gambar(18.9, Y(yb + 10), f"DENAH {T['kode']}", f"1 : {n}"); t0 = max(yb + 22, 125); g = self.jendela(l, "selatan", (X[2] + X[3]) / 2, v, 48, t0, n, 9000, tanah=False); yc = t0 + (v[3] - v[1]) / n
        for s in T["sel"]:
            if s["air"] is not None: l.garis([g(s["x0"], s["air"]), g(s["x1"], s["air"])], .25, (70, 130, 180), [2, 1], "NOTASI")
        z = sorted({round(u["zb"]), round(u["zt"])}); self.ukur(l, g, "y", z, 36); aa = sorted({round(s["air"]) for s in T["sel"] if s["air"] is not None}); self.ukur(l, g, "y", [z[0], aa[0], z[1]] if aa else z, 43)
        if d["rusuk"] and u["bentuk"] == "kotak":
            for k in range(1, int((X[1] - X[0]) // d["rusuk"]) + 1):
                q = X[0] + k * d["rusuk"]; l.garis([g(q, u["zb"]), g(q, u["zb"] + 90)], .3, (150, 90, 70), lapis="NOTASI") if q < X[1] - 40 else None
        self.ukur(l, g, "x", [X[0]] + ([X[0] + d["rusuk"], X[0] + 2 * d["rusuk"]] if d["rusuk"] and u["bentuk"] == "kotak" else []) + [X[1]], yc + 4); l.judul_gambar(18.9, Y(min(yc + 14, 281)), f"POTONGAN MEMANJANG {T['kode']}", f"1 : {n}")
        m = tangki.BAHAN[u["bahan"]]; x = 246; bt = {"kotak": "KOTAK", "rebah": "SILINDER REBAH", "tegak": "SILINDER TEGAK"}[u["bentuk"]]; y = self.tb(l, x, Y(18), "SYARAT PESANAN", [("", 42, "kiri"), ("", 72, "kiri")], [["BAHAN DAN BENTUK", f"{m['nama'].upper()}, {bt}, {len(T['sel'])} RUANG"], ["UKURAN LUAR", f"{(X[1] - X[0]):.0f} X {(X[3] - X[2]):.0f} X {(u['zt'] - u['zb']):.0f} MM"], ["DINDING DAN SEKAT", f"MINIMAL {t:g} MM, TEGANGAN IZIN {m['izin']:g} MPa"]] + ([["RUSUK LUAR", f"TIAP {d['rusuk']} MM, MODULUS MINIMAL {_n(d['modulus'])} cm³"]] if d["modulus"] else [["CINCIN PENGUAT", f"TIAP {d['rusuk']} MM"]] if d["rusuk"] else []) + [["TEKANAN RENCANA", f"DARI LUAR {_n(d['luar'])} kPa, DARI DALAM {_n(d['dalam'])} kPa"], ["ISI TENGGELAM", f"{_n(u['V'], 2)} m³"], ["PERKIRAAN BERAT KOSONG", f"{_n(T['kg'], 0)} kg"], ["ANGKUR", f"{T['angkur']} TITIK, MASING-MASING {T['angkur_kn']} kN"]], 1.65) - 7
        y = self.tb(l, x, y, "RUANG", [("KODE", 13, "tengah"), ("NAMA", 41, "kiri"), ("PANJANG", 18, "tengah"), ("MUKA AIR", 20, "tengah"), ("ISI m³", 14, "tengah")], [[self.kode(s), s["nama"].upper(), f"{s['x1'] - s['x0']:.0f}", peil(s["air"]) if s["air"] is not None else "-", _n(tangki.isi(s), 2)] for s in T["sel"]], 1.65) - 7
        y = self.tb(l, x, y, "NOSEL DAN LUBANG PIPA", [("NO", 7, "tengah"), ("JALUR", 40, "kiri"), ("UKURAN", 14, "tengah"), ("SISI", 15, "tengah"), ("X", 12, "tengah"), ("Y", 12, "tengah"), ("PEIL AS", 14, "tengah")], [[i + 1, q[5], INCI.get(q[4], str(q[4])) + " INCI", q[3], f"{q[0] - X[0]:.0f}", f"{q[1] - X[2]:.0f}", peil(q[2])] for i, q in enumerate(ns)], 1.65 if len(ns) < 14 else 1.35) - 6
        l.daftar(x, y, ["X DARI SISI LUAR BARAT, Y DARI SISI LUAR SELATAN, MM.", "UKURAN DINDING DAN RUSUK DI SINI UKURAN AWAL. PABRIK MENYERAHKAN HITUNGAN, GAMBAR, DAN UJI BAHAN SEBELUM MEMBUAT.", "PABRIK MENGUJI TANGKI PENUH AIR 24 JAM SEBELUM DIKIRIM.", "SEKAT HARUS TAHAN SAAT RUANG SEBELAHNYA KOSONG.", "RESIN DAN LAPISAN DALAM TAHAN AIR LIMBAH." if u["bahan"] == "frp" else "BAJA DILAPIS EPOXY DALAM DAN LUAR, DITAMBAH ANODA KORBAN DI SISI TANAH.", "TUTUP MANHOLE RAPAT GAS DAN BISA DIKUNCI."], 112, 1.65)

    # ---------------------------------------------------------------- detail
    def tk_detail(self, l):
        T = self.M.tangki[0]; st = self.p["struktur"]; td = T["td"]; m = 10; l.skala = f"1 : {m}"; L = T["lebih"]; q = next((b for b in self.S["batang"] if b["elemen"] == "Pelat dasar"), None); d, s = (q["d"], q["s"]) if q else (10, 150); x0, y0 = 60, 30; dl = min(700, (T["u"]["x"][3] - T["u"]["x"][2]) / 2); H = 700; K = V.Ke(1 / m, x0, Y(y0 + H / m)); R = lambda a, b, c, e, t, isi: l.kotak_isi(*K(a, c), *K(b, e), t, isi); w = FRP if T["u"]["bahan"] == "frp" else BAJA; t = T["u"]["t"]
        R(0, L + dl, -td - 50, -td, .13, ISI["lk"]); R(0, L + dl, -td, 0, .3, B2); R(-300, L, 0, H, 0, ISI["sirtu"]); R(-300, 0, -td - 50, 0, 0, ISI["sirtu"]); R(L, L + t, 0, H, .25, w); R(L, L + dl, 0, t, .25, w); R(L + t, L + dl, t, H - 80, 0, (226, 238, 244)); R(L - 12, L - 2, -td + 90, H, .2, BAJA); R(L - 90, L - 2, -td + 80, -td + 92, .2, BAJA)
        for z in (-50 - d / 2, -td + 50 + d / 2): l.garis([K(50, z), K(L + dl, z)], max(.35, d / m), (74, 142, 102), lapis="TULANGAN"); [l.lingkar(*K(v, z + (-d if z > -td / 2 else d)), d / 2 / m + .15, 0, (74, 142, 102), (74, 142, 102)) for v in np.arange(60, L + dl - 10, s)]
        l.garis([K(50, -50 - d / 2), K(50, -td + 50 + d / 2)], max(.35, d / m), (74, 142, 102), lapis="TULANGAN"); xr = K(L + dl, 0)[0]
        l.label_tepi([(*K(L + t / 2, H - 150), f"DINDING {tangki.BAHAN[T['u']['bahan']]['nama'].upper()} {t:g} MM"), (*K(L - 7, H - 260), f"SABUK ATAU BATANG ANGKUR GALVANIS\nMINIMAL {T['angkur_kn']} kN"), (*K(L - 150, 250), "PASIR URUG PADAT"), (*K(L + dl - 200, 2), "ALAS PASIR HALUS ATAU KARET 5 MM"), (*K(L + dl - 150, -50), f"D{d}-{s} DUA ARAH, ATAS DAN BAWAH"), (*K(L - 50, -td + 86), "ANGKUR TERTANAM, KAIT DI BAWAH\nJALA BAWAH"), (*K(L + dl - 100, -td - 25), "LANTAI KERJA 5 CM")], (0, Y(y0 + (H + td + 60) / m), xr + 6, Y(y0)), "r", lebar=60)
        yb = y0 + (H + td + 50) / m; self.ukur(l, K, "x", [0, L, L + t], yb + 5); self.ukur(l, K, "y", [-td - 50, -td, 0], K(-300, 0)[0] - 6); l.judul_detail(21, Y(yb + 16), 1, f"TEPI PELAT DUDUKAN {T['kode']}", f"SKALA 1 : {m}, TEBAL PELAT {td} MM")
        x = 250; y = self.tb(l, x, Y(20), "BETON DAN BESI PELAT", [("", 44, "kiri"), ("", 62, "kiri")], [["BETON", f"fc' {st['fc']:g} MPa KEDAP AIR"], ["BESI", f"ULIR BjTS {st['fy']:g}"], ["SELIMUT PELAT DUDUKAN", "50 MM, SEMUA SISI"], ["SELIMUT PELAT TUTUP", "40 MM"], ["KAIT TEPI", "90°, MENYAMBUNG JALA ATAS DAN BAWAH"], ["SAMBUNGAN LEWATAN", "50 KALI DIAMETER, SELANG-SELING"], ["KAKI AYAM", "D10, 1 BUAH TIAP m²"]], 1.7) - 8
        y = self.tb(l, x, y, "YANG DIPERIKSA SEBELUM DIURUG", [("NO", 7, "tengah"), ("PERIKSA", 99, "kiri")], [[i + 1, q] for i, q in enumerate(("PELAT RATA AIR, BEDA PALING BESAR 5 MM.", "TIDAK ADA BATU ATAU BESI MENONJOL DI BAWAH TANGKI.", "TANGKI UTUH, TIDAK RETAK, TIDAK PENYOK SETELAH DITURUNKAN.", "SEMUA ANGKUR KENCANG DAN GALVANISNYA TIDAK LUKA.", "MUKA AIR TIDAK TURUN SELAMA 24 JAM.", "PEIL NOSEL MASUK DAN KELUAR COCOK DENGAN GAMBAR PESANAN."))], 1.7) - 6
        l.daftar(x, y, ["ANGKUR DIPASANG BERPASANGAN DI KEDUA SISI PANJANG TANGKI, JARAK RATA.", "BATANG ANGKUR DILAPIS KARET DI TEMPAT MENYENTUH TANGKI."], 104, 1.7)
