# Registro delle modifiche significative

## 15 dicembre 2026 · Valutazione per la consegna

Valutazione richiesta dall'utente rispetto al [vademecum](../project/istructions/Vademecum_Machine_Learning_2026-2027.pdf), §§ 3-7. L'intera pipeline, rieseguita su una copia temporanea con l'ambiente esistente, riproduce identici i JSON dei risultati, le tre tabelle compresse e il testo dei tre PDF. Non sono emersi errori numerici o fughe di informazione nel codice esaminato. Esito: consegnabile dopo le correzioni proposte in [ML-008](RICHIESTE.md#richieste-di-modifica).

- Nell'edizione compatta mancano la distinzione fra capacità predittiva e causalità, gli intervalli di variabilità, la motivazione di modelli, iperparametri, ritardi, metrica principale e inquinanti esclusi, e una discussione di overfitting e limiti.
- Nessun documento discute perché l'errore del test è molto più alto di quello di validazione. I blocchi di validazione coprono gennaio-agosto 2016, il test settembre 2016-febbraio 2017, e anche la persistenza passa da 26,60 a 38,29.
- Nella fascia da P99 il boosting ha MAE superiore a Ridge (154,27 contro 148,63) e le conclusioni non lo commentano.
- `config.toml` e il logo sono esclusi da Git: un clone non esegue la pipeline né genera i PDF.
- Il copione ha circa 10.500 parole, mentre la presentazione prevista dura circa 15 minuti.

## 15 dicembre 2026 · ML-007

Per ogni modello e insieme di ingressi, la valutazione predice sul train e sulla validazione con un solo addestramento per blocco. Aggiunto `training_mae` ai riepiloghi per blocco e aggregati. Il train conta 1.270.703 usi di righe nelle finestre sovrapposte, la validazione 68.816 target in periodi distinti. Verificata la corrispondenza con i punteggi di validazione precedenti e con le medie ponderate. Rigenerati i tre PDF. L'estesa mostra il cambio di segno del divario del boosting fra i primi due e gli ultimi due blocchi. [Risultati](METODOLOGIA_PM25.md#risultati-registrati)

## 14 dicembre 2026 · ML-006

Rivista la narrazione dei tre documenti a partire dalla sezione sul controllo di qualità. I riscontri accompagnano l'interpretazione e le decisioni. Nel copione gli estratti sono introdotti dalle frasi da esporre. Comandi, percorsi, campi tecnici e valori testuali della prima riga usano DejaVu Sans Mono, come i blocchi di codice. Rigenerati i tre PDF e verificati carattere incorporato, margini, figure con didascalia e collegamenti interni.

## 14 dicembre 2026 · ML-005

Collegati nei tre PDF i controlli, gli esiti e i file che li producono. Nell'estesa e nel copione compaiono anche l'estratto della prima riga letta, il calendario verificato per tutte le stazioni, un esempio che collega archivio, target e ingressi e un caso del test con previsioni ed errori. Il [README del progetto](../pm25-pechino/README.md#riprodurre-gli-esperimenti-e-il-pdf) riporta i comandi nell'ordine di riproduzione. Rieseguito `inspect-data` con riepilogo identico byte per byte. Ricalcolati dal CSV del test copertura, MAE e RMSE sugli stessi insiemi, con risultati coincidenti. Rigenerati e controllati relazione compatta (10 pagine), estesa (36) e copione (38).

## 14 dicembre 2026 · ML-004

Creato il [copione orale](../pm25-pechino/reports/discorso.md) per preparare l'intera esposizione del progetto. La ripartizione proposta indica chi presenta dati, modelli e risultati. Il testo comprende i passaggi di parola, la lettura delle figure e le domande per la prova. Il comando `uv run --locked python -m pm25.presentation` genera il [PDF locale](../pm25-pechino/reports/discorso.pdf) dagli asset salvati. Verificati 35 pagine, 18 figure con didascalia sulla stessa pagina, indice cliccabile e leggibilità delle formule. [Richieste](RICHIESTE.md#richieste-di-modifica)

## 13 dicembre 2026 · ML-003

Riscritta l'apertura della relazione estesa con una sezione «Introduzione» autonoma e non numerata, che presenta il problema, l'obiettivo del confronto e il percorso del progetto in modo accessibile. Aggiunti brevi orientamenti dopo i titoli dei quattro capitoli; semplificata la formulazione iniziale della domanda di ricerca e rimossa una ripetizione sulla scelta dell'orizzonte. Rigenerato `relazione_estesa.pdf`: il sommario include l'introduzione e i controlli sul testo estratto confermano la presenza delle quattro aperture. [Relazione sorgente](../pm25-pechino/reports/report.md) · [Richieste](RICHIESTE.md#richieste-di-modifica)

## 15 dicembre 2026 · ML-012

Su proposta del tutor e con l'approvazione dell'utente, `analyze-data` calcola ora sullo sviluppo: cardinalità di ogni variabile, autocorrelazione del PM₂.₅ per stazione da 0 a 48 ore, correlazione di Pearson tra le 16 feature numeriche della configurazione con le altre stazioni e controlli sui valori estremi. I numeri compaiono a terminale e nel file `development_diagnostics.json`, e due figure nuove (autocorrelazione, matrice) entrano nelle edizioni. Nessun modello è stato riaddestrato e il test non è stato usato. Rieseguito `analyze-data` due volte con file identici byte per byte, e i valori già presenti nel file sono invariati.

Esiti. L'autocorrelazione media è 0,97 a un'ora, 0,76 a sei, 0,40 a ventiquattro e 0,14 a quarantotto. Sostiene i ritardi 1 e 6. A 24 ore la curva continua a scendere (0,41 a 23 ore, 0,38 a 25) e non mostra un picco giornaliero, quindi il ritardo 24 resta un'ipotesi non verificata. Dodici coppie di feature su 120 hanno |r| ≥ 0,7, tra cui ritardo 0 e ritardo 1 (0,97) e ritardo 0 con la mediana delle altre stazioni (0,93). Non troviamo valori impossibili. Delle 17.300 misure sopra il limite IQR, 15.964 hanno nell'ora precedente o nelle altre stazioni un valore almeno pari al limite, e delle 672 misure di almeno 500 µg/m³ ne hanno 665. Il massimo (999 µg/m³, Wanshouxigong, 08/02/2016) non è isolato. Le sette misure da 500 senza sostegno non sono verificate con una fonte indipendente.

Testo. La relazione estesa ha una sottosezione sulla ABT (1.2), una sulle cause ignote dei mancanti, che non possiamo assumere casuali (1.4), e tre nuove in 1.6 (autocorrelazione, correlazione tra gli ingressi, valori anomali validi e non validi), con la colonna *Distinti* nella tabella delle variabili. Ritardo 24 e limiti sono stati allineati. Il copione ha gli stessi contenuti in voce parlata e cinque nuove domande. La compatta riporta le stesse analisi in forma breve, con la figura dell'autocorrelazione e senza la matrice. Figure rinumerate da 1 a 22 nell'estesa e nel copione. Le pagine passano a 49 (estesa), 55 (copione) e 15 (compatta). La soglia di 500 µg/m³ e la definizione di «sostenuto» sono scelte descrittive nostre, da confermare. Le motivazioni sulla multicollinearità e su Ridge sono interpretazioni, e i coefficienti non sono stati esaminati. Nello stesso intervento il copione mostra l'output di `inspect-data` prima di citarne righe, colonne e mancanti: i blocchi usano le stesse funzioni di formattazione del comando (`data_checks.py`), quindi coincidono con il terminale. La compatta supera ora il «circa 10 pagine» del vademecum (15 pagine con frontespizio e indice): da valutare con l'utente se accorciarla. [Relazione estesa](../pm25-pechino/reports/report.md) · [Copione](../pm25-pechino/reports/discorso.md) · [Richieste](RICHIESTE.md#richieste-di-modifica)

## 15 dicembre 2026 · ML-011

Aggiunta nella relazione estesa e nel copione una spiegazione dei modelli applicabili tra quelli della dispensa (regressione lineare, alberi, foreste, k vicini, SVR, reti neurali) e di quelli non applicabili alla regressione. La scelta di Ridge e boosting è giustificata dal criterio della domanda (effetto degli ingressi a parità di modello, famiglie con ipotesi diverse). Il testo dichiara che nessun altro modello è stato confrontato e che una foresta casuale sarebbe il controllo più semplice. Le ragioni di esclusione sono giudizi teorici e pratici, non risultati sperimentali, e vanno confermate dal gruppo. Aggiunta anche una domanda con risposta nel copione. PDF rigenerati senza logo. [Relazione estesa](../pm25-pechino/reports/report.md) · [Copione](../pm25-pechino/reports/discorso.md) · [Richieste](RICHIESTE.md#richieste-di-modifica)

## 15 dicembre 2026 · ML-010

Su richiesta dell'utente, che ha tolto il vincolo sul copione orale, la relazione estesa e il copione includono ora le novità di ML-008 e ML-009 senza rimuovere nulla. Relazione estesa: variabili, regressione e altri inquinanti esclusi, motivazione di ritardi, modelli, metrica e iperparametri, nuova sezione 2.7 sulla ricerca e la curva sulle iterazioni (figura 12), diagnostica dei residui con lettura del grafico (figura 16), sottostima dei picchi, intervalli con tre durate di blocco, sezione 3.5 sul confronto dei periodi, conclusioni su associazione e causalità e limiti. Figure rinumerate da 1 a 20. Il PDF passa da 36 a 42 pagine. Copione: gli stessi contenuti nelle tre voci, con commento ai due nuovi grafici, nuove domande e risposte, risposte su α e foglie aggiornate. Il PDF ha 45 pagine. Per leggere i segnaposto anche nell'edizione estesa e nel copione, `report.py` e `presentation.py` calcolano ora tabelle di periodi e intervalli. I numeri scritti a mano nella prosa del copione vanno rivisti se cambiano gli esperimenti. Le motivazioni di esclusioni, ritardi e modelli restano formulate in revisione e vanno confermate dal gruppo. [Relazione estesa](../pm25-pechino/reports/report.md) · [Copione](../pm25-pechino/reports/discorso.md) · [Richieste](RICHIESTE.md#richieste-di-modifica)

## 15 dicembre 2026 · ML-009

Dal confronto con la dispensa (sezioni 8.2, 11.2–11.4) emergevano tre lacune. Aggiunti `tune-models`, che cerca α (7 valori) e 63 combinazioni di tasso di apprendimento, foglie e iterazioni sui soli blocchi di validazione, e `diagnose-residuals`, che riassume i residui del test. La griglia riproduce i risultati salvati per le impostazioni iniziali, che il codice verifica.

Esito. Ridge è quasi insensibile ad α fino a 100. Nel boosting il MAE di validazione tocca il minimo intorno a 100 iterazioni con η = 0,1, mentre l'errore di addestramento continua a scendere. La combinazione migliore riduce il MAE di validazione di 0,09 µg/m³ con le altre stazioni (0,4%) e di 0,01 con gli ingressi locali. Differenza trascurabile e ottimistica perché stimata sugli stessi blocchi: le impostazioni iniziali restano e il test non è stato ripetuto. I residui del test hanno code pesanti e dispersione crescente con la previsione. La relazione compatta riporta ricerca, curva e residui. La relazione estesa e il copione sono stati aggiornati in ML-010. [Relazione](../pm25-pechino/reports/report_compact.md) · [Richieste](RICHIESTE.md#richieste-di-modifica)

## 15 dicembre 2026 · ML-008

Applicate le correzioni approvate alla relazione compatta: tipo di problema, variabili ed esclusioni, motivazione di ritardi, modelli, metrica e iperparametri, sovradattamento, confronto tra i periodi di validazione e test, errori sui picchi, intervalli di variabilità, distinzione tra associazione, previsione e causalità, limiti. Rimossi dal testo comandi e percorsi. Il confronto tra periodi è descrittivo e successivo al test: nel test le misure da 179 µg/m³ in su sono il 16,4%, in validazione il 5,2%. Le motivazioni di esclusioni, ritardi e famiglie di modelli sono formulate in revisione: vanno confermate dal gruppo prima dell'orale.

Versionato `config.toml`, con i nomi degli autori, per indicazione dell'utente. Il logo resta escluso e il frontespizio usa il nome dell'Ateneo quando il file manca. Il copione orale non è stato modificato. La relazione ha 10 pagine di testo oltre a frontespizio e indice. [Relazione](../pm25-pechino/reports/report_compact.md) · [Richieste](RICHIESTE.md#richieste-di-modifica)

Su richiesta dell'utente, nell'edizione compatta le tabelle non si spezzano più tra due pagine e il titolo resta con la tabella che apre. Verificato sulle 12 pagine del PDF. L'utente ha autorizzato il push su GitHub e l'unione in `main`.

## 12 dicembre 2026 · ML-002

Integrata la memoria del progetto **MACHINE LEARNING** nei Markdown esistenti per dare continuità a più conversazioni. Le decisioni passano a Codex tramite una scheda breve, con evidenze e approvazione esplicita se serve implementare. Il ritorno verso ChatGPT avviene leggendo i documenti pertinenti dal repository privato dopo un push autorizzato. Registrate le preferenze dichiarate e i precedenti verificabili. [Richieste](RICHIESTE.md) · [Protocollo](README.md#aggiornare-la-memoria-nei-due-sensi)

## 12 dicembre 2026 · ML-001

Creati contesto di studio, guida metodologica, mappa della dispensa, stato, richieste e istruzioni per ChatGPT. Impostato Git alla radice per mantenere nello stesso repository il contesto e il progetto, con esclusioni per fonti e derivati didattici, artefatti locali e dati ricaricabili. I numeri della guida provengono dai JSON preesistenti. L'inventario è in [STATO.md](STATO.md). Commit locale `2f9821e`.

## Riferimenti allo stato precedente

- **Dispensa, lettura continua.** Le rielaborazioni sono state unite in sezioni tematiche per facilitare la lettura del volume. Il confronto con l'edizione precedente ha permesso di recuperare spiegazioni, condizioni ed esempi persi durante la revisione. Restano disponibili le unità sorgente e le associazioni con le trascrizioni per il riscontro puntuale. [Verifica editoriale locale](../lecture-notes/lezioni/verifica-volume.md#verifiche-delle-edizioni-precedenti) · [Regole editoriali](../lecture-notes/AGENTS.md)
- **Dispensa, aggiornamento del PDF.** Il comando `libro` trasferisce i segni testuali al nuovo impaginato. Quando un passaggio riscritto rende ambiguo il trasferimento, conserva il PDF annotato e segnala il punto da verificare. La lezione 18 è stata integrata in § 15.7 dallo stesso notebook di L16–17. Gli approfondimenti sulla validazione usano gli output salvati e dichiarano l'esempio ipotetico. [Annotazioni](../lecture-notes/README.md#studiare-e-annotare-in-vs-code) · [Verifica dell'aggiornamento L18](../lecture-notes/lezioni/verifica-volume.md#aggiornamento-con-la-lezione-18)
- **PM₂.₅, scelte sperimentali.** Le ragioni documentate per orizzonte, ordine temporale, confronto appaiato e modelli sono raccolte nella [guida metodologica](METODOLOGIA_PM25.md), che rimanda alla [relazione estesa](../pm25-pechino/reports/report.md) e ai risultati. Le domande ancora aperte restano nella guida e nello stato.

Questi riferimenti vengono dagli artefatti verificati, dalla cronologia Git disponibile e dalle indicazioni dell'utente nella conversazione corrente. Le conversazioni precedenti alla configurazione del workspace non erano disponibili come fonti verificabili. Gli artefatti attestano i risultati e le scelte che documentano. Eventuali motivazioni o approvazioni ulteriori richiedono una fonte.

Per una nuova voce registra data, ID se presente, decisione o modifica, motivazione, riscontri, effetti e commit quando disponibile. Se una decisione supera una voce precedente, cita il riferimento precedente e aggiorna il solo documento che descrive lo stato corrente.
