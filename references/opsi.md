# Mencari rancangan terbaik dan memberi tahu pilihan baru

Tujuannya rancangan yang paling pas, aman, dan murah untuk proyek ini, bukan sistem yang biasa dipakai. Dua bagian: program membandingkan rancangan yang sudah dikenalnya, lalu kamu mencari yang belum dikenal program.

## 1. Bandingkan dengan program

`ipal pilih FOLDER` menyusun rangkaian unit dari mutu air masuk, batas keluar, dan debit proyek, lalu mencobanya dalam beton, tangki FRP kotak, tangki FRP silinder, dan tangki baja dengan beberapa lebar dan kedalaman. Yang terbaik dibangun modelnya dan dihitung penuh: proses, pipa, struktur, RAB. Yang gagal satu cek saja tidak ikut. Urutannya biaya bangun ditambah biaya jalan 10 tahun.

Yang dikenal program: biofilter anaerob-aerob (dengan atau tanpa pompa), lumpur aktif aerasi panjang, MBBR, MBR, SBR, ABR dengan lahan basah, UASB untuk limbah pekat, koagulasi dan pengendap kimia, Fenton, filter pasir dan karbon, klorin.

`ipal susun FOLDER --pilih 1` menulis rancangan nomor itu ke `proyek.json` sebagai susunan bebas. Sesudah itu boleh diubah tangan. `--timpa` diperlukan kalau `tambahan` sudah berisi.

Batasi atau ubah pencarian lewat `pilihan`:

| Isi | Gunanya |
|---|---|
| `bahan` | misalnya `["frp"]`. Kosong berarti semua: `beton`, `frp`, `frp rebah`, `baja` |
| `tanpa` | sistem yang user tolak: `biofilter lumpur_aktif mbbr mbr sbr abr kimia fenton` |
| `tarif_kwh`, `ongkos_sedot_m3`, `tahun` | tarif listrik, ongkos truk tinja, lama hitungan |
| `harga` | mengganti biaya jalan contoh, daftarnya `BIAYA` di `scripts/ipal/pilih.py` |
| `alasan` | wajib kalau rancangan yang dipakai lebih dari 10% lebih mahal daripada yang termurah, atau kalau perbandingan tidak dijalankan |

Bagian "kalau datanya lain" di outline menghitung ulang untuk batas buangan lain, dan untuk satu IPAL gabungan kalau `debit.jumlah_unit` lebih dari 1. Sampaikan ke user kalau hematnya besar. Hitungan gabungan belum memasukkan pipa pengumpul dan lahan bersama.

Hasil program bukan keputusan akhir. Nilai juga siapa operatornya, bau dan bisingnya, truk bisa masuk atau tidak, barang tersedia di kota itu atau tidak, dan rencana tambah kapasitas. Persen penyisihan dan biaya jalan adalah asumsi.

Kalau user sudah menentukan sistem atau bahan, rancang itu dan tetap jalankan perbandingan. Kalau ada yang lebih baik, sebut selisih rupiahnya sekali, lalu ikuti keputusannya.

## 2. Riset yang belum dikenal program

Wajib di setiap proyek sebelum gerbang 2 disetujui. Cari di internet, jangan dari ingatan:

1. **Cara menghilangkan masalahnya.** Sambungan ke saluran kota atau IPAL kawasan, IPAL gabungan, mengurangi atau memisahkan air di sumbernya, pakai ulang, memperbaiki IPAL lama.
2. **Peraturan terbaru.** Batas air keluar untuk sektor dan tujuan buangannya, termasuk pengecualian yang membuat IPAL lebih kecil.
3. **Teknologi dan produk.** Sistem, media, membran, blower, tangki, atau alat ukur baru yang benar-benar dijual di Indonesia dan punya suku cadang.
4. **Harga.** Penawaran atau harga toko terbaru untuk barang yang paling mahal.

Tulis yang berguna di `opsi`, maksimal lima, lalu isi `opsi_dicek` dengan tanggal hari ini:

```json
"opsi": [{"judul": "Blower diafragma", "isi": "Cukup untuk bak sekecil ini dan lebih senyap daripada root blower.", "hemat": "sekitar Rp4 juta per unit", "risiko": "Membran karet diganti berkala", "sumber": "https://...", "tanggal": "2026-01-15"}],
"opsi_dicek": "2026-01-15"
```

Kalau setelah dicari memang tidak ada yang lebih baik, biarkan `opsi` kosong, isi `opsi_dicek`, dan bilang terus terang. Jangan mengarang supaya daftarnya terisi, dan jangan mengisi `opsi_dicek` tanpa riset. Program menolak persetujuan gerbang 2 selama tanggal itu kosong.

## 3. Memberi tahu user

- Sebutkan di pesan, jangan hanya di dalam PDF: apa pilihannya, untungnya dalam rupiah atau meter, risikonya, sumbernya, dan rekomendasimu.
- Berlaku di semua gerbang. Kalau di tengah RAB atau gambar kamu menemukan yang lebih efektif, kabari saat itu juga beserta akibatnya kalau diganti sekarang.
- User yang memutuskan. Jangan mengganti sistem diam-diam.
- Sistem yang tidak dikenal program tetap bisa digambar dan dihitung RAB-nya lewat susunan bebas, dengan `sisih` dari data vendor atau uji.

## 4. Selesai di perencanaan

Jangan meninggalkan pekerjaan rumah yang bisa kamu selesaikan. Kalau hitungan menyebut "cocokkan dengan kurva pabrik", cari produknya, baca kurvanya, tulis merek dan tipenya di `spek`. Yang boleh tersisa hanya yang memang harus terjadi di lapangan atau oleh ahli: sondir, uji lab, tanda tangan ahli, dan hitungan dari pabrik tangki.
