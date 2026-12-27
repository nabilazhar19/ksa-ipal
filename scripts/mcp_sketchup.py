#!/usr/bin/env python3
"""Server MCP ksa-sketchup (stdio, tanpa library tambahan). Meneruskan perintah ke plugin ksa-ipal di SketchUp."""
import base64, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jembatan
from ipal import VERSI

ALAT = [
    dict(name="sketchup_status", description="Cek apakah SketchUp tersambung, versi SketchUp, dan model apa yang sedang terbuka.", inputSchema=dict(type="object", properties={})),
    dict(name="sketchup_foto", description="Ambil gambar tampilan SketchUp, bisa pindah ke scene tertentu dulu. Dipakai untuk memeriksa model dengan mata.", inputSchema=dict(type="object", properties=dict(scene=dict(type="string", description="Nama scene, kosongkan untuk tampilan sekarang"), lebar=dict(type="integer", default=1400), tinggi=dict(type="integer", default=900)))),
    dict(name="sketchup_ubahan", description="Daftar benda yang digeser, diubah, dihapus, atau ditambah user di model IPAL sejak terakhir dibangun. Ukuran dalam mm.", inputSchema=dict(type="object", properties={})),
    dict(name="sketchup_bangun", description="Bangun atau perbarui model IPAL dari folder proyek ksa-ipal di model SketchUp yang sedang terbuka. Berhenti dan melaporkan kalau user sudah mengubah model, kecuali timpa=true.", inputSchema=dict(type="object", properties=dict(folder=dict(type="string", description="Folder yang berisi proyek.json"), timpa=dict(type="boolean", default=False)), required=["folder"])),
    dict(name="sketchup_ruby", description="Jalankan kode Ruby kecil di SketchUp untuk membaca model atau perbaikan tampilan. Bukan untuk mengubah desain: desain diubah di proyek.json. Bungkus perubahan dengan start_operation dan commit_operation.", inputSchema=dict(type="object", properties=dict(kode=dict(type="string")), required=["kode"])),
]


def panggil(n, a):
    t = lambda v: [dict(type="text", text=v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, indent=1))]
    if n == "sketchup_status":
        h = jembatan.hidup()
        return t(jembatan.PETUNJUK if h is None or h["umur"] > 900 else jembatan.kirim("status", 40))
    if n == "sketchup_ubahan": return t(jembatan.kirim("ubahan", 120))
    if n == "sketchup_ruby": return t(jembatan.kirim("ruby", 300, kode=a["kode"])["hasil"])
    if n == "sketchup_bangun":
        from ipal.proyek import Proyek
        P = Proyek(a["folder"])
        if not P.boleh(3): raise jembatan.Galat("Gerbang 2 belum disetujui user.")
        return t(jembatan.bangun(P, bool(a.get("timpa"))))
    if n == "sketchup_foto":
        d, f = tempfile.mkstemp(".png"); os.close(d)
        try:
            h = jembatan.kirim("foto", 120, file=f.replace("\\", "/"), scene=a.get("scene"), lebar=a.get("lebar") or 1400, tinggi=a.get("tinggi") or 900)
            with open(f, "rb") as q: g = base64.b64encode(q.read()).decode()
            return [dict(type="image", data=g, mimeType="image/png")] + t("Scene yang ada: " + ", ".join(h["scene"]))
        finally: os.remove(f)
    raise jembatan.Galat(f"Alat tidak dikenal: {n}")


def layani(q):
    m, i, a = q.get("method"), q.get("id"), q.get("params") or {}
    if i is None: return None
    ok = lambda r: dict(jsonrpc="2.0", id=i, result=r)
    if m == "initialize": return ok(dict(protocolVersion=a.get("protocolVersion", "2025-06-18"), capabilities=dict(tools={}), serverInfo=dict(name="ksa-sketchup", version=VERSI)))
    if m == "ping": return ok({})
    if m == "tools/list": return ok(dict(tools=ALAT))
    if m == "tools/call":
        try: return ok(dict(content=panggil(a.get("name"), a.get("arguments") or {}), isError=False))
        except (Exception, SystemExit) as e: return ok(dict(content=[dict(type="text", text=str(e) or type(e).__name__)], isError=True))
    return dict(jsonrpc="2.0", id=i, error=dict(code=-32601, message=f"Tidak ada: {m}"))


def main():
    masuk = sys.stdin.buffer; keluar = sys.stdout.buffer; sys.stdout = sys.stderr      # print nyasar tidak boleh merusak protokol
    for b in masuk:
        if not b.strip(): continue
        try: j = layani(json.loads(b.decode("utf-8")))
        except ValueError: j = dict(jsonrpc="2.0", id=None, error=dict(code=-32700, message="JSON tidak terbaca"))
        if j is not None: keluar.write(json.dumps(j, ensure_ascii=False).encode("utf-8") + b"\n"); keluar.flush()


if __name__ == "__main__": main()
