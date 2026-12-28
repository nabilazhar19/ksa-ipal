"""Hitungan untuk susunan bebas: bak apa pun yang ditulis di tambahan.sel, urut sesuai aliran. Tiap sel punya "fungsi" dan boleh
membawa persen penyisihan sendiri ("sisih") dari uji jar, uji pilot, atau data vendor."""
import math
from . import baku, tangki
from .proses import POLA, debit_harian, simulasi_ekualisasi, udara, daya_blower, motor, awal_mutu, baris_mutu, SISA_KLORIN

# fungsi: (persen penyisihan bawaan, waktu tinggal minimal jam, beban permukaan maksimal m/jam)
FUNGSI = {
    "pemisah_minyak": (dict(minyak=.7, TSS=.1), .5, None), "ekualisasi": ({}, 4, None), "netralisasi": ({}, .3, None), "koagulasi": ({}, .05, None), "flokulasi": ({}, .33, None),
    "pengendap_kimia": (dict(TSS=.7, COD=.35, BOD=.3, minyak=.4), 2, 1.5), "flotasi": (dict(TSS=.6, minyak=.8, COD=.3, BOD=.25), .4, 8), "prasedimentasi": (dict(BOD=.2, COD=.2, TSS=.4, minyak=.3), 2, 2),
    "anaerob": (dict(BOD=.5, COD=.5, TSS=.4, minyak=.4), 6, None), "anoksik": (dict(BOD=.1, COD=.1), 1.5, None), "aerasi": (dict(BOD=.8, COD=.7, NH3=.65, minyak=.6), 6, None), "sedimentasi": (dict(TSS=.7), 2, 1.5),
    "membran": (dict(TSS=.95, BOD=.5, COD=.3), .5, None), "lahan_basah": (dict(BOD=.6, COD=.5, TSS=.6, NH3=.3), 48, None), "filter": (dict(BOD=.35, COD=.3, TSS=.65), .1, None), "karbon": (dict(BOD=.25, COD=.3, TSS=.1), .08, None),
    
    "saringan": (dict(TSS=.05), .01, None), "bak_pasir": (dict(TSS=.1), .05, 25), "septik": (dict(BOD=.35, COD=.35, TSS=.55, minyak=.5), 24, None), "uasb": (dict(BOD=.7, COD=.65, TSS=.5, minyak=.4), 8, .7), "abr": (dict(BOD=.7, COD=.65, TSS=.7, minyak=.5), 24, None),
    "lumpur_aktif": (dict(BOD=.93, COD=.83, NH3=.85, minyak=.8), 15, None), "mbbr": (dict(BOD=.88, COD=.77, NH3=.6, minyak=.65), 3, None), "sbr": (dict(BOD=.94, COD=.84, NH3=.85, TSS=.9, minyak=.8), 15, None), "mbr": (dict(BOD=.97, COD=.9, NH3=.92, TSS=.98, minyak=.9), 5, None), "oksidasi": (dict(COD=.4, BOD=.2), .5, None),
    "disinfeksi": ({}, .5, None), "uv": ({}, 0, None), "penampung": ({}, 0, None), "lumpur": ({}, 0, None), "lainnya": ({}, 0, None)}
AERASI = ("aerasi", "lumpur_aktif", "mbbr", "sbr", "mbr", "membran")
# beban BOD paling tinggi per volume (kg/m3 hari): aerasi panjang dan SBR 0,24 (pedoman Ontario), MBR dari F/M 0,15 x 8 g/l, biofilter patokan lama program
BEBAN = {"aerasi": 1.0, "lumpur_aktif": .24, "sbr": .24, "mbr": 1.2}
MEDIA_APUNG = 500          # m2/m3
FLUKS = 15                 # liter/m2 jam, fluks membran rata-rata
# mutu terbaik yang masih masuk akal di tiap tingkat pengolahan (mg/l). Persen penyisihan tidak boleh membuat angka lebih rendah dari ini.
LANTAI = {"biologi": dict(BOD=10, COD=35, TSS=12, NH3=2, minyak=2), "filter": dict(BOD=5, COD=25, TSS=5, NH3=2, minyak=1), "membran": dict(BOD=4, COD=20, TSS=2, NH3=1, minyak=1)}
YIELD = {"aerasi": .4, "mbbr": .5, "lumpur_aktif": .45, "sbr": .45, "mbr": .35, "membran": .35, "anaerob": .1, "uasb": .1, "abr": .1, "septik": .15}      # kg lumpur kering per kg BOD hilang


def luas_media(c):
    """luas permukaan media sebuah bak (m2)"""
    m = c.get("media")
    if not m: return 0
    m = m if isinstance(m, dict) else {}
    if m.get("apung"): return tangki.isi(c) * m["apung"] * MEDIA_APUNG
    return (m.get("x1", c["x1"]) - m.get("x0", c["x0"])) * (c["y1"] - c["y0"]) / 1e6 * .6 * m.get("lapis", 2) * 225 * (.85 if c.get("bentuk") == "rebah" else 1)


def turun(s, sis, tingkat, cod0):
    """mutu sesudah satu unit, dibatasi mutu terbaik yang masuk akal"""
    lt = dict(LANTAI.get(tingkat, {})); lt["COD"] = max(lt.get("COD", 0), .04 * cod0) if lt else 0
    return {k: min(x, max(x * (1 - sis.get(k, 0)), lt.get(k, 0))) for k, x in s.items()}


def hitung(p):
    B = []
    def b(kel, ur, nilai, sat="", cara="", batas="", ok=None): B.append(dict(kelompok=kel, uraian=ur, nilai=round(nilai, 3) if isinstance(nilai, float) else nilai, satuan=sat, cara=cara, batas=batas, status="" if ok is None else "OK" if ok else "PERIKSA")); return nilai
    m = p["limbah"]["mutu"]; Q = debit_harian(p); jam = p["debit"]["jam_umpan"]; qf = p["ukuran"].get("debit_umpan") or Q / jam; batas, dasar = baku.pilih(p)
    w = [p["debit"]["pola_jam"]] if p["debit"]["pola_jam"] else [POLA["3shift"], POLA["2shift"]] if p["debit"]["pola"] == "belum tahu" else [POLA[p["debit"]["pola"]]]; butuh, puncak = (max(q) for q in zip(*[simulasi_ekualisasi(Q, qf, x) for x in w]))
    b("Debit", "Debit rencana", Q, "m3/hari", "Data user"); b("Debit", "Umpan rata", qf, "m3/jam", f"Dibagi {Q / qf:.0f} jam"); b("Debit", "Debit puncak jam", puncak, "m3/jam", "Pola " + ("dari user" if p["debit"]["pola_jam"] else p["debit"]["pola"]))
    awal = awal_mutu(m, batas); s = dict(awal); urut = []; vol = {}; aer = []; sudah_eq = False; kontak = 0; lj = max([c.get("lajur", 1) for c in p["tambahan"]["sel"]] or [1]); tingkat = None; biakan = False; lumpur = 0.0; simpan = 0.0; Q1 = Q / lj; qf_, puncak_ = qf / lj, puncak / lj
    if lj > 1: b("Debit", "Jumlah jalur sejajar", lj, "jalur", "Debit dibagi rata; bak di bawah ini dihitung untuk satu jalur")
    for c in p["tambahan"]["sel"]:
        f = c.get("fungsi", "lainnya")
        if c.get("lajur", 1) > 1: vol[c["id"]] = tangki.isi(c); continue      # kembaran jalur pertama
        if f not in FUNGSI: raise SystemExit(f"Fungsi bak '{f}' tidak dikenal. Pilihan: {', '.join(FUNGSI)}")
        sis, tmin, beb = FUNGSI[f]; sis = {**sis, **({"TSS": .9} if f == "sedimentasi" and biakan else {}), **c.get("sisih", {})}; lu = tangki.luas(c); v = vol[c["id"]] = tangki.isi(c); q = qf_ if sudah_eq else puncak_; n = c.get("jalur", 1); biakan = f == "lumpur_aktif" or biakan and f != "sedimentasi"
        if f == "ekualisasi": pakai = v - tangki.isi(c, c["dasar"] + 400); b(c["nama"], "Tampungan tersedia", pakai, "m3", "Isi bak di atas sisa air pompa 0,4 m", f">= {butuh / lj:.1f}", pakai >= butuh / lj); sudah_eq = True
        elif tmin and f != "lumpur": t = v * n / q; b(c["nama"], "Waktu tinggal", t, "jam", f"{v:.2f} m3" + (f" x {n} jalur" if n > 1 else "") + f" dibagi {q:.2f} m3/jam", f">= {tmin:g}".replace(".", ","), t >= tmin)
        if beb: k = q * (1.5 if f == "sedimentasi" else 1) / lu / n; b(c["nama"], "Beban permukaan", k, "m/jam", "Termasuk lumpur balik 50%" if f == "sedimentasi" else "Debit dibagi luas", f"<= {beb:g}".replace(".", ","), k <= beb)
        if f == "disinfeksi": kontak = v / q * 60
        lama = dict(s); tingkat = "membran" if f in ("membran", "mbr") else "filter" if f in ("filter", "karbon") and tingkat != "membran" else "biologi" if f in YIELD and tingkat is None else tingkat; s = turun(s, sis, tingkat, awal["COD"]); hl = Q1 * max(0, lama["BOD"] - s["BOD"]) / 1000; bod = Q1 * lama["BOD"] / 1000
        if f in YIELD: lumpur += hl * YIELD[f]
        if f in ("prasedimentasi", "pengendap_kimia", "flotasi", "septik", "abr", "uasb"): lumpur += Q1 * max(0, lama["TSS"] - s["TSS"]) / 1000 * (.6 if f in ("septik", "abr", "uasb") else 1.3 if f == "pengendap_kimia" else 1)
        if f == "lumpur": simpan += v
        if f in BEBAN: x = bod / (v * n); b(c["nama"], "Beban BOD per volume", x, "kg/m3 hari", f"BOD masuk {lama['BOD']:.0f} mg/l", f"<= {BEBAN[f]:g}".replace(".", ","), x <= BEBAN[f])
        if f in ("lumpur_aktif", "sbr"): x = bod / (v * n) / 3.5; b(c["nama"], "Makanan dibanding bakteri (F/M)", x, "per hari", "Lumpur 3,5 g/l", "0,03 sampai 0,15", .03 <= x <= .15)
        if f == "sbr" and n < 2 and not sudah_eq: b(c["nama"], "Tampungan selama SBR mengendap", "tidak ada", "", "Pasang ekualisasi di depan atau dua bak bergantian", "ada", False)
        A_ = luas_media(c) * n
        if A_ and f in ("aerasi", "mbbr"): x = bod * 1000 / A_; mx = 7.5 if f == "mbbr" else 5 if sis["NH3"] > .7 else 15; b(c["nama"], "Beban BOD per luas media", x, "g/m2 hari", f"Luas media {A_:.0f} m2" + (", rendah supaya amonia ikut turun" if mx == 5 else ""), f"<= {mx:g}".replace(".", ","), x <= mx)
        elif f == "mbbr": b(c["nama"], "Media bergerak", "belum ada", "", 'Isi "media": {"apung": 0.4}', "ada", False)
        if A_ and f == "mbbr": x = Q1 * max(0, lama["NH3"] - s["NH3"]) / A_; b(c["nama"], "Beban amonia per luas media", x, "g/m2 hari", "Laju nitrifikasi di DO 3 mg/l, sisa media sesudah dipakai BOD", "<= 0,8", x <= .8 * (1 if sis["NH3"] <= .7 else max(.01, 1 - bod * 1000 / A_ / 7.5)))
        if f == "uasb": x = Q1 * lama["COD"] / 1000 / (v * n); b(c["nama"], "Beban COD per volume", x, "kg/m3 hari", f"COD masuk {lama['COD']:.0f} mg/l", "<= 5,0", x <= 5); b(c["nama"], "COD masuk cukup pekat", lama["COD"], "mg/l", "Air encer tidak membentuk lumpur butiran", ">= 500", lama["COD"] >= 500)
        if f == "lahan_basah": x = Q1 * math.log(max(1.01, lama["BOD"] / max(1, s["BOD"]))) / .15; b(c["nama"], "Luas lahan basah", lu * n, "m2", "Q x ln(masuk/keluar) dibagi 0,15 m/hari", f">= {x:.0f}", lu * n >= x)
        if any(sis.values()): urut.append((c["nama"], {k: round(x, 1) for k, x in s.items()}))
        if f in AERASI and c.get("diffuser", True): aer.append((c, lama, dict(s), v))
    for a in p["tambahan"]["alat"]:      # alat yang mengolah air di luar bak: filter tabung, flotasi, membran rakitan
        if a.get("sisih") and a.get("lajur", 1) == 1: s = turun(s, a["sisih"], tingkat if tingkat == "membran" or not tingkat else "filter", awal["COD"]); urut.append((a["nama"], {k: round(x, 1) for k, x in s.items()}))
    baris_mutu(b, "Mutu keluar (perkiraan)", awal, s, batas); bm = batas["BOD"] * awal["BOD"] / s["BOD"] if batas.get("BOD") and s.get("BOD") else None
    if bm: b("Mutu keluar (perkiraan)", "BOD masuk paling tinggi yang masih lolos", bm, "mg/l", "Di atas ini batas BOD terlampaui; cek dengan uji lab", f"> {awal['BOD']:g}", bm > awal["BOD"])
    if "coliform" in batas:
        nl = 2 + 3 * math.log10(1 + .23 * SISA_KLORIN * kontak * .5); b("Mutu keluar (perkiraan)", "Fecal coliform keluar", m["coliform"] / 10 ** nl, "per 100 ml", f"Penyisihan {nl:.1f} log, kontak {kontak:.0f} menit", f"<= {batas['coliform']}", m["coliform"] / 10 ** nl <= batas["coliform"])
    k = "Kecocokan biologi"; b(k, "Rasio BOD/COD masuk", awal["BOD"] / awal["COD"], "", "Rendah berarti sulit diurai bakteri" if any(c.get("fungsi") in YIELD for c in p["tambahan"]["sel"]) else "Rangkaian ini tidak memakai bakteri", ">= 0,3", awal["BOD"] / awal["COD"] >= .3 or bool(p["limbah"].get("uji_urai")) or not any(c.get("fungsi") in YIELD for c in p["tambahan"]["sel"])); ph = any(c.get("fungsi") == "netralisasi" for c in p["tambahan"]["sel"]); b(k, "pH masuk", float(m["pH"]), "", "Sudah ada netralisasi" if ph else "Di luar rentang perlu netralisasi", "6 sampai 9", ph or 6 <= m["pH"] <= 9)
    if p["limbah"]["racun"]: b(k, "Bahan beracun buat bakteri", ", ".join(p["limbah"]["racun"]), "", "Buktikan sudah hilang sebelum biologi", "tidak ada", bool(p["limbah"].get("racun_ditangani")))
    nh = sum(max(0, a["NH3"] - z["NH3"]) for _, a, z, _ in aer); alk = m.get("alkalinitas")
    if nh and alk: b(k, "Alkalinitas sisa sesudah nitrifikasi", alk - 7.14 * nh, "mg/l", f"Masuk {alk:g}, dipakai 7,14 x amonia {nh:.0f} mg/l", ">= 50", alk - 7.14 * nh >= 50 or any("alkali" in a["nama"].lower() for a in p["tambahan"]["alat"]))
    if p["limbah"]["jenis"] != "domestik" and aer: tn = m.get("TN") or m["NH3"] * 1.5; bb = max(a["BOD"] for _, a, _, _ in aer); b(k, "Nitrogen untuk bakteri", tn, "mg/l", "BOD : N = 100 : 5 di bak aerasi; " + ("TN dari lab" if m.get("TN") else "TN ditaksir 1,5 x amonia"), f">= {bb * .05:.0f}", tn >= bb * .05 or any("nutrisi" in a["nama"].lower() for a in p["tambahan"]["alat"]))
    bl = None
    if aer:
        T = [udara(Q1, max(0, a["BOD"] - z["BOD"]), max(0, a["NH3"] - z["NH3"]), ((c["air"] - c["dasar"]) / 1000 - .04), m["suhu"]) for c, a, z, _ in aer]
        for i, (c, *_) in enumerate(aer):      # gelembung kasar untuk membilas membran, 0,3 m3/jam tiap m2
            if c.get("fungsi") in ("mbr", "membran"): t = list(T[i]); t[2] += Q1 / 24 * 1000 / FLUKS * .3 / 60; T[i] = tuple(t)
            if c.get("fungsi") == "sbr": t = list(T[i]); t[2] *= 24 / 14; T[i] = tuple(t)      # udara hanya jalan 14 dari 24 jam
        ud = sum(t[2] for t in T) * lj; tek = max(t[3] for t in T); kw = daya_blower(ud, tek); kecil = ud < .3; bl = dict(udara=round(ud, 3), tekanan=round(tek, -1), kw=motor(max(.04 if kecil else .75, kw * 1.15)))
        for (c, a, z, v), t in zip(aer, T): b(c["nama"], "Kebutuhan oksigen", t[0], "kg/hari", "1,2 x BOD hilang + 4,57 x amonia hilang")
        b("Udara", "Udara blower", ud * (1000 if kecil else 1), "L/menit" if kecil else "m3/menit", "Puncak 1,5; alfa.F 0,6; DO 3; cadangan 15%" + (f"; {lj} jalur" if lj > 1 else "")); b("Udara", "Tekanan blower", tek, "mmAq", "Kedalaman + rugi pipa + diffuser kotor")
        ada = [a for a in p["tambahan"]["alat"] if a.get("bq") == "blower"]; kv = sorted(ada[0]["kurva"]) if ada and ada[0].get("kurva") else None; jl = ada[0].get("jalan", 1) if ada else 1
        if kv:      # kurva pabrik [[mmAq, liter/menit], ...] lebih dipercaya daripada taksiran motor
            dp = next((u[1] + (v_[1] - u[1]) * (tek - u[0]) / (v_[0] - u[0]) for u, v_ in zip(kv, kv[1:]) if u[0] <= tek <= v_[0]), kv[0][1] if tek < kv[0][0] else 0) * jl; b("Udara", f"Udara dari {ada[0]['nama']}", float(dp), "L/menit", f"Kurva pabrik di {tek:.0f} mmAq" + (f", {jl} unit jalan" if jl > 1 else ""), f">= {ud * 1000:.0f}", dp >= ud * 1000); b("Udara", "Tekanan kerja blower", tek, "mmAq", "Batas kurva pabrik", f"<= {kv[-1][0]:g}", tek <= kv[-1][0])
        else: b("Udara", "Motor blower minimal", bl["kw"], "kW", f"Daya poros {kw:.2f} kW x 1,15"); b("Udara", "Blower di daftar alat", float(ada[0]["kw"] * jl) if ada else "belum ada", "kW" if ada else "", "Cocokkan lagi dengan kurva pabrik", f">= {bl['kw']}", bool(ada) and ada[0]["kw"] * jl >= bl["kw"] * .98)
        am = [a for a in p["tambahan"]["alat"] if a.get("bq") == "membran"]
        if any(c.get("fungsi") in ("mbr", "membran") for c, *_ in aer): x = Q / 24 * 1000 / FLUKS; luas_m = sum(a["jumlah"] * a.get("m2", 1) for a in am); b("Membran", "Luas membran", float(luas_m), "m2", f"Fluks {FLUKS} liter/m2 jam", f">= {x:.0f}", luas_m >= x)
    lumpur *= lj; simpan *= lj; vl = lumpur / 15 if lumpur else 0      # 1,5 persen padatan
    if lumpur: b("Lumpur", "Lumpur kering", lumpur, "kg/hari", "Dari BOD dan TSS yang hilang"); b("Lumpur", "Lumpur basah yang disedot", vl * 30, "m3/bulan", "Padatan 1,5%" + (f"; bak lumpur {simpan:.1f} m3 penuh dalam {simpan / vl:.0f} hari" if simpan else "; ditahan di bak pengendap, padatan naik jadi 3 sampai 4% kalau disedot jarang"))
    beban = [(a["kode"], a["nama"], a["kw"], a.get("jalan", 1), a.get("jumlah", 1) - a.get("jalan", 1), float(a.get("jam", 24))) for a in p["tambahan"]["alat"] if a.get("kw")]; daya = sum(q[2] * q[3] for q in beban) / .8 + .3; kwh = sum(q[2] * q[3] * q[5] * .75 for q in beban); d = p["listrik"]["daya_tersedia_kw"]
    b("Listrik", "Daya jalan bersamaan", daya, "kVA", "Motor jalan dibagi faktor daya 0,8 + lampu", f"<= {d}" if d else "", daya <= d if d else None); b("Listrik", "Energi", kwh, "kWh/hari", "Beban motor 75%")
    return dict(baris=B, E={}, Q=Q, qf=qf, puncak=puncak, urut=urut, awal=awal, akhir=s, batas=batas, dasar_baku=dasar, bod_maks=bm, pasir=False, karbon=False, blower=bl, beban=beban, daya=daya, kwh=kwh, vol=vol, diffuser=0, lumpur_m3=vl * (1 if simpan else .45), lajur=lj)
