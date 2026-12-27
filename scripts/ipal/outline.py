"""Outline rencana desain: satu halaman HTML mandiri yang bisa dibaca orang awam dan dicetak ke PDF."""
import base64, datetime, html, re
from . import alternatif
from .gambar import BULAN
from .gambar_ar import _n
_lv = lambda z: ("±" if abs(z) < .5 else "+" if z > 0 else "-") + f"{abs(z) / 1000:.3f}".replace(".", ",")

e = lambda s: html.escape(str(s))
def _img(f, mime="image/png"): return f"data:{mime};base64," + base64.b64encode(open(f, "rb").read()).decode()
def _k(s): return re.sub(r"(?<=\d)\.(?=\d)", ",", str(s)).replace("m3", "m³").replace("m2", "m²").replace(">=", "≥").replace("<=", "≤")      # angka di kalimat memakai koma
def _v(v):
    if isinstance(v, float) and v == int(v) and abs(v) < 1000: return _n(v, 0)
    return _n(v, 2 if abs(v) < 10 else 1 if abs(v) < 1000 else 0) if isinstance(v, (int, float)) else e(v)
def _tabel(kep, isi, angka=(), kelas=""):
    isi = list(isi); kelas += " utuh" if len(isi) < 13 and kelas != "sistem" else ""      # tabel pendek tidak dipotong antarhalaman
    return f"<div class='g {kelas}'><table><thead><tr>" + "".join(f"<th{' class=a' if i in angka else ''}>{e(k)}</th>" for i, k in enumerate(kep)) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td{' class=a' if i in angka else ''}>{c}</td>" for i, c in enumerate(b)) + "</tr>" for b in isi) + "</tbody></table></div>"

GAYA = """:root{--t:#26323a;--r:#5d6b74;--g:#d9e0e3;--l:#f4f7f8;--b:#fff;--h:#2b6a4f;--m:#a63d2f;--k:#1f4e5f;--kl:#dce8ec}
*{box-sizing:border-box}body{margin:0;background:var(--b);color:var(--t);font:15px/1.55 Arial,"Liberation Sans",Helvetica,sans-serif;counter-reset:bab;-webkit-print-color-adjust:exact;print-color-adjust:exact}main{max-width:980px;margin:auto;padding:40px 24px 80px}
h1{font-size:32px;line-height:1.2;margin:0 0 8px;color:var(--k)}h2{font-size:20px;margin:44px 0 12px;padding-bottom:6px;border-bottom:2px solid var(--k);color:var(--k);counter-increment:bab}h2:before{content:counter(bab) ". "}h3{font-size:15px;margin:22px 0 6px}p{margin:8px 0;max-width:78ch}.r{color:var(--r)}
.jenis{font-size:17px;color:var(--r);margin:0 0 20px}.id{margin:26px 0;max-width:560px}.id td:first-child{color:var(--r);width:150px}
.k{display:grid;grid-template-columns:repeat(var(--n),1fr);gap:0;border:1px solid var(--g);border-top:3px solid var(--k);margin:22px 0}.k div{padding:12px 14px;border-left:1px solid var(--g)}.k div:first-child{border-left:0}.k b{display:block;font-size:18px;color:var(--k);white-space:nowrap}.k span{font-size:12px;color:var(--r);line-height:1.35;display:block;margin-top:2px}
.g{overflow-x:auto;margin:10px 0 16px}table{border-collapse:collapse;width:100%;font-size:13px;line-height:1.4}th,td{text-align:left;padding:6px 9px;border-bottom:1px solid var(--g);vertical-align:top}th{font-weight:700;color:#fff;background:var(--k)}tbody tr:nth-child(even){background:var(--l)}.a{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}.ok{color:var(--h);font-weight:700}.no{color:var(--m);font-weight:700}.pr{background:var(--kl);padding:14px 18px;margin:18px 0}.pr p:first-child{margin-top:0;font-weight:700}.pr p:last-child{margin-bottom:0}
img{width:100%;height:auto;background:#fff;border:1px solid var(--g)}ol,ul{padding-left:20px;max-width:80ch;margin:8px 0}li{margin:5px 0}.sistem th:first-child{width:19%}.sistem th:nth-child(5){width:31%}.sistem th:nth-child(6){width:18%}
@media(max-width:640px){.k{grid-template-columns:1fr 1fr}.k div{border-top:1px solid var(--g)}}
@media print{body{font-size:10pt}main{max-width:none;padding:0}h1{font-size:25pt}h2{font-size:14pt;margin:22px 0 8px}h3{font-size:10.5pt}table{font-size:8.6pt}h2,h3{break-after:avoid}tr,img,.pr,li{break-inside:avoid}.g{overflow:visible}.utuh{break-inside:avoid}.baru{break-before:page}.sampul{min-height:240mm;break-after:page}.sampul img{border:0;max-height:120mm;object-fit:contain}.k b{font-size:13pt}.k span{font-size:8pt}}"""


def tulis(p, h, M, S, judul, file, png_pid=(), png_iso=None, total=None, contoh=True):
    ya = lambda s: f"<span class={'ok' if s == 'OK' else 'no'}>{'Aman' if s == 'OK' else 'Periksa'}</span>" if s else ""; o = []; w = o.append; t = datetime.date.today(); Q = h["Q"]; lim = p["limbah"]; bat = h.get("batas") or {}; per = [b for b in h["baris"] if b["status"] == "PERIKSA"] + [b for b in (S or {}).get("baris", []) if b["status"] == "PERIKSA"]
    w(f"<section class=sampul><h1>{e(judul)}</h1><p class=jenis>Outline rencana desain</p>"); BUANG = {"irigasi": "Siram tanaman", "drainase": "Drainase", "badan air": "Badan air"}
    if png_iso: w(f"<img src='{_img(png_iso)}' alt='Pratinjau 3D IPAL'>")
    L = h.get("luar"); k = [(f"{_n(Q, 0 if Q == int(Q) else 1)} m³/hari", "Kapasitas")]
    k.append((f"{_n((M.luar[1] - M.luar[0]) / 1000, 2)} x {_n((M.luar[3] - M.luar[2]) / 1000, 2)} m", "Ukuran luar bak"))
    if h.get("akhir"): k.append((f"{_n(h['akhir']['BOD'])} mg/l", f"Perkiraan BOD keluar, batas {bat.get('BOD', '-')}"))
    if h.get("daya"): k.append((f"{_n(h['daya'])} kVA", f"Daya jalan, {_n(h['kwh'], 0)} kWh/hari"))
    if total: k.append((f"Rp{_n(total / 1e6, 0)} juta", "Perkiraan biaya" + (", harga contoh" if contoh else "") + ", termasuk PPN"))
    w(f"<div class=k style='--n:{len(k)}'>" + "".join(f"<div><b>{e(a)}</b><span>{e(b)}</span></div>" for a, b in k) + "</div>")
    w("<table class=id>" + "".join(f"<tr><td>{a}</td><td>{e(b)}</td></tr>" for a, b in (("Lokasi", p["lokasi"]), ("Pemilik", p["pemilik"]), ("Perencana", p["perusahaan"]), ("Revisi", f"{p['revisi']:02d}"), ("Tanggal", f"{t.day} {BULAN[t.month - 1]} {t.year}")) if b) + "</table></section>")
    w("<div class=pr><p>Baca ini dulu</p><p>Dokumen ini desain awal. Hitungan proses dan struktur wajib diperiksa ahli yang bersertifikat sebelum dibangun. Mutu air keluar baru pasti setelah uji laboratorium, kira-kira 1 sampai 2 bulan sesudah IPAL jalan." + ("" if p["tanah"]["ada_sondir"] else " Data tanah masih asumsi, jadi sondir harus dilakukan sebelum pengecoran.") + "</p></div>")
    w("<h2>Kondisi dan asumsi</h2>"); d = p["debit"]; isi = [["Jenis limbah", e(lim["sumber"] or lim["jenis"])], ["Debit", f"{_v(Q)} m³/hari" + (f" dari {d['orang']} orang" if d["orang"] else "")], ["Pola masuk", e("Belum diketahui" if d["pola"] == "belum tahu" else d["pola"])], ["Tujuan air hasil", e(BUANG.get(p["buangan"]["tujuan"], p["buangan"]["tujuan"]))], ["Pipa masuk", "Lewat pipa tekan dari bak penampung" if p["letak"].get("masuk") == "tidak ada" else f"Dasar pipa {_lv(p['pipa_masuk']['dasar'] * 1000 if abs(p['pipa_masuk']['dasar']) < 20 else p['pipa_masuk']['dasar'])} m"], ["Muka air tanah", f"{_v(p['tanah']['muka_air_tanah'])} m dari muka tanah" + ("" if p["tanah"]["ada_sondir"] else (" (asumsi paling berat)" if p["tanah"]["muka_air_tanah"] >= 0 else " (belum dibuktikan sondir)"))], ["Listrik", f"{p['listrik']['fasa']} fasa"]]; w(_tabel(["Data", "Nilai"], isi))
    if p["asumsi"]: w("<h3>Yang masih asumsi</h3><ul>" + "".join(f"<li>{e(a)}</li>" for a in p["asumsi"]) + "</ul>")
    if p["tanya_terbuka"]: w("<h3>Yang masih perlu dijawab</h3><ul>" + "".join(f"<li>{e(a)}</li>" for a in p["tanya_terbuka"]) + "</ul>")
    if h.get("urut"):
        w("<h2>Mutu air dari masuk sampai keluar</h2>"); par = [q for q in ("BOD", "COD", "TSS", "NH3") if q in h["awal"]]; isi = [["Air limbah masuk"] + [_v(h["awal"][q]) for q in par]] + [[e(n)] + [_v(v[q]) if q in v else "-" for q in par] for n, v in h["urut"]] + [["<b>Batas " + e(h["dasar_baku"]) + "</b>"] + [f"<b>{_v(bat[q])}</b>" if q in bat else "-" for q in par]]; w(_tabel(["Tahap (mg/l)"] + par, isi, range(1, len(par) + 1)))
        if h.get("bod_maks"): w(f"<p>Kalau BOD air limbah masuk lebih dari sekitar {_n(h['bod_maks'], 0)} mg/l, batas BOD terlampaui. Uji lab air limbah asli menentukan ini.</p>")
    if png_pid: w("<h2 class=pid>P&amp;ID</h2>" + "".join(f"<img src='{_img(f)}' class=pid alt='Diagram pipa dan instrumen'>" for f in png_pid))
    w("<h2>Bak</h2>" + _tabel(["Bak", "Ukuran dalam (m)", "Dasar", "Muka air", "Atas"], [[e(s["nama"]), f"{_n((s['x1'] - s['x0']) / 1000, 2)} x {_n((s['y1'] - s['y0']) / 1000, 2)}", _lv(s["dasar"]), _lv(s["air"]) if s["air"] is not None else "-", _lv(s["atas"])] for s in M.sel], (1, 2, 3, 4)))
    w("<h2>Alat</h2>" + _tabel(["Kode", "Alat", "Spesifikasi minimum", "Jumlah"], [[e(a["kode"]), e(a["nama"]), e(_k(a["spek"])), a["jumlah"]] for a in M.alat], (3,)))
    w("<h2 class=baru>Bandingan sistem lain</h2><p>Kisaran kasar untuk memilih arah, bukan penawaran. Urut dari yang paling cocok untuk kasus ini.</p>" + _tabel(["Sistem", "Lahan (m²)", "Listrik (kWh/hari)", "Biaya bangun", "Kelebihan dan kekurangan", "Catatan untuk kasus ini"], [[f"<b>{e(a['nama'])}</b>", f"{a['luas_m2'][0]} - {a['luas_m2'][1]}", f"{a['kwh_hari'][0]} - {a['kwh_hari'][1]}", (f"± Rp{_n(a['biaya_rp'] / 1e6, 0)} jt" if a["biaya_rp"] else f"{_n(a['biaya'], 2)} x") , e(a["plus"]) + ". " + e(a["minus"]) + ".", e(_k(a["alasan"]))] for a in alternatif.banding(p, h, total)], (1, 2, 3), "sistem"))
    w("<h2>Merawat IPAL</h2><ul><li>Tiap hari: lihat gelembung aerasi merata, bunyi blower normal, muka air bak wajar, isi klorin.</li><li>Tiap minggu: cuci balik filter, angkat lemak dan sampah, bersihkan boks pembagi.</li><li>Tiap bulan: sedot lumpur sesuai jadwal di hitungan, ganti oli dan filter blower sesuai buku pabrik.</li><li>Tiap bulan atau sesuai izin: uji laboratorium air keluar.</li></ul>")
    w("<h2>Risiko yang perlu dijaga</h2><ul><li>Bak kosong bisa terangkat air tanah selama pembangunan. Pompa pengering galian tidak boleh berhenti sebelum semua dinding tersambung.</li><li>Gas di bak tertutup bisa mematikan. Masuk bak hanya dengan uji gas, kipas, tali pengaman, dan orang jaga.</li><li>Bakteri mati kalau blower berhenti lebih dari beberapa jam, jadi blower cadangan harus siap.</li><li>Deterjen keras, pemutih, solar, dan bahan kimia dalam jumlah besar merusak bakteri.</li></ul>")
    w("<h2>Hitungan</h2>"); kel = {}
    for b in h["baris"] + ([b for b in S["baris"] if b["kelompok"] in ("Stabilitas", "Ringkasan")] if S else []): kel.setdefault(b["kelompok"], []).append(b)
    for n, B in kel.items(): w(f"<h3>{e(n)}</h3>" + _tabel(["Uraian", "Nilai", "Cara hitung", "Batas", ""], [[e(b["uraian"]), f"{_v(b['nilai'])} {e(_k(b['satuan']))}", e(_k(b["cara"])), e(_k(b["batas"])), ya(b["status"])] for b in B], (1,)))
    if per: w("<h3>Yang perlu diperiksa</h3><ul>" + "".join(f"<li>{e(b['uraian'])}: {_v(b['nilai'])} {e(_k(b['satuan']))}, batas {e(_k(b['batas']))}</li>" for b in per) + "</ul>")
    with open(file, "w", encoding="utf-8") as f: f.write(f"<!DOCTYPE html><html lang=id><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{e(judul)} - Outline</title><style>{GAYA}</style></head><body><main>" + "\n".join(o) + "</main></body></html>")
    return file
