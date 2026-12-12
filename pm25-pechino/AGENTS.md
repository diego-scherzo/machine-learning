# Regole di lavoro per il progetto PM2.5

- Parti dai dati effettivamente caricati. Le informazioni della fonte e le osservazioni preliminari guidano i controlli. Riporta come risultati i fatti verificati dal codice del progetto, con output leggibili e riproducibili.
- Per ogni scelta sui dati, mostra in ordine il controllo, il suo esito, la motivazione e l'eventuale intervento. Per esempio, prima cerca e conta i valori mancanti, poi mostra dove si concentrano e solo in seguito decidi se e come trattarli.
- Conserva i dati originali. Se una trasformazione modifica valori, colonne o righe, mostra che cosa cambia con un confronto prima e dopo, indicando i conteggi o la misura pertinente.
- Procedi per una microtappa alla volta. Rendi visibili a terminale o negli output salvati i passaggi eseguiti, spiega il perché delle scelte e indica la sezione della dispensa da studiare.
- Scrivi il codice in inglese, inclusi i nomi dei moduli, delle funzioni e delle variabili, i commenti, le docstring e i messaggi della CLI. Usa le funzionalità della versione Python fissata dal progetto, scegli nomi chiari, rendi espliciti i controlli sui dati e misura le ottimizzazioni che incidono sulle prestazioni. Mantieni in italiano la documentazione didattica e le spiegazioni.
- Organizza il codice in moduli Python sotto `src/pm25/`. Usa `data.py` per acquisire i dati, `data_checks.py` per calcolare i controlli e salvare il riepilogo, e `report.py` per generare il PDF dai risultati salvati.
- A ogni tappa di sviluppo aggiorna contestualmente il contenuto o le tabelle pertinenti della relazione con i risultati verificati, rigenera il PDF e controlla che rifletta il lavoro svolto.
