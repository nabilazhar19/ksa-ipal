"""Mengirim perintah ke plugin ksa-ipal di SketchUp yang sedang terbuka, lewat file di folder aplikasi milik user."""
import json, os, sys, time, uuid


def rumah():
    if os.environ.get("KSA_IPAL_HOME"): return os.environ["KSA_IPAL_HOME"]
    if os.name == "nt": return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~\\AppData\\Local"), "ksa-ipal")
    if sys.platform == "darwin": return os.path.expanduser("~/Library/Application Support/ksa-ipal")
    return os.path.expanduser("~/.local/share/ksa-ipal")


def _p(*a): return os.path.join(rumah(), "jembatan", *a)


class Galat(Exception): pass


def hidup():
    """keadaan SketchUp terakhir, atau None kalau pluginnya tidak berjalan"""
    try:
        with open(_p("hidup.json"), encoding="utf-8") as f: k = json.load(f)
    except (OSError, ValueError): return None
    k["umur"] = time.time() - k["waktu"]; return k


PETUNJUK = "SketchUp belum tersambung. Buka SketchUp (kalau sudah terbuka, simpan dulu lalu tutup dan buka lagi sekali supaya plugin ksa-ipal termuat). Cek juga Extensions > Extension Manager: ksa-ipal harus aktif."


def kirim(perintah, tunggu=60, **k):
    h = hidup()
    if h is None or h["umur"] > 900: raise Galat(PETUNJUK)      # denyut boleh telat: SketchUp berhenti berdenyut saat dialog terbuka atau sedang sibuk
    os.makedirs(_p("masuk"), exist_ok=True); os.makedirs(_p("keluar"), exist_ok=True); i = f"{time.time_ns()}-{uuid.uuid4().hex[:6]}"; f = _p("masuk", i + ".json"); o = _p("keluar", i + ".json"); batas = time.time() + tunggu
    with open(f + ".sementara", "w", encoding="utf-8") as q: json.dump(dict(k, perintah=perintah, batas=int(batas)), q, ensure_ascii=False)
    os.replace(f + ".sementara", f)
    while time.time() < batas:
        if os.path.exists(o):
            with open(o, encoding="utf-8") as q: j = json.load(q)
            os.remove(o)
            if not j["ok"]: raise Galat(j["galat"] + ("\n  " + "\n  ".join(j.get("jejak") or []) if perintah == "ruby" else ""))
            return j["hasil"]
        if os.path.exists(f) and time.time() > batas - tunggu + 25 and (hidup() or {}).get("umur", 99) > 20:
            os.remove(f); raise Galat("SketchUp tidak menjawab. Biasanya ada dialog yang terbuka di SketchUp, atau SketchUp sudah ditutup. Tutup dialognya, lalu ulangi.\n" + PETUNJUK)
        time.sleep(.2)
    if os.path.exists(f): os.remove(f); raise Galat("SketchUp tidak menjawab. Perintah dibatalkan, model tidak diubah.")
    raise Galat(f"SketchUp masih mengerjakan setelah {tunggu} detik. Tunggu sampai selesai, lalu lihat hasilnya dengan perintah status.")


def bangun(P, timpa=False, di_model_ini=False):
    f = os.path.join(P.folder, "_kerja", "model.json")
    if "model" not in P.status["hasil"] or "model" in P.basi() or not os.path.exists(f): raise Galat("Data model belum ada atau sudah lama. Jalankan 'ipal model FOLDER' dulu.")
    n = "".join(c if c.isalnum() or c in " -" else " " for c in P.judul); n = " ".join(n.split()); lama = (hidup() or {}).get("model") or {}
    return kirim("bangun", 600, file=f, timpa=timpa, di_model_ini=di_model_ini, simpan=P.path("Hasil", "Model 3D", n + ".skp").replace("\\", "/"), arsip=P.path("Hasil", "Model 3D", "Arsip", f"{n} r{int(lama.get('revisi') or 0):02d} {time.strftime('%Y%m%d-%H%M%S')}.skp").replace("\\", "/"))


def perintah_cli(c, P, timpa=False, di_model_ini=False):
    try:
        if c == "skp":
            h = bangun(P, timpa, di_model_ini)
            if not h["dibangun"]:
                print("BELUM dibangun. User mengubah model di SketchUp sejak terakhir dibuat:")
                for u in h["ubahan"]: print("  " + json.dumps(u, ensure_ascii=False))
                raise SystemExit("Masukkan ubahan itu ke proyek.json dulu, buat ulang 'model', lalu jalankan 'ipal skp FOLDER --timpa'. Model lama otomatis disalin ke Arsip.")
            print(f"Model jadi: {h['path']}\n  {h['benda']} benda, {h['komponen']} komponen, {len(h['scene'])} scene" + (f"\n  versi lama: {h['arsip']}" if h.get("arsip") else ""))
        else:
            f = os.path.join(P.folder, "_kerja", "gambar.json")
            if "gambar" not in P.status["hasil"] or "gambar" in P.basi() or not os.path.exists(f): raise Galat("Gambar kerja belum ada atau sudah lama. Jalankan 'ipal gambar FOLDER' dulu.")
            h = kirim("layout", 1800, file=f, keluar=P.nama_file("Gambar kerja {bidang}", ".layout").replace("\\", "/")); print(f"{h['lembar']} lembar LayOut:"); [print("  " + q) for q in h["file"]]
    except Galat as e: raise SystemExit(str(e))
