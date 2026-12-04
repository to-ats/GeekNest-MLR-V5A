# GeekNest MLR V5A

Repository di lavoro per il firmware personalizzato della radio GeekNest V5A.

## Stato del progetto

- Base tecnica: [lsongdev/tinyradio](https://github.com/lsongdev/tinyradio), fissata a un commit noto.
- La baseline TinyRadio V5A compila correttamente.
- È stato aggiunto un primo modulo MLR di banchi canali preimpostati Broadcasting e Radioamatori; la build automatica lo applica al sorgente upstream prima dei test e della compilazione.
- La versione MLR non è da considerare pronta finché la nuova build non termina con esito positivo.
- La base conserva display ST7789 a colori, temi, analizzatore di spettro audio, sintonia multibanda, memoria di sintonia per banda, RTC e sensore ambientale.

## Uso dei primi banchi MLR

1. Il tasto A cambia il controllo selezionato.
2. Selezionare BAND e usare i tasti laterali B/C per passare tra Broadcasting e Radioamatori.
3. Selezionare FREQUENCY e usare B/C per scorrere i canali preimpostati.
4. Negli altri controlli B/C continuano a regolare il volume.

Questa prima versione usa frequenze preimpostate nel sorgente; non è ancora un archivio di memorie personalizzabili.

## Documenti

- [Stato implementazione MLR](MLR-IMPLEMENTATION-STATUS.md)
- [Piano tecnico MLR](FIRMWARE-PLAN.md)

## Funzioni successive

1. Memorie utente modificabili e banchi persistenti.
2. Acquisizione audio e decoder digitali, uno alla volta e dopo test di RAM/CPU.
3. Internet Radio separata dal ricevitore SI4732, dopo verifica del percorso audio ESP32 verso l'amplificatore.
4. Meteo e propagazione come strumenti opzionali.

## Limiti hardware

Il SI4732 non fornisce copertura continua 100 kHz–50 MHz. La V5A aggiunge AIR 118–137 MHz con mixer SA602 e Si5351, non come banda nativa SI4732. FM stretta/NFM 70–80 MHz non è ancora verificata nel firmware.

## Installazione

**Non installare la baseline né una build MLR non verificata come firmware definitivo.** Prima di ogni prova sulla radio principale occorre avere un backup completo della flash originale e verificare che il pacchetto sia quello corretto per la V5A. Non usare l'immagine completa di flash per un normale aggiornamento applicativo.
