# Susunan bebas

`"susunan": "bebas"` berarti semua bak diambil dari `tambahan`. Dengan `"susunan": "bawaan"`, isi `tambahan` ditambahkan ke susunan bawaan. Contoh jadi: `contoh/makanan/proyek.json`. Titik awal tercepat: `ipal pilih` lalu `ipal susun`.

Koordinat mm. x ke timur, y ke utara, z dari muka tanah. Mulai dari sudut barat daya, beri tepi luar di 0.

## sel: bak
```json
{"id": "AE", "nama": "Aerasi", "fungsi": "aerasi", "x0": 5600, "x1": 11600, "y0": 3400, "y1": 6400,
 "dasar": -1300, "atas": 1500, "air": 1000, "t": 200, "td": 300, "jalur": 1,
 "sisih": {"BOD": 0.8}, "media": {"lapis": 2, "x0": 6200, "x1": 11000, "bawah": 700, "aerob": true}, "diffuser": 16}
```
- x0 sampai y1 adalah **ukuran dalam**. Dinding `t` di luarnya. Dua bak bersebelahan dengan celah tepat setebal dinding otomatis berbagi dinding.
- Tulis urut sesuai aliran, karena mutu air dihitung berurutan.
- `jalur`: berapa bak kembar yang jalan sejajar, untuk hitungan waktu tinggal. Bak kembarnya tetap ditulis sebagai sel sendiri dengan fungsi `lainnya`.
- `fungsi`: `pemisah_minyak ekualisasi netralisasi koagulasi flokulasi pengendap_kimia flotasi prasedimentasi anaerob anoksik aerasi sedimentasi membran lahan_basah filter karbon saringan bak_pasir septik uasb abr lumpur_aktif mbbr sbr mbr oksidasi disinfeksi uv penampung lumpur lainnya`. Masing-masing punya persen penyisihan bawaan dan batas waktu tinggal di `scripts/ipal/proses_bebas.py`. `sisih` menggantinya.

- `bahan`: `beton` (bawaan), `frp`, atau `baja`, dengan `t` tebal dinding tangki, misalnya 10. `bentuk`: kosong untuk kotak, `rebah` untuk silinder mendatar, `tegak` untuk silinder berdiri. Bak pabrikan yang sekatnya berimpit dianggap satu tangki.

Tangki pabrikan mendapat pelat dudukan, angkur, dan bila perlu pelat tutup, dicari sendiri dari yang betonnya paling sedikit. Paksa lewat `tangki`: `tebal_pelat`, `lebih` (pelebaran pelat), `pelat_tutup`, `lebih_maks`, `angkur_kn`.

## sekat dan tutup
```json
{"nama": "Sekat aliran", "kotak": [x0, x1, y0, y1, z0, z1], "lubang": [[x0, x1, y0, y1, z0, z1]]}
```

## alat
```json
{"kode": "B-101", "nama": "Root blower", "spek": "1 m3/menit, 3200 mmAq", "jumlah": 2, "jalan": 1, "kw": 1.5, "jam": 24,
 "bq": "blower", "bentuk": [{"jenis": "kotak", "ukuran": [x0, x1, y0, y1, z0, z1], "bahan": "biru"}]}
```
- `bentuk`: `kotak`; `silinder` dengan `[x, y, z0, z1, diameter]`; `tabung` dengan `titik` dan `od`. Bahan: `biru baja galv putih abu kuning hitam frp hijau merah`.
- `bq`: nama harga tanpa awalan `E.` (`pompa_eq blower filter_pasir filter_karbon pompa_filter dosing dosing_kimia mixer panel boks diffuser`). Nama baru boleh, asal ditambah di daftar harga.
- `sisih` untuk alat yang mengolah air sendiri, misalnya flotasi rakitan atau tabung karbon.
- Aerasi butuh alat dengan `bq: "blower"` yang dayanya cukup.

## pipa
```json
{"nama": "Tekan ekualisasi", "tag": "limbah", "warna": "p_limbah", "od": 60, "bahan": "pvc", "dari": "EQ", "ke": "NT",
 "jalur": [[2400,4400,-2350],[2400,4400,1800],[700,4400,1800]],
 "alat": [{"jenis": "valve", "p": [2400,4400,1200], "kode": "V-101"}, {"jenis": "dop", "p": [700,4400,1800], "ujung": true}]}
```
- Belokan, tee, reducer, klem, dan selongsong di beton dibuat sendiri. Untuk cabang, `jalur` diisi daftar garis; ujung cabang tepat di garis utama.
- `od`: 34 (1"), 48 (1-1/2"), 60 (2"), 89 (3"), 114 (4"), 165 (6"). `bahan`: `pvc` atau `galv` (udara).
- `tag`: `limbah udara lumpur filter vent`. `warna`: `p_limbah p_udara p_lumpur p_filter p_klorin p_vent`.
- `alat` di pipa: `valve check union meter gauge foot dop flens camlock`. Titiknya harus di garis pipa. Semua katup diberi kode, dan tidak boleh sama.
- `dari` dan `ke` memakai `id` bak supaya P&ID tergambar benar.

## Konteks tapak di SketchUp
Isi `konteks` di `proyek.json` supaya bangunan sekitar, titik sumber limbah, dan jalur pipanya ikut tergambar. Titik nol sama dengan IPAL, ukuran mm. Isinya hanya gambar dan tidak masuk hitungan atau RAB.
- `lahan`: daftar poligon tanpa lubang (tempat IPAL dikosongkan, jadi pecah di sekitarnya). `bingkai`: [[x0, x1, y0, y1]] garis merah di sekeliling IPAL.
- `massa`: `{"nama", "titik": [[x, y], ...], "tinggi", "utama": true, "info"}`. `utama` tembus pandang. Tulis di `info` kalau tingginya asumsi.
- `hijau`: `{"titik"}`. `bak`: `{"nama", "pusat": [x, y], "dalam", "kedalaman", "tebal", "tiang"}` (`tiang`: tinggi tiang penanda merah, boleh kosong).
- `pipa`: `{"nama", "od", "jalur", "warna": "sorot_a" atau "sorot_b", "sorot": [jalur penanda], "lebar"}`. `tulisan`: `{"teks", "p", "tinggi", "bahan"}`, rebah menghadap atas, terbaca dari selatan.

## Cara menyusun
1. Urutkan unit, hitung volume dari debit x waktu tinggal.
2. Tulis muka air tiap bak dari hilir ke hulu, beda 5 cm atau lebih.
3. Samakan kedalaman bak yang bersebelahan sebisanya. Yang paling dalam (ekualisasi) di pinggir.
4. Sisakan tinggi jagaan 30 cm atau lebih di atas muka air.
5. `ipal hitung`, perbaiki, ulangi. Pesan pipa menyebut titik yang bermasalah: "menabrak beton" berarti jalurnya masuk ke dalam dinding searah pipa, geser.
6. Buat pratinjau dengan `ipal outline`, lihat dengan mata, baru tunjukkan.

Gaya angkat gagal: naikkan dasar bak, tebalkan `t_dasar`, atau satukan bak supaya bebannya terbagi.
