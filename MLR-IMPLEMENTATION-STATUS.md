# Stato implementazione MLR – GeekNest V5A

Aggiornato il 14 dicembre 2026.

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

## Interventi in corso sul branch develop-lw-mw-sw-encoder-digital

- Correzione della scala grafica della sintonia: le tacche principali del righello sono ora calcolate rispetto alla posizione centrale e al numero di scatti, non rispetto al resto della frequenza assoluta. In questo modo la marcatura resta regolare anche cambiando passo.
- Aggiunta sintonia fine SSB a 1 Hz tramite offset BFO SI4732. Il passo SSB predefinito resta 100 Hz; LW/MW/SW in AM restano sulla griglia minima di 1 kHz, perché il driver AM accetta solo frequenze a multipli di 1 kHz. VHF e Air Band non vengono modificati.
- Aggiunti test nativi per il passo SSB a 1 Hz, per l'offset BFO e per il ritorno alla griglia AM da 1 kHz.
- La workflow di build è stata predisposta per eseguire anche la patch e i test su questo branch; la pubblicazione delle Release resta limitata a main. La build va ancora verificata.

## Sensibilità LW/MW/SW: diagnosi prima della modifica RF

La base attuale usa già AGC automatico e soft-mute disattivato come impostazioni iniziali AM; la catena V5A seleziona il percorso diretto per LW/MW e il percorso LNA per SW. Non è stato applicato un aumento indiscriminato del guadagno: potrebbe saturare l'ingresso e peggiorare la ricezione, e il percorso hardware LW/MW non va cambiato senza misure. La sensibilità reale va verificata con segnali noti e misure RSSI/SNR prima di intervenire sul front-end. Parametri VHF e Air Band restano fuori dall'intervento.

## Modi digitali e servizi Internet

Il progetto contiene già il buffer audio circolare e le metriche per verificare il flusso ADC; non sono ancora presenti decoder digitali verificati, configurazione Wi-Fi utente, sincronizzazione NTP, pannello propagazione o pannello meteo. Questi elementi non vanno dichiarati implementati finché non esistono codice integrato, test e prova sulla radio. Il primo passo è attivare in modo controllato la connessione Wi-Fi e NTP, poi validare l'audio continuo e il primo decoder.

## Criteri prima dell'installazione

1. Test sorgente superati e build/package completati.
2. Revisione dei controlli per preservare sintonia libera e comportamento originale.
3. Verifica documentale delle bande V5A e prova hardware prudente.
4. Implementazione e test della schermata digitale/UTC/QTH prima di chiamare il progetto completo.
5. Backup completo e verificato della flash originale da 4 MiB prima di qualsiasi flash.

Non installare ancora alcun BIN: la decodifica FT8/FT4, NTP e mappa QTH non sono attualmente implementati e verificati.
