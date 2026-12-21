#!/usr/bin/env python3
"""Baut die Desktop-App für das aktuelle Betriebssystem.

    python scripts/build_desktop.py

Ergebnis in dist/:
  Windows  Custody-<version>-windows-x64.zip      (Ordner mit Custody.exe)
  macOS    Custody-<version>-macos-<arch>.zip     (Custody.app)
  Linux    Custody-<version>-linux-x64.tar.gz     (Ordner mit ./Custody)

Ein Cross-Build ist mit PyInstaller nicht möglich: Jede Plattform wird auf ihr selbst gebaut
(lokal oder per GitLab-CI, siehe .gitlab-ci.yml).
"""
import os
import platform
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.config import VERSION  # noqa: E402

DIST, BUILD, PKG = ROOT / "dist", ROOT / "build", ROOT / "packaging"


def icons() -> dict:
    """icon.ico (Windows) und icon.icns (macOS) aus dem 512-px-PNG erzeugen."""
    from PIL import Image
    src = Image.open(ROOT / "docs" / "icon-512.png").convert("RGBA")
    PKG.mkdir(exist_ok=True)
    ico, icns = PKG / "icon.ico", PKG / "icon.icns"
    src.save(ico, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    src.save(icns)
    return {"win": ico, "mac": icns}


def main() -> None:
    system = {"Windows": "windows", "Darwin": "macos", "Linux": "linux"}[platform.system()]
    arch = {"x86_64": "x64", "AMD64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(platform.machine(), platform.machine())
    ic = icons()
    sep = os.pathsep
    args = [
        sys.executable, "-m", "PyInstaller", str(ROOT / "custody_desktop.py"),
        "--name", "Custody", "--noconfirm", "--clean", "--onedir",
        "--distpath", str(DIST), "--workpath", str(BUILD), "--specpath", str(BUILD),
        "--add-data", f"{ROOT / 'app' / 'templates'}{sep}app/templates",
        "--add-data", f"{ROOT / 'app' / 'static'}{sep}app/static",
        "--collect-submodules", "uvicorn",
        "--exclude-module", "weasyprint", "--exclude-module", "pytesseract", "--exclude-module", "pytest",
    ]
    if system == "windows":
        args += ["--windowed", "--icon", str(ic["win"])]
    elif system == "macos":
        args += ["--windowed", "--icon", str(ic["mac"]), "--osx-bundle-identifier", "com.torstenalbrecht.custody"]
    subprocess.run(args, check=True)

    name = f"Custody-{VERSION}-{system}-{arch}"
    if system == "macos":
        out = DIST / f"{name}.zip"
        out.unlink(missing_ok=True)
        # ditto erhält Symlinks und Rechte im .app-Bundle
        subprocess.run(["ditto", "-c", "-k", "--keepParent", str(DIST / "Custody.app"), str(out)], check=True)
    elif system == "windows":
        out = Path(shutil.make_archive(str(DIST / name), "zip", DIST, "Custody"))
    else:
        out = DIST / f"{name}.tar.gz"
        with tarfile.open(out, "w:gz") as tar:
            tar.add(DIST / "Custody", arcname="Custody")
    print(f"\nFertig: {out}")


if __name__ == "__main__":
    main()
