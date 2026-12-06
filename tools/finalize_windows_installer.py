#!/usr/bin/env python3
"""Insert the portable Windows GUI executable and create a one-ZIP user package."""
from pathlib import Path
import hashlib
import zipfile

DIST = Path("dist")
INSTALL = DIST / "geeknest-v5a-install.zip"
EXE = DIST / "GeekNestV5AInstaller.exe"
SUMS = DIST / "geeknest-v5a-sha256sums.txt"
FINAL = DIST / "GeekNest-V5A-Windows-Installer.zip"
MANIFEST = "geeknest-v5a-sha256sums.txt"

if not INSTALL.is_file() or not EXE.is_file() or not SUMS.is_file():
    raise SystemExit("Missing install ZIP, portable EXE, or checksum manifest.")

tmp = DIST / "install-repacked.zip"
payload_data = {}
with zipfile.ZipFile(INSTALL, "r") as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as dst:
    for item in src.infolist():
        if item.filename in (MANIFEST, "GeekNestV5AInstaller.exe"):
            continue
        data = src.read(item.filename)
        dst.writestr(item, data)
        payload_data[item.filename] = data
    payload_data["GeekNestV5AInstaller.exe"] = EXE.read_bytes()
    dst.write(EXE, "GeekNestV5AInstaller.exe")
    names = [
        "geeknest-v5a-bootloader.bin",
        "geeknest-v5a-partitions.bin",
        "geeknest-v5a-boot_app0.bin",
        "geeknest-v5a-firmware.bin",
        "geeknest-v5a-full.bin",
        "GeekNestV5AInstaller.exe",
    ]
    lines = []
    for name in names:
        if name not in payload_data:
            raise SystemExit(f"Missing payload in installer ZIP: {name}")
        lines.append(f"{hashlib.sha256(payload_data[name]).hexdigest()}  {name}")
    dst.writestr(MANIFEST, "\n".join(lines) + "\n")
tmp.replace(INSTALL)

outer = []
for line in SUMS.read_text(encoding="utf-8").splitlines():
    parts = line.split(maxsplit=1)
    if len(parts) == 2 and parts[1].strip() != "geeknest-v5a-install.zip":
        outer.append(line)
outer.append(f"{hashlib.sha256(INSTALL.read_bytes()).hexdigest()}  geeknest-v5a-install.zip")
SUMS.write_text("\n".join(outer) + "\n", encoding="utf-8")

with zipfile.ZipFile(FINAL, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
    with zipfile.ZipFile(INSTALL, "r") as src:
        for item in src.infolist():
            bundle.writestr(item, src.read(item.filename))
    for name in ("geeknest-v5a-build-info.json", "geeknest-v5a-sha256sums.txt"):
        path = DIST / name
        if path.is_file():
            bundle.write(path, name)

# Re-open and verify every manifest entry plus the external install ZIP digest.
with zipfile.ZipFile(FINAL, "r") as bundle:
    manifest = bundle.read(MANIFEST).decode("utf-8")
    for line in manifest.splitlines():
        digest, name = line.split(maxsplit=1)
        if hashlib.sha256(bundle.read(name.strip())).hexdigest() != digest:
            raise SystemExit(f"SHA-256 mismatch inside final package: {name}")
if hashlib.sha256(INSTALL.read_bytes()).hexdigest() not in SUMS.read_text(encoding="utf-8"):
    raise SystemExit("Outer SHA-256 for install ZIP is missing.")
print(f"Portable installer package created and verified: {FINAL} ({FINAL.stat().st_size} bytes)")
