"""Baku mutu air limbah. Angka domestik dari Permen LH/BPLH 11/2025 (menggantikan P.68/2016), dibaca dari PDF resmi yang
teks tabelnya kacau saat diekstrak. WAJIB dicocokkan ke dokumen aslinya dan ke izin/perda setempat sebelum dipakai."""
SUMBER = "https://peraturan.go.id/files/permenklhbph-no-11-tahun-2025.pdf"
DOMESTIK = {
    "badan_air_3_50": dict(BOD=50, COD=100, TSS=50, NH3=20, minyak=10, coliform=1000),
    "badan_air_50": dict(BOD=30, COD=100, TSS=30, NH3=10, minyak=5, coliform=1000),
    "drainase": dict(BOD=12, COD=80, TSS=30, coliform=200),
}


def pilih(p):
    """p = data proyek. baku_mutu_khusus (sektor industri atau izin) selalu menang."""
    k = p.get("baku_mutu_khusus") or {}
    if k.get("batas"): return dict(k["batas"]), k.get("sumber", "ditetapkan user")
    if p["limbah"]["jenis"] != "domestik": return {}, "BELUM ADA: isi baku_mutu_khusus dari peraturan sektor atau izin"
    if p["buangan"]["tujuan"] in ("drainase", "irigasi"): n = "drainase"
    else: n = "badan_air_50" if p["debit"]["m3_hari"] > 50 else "badan_air_3_50"
    return dict(DOMESTIK[n]), "Permen LH/BPLH 11/2025, " + {"drainase": "buang ke drainase atau irigasi", "badan_air_3_50": "buang ke badan air, 3 sampai 50 m3/hari", "badan_air_50": "buang ke badan air, di atas 50 m3/hari"}[n]
