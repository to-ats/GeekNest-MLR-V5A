#!/usr/bin/env python3
"""MI-MINO V5A read-only serial diagnostics. Never flashes or erases the radio."""
import argparse, datetime as dt, platform, queue, sys, threading, time, tkinter as tk
from tkinter import filedialog, messagebox, ttk

BAUD = 115200
SECONDS = 20

def ports():
    from serial.tools import list_ports
    return list(list_ports.comports())

def analyse(log):
    low = log.lower()
    out = []
    tests = [
        (("rst:0x", "boot:0x", "ets "), "Messaggi di avvio ESP32 presenti."),
        (("panic", "abort() was called", "backtrace"), "Possibile crash/panic del firmware."),
        (("brownout",), "Possibile reset per alimentazione (brownout)."),
        (("watchdog", "wdt"), "Possibile reset watchdog."),
        (("st7789", "display", "lcd"), "Riferimenti al display presenti nel log."),
        (("si473", "si5351", "rclk", "receiver boot"), "Riferimenti a radio/clock presenti nel log."),
        (("i2c", "nack", "timeout"), "Possibile errore I2C/periferica."),
    ]
    for keys, label in tests:
        if any(k in low for k in keys): out.append(label)
    if not log.strip():
        out.append("Nessun dato seriale acquisito: il firmware potrebbe non stampare log, la porta potrebbe non essere corretta o la radio non si e' riavviata durante la cattura.")
    return out

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MI-MINO V5A - Diagnostica")
        self.geometry("760x560")
        self.minsize(650, 470)
        self.q = queue.Queue()
        self.log = ""
        self.raw = b""
        self.portmap = {}
        self.build()
        self.scan()
        self.after(100, self.poll)

    def build(self):
        p = dict(padx=12, pady=6)
        ttk.Label(self, text="Diagnostica radio V5A", font=("Segoe UI", 17, "bold")).pack(anchor="w", **p)
        ttk.Label(self, text="Controllo in sola lettura: non modifica e non cancella la memoria della radio.", foreground="#176b36").pack(anchor="w", **p)
        row = ttk.Frame(self); row.pack(fill="x", **p)
        ttk.Label(row, text="Porta USB / COM:").pack(side="left")
        self.choice = tk.StringVar()
        self.combo = ttk.Combobox(row, textvariable=self.choice, state="readonly", width=34)
        self.combo.pack(side="left", padx=8)
        ttk.Button(row, text="Rileva radio", command=self.scan).pack(side="left")
        self.start = ttk.Button(self, text="AVVIA CONTROLLO", command=self.capture)
        self.start.pack(anchor="w", padx=12, pady=10, ipadx=14, ipady=8)
        self.status = tk.StringVar(value="Collega la radio e premi Rileva radio.")
        ttk.Label(self, textvariable=self.status, wraplength=700).pack(anchor="w", **p)
        ttk.Label(self, text="Dopo aver premuto AVVIA CONTROLLO, spegni e riaccendi la radio entro 20 secondi.", wraplength=700).pack(anchor="w", **p)
        self.view = tk.Text(self, height=17, wrap="word", font=("Consolas", 9))
        self.view.pack(fill="both", expand=True, padx=12, pady=8)
        self.view.insert("end", "Lettura seriale a 115200 baud. Nessun comando di programmazione viene inviato.\n")
        self.view.configure(state="disabled")
        bottom = ttk.Frame(self); bottom.pack(fill="x", padx=12, pady=8)
        self.save = ttk.Button(bottom, text="SALVA RAPPORTO", command=self.save_report, state="disabled")
        self.save.pack(side="left")
        ttk.Label(bottom, text="Nessun flash, erase o modifica memoria.").pack(side="right")

    def scan(self):
        try:
            found = ports()
            vals = [f"{p.device} — {p.description}" for p in found]
            self.portmap = {f"{p.device} — {p.description}": p.device for p in found}
            self.combo["values"] = vals
            if vals:
                self.combo.current(0)
                self.status.set(f"Trovate {len(vals)} porte seriali. Seleziona quella della radio.")
            else:
                self.status.set("Nessuna porta seriale trovata. Controlla il cavo USB e riprova.")
        except Exception as e:
            self.status.set(f"Errore rilevamento porte: {e}")

    def append(self, s):
        self.view.configure(state="normal"); self.view.insert("end", s); self.view.see("end"); self.view.configure(state="disabled")

    def capture(self):
        item = self.choice.get()
        if not item:
            messagebox.showwarning("MI-MINO", "Seleziona prima la porta COM.")
            return
        self.log, self.raw = "", b""
        self.start.configure(state="disabled"); self.save.configure(state="disabled")
        self.status.set("Acquisizione in corso. Spegni e riaccendi la radio adesso.")
        self.append("\n--- Controllo avviato ---\n")
        threading.Thread(target=self.worker, args=(self.portmap[item],), daemon=True).start()

    def worker(self, port):
        try:
            import serial
            chunks = []
            with serial.Serial(port, BAUD, timeout=0.25, dsrdtr=False, rtscts=False) as ser:
                try: ser.dtr = False; ser.rts = False
                except Exception: pass
                end = time.monotonic() + SECONDS
                while time.monotonic() < end:
                    data = ser.read(ser.in_waiting or 1)
                    if data:
                        chunks.append(data)
                        self.q.put(("data", data.decode("utf-8", errors="replace")))
            raw = b"".join(chunks)
            self.q.put(("done", (raw, raw.decode("utf-8", errors="replace"), None)))
        except Exception as e:
            self.q.put(("done", (b"", "", str(e))))

    def poll(self):
        try:
            while True:
                kind, value = self.q.get_nowait()
                if kind == "data":
                    self.append(value)
                else:
                    self.raw, self.log, error = value
                    self.start.configure(state="normal"); self.save.configure(state="normal")
                    if error:
                        self.status.set("Errore di comunicazione: " + error)
                        self.append("\nERRORE: " + error + "\n")
                    else:
                        self.status.set(f"Controllo terminato: {len(self.raw)} byte acquisiti.")
                        self.append("\n--- ANALISI AUTOMATICA ---\n")
                        for line in analyse(self.log): self.append("• " + line + "\n")
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def save_report(self):
        item = self.choice.get()
        device = self.portmap.get(item, "non selezionata")
        lines = [
            "MI-MINO V5A - RAPPORTO DIAGNOSTICO",
            "Data: " + dt.datetime.now().astimezone().isoformat(),
            "PC: " + platform.platform(),
            "Versione Python/app: " + sys.version.split()[0],
            "Porta: " + device,
            f"Baud: {BAUD}",
            f"Byte acquisiti: {len(self.raw)}",
            "", "RISULTATI:", *["- " + x for x in analyse(self.log)],
            "", "LOG SERIALE:", self.log if self.log else "(nessun dato seriale acquisito)"
        ]
        path = filedialog.asksaveasfilename(title="Salva rapporto diagnostico", defaultextension=".txt",
            initialfile="MI-MINO-diagnostica.txt", filetypes=[("Rapporto testo", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8") as f: f.write("\n".join(lines))
            messagebox.showinfo("MI-MINO", "Rapporto salvato. Allegalo nella chat.")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        import serial
        from serial.tools import list_ports
        print("SELF-TEST OK: pyserial disponibile; modalita' sola lettura.")
        return
    App().mainloop()

if __name__ == "__main__":
    main()
