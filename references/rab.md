# RAB dan BQ

`ipal rab` membuat satu buku kerja berumus hidup: Rekap, RAB, Volume, BBS, AHSP, Harga Dasar. Volume dihitung dari model, besi dari BBS, harga dari Harga Dasar. Ganti harga atau volume, semuanya ikut.

## Ke Google Sheets (utama)
1. Cek sambungan Google Drive atau Google Sheets di Claude atau Codex. Kalau belum ada, tawarkan login dan jelaskan untungnya: bisa dibuka di HP, dibagi, dan diedit bersama.
2. Unggah file `.xlsx` dari `Hasil/` ke Drive dengan pilihan ubah menjadi Google Sheets. Rumusnya ikut. Kalau alat sambungannya tidak bisa mengunggah file, buat spreadsheet baru lalu isi tab demi tab dari file itu, rumus ditulis sebagai rumus.
3. Buka hasilnya. Cek "Selisih rekap dan RAB" = 0, tidak ada `#REF!` atau `#NAME?`, dan totalnya sama dengan yang dicetak program.
4. Kalau spreadsheet berbahasa Indonesia, pemisah rumus `;` dan desimal koma. Teks yang diawali `+`, `-`, atau `=` dibaca sebagai rumus.
5. Revisi berikutnya memakai spreadsheet yang sama. Sebelum menimpa, baca dulu perubahan user di sana, terutama harga, dan pindahkan ke daftar harga proyek.
6. Jangan membagikan sheet ke orang lain tanpa diminta.

Kalau user menolak login atau sambungannya gagal, serahkan Excel.

## Harga
1. Salin `data/harga_contoh.csv` ke folder proyek sebagai `harga.csv`, isi harga setempat, lalu `"rab": {"file_harga": "harga.csv"}`. Kolom: `kode,uraian,satuan,harga,catatan`. Catatan berisi sumber dan tanggal.
2. Cari sendiri sampai semua barang punya harga asli, jangan memakai perkiraan: penawaran resmi, harga satuan daerah, toko setempat, toko daring, peta, media sosial. Alat mekanik dan tangki sebaiknya dari penawaran. Kalau harus menghubungi penjual, tanyakan ke user dulu, lalu kirim pesan yang singkat, sopan, dan hanya memuat ukuran yang dibutuhkan penjual.
   Setelah harga asli masuk, ulangi `ipal pilih`, karena urutan rancangan bisa berubah.
3. Analisa bisa diganti dengan `ahsp.json` di folder proyek, pekerjaan lumpsum dengan `lumpsum.json`. Tiru bentuk di `data/`.
4. "Belum ada harga" berarti barang itu masih nol. Jangan serahkan total yang masih punya barang nol tanpa menyebutnya.
5. Selama memakai harga contoh, tulis "harga contoh" di setiap penyebutan total.

## Aturan
- BQ tanpa harga: salin tab RAB, kosongkan kolom harga. RAB untuk klien dibuat di spreadsheet terpisah, berisi nilai saja, supaya analisa dan untung tidak ikut terbaca. Jangan hanya menyembunyikan tab.
- Harga pipa per meter sudah termasuk sisa potong 10%. Fitting dihitung satu per satu.
- Persen umum dan untung serta PPN ada di `rab`. Tanyakan ke user, jangan menebak.
- Sebut yang tidak termasuk: lahan, sambungan listrik, jalan, izin, pondasi khusus.
- Kalau melewati budget, tawarkan penghematan dengan rupiahnya, urut dari yang tidak mengurangi mutu.
