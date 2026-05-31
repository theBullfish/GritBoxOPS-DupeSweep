"""
Audit-only duplicate scanner for GritBoxOPS DupeSweep.

This runner imports the scanner from dupefinder.py and writes reports only.
It has no delete, recycle-bin, or move operation.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from dupefinder import PARTIAL_HASH_SIZE, SKIP_DIRS, _hash_file, _is_junction, fmt_size


def parse_size(value: str) -> int:
    text = value.strip().upper()
    units = {
        "B": 1,
        "KB": 1024,
        "MB": 1024**2,
        "GB": 1024**3,
        "TB": 1024**4,
    }
    parts = text.split()
    if len(parts) == 1:
        return int(parts[0])
    if len(parts) == 2 and parts[1] in units:
        return int(float(parts[0]) * units[parts[1]])
    raise argparse.ArgumentTypeError(f"invalid size: {value!r}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit-only duplicate scan. Writes CSV/JSON reports and never deletes files."
    )
    parser.add_argument("roots", nargs="+", help="Folder(s) to scan as one combined duplicate pool")
    parser.add_argument(
        "--min-size",
        default="1 MB",
        type=parse_size,
        help="Minimum file size to include. Examples: '1 MB', '500 KB'. Default: 1 MB",
    )
    parser.add_argument(
        "--include-hidden",
        action="store_true",
        help="Include hidden/system-ish folders that DupeSweep normally skips.",
    )
    parser.add_argument(
        "--out-dir",
        default=".",
        help="Directory where reports should be written. Default: current directory.",
    )
    args = parser.parse_args()

    roots = [Path(value).expanduser().resolve() for value in args.roots]
    for root in roots:
        if not root.exists() or not root.is_dir():
            raise SystemExit(f"scan root does not exist or is not a directory: {root}")

    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = "_".join(root.name or root.anchor.replace("\\", "").replace(":", "") or "root" for root in roots)
    csv_path = out_dir / f"dupesweep_audit_{safe_name}_{stamp}.csv"
    json_path = out_dir / f"dupesweep_audit_{safe_name}_{stamp}.json"

    # One global candidate pool across all roots, so C:\foo and E:\foo can match.
    size_map: dict[int, list[str]] = defaultdict(list)
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            base = os.path.basename(dirpath)
            if not args.include_hidden and base.startswith("."):
                dirnames.clear()
                continue
            dirnames[:] = [
                d for d in dirnames
                if d not in SKIP_DIRS and not (not args.include_hidden and d.startswith("."))
            ]
            dirnames[:] = [
                d for d in dirnames
                if not os.path.islink(os.path.join(dirpath, d))
                and not _is_junction(os.path.join(dirpath, d))
            ]
            for filename in filenames:
                path = os.path.join(dirpath, filename)
                try:
                    stat = os.stat(path)
                except (PermissionError, OSError):
                    continue
                if stat.st_size >= args.min_size:
                    size_map[stat.st_size].append(path)

    candidates = {size: paths for size, paths in size_map.items() if len(paths) > 1}

    partial_map: dict[tuple[int, str], list[str]] = defaultdict(list)
    for size, paths in candidates.items():
        for path in paths:
            digest = _hash_file(path, PARTIAL_HASH_SIZE)
            if digest:
                partial_map[(size, digest)].append(path)

    partial_candidates = {key: paths for key, paths in partial_map.items() if len(paths) > 1}

    full_map: dict[tuple[int, str], list[str]] = defaultdict(list)
    for (size, _partial), paths in partial_candidates.items():
        for path in paths:
            digest = _hash_file(path, 0)
            if digest:
                full_map[(size, digest)].append(path)

    groups = []
    for paths in full_map.values():
        if len(paths) <= 1:
            continue
        group = []
        for path in paths:
            try:
                stat = os.stat(path)
            except OSError:
                continue
            group.append((path, stat.st_size, stat.st_mtime))
        if len(group) > 1:
            groups.append(group)

    rows = []
    for group_index, group in enumerate(groups, start=1):
        sorted_group = sorted(group, key=lambda item: item[2])
        keep_candidate = sorted_group[0][0]
        for copy_index, (path, size, mtime) in enumerate(sorted_group, start=1):
            rows.append(
                {
                    "group": group_index,
                    "copy_index": copy_index,
                    "path": path,
                    "size_bytes": size,
                    "size_human": fmt_size(size),
                    "modified": datetime.fromtimestamp(mtime).isoformat(timespec="seconds"),
                    "oldest_copy_candidate": path == keep_candidate,
                }
            )

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "group",
                "copy_index",
                "path",
                "size_bytes",
                "size_human",
                "modified",
                "oldest_copy_candidate",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    payload = {
        "mode": "audit-only",
        "roots": [str(root) for root in roots],
        "min_size_bytes": args.min_size,
        "include_hidden": args.include_hidden,
        "group_count": len(groups),
        "file_count": len(rows),
        "potential_reclaimable_bytes": sum(
            sum(item[1] for item in sorted(group, key=lambda row: row[2])[1:])
            for group in groups
        ),
        "reports": {
            "csv": str(csv_path),
            "json": str(json_path),
        },
        "groups": rows,
    }
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print(f"Audit-only scan complete: {len(groups)} duplicate group(s), {len(rows)} file(s).")
    print(f"CSV:  {csv_path}")
    print(f"JSON: {json_path}")
    print(f"Potential reclaimable: {fmt_size(payload['potential_reclaimable_bytes'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
