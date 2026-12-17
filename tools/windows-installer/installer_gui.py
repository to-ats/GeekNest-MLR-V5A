#!/usr/bin/env python3
"""GUI backup-first installer for GeekNest V5A ESP32, packaged as a Windows EXE."""
from __future__ import annotations

import hashlib
import queue
import re
import sys
import threading
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import contextlib
import io
import tempfile

import esptool
from serial.tools import list_ports

APP_DIR = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
FLASH_SIZE = 0x400000
PACKAGE_FILES = {
    "geeknest-v5a-bootloader.bin",
    "geeknest-v5a-partitions.bin",
    "geeknest-v5a-firmware.bin",
    "geeknest-v5a-full.bin",
}
# First hardware trial: write the application only. Bootloader and partition
# table are verified as package inputs but are never overwritten.
PAYLOADS = [("0x10000", "geeknest-v5a-firmware.bin")]
MANIFEST = "geeknest-v5a-sha256sums.txt"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def is_classic_esp32(chip_output: str) -> bool:
    """Accept the original ESP32 family only; reject ESP32-S2/S3/C/H variants."""
    upper = chip_output.upper()
    if "ESP32" not in upper:
        return False
    if re.search(r"\\bESP32-(?:S2|S3|C[0-9A-Z]*|H[0-9A-Z]*|P4)\\b", upper):
        return False
    return True


class V5AInstaller:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MI-MINO V5A - Installazione assistita")
        self.root.minsize(650, 500)
        self.events: queue.Queue = queue.Queue()
        self.busy = False
        self.checked_port: str | None = None
        self.backup_port: str | None = None
        self.backup_path: Path | None = None
        self.backup_folder = tk.StringVar(value=str(Path.home() / "Documents" / "GeekNest V5A" / "backup_originale"))
        self.selected_port = tk.StringVar()
        self.status = tk.StringVar(value="Collega la radio accesa al PC con un cavo USB dati.")
        self.progress_value = tk.DoubleVar(value=0)
        self.progress_text = tk.StringVar(value="In attesa")
        self.activity_started: float | None = None
        self.activity_label = ""
        self._build_ui()
        self.refresh_ports()
        self.root.after(150, self.poll_events)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _build_ui(self):
        # A clearer, high-contrast layout with three visibly separate steps.
        self.root.geometry("820x690")
        self.root.minsize(720, 620)
        self.root.configure(bg="#edf2f7")
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("App.TFrame", background="#edf2f7")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("Hero.TFrame", background="#17324d")
        style.configure("HeroTitle.TLabel", background="#17324d", foreground="#ffffff",
                        font=("Segoe UI", 22, "bold"))
        style.configure("HeroSub.TLabel", background="#17324d", foreground="#dce8f2",
                        font=("Segoe UI", 10))
        style.configure("Section.TLabelframe", background="#ffffff", bordercolor="#d5dee8")
        style.configure("Section.TLabelframe.Label", background="#ffffff",
                        foreground="#17324d", font=("Segoe UI", 10, "bold"))
        style.configure("Body.TLabel", background="#ffffff", foreground="#243447",
                        font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background="#ffffff", foreground="#617386",
                        font=("Segoe UI", 9))
        style.configure("Status.TLabel", background="#e8f1fa", foreground="#17324d",
                        font=("Segoe UI", 10, "bold"), padding=(12, 10))
        style.configure("Action.TButton", font=("Segoe UI", 10, "bold"), padding=(10, 9))
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=(10, 10))
        style.map("Primary.TButton",
                  background=[("!disabled", "#1769aa"), ("disabled", "#b8c5d1")],
                  foreground=[("!disabled", "#ffffff"), ("disabled", "#edf2f7")])
        style.configure("Footer.TLabel", background="#edf2f7", foreground="#617386",
                        font=("Segoe UI", 8))

        outer = ttk.Frame(self.root, style="App.TFrame", padding=(18, 16, 18, 12))
        outer.pack(fill="both", expand=True)

        hero = ttk.Frame(outer, style="Hero.TFrame", padding=(20, 17))
        hero.pack(fill="x", pady=(0, 12))
        ttk.Label(hero, text="MI-MINO V5A", style="HeroTitle.TLabel").pack(anchor="w")
        ttk.Label(hero, text="ASSISTENTE DI CONTROLLO • BACKUP • AGGIORNAMENTO",
                  style="HeroSub.TLabel").pack(anchor="w", pady=(3, 0))

        warning = ttk.LabelFrame(outer, text="  ATTENZIONE — modello supportato  ",
                                 style="Section.TLabelframe", padding=(12, 8))
        warning.pack(fill="x", pady=(0, 10))
        ttk.Label(warning,
                  text="Solo GeekNest V5A con ESP32 classico e memoria flash da 4 MB. "
                       "Non usare su ATS Mini o altri modelli.",
                  style="Body.TLabel", wraplength=730).pack(anchor="w")

        connection = ttk.LabelFrame(outer, text="  COLLEGAMENTO USB  ",
                                    style="Section.TLabelframe", padding=(12, 10))
        connection.pack(fill="x", pady=(0, 10))
        backup_row = ttk.Frame(connection, style="Card.TFrame")
        backup_row.pack(fill="x", pady=(0, 8))
        ttk.Label(backup_row, text="Cartella backup:", style="Body.TLabel").pack(side="left")
        self.backup_entry = ttk.Entry(backup_row, textvariable=self.backup_folder)
        self.backup_entry.pack(side="left", fill="x", expand=True, padx=(10, 8))
        ttk.Button(backup_row, text="Sfoglia…", command=self.choose_backup_folder).pack(side="left")
        port_row = ttk.Frame(connection, style="Card.TFrame")
        port_row.pack(fill="x")
        ttk.Label(port_row, text="Porta della radio:", style="Body.TLabel").pack(side="left")
        self.port_combo = ttk.Combobox(port_row, textvariable=self.selected_port,
                                       state="readonly", width=39)
        self.port_combo.pack(side="left", padx=(10, 10))
        ttk.Button(port_row, text="Rileva porte", command=self.refresh_ports).pack(side="left")

        steps = ttk.LabelFrame(outer, text="  PROCEDURA GUIDATA — tre azioni separate  ",
                              style="Section.TLabelframe", padding=(12, 10))
        steps.pack(fill="x", pady=(0, 10))
        self.check_button = ttk.Button(
            steps, text="1   CONTROLLA RADIO  ·  solo rapporto, nessun backup",
            style="Action.TButton", command=self.start_check)
        self.check_button.pack(fill="x", pady=4)
        self.backup_button = ttk.Button(
            steps, text="2   ESEGUI BACKUP  ·  parte solo quando lo premi",
            style="Action.TButton", command=self.start_backup, state="disabled")
        self.backup_button.pack(fill="x", pady=4)
        self.install_button = ttk.Button(
            steps, text="3   INSTALLA FIRMWARE  ·  usa il backup verificato già presente",
            style="Primary.TButton", command=self.start_install, state="disabled")
        self.install_button.pack(fill="x", pady=4)

        status_frame = ttk.Frame(outer, style="App.TFrame")
        status_frame.pack(fill="x", pady=(0, 8))
        ttk.Label(status_frame, text="STATO OPERAZIONE", style="Footer.TLabel").pack(anchor="w")
        ttk.Label(status_frame, textvariable=self.status, style="Status.TLabel",
                  wraplength=750).pack(fill="x", pady=(3, 0))
        progress_row = ttk.Frame(status_frame, style="App.TFrame")
        progress_row.pack(fill="x", pady=(8, 0))
        self.progress = ttk.Progressbar(progress_row, mode="determinate", maximum=100,
                                        variable=self.progress_value, length=560)
        self.progress.pack(side="left", fill="x", expand=True)
        ttk.Label(progress_row, textvariable=self.progress_text,
                  style="Footer.TLabel").pack(side="left", padx=(10, 0))

        log_frame = ttk.LabelFrame(outer, text="  DETTAGLI E RISULTATI  ",
                                  style="Section.TLabelframe", padding=(8, 8))
        log_frame.pack(fill="both", expand=True, pady=(0, 8))
        log_inner = ttk.Frame(log_frame, style="Card.TFrame")
        log_inner.pack(fill="both", expand=True)
        self.log = tk.Text(log_inner, height=10, wrap="word", state="disabled",
                           font=("Consolas", 9), bg="#f7f9fc", fg="#263746",
                           relief="flat", padx=10, pady=8,
                           insertbackground="#263746")
        scrollbar = ttk.Scrollbar(log_inner, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=scrollbar.set)
        self.log.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        footer = ttk.Frame(outer, style="App.TFrame")
        footer.pack(fill="x")
        ttk.Button(footer, text="Apri cartella backup",
                   command=self.open_backup_folder).pack(side="left")
        ttk.Button(footer, text="Chiudi", command=self.close).pack(side="right")
        ttk.Label(footer, text="MI-MINO V5A • installazione assistita",
                  style="Footer.TLabel").pack(side="right", padx=12)

    def log_line(self, text: str):
        self.log.configure(state="normal")
        self.log.insert("end", text.rstrip() + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def refresh_ports(self):
        ports = list(list_ports.comports())
        values = [f"{p.device} — {p.description or 'Porta seriale'}" for p in ports]
        self.port_combo["values"] = values
        if values:
            preferred = next((v for v in values if any(k in v.lower() for k in ("ch340", "cp210", "usb serial"))), values[0])
            self.selected_port.set(preferred)
            self.status.set("Porta rilevata. Seleziona quella della radio, poi premi il pulsante 1.")
        else:
            self.selected_port.set("")
            self.status.set("Nessuna porta rilevata. Controlla il cavo USB dati e premi «Rileva di nuovo».")

    def emit(self, kind, value=None):
        self.events.put((kind, value))

    def emit_progress(self, percent: int, label: str):
        self.emit("progress", (max(0, min(100, percent)), label))

    def emit_activity(self, label: str):
        """Show honest indeterminate progress while esptool runs a long operation."""
        self.emit("activity", label)

    def esptool_call(self, port: str, *args: str) -> str:
        output = io.StringIO()
        try:
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                esptool.main(["--chip", "esp32", "--port", port, "--baud", "115200", *args])
        except SystemExit as exc:
            if exc.code not in (None, 0):
                raise RuntimeError(f"Comunicazione ESP32 non riuscita (codice {exc.code}).\n{output.getvalue()}")
        result = output.getvalue()
        if result.strip():
            self.emit("log", result)
        return result

    def verify_package(self):
        missing = [name for name in sorted(PACKAGE_FILES) if not (APP_DIR / name).is_file()]
        if missing:
            raise RuntimeError("Pacchetto incompleto. Mancano: " + ", ".join(missing))
        manifest_path = APP_DIR / MANIFEST
        if not manifest_path.is_file():
            raise RuntimeError("Manca il file dei controlli di integrità. Estrai nuovamente tutto lo ZIP.")
        seen = set()
        for line in manifest_path.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) != 2:
                raise RuntimeError("Elenco dei controlli di integrità non valido.")
            expected, filename = parts
            filename = filename.lstrip("*")
            if filename in seen or Path(filename).name != filename:
                raise RuntimeError("Nome file non valido nell'elenco di integrità.")
            seen.add(filename)
            target = APP_DIR / filename
            if not target.is_file() or sha256_file(target) != expected:
                raise RuntimeError(f"File danneggiato o modificato: {filename}. Scarica nuovamente il pacchetto.")
        required = PACKAGE_FILES
        if seen != required:
            raise RuntimeError("Manifest dei controlli di integrità incompleto o non valido.")
        if (APP_DIR / "geeknest-v5a-firmware.bin").read_bytes()[:1] != bytes([0xE9]):
            raise RuntimeError("Il firmware non ha una firma ESP32 valida.")

    def choose_backup_folder(self):
        current = Path(self.backup_folder.get()).expanduser()
        initial = current if current.is_dir() else Path.home()
        selected = filedialog.askdirectory(
            title="Seleziona la cartella che contiene i backup BIN e SHA-256",
            initialdir=str(initial),
            mustexist=True,
        )
        if selected:
            self.backup_folder.set(str(Path(selected)))
            self.log_line(f"Cartella backup selezionata: {selected}")
            self.backup_path = None
            self.backup_port = None
            self.install_button.configure(state="disabled")

    def backup_directory(self) -> Path:
        raw = self.backup_folder.get().strip().strip('"')
        if not raw:
            raise RuntimeError("Seleziona prima la cartella dei backup.")
        folder = Path(raw).expanduser()
        if not folder.is_absolute():
            raise RuntimeError("Il percorso della cartella backup deve essere assoluto.")
        return folder

    def find_verified_backup(self, folder: Path | None = None) -> Path | None:
        """Find the newest 4 MiB backup with a matching SHA-256 sidecar.

        Accept both common sidecar names (file.bin.sha256 and file.sha256)
        and common checksum text formats (GNU, bare digest, and OpenSSL).
        A sidecar is only considered for the BIN whose basename it belongs to.
        """
        folder = folder or self.backup_directory()
        if not folder.is_dir():
            self.log_line(f"Cartella backup non trovata: {folder}")
            return None

        self.log_line(f"Ricerca backup in: {folder}")
        backups = sorted(
            (p for p in folder.glob("*.bin") if p.is_file()),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for backup in backups:
            try:
                if backup.stat().st_size != FLASH_SIZE:
                    self.log_line(f"Scartato {backup.name}: dimensione {backup.stat().st_size} byte, attesi {FLASH_SIZE}.")
                    continue
                sidecars = (backup.with_suffix(".bin.sha256"), backup.with_suffix(".sha256"))
                for sidecar in sidecars:
                    if not sidecar.is_file():
                        continue
                    try:
                        content = sidecar.read_text(encoding="utf-8-sig").strip()
                    except (OSError, UnicodeError):
                        continue

                    # Recognize: HASH  filename, *filename HASH,
                    # SHA256 (filename) = HASH, or a digest-only sidecar.
                    digest_match = re.search(r"(?i)(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])", content)
                    if not digest_match:
                        self.log_line(f"Scartato {sidecar.name}: SHA-256 non leggibile.")
                        continue
                    expected = digest_match.group(0).lower()

                    referenced_bins = re.findall(
                        r"(?i)(?:^|[\s(*])([A-Za-z0-9_.-]+\.bin)(?=$|[\s)])",
                        content,
                    )
                    if referenced_bins and any(name != backup.name for name in referenced_bins):
                        continue
                    actual = sha256_file(backup)
                    if actual == expected:
                        self.log_line(f"Backup verificato: {backup.name}")
                        return backup
                    self.log_line(f"Scartato {backup.name}: SHA-256 non corrisponde al sidecar.")
            except OSError:
                continue
        return None

    def selected_com(self) -> str:
        value = self.selected_port.get().split(" — ", 1)[0].strip()
        if not re.fullmatch(r"COM\d+", value, re.IGNORECASE):
            raise RuntimeError("Seleziona una porta COM valida.")
        return value

    def start_check(self):
        if self.busy:
            return
        try:
            port = self.selected_com()
        except RuntimeError as exc:
            messagebox.showwarning("Porta USB", str(exc))
            return
        self.checked_port = None
        # Keep any previously verified backup; revalidate it after the
        # current radio identity and flash-size check completes.
        self.busy = True
        self.check_button.configure(state="disabled")
        self.backup_button.configure(state="disabled")
        self.install_button.configure(state="disabled")
        self.log_line("=== CONTROLLO RADIO: nessuna scrittura e nessun backup ===")
        threading.Thread(target=self.check_worker, args=(port,), daemon=True).start()

    def check_worker(self, port: str):
        try:
            self.emit_progress(5, "Avvio")
            self.emit("status", "Controllo integrità pacchetto e collegamento radio…")
            self.verify_package()
            self.emit_progress(35, "Pacchetto OK")
            self.emit("log", "Integrità dei file del firmware: OK.")
            self.emit("status", f"Identificazione ESP32 sulla porta {port}…")
            chip = self.esptool_call(port, "chip-id")
            self.emit_progress(65, "ESP32 rilevato")
            if not is_classic_esp32(chip):
                raise RuntimeError("Il dispositivo non è stato riconosciuto come ESP32 classico.")
            self.emit("status", "Lettura identificativo memoria flash…")
            flash = self.esptool_call(port, "flash-id")
            if not re.search(r"Detected flash size:\s*4\s*MB", flash, re.IGNORECASE):
                raise RuntimeError("Non posso confermare una memoria flash da 4 MB. Mi fermo senza modificare la radio.")
            self.emit_progress(100, "Controllo concluso")
            self.emit("check_ok", f"Radio riconosciuta su {port}: ESP32 classico, flash 4 MB. Controllo completato. Nessun backup creato e nessun dato scritto.")
        except Exception as exc:
            self.emit("log", f"CONTROLLO NON SUPERATO: {exc}")
            self.emit("check_failed", f"Controllo non completato: {exc}")

    def start_backup(self):
        if self.busy:
            return
        try:
            port = self.selected_com()
        except RuntimeError as exc:
            messagebox.showwarning("Porta USB", str(exc))
            return
        if not self.checked_port:
            messagebox.showwarning("Controllo necessario", "Prima esegui «1. Controlla radio». Il backup non parte automaticamente.")
            return
        if port != self.checked_port:
            messagebox.showwarning("Porta diversa", "La porta selezionata è diversa da quella controllata. Ripeti il controllo sulla porta corretta.")
            return
        try:
            backup_dir = self.backup_directory()
        except RuntimeError as exc:
            messagebox.showwarning("Cartella backup", str(exc))
            return
        if not messagebox.askyesno("Avvia backup", f"Il controllo radio è terminato.\n\nIl backup verrà salvato in:\n{backup_dir}\n\nVuoi avviare manualmente la lettura e la verifica della memoria da 4 MB?"):
            return
        self.busy = True
        self.check_button.configure(state="disabled")
        self.backup_button.configure(state="disabled")
        self.install_button.configure(state="disabled")
        self.log_line("=== BACKUP AVVIATO SU COMANDO MANUALE ===")
        threading.Thread(target=self.backup_worker, args=(port, backup_dir), daemon=True).start()

    def backup_worker(self, port: str, backup_dir: Path):
        try:
            self.emit_progress(5, "Preparazione backup")
            self.emit("status", "Riconfermo la radio prima di leggere la memoria…")
            chip = self.esptool_call(port, "chip-id")
            if "ESP32" not in chip.upper():
                raise RuntimeError("La radio non risponde come ESP32 classico.")
            flash = self.esptool_call(port, "flash-id")
            if not re.search(r"Detected flash size:\s*4\s*MB", flash, re.IGNORECASE):
                raise RuntimeError("Memoria flash da 4 MB non confermata. Backup interrotto.")
            backup_dir.mkdir(parents=True, exist_ok=True)
            stamp = time.strftime("%Y%m%d-%H%M%S")
            backup = backup_dir / f"geeknest-v5a-flash-{stamp}.bin"
            self.emit_progress(20, "Radio verificata")
            self.emit("status", "Lettura completa della memoria flash (4 MB)… Non scollegare la radio.")
            self.emit_activity("Lettura memoria · attendo risposta dalla radio")
            self.esptool_call(port, "read-flash", "0x0", hex(FLASH_SIZE), str(backup))
            self.emit_progress(70, "Lettura completata")
            if not backup.is_file() or backup.stat().st_size != FLASH_SIZE:
                raise RuntimeError("Backup assente o incompleto (dimensione diversa da 4 MB). Nessun firmware è stato scritto.")
            self.emit_progress(80, "Verifica backup")
            self.emit("status", "Verifico il backup confrontandolo con la memoria della radio…")
            self.emit_activity("Verifica integrità · confronto con la radio")
            self.esptool_call(port, "verify-flash", "0x0", str(backup))
            if not backup.is_file() or backup.stat().st_size != FLASH_SIZE:
                raise RuntimeError("Il backup non ha superato la verifica. Nessun firmware è stato scritto.")
            self.emit_progress(95, "Calcolo impronta SHA-256")
            first_hash = sha256_file(backup)
            backup.with_suffix(".bin.sha256").write_text(f"{first_hash}  {backup.name}\n", encoding="ascii")
            self.backup_path = backup
            self.backup_port = port
            self.emit("log", f"BACKUP VERIFICATO: {backup}")
            self.emit("log", f"SHA-256: {first_hash}")
            self.emit_progress(100, "Backup verificato")
            self.emit("backup_ok", str(backup))
        except Exception as exc:
            self.emit("log", f"BACKUP INTERROTTO: {exc}")
            self.emit("backup_failed", "Backup non completato. Il nuovo firmware NON è stato scritto.")

    def start_install(self):
        if self.busy or not self.backup_path or not self.backup_path.is_file():
            messagebox.showwarning("Backup necessario", "Prima completa o individua un backup verificato.")
            return
        try:
            current_backup = self.find_verified_backup(self.backup_directory())
        except RuntimeError as exc:
            messagebox.showwarning("Cartella backup", str(exc))
            return
        if current_backup is None or current_backup != self.backup_path:
            self.backup_path = None
            self.backup_port = None
            self.install_button.configure(state="disabled")
            messagebox.showwarning("Backup non verificabile", "Il backup precedente non supera più il controllo SHA-256. Esegui un nuovo backup prima di installare.")
            return
        accepted = messagebox.askyesno(
            "Conferma installazione",
            f"Il backup è stato verificato e conservato in:\n{self.backup_path.parent}\n\n"
            "La procedura aggiorna SOLO il programma a 0x10000.\n"
            "Prima confronta la tabella delle partizioni della radio con quella prevista dal pacchetto.\n"
            "Se non coincidono, si ferma senza scrivere. Bootloader e partizioni non vengono modificati.\n\n"
            "Vuoi procedere? Premi NO per fermarti senza modificare la radio."
        )
        if not accepted:
            self.status.set("Installazione annullata. Il backup è conservato; la radio non è stata modificata.")
            return
        try:
            port = self.selected_com()
        except RuntimeError as exc:
            messagebox.showwarning("Porta USB", str(exc))
            return
        if port != self.backup_port:
            messagebox.showwarning("Porta diversa", "La porta selezionata non è quella usata per il backup. Seleziona la stessa radio e ripeti il controllo.")
            return
        self.busy = True
        self.check_button.configure(state="disabled")
        self.backup_button.configure(state="disabled")
        self.install_button.configure(state="disabled")
        self.log_line("=== INSTALLAZIONE FIRMWARE ===")
        threading.Thread(target=self.flash_worker, args=(port,), daemon=True).start()

    def flash_worker(self, port: str):
        try:
            self.emit_progress(5, "Verifica finale radio")
            self.emit("status", "Riconfermo modello e memoria flash prima di qualsiasi scrittura…")
            chip = self.esptool_call(port, "chip-id")
            if "ESP32" not in chip.upper():
                raise RuntimeError("Identità ESP32 non confermata: scrittura annullata.")
            flash = self.esptool_call(port, "flash-id")
            if not re.search(r"Detected flash size:\s*4\s*MB", flash, re.IGNORECASE):
                raise RuntimeError("Flash da 4 MB non riconfermata: scrittura annullata.")
            self.emit_progress(12, "Radio riconfermata")
            # Read-only compatibility gate: compare the live partition table
            # with the exact table used to build this application image.
            with tempfile.TemporaryDirectory(prefix="v5a-partition-check-") as tmp:
                live_table = Path(tmp) / "radio-partitions.bin"
                self.emit("status", "Controllo compatibilità partizioni (sola lettura)…")
                self.esptool_call(port, "read-flash", "0x8000", "0x1000", str(live_table))
                expected = (APP_DIR / "geeknest-v5a-partitions.bin").read_bytes()
                actual = live_table.read_bytes()
                if len(actual) < len(expected) or actual[:len(expected)] != expected:
                    raise RuntimeError(
                        "La tabella delle partizioni presente sulla radio non coincide con quella del pacchetto. "
                        "Mi fermo senza scrivere nulla: serve prima una verifica specifica della memoria."
                    )
            self.emit_progress(18, "Partizioni compatibili")
            self.emit("status", "Scrittura del solo firmware applicativo a 0x10000. Non scollegare la radio…")
            args = ["write-flash", "--flash-mode", "dio", "--flash-freq", "40m", "--flash-size", "4MB"]
            for offset, filename in PAYLOADS:
                args.extend([offset, str(APP_DIR / filename)])
            self.emit_progress(25, "Scrittura flash")
            self.emit_activity("Scrittura firmware · trasferimento dati alla radio")
            self.esptool_call(port, *args)
            self.emit_progress(75, "Scrittura completata")
            self.emit("status", "Verifica che i dati scritti coincidano con i file originali…")
            for index, (offset, filename) in enumerate(PAYLOADS):
                self.emit_activity(f"Verifica firmware · file {index + 1}/{len(PAYLOADS)}")
                self.esptool_call(port, "verify-flash", offset, str(APP_DIR / filename))
                self.emit_progress(75 + (index + 1) * 6, f"Verifica file {index + 1}/{len(PAYLOADS)}")
            self.emit_progress(100, "Installazione verificata")
            self.emit("installed", "Scrittura e verifica della memoria completate. L’avvio del nuovo firmware deve ancora essere confermato sul display.")
        except Exception as exc:
            self.emit("log", f"ERRORE DURANTE LA SCRITTURA: {exc}")
            self.emit("flash_failed", "La scrittura o la verifica non è stata confermata. Non ripetere tentativi: conserva il backup e chiedi assistenza.")

    def poll_events(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "log":
                    self.log_line(value)
                elif kind == "status":
                    self.status.set(value)
                elif kind == "activity":
                    self.activity_label = value
                    self.activity_started = time.monotonic()
                    self.progress.stop()
                    self.progress.configure(mode="indeterminate")
                    self.progress.start(12)
                    self.progress_text.set(value + " · 00:00")
                elif kind == "progress":
                    percent, label = value
                    self.progress.stop()
                    self.progress.configure(mode="determinate")
                    self.activity_started = None
                    self.activity_label = ""
                    self.progress_value.set(percent)
                    self.progress_text.set(f"{percent}% · {label}")
                elif kind == "check_ok":
                    self.busy = False
                    self.checked_port = self.selected_com()
                    self.backup_button.configure(state="normal")
                    self.check_button.configure(state="normal")
                    try:
                        selected_folder = self.backup_directory()
                    except RuntimeError as exc:
                        selected_folder = None
                        self.log_line(f"Percorso backup non valido: {exc}")
                    cached_backup = self.find_verified_backup(selected_folder) if selected_folder else None
                    if cached_backup:
                        self.backup_path = cached_backup
                        self.backup_port = self.checked_port
                        self.install_button.configure(state="normal")
                        self.status.set("Backup originale già presente: dimensione e SHA-256 verificati. Puoi installare direttamente.")
                        self.log_line(f"BACKUP PREESISTENTE RIUTILIZZABILE: {cached_backup}")
                        messagebox.showinfo(
                            "Backup già disponibile",
                            value + "\n\nHo trovato il backup originale da 4 MB e ne ho verificato lo SHA-256.\n"
                            "Non serve ripetere il backup: puoi passare direttamente all'installazione."
                        )
                    else:
                        self.backup_path = None
                        self.backup_port = None
                        self.install_button.configure(state="disabled")
                        self.status.set("Controllo completato. Non trovo un backup precedente integro: esegui il backup una sola volta.")
                        self.progress_value.set(100)
                        self.log_line(value)
                        messagebox.showinfo(
                            "Controllo radio completato",
                            value + "\n\nNon ho trovato un backup precedente verificabile. Premi il pulsante 2 per crearlo."
                        )
                elif kind == "check_failed":
                    self.busy = False
                    self.checked_port = None
                    self.check_button.configure(state="normal")
                    self.backup_button.configure(state="disabled")
                    self.install_button.configure(state="disabled")
                    self.status.set(value)
                    self.progress_text.set("Controllo non completato")
                    messagebox.showwarning("Controllo radio non superato", value)
                elif kind == "backup_ok":
                    self.busy = False
                    self.check_button.configure(state="normal")
                    self.backup_button.configure(state="normal")
                    self.install_button.configure(state="normal")
                    self.status.set("Backup completo e verificato. Ora puoi decidere se installare.")
                    messagebox.showinfo("Backup completato", f"Backup verificato e salvato in:\n{value}\n\nBACKUP CONCLUSO: ORA PUOI RILASCIARE L’ENCODER.")
                elif kind == "installed":
                    self.busy = False
                    self.backup_button.configure(state="normal")
                    self.install_button.configure(state="disabled")
                    self.status.set("Installazione terminata. Attendi il riavvio della radio.")
                    messagebox.showinfo("Scrittura e verifica completate", value + "\n\nLa memoria è stata scritta e riletta correttamente. Attendi il riavvio senza scollegare il cavo. Sul display deve comparire MLR V5A TEST; se resta TinyRadio, l’avvio del nuovo firmware non è riuscito.")
                elif kind == "backup_failed":
                    self.progress.stop()
                    self.progress.configure(mode="determinate")
                    self.activity_started = None
                    self.activity_label = ""
                    self.busy = False
                    self.check_button.configure(state="normal")
                    self.backup_button.configure(state="normal" if self.checked_port else "disabled")
                    self.install_button.configure(state="disabled")
                    self.status.set(value)
                    self.progress_text.set("Backup non completato")
                    messagebox.showwarning("Backup non completato", value)
                elif kind == "flash_failed":
                    self.progress.stop()
                    self.progress.configure(mode="determinate")
                    self.activity_started = None
                    self.activity_label = ""
                    self.busy = False
                    self.check_button.configure(state="disabled")
                    self.backup_button.configure(state="disabled")
                    self.install_button.configure(state="disabled")
                    self.status.set(value)
                    self.progress_text.set("Verifica non riuscita")
                    messagebox.showwarning("Scrittura non verificata", value)
        except queue.Empty:
            pass
        if self.activity_started is not None:
            elapsed = int(time.monotonic() - self.activity_started)
            minutes, seconds = divmod(elapsed, 60)
            self.progress_text.set(f"{self.activity_label} · {minutes:02d}:{seconds:02d}")
        self.root.after(150, self.poll_events)

    def open_backup_folder(self):
        try:
            folder = self.backup_directory()
        except RuntimeError as exc:
            messagebox.showwarning("Cartella backup", str(exc))
            return
        folder.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            import os
            os.startfile(str(folder))
        else:
            messagebox.showinfo("Backup", str(folder))

    def close(self):
        if self.busy:
            messagebox.showwarning("Operazione in corso", "Attendi la fine dell'operazione. Non chiudere l'applicazione.")
            return
        self.root.destroy()


def standalone_self_test():
    if not callable(getattr(esptool, "main", None)):
        raise SystemExit("SELF-TEST FAILED: esptool entry point unavailable.")
    list(list_ports.comports())
    manifest_path = APP_DIR / MANIFEST
    if not manifest_path.is_file():
        raise SystemExit("SELF-TEST FAILED: embedded checksum manifest missing.")
    seen = set()
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) != 2:
            raise SystemExit("SELF-TEST FAILED: invalid checksum manifest.")
        expected, filename = parts
        target = APP_DIR / filename
        if not target.is_file() or sha256_file(target) != expected:
            raise SystemExit(f"SELF-TEST FAILED: embedded payload invalid: {filename}")
        seen.add(filename)
    required = set(PACKAGE_FILES)  # Manifest covers every embedded payload, including non-flashed support files.
    if seen != required or (APP_DIR / "geeknest-v5a-firmware.bin").read_bytes()[:1] != bytes([0xE9]):
        raise SystemExit("SELF-TEST FAILED: embedded firmware set or ESP32 signature invalid.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        standalone_self_test()
        raise SystemExit(0)
    window = tk.Tk()
    V5AInstaller(window)
    window.mainloop()
