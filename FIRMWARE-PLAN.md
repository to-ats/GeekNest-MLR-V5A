# Piano tecnico MLR – GeekNest V5A

## Obiettivo principale: ricezione multibanda e sintonia libera

Il firmware deve privilegiare il ricevitore, mantenendo la base TinyRadio V5A, il display a colori e l'analizzatore di spettro audio.

### Requisiti funzionali

1. **HF:** sintonia continua e libera su tutta la gamma HF prevista dal progetto, fino al limite effettivo del SI4732-A10 (2,3–26,1 MHz), senza obbligo di selezionare canali preimpostati. Il limite hardware documentato del SI4732-A10 in SW è 2,3–26,1 MHz. Il desiderio di arrivare a 30 MHz viene mantenuto come obiettivo, ma non è tecnicamente ottenibile con la sola catena SI4732 documentata.
2. **FM broadcasting:** ricezione delle normali stazioni FM con sintonia libera.
3. **Air Band:** ricezione AM della banda aeronautica 118–137 MHz tramite la catena hardware V5A con SA602 e Si5351, se confermata dalla configurazione del firmware.
4. **Banchi fissi:** scorciatoie preimpostate per broadcasting MW/SW e bande radioamatoriali HF. Sono facoltative: non sostituiscono la sintonia continua e non devono essere memorie personalizzabili dall'utente.
5. **Modi digitali:** valutazione successiva, dopo aver stabilizzato ricezione e sintonia; procedere un decoder alla volta solo se CPU, RAM e percorso audio lo consentono.

### Funzioni escluse

Internet Radio, streaming web e televisione via Internet sono esclusi per risparmiare flash/RAM e lasciare risorse alla ricezione.

## Fasi di lavoro

### Fase 1 – baseline riproducibile (completata)
- Sorgente TinyRadio fissato a un commit.
- Build dedicata ESP32 GeekNest V5A, test host e pacchetto artifact.
- Nessun flash automatico.

### Fase 2 – sintonia e bande (priorità)
- Verificare e preservare la sintonia libera HF 2,3–26,1 MHz, limite documentato del SI4732-A10.
- Verificare FM broadcasting e Air Band AM 118–137 MHz sulla V5A.
- Non sostituire i normali controlli di sintonia con una navigazione obbligatoria tra memorie.
- Mantenere corretti i modi AM/USB/LSB/FM secondo la banda e il firmware.

### Fase 3 – banchi fissi
- Banchi separati per Broadcasting e Radioamatori.
- Canali iniziali MW/SW e bande amatoriali HF con modo corretto.
- Navigazione rapida senza compromettere sintonia libera, encoder e tasti originali.
- Nessuna funzione per creare, modificare o cancellare memorie utente.

### Fase 4 – ricezione digitale
- Verificare percorso audio, buffer, CPU e RAM disponibili.
- Valutare un decoder leggero alla volta. FT8, RTTY, PSK31 e NAVTEX non sono presenti finché non integrati e verificati su segnali reali.

## Limiti hardware

Il SI4732 non offre copertura continua universale da 100 kHz a 50 MHz: i limiti dipendono dal chip, dal front-end e dalla configurazione. La V5A documenta AIR 118–137 MHz con mixer SA602 e Si5351. La copertura effettiva HF fino al limite effettivo del SI4732-A10 (2,3–26,1 MHz) e la ricezione Air AM devono essere verificate sulla configurazione V5A concreta. NFM 70–80 MHz non è inclusa nei requisiti.

## Sicurezza

- Non installare il firmware finché la build personalizzata non è riuscita e l'artefatto non è verificato.
- Prima di ogni prova fare e verificare il backup completo della flash originale da 4 MiB.
- Per un normale aggiornamento applicativo non usare l'immagine completa full.bin.
- Una build riuscita non sostituisce la prova funzionale sulla radio reale.
