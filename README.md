# GeekNest MLR V5A

Firmware personalizzato per GeekNest V5A, con priorità alla ricezione e alla gestione delle memorie.

## Obiettivo MLR

- Conservare la base TinyRadio V5A: display a colori, temi, analizzatore di spettro audio e ricezione SI4732.
- Sviluppare banchi di memoria distinti per Broadcasting e Radioamatori.
- Escludere Internet Radio e streaming audio: non saranno inclusi nel progetto, così da non occupare memoria flash/RAM e non sottrarre risorse alla ricezione.
- Nessun decoder digitale verrà aggiunto finché il sistema dei banchi memoria non sarà stabile.

## Banchi di memoria

Prima versione: frequenze preimpostate in due banchi.
- Broadcasting: onde medie e onde corte.
- Radioamatori: bande 80, 40, 20, 17, 15 e 10 metri, con LSB/USB.

Passi successivi prioritari:
1. Memorie personalizzabili: salva frequenza, modo, banda e nome.
2. Più banchi richiamabili e navigazione semplice.
3. Conservazione delle memorie allo spegnimento e al riavvio.
4. Limiti e validazione delle frequenze in base alle bande realmente supportate dall'hardware.

Il primo modulo usa una lista integrata nel firmware e non è ancora un archivio modificabile persistente.

## Stato e documenti

- [Stato implementazione](MLR-IMPLEMENTATION-STATUS.md)
- [Piano tecnico](FIRMWARE-PLAN.md)

## Limiti hardware

Il SI4732 non fornisce copertura continua 100 kHz–50 MHz. La V5A aggiunge AIR 118–137 MHz con mixer SA602 e Si5351, non come banda nativa SI4732. FM stretta/NFM 70–80 MHz non è ancora verificata nel firmware.

## Installazione

Non installare alcun BIN finché la build MLR non è riuscita e il pacchetto applicativo non è stato verificato per la V5A. Prima di ogni prova fare e verificare un backup completo della flash originale. Non usare l'immagine full-flash per un normale aggiornamento applicativo.
