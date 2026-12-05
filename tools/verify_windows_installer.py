#!/usr/bin/env python3
"""Verify the final self-contained Windows installer package."""
from pathlib import Path
import argparse
import hashlib
import zipfile

PREFIX = "geeknest-v5a"
REQUIRED = {
    f"{PREFIX}-bootloader.bin",
    f"{PREFIX}-partitions.bin",
    f"{PREFIX}-boot_app0.bin",
    f"{PREFIX}-firmware.bin",
    f"{PREFIX}-full.bin",
    "INSTALLA_V5A.exe",
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dist", type=Path, required=True)
    args = parser.parse_args()
    dist = args.dist
    install_zip = dist / f"{PREFIX}-install.zip"
    outer_sums = dist / f"{PREFIX}-sha256sums.txt"
    if not install_zip.is_file():
        raise SystemExit("Final installation ZIP missing.")
    with zipfile.ZipFile(install_zip) as archive:
        names = set(archive.namelist())
        missing = REQUIRED - names
        if missing:
            raise SystemExit("Installation ZIP missing: " + ", ".join(sorted(missing)))
        exe = archive.read("INSTALLA_V5A.exe")
        if len(exe) < 1_000_000 or exe[:2] != b"MZ":
            raise SystemExit("Windows installer is not a valid PE executable.")
        lines = archive.read(f"{PREFIX}-sha256sums.txt").decode("ascii").splitlines()
        actual_names = set()
        for line in lines:
            parts = line.split()
            if len(parts) != 2:
                raise SystemExit("Invalid internal checksum manifest.")
            expected, name = parts
            name = name.lstrip("*")
            if name in actual_names or name not in REQUIRED:
                raise SystemExit(f"Unexpected or duplicate checksum entry: {name}")
            actual_names.add(name)
            if sha(archive.read(name)) != expected:
                raise SystemExit(f"Internal SHA-256 mismatch: {name}")
        if actual_names != REQUIRED:
            raise SystemExit("Internal checksum manifest is incomplete.")
        compile(archive.read("installer_gui.py").decode("utf-8"), "installer_gui.py", "exec")
    if not outer_sums.is_file():
        raise SystemExit("Outer checksum manifest missing.")
    found_install = False
    for line in outer_sums.read_text(encoding="ascii").splitlines():
        parts = line.split()
        if len(parts) != 2:
            raise SystemExit("Invalid outer checksum manifest.")
        expected, name = parts
        target = dist / name.lstrip("*")
        if not target.is_file() or sha(target.read_bytes()) != expected:
            raise SystemExit(f"Outer SHA-256 mismatch: {name}")
        if name == install_zip.name:
            found_install = True
    if not found_install:
        raise SystemExit("Outer checksum manifest does not cover the installation ZIP.")
    print("Windows installer OK: EXE, payloads, internal and external SHA-256 verified.")


if __name__ == "__main__":
    main()
