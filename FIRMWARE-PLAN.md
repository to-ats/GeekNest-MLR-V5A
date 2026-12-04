# Piano tecnico MLR – GeekNest V5A

## Obiettivo

Firmware radio-first per GeekNest V5A, basato su TinyRadio e SI4732-A10. Priorità a ricezione, sintonia libera, display a colori e successiva integrazione digitale.

## Funzioni radio

- HF continua 2,3–26,1 MHz, limite previsto dal SI4732-A10; non promettere 30 MHz senza hardware aggiuntivo.
- FM broadcasting con sintonia libera.
- Air Band AM 118–137 MHz tramite catena V5A SA602/Si5351, da verificare sulla scheda concreta.
- Banchi fissi Broadcasting e Radioamatori come scorciatoie opzionali; nessuna gestione di memorie utente.
- Analizzatore di spettro audio e display multicolore.
- Nessuna Internet Radio, streaming web o TV.

## Modi digitali: requisito prioritario

Non dichiarare il progetto completo e non distribuire un firmware finale finché non esiste una schermata digitale concreta e testata. Ordine di lavoro:
1. Percorso audio stabile dal ricevitore all'ESP32-S3 e misurazione di CPU/RAM.
2. Orologio UTC preciso tramite NTP quando è disponibile Wi-Fi/Internet; prevedere mantenimento/avviso quando offline.
3. Decodifica e visualizzazione FT8/FT4 come prima priorità, solo se le risorse reali lo consentono; altrimenti trasferimento audio/dati a un dispositivo esterno senza fingere una decodifica locale.
4. Valutare successivamente CW, RTTY, PSK31, WSPR e NAVTEX, un decoder alla volta.
5. Schermata ispirata alle funzioni informative Diamond: nominativo, messaggio decodificato, paese/entità DXCC, locator Maidenhead, frequenza/banda, modo, SNR, UTC, distanza in km e azimut dal QTH, più mappa delle stazioni e linea giorno/notte se memoria e grafica lo consentono.
6. Impostazione del QTH mediante locator Maidenhead inserito dall'utente. Non inventare nome operatore: mostrarlo solo quando disponibile da un servizio di lookup affidabile e con connessione.

Internet è ammesso per NTP e lookup/informazioni ausiliarie, non per radio streaming. Una mappa o una tabella con dati inventati/non decodificati non soddisfa il requisito.

## Fasi e criteri di completamento

- Fase A: compilazione riproducibile e test automatici.
- Fase B: sintonia libera, encoder/tasti originali, bande HF/FM/Air e banchi verificati nel codice e sulla radio.
- Fase C: audio, NTP e schermata digitale; FT8/FT4 deve essere provato con segnali/campioni reali e confronto dei risultati.
- Fase D: ulteriori decoder e mappa QTH.

Un artifact compilato non equivale a firmware funzionante sulla radio. Non autorizzare il flash finché i test non sono superati e il backup flash originale da 4 MiB non è stato fatto e verificato. Per aggiornamento applicativo non usare full.bin.
