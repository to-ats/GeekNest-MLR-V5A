#!/usr/bin/env python3
"""Verify the standalone Windows EXE and self-contained installation ZIP."""
from pathlib import Path
import argparse
import hashlib
import zipfile

PREFIX = "geeknest-v5a"
PAYLOADS = {
    f"{PREFIX}-bootloader.bin",
    f"{PREFIX}-partitions.bin",
    f"{PREFIX}-boot_app0.bin",
    f"{PREFIX}-firmware.bin",
    f"{PREFIX}-full.bin",
}
REQUIRED_ZIP = PAYLOADS | {"INSTALLA_V5A.exe"}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dist", type=Path, required=True)
    args = parser.parse_args()
    dist = args.dist
    install_zip = dist / f"{PREFIX}-install.zip"
    standalone = dist / "INSTALLA_V5A.exe"
    outer_sums = dist / f"{PREFIX}-sha256sums.txt"
    if not install_zip.is_file() or not standalone.is_file():
        raise SystemExit("Final installation ZIP or standalone EXE missing.")
    exe_data = standalone.read_bytes()
    if len(exe_data) < 1_000_000 or exe_data[:2] != b"MZ":
        raise SystemExit("Standalone installer is not a valid Windows PE executable.")

    with zipfile.ZipFile(install_zip) as archive:
        names = set(archive.namelist())
        missing = REQUIRED_ZIP - names
        if missing:
            raise SystemExit("Installation ZIP missing: " + ", ".join(sorted(missing)))
        if archive.read("INSTALLA_V5A.exe") != exe_data:
            raise SystemExit("Standalone EXE differs from the EXE inside the ZIP.")
        lines = archive.read(f"{PREFIX}-sha256sums.txt").decode("ascii").splitlines()
        actual_names = set()
        for line in lines:
            parts = line.split()
            if len(parts) != 2:
                raise SystemExit("Invalid internal checksum manifest.")
            expected, name = parts
            name = name.lstrip("*")
            if name in actual_names or name not in PAYLOADS:
                raise SystemExit(f"Unexpected or duplicate checksum entry: {name}")
            actual_names.add(name)
            if sha(archive.read(name)) != expected:
                raise SystemExit(f"Internal SHA-256 mismatch: {name}")
        if actual_names != PAYLOADS:
            raise SystemExit("Internal checksum manifest is incomplete.")
        compile(archive.read("installer_gui.py").decode("utf-8"), "installer_gui.py", "exec")

    if not outer_sums.is_file():
        raise SystemExit("Outer checksum manifest missing.")
    found = set()
    for line in outer_sums.read_text(encoding="ascii").splitlines():
        parts = line.split()
        if len(parts) != 2:
            raise SystemExit("Invalid outer checksum manifest.")
        expected, name = parts
        target = dist / name.lstrip("*")
        if not target.is_file() or sha(target.read_bytes()) != expected:
            raise SystemExit(f"Outer SHA-256 mismatch: {name}")
        found.add(name.lstrip("*"))
    if not {install_zip.name, standalone.name}.issubset(found):
        raise SystemExit("Outer checksum manifest does not cover the ZIP and standalone EXE.")
    print("Windows installer OK: standalone EXE, ZIP payloads, and all SHA-256 verified.")


if __name__ == "__main__":
    main()
