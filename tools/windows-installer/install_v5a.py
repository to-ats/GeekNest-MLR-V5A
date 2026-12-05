#!/usr/bin/env python3
"""Guided, backup-first installer for GeekNest V5A ESP32 (4 MiB)."""
from __future__ import annotations
import hashlib
import importlib.util
import re
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
FILES = [
    ("0x1000", "geeknest-v5a-bootloader.bin"),
    ("0x8000", "geeknest-v5a-partitions.bin"),
    ("0xE000", "geeknest-v5a-boot_app0.bin"),
    ("0x10000", "geeknest-v5a-firmware.bin"),
]
FLASH_SIZE = 0x400000

def stop(message: str, code: int = 1) -> None:
    print("\n" + message)
    raise SystemExit(code)

def run(args: list[str], check: bool = True) -> subprocess.CompletedProcess:
    print("\n> " + " ".join(str(x) for x in args))
    result = subprocess.run(args, capture_output=True, text=True, errors="replace")
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr)
    if check and result.returncode:
        stop(f"Comando non riuscito (codice {result.returncode}). Nessuna ulteriore scrittura verra' eseguita.")
    return result

def ensure_esptool() -> None:
    if importlib.util.find_spec("esptool") is None:
        print("Installo esptool 5.7.0 (serve una connessione Internet sul PC)...")
        run([sys.executable, "-m", "pip", "install", "--user", "esptool==5.7.0"])
    if importlib.util.find_spec("serial") is None:
        print("Installo pyserial...")
        run([sys.executable, "-m", "pip", "install", "--user", "pyserial"])
    if importlib.util.find_spec("esptool") is None or importlib.util.find_spec("serial") is None:
        stop("Non riesco a preparare gli strumenti. Non collegare/flashare la radio; controlla Python e Internet.")

def find_ports():
    from serial.tools import list_ports
    ports = list(list_ports.comports())
    if not ports:
        stop("Nessuna porta seriale rilevata. Collega la radio con un cavo USB dati e riprova.")
    print("\nPorte seriali rilevate:")
    for i, p in enumerate(ports, 1):
        print(f"  {i}) {p.device} — {p.description}")
    candidates = [p for p in ports if any(k in (p.description or '').lower() for k in ("ch340", "cp210", "usb serial", "usb-to-uart"))]
    if len(candidates) == 1:
        chosen = candidates[0]
        answer = input(f"Uso {chosen.device}? [S/n] ").strip().lower()
        if answer in ("", "s", "si", "y", "yes"):
            return chosen.device
    while True:
        value = input("Scrivi la porta COM della radio (es. COM12), oppure INVIO per annullare: ").strip().upper()
        if not value:
            stop("Operazione annullata. Nessuna modifica alla radio.", 0)
        if value.startswith("COM") and value[3:].isdigit():
            return value
        print("Formato non valido.")

def esptool(port: str, *args: str, check: bool = True):
    return run([sys.executable, "-m", "esptool", "--chip", "esp32", "--port", port, "--baud", "115200", *args], check)

def verify_package():
    missing = [name for _, name in FILES if not (ROOT / name).is_file()]
    if missing:
        stop("Pacchetto incompleto. Mancano: " + ", ".join(missing))
    sums = ROOT / "geeknest-v5a-sha256sums.txt"
    if not sums.is_file():
        stop("Manca il file dei checksum. Pacchetto non verificabile: riscarica lo ZIP.")
    for line in sums.read_text(encoding="utf-8").splitlines():
            parts = line.split()
        if len(parts) != 2:
            stop("Manifest checksum non valido. Riscarica il pacchetto.")
        digest, filename = parts
        target = ROOT / filename.lstrip("*")
        if not target.is_file():
            stop(f"File elencato nei checksum mancante: {target.name}. Riscarica il pacchetto.")
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            stop(f"Checksum non valido: {target.name}. Riscarica il pacchetto.")
    app = ROOT / "geeknest-v5a-firmware.bin"
    if app.read_bytes()[:1] != b"\xE9":
        stop("Il firmware non ha una firma ESP32 valida.")

def main():
    print("=" * 62)
    print(" INSTALLAZIONE GUIDATA — GEEKNEST V5A")
    print(" ESP32 classico / flash 4 MiB — versione con partizione singola")
    print("=" * 62)
    print("Questa procedura non parte automaticamente: prima controlla il collegamento,")
    print("salva una copia integrale della flash e chiede conferma prima di scrivere.")
    print("Non usare su ATS Mini, V5 non-A o schede con flash diversa da 4 MiB.\n")
    verify_package()
    ensure_esptool()
    print("\n1. Collega la V5A accesa al PC con un cavo USB DATI.")
    input("Quando e' collegata, premi INVIO...")
    port = find_ports()
    print(f"\n2. Verifico che {port} risponda come ESP32.")
    esptool(port, "chip-id")
    flash_info = esptool(port, "flash-id")
    flash_text = (flash_info.stdout or "") + (flash_info.stderr or "")
    if not re.search(r"Detected flash size:\s*4\s*MB", flash_text, re.IGNORECASE):
        stop("Non posso confermare una flash da 4 MiB. Per sicurezza NON eseguo backup/installazione: verifica il modello.")
    print("\n3. BACKUP COMPLETO della flash (4 MiB).")
    backup_dir = ROOT / "backup_originale"
    backup_dir.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = backup_dir / f"geeknest-v5a-flash-{stamp}.bin"
    esptool(port, "read-flash", "0x0", hex(FLASH_SIZE), str(backup))
    if not backup.is_file() or backup.stat().st_size != FLASH_SIZE:
        stop("Backup assente o dimensione errata. Firmware NON scritto.")
    print(f"Backup salvato: {backup}")
    print("Conserva questo file: contiene la memoria originale completa.")
    print("\n4. Prima di procedere, conferma che:")
    print("   - il dispositivo e' proprio GeekNest V5A ESP32 con flash 4 MiB;")
    print("   - il backup completo e' stato creato (4.194.304 byte);")
    print("   - accetti il nuovo layout a partizione singola da 3 MiB.")
    confirm = input("\nScrivere il nuovo firmware? Digita INSTALLA per confermare: ").strip()
    if confirm != "INSTALLA":
        stop("Installazione annullata. Il backup e' conservato; firmware non modificato.", 0)
    args = ["write-flash", "--flash-mode", "dio", "--flash-freq", "40m", "--flash-size", "4MB"]
    for offset, filename in FILES:
        args.extend([offset, str(ROOT / filename)])
    esptool(port, *args)
    print("\nScrittura completata. La radio dovrebbe riavviarsi.")
    print("Il backup originale e' in:", backup)
    print("Se il display resta nero o la radio non parte, NON ripetere tentativi casuali: conserva il backup e chiedi assistenza.")
    print("Nota: il flash riuscito non certifica ancora le prestazioni RF o i modi digitali.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nOperazione interrotta dall'utente.")
        raise SystemExit(130)
