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

La build del branch `develop-lw-mw-sw-encoder-digital`, commit `399c4260e3fe0bea0e635b2737ea9b3480030999`, è stata completata con esito positivo il 14 dicembre 2026 (GitHub Actions run 49415053396). Sono passati patch, test sorgente, compilazione/package e verifica immagine/layout flash. L'artefatto include firmware applicativo da 1.024.736 byte, immagine completa da 4 MiB e pacchetto multi-file. SHA-256 firmware applicativo: `4e8b5fe480235d3d4aa5f37ca9e05e7bb8f03bcb30673d1e34fb11afa0f40b70`. Build automatica riuscita non equivale a prova sulla radio fisica. Il pacchetto riporta `dirty: true`: il binario è quello costruito dalla pipeline con le patch locali; l'archivio sorgente allegato non rappresenta da solo tutte le modifiche locali.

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
5. Prima del flash deve essere disponibile una copia completa e verificata della flash originale da 4 MiB. L'installer Windows può rendere facoltativa la creazione del backup durante ogni aggiornamento, se l'utente dichiara di possederne già uno; il backup resta raccomandato prima della prima installazione e dopo modifiche hardware/firmware significative. Saltare il backup non impedisce la sovrascrittura della memoria.

L'interfaccia Windows “GeekNest V5A - Installazione assistita” non è inclusa in questo repository: qui è disponibile soltanto il firmware e la documentazione di flashing. Per modificare la stessa applicazione esistente occorre il relativo sorgente Python/progetto. Non installare ancora alcun BIN finché non è stata eseguita una prova hardware controllata; la decodifica FT8/FT4, NTP e mappa QTH non sono attualmente implementati e verificati.
