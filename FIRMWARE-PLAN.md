# Piano tecnico MLR – GeekNest V5A

## Stato verificato al 4 dicembre 2026

- La pipeline di compilazione V5A e riuscita e ha prodotto un pacchetto baseline TinyRadio.
- La baseline comprende gia display a colori con cinque temi, spettro audio, sintonia multibanda, memorie di sintonia per banda, RTC e sensore ambientale.
- Non e ancora la versione MLR personalizzata.
- La verifica tecnica dettagliata e in [MLR-IMPLEMENTATION-STATUS.md](MLR-IMPLEMENTATION-STATUS.md).

## Fase 1 – baseline riproducibile (completata)

- Sorgente TinyRadio upstream fissato al commit 21f9b52bfa57de85717beb8728c41059d63e1d4c.
- Compilazione mirata per ESP32 classico della GeekNest V5A.
- Test host e pacchetto generati da GitHub Actions.
- Nessun flash automatico e nessuna modifica alla radio.

## Fase 2 – personalizzazione MLR

1. Conservare UI, spettro e logica SI4732 funzionanti.
2. Aggiungere banchi di canali nominati e separati: broadcasting, radioamatori e servizi. Ogni voce deve salvare frequenza e modo e rispettare i limiti reali del ricevitore.
3. Integrare una schermata di navigazione semplice per selezionare ricevitore e banchi.
4. Non modificare la gestione alimentazione, i pin o i driver del front-end senza test specifici sulla V5A.

## Fase 3 – ricezione digitale

- Verificare campionamento audio continuo e stabilita dei buffer.
- Misurare risorse CPU/RAM disponibili sulla V5A.
- Sviluppare e testare un decoder alla volta. FT8, RTTY, PSK31 e NAVTEX non sono presenti nella baseline e non vanno indicati come disponibili finche non sono integrati e verificati su segnali reali.

## Fase 4 – Internet Radio e strumenti connessi

- Internet Radio deve essere una modalita separata dal ricevitore SI4732.
- La V5A documenta il percorso audio analogico SI4732 → amplificatore; non e ancora dimostrato un percorso ESP32 → amplificatore. Verificare schema e punti di collegamento prima di implementare lo streaming; potrebbe servire una piccola modifica hardware.
- Meteo e propagazione saranno strumenti opzionali, attivi solo con rete disponibile.

## Limiti di frequenza

Il SI4732 non copre in modo continuo 100 kHz–50 MHz. AIR 118–137 MHz usa il mixer SA602 e il Si5351 della V5A. La modalita NFM e l'uso 70–80 MHz non sono ancora qualificati come funzioni operative.

## Sicurezza

- Non installare la baseline come firmware MLR finale.
- Prima di ogni prova verificare il backup completo della flash originale da 4 MiB.
- Non usare l'immagine completa `full.bin` per un normale aggiornamento applicativo.
- Preferire test su banco, controlli hash e verifica della build prima di qualsiasi scrittura sulla radio.
