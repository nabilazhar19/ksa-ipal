"""Hitungan untuk susunan bebas: bak apa pun yang ditulis di tambahan.sel, urut sesuai aliran. Tiap sel punya "fungsi" dan boleh
membawa persen penyisihan sendiri ("sisih") dari uji jar, uji pilot, atau data vendor."""
import math
from . import baku
from .proses import POLA, debit_harian, simulasi_ekualisasi, udara, daya_blower, motor, awal_mutu, baris_mutu, SISA_KLORIN

# fungsi: (persen penyisihan bawaan, waktu tinggal minimal jam, beban permukaan maksimal m/jam)
FUNGSI = {
    "pemisah_minyak": (dict(minyak=.7, TSS=.1), .5, None), "ekualisasi": ({}, 4, None), "netralisasi": ({}, .3, None), "koagulasi": ({}, .05, None), "flokulasi": ({}, .33, None),
    "pengendap_kimia": (dict(TSS=.7, COD=.35, BOD=.3, minyak=.4), 2, 1.5), "flotasi": (dict(TSS=.6, minyak=.8, COD=.3, BOD=.25), .4, 8), "prasedimentasi": (dict(BOD=.2, COD=.2, TSS=.4, minyak=.3), 2, 2),
    "anaerob": (dict(BOD=.5, COD=.5, TSS=.4, minyak=.4), 6, None), "anoksik": (dict(BOD=.1, COD=.1), 1.5, None), "aerasi": (dict(BOD=.8, COD=.7, NH3=.65, minyak=.6), 6, None), "sedimentasi": (dict(TSS=.7), 2, 1.5),
    "membran": (dict(TSS=.95, BOD=.5, COD=.3), .5, None), "lahan_basah": (dict(BOD=.6, COD=.5, TSS=.6, NH3=.3), 48, None), "filter": (dict(BOD=.35, COD=.3, TSS=.65), .1, None), "karbon": (dict(BOD=.25, COD=.3, TSS=.1), .08, None),
    "disinfeksi": ({}, .5, None), "penampung": ({}, 0, None), "lumpur": ({}, 0, None), "lainnya": ({}, 0, None)}


def hitung(p):
    B = []
    def b(kel, ur, nilai, sat="", cara="", batas="", ok=None): B.append(dict(kelompok=kel, uraian=ur, nilai=round(nilai, 3) if isinstance(nilai, float) else nilai, satuan=sat, cara=cara, batas=batas, status="" if ok is None else "OK" if ok else "PERIKSA")); return nilai
    m = p["limbah"]["mutu"]; Q = debit_harian(p); jam = p["debit"]["jam_umpan"]; qf = p["ukuran"].get("debit_umpan") or Q / jam; batas, dasar = baku.pilih(p)
    w = [p["debit"]["pola_jam"]] if p["debit"]["pola_jam"] else [POLA["3shift"], POLA["2shift"]] if p["debit"]["pola"] == "belum tahu" else [POLA[p["debit"]["pola"]]]; butuh, puncak = (max(q) for q in zip(*[simulasi_ekualisasi(Q, qf, x) for x in w]))
    b("Debit", "Debit rencana", Q, "m3/hari", "Data user"); b("Debit", "Umpan rata", qf, "m3/jam", f"Dibagi {Q / qf:.0f} jam"); b("Debit", "Debit puncak jam", puncak, "m3/jam", "Pola " + ("dari user" if p["debit"]["pola_jam"] else p["debit"]["pola"]))
    awal = awal_mutu(m, batas); s = dict(awal); urut = []; vol = {}; aer = []; sudah_eq = False; kontak = 0
    for c in p["tambahan"]["sel"]:
        f = c.get("fungsi", "lainnya")
        if f not in FUNGSI: raise SystemExit(f"Fungsi bak '{f}' tidak dikenal. Pilihan: {', '.join(FUNGSI)}")
        sis, tmin, beb = FUNGSI[f]; sis = {**sis, **c.get("sisih", {})}; lu = (c["x1"] - c["x0"]) * (c["y1"] - c["y0"]) / 1e6; v = vol[c["id"]] = lu * ((c.get("air") if c.get("air") is not None else c["dasar"]) - c["dasar"]) / 1000; q = qf if sudah_eq else puncak; n = c.get("jalur", 1)
        if f == "ekualisasi": pakai = lu * max(0, (c["air"] - c["dasar"] - 400)) / 1000; b(c["nama"], "Tampungan tersedia", pakai, "m3", "Luas x (muka air - dasar - 0,4 m)", f">= {butuh:.1f}", pakai >= butuh); sudah_eq = True
        elif tmin and f != "lumpur": t = v * n / q; b(c["nama"], "Waktu tinggal", t, "jam", f"{v:.2f} m3" + (f" x {n} jalur" if n > 1 else "") + f" dibagi {q:.2f} m3/jam", f">= {tmin:g}".replace(".", ","), t >= tmin)
        if beb: k = q * (1.5 if f == "sedimentasi" else 1) / lu / n; b(c["nama"], "Beban permukaan", k, "m/jam", "Termasuk lumpur balik 50%" if f == "sedimentasi" else "Debit dibagi luas", f"<= {beb:g}".replace(".", ","), k <= beb)
        if f == "disinfeksi": kontak = v / q * 60
        lama = dict(s); s = {k: x * (1 - sis.get(k, 0)) for k, x in s.items()}
        if any(sis.values()): urut.append((c["nama"], {k: round(x, 1) for k, x in s.items()}))
        if f in ("aerasi", "membran") and c.get("diffuser", True): aer.append((c, lama, dict(s), v))
    for a in p["tambahan"]["alat"]:      # alat yang mengolah air di luar bak: filter tabung, flotasi, membran rakitan
        if a.get("sisih"): s = {k: x * (1 - a["sisih"].get(k, 0)) for k, x in s.items()}; urut.append((a["nama"], {k: round(x, 1) for k, x in s.items()}))
    baris_mutu(b, "Mutu keluar (perkiraan)", awal, s, batas); bm = batas["BOD"] * awal["BOD"] / s["BOD"] if batas.get("BOD") and s.get("BOD") else None
    if bm: b("Mutu keluar (perkiraan)", "BOD masuk paling tinggi yang masih lolos", bm, "mg/l", "Di atas ini batas BOD terlampaui; cek dengan uji lab", f"> {awal['BOD']:g}", bm > awal["BOD"])
    if "coliform" in batas:
        nl = 2 + 3 * math.log10(1 + .23 * SISA_KLORIN * kontak * .5); b("Mutu keluar (perkiraan)", "Fecal coliform keluar", m["coliform"] / 10 ** nl, "per 100 ml", f"Penyisihan {nl:.1f} log, kontak {kontak:.0f} menit", f"<= {batas['coliform']}", m["coliform"] / 10 ** nl <= batas["coliform"])
    k = "Kecocokan biologi"; b(k, "Rasio BOD/COD masuk", awal["BOD"] / awal["COD"], "", "Rendah berarti sulit diurai bakteri", ">= 0,3", awal["BOD"] / awal["COD"] >= .3); ph = any(c.get("fungsi") == "netralisasi" for c in p["tambahan"]["sel"]); b(k, "pH masuk", float(m["pH"]), "", "Sudah ada netralisasi" if ph else "Di luar rentang perlu netralisasi", "6 sampai 9", ph or 6 <= m["pH"] <= 9)
    if p["limbah"]["racun"]: b(k, "Bahan beracun buat bakteri", ", ".join(p["limbah"]["racun"]), "", "Buktikan sudah hilang sebelum biologi", "tidak ada", bool(p["limbah"].get("racun_ditangani")))
    bl = None
    if aer:
        T = [udara(Q, max(0, a["BOD"] - z["BOD"]), max(0, a["NH3"] - z["NH3"]), ((c["air"] - c["dasar"]) / 1000 - .04), m["suhu"]) for c, a, z, _ in aer]; ud = sum(t[2] for t in T); tek = max(t[3] for t in T); kw = daya_blower(ud, tek); bl = dict(udara=round(ud, 2), tekanan=round(tek, -1), kw=motor(max(.75, kw * 1.15)))
        for (c, a, z, v), t in zip(aer, T): x = Q * a["BOD"] / 1000 / (v * c.get("jalur", 1)); b(c["nama"], "Beban BOD per volume", x, "kg/m3 hari", f"BOD masuk {a['BOD']:.0f} mg/l", "<= 1,0", x <= 1); b(c["nama"], "Kebutuhan oksigen", t[0], "kg/hari", "1,2 x BOD hilang + 4,57 x amonia hilang")
        b("Udara", "Udara blower", ud, "m3/menit", "Puncak 1,5; alfa.F 0,6; DO 3; cadangan 15%"); b("Udara", "Tekanan blower", tek, "mmAq", "Kedalaman + rugi pipa + diffuser kotor"); b("Udara", "Motor blower minimal", bl["kw"], "kW", f"Daya poros {kw:.2f} kW x 1,15")
        ada = [a for a in p["tambahan"]["alat"] if a.get("bq") == "blower"]; b("Udara", "Blower di daftar alat", float(ada[0]["kw"]) if ada else "belum ada", "kW" if ada else "", "", f">= {bl['kw']}", bool(ada) and ada[0]["kw"] >= bl["kw"])
    beban = [(a["kode"], a["nama"], a["kw"], a.get("jalan", 1), a.get("jumlah", 1) - a.get("jalan", 1), float(a.get("jam", 24))) for a in p["tambahan"]["alat"] if a.get("kw")]; daya = sum(q[2] * q[3] for q in beban) / .8 + .3; kwh = sum(q[2] * q[3] * q[5] * .75 for q in beban); d = p["listrik"]["daya_tersedia_kw"]
    b("Listrik", "Daya jalan bersamaan", daya, "kVA", "Motor jalan dibagi faktor daya 0,8 + lampu", f"<= {d}" if d else "", daya <= d if d else None); b("Listrik", "Energi", kwh, "kWh/hari", "Beban motor 75%")
    return dict(baris=B, E={}, Q=Q, qf=qf, puncak=puncak, urut=urut, awal=awal, akhir=s, batas=batas, dasar_baku=dasar, bod_maks=bm, pasir=False, karbon=False, blower=bl, beban=beban, daya=daya, kwh=kwh, vol=vol, diffuser=0)
