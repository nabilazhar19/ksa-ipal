# Gambar kerja

`ipal gambar` menggambar semua lembar langsung dari model data, vektor, A3 mendatar, warna kontras rendah. `ipal layout` menulis file LayOut dari gambar yang sama.

## KOP, tanya sebelum menggambar
1. Nama perusahaan perencana, ada logo?
2. Nama proyek dan lokasi.
3. Pemilik.
4. Nama arsitek, penanggung jawab struktur, dan kontraktor. Boleh kosong.
5. Penomoran: bawaan AR arsitektur dan bentuk, ST struktur, PL pipa, EL listrik.
6. Kertas dan status: bawaan A3, status REVIEW.

Isi `nama`, `lokasi`, `pemilik`, `perusahaan`, `kop.arsitek`, `kop.struktur`, `kop.kontraktor`, `kop.status`, lalu `kop.sudah_ditanya: true`.

## Urutan
1. `ipal gambar FOLDER --daftar`, sepakati daftarnya. Potongan biasanya diminta lebih banyak, jadi tawarkan `gambar.potongan`.
2. Titik cek: denah, tampak, potongan. Hasil sebagian ada di `_kerja/gambar-sebagian.pdf`.
3. Setelah oke, semua lembar.

## Isi bawaan
Susunan bawaan jadi 37 lembar. Judul dan jumlahnya menyesuaikan kapasitas, unit tambahan, dan bentuk bak. Susunan bebas mendapat jenis lembar yang sama.

| Nomor | Isi |
|---|---|
| AR-0101 sampai AR-0103 | Sampul dan daftar gambar, catatan umum dan spesifikasi bahan, rencana tapak |
| AR-0201 dan seterusnya | Denah atas, denah bak, denah dasar bak |
| AR-0301 dan seterusnya | Tampak empat sisi |
| AR-0401 dan seterusnya | Potongan memanjang dan melintang, 7 potong atau lebih |
| AR-0501 dan seterusnya | Detail kerucut, talang, sekat, lantai, manhole, tangga, railing, kanopi, dudukan, rangka media |
| ST-0101 dan seterusnya | Galian dan urutan cor, tulangan pelat dasar, dinding, pelat tutup, standar penulangan, dudukan alat |
| ST-0201 dan seterusnya | Bar bending schedule |
| ST-0301 dan seterusnya | Tangki FRP atau baja: galian, pelat dudukan, angkur, lembar pesanan ke pabrik |
| PL-0100 dan PL-0101 | P&ID unit depan (kalau ada) dan P&ID |
| PL-0102 dan seterusnya | Profil hidrolis, denah tiap jenis pipa, isometri, selongsong dan penyangga, daftar alat dan bahan pipa |
| EL-0101 dan EL-0102 | Titik listrik dan jalur kabel, diagram satu garis, urutan kerja otomatis, pelampung |

## Standar
- **Semua isi berupa garis asli.** Warna, air, tanah, dan arsir digambar sebagai bidang dan garis, tidak ada tangkapan layar atau gambar tempelan dari SketchUp. Dengan begitu detail tetap tajam di-zoom sejauh apa pun. Cek mandiri menolak lembar yang berisi gambar tempelan.
- A3 mendatar, KOP di strip kanan: catatan, tabel perbaikan, proyek, pemilik, konsultan, arsitek, struktur, kontraktor, judul, skala, kode, dan nomor gambar.
- Huruf kapital sempit 1,5 sampai 2,2 mm untuk keterangan, judul gambar 3,5 mm bergaris bawah dengan skala di bawahnya. Satuan tetap ditulis kecil.
- Garis potong 0,25 sampai 0,4, garis tampak 0,09 sampai 0,13. Warna kontras rendah, warna pipa sama di denah, potongan, isometri, dan P&ID.
- Bak diberi kode T-101 dan seterusnya, as dinding angka dan huruf, potongan bernomor dengan denah kunci.
- Ukuran dalam mm, peil dalam m dengan tiga angka desimal, ±0.000 di muka tanah.
- Garis penunjuk tidak bersilangan, teks tidak bertumpuk. Program memeriksa, tapi tetap buka PDF-nya dan lihat setiap lembar.
- Pengaman dan kabel di lembar EL berupa usulan dari daya motor. Minta dicocokkan dengan pelat nama motor.
- Kirim PDF asli. Jangan dikompres, dijadikan foto, atau diperkecil. Kalau terlalu besar untuk dikirim, beri tautan Drive.
- Perubahan dilakukan di `proyek.json`, bukan di LayOut, supaya RAB dan model ikut.
