# MI-MINO V5A - Diagnostica Windows

Utility di sola lettura per acquisire i messaggi seriali di avvio della GeekNest MLR V5A.

## Uso
1. Collega la radio al PC con un cavo USB dati.
2. Avvia `MI-MINO-Diagnostica.exe`.
3. Premi **Rileva radio** e seleziona la porta COM della radio.
4. Premi **AVVIA CONTROLLO** e spegni/riaccendi la radio mentre l'acquisizione e' in corso.
5. Premi **SALVA RAPPORTO** e allega il file `.txt` alla conversazione.

## Sicurezza
- Non usa esptool e non invia comandi alla radio.
- Non legge, cancella o scrive la flash.
- Acquisisce soltanto i dati ricevuti dalla porta seriale a 115200 baud.

## Limiti
Riconosce messaggi di boot, panic, watchdog, brownout e riferimenti a display/I2C/radio se il firmware li stampa. Non verifica elettricamente il display o il front-end RF e non può diagnosticare periferiche che non producono log.
