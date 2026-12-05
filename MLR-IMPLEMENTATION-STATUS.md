# Stato implementazione MLR – GeekNest V5A

Aggiornato il 5 dicembre 2026.

## Requisiti definitivi

- HF con sintonia libera: 1,711–30 MHz, come configurato dal modello upstream TinyRadio V5A; i limiti estesi vanno verificati sull'hardware perché oltrepassano l'intervallo del datasheet breve.
- FM broadcasting con sintonia libera.
- Air Band AM 118–137 MHz già prevista dal firmware upstream per V5A tramite banda convertita SA602/Si5351; resta da verificare la ricezione reale sulla radio concreta. Seek non disponibile; canali 8,33 kHz non supportati.
- Sintonia libera continua LW/MW/SW: 153 kHz–30 MHz (0 MHz non è ricevibile dal SI4732); bande HF radioamatoriali selezionabili tramite banchi rapidi separati per 160, 80, 60, 40, 30, 20, 17, 15, 12 e 10 metri. La selezione rapida non restringe la sintonia continua SW.
- Banchi fissi Broadcasting e Radioamatori, opzionali; nessuna memoria utente.
- Display a colori e analizzatore di spettro audio.
- Esclusi Internet Radio, streaming web e TV.
- Modi digitali prioritari: FT8/FT4; poi CW, RTTY, PSK31, WSPR e NAVTEX se sostenibili.

## Primo modo digitale integrato nella revisione

La branch di revisione aggiunge un decoder RTTY locale ITA2 a 45,45 baud e 170 Hz di shift, con toni audio mark 2125 Hz / space 2295 Hz a 16 kHz. Supporta tabella lettere/cifre, shift FIGS/LTRS e inversione mark/space per USB/LSB. Il testo decodificato viene mostrato nell'area testo principale con etichetta RTTY 45.45.

Attivazione: mettere il fuoco su MODE e tenere premuto l'encoder, oppure inviare il carattere d dalla seriale. Richiede LSB o USB; la selezione di un modo AM/FM lo disattiva. Per il primo collaudo usare USB, filtro SSB adeguato e segnali RTTY 45,45/170 Hz.

Il test nativo genera una trama FSK nota (E, FIGS, 1, LTRS, A) e verifica sia polarità normale sia invertita. Il test C è stato compilato ed eseguito localmente con GCC e ha restituito E1A senza errori di framing. La pipeline GitHub della revisione non è ancora stata eseguita e non è stata fatta una prova sulla V5A fisica: questo non è ancora un decoder certificato per segnali reali.

FT8/FT4, CW, PSK31, WSPR e NAVTEX non sono ancora implementati. FT8/FT4 restano la priorità successiva, ma richiedono benchmark di CPU/RAM e confronto con decoder di riferimento.

## Schermata digitale richiesta

Prima di definire il progetto completo deve essere implementata e testata una schermata che mostri, per ogni stazione realmente decodificata: nominativo, messaggio, paese/entità DXCC, locator Maidenhead, frequenza/banda, modo, SNR, UTC, distanza in km e azimut dal QTH. Nome operatore solo se ottenuto da lookup affidabile. QTH impostabile tramite locator inserito dall'utente. Mappa stazioni e linea giorno/notte desiderate se le risorse grafiche lo consentono.

NTP via Internet deve fornire UTC preciso quando il Wi-Fi è disponibile. Internet non va usato per streaming radio. Se la decodifica FT8/FT4 locale non è sostenibile, valutare un percorso audio/dati verso un dispositivo esterno; non simulare la decodifica.

## Stato del codice e build

Il banco Radioamatori ora contiene dieci richiami rapidi da 160 m a 10 m, con frequenze nominali e modo LSB/USB appropriato; il banco Broadcasting resta separato. Il test nativo dedicato verifica tutte le dieci memorie e il ritorno ciclico. La UI non è ancora collegata al selettore di questi banchi: la sintonia libera resta invariata. La gestione dei tasti in receiver.c sostituisce parte del comportamento originale e richiede revisione: non è ancora provato che encoder, sintonia libera e volume restino corretti.

La build 60 precedente non dimostra il funzionamento hardware. La revisione del 5 dicembre corregge un errore dell'overlay che restringeva indebitamente SW a 2,3–26,1 MHz: il baseline TinyRadio fissato nel progetto supporta 1,711–30 MHz e contiene già la gestione AIR convertita per V5A. La pipeline di questa revisione deve ancora essere eseguita; non è disponibile un nuovo BIN verificato.

## Criteri prima dell'installazione

1. Test sorgente superati e build/package completati.
2. Revisione dei controlli per preservare sintonia libera e comportamento originale.
3. Verifica documentale delle bande V5A e prova hardware prudente.
4. Implementazione e test della schermata digitale/UTC/QTH prima di chiamare il progetto completo.
5. Backup completo e verificato della flash originale da 4 MiB prima di qualsiasi flash.

Non installare ancora un BIN come firmware digitale completo: FT8/FT4, schermata digitale, NTP e mappa QTH non sono ancora implementati e verificati. Il percorso audio/FIFO da solo non decodifica alcun modo.
