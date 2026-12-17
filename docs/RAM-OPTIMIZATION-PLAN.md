# MLR V5A – Piano concreto di ottimizzazione RAM

Data: 2026-12-07
Target: GeekNest V5A, ESP32 classico, SI4732

## Obiettivo e vincoli

Liberare RAM interna per mantenere stabile il ricevitore e rendere possibile l'elaborazione audio digitale. Non ridurre la memoria a caso e non abilitare PSRAM finché non è stata verificata elettricamente la configurazione della scheda.

Il documento di stato del progetto segnala che la scheda ha PSRAM fisica, ma la configurazione attuale non la abilita a causa della criticità GPIO12 / strap VDD_SDIO. Questa è una pista da verificare su schema, revisione PCB e configurazione eFuse/boot strap; non è autorizzato cambiare lo strap o abilitare PSRAM alla cieca.

## Soluzione architetturale proposta

### 1. Due classi di memoria

**RAM interna (obbligatoria):**
- buffer I2S/ADC e DMA;
- stato del ricevitore, SI4732, mixer e sintonia;
- stack dei task critici;
- piccoli buffer di elaborazione in tempo reale.

**Memoria esterna PSRAM (solo dopo validazione hardware):**
- cache grafica non-DMA;
- righe dello spettrogramma/waterfall;
- tabelle e dati di database;
- buffer lunghi per decodifica differita.

Su ESP32 classico i buffer DMA devono restare in memoria interna compatibile DMA. Non spostare i buffer I2S in PSRAM: la documentazione Espressif specifica che MALLOC_CAP_DMA esclude la PSRAM sui target ESP32 classici. Allocare con heap_caps_malloc(..., MALLOC_CAP_DMA | MALLOC_CAP_INTERNAL) dove supportato dal framework, oppure usare buffer statici interni e allineati. Verificare sempre il risultato dell'allocazione.

### 2. Audio: una sola acquisizione, più consumatori

- Un solo task acquisisce audio a 16 kHz.
- Blocchi piccoli e fissi, per esempio 256 campioni mono int16 (512 byte).
- DMA in RAM interna; coda a capacità limitata o ring buffer con indici, senza copie dell'intero flusso.
- Lo spettro e il decoder leggono gli stessi blocchi in modo controllato; il decoder non deve bloccare la sintonia o il task radio.
- Contatore overrun, massimo ritardo, campioni persi e livello di clipping.
- Nessun malloc/free nel ciclo di acquisizione o nella callback audio.
- La profondità del buffer va scelta misurando la latenza: partire da 4–8 blocchi (2–4 KiB) e aumentare soltanto se i test mostrano overrun.

### 3. Spettro differenziato con memoria contenuta

Evitare un framebuffer RGB completo e non mantenere copie dello schermo.
- Calcolare 32 o 48 bin audio.
- Waterfall circolare compatto, ad esempio 96 colonne × 64 righe a 4 bit = 3.072 byte.
- Conservare una sola riga temporanea e un indice di scrittura; disegnare la waterfall direttamente sul display.
- Picchi e smoothing con array piccoli; nessun buffer per ogni frame.
- Ridurre frequenza di aggiornamento dello spettro quando l'utente sta sintonizzando o quando il decoder digitale è sotto carico.

### 4. Dati costanti in flash, non in RAM

- Tabelle frequenze, etichette bande, stringhe UI e profili AGC/BW/SM dichiarati const.
- Evitare copie mutabili di liste statiche e stringhe Arduino String in loop.
- Preferire stringhe costanti in flash (F()/PROGMEM secondo il framework effettivamente usato).
- Per EiBi e liste stazioni: memorizzazione su flash/FS e lettura a blocchi; non caricare tutto il database in RAM.

### 5. Funzioni opzionali a richiesta

- Wi-Fi spento durante la normale ricezione analogica e durante il decode digitale, salvo necessità.
- Sincronizzare NTP all'avvio o su richiesta, aggiornare RTC, poi disattivare Wi-Fi prima della decodifica.
- Non avviare contemporaneamente Wi-Fi, pannelli meteo, lookup DX, spettro ad alta frequenza e decoder.
- Decoder e waterfall hanno priorità configurabile; la radio analogica mantiene sempre la precedenza.
- Se un'allocazione non riesce, disabilitare la funzione accessoria e lasciare intatta la ricezione.

### 6. Decoder: approccio realistico

- RTTY 45,45 baud: decoder streaming a bassa memoria, mantenere la versione già presente e verificare su segnale reale.
- CW: decoder a bassa memoria, secondo candidato locale.
- PSK31: valutare dopo aver misurato CPU e RAM del percorso audio.
- FT8/FT4: non dichiararli locali finché un decoder reale non supera test di campioni di riferimento, carico CPU, heap minimo e precisione UTC. Il percorso più affidabile se il budget ESP32 non basta è audio line-out verso smartphone/PC; la V5A continua a fare da ricevitore e il dispositivo esterno esegue il decoder.
- NAVTEX/WSPR: pianificare separatamente dopo benchmark; non accumulare decoder tutti residenti.

## Strumentazione obbligatoria

Aggiungere un pannello diagnostico/seriale che registri:
- heap interno libero totale e minimo;
- largest free block interno;
- heap DMA libero;
- heap PSRAM libero e stato di rilevamento, se PSRAM è supportata e inizializzata;
- stack high-water mark per ogni task;
- contatore audio overrun e massimo tempo di elaborazione;
- fallimenti di allocazione.

Misurare a questi punti: avvio, ricezione AM, ricezione AIR, FM/RDS, spettro attivo, Wi-Fi/NTP, RTTY, e massimo carico combinato previsto. Fare almeno 10 minuti di prova per scenario e registrare il minimo heap, non solo il valore iniziale.

## Soglie di sicurezza iniziali (da validare sulla build)

- Nessuna allocazione dinamica nel percorso audio continuo.
- Nessun fallimento di allocazione durante una sessione di test.
- Nessun overrun audio durante ricezione/sintonia.
- Mantenere un margine interno libero e un largest-free-block sufficienti per il peggior caso; soglie definitive da fissare dopo la prima misura reale, non inventare numeri.
- Se la funzione digitale supera il budget, ridurre o sospendere waterfall/servizi Wi-Fi prima di sottrarre risorse al ricevitore.

## Ordine di implementazione

1. Aggiungere diagnostica heap/stack e misurare la build attuale senza cambiare il comportamento RF.
2. Rendere statici e condivisi i buffer audio; togliere copie e allocazioni dal ciclo audio.
3. Ridurre lo spettro a waterfall compatto e rendering diretto.
4. Spostare stringhe/tabelle costanti in flash e caricare i database a blocchi.
5. Introdurre modalità di risparmio che disattiva Wi-Fi e sospende le funzioni non essenziali.
6. Misurare il comportamento con RTTY e CW; solo dopo tentare FT8/FT4.
7. Verificare se la PSRAM presente sulla specifica revisione può essere abilitata in sicurezza. Solo se sì, usarla per dati non-DMA.

## Criterio di successo

Il risultato non è il maggior numero di byte liberi a riposo: è una ricezione AM/HF/AIR stabile mentre il flusso audio continua senza perdita e le funzioni accessorie non frammentano la memoria. Nessuna modifica al percorso RF originale è inclusa in questo piano.
