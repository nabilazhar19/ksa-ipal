# Gambar kerja

`ipal gambar` menggambar semua lembar langsung dari model data, vektor, A3 mendatar, warna kontras rendah. `ipal layout` menulis file LayOut dari gambar yang sama.

## KOP, tanya sebelum menggambar
1. Nama perusahaan perencana, ada logo?
2. Nama proyek dan lokasi.
3. Pemilik.
4. Nama penggambar, pemeriksa, penyetuju. Boleh kosong.
5. Penomoran: bawaan AR arsitektur dan bentuk, ST struktur, PL pipa, EL listrik.
6. Kertas dan status: bawaan A3, status REVIEW.

Isi `kop`, `nama`, `lokasi`, `pemilik`, `perusahaan`, lalu `kop.sudah_ditanya: true`.

## Urutan
1. `ipal gambar FOLDER --daftar`, sepakati daftarnya. Potongan biasanya diminta lebih banyak, jadi tawarkan `gambar.potongan`.
2. Titik cek: denah, tampak, potongan. Hasil sebagian ada di `_kerja/gambar-sebagian.pdf`.
3. Setelah oke, semua lembar.

## Isi bawaan
Sampul, catatan, tapak, denah tiap elevasi, empat tampak, potongan memanjang dan melintang, detail tiap bak dan alat, denah dan potongan tulangan, tulangan tiap dinding, detail standar, BBS, P&ID, profil hidrolis, pipa per sistem, selongsong, daftar alat, daftar pipa dan fitting, diagram listrik, urutan kendali.

## Standar
- Tinggi huruf 1,8 sampai 2,6 mm, garis potong 0,25, garis tampak 0,09 sampai 0,13. Arsir beton dan tanah tipis.
- Ukuran dalam mm, elevasi dalam m dengan tiga angka desimal.
- Garis penunjuk tidak bersilangan, teks tidak bertumpuk. Program memeriksa, tapi tetap buka PDF-nya dan lihat setiap lembar.
- Kirim PDF asli. Jangan dikompres, dijadikan foto, atau diperkecil. Kalau terlalu besar untuk dikirim, beri tautan Drive.
- Perubahan dilakukan di `proyek.json`, bukan di LayOut, supaya RAB dan model ikut.
