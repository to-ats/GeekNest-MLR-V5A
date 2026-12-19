# Piano tecnico MLR – GeekNest V5A

## Obiettivo

Firmware radio-first per GeekNest V5A, basato sulla piattaforma ESP32 della V5A e sul SI4732-A10. Priorità a ricezione, sintonia libera, display a colori e integrazione progressiva delle funzioni digitali ispirate a DIAMOND RADIO.

## Funzioni radio

- HF continua 1,711–30 MHz, come previsto dal modello upstream TinyRadio V5A. Il tratto esteso oltre 2,3–26,1 MHz è fuori dal range del datasheet breve SI4732-A10 e richiede prova strumentale sulla V5A; non va dato per garantito.
- FM broadcasting con sintonia libera.
- Air Band AM 118–137 MHz è già implementata nel baseline upstream come banda convertita V5A: LNA + SA602 + Si5351 CLK0, IF fissa 10,7 MHz sul SI4732. Va collaudata su hardware; niente seek e niente canalizzazione 8,33 kHz.
- Banchi fissi Broadcasting e Radioamatori come scorciatoie opzionali; nessuna gestione di memorie utente.
- Analizzatore di spettro audio e display multicolore.
- Nessuna Internet Radio, streaming web o TV.

## Modi digitali: requisito prioritario

Non dichiarare il progetto completo e non distribuire un firmware finale finché non esiste una schermata digitale concreta e testata. Ordine di lavoro:
1. Validare il percorso audio DMA/FIFO continuo già aggiunto dall'overlay e misurare overrun, CPU e RAM sull'ESP32 classico V5A.
2. Orologio UTC preciso tramite NTP quando è disponibile Wi-Fi/Internet; prevedere mantenimento/avviso quando offline.
3. Primo decoder RTTY 45,45 baud / 170 Hz ITA2 integrato nella revisione, con test sintetico normal/reverse; completare CI e prova radio reale.
4. Benchmark e porting FT8/FT4 come priorità successiva; se il decoder non rientra nelle risorse reali dell'ESP32 classico, predisporre uscita audio/dati verso PC o telefono. Valutare poi CW, PSK31, WSPR e NAVTEX senza presentarli come FT8.
5. Valutare successivamente CW, PSK31, WSPR e NAVTEX, un decoder alla volta.
6. Schermata ispirata alle funzioni informative Diamond: nominativo, messaggio decodificato, paese/entità DXCC, locator Maidenhead, frequenza/banda, modo, SNR, UTC, distanza in km e azimut dal QTH, più mappa delle stazioni e linea giorno/notte se memoria e grafica lo consentono.
7. Impostazione del QTH mediante locator Maidenhead inserito dall'utente. Non inventare nome operatore: mostrarlo solo quando disponibile da un servizio di lookup affidabile e con connessione.

Internet è ammesso per NTP e lookup/informazioni ausiliarie, non per radio streaming. Una mappa o una tabella con dati inventati/non decodificati non soddisfa il requisito.

## Fasi e criteri di completamento

- Fase A: compilazione riproducibile e test automatici.
- Fase B: sintonia libera, encoder/tasti originali, bande HF/FM/Air e banchi verificati nel codice e sulla radio.
- Fase C: audio, NTP e schermata digitale; FT8/FT4 deve essere provato con segnali/campioni reali e confronto dei risultati.
- Fase D: ulteriori decoder e mappa QTH.

Un artifact compilato non equivale a firmware funzionante sulla radio. Non autorizzare il flash finché i test non sono superati e il backup flash originale da 4 MiB non è stato fatto e verificato. Per aggiornamento applicativo non usare full.bin.


## Guadagno, attenuazione e filtri di ricezione

La base TinyRadio contiene già tre controlli regolabili e memorizzati per modo:
- **AGC / ATT:** AGC automatico oppure attenuazione manuale del controllo automatico di guadagno. Il valore è un indice SI4732, non un attenuatore RF esterno. Intervallo previsto dal driver: 0–37 AM/SSB e 0–26 FM.
- **Larghezza di banda (BW):** filtri selezionabili dal menu e modificabili con l'encoder. Le scelte effettive dipendono dal modo: AM 1.0/1.8/2.0/2.5/3/4/6 kHz; SSB 0.5/1/1.2/2.2/3/4 kHz; FM automatico/40/60/84/110 kHz.
- **Soft mute (SM):** regolabile 0–31; 0 disattivato. Per segnali deboli e modi digitali mantenere normalmente SM a 0 per evitare che attenui segnali deboli.

### Profili rapidi da aggiungere, sempre modificabili

I profili devono essere scorciatoie iniziali, non blocchi: dopo averne scelto uno l'utente deve poter cambiare BW, AGC/ATT e SM singolarmente con l'encoder. I valori sono punti di partenza da verificare all'ascolto:

| Profilo | Modo | BW iniziale | AGC/ATT | SM |
|---|---|---:|---|---:|
| DX debole | AM | 3.0 kHz | AGC automatico | 0 |
| DX voce | USB/LSB | 2.2 kHz | AGC automatico | 0 |
| CW | USB/LSB | 0.5 o 1.0 kHz | AGC automatico | 0 |
| Digitali FT8/FT4 | USB | 3.0 kHz | AGC automatico | 0 |
| RTTY / PSK | USB/LSB | 1.2 o 2.2 kHz | AGC automatico | 0 |
| Broadcasting AM | AM | 4 o 6 kHz | AGC automatico | 0 |
| FM normale | FM | 84 o 110 kHz | AGC automatico | 16 |
| Segnale forte / adiacente | AM/SSB/FM | filtro più stretto disponibile | ATT manuale, iniziare da indice 6 e aumentare solo se serve | 0 |

Il profilo "segnale forte" non deve applicare automaticamente attenuazione in ogni situazione: l'utente la regola osservando RSSI/SNR e ascolto, perché attenuare troppo peggiora anche i segnali desiderati. Non dichiarare valori di attenuazione come dB RF calibrati.

### Regole di implementazione

- Conservare i valori per modo e salvarli in memoria non volatile, come già fa il firmware base.
- Aggiungere i profili rapidi senza sottrarre i controlli manuali esistenti.
- La selezione di un profilo deve aggiornare solo i parametri del modo corrente; la modifica successiva dell'utente resta attiva e salvata.
- Evitare filtri troppo stretti per FT8/FT4: il preset USB da 3 kHz è il punto di partenza, non un decoder integrato.
- Nessun comando di attenuatore RF esterno va mostrato finché non è verificato che la scheda V5A disponga di un attenuatore hardware controllabile.


## Studio e porting delle funzioni DIAMOND RADIO

DIAMOND RADIO è il riferimento funzionale per decodifica digitale, mappa FTx, gray-line, EiBi, propagazione, Wi-Fi/NTP e strumenti meteo. Non è però un firmware intercambiabile con quello V5A:

- Il firmware DIAMOND ATS Mini è dichiarato per ATS Mini con ESP32-S3 e specifiche varianti di memoria/PSRAM. La GeekNest V5A usa una piattaforma ESP32 diversa, con propria mappatura di display, GPIO, audio e periferiche.
- Il firmware DIAMOND ATS-25 è per una diversa scheda ESP32/Si4735 e display touch. Anche questo BIN non va scritto sulla V5A.
- Il codice sorgente DIAMOND pubblicato nel repository ATS-25 non è disponibile integralmente (repository binario); quindi non si può copiare direttamente il decoder proprietario. Si possono studiare le funzioni documentate e integrare librerie/protocolli indipendenti compatibili con le licenze.
- Vietato provare i BIN ATS Mini/ATS-25 sulla V5A. Il lavoro sarà un porting selettivo sulla base V5A già compilabile, non un flash incrociato.

### Architettura modulare richiesta

Tenere separati stato, impostazioni e schermate dei seguenti moduli:
1. **RX analogico**: sintonia, bande, encoder, volume, memorie fisse e spettro audio esistenti.
2. **RF**: BW, AGC/ATT e soft-mute per modo; profili rapidi modificabili, senza modificare i controlli originali.
3. **DIGITAL**: ingresso audio, campionamento, decodificatori e log. FT8/FT4 è la prima prova; non mostrare decodifiche simulate. Se il budget CPU/RAM non basta, predisporre invio audio via USB/Wi-Fi a PC/telefono.
4. **DX MAP**: QTH Maidenhead, locator delle stazioni realmente decodificate, distanza e azimut calcolati, mappa e gray-line solo quando i dati sono validi.
5. **PROPAGATION**: NTP UTC, dati solari (SFI, Kp/Ap o indici effettivamente forniti dalla sorgente), condizioni per banda e fascia giorno/notte. Visualizzare fonte e ora dell'ultimo aggiornamento.
6. **WEATHER**: meteo locale/area QTH via Wi-Fi, con temperatura, vento, pioggia e avvisi disponibili. Non deve interferire con la ricezione e deve funzionare come pagina opzionale.
7. **DATABASE**: EiBi e tabelle frequenze come dati aggiornabili, mantenuti separati dal firmware applicativo quando possibile.

### Ordine di porting e prove

- **D1 – inventario hardware/audio**: confermare ESP32 classico, flash e assenza di PSRAM abilitata, display e ADC audio su GPIO34. Misurare RAM e CPU libere; verificare la continuità dei blocchi I2S-DMA a 16 kHz, aggiungere contatore di overrun e valutare qualità/livello del segnale.
- **D2 – servizi di base**: NTP UTC, stato Wi-Fi e QTH configurabile manualmente con locator Maidenhead; nessun geolocalizzatore automatico obbligatorio.
- **D3 – primo decoder**: prova FT8 su campioni audio noti, quindi flusso ADC continuo dal ricevitore. Valutare resampling 16 kHz → 12 kHz se richiesto dal decoder scelto. Confrontare messaggi, frequenza e timestamp con un decoder di riferimento.
- **D4 – dati DX**: calcolo Maidenhead/distanza/azimut e mappa; aggiungere lookup nominativo/paese solo con sorgenti attendibili e indicazione offline/online.
- **D5 – propagazione e meteo**: pannelli separati, cache e timeout di rete; radio e sintonia devono continuare a funzionare senza Wi-Fi.
- **D6 – altri modi**: CW, RTTY, PSK31, WSPR, NAVTEX e altri, uno alla volta dopo test del decoder.

Il percorso hardware è già individuato nel codice V5A: l'uscita analogica sinistra del SI4732 arriva a GPIO34 / ADC1_CH6; il firmware acquisisce blocchi a 16 kHz per lo spettro. Questo è un ingresso analogico campionabile, non un'uscita digitale I2S del SI4732. Prima di un decoder occorre sostituire la lettura sporadica usata dallo spettro con un'acquisizione continua a DMA e un buffer circolare senza perdita di campioni, condiviso in modo controllato con lo spettro. Il progetto V5A usa ESP32 classico e non abilita PSRAM: misurare memoria e carico CPU prima di tentare FT8 locale.

### Regole di sicurezza e dichiarazioni

- I BIN DIAMOND per ATS Mini/ATS-25 non sono immagini di test per V5A.
- Ogni modulo digitale deve avere un test verificabile e dati reali; niente nominativi, distanze, propagazione o meteo inventati.
- Il Wi-Fi serve a NTP, database, lookup, propagazione e meteo; niente Internet Radio, streaming o TV.
- Nessun flash sulla radio reale prima di backup completo verificato e prova di compatibilità specifica V5A.


### Modifiche hardware: approccio minimo e reversibile

- **Prima prova senza saldature:** il SI4732 fornisce già l'audio analogico sinistro a GPIO34 / ADC1_CH6 e la V5A lo campiona con I2S0-DMA a 16 kHz. Non aggiungere componenti finché non abbiamo misurato livello, clipping, rumore e continuità dei campioni.
- **Se l'audio è troppo basso/alto o distorto:** valutare un piccolo stadio buffer/partitore ad alta impedenza e condensatore di accoppiamento, dimensionato dopo misure con oscilloscopio o scheda audio; non collegare direttamente l'uscita amplificata dell'altoparlante al GPIO34.
- **Se il decoder locale non ha risorse sufficienti:** predisporre un'uscita audio analogica a livello linea verso PC/telefono tramite buffer e attenuazione protetta. È una modifica separata e non deve caricare il nodo ADC esistente né alterare la ricezione.
- **Memoria:** la scheda V5A ha PSRAM fisica, ma la configurazione firmware attuale la lascia disabilitata per la criticità del pin GPIO12/strap VDD_SDIO. Non abilitarla alla cieca; prima va risolta e testata la sequenza di alimentazione.
- Nessuna modifica al SI4732, al front-end RF, alle piste RF o al firmware originale della radio durante la prima fase.

La prima versione adattata include funzioni matematiche verificate per convertire locator Maidenhead (4/6/8 caratteri) in coordinate e calcolare distanza/azimut. Questo è il nucleo dati per la futura mappa DX, ma non costituisce ancora un decoder FT8 né una schermata digitale.

### Diagnostica RF V5A non invasiva

La revisione `fix/mi-mino-hf-diagnostics-readback` aggiunge una lettura separata dei latch e dei livelli fisici dei pin XL9555: `latch_match` descrive i registri di uscita/configurazione, mentre `pin_match` confronta i registri INPUT con i livelli attesi per la commutazione LNA/mixer e le rispettive alimentazioni. La diagnostica è solo osservativa: un errore di lettura supplementare non deve trasformarsi in un errore di sintonia o bloccare il percorso RF. La lettura dei pin non misura il guadagno RF effettivo dell'LNA; per quello serve una prova con generatore/antenna e confronto RSSI/SNR.
