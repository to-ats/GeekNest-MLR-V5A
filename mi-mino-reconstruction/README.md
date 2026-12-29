# TO-ATS MI-MINO V5A — ricostruzione diagnostica 0.4.0

Progetto sorgente sperimentale, non firmware MI-MINO completo e non destinato ancora al flash della radio.

## Comandi seriali
Aprire il monitor seriale a 115200 baud:
- s: scansione I2C e verifica ACK degli indirizzi attesi.
- r: invia GET_REV al SI4732 già alimentato/inizializzato dal firmware esistente e stampa la risposta.

Il comando r non esegue POWER_UP, non cambia banda, non imposta frequenza e non scrive XL9555/SI5351. Se il ricevitore è in power-down o il protocollo di risposta non è compatibile, GET_REV può fallire.

## Hardware di riferimento
ESP32 classico; SDA GPIO13, SCL GPIO15; SI4732 0x11, SI5351 0x60, XL9555 0x20. Dati trascritti dal progetto elettronico allegato e da confermare sulla revisione fisica della scheda.

## Compilazione
pio run -e geeknest_v5a_diag

Test statico:
python test/check_source_contract.py

Nessuna build locale o prova hardware è dichiarata. Il driver GET_REV è preliminare. Non contiene POWER_UP, REFCLK, AM_TUNE, audio, display, menu o encoder.

## Vincoli
Nessuna modifica alla catena AIR, FM/RDS, commutazioni RF o installer Windows.

CI note: build validation is performed by the isolated MI-MINO diagnostic workflow.
