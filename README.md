# ksa-ipal

Skill untuk Claude dan Codex: merancang IPAL yang paling pas dan paling murah untuk tiap proyek, dari "mau bikin IPAL 30 m³/hari" sampai outline, P&ID, model SketchUp, RAB/BQ, hitungan struktur, dan gambar kerja.

## Cara pasang

Kirim ini ke Claude Code, Claude Desktop, atau Codex di komputer yang ada SketchUp-nya:

> Pasang skill dari https://github.com/nabilazhar19/ksa-ipal, jalankan setup-nya sampai selesai.

Atau pasang sendiri: klik **Code > Download ZIP**, buka hasilnya, lalu

- **Mac:** klik kanan `setup.command`, pilih Open
- **Windows:** klik dua kali `setup.bat`

Setelah itu buka ulang SketchUp dan Claude atau Codex, lalu ketik **"mau bikin ipal 30 m³/hari"**.

Yang dipasang, semuanya di folder user tanpa kata sandi admin: Python sendiri, library, plugin SketchUp 2021 sampai 2027, dan MCP `ksa-sketchup` untuk Claude Code, Claude Desktop, dan Codex. Memperbarui: jalankan setup lagi. Melepas: `bash setup.sh --copot` atau `setup.bat --copot`.

## Alurnya

1. Tanya kondisi lokasi
2. Bandingkan rancangan, riset pilihan yang lebih efektif, lalu outline dan P&ID
3. Model 3D dan RAB/BQ
4. Struktur dan daftar gambar
5. Gambar kerja dan finalisasi, plus deck kalau mau

Tiap tahap berhenti menunggu persetujuan. Limbah pabrik, dapur, laundry, dan klinik juga bisa, dengan diskusi dan hasil lab dulu.

Bahan bak: beton, tangki FRP kotak atau silinder, dan tangki baja. Sistem: biofilter, lumpur aktif, MBBR, MBR, SBR, ABR dan lahan basah, UASB, pengolahan kimia, Fenton, filter pasir dan karbon.

## Harus tahu

- Hasilnya desain awal. Hitungan proses dan struktur wajib diperiksa ahli bersertifikat sebelum dibangun, dan mutu air keluar baru pasti setelah uji lab.
- Harga di `data/` dan biaya jalan hanya contoh. Ganti dengan harga setempat, karena urutan rancangan bisa berubah.
- Kekuatan tangki FRP dan baja tetap harus dibuktikan hitungan pabriknya.
- **Windows belum pernah dites.** Di Mac, pemasangannya sudah dicoba di lingkungan uji, tapi pembangunan model baru diuji dengan SketchUp tiruan, belum di SketchUp asli.
- Plugin menerima perintah lewat file di folder pribadi user, tanpa membuka jaringan. Program lain yang berjalan sebagai user yang sama bisa mengirim perintah ke SketchUp lewat folder itu.
