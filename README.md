<p align="center">
  <img src="gritboxops.ico" alt="GritBoxOPS" width="80" />
</p>

<h1 align="center">GritBoxOPS - DupeSweep</h1>

<p align="center">
  <strong>Find every redundant file. Reclaim your disk. One click.</strong>
</p>

<p align="center">
  <a href="https://github.com/theBullfish/GritBoxOPS-DupeSweep/releases/latest"><img src="https://img.shields.io/github/v/release/theBullfish/GritBoxOPS-DupeSweep?style=flat-square&color=e94560&label=Download" alt="Latest Release" /></a>
  <img src="https://img.shields.io/badge/platform-Windows-blue?style=flat-square" alt="Windows" />
  <img src="https://img.shields.io/badge/python-3.10%2B-yellow?style=flat-square" alt="Python 3.10+" />
  <img src="https://img.shields.io/github/license/theBullfish/GritBoxOPS-DupeSweep?style=flat-square" alt="MIT License" />
  <img src="https://img.shields.io/badge/dependencies-zero-brightgreen?style=flat-square" alt="Zero Dependencies" />
</p>

---

You've downloaded the same Envato theme four times. That contractor sent the same asset pack twice. Your Downloads folder is a graveyard of duplicates with random hashes tacked onto the filenames. You know the space is being wasted. You just don't know where, or how much.

**DupeSweep knows.** It uses a three-phase detection engine that most duplicate finders don't bother with -- grouping files by size first to eliminate 90% of candidates instantly, then running a quick partial hash to filter out the pretenders, and only doing the heavy full-file comparison on the real contenders. It's fast because it skips everything it can, and thorough because it doesn't skip anything that matters.

One portable .exe. No Python. No dependencies. No cloud. Your files never leave your machine.

---

## How It Works

DupeSweep doesn't just blindly hash every file on your disk. It runs a **three-phase detection engine** that gets smarter at each stage:

**Phase 1 -- Size Grouping**
Every file on disk has an exact byte size. Two files with different sizes can never be duplicates. DupeSweep groups everything by size first and throws out every file that doesn't have a size twin. This alone eliminates over 90% of candidates before a single byte is read.

**Phase 2 -- Partial Hash**
For the survivors, DupeSweep reads just the first 8 KB and runs a SHA-256 hash. Most non-duplicates diverge within the first few kilobytes -- different headers, different metadata, different content. This catches the fakes without reading entire multi-gigabyte files.

**Phase 3 -- Full Hash**
Only the files that passed both previous gates get fully read and hashed. By this point, you're down to the real contenders. SHA-256 confirms the match byte-for-byte. No false positives, no guessing.

It also automatically skips system junk (`$Recycle.Bin`, `System Volume Information`, `Windows`), dev clutter (`node_modules`, `.git`, `__pycache__`), and Windows junction points -- so you're not wasting time scanning things you'd never delete anyway.

---

## Features

- **Browse any folder** and scan it for duplicates
- **Configurable minimum file size** -- skip tiny files, focus on the big wins
- **Skip hidden/system directories** toggle
- **Grouped results** -- expand each group to see every copy side by side
- **Double-click to mark** files for deletion (highlights red)
- **Bulk actions** -- "Select All Except Oldest", "Select All Except Newest", "Invert Selection"
- **Open in Explorer** -- highlights the selected file right in its folder
- **Move to Recycle Bin** -- safe deletion, not permanent
- **Reclaimable space counter** -- see exactly how much disk you're getting back
- **Cancel button** for long scans
- **Branded UI** with the GritBoxOPS header and custom icon
- **Portable .exe** -- 12 MB, runs anywhere, no install

---

## Download

Grab the latest `.exe` from the **[Releases page](https://github.com/theBullfish/GritBoxOPS-DupeSweep/releases/latest)** and run it. That's it. No install, no Python, no setup.

Or, if you want to run from source:

```bash
python dupefinder.py
```

Zero external dependencies -- pure Python standard library.

---

## Build It Yourself

Want to compile your own `.exe`? Double-click `build.bat` or run:

```bash
build.bat
```

It installs [PyInstaller](https://pyinstaller.org/) if needed and drops a single portable file at:

```
dist\GritBoxOPS-DupeSweep.exe
```

Copy it to a USB stick, email it to a coworker, put it on a shared drive. It just works.

---

## What's Inside

```
GritBoxOPS-DupeSweep/
  dupefinder.py       # The entire app -- single file, batteries included
  build.bat           # One-click .exe builder
  generate_icon.py    # Regenerate the icon if you want to tweak the design
  gritboxops.ico      # App icon (multi-size, baked into the .exe)
  LICENSE             # MIT -- do whatever you want with it
  README.md           # You're here
```

---

## Who It's For

Designers drowning in re-downloaded asset packs. Developers with six copies of the same dependency zip. Anyone who's ever looked at their Downloads folder and thought "how is this 40 GB?" DupeSweep is built for people who actually use their computers for work and don't have time to manually compare filenames with random suffixes.

---

## About GritBoxOPS

DupeSweep is the first tool in the GritBoxOPS lineup -- practical, no-nonsense utilities built for people who get things done. No subscriptions. No telemetry. No bloat. Just tools that solve real problems and get out of your way. Open source, MIT licensed, and ready to fork.

**GritBoxOPS** -- tools that do the job.

---

## License

MIT License. See [LICENSE](LICENSE) for details.
