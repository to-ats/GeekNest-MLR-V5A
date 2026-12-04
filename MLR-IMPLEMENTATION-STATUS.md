# Stato implementazione MLR – GeekNest V5A

Aggiornato il 4 dicembre 2026.

## Requisiti definitivi

- HF con sintonia libera: 2,3–26,1 MHz, limite SI4732-A10.
- FM broadcasting con sintonia libera.
- Air Band AM 118–137 MHz tramite catena V5A SA602/Si5351, ancora da verificare sulla radio concreta.
- Banchi fissi Broadcasting e Radioamatori, opzionali; nessuna memoria utente.
- Display a colori e analizzatore di spettro audio.
- Esclusi Internet Radio, streaming web e TV.
- Modi digitali prioritari: FT8/FT4; poi CW, RTTY, PSK31, WSPR e NAVTEX se sostenibili.

## Schermata digitale richiesta

Prima di definire il progetto completo deve essere implementata e testata una schermata che mostri, per ogni stazione realmente decodificata: nominativo, messaggio, paese/entità DXCC, locator Maidenhead, frequenza/banda, modo, SNR, UTC, distanza in km e azimut dal QTH. Nome operatore solo se ottenuto da lookup affidabile. QTH impostabile tramite locator inserito dall'utente. Mappa stazioni e linea giorno/notte desiderate se le risorse grafiche lo consentono.

NTP via Internet deve fornire UTC preciso quando il Wi-Fi è disponibile. Internet non va usato per streaming radio. Se la decodifica FT8/FT4 locale non è sostenibile, valutare un percorso audio/dati verso un dispositivo esterno; non simulare la decodifica.

## Stato del codice e build

È presente un primo modulo di banchi fissi Broadcasting e Radioamatori. La gestione dei tasti in receiver.c sostituisce parte del comportamento originale e richiede revisione: non è ancora provato che encoder, sintonia libera e volume restino corretti.

La precedente build MLR run 47310792967 era riuscita, ma non dimostra il funzionamento hardware. La successiva run 47313460872 è fallita nei test sorgente; il packaging è stato saltato. È stata corretta la patch automatica dei test per allineare i limiti a 26,1 MHz e avviata una nuova build.

## Criteri prima dell'installazione

1. Test sorgente superati e build/package completati.
2. Revisione dei controlli per preservare sintonia libera e comportamento originale.
3. Verifica documentale delle bande V5A e prova hardware prudente.
4. Implementazione e test della schermata digitale/UTC/QTH prima di chiamare il progetto completo.
5. Backup completo e verificato della flash originale da 4 MiB prima di qualsiasi flash.

Non installare ancora alcun BIN: la decodifica FT8/FT4, NTP e mappa QTH non sono attualmente implementati e verificati.
