# Piano tecnico MLR – GeekNest V5A

## Stato al 4 dicembre 2026

- Baseline TinyRadio V5A compilata con successo.
- Primo modulo MLR di banchi preimpostati Broadcasting e Radioamatori aggiunto e collegato ai tasti laterali.
- La build MLR aggiornata è in verifica automatica; non distribuire il BIN prima dell'esito positivo.
- Dettagli: [MLR-IMPLEMENTATION-STATUS.md](MLR-IMPLEMENTATION-STATUS.md).

## Fase 1 – baseline riproducibile (completata)

- Sorgente TinyRadio fissato a un commit.
- Build dedicata ESP32 GeekNest V5A, test host e pacchetto artifact.
- Nessun flash automatico.

## Fase 2 – banchi di canali (prima versione in verifica)

- Broadcasting: MW e canali SW selezionati.
- Radioamatori: canali indicativi 80/40/20/17/15/10 m con LSB/USB.
- Controllo con tasti laterali B/C: selezione banco quando è selezionato BAND; selezione canale quando è selezionato FREQUENCY.
- Da completare: memorie personalizzate, aggiunta/modifica/cancellazione e persistenza dopo spegnimento.

## Fase 3 – ricezione digitale

- Verificare campionamento audio continuo e stabilità dei buffer.
- Misurare risorse CPU/RAM disponibili.
- Sviluppare un decoder alla volta. FT8, RTTY, PSK31 e NAVTEX non sono disponibili finché non integrati e verificati su segnali reali.

## Fase 4 – Internet Radio e strumenti connessi

- Internet Radio separata dalla ricezione SI4732.
- La V5A documenta il percorso audio analogico SI4732 → amplificatore; non è ancora dimostrato un percorso ESP32 → amplificatore.
- Meteo e propagazione saranno strumenti opzionali, attivi solo con rete disponibile.

## Limiti di frequenza

Il SI4732 non copre in modo continuo 100 kHz–50 MHz. AIR 118–137 MHz usa il mixer SA602 e il Si5351 della V5A. NFM 70–80 MHz non è ancora qualificata come funzione operativa.

## Sicurezza

- Non installare il firmware finché la build MLR non è riuscita e l'artefatto non è verificato.
- Prima di ogni prova fare e verificare il backup completo della flash originale da 4 MiB.
- Non usare l'immagine completa full.bin per un normale aggiornamento applicativo.
