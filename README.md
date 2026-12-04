# GeekNest MLR V5A

Repository di lavoro per il firmware personalizzato della radio GeekNest V5A.

## Stato del progetto

- Base tecnica individuata: [lsongdev/tinyradio](https://github.com/lsongdev/tinyradio), compatibile con la scheda GeekNest V5A.
- Build V5A: sperimentale; il progetto upstream dichiara verificati display, encoder, tasti laterali, FM, memorie, accensione/spegnimento, spettro audio e sensori temperatura/umidità.
- Questa repository contiene una procedura automatica che scarica una revisione precisa del sorgente, esegue i test e compila **solo** il firmware V5A.
- Il primo risultato della procedura è un firmware di base, non ancora la personalizzazione MLR concordata.

## Come ottenere il file compilato

1. Aprire la scheda **Actions** di questa repository.
2. Selezionare **Build GeekNest V5A firmware**.
3. Premere **Run workflow**.
4. Al termine, aprire la relativa esecuzione e scaricare l'artefatto `GeekNest-V5A-baseline-...`.

L'artefatto contiene il firmware e i file d'installazione generati dal progetto sorgente. **Non installarlo ancora sulla radio principale:** prima dobbiamo controllare il risultato e verificare il backup completo della flash originale.

## Personalizzazione MLR prevista

Priorità concordate: interfaccia a colori migliorata, spettro audio, ricezione SI4732, banchi di memoria per bande radioamatoriali e broadcasting, strumenti meteo/propagazione leggeri. Internet Radio deve restare separata dalla ricezione SI4732.

Le funzioni di decodifica digitale (FT8, RTTY, PSK31, NAVTEX ecc.) non sono incluse nella base TinyRadio: richiedono un progetto separato di elaborazione audio e vanno valutate rispetto alle risorse dell'ESP32 e al percorso audio effettivo della V5A.

## Limiti hardware da rispettare

Il SI4732 non offre una copertura continua 100 kHz–50 MHz. La documentazione hardware del progetto riporta LW 153–279 kHz, MW 520–1710 kHz, SW nominale 2.3–26.1 MHz e FM 64–108 MHz. La ricezione AIR 118–137 MHz della V5A usa invece il mixer e l'oscillatore locali presenti sulla scheda. Non dichiareremo bande non realmente supportate.

## Sorgente e licenze

La base è fissata al commit `21f9b52bfa57de85717beb8728c41059d63e1d4c` di TinyRadio. Consultare il progetto originale per licenza MIT, patch SSB, dipendenze e avvertenze hardware.
