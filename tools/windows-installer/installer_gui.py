#!/usr/bin/env python3
"""Simple graphical, backup-first installer for GeekNest V5A."""
from __future__ import annotations

import hashlib
import queue
import re
import threading
import time
import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

import esptool
from serial.tools import list_ports

ROOT = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
FLASH_SIZE = 0x400000
PAYLOADS = [
    ("0x1000", "geeknest-v5a-bootloader.bin"),
    ("0x8000", "geeknest-v5a-partitions.bin"),
    ("0xE000", "geeknest-v5a-boot_app0.bin"),
    ("0x10000", "geeknest-v5a-firmware.bin"),
]


class Installer:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("GeekNest V5A - Installazione e backup")
        root.geometry("650x500")
        root.minsize(580, 440)
        self.events: queue.Queue = queue.Queue()
        self.busy = False

        ttk.Label(root, text="GeekNest V5A", font=("Segoe UI", 19, "bold")).pack(pady=(16, 2))
        ttk.Label(root, text="Installazione guidata • Backup prima di ogni modifica", font=("Segoe UI", 10)).pack(pady=(0, 12))

        warning = ttk.LabelFrame(root, text="ATTENZIONE")
        warning.pack(fill="x", padx=16, pady=5)
        ttk.Label(warning, text="Solo GeekNest V5A con ESP32 classico e memoria flash da 4 MB.\nNon usare su ATS Mini o altri modelli.", foreground="#9b1c1c").pack(anchor="w", padx=10, pady=8)

        port_frame = ttk.Frame(root)
        port_frame.pack(fill="x", padx=16, pady=10)
        ttk.Label(port_frame, text="Porta USB della radio:").pack(side="left")
        self.port = tk.StringVar()
        self.combo = ttk.Combobox(port_frame, textvariable=self.port, state="readonly", width=22)
        self.combo.pack(side="left", padx=8)
        ttk.Button(port_frame, text="Rileva porte", command=self.refresh_ports).pack(side="left")

        self.status = tk.StringVar(value="1. Collega la radio accesa con un cavo USB dati.")
        ttk.Label(root, textvariable=self.status, wraplength=600).pack(fill="x", padx=18, pady=8)

        self.log = tk.Text(root, height=13, wrap="word", state="disabled", font=("Consolas", 9))
        self.log.pack(fill="both", expand=True, padx=16, pady=6)

        bottom = ttk.Frame(root)
        bottom.pack(fill="x", padx=16, pady=12)
        self.start_button = ttk.Button(bottom, text="Controlla, crea backup e installa", command=self.start)
        self.start_button.pack(side="left")
        ttk.Button(bottom, text="Chiudi", command=root.destroy).pack(side="right")

        self.refresh_ports()
        root.after(150, self.poll_events)

    def log_line(self, text: str):
        self.log.configure(state="normal")
        self.log.insert("end", text.rstrip() + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def refresh_ports(self):
        ports = list(list_ports.comports())
        values = [f"{p.device} — {p.description}" for p in ports]
        self.combo["values"] = values
        if values:
            preferred = next((v for v in values if any(x in v.lower() for x in ("ch340", "cp210", "usb serial"))), values[0])
            self.combo.set(preferred)
            self.status.set("Porta rilevata. Verifica che sia quella della GeekNest V5A.")
        else:
            self.combo.set("")
            self.status.set("Nessuna porta rilevata. Prova un cavo USB dati e premi Rileva porte.")

    def emit(self, kind, value):
        self.events.put((kind, value))

    def poll_events(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "log":
                    self.log_line(value)
                elif kind == "status":
                    self.status.set(value)
                elif kind == "done":
                    self.busy = False
                    self.start_button.configure(state="normal")
                    if value:
                        messagebox.showinfo("Operazione completata", value)
                    else:
                        messagebox.showwarning("Operazione interrotta", "Nessuna scrittura completata. Leggi il messaggio nel riquadro.")
        except queue.Empty:
            pass
        self.root.after(150, self.poll_events)

    def esptool_call(self, port: str, *args: str):
        import contextlib
        import io
        output = io.StringIO()
        try:
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                esptool.main(["--chip", "esp32", "--port", port, "--baud", "115200", *args])
        except SystemExit as exc:
            if exc.code not in (None, 0):
                raise RuntimeError(f"esptool ha restituito codice {exc.code}: {output.getvalue()}")
        text = output.getvalue()
        if text.strip():
            self.emit("log", text)
        return text

    def verify_package(self):
        for _, name in PAYLOADS:
            if not (ROOT / name).is_file():
                raise RuntimeError(f"File mancante: {name}. Estrai nuovamente tutto lo ZIP.")
        manifest = ROOT / "geeknest-v5a-sha256sums.txt"
        if not manifest.is_file():
            raise RuntimeError("Manifest SHA-256 mancante. Pacchetto non verificabile.")
        for line in manifest.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) != 2:
                raise RuntimeError("Manifest SHA-256 non valido.")
            digest, filename = parts
            target = ROOT / filename.lstrip("*")
            if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                raise RuntimeError(f"Controllo integrità fallito: {filename}.")
        if (ROOT / "geeknest-v5a-firmware.bin").read_bytes()[:1] != b"\\xE9":
            raise RuntimeError("Il firmware non ha una firma ESP32 valida.")

    def start(self):
        if self.busy:
            return
        selected = self.port.get().split(" — ", 1)[0].strip()
        if not selected:
            messagebox.showwarning("Porta USB", "Collega la radio e rileva la porta USB.")
            return
        if not messagebox.askyesno("Conferma modello", "Confermi che il dispositivo collegato è una GeekNest V5A con ESP32 classico e flash da 4 MB?\n\nSe non sei sicuro, premi NO."):
            return
        if not messagebox.askyesno("Ultimo controllo", "La procedura crea prima un backup completo. Solo dopo il backup ti chiederà conferma per installare.\n\nNon scollegare il cavo durante l'operazione. Continuare?"):
            return
        self.busy = True
        self.start_button.configure(state="disabled")
        threading.Thread(target=self.worker, args=(selected,), daemon=True).start()

    def worker(self, port: str):
        try:
            self.emit("status", "Verifica dei file del pacchetto…")
            self.verify_package()
            self.emit("log", "Pacchetto e checksum: OK.")
            self.emit("status", f"Verifica della radio sulla porta {port}…")
            self.esptool_call(port, "chip-id")
            flash = self.esptool_call(port, "flash-id")
            if not re.search(r"Detected flash size:\s*4\s*MB", flash, re.IGNORECASE):
                raise RuntimeError("Non riesco a confermare una flash da 4 MB. Per sicurezza mi fermo senza scrivere.")
            self.emit("status", "Creazione del backup completo (4 MB)…")
            backup_dir = ROOT / "backup_originale"
            backup_dir.mkdir(exist_ok=True)
            backup = backup_dir / f"geeknest-v5a-flash-{time.strftime('%Y%m%d-%H%M%S')}.bin"
            self.esptool_call(port, "read-flash", "0x0", hex(FLASH_SIZE), str(backup))
            if not backup.is_file() or backup.stat().st_size != FLASH_SIZE:
                raise RuntimeError("Backup non valido. Non verrà scritto alcun firmware.")
            self.emit("log", f"Backup verificato: {backup} ({backup.stat().st_size:,} byte)")
            self.emit("status", "Backup completato. Attendo la tua conferma prima di installare.")
            self.emit("confirm", str(backup))
        except Exception as exc:
            self.emit("log", f"ERRORE: {exc}")
            self.emit("status", "Operazione fermata. Nessun altro passaggio verrà eseguito.")
            self.emit("done", False)

    def poll_events(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "log":
                    self.log_line(value)
                elif kind == "status":
                    self.status.set(value)
                elif kind == "confirm":
                    self.busy = False
                    self.start_button.configure(state="normal")
                    if messagebox.askyesno("Backup completato", f"Il backup completo è stato salvato qui:\n{value}\n\nOra installare il nuovo firmware?"):
                        self.busy = True
                        self.start_button.configure(state="disabled")
                        threading.Thread(target=self.flash_worker, daemon=True).start()
                    else:
                        self.status.set("Installazione annullata. Il backup è conservato; la radio non è stata modificata.")
                elif kind == "done":
                    self.busy = False
                    self.start_button.configure(state="normal")
                    if value:
                        messagebox.showinfo("Completato", value)
                    else:
                        messagebox.showwarning("Operazione fermata", "Nessuna ulteriore scrittura eseguita. Controlla il messaggio.")
        except queue.Empty:
            pass
        self.root.after(150, self.poll_events)

    def flash_worker(self):
        try:
            selected = self.port.get().split(" — ", 1)[0].strip()
            self.emit("status", "Scrittura firmware in corso. Non scollegare la radio…")
            args = ["write-flash", "--flash-mode", "dio", "--flash-freq", "40m", "--flash-size", "4MB"]
            for offset, filename in PAYLOADS:
                args.extend([offset, str(ROOT / filename)])
            self.esptool_call(selected, *args)
            self.emit("status", "Scrittura completata. Lascia riavviare la radio.")
            self.emit("done", "Firmware scritto. La prova di ricezione e del display dovrà essere fatta sulla radio.")
        except Exception as exc:
            self.emit("log", f"ERRORE DURANTE LA SCRITTURA: {exc}")
            self.emit("status", "Scrittura interrotta o non confermata. Non scollegare subito la radio.")
            self.emit("done", False)


if __name__ == "__main__":
    window = tk.Tk()
    app = Installer(window)
    window.mainloop()
