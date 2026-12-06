#!/usr/bin/env python3
"""Fail closed unless the V5A package contains a valid ESP32 app and flash layout."""
from pathlib import Path
import hashlib
import sys
import zipfile

DIST = Path("upstream/dist")
PREFIX = "geeknest-v5a"
APP = DIST / f"{PREFIX}-firmware.bin"
FULL = DIST / f"{PREFIX}-full.bin"
INSTALL = DIST / f"{PREFIX}-install.zip"
INFO = DIST / f"{PREFIX}-build-info.json"
SUMS = DIST / f"{PREFIX}-sha256sums.txt"
FLASH_BYTES = 4 * 1024 * 1024

required = (APP, FULL, INSTALL, INFO, SUMS)
for path in required:
    if not path.is_file() or path.stat().st_size == 0:
        sys.exit(f"ERROR: missing or empty release file: {path}")

app = APP.read_bytes()
full = FULL.read_bytes()
if app[0] != 0xE9:
    sys.exit("ERROR: application image does not have the ESP image magic 0xE9")
if len(full) != FLASH_BYTES:
    sys.exit(f"ERROR: full image must be exactly {FLASH_BYTES} bytes, got {len(full)}")

with zipfile.ZipFile(INSTALL) as archive:
    expected = {
        f"{PREFIX}-bootloader.bin": 0x1000,
        f"{PREFIX}-partitions.bin": 0x8000,
        f"{PREFIX}-firmware.bin": 0x10000,
    }
    if f"{PREFIX}-boot_app0.bin" in archive.namelist():
        sys.exit("ERROR: obsolete boot_app0 payload must not be present in V5A package")
    for name, offset in expected.items():
        try:
            payload = archive.read(name)
        except KeyError:
            sys.exit(f"ERROR: installation ZIP is missing {name}")
        if full[offset:offset + len(payload)] != payload:
            sys.exit(f"ERROR: full image does not contain {name} at 0x{offset:X}")
    if archive.read(f"{PREFIX}-firmware.bin") != app:
        sys.exit("ERROR: standalone app BIN differs from installation ZIP app BIN")
    if archive.read(f"{PREFIX}-full.bin") != full:
        sys.exit("ERROR: full BIN differs from installation ZIP full BIN")
    required_installer = ("INSTALLA_V5A.bat", "install_v5a.py", "installer_gui.py", "LEGGIMI_INSTALLAZIONE.txt", f"{PREFIX}-sha256sums.txt")
    for name in required_installer:
        if name not in archive.namelist():
            sys.exit(f"ERROR: installation ZIP is missing Windows installer component {name}")
    flashing = archive.read("FLASHING.txt").decode("utf-8")
    if "boot_app0" in flashing or "0xe000" in flashing.lower() or "all four files" in flashing:
        sys.exit("ERROR: FLASHING.txt still contains obsolete OTA/0xE000 instructions")
    if "all three files" not in flashing:
        sys.exit("ERROR: FLASHING.txt does not describe the three-file V5A layout")
    lines = flashing.splitlines()
    heading = next((i for i, line in enumerate(lines) if line.strip().startswith("Multi-file installation")), None)
    if heading is None:
        sys.exit("ERROR: FLASHING.txt is missing the multi-file installation section")
    command_lines = []
    for line in lines[heading + 1:]:
        if not line.strip():
            if command_lines:
                break
            continue
        command_lines.append(line.strip())
    multi_command = " ".join(command_lines).lower()
    if ("python -m esptool" not in multi_command or "write_flash" not in multi_command
            or not all(offset in multi_command for offset in ("0x1000", "0x8000", "0x10000"))
            or "0xe000" in multi_command or "boot_app0" in multi_command):
        sys.exit("ERROR: FLASHING.txt multi-file command does not match the V5A flash offsets")
    installer_source = archive.read("install_v5a.py").decode("utf-8")
    compile(installer_source, "install_v5a.py", "exec")
    compile(archive.read("installer_gui.py").decode("utf-8"), "installer_gui.py", "exec")
    for line in archive.read(f"{PREFIX}-sha256sums.txt").decode("utf-8").splitlines():
        digest, filename = line.split(maxsplit=1)
        payload = archive.read(filename.strip())
        if hashlib.sha256(payload).hexdigest() != digest:
            sys.exit(f"ERROR: internal SHA-256 mismatch for {filename.strip()}")

# Verify published checksums for the four user-facing payloads.
for line in SUMS.read_text().splitlines():
    digest, filename = line.split(maxsplit=1)
    target = DIST / filename.strip()
    if not target.is_file():
        sys.exit(f"ERROR: checksum references missing file {filename}")
    actual = hashlib.sha256(target.read_bytes()).hexdigest()
    if actual != digest:
        sys.exit(f"ERROR: SHA-256 mismatch for {filename}")

print(f"V5A package validated: app={len(app)} bytes, full={len(full)} bytes, flash layout and SHA-256 OK.")
print("NOTE: binary/package integrity is verified; physical operation on a V5A radio is not.")
