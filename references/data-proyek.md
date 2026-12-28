# proyek.json

Tulis hanya bagian yang berbeda dari bawaan. Ukuran bak dan pipa dalam mm, elevasi mm dari muka tanah (0), kecuali `pipa_masuk.dasar`, `tanah.muka_air_tanah`, dan `lahan` dalam m.

| Bagian | Isi |
|---|---|
| `revisi`, `kunci`, `riwayat` | Diurus program. Jangan diubah manual |
| `nama`, `pemilik`, `lokasi`, `perusahaan` | Muncul di semua dokumen |
| `limbah.jenis` | `"domestik"` atau nama lain untuk non-domestik |
| `limbah.mutu` | `BOD COD TSS NH3 minyak alkalinitas coliform suhu pH`, dan parameter lain yang punya batas, misalnya `"fenol": 2` |
| `limbah.hasil_lab`, `proses_asal`, `racun`, `racun_ditangani` | Wajib untuk non-domestik. `racun` daftar nama bahan |
| `debit` | `m3_hari` atau `orang` + `liter_orang_hari`; `pola`: `belum tahu`, `3shift`, `2shift`, `kantor`, `hunian`, `rata`; `pola_jam`: 24 angka; `jam_umpan`: 20 |
| `debit.jumlah_unit` | Berapa IPAL kembar di proyek ini. Dipakai membandingkan dengan satu IPAL gabungan |
| `buangan.tujuan` | `drainase`, `irigasi`, `badan air` |
| `baku_mutu_khusus` | `{"batas": {"BOD": 75, "COD": 200}, "sumber": "nama peraturan atau izin"}`. Selalu mengalahkan bawaan |
| `lahan` | `panjang`, `lebar` (m), `catatan` |
| `pipa_masuk` | `dasar` (m), `dn` |
| `tanah` | `ada_sondir`, `berat`, `phi`, `muka_air_tanah` (m), `izin_kpa`, `beban_permukaan` |
| `listrik` | `fasa`, `daya_tersedia_kw` |
| `sistem` | `filter_pasir` dan `filter_karbon`: `"auto"`, `true`, `false`; `klorin`; `unit_depan`; `blower_jalan`, `blower_cadangan` |
| `ukuran` | Memaksa ukuran susunan bawaan: `lebar`, `gt`, `sed`, `presed`, `anaerob`, `aerob` (mm), `debit_umpan` (m³/jam), `sekat_lemak` (1 atau 2) |
| `letak` | Arah susunan bawaan: `putar` (0 atau 180 derajat; 180 memakai format gambar kerja 1.0), `tangga` (`belakang` atau `depan`, yaitu sisi filter), `masuk` (`belakang`, `samping`, atau `tidak ada` kalau semua air datang lewat pipa tekan), `keluar_x` (mm, ujung pipa keluar). Koordinat di `tambahan` selalu ditulis sebelum diputar |
| `struktur` | `fc`, `fy`, `t_dinding`, `t_sekat`, `t_dasar`, `t_tutup` |
| `susunan`, `tambahan` | Lihat `bentuk-bebas.md` |
| `tangki` | Pelat dudukan dan angkur tangki FRP atau baja, lihat `bentuk-bebas.md` |
| `pilihan` | Batasan `ipal pilih` dan `alasan`, lihat `opsi.md` |
| `opsi`, `opsi_dicek` | Pilihan yang lebih efektif dan tanggal risetnya, lihat `opsi.md` |
| `rab` | `persen_umum_untung`, `ppn`, `file_harga` |
| `kop` | Lihat `gambar-kerja.md` |
| `gambar` | `tanpa`: nomor lembar yang dibuang; `potongan`: `[{"sumbu": "x", "posisi": 2500}]`; `detail`: `[{"judul": "Boks pembagi", "kotak": [x0,x1,y0,y1,z0,z1]}]` |
| `asumsi`, `tanya_terbuka` | Kalimat biasa, tampil di outline |

`sistem.unit_depan`, urut dari hulu:

```json
{"nama": "Netralisasi", "menit": 20, "aduk": true, "kw": 0.75, "dosing": ["Asam"], "sisih": {"COD": 0.1}, "pakai_puncak": true}
```

Pakai `menit` atau `volume_m3`. `sisih` = bagian yang hilang (0 sampai 1) dari uji jar atau data vendor, bukan tebakan.
