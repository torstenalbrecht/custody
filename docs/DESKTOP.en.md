# Custody as a desktop app

*[Deutsche Version](DESKTOP.md)*

The desktop app puts the full Custody interface on your own computer: an archive with search, tags, notes, export and integrity checks. You need no Docker, no Python and no terminal.

## Install and start

| System | Download | Start |
|---|---|---|
| Windows 10/11 | `Custody-<version>-windows-x64.zip` | Unzip, then double-click **Custody.exe** in the `Custody` folder |
| macOS 12+ | `Custody-<version>-macos-arm64.zip` (Apple silicon) or `…-x64.zip` (Intel) | Unzip, drag **Custody.app** to Applications, open it |
| Linux | `Custody-<version>-linux-x64.tar.gz` | Unpack, run `Custody/Custody` |

What happens next:
- Your browser opens with Custody.
- A small window shows that Custody is running. It has buttons for **"Open in browser"**, **"Open folder"** and **"Quit"**.
- Double-clicking again just reopens the browser.

**Data:** all captures are stored in `Documents/Custody`, or in `~/Custody` if there is no Documents folder. The log `custody.log` is there too. You can back up or copy the folder like any other.

**Network:** Custody only listens on `127.0.0.1` and is not reachable from other devices on the network.

### First start: operating system warning

The app is not signed with a paid developer certificate, so Windows and macOS warn on the first start.

- **Windows (SmartScreen):** "Windows protected your PC" → **More info** → **Run anyway**.
- **macOS (Gatekeeper):** "Custody can't be opened …" → **OK**. Then go to **System Settings → Privacy & Security** and choose **"Open Anyway"** at the bottom. Or run `xattr -dr com.apple.quarantine /Applications/Custody.app` in Terminal.
- **Linux:** if needed, make the file executable: `chmod +x Custody/Custody`.

If you don't want to trust the file blindly, compare the download's SHA-256 hash with the value on the release page.

## What the desktop app does and doesn't do

- **Like the server version:** all sources, cross-check, media, manifest, ZIP, record, search, tags, notes, export and integrity check.
- **PDF and OCR:** both are used only if WeasyPrint or Tesseract is installed on the computer. Without them, only `capture.pdf` is missing. You can print `record.html` to PDF from the browser.
- **Updates:** there are no automatic updates. Download a new version and replace the old one; your data in `Documents/Custody` is kept.

## Building

PyInstaller only builds for the system it runs on.

```bash
python3 -m venv .venv && . .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-desktop.txt
python scripts/build_desktop.py                    # → dist/Custody-<version>-<system>-<arch>.(zip|tar.gz)
```

- **macOS:** run this on your own Mac. The script packs the `.app` with `ditto` so symlinks in the bundle are kept. A build without the Gatekeeper warning would need an Apple Developer ID (US$99/year) and notarisation.
- **Pipeline:** GitLab CI builds Linux and Windows on every `v1.2.3` tag, macOS on demand (your own Mac as a runner or a GitLab macOS runner). Packages go to the Package Registry with checksums and are linked from the GitLab release. Setup (German): [`RELEASE.md`](RELEASE.md).
  - The Windows job uses GitLab's hosted Windows runner, which is still in beta. *This job has not run yet.* The first run will show whether installing Python via Chocolatey works as expected.
- The Linux build was tested here: the server, pages, a capture and the second start (which only opens the browser) all work. The status window needs Tcl/Tk; without Tk, Custody keeps running in the terminal.
