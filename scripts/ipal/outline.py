"""Outline rencana desain: PDF yang bisa dibaca orang awam, dengan perbandingan rancangan yang dihitung untuk proyek ini."""
import datetime
from .proses_bebas import YIELD
from .gambar import BULAN
from .gambar_ar import _n
from .laporan import Laporan, e, juta, k, v

_lv = lambda z: ("±" if abs(z) < .5 else "+" if z > 0 else "-") + f"{abs(z) / 1000:.3f}".replace(".", ",")


def rawat(p, h, M):
    """jadwal perawatan menurut bak dan alat yang benar-benar ada"""
    bq = {a.get("bq") for a in M.alat}; nm = " ".join([s["nama"].lower() for s in M.sel] + [a["nama"].lower() for a in M.alat]); L = h.get("lumpur_m3") or 0; hari, minggu, bulan, tahun = ["muka air bak wajar"], [], [], []
    if any(str(b).startswith("blower") for b in bq): hari.insert(0, "gelembung aerasi merata dan bunyi blower normal"); bulan.append("bersihkan saringan udara blower, ganti oli sesuai buku pabrik")
    if bq & {"dosing", "klorin_tablet"}: (hari if "dosing" in bq else minggu).append("isi klorin")
    if "dosing_kimia" in bq: hari.append("cek isi tangki bahan kimia dan pH")
    if "lemak" in nm or "minyak" in nm: minggu.append("angkat lemak dan sampah")
    if bq & {"filter_pasir", "filter_karbon"}: minggu.append("cuci balik filter")
    if "boks" in bq: minggu.append("bersihkan boks pembagi")
    if "membran" in bq: bulan.append("cuci membran dengan bahan kimia"); tahun.append("ganti membran sekitar tiap 7 tahun")
    if "filter_karbon" in bq: tahun.append("ganti karbon aktif")
    bulan.append(f"sedot lumpur, sekitar {_n(L * 30, 1)} m³ per bulan" if L * 30 > 1 else "ukur tebal lumpur, sedot kalau sudah sepertiga dalam bak" + (f" (sekitar {_n(L * 365, 1)} m³ per tahun)" if L else "")); bulan.append("uji laboratorium air keluar, atau sesuai izin")
    return [f"<b>{n}:</b> {'; '.join(q)}." for n, q in (("Tiap hari", hari), ("Tiap minggu", minggu), ("Tiap bulan", bulan), ("Tiap tahun", tahun)) if q]


def risiko(p, h, M):
    tk = bool(M.tangki); q = [("Tangki kosong bisa terangkat air tanah. Isi air dulu sebelum diurug, dan jangan dikuras saat air tanah tinggi." if tk else "Bak kosong bisa terangkat air tanah selama pembangunan. Pompa pengering galian tidak boleh berhenti sebelum semua dinding tersambung.")]
    if tk and not any(T["tutup"] for T in M.tangki): q.append("Tidak boleh dilewati atau diparkiri kendaraan. Kalau letaknya di jalur kendaraan, tambahkan pelat tutup beton yang dihitung khusus.")
    q.append("Gas di bak tertutup bisa mematikan. Masuk bak hanya dengan uji gas, kipas, tali pengaman, dan orang jaga.")
    if h.get("blower"): q.append("Bakteri mati kalau blower berhenti lebih dari beberapa jam, jadi blower cadangan harus siap.")
    if any(s.get("fungsi") in ("uasb", "anaerob", "abr", "septik") for s in p["tambahan"]["sel"]): q.append("Bak anaerob mengeluarkan gas yang bisa terbakar. Pipa hawa harus sampai di atas atap dan jauh dari api.")
    return q + ["Deterjen keras, pemutih, solar, dan bahan kimia dalam jumlah besar merusak bakteri."] if any(s.get("fungsi") in YIELD for s in p["tambahan"]["sel"]) or p["susunan"] == "bawaan" else q


def tulis(p, h, M, S, judul, file, png_iso=None, total=None, contoh=True, pilihan=None, operasi=None):
    t = datetime.date.today(); Q = h["Q"]; lim = p["limbah"]; bat = h.get("batas") or {}; per = [b for b in h["baris"] + (S or {}).get("baris", []) if b["status"] == "PERIKSA"]
    l = Laporan(judul, f"Outline rencana desain, revisi {p['revisi']:02d}, {t.day} {BULAN[t.month - 1]} {t.year}" + (f". {p['lokasi']}" if p["lokasi"] else ""))
    q = [(f"{_n(Q, 0 if Q == int(Q) else 1)} m³/hari", "Kapasitas"), (f"{_n((M.luar[1] - M.luar[0]) / 1000, 2)} x {_n((M.luar[3] - M.luar[2]) / 1000, 2)} m", "Ukuran luar bak dan pelatnya")]
    if h.get("akhir"): q.append((f"{_n(h['akhir']['BOD'])} mg/l", f"Perkiraan BOD keluar, batas {bat.get('BOD', '-')}"))
    if h.get("daya"): q.append((f"{_n(h['daya'])} kVA", f"Daya jalan, {_n(h['kwh'], 1)} kWh/hari"))
    if total: q.append((juta(total), "Perkiraan biaya bangun" + (", HARGA CONTOH" if contoh else "") + ", termasuk PPN"))
    if operasi: q.append((juta(sum(operasi.values())), "Perkiraan biaya jalan per tahun"))
    l.angka(q)
    if png_iso: l.gambar(png_iso, 95)
    l.catatan("Baca ini dulu", "Dokumen ini desain awal. Hitungan proses dan struktur wajib diperiksa ahli yang bersertifikat sebelum dibangun. Mutu air keluar baru pasti setelah uji laboratorium, kira-kira 1 sampai 2 bulan sesudah IPAL jalan." + ("" if p["tanah"]["ada_sondir"] else " Data tanah masih asumsi, jadi sondir harus dilakukan sebelum pengecoran.") + (" Semua angka rupiah memakai harga contoh, belum boleh dipakai menawar." if contoh else ""))
    # ---- pertimbangan
    if p["opsi"]:
        l.h2("Pilihan lain yang perlu kamu pertimbangkan")
        for o in p["opsi"]: l.p(f"<b>{e(o['judul'])}.</b> {e(k(o['isi']))}" + (f" <b>Hemat:</b> {e(k(o['hemat']))}." if o.get("hemat") else "") + (f" <b>Risiko:</b> {e(k(o['risiko']))}." if o.get("risiko") else "") + (f" <font color='#65727B'>Sumber: {e(o['sumber'])}" + (f", dilihat {e(o['tanggal'])}" if o.get("tanggal") else "") + "</font>" if o.get("sumber") else ""))
    if pilihan and pilihan["peringkat"]:
        P = pilihan["peringkat"]; n = pilihan["tahun"]; l.h2("Rancangan yang dibandingkan untuk proyek ini"); l.p(f"Semua baris di bawah sudah dibuat modelnya dan lolos cek proses, pipa, dan struktur untuk debit, mutu air, tanah, dan lahan proyek ini. Urut dari biaya {n} tahun paling murah" + (", memakai harga contoh." if contoh else "."))
        l.tabel(["Rancangan", "Biaya bangun", "Biaya jalan per tahun", f"Total {n} tahun", "Lahan (m)", "kWh per hari", "Kelebihan dan kekurangan"], [[f"{i + 1}. " + (f"<b>{e(a['nama'])}</b>" if i == 0 else e(a["nama"])), juta(a["bangun"]), juta(a["tahun"]), juta(a["total"]), f"{_n(a['kaki'][0], 1)} x {_n(a['kaki'][1], 1)}", _n(a["kwh"], 1), e(f"{a['plus']}. {a['minus']}.")] for i, a in enumerate(P[:8])], (32, 15, 15, 16, 14, 11, 32), (1, 2, 3, 4, 5), (0,))
        if total and operasi: x = total + n * sum(operasi.values()); l.p(f"Rancangan yang dipakai di outline ini: {juta(total)} untuk membangun dan {juta(sum(operasi.values()))} per tahun, jadi {juta(x)} dalam {n} tahun." + (f" Alasan memilihnya: {e(p['pilihan']['alasan'])}" if p["pilihan"].get("alasan") else ""))
        if operasi: l.p("Biaya jalan terdiri dari " + ", ".join(f"{a.lower()} {juta(b)}" for a, b in operasi.items()) + " per tahun.")
        for a in pilihan.get("andai", []): l.p(f"<b>Kalau {e(a['kalau'])}:</b> {e(a['hasil'])}")
        if pilihan["ditolak"]:
            tk = {}; [tk.setdefault(b, []).append(a) for a, b in pilihan["ditolak"]]; l.h3("Yang tidak dipakai"); l.daftar([f"{e(k(b))}: {e(', '.join(a[:6]))}" + (f", dan {len(a) - 6} lainnya" if len(a) > 6 else "") + "." for b, a in list(tk.items())[:6]])
    # ---- data
    l.h2("Kondisi dan asumsi"); d = p["debit"]; zi = p["pipa_masuk"]["dasar"]; l.tabel(["Data", "Nilai"], [["Jenis limbah", e(lim["jenis"] + (f", {lim['sumber']}" if lim["sumber"] else ""))], ["Debit", f"{v(Q)} m³/hari" + (f" dari {d['orang']} orang" if d["orang"] else "")], ["Pola masuk", e(d["pola"])], ["Buangan", "Siram tanaman" if p["buangan"]["tujuan"] == "irigasi" else e(p["buangan"]["tujuan"])], ["Pipa masuk", "Lewat pipa tekan dari bak penampung" if p["letak"].get("masuk") == "tidak ada" else f"Dasar pipa {_lv(zi * 1000 if abs(zi) < 20 else zi)} m"], ["Muka air tanah", f"{v(float(p['tanah']['muka_air_tanah']))} m dari muka tanah" + ("" if p["tanah"]["ada_sondir"] else " (asumsi paling berat)" if p["tanah"]["muka_air_tanah"] >= 0 else " (belum dibuktikan sondir)")], ["Listrik", f"{p['listrik']['fasa']} fasa"]], (25, 85))
    if p["asumsi"]: l.h3("Yang masih asumsi"); l.daftar([e(k(a)) for a in p["asumsi"]])
    if p["tanya_terbuka"]: l.h3("Yang masih perlu dijawab"); l.daftar([e(k(a)) for a in p["tanya_terbuka"]])
    if h.get("urut"):
        l.h2("Mutu air dari masuk sampai keluar"); par = [q for q in ("BOD", "COD", "TSS", "NH3", "minyak") if q in h["awal"]]; isi = [["Air limbah masuk"] + [v(h["awal"][q]) for q in par]] + [[e(n)] + [v(x[q]) if q in x else "-" for q in par] for n, x in h["urut"]] + [["<b>Batas: " + e(h["dasar_baku"]) + "</b>"] + [f"<b>{v(bat[q])}</b>" if q in bat else "-" for q in par]]; l.tabel(["Tahap (mg/l)"] + par, isi, [50] + [14] * len(par), range(1, len(par) + 1), (len(isi) - 1,))
        if h.get("bod_maks"): l.p(f"Kalau BOD air limbah masuk lebih dari sekitar {_n(h['bod_maks'], 0)} mg/l, batas BOD terlampaui. Uji lab air limbah asli menentukan ini.")
    l.h2("Bak"); l.tabel(["Bak", "Ukuran dalam (m)", "Dasar", "Muka air", "Atas"], [[e(s["nama"]), f"{_n((s['x1'] - s['x0']) / 1000, 2)} x {_n((s['y1'] - s['y0']) / 1000, 2)}", _lv(s["dasar"]), _lv(s["air"]) if s["air"] is not None else "-", _lv(s["atas"])] for s in M.sel], (40, 20, 14, 14, 14), (1, 2, 3, 4))
    if M.tangki: l.h3("Tangki yang dipesan ke pabrik"); l.tabel(["Kode", "Bahan dan ukuran luar", "Dinding", "Pelat dudukan", "Angkur"], [[T["kode"], f"{e(T['nama'])}, {_n(T['u']['L'], 2)} x {_n(T['u']['W'], 2)} x {_n(T['u']['H'], 2)} m, {len(T['sel'])} ruang", f"{T['u']['t']:g} mm" + (f", rusuk tiap {T['dinding']['rusuk']} mm" if T["dinding"]["rusuk"] else ""), f"{_n((T['plat'][1] - T['plat'][0]) / 1000, 2)} x {_n((T['plat'][3] - T['plat'][2]) / 1000, 2)} m, tebal {T['td']} mm", f"{T['angkur']} titik, {T['angkur_kn']} kN"] for T in M.tangki], (10, 40, 24, 28, 18)); l.p("Ukuran dinding dan rusuk di atas ukuran awal. Minta hitungan, gambar, dan hasil uji bahan dari pabrik sebelum memesan.")
    l.h2("Alat"); l.tabel(["Kode", "Alat", "Spesifikasi minimum", "Jumlah"], [[e(a["kode"]), e(a["nama"]), e(k(a["spek"])), a["jumlah"]] for a in M.alat], (14, 34, 60, 10), (3,))
    l.h2("Hitungan"); l.hitungan(h["baris"] + [b for b in (S or {}).get("baris", []) if b["kelompok"] in ("Stabilitas", "Ringkasan") or b["kelompok"].startswith("Tangki")])
    if per: l.h3("Yang perlu diperiksa"); l.daftar([f"{e(b['uraian'])}: {v(b['nilai'])} {e(k(b['satuan']))}, batas {e(k(b['batas']))}" for b in per])
    l.h2("Merawat IPAL"); l.daftar(rawat(p, h, M)); l.h2("Risiko yang perlu dijaga"); l.daftar(risiko(p, h, M)); return l.simpan(file)
