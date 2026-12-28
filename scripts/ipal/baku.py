"""Baku mutu air limbah. Angka domestik dari Permen LH/BPLH 11/2025 (menggantikan P.68/2016), dibaca dari PDF resmi yang
teks tabelnya kacau saat diekstrak. WAJIB dicocokkan ke dokumen aslinya dan ke izin/perda setempat sebelum dipakai."""
SUMBER = "https://peraturan.go.id/files/permenklhbph-no-11-tahun-2025.pdf"
DOMESTIK = {
    "badan_air_3": dict(BOD=75, minyak=10, coliform=1000),
    "badan_air_3_50": dict(BOD=50, COD=100, TSS=50, NH3=20, minyak=10, coliform=1000),
    "badan_air_50": dict(BOD=30, COD=100, TSS=30, NH3=10, minyak=5, coliform=1000),
    "drainase": dict(BOD=12, COD=80, TSS=30, coliform=200),
    "resapan": dict(BOD=6, COD=40, TSS=20, coliform=200),
}
KET = {"drainase": "buang ke drainase atau irigasi", "resapan": "diresapkan ke tanah", "badan_air_3": "buang ke badan air, sampai 3 m3/hari", "badan_air_3_50": "buang ke badan air, 3 sampai 50 m3/hari", "badan_air_50": "buang ke badan air, di atas 50 m3/hari"}
# target aman sementara kalau disambung ke jaringan kawasan yang syaratnya belum diketahui. Bukan baku mutu.
KAWASAN = dict(BOD=75, minyak=10)


def tujuan(p):
    """kelompok buangan: drainase, resapan, kawasan, atau badan air"""
    t = (p["buangan"]["tujuan"] or "").lower()
    if any(q in t for q in ("kawasan", "kota", "ipal terpusat", "jaringan", "sewer")): return "kawasan"
    if any(q in t for q in ("resap", "tanah")): return "resapan"
    return "drainase" if any(q in t for q in ("drain", "irigasi", "got", "selokan")) else "badan air"


def pilih(p):
    """p = data proyek. baku_mutu_khusus (sektor industri atau izin) selalu menang."""
    k = p.get("baku_mutu_khusus") or {}
    if k.get("batas"): return dict(k["batas"]), k.get("sumber", "ditetapkan user")
    if p["limbah"]["jenis"] != "domestik": return {}, "BELUM ADA: isi baku_mutu_khusus dari peraturan sektor atau izin"
    t = tujuan(p); Q = p["debit"]["m3_hari"] or (p["debit"]["orang"] or 0) * (p["debit"]["liter_orang_hari"] or 50) / 1000
    if t == "kawasan": return dict(KAWASAN), "target sementara, menunggu syarat sambung tertulis dari pengelola jaringan"
    n = t if t != "badan air" else "badan_air_50" if Q > 50 else "badan_air_3_50" if Q > 3 else "badan_air_3"
    return dict(DOMESTIK[n]), "Permen LH/BPLH 11/2025, " + KET[n]
