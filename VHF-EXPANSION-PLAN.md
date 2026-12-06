# Studio di espansione VHF ricevente — GeekNest V5A MLR

Stato: **primo modulo matematico e test nativo aggiunti; hardware e demodulazione non ancora validati**.

## Obiettivo

Valutare l'uso della catena di conversione già presente sulla V5A (Si5351 + SA602 + SI4732) per ricevere ulteriori segmenti VHF senza modificare il percorso HF/FM/AIR esistente.

## Piano di conversione proposto

Usare un'iniezione locale inferiore e IF fissa a 10,7 MHz:

- LO = RF − 10,7 MHz
- IF = RF − LO = 10,7 MHz

| Segmento di ricezione | LO al limite basso | LO al limite alto |
|---|---:|---:|
| 70–80 MHz | 59,3 MHz | 69,3 MHz |
| 144–146 MHz | 133,3 MHz | 135,3 MHz |

Il modulo mlr_vhf_converter calcola questi valori e rifiuta frequenze fuori dai due segmenti. Per ora è solo una funzione di pianificazione e test: non comanda il Si5351, non cambia banda o modo sul SI4732 e non altera l'AIR originale.

## Demodulazione

- **SSB:** candidato tecnicamente plausibile perché il SI4732 riceverebbe 10,7 MHz, frequenza intermedia compresa nella sua gamma di sintonia. Occorre però verificare che la modalità SSB/patch, il filtro IF e l'iniezione del convertitore funzionino correttamente su questa scheda. Non dichiarare la ricezione SSB VHF operativa prima della prova RF.
- **NFM:** non è ottenibile semplicemente impostando il SI4732 su AM e non è corretto applicare un discriminatore software all'audio AM già demodulato. Per NFM serve un demodulatore FM dedicato sulla IF, oppure un percorso IF/IQ separato campionato da hardware adatto. Il modulo attuale marca NFM come non disponibile.

## Vincoli hardware da verificare prima di attivare il menu

1. Confermare che il Si5351 CLK0 della V5A possa generare stabilmente 59,3–69,3 MHz e 133,3–135,3 MHz con livello e spurie accettabili.
2. Verificare banda passante e adattamento del SA602 a questi LO e alle RF di ingresso.
3. Progettare filtri/preselettori RF distinti per 70–80 e 144–146 MHz. Con iniezione inferiore l'immagine cade a RF − 21,4 MHz; senza preselettore possono comparire risposte spurie.
4. Verificare guadagno, rumore, stabilità e sovraccarico del front-end.
5. Misurare la IF a 10,7 MHz e verificare aggancio, AGC, larghezza di banda e demodulazione SSB del SI4732.
6. Per NFM scegliere un demodulatore IF dedicato e valutare alimentazione, commutazione e interfaccia audio senza caricare il percorso analogico originale.

## Nota normativa e di banda

70–80 MHz è qui un intervallo di **ricezione sperimentale**, non una banda radioamatoriale assegnata per intero. In Italia la porzione radioamatoriale dei 4 metri è limitata e soggetta alle disposizioni nazionali vigenti; non etichettare tutto 70–80 MHz come banda amatoriale. 144–146 MHz è il segmento radioamatoriale dei 2 metri nella Regione 1.

## Criterio di integrazione

Il menu VHF e il controllo del Si5351 restano disabilitati finché non sono verificati schema e hardware. Il primo step software è isolato e coperto da test nativi. La ricezione analogica originale, AIR compresa, non deve essere modificata da questo studio.


## Vincoli emersi dal controllo del firmware upstream

Il driver V5A attuale per CLK0 calcola PLLA come frequenza LO moltiplicata per 6 e usa un divisore MultiSynth fisso pari a 6. Il Si5351 deve mantenere PLLA nell'intervallo operativo previsto (600–900 MHz): con LO 133,3–135,3 MHz si ottiene 799,8–811,8 MHz, quindi la catena di clock è coerente con il progetto attuale. Con LO 59,3–69,3 MHz si ottengono invece soltanto 355,8–415,8 MHz, fuori dall'intervallo previsto. Il controllo software presente nel driver non costituisce una garanzia per questi valori bassi: non bisogna usare questa configurazione senza una revisione del driver.

La V5A instrada oggi la conversione attraverso il ramo AIR soltanto sopra 110 MHz. Di conseguenza 144–146 MHz seleziona già il ramo convertito, ma il modello radio e i limiti di banda/UI devono comunque essere estesi con cautela; 70–80 MHz seleziona invece il ramo LNA diretto e non raggiunge il mixer AIR. Per 70–80 MHz servono quindi sia un nuovo percorso di commutazione RF sia un generatore LO con divisore PLL corretto.

Questi risultati restringono l'ordine di lavoro: prima prototipo software e verifica del percorso 144–146 MHz; poi revisione del driver Si5351 e della commutazione per 70–80 MHz. Non abilitare alcuna nuova banda solo perché il test matematico del convertitore passa.


## Revisione del generatore Si5351 applicata nel ramo MLR

È stata preparata anche la modifica al driver CLK0, senza cambiare la commutazione RF o rendere selezionabili le nuove bande:

- LO 59,3–69,3 MHz: MultiSynth intero ÷12, PLLA 711,6–831,6 MHz.
- LO 107,3–135,3 MHz: MultiSynth intero ÷6, PLLA 643,8–811,8 MHz. Questo conserva il rapporto usato dalla banda AIR esistente e copre anche il LO richiesto dai 144–146 MHz.
- Il driver rifiuta frequenze LO fuori da questi intervalli, verifica il lock di PLLA e mantiene CLK1/PLLB separato per il riferimento 32,768 kHz del SI4732.
- Il controllo PLL è stato corretto per verificare realmente 600–900 MHz, invece di usare il precedente controllo approssimativo sul moltiplicatore.

I test nativi ora verificano i registri PLLA/MS0 per ÷12 e ÷6, il mantenimento della configurazione AIR, il rifiuto delle frequenze fuori intervallo e il mancato enable dell'uscita in caso di mancato lock PLLA.

Questa è una verifica software del driver e dei registri attesi, non una misura dell'onda CLK0 reale. Il livello, la forma d'onda, le spurie e il funzionamento del SA602 vanno ancora misurati sulla scheda. La commutazione RF e le nuove bande UI restano intenzionalmente non attive.


### Nota correttiva sul MultiSynth

Il rapporto 12,0 non può essere programmato con il bit **MSx_INT** attivo: la modalità integer del Si5351 ammette soltanto i divisori 4, 6 e 8. Per la banda 70–80 MHz il driver usa quindi il rapporto 12,0 con **MSx_INT=0** (codifica fractional-mode, numeratore zero e denominatore 1). Il rapporto resta matematicamente esatto; il rapporto 6 della banda AIR e dei 144–146 MHz resta invece in modalità integer. Il test dei registri controlla anche questo bit di modalità. Riferimento tecnico: Silicon Labs AN619 / datasheet Si5351.


Il test VHF nativo verifica anche che il driver SI4732 riesca a codificare 10,7 MHz come frequenza AM/SSB (USB e LSB) nel suo intervallo di sintonia. Questo dimostra la compatibilità della parola di sintonia software con la IF scelta, non il corretto caricamento del patch SSB o la demodulazione RF sulla scheda.


Il pianificatore espone ora anche il flag `multisynth_integer_mode`: deve essere falso per il rapporto 12,0 in modalità frazionaria e vero per il rapporto 6 in modalità intera. Il test controlla esplicitamente questa distinzione, oltre ai valori PLL e alle frequenze immagine.


## Integrazione software 2 m SSB

Il ramo MLR ora estende la memoria AIR esistente senza cambiare il numero delle bande persistenti:

- AIR in AM resta limitata a 118–137 MHz, con sintonia su griglia di 1 kHz.
- Selezionando USB o LSB, la stessa memoria passa alla porzione 144–146 MHz e l'interfaccia la etichetta **2M**.
- La sintonia RF 2 m usa passi da 10 Hz a 1 kHz; il SI4732 resta sintonizzato sulla IF convertita di 10,7 MHz.
- Il driver front-end esistente seleziona il percorso mixer per RF oltre 110 MHz; il driver Si5351 genera il LO 133,3–135,3 MHz.
- Il formato dei salvataggi non cambia. Per ora AIR e 2M condividono la stessa memoria: cambiando AM/SSB il firmware riporta la frequenza rispettivamente a 125 MHz o 145 MHz se si trova fuori dal segmento valido.

La logica è coperta da test del modello (limiti, griglia 10 Hz, passi, cambio modalità, etichetta e ripristino dello stato). **Non è ancora una conferma di ricezione RF**: filtro d'ingresso, guadagno, reiezione immagine, livello IF e demodulazione SSB devono essere verificati sulla scheda.

La porzione 70–80 MHz non è ancora esposta nel menu. Richiede una selezione del percorso RF che non interferisca con la FM broadcast 64–108 MHz e un demodulatore NFM dedicato sulla IF. Il solo SI4732 in AM/SSB non fornisce la discriminazione FM stretta.
