"""Custody als Desktop-App: Doppelklick → lokaler Server → Browser öffnet sich.

- Läuft nur auf 127.0.0.1 an einem freien Port, nichts ist von außen erreichbar.
- Captures liegen in Dokumente/Custody (bzw. ~/Custody), änderbar über CUSTODY_DATA.
- Ein kleines Fenster zeigt, dass Custody läuft, und bietet „Öffnen“, „Ordner“ und „Beenden“.
  Ohne grafische Oberfläche (z. B. Linux-Server) läuft es im Terminal weiter, bis Strg+C.
- Ein zweiter Start öffnet nur den Browser zur laufenden Instanz.
"""
from __future__ import annotations

import json
import locale
import logging
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

APP_NAME = "Custody"


def system_lang() -> str:
    for value in (os.getenv("CUSTODY_LANG"), os.getenv("LC_ALL"), os.getenv("LANG"),
                  (locale.getlocale()[0] if locale.getlocale() else None)):
        if value:
            return "de" if value.lower().startswith(("de", "german")) else "en"
    return "en"


TEXT = {
    "de": {"running": "Custody läuft", "where": "Deine Captures liegen in:", "open": "Im Browser öffnen",
           "folder": "Ordner öffnen", "quit": "Beenden", "local": "Nur auf diesem Computer erreichbar.",
           "console": "Custody läuft unter {url}\nCaptures: {data}\nBeenden mit Strg+C."},
    "en": {"running": "Custody is running", "where": "Your captures are in:", "open": "Open in browser",
           "folder": "Open folder", "quit": "Quit", "local": "Only reachable from this computer.",
           "console": "Custody is running at {url}\nCaptures: {data}\nPress Ctrl+C to quit."},
}


def data_home() -> Path:
    if os.getenv("CUSTODY_DATA"):
        return Path(os.environ["CUSTODY_DATA"]).expanduser()
    docs = Path.home() / "Documents"
    return (docs if docs.is_dir() else Path.home()) / APP_NAME


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def running_instance(lock: Path) -> str | None:
    """URL einer bereits laufenden Instanz, falls die Sperrdatei auf einen lebenden Server zeigt."""
    try:
        url = json.loads(lock.read_text())["url"]
        with urllib.request.urlopen(url + "healthz", timeout=1.5) as r:
            return url if r.status == 200 else None
    except Exception:
        return None


def open_folder(path: Path) -> None:
    if sys.platform.startswith("win"):
        os.startfile(path)  # noqa: S606  (nur unter Windows vorhanden)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def configure_env(data: Path, lang: str) -> None:
    os.environ["CUSTODY_DATA"] = str(data)
    os.environ.setdefault("CUSTODY_LANG", lang)
    os.environ.setdefault("CUSTODY_EPHEMERAL", "0")      # lokal: Bestand mit Suche, Tags, Export
    os.environ.setdefault("CUSTODY_LEGAL_PAGES", "0")
    # PDF (WeasyPrint) und OCR (Tesseract) brauchen Systembibliotheken – nur nutzen, wenn vorhanden
    try:
        import weasyprint  # noqa: F401
    except Exception:
        os.environ.setdefault("CUSTODY_PDF", "0")
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
    except Exception:
        os.environ.setdefault("CUSTODY_OCR", "0")


def main() -> None:
    lang = system_lang()
    t = TEXT[lang]
    data = data_home()
    data.mkdir(parents=True, exist_ok=True)
    lock = data / ".custody-desktop.json"

    url = running_instance(lock)
    if url:
        webbrowser.open(url)
        return

    configure_env(data, lang)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[logging.FileHandler(data / "custody.log", encoding="utf-8")])

    import uvicorn

    from app.main import app  # erst jetzt importieren: liest die Umgebung oben

    port = free_port()
    url = f"http://127.0.0.1:{port}/"
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None,
                                           access_log=False, lifespan="off"))
    thread = threading.Thread(target=server.run, name="custody-server", daemon=True)
    thread.start()
    for _ in range(200):
        if server.started:
            break
        time.sleep(0.05)
    lock.write_text(json.dumps({"url": url, "pid": os.getpid()}))
    webbrowser.open(url)

    def stop() -> None:
        server.should_exit = True
        thread.join(timeout=5)
        lock.unlink(missing_ok=True)

    try:
        window(t, url, data, stop)
    except Exception:  # keine grafische Oberfläche (tkinter fehlt oder kein Display)
        print(t["console"].format(url=url, data=data), flush=True)
        try:
            while thread.is_alive():
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass
        stop()


def window(t: dict, url: str, data: Path, stop) -> None:
    import tkinter as tk
    from tkinter import font as tkfont

    root = tk.Tk()
    root.title(APP_NAME)
    root.resizable(False, False)
    paper, ink, muted, acc = "#EEF1F3", "#1D2430", "#5A6472", "#2F6F8F"
    root.configure(bg=paper, padx=22, pady=18)
    icon_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "app" / "static" / "icon-192.png"
    if icon_path.exists():
        try:
            root.iconphoto(True, tk.PhotoImage(file=str(icon_path)))
        except tk.TclError:
            pass

    base = tkfont.nametofont("TkDefaultFont").actual()["family"]
    tk.Frame(root, bg=acc, height=4).pack(fill="x", pady=(0, 12))
    tk.Label(root, text=t["running"], bg=paper, fg=ink, font=(base, 15, "bold")).pack(anchor="w")
    tk.Label(root, text=url, bg=paper, fg=acc, font=(base, 11)).pack(anchor="w", pady=(2, 10))
    tk.Label(root, text=t["where"], bg=paper, fg=muted, font=(base, 10)).pack(anchor="w")
    tk.Label(root, text=str(data), bg=paper, fg=ink, font=(base, 10), wraplength=360, justify="left").pack(anchor="w")
    tk.Label(root, text=t["local"], bg=paper, fg=muted, font=(base, 9)).pack(anchor="w", pady=(8, 12))

    row = tk.Frame(root, bg=paper)
    row.pack(fill="x")

    def quit_app() -> None:
        stop()
        root.destroy()

    style = dict(relief="flat", bd=0, padx=12, pady=6, cursor="hand2", font=(base, 10, "bold"))
    tk.Button(row, text=t["open"], command=lambda: webbrowser.open(url), bg=ink, fg=paper,
              activebackground=acc, activeforeground="#fff", **style).pack(side="left")
    tk.Button(row, text=t["folder"], command=lambda: open_folder(data), bg="#E4E8EC", fg=ink,
              activebackground="#D5DBE0", **style).pack(side="left", padx=8)
    tk.Button(row, text=t["quit"], command=quit_app, bg="#E4E8EC", fg=ink,
              activebackground="#D5DBE0", **style).pack(side="right")
    root.protocol("WM_DELETE_WINDOW", quit_app)
    root.mainloop()


if __name__ == "__main__":
    main()
