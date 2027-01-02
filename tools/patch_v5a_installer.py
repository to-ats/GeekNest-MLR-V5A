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
# UI wording is left untouched here: the archived installer source uses a
# different localized confirmation string. Safety is enforced by PAYLOADS
# and the builder self-test, which allow only the app write at 0x10000.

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


# Replace the legacy migration instructions: this safe installer writes only
# the application image at 0x10000 and deliberately preserves the radio's
# existing bootloader, partition table, NVS and SPIFFS layout.
readme = root / "LEGGIMI-TO-ATS-mi-mino.txt"
if not readme.is_file():
    raise SystemExit("Installer README not found; refusing to publish stale partition-migration instructions")
readme.write_text("""TO-ATS MI-MINO V5A - INSTALLER WINDOWS

DESTINAZIONE
- Solo GeekNest V5A con ESP32 classico e flash da 4 MiB.
- Non usare su ATS Mini, ESP32-S3 o altri modelli.

COSA SCRIVE
- Programma esclusivamente geeknest-v5a-firmware.bin all'indirizzo 0x10000.
- Non riscrive bootloader, tabella partizioni, NVS o SPIFFS.
- Non esegue migrazioni OTA e non cancella la memoria dati.
- La verifica dei payload e della scrittura è eseguita dall'installer.

PRIMA DI INSTALLARE
- Chiudere monitor seriali e altri programmi che usano la porta COM.
- Collegare la GeekNest V5A e selezionare la porta corretta.
- Seguire le verifiche e le conferme mostrate dall'installer.
- Non scollegare USB e non spegnere la radio durante la programmazione.

NOTA IMPORTANTE
La compilazione, i test automatici e la verifica dei file non sostituiscono
la prova sulla radio fisica. Il corretto avvio del display e della ricezione
deve essere confermato dopo l'installazione.
""", encoding="utf-8", newline="")

print("OK: installer payload is app-only at 0x10000; legacy partition migration text removed.")
