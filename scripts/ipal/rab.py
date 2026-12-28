"""RAB dan BQ dengan rumus hidup. Isi disusun sekali sebagai lembar-lembar sel, lalu ditulis ke Excel. File yang sama diunggah
dan diubah menjadi Google Sheets lewat akun yang tersambung (lihat references/rab.md)."""
import csv, io, json, os, re
from . import bq

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")


def _angka(s):
    """140000, 140.000, 140.000,50, Rp 140,000 -> angka. Titik atau koma yang diikuti tepat tiga angka dianggap pemisah ribuan"""
    s = re.sub(r"[^\d.,-]", "", str(s or "0")) or "0"
    if re.fullmatch(r"-?\d{1,3}([.,]\d{3})+", s): return float(re.sub(r"[.,]", "", s))
    if "," in s and s.rfind(",") > s.rfind("."): s = s.replace(".", "").replace(",", ".")
    else: s = s.replace(",", "")
    return float(s)


def baca_harga(p, folder):
    f = p["rab"].get("file_harga"); contoh = not f; f = os.path.join(folder, f) if f else os.path.join(DATA, "harga_contoh.csv")
    with open(f, newline="", encoding="utf-8-sig") as g: t = g.read()
    r = csv.DictReader(io.StringIO(t), delimiter=";" if t.split("\n")[0].count(";") > 2 else ","); H = {q["kode"].strip(): dict(uraian=q["uraian"], satuan=q["satuan"], harga=_angka(q["harga"]), catatan=q.get("catatan") or "") for q in r if q.get("kode")}
    def muat(n):
        q = os.path.join(folder, n.replace("_contoh", "")); q = q if os.path.exists(q) else os.path.join(DATA, n)
        with open(q, encoding="utf-8") as g: return json.load(g)
    A, L = muat("ahsp_contoh.json"), muat("lumpsum_contoh.json")
    if not contoh:      # daftar harga proyek boleh hanya berisi yang dipunya: sisanya diisi harga contoh dan ditandai
        with open(os.path.join(DATA, "harga_contoh.csv"), newline="", encoding="utf-8-sig") as g:
            for q in csv.DictReader(g): H.setdefault(q["kode"], dict(uraian=q["uraian"], satuan=q["satuan"], harga=_angka(q["harga"]), catatan="HARGA CONTOH, belum ada di daftar harga proyek"))
    with open(os.path.join(DATA, "ahsp_contoh.json"), encoding="utf-8") as g: ada = {a["kode"] for a in A}; A += [a for a in json.load(g) if a["kode"] not in ada]
    with open(os.path.join(DATA, "lumpsum_contoh.json"), encoding="utf-8") as g: L = {**json.load(g), **L}
    return H, A, L, contoh


def _kode_pipa(r):
    b = r["bahan"][:1].upper() + r["bahan"][1:]; u = r["ukuran"].split(" x ")[0]; return [f"P.{r['jenis']}|{b}|{u}", f"P.{r['jenis']}||{u}"]


def susun(p, h, M, S, folder, judul):
    """-> (lembar, ringkas): lembar = {nama: dict(sel=[[...]], lebar, gaya)}"""
    H, A, LS, contoh = baca_harga(p, folder); V = bq.hitung(p, h, M, S); A = {a["kode"]: a for a in A}; peringatan = []; idx = {v["kode"]: i + 5 for i, v in enumerate(V)}
    cat = "HARGA CONTOH. Ganti kolom harga di tab Harga Dasar dengan harga setempat sebelum dipakai." if contoh else "Harga dari daftar harga proyek."
    # ---- analisa untuk pipa dan alat dibuat otomatis
    for v in V:
        if "harga" in v:
            r = v["harga"]; k = next((q for q in _kode_pipa(r) if q in H), None)
            if not k: k = _kode_pipa(r)[0]; H[k] = dict(uraian=v["uraian"], satuan=v["satuan"], harga=0, catatan="PENDING harga"); peringatan.append(f"Belum ada harga: {v['uraian']}")
            m = r["jenis"] == "Pipa"; v["ahs"] = f"AP.{int(v['kode'][4:]) + 1:02d}"; A[v["ahs"]] = dict(kode=v["ahs"], nama=v["uraian"] + " terpasang", satuan=v["satuan"], komponen=[["L.01", .08 if m else .05], ["L.02", .12 if m else .08], [k, 1.1 if m else 1]])
        if "alat" in v:
            k = "E." + str(v["alat"].get("bq") or v["alat"]["kode"])
            if k not in H: H[k] = dict(uraian=v["alat"]["nama"], satuan="unit", harga=0, catatan="PENDING harga"); peringatan.append(f"Belum ada harga: {v['alat']['nama']}")
            kecil = v["alat"].get("bq") == "diffuser"; v["ahs"] = "AE." + v["alat"]["kode"]; A[v["ahs"]] = dict(kode=v["ahs"], nama=v["uraian"] + " terpasang", satuan="unit", komponen=[["L.01", .1 if kecil else 1], ["L.02", .1 if kecil else 1], [k, 1]])
    vk = lambda k: idx.get(k); pakai = []
    def it(u, kv, ahs, spek=""): return dict(u=u, v=kv, ahs=ahs, spek=spek) if kv in idx and V[idx[kv] - 5]["nilai"] > 0 else None
    besi = lambda *el: dict(u="Pembesian ulir", besi=el, ahs="B.03", spek="Dari bar bending schedule") if S and any(b["elemen"] in el for b in S["bbs"]) else None
    ls = lambda k: dict(u=LS[k][0], ls=LS[k]) if k in LS else None
    luar = lambda v: v["alat"].get("bab") == "luar"
    I = [("I", "PERSIAPAN", [ls("mobilisasi"), it("Pembersihan dan pengukuran", "lahan", "T.01"), ls("sondir") if not p["tanah"]["ada_sondir"] else None, ls("k3")]),
         ("II", "PEKERJAAN TANAH", [it("Galian tanah", "galian", "T.02"), it("Pengeringan galian", "kering", "T.05", "Tidak boleh berhenti sebelum " + ("semua dinding tersambung" if S and S["waterstop"] else "tangki terisi air dan diurug")), it("Urugan kembali dipadatkan", "urugan", "T.03"), it("Urugan pasir di sekeliling tangki, disiram dan dipadatkan", "urug_pasir", "T.06", "Dikerjakan sambil tangki diisi air, tiap lapis 30 cm"), it("Buang sisa tanah", "buang", "T.04")]),
         ("III", "STRUKTUR BETON", [("Pelat dasar dan dudukan", [it("Lantai kerja 5 cm", "lk", "B.01"), it("Beton pelat dasar", "beton_dasar", "B.02"), it("Beton dudukan alat", "beton_pad", "B.02"), besi("Pelat dasar", "Dudukan alat"), it("Bekisting tepi", "bek_dasar", "B.04")]),
                                    ("Dinding, sekat, dan talang", [it("Beton dinding", "beton_dinding", "B.02"), it("Beton sekat", "beton_sekat", "B.02"), it("Beton talang", "beton_talang", "B.02"), besi("Dinding", "Tambahan kaki dinding", "L sudut dinding", "Sekat", "Tepi selongsong 6 inci", "Talang"), it("Bekisting dinding", "bek_dinding", "B.04"), it("Waterstop PVC 200 mm", "waterstop", "B.06")]),
                                    ("Pelat tutup", [it("Beton pelat tutup dan pelat injak", "beton_tutup", "B.02"), besi("Pelat tutup", "Tepi lubang"), it("Bekisting pelat tutup", "bek_tutup", "B.05")]), ("Perawatan", [it("Perawatan beton 7 hari", "rawat", "B.07"), ls("uji_bocor") if S and S["waterstop"] else None]),
                                    ("Tangki pabrikan", [it(v["uraian"], v["kode"], "K.01" if v["tangki"]["u"]["bahan"] == "frp" else "K.02", f"Tebal {v['tangki']['u']['t']:g} mm" + (f", rusuk tiap {v['tangki']['dinding']['rusuk']} mm" if v["tangki"]["dinding"]["rusuk"] else "") + ", sekat, nosel, dan manhole dari pabrik") for v in V if "tangki" in v] + [it("Angkur dan sabuk tangki", "angkur", "K.03"), ls("kirim_tangki") if M.tangki else None, ls("uji_tangki") if M.tangki else None])]),
         ("IV", "ISIAN DAN PASANGAN DALAM BAK", [it("Rolag bata kerucut", "rolag", "I.01"), it("Isian sirtu-semen", "sirtu", "I.02"), it("Adukan sudut 20 x 20 cm", "adukan", "I.03"), it("Beton isian miring", "isian", "I.04"), it("Sekat setengah bata", "bata", "I.05"), it("Balok latei", "latei", "I.04"), it("Plester kedap kerucut dan sekat", "plester_k", "F.01")]),
         ("V", "PERPIPAAN", [("Pipa", [it(v["uraian"], v["kode"], v["ahs"]) for v in V if "harga" in v and v["harga"]["jenis"] == "Pipa"]), ("Katup dan alat ukur", [it(v["uraian"], v["kode"], v["ahs"]) for v in V if "harga" in v and v["harga"]["jenis"] in ("Ball valve", "Check valve", "Foot valve", "Meter air", "Pressure gauge")]),
                             ("Fitting, klem, dan selongsong", [it(v["uraian"], v["kode"], v["ahs"]) for v in V if "harga" in v and v["harga"]["jenis"] not in ("Pipa", "Ball valve", "Check valve", "Foot valve", "Meter air", "Pressure gauge")]), ("Pengujian", [it("Selang dosing klorin", "selang", "S.05"), ls("uji_pipa")])]),
         ("VI", "SISTEM IPAL", [("Peralatan", [dict(u=v["uraian"], v=v["kode"], ahs=v["ahs"], spek=v["alat"]["spek"]) for v in V if "alat" in v and not luar(v)]), ("Media", [it("Media sarang tawon", "media", "S.01"), it("Media bergerak HDPE", "media_apung", "S.07"), it("Rangka siku galvanis", "rangka", "S.02"), it("Tube settler", "settler", "S.03"), it("Sekat PVC kontak klorin", "pvc", "S.04")]), ("Menjalankan sistem", [ls("startup"), ls("lab"), ls("asbuilt")])]),
         ("VII", "PEKERJAAN DI LUAR AREA IPAL", [dict(u=v["uraian"], v=v["kode"], ahs=v["ahs"], spek=v["alat"]["spek"]) for v in V if "alat" in v and luar(v)]),
         ("VIII", "LISTRIK", [it("Sambungan listrik tiap alat", "titik", "S.06")]),
         ("IX", "PENYELESAIAN", [it("Pelapis kedap dalam bak", "kedap", "F.02"), it("Acian dinding luar", "plester", "F.01"), it("Cat dinding luar", "plester", "F.03"), it("Railing tinggi 1,10 m", "railing", "F.04"), it("Tangga baja galvanis", "tangga", "F.05"), it("Tutup manhole", "manhole", "F.06"), it("Kanopi filter dan panel", "kanopi", "F.07")])]
    L = {}
    # ---- Harga Dasar
    dipakai = set()
    def tandai(q):
        for x in q:
            if x is None: continue
            if isinstance(x, tuple): tandai(x[1])
            elif x.get("ahs"): pakai.append(x["ahs"])
    for _, _, q in I: tandai(q)
    pakai = list(dict.fromkeys(pakai)); dipakai = {k for a in pakai for k, _ in A[a]["komponen"]}; hd = [k for k in H if k in dipakai]; HR = {k: i + 5 for i, k in enumerate(hd)}
    peringatan += [f"Masih harga contoh: {H[k]['uraian']}" for k in hd if H[k]["catatan"].startswith("HARGA CONTOH")]
    for k in dipakai - set(H): raise SystemExit(f"Kode harga {k} tidak ada di daftar harga.")
    L["Harga Dasar"] = dict(lebar=[34, 52, 12, 18, 30], kepala=4, sel=[["HARGA DASAR"], [cat], [], ["Kode", "Uraian", "Satuan", "Harga (Rp)", "Catatan"]] + [[k, H[k]["uraian"], H[k]["satuan"], H[k]["harga"], H[k]["catatan"]] for k in hd], isian=["D"])
    # ---- AHSP
    R = [["ANALISA HARGA SATUAN"], ["Biaya umum dan keuntungan (%)", None, None, None, None, p["rab"]["persen_umum_untung"]], ["Koefisien contoh, sesuaikan dengan AHSP daerah dan produktivitas tim."], []]; HS = {}; tebal = []
    for a in pakai:
        q = A[a]; tebal.append(len(R) + 1); R.append([a, q["nama"], q["satuan"]]); R.append(["Kode", "Komponen", "Satuan", "Koefisien", "Harga dasar", "Jumlah"]); a0 = len(R) + 1
        for k, n in sorted(q["komponen"], key=lambda z: {"L": 0, "A": 2}.get(z[0][0], 1)): i = len(R) + 1; R.append([k, f"='Harga Dasar'!B{HR[k]}", f"='Harga Dasar'!C{HR[k]}", n, f"='Harga Dasar'!D{HR[k]}", f"=D{i}*E{i}"])
        i = len(R) + 1; R.append([None, "Jumlah biaya langsung", None, None, None, f"=SUM(F{a0}:F{i - 1})"]); R.append([None, "Biaya umum dan keuntungan", None, None, None, f"=F{i}*$F$2/100"]); R.append([None, "Harga satuan", None, None, None, f"=ROUND(F{i}+F{i + 1},0)"]); HS[a] = i + 2; tebal.append(i + 2); R.append([])
    L["AHSP"] = dict(lebar=[34, 52, 12, 12, 18, 18], sel=R, tebal=tebal, isian=["F2"])
    # ---- Volume
    L["Volume"] = dict(lebar=[14, 50, 10, 14, 60, 20], kepala=4, sel=[["VOLUME PEKERJAAN"], ["Dihitung dari model data revisi " + f"{p['revisi']:02d}"], [], ["Kode", "Uraian", "Satuan", "Nilai", "Cara hitung", "Sumber"]] + [[f"V.{i:03d}", v["uraian"], v["satuan"], v["nilai"], v["cara"], v["sumber"]] for i, v in enumerate(V, 1)])
    # ---- BBS
    if S:
        q = [["BAR BENDING SCHEDULE"], ["Panjang potong sudah dikurangi susut bengkokan 2 x diameter tiap bengkokan"], [], ["Kode", "Elemen", "Diameter", "Jarak", "Bentuk", "Kaki (mm)", "Jumlah", "Potong (mm)", "Total (m)", "Berat (kg)"]]
        for b in S["bbs"]: i = len(q) + 1; q.append([b["kode"], b["elemen"], b["d"], b["jarak"] or None, b["bentuk"], " / ".join(str(k) for k in b["kaki"]), b["jumlah"], b["potong"], f"=G{i}*H{i}/1000", f"=I{i}*C{i}^2*0.006165"])
        n = len(q); q.append([None, "Jumlah", None, None, None, None, f"=SUM(G5:G{n})", None, f"=SUM(I5:I{n})", f"=SUM(J5:J{n})"]); L["BBS"] = dict(lebar=[12, 28, 10, 10, 10, 34, 10, 14, 14, 14], kepala=4, sel=q, tebal=[n + 1])
    # ---- RAB
    R = [["RENCANA ANGGARAN BIAYA"], [judul], [p["lokasi"] or "Lokasi belum diisi"], [cat], [], ["No.", "Uraian pekerjaan", "Spesifikasi", "Satuan", "Volume", "Harga satuan (Rp)", "Jumlah (Rp)", "Analisa"]]; sub = []; rk = []; bg = []; tebal = []
    def tulis(q, no, baris):
        i = len(R) + 1; j = f"=E{i}*F{i}"
        if "ls" in q: R.append([no, q["u"], "", q["ls"][1], 1, q["ls"][2], j, "Lumpsum"])
        elif "besi" in q: R.append([no, q["u"], q["spek"], "kg", "=" + "+".join(f'SUMIF(BBS!$B:$B,"{e}",BBS!$J:$J)' for e in q["besi"]), f"=AHSP!F{HS['B.03']}", j, "B.03"])
        else: v = V[idx[q["v"]] - 5]; R.append([no, q["u"], q.get("spek", ""), v["satuan"], f"=Volume!D{idx[q['v']]}", f"=AHSP!F{HS[q['ahs']]}", j, q["ahs"]])
        baris.append(i)
    romawi = iter(("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"))
    for _, nm, q in I:
        q = [(x[0], [z for z in x[1] if z]) if isinstance(x, tuple) else x for x in q if x]; q = [x for x in q if not isinstance(x, tuple) or x[1]]
        if not q: continue
        no = next(romawi)
        R.append([no, nm]); bg.append(len(R)); baris = []; n = 0
        for x in q:
            n += 1
            if isinstance(x, tuple):
                R.append([n, x[0]]); tebal.append(len(R))
                for k, z in enumerate(x[1]): tulis(z, chr(97 + k) if k < 26 else "a" + chr(97 + k - 26), baris)
            else: tulis(x, n, baris)
        R.append([None, f"Jumlah {nm.lower()}".replace("ipal", "IPAL"), None, None, None, None, f"=SUM(G{baris[0]}:G{baris[-1]})"]); sub.append(len(R)); tebal.append(len(R)); rk.append((no, nm, len(R))); R.append([])
    i = len(R) + 1; R += [[None, "Jumlah", None, None, None, None, "=" + "+".join(f"G{s}" for s in sub)], [None, f"PPN {p['rab']['ppn']:g}%", None, None, None, None, f"=G{i}*{p['rab']['ppn'] / 100}"], [None, "Total", None, None, None, None, f"=G{i}+G{i + 1}"], [None, "Dibulatkan", None, None, None, None, f"=ROUNDUP(G{i + 2}/1000000,0)*1000000"]]; tebal += [i, i + 2, i + 3]
    L["RAB"] = dict(lebar=[6, 46, 44, 9, 10, 17, 18, 13], kepala=6, sel=R, tebal=tebal, bagian=bg)
    # ---- Rekap
    q = [["REKAPITULASI"], [judul], [cat], [], ["No.", "Pekerjaan", "Jumlah (Rp)", "Porsi"]]; a0 = 6
    for no, nm, r in rk: q.append([no, nm.capitalize().replace("ipal", "IPAL"), f"=RAB!G{r}", f"=C{len(q) + 1}/RAB!$G${i}"])
    n = len(q); q += [[None, "Jumlah", f"=SUM(C6:C{n})"], [None, f"PPN {p['rab']['ppn']:g}%", f"=RAB!G{i + 1}"], [None, "Total dibulatkan", f"=RAB!G{i + 3}"], [], [None, "Biaya per m3/hari", f"=C{n + 3}/{h['Q']}"], [None, "Selisih rekap dan RAB (harus 0)", f"=C{n + 1}-RAB!G{i}"]]
    if p["budget"]: q.append([None, "Budget user", p["budget"]]); q.append([None, "Sisa budget", f"=C{len(q)}-C{n + 3}"])
    q += [[], [None, "Belum termasuk: pembebasan lahan, sambungan listrik baru, jalan akses, izin lingkungan, dan pondasi khusus bila tanah lunak."], [None, "Harga alat wajib dikonfirmasi dengan penawaran resmi."], [], [], [None, "Disiapkan oleh,", "Disetujui oleh,"], [], [], [], [None, "(.....................................)", "(..............................)"]]; L["Rekap"] = dict(lebar=[7, 60, 24, 10], kepala=5, sel=q, tebal=[n + 1, n + 3], porsi=True)
    urut = ["Rekap", "RAB", "Volume", "BBS", "AHSP", "Harga Dasar"]; return {k: L[k] for k in urut if k in L}, dict(peringatan=peringatan, contoh=contoh, volume=V, bq=I, idx=idx)


def tulis_xlsx(L, file, info=()):
    """info: teks kecil di kanan atas tiap lembar, misalnya revisi dan tanggal"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter as K
    AKSEN = "1F4E5F"; isi = lambda c: PatternFill("solid", fgColor=c); garis = lambda c, s="thin": Side(style=s, color=c); huruf = lambda **k: Font(**{"name": "Arial", "size": 10, "color": "26323A", **k})
    w = Workbook(); w.remove(w.active)
    for nm, l in L.items():
        s = w.create_sheet(nm); s.sheet_view.showGridLines = False; kepala = l.get("kepala"); n = len(l["lebar"]); K0 = l["sel"][kepala - 1] if kepala else []; bag, teb = l.get("bagian", []), l.get("tebal", [])
        rata = ["center" if q in ("No.", "Satuan", "Analisa", "Sumber", "Diameter", "Bentuk") else None for q in K0] + [None] * n
        for i, b in enumerate(l["sel"], 1):
            for j, v in enumerate(b, 1):
                if v is None or v == "": continue
                if isinstance(v, str) and not v.startswith("="): v = re.sub(r"\bm([23])\b", lambda q: "m²" if q[1] == "2" else "m³", v)
                angka = isinstance(v, (int, float)) or isinstance(v, str) and v.startswith("="); c = s.cell(i, j, v); atas = i < (kepala or 2)
                c.font = huruf(size=16, bold=True, color=AKSEN) if i == 1 else huruf(color="65727B") if atas and kepala else huruf()
                c.alignment = Alignment(horizontal="left" if atas and kepala else rata[j - 1] or ("right" if angka and not (nm == "AHSP" and j in (2, 3)) else "left"), vertical="center", wrap_text=i >= (kepala or 1) and isinstance(v, str) and not angka, indent=1 if kepala and i > kepala and not rata[j - 1] else 0)
                if angka: c.number_format = "#,##0.00" if (nm, K(j)) in (("Volume", "D"), ("BBS", "I"), ("BBS", "J")) or kepala and j <= len(K0) and K0[j - 1] == "Volume" and i > kepala else "0.0000" if nm == "AHSP" and j == 4 else "0.0%" if nm.startswith("Rekap") and K0[j - 1:j] == ["Porsi"] else "#,##0"
            ada = b and any(v not in (None, "") for v in b)
            if kepala and i > kepala and ada and not (nm.startswith("Rekap") and i > l.get("akhir", 10 ** 6)):
                for j in range(1, n + 1): s.cell(i, j).border = Border(bottom=garis("DFE4E7"))
            if i == kepala:
                s.row_dimensions[i].height = 30
                for j in range(1, n + 1): c = s.cell(i, j); c.font = huruf(bold=True, color="FFFFFF"); c.fill = isi(AKSEN); c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            elif i in bag:
                s.row_dimensions[i].height = 20
                for j in range(1, n + 1): c = s.cell(i, j); c.font = huruf(bold=True, color=AKSEN); c.fill = isi("DCE8EC"); c.alignment = Alignment(horizontal=rata[j - 1] or ("right" if isinstance(c.value, (int, float)) else "left"), vertical="center", indent=0 if rata[j - 1] else 1)
            elif i in teb:
                total = not b[0]
                for j in range(1, n + 1):
                    c = s.cell(i, j); c.font = huruf(bold=True)
                    if total: c.fill = isi("F1F4F6"); c.border = Border(top=garis("8AA3AD"), bottom=garis("8AA3AD"))
        for j, x in enumerate(l["lebar"], 1): s.column_dimensions[K(j)].width = x
        for q in l.get("isian", []):
            for c in ([s[q]] if q[-1].isdigit() else [s[f"{q}{r}"] for r in range((kepala or 1) + 1, len(l["sel"]) + 1)]): c.fill = isi("FFF8E1")
        for i, q in enumerate(info[:3], 1):
            if n > 2 and s.cell(i, n).value is None: c = s.cell(i, n, q); c.font = huruf(size=9, color="65727B"); c.alignment = Alignment(horizontal="right", vertical="center")
        s.row_dimensions[1].height = 26
        if kepala: s.freeze_panes = s.cell(kepala + 1, 1); s.print_title_rows = f"{kepala}:{kepala}"
        tegak = sum(l["lebar"]) < 110; s.page_setup.orientation = "portrait" if tegak else "landscape"; s.page_setup.paperSize = 9; s.page_setup.fitToWidth = 1; s.page_setup.fitToHeight = 0; s.sheet_properties.pageSetUpPr.fitToPage = True
        m = s.page_margins; m.left = m.right = .55; m.top = .6; m.bottom = .7; s.print_options.horizontalCentered = True; s.oddFooter.left.text = l["sel"][1][0] if len(l["sel"]) > 1 and l["sel"][1] and nm.startswith(("Rekap", "RAB")) else nm; s.oddFooter.right.text = "Halaman &P dari &N"; s.oddFooter.left.size = s.oddFooter.right.size = 8
    w.save(file); return file


def nilai(L):
    """hitung semua rumus di Python supaya angka bisa diperiksa tanpa membuka Excel -> {(lembar, 'G10'): nilai}"""
    import re
    C = {}; S = {n: l["sel"] for n, l in L.items()}
    def kol(a): return sum((ord(c) - 64) * 26 ** i for i, c in enumerate(reversed(a))) - 1
    def g(n, a):
        m = re.fullmatch(r"\$?([A-Z]+)\$?(\d+)", a); j, i = kol(m[1]), int(m[2]) - 1; k = (n, i, j)
        if k in C: return C[k]
        b = S[n][i] if i < len(S[n]) else []; v = b[j] if j < len(b) else None; C[k] = v = hit(n, v[1:]) if isinstance(v, str) and v.startswith("=") else v; return v
    def rentang(n, a, b): x, y = re.fullmatch(r"([A-Z]+)(\d+)", a), re.fullmatch(r"([A-Z]+)(\d+)", b); return [g(n, f"{x[1]}{i}") for i in range(int(x[2]), int(y[2]) + 1)]
    def hit(n, e):
        def sumif(m): a, kr, b = m[1], m[2], m[3]; return repr(sum(float(g("BBS", f"J{i + 1}") or 0) for i in range(4, len(S["BBS"])) if len(S["BBS"][i]) > 1 and S["BBS"][i][1] == kr))
        e = re.sub(r'SUMIF\((BBS![^,]+),"([^"]+)",([^)]+)\)', sumif, e); e = re.sub(r"SUM\(([A-Z]+\d+):([A-Z]+\d+)\)", lambda m: repr(sum(float(q) for q in rentang(n, m[1], m[2]) if isinstance(q, (int, float)))), e)
        m = re.fullmatch(r"(?:'([^']+)'|([A-Za-z]+))!(\$?[A-Z]+\$?\d+)", e)
        if m: return g(m[1] or m[2], m[3])
        e = re.sub(r"(?:'([^']+)'|([A-Za-z]+))!(\$?[A-Z]+\$?\d+)", lambda m: repr(float(g(m[1] or m[2], m[3]) or 0)), e); e = re.sub(r"(?<![A-Za-z'\d.])\$?([A-Z]+)\$?(\d+)(?!\()", lambda m: repr(float(g(n, m[1] + m[2]) or 0)), e).replace("^", "**")
        import math
        return eval(e, {"__builtins__": {}}, {"ROUND": lambda a, b: math.floor(a * 10 ** b + .5) / 10 ** b, "ROUNDUP": lambda a, b: math.ceil(a * 10 ** b - 1e-9) / 10 ** b})
    return {(n, i, j): g(n, _huruf(j) + str(i + 1)) for n in S for i, b in enumerate(S[n]) for j, v in enumerate(b) if v is not None}


def _huruf(j):
    s = ""; j += 1
    while j: j, r = divmod(j - 1, 26); s = chr(65 + r) + s
    return s
