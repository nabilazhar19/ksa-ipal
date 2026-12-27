"""BQ: semua volume pekerjaan dihitung dari model data, lengkap dengan cara hitungnya."""
import math
from .geo import balok, normal, luas


def _tegak(muka): return sum(luas(f) for f in muka if abs(normal(f)[2]) < .1) / 1e6
def _bawah(muka): return sum(luas(f) for f in muka if normal(f)[2] < -.9) / 1e6


def hitung(p, h, M, S):
    """-> [dict(kode, uraian, satuan, nilai, cara, sumber)]"""
    V = []; B = M.beton; v = M.volume
    def a(k, u, s, n, c, sb="Model"): V.append(dict(kode=k, uraian=u, satuan=s, nilai=round(float(n), 3), cara=c, sumber=sb))
    ada = lambda *k: sum(x for n, x in v.items() if any(n.startswith(q) for q in k))
    luar = lambda s, e=0: [s["x0"] - s["t"] - e, s["x1"] + s["t"] + e, s["y0"] - s["t"] - e, s["y1"] + s["t"] + e]; dl = lambda s: s["dasar"] - s["td"] - 50
    gali = balok([luar(s, 600) + [dl(s), 0] for s in M.sel if dl(s) < 0])[1] / 1e9 if any(dl(s) < 0 for s in M.sel) else 0; isi = balok([luar(s) + [dl(s), min(0, s["atas"])] for s in M.sel if dl(s) < 0])[1] / 1e9 if gali else 0
    L = M.luar; a("lahan", "Luas pembersihan lahan", "m2", (L[1] - L[0] + 2000) * (L[3] - L[2] + 2000) / 1e6, "Ukuran luar bak ditambah 1 m keliling"); a("galian", "Galian tanah", "m3", gali, "Tapak bak + ruang kerja 60 cm tiap sisi, dinding galian tegak, dibuat bertingkat mengikuti dasar bak"); a("urugan", "Urugan kembali", "m3", gali - isi, "Galian dikurangi volume luar bak di bawah tanah"); a("buang", "Buang sisa tanah", "m3", isi * 1.2, "Volume luar bak di bawah tanah x 1,2 (tanah mengembang)"); a("kering", "Pengeringan galian", "hari", 0 if gali == 0 else 21 + 7 * math.ceil(len(M.sel) / 3), "3 minggu + 1 minggu tiap 3 bak, sampai semua dinding tersambung", "Asumsi jadwal")
    a("lk", "Beton lantai kerja 5 cm", "m3", ada("Lantai kerja"), "Tapak pelat dasar x 5 cm")
    for k, u in (("dasar", "Beton pelat dasar"), ("dinding", "Beton dinding"), ("sekat", "Beton sekat"), ("tutup", "Beton pelat tutup, pelat injak, dan bibir"), ("talang", "Beton talang"), ("pad", "Beton dudukan alat")):
        n = sum(v[q] for q, z in B.items() if z["kelas"] == k)
        if n: a("beton_" + k, u, "m3", n, "Volume bersih dari model")
    M_ = {n: balok(q["tambahan"], q["lubang"])[0] for n, q in B.items()}; bk = lambda *k: sum(_tegak(M_[n]) for n, q in B.items() if q["kelas"] in k)
    a("bek_dasar", "Bekisting tepi pelat dasar dan dudukan", "m2", bk("dasar", "pad"), "Luas sisi tegak"); a("bek_dinding", "Bekisting dinding, sekat, dan talang", "m2", bk("dinding", "sekat", "talang"), "Luas dua sisi tegak"); t = sum(_bawah(M_[n]) + _tegak(M_[n]) for n, q in B.items() if q["kelas"] == "tutup")
    if t: a("bek_tutup", "Bekisting pelat tutup", "m2", t, "Luas bawah dan tepi")
    a("rawat", "Perawatan beton", "m2", bk("dinding", "sekat") + sum((s["x1"] - s["x0"]) * (s["y1"] - s["y0"]) for s in M.sel) / 1e6, "Luas permukaan dinding dan pelat")
    if S: a("waterstop", "Waterstop PVC 200 mm", "m", S["waterstop"], "Panjang as semua dinding di sambungan pelat dasar", "Hitungan struktur")
    if ada("Luas kerucut"): a("rolag", "Rolag bata kerucut sedimentasi", "m2", ada("Luas kerucut"), "Luas muka miring"); a("sirtu", "Isian sirtu-semen", "m3", ada("Isian sirtu"), "Volume di belakang rolag")
    if ada("Adukan sudut"): a("adukan", "Adukan sudut 20 x 20 cm", "m3", ada("Adukan sudut"), "Keliling dasar bak")
    if ada("Lantai miring", "Isian miring"): a("isian", "Beton isian miring", "m3", ada("Lantai miring", "Isian miring"), "Volume dari model")
    if ada("Luas sekat bata"): a("bata", "Sekat setengah bata pemisah lemak", "m2", ada("Luas sekat bata"), "Luas satu sisi"); a("latei", "Balok latei sekat bata", "m3", ada("Balok latei"), "15 x 10 cm")
    a("kedap", "Pelapis kedap bagian dalam", "m2", sum(2 * ((s["x1"] - s["x0"]) + (s["y1"] - s["y0"])) * (s["atas"] - s["dasar"]) + (s["x1"] - s["x0"]) * (s["y1"] - s["y0"]) for s in M.sel) / 1e6, "Dinding dan dasar tiap bak"); lu = sum(luas(f) * 0 + _atas_tanah(f) for f in M_.get("Dinding beton", []) if abs(normal(f)[2]) < .1 and _tepi_luar(f, M)) / 1e6
    a("plester", "Acian dan cat dinding luar di atas tanah", "m2", lu, "Muka luar dinding di atas ±0,00"); a("plester_k", "Plester kedap kerucut dan sekat bata", "m2", ada("Luas kerucut") + 2 * ada("Luas sekat bata"), "Luas kerucut + dua sisi sekat bata")
    for k, n, u, s in (("media", ("Media ",), "Media sarang tawon", "m3"), ("rangka", ("Rangka ",), "Rangka siku galvanis media dan tube settler", "m"), ("railing", ("Railing",), "Railing tinggi 1,10 m", "m"), ("kanopi", ("Kanopi",), "Kanopi", "m2"), ("selang", ("Selang klorin",), "Selang dosing klorin", "m")):
        if ada(*n): a(k, u, s, ada(*n), "Dari model")
    if M.__dict__.get("settler"): q = M.settler; a("settler", "Tube settler PVC 60 derajat", "m2", (q[1] - q[0]) * (q[3] - q[2]) / 1e6 if not h.get("D") else next((b["nilai"] for b in h["baris"] if b["uraian"] == "Tube settler"), 0), "Luas mendatar")
    if M.__dict__.get("manhole"): a("manhole", "Tutup manhole", "m2", sum((q[2] - q[1]) * (q[4] - q[3]) for q in M.manhole) / 1e6, "Luas lubang")
    if any(b["nama"].startswith("Tangga luar") for b in M.benda): a("tangga", "Tangga baja galvanis", "m", max(s["atas"] for s in M.sel) / 1000, "Tinggi naik")
    if any("Sekat kontak" in b["nama"] for b in M.benda): s = next((q for q in M.sel if q["id"] == "PN"), None); a("pvc", "Sekat PVC kontak klorin", "m2", (s["y1"] - s["y0"]) / 2 * (s["air"] - s["dasar"]) / 1e6 if s else 1, "Tinggi air x setengah lebar penampung")
    for i, r in enumerate(M.rekap):
        s = r["jenis"] == "Pipa"; a(f"pipa{i}", f"{r['jenis']} {r['bahan']} {r['ukuran']}", "m" if s else "buah", r["panjang_m"] if s else r["jumlah"], "Panjang potong bersih" if s else "Dihitung satu per satu"); V[-1]["harga"] = r
    for q in M.alat: a("alat_" + q["kode"], f"{q['nama']} ({q['kode']})", "unit", q["jumlah"], "Dari daftar alat"); V[-1]["alat"] = q
    a("titik", "Titik listrik alat", "titik", sum(j + c for _, _, _, j, c, _ in h.get("beban", [])) or sum(q["jumlah"] for q in M.alat if q["kw"]), "Semua motor jalan dan cadangan", "Daftar beban")
    return V


def _atas_tanah(f): z = [q[2] for q in f]; lo, hi = min(z), max(z); return luas(f) * (max(0, hi) - max(0, lo)) / (hi - lo) if hi > lo else 0
def _tepi_luar(f, M):
    n = normal(f); c = [sum(q[i] for q in f) / len(f) + n[i] * 300 for i in range(3)]; return not M.di_tapak(c[0], c[1])
