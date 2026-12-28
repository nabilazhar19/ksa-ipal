"""Mencari rancangan paling murah yang aman untuk SATU proyek, bukan memilih dari template. Rangkaian unit disusun dari mutu air masuk,
batas keluar, dan debitnya; tiap rangkaian diukur, dicoba dalam beton, tangki FRP, dan tangki baja, beberapa lebar dan kedalaman, lalu
yang terbaik dibangun modelnya dan dihitung penuh (proses, pipa, struktur, RAB). Yang gagal satu cek saja tidak ikut diperingkat."""
import copy, datetime, json, math, os
from . import baku, tangki
from .proses import POLA, debit_harian, simulasi_ekualisasi, awal_mutu
from .proses_bebas import FUNGSI, BEBAN, MEDIA_APUNG, turun, hitung

# biaya operasi, ANGKA CONTOH, ganti lewat pilihan.harga di proyek.json (Rp)
BIAYA = dict(klorin_m3=150, koagulan_m3=3500, oksidan_m3=12000, basa_m3=1500, nutrisi_m3=300, karbon_m3=1200, membran_m2=1200000, membran_tahun=7, rawat_persen=1.5, operator_bulan=0)
BANGUN = dict(beton=4.6e6, galian=1.3e5, frp=52000, baja=45000, pelat=3.3e6)      # hanya untuk menyaring ukuran; biaya akhir selalu dari RAB
BIOLOGI = {"biofilter": "Biofilter anaerob-aerob", "lumpur_aktif": "Lumpur aktif aerasi panjang", "mbbr": "MBBR (media bergerak)", "mbr": "MBR (membran)", "sbr": "SBR", "abr": "ABR dan lahan basah", "kimia": "Fisika-kimia", "fenton": "Fisika-kimia dan oksidasi Fenton"}
SIFAT = {"biofilter": ("Tahan beban naik turun, lumpur sedikit, operator sederhana", "Media perlu dibilas beberapa tahun sekali"), "lumpur_aktif": ("Kuat menurunkan amonia, tanpa media", "Bak aerasi besar, lumpur harus dijaga tiap hari"),
         "mbbr": ("Bak aerasi kecil, kapasitas mudah ditambah", "Udara lebih besar, saringan media bisa tersumbat"), "mbr": ("Air paling jernih, bisa dipakai ulang", "Membran diganti sekitar 7 tahun, listrik besar, operator terlatih"),
         "sbr": ("Tanpa bak sedimentasi, amonia turun baik", "Bergantung pada kendali otomatis"), "abr": ("Hampir tanpa listrik, perawatan ringan", "Butuh lahan luas"), "fenton": ("Memecah COD yang tidak bisa diurai bakteri", "Hidrogen peroksida berbahaya, biaya bahan kimia paling tinggi"), "kimia": ("Menangani air yang tidak bisa dimakan bakteri", "Bahan kimia tiap hari dan lumpur kimia banyak")}
BAHAN = {"beton": "beton", "frp": "tangki FRP kotak", "frp rebah": "tangki FRP silinder", "baja": "tangki baja"}


def _awal(p):
    b, dasar = baku.pilih(p); return awal_mutu(p["limbah"]["mutu"], b), b, dasar


def rangkaian(p):
    """-> [(id, nama, [unit], alasan)]. unit: id, nama, fungsi, media, lain, alat"""
    m = p["limbah"]["mutu"]; s0, batas, _ = _awal(p); Q = debit_harian(p); o = []; U = lambda i, n, f, **k: dict(id=i, nama=n, fungsi=f, **k); tuj = baku.tujuan(p); pola = p["debit"]["pola"]
    bcr = s0["BOD"] / s0["COD"] if s0.get("COD") else .5; racun = p["limbah"]["racun"] and not p["limbah"].get("racun_ditangani"); minyak = m.get("minyak") or 0; asam = not 6 <= m["pH"] <= 9; sulit = bcr < .3 or bool(racun)
    kimia = sulit or minyak > 150 or m["TSS"] > 600; tanpa = set(p["pilihan"]["tanpa"]); klor = "coliform" in batas
    for bio in BIOLOGI:
        if bio in tanpa or bio in ("kimia", "fenton") and not sulit or sulit and bio == "abr": continue
        for eq in (False, True):
            if not eq and (Q > 12 or bio in ("lumpur_aktif", "mbbr", "mbr", "sbr", "kimia", "fenton") or kimia or asam): continue      # pompa dan dosing butuh debit rata
            if eq and Q <= 1.5: continue
            if bio in ("mbr", "sbr") and Q < 5 or bio == "lumpur_aktif" and Q < 5 or bio == "mbbr" and Q < 5: continue      # terlalu kecil untuk dijaga operator
            if eq and bio == "abr": continue
            for poles in ("", "pasir", "karbon"):
                if poles and bio in ("mbr", "abr") or poles and not eq: continue
                R = []; ada = p["limbah"]["ada_minyak"]
                if ada: R.append(U("PM", "Pemisah minyak dan lemak", "pemisah_minyak", min=300))
                if eq: R.append(U("EQ", "Ekualisasi", "ekualisasi", min=1000))
                if asam: R.append(U("NT", "Netralisasi", "netralisasi", min=600, alat=[dict(kode="D-101", nama="Dosing basa" if m["pH"] < 6 else "Dosing asam", spek="Tangki 200 liter, pompa dosing, sensor pH", jumlah=1, jalan=1, kw=.05, jam=20, bq="dosing_kimia"), dict(kode="MX-101", nama="Pengaduk netralisasi", spek="Tahan karat", jumlah=1, jalan=1, kw=.37, jam=20, bq="mixer")]))
                if kimia: R += [U("KO", "Koagulasi dan flokulasi", "flokulasi", min=700, alat=[dict(kode="D-102", nama="Dosing koagulan dan polimer", spek="2 tangki 200 liter, 2 pompa dosing", jumlah=1, jalan=1, kw=.1, jam=20, bq="dosing_kimia"), dict(kode="MX-102", nama="Pengaduk flokulasi", spek="30 putaran/menit", jumlah=1, jalan=1, kw=.37, jam=20, bq="mixer")]), U("PK", "Pengendap kimia", "pengendap_kimia", min=1000)]
                pekat = s0["BOD"] > 1000
                if pekat and bio not in ("abr", "kimia", "fenton"): R.append(U("UA", "Reaktor anaerob UASB", "uasb", min=1000))
                nut = [dict(kode="D-103", nama="Dosing nutrisi", spek="Urea dan fosfat, tangki 100 liter", jumlah=1, jalan=1, kw=.05, jam=20, bq="dosing_kimia")] if p["limbah"]["jenis"] != "domestik" and (m.get("TN") or m["NH3"] * 1.5) < s0["BOD"] * .035 else []
                if bio == "biofilter": R += ([] if kimia else [U("PS", "Pengendap awal", "prasedimentasi", min=340)]) + [U("AN", "Biofilter anaerob", "anaerob", media="tetap", min=500), U("AE", "Biofilter aerob", "aerasi", media="tetap", min=500, alat=nut), U("SD", "Pengendap akhir", "sedimentasi", min=370)]
                elif bio == "mbbr": R += ([] if kimia else [U("PS", "Pengendap awal", "prasedimentasi", min=600)]) + [U("AE", "Reaktor MBBR", "mbbr", media="apung", min=900, alat=nut), U("SD", "Sedimentasi", "sedimentasi", min=900)]
                elif bio == "lumpur_aktif": R += [U("AE", "Aerasi panjang", "lumpur_aktif", min=1500, alat=nut), U("SD", "Sedimentasi", "sedimentasi", min=1200)]
                elif bio == "sbr": R += [U("AE", "Reaktor SBR", "sbr", min=1500, alat=nut + [dict(kode="DC-101", nama="Dekanter SBR", spek="Terapung, katup motor, 4 siklus per hari", jumlah=1, jalan=1, kw=.1, jam=4, bq="dekanter")])]
                elif bio == "mbr": R += [U("AX", "Anoksik", "anoksik", min=700), U("AE", "Bioreaktor membran", "mbr", min=1500, alat=nut)]
                elif bio == "abr": R += [U("AB", "Reaktor anaerob bersekat (ABR)", "abr", min=1500), U("LB", "Lahan basah buatan", "lahan_basah", min=2000)]
                elif bio == "fenton": R += [U("OX", "Oksidasi Fenton", "oksidasi", min=700, alat=[dict(kode="D-104", nama="Dosing oksidan dan besi sulfat", spek="Tangki tahan asam, 2 pompa dosing", jumlah=1, jalan=1, kw=.1, jam=20, bq="dosing_kimia"), dict(kode="MX-103", nama="Pengaduk oksidasi", spek="Tahan asam", jumlah=1, jalan=1, kw=.37, jam=20, bq="mixer")]), U("SD", "Pengendap besi", "sedimentasi", min=900)]
                if poles: R.append(U("PN", "Penampung filter", "penampung", min=1000))
                if klor: R.append(U("KK", "Kontak klorin", "disinfeksi", min=600))
                elif poles or bio == "mbr": R.append(U("BK", "Bak kontrol keluar", "penampung", min=600))
                else: R.append(U("BK", "Bak kontrol keluar", "penampung", min=300))
                if poles: R[-1]["lain"] = {"_filter": poles}
                elif bio == "mbr": R[-1]["lain"] = {"_filter": "membran"}
                if Q > 10 and bio not in ("abr", "biofilter"): R.append(U("LP", "Penampung lumpur", "lumpur", min=700))
                nm = BIOLOGI[bio] + (" + pengolahan kimia" if kimia and bio not in ("kimia", "fenton") else "") + (" + UASB" if pekat and bio not in ("abr", "kimia", "fenton") else "") + ("" if not poles else " + filter pasir" if poles == "pasir" else " + filter pasir dan karbon") + ("" if eq or bio == "abr" else ", mengalir sendiri tanpa pompa")
                o.append(dict(id="-".join(q for q in (bio, "pompa" if eq else "gravitasi", poles) if q), bio=bio, nama=nm, R=R, eq=eq, poles=poles))
    return o


def ukur(p, K, lajur=1):
    """ukuran biasa dulu; kalau hanya amonia yang belum lolos, media diperbanyak supaya nitrifikasi jalan"""
    return _ukur(p, K, lajur, False) or (_ukur(p, K, lajur, True) if K["bio"] in ("biofilter", "mbbr") and "NH3" in _awal(p)[1] else None)


def _ukur(p, K, lajur, nitri):
    """isi V dan A tiap unit dari mutu di titik itu; -> (unit, mutu akhir) atau None kalau tidak mungkin lolos"""
    s, batas, _ = _awal(p); cod0 = s["COD"]; Q = debit_harian(p); qf = Q / p["debit"]["jam_umpan"]; w = [p["debit"]["pola_jam"]] if p["debit"]["pola_jam"] else [POLA["3shift"], POLA["2shift"]] if p["debit"]["pola"] == "belum tahu" else [POLA[p["debit"]["pola"]]]
    butuh, puncak = (max(q) for q in zip(*[simulasi_ekualisasi(Q, qf, x) for x in w])); q = puncak / lajur; Q1 = Q / lajur; o = []; t = None; biak = False; lum = 0
    for u in K["R"]:
        u = dict(u); f = u["fungsi"]; sis, tm, beb = FUNGSI[f]; sis = dict(sis)
        if f == "sedimentasi" and biak: sis["TSS"] = .9
        if nitri and f in ("aerasi", "mbbr"): sis["NH3"] = .85 if f == "mbbr" else .8; u["lain"] = {**u.get("lain", {}), "sisih": {"NH3": sis["NH3"]}}
        if f == "ekualisasi": u["V"] = butuh / lajur * 1.08 + .3; q = qf / lajur
        elif f == "disinfeksi": lg = max(0, math.log10(p["limbah"]["mutu"]["coliform"] / (batas["coliform"] * .7)) - 2); u["V"] = q * max(30.5, (10 ** (lg / 3) - 1) / (.23 * .5)) / 60 * 1.05
        elif f == "penampung": u["V"] = q * .4
        elif f == "lumpur": u["V"] = 0
        else: u["V"] = tm * q * 1.04
        if beb: u["A"] = q * (1.5 if f == "sedimentasi" else 1) / beb * 1.03
        t = "membran" if f == "mbr" else "biologi" if t is None and f in ("anaerob", "aerasi", "lumpur_aktif", "sbr", "mbbr", "uasb", "abr") else t; z = turun(s, sis, t, cod0); bod = Q1 * s["BOD"] / 1000
        if f in BEBAN: u["V"] = max(u["V"], bod / BEBAN[f] * 1.04)
        if f in ("lumpur_aktif", "sbr") and bod / u["V"] / 3.5 < .03: return None
        if nitri and f == "mbbr": u["V"] = max(u["V"], (bod * 1000 / 7.5 + Q1 * (s["NH3"] - z["NH3"]) / .8) / (MEDIA_APUNG * .4) * 1.04)
        if f == "aerasi": u["V"] = max(u["V"], bod * 1000 / (5 if nitri else 15) / (225 * .5 * .85) * 1.04)
        if f == "mbbr": u["V"] = max(u["V"], max(bod * 1000 / 7.5, Q1 * (s["NH3"] - z["NH3"]) / .8) / (MEDIA_APUNG * .4) * 1.04)
        if f == "uasb":
            if s["COD"] < 500: return None
            u["V"] = max(u["V"], Q1 * s["COD"] / 1000 / 5 * 1.04)
        if f == "lahan_basah": u["A"] = Q1 * math.log(s["BOD"] / z["BOD"]) / .15 * 1.05
        lum += Q1 * max(0, s["BOD"] - z["BOD"]) / 1000 * .4 + (Q1 * max(0, s["TSS"] - z["TSS"]) / 1000 if f in ("prasedimentasi", "pengendap_kimia") else 0); biak = f == "lumpur_aktif" or biak and f != "sedimentasi"; s = z; o.append(u)
    for u in o:
        if u["fungsi"] == "lumpur": u["V"] = max(1.5, lum / 15 * 15)       # tampung 15 hari
    if K["poles"]: s = turun(s, dict(BOD=.35, COD=.3, TSS=.65), "filter", cod0)
    if K["poles"] == "karbon": s = turun(s, dict(BOD=.25, COD=.3, TSS=.1), "filter", cod0)
    return (o, s) if all(s.get(k, 0) <= v for k, v in batas.items() if k in s) else None


def _lahan(p):
    a, b = p["lahan"]["panjang"], p["lahan"]["lebar"]
    if not a or not b: return None
    k = lambda v: v / 1000 if v > 200 else v; return max(k(a), k(b)), min(k(a), k(b))


def bentuk(p, K, bahan):
    """ukuran paling hemat (taksiran cepat) -> daftar geometri urut biaya"""
    from . import susun
    Q = debit_harian(p); lh = _lahan(p); o = []; b, _, bt = bahan.partition(" "); tn = p["tanah"]; eq = K["eq"]; zi = p["pipa_masuk"]["dasar"]; zi = zi * 1000 if abs(zi) < 20 else zi
    for nl in ((1, 2) if Q <= 50 else (2, 3, 4)):
        if nl == 2 and Q < 15: continue
        R = ukur(p, K, nl)
        if not R: return []
        for W in ((1000, 1200, 1500, 1800, 2000, 2500, 3000, 3500, 4000, 5000) if b == "beton" else (1000, 1200, 1500, 1800, 2000, 2400, 3000)):
            if W < 1500 and b == "beton" and Q > 5: continue
            for dp in ((W,) if bt == "rebah" else (1600, 1900, 2200, 2500, 2800, 3200, 3600, 4000)):
                atas = 300 if b == "beton" or eq or zi > -550 else -250
                D = (atas if bt == "rebah" else zi - 150) - dp - (0 if bt != "rebah" else 0)
                if b != "beton" and atas - D > 3300 and bt != "rebah": continue
                g = dict(bahan=b, bentuk=bt or None, W=W, dasar=round(D / 50) * 50 if bt != "rebah" else D, t=200 if b == "beton" else 8 if b == "baja" else 10, lajur=nl, atas=atas)
                S = susun.bak(p, R[0], g)
                if not S: continue
                L = S[-1]["x1"] / 1000 + g["t"] / 1000; Wt = nl * (W + (g["t"] if b == "beton" else 2 * g["t"] + 700)) / 1000 + (.2 if b == "beton" else -.7)
                if L > 45 or (b != "beton" and L > 12) or max(q["x1"] - q["x0"] for q in S) > 9000: continue      # tangki lebih dari 12 m sulit diangkut
                kaki = (L + 3.2, Wt + (2.2 if K["poles"] or K["bio"] == "mbr" else 1.5))
                if K["bio"] == "abr": kaki = (L + 1, Wt + .5)
                if lh and not (max(kaki) <= lh[0] and min(kaki) <= lh[1]): continue
                gali = (L + 1.2) * (Wt + 1.2) * max(0, -D / 1000 + .35)
                if b == "beton": H = (atas - D) / 1000; vb = L * Wt * .3 + (len(S) + 1) * nl * W / 1000 * H * .2 + (nl + 1) * L * H * .2 + L * Wt * .12; c = vb * BANGUN["beton"] + gali * BANGUN["galian"]
                else: u = tangki.ukuran(S if S[0].get("bahan") else [dict(s, bahan=b) for s in S]); d = tangki.dinding(p, S, u); c = nl * (d["kg"] * BANGUN[b] + (L + .6) * (W / 1000 + .6) * .4 * BANGUN["pelat"]) + gali * BANGUN["galian"] + (0 if d["ok"] else 2e7)
                c += L * 8e5; o.append((c, g, R[0], kaki))
    o.sort(key=lambda q: q[0]); return o


def bangun(p, K, g, R):
    """rancang penuh satu geometri; tebal dinding dan pelat dinaikkan sampai semua cek struktur lolos -> dict atau None"""
    from . import susun, tata, struktur
    q = copy.deepcopy(p); q["susunan"] = "bebas"; q["debit"]["m3_hari"] = debit_harian(p); hs = None; coba = [(200, 250, 120), (200, 350, 120), (250, 350, 150), (250, 500, 150), (300, 500, 150), (300, 700, 180), (350, 900, 180)] if g["bahan"] == "beton" else [(t, None, 0) for t in ((6, 8, 10, 12, 15, 18) if g["bahan"] == "frp" else (6, 8, 10, 12))]
    for t, td, tt in coba:
        g2 = dict(g, t=t, td=td, tt=tt)
        for _ in range(2):
            T = susun.buat(q, R, g2, hs)
            if not T: return None
            q["tambahan"] = T; hs = hitung(q)
        q["struktur"] = {**q["struktur"], "t_dinding": t if g["bahan"] == "beton" else 200, "t_tutup": tt or 120}; M = tata.bangun(q, hs, klem=False); S = struktur.hitung(q, M); jelek = [b for b in S["baris"] if b["status"] == "PERIKSA"]
        if not jelek: break
    if not jelek and not M.jar.log: M = tata.bangun(q, hs)      # klem hanya untuk yang lolos, karena paling lama
    pr = [b for b in hs["baris"] if b["status"] == "PERIKSA"]; return dict(p=q, h=hs, M=M, S=S, g=g2, gagal=[f"{b['kelompok']}: {b['uraian']}" for b in pr + jelek] + M.jar.log)


def operasi(p, h, T, K, total):
    """biaya jalan per tahun, dirinci"""
    B = {**BIAYA, **p["pilihan"]["harga"]}; Q = h["Q"]; o = {"Listrik": h["kwh"] * 365 * p["pilihan"]["tarif_kwh"], "Sedot lumpur": h.get("lumpur_m3", 0) * 365 * p["pilihan"]["ongkos_sedot_m3"]}; al = {a.get("bq") for a in T["alat"]}; nm = " ".join(a["nama"].lower() for a in T["alat"])
    if al & {"dosing", "klorin_tablet"}: o["Klorin"] = B["klorin_m3"] * Q * 365
    if "koagulan" in nm: o["Koagulan"] = B["koagulan_m3"] * Q * 365
    if "oksidan" in nm: o["Oksidan"] = B["oksidan_m3"] * Q * 365
    if "basa" in nm or "asam" in nm: o["Pengatur pH"] = B["basa_m3"] * Q * 365
    if "nutrisi" in nm: o["Nutrisi"] = B["nutrisi_m3"] * Q * 365
    if "filter_karbon" in al: o["Ganti karbon"] = B["karbon_m3"] * Q * 365
    if "membran" in al: o["Ganti membran"] = sum(a["jumlah"] for a in T["alat"] if a.get("bq") == "membran") * B["membran_m2"] / B["membran_tahun"]
    o["Perawatan alat"] = total * B["rawat_persen"] / 100
    if B["operator_bulan"]: o["Operator"] = B["operator_bulan"] * 12
    return {k: round(v, -3) for k, v in o.items() if v}


def cari(p, folder, judul="IPAL", maks=9, kabar=None):
    """-> dict(peringkat, ditolak). Tiap peringkat memuat tambahan yang siap dipakai"""
    from . import rab
    lama = p["susunan"]; bh = [b for b in (p["pilihan"]["bahan"] or list(BAHAN)) if b in BAHAN]; calon = []; tolak = []; th = p["pilihan"]["tahun"]
    for K in rangkaian(p):
        if not ukur(p, K, 1): tolak.append((K["nama"], "Mutu keluar tidak mencapai batas")); continue
        ada = False
        for b in bh:
            if K["bio"] == "abr" and b != "beton": continue
            B = bentuk(p, K, b)
            if B:      # wakil tiap kedalaman, supaya yang gagal karena tanah atau air tanah punya pengganti yang benar-benar beda
                w = {}; [w.setdefault((q[1]["dasar"], q[1]["lajur"]), q) for q in B]; calon.append((B[0][0], K, b, list(w.values())[:7])); ada = True
        if not ada: tolak.append((K["nama"], "Tidak muat di lahan, atau ukurannya tidak wajar untuk debit ini"))
    # rangkaian dengan pemolesan yang tidak perlu dibuang: yang lebih sederhana sudah lolos dan lebih murah
    pakai = {}
    for c in sorted(calon, key=lambda c: (len(c[1]["R"]) + 2 * bool(c[1]["poles"]) + (c[1]["poles"] == "karbon"), c[0])): pakai.setdefault((c[1]["bio"], c[1]["eq"], c[2]), c)
    # tiap jenis diwakili bahan termurahnya dulu, lalu bahan lain untuk jenis yang paling hemat
    o = []; dulu = {}; [dulu.setdefault((c[1]["bio"], c[1]["eq"]), c) for c in sorted(pakai.values(), key=lambda c: c[0])]

    def nilai(c, K, b, G):
        baik = None
        for _, g, R, kaki in G:
            try: r = bangun(p, K, g, R)
            except SystemExit as e: r = dict(gagal=[str(e)])
            if r and not r["gagal"]: baik = (r, kaki); break
            gagal = r["gagal"] if r else ["bak tidak tersusun"]
        if not baik: tolak.append((f"{K['nama']}, {BAHAN[b]}", "; ".join(gagal[:2]))); return
        r, kaki = baik; L, _ = rab.susun(r["p"], r["h"], r["M"], r["S"], folder, judul); N = rab.nilai(L); i = next(i for i, x in enumerate(L["Rekap"]["sel"]) if len(x) > 1 and str(x[1]).startswith("Total")); tot = N[("Rekap", i, 2)]; T = r["p"]["tambahan"]; op = operasi(p, r["h"], T, K, tot * .25)
        o.append(dict(id=f"{K['id']}-{b.replace(' ', '-')}", nama=f"{K['nama']}, {BAHAN[b]}", bio=K["bio"], bahan=b, bangun=tot, operasi=op, tahun=sum(op.values()), total=tot + th * sum(op.values()), kaki=[round(k, 1) for k in kaki], kwh=round(r["h"]["kwh"], 1), daya=round(r["h"]["daya"], 1), akhir={k: round(v, 1) for k, v in r["h"]["akhir"].items()}, lajur=r["g"]["lajur"], motor=sum(a["jumlah"] for a in T["alat"] if a.get("kw")), plus=SIFAT[K["bio"]][0], minus=SIFAT[K["bio"]][1], struktur=r["p"]["struktur"], tambahan=T, susunan="bebas"))
        if kabar: kabar(o[-1])
    for c in list(dulu.values())[:maks]: nilai(*c)
    juara = [q["bio"] for q in sorted(o, key=lambda q: q["total"])][:2]
    for c in [c for c in pakai.values() if c not in dulu.values() and (c[1]["bio"] in juara or not o)]: nilai(*c)
    if bio_bawaan(p) and "biofilter" in juara + [None]: nilai_bawaan(p, folder, judul, o, tolak, th, kabar)
    o.sort(key=lambda q: q["total"]); return dict(peringkat=o, ditolak=tolak, tahun=th, tanggal=f"{datetime.date.today():%Y-%m-%d}")


def bio_bawaan(p): return p["limbah"]["jenis"] == "domestik" and 10 <= debit_harian(p) <= 50 and "biofilter" not in p["pilihan"]["tanpa"] and (not p["pilihan"]["bahan"] or "beton" in p["pilihan"]["bahan"])


def nilai_bawaan(p, folder, judul, o, tolak, th, kabar=None):
    """susunan bawaan program (dua baris bak beton) ikut diadu supaya bandingannya adil"""
    from . import proses, rab, struktur, tata
    nm = "Biofilter anaerob-aerob, susunan bawaan dua baris, beton"; q = copy.deepcopy(p); q["susunan"] = "bawaan"; q["tambahan"] = dict(sel=[], sekat=[], tutup=[], alat=[], pipa=[])
    try: h = proses.hitung(q); M = tata.bangun(q, h); S = struktur.hitung(q, M)
    except SystemExit as e: tolak.append((nm, str(e))); return
    g = [b["uraian"] for b in h["baris"] + S["baris"] if b["status"] == "PERIKSA"] + M.jar.log
    if g: tolak.append((nm, "; ".join(g[:2]))); return
    L, _ = rab.susun(q, h, M, S, folder, judul); N = rab.nilai(L); i = next(i for i, x in enumerate(L["Rekap"]["sel"]) if len(x) > 1 and str(x[1]).startswith("Total")); tot = N[("Rekap", i, 2)]; op = operasi(q, h, {"alat": M.alat}, None, tot * .25)
    o.append(dict(id="bawaan", nama=nm, bio="biofilter", bahan="beton", bangun=tot, operasi=op, tahun=sum(op.values()), total=tot + th * sum(op.values()), kaki=[round((M.luar[1] - M.luar[0]) / 1000 + 1.1, 1), round((M.luar[3] - M.luar[2]) / 1000 + .9, 1)], kwh=round(h["kwh"], 1), daya=round(h["daya"], 1), akhir={k: round(v, 1) for k, v in h["akhir"].items()}, lajur=1, motor=0, plus="Bentuk ringkas, gambar detailnya paling lengkap", minus="Galian lebih rumit", struktur=q["struktur"], tambahan=q["tambahan"], susunan="bawaan"))
    if kabar: kabar(o[-1])


def andai(p, folder, d):
    """hitung ulang dengan syarat yang mungkin bisa diubah user, supaya penghematannya terlihat dalam angka"""
    if not d["peringkat"]: return []
    J = d["peringkat"][0]; o = []; bio = {J["bio"], "biofilter"}
    def coba(kalau, ubah, kali=1, unit=1):
        q = copy.deepcopy(p); ubah(q); q["pilihan"]["tanpa"] = [b for b in BIOLOGI if b not in bio]; q["pilihan"]["bahan"] = list(dict.fromkeys([J["bahan"], "frp" if debit_harian(q) < 30 else "beton"]))
        try: r = cari(q, folder, maks=3)["peringkat"]
        except SystemExit: return
        if r: x = r[0]; b = J["total"] * kali - x["total"]; o.append(dict(kalau=kalau, hemat=b, hasil=f"yang termurah {x['nama']}, {_jt(x['bangun'])} untuk membangun dan {_jt(x['tahun'])} per tahun. " + (f"Lebih {'hemat' if b > 0 else 'mahal'} {_jt(abs(b))} dalam {d['tahun']} tahun" + (f" dibanding {unit} IPAL terpisah" if unit > 1 else "") + ".")))
    dom = p["limbah"]["jenis"] == "domestik" and not (p["baku_mutu_khusus"] or {}).get("batas"); t = baku.tujuan(p)
    if dom and t in ("drainase", "resapan"): coba("boleh dibuang ke badan air (sungai)", lambda q: q["buangan"].update(tujuan="badan air"))
    if dom and t != "kawasan": coba("ada jaringan limbah kawasan atau kota yang mau menerima", lambda q: q["buangan"].update(tujuan="jaringan kawasan"))
    n = p["debit"].get("jumlah_unit") or 1
    if n > 1: Q = debit_harian(p); coba(f"{n} unit digabung ke satu IPAL {_koma(Q * n)} m3/hari (belum termasuk pipa pengumpul dan lahan bersama)", lambda q: q["debit"].update(m3_hari=Q * n, orang=None, jam_umpan=20), n, n)
    return o


def _koma(v): return f"{v:g}".replace(".", ",")
def _jt(v): return "Rp" + f"{v / 1e6:,.{1 if v < 2e7 else 0}f}".replace(",", " ").replace(".", ",").replace(" ", ".") + " juta"
