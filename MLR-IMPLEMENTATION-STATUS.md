# Stato implementazione MLR – GeekNest V5A

Aggiornato il 4 dicembre 2026.

## Requisiti confermati

- Sintonia libera e continua in HF 2,3–26,1 MHz, limite documentato del SI4732-A10.
- FM broadcasting con sintonia libera.
- Air Band in AM 118–137 MHz tramite la catena V5A SA602/Si5351, da verificare sulla radio.
- Banchi fissi di frequenze broadcasting e radioamatoriali come scorciatoie facoltative.
- Nessuna memoria utente personalizzabile.
- Nessuna Internet Radio, streaming web o TV via Internet.
- Modi digitali solo in una fase successiva, dopo verifica di CPU, RAM e percorso audio.

## Modifica MLR già inserita

È stato aggiunto un primo modulo di banchi canali preimpostati:
- Broadcasting: onde medie e frequenze di radiodiffusione in onde corte.
- Radioamatori: canali indicativi 80, 40, 20, 17, 15 e 10 metri con LSB/USB.
- La navigazione attuale usa i tasti laterali per banco e canale.

Questa prima implementazione non è ancora sufficiente a dimostrare che la sintonia libera HF, FM e Air Band siano preservate. In particolare, la sostituzione della gestione dei tasti in receiver.c deve essere riesaminata per non compromettere i controlli originali e l'accesso libero a tutte le bande.

## Verifica build

La build personalizzata MLR è riuscita su GitHub Actions:
- Run: https://github.com/to-ats/GeekNest-MLR-V5A/actions/runs/47310792967
- Commit: 74386cf7f1a27c9ffdff2eda4cdc4886dc43cfbb
- Artifact: GeekNest-V5A-MLR-74386cf7f1a27c9ffdff2eda4cdc4886dc43cfbb

La build riuscita dimostra che il codice attualmente integrato compila e viene impacchettato. Non dimostra ancora il corretto funzionamento della sintonia libera, della FM, della Air Band o dei controlli sulla radio reale. Il BIN non va considerato definitivo prima della revisione e dei test funzionali.

## Prossimi passi

1. Ispezionare e correggere l'integrazione dei tasti per preservare encoder, sintonia libera e selezione delle bande.
2. Verificare le bande e i limiti di sintonia realmente supportati dalla V5A.
3. Aggiungere/controllare i banchi fissi come scorciatoie non obbligatorie; rimosso il preset 28,4 MHz fuori dal limite SW documentato.
4. Eseguire una nuova build e controllare artefatti e checksum.
5. Solo dopo, preparare una prova prudente sulla radio, preceduta da backup completo della flash.
6. Valutare i decoder digitali in base alle risorse effettivamente disponibili.

## Limiti e sicurezza

Il SI4732-A10 documenta SW 2,3–26,1 MHz, AM 520–1710 kHz e LW 153–279 kHz; non offre copertura continua universale 100 kHz–50 MHz. La copertura HF fino al limite effettivo del SI4732-A10 (2,3–26,1 MHz) deve essere verificata sulla specifica implementazione V5A; AIR 118–137 MHz utilizza la catena SA602/Si5351. NFM 70–80 MHz non è inclusa nei requisiti.

Prima di qualsiasi prova fare e verificare un backup completo della flash originale. Per un aggiornamento applicativo non usare full.bin. La compilazione positiva non equivale a una verifica hardware.
