#!/usr/bin/env python3
"""Add the guided Windows installer to the self-contained V5A install ZIP."""
from pathlib import Path
import hashlib
import zipfile

dist = Path("upstream/dist")
root = Path("tools/windows-installer")
archive_path = dist / "geeknest-v5a-install.zip"
members = {
    "INSTALLA_V5A.bat": root / "INSTALLA_V5A.bat",
    "install_v5a.py": root / "install_v5a.py",
    "LEGGIMI_INSTALLAZIONE.txt": root / "LEGGIMI.txt",
}
if not archive_path.is_file():
    raise SystemExit(f"Missing install archive: {archive_path}")
for name, path in members.items():
    if not path.is_file():
        raise SystemExit(f"Missing installer component: {path}")
with zipfile.ZipFile(archive_path, "a", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
    for name, path in members.items():
        archive.write(path, arcname=name)

sums_path = dist / "geeknest-v5a-sha256sums.txt"
if not sums_path.is_file():
    raise SystemExit(f"Missing checksums: {sums_path}")
lines = []
for line in sums_path.read_text(encoding="utf-8").splitlines():
    parts = line.split(maxsplit=1)
    if len(parts) == 2 and parts[1].strip() != "geeknest-v5a-install.zip":
        lines.append(line)
digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
lines.append(f"{digest}  geeknest-v5a-install.zip")
sums_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("Guided Windows installer added to install ZIP; SHA-256 refreshed.")
