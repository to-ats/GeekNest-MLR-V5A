# Stato implementazione MLR – GeekNest V5A

Aggiornato il 5 dicembre 2026.

## Requisiti definitivi

- Sintonia libera continua LW 153–279 kHz, MW 520–1710 kHz e SW 1,711–30 MHz. 0 MHz non è ricevibile dal SI4732; l'estensione SW oltre il range del datasheet breve va verificata sulla radio.
- FM broadcasting con sintonia libera.
- Air Band AM 118–137 MHz prevista dal baseline V5A tramite conversione SA602/Si5351 a IF 10,7 MHz; richiede collaudo hardware. Seek e canalizzazione 8,33 kHz non supportati.
- Banchi rapidi Broadcasting e Radioamatori; il banco radioamatoriale contiene preset 160, 80, 60, 40, 30, 20, 17, 15, 12 e 10 metri. I preset non restringono la sintonia continua.
- Display a colori e analizzatore di spettro audio.
- Esclusi Internet Radio, streaming web e TV.
- Modi digitali prioritari: FT8/FT4; poi CW, RTTY, PSK31, WSPR e NAVTEX se sostenibili.

## Funzioni già integrate nella branch di revisione

### Banchi e comandi

Il selettore dei banchi rapidi è collegato al campo STEP:
- pressione lunga: entra nella modalità preset;
- rotazione: scorre i canali del banco;
- ulteriore pressione lunga: alterna Broadcasting e Radioamatori;
- pressione breve: esce dalla modalità preset.

Fuori dalla modalità preset il controllo STEP mantiene la regolazione del passo di sintonia. Il test nativo dedicato verifica le dieci memorie metriche e il ritorno ciclico. La compilazione conferma che il codice si integra, ma encoder, sintonia libera, volume e navigazione devono ancora essere verificati sulla V5A fisica.

### RTTY

È presente un decoder locale RTTY ITA2 a 45,45 baud / 170 Hz, con toni mark 2125 Hz e space 2295 Hz a 16 kHz. Gestisce lettere/cifre, shift FIGS/LTRS e polarità normale/invertita USB/LSB. Il testo decodificato viene mostrato nell'area testo principale con etichetta RTTY 45.45.

Attivazione: mettere il fuoco su MODE e tenere premuto l'encoder, oppure inviare il carattere d dalla seriale. Richiede LSB o USB; AM/FM lo disattiva. Il test sintetico genera una trama nota e verifica entrambe le polarità. Il test sintetico non sostituisce una prova con segnali RF reali.

### Audio e stabilità

L'acquisizione digitale audio è opt-in e separata dal percorso analogico SI4732 → amplificatore. Il task usa letture I2S con timeout limitato; se la creazione del task fallisce, lo spettro può ricadere sulla lettura I2S foreground. Il FIFO digitale viene riavviato pulito dopo riconfigurazione/sintonia. Queste modifiche proteggono la pipeline software, ma non dimostrano sensibilità RF o stabilità analogica misurata.

### Orologio, RTC e sincronizzazione NTP (nuova revisione in compilazione)

Il baseline V5A dispone già del RTC PCF8523: il firmware lo legge all'avvio, mantiene UTC anche a radio spenta e mostra HH:MM nella barra superiore; data e ora completa sono nell'area inferiore del display. Il clock precedente poteva anche essere corretto dal servizio RDS CT.

La revisione corrente aggiunge:
- sincronizzazione NTP via Wi-Fi con server `pool.ntp.org` e `time.google.com`, senza bloccare il ciclo della radio;
- fuso Europe/Rome con passaggio automatico CET/CEST quando NTP è attivo;
- mantenimento UTC nel PCF8523 per funzionare anche offline;
- indicazione della sorgente sul display: NTP, MANUAL, RTC o RDS;
- comando di impostazione manuale UTC via seriale: `TYYYYMMDDhhmmss` seguito da Invio;
- configurazione Wi-Fi via seriale: `WSSID,PASSWORD` seguito da Invio. Le credenziali sono conservate in NVS, non nel firmware sorgente.

Esempi di comandi (valori dimostrativi): `T20261205143000` imposta il 5 dicembre 2026 alle 14:30:00 UTC; `WNomeRete,PasswordRete` salva la rete Wi-Fi. Non inviare password in chat. La regolazione manuale da menu/encoder sul display resta da realizzare: per questa revisione è disponibile il comando seriale, mentre la visualizzazione è sul display.

Questa integrazione è stata appena aggiunta al generatore di patch; la build PlatformIO e il controllo dell'immagine sono ancora in corso. Non considerarla verificata finché entrambi non terminano con successo. La sincronizzazione UTC è il requisito per FT8/FT4; non dimostra ancora la precisione sub-secondo richiesta dal decoder, che va misurata prima di dichiarare FT8 operativo.

## Build automatica verificata

Commit di revisione: `d81e530bdc8eaee57518a9fab7f4ce85365d2c56`.

- Test sorgente GitHub superati, inclusi modello radio, persistenza, RDS, orologio, spettro, DX, FIFO audio, metriche audio, RTTY e preset metrici.
- Build PlatformIO V5A completata con successo.
- Verifica immagine e flash layout completata con successo.
- BIN applicativo: 1.027.792 byte, offset flash 0x10000.
- Immagine full: 4.194.304 byte (4 MiB).
- Artifact CI caricato con successo; nessuna release pubblicata dal ramo di revisione.
- La build è verificata come file, non come funzionamento sulla radio fisica.

## Funzioni ancora da implementare

FT8/FT4, CW, PSK31, WSPR e NAVTEX non sono ancora decoder operativi in questa revisione. La regolazione manuale da menu/encoder resta da completare; mancano inoltre schermata digitale completa, configurazione QTH nella UI, log DX, mappa QTH/grayline, pannelli meteo e propagazione.

FT8/FT4 sono il prossimo obiettivo, ma prima occorre misurare CPU, heap e stack sull'ESP32 classico senza PSRAM abilitata. Il decoder dovrà essere confrontato con campioni WAV di riferimento e un decoder desktop; non verranno mostrati nominativi simulati. Se il budget non basta, predisporre un percorso audio verso PC/telefono senza dichiarare FT8 locale.

## Schermata digitale richiesta

Per ogni stazione realmente decodificata: nominativo, messaggio, paese/entità DXCC, locator Maidenhead, frequenza/banda, modo, SNR, UTC, distanza in km e azimut dal QTH. Nome operatore solo con lookup affidabile. QTH configurabile manualmente con locator Maidenhead. Mappa e linea giorno/notte solo se le risorse grafiche lo consentono.

NTP via Internet deve fornire UTC quando il Wi-Fi è disponibile; la radio analogica deve funzionare integralmente offline. Propagazione e meteo saranno pannelli separati, con fonte, timestamp, cache e stato offline.

## Criteri prima dell'installazione sulla radio

1. Revisione dei controlli e verifica di encoder, sintonia, volume e spettro.
2. Prova hardware prudente di ricezione LW/MW/SW/FM e AIR.
3. Test RTTY reale e benchmark audio continuo senza overrun.
4. Implementazione e test della schermata digitale/UTC/QTH; benchmark FT8/FT4.
5. Backup completo e verificato della flash originale da 4 MiB prima di qualsiasi flash.

Non considerare questa revisione un firmware digitale completo e non installarla come tale: i test CI e il BIN integro non sostituiscono il collaudo hardware.

## Studio di espansione VHF (6 dicembre 2026)

Aggiunto il modulo isolato `mlr_vhf_converter` e il relativo test nativo. Il modulo calcola il piano di conversione con IF 10,7 MHz e iniezione inferiore per 70–80 MHz e 144–146 MHz:

- 70–80 MHz: Si5351 LO 59,3–69,3 MHz.
- 144–146 MHz: Si5351 LO 133,3–135,3 MHz.

**Limite importante:** il modulo calcola soltanto le frequenze; non programma Si5351, mixer o SI4732 e non abilita una nuova banda nel menu. L'uso SSB è un candidato da provare con il SI4732 sintonizzato sulla IF 10,7 MHz, ma resta non verificato sulla V5A. NFM non è disponibile con la sola uscita audio AM/SSB del SI4732: richiede un demodulatore FM dedicato sulla IF oppure un percorso IF/IQ separato. Non è stato aggiunto un selettore NFM fittizio.

Prima di integrare la sintonia VHF occorrono prove di CLK0, SA602, filtri RF/preselettori, frequenza immagine (RF − 21,4 MHz con questa iniezione) e qualità della IF. L'intervallo 70–80 MHz è una copertura di ricezione sperimentale, non una banda radioamatoriale assegnata per intero; in Italia l'allocazione 4 m è soltanto una porzione limitata. La ricezione 144–146 MHz è il segmento 2 m radioamatoriale.

Documento tecnico: `VHF-EXPANSION-PLAN.md`. Nessuna modifica al percorso AIR/HF/FM originale.


### Verifica driver e commutazione RF VHF

Il controllo del driver Si5351 upstream ha evidenziato che CLK0 usa PLLA = LO × 6 e MultiSynth fisso ÷6. Il piano 144–146 MHz richiede PLLA 799,8–811,8 MHz ed è compatibile con il range nominale 600–900 MHz. Il piano 70–80 MHz richiederebbe invece PLLA 355,8–415,8 MHz, fuori specifica: serve prima una revisione del divisore PLL/MultiSynth.

La scheda seleziona il percorso convertito AIR soltanto sopra 110 MHz. Quindi 144–146 MHz ricade nel percorso mixer esistente, ma occorre estendere con cautela il modello banda/UI e verificare SSB a IF. 70–80 MHz resta sul percorso LNA diretto: richiede anche una nuova commutazione del ramo mixer. Nessuna delle due bande è ancora attivata nel firmware operativo.


### Aggiornamento stabilizzazione Si5351 VHF

Il ramo MLR ora applica al driver Si5351 CLK0 una selezione del divisore MultiSynth: ÷12 per LO 59,3–69,3 MHz e ÷6 per LO 107,3–135,3 MHz. Entrambi i piani mantengono PLLA tra 600 e 900 MHz. Il ramo AIR esistente continua a usare ÷6; CLK1/PLLB, usato dal riferimento 32,768 kHz del SI4732, non viene riconfigurato.

Il test nativo Si5351 è stato esteso per controllare i registri PLLA/MS0, il lock PLLA e i limiti LO. Il test di pianificazione VHF controlla anche frequenza immagine e PLL. La commutazione RF, la selezione delle nuove bande e la demodulazione SSB/NFM non sono ancora abilitate: prima occorre superare la build completa e poi collaudare elettricamente il CLK0 e la IF a 10,7 MHz sulla V5A.


**Precisazione MultiSynth:** il divisore 12,0 per il LO 59,3–69,3 MHz viene codificato in modalità fractional (MSx_INT=0, numeratore 0, denominatore 1), perché il Si5351 consente la modalità integer soltanto per 4, 6 e 8. Il divisore 6 resta in modalità integer per AIR e 144–146 MHz. Il test nativo verifica il bit di controllo CLK0 oltre ai registri PLLA/MS0.


Il test di pianificazione VHF controlla ora anche la codifica della IF 10,7 MHz nei tune word SI4732 in USB e LSB. È una prova di compatibilità del driver di sintonia; non sostituisce la verifica del patch SSB, del filtro e della demodulazione su hardware.


### Integrazione 2 m SSB nel modello radio

Aggiunta la selezione USB/LSB sulla porzione convertita 144–146 MHz, usando il percorso AIR esistente e la IF 10,7 MHz. La modalità AM resta limitata a 118–137 MHz. La UI e il report seriale mostrano AIR o 2M in base alla modalità; in 2M sono disponibili passi da 10 Hz a 1 kHz. Il formato NVS non cambia: AIR e 2M condividono ancora la memoria e il cambio AM/SSB riposiziona la sintonia rispettivamente a 125/145 MHz quando necessario.

I test del modello coprono i limiti delle due porzioni, i passi, il cambio modalità, il nome banda e il ripristino dello stato. Il collaudo RF sulla V5A resta necessario. La gamma 70–80 MHz e la NFM rimangono non esposte finché non viene progettata e verificata la commutazione RF dedicata e il demodulatore NFM.
