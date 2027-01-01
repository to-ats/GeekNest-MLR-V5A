#!/usr/bin/env python3
"""Patch the Windows installer to initialize the ESP32 OTA metadata sector."""
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "installer-project" / "installer-src"

def replace_once(path: Path, old: str, new: str) -> None:
    data = path.read_text(encoding="utf-8")
    count = data.count(old)
    if count != 1:
        raise SystemExit(
            f"Patch rifiutata: {path.name}: attesa una corrispondenza, trovate {count}: {old[:100]!r}"
        )
    path.write_text(data.replace(old, new), encoding="utf-8", newline="")

gui = root / "installer_gui.py"
builder = root / "build_windows.py"
tests = root / "test_payloads.py"

replace_once(
    gui,
    '    "geeknest-v5a-partitions.bin",\n',
    '    "geeknest-v5a-partitions.bin",\n    "geeknest-v5a-boot_app0.bin",\n',
)
replace_once(
    gui,
    '''PAYLOADS = [
    ("0x10000", "geeknest-v5a-firmware.bin"),  # app0
    ("0x150000", "geeknest-v5a-firmware.bin"), # app1
    ("0x8000", "geeknest-v5a-partitions.bin"), # switch layout last
]''',
    '''PAYLOADS = [
    ("0xE000", "geeknest-v5a-boot_app0.bin"),  # initialize OTA metadata
    ("0x10000", "geeknest-v5a-firmware.bin"),  # app0
    ("0x150000", "geeknest-v5a-firmware.bin"), # app1
    ("0x8000", "geeknest-v5a-partitions.bin"), # switch layout last
]''',
)
replace_once(
    gui,
    '''                else:
                    label = "tabella partizioni"''',
    '''                elif filename == "geeknest-v5a-boot_app0.bin":
                    label = "inizializzazione otadata"
                else:
                    label = "tabella partizioni"''',
)
replace_once(
    gui,
    '''    if ("0x10000", "geeknest-v5a-firmware.bin") not in PAYLOADS or ("0x150000", "geeknest-v5a-firmware.bin") not in PAYLOADS:
        raise SystemExit("SELF-TEST FAILED: installer does not program both OTA slots.")''',
    '''    if ("0xE000", "geeknest-v5a-boot_app0.bin") not in PAYLOADS:
        raise SystemExit("SELF-TEST FAILED: installer does not initialize OTA metadata at 0xE000.")
    if ("0x10000", "geeknest-v5a-firmware.bin") not in PAYLOADS or ("0x150000", "geeknest-v5a-firmware.bin") not in PAYLOADS:
        raise SystemExit("SELF-TEST FAILED: installer does not program both OTA slots.")''',
)

replace_once(
    builder,
    '''    "geeknest-v5a-partitions.bin",
    "geeknest-v5a-partitions-legacy.bin",''',
    '''    "geeknest-v5a-partitions.bin",
    "geeknest-v5a-partitions-legacy.bin",
    "geeknest-v5a-boot_app0.bin",''',
)
replace_once(
    builder,
    '''    if '("0x150000", "geeknest-v5a-firmware.bin")' not in gui:
        raise SystemExit("Installer GUI non programma lo slot OTA app1.")''',
    '''    if '("0xE000", "geeknest-v5a-boot_app0.bin")' not in gui:
        raise SystemExit("Installer GUI non inizializza otadata a 0xE000.")
    if '("0x150000", "geeknest-v5a-firmware.bin")' not in gui:
        raise SystemExit("Installer GUI non programma lo slot OTA app1.")''',
)

replace_once(
    tests,
    '''assert (ROOT/"geeknest-v5a-firmware.bin").read_bytes()==(ROOT/"geeknest-v5a-full.bin").read_bytes()[0x10000:0x10000+(ROOT/"geeknest-v5a-firmware.bin").stat().st_size]
print("OK: checksum, 4 MiB image, ESP32 signature and old/new partition migration layout.")''',
    '''assert (ROOT/"geeknest-v5a-firmware.bin").read_bytes()==(ROOT/"geeknest-v5a-full.bin").read_bytes()[0x10000:0x10000+(ROOT/"geeknest-v5a-firmware.bin").stat().st_size]
boot_app0=(ROOT/"geeknest-v5a-boot_app0.bin").read_bytes()
full=(ROOT/"geeknest-v5a-full.bin").read_bytes()
assert len(boot_app0)==0x2000
assert boot_app0==full[0xE000:0x10000]
print("OK: checksum, 4 MiB image, ESP32 signature, OTA metadata and partition migration layout.")''',
)


# Safety correction: keep the original GeekNest V5A flash layout intact.
# The known-good backup uses a factory partition at 0x10000 and SPIFFS at
# 0x310000. Do not migrate to OTA partitions during an installer update.
replace_once(
    gui,
    '''PAYLOADS = [
    ("0xE000", "geeknest-v5a-boot_app0.bin"),  # initialize OTA metadata
    ("0x10000", "geeknest-v5a-firmware.bin"),  # app0
    ("0x150000", "geeknest-v5a-firmware.bin"), # app1
    ("0x8000", "geeknest-v5a-partitions.bin"), # switch layout last
]''',
    '''PAYLOADS = [
    ("0x10000", "geeknest-v5a-firmware.bin"),  # preserve original factory layout
]''',
)
replace_once(
    gui,
    '''    if ("0xE000", "geeknest-v5a-boot_app0.bin") not in PAYLOADS:
        raise SystemExit("SELF-TEST FAILED: installer does not initialize OTA metadata at 0xE000.")
    if ("0x10000", "geeknest-v5a-firmware.bin") not in PAYLOADS or ("0x150000", "geeknest-v5a-firmware.bin") not in PAYLOADS:
        raise SystemExit("SELF-TEST FAILED: installer does not program both OTA slots.")''',
    '''    if PAYLOADS != [("0x10000", "geeknest-v5a-firmware.bin")]:
        raise SystemExit("SELF-TEST FAILED: installer must write only the application at 0x10000.")''',
)
replace_once(
    gui,
    '''            "La procedura aggiorna il programma a 0x10000 e migra la tabella partizioni a 0x8000.\\n"
            "La migrazione è consentita solo dalla vecchia tabella GeekNest V5A originale o se è già presente quella nuova.\\n"
            "Il bootloader non viene modificato. La nuova tabella cambia la disposizione delle partizioni e può rendere\\n"
            "inaccessibili i dati della vecchia SPIFFS: conserva il backup completo per il ripristino.\\n\\n"''',
    '''            "La procedura aggiorna solo il firmware applicativo a 0x10000.\\n"
            "La tabella partizioni, il bootloader e la memoria SPIFFS non vengono modificati.\\n"
            "Il backup completo viene conservato per il ripristino.\\n\\n"''',
)
replace_once(
    gui,
    '''            self.emit("status", "Encoder rilasciato. Scrittura firmware e nuova tabella partizioni: non premere tasti e non scollegare la radio…")''',
    '''            self.emit("status", "Encoder rilasciato. Scrittura del solo firmware applicativo: non premere tasti e non scollegare la radio…")''',
)
replace_once(
    builder,
    '''    if '("0xE000", "geeknest-v5a-boot_app0.bin")' not in gui:
        raise SystemExit("Installer GUI non inizializza otadata a 0xE000.")
    if '("0x150000", "geeknest-v5a-firmware.bin")' not in gui:
        raise SystemExit("Installer GUI non programma lo slot OTA app1.")''',
    '''    if 'PAYLOADS = [\\n    ("0x10000", "geeknest-v5a-firmware.bin")' not in gui:
        raise SystemExit("Installer GUI non usa la scrittura applicativa singola a 0x10000.")
    if '("0x8000", "geeknest-v5a-partitions.bin")' in gui or '("0x150000", "geeknest-v5a-firmware.bin")' in gui:
        raise SystemExit("Installer GUI tenta una migrazione partizioni o una scrittura OTA non autorizzata.")''',
)

print("OK: installer writes only the app at 0x10000 and preserves the original V5A partition table.")
