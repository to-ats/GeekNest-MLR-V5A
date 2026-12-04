# Verifica tecnica MLR – GeekNest V5A

Data verifica: 4 dicembre 2026. Questa scheda distingue le funzioni presenti nel sorgente TinyRadio fissato dal progetto da quelle che richiedono sviluppo o hardware aggiuntivo.

## Gia presenti nella base compilata

- Display ST7789 320 × 240, interfaccia a colori.
- Cinque temi selezionabili: Dark, Paper, Parchment, Midnight e Forest.
- Analizzatore audio: ingresso analogico SI4732 campionato a 16 kHz, FFT a 256 campioni e 32 barre.
- Ricezione SI4732 con bande LW, MW, SW e FM/VHF; la V5A aggiunge AIR 118–137 MHz tramite mixer SA602 e Si5351.
- Memoria di sintonia per ciascuna banda: frequenza, modo e passo, salvati in memoria non volatile.
- Data/ora RTC e lettura temperatura/umidita.
- Build dedicata alla scheda V5A e test automatici.

Queste funzioni sono quelle della base upstream; non sono state tutte collaudate fisicamente sulla radio dell'utente in questa sessione.

## Da sviluppare

1. **Banchi di canali preimpostati**: liste distinte per broadcasting, radioamatori e servizi; nomi, frequenza, modo, larghezza/passo e richiamo rapido. Le memorie attuali per banda non equivalgono a questi banchi.
2. **Schermata MLR**: accesso semplice a ricevitore, banchi, strumenti e (solo dopo verifica hardware) Internet Radio.
3. **Ricezione digitale**: prima acquisizione audio stabile e testata; poi analisi/decodifica per singolo protocollo. Non dichiarare FT8, RTTY, PSK31 o NAVTEX funzionanti finché non esistono decoder integrati e prove su segnali reali.
4. **Meteo e propagazione**: strumenti di rete opzionali, separati dal ricevitore e disattivati quando non c'e Wi-Fi.
5. **Internet Radio**: richiede Wi-Fi, decodifica stream e un collegamento audio dall'ESP32 all'amplificatore. Il percorso V5A documentato instrada l'audio analogico del SI4732 all'amplificatore; non e documentato un ingresso audio digitale ESP32 verso lo stesso amplificatore. Prima di scrivere la funzione bisogna verificare schema e punti di collegamento o progettare una piccola modifica hardware.

## Limiti da non nascondere

- Il SI4732 non offre copertura continua 100 kHz–50 MHz. La V5A documenta LW 153–279 kHz, MW 520–1710 kHz, SW e FM secondo i limiti del chip; l'intervallo esposto dal software non garantisce sensibilita o prestazioni fuori dai limiti RF documentati.
- AIR 118–137 MHz e una conversione esterna della V5A, non una banda nativa SI4732.
- FM 70–80 MHz e NFM non sono ancora qualificati come funzione operativa: il firmware attuale espone la banda FM/VHF e non presenta una modalita NFM dedicata verificata.
- FT8 e gli altri modi digitali non sono decoder gia presenti. Il campionamento audio usato per lo spettro e un punto di partenza, non la prova che un decoder possa girare con affidabilita.
- Nessun firmware va installato sulla radio principale prima di verificare il backup originale e la compatibilita dell'immagine.

## Ordine di lavoro proposto

1. Congelare e conservare la build baseline riuscita.
2. Implementare i banchi di memoria e la relativa navigazione, senza cambiare driver RF o gestione alimentazione.
3. Compilare e passare i test host; controllare dimensioni RAM/flash.
4. Integrare un primo strumento digitale leggero solo dopo aver verificato acquisizione e buffer audio.
5. Decidere Internet Radio dopo la verifica del percorso audio hardware.
6. Preparare una release MLR solo quando il pacchetto contiene davvero queste modifiche e supera i test.

## Stato della consegna

La build riuscita il 4 dicembre 2026 e una **baseline TinyRadio V5A**, non la release MLR completa. Il suo successo prova che la pipeline di compilazione funziona; non prova che le funzioni elencate come da sviluppare siano state realizzate.
