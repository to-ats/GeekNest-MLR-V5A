#!/usr/bin/env python3
"""Add the guided Windows installer and an internal payload checksum list."""
from pathlib import Path
import hashlib
import zipfile

dist = Path("upstream/dist")
root = Path("tools/windows-installer")
archive_path = dist / "geeknest-v5a-install.zip"
members = {
    # The standalone backup-first GUI is the only supported flashing path.
    "installer_gui.py": root / "installer_gui.py",
    "LEGGIMI_INSTALLAZIONE.txt": root / "LEGGIMI.txt",
}
payloads = (
    "geeknest-v5a-bootloader.bin",
    "geeknest-v5a-partitions.bin",
    "geeknest-v5a-firmware.bin",
    "geeknest-v5a-full.bin",
)
if not archive_path.is_file():
    raise SystemExit(f"Missing install archive: {archive_path}")
for name, path in members.items():
    if not path.is_file():
        raise SystemExit(f"Missing installer component: {path}")

with zipfile.ZipFile(archive_path, "a", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
    for name, path in members.items():
        archive.write(path, arcname=name)
    lines = []
    for name in payloads:
        try:
            data = archive.read(name)
        except KeyError:
            raise SystemExit(f"Missing firmware payload in install ZIP: {name}")
        lines.append(f"{hashlib.sha256(data).hexdigest()}  {name}")
    archive.writestr("geeknest-v5a-sha256sums.txt", "\n".join(lines) + "\n")
    archive.writestr(
        "FLASHING.txt",
        "INSTALLAZIONE SUPPORTATA: avviare INSTALLA_V5A.exe.\\n"
        "Il programma verifica il modello, esegue e verifica il backup completo da 4 MiB, "
        "controlla la compatibilita delle partizioni e scrive solo il firmware applicativo a 0x10000.\\n"
        "Non usare procedure manuali esptool e non scrivere bootloader, partizioni o full.bin.\\n"
    )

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
print("Guided installer and internal payload checksums added to install ZIP; outer SHA-256 refreshed.")

# Prepare the data embedded in the one-file Windows EXE.
app_data = dist / "windows-app-data"
app_data.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(archive_path) as archive:
    for name in (*payloads, "geeknest-v5a-sha256sums.txt"):
        (app_data / name).write_bytes(archive.read(name))
print("Standalone Windows app data prepared.")
