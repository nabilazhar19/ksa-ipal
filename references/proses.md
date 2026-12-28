# Hitungan proses

Program menghitung semuanya (`ipal hitung`). Bagian ini untuk menilai hasil dan memilih perubahan.

## Urutan bawaan
Pemisah lemak, ekualisasi, pompa ke boks V-notch, pra-sedimentasi, biofilter anaerob, biofilter aerob, sedimentasi dengan tube settler, penampung 1, filter pasir dan karbon, penampung 2 dengan klorin, meter, keluar.

| Unit | Patokan |
|---|---|
| Pemisah lemak | Minimal 30 menit di debit puncak, dua sekat, bersihkan tiap minggu |
| Ekualisasi | Dari neraca jam masuk dan keluar. Umpan ke biologi 20 jam sehari supaya ada waktu cadangan |
| Pra-sedimentasi | 2 jam, beban permukaan sampai 2 m/jam |
| Anaerob | 6 sampai 8 jam. Lantai miring 2% ke pipa sedot lumpur |
| Aerasi | 6 sampai 8 jam dengan media, DO 2 sampai 3 mg/l. Tanpa media (aerasi panjang) 16 sampai 24 jam |
| Media | Minimal 150 m²/m³. Sarang tawon 100 x 60 x 60 cm, 2 lapis, dinding ke dinding |
| Beban aerasi | Sampai 30 g BOD/m² media per hari dan 1 kg BOD/m³ bak per hari |
| Sedimentasi | 0,5 sampai 1,5 m/jam termasuk lumpur balik, minimal 2 jam. Kerucut 60°, sisi masuk 50° |
| Filter | Sampai 20 m/jam, cuci balik 35 m/jam selama 10 menit. Karbon minimal 5 menit kontak |
| Klorin | Minimal 30 menit kontak, sisa klorin sampai 1 mg/l |
| Lumpur | Airlift 2 inci kembali ke aerasi. Lumpur bak anaerob disedot truk sesuai jadwal di hitungan |

## Sistem lain
| Unit | Patokan di program |
|---|---|
| Lumpur aktif aerasi panjang, SBR | Sampai 0,24 kg BOD/m³ hari, F/M 0,05 sampai 0,15 |
| MBBR | Sampai 7,5 g BOD/m² media hari, nitrifikasi 0,8 g N/m² hari |
| MBR | Fluks 15 liter/m² jam, MLSS 8 g/l (asumsi, cocokkan dengan pabrik membran) |
| UASB | 5 kg COD/m³ hari (asumsi) |
| ABR dan lahan basah | ABR 24 jam, lahan basah k 0,15 m/hari (asumsi) |

Sumber: [aerasi panjang dan SBR](https://ontario.ca/document/design-guidelines-sewage-works/biological-treatment-and-secondary-sedimentation), [MBBR](https://www.cedengineering.com/userfiles/C04-045%20-%20Biological%20Wastewater%20Treatment%20II%20-%20MBBR%20Processes%20-%20US.pdf).

## Persen penyisihan
Semua persen adalah asumsi literatur. Yang membuktikan hanya uji lab saat IPAL jalan. Untuk batas BOD 12 mg/l (drainase), filter pasir saja biasanya belum cukup dan karbon ikut dipakai. Baris "BOD masuk paling tinggi yang masih lolos" wajib disebut ke user.

## Kalau PERIKSA
- Waktu tinggal kurang: perbesar `ukuran` bak itu, atau kosongkan `ukuran` supaya program memilih sendiri.
- BOD, COD, atau TSS lewat: nyalakan filter, tambah aerasi, tambah unit depan. Terakhir ganti sistem (MBR).
- Alkalinitas kurang dari 50: tambah dosing soda kue, atau zona anoksik.
- Minyak di atas 100 mg/l: pemisah minyak lebih besar atau flotasi sebelum biologi.
- Lahan tidak muat: ganti `lebar`, bentuk bebas, atau sistem yang lebih ringkas.
- Daya lebih dari yang tersedia: satu pompa bergantian, atau tambah daya. Blower jangan dikecilkan di bawah kebutuhan.

## Elevasi dan hidrolika
- Kunci muka air dari hulu ke hilir sebelum menggambar apa pun. Beda tinggi antar bak minimal 5 cm, lewat pipa 4 inci tiga buah 3 sampai 5 cm.
- Umpan diatur dua ball valve: satu ke boks V-notch, satu balik ke ekualisasi. Baca tinggi air di mistar V-notch. Tidak ada pelat naik turun.
- Pipa balik dan pipa keluar diberi lubang udara di titik tertinggi. Tanpa itu bisa jadi sifon dan umpan jadi nol.
- Ujung pipa balik tidak boleh terendam.
- Pipa keluar punya leher naik supaya meter selalu penuh dan air di penampung klorin tidak turun.
- Pompa dicek ke kurva pabrik di titik kerjanya, bukan cuma angka maksimum di brosur. Simpan satu pompa ekualisasi cadangan.
- Meter air model PDAM dengan water mur, ada ruas lurus sebelum meter, tidak perlu flens.

## Baku mutu
Angka domestik bawaan ada di `scripts/ipal/baku.py`, dari Permen LH/BPLH 11/2025 yang menggantikan Permen LHK 68/2016. Teks tabel PDF-nya kacau saat diekstrak. **Cek ulang ke dokumen aslinya dan ke izin atau perda setempat**, lalu tulis batas yang benar di `baku_mutu_khusus`. Peraturan berubah, jadi cari versi terbaru setiap proyek, jangan dari ingatan.
