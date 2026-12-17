# Previsione del PM₂.₅ a Pechino

## Domanda e dati

Per una stazione e un'ora di emissione (t), il target è la concentrazione di PM₂.₅ della stessa stazione all'ora esatta (t+6), in µg/m³. Il progetto misura quanto cambia l'errore aggiungendo le osservazioni contemporanee delle altre stazioni, a parità di modello e casi. La motivazione documentata delle sei ore è lasciare tempo per controllare un segnale e preparare una comunicazione. [README](../pm25-pechino/README.md) · [Relazione estesa, § 1](../pm25-pechino/reports/report.md#1-la-domanda-dello-studio)

L'archivio UCI contiene 12 CSV orari, uno per stazione, dal 1° marzo 2013 al 28 febbraio 2017. L'archivio locale contiene 420 768 righe di dati con 18 campi. UCI attribuisce il dataset a Song Chen e lo distribuisce in CC BY 4.0. Il caricatore verifica SHA-256 e legge i CSV direttamente dallo ZIP. [Dataset UCI](https://doi.org/10.24432/C5RK5G) · [Acquisizione](../pm25-pechino/src/pm25/data.py) · [Controlli salvati](../pm25-pechino/outputs/data_quality.json)

| Variabili | Uso attuale |
| --- | --- |
| `station`, `year`, `month`, `day`, `hour` | Identificano stazione e ora locale. Ora del giorno e mese entrano come seno e coseno. |
| `PM2.5` | Target futuro. La configurazione locale usa PM₂.₅ a (t), (t-1), (t-6), (t-24). |
| `TEMP`, `PRES`, `DEWP`, `RAIN`, `wd`, `WSPM` | Meteo locale all'emissione. `wd` è la direzione del vento, trattata come categoria. |
| PM₂.₅ contemporaneo nelle altre stazioni | La configurazione di rete aggiunge mediana, intervallo interquartile e conteggio disponibile, escludendo la stazione da prevedere. Con meno di due misure l'IQR resta mancante. |
| `No`, `PM10`, `SO2`, `NO2`, `CO`, `O3` | Campi del dataset esclusi dagli ingressi attuali. |

## Pipeline e scelte documentate

| Passo | Cosa avviene | Evidenza |
| --- | --- | --- |
| Dati ed esplorazione | Controlli su calendario, duplicati e valori mancanti. Distribuzioni, quantili e correlazioni tra stazioni nel periodo di sviluppo. | [Controlli](../pm25-pechino/src/pm25/data_checks.py) · [Esplorazione](../pm25-pechino/src/pm25/exploration.py) |
| Target e ingressi | Associazione esatta stazione-ora. Le misure future assenti restano mancanti e sono escluse dal calcolo dell'errore. Gli ingressi usano misure disponibili fino a (t) e calendario. | [Target](../pm25-pechino/src/pm25/targets.py) · [Ingressi](../pm25-pechino/src/pm25/features.py) · [Colonne salvate](../pm25-pechino/outputs/development_features.json) |
| Persistenza | Usa PM₂.₅ locale a (t) come previsione per (t+6). Il confronto con gli altri metodi usa i casi con target e misura all'emissione osservati. | [Codice](../pm25-pechino/src/pm25/baselines.py) · [Risultati](../pm25-pechino/outputs/persistence_baseline.json) |
| Ridge | Mediana e standardizzazione per le numeriche, categoria esplicita per il vento mancante e one-hot con categorie sconosciute ignorate. I trasformatori sono stimati solo sul train. Ridge usa α = 1, fissato per entrambe le configurazioni. La penalità L2 limita coefficienti grandi in presenza di ingressi con segnale in comune. | [Preprocessing](../pm25-pechino/src/pm25/preprocessing.py) · [Ridge](../pm25-pechino/src/pm25/ridge.py) · [Audit](../pm25-pechino/outputs/preprocessing_audit.json) · [Relazione, § 9.3](../pm25-pechino/reports/report.md#93-regressione-ridge) |
| Random Forest | Media di 100 alberi indipendenti, un terzo delle variabili a ogni divisione, almeno 20 righe per foglia, seme 42. Vento one-hot, mancanti numerici gestiti dagli alberi. Impostazioni fissate prima di vederne i risultati, senza ricerca. | [Foresta](../pm25-pechino/src/pm25/forest.py) · [Relazione, § 9.4](../pm25-pechino/reports/report.md#94-random-forest) |
| Gradient boosting a istogrammi | Modella non linearità con perdita quadratica, mancanti numerici nativi e categorie del vento apprese sul train. Usa 100 iterazioni, tasso 0,1, al massimo 31 foglie e seme 42. L'arresto anticipato è disattivato per evitare una partizione interna casuale. | [Boosting](../pm25-pechino/src/pm25/boosting.py) · [Relazione, § 9.5](../pm25-pechino/reports/report.md#95-gradient-boosting-a-istogrammi) |
| Validazione cronologica | Quattro blocchi di circa due mesi con inizi il 1° gennaio, 1° marzo, 1° maggio e 1° luglio 2016. I blocchi sono assegnati dall'ora del target. Per ciascun blocco si addestra sui target osservati prima della prima emissione del blocco. L'ordine cronologico riproduce la disponibilità operativa delle informazioni. | [Blocchi](../pm25-pechino/src/pm25/preprocessing.py) · [Confronti](../pm25-pechino/src/pm25/validation.py) · [Relazione, § 8](../pm25-pechino/reports/report.md#8-la-validazione-cronologica) |
| Test finale | Target dal 1° settembre 2016. Il codice controlla la coerenza con le impostazioni di validazione. Riaddestra ciascuna configurazione una volta usando i target noti prima della prima emissione del test. Report del test con modelli fissi e ingressi aggiornati alle rispettive ore di emissione. | [Holdout](../pm25-pechino/src/pm25/holdout.py) · [Configurazione locale](../pm25-pechino/config.toml) · [JSON test](../pm25-pechino/outputs/holdout_evaluation.json) |
| Analisi e relazione | Analisi di sensibilità in validazione per contributo degli ingressi, iperparametri e vincolo di non negatività, e importanza per permutazione degli ingressi. Diagnostica del test per stazione, mese e fascia. Due relazioni e grafici derivano dai risultati registrati. | [Sensibilità](../pm25-pechino/src/pm25/sensitivity.py) · [Diagnostica](../pm25-pechino/src/pm25/analysis.py) · [Figure](../pm25-pechino/outputs/analysis/figures/) · [Generatore](../pm25-pechino/src/pm25/report.py) |

L'entry point della CLI è [`__main__.py`](../pm25-pechino/src/pm25/__main__.py). Per riprodurre le tappe usa i [comandi del progetto](../pm25-pechino/README.md#riprodurre-gli-esperimenti-e-il-pdf). La configurazione e gli asset di frontespizio restano locali nel perimetro iniziale di Git.

## Risultati registrati

Il MAE è la media degli errori assoluti ed è la metrica primaria. L'RMSE è la radice della media degli errori quadratici e dà più peso agli scarti grandi. Entrambi sono in µg/m³. Δ MAE indica rete meno locale, calcolato prima dell'arrotondamento. La validazione aggrega 68 816 casi con target osservato. Nel test, 51 063 dei 52 128 candidati hanno un target osservato e 50 435 sono confrontabili anche con la persistenza.

| Fase e modello | MAE locale | MAE rete | Δ MAE | RMSE locale | RMSE rete |
| --- | ---: | ---: | ---: | ---: | ---: |
| Validazione Ridge | 27,11 | 26,06 | −1,06 | 44,52 | 43,54 |
| Validazione Random Forest | 25,16 | 24,36 | −0,80 | 42,33 | 42,23 |
| Validazione boosting | 24,55 | 23,82 | −0,73 | 41,47 | 41,59 |
| Test Ridge | 37,49 | 35,98 | −1,51 | 59,89 | 58,37 |
| Test Random Forest | 34,89 | 33,71 | −1,18 | 59,09 | 57,27 |
| Test boosting | 34,65 | 33,60 | −1,04 | 58,89 | 57,42 |

Sugli stessi modelli stimati per i quattro blocchi, il MAE aggregato di addestramento è **32,13 e 30,89** per Ridge locale e di rete e **26,99 e 25,81** per boosting locale e di rete; per la foresta è **22,80 e 20,70**, più basso del suo MAE di validazione. Il campo `training_mae` conserva i valori aggregati e quelli di ciascun blocco. Il train pesa ogni uso di riga nelle finestre sovrapposte. La validazione usa target di periodi distinti. Il boosting ha MAE di validazione superiore al proprio MAE di train nei primi due blocchi e inferiore negli ultimi due. [Ridge](../pm25-pechino/outputs/ridge_validation.json) · [Boosting](../pm25-pechino/outputs/boosting_validation.json)

Sui casi comuni il MAE della persistenza è 26,60 in validazione e 38,29 nel test. Il boosting con rete ottiene rispettivamente 23,70 e 33,49 sugli stessi casi, la foresta con rete 24,28 e 33,60. Nel confronto per stazione, Dingling mostra un aumento di MAE per Ridge con le misure di rete. Il grafico temporale mostra un Δ MAE negativo in ogni blocco di validazione e mese di test per tutti e tre i modelli, con entità variabile. [Validazione Ridge](../pm25-pechino/outputs/ridge_validation.json) · [Validazione boosting](../pm25-pechino/outputs/boosting_validation.json) · [Test](../pm25-pechino/outputs/holdout_evaluation.json) · [Diagnostica per stazione](../pm25-pechino/outputs/analysis/holdout_diagnostics.json) · [Grafico per periodo](../pm25-pechino/outputs/analysis/figures/period_variability.png)

Con 10 000 repliche di bootstrap appaiato a blocchi di 7 giorni, gli intervalli al 95% del Δ MAE nel test sono [−1,83, −1,12] per Ridge, [−1,65, −0,69] per la Random Forest e [−1,56, −0,56] per boosting. Sono disponibili sensibilità a 3 e 14 giorni. Gli intervalli descrivono la variabilità temporale con i modelli già addestrati. [Codice](../pm25-pechino/src/pm25/uncertainty.py) · [Risultati](../pm25-pechino/outputs/holdout_uncertainty.json)

Importanza per permutazione sui blocchi di validazione, modelli con le altre stazioni: rimescolando insieme mediana, IQR e conteggio delle altre stazioni il MAE sale di 9,98 (Ridge), 10,10 (foresta) e 9,29 (boosting) µg/m³; rimescolando i ritardi locali di 7,85, 9,84 e 7,73; il meteo di 4,05, 2,30 e 4,86; il calendario di 1,33, 1,49 e 1,38. Il modello non viene riaddestrato, quindi questi aumenti non sono confrontabili con il guadagno dell'ablazione. Descrivono l'uso degli ingressi, non effetti causali. [Codice](../pm25-pechino/src/pm25/importance.py) · [Risultati](../pm25-pechino/outputs/analysis/permutation_importance.json)

## Limiti e domande da discutere

- I risultati descrivono le 12 stazioni osservate e il periodo di test. Le metriche dipendono dalla disponibilità del target. Il PM₂.₅ futuro manca nel 2,04% dei candidati del test. La validazione su una nuova stazione richiederebbe un disegno distinto. [Relazione, § 12](../pm25-pechino/reports/report.md#12-discussione-e-conclusioni)
- La relazione documenta l'assunzione che le misure contemporanee siano disponibili all'emissione. I ritardi reali e le prestazioni sopra soglia restano da verificare. Il confronto misura il valore predittivo degli ingressi e il disegno lascia aperta l'identificazione di effetti causali. [Relazione, § 12](../pm25-pechino/reports/report.md#12-discussione-e-conclusioni)
- I parametri iniziali sono fissati. Per la Random Forest non sono state fatte ricerca né sensibilità. Una ricerca su sviluppo (α, tasso di apprendimento, foglie, iterazioni) non li cambia: la migliore combinazione guadagna 0,09 µg/m³ di MAE di validazione. L'origine dei singoli valori e l'ottimalità dell'orizzonte o dei lag restano domande da verificare con altre evidenze. [Impostazioni](../pm25-pechino/config.toml) · [Sensibilità](../pm25-pechino/outputs/analysis/validation_sensitivity.json)
- I tre modelli differiscono anche nel trattamento dei mancanti. Attribuire il divario a un solo meccanismo richiederebbe un confronto controllato. L'aumento di RMSE del boosting in validazione, pur con MAE inferiore, è un caso concreto per studiare la diversa sensibilità delle metriche. [Relazione, § 12](../pm25-pechino/reports/report.md#12-discussione-e-conclusioni)

Per collegare la teoria al codice parti dalle sezioni 2.4–2.6 (tabella e qualità), 3.2–3.3 (correlazione e scala), 5.3–5.5 (regressione ad alberi e boosting), 7.1 e 10.3 (regressione e Ridge), 8.2 e 8.5 (partizioni ed errore) e 11.4–11.5 (residui e guadagno). [Mappa della dispensa](MAPPA_DISPENSA.md)
