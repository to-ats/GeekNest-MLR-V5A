# GeekNest MLR V5A

Repository di lavoro per il firmware personalizzato della radio GeekNest V5A.

## Stato del progetto

- Base tecnica: [lsongdev/tinyradio](https://github.com/lsongdev/tinyradio), con supporto alla scheda GeekNest V5A.
- La pipeline GitHub Actions ha completato con successo la prima compilazione dedicata V5A il 4 dicembre 2026.
- Il pacchetto prodotto e una **baseline TinyRadio V5A**: non e ancora il firmware MLR completo.
- La base contiene gia display ST7789 a colori con cinque temi, analizzatore di spettro audio, sintonia multibanda, memoria di sintonia per banda, RTC e sensore ambientale.
- La personalizzazione MLR deve aggiungere i banchi di canali, la navigazione dedicata e le funzioni digitali che supereranno le verifiche tecniche.

## Documenti

- [Verifica tecnica e stato delle funzioni MLR](MLR-IMPLEMENTATION-STATUS.md)
- [Piano tecnico MLR](FIRMWARE-PLAN.md)

## Priorita concordate

1. Conservare la ricezione SI4732 stabile e l'interfaccia a colori.
2. Aggiungere banchi di memoria distinti per broadcasting e radioamatori.
3. Tenere Internet Radio separata dalla ricezione SI4732; prima va verificato/realizzato il percorso audio ESP32 verso l'amplificatore.
4. Valutare la decodifica digitale partendo dall'acquisizione audio reale, senza promettere FT8/RTTY/PSK31/NAVTEX prima dell'integrazione e dei test.
5. Aggiungere strumenti meteo e propagazione leggeri e opzionali.

## Limiti hardware

Il SI4732 non fornisce copertura continua 100 kHz–50 MHz. La V5A aggiunge AIR 118–137 MHz con mixer SA602 e Si5351, non come banda nativa SI4732. FM stretta/NFM 70–80 MHz non e ancora verificata nel firmware. I dettagli e le cautele sono nel documento di verifica tecnica.

## Installazione

**Non installare la baseline appena compilata come se fosse la versione MLR finale.** Prima di ogni prova sulla radio principale occorre avere un backup completo della flash originale, verificarlo e controllare che il pacchetto sia quello corretto per la V5A. Non usare l'immagine completa di flash per un normale aggiornamento applicativo.
