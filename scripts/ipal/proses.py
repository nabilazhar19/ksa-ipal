"""Hitungan proses: dari data proyek ke ukuran bak, alat, dan perkiraan mutu keluar. Tiap angka dicatat sebagai baris
(kelompok, uraian, nilai, satuan, cara, batas, status) supaya bisa ditulis apa adanya di outline."""
import math
from . import baku

POLA = {
    "3shift": [.6, .5, .5, .5, .7, 1, 2, 2, 1, 1, 1, 1.6, 1.8, 1, 2, 2, 1, 1, 1.4, 1, .8, .8, 2, 1.6],
    "2shift": [0] * 6 + [1.5, 1.5, 1, 1, 1, 1.8, 1.8, 1, 2, 2, 1, 1, 1.6, 1, 1, 1.8, 0, 0],
    "kantor": [0] * 7 + [1.5, 1.5, 1, 1, 2, 2, 1, 1, 1.5, 1.5, .5] + [0] * 6,
    "hunian": [.2, .1, .1, .2, .8, 2, 2.4, 2, 1.3, 1, .8, 1, 1.1, .9, .8, 1, 1.5, 2, 1.8, 1.4, 1, .7, .4, .3],
    "rata": [1] * 24,
    "rumah sakit": [.5, .4, .4, .4, .6, 1, 1.7, 1.8, 1.6, 1.4, 1.3, 1.2, 1.2, 1.1, 1.1, 1.1, 1.2, 1.3, 1.2, 1, .9, .8, .7, .6],
    "restoran": [0] * 8 + [.5, .7, 1.2, 2.2, 2.6, 2, 1.2, .8, .9, 1.5, 2.6, 2.8, 2.2, 1.5, .8, .5],
}
# liter air limbah per orang per hari, titik awal kalau debit belum diukur
PEMAKAIAN = {"pabrik": 50, "kantor": 50, "hunian": 100, "sekolah": 40, "rumah sakit": 300, "hotel": 200, "restoran": 15}
G = 9.81
SISA_KLORIN = 1.0      # mg/l, batas atas buang ke drainase


def debit_harian(p):
    d = p["debit"]
    if d["m3_hari"]: return float(d["m3_hari"])
    if d["orang"]: return d["orang"] * (d["liter_orang_hari"] or 50) / 1000
    raise SystemExit("Debit harian atau jumlah orang belum ada di proyek.json.")


def simulasi_ekualisasi(Q, umpan, pola):
    """tampungan yang dibutuhkan (m3) dan debit puncak jam (m3/jam); 48 jam, hari kedua yang dipakai"""
    w = [q / sum(pola) * Q for q in pola]
    v = hi = 0.0
    for j in range(72):
        v = max(0.0, v + w[j % 24] - umpan)
        if j >= 24: hi = max(hi, v)
    return hi, max(w)


MOTOR = [.04, .06, .1, .2, .4, .75, 1.1, 1.5, 2.2, 3.0, 3.7, 5.5, 7.5, 11, 15, 18.5, 22, 30, 37, 45]
def motor(q): return next((x for x in MOTOR if x >= q), round(q))


def udara(Q, bod_hilang, nh_hilang, dalam, suhu, airlift=0):
    """-> (kg O2/hari, serapan, m3 udara/menit, tekanan mmAq). Puncak 1,5; alfa.F 0,6; DO 3 mg/l; cadangan 15%"""
    o2 = (Q * bod_hilang * 1.2 + Q * nh_hilang * 4.57) / 1000; cs = 14.62 - .3898 * suhu + .006969 * suhu ** 2 - .00005897 * suhu ** 3
    sotr = o2 * 1.5 / 24 / (.6 * (.95 * cs - 3) / 9.08 * 1.024 ** (suhu - 20)); sote = .055 * dalam
    return o2, sote, (sotr / (.2785 * sote) + airlift) * 1.15 / 60, (dalam + .35 + .30) * 1000


def daya_blower(ud, tek): return 101.325 * ud / 60 * 3.5 * ((tek * 9.80665 / 101325 + 1) ** .2857 - 1) / .45


def awal_mutu(m, batas):
    """parameter yang diikuti: empat yang utama, ditambah parameter lain yang punya batas dan data masuk"""
    return {q: float(m[q]) for q in ["BOD", "COD", "TSS", "NH3"] + [q for q in batas if q not in ("BOD", "COD", "TSS", "NH3", "coliform", "pH", "suhu")] if m.get(q) is not None}


def baris_mutu(b, k, awal, akhir, batas):
    for q in akhir: b(k, q, akhir[q], "mg/l", f"Masuk {awal[q]:g}; persen penyisihan asumsi", f"<= {batas[q]}" if q in batas else "", akhir[q] <= batas[q] if q in batas else None)
    for q in batas:
        if q not in akhir and q not in ("coliform", "pH", "suhu"): b(k, q, "belum ada data masuk", "", "Isi limbah.mutu dari hasil lab", f"<= {batas[q]}", False)


def hitung(p):
    if p["susunan"] != "bawaan": from .proses_bebas import hitung as f; return f(p)
    B = []  # baris hitungan
    def b(kel, ur, nilai, sat="", cara="", batas="", ok=None):
        B.append(dict(kelompok=kel, uraian=ur, nilai=round(nilai, 3) if isinstance(nilai, float) else nilai, satuan=sat, cara=cara, batas=batas, status="" if ok is None else "OK" if ok else "PERIKSA"))
        return nilai
    m = p["limbah"]["mutu"]; Q = debit_harian(p); jam = p["debit"]["jam_umpan"]; qf = Q / jam
    pilihan = [p["debit"]["pola_jam"]] if p["debit"]["pola_jam"] else [POLA["3shift"], POLA["2shift"]] if p["debit"]["pola"] == "belum tahu" else [POLA[p["debit"]["pola"]]]
    st = p["struktur"]; T, S = st["t_dinding"], st["t_sekat"]; U = p["ukuran"]
    if U.get("debit_umpan"): qf = U["debit_umpan"]
    batas, dasar_baku = baku.pilih(p)
    k = "Debit"
    b(k, "Debit rencana", Q, "m3/hari", "Data user" if p["debit"]["m3_hari"] else f"{p['debit']['orang']} orang x {p['debit']['liter_orang_hari'] or 50} liter")
    b(k, "Rentang susunan bak bawaan", Q, "m3/hari", "Di bawah 10 bandingkan tangki pabrikan, di atas 50 pakai dua jalur atau sistem lain", "10 sampai 50", 10 <= Q <= 50)
    b(k, "Umpan rata ke biologi", qf, "m3/jam", f"{Q:g} m3/hari dibagi {Q / qf:.0f} jam jalan pompa")
    butuh_eq, puncak = (max(q) for q in zip(*[simulasi_ekualisasi(Q, qf, w) for w in pilihan]))
    b(k, "Debit puncak jam", puncak, "m3/jam", f"Pola {p['debit']['pola'] if not p['debit']['pola_jam'] else 'dari user'}, jam tertinggi")

    # ---- elevasi (mm)
    E = dict(z_atas=1500, z_dasar=-1500, z_eq_atas=200, z_pn_atas=1000, air_proses=1200, air_aerob=1170, air_sed=1140, bibir_talang=1130, air_pn=800)
    E["air_gt"] = min(-50, round(p["pipa_masuk"]["dasar"] * 1000 / 10) * 10 + 50)
    E["air_eq"] = E["air_gt"] - 50
    E["z_gt"] = E["air_gt"] - 1250; E["z_eq"] = E["air_eq"] - 2700
    E.update(U.get("elevasi", {}))
    hp = (E["air_proses"] - E["z_dasar"]) / 1000

    # menit kontak klorin supaya bakteri lolos (rumus Collins, sisa klorin 1 mg/l), minimal 30 menit
    perlu_log = max(0, math.log10(m["coliform"] / (batas.get("coliform", 1000) * .75)) - 2.5)
    kontak = max(30, (10 ** (perlu_log / 3) - 1) / (.23 * SISA_KLORIN * .5)) if p["sistem"]["klorin"] else 0

    # ---- ukuran bak: coba beberapa lebar, ambil beton paling sedikit yang lolos semua syarat
    atas = lambda v, s=100: int(math.ceil(v / s - 1e-9) * s)
    calon = []
    for W in ([U["lebar"]] if U.get("lebar") else [2000, 2500, 3000]):
        w = W / 1000
        ps = U.get("presed") or max(600, atas(2.0 * qf / (w * hp) * 1000, 50))
        an = U.get("anaerob") or max(1200, atas(7.0 * qf / (w * hp * .96) * 1000))
        ae = U.get("aerob") or max(1200, atas(7.0 * qf / (w * (E["air_aerob"] - E["z_dasar"]) / 1000 * .97) * 1000))
        if not U.get("aerob"): ae = max(ae, ps + an - 600)      # dua sisi blok kanan sama panjang
        if not U.get("anaerob"): an = max(an, ae + 600 - ps)
        if ps + an != ae + 600: continue
        sed = U.get("sed") or max(2400, atas(1.5 * qf / 0.95 / w * 1000 + 1000), atas(max(butuh_eq * 1.25, qf * 1.5) / (w * (E["air_eq"] - E["z_eq"] - 400) / 1000) * 1000))
        gt = U.get("gt") or max(1000, atas(max(puncak, 0.1) * 0.6 / (w * (E["air_gt"] - E["z_gt"]) / 1000) * 1000, 50), atas(qf * 1.12 * kontak / 60 / ((w - .15) / 2 * (E["air_pn"] - E["z_dasar"]) / 1000) * 1000, 50))
        # kerucut 60/50 derajat harus selesai di bawah pelimpah
        if E["z_dasar"] + (sed - 1200) * math.tan(math.radians(50)) > E["air_sed"] - 250: continue
        L = gt + sed + ps + an + S + 4 * T; beton = L * (2 * W + 3 * T) * 250 + 3000 * T * (3 * L + 4 * 2 * W)
        rasio = L / (2 * W + 3 * T)
        lh = p["lahan"]
        if lh["panjang"] and lh["lebar"]:
            dl, dw = max(lh["panjang"], lh["lebar"]) * 1000, min(lh["panjang"], lh["lebar"]) * 1000
            if L + 1100 > dl or 2 * W + 3 * T + 900 > dw: beton *= 10     # tidak muat: hanya dipakai kalau tidak ada pilihan
        calon.append((beton * (1 + max(0, rasio - 3)), dict(W=W, gt=gt, sed=sed, ps=ps, an=an, ae=ae)))
    if not calon: raise SystemExit("Tidak ada ukuran bak yang lolos dengan susunan bawaan. Bagi dua jalur, atau pakai susunan bebas (references/bentuk-bebas.md).")
    D = min(calon, key=lambda c: c[0])[1]
    w = D["W"] / 1000; gt, sed, ps, an, ae = (D[q] / 1000 for q in ("gt", "sed", "ps", "an", "ae"))
    lh = p["lahan"]; Lx = gt + sed + ps + an + (S + 4 * T) / 1000; Ly = 2 * w + 3 * T / 1000
    if lh["panjang"] and lh["lebar"]:
        b("Lahan", "Ukuran luar dengan dudukan alat", f"{Lx + 1.1:.2f} x {Ly + .9:.2f}", "m", "Bak, dudukan blower, dan dudukan filter", f"{lh['panjang']} x {lh['lebar']}", max(lh["panjang"], lh["lebar"]) >= Lx + 1.1 and min(lh["panjang"], lh["lebar"]) >= Ly + .9)
    else: b("Lahan", "Ukuran luar dengan dudukan alat", f"{Lx + 1.1:.2f} x {Ly + .9:.2f}", "m", "Belum termasuk jalur orang 1 m di sekeliling")

    # ---- tiap bak
    k = "Pemisah lemak dan ekualisasi"
    vgt = gt * w * (E["air_gt"] - E["z_gt"]) / 1000 - (U.get("sekat_lemak") or 2) * .15 * gt * .75
    b(k, "Pemisah lemak, waktu tinggal di debit puncak", vgt / puncak * 60, "menit", f"{vgt:.2f} m3 dibagi {puncak:.2f} m3/jam", ">= 30", vgt / puncak * 60 >= 30)
    veq = sed * w * (E["air_eq"] - E["z_eq"] - 400) / 1000
    b(k, "Ekualisasi, tampungan yang dibutuhkan", butuh_eq, "m3", "Neraca masuk dan keluar per jam, hari kedua")
    b(k, "Ekualisasi, tampungan tersedia", veq, "m3", "Luas x (muka air tertinggi - dasar - 0,4 m)", f">= {butuh_eq:.1f}", veq >= butuh_eq)
    k = "Biologi"
    vps = ps * w * hp * .97
    b(k, "Pra-sedimentasi, waktu tinggal", vps / qf, "jam", f"{vps:.2f} m3", "acuan 2", vps / qf >= 1.95)
    b(k, "Pra-sedimentasi, beban permukaan", qf / (ps * w), "m/jam", "Umpan dibagi luas", "<= 2", qf / (ps * w) <= 2)
    van = an * w * hp * .955; vae = (ae * w * (E["air_aerob"] - E["z_dasar"]) / 1000) * .97
    b(k, "Anaerob, waktu tinggal", van / qf, "jam", f"{van:.2f} m3, volume kotor termasuk media", ">= 6", van / qf >= 6)
    b(k, "Aerasi, waktu tinggal", vae / qf, "jam", f"{vae:.2f} m3, volume kotor termasuk media", ">= 6", vae / qf >= 6)

    # ---- mutu keluar: persen penyisihan (asumsi, dibuktikan dengan uji lab saat jalan)
    fp, fk = p["sistem"]["filter_pasir"], p["sistem"]["filter_karbon"]
    tahap = [("Pemisah lemak", dict(minyak=.5)), ("Pra-sedimentasi", dict(BOD=.2, COD=.2, TSS=.4, minyak=.3)), ("Biofilter anaerob", dict(BOD=.5, COD=.5, TSS=.4, minyak=.4)), ("Biofilter aerob dan sedimentasi", dict(BOD=.8, COD=.7, TSS=.7, NH3=.65, minyak=.6))]
    TP, TK = ("Filter pasir", dict(BOD=.35, COD=.3, TSS=.65, NH3=0)), ("Filter karbon", dict(BOD=.25, COD=.3, TSS=.1, NH3=0))
    awal = awal_mutu(m, batas)
    for u in p["sistem"]["unit_depan"]:      # unit tambahan di depan (limbah non-domestik) membawa persen sendiri dari uji jar atau vendor
        tahap.insert(0 if not [t for t in tahap if t[0].startswith("*")] else sum(t[0].startswith("*") for t in tahap), ("*" + u["nama"], u.get("sisih", {})))
    def jalan(t):
        s, r = dict(awal), []
        for n, h in t:
            s = {q: s[q] * (1 - h.get(q, 0)) for q in s}; r.append((n.lstrip("*"), {q: round(v, 1) for q, v in s.items()}))
        return s, r
    lolos = lambda s: all(s[q] <= batas[q] * 0.9 for q in s if q in batas)
    pakai_p = fp is True or (fp == "auto"); pakai_k = fk is True
    if fp == "auto" and batas and lolos(jalan(tahap)[0]) and p["buangan"]["tujuan"] not in ("drainase", "irigasi"): pakai_p = False
    if fk == "auto": pakai_k = pakai_p and not (batas and lolos(jalan(tahap + [TP])[0]))
    akhir, urut = jalan(tahap + ([TP] if pakai_p else []) + ([TK] if pakai_k else []))
    k = "Mutu keluar (perkiraan)"
    baris_mutu(b, k, awal, akhir, batas)
    bm = None
    if "BOD" in batas:
        bm = batas["BOD"] * awal["BOD"] / akhir["BOD"]
        b(k, "BOD masuk paling tinggi yang masih lolos", bm, "mg/l", "Di atas ini batas BOD terlampaui; cek dengan uji lab", f"> {awal['BOD']:g}", bm > awal["BOD"])
    nh = awal["NH3"]
    b(k, "Alkalinitas sisa sesudah nitrifikasi", m["alkalinitas"] - 7.14 * (nh - akhir["NH3"]), "mg/l", "Masuk - 7,14 x amonia yang hilang", ">= 50", m["alkalinitas"] - 7.14 * (nh - akhir["NH3"]) >= 50)
    k = "Kecocokan biologi"
    b(k, "Rasio BOD/COD masuk", awal["BOD"] / awal["COD"], "", "Rendah berarti sulit diurai bakteri", ">= 0,3", awal["BOD"] / awal["COD"] >= .3)
    b(k, "pH masuk", float(m["pH"]), "", "Di luar rentang perlu netralisasi", "6 sampai 9", 6 <= m["pH"] <= 9 or any("netral" in u["nama"].lower() for u in p["sistem"]["unit_depan"]))
    b(k, "Minyak masuk biologi", float(m["minyak"]), "mg/l", "Di atas batas perlu pemisah minyak atau flotasi", "<= 100", m["minyak"] <= 100 or any("minyak" in u["nama"].lower() or "flot" in u["nama"].lower() for u in p["sistem"]["unit_depan"]))
    if p["limbah"]["racun"]: b(k, "Bahan beracun buat bakteri", ", ".join(p["limbah"]["racun"]), "", "Harus dihilangkan sebelum biologi", "tidak ada", False)

    # ---- media dan udara
    ma = an * w * 1.2; me = ae * w * 1.2; sebelum = dict(urut)
    ban, bae = sebelum["Pra-sedimentasi"]["BOD"], sebelum["Biofilter anaerob"]["BOD"]
    k = "Media dan udara"
    b(k, "Media sarang tawon anaerob", ma, "m3", "2 lapis modul 100 x 60 x 60 cm, 225 m2/m3")
    b(k, "Media sarang tawon aerasi", me, "m3", "2 lapis modul 100 x 60 x 60 cm, 225 m2/m3")
    b(k, "Beban BOD aerasi per luas media", Q * bae / (me * 225), "g/m2 hari", f"BOD masuk aerasi {bae:g} mg/l", "<= 30", Q * bae / (me * 225) <= 30)
    b(k, "Beban BOD aerasi per volume bak", Q * bae / 1000 / vae, "kg/m3 hari", "", "<= 1,0", Q * bae / 1000 / vae <= 1.0)
    dal = (E["air_aerob"] - E["z_dasar"]) / 1000 - .04; sh = m["suhu"]
    o2, sote, ud, tek = udara(Q, bae - sebelum["Biofilter aerob dan sedimentasi"]["BOD"], nh * .65, dal, sh, 4)
    nd = max(4, 2 * math.ceil(max(ud * 60 / 5, ae * w * 1.6) / 2)); nd += nd % 2
    b(k, "Kebutuhan oksigen", o2, "kg/hari", "1,2 x BOD hilang + 4,57 x amonia hilang")
    b(k, "Udara blower", ud, "m3/menit", f"Puncak 1,5; alfa.F 0,6; DO 3; serapan {sote * 100:.1f}%; airlift 4 m3/jam; cadangan 15%")
    b(k, "Tekanan blower", tek, "mmAq", "Kedalaman diffuser + rugi pipa + diffuser kotor")
    b(k, "Diffuser 9 inci", nd, "buah", f"{ud * 60 / nd:.1f} m3/jam tiap buah", "1 sampai 6", 1 <= ud * 60 / nd <= 6)
    ps_kw = daya_blower(ud, tek); bl = dict(udara=round(ud, 2), tekanan=round(tek, -1), kw=motor(max(.75, ps_kw * 1.15)))
    b(k, "Motor blower", bl["kw"], "kW", f"Daya poros {ps_kw:.2f} kW x 1,15, efisiensi total 45%")

    k = "Sedimentasi"
    A = w * (sed - 1.0); b(k, "Beban permukaan termasuk lumpur balik", qf * 1.5 / A, "m/jam", f"Luas tenang {A:.2f} m2, balik 50%", "0,5 sampai 1,5", qf * 1.5 / A <= 1.5)
    x2 = (sed - 1.2); vol_k = w * sed * (E["air_sed"] - E["z_dasar"]) / 1000
    isian = _isian_kerucut(D["W"], D["sed"]); vs = vol_k - isian
    b(k, "Waktu tinggal", vs / qf, "jam", f"{vs:.2f} m3 di atas kerucut", ">= 2", vs / qf >= 2)
    b(k, "Tube settler", w * (sed - 1.0), "m2", "PVC 60 derajat, tinggi 0,87 m")
    lum = (Q * (m["TSS"] * .4) / 1000 * .6 + Q * (ban - bae) / 1000 * .1 + Q * (bae - 0) / 1000 * .4)
    b(k, "Lumpur kering", lum, "kg/hari", "Endapan awal 40% tercerna + tumbuh bakteri")
    cad = ps * w * .6 + an * w * .3; hari = cad / (lum / .04 / 1000)
    b(k, "Sedot lumpur", hari, "hari sekali", f"Ruang lumpur {cad:.2f} m3 pada 4% padatan, bak anaerob lewat pipa hisap")

    k = "Filter dan disinfeksi"; qfil = qf * 1.12
    fl = next(((d, h) for d, h in [(.257, 1.375), (.334, 1.375), (.41, 1.65), (.533, 1.575), (.61, 1.83), (.77, 1.83), (.92, 1.83)] if qfil / (math.pi * d * d / 4) <= 13.0 and (not pakai_k or math.pi * d * d / 4 * 1.05 * 60 / qfil >= 5)), (1.07, 1.83))
    af = math.pi * fl[0] ** 2 / 4; bw = 35 * af
    if pakai_p:
        b(k, "Tabung filter", f"{fl[0] * 1000:.0f} x {fl[1] * 1000:.0f}", "mm", f"FRP pabrikan, {qfil:.2f} m3/jam")
        b(k, "Kecepatan saring", qfil / af, "m/jam", "", "<= 20", qfil / af <= 20)
        if pakai_k: b(k, "Waktu kontak karbon", af * 1.05 * 60 / qfil, "menit", "Tinggi karbon 1,05 m", ">= 5", af * 1.05 * 60 / qfil >= 4.95)
        b(k, "Debit cuci balik", bw, "m3/jam", "35 m/jam selama 10 menit")
    vpn = gt * (w - S / 1000) / 2 * (E["air_pn"] - E["z_dasar"]) / 1000
    b(k, "Kontak klorin di penampung 2", vpn / (qfil if pakai_p else qf) * 60, "menit", f"{vpn:.2f} m3", ">= 30", vpn / (qfil if pakai_p else qf) * 60 >= 30)
    dosis = 8 * Q / 1000; b(k, "Klorin aktif", dosis, "kg/hari", "Dosis 8 mg/l"); b(k, "Kaporit cair 10%", dosis / .116, "liter/hari", "116 g klorin per liter, tangki 200 liter")
    # bakteri: dua log di biologi, setengah log di filter, sisanya klorin (Collins)
    n0 = m["coliform"]; ct = SISA_KLORIN * vpn / (qfil if pakai_p else qf) * 60; nl = 2 + (.5 if pakai_p else 0) + 3 * math.log10(1 + .23 * ct * .5)
    b(k, "Fecal coliform keluar", n0 / 10 ** nl, "per 100 ml", f"Penyisihan {nl:.1f} log, sisa klorin 1 mg/l", f"<= {batas['coliform']}" if "coliform" in batas else "", n0 / 10 ** nl <= batas["coliform"] if "coliform" in batas else None)

    # ---- pompa
    k = "Pompa"
    hw = lambda q, d, l: 10.67 * l * (q / 3600) ** 1.852 / (130 ** 1.852 * d ** 4.87)
    heq = (2150 - E["z_eq"] - 400) / 1000 + hw(max(6, 2 * qf), .053, 18) + .5
    peq = dict(debit=max(6.0, round(2 * qf, 1)), head=round(heq, 1), kw=.4 if qf <= 3 else .75)
    b(k, "Pompa ekualisasi", peq["debit"], "m3/jam", f"Head {heq:.1f} m, kelebihan dibalikkan lewat cabang; cek ke kurva pompa yang dibeli", f">= {1.3 * qf:.1f}", peq["debit"] >= 1.3 * qf)
    hfil = 1.6 + 8 + 2.5 + hw(qfil, .043, 8)
    pf = dict(debit=round(qfil, 1), head=round(hfil, 1), kw=motor(max(.75, qfil / 3600 * hfil * 9.81 / .3 * 1.15)), cuci=round(bw, 1))
    if pakai_p: b(k, "Pompa filter", pf["debit"], "m3/jam", f"Head {hfil:.1f} m termasuk filter kotor 8 m")
    ve = _vnotch(qf); b(k, "Tinggi air di V-notch 60 derajat", ve, "mm", "K = 8/15 x 0,585 x akar(2g) x tan 30; setel dua ball valve sampai mistar di angka ini")
    # ---- listrik
    beban = [("P-101", "Pompa ekualisasi", peq["kw"], 1, 1, Q / peq["debit"] if peq["debit"] else 0), ("B-101", "Blower", bl["kw"], p["sistem"]["blower_jalan"], p["sistem"]["blower_cadangan"], 24.0)]
    beban[0] = beban[0][:5] + (float(jam),)
    if pakai_p: beban.append(("P-301", "Pompa filter", pf["kw"], 1, 1, Q / qfil))
    if p["sistem"]["klorin"]: beban.append(("P-401", "Pompa dosing", .05, 1, 1, Q / qfil))
    for i, u in enumerate(p["sistem"]["unit_depan"]):
        if u.get("aduk"): beban.append((f"MX-U{i + 1}", f"Pengaduk {u['nama']}", u.get("kw", .75), 1, 0, float(jam)))
        for j, z in enumerate(u.get("dosing", [])): beban.append((f"D-U{i + 1}{j + 1}", f"Dosing {z}", .05, 1, 0, float(jam)))
    k = "Listrik"; daya = sum(q[2] * q[3] for q in beban) / .8 + .3; kwh = sum(q[2] * q[3] * q[5] * .75 for q in beban)
    b(k, "Daya jalan bersamaan", daya, "kVA", "Motor jalan dibagi faktor daya 0,8 + lampu", f"<= {p['listrik']['daya_tersedia_kw']}" if p["listrik"]["daya_tersedia_kw"] else "", daya <= p["listrik"]["daya_tersedia_kw"] if p["listrik"]["daya_tersedia_kw"] else None)
    b(k, "Energi", kwh, "kWh/hari", "Beban motor 75%")
    return dict(baris=B, D=D, E=E, Q=Q, qf=qf, qfil=qfil, puncak=puncak, urut=urut, awal=awal, akhir=akhir, batas=batas, dasar_baku=dasar_baku, bod_maks=bm,
                pasir=pakai_p, karbon=pakai_k, filter=fl, blower=bl, pompa_eq=peq, pompa_filter=pf, diffuser=nd, vnotch=ve, beban=beban, daya=daya, kwh=kwh,
                media=(ma, me), vol=dict(gt=vgt, eq=veq, ps=vps, an=van, ae=vae, sed=vs, pn=vpn), luar=(Lx, Ly), kerucut=isian, sekat_lemak=U.get("sekat_lemak") or 2)


def _vnotch(q):
    return ((q / 3600) / (8 / 15 * .585 * math.sqrt(2 * G) * math.tan(math.radians(30)))) ** .4 * 1000


def _isian_kerucut(W, L, n=40):
    """volume isian di bawah muka kerucut: tiga sisi 60 derajat, sisi masuk 50 derajat; titik kumpul 40 x 40 cm"""
    t6, t5 = math.tan(math.radians(60)), math.tan(math.radians(50)); y0 = W / 2 - 200; y1 = W / 2 + 200; v = 0
    for i in range(n):
        x = (i + .5) * L / n
        for j in range(n):
            y = (j + .5) * W / n
            v += max(0, (800 - x) * t6, (x - 1200) * t5, (y0 - y) * t6, (y - y1) * t6)
    return v * L * W / n / n / 1e9
