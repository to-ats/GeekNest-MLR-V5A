import hashlib
import os
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
from pathlib import Path
from contextlib import redirect_stdout, redirect_stderr
import io

import esptool
from serial.tools import list_ports

FLASH_SIZE = 0x400000  # GeekNest V5A ESP32, 4 MiB
events = queue.Queue()

class QueueWriter:
    def write(self, text):
        if text.strip():
            events.put(("log", text.rstrip()))
    def flush(self):
        pass

class BackupApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TO-ATS | GeekNest V5A - Backup")
        self.geometry("620x430")
        self.resizable(False, False)
        self.running = False

        ttk.Label(self, text="BACKUP COMPLETO GEEKNEST V5A", font=("Segoe UI", 16, "bold")).pack(pady=(18, 5))
        ttk.Label(self, text="Sola lettura: non modifica e non cancella la radio.", foreground="#176b35").pack(pady=(0, 18))

        row = ttk.Frame(self); row.pack(fill="x", padx=24, pady=5)
        ttk.Label(row, text="Porta USB / COM:", width=18).pack(side="left")
        self.port = tk.StringVar()
        self.ports = ttk.Combobox(row, textvariable=self.port, width=20, state="readonly")
        self.ports.pack(side="left")
        ttk.Button(row, text="Aggiorna", command=self.refresh_ports).pack(side="left", padx=8)

        row = ttk.Frame(self); row.pack(fill="x", padx=24, pady=8)
        ttk.Label(row, text="Salva backup in:", width=18).pack(side="left")
        self.destination = tk.StringVar(value=str(Path.home() / "Desktop" / "geeknest-v5a-backup.bin"))
        ttk.Entry(row, textvariable=self.destination, width=48).pack(side="left")
        ttk.Button(row, text="Sfoglia", command=self.choose_file).pack(side="left", padx=6)

        ttk.Label(self, text="Verranno letti 4 MiB dall'indirizzo 0x000000.\nNessun comando di scrittura o cancellazione viene eseguito.", justify="center").pack(pady=12)
        self.start = ttk.Button(self, text="LEGGI BACKUP", command=self.start_backup)
        self.start.pack(pady=5)
        self.status = tk.StringVar(value="Pronto")
        ttk.Label(self, textvariable=self.status).pack(pady=5)
        self.log = tk.Text(self, height=9, width=72, state="disabled", font=("Consolas", 9))
        self.log.pack(padx=18, pady=8)
        self.refresh_ports()
        self.after(150, self.poll)

    def refresh_ports(self):
        found = [p.device for p in list_ports.comports()]
        self.ports["values"] = found
        if found:
            self.port.set("COM12" if "COM12" in found else found[0])
        else:
            self.port.set("")
        self.write_log("Porte rilevate: " + (", ".join(found) if found else "nessuna"))

    def choose_file(self):
        p = filedialog.asksaveasfilename(defaultextension=".bin", initialfile="geeknest-v5a-backup.bin", filetypes=[("Immagine flash", "*.bin")])
        if p:
            self.destination.set(p)

    def write_log(self, text):
        self.log.configure(state="normal"); self.log.insert("end", text + "\n"); self.log.see("end"); self.log.configure(state="disabled")

    def start_backup(self):
        if self.running: return
        port, dest = self.port.get(), self.destination.get().strip()
        if not port:
            messagebox.showerror("Porta assente", "Collega la radio e seleziona la porta COM.")
            return
        if not dest:
            messagebox.showerror("Percorso assente", "Scegli dove salvare il backup.")
            return
        if os.path.exists(dest) and not messagebox.askyesno("Sovrascrivere?", "Il file esiste già. Vuoi sostituirlo?"):
            return
        if not messagebox.askyesno("Conferma backup", "La radio verrà letta senza modificarla.\nAssicurati che sia collegata via USB.\n\nAvviare la lettura completa di 4 MiB?"):
            return
        self.running = True; self.start.configure(state="disabled"); self.status.set("Lettura in corso...")
        threading.Thread(target=self.worker, args=(port, dest), daemon=True).start()

    def worker(self, port, dest):
        temp = dest + ".partial"
        try:
            args = ["--chip", "esp32", "--port", port, "--baud", "115200", "--before", "default_reset", "--after", "hard_reset", "read_flash", "0x0", hex(FLASH_SIZE), temp]
            writer = QueueWriter()
            with redirect_stdout(writer), redirect_stderr(writer):
                try:
                    esptool.main(args)
                except SystemExit as exc:
                    if exc.code not in (0, None):
                        raise RuntimeError(f"esptool terminato con codice {exc.code}")
            if not os.path.exists(temp) or os.path.getsize(temp) != FLASH_SIZE:
                raise RuntimeError("Backup incompleto: dimensione diversa da 4.194.304 byte.")
            digest = hashlib.sha256(Path(temp).read_bytes()).hexdigest()
            os.replace(temp, dest)
            Path(dest + ".sha256").write_text(f"{digest}  {Path(dest).name}\n", encoding="ascii")
            events.put(("done", f"Backup completato.\nDimensione: {FLASH_SIZE:,} byte\nSHA256: {digest}\nFile: {dest}"))
        except Exception as exc:
            try:
                if os.path.exists(temp): os.remove(temp)
            except OSError: pass
            events.put(("error", str(exc)))
    def poll(self):
        try:
            while True:
                kind, msg = events.get_nowait()
                if kind == "log": self.write_log(msg)
                elif kind == "done":
                    self.running = False; self.start.configure(state="normal"); self.status.set("Backup completato")
                    self.write_log(msg); messagebox.showinfo("Backup riuscito", msg)
                elif kind == "error":
                    self.running = False; self.start.configure(state="normal"); self.status.set("Backup non riuscito")
                    self.write_log("ERRORE: " + msg); messagebox.showerror("Backup non riuscito", msg)
        except queue.Empty:
            pass
        self.after(150, self.poll)

if __name__ == "__main__":
    BackupApp().mainloop()
