# Limbah non-domestik

Jalur ini dimulai dari diskusi panjang. Jangan menggambar sebelum prosesnya dipahami. Gerbang dan hasil akhirnya sama dengan domestik.

## 1. Gali dulu
Tanya bertahap, sesuaikan dengan jawaban sebelumnya.

1. **Prosesnya.** Apa yang dibuat, langkah mana yang keluar air, bahan apa yang masuk air (bahan baku, sabun, asam, pewarna, pelarut, oli, logam). Minta lembar data keselamatan (SDS) bahan kimianya.
2. **Debitnya.** Per langkah, bukan cuma total. Jam berapa, tumpah sekaligus atau rata. Pembuangan sekali sebulan seperti kuras tangki dihitung terpisah.
3. **Bisa dikurangi?** Pisahkan air bersih, air hujan, dan air pendingin. Tampung konsentrat pekat untuk pihak ketiga. Ini hampir selalu lebih murah daripada memperbesar IPAL.
4. **Hasil lab.** Contoh gabungan 24 jam, paling sedikit dua hari produksi berbeda. Dasar: pH, suhu, BOD, COD, TSS, TDS, minyak, amonia, total N, total P, alkalinitas, MBAS. Tambah sesuai sektor: logam, fenol, sianida, sulfida, krom VI, warna, klorin.
5. **Baku mutu.** Peraturan sektornya, izin lingkungan, dan syarat kawasan industri. Cari peraturan terbaru di sumber resmi dan tunjukkan ke user. Banyak sektor juga membatasi debit per ton produk.
6. **Racun untuk bakteri.** Lihat daftar di bawah.
7. **Sesudahnya.** Lumpur kimia bisa termasuk limbah B3 dan butuh pengangkut berizin. Siapa operatornya, dan siapa yang sanggup membeli bahan kimia tiap bulan?

Tanpa hasil lab dan baku mutu: buat outline dengan angka kisaran yang jelas ditandai asumsi, sebut contoh air yang harus diuji, lalu berhenti.

## 2. Racun untuk bakteri
Kira-kira mulai mengganggu biologi: krom VI 1 sampai 10 mg/l, tembaga 1, nikel 1 sampai 2,5, seng 1 sampai 10, sianida 0,1 sampai 5, sulfida 25, fenol 50 (bisa beradaptasi), klorin bebas 0,5, garam di atas 10.000 mg/l TDS, minyak di atas 100, suhu di atas 38°C, pH di luar 6 sampai 9. Angka ini penanda, bukan jaminan. Kalau ada, buktikan dengan uji hambatan atau uji pilot, lalu isi `racun_ditangani` setelah benar ada unit yang menghilangkannya.

## 3. Pilih unit

| Masalah | Unit | Patokan |
|---|---|---|
| Sampah, serat, sisa makanan | Saringan 1 sampai 3 mm | Paling depan |
| Pasir | Bak pasir | 1 sampai 3 menit di puncak |
| Minyak bebas | Pemisah minyak | 30 sampai 60 menit |
| Minyak teremulsi | Koagulasi + flotasi (DAF) | Beban 5 sampai 8 m/jam, perlu uji jar |
| pH ekstrem | Netralisasi, dua tahap kalau pH di bawah 3 atau di atas 11 | 15 sampai 30 menit, aduk, kendali pH |
| TSS, warna, fosfat, COD koloid | Koagulasi 1 sampai 3 menit, flokulasi 20 sampai 30 menit, pengendap 2 sampai 3 jam | Dosis dari uji jar |
| Logam | Naikkan pH 8,5 sampai 10, flokulasi, pengendap, saring | Krom VI direduksi dulu di pH 2 sampai 3 |
| Sianida | Oksidasi dua tahap di pH di atas 10 | Jangan pernah dicampur asam |
| BOD di atas 1.000 | Anaerob beban tinggi (UASB, ABR, filter anaerob) | 1 sampai 5 kg COD/m³ hari |
| Nitrogen tinggi | Anoksik + aerasi dengan balikan 200 sampai 400% | COD/N di atas 5 |
| N atau P kurang (gula, minuman) | Dosing urea dan TSP | BOD:N:P = 100:5:1 |
| COD sisa yang bandel, warna | Karbon aktif, ozon, Fenton | Perlu uji |
| Garam, pakai ulang | Ultrafiltrasi + RO | Air buangan pekat tetap harus diurus |
| Kuman infeksius | Klorin, ozon, atau UV setelah air jernih | Klinik dan rumah sakit |

BOD/COD di atas 0,5 mudah diurai, 0,3 sampai 0,5 bisa dengan waktu lebih lama, di bawah 0,3 jangan mengandalkan bakteri.

## 4. Arah per sektor

- **Dapur, katering, makanan, minuman:** saringan, pemisah minyak, ekualisasi besar, flotasi bila minyak tinggi, anaerob, aerasi, sedimentasi. Cek N dan P.
- **Laundry:** saringan serat, ekualisasi, netralisasi, koagulasi, biologi, karbon. Perhatikan MBAS, fosfat, pemutih.
- **Klinik dan rumah sakit:** pisahkan radiologi, lab, dan farmasi. Biologi seperti domestik, disinfeksi wajib. Ada aturan khusus fasilitas kesehatan.
- **Rumah potong, ikan:** saringan rapat, pemisah lemak, flotasi, anaerob, nitrifikasi-denitrifikasi.
- **Tekstil, batik:** ekualisasi besar, pendinginan, netralisasi, koagulasi, biologi lama, karbon atau ozon untuk warna.
- **Logam, pelapisan, galvanis:** hampir seluruhnya kimia. Pisahkan sianida, krom, dan asam. Lumpurnya biasanya B3. Jangan campur ke IPAL domestik.
- **Bengkel, cuci kendaraan:** bak pasir, pemisah minyak pelat miring, koagulasi, karbon.
- **Kimia, farmasi, cat, pelarut:** libatkan ahli proses dan uji pilot. Skill ini cukup sampai outline.

## 5. Masukkan ke desain
`ipal pilih` sudah menyusun pemisah minyak, netralisasi, koagulasi, UASB, nutrisi, dan Fenton dari angka `limbah.mutu` dan `racun`. Pakai itu sebagai titik awal, lalu cocokkan dengan uji jar atau uji pilot. Logam, sianida, dan sektor yang belum dikenalnya disusun tangan.

Satu atau dua unit di depan domestik: pakai `sistem.unit_depan`. Kalau unit kimia butuh debit rata, letaknya harus sesudah ekualisasi, jadi pakai susunan bebas (`bentuk-bebas.md`). Contoh lengkap: `contoh/makanan/proyek.json`.

Pastikan ada tempat simpan bahan kimia dengan tanggul, jarak asam dan basa, pancuran darurat, wadah lumpur, dan titik ambil contoh. Tulis risiko ini di `asumsi` atau `tanya_terbuka` kalau belum jelas.
