#!/usr/bin/env python3
"""Package the standalone EXE beside and inside the self-contained firmware ZIP."""
from pathlib import Path
import argparse
import hashlib
import shutil
import tempfile
import zipfile

PREFIX = "geeknest-v5a"
PAYLOADS = (
    f"{PREFIX}-bootloader.bin",
    f"{PREFIX}-partitions.bin",
    f"{PREFIX}-boot_app0.bin",
    f"{PREFIX}-firmware.bin",
    f"{PREFIX}-full.bin",
)
MANIFEST = f"{PREFIX}-sha256sums.txt"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dist", type=Path, required=True)
    parser.add_argument("--exe", type=Path, required=True)
    args = parser.parse_args()
    dist = args.dist.resolve()
    exe = args.exe.resolve()
    install_zip = dist / f"{PREFIX}-install.zip"
    outer_sums = dist / f"{PREFIX}-sha256sums.txt"
    if not install_zip.is_file() or not exe.is_file() or exe.stat().st_size < 1_000_000:
        raise SystemExit("Missing firmware ZIP or unexpectedly small Windows EXE.")

    standalone = dist / "INSTALLA_V5A.exe"
    shutil.copy2(exe, standalone)

    # Keep temporary files on the same volume as dist: Windows cannot rename
    # a file atomically from the runner's system temp drive to the workspace.
    with tempfile.TemporaryDirectory(dir=dist, prefix=".installer-package-") as tmp:
        extracted = Path(tmp) / "install"
        extracted.mkdir()
        with zipfile.ZipFile(install_zip) as source:
            source.extractall(extracted)
        for name in PAYLOADS:
            if not (extracted / name).is_file():
                raise SystemExit(f"Install ZIP is missing {name}")
        shutil.copy2(standalone, extracted / "INSTALLA_V5A.exe")

        replacement = Path(tmp) / "install-new.zip"
        with zipfile.ZipFile(replacement, "w", allowZip64=True) as target:
            for path in sorted(extracted.rglob("*")):
                if path.is_file():
                    target.write(path, path.relative_to(extracted).as_posix(),
                                 compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        replacement.replace(install_zip)

    kept = []
    if outer_sums.is_file():
        for line in outer_sums.read_text(encoding="utf-8").splitlines():
            parts = line.split(maxsplit=1)
            if len(parts) == 2 and parts[1].strip() not in (install_zip.name, standalone.name):
                kept.append(line)
    kept.append(f"{digest(install_zip)}  {install_zip.name}")
    kept.append(f"{digest(standalone)}  {standalone.name}")
    outer_sums.write_text("\n".join(kept) + "\n", encoding="ascii")
    print(f"Standalone Windows app: {standalone.stat().st_size} bytes")
    print(f"Self-contained installer ZIP: {install_zip.stat().st_size} bytes")


if __name__ == "__main__":
    main()
