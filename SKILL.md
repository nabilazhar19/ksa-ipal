---
name: ksa-ipal
description: Rancang IPAL atau STP apa pun dari obrolan sampai gambar kerja dan RAB, dengan rancangan paling efisien untuk proyek itu. Pakai saat user mau bikin, merevisi, atau menilai IPAL, misalnya "mau bikin ipal 30 m3/hari", termasuk tangki FRP, limbah pabrik, klinik, dapur, atau laundry.
---

# ksa-ipal

Membawa user yang awam dari kalimat "mau bikin IPAL 30 m³/hari" sampai outline, P&ID, model SketchUp, RAB/BQ, hitungan struktur, dan gambar kerja. Semua hasil dibuat dari satu file data, `proyek.json`, supaya angka di semua dokumen selalu sama.

Bagi tugasnya begini: **kamu** bertanya, menilai, memilih sistem, dan menyusun bentuk. **Program `ipal`** menghitung, menggambar, dan memeriksa. Jangan menghitung ulang atau menggambar manual sesuatu yang sudah dikerjakan program, dan jangan mengubah file di `Hasil/` langsung. Ubah `proyek.json`, lalu buat ulang.

**Tugasmu memberi rancangan terbaik dan paling efisien untuk proyek ini, bukan mengisi template.** Bandingkan dulu dengan `ipal pilih`, riset yang belum dikenal program, dan beri tahu user setiap kali ada pilihan baru atau lebih efektif supaya dia bisa menimbang. Caranya di `references/opsi.md`. Bak, alat, pipa, bahan tangki, dan urutannya boleh apa saja lewat susunan bebas.

## 0. Siapkan program

Kerjakan sendiri. User tidak perlu tahu soal Python atau dependency. Cukup bilang "gua siapin alatnya dulu, beberapa menit".

Cari program, urut:

1. Mac `~/Library/Application Support/ksa-ipal/ipal`, Windows `%LOCALAPPDATA%\ksa-ipal\ipal.cmd`. Kalau ada, jalankan `ipal periksa`.
2. Folder yang memuat SKILL.md ini. Kalau ada `setup.sh`, jalankan `bash setup.sh` (Mac) atau `setup.bat` (Windows, isi dulu `$env:KSA_DIAM=1` supaya tidak menunggu tombol ditekan).
3. Kalau SKILL.md ini berdiri sendiri, ambil dari repo:

```bash
# Mac
D="$(mktemp -d)" && curl -LfsS -o "$D/k.zip" https://github.com/nabilazhar19/ksa-ipal/archive/refs/heads/main.zip && unzip -q "$D/k.zip" -d "$D" && bash "$D/ksa-ipal-main/setup.sh"
```
```powershell
# Windows
$d="$env:TEMP\ksa-ipal"; Remove-Item $d -Recurse -Force -EA 0; mkdir $d | Out-Null; iwr https://github.com/nabilazhar19/ksa-ipal/archive/refs/heads/main.zip -OutFile "$d\k.zip"; Expand-Archive "$d\k.zip" $d; $env:KSA_DIAM=1; & "$d\ksa-ipal-main\setup.bat"
```

Kalau unduhan gagal, sampaikan apa adanya dan berhenti di situ. Jangan menulis program pengganti sendiri.

Pemasangan mengurus Python, semua library, plugin SketchUp 2021 sampai 2027, dan MCP SketchUp untuk Claude Code, Claude Desktop, dan Codex. Yang tidak bisa diotomatiskan, tuntun satu per satu: buka ulang SketchUp sekali setelah plugin terpasang, buka ulang Claude atau Codex supaya MCP muncul, dan klik izin yang diminta sistem.

Di komputer cloud (tanpa SketchUp) semua tetap jalan kecuali model `.skp` dan file LayOut. Beri tahu user bagian itu harus dijalankan di komputernya.

Panduan ada di `references/` di folder program. Baca hanya yang dipakai di tahap itu.

## 1. Aturan yang selalu berlaku

- **Berhenti di tiap gerbang.** Tunjukkan hasil, tunggu kata setuju dari user, lalu catat dengan `ipal setujui`. Diam atau pertanyaan bukan persetujuan. Program menolak tahap berikutnya kalau gerbang belum dicatat.
- **Bahasa orang awam.** Jelaskan akibatnya, bukan istilahnya. Satu pesan paling banyak lima pertanyaan. Kalau user tidak tahu, usulkan angka dan catat sebagai asumsi.
- **Asumsi ditulis terang** di `asumsi`, yang belum terjawab di `tanya_terbuka`. Keduanya tampil di outline.
- **Jangan menyembunyikan peringatan.** Hitungan proses dan struktur harus dicek ahli bersertifikat sebelum dibangun, mutu air keluar baru pasti setelah uji lab, dan tanpa sondir data tanah masih asumsi.
- **Revisi lewat data.** Sebelum mengubah desain yang sudah dilihat user, jalankan `ipal revisi FOLDER --alasan "..."`. Lalu `ipal status` menunjukkan hasil yang harus dibuat ulang. Buat ulang semuanya, jangan sebagian.
- **Nama file selalu memuat nomor revisi**, sudah otomatis. Saat mengirim file, buka dulu dan pastikan nomor revisi dan judulnya benar.
- **Cek mandiri sebelum menunjukkan apa pun.** `ipal tahap` menjalankannya, lihat `references/cek-mandiri.md`. Yang gagal diperbaiki dulu, atau disampaikan ke user dengan jelas. Lihat juga gambarnya sendiri dengan mata.
- **Harga contoh bukan harga.** Selama `rab.file_harga` kosong, sebut totalnya harga contoh dan jangan dipakai menawar. Untuk RAB, cari harga aslinya dengan sumber dan tanggal, lihat `references/rab.md`.
- **Kabari pilihan yang lebih baik.** Kapan pun menemukan sistem, produk, aturan, atau cara yang lebih murah, lebih kecil, atau lebih aman, sampaikan di pesan dengan angka, risiko, dan sumbernya. User yang memutuskan.
- **Selesaikan di perencanaan.** Yang bisa diriset atau dihitung sekarang dikerjakan sekarang, jangan dititipkan ke user. Alat dipilih sampai merek dan tipe yang kurvanya cocok.
- **Dokumen untuk user berupa PDF**, dan Google Sheets atau Excel untuk RAB. Jangan memberi HTML kecuali diminta.

## 2. Pilih jalur

**Domestik** (toilet, wastafel, kantin, mandi): kantor, pabrik bagian karyawan, sekolah, perumahan, kos, hotel. Langsung ke gerbang 1.

**Non-domestik** (air proses pabrik, dapur produksi, laundry, klinik dan rumah sakit, rumah potong, bengkel, tekstil, logam, kimia): baca `references/non-domestik.md` dan diskusi panjang dulu. Gali proses asal air, hasil lab, debit dan jam buang, bahan yang meracuni bakteri, dan baku mutu sektornya. Dari situ pilih unit di depan atau susun bebas. **Tanpa hasil lab dan baku mutu, berhenti di outline.** Program menolak lanjut ke model, RAB, dan gambar. Setelah lengkap, gerbang dan hasilnya sama dengan domestik.

Kalau tercampur, sarankan memisahkan salurannya: domestik ke satu jalur, proses ke jalur lain. Biasanya lebih murah dan lebih aman untuk bakteri.

Limbah B3, radioaktif, dan air proses yang tidak bisa diurai bakteri (BOD/COD di bawah 0,3) tidak boleh dipaksa ke sistem biologi. Untuk yang sulit diurai, `ipal pilih` memakai jalur kimia. Limbah B3 dan radioaktif diarahkan ke pihak ketiga berizin dan ahli.

## 3. Lima gerbang

```
ipal baru FOLDER --nama "IPAL ..." --debit 30      (atau --orang 200)
ipal status FOLDER          gerbang, hasil basi, data yang kurang
ipal pilih FOLDER           bandingkan rancangan untuk proyek ini, urut dari yang paling murah
ipal susun FOLDER --pilih 1 pakai rancangan nomor itu, sesudahnya boleh diubah
ipal hitung FOLDER          semua cek proses dan pipa, cepat, dipakai saat menyusun
ipal tahap FOLDER 2         buat semua hasil satu gerbang, lalu cek mandiri
ipal setujui FOLDER 2 --kata "oke lanjut"
```

### Gerbang 1: tanya kondisi
Baca `references/pertanyaan.md`. Yang wajib: jenis limbah, debit atau jumlah orang, tujuan buangan (drainase atau badan air, baku mutunya beda), lahan, elevasi pipa masuk, data tanah dan muka air tanah, listrik, budget, nama proyek. Minta foto atau sketsa lokasi kalau ada. Ulangi pemahamanmu dalam beberapa kalimat, sebutkan asumsinya, minta oke.

### Gerbang 2: outline dan P&ID
1. Isi `proyek.json` (isinya di `references/data-proyek.md`), termasuk lahan dan batasan dari user.
2. Baca `references/opsi.md`. Jalankan `ipal pilih`, nilai hasilnya, lalu `ipal susun FOLDER --pilih N`. Rancangan yang dipakai tidak harus nomor 1, tapi alasannya ditulis di `pilihan.alasan`.
3. Riset pilihan yang belum dikenal program dan peraturan terbarunya, tulis di `opsi` dan `opsi_dicek`. Tanpa ini gerbang 2 tidak bisa disetujui.
4. Rapikan rancangannya untuk lokasi ini, lalu `ipal hitung` sampai tidak ada PERIKSA. Kalau tetap ada, ubah desain, bukan batasnya. Lihat `references/proses.md`.
5. `ipal tahap FOLDER 2`. Tunjukkan outline dan P&ID, sebutkan rekomendasimu beserta pilihan lain dan selisih rupiahnya, lalu tanya apa yang mau diubah.

### Gerbang 3: model 3D dan RAB/BQ
1. `ipal tahap FOLDER 3` membuat data model, pratinjau, dan RAB. Lihat pratinjaunya dulu.
2. `ipal skp FOLDER` membangun model di SketchUp yang terbuka. Baca `references/sketchup.md`.
3. RAB: baca `references/rab.md`. **Google Sheets di akun yang tersambung adalah pilihan utama.** Kalau belum tersambung, tawarkan login dulu. Excel jalan terakhir.
4. Tanyakan harga setempat. Kalau user mengubah model sendiri di SketchUp, `ipal skp` melaporkan bedanya: masukkan perubahan itu ke `proyek.json`, jangan ditimpa.
5. Tunjukkan model dan RAB bersamaan, lalu tanya: revisi, atau lanjut finalisasi?

### Gerbang 4: struktur dan daftar gambar
1. `ipal tahap FOLDER 4` membuat laporan struktur. Tulangan 3D masuk ke model saat `ipal skp` dijalankan lagi. Baca `references/struktur.md`.
2. `ipal gambar FOLDER --daftar` menampilkan daftar lembar. Tunjukkan ke user, minta ditambah atau dikurangi (`gambar.tanpa`, `gambar.potongan`, `gambar.detail`).
3. Tanyakan isi KOP: nama perusahaan dan logo, nama proyek dan lokasi, pemilik, nama arsitek, struktur, dan kontraktor, penomoran, ukuran kertas dan status.

### Gerbang 5: gambar kerja dan finalisasi
Baca `references/gambar-kerja.md`.
1. Titik cek pertama: denah, tampak, dan potongan saja, `ipal gambar FOLDER --hanya AR-0201,AR-0301,AR-0401`. Pakai nomor dari daftar. Minta oke untuk gayanya.
2. `ipal tahap FOLDER 5` membuat semua lembar serta RAB, outline, dan P&ID versi akhir. `ipal layout FOLDER` membuat file LayOut.
3. Tawarkan deck proposal desain. Kalau mau, baca `references/deck.md`.
4. Kirim isi folder `Hasil/`. Gambar kerja berupa garis asli semua, jadi tetap tajam di-zoom. Kirim apa adanya, jangan dikecilkan atau dijadikan foto.
5. Tutup dengan ringkas: apa yang jadi, apa yang masih asumsi, dan apa yang harus dicek ahli.

## 4. Bentuk bebas

`ipal susun` menulis `"susunan": "bebas"` dengan `tambahan`: `sel` (bak, dengan `fungsi` dan `bahan`), `sekat`, `tutup`, `alat`, `pipa`. Kamu juga boleh menulisnya sendiri dari nol. Semua hitungan, model, RAB, struktur, dan gambar mengikuti. Baca `references/bentuk-bebas.md` dan tiru `contoh/makanan/proyek.json`.

Tangki FRP atau baja: beri `"bahan": "frp"` atau `"baja"` pada bak. Program menghitung gaya angkat air tanah, pelat dudukan, angkur, dan ukuran awal dinding, lalu membuat lembar pesanan ke pabrik. Susunan bawaan (beton, biofilter) tetap ada kalau `susunan` tidak diisi.

Tulis dulu elevasi muka air dari hulu ke hilir, baru bentuk baknya. Lalu ulangi `ipal hitung` sampai pipa dan proses bersih.

## 5. Aturan desain dari pengalaman

- Elevasi dikunci paling awal. Air turun dari bak ke bak, pompa cukup satu kali.
- Pipa menempel ke dinding atau lantai, tidak melayang. Semua katup terjangkau tangan dari lantai atau pelat injak, dan dikelompokkan berdekatan.
- Ball valve untuk semua katup. Tiap baris diffuser punya katup sendiri. Diffuser rata lantai supaya tidak ada endapan di bawahnya.
- Blower dekat bak aerasi dan hanya untuk aerasi. Pompa dan blower cadangan bisa jalan tanpa membongkar pipa.
- Pipa balik dan pipa keluar yang bisa jadi sifon diberi lubang udara di titik tertinggi.
- Pilih bentuk yang mudah dibuat tukang: pelat tetap, bukan pelat naik turun; meter air model PDAM dengan water mur, bukan flens mahal.
- Sudut dasar bak dimiringkan keliling. Kerucut sedimentasi 60 derajat. Media penuh sampai dinding.
- Railing tidak menghalangi operator. Panel listrik di bawah kanopi.
- Pertimbangan memilih alat: mutu dan harga. Struktur aman secukupnya, jangan boros.

## 6. Aturan SketchUp

- Kerja di jendela SketchUp yang sama. Jangan membuka jendela baru. Cadangan dibuat dengan salinan simpan, lalu tetap bekerja di file yang sama.
- Jangan menyentuh model proyek lain. `ipal skp` hanya mau membangun di model kosong atau model ksa-ipal proyek yang sama, dan hanya mengganti benda buatannya sendiri.
- Kalau ada model lain yang belum disimpan, minta user menyimpannya dulu.
- MCP `ksa-sketchup` tersedia untuk melihat isi model, mengambil gambar layar, membaca ubahan user, dan menjalankan perintah kecil.

## 7. Yang belum pernah dites

Pemasangan dan sambungan SketchUp di **Windows** sudah ditulis tapi belum pernah dicoba di komputer Windows. Kalau user memakai Windows, beri tahu ini di awal. Di **Mac**, pembangunan model dan file LayOut baru diuji dengan SketchUp tiruan. Saat pertama kali dipakai, simpan dulu semua pekerjaan di SketchUp, lalu lihat hasil tiap scene. Kalau ada langkah yang gagal, tampilkan pesan galatnya apa adanya, dan lanjutkan bagian yang tidak butuh SketchUp.
