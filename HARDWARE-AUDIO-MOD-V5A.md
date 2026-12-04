# Interfaccia audio per decodifica digitale — GeekNest V5A

Data: 4 dicembre 2026  
Stato: specifica preliminare di verifica hardware; NON è un'istruzione per saldare alla cieca.

## Obiettivo

## Controllo volume (richiesta ATS Mini)

Il firmware TinyRadio di base per V5A include già il controllo volume SI4732 da 0 a 63, visualizzazione percentuale e mute. La UI evidenzia il controllo quando è selezionato; i tasti fisici B/C regolano il volume a passi di 2. Il livello è applicato con l'API volume del SI4732 e il mute è gestito anche lato ricevitore.

Per la nuova interfaccia MLR il controllo volume va mantenuto ben visibile nella schermata principale, con indicazione percentuale, icona altoparlante e accesso immediato al mute. Non richiede una nuova modifica hardware. Prima di cambiare la logica dei tasti, verificare la mappatura effettiva dei comandi sulla V5A.


Usare l'audio del ricevitore per i decoder digitali eseguiti dall'ESP32 della V5A, mantenendo intatta la catena RF e l'ascolto analogico. L'eventuale intervento deve essere minimo e reversibile.

## Riscontro sul firmware V5A

Il codice della piattaforma V5A identifica già questo percorso:

- uscita audio analogica sinistra del SI4732;
- ingresso ADC1_CH6 dell'ESP32, GPIO34;
- acquisizione tramite I2S0 con DMA, a blocchi da 256 campioni e frequenza nominale di 16 kHz;
- il progetto MLR aggiunge un'acquisizione continua in background e un FIFO circolare opzionale per i campioni.

Quindi, sulla revisione di scheda corrispondente al codice, il collegamento audio verso l'ESP32 è già previsto. **Non aggiungere un secondo filo e non saldare nulla prima di verificare la scheda reale.**

## Schema funzionale del percorso previsto

```
SI4732 — uscita audio analogica L
             |
       rete audio originale
             |
             v
ESP32 — GPIO34 / ADC1_CH6
             |
        I2S0 + DMA
             |
     buffer audio circolare
             |
       moduli decoder
       FT8 / FT4 / CW /
       RTTY / PSK / WSPR
```

Questo è uno schema funzionale, non uno schema elettrico pin-to-pin della PCB. La rete di accoppiamento, il bias ADC e i componenti effettivi devono essere verificati sullo schema della specifica revisione V5A o con misure sulla scheda.

## Verifiche prima di qualunque modifica

1. Identificare la revisione esatta della PCB V5A e fotografare fronte e retro, con buona luce e fuoco.
2. A radio spenta e scollegata, verificare la continuità del percorso audio originale solo se i punti sono identificati con certezza.
3. A radio accesa, misurare con oscilloscopio o sonda audio ad alta impedenza il segnale nel punto di ingresso ADC, senza cortocircuitare il nodo.
4. Verificare che il segnale non presenti clipping e che resti entro i limiti elettrici dell'ADC ESP32 (mai tensioni negative o superiori all'alimentazione ammessa).
5. Verificare con firmware diagnostico frequenza di campionamento, blocchi persi, clipping e livello medio; annotare i risultati sia in FM sia in AM/SSB.

## Divieti importanti

- Non collegare l'uscita altoparlante o l'uscita di un amplificatore direttamente a GPIO34.
- Non collegare direttamente un'uscita cuffie senza averne misurato ampiezza, offset e impedenza.
- Non applicare al GPIO34 segnali negativi o superiori ai limiti ADC.
- Non rimuovere condensatori, resistenze o piste della rete audio originale.
- Non abilitare PSRAM o modificare GPIO12 per questa prova: è una questione separata.
- Non modificare il front-end RF o il collegamento SI4732.

## Quando serve davvero una modifica hardware

Una modifica è giustificata solo se la revisione concreta della scheda non porta già un segnale audio idoneo a GPIO34, oppure se le misure dimostrano un livello/impedenza incompatibile.

In quel caso la soluzione da progettare è un prelievo ad alta impedenza, bufferizzato e protetto, dal segnale audio analogico a basso livello **prima dell'amplificatore altoparlante**. Il dimensionamento di condensatore di accoppiamento, polarizzazione, guadagno e protezioni dipende dalle misure e dallo schema reale: non sono assegnati valori provvisori per evitare danni all'ESP32 o al SI4732.

Se serve un'uscita audio separata per un dispositivo esterno, sarà un circuito distinto, bufferizzato e a livello linea; non deve caricare il nodo ADC già presente.

## Criteri di accettazione

- Il ricevitore analogico continua a funzionare come prima.
- Il segnale ADC non va in clipping e rispetta i limiti elettrici.
- Il flusso a 16 kHz è continuo e il contatore di overrun resta a zero durante una prova prolungata.
- Il buffer può essere abilitato/disabilitato senza bloccare l'interfaccia radio.
- I campioni di prova sono salvati e confrontati con una sorgente di riferimento prima di integrare un decoder.
- Nessun decoder è dichiarato operativo finché non decodifica campioni reali di riferimento e poi segnali ricevuti dalla radio.

## Decisione per il primo prototipo

**Prima prova senza saldature.** Il codice V5A indica già GPIO34 come ingresso audio. Il lavoro iniziale è verificare elettricamente quel percorso e collaudare il flusso DMA/FIFO. Solo dopo le misure si disegna e si approva un eventuale piccolo buffer hardware.
