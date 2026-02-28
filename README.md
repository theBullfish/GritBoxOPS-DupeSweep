# GritBoxOPS - DupeSweep

A smart, portable duplicate file finder with a clean GUI. Built by **GritBoxOPS**.

## What It Does

Scans any folder for duplicate files and lets you review, compare, and trash the ones you don't need. Reclaims wasted disk space without the guesswork.

## Why It's Smarter Than Average

Most duplicate finders hash every file on disk. DupeSweep uses a **three-phase detection** strategy that skips as much work as possible:

| Phase | What Happens | Why It's Fast |
|-------|-------------|---------------|
| **1. Size grouping** | Groups files by exact byte size | Different sizes can't be duplicates -- eliminates 90%+ of files instantly |
| **2. Partial hash** | SHA-256 of only the first 8 KB | Most non-dupes diverge early -- avoids reading entire large files |
| **3. Full hash** | Full SHA-256, only on phase-2 survivors | Only true contenders get fully read |

It also automatically skips system directories (`$Recycle.Bin`, `System Volume Information`, `Windows`), dev clutter (`node_modules`, `.git`, `__pycache__`), and Windows junction points.

## Features

- Browse for any folder to scan
- Configurable minimum file size filter (skip tiny files)
- Toggle to skip hidden/system directories
- Results grouped by duplicate set -- expand to see all copies
- **Double-click** any file to mark/unmark it for deletion (highlights red)
- Bulk actions: "Select All Except Oldest", "Select All Except Newest", "Invert Selection"
- **Open in Explorer** -- highlights the file in its folder
- **Move to Trash** -- sends to Recycle Bin, not permanent delete
- Shows total reclaimable space
- Cancel button for long scans
- Branded GritBoxOPS header with version number
- Custom window icon

## Quick Start

### Option A: Run with Python (3.10+)

No dependencies to install -- uses only the Python standard library.

```
python dupefinder.py
```

### Option B: Build a Portable .exe (Windows)

Double-click `build.bat` or run:

```
build.bat
```

This installs [PyInstaller](https://pyinstaller.org/) if needed and produces:

```
dist\GritBoxOPS-DupeSweep.exe
```

Single file, ~12 MB. Copy it anywhere. No Python required on the target machine.

## Requirements

- **Python 3.10+** (for running from source)
- **Windows / macOS / Linux** (trash-to-recycle-bin works best on Windows; falls back to delete on others)
- **PyInstaller** (only for building the .exe -- installed automatically by `build.bat`)

## Project Structure

```
GritBoxOPS-DupeSweep/
  dupefinder.py       # The app (single file, everything included)
  build.bat           # One-click .exe builder (Windows)
  generate_icon.py    # Regenerate the .ico if you want to tweak the icon
  gritboxops.ico      # App icon (multi-size .ico for the .exe)
  LICENSE             # MIT License
  README.md           # You're here
```

## License

MIT License. See [LICENSE](LICENSE) for details.

---

**GritBoxOPS** -- tools that do the job.
