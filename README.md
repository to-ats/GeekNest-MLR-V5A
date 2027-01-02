# GeekNest MLR V5A

Firmware personalizzato per GeekNest V5A, con priorità alla ricezione multibanda e alla sintonia libera.

## Obiettivi

- Conservare la base TinyRadio V5A: display a colori, temi, analizzatore di spettro audio e ricezione SI4732.
- Sintonia libera HF fino al limite effettivo del SI4732-A10 (2,3–26,1 MHz), nei limiti effettivi del circuito e del chip.
- Ricezione FM broadcasting con sintonia libera.
- Ricezione Air Band AM 118–137 MHz tramite la catena hardware V5A, da verificare sulla radio.
- Banchi fissi broadcasting e radioamatoriali come scorciatoie facoltative, senza sostituire la sintonia continua.
- Valutare i modi digitali in una fase successiva, dopo aver verificato risorse e percorso audio.

## Memorie preimpostate

I banchi sono elenchi fissi integrati nel firmware:
- Broadcasting: onde medie e onde corte.
- Radioamatori: bande HF con frequenze e modi appropriati.

Non sono previste memorie personalizzabili dall'utente. La sintonia libera deve rimanere sempre disponibile.

## Funzioni escluse

Internet Radio, streaming audio via Internet e TV via Internet sono esclusi per risparmiare flash/RAM e mantenere le risorse disponibili per la ricezione.

## Stato

La prima build MLR è stata completata con successo su GitHub Actions, ma la sintonia libera, FM e Air Band devono ancora essere controllate nel codice e provate sulla radio reale. Una compilazione riuscita non garantisce da sola il funzionamento hardware.

- [Stato implementazione](MLR-IMPLEMENTATION-STATUS.md)
- [Piano tecnico](FIRMWARE-PLAN.md)

## Limiti hardware

La copertura effettiva dipende dalla catena RF e dalla configurazione SI4732 della V5A. Il SI4732-A10 documenta SW 2,3–26,1 MHz, AM 520–1710 kHz e LW 153–279 kHz; non offre copertura continua universale da 100 kHz a 50 MHz. Air Band 118–137 MHz utilizza la catena SA602/Si5351. Non dichiarare frequenze o modi non verificati.

## Installazione e sicurezza

Prima di qualsiasi prova fare e verificare un backup completo della flash originale da 4 MiB. Non usare l'immagine full-flash per un normale aggiornamento applicativo. Non installare un BIN finché l'artefatto non è verificato e le funzioni richieste non sono state controllate.

## Nota build di recupero 0.6.0

La build di recupero isola temporaneamente la lettura della tensione batteria perché la lettura ADC1 condivide la risorsa con il campionamento audio I2S e costituisce un punto di arresto sospetto durante l'avvio. Il valore batteria viene quindi segnalato come non disponibile in questa build. Sono presenti marcatori seriali per distinguere le fasi RTC, display, UI, batteria e avvio radio. La catena RF AIR, il mixer SA602, il Si5351, l'IF 10,7 MHz e FM/RDS non sono modificati da questa correzione.
