import hashlib
import os
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from contextlib import redirect_stdout, redirect_stderr
import esptool
from serial.tools import list_ports

FLASH_SIZE = 0x400000
events = queue.Queue()

class QueueWriter:
    def write(self, text):
        if text.strip(): events.put(("log", text.rstrip()))
    def flush(self): pass

class RestoreApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TO-ATS | GeekNest V5A - Ripristino backup")
        self.geometry("660x455")
        self.resizable(False, False)
        self.running = False
        ttk.Label(self, text="RIPRISTINO BACKUP GEEKNEST V5A", font=("Segoe UI", 16, "bold")).pack(pady=(18, 5))
        ttk.Label(self, text="Scrive sulla radio una copia flash completa da 4 MiB.", foreground="#9b2525").pack(pady=(0, 15))

        row=ttk.Frame(self); row.pack(fill="x", padx=22, pady=5)
        ttk.Label(row,text="Porta USB / COM:",width=17).pack(side="left")
        self.port=tk.StringVar()
        self.ports=ttk.Combobox(row,textvariable=self.port,width=18,state="readonly")
        self.ports.pack(side="left")
        ttk.Button(row,text="Aggiorna",command=self.refresh_ports).pack(side="left",padx=8)

        row=ttk.Frame(self); row.pack(fill="x", padx=22, pady=8)
        ttk.Label(row,text="Backup .bin:",width=17).pack(side="left")
        self.file=tk.StringVar()
        ttk.Entry(row,textvariable=self.file,width=51).pack(side="left")
        ttk.Button(row,text="Sfoglia",command=self.choose_file).pack(side="left",padx=6)

        self.info=tk.StringVar(value="Seleziona un backup completo da 4.194.304 byte.")
        ttk.Label(self,textvariable=self.info,wraplength=600).pack(padx=22,pady=8)
        ttk.Label(self,text="ATTENZIONE: il contenuto attuale della flash verrà sovrascritto.\nUsare soltanto un backup della stessa radio e dello stesso modello.",justify="center",foreground="#9b2525").pack(pady=8)
        self.start=ttk.Button(self,text="VERIFICA E RIPRISTINA",command=self.start_restore)
        self.start.pack(pady=6)
        self.status=tk.StringVar(value="Pronto")
        ttk.Label(self,textvariable=self.status).pack(pady=4)
        self.log=tk.Text(self,height=10,width=76,state="disabled",font=("Consolas",9))
        self.log.pack(padx=16,pady=8)
        self.refresh_ports()
        self.after(150,self.poll)

    def refresh_ports(self):
        found=[p.device for p in list_ports.comports()]
        self.ports["values"]=found
        self.port.set("COM12" if "COM12" in found else (found[0] if found else ""))
        self.write_log("Porte rilevate: "+(", ".join(found) if found else "nessuna"))

    def choose_file(self):
        p=filedialog.askopenfilename(filetypes=[("Backup flash ESP32","*.bin"),("Tutti i file","*.*")])
        if p:
            self.file.set(p)
            try:
                size=os.path.getsize(p)
                digest=hashlib.sha256(Path(p).read_bytes()).hexdigest()
                self.info.set(f"Dimensione: {size:,} byte | SHA256: {digest}")
            except OSError as e: self.info.set(f"Impossibile leggere il file: {e}")

    def write_log(self,msg):
        self.log.configure(state="normal"); self.log.insert("end",msg+"\n"); self.log.see("end"); self.log.configure(state="disabled")

    def start_restore(self):
        if self.running: return
        port,path=self.port.get(),self.file.get().strip()
        if not port:
            messagebox.showerror("Porta assente","Collega la radio e seleziona la porta COM."); return
        if not path or not os.path.isfile(path):
            messagebox.showerror("Backup assente","Seleziona un file .bin esistente."); return
        size=os.path.getsize(path)
        if size!=FLASH_SIZE:
            messagebox.showerror("Dimensione non valida",f"Il backup deve essere esattamente {FLASH_SIZE:,} byte. Il file selezionato è {size:,} byte."); return
        digest=hashlib.sha256(Path(path).read_bytes()).hexdigest()
        if not messagebox.askyesno("Prima conferma",f"Backup selezionato:\n{path}\n\nDimensione: {size:,} byte\nSHA256: {digest}\n\nLa flash della radio verrà sovrascritta completamente. Continuare?"): return
        if not messagebox.askyesno("Conferma finale","ULTIMA CONFERMA\n\nProcedere solo se questo backup proviene proprio da questa radio GeekNest V5A ESP32 con flash 4 MiB.\n\nAvviare il ripristino?"): return
        self.running=True; self.start.configure(state="disabled"); self.status.set("Ripristino in corso: non scollegare la radio...")
        threading.Thread(target=self.worker,args=(port,path,digest),daemon=True).start()

    def worker(self,port,path,digest):
        try:
            args=["--chip","esp32","--port",port,"--baud","115200","--before","default_reset","--after","hard_reset","write_flash","--verify","--flash_mode","keep","--flash_freq","keep","--flash_size","detect","0x0",path]
            writer=QueueWriter()
            with redirect_stdout(writer),redirect_stderr(writer):
                try: esptool.main(args)
                except SystemExit as exc:
                    if exc.code not in (0,None): raise RuntimeError(f"esptool terminato con codice {exc.code}")
            events.put(("done",f"Ripristino completato e verifica eseguita.\nDimensione: {FLASH_SIZE:,} byte\nSHA256: {digest}\nAttendi il riavvio della radio."))
        except Exception as exc: events.put(("error",str(exc)))

    def poll(self):
        try:
            while True:
                kind,msg=events.get_nowait()
                if kind=="log": self.write_log(msg)
                elif kind=="done":
                    self.running=False; self.start.configure(state="normal"); self.status.set("Ripristino completato")
                    self.write_log(msg); messagebox.showinfo("Operazione completata",msg)
                elif kind=="error":
                    self.running=False; self.start.configure(state="normal"); self.status.set("Ripristino non riuscito")
                    self.write_log("ERRORE: "+msg); messagebox.showerror("Ripristino non riuscito",msg)
        except queue.Empty: pass
        self.after(150,self.poll)

if __name__=="__main__": RestoreApp().mainloop()
