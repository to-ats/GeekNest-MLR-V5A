# Revisione digitale e strumenti di stazione — GeekNest V5A MLR

Stato: specifica di integrazione; non dichiarare FT8/FT4 o mappe live operative finché non superano i test hardware descritti qui.

## Priorità di progetto

1. Preservare ricezione analogica, sintonia libera, encoder, tasti, volume/mute, AGC/ATT, filtri e spettro.
2. Rendere affidabile il flusso audio locale a 16 kHz, senza bloccare il loop UI o la lettura batteria.
3. Aggiungere UTC/NTP e configurazione QTH tramite locator Maidenhead inserito dall'utente.
4. Provare FT8 e FT4 su campioni audio di riferimento e poi sull'audio reale della radio.
5. Solo dopo, aggiungere mappa DX, propagazione e meteo come pannelli indipendenti e non bloccanti.
6. Dopo il primo decoder RTTY, valutare CW come decoder locale leggero; poi PSK31, WSPR e NAVTEX uno alla volta.

## Stato reale rilevato nel repository

- La base V5A è ESP32 classico; la configurazione attuale non abilita PSRAM.
- Il percorso audio previsto dalla scheda è SI4732 LOUT analogico -> rete audio originale -> GPIO34 / ADC1_CH6 -> I2S0 DMA a 16 kHz.
- Il repository aggiunge un task di acquisizione e un FIFO circolare da 4096 campioni (circa 256 ms a 16 kHz), con contatore di overrun.
- Sono presenti metriche RMS/picco/clipping e funzioni Maidenhead/distanza/azimut.
- I banchi Broadcasting/Radioamatori sono collegati al campo STEP dall'overlay: pressione lunga entra nei preset, rotazione scorre i canali, pressione lunga alterna banco e pressione breve esce. La logica è compilata e i preset sono coperti da test nativo; la sequenza encoder/sintonia/volume va ancora verificata sulla radio fisica.
- La revisione integra il primo decoder RTTY ITA2 45,45 baud / 170 Hz e collega il testo all'area principale della UI. Il test FSK sintetico copre lettere/cifre e polarità normale/invertita; la CI della revisione è passata il 5 dicembre 2026, mentre la prova hardware resta pendente. FT8/FT4, CW, PSK31, WSPR, NAVTEX, NTP, meteo, propagazione e mappa DX non sono ancora integrati.
- La presenza di un FIFO o di calcoli Maidenhead non equivale a ricezione digitale completa.
- Il baseline TinyRadio fissato nel workflow abilita già AIR sulla V5A (`BOARD_HAS_AIR`): banda convertita 118–137 MHz AM, con LNA, SA602 e Si5351 CLK0 a RF − 10,7 MHz e SI4732 in AM a IF fissa 10,7 MHz. Seek non segue il convertitore; la spaziatura 8,33 kHz non è supportata.
- Il modello upstream definisce SW 1,711–30 MHz. Il datasheet breve SI4732-A10 riporta 2,3–26,1 MHz: l'estensione usata dal firmware deve essere verificata sulla radio e non va presentata come garanzia del datasheet.

## Correzione della suite test

Il test audio-metrics esisteva ma lo script di overlay lo copiava nel progetto upstream senza aggiungerlo alla suite nativa. La correzione in questa revisione lo inserisce dopo il test del FIFO, in modo idempotente. Il test deve apparire nei log CI come:

`audio metrics tests passed`

Il test è stato incluso nella suite CI della revisione e il job del 5 dicembre 2026 si è concluso con successo. La prova hardware resta necessaria.

## FT8/FT4: percorso di validazione

- Conservare i campioni ADC originali a 12 bit unsigned; rimuovere offset DC, applicare finestra e conversione numerica solo in uno stadio DSP dedicato.
- Verificare frequenza di campionamento reale e continuità con contatore di blocchi, overrun e timestamp monotono.
- Il decoder FT8 lavora su slot temporali UTC da 15 secondi; la sincronizzazione NTP deve essere controllata e la qualità dell'orologio deve essere mostrata.
- Se il decoder richiede 12 kHz, implementare un resampler con test numerici e anti-aliasing; non cambiare semplicemente l'etichetta da 16 a 12 kHz.
- Prima prova: WAV/campioni di test noti, confrontando nominativo, messaggio, frequenza audio, SNR e timestamp con un decoder desktop di riferimento.
- Seconda prova: audio continuo ricevuto dalla V5A per almeno 30 minuti, verificando che il flusso non perda blocchi e che l'interfaccia resti reattiva.
- Non mostrare messaggi simulati, spot Internet o nominativi non realmente decodificati come se fossero ricevuti.
- Valutare il porting C di un decoder FT8 su ESP32 classico con misure di tempo di decodifica, heap minimo e stack; un progetto per ESP32-S3 non è automaticamente compatibile con ESP32 classico. Se il budget non basta, predisporre audio USB/Wi-Fi verso PC o telefono senza dichiarare FT8 locale.

## QTH e mappa digitale

- QTH configurabile manualmente con locator Maidenhead a 4, 6 o 8 caratteri; memorizzarlo in NVS.
- Per ogni decodifica valida salvare: callsign, locator (se presente), frequenza, banda, modo, SNR, UTC e testo.
- Calcolare distanza e azimut dal QTH solo se entrambi i locator sono validi; indicare chiaramente quando un dato manca.
- La mappa deve rappresentare esclusivamente stazioni decodificate localmente. Gli spot ottenuti da servizi Internet devono avere un simbolo/etichetta diversa.
- Su display 320x240 iniziare con mappa schematica a bassa memoria e lista DX; evitare tile raster e grandi bitmap.
- Gray line/day-night è un livello calcolato da UTC e coordinate, non una previsione di propagazione.

## Propagazione

Fonte primaria candidata: feed JSON pubblico Map For HAM / NOAA SWPC:
`https://www.mapforham.com/hf-propagation/data/solar.json`

Campi da verificare a runtime: solar flux, sunspots, A-index, K-index/Kp, X-ray, solar wind, Bz e timestamp aggiornamento. Il firmware deve:
- interrogare non più spesso di una volta ogni 5 minuti;
- memorizzare l'ultima risposta valida;
- mostrare sorgente, timestamp e stato stale/offline;
- non convertire gli indici in una certezza di collegamento: le condizioni di banda sono indicative e dipendono anche da percorso, ora, stagione e antenna;
- mantenere la radio analogica pienamente operativa senza Wi-Fi.

Attribuzione/link alla fonte da mostrare nella pagina Info. Rispettare i termini d'uso del servizio.

## Meteo

La scheda V5A ha già un sensore SHT3x per temperatura e umidità locali; usare prima questi dati come misura locale, distinguendoli dalla previsione.

Fonte candidata per previsione: Open-Meteo Forecast API:
`https://api.open-meteo.com/v1/forecast`

Usare coordinate derivate dal QTH impostato dall'utente; richiedere solo variabili necessarie (current temperature, humidity, wind speed/direction, precipitation e pressure). Cache locale, timeout brevi, aggiornamento periodico e attribuzione “Weather data by Open-Meteo”. La disponibilità Wi-Fi non deve mai essere necessaria per ascoltare la radio.

## Architettura firmware

Moduli separati:
- `digital/audio_capture`: acquisizione DMA, buffer circolare, contatori e resampler.
- `digital/ft8`: decoder isolato con budget CPU/RAM e interfaccia a eventi.
- `digital/decode_log`: archivio limitato di decodifiche reali.
- `dx/qth`: locator, coordinate, distanza e azimut.
- `dx/map`: rendering essenziale delle stazioni decodificate.
- `services/ntp`: sincronizzazione UTC e stato qualità orologio.
- `services/propagation`: fetch/caching indici solari e condizioni di banda.
- `services/weather`: sensore SHT3x + previsione Open-Meteo.
- `ui/digital`, `ui/tools`: schermate non bloccanti.

Le richieste HTTP devono essere asincrone o eseguite in task a bassa priorità, con timeout, cache e limiti di memoria. Nessuna chiamata di rete dentro il task audio o nel ciclo di sintonia.

## Criteri di accettazione prima del BIN digitale

- Tutti i test nativi, inclusi audio ring, audio metrics e Maidenhead, superati.
- Build V5A completata e package verificato.
- Nessun overrun per una prova prolungata con FIFO consumato al ritmo corretto.
- Nessun blocco UI, perdita di sintonia o variazione del volume durante Wi-Fi/NTP/meteo.
- FT8/FT4 decodifica campioni di riferimento con risultati confrontabili al decoder desktop.
- Dati meteo/propagazione mostrano fonte, timestamp e stato offline.
- Mappa mostra solo decodifiche reali e calcoli QTH validati.
- Backup flash originale da 4 MiB eseguito e verificato prima di ogni prova su hardware.

## Limiti da non nascondere

Il datasheet breve SI4732-A10 indica LW 153–279 kHz, MW 520–1710 kHz, SW 2,3–26,1 MHz e FM 64–108 MHz. Il modello TinyRadio V5A usato da questo progetto estende SW a 1,711–30 MHz; verificare i limiti estesi sull'hardware. AIR 118–137 MHz è già prevista dal baseline V5A con mixer SA602 e Si5351, ma richiede prova hardware. La decodifica digitale non amplia la copertura RF.
