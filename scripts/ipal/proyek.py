"""Satu file data proyek (proyek.json): sumber semua output, gerbang, dan tanda hasil yang harus dibuat ulang."""
import copy, datetime, hashlib, json, os, uuid

BAWAAN = {
    "versi_data": 1,
    "kunci": "",           # tanda pengenal proyek, dipakai untuk mengenali model SketchUp yang sama
    "revisi": 0,
    "nama": "", "pemilik": "", "lokasi": "", "perusahaan": "", "kode": "IPAL",
    "limbah": {"jenis": "domestik", "sumber": "", "ada_minyak": True,
               "mutu": {"BOD": 250, "COD": 500, "TSS": 220, "NH3": 30, "minyak": 50, "alkalinitas": 250, "coliform": 1e7, "suhu": 28, "pH": 7.2},
               "hasil_lab": False, "racun": [], "proses_asal": ""},
    "debit": {"m3_hari": None, "orang": None, "jumlah_unit": 1, "liter_orang_hari": None, "pola": "belum tahu", "pola_jam": None, "jam_umpan": 20},
    "buangan": {"tujuan": "drainase"},
    "baku_mutu_khusus": None,
    "lahan": {"panjang": None, "lebar": None, "catatan": ""},
    "pipa_masuk": {"dasar": -0.10, "dn": 100},
    "tanah": {"ada_sondir": False, "berat": 17.8, "phi": 25, "muka_air_tanah": 0.0, "izin_kpa": 60, "beban_permukaan": 10, "SDS": 0.7},
    "listrik": {"fasa": 3, "daya_tersedia_kw": None},
    "budget": None,
    "sistem": {"filter_pasir": "auto", "filter_karbon": "auto", "klorin": True, "unit_depan": [], "blower_jalan": 1, "blower_cadangan": 1},
    "ukuran": {},          # paksa ukuran: lebar, gt, eq, presed, anaerob, aerob, sed (mm) dan elevasi
    "struktur": {"fc": 30, "fy": 420, "t_dinding": 200, "t_sekat": 150, "t_dasar": 250, "t_tutup": 120},
    "letak": {"putar": 0, "tangga": "belakang", "masuk": "belakang", "keluar_x": None},   # susunan bawaan: putar 0 atau 180 derajat, tangga "belakang" atau "depan" (sisi filter), pipa masuk "belakang", "samping", atau "tidak ada" (semua air datang lewat pipa tekan di tambahan), ujung pipa keluar. Koordinat di tambahan ditulis sebelum diputar
    "tambahan": {"sel": [], "sekat": [], "tutup": [], "alat": [], "pipa": []},   # bentuk bebas di luar susunan bawaan
    "tangki": {"tebal_pelat": None, "lebih": None, "pelat_tutup": None, "lebih_maks": 600, "angkur_kn": None},   # tangki pabrikan, kosong = dicari sendiri
    "opsi": [],            # pilihan lain yang perlu diketahui user: {"judul","isi","hemat","risiko","sumber","tanggal"}
    "opsi_dicek": "",      # tanggal riset opsi terakhir (YYYY-MM-DD)
    "pilihan": {"bahan": [], "tanpa": [], "tarif_kwh": 1500, "ongkos_sedot_m3": 250000, "tahun": 10, "harga": {}, "alasan": ""},   # batasan untuk pencari rancangan
    "susunan": "bawaan",   # "bawaan" atau "bebas" (semua bak diambil dari tambahan)
    "rab": {"persen_umum_untung": 10, "ppn": 11, "file_harga": None},
    "kop": {"perusahaan": "", "arsitek": "", "struktur": "", "kontraktor": "", "status": "REVIEW", "sudah_ditanya": False},
    "gambar": {"tanpa": [], "potongan": [], "detail": []},   # nomor lembar yang tidak dipakai, potongan tambahan {"sumbu","posisi"}, detail tambahan {"judul","kotak"}
    "asumsi": [], "tanya_terbuka": [],
}

# hasil -> bagian data yang dipakainya. Kalau bagian itu berubah, hasil ditandai harus dibuat ulang.
_DESAIN = ["limbah", "debit", "buangan", "baku_mutu_khusus", "pipa_masuk", "sistem", "ukuran", "letak", "tambahan", "susunan", "struktur", "tanah", "tangki"]
_JUDUL = ["nama", "pemilik", "lokasi", "perusahaan"]
HASIL = {
    "outline": _DESAIN + _JUDUL + ["lahan", "listrik", "budget", "asumsi", "tanya_terbuka", "opsi", "opsi_dicek", "pilihan"],
    "pid": _DESAIN + _JUDUL,
    "model": _DESAIN,
    "struktur": _DESAIN + _JUDUL,
    "rab": _DESAIN + _JUDUL + ["rab"],
    "gambar": _DESAIN + _JUDUL + ["kop", "gambar"],
}
GERBANG = [
    (1, "Tanya kondisi", []),
    (2, "Outline dan P&ID", ["outline", "pid"]),
    (3, "Model 3D dan RAB/BQ", ["model", "rab"]),
    (4, "Struktur dan daftar gambar", ["struktur"]),
    (5, "Gambar kerja dan finalisasi", ["gambar", "rab", "outline", "pid"]),
]


def gabung(a, b):
    o = copy.deepcopy(a)
    for k, v in (b or {}).items():
        o[k] = gabung(o[k], v) if isinstance(v, dict) and isinstance(o.get(k), dict) else copy.deepcopy(v)
    return o


class Proyek:
    def __init__(self, folder):
        self.folder = os.path.abspath(folder)
        self.file = os.path.join(self.folder, "proyek.json")
        with open(self.file, encoding="utf-8") as f: self.asli = json.load(f)
        self.d = gabung(BAWAAN, self.asli)
        self.file_status = os.path.join(self.folder, "_kerja", "status.json")
        self.status = {"gerbang": {}, "hasil": {}}
        if os.path.exists(self.file_status):
            with open(self.file_status, encoding="utf-8") as f: self.status = json.load(f)

    @staticmethod
    def baru(folder, data=None):
        os.makedirs(folder, exist_ok=True)
        f = os.path.join(folder, "proyek.json")
        if os.path.exists(f): raise SystemExit(f"{f} sudah ada, tidak ditimpa.")
        with open(f, "w", encoding="utf-8") as h: json.dump(gabung(BAWAAN, {"kunci": uuid.uuid4().hex[:12], **(data or {})}), h, ensure_ascii=False, indent=1)
        return Proyek(folder)

    def simpan(self):
        with open(self.file, "w", encoding="utf-8") as h: json.dump(self.asli, h, ensure_ascii=False, indent=1)

    def _simpan_status(self):
        os.makedirs(os.path.dirname(self.file_status), exist_ok=True)
        with open(self.file_status, "w", encoding="utf-8") as h: json.dump(self.status, h, ensure_ascii=False, indent=1)

    def path(self, *a):
        p = os.path.join(self.folder, *a); os.makedirs(os.path.dirname(p), exist_ok=True); return p

    def nama_file(self, jenis, akhiran):
        """nama file selalu memuat nomor revisi supaya versi lama tidak tertukar"""
        n = "".join(c if c.isalnum() or c in " -" else " " for c in (self.d["nama"] or "IPAL")).strip()
        return self.path("Hasil", f"{' '.join(n.split())} - {jenis} r{self.d['revisi']:02d}{akhiran}")

    @property
    def kunci(self): return self.d["kunci"] or hashlib.sha256(self.folder.encode()).hexdigest()[:12]

    @property
    def judul(self): return self.d["nama"] or f"IPAL {self.d['debit']['m3_hari']:g} m3/hari"

    def kurang(self):
        """data wajib yang belum ada; tahap berikutnya boleh jalan kalau ditulis sebagai asumsi"""
        d = self.d; k = []
        if not d["debit"]["m3_hari"] and not d["debit"]["orang"]: k.append("debit harian atau jumlah orang")
        if not d["nama"]: k.append("nama proyek")
        if d["limbah"]["jenis"] != "domestik":
            if not d["limbah"]["hasil_lab"]: k.append("hasil lab air limbah")
            if not d["limbah"]["proses_asal"]: k.append("proses asal limbah")
            if not (d["baku_mutu_khusus"] or {}).get("batas"): k.append("baku mutu sektor atau izin")
        return k

    # ---- gerbang dan hasil basi
    def sidik(self, hasil):
        return hashlib.sha256(json.dumps({k: self.d.get(k) for k in HASIL[hasil]}, sort_keys=True).encode()).hexdigest()[:16]

    def sidik_pilihan(self):
        """data yang menentukan hasil pencarian rancangan; bentuk bak yang sedang dipakai tidak termasuk"""
        q = {n: self.d.get(n) for n in ("limbah", "debit", "buangan", "baku_mutu_khusus", "lahan", "pipa_masuk", "tanah", "listrik", "rab", "tangki")}; q["pilihan"] = {a: b for a, b in self.d["pilihan"].items() if a != "alasan"}; return hashlib.sha256(json.dumps(q, sort_keys=True).encode()).hexdigest()[:16]

    def catat(self, hasil, files):
        self.status["hasil"][hasil] = {"sidik": self.sidik(hasil), "revisi": self.d["revisi"], "waktu": datetime.datetime.now().isoformat(timespec="seconds"),
                                       "file": [os.path.relpath(f, self.folder) for f in files]}
        self._simpan_status()

    def basi(self): return [h for h, v in self.status["hasil"].items() if v["sidik"] != self.sidik(h)]

    def setujui(self, no, kata):
        if not (kata or "").strip(): raise SystemExit("Tulis kata persetujuan user apa adanya.")
        for n, nama, perlu in GERBANG:
            if n < no and str(n) not in self.status["gerbang"]: raise SystemExit(f"Gerbang {n} ({nama}) belum disetujui.")
            if n == no:
                b = [h for h in perlu if h not in self.status["hasil"] or h in self.basi()]
                if b: raise SystemExit("Belum ada atau harus dibuat ulang dulu: " + ", ".join(b))
        self.status["gerbang"][str(no)] = {"kata": kata, "revisi": self.d["revisi"], "waktu": datetime.datetime.now().isoformat(timespec="seconds")}
        self._simpan_status()

    def boleh(self, no):
        """tahap no boleh dikerjakan kalau gerbang sebelumnya sudah disetujui"""
        return no == 1 or str(no - 1) in self.status["gerbang"]

    def ringkas(self):
        b = self.basi(); o = [f"{self.judul}, revisi {self.d['revisi']:02d}"]
        for n, nama, _ in GERBANG:
            g = self.status["gerbang"].get(str(n)); o.append(f"  gerbang {n} {nama}: " + (f"disetujui r{g['revisi']:02d}" if g else "belum"))
        for h, v in self.status["hasil"].items(): o.append(f"  {h}: r{v['revisi']:02d}" + (" HARUS DIBUAT ULANG" if h in b else " cocok dengan data") + " | " + ", ".join(v["file"]))
        if self.kurang(): o.append("  belum ada: " + "; ".join(self.kurang()))
        return "\n".join(o)
