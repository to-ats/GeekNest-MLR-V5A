#!/usr/bin/env python3
"""Repair the V5A installer OTA migration: initialize otadata at 0xE000."""
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "installer-project" / "installer-src"
gui = root / "installer_gui.py"
builder = root / "build_windows.py"
tests = root / "test_payloads.py"
readme = root / "LEGGIMI-TO-ATS-mi-mino.txt"

def replace_once(path: Path, old: str, new: str):
    data = path.read_text(encoding="utf-8")
    count = data.count(old)
    if count != 1:
        raise SystemExit(f"Patch rifiutata: {path.name}, occorrenze attese 1, trovate {count}: {old[:90]!r}")
    path.write_text(data.replace(old, new), encoding="utf-8", newline="")

replace_once(gui,
'''    "geeknest-v5a-partitions-legacy.bin",
    "geeknest-v5a-firmware.bin",''',
'''    "geeknest-v5a-partitions-legacy.bin",
    "geeknest-v5a-boot_app0.bin",
    "geeknest-v5a-firmware.bin",''')
replace_once(gui,
'''PAYLOADS = [
    # Write both OTA slots before/while migrating the partition table.
    # This avoids booting the previous app1 when otadata selects that slot.
    ("0x10000", "geeknest-v5a-firmware.bin"),''',
'''PAYLOADS = [
    # Initialize the OTA data partition: blank otadata can leave both OTA slots unselected.
    ("0xE000", "geeknest-v5a-boot_app0.bin"),
    # Populate both OTA application slots before switching the partition table.
    ("0x10000", "geeknest-v5a-firmware.bin"),''')
replace_once(builder,
'''    "geeknest-v5a-partitions-legacy.bin",
    "geeknest-v5a-firmware.bin",''',
'''    "geeknest-v5a-partitions-legacy.bin",
    "geeknest-v5a-boot_app0.bin",
    "geeknest-v5a-firmware.bin",''')
replace_once(tests,
'''assert (ROOT/"geeknest-v5a-firmware.bin").read_bytes()[0]==0xE9''',
'''assert (ROOT/"geeknest-v5a-firmware.bin").read_bytes()[0]==0xE9
boot_app0=(ROOT/"geeknest-v5a-boot_app0.bin").read_bytes()
full_image=(ROOT/"geeknest-v5a-full.bin").read_bytes()
assert len(boot_app0)==0x2000
assert full_image[0xE000:0xE000+len(boot_app0)]==boot_app0''')
replace_once(tests,
'''assert '("0x150000", "geeknest-v5a-firmware.bin")' in installer
print("OK: diagnostic app present in both OTA slots; installer writes both slots.")''',
'''assert '("0x150000", "geeknest-v5a-firmware.bin")' in installer
assert '("0xE000", "geeknest-v5a-boot_app0.bin")' in installer
print("OK: OTA data initialized at 0xE000 and both OTA application slots populated.")''')
replace_once(readme,
'''Per questo motivo l'installer scrive prima l'applicazione a 0x10000 e poi
la nuova tabella a 0x8000, quindi rilegge e verifica entrambi i contenuti.''',
'''Per questo motivo l'installer inizializza prima otadata con boot_app0.bin a 0xE000,
scrive l'applicazione negli slot OTA a 0x10000 e 0x150000 e infine attiva
la nuova tabella a 0x8000. Ogni contenuto scritto viene riletto e verificato.''')

# Fail closed: verify the exact OTA initialization payload is embedded and matches
# the bytes in the complete 4 MiB image before building the executable.
boot = root / "geeknest-v5a-boot_app0.bin"
full = root / "geeknest-v5a-full.bin"
if not boot.is_file() or len(boot.read_bytes()) != 0x2000:
    raise SystemExit("boot_app0.bin mancante o di dimensione non valida.")
if full.read_bytes()[0xE000:0x10000] != boot.read_bytes():
    raise SystemExit("boot_app0.bin non corrisponde all'immagine completa all'offset 0xE000.")
print("OK: installer OTA migration patched; boot_app0 is present and validated at 0xE000.")
