#!/usr/bin/env python3
"""Memasang ksa-ipal untuk user ini: program, plugin SketchUp 2021 sampai 2027, skill, dan MCP SketchUp untuk Claude Code,
Claude Desktop, dan Codex. Dipanggil oleh setup.sh atau setup.ps1. --copot melepas semuanya kecuali folder proyek user."""
import glob, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from jembatan import rumah

WIN = os.name == "nt"; MAC = sys.platform == "darwin"; SUMBER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP = os.path.abspath(rumah()); U = os.path.expanduser("~"); NAMA = "ksa-sketchup"
ISI = ["SKILL.md", "AGENTS.md", "README.md", "LICENSE", "requirements.txt", "setup.sh", "setup.command", "setup.bat", "setup.ps1", "scripts", "ruby", "data", "references", "contoh", "tes"]
abaikan = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "Hasil", "_kerja")
PY = os.path.join(APP, "python", "Scripts", "python.exe") if WIN else os.path.join(APP, "python", "bin", "python")
SERVER = os.path.join(APP, "program", "scripts", "mcp_sketchup.py")


def folder_plugin():
    """folder Plugins semua SketchUp 2021 sampai 2027, termasuk yang terpasang tapi belum pernah dibuka"""
    o = {}
    akar = os.path.join(os.environ.get("APPDATA", ""), "SketchUp") if WIN else os.path.join(U, "Library", "Application Support")
    app = [os.path.join(p, "SketchUp") for p in {os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramW6432", r"C:\Program Files")}] if WIN else ["/Applications", os.path.join(U, "Applications")] if MAC else []
    for d in [akar] + app:
        for f in glob.glob(os.path.join(glob.escape(d), "SketchUp 20*")):
            m = re.search(r"SketchUp (20\d\d)$", f)
            if m and 2021 <= int(m[1]) <= 2027: o[m[1]] = os.path.join(akar, f"SketchUp {m[1]}", "SketchUp", "Plugins")
    return o


def folder_claude_desktop():
    if WIN: return [d for d in [os.path.join(os.environ.get("APPDATA", ""), "Claude")] + glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Packages", "Claude_*", "LocalCache", "Roaming", "Claude")) if os.path.isdir(d)]
    d = os.path.join(U, "Library", "Application Support", "Claude"); return [d] if MAC and os.path.isdir(d) else []


def tulis(f, s):
    os.makedirs(os.path.dirname(f), exist_ok=True); f = os.path.realpath(f)      # config bisa berupa symlink ke dotfiles
    with open(f + ".ksa", "w", encoding="utf-8", newline="\n") as q: q.write(s)
    if os.path.exists(f): shutil.copymode(f, f + ".ksa")
    os.replace(f + ".ksa", f)


def claude_cli():
    for c in [shutil.which("claude"), os.path.join(U, ".local", "bin", "claude" + (".exe" if WIN else "")), os.path.join(U, ".claude", "local", "claude"), "/opt/homebrew/bin/claude", "/usr/local/bin/claude"]:
        if c and os.path.exists(c): return c


def mcp_claude_code(copot):
    c = claude_cli()
    if not c: return None
    j = lambda *a: subprocess.run([c, "mcp", *a], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    j("remove", "--scope", "user", NAMA)
    if copot: return "dilepas"
    r = j("add", "--scope", "user", NAMA, "--", PY, SERVER)
    if r.returncode: raise RuntimeError((r.stderr or r.stdout).strip()[:200])
    return "terpasang"


def mcp_claude_desktop(copot):
    D = folder_claude_desktop()
    for d in D:
        f = os.path.join(d, "claude_desktop_config.json"); j = {}
        if os.path.exists(f):
            with open(f, encoding="utf-8-sig") as q: s = q.read()
            if s.strip():
                try: j = json.loads(s)
                except ValueError: raise RuntimeError(f"{f} rusak, tidak disentuh. Perbaiki dulu isinya.")
        m = dict(j.get("mcpServers") or {}); lama = json.dumps(j, sort_keys=True)
        if copot: m.pop(NAMA, None)
        else: m[NAMA] = {"command": PY, "args": [SERVER]}
        if m or "mcpServers" in j: j["mcpServers"] = m
        if json.dumps(j, sort_keys=True) != lama: tulis(f, json.dumps(j, ensure_ascii=False, indent=2) + "\n")
    return ("dilepas" if copot else "terpasang") if D else None


def mcp_codex(copot):
    f = os.path.join(os.environ.get("CODEX_HOME") or os.path.join(U, ".codex"), "config.toml")
    if not os.path.isdir(os.path.dirname(f)) and not shutil.which("codex"): return None
    s = ""
    if os.path.exists(f):
        with open(f, encoding="utf-8") as q: s = q.read()
    k = re.escape(NAMA); baru = re.sub(rf"(?ms)^\[mcp_servers\.(?:{k}|\"{k}\")(?:\.[^\]\n]*)?\][^\n]*\n(?:(?!^\s*\[).*?(?:\n|\Z))*", "", s)
    if not copot:
        q = lambda v: json.dumps(v, ensure_ascii=False)
        baru = (baru.rstrip("\n") + "\n\n" if baru.strip() else "") + f"[mcp_servers.{NAMA}]\ncommand = {q(PY)}\nargs = [{q(SERVER)}]\nstartup_timeout_sec = 30\ntool_timeout_sec = 900\n"
    if baru != s: tulis(f, baru)
    return "dilepas" if copot else "terpasang"


def skill(copot):
    o = []
    for d, ada in ((os.path.join(U, ".claude", "skills"), os.path.isdir(os.path.join(U, ".claude")) or claude_cli()), (os.path.join(U, ".agents", "skills"), os.path.isdir(os.path.join(U, ".agents")) or os.path.isdir(os.path.join(U, ".codex")) or shutil.which("codex"))):
        t = os.path.join(d, "ksa-ipal")
        if os.path.realpath(t) == os.path.realpath(SUMBER): o.append(t + " (sumber pemasangan ini)"); continue
        if os.path.islink(t) or os.path.isdir(os.path.join(t, ".git")): o.append(t + " (dikelola sendiri, tidak disentuh)"); continue
        if os.path.isdir(t):
            with open(os.path.join(t, "SKILL.md"), encoding="utf-8") as q:
                if "name: ksa-ipal" not in q.read(400): continue
            shutil.rmtree(t)
        if copot or not ada: continue
        os.makedirs(t)
        for n in ("SKILL.md", "references", "contoh"): (shutil.copytree if os.path.isdir(os.path.join(SUMBER, n)) else shutil.copy2)(os.path.join(SUMBER, n), os.path.join(t, n))
        o.append(t)
    return o


def program():
    t = os.path.join(APP, "program")
    if os.path.realpath(t) == os.path.realpath(SUMBER): return
    b = t + ".baru"; shutil.rmtree(b, ignore_errors=True); os.makedirs(b)
    for n in ISI:
        s = os.path.join(SUMBER, n)
        if os.path.isdir(s): shutil.copytree(s, os.path.join(b, n), ignore=abaikan)
        elif os.path.exists(s): shutil.copy2(s, os.path.join(b, n))
    shutil.rmtree(t, ignore_errors=True); os.replace(b, t)


def peluncur():
    ip = os.path.join(APP, "program", "scripts", "ipal.py")
    if WIN:
        with open(os.path.join(APP, "ipal.cmd"), "w", encoding="utf-8", newline="\r\n") as f: f.write('@echo off\nchcp 65001 >nul\nset PYTHONUTF8=1\n"%~dp0python\\Scripts\\python.exe" "%~dp0program\\scripts\\ipal.py" %*\n')
        return os.path.join(APP, "ipal.cmd")
    f = os.path.join(APP, "ipal")
    with open(f, "w", encoding="utf-8") as q: q.write(f'#!/bin/bash\nA="$(cd "$(dirname "$0")" && pwd)"\nexec "$A/python/bin/python" "$A/program/scripts/ipal.py" "$@"\n')
    os.chmod(f, 0o755); return f


def main():
    copot = "--copot" in sys.argv; masalah = []
    if not copot: os.makedirs(os.path.join(APP, "jembatan", "masuk"), exist_ok=True); os.makedirs(os.path.join(APP, "jembatan", "keluar"), exist_ok=True); program(); print("Program:", peluncur())
    if not WIN and not copot: os.chmod(os.path.join(APP, "jembatan"), 0o700)
    P = folder_plugin()
    for th, d in sorted(P.items()):
        try:
            if copot:
                for n in ("ksa_ipal.rb", "ksa_ipal"): q = os.path.join(d, n); shutil.rmtree(q) if os.path.isdir(q) else os.path.exists(q) and os.remove(q)
            else: os.makedirs(d, exist_ok=True); shutil.copytree(os.path.join(SUMBER, "ruby", "ksa_ipal"), os.path.join(d, "ksa_ipal"), dirs_exist_ok=True); shutil.copy2(os.path.join(SUMBER, "ruby", "ksa_ipal.rb"), d)
            print(f"SketchUp {th}: plugin {'dilepas' if copot else 'terpasang'}")
        except OSError as e: masalah.append(f"SketchUp {th}: {e}")
    if not P: print("SketchUp 2021 sampai 2027 tidak ditemukan. Outline, RAB, dan gambar PDF tetap bisa dibuat. Pasang SketchUp, lalu jalankan pemasangan ini lagi.")
    for n, f in (("Claude Code", mcp_claude_code), ("Claude Desktop", mcp_claude_desktop), ("Codex", mcp_codex)):
        try: h = f(copot); print(f"MCP SketchUp di {n}: {h or 'aplikasinya tidak ada, dilewati'}")
        except (RuntimeError, OSError, subprocess.SubprocessError) as e: masalah.append(f"MCP di {n}: {e}")
    try: [print("Skill:", s) for s in skill(copot)]
    except OSError as e: masalah.append(f"Skill: {e}")
    for m in masalah: print("MASALAH:", m)
    if copot: print(f"Selesai dilepas. Folder {APP} boleh dihapus; folder proyek tidak disentuh."); return 1 if masalah else 0
    import periksa
    k = periksa.main()
    if P: print("\nTinggal dua langkah yang harus dilakukan orangnya:\n  1. Kalau SketchUp sedang terbuka: simpan pekerjaan, tutup, lalu buka lagi. Kalau muncul pertanyaan soal extension ksa-ipal, izinkan.\n  2. Tutup dan buka lagi Claude atau Codex supaya MCP ksa-sketchup muncul.")
    return 1 if masalah or k else 0


if __name__ == "__main__": sys.exit(main())
