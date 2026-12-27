"""Cek pemasangan: library, contoh hitungan kecil, dan sambungan SketchUp."""
import importlib, sys
import jembatan
from ipal import VERSI


def main():
    k = []; print(f"ksa-ipal {VERSI}, Python {sys.version.split()[0]}")
    for m in ("numpy", "shapely", "openpyxl", "reportlab", "ezdxf", "PIL", "pypdfium2"):
        try: importlib.import_module(m)
        except ImportError as e: k.append(f"{m}: {e}")
    if not k:
        from ipal import proyek, proses, tata
        p = proyek.gabung(proyek.BAWAAN, {"debit": {"m3_hari": 20}}); M = tata.bangun(p, proses.hitung(p))
        if M.jar.log: k.append("contoh hitungan: " + M.jar.log[0])
    print("Program:", "siap" if not k else "BERMASALAH"); [print("  " + q) for q in k]
    h = jembatan.hidup()
    if h and h["umur"] < 900: m = h.get("model") or {}; print(f"SketchUp {h['sketchup']}: tersambung, model terbuka: {m.get('judul') or 'kosong atau belum bernama'}")
    else: print("SketchUp: belum tersambung (" + jembatan.PETUNJUK + ")")
    return 1 if k else 0
