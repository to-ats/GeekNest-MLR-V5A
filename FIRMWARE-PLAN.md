# Piano tecnico MLR – GeekNest V5A

## Priorità assoluta: banchi di memoria

Internet Radio e streaming audio sono esclusi dal progetto per risparmiare flash/RAM e mantenere le risorse disponibili per il ricevitore. Nessun lavoro su web radio è pianificato.

### Fase 1 – baseline riproducibile (completata)

- Sorgente TinyRadio fissato a un commit.
- Build dedicata ESP32 GeekNest V5A, test host e pacchetto artifact.
- Nessun flash automatico.

### Fase 2 – banchi memoria (in sviluppo)

- Banchi separati Broadcasting e Radioamatori.
- Canali iniziali MW/SW e bande amatoriali 80/40/20/17/15/10 m con LSB/USB.
- Navigazione con tasti laterali.
- Da completare: memorie utente aggiungibili/modificabili/cancellabili, nome personalizzato e salvataggio persistente dopo spegnimento.
- Struttura dati compatta: frequenza, banda, modo e nome breve; evitare allocazioni dinamiche e liste pesanti.

### Fase 3 – affidabilità e usabilità memorie

- Richiamo diretto, scorrimento e selezione banco.
- Protezione da frequenze non valide per la banda/modalità.
- Test di persistenza, ripristino e comportamento con memoria piena.
- Mantenere inalterate le funzioni display e spettro della baseline.

### Fase 4 – ricezione digitale (solo dopo i banchi)

- Verificare percorso audio, buffer, CPU e RAM disponibili.
- Valutare un decoder leggero alla volta. FT8, RTTY, PSK31 e NAVTEX non sono presenti finché non integrati e verificati su segnali reali.

## Funzioni escluse

- Internet Radio, streaming web e riproduzione audio di rete: escluse per risparmiare risorse.
- Televisione via Internet: esclusa.

## Limiti hardware

Il SI4732 non copre in modo continuo 100 kHz–50 MHz. AIR 118–137 MHz usa il mixer SA602 e il Si5351 della V5A. NFM 70–80 MHz non è ancora qualificata come funzione operativa.

## Sicurezza

- Non installare il firmware finché la build MLR non è riuscita e l'artefatto non è verificato.
- Prima di ogni prova fare e verificare il backup completo della flash originale da 4 MiB.
- Non usare l'immagine completa full.bin per un normale aggiornamento applicativo.
