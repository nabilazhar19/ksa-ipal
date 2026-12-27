# Model SketchUp

`ipal skp FOLDER` atau alat MCP `sketchup_bangun` membangun model dari `_kerja/model.json`. File tersimpan di `Hasil/Model 3D/`.

## Sebelum membangun
1. `sketchup_status`. Kalau belum tersambung, tuntun user: simpan pekerjaan, tutup, buka lagi SketchUp.
2. Model yang terbuka harus kosong atau model proyek ini. Kalau yang terbuka proyek lain, minta user menyimpan dan membuka model kosong sendiri. Jangan membuka jendela baru, dan jangan menutup file orang.
3. Kalau ada pekerjaan lain yang belum disimpan, minta disimpan dulu.

## Sesudah membangun
- Lihat tiap scene dengan `sketchup_foto`. Bandingkan dengan pratinjau di `Hasil/`.
- Versi lama disalin ke `Hasil/Model 3D/Arsip/`. Kerja tetap di file yang sama.
- Benda buatan user dibiarkan. Benda buatan skill yang diubah user dilaporkan dulu (`sketchup_ubahan`), lalu pindahkan maksudnya ke `proyek.json`: geser alat, ubah elevasi, hapus pelat. Setelah cocok, `ipal model`, lalu `ipal skp --timpa`.

## Standar model
- Satuan mm, titik nol di sudut luar barat daya bak, z = 0 di muka tanah.
- Tiap benda satu grup bernama jelas. Fitting, katup, diffuser, dan besi memakai komponen yang diulang.
- Tag bernomor: 01 pelat dasar, 02 dinding, 03 tutup, 04 lantai kerja, 05 kerucut, 06 sekat, 07 media, 08 tube settler, 09 peralatan, 10 air limbah, 11 udara, 12 lumpur, 13 filter dan klorin, 14 ventilasi, 15 manhole, 17 railing, 18 dudukan, 19 kanopi, 20 air, 21 tanah, 22 label, 27 bidang potong, S1 tulangan.
- Pipa dibuat seperti aslinya: diameter luar benar, elbow, tee, water mur, klem, dan selongsong terlihat. Warna: cokelat air limbah, biru udara, oranye lumpur, hijau filter, kuning klorin, abu ventilasi.
- Scene: isometri, isi bak, pipa dan alat, denah, empat tampak, potongan tiap bak, tulangan.

## Kalau macet
"SketchUp tidak menjawab" biasanya karena ada dialog terbuka. Kalau plugin tidak muncul: Extensions > Extension Manager, aktifkan ksa-ipal. Setelah SketchUp dipasang atau naik versi, jalankan `setup` lagi.
