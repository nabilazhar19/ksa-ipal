#!/bin/bash
# Pasang atau perbarui ksa-ipal di Mac. Tidak butuh kata sandi admin, aman dijalankan berulang.
set -u
cd "$(dirname "$0")" || exit 1
if [ "$(uname)" = "Darwin" ]; then APP="${KSA_IPAL_HOME:-$HOME/Library/Application Support/ksa-ipal}"; else APP="${KSA_IPAL_HOME:-$HOME/.local/share/ksa-ipal}"; fi
mkdir -p "$APP/bin" || { echo "Tidak bisa membuat folder $APP"; exit 1; }

cari_uv() {
  for u in "$APP/bin/uv" "$(command -v uv 2>/dev/null)" "$HOME/.local/bin/uv" /opt/homebrew/bin/uv; do
    [ -n "$u" ] && [ -x "$u" ] && "$u" --version >/dev/null 2>&1 && { echo "$u"; return 0; }
  done
  return 1
}

UV="$(cari_uv)" || {
  echo "1/3 Mengunduh pemasang Python ..."
  case "$(uname -s)-$(uname -m)" in
    Darwin-arm64) P=aarch64-apple-darwin ;;
    Darwin-*) P=x86_64-apple-darwin ;;
    Linux-aarch64) P=aarch64-unknown-linux-gnu ;;
    *) P=x86_64-unknown-linux-gnu ;;
  esac
  T="$(mktemp -d)"
  if curl -LfsS --retry 3 -o "$T/uv.tgz" "https://github.com/astral-sh/uv/releases/latest/download/uv-$P.tar.gz" && tar -xzf "$T/uv.tgz" -C "$T"; then
    cp "$T/uv-$P/uv" "$APP/bin/uv" && chmod +x "$APP/bin/uv"
  fi
  rm -rf "$T"
  UV="$(cari_uv)" || UV=""
}

PY="$APP/python/bin/python"
siap() { [ -x "$PY" ] && "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; }
echo "2/3 Menyiapkan Python dan library ..."
if ! siap; then
  rm -rf "$APP/python"
  if [ -n "$UV" ]; then "$UV" venv --quiet --python 3.12 "$APP/python" || rm -rf "$APP/python"; fi
  if ! siap; then
    for c in /opt/homebrew/bin/python3 /usr/local/bin/python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3 /usr/bin/python3; do
      [ "$c" = /usr/bin/python3 ] && [ "$(uname)" = "Darwin" ] && ! xcode-select -p >/dev/null 2>&1 && continue
      [ -x "$c" ] && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null && "$c" -m venv "$APP/python" 2>/dev/null && siap && break
      rm -rf "$APP/python"
    done
  fi
fi
siap || { echo "GAGAL: Python tidak bisa dipasang. Cek sambungan internet, lalu jalankan lagi."; exit 1; }
if [ -n "$UV" ]; then "$UV" pip install --quiet --python "$PY" -r requirements.txt; else "$PY" -m pip install --quiet --disable-pip-version-check -r requirements.txt; fi || { echo "GAGAL: library tidak bisa diunduh. Cek sambungan internet, lalu jalankan lagi."; exit 1; }
echo "3/3 Memasang program, plugin SketchUp, dan MCP ..."
exec "$PY" scripts/pasang.py "$@"
