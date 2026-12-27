"""Perbandingan sistem IPAL untuk kasus ini. Angka luas, listrik, dan biaya adalah kisaran kasar untuk memilih arah, bukan penawaran."""

# nama, cocok (m3/hari), luas m2 per m3/hari, kWh per m3, indeks biaya bangun, kelebihan, kekurangan, lumpur
S = [
    dict(id="beton", nama="Biofilter anaerob-aerob beton + filter (susunan bawaan)", q=(10, 60), luas=(1.0, 2.0), kwh=(.7, 1.2), biaya=1.0, plus="Awet, bisa dikerjakan tukang lokal, tahan beban naik turun, operator sederhana", minus="Butuh galian dan waktu cor 2 sampai 3 bulan, sulit dipindah"),
    dict(id="frp", nama="Biofilter tangki FRP pabrikan", q=(1, 30), luas=(.8, 1.6), kwh=(.7, 1.2), biaya=.75, plus="Pasang 1 sampai 2 minggu, kedap dari pabrik, murah di debit kecil", minus="Harus diangkur dari air tanah, mutu tergantung pabrik, sulit diperbaiki"),
    dict(id="mbbr", nama="MBBR (media bergerak) + sedimentasi", q=(30, 500), luas=(.6, 1.2), kwh=(1.0, 1.8), biaya=1.05, plus="Bak aerasi lebih kecil, mudah ditambah kapasitas", minus="Udara lebih besar, butuh saringan penahan media, lumpur lebih banyak"),
    dict(id="mbr", nama="MBR (membran)", q=(20, 1000), luas=(.4, .8), kwh=(1.5, 3.0), biaya=1.7, plus="Air paling jernih, lahan paling kecil, bisa dipakai ulang", minus="Membran diganti 5 sampai 8 tahun, operator harus terlatih, listrik besar"),
    dict(id="sbr", nama="SBR (satu bak bergantian)", q=(50, 1000), luas=(.8, 1.5), kwh=(.9, 1.6), biaya=1.1, plus="Tanpa bak sedimentasi, kuat menurunkan nitrogen", minus="Perlu kendali otomatis dan tampungan awal besar"),
    dict(id="alam", nama="ABR anaerob + lahan basah buatan", q=(1, 60), luas=(4, 8), kwh=(0, .15), biaya=.65, plus="Hampir tanpa listrik, perawatan ringan, murah dijalankan", minus="Butuh lahan luas, sulit mencapai BOD 12 mg/l tanpa pengolahan tambahan"),
    dict(id="lumpur", nama="Lumpur aktif aerasi panjang, dua jalur", q=(50, 2000), luas=(1.2, 2.2), kwh=(.9, 1.6), biaya=1.15, plus="Satu jalur bisa berhenti untuk perawatan, terbukti untuk debit besar", minus="Perlu operator harian dan pengolahan lumpur"),
]


def banding(p, h, rab=None):
    """-> daftar sistem dengan nilai cocok, urut dari yang paling cocok"""
    Q = h["Q"]; b = h.get("batas") or {}; bod = b.get("BOD", 50); L = p["lahan"]; luas = None; o = []
    if L["panjang"] and L["lebar"]: k = lambda v: v / 1000 if v > 200 else v; luas = k(L["panjang"]) * k(L["lebar"])
    for s in S:
        n, al = 3, []
        if not s["q"][0] <= Q <= s["q"][1]: n -= 2; al.append(f"Biasanya dipakai {s['q'][0]} sampai {s['q'][1]} m3/hari")
        if s["id"] == "frp" and Q <= 10: n += 1.5; al.append("Di debit sekecil ini biasanya paling murah")
        if s["id"] == "beton" and 10 <= Q <= 50: n += 1; al.append("Sesuai rentang susunan bawaan")
        if s["id"] in ("mbbr", "sbr", "lumpur") and Q > 50: n += 1; al.append("Lebih masuk akal di debit ini")
        if s["id"] == "alam" and bod < 20: n -= 2; al.append(f"Sulit memenuhi BOD {bod:g} mg/l")
        if s["id"] == "mbr" and bod <= 12: n += .5; al.append("Paling aman untuk batas BOD ketat")
        if luas and s["luas"][0] * Q > luas: n -= 2; al.append("Lahan tidak cukup")
        elif luas and s["luas"][1] * Q > luas: n -= .5; al.append("Lahan mepet")
        if p["limbah"]["jenis"] != "domestik" and s["id"] == "alam": n -= 1
        d = p["listrik"]["daya_tersedia_kw"]
        if d and s["kwh"][1] * Q / 24 * 1.6 > d: n -= 1; al.append("Daya listrik kurang")
        o.append(dict(s, nilai=n, alasan="; ".join(al) or "Bisa dipakai", luas_m2=(round(s["luas"][0] * Q), round(s["luas"][1] * Q)), kwh_hari=(round(s["kwh"][0] * Q), round(s["kwh"][1] * Q)), biaya_rp=round(rab * s["biaya"] / 1e7) * 1e7 if rab else None))
    return sorted(o, key=lambda s: -s["nilai"])
