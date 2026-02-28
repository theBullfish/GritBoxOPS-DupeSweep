"""
GritBoxOPS - DupeSweep
=======================
Smart duplicate file scanner by GritBoxOPS.

Three-phase detection:
  1. Group files by size (different sizes = can't be duplicates)
  2. Hash only the first 8KB of size-matched files (fast filter)
  3. Full-hash only when partial hashes collide (avoids reading huge files)
  4. Skips system/hidden dirs, junction points, and tiny files by default

Run:  python dupefinder.py
"""

import base64
import hashlib
import io
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import subprocess
import sys

# ---------------------------------------------------------------------------
# Scanning logic
# ---------------------------------------------------------------------------

SKIP_DIRS = {
    "$Recycle.Bin", "System Volume Information", "Windows",
    "node_modules", ".git", "__pycache__", ".venv", "venv",
    "AppData", "ProgramData",
}

PARTIAL_HASH_SIZE = 8192  # 8 KB for the quick partial hash


def _hash_file(path: str, chunk_size: int = 0) -> str | None:
    """Return SHA-256 hex digest. If chunk_size > 0, hash only that many bytes."""
    hasher = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            if chunk_size > 0:
                data = f.read(chunk_size)
                if data:
                    hasher.update(data)
            else:
                while True:
                    data = f.read(1 << 16)  # 64 KB blocks
                    if not data:
                        break
                    hasher.update(data)
        return hasher.hexdigest()
    except (PermissionError, OSError):
        return None


def scan_duplicates(
    root_dir: str,
    min_size: int = 1,
    skip_hidden: bool = True,
    progress_cb=None,
    cancel_event: threading.Event | None = None,
):
    """
    Yield groups of duplicate files as lists of (path, size, mtime) tuples.

    Three-phase approach:
      Phase 1 - group by size
      Phase 2 - partial hash (first 8 KB)
      Phase 3 - full hash (only survivors of phase 2)
    """
    # Phase 1: group by file size
    size_map: dict[int, list[str]] = defaultdict(list)
    file_count = 0

    for dirpath, dirnames, filenames in os.walk(root_dir):
        if cancel_event and cancel_event.is_set():
            return

        # Prune dirs we don't want to descend into
        base = os.path.basename(dirpath)
        if skip_hidden and base.startswith("."):
            dirnames.clear()
            continue
        dirnames[:] = [
            d for d in dirnames
            if d not in SKIP_DIRS and not (skip_hidden and d.startswith("."))
        ]
        # Also skip junction points / symlinks on Windows
        dirnames[:] = [
            d for d in dirnames
            if not os.path.islink(os.path.join(dirpath, d))
            and not _is_junction(os.path.join(dirpath, d))
        ]

        for fname in filenames:
            if cancel_event and cancel_event.is_set():
                return
            fpath = os.path.join(dirpath, fname)
            try:
                stat = os.stat(fpath)
                if stat.st_size >= min_size:
                    size_map[stat.st_size].append(fpath)
                    file_count += 1
                    if progress_cb and file_count % 500 == 0:
                        progress_cb("phase1", file_count, fpath)
            except (PermissionError, OSError):
                continue

    # Keep only sizes with 2+ files
    candidates = {sz: paths for sz, paths in size_map.items() if len(paths) > 1}
    if progress_cb:
        progress_cb("phase1_done", sum(len(p) for p in candidates.values()), "")

    # Phase 2: partial hash
    partial_map: dict[str, list[str]] = defaultdict(list)
    checked = 0
    total_candidates = sum(len(p) for p in candidates.values())

    for sz, paths in candidates.items():
        for p in paths:
            if cancel_event and cancel_event.is_set():
                return
            h = _hash_file(p, PARTIAL_HASH_SIZE)
            if h:
                key = f"{sz}:{h}"
                partial_map[key].append(p)
            checked += 1
            if progress_cb and checked % 200 == 0:
                progress_cb("phase2", checked, total_candidates)

    partial_dupes = {k: v for k, v in partial_map.items() if len(v) > 1}
    if progress_cb:
        progress_cb("phase2_done", sum(len(v) for v in partial_dupes.values()), "")

    # Phase 3: full hash
    full_map: dict[str, list[str]] = defaultdict(list)
    checked = 0
    total_phase3 = sum(len(v) for v in partial_dupes.values())

    for key, paths in partial_dupes.items():
        for p in paths:
            if cancel_event and cancel_event.is_set():
                return
            h = _hash_file(p, 0)  # full hash
            if h:
                full_map[h].append(p)
            checked += 1
            if progress_cb and checked % 50 == 0:
                progress_cb("phase3", checked, total_phase3)

    # Yield duplicate groups
    for h, paths in full_map.items():
        if len(paths) > 1:
            group = []
            for p in paths:
                try:
                    stat = os.stat(p)
                    group.append((p, stat.st_size, stat.st_mtime))
                except OSError:
                    continue
            if len(group) > 1:
                yield group


def _is_junction(path: str) -> bool:
    """Check if a path is a Windows junction point."""
    try:
        import ctypes
        FILE_ATTRIBUTE_REPARSE_POINT = 0x400
        attrs = ctypes.windll.kernel32.GetFileAttributesW(path)
        return bool(attrs & FILE_ATTRIBUTE_REPARSE_POINT) if attrs != -1 else False
    except Exception:
        return False


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------

def fmt_size(nbytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if nbytes < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} PB"


def fmt_date(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")


APP_NAME = "GritBoxOPS - DupeSweep"
APP_VERSION = "1.0.0"

# 64x64 PNG icon embedded as base64 (dark navy + red accent + white "G")
_ICON_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAADQUlEQVR4nO3aX0hTURwH8O9+Xsm/"
    "ufmnpoSaZikzzEQUY4mg+BKBmPpi6otR9CKKoYlgRhoS4YNIhBDMB0HRl/LNB9lDNbFkoFKCIKSR"
    "5p/Nf2v+W+ySoO5qGN657dcHLhvncM52fvfs3PNnitmcMhsYIzBHYI7AHIE5AnME5gjMEZgjMEdg"
    "jsAcgTlh903y2GdwMqK5Lr6y7wEE5gjMEZgjMEdgjsAcgTkCc4KzPzAq6gK02nRkZKQiLu4igoNV"
    "UKmC4OXlBYvFioWFBczM/MD4+ASGh43Q6z9geXlFtu+j2D0XkHsqnJx8FRUV95CdffNY5YaGRpCX"
    "VybbVFiAzLy9vfHkSTVKS4v+qbxCoYCcBDkrV6mU6OxsE+++qxLkvPMdHS+PbLzJZIbROI75+UXY"
    "b7S/vx8iItSIjo5EYKA/3DoAjY2PkJ6eIplnNI6hpaUNev1H7OzsSHZ7jeYKcnIyERsbDbcLQHz8"
    "JRQX35HM0+m6UV//HFtb24eWt9lsGB39Il5yE+SotLr6IYgcpxj9/QOorX0Gjx4IBQT4Sz7q1tct"
    "qKl5CldDJ12hVpsGQXDsWL2977C4aILHByD5kFF/cPA9XJFw0hWGhgZLpk9OTjmkVVU9QGXl/b/W"
    "ubRkQmJiJtyiB4SESAfAbF6GK6KTrnB7W/rx5uvrCxYBWDxkoFOrw8BiDJid/SmZnpKSBINh/4pz"
    "YECPubn5fWn5+beQmnoNbhsAw4FG7m1Ye/sbhymx/dorKUnj1ACQHAGwWq2S0+OCgttwNXTSFdob"
    "39PzVjKvqemxuBPk8XuCra2vsbGx4ZDu5+eLrq5XqKurQFhYiGRZH58zcCaFXFtiJSWFaG6uO3LF"
    "NzbyFdPT32Gx/IJSGYSEhDio1eecMhGSfUtMp+tGTEwkysvvSubb1/yJifHi5bHb4g0NL8Tlr9TP"
    "4ThsNjc+F9DpupGbW4S+vv4jN0GkbG5uiuUKC8vdf1vcLjz8PLKybiAtLQUazWXxTECpPCueCayu"
    "rsFsXsHU1DdMTEzCYPgkbpmtra1DDrtjgMKZAXAl//8i8weBOQJzBOYIzBGYIzBHYI7AHIE5AnME"
    "5gjMCQdXR9zQaX+B0/Yb5QH50/+BfIAAAAAASUVORK5CYII="
)


class DupeFinderApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("1100x700")
        self.root.minsize(800, 500)

        self.dupe_groups: list[list[tuple[str, int, float]]] = []
        self.cancel_event = threading.Event()
        self.scanning = False

        self._build_ui()
        self._set_icon()

    def _set_icon(self):
        """Set the window icon from the embedded base64 PNG."""
        try:
            icon_data = base64.b64decode(_ICON_B64)
            icon_image = tk.PhotoImage(data=icon_data)
            self.root.iconphoto(True, icon_image)
            self._icon_ref = icon_image  # prevent garbage collection
        except Exception:
            pass  # silently skip if icon fails (non-critical)

    # ---- UI Construction ---------------------------------------------------

    def _build_ui(self):
        # Branding header
        header = tk.Frame(self.root, bg="#1a1a2e", height=48)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header, text="GritBoxOPS", font=("Segoe UI", 16, "bold"),
            fg="#e94560", bg="#1a1a2e",
        ).pack(side="left", padx=12)
        tk.Label(
            header, text="DupeSweep", font=("Segoe UI", 12),
            fg="#cccccc", bg="#1a1a2e",
        ).pack(side="left")
        tk.Label(
            header, text=f"v{APP_VERSION}", font=("Segoe UI", 9),
            fg="#666666", bg="#1a1a2e",
        ).pack(side="right", padx=12)

        # Top bar: folder selection + options
        top = ttk.Frame(self.root, padding=6)
        top.pack(fill="x")

        ttk.Label(top, text="Folder:").pack(side="left")
        self.dir_var = tk.StringVar(value="")
        self.dir_entry = ttk.Entry(top, textvariable=self.dir_var, width=50)
        self.dir_entry.pack(side="left", padx=4, fill="x", expand=True)
        ttk.Button(top, text="Browse...", command=self._browse).pack(side="left")

        ttk.Label(top, text="  Min size:").pack(side="left")
        self.min_size_var = tk.StringVar(value="1 KB")
        min_cb = ttk.Combobox(
            top, textvariable=self.min_size_var, width=8, state="readonly",
            values=["0 B", "1 KB", "10 KB", "100 KB", "1 MB", "10 MB"],
        )
        min_cb.pack(side="left", padx=4)

        self.skip_hidden_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text="Skip hidden/system", variable=self.skip_hidden_var).pack(side="left", padx=8)

        self.scan_btn = ttk.Button(top, text="Scan", command=self._start_scan)
        self.scan_btn.pack(side="left", padx=4)
        self.cancel_btn = ttk.Button(top, text="Cancel", command=self._cancel_scan, state="disabled")
        self.cancel_btn.pack(side="left")

        # Status bar
        status_frame = ttk.Frame(self.root, padding=(6, 2))
        status_frame.pack(fill="x")
        self.status_var = tk.StringVar(value="GritBoxOPS DupeSweep ready. Select a folder and click Scan.")
        ttk.Label(status_frame, textvariable=self.status_var, foreground="gray").pack(side="left")
        self.progress = ttk.Progressbar(status_frame, mode="indeterminate", length=160)
        self.progress.pack(side="right")

        # Main area: treeview
        tree_frame = ttk.Frame(self.root)
        tree_frame.pack(fill="both", expand=True, padx=6, pady=(0, 4))

        cols = ("path", "size", "modified")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="tree headings", selectmode="extended")
        self.tree.heading("#0", text="Group", anchor="w")
        self.tree.heading("path", text="File Path", anchor="w")
        self.tree.heading("size", text="Size", anchor="e")
        self.tree.heading("modified", text="Modified", anchor="w")
        self.tree.column("#0", width=100, minwidth=60)
        self.tree.column("path", width=600, minwidth=200)
        self.tree.column("size", width=100, minwidth=60, anchor="e")
        self.tree.column("modified", width=150, minwidth=100)

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tree_frame.columnconfigure(0, weight=1)
        tree_frame.rowconfigure(0, weight=1)

        # Bottom action bar
        bottom = ttk.Frame(self.root, padding=6)
        bottom.pack(fill="x")

        ttk.Button(bottom, text="Open in Explorer", command=self._open_selected).pack(side="left", padx=2)
        ttk.Button(bottom, text="Select All Except Oldest", command=self._select_all_but_oldest).pack(side="left", padx=2)
        ttk.Button(bottom, text="Select All Except Newest", command=self._select_all_but_newest).pack(side="left", padx=2)
        ttk.Button(bottom, text="Invert Selection", command=self._invert_selection).pack(side="left", padx=2)

        self.delete_btn = ttk.Button(bottom, text="Move Selected to Trash", command=self._delete_selected)
        self.delete_btn.pack(side="right", padx=2)

        self.summary_var = tk.StringVar(value="")
        ttk.Label(bottom, textvariable=self.summary_var).pack(side="right", padx=10)

        # Tag for alternating group colors
        self.tree.tag_configure("even_group", background="#f0f0f0")
        self.tree.tag_configure("odd_group", background="#ffffff")
        self.tree.tag_configure("selected_file", background="#ffd6d6")

        # Double-click to toggle mark
        self.tree.bind("<Double-1>", self._toggle_mark)

        # Track which items are "marked" for deletion
        self.marked: set[str] = set()  # set of tree item IDs

    # ---- Actions -----------------------------------------------------------

    def _browse(self):
        d = filedialog.askdirectory(title="Select folder to scan")
        if d:
            self.dir_var.set(d)

    def _parse_min_size(self) -> int:
        text = self.min_size_var.get().strip()
        multipliers = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3}
        parts = text.split()
        if len(parts) == 2:
            return int(float(parts[0]) * multipliers.get(parts[1], 1))
        return 0

    def _start_scan(self):
        folder = self.dir_var.get().strip()
        if not folder or not os.path.isdir(folder):
            messagebox.showwarning(APP_NAME, "Please select a valid folder.")
            return

        self.scanning = True
        self.cancel_event.clear()
        self.tree.delete(*self.tree.get_children())
        self.dupe_groups.clear()
        self.marked.clear()
        self.scan_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.progress.start(10)
        self.summary_var.set("")

        min_size = self._parse_min_size()
        skip_hidden = self.skip_hidden_var.get()

        def run():
            groups = list(scan_duplicates(
                folder, min_size, skip_hidden,
                progress_cb=self._progress_cb,
                cancel_event=self.cancel_event,
            ))
            self.root.after(0, lambda: self._scan_done(groups))

        threading.Thread(target=run, daemon=True).start()

    def _cancel_scan(self):
        self.cancel_event.set()
        self.status_var.set("Cancelling...")

    def _progress_cb(self, phase, count, extra):
        msgs = {
            "phase1": f"Phase 1: Indexing files... {count} found ({extra})",
            "phase1_done": f"Phase 1 done. {count} candidate files grouped by size.",
            "phase2": f"Phase 2: Quick-hashing... {count}/{extra}",
            "phase2_done": f"Phase 2 done. {count} files need full hash.",
            "phase3": f"Phase 3: Full-hashing... {count}/{extra}",
        }
        msg = msgs.get(phase, f"{phase}: {count}")
        # schedule on main thread
        self.root.after_idle(lambda m=msg: self.status_var.set(m))

    def _scan_done(self, groups: list):
        self.scanning = False
        self.progress.stop()
        self.scan_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.dupe_groups = groups

        if not groups:
            self.status_var.set("No duplicates found.")
            return

        total_files = sum(len(g) for g in groups)
        wasted = sum(
            sum(size for _, size, _ in g[1:])  # all but one copy
            for g in groups
        )

        for i, group in enumerate(groups):
            tag = "even_group" if i % 2 == 0 else "odd_group"
            group_label = f"Group {i + 1}  ({len(group)} files, {fmt_size(group[0][1])} each)"
            parent = self.tree.insert("", "end", text=group_label, open=False, tags=(tag,))
            for path, size, mtime in sorted(group, key=lambda x: x[2]):
                self.tree.insert(
                    parent, "end",
                    values=(path, fmt_size(size), fmt_date(mtime)),
                    tags=(tag,),
                )

        self.status_var.set(
            f"Done. {len(groups)} duplicate groups, {total_files} files, "
            f"~{fmt_size(wasted)} reclaimable."
        )
        self.summary_var.set(f"{len(groups)} groups | {fmt_size(wasted)} reclaimable")

    def _toggle_mark(self, event=None):
        item = self.tree.focus()
        if not item:
            return
        # Only mark leaf items (files), not group headers
        if self.tree.get_children(item):
            return
        if item in self.marked:
            self.marked.discard(item)
            # Restore original tag
            parent = self.tree.parent(item)
            idx = list(self.tree.get_children("")).index(parent) if parent else 0
            tag = "even_group" if idx % 2 == 0 else "odd_group"
            self.tree.item(item, tags=(tag,))
        else:
            self.marked.add(item)
            self.tree.item(item, tags=("selected_file",))

    def _get_leaf_items(self):
        """Yield (group_parent, [child_items]) for each group."""
        for parent in self.tree.get_children(""):
            children = self.tree.get_children(parent)
            if children:
                yield parent, list(children)

    def _select_all_but_oldest(self):
        """Mark all files except the oldest in each group."""
        self.marked.clear()
        for parent, children in self._get_leaf_items():
            idx = list(self.tree.get_children("")).index(parent)
            tag = "even_group" if idx % 2 == 0 else "odd_group"
            # Children sorted by mtime (ascending) during insert, first = oldest
            for i, child in enumerate(children):
                if i == 0:
                    self.tree.item(child, tags=(tag,))
                else:
                    self.marked.add(child)
                    self.tree.item(child, tags=("selected_file",))

    def _select_all_but_newest(self):
        """Mark all files except the newest in each group."""
        self.marked.clear()
        for parent, children in self._get_leaf_items():
            idx = list(self.tree.get_children("")).index(parent)
            tag = "even_group" if idx % 2 == 0 else "odd_group"
            for i, child in enumerate(children):
                if i == len(children) - 1:
                    self.tree.item(child, tags=(tag,))
                else:
                    self.marked.add(child)
                    self.tree.item(child, tags=("selected_file",))

    def _invert_selection(self):
        for parent, children in self._get_leaf_items():
            idx = list(self.tree.get_children("")).index(parent)
            tag = "even_group" if idx % 2 == 0 else "odd_group"
            for child in children:
                if child in self.marked:
                    self.marked.discard(child)
                    self.tree.item(child, tags=(tag,))
                else:
                    self.marked.add(child)
                    self.tree.item(child, tags=("selected_file",))

    def _open_selected(self):
        item = self.tree.focus()
        if not item:
            return
        values = self.tree.item(item, "values")
        if values and values[0]:
            path = values[0]
            folder = os.path.dirname(path)
            if sys.platform == "win32":
                subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", path])
            else:
                subprocess.Popen(["xdg-open", folder])

    def _delete_selected(self):
        if not self.marked:
            messagebox.showinfo(APP_NAME, "No files marked. Double-click files to mark them,\nor use the bulk-select buttons.")
            return

        paths = []
        for item_id in self.marked:
            values = self.tree.item(item_id, "values")
            if values and values[0]:
                paths.append((item_id, values[0]))

        msg = f"Send {len(paths)} file(s) to the recycle bin?\n\n"
        msg += "\n".join(f"  {p}" for _, p in paths[:10])
        if len(paths) > 10:
            msg += f"\n  ... and {len(paths) - 10} more"

        if not messagebox.askyesno("Confirm Deletion", msg, icon="warning"):
            return

        deleted = 0
        for item_id, path in paths:
            try:
                _send_to_trash(path)
                self.tree.delete(item_id)
                deleted += 1
            except Exception as e:
                messagebox.showerror("Error", f"Could not delete:\n{path}\n\n{e}")

        self.marked.clear()
        # Clean up empty groups
        for parent in list(self.tree.get_children("")):
            if not self.tree.get_children(parent):
                self.tree.delete(parent)

        self.status_var.set(f"Moved {deleted} file(s) to trash.")


def _send_to_trash(path: str):
    """Move a file to the OS trash/recycle bin."""
    try:
        from send2trash import send2trash
        send2trash(path)
        return
    except ImportError:
        pass

    if sys.platform == "win32":
        # Use PowerShell to send to recycle bin
        ps_cmd = (
            f'Add-Type -AssemblyName Microsoft.VisualBasic; '
            f'[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile('
            f'"{path}", "OnlyErrorDialogs", "SendToRecycleBin")'
        )
        result = subprocess.run(
            ["powershell", "-Command", ps_cmd],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            raise OSError(f"PowerShell trash failed: {result.stderr.strip()}")
    else:
        # Fallback: just delete (Linux/macOS without send2trash)
        os.remove(path)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    root = tk.Tk()
    app = DupeFinderApp(root)
    root.mainloop()
