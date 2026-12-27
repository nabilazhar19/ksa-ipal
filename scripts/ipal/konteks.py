"""Konteks tapak untuk model SketchUp: massa bangunan sekitar, area hijau, bak di luar IPAL, dan jalur pipa ke IPAL.
Hanya gambar. Tidak ikut hitungan, RAB, atau gambar kerja, dan disembunyikan di scene IPAL."""
from .geo import balok, kotak, silinder, tabung

TAG = {"konteks": "23 Konteks tapak", "jalur": "24 Jalur pipa luar", "label_tapak": "25 Label tapak"}
WARNA = {"massa": "#E9E7E1", "massa_utama": "#D8D3C8", "hijau_tapak": "#C9DDB8", "lahan": "#F1F0EC", "sorot_a": "#0A6CFF", "sorot_b": "#0A8A3A", "sorot_teks_a": "#0A4FC0", "sorot_teks_b": "#0A6B2E"}
TEMBUS = {"massa_utama": .45, "sorot_a": .8, "sorot_b": .8}


def segitiga(p):
    """potong poligon datar (boleh cekung) menjadi segitiga, arah berlawanan jarum jam"""
    p = [tuple(map(float, q)) for q in p]; p = p[:-1] if p[0] == p[-1] else p
    sil = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) < 0: p.reverse()
    asli, o = list(p), []
    while len(p) > 3:
        for i in range(len(p)):
            a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]; s = sil(a, b, c)
            if s < 0 or any(sil(a, b, q) >= 0 and sil(b, c, q) >= 0 and sil(c, a, q) >= 0 for q in p if q not in (a, b, c)): continue
            if s > 1e-6: o.append((a, b, c))
            del p[i]; break
        else: raise ValueError("Garis batas konteks saling memotong, periksa titiknya.")
    return asli, o + [tuple(p)]


def prisma(titik, z0, z1):
    p, s = segitiga(titik); n = len(p)
    return [[[x, y, z1] for x, y in t] for t in s] + [[[x, y, z0] for x, y in reversed(t)] for t in s] + [[[*p[i], z0], [*p[(i + 1) % n], z0], [*p[(i + 1) % n], z1], [*p[i], z1]] for i in range(n)]


def pasang(d, k):
    """tambahkan konteks ke data model d. Semua ukuran mm, titik nol sama dengan IPAL."""
    if not k: return
    d["tag"] = {**d["tag"], **TAG}; d["warna"] = {**d["warna"], **WARNA}; d["tembus"] = {**d["tembus"], **TEMBUS}
    r = lambda F: [[[round(float(c), 1) for c in q] for q in f] for f in F]; b = lambda nama, tag, bagian, info="": d["benda"].append(dict(nama=nama, tag=tag, info=info, bagian=[[w, r(f)] for w, f in bagian]))
    if k.get("lahan"): b("Muka tanah tapak", "konteks", [("lahan", [[[x, y, -10] for x, y in t] for q in k["lahan"] for t in segitiga(q)[1]])])
    for q in k.get("bingkai", []): x0, x1, y0, y1 = q; b("Batas area IPAL", "jalur", [("merah", balok([[x0 - 250, x1 + 250, y0 - 250, y1 + 250, 0, 40]], [[x0, x1, y0, y1, -10, 50]])[0])])
    for q in k.get("hijau", []): b(q.get("nama", "Area hijau"), "konteks", [("hijau_tapak", prisma(q["titik"], -10, 10))])
    for q in k.get("massa", []): b(q["nama"], "konteks", [("massa_utama" if q.get("utama") else "massa", prisma(q["titik"], 0, q["tinggi"]))], q.get("info", "Tinggi asumsi"))
    for q in k.get("bak", []):
        x, y = q["pusat"]
        if q.get("tiang"): b(f"Tiang penanda {q['nama']}", "jalur", [("merah", silinder(x + 700, y - 700, 200, q["tiang"] + 60, 260))], "Penanda, bukan bagian desain")
        a, t, h = q["dalam"] / 2, q["tebal"], q["kedalaman"]; l = a + t; m = 400
        b(q["nama"], "jalur", [("beton", balok([[x - l, x + l, y - l, y + l, -h - t, 100]], [[x - a, x + a, y - a, y + a, -h, 200]])[0]), ("merah", balok([[x - l, x + l, y - l, y + l, 100, 220]], [[x - m, x + m, y - m, y + m, 50, 300]])[0]), ("galv", kotak(x - m, x + m, y - m, y + m, 170, 200))], q.get("info", ""))
    for q in k.get("pipa", []):
        b(q["nama"], "jalur", [("hitam", tabung(q["jalur"], q["od"], n=8))], q.get("info", ""))
        for i, z in enumerate(q.get("sorot", [q["jalur"]])): b(f"Penanda {q['nama']} {i + 1}", "jalur", [(q["warna"], tabung(z, q.get("lebar", 350), n=8))], "Penanda jalur, bukan ukuran pipa"); d["benda"][-1]["tanpa_garis"] = True
    d["tulisan"] = [dict(teks=q["teks"], p=q["p"], tinggi=q["tinggi"], bahan=q.get("bahan", "abu"), tag="label_tapak") for q in k.get("tulisan", [])]
    for a in d["adegan"]:
        if "hanya" not in a: a["tanpa"] = list(a.get("tanpa") or []) + list(TAG)
    n = len(d["adegan"]) + 1; t = ["besi", "potong", "label", "tanah"]
    for i, (nama, x) in enumerate((("Tapak dari barat daya", dict(arah=[.3, .62, -1.0])), ("Tapak dari tenggara", dict(arah=[-.4, .62, -1.05])), ("Tapak denah", dict(arah=[0, 0, -1], atas=[0, 1, 0], paralel=True)))): d["adegan"].append(dict(nama=f"{n + i:02d} {nama}", tanpa=t, **x))
