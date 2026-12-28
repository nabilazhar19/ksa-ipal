# ksa-ipal

Baca `SKILL.md`. Semua agen (Claude Code, Claude Desktop, Codex) memakai alur yang sama.

Untuk mengubah skill ini: `scripts/ipal/` berisi hitungan dan gambar (Python), `pilih.py` pencari rancangan, `susun.py` penyusun bak dan pipa, `tangki.py` tangki FRP dan baja, `ruby/` plugin SketchUp (harus tetap jalan di Ruby 2.7, SketchUp 2021), `scripts/mcp_sketchup.py` server MCP, `data/` harga contoh.

Tes: `python3 tes/tes_alur.py 30`, `python3 tes/tes_alur.py contoh/makanan`, `python3 tes/tes_alur.py pilih '{"debit": {"m3_hari": 5}}'` (rancangan nomor 1 dari `ipal pilih`), dan `python3 tes/tes_jembatan.py FOLDER_PROYEK` (butuh Ruby, memakai SketchUp tiruan, jalankan `ipal tahap FOLDER 5` dulu). Jangan memasukkan nama klien atau harga asli ke repo ini.
