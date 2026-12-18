# Registro delle modifiche significative

## 18 dicembre 2026 · ML-033

- **Richiesta.** Approfondire nei tre documenti contesto, problema, utilità, variabili, Data Quality Report, target e sbilanciamento, ed esplorazione con le sue implicazioni.
- **Motivazione.** Sono i punti richiesti dal Vademecum (§3 e §4.1).
- **Esito.** Nuovo modulo `quality_report.py` (DQR e coerenza dello sviluppo), analisi di target e condizioni meteo in `analyze-data`, figura `target_balance`, figura del vento estesa. Modelli e risultati predittivi invariati.
- **Riscontri.** Nello sviluppo eventi 10,0% (1,1% ad agosto, 18,8% a ottobre), 35,1% dei superamenti da sotto soglia, PM2.5 superiore al PM10 nel 5,86% delle ore, meteo identico per Changping–Dingling e Dongsi–Tiantan.
- **Aperto.** Il Vademecum (§5.2) chiede una relazione di circa 10 pagine; la compatta ne ha 36. Analisi descrittive svolte dopo la valutazione sul test, sui soli dati di sviluppo.

## 18 dicembre 2026 · ML-032

Sostituito il riepilogo delle altre stazioni (mediana, IQR, conteggio) con le prime due componenti principali delle altre undici, stimate per ogni stazione da prevedere sul solo addestramento. Rieseguita tutta la catena, test compreso, e riscritte le parti interessate dei tre documenti. Rimossa la prova di ablazione mediana-poi-altre. Supera la decisione di ML-031.

**Cronologia reale.** La scelta è successiva alla valutazione sul test della versione con mediana, IQR e conteggio. Prima è stata fatta una prova fuori dal progetto sui soli blocchi di validazione: due componenti miglioravano il MAE in tutti e quattro i modelli (Ridge −0,38, foresta −0,55, boosting −0,31, k-NN −0,59). Nella stessa prova le undici stazioni separate davano risultati simili alle componenti per Ridge e boosting e migliori per il k-NN (MAE 24,77 contro 25,49). L'utente ha scelto le componenti e ha chiesto di non mostrare confronti nei documenti. I documenti non dichiarano quando la scelta è stata fatta.

Risultati: MAE di test 35,34 (Ridge), 33,15 (foresta), 32,71 (boosting) e 35,40 (k-NN), prima 35,98, 33,71, 33,60 e 36,09. Cambiano alcune conclusioni: nella fascia estrema il boosting ha ora il MAE più basso, tutte le stazioni migliorano con tutti i modelli e le differenze di precisione rispetto alla persistenza non sono distinguibili. Nessun commit.

## 18 dicembre 2026 · ML-030

Armonizzate le aggiunte di ML-028 e ML-029 nei tre documenti mantenendo le rispettive funzioni: relazione accademica estesa, sintesi per la consegna e copione discorsivo. Contestualizzate PCA, k-NN pesato, regressione logistica, F1, AUC e precisione media; distinta con un esempio la soglia dell'evento dal livello di avviso. Verificati i dati citati rispetto al codice e agli output salvati. Chiarita la differenza tra prestazioni vicine ed equivalenza statistica, e la natura retrospettiva della scelta della regola F1. Esplicitati i cinque requisiti per uno sviluppo operativo. Revisione esclusivamente editoriale, nessuna nuova stima sperimentale.

Rigenerati i tre PDF con il generatore del progetto: relazione compatta 32 pagine e 12 figure, estesa 58 pagine e 31 figure, copione 58 pagine e 31 figure. Verificati testo estratto, destinazioni dei collegamenti interni e impaginazione di un campione di pagine. Nessun commit.

## 18 dicembre 2026 · ML-029

Riordinati i tre documenti: la segnalazione dei superamenti è dichiarata come secondo compito nella domanda, le sue misure stanno accanto a MAE e RMSE, la scelta di k sta nella descrizione del k-NN, la PCA segue la matrice di correlazione, le segnalazioni hanno una sezione propria. Introdotto `select-alert-levels`: ogni metodo, persistenza compresa, avvisa al livello con F1 più alta in validazione.

**Cronologia reale.** Questa regola è stata introdotta dopo aver visto sul test i conteggi con livello uguale al P90 e le curve precisione-recall. L'utente è stato avvisato che cambiava risultati già scritti e ha approvato. I livelli usano soltanto i dati di validazione. Cambia la conclusione: prima la persistenza segnalava più eventi delle regressioni (69,7% contro 59-66%), ora tutti i modelli ne segnalano più di lei (69-79% contro 67%). Nessun commit.

## 18 dicembre 2026 · ML-028

Aggiunti su richiesta dell'utente la PCA delle stazioni nell'esplorazione, il k-NN pesato come quarto modello di regressione e la regressione logistica per i superamenti del P90, nei passi corrispondenti di codice, tre documenti e README. Rieseguiti test, incertezza, diagnostiche, segnalazioni, sensibilità, importanza e ricerca degli iperparametri. I punteggi di validazione e di test di Ridge, foresta e boosting coincidono con quelli precedenti.

**Cronologia reale.** I tre metodi sono stati aggiunti quando il test di Ridge, foresta e boosting era già stato valutato e visto. Il numero di vicini (100) e il taglio della logistica (0,30) sono scelti soltanto sui blocchi di validazione. Il livello di 155 µg/m³ citato per confrontare boosting e logistica è letto sul test ed è dichiarato tale nei testi. I documenti non indicano il momento dell'aggiunta. Cambia una conclusione già riportata: la persistenza non ha più il recall più alto nelle segnalazioni, perché la logistica di rete segnala il 79,0% dei superamenti con precisione non distinguibile. Nessun commit.

Durante il lavoro i sorgenti delle relazioni risultavano modificati anche dall'esterno, con la precisazione che il progetto non è un sistema di allerta. La precisazione è conservata. Riparati i danni di quel salvataggio: il carattere ₅ spezzato in 19 punti della compatta, un «Non ?» e frasi ripetute nell'estesa.

## 18 dicembre 2026 · ML-027

Verificata l'analisi ML-026 richiesta dall'utente, ricalcolandola in memoria dalle previsioni salvate. Tutti i campi di `alert_diagnosis.json` coincidono con il ricalcolo e tutti i 50.435 casi comuni hanno previsioni finite. Chiarito nella sintesi e nelle sezioni pertinenti dei tre documenti che l'analisi è una simulazione retrospettiva delle segnalazioni a sei ore. Corrette le formulazioni sulla precisione, sui superamenti con misura iniziale sotto soglia (due istanti, senza stima dell'ora di inizio dell'episodio) e sulle differenze fra soglie. Il P90 è un riferimento statistico. Per un sistema operativo servirebbero soglia di intervento, costi degli errori, tempi effettivi di disponibilità e dati futuri indipendenti.

Rigenerati i tre PDF e verificati indici, collegamenti e grafici. La compatta ha 27 pagine e 10 figure, l'estesa 52 pagine e 29 figure, il copione 51 pagine e 29 figure. Il confronto delle impronte degli output ha rilevato modifiche soltanto alle etichette delle due figure sulle segnalazioni. I risultati numerici sono riprodotti esattamente.

## 17 dicembre 2026 · ML-026

Aggiunta l'analisi delle segnalazioni nel passo delle fasce di concentrazione. `diagnose-alerts` rilegge le previsioni salvate e usa il P90 dell'addestramento per contare segnalazioni corrette, eventi mancati e falsi allarmi sui casi comuni. Distingue i superamenti a sei ore secondo il livello osservato all'emissione, esplora soglie da 50 a 350 µg/m³ e calcola al P90 intervalli a blocchi di 7 giorni (10.000 repliche) per le differenze appaiate. Due figure (28 e 29), due blocchi di output e testo nei tre documenti. `uncertainty.py` espone `block_totals` per riuso. I risultati e la correzione delle interpretazioni sono registrati nella [guida al progetto](METODOLOGIA_PM25.md#risultati-registrati) e in ML-027.

**Cronologia reale.** L'analisi è stata aggiunta quando il test era già stato valutato e dopo aver visto i conteggi al P90. La griglia di soglie (50–350, passo 10) è una scelta di descrizione fatta in quel momento. Non cambia modelli, impostazioni o conclusioni sul MAE. I documenti non indicano il momento dell'aggiunta. Cambiata anche la regola in `AGENTS.md`: le migliorie si integrano subito nel passo giusto, senza attendere un'approvazione, salvo che cambino scelte già fatte, il confine del test o richiedano push. Nessun commit.

## 17 dicembre 2026 · ML-025

Aggiornato il generatore comune con indice gerarchico, puntinatura, numeri di pagina allineati e prosecuzione su più pagine. I capitoli iniziano su una pagina nuova. Nel copione la pagina di apertura di ogni parte introduce il relativo primo capitolo. Il testo è giustificato con un rientro di 5 mm sulla prima riga. Ripristinato il titolo esatto da cui il generatore della compatta ricava la bibliografia condivisa.

La compatta ha 26 pagine e 10 figure, con un indice di una pagina. L'estesa e il copione hanno 48 pagine e 27 figure ciascuno, con indici di due pagine. Verificati i 129 collegamenti ai titoli, i numeri di pagina, l'inizio dei capitoli e il rientro tramite estrazione e anteprime. I 45 output sperimentali versionati hanno la stessa impronta prima e dopo la rigenerazione.

## 17 dicembre 2026 · ML-024

Su richiesta dell'utente riscritta la relazione estesa in registro accademico. La sintesi introduce domanda, disegno ed esito. Le tabelle derivate dai risultati salvati presentano il confronto in validazione e nel test. La discussione collega guadagno medio, variabilità temporale, sottostime nei picchi e condizioni di applicabilità. Conservati i dodici passaggi, le 27 figure e gli estratti di codice.

Il PDF esteso passa da 55 a 41 pagine. Verificati numerazione delle figure, tabelle principali e impaginazione di pagine rappresentative. Il confronto delle impronte prima e dopo la generazione non ha rilevato modifiche nei 45 file di output versionati né nei PDF della relazione compatta e del copione.

## 17 dicembre 2026 · ML-023

Su richiesta dell'utente riscritto integralmente il copione orale, mantenendo le tre voci, i dodici passaggi, le 27 figure e tutti i riferimenti agli output. I passaggi «Da dire» guidano l'esposizione. Esempi, spiegazioni delle formule e domande per la discussione sono collocati vicino ai passaggi pertinenti o nel ripasso finale. Chiarita la distinzione tra l'ora del target, che assegna l'esempio al periodo, e l'ora di emissione, che determina i dati disponibili per l'addestramento.

Riscontri: verificati i segnaposto rispetto ai risultati locali, rigenerato il PDF di 45 pagine e controllate la sequenza delle 27 figure e l'impaginazione di pagine rappresentative. L'intervento riguarda il copione e la memoria relativa alla richiesta. Codice, esperimenti e metriche restano invariati.

## 17 dicembre 2026 · ML-022

Aggiunte undici figure, ciascuna nel passo dell'analisi a cui appartiene: sequenze mancanti, protocollo nel tempo, errore di addestramento e di validazione, ablazione, importanza per permutazione, MAE sul test, intervalli del Δ MAE, due settimane di previsioni, autocorrelazione dei residui, Δ MAE per stazione, errore per fascia. La relazione estesa e il copione le contengono tutte; la compatta solo il protocollo nel tempo e il MAE sul test, per non allungarla. Nuovo comando `analyze-importance`, con output stampato nei documenti.

L'importanza è calcolata sui blocchi di validazione ed è stata aggiunta quando il test era già stato valutato; non cambia modelli, impostazioni o scelte. La finestra delle due settimane è scelta attorno al massimo misurato ad Aotizhongxin nel test, e la didascalia lo dichiara. Le spiegazioni sul picco mancato e sul ritardo zero in Ridge sono scritte come interpretazioni.

Riscontri: il comando riproduce i MAE di validazione salvati; i file di output tracciati da Git sono invariati; figure numerate in sequenza e controllo «output prima della citazione» senza nuovi casi. Compatta 19 pagine e 10 figure, estesa 55 pagine e 27 figure. Su richiesta dell'utente il copione è stato poi reso meno dettagliato, con tutte le sezioni, i 27 grafici, i blocchi di output e i segnaposto invariati e nessun numero nuovo: da circa 16.500 a 12.800 parole e da 61 a 54 pagine. Nessun commit né push.

Nelle sezioni sulla divisione tra sviluppo e test dei tre documenti è ora spiegato l'approccio (hold-out cronologico, perché non casuale, limiti: stesse stazioni, test di sei mesi senza estate). Solo testo: nessun confine, modello o numero è cambiato; l'estensione del test a un anno è stata valutata e non attuata.

## 17 dicembre 2026 · ML-021

Aggiunta la Random Forest come terzo modello, in validazione, test, intervalli, diagnosi, figure e nei tre documenti, con la motivazione dei modelli usati ed esclusi. La foresta è stata aggiunta dopo aver visto i risultati sul test di Ridge e boosting. Le sue impostazioni (100 alberi, un terzo delle variabili per divisione, almeno 20 righe per foglia, seme 42) sono state fissate prima di vederne i risultati e non sono state cambiate; nessuna ricerca. Per indicazione dell'utente i documenti non dichiarano il momento dell'aggiunta e non contengono frasi che affermino il contrario: a una domanda su questo si risponde con questa voce.

I risultati di Ridge e boosting sono invariati: 37.471 valori dei JSON e le 52.128 previsioni del test confrontati con la copia precedente, zero differenze. Test: MAE della foresta 34,89 locale e 33,71 con le altre stazioni (−1,18), intervallo al 95% [−1,65, −0,69]; miglioramento in 12 stazioni su 12; fascia da P99 la peggiore in assoluto. Il boosting con rete resta il MAE più basso (33,60). [Metodologia](METODOLOGIA_PM25.md#risultati-registrati)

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

## 16 dicembre 2026 · ML-020

**Richiesta e approvazione.** Dopo il giudizio su coerenza, ripetizioni e guida al lettore dei tre Markdown, l'utente approva la riscrittura con «vai agisci come lo rifaresti e cambia tutto».

**Scelta.** Scaletta comune: domanda, dati e qualità, divisione tra sviluppo e test, target, esplorazione, persistenza e metriche, ingressi, validazione, modelli, risultati in validazione, test e diagnosi, conclusioni. Ogni tappa dice perché, che cosa si è fatto, mostra l'output una volta, lo legge e, dove serve, chiude con la scelta. La preparazione degli ingressi per Ridge sta nel capitolo dei modelli, per non rimandare a un modello non ancora presentato.

**Esito.** Eliminate tabelle e figure che ripetevano un blocco di output (figure dell'estesa da 22 a 15). Il controllo sui target mancanti passa nel capitolo del test. Gli output comuni sono raccolti in `src/pm25/evidence.py`. Rimosse sei figure non più prodotte. Corretti «due frecce» (il grafico non ne aveva) e le iterazioni scelte, che coincidono con il minimo di validazione.

**Riscontri.** PDF ricomposti senza logo: nessun segnaposto rimasto, figure numerate in sequenza, `ruff` pulito, file numerici in `outputs/` invariati. Il controllo automatico sull'ordine fra output e citazioni segnala solo falsi positivi nell'estesa e nel copione.

## 16 dicembre 2026 · ML-018

Comandi registrati ed eseguiti nell'ordine dell'analisi (in particolare `tune-models` accanto alle altre prove di validazione, prima del test, e `estimate-uncertainty` subito dopo `evaluate-test`). Le stampe stanno in `console_output.py` e le usano terminale, relazioni e copione; `results.py` legge i riepiloghi in un solo modo, con i controlli sulla configurazione, al posto di letture dirette dei JSON e di importazioni dal modulo della riga di comando. Tolti l'alias `controlla-dati` e i controlli per formati di output superati. README riordinato. L'ordine dei comandi è quello logico: la ricerca degli iperparametri resta eseguita in origine dopo il test (ML-009), usando solo la validazione.

Riscontri: esecuzione completa da zero in due copie pulite, codice precedente e nuovo. I 40 file di output coincidono tra loro e con quelli versionati, le stampe a terminale coincidono, i tre PDF sono uguali pagina per pagina (testo e immagine).

## 16 dicembre 2026 · ML-015

Aggiunte a relazione estesa e copione: caso Dingling, miglioramento percentuale e residuo medio per fascia, autocorrelazione dei residui, riordino delle conclusioni in risposta, interpretazione, rilevanza pratica, limiti e sviluppi, con il limite sui picchi. I numeri sono stampati da `analyze-data`, `diagnose-test` e `diagnose-residuals`.

Riscontri: autocorrelazione dei residui media 0,87/0,85 (Ridge/boosting) a 1 ora, attesa per l'orizzonte di 6 ore, e 0,06/0,07 a 6 ore. Per Ridge il guadagno da P99 in su è il più grande in µg/m³ e il più piccolo in percentuale (2,7%). A Dingling la sovrastima media di Ridge passa da 4,30 a 12,46; lo stesso andamento c'è a Huairou e Changping, che però migliorano, quindi la spiegazione resta un'ipotesi. Predizioni salvate identiche (SHA-256) e valori precedenti dei residui invariati. Modifiche dopo la visione del test, senza riaddestramento.

## 16 dicembre 2026 · ML-014

Da una checklist trasmessa dall'utente entrano in relazione estesa e copione: aggregazione delle altre stazioni, esclusione degli altri inquinanti, mediana come riempimento, bias e varianza in Ridge, confronto teorico con OLS, Lasso ed Elastic Net, studio di ablazione. Scartati il confronto con altre baseline (la scelta della persistenza era già decisa) e gli esperimenti facoltativi. OLS, Lasso ed Elastic Net non sono stati addestrati. Corretta nel copione una frase errata della sezione 9.2.

## 16 dicembre 2026 · ML-013

Motivo: le righe con target mancante sono escluse dall'errore, e l'errore sarebbe ottimistico se cadessero nelle ore più inquinate. Il controllo confronta, alla stessa ora del target, la mediana del PM₂.₅ misurato dalle altre stazioni (`diagnose-test`, chiave `missing_targets` di `holdout_diagnostics.json`).

Esito: mediana 51 µg/m³ nelle ore con target mancante contro 62 in quelle con target; quota da 179 µg/m³ in su 8,9% contro 17,0%. Non emergono indizi di buchi concentrati nelle ore inquinate. Limiti: 288 casi su 1.065 senza alcuna altra stazione; descrive l'ora, non la stazione; composizione per stazione non controllata; verifica successiva al test. Le predizioni salvate hanno lo stesso SHA-256 di prima e le altre chiavi del JSON sono invariate. Ricompilati i tre PDF senza logo. Nello stesso commit entra la riscrittura del copione chiesta dall'utente per chiarezza: termini definiti alla prima occorrenza, passaggi sui dati mancanti riformulati e difesa della persistenza come riferimento al posto di quello stagionale, che non è stato misurato.

## 15 dicembre 2026 · ML-012

Su proposta del tutor e con l'approvazione dell'utente, `analyze-data` calcola ora sullo sviluppo: cardinalità di ogni variabile, autocorrelazione del PM₂.₅ per stazione da 0 a 48 ore, correlazione di Pearson tra le 16 feature numeriche della configurazione con le altre stazioni e controlli sui valori estremi. I numeri compaiono a terminale e nel file `development_diagnostics.json`, e due figure nuove (autocorrelazione, matrice) entrano nelle edizioni. Nessun modello è stato riaddestrato e il test non è stato usato. Rieseguito `analyze-data` due volte con file identici byte per byte, e i valori già presenti nel file sono invariati.

Esiti. L'autocorrelazione media è 0,97 a un'ora, 0,76 a sei, 0,40 a ventiquattro e 0,14 a quarantotto. Sostiene i ritardi 1 e 6. A 24 ore la curva continua a scendere (0,41 a 23 ore, 0,38 a 25) e non mostra un picco giornaliero, quindi il ritardo 24 resta un'ipotesi non verificata. Dodici coppie di feature su 120 hanno |r| ≥ 0,7, tra cui ritardo 0 e ritardo 1 (0,97) e ritardo 0 con la mediana delle altre stazioni (0,93). Non troviamo valori impossibili. Delle 17.300 misure sopra il limite IQR, 15.964 hanno nell'ora precedente o nelle altre stazioni un valore almeno pari al limite, e delle 672 misure di almeno 500 µg/m³ ne hanno 665. Il massimo (999 µg/m³, Wanshouxigong, 08/02/2016) non è isolato. Le sette misure da 500 senza sostegno non sono verificate con una fonte indipendente.

Testo. La relazione estesa ha una sottosezione sulla ABT (1.2), una sulle cause ignote dei mancanti, che non possiamo assumere casuali (1.4), e tre nuove in 1.6 (autocorrelazione, correlazione tra gli ingressi, valori anomali validi e non validi), con la colonna *Distinti* nella tabella delle variabili. Ritardo 24 e limiti sono stati allineati. Il copione ha gli stessi contenuti in voce parlata e cinque nuove domande. La compatta riporta le stesse analisi in forma breve, con la figura dell'autocorrelazione e senza la matrice. Figure rinumerate da 1 a 22 nell'estesa e nel copione. Le pagine passano a 49 (estesa), 55 (copione) e 15 (compatta). La soglia di 500 µg/m³ e la definizione di «sostenuto» sono scelte descrittive nostre, da confermare. Le motivazioni sulla multicollinearità e su Ridge sono interpretazioni, e i coefficienti non sono stati esaminati. Nello stesso intervento il copione mostra l'output di `inspect-data` prima di citarne righe, colonne e mancanti: i blocchi usano le stesse funzioni di formattazione del comando (`data_checks.py`), quindi coincidono con il terminale. In seguito, su richiesta dell'utente («altrimenti non sono attendibili»), la parte sui dati del copione (sezioni 2–4) mostra l'output dei comandi prima di ogni numero citato: divisione cronologica, mancanti dello sviluppo con la cella più alta, sequenze di ore mancanti, righe e variabili degli ingressi, conteggi dei target, PM2.5 di sviluppo, cardinalità, mediane per stazione, direzioni del vento, casi dei grafici a densità, correlazioni e valori estremi. Le righe vengono da funzioni condivise con il terminale (`console_output.py`, `data_checks.py`), quindi coincidono. L'output di `inspect-data` ora riporta anche la quota dei mancanti per colonna. Nel copione sono state tolte le tabelle ridondanti. Lo stesso criterio è stato esteso alle parti II e III: il copione mostra prima l'output di `evaluate-persistence`, `build-features`, `audit-preprocessing`, `evaluate-ridge`, `evaluate-boosting`, `evaluate-test` e `diagnose-test` (catturato dalle funzioni `print_*` del terminale, quindi identico), e le tabelle di ricerca e per fascia sono state spostate prima del testo che le commenta. Non ancora verificati con un blocco dedicato: i valori letti solo dai grafici (curve della ricerca, deviazioni standard dei residui per quintile, medie dei residui per fascia) e alcuni numeri di 13.x e 14.x. Indice del copione a tre livelli su una pagina, sottosezioni numerate, corsivo tolto dal testo (resta su simboli e formule). La compatta supera ora il «circa 10 pagine» del vademecum (15 pagine con frontespizio e indice): da valutare con l'utente se accorciarla. [Relazione estesa](../pm25-pechino/reports/report.md) · [Copione](../pm25-pechino/reports/discorso.md) · [Richieste](RICHIESTE.md#richieste-di-modifica)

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
