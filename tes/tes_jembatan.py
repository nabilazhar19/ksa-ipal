"""Alur penuh plugin memakai SketchUp tiruan: bangun, bangun ulang, deteksi ubahan user, foto, LayOut, dan server MCP."""
import json, os, shutil, subprocess, sys, tempfile, time
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(D, "..", "scripts"))
folder = os.path.abspath(sys.argv[1]); H = tempfile.mkdtemp(); os.environ["KSA_IPAL_HOME"] = H
import jembatan as J
from ipal.proyek import Proyek
r = subprocess.Popen(["ruby", os.path.join(D, "tiruan_sketchup.rb")], env=dict(os.environ, LAMA="100"))
try:
    while J.hidup() is None: time.sleep(.1)
    P = Proyek(folder); shutil.rmtree(os.path.join(folder, "Hasil", "Model 3D"), ignore_errors=True)
    t = time.time(); h = J.bangun(P); print("bangun", round(time.time() - t, 1), "detik", h["benda"], "benda", h["komponen"], "komponen", len(h["scene"]), "scene"); assert h["dibangun"] and not h["ubahan"] and os.path.exists(h["path"])
    print("tepi terbuka:", J.kirim("ruby", kode="$terbuka")["hasil"])
    h = J.bangun(P); assert h["dibangun"] and h["arsip"] and os.path.exists(h["arsip"]), h
    J.kirim("ruby", kode="m = Sketchup.active_model; e = m.entities.select { |x| x.get_attribute('ksa_ipal', 'nama') }; m.entities.erase_entities([e[3]]); m.entities.add_group.tap { |g| g.name = 'Pagar user' }.entities.add_faces_from_mesh(Geom::PolygonMesh.new.tap { |q| q.add_polygon([[0,0,0],[9,0,0],[9,9,0]].map { |a| Geom::Point3d.new(*a) }) }, 0, nil, nil)")
    h = J.bangun(P); print("ubahan:", h); assert not h["dibangun"] and {u["jenis"] for u in h["ubahan"]} == {"dihapus", "ditambah"}
    h = J.bangun(P, timpa=True); assert h["dibangun"]; n = J.kirim("ruby", kode="Sketchup.active_model.entities.count { |e| e.respond_to?(:name) && e.name == 'Pagar user' }")["hasil"]; assert n == "1", n
    J.kirim("ruby", kode="Sketchup.ganti_model.entities.add_group"); 
    try: J.bangun(P); raise SystemExit("SALAH: menimpa model orang lain")
    except J.Galat as e: print("ditolak:", e)
    try: J.kirim("ruby", kode="1 +")
    except J.Galat as e: print("galat ruby terbaca:", str(e).splitlines()[0][:80])
    if os.path.exists(os.path.join(folder, "_kerja", "gambar.json")): t = time.time(); h = J.kirim("layout", 90, file=os.path.join(folder, "_kerja", "gambar.json"), keluar=os.path.join(H, "g {bidang}.layout")); print("layout", h["lembar"], "lembar", round(time.time() - t, 1), "detik", [open(f).read() for f in h["file"]])
    J.kirim("ruby", kode="Sketchup.ganti_model"); q = [dict(jsonrpc="2.0", id=1, method="initialize", params=dict(protocolVersion="2025-06-18")), dict(jsonrpc="2.0", method="notifications/initialized"), dict(jsonrpc="2.0", id=2, method="tools/list"), dict(jsonrpc="2.0", id=3, method="tools/call", params=dict(name="sketchup_status")), dict(jsonrpc="2.0", id=4, method="tools/call", params=dict(name="sketchup_foto", arguments={})), dict(jsonrpc="2.0", id=5, method="tools/call", params=dict(name="sketchup_bangun", arguments=dict(folder="/tidak/ada")))]
    o = subprocess.run([sys.executable, os.path.join(D, "..", "scripts", "mcp_sketchup.py")], input="\n".join(map(json.dumps, q)) + "\n", capture_output=True, text=True, timeout=60).stdout.splitlines(); o = [json.loads(x) for x in o]; assert [x["id"] for x in o] == [1, 2, 3, 4, 5]; assert len(o[1]["result"]["tools"]) == 5 and not o[2]["result"]["isError"] and o[3]["result"]["content"][0]["type"] == "image" and o[4]["result"]["isError"]; print("MCP lolos")
finally:
    open(os.path.join(H, "jembatan", "stop"), "w").close(); r.wait(10); shutil.rmtree(H)
