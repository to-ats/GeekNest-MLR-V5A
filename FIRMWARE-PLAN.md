# Piano tecnico MLR – GeekNest V5A

## Fase 1 – baseline riproducibile
- Sorgente TinyRadio upstream fissato al commit 21f9b52bfa57de85717beb8728c41059d63e1d4c.
- Compilazione mirata per ESP32 classico della GeekNest V5A (ambiente PlatformIO v5a).
- Test host e pacchetto installabile generati da GitHub Actions.
- Nessun flash automatico e nessuna modifica alla radio.

## Fase 2 – personalizzazione UI e funzioni
- Conservare la UI e la logica SI4732 funzionanti come base.
- Migliorare schermata multicolore e spettro audio senza aumentare inutilmente l'uso RAM.
- Aggiungere banchi di memoria per broadcasting e frequenze radioamatoriali.
- Separare in modo netto la modalità Internet Radio dalla ricezione SI4732.
- Valutare meteo e propagazione come strumenti leggeri, con rete disponibile.

## Fase 3 – audio digitale
La base TinyRadio non decodifica FT8, RTTY, PSK31, NAVTEX o altri modi digitali. Prima di implementare occorre verificare il punto di prelievo audio, la possibilità di campionamento continuo e la memoria/CPU realmente disponibili. Non promettere decodifica completa finché non è stata provata.

## Limiti di frequenza
Il SI4732 non copre in modo continuo 100 kHz–50 MHz. I limiti nominali documentati per il chip sono LW 153–279 kHz, MW 520–1710 kHz, SW 2.3–26.1 MHz e FM 64–108 MHz. La V5A aggiunge AIR 118–137 MHz tramite mixer SA602 e Si5351, non tramite una banda nativa SI4732. Ogni estensione deve essere qualificata come sperimentale e verificata sul banco.

## Sicurezza
- Non installare il firmware sperimentale prima di avere un backup verificato della flash originale da 4 MiB.
- Non usare l'immagine completa `full.bin` per un normale aggiornamento applicativo.
- Preferire test su banco e verifica dei file/hash prima di qualsiasi scrittura sulla radio.
