# GeekNest MLR V5A

Firmware personalizzato per GeekNest V5A, con priorità alla ricezione multibanda e alla sintonia libera.

## Obiettivi

- Conservare la base TinyRadio V5A: display a colori, temi, analizzatore di spettro audio e ricezione SI4732.
- Sintonia libera HF 1,711–30 MHz secondo il modello upstream TinyRadio V5A; il tratto oltre 2,3–26,1 MHz è fuori dall'intervallo indicato nel datasheet breve SI4732-A10 e va verificato sulla radio.
- Ricezione FM broadcasting con sintonia libera.
- Ricezione Air Band AM 118–137 MHz tramite la catena hardware V5A, da verificare sulla radio.
- Banchi fissi broadcasting e radioamatoriali come scorciatoie facoltative, senza sostituire la sintonia continua.
- Primo decoder locale RTTY 45,45 baud / shift 170 Hz con visualizzazione testo, in revisione; FT8/FT4 e gli altri modi restano da integrare.

## Memorie preimpostate

I banchi sono elenchi fissi integrati nel firmware:
- Broadcasting: onde medie e onde corte.
- Radioamatori: bande HF con frequenze e modi appropriati.

Non sono previste memorie personalizzabili dall'utente. La sintonia libera deve rimanere sempre disponibile.

## Funzioni escluse

Internet Radio, streaming audio via Internet e TV via Internet sono esclusi per risparmiare flash/RAM e mantenere le risorse disponibili per la ricezione.

## Stato

La build 60 precedente è riuscita su GitHub Actions. La revisione corrente corregge HF 1,711–30 MHz e integra il primo decoder RTTY con test FSK sintetico; la CI di questa revisione e le prove hardware HF/AIR/RTTY sono ancora pendenti. Una compilazione riuscita non garantisce da sola il funzionamento hardware.

- [Stato implementazione](MLR-IMPLEMENTATION-STATUS.md)
- [Piano tecnico](FIRMWARE-PLAN.md)

## Limiti hardware

Il modello upstream TinyRadio usa SW 1,711–30 MHz, oltre l'intervallo 2,3–26,1 MHz riportato nel datasheet breve del SI4732-A10: i limiti estesi vanno collaudati sulla radio, non garantiti dal solo datasheet. AIR 118–137 MHz è una banda convertita della V5A: LNA + SA602 + oscillatore Si5351, con SI4732 a IF fissa 10,7 MHz in AM. La ricerca automatica non è disponibile in AIR e i canali 8,33 kHz non sono supportati.

## Installazione e sicurezza

Prima di qualsiasi prova fare e verificare un backup completo della flash originale da 4 MiB. Non usare l'immagine full-flash per un normale aggiornamento applicativo. Non installare un BIN finché l'artefatto non è verificato e le funzioni richieste non sono state controllate.


## Espansione VHF in studio

È stato aggiunto un pianificatore isolato per conversione a IF 10,7 MHz su 70–80 e 144–146 MHz. Non abilita ancora la ricezione VHF: richiede collaudo di Si5351, SA602 e filtri RF. La SSB è candidata ma non verificata; la NFM richiede un demodulatore IF dedicato. Vedi [piano di espansione VHF](VHF-EXPANSION-PLAN.md).
