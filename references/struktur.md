# Struktur

`ipal struktur` menghitung gaya angkat, tekanan tanah, dinding, pelat dasar, lalu tulangan batang demi batang dan BBS. Tujuannya aman secukupnya dan tidak boros. **Ahli struktur bersertifikat tetap harus memeriksa dan menandatangani.**

- Beban: bak penuh tanpa tanah, bak kosong dengan tanah dan air tanah setinggi muka tanah, beban 10 kPa di permukaan. Faktor 1,4 air dan 1,6 tanah.
- Batas: angka aman angkat minimal 1,1; tekanan tanah di bawah izin; lebar retak sampai 0,25 mm; geser tanpa sengkang.
- Beton fc' 30 MPa, baja ulir 420 MPa. Selimut 50 mm. Dinding 20 cm dua lapis, pelat dasar 25 cm, sekat 15 cm, tutup 12 cm.
- Sambungan lewatan 650 mm (D13) dan 500 mm (D10), untuk batang mendatar 850 dan 650. Kait 210 dan 160 mm.
- Waterstop PVC 200 mm di semua sambungan pelat dan dinding.

Kalau PERIKSA:
- Angkat: naikkan dasar, tebalkan pelat, satukan bak, lebarkan pelat keluar dinding, atau angkur.
- Dinding: tebalkan `t_dinding`, pendekkan bentang dengan sekat, kurangi kedalaman.
- Tekanan tanah: perbaikan tanah atau tiang. Ini keputusan ahli, bukan program.

Yang selalu disampaikan: bak kosong yang belum menyatu paling rawan terangkat, jadi pompa pengering galian tidak boleh berhenti sebelum semua dinding tersambung. Sondir sebelum cor. Galian dalam dekat bangunan butuh penahan tanah. Program tidak menghitung gempa rinci, penurunan, atau penahan galian.

Bak terpisah (misalnya bak penampung di titik sumber): buat folder proyek kecil berisi `proyek.json` dengan `susunan: bebas`, lalu daftarkan di proyek utama: `"bak_lain": [{"folder": "bak-titik", "nama": "...", "keterangan": "..."}]`. Hasilnya masuk ke laporan struktur yang sama. `catatan_struktur` berisi temuan yang ditulis di halaman pertama.
