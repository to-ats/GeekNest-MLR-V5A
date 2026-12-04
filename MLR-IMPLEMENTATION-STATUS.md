# Stato implementazione MLR – GeekNest V5A

Aggiornato il 4 dicembre 2026.

## Modifica MLR inserita nel sorgente

È stato aggiunto un primo modulo di banchi canali preimpostati, applicato automaticamente al sorgente TinyRadio bloccato a un commit noto.

- Banco Broadcasting: onde medie e frequenze di radiodiffusione in onde corte.
- Banco Radioamatori: canali indicativi 80, 40, 20, 17, 15 e 10 metri con LSB/USB.
- Comandi: il tasto A cambia il controllo selezionato. Con BAND selezionato, i tasti laterali B/C cambiano banco. Con FREQUENCY selezionato, B/C scorrono i canali del banco. Negli altri controlli B/C mantengono la regolazione volume.
- Le frequenze sono valori preimpostati indicativi; non garantiscono che una trasmissione sia attiva.
- Il banco è per ora una lista integrata nel firmware, non una memoria utente modificabile. Il banco selezionato non è ancora conservato dopo lo spegnimento.

## Verifica build

La pipeline applica il modulo al sorgente upstream prima di eseguire test e compilazione V5A. Il primo tentativo dell'overlay è fallito per un errore nello script di applicazione; lo script è stato corretto. La build della revisione corretta deve terminare con esito positivo prima che il BIN venga distribuito.

## Funzioni non ancora implementate

- Memorie utente modificabili e salvataggio dei banchi personalizzati.
- Decoder digitali (FT8, RTTY, PSK31, NAVTEX).
- Internet Radio: richiede prima la verifica del percorso audio ESP32 verso l'amplificatore.
- Meteo e propagazione.
- NFM 70–80 MHz e copertura continua 100 kHz–50 MHz: non supportate/qualificate dalla baseline SI4732.

## Sicurezza

Non installare alcun BIN finché la build MLR non è riuscita e il pacchetto applicativo non è stato identificato e verificato per la V5A. Fare prima un backup completo della flash originale. Non usare il file full-flash per un normale aggiornamento applicativo.
