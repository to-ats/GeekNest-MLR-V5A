# Stato implementazione MLR – GeekNest V5A

Aggiornato il 4 dicembre 2026.

## Modifica MLR inserita

È stato aggiunto un primo modulo di banchi canali preimpostati:
- Broadcasting: onde medie e frequenze di radiodiffusione in onde corte.
- Radioamatori: canali indicativi 80, 40, 20, 17, 15 e 10 metri con LSB/USB.
- Tasto A cambia il controllo selezionato. Con BAND selezionato, B/C cambiano banco. Con FREQUENCY selezionato, B/C scorrono i canali. Negli altri controlli B/C regolano il volume.
- Le frequenze sono valori preimpostati indicativi.
- Non è ancora un archivio utente modificabile né persistente.

## Verifica build

La personalizzazione è applicata al sorgente TinyRadio prima dei test e della compilazione V5A. I test sorgente sono riusciti, ma la compilazione V5A è fallita per un errore di sintassi nel modulo MLR (sequenza di newline scritta letteralmente). Il sorgente è stato corretto nel commit successivo; la nuova build deve essere verificata prima di distribuire un BIN.

## Priorità successive

1. Confermare compilazione V5A della correzione.
2. Implementare memorie personalizzabili e persistenti con struttura dati compatta.
3. Aggiungere più banchi e gestione semplice.
4. Solo dopo, valutare decoder digitali leggeri in base alle risorse disponibili.

## Esclusioni

Internet Radio, streaming web e TV via Internet sono esclusi per ridurre uso di flash/RAM e lasciare risorse alla ricezione.

## Limiti e sicurezza

Il SI4732 non offre copertura continua 100 kHz–50 MHz; NFM 70–80 MHz non è ancora verificata. Non installare alcun BIN finché la build MLR non è riuscita e il pacchetto applicativo non è verificato per V5A. Prima di ogni prova fare un backup completo della flash originale. Non usare full.bin per un normale aggiornamento.
