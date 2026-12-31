#!/usr/bin/env python3
"""Inspect extracted installer source structure before applying a fail-closed patch."""
from pathlib import Path
root = Path(__file__).resolve().parents[1] / "installer-project" / "installer-src"
for name in ("installer_gui.py", "build_windows.py", "test_payloads.py"):
    p = root / name
    print(f"\\n===== {name} =====")
    lines = p.read_text(encoding="utf-8").splitlines()
    needles = ("PAYLOAD", "0x10000", "0x150000", "0xE000", "partitions", "Manifest SHA-256", "sha256sums")
    hits = [i for i, line in enumerate(lines) if any(n.lower() in line.lower() for n in needles)]
    shown = set()
    for i in hits:
        for j in range(max(0, i-4), min(len(lines), i+6)):
            if j not in shown:
                print(f"{j+1}: {lines[j]}")
                shown.add(j)
    if not hits:
        print("No matching flash/manifest markers found.")
raise SystemExit("SOURCE_INSPECTION_ONLY: no installer files modified.")
