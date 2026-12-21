#!/usr/bin/env python3
"""Version an allen Stellen prüfen oder setzen.

    python scripts/version.py              # zeigt die Versionen, Exit 1 bei Abweichung
    python scripts/version.py check v1.1.0 # prüft gegen ein Git-Tag (CI)
    python scripts/version.py set 1.1.0    # setzt die Version überall
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLACES = {
    "app/config.py": r'^(VERSION = ")([^"]+)(")',
    "extension/manifest.json": r'^(  "version": ")([^"]+)(")',
    "extension/package.json": r'^(  "version": ")([^"]+)(")',
    "extension/src/core/capture.js": r'^(export const VERSION = ")([^"]+)(")',
}


def read() -> dict:
    out = {}
    for path, rx in PLACES.items():
        m = re.search(rx, (ROOT / path).read_text(encoding="utf-8"), re.M)
        out[path] = m.group(2) if m else None
    return out


def main() -> int:
    args = sys.argv[1:]
    if args[:1] == ["set"] and len(args) == 2:
        new = args[1].lstrip("v")
        if not re.fullmatch(r"\d+\.\d+\.\d+", new):
            print("Version muss die Form 1.2.3 haben")
            return 2
        for path, rx in PLACES.items():
            p = ROOT / path
            text, n = re.subn(rx, lambda m: m.group(1) + new + m.group(3), p.read_text(encoding="utf-8"), count=1, flags=re.M)
            if n != 1:
                print(f"Version nicht gefunden in {path}")
                return 1
            p.write_text(text, encoding="utf-8")
        json.loads((ROOT / "extension/manifest.json").read_text())   # bleibt gültiges JSON
        print(f"Version überall auf {new} gesetzt.")
        return 0
    versions = read()
    for path, v in versions.items():
        print(f"{v or '???':>10}  {path}")
    if len(set(versions.values())) != 1:
        print("Versionen weichen voneinander ab.")
        return 1
    if args[:1] == ["check"] and len(args) == 2:
        tag = args[1].lstrip("v")
        if tag != next(iter(versions.values())):
            print(f"Tag {args[1]} passt nicht zur Version im Code.")
            return 1
        print(f"Tag {args[1]} passt.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
