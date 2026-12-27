#!/bin/bash
# Mac: klik dua kali file ini. Kalau macOS menolak, klik kanan lalu pilih Open.
cd "$(dirname "$0")" && bash setup.sh "$@"
echo; read -n 1 -s -r -p "Tekan tombol apa saja untuk menutup"
