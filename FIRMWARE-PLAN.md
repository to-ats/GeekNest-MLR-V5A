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
