# Previsione del PM₂.₅ a Pechino

A parità di modello e protocollo, come cambia l'errore nel prevedere il PM₂.₅ a sei ore quando aggiungiamo le misure delle altre stazioni? Sei ore danno tempo per verificare un segnale e preparare una comunicazione in caso di picco.

Il progetto usa il dataset [Beijing Multi-Site Air Quality Data](https://archive.ics.uci.edu/dataset/501/beijing+multi+site+air+quality+data) e si sviluppa per tappe.

## Ricreare l'ambiente

Occorre avere [uv](https://docs.astral.sh/uv/getting-started/installation/) disponibile nel terminale. Esegui dalla cartella del progetto.

```text
uv sync --locked --managed-python
uv run --locked pm25 --version
uv run --locked pm25 --help
```

`.python-version` fissa la versione di Python e `uv.lock` registra le dipendenze del progetto. Ogni macchina crea la propria `.venv` a partire da questi file.

## Riprodurre gli esperimenti e il PDF

Da una copia del progetto sono sufficienti il codice, i file di configurazione, i sorgenti Markdown e `uv`. Il logo dell'Ateneo non è versionato: se manca, il frontespizio riporta il nome dell'università come testo. Il primo comando di analisi recupera da UCI l'archivio dei dati quando manca, quindi verifica l'impronta SHA-256 prima di usarlo. Per generare i PDF servono anche i quattro stili di Times New Roman.

```text
uv sync --locked --managed-python
uv run --locked pm25 inspect-data
uv run --locked pm25 explore-data
uv run --locked pm25 build-targets
uv run --locked pm25 evaluate-persistence
uv run --locked pm25 build-features
uv run --locked pm25 analyze-data
uv run --locked pm25 analyze-components
uv run --locked pm25 audit-preprocessing
uv run --locked pm25 evaluate-ridge
uv run --locked pm25 evaluate-forest
uv run --locked pm25 evaluate-boosting
uv run --locked pm25 evaluate-knn
uv run --locked pm25 evaluate-logistic
uv run --locked pm25 select-alert-levels
uv run --locked pm25 analyze-validation
uv run --locked pm25 analyze-importance
uv run --locked pm25 tune-models
uv run --locked pm25 evaluate-test
uv run --locked pm25 estimate-uncertainty
uv run --locked pm25 diagnose-test
uv run --locked pm25 diagnose-residuals
uv run --locked pm25 diagnose-alerts
uv run --locked pm25 build-report
uv run --locked pm25 build-report --edition extended
uv run --locked python -m pm25.presentation
```

L'ordine è quello dell'analisi ed è lo stesso di `pm25 --help`. Ogni comando legge solo ciò che i precedenti hanno scritto, e le sezioni qui sotto lo seguono.

I comandi salvano tabelle, metriche e previsioni in `outputs/`. I tre comandi finali scrivono `reports/relazione.pdf`, `reports/relazione_estesa.pdf` e `reports/discorso.pdf`. Nel file `config.toml` trovi l'orizzonte, le date dei blocchi, gli iperparametri e i semi della Random Forest e del boosting. Le due relazioni e il copione leggono i risultati di tutti i passaggi precedenti: se ne manca uno, il messaggio di errore indica il comando da rieseguire.

## Prima ispezione dei dati

Dalla cartella del progetto esegui il controllo.

```text
uv run --locked pm25 inspect-data
```

Alla prima esecuzione `data.py` scarica il pacchetto UCI in una cartella temporanea e ne verifica l'impronta SHA-256. Il modulo estrae lo ZIP originale delle stazioni, lo verifica e lo conserva in `data/raw/PRSA2017_Data_20130301-20170228.zip`. Nelle esecuzioni successive verifica e riusa lo ZIP locale.

Lo ZIP salvato contiene i 12 CSV `PRSA_Data_*.csv`, uno per stazione. Il modulo li legge direttamente dall'archivio. I due CSV finanziari e la foto sono inclusi soltanto nel pacchetto temporaneo di UCI, che viene rimosso alla fine del download e della verifica.

Il riepilogo comprende il Data Quality Report delle variabili di sviluppo e i controlli di coerenza. Il comando calcola e salva il riepilogo in `outputs/data_quality.json`. Per studiare il passaggio, affianca l'output del terminale al modulo `data_checks.py`.

1. Leggi la riga di esempio per capire cosa contiene un'osservazione oraria di una stazione.
2. Confronta per stazione le ore attese nel calendario UCI e le ore distinte osservate al suo interno. La tabella separa le coppie duplicate, le ore senza riga e le ore fuori dal periodo. Il JSON conserva anche il numero di righe in eccesso dovute ai duplicati e, quando disponibili, i primi tre esempi di chiavi duplicate e ore assenti per stazione.
3. Leggi i conteggi per colonna di `NA` e campi vuoti. Nel JSON trovi anche la quota dei mancanti sul totale delle righe, usata nelle tabelle della relazione.
4. Verifica gli estremi osservati e i conteggi di sviluppo e test. `evaluation.test_start` in `config.toml` assegna al test le osservazioni dalla mezzanotte della data indicata. Dopo una modifica del confine riesegui `inspect-data` per aggiornare il riepilogo.
5. Leggi i mancanti del PM₂.₅ per stazione e mese nei soli dati di sviluppo. Ogni quota usa come denominatore le righe del gruppo. Il JSON riporta anche il dettaglio per ciascuna coppia stazione-mese.
6. Leggi quante sequenze di PM₂.₅ mancante durano una, poche o molte ore consecutive nei dati di sviluppo. Si contano le ore con almeno una riga e nessuna misura presente. Un'ora senza riga interrompe la sequenza e resta nel controllo del calendario.

Per la prima ispezione dei dati, nella dispensa vedi le pp. 29–31 per l'unità di osservazione, le pp. 32–39 per il rapporto di qualità e le pp. 40–42 per i valori mancanti.

## Esplorare le misure di PM₂.₅

```text
uv run --locked pm25 explore-data
```

`explore-data` salta le osservazioni dal confine del test prima di leggere i valori del PM₂.₅. Nel periodo di sviluppo calcola mediana e 90° percentile delle misure disponibili per mese. Per ciascuna coppia di stazioni calcola la correlazione di Pearson sulle ore comuni con entrambe le misure presenti e ne riporta il conteggio.

## Costruire il target a sei ore

```text
uv run --locked pm25 build-targets
```

Il comando allinea ogni emissione al PM₂.₅ della stessa stazione all'ora futura esatta, usando `forecast.horizon_hours`. Nel CSV compresso di sviluppo scrive stazione, ora di emissione, ora del target, valore e stato del target. Una misura mancante o una riga assente all'ora futura lascia vuoto `target_pm25`. Il codice assegna gli esempi usando l'ora del target e nel test verifica solamente le chiavi stazione-ora. Il JSON riporta i conteggi e un esempio a cavallo del confine.

## Valutare la persistenza

```text
uv run --locked pm25 evaluate-persistence
```

Il comando usa la misura di PM₂.₅ della stessa stazione all'ora di emissione come previsione per sei ore dopo. I blocchi di sviluppo iniziano alle date elencate in `evaluation.validation_starts` e terminano prima del blocco successivo o del test. Si assegnano gli esempi in base all'ora del target. Per ciascun blocco il comando riporta copertura, MAE e RMSE. Le metriche complessive sono calcolate sugli errori dei singoli casi valutabili, mantenendo separato il test finale.

## Preparare le due configurazioni di ingresso

```text
uv run --locked pm25 build-features
```

Il comando mantiene le stesse righe e lo stesso target del file di sviluppo. Le colonne locali sono il calendario ciclico, i ritardi del PM₂.₅ impostati in `forecast.pm25_lags` e la meteorologia locale all'emissione. La seconda configurazione aggiunge il PM₂.₅ delle altre stazioni nello stesso istante. La tabella conserva una colonna `pm25_at_` per ciascuna stazione. Al momento di stimare un modello, le misure delle stazioni diverse da quella da prevedere vengono riassunte nelle prime due componenti principali, `network_pc1` e `network_pc2`.

Il JSON distingue `local_columns` da `network_columns`, che include anche le colonne locali, e conta i mancanti per ogni variabile. Il CSV compresso contiene entrambe le configurazioni e le colonne identificative. `target_pm25` è il valore da prevedere.

## Descrivere i dati di sviluppo

```text
uv run --locked pm25 analyze-data
```

`analyze-data` calcola distribuzioni, sbilanciamento del target (quota di superamenti per mese, ora e stazione, superamenti da sotto soglia, durata degli episodi), superamenti secondo vento e pioggia all’emissione, boxplot, frequenze del vento, quote di PM₂.₅ mancante, correlazioni e conteggi sulle ore comuni. I grafici a densità usano gli stessi esempi completi per i due ingressi confrontati. Calcola inoltre, solo sullo sviluppo, la cardinalità di ogni variabile (valori distinti, mancanti esclusi), l'autocorrelazione del PM₂.₅ per stazione da 0 a 48 ore, la correlazione di Pearson tra le 15 feature numeriche della configurazione con le altre stazioni, componenti comprese, e il controllo dei valori estremi (valori impossibili e picchi sostenuti dall'ora precedente o dalle altre stazioni). Il terminale ne stampa un riepilogo e `development_diagnostics.json` conserva i dati dei grafici di autocorrelazione e di correlazione.

## Riassumere le stazioni con la PCA

```text
uv run --locked pm25 analyze-components
```

Il comando calcola le componenti principali delle serie di PM₂.₅ delle dodici stazioni sulle ore di sviluppo in cui tutte hanno la misura, dopo averle standardizzate. Salva quota di variabilità spiegata e pesi in `outputs/analysis/station_components.json`. La stessa tecnica costruisce gli ingressi di rete: per ogni stazione da prevedere, `fit_inputs` in `components.py` stima la PCA delle altre undici sulle sole righe di addestramento (mediana al posto delle misure mancanti, standardizzazione, due componenti) e la applica ai dati successivi. Nella dispensa, vedi la sezione 3.4.

## Verificare il preprocessing per Ridge

```text
uv run --locked pm25 audit-preprocessing
```

Il controllo usa solo gli esempi con target osservato. In ogni blocco di validazione stima le componenti delle altre stazioni, la mediana, la scala e le categorie sui dati di addestramento i cui target precedono la prima ora di emissione del blocco. Applica poi le stesse trasformazioni alla validazione. Il riepilogo riporta la finestra effettiva di addestramento, i conteggi prima e dopo e la mediana stimata per il PM₂.₅ locale all'emissione e la quota di variabilità delle altre stazioni conservata dalle due componenti.

## Confrontare le due configurazioni con Ridge

```text
uv run --locked pm25 evaluate-ridge
```

Il comando addestra due modelli Ridge per blocco, con il valore di `evaluation.ridge_alpha` fissato prima del confronto. Usa le stesse righe per entrambe le configurazioni e riporta il MAE con le altre stazioni meno il MAE locale. Salva MAE e RMSE di validazione per blocco e sui casi aggregati. Ripete il confronto tra i due modelli e la persistenza sui casi in cui è osservato anche il PM₂.₅ locale all'emissione.

Nella dispensa, studia le pp. 184–186 per Ridge e le pp. 142–144 per MAE e RMSE. Le pp. 133–136 introducono la separazione fra addestramento e validazione.

## Confrontare le due configurazioni con Random Forest

```text
uv run --locked pm25 evaluate-forest
```

Il comando usa le stesse righe, gli stessi blocchi e le stesse metriche di Ridge. Ogni modello è la media di alberi indipendenti, ciascuno addestrato su un campione di righe estratto con ripetizione e con una parte delle variabili a ogni divisione. Il vento ha una colonna binaria per categoria e i mancanti numerici sono gestiti dagli alberi. Numero di alberi, quota di variabili, righe minime per foglia e seme sono in `[evaluation.forest]`.

Nella dispensa, studia le sezioni 5.4 e 5.5 su bagging e foreste casuali.

## Confrontare le due configurazioni con gradient boosting

```text
uv run --locked pm25 evaluate-boosting
```

Il comando usa le stesse righe, gli stessi blocchi e le stesse metriche degli altri due modelli. La variante a istogrammi gestisce i mancanti numerici e la direzione del vento come categoria. Le categorie sono ricavate dall'addestramento di ciascun blocco. Il numero di iterazioni, il tasso di apprendimento, il limite di foglie e il seme sono fissati in `[evaluation.boosting]`. L'arresto anticipato è disattivato per evitare una partizione interna casuale.

Nella dispensa, parti dalle pp. 93–94 per capire come ogni albero corregge i residui. Usa le pp. 142–143 per interpretare insieme MAE e RMSE.

## Confrontare le due configurazioni con k vicini pesati

```text
uv run --locked pm25 evaluate-knn
```

Per ogni caso il modello cerca le righe di addestramento più vicine con la distanza euclidea, dopo la stessa preparazione di Ridge, e ne media i target con peso pari all'inverso della distanza. Il numero di vicini è in `[evaluation.knn]` ed è il migliore in validazione fra quelli che il comando stampa. Il riepilogo è `outputs/knn_validation.json`. Nella dispensa, vedi le sezioni 6.2 e 6.3.

## Stimare la probabilità di superamento

```text
uv run --locked pm25 evaluate-logistic
```

La regressione logistica stima la probabilità che il PM₂.₅ a sei ore raggiunga il 90° percentile dell'addestramento. Il comando riporta AUC, precisione media e, al taglio 0,5, recall, precisione e F1. Il riepilogo è `outputs/analysis/logistic_validation.json`. Nella dispensa, vedi le sezioni 7.4, 8.3 e 8.4.

## Scegliere i livelli di avviso

```text
uv run --locked pm25 select-alert-levels
```

Per la persistenza, i quattro modelli di regressione e la logistica il comando sceglie, sui blocchi di validazione e sugli stessi casi, il livello di previsione (o di probabilità) da cui segnalare un superamento del P90: quello con la F1 più alta. Ripete la scelta per soglie dell'evento da 50 a 350 µg/m³ e salva `outputs/analysis/alert_levels.json`.

### Confrontare addestramento e validazione

I comandi di Ridge, foresta e boosting usano lo stesso modello stimato nel blocco per prevedere le righe di addestramento e quelle di validazione. Il campo `training_mae` salva il MAE sul train per blocco e il suo valore aggregato in `outputs/ridge_validation.json`, `outputs/forest_validation.json` e `outputs/boosting_validation.json`. L'aggregazione pesa il MAE di ciascun blocco per il numero di righe della sua partizione. Una riga di train che ricorre in più finestre contribuisce una volta per ogni modello che la usa. Il MAE di validazione aggrega target di blocchi distinti. Leggi il divario insieme ai risultati per periodo, perché train e validazione contengono ore diverse. Il k-NN pesato non ha questo confronto: ogni riga di addestramento è vicina a se stessa a distanza zero.

## Studiare le impostazioni in validazione

```text
uv run --locked pm25 analyze-validation
uv run --locked pm25 analyze-importance
uv run --locked pm25 tune-models
```

`analyze-validation` varia α di Ridge o il limite di foglie del boosting (la foresta resta con le sue impostazioni) e confronta le previsioni originali con quelle rese non negative. Le prove sono eseguite sui blocchi cronologici di sviluppo, a parità di casi. La correzione a zero è un esperimento di validazione. Le metriche finali si riferiscono alle configurazioni originali.

`analyze-importance` misura a quali ingressi si appoggiano i modelli con le altre stazioni. In ciascun blocco di validazione rimescola i valori di un ingresso, o di una famiglia di ingressi, e ricalcola il MAE senza riaddestrare (importanza per permutazione, cinque rimescolamenti, seme 42). Il comando controlla di riprodurre il MAE salvato in validazione, non usa il test e scrive `outputs/analysis/permutation_importance.json`.

`tune-models` cerca le impostazioni sui soli blocchi di validazione: sette valori di α per Ridge e 63 combinazioni di tasso di apprendimento, foglie e iterazioni per il boosting. Ogni modello è stimato una volta per blocco e le iterazioni si leggono dalle previsioni intermedie. Il comando controlla che la griglia riproduca i risultati salvati per le impostazioni iniziali. Non cambia le impostazioni di `config.toml` e non usa il test.

## Valutare il test finale

```text
uv run --locked pm25 evaluate-test
```

Il comando verifica che le impostazioni coincidano con quelle registrate in validazione, poi costruisce gli ingressi del test con le stesse definizioni usate nello sviluppo. Li allinea alla misura futura esatta, verifica i conteggi del prospetto dei target e distingue una misura mancante da una riga assente.

Ogni configurazione è riaddestrata una volta sui target noti prima della prima emissione del test. I parametri stimati restano fissi durante il test. Il comando produce previsioni per tutti i candidati, calcola le metriche sui target osservati e confronta i modelli con la persistenza sui casi comuni.

## Misurare l'incertezza e diagnosticare il test

```text
uv run --locked pm25 estimate-uncertainty
uv run --locked pm25 diagnose-test
uv run --locked pm25 diagnose-residuals
uv run --locked pm25 diagnose-alerts
```

`estimate-uncertainty` ricostruisce gli errori appaiati del test, controlla che coincidano con quelli salvati e ricampiona blocchi di giorni consecutivi a modelli fermi. Numero di repliche, durata dei blocchi e seme sono in `[evaluation.bootstrap]`. Il riepilogo è `outputs/holdout_uncertainty.json`.

`diagnose-test` riproduce le otto previsioni di regressione con le configurazioni del test già fissate. Salva previsioni e target per tutti i candidati, con i valori mancanti preservati. La diagnostica raggruppa gli errori per stazione, mese e fascia di PM₂.₅ e conta le previsioni negative. I confini delle fasce sono P90 e P99 stimati sui target di addestramento. La persistenza si confronta con gli altri metodi sui casi comuni. Per i target osservati e mancanti riassume anche la mediana del PM₂.₅ delle altre stazioni alla stessa ora del target, e stampa il confronto. Stampa anche, per stazione e per fascia, la variazione di MAE e il residuo medio.

`diagnose-residuals` legge le previsioni salvate dal test e riassume i residui (previsto meno osservato): momenti, quantili, dispersione per quinto di previsione, densità rispetto alla previsione e autocorrelazione per stazione fino a 48 ore. Va eseguito dopo `diagnose-test`.

`diagnose-alerts` applica alle previsioni del test già salvate i livelli scelti da `select-alert-levels`. Sui casi coperti da tutti i metodi, persistenza compresa, conta segnalazioni corrette, superamenti mancati e falsi allarmi e ne ricava recall e precisione, con AUC e precisione media. Distingue i superamenti con misura all'emissione già alla soglia o superiore da quelli con misura iniziale sotto soglia. Ripete i conteggi per le soglie dell'evento da 50 a 350 µg/m³ con i rispettivi livelli, traccia precisione e recall al P90 per ogni livello possibile e stima al P90 intervalli per le differenze appaiate con un bootstrap a blocchi di giorni. Il risultato è `outputs/analysis/alert_diagnosis.json`. L'analisi è retrospettiva: un impiego operativo richiederebbe costi dei due tipi di errore, tempi effettivi di disponibilità delle misure e una verifica su dati futuri.

`diagnose-test`, `diagnose-residuals` e `diagnose-alerts` scrivono in `outputs/analysis/`, insieme a `tune-models`, `analyze-data`, `analyze-components`, `evaluate-logistic`, `analyze-validation` e `analyze-importance`. Il generatore dei PDF salva le figure in `outputs/analysis/figures/`.

## Generare le due versioni della relazione

```text
uv run --locked pm25 build-report
uv run --locked pm25 build-report --edition extended
```

L'edizione compatta usa `reports/report_compact.md` e le fonti condivise. L'estesa usa `reports/report.md` e integra nelle sezioni su dati, validazione e test sia le analisi di dettaglio sia gli estratti Python presi dai moduli del progetto. Entrambe leggono gli stessi risultati. Per cambiare il testo o l'impaginazione puoi riusare gli output salvati. Per una modifica al confine del test riparti dall'ispezione dei dati. Per modifiche all'orizzonte o alle variabili riparti dalla costruzione dei target o degli ingressi, poi rigenera i risultati e le analisi che ne dipendono. L'indice e i segnalibri seguono i titoli del testo.

I dati del frontespizio, compresi i nomi degli autori, si modificano in `[report.cover]` in `config.toml`. Per inserire il logo, salvalo nel percorso indicato da `logo`; quello usato dal gruppo viene dal [Manuale di gestione documentale dell'Ateneo](https://www.old.unina.it/documents/11958/103716466/MDG_Unina_2026_07_06.pdf#page=3).

Il generatore incorpora Times New Roman dal sistema. Se i quattro stili (regolare, grassetto, corsivo e grassetto corsivo) si trovano in una cartella diversa da quelle standard, indica il percorso in `font_dir` sotto `[report]`. Il PDF risultante si può leggere anche su un computer privo del font.

Tutti i grafici usano il tema comune di `plot_style.py`. Nei confronti, il blu con simbolo circolare identifica Ridge, il verde con simbolo quadrato la Random Forest, il terracotta con simbolo a rombo il boosting e il viola con simbolo a triangolo il k-NN. Quando i due ingressi compaiono nello stesso pannello, la linea tratteggiata indica la configurazione locale e la linea continua quella con le altre stazioni.

## Preparare la discussione orale

Il [copione](reports/discorso.md) contiene il discorso completo per tre voci, il commento ai grafici e le risposte da provare prima dell'orale. Il PDF inserisce le tabelle e i casi reali a partire dagli output del progetto e legge le figure salvate dalla generazione delle relazioni. Gli esempi consentono di seguire una riga dall'archivio al file degli ingressi e di ricavare gli errori da una previsione salvata. Se modifichi gli esperimenti, rivedi anche i numeri riportati nella prosa.

```powershell
uv run --locked python -m pm25.presentation
```

Il comando genera `reports/discorso.pdf`.

## Come è organizzato il progetto

| Percorso | Funzione |
| --- | --- |
| `config.toml` | Percorsi e scelte del protocollo, compresi orizzonte, inizio del test e metrica principale. I percorsi sono relativi al file di configurazione. |
| `src/pm25/__main__.py` | Collega i moduli ai comandi, registrati ed eseguiti nell'ordine dell'analisi. |
| `src/pm25/config.py` | Legge e controlla `config.toml`. |
| `src/pm25/console_output.py` | Righe stampate a terminale, riusate identiche nelle relazioni e nel copione. |
| `src/pm25/data.py` | Download, verifica dell'archivio e lettura delle righe originali. |
| `src/pm25/data_checks.py` | Calcola i controlli di qualità e gestisce il relativo riepilogo JSON. |
| `src/pm25/quality_report.py` | Data Quality Report dello sviluppo e controlli di coerenza tra colonne, stazioni e ore consecutive. |
| `outputs/data_quality.json` | Riepilogo generato da `inspect-data` e usato per la relazione. |
| `src/pm25/exploration.py` | Statistiche mensili e correlazioni tra stazioni nel periodo di sviluppo. |
| `outputs/pm25_exploration.json` | Risultati dell'esplorazione, con il numero di ore condivise per coppia. |
| `src/pm25/targets.py` | Allinea la misura futura e assegna gli esempi in base all'ora del target. |
| `outputs/development_targets.csv.gz` | Esempi di sviluppo con il valore e lo stato del target. |
| `outputs/development_targets.json` | Riepilogo dell'allineamento e del confine temporale. |
| `src/pm25/baselines.py` | Valuta la previsione di persistenza sui blocchi di sviluppo. |
| `outputs/persistence_baseline.json` | Conteggi, copertura e metriche per blocco e complessive. |
| `src/pm25/features.py` | Costruisce i due insiemi di colonne sulle stesse righe di sviluppo. |
| `outputs/development_features.csv.gz` | Righe comuni con target e colonne delle due configurazioni. |
| `outputs/development_features.json` | Elenchi delle variabili e riepilogo dei mancanti. |
| `src/pm25/analysis.py` | Profilo dei dati di sviluppo e diagnostica degli errori del test. |
| `src/pm25/preprocessing.py` | Suddivisione cronologica e trasformazioni per Ridge, con verifica per blocco. |
| `outputs/preprocessing_audit.json` | Date e conteggi di addestramento e validazione, con dati prima e dopo le trasformazioni. |
| `src/pm25/ridge.py` | Addestra Ridge e confronta le previsioni delle due configurazioni. |
| `outputs/ridge_validation.json` | Metriche di validazione per blocco e complessive, con il confronto con la persistenza sui casi comuni. |
| `src/pm25/forest.py` | Addestra la Random Forest per le due configurazioni. |
| `outputs/forest_validation.json` | Parametri della foresta e metriche di validazione per blocco e complessive. |
| `src/pm25/boosting.py` | Addestra gradient boosting a istogrammi per le due configurazioni. |
| `src/pm25/knn.py` | k vicini pesati per le due configurazioni e confronto sul numero di vicini. |
| `outputs/knn_validation.json` | Metriche di validazione del k-NN e MAE per numero di vicini. |
| `src/pm25/alert_levels.py` | Sceglie in validazione il livello di avviso di ogni metodo. |
| `src/pm25/logistic.py` | Regressione logistica per la probabilità di superamento del P90 in validazione. |
| `src/pm25/components.py` | PCA delle stazioni: analisi sullo sviluppo e componenti date in ingresso ai modelli. |
| `src/pm25/validation.py` | Applica l'identico confronto cronologico ai modelli e calcola le metriche sugli stessi esempi. |
| `outputs/boosting_validation.json` | Parametri del boosting e metriche di validazione per blocco e complessive. |
| `src/pm25/sensitivity.py` | Sensibilità alle impostazioni e previsioni non negative in validazione. |
| `src/pm25/alerts.py` | Allerte sopra il 90° percentile dell'addestramento: segnalazioni corrette, eventi mancati e falsi allarmi dei previsori del test. |
| `src/pm25/importance.py` | Importanza per permutazione degli ingressi sui blocchi di validazione. |
| `src/pm25/tuning.py` | Ricerca di α e degli iperparametri del boosting sui blocchi di validazione. |
| `src/pm25/holdout.py` | Costruisce gli ingressi del test finale, riaddestra i modelli e li valuta. |
| `outputs/holdout_evaluation.json` | Finestra di addestramento, copertura e metriche del test finale. |
| `src/pm25/uncertainty.py` | Intervalli per la differenza di MAE, ricampionando blocchi di giorni. |
| `outputs/holdout_uncertainty.json` | Intervalli per ogni durata di blocco provata. |
| `src/pm25/residuals.py` | Diagnostica dei residui del test: quantili, dispersione e densità. |
| `outputs/analysis/` | Diagnostiche, previsioni individuali, sensibilità e ricerca in validazione, residui e figure. |
| `src/pm25/results.py` | Legge i riepiloghi salvati e li controlla rispetto alla configurazione, per relazioni e copione. |
| `src/pm25/report_evidence.py`, `report_details.py` e `report_code.py` | Tabelle, blocchi di output ed estratti di codice inseriti nei PDF. |
| `src/pm25/analysis_figures.py`, `overview_figures.py` e `plot_style.py` | Generano le figure con una palette e uno stile comuni. |
| `src/pm25/report.py` e `report_layout.py` | Preparano il contenuto della relazione e gestiscono separatamente impaginazione, indice e pubblicazione. |
| `src/pm25/presentation.py` | Compone il copione per la discussione orale. |
| `reports/` | Sorgenti Markdown, due relazioni PDF e copione per la discussione orale. |
