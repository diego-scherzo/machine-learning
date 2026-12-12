# Mappa della dispensa

Riferimento locale verificato il 12 dicembre 2026. [Machine Learning. Dai dati ai modelli predittivi](../lecture-notes/output/pdf/Machine_Learning.pdf) contiene 301 pagine, 15 capitoli e 76 sezioni. La colonna «Pagina» dà la prima pagina della sezione nell'edizione corrente. Per orientarti dopo una ricomposizione usa il numero e il titolo della sezione.

File e fonti indicati sono percorsi del workspace. Per modificare un passaggio, apri il `capitolo.tex` per i raccordi e le unità `slide/NN.tex` indicate per le spiegazioni. `lezione.json` associa le unità a pagine delle slide o gruppi di celle del notebook. `associazioni.json`, dove presente, collega le unità ai blocchi della trascrizione. Nei file delle unità, la trattazione usata nel volume segue `\end{traduzione}`. I titoli delle sezioni sintetizzano gli argomenti.

I sorgenti e i materiali didattici della dispensa restano locali nel perimetro Git iniziale. I riferimenti di questa mappa identificano i passaggi da consultare o condividere dopo verifica.

## 1 Introduzione al Machine Learning

Pagina 3. [Capitolo](../lecture-notes/lezioni/ML_L1/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L1/slide/) · [Manifest](../lecture-notes/lezioni/ML_L1/lezione.json).

Fonte del corso nelle slide [`ML_L1.pdf`](../lecture-notes/slides/ML_L1.pdf).

Segnali, sequenze e previsione a orizzonte fisso. [Progetto PM₂.₅](../pm25-pechino/src/pm25/targets.py)

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 1.1 Che cos'è il Machine Learning | 3 | Solo raccordo |
| 1.2 Perché imparare dagli esempi | 4 | Solo raccordo |
| 1.3 Segnali, sequenze e previsioni | 4 | 06–08 |
| 1.4 Rappresentare segnali, spettri e immagini | 10 | 09–11 |
| 1.5 Dai documenti alle relazioni | 16 | 12–13 |

## 2 Apprendimento supervisionato e qualità dei dati

Pagina 20. [Capitolo](../lecture-notes/lezioni/ML_L2/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L2/slide/) · [Manifest](../lecture-notes/lezioni/ML_L2/lezione.json).

Fonte del corso nelle slide [`ML_L2.pdf`](../lecture-notes/slides/ML_L2.pdf). [Trascrizione](../lecture-notes/trascrizioni/lezione%202.pdf) · [Associazioni](../lecture-notes/lezioni/ML_L2/associazioni.json).

Definizione di riga stazione-ora, controlli qualità e mancanti. [Progetto PM₂.₅](../pm25-pechino/src/pm25/data_checks.py)

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 2.1 Dalle osservazioni alle decisioni | 20 | 03–04 |
| 2.2 Apprendere una regola dai dati | 21 | 05–08 |
| 2.3 Generalizzazione e complessità | 24 | 10–16 |
| 2.4 Costruire la tabella di analisi | 29 | 18–21 |
| 2.5 Leggere il rapporto di qualità | 32 | 23–33 |
| 2.6 Valori mancanti, anomali e non validi | 40 | 34–36 |

## 3 Relazioni tra variabili e preparazione dei dati

Pagina 43. [Capitolo](../lecture-notes/lezioni/ML_L3/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L3/slide/) · [Manifest](../lecture-notes/lezioni/ML_L3/lezione.json).

Fonte del corso nelle slide [`ML_L3.pdf`](../lecture-notes/slides/ML_L3.pdf). [Trascrizione](../lecture-notes/trascrizioni/Lezione%203.pdf) · [Associazioni](../lecture-notes/lezioni/ML_L3/associazioni.json).

Correlazione e riscalamento. PCA non impiegata nel progetto. [Progetto PM₂.₅](../pm25-pechino/src/pm25/exploration.py)

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 3.1 Riconoscere le relazioni con i grafici | 43 | 03–07 |
| 3.2 Dalla covarianza alla correlazione | 47 | 08–11 |
| 3.3 Cambiare scala, intervalli e campione | 50 | 13–18 |
| 3.4 Componenti principali e riduzione lineare | 53 | 20–24 |
| 3.5 Kernel PCA e strutture curve | 57 | 25–26 |

## 4 Mappe dei dati e criteri di informazione

Pagina 60. [Capitolo](../lecture-notes/lezioni/ML_L4/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L4/slide/) · [Manifest](../lecture-notes/lezioni/ML_L4/lezione.json).

Fonte del corso nelle slide [`ML_L4.pdf`](../lecture-notes/slides/ML_L4.pdf). [Trascrizione rielaborata](../lecture-notes/trascrizioni/Lezione_4_rielaborazione_conservativa.docx) · [Associazioni](../lecture-notes/lezioni/ML_L4/associazioni.json).

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 4.1 Mappe che conservano i vicinati | 60 | 03–09 |
| 4.2 Rappresentare distanze e percorsi | 67 | 10–12 |
| 4.3 Classificare con una sequenza di domande | 69 | 14–17 |
| 4.4 Entropia e guadagno di informazione | 72 | 18–20 |

## 5 Alberi decisionali e metodi d’insieme

Pagina 75. [Capitolo](../lecture-notes/lezioni/ML_L5/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L5/slide/) · [Manifest](../lecture-notes/lezioni/ML_L5/lezione.json).

Fonte del corso nelle slide [`ML_L5.pdf`](../lecture-notes/slides/ML_L5.pdf). [Trascrizione rielaborata](../lecture-notes/trascrizioni/Lezione_5_rielaborazione_conservativa.docx) · [Associazioni](../lecture-notes/lezioni/ML_L5/associazioni.json).

Alberi di regressione e correzione dei residui nel boosting. [Progetto PM₂.₅](../pm25-pechino/src/pm25/boosting.py)

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 5.1 Costruire un albero con ID3 | 75 | 03–07 |
| 5.2 Scegliere il criterio di divisione | 80 | 08–11 |
| 5.3 Soglie numeriche e alberi di regressione | 83 | 13–17 |
| 5.4 Controllare la crescita e potare l'albero | 87 | 19–23 |
| 5.5 Bagging, foreste casuali e boosting | 90 | 25–31 |

## 6 Apprendimento basato sulla similarità

Pagina 97. [Capitolo](../lecture-notes/lezioni/ML_L6/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L6/slide/) · [Manifest](../lecture-notes/lezioni/ML_L6/lezione.json).

Fonte del corso nelle slide [`ML_L6.pdf`](../lecture-notes/slides/ML_L6.pdf). [Trascrizione rielaborata](../lecture-notes/trascrizioni/Lezione_6_rielaborazione_conservativa.docx) · [Associazioni](../lecture-notes/lezioni/ML_L6/associazioni.json).

Caratteristiche e scala. il progetto usa Ridge e boosting. [Progetto PM₂.₅](../pm25-pechino/src/pm25/preprocessing.py)

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 6.1 Rappresentare i casi e scegliere una distanza | 97 | 03–07 |
| 6.2 Dal vicino più prossimo al voto di più vicini | 100 | 09–13 |
| 6.3 Pesare i vicini e trattare misure diverse | 104 | 14–17 |
| 6.4 Trovare i vicini con un albero k-d | 109 | 19–21 |
| 6.5 Similarità per dati binari e vettori | 111 | 23–25 |
| 6.6 Dimensionalità e selezione delle caratteristiche | 114 | 27–30 |

## 7 Apprendimento basato sulla minimizzazione dell’errore

Pagina 117. [Capitolo](../lecture-notes/lezioni/ML_L7/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L7/slide/) · [Manifest](../lecture-notes/lezioni/ML_L7/lezione.json).

Fonte del corso nelle slide [`ML_L7.pdf`](../lecture-notes/slides/ML_L7.pdf). [Trascrizione rielaborata](../lecture-notes/trascrizioni/Lezione_7_rielaborazione_conservativa.docx) · [Associazioni](../lecture-notes/lezioni/ML_L7/associazioni.json).

Errore quadratico e base lineare per comprendere Ridge. [Progetto PM₂.₅](../pm25-pechino/src/pm25/ridge.py)

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 7.1 Regressione lineare ed errore quadratico | 117 | 03–06 |
| 7.2 Discesa del gradiente e passo di aggiornamento | 120 | 08–12 |
| 7.3 Funzioni di base e relazioni non lineari | 124 | 14–15 |
| 7.4 Regressione logistica e probabilità di classe | 125 | 16–19 |
| 7.5 Support Vector Machine e margine | 128 | 21–24 |

## 8 Valutazione dei modelli predittivi

Pagina 132. [Capitolo](../lecture-notes/lezioni/ML_L8/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L8/slide/) · [Manifest](../lecture-notes/lezioni/ML_L8/lezione.json).

Fonte del corso nelle slide [`ML_L8.pdf`](../lecture-notes/slides/ML_L8.pdf).

Validazione cronologica e MAE/RMSE. [Progetto PM₂.₅](../pm25-pechino/src/pm25/validation.py)

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 8.1 Che cosa vogliamo misurare | 132 | 03–04 |
| 8.2 Addestramento, validazione e test | 133 | 06–10 |
| 8.3 Matrice di confusione e metriche di classificazione | 137 | 12–15 |
| 8.4 Soglie, curva ROC e area sottesa | 140 | 17–19 |
| 8.5 Misurare l'errore di regressione | 142 | 21–23 |

## 9 Classificare i fiori Iris

Pagina 145. [Capitolo](../lecture-notes/lezioni/ML_L9_L10/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L9_L10/slide/) · [Manifest](../lecture-notes/lezioni/ML_L9_L10/lezione.json).

Fonte del corso nel notebook [`ML_L9_L10.ipynb`](../lecture-notes/slides/ML_L9_L10.ipynb).

Distribuzioni e relazioni tra variabili nell'esplorazione. [Progetto PM₂.₅](../pm25-pechino/src/pm25/analysis.py)

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 9.1 Dalle misure alla tabella dei fiori | 145 | 01–02 |
| 9.2 Esplorare le distribuzioni e i gruppi | 149 | 03–06 |
| 9.3 Proiettare le misure e leggere le mappe | 159 | 07–08 |
| 9.4 Addestrare un albero e confrontare le rappresentazioni | 163 | 09 |

## 10 Prevedere il valore delle abitazioni

Pagina 169. [Capitolo](../lecture-notes/lezioni/ML_L11/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L11/slide/) · [Manifest](../lecture-notes/lezioni/ML_L11/lezione.json).

Fonte del corso nel notebook [`ML_L11_Esercitazione.ipynb`](../lecture-notes/slides/ML_L11_Esercitazione.ipynb).

Regressione, Ridge e confronto con boosting. [Progetto PM₂.₅](../pm25-pechino/src/pm25/ridge.py)

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 10.1 Definire la previsione e controllare le misure | 169 | 01–05 |
| 10.2 Confrontare foreste, boosting e SVR | 175 | 06–10 |
| 10.3 Regolarizzare i coefficienti e introdurre interazioni | 184 | 11–13 |
| 10.4 Leggere il confronto sul test | 191 | 14 |

## 11 Validare e ottimizzare i modelli

Pagina 194. [Capitolo](../lecture-notes/lezioni/ML_L12/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L12/slide/) · [Manifest](../lecture-notes/lezioni/ML_L12/lezione.json).

Fonte del corso nel notebook [`ML_L12_Esercitazione.ipynb`](../lecture-notes/slides/ML_L12_Esercitazione.ipynb).

Scelta del protocollo, residui e guadagno sul test. la validazione del progetto rispetta l'ordine temporale. [Progetto PM₂.₅](../pm25-pechino/src/pm25/analysis.py)

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 11.1 Organizzare una verifica indipendente | 194 | 01–03 |
| 11.2 Validazione incrociata e variabilità delle stime | 197 | 04–05 |
| 11.3 Ricerca a griglia e ricerca casuale | 201 | 06–10 |
| 11.4 Diagnostica dei residui | 212 | 11–16 |
| 11.5 Misurare il guadagno sul test | 219 | 17–18 |

## 12 Reti neurali profonde e retropropagazione

Pagina 224. [Capitolo](../lecture-notes/lezioni/ML_L13/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L13/slide/) · [Manifest](../lecture-notes/lezioni/ML_L13/lezione.json).

Fonte del corso nelle slide [`ML_L13.pdf`](../lecture-notes/slides/ML_L13.pdf). [Trascrizione rielaborata](../lecture-notes/trascrizioni/Lezione_13_rielaborazione_conservativa.docx) · [Associazioni](../lecture-notes/lezioni/ML_L13/associazioni.json).

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 12.1 Dal neurone al modello a strati | 224 | 03–07 |
| 12.2 Perdita, gradiente e lotti di addestramento | 228 | 09–11 |
| 12.3 Passaggio in avanti e retropropagazione | 231 | 12–15 |
| 12.4 Difficoltà e limiti dell'addestramento | 235 | 16–18 |

## 13 Funzioni di attivazione e di perdita

Pagina 239. [Capitolo](../lecture-notes/lezioni/ML_L14/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L14/slide/) · [Manifest](../lecture-notes/lezioni/ML_L14/lezione.json).

Fonte del corso nelle slide [`ML_L14.pdf`](../lecture-notes/slides/ML_L14.pdf). [Trascrizione rielaborata](../lecture-notes/trascrizioni/Lezione_14_rielaborazione_conservativa.docx) · [Associazioni](../lecture-notes/lezioni/ML_L14/associazioni.json).

Perdite di regressione e distinzione tra obiettivo di addestramento e metrica. [Progetto PM₂.₅](../pm25-pechino/src/pm25/boosting.py)

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 13.1 Dalla retropropagazione alla scelta dell'attivazione | 239 | 03 |
| 13.2 Sigmoide, tangente iperbolica e unità rettificate | 240 | 04–08 |
| 13.3 Dai punteggi alle probabilità di classe | 245 | 09 |
| 13.4 Misurare gli errori di regressione | 246 | 11–14 |
| 13.5 Perdite per classi e distribuzioni | 248 | 15–17 |
| 13.6 Perdite per compiti strutturati | 250 | 19–22 |

## 14 Architetture e addestramento delle reti profonde

Pagina 254. [Capitolo](../lecture-notes/lezioni/ML_L15/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L15/slide/) · [Manifest](../lecture-notes/lezioni/ML_L15/lezione.json).

Fonte del corso nelle slide [`ML_L15.pdf`](../lecture-notes/slides/ML_L15.pdf).

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 14.1 Convoluzioni e rappresentazioni spaziali | 254 | 03–07 |
| 14.2 Ricorrenza e memoria nelle sequenze | 259 | 08–12 |
| 14.3 Dal gradiente all'aggiornamento dei pesi | 262 | 14–20 |
| 14.4 Stabilizzare la retropropagazione | 265 | 22–27 |
| 14.5 Comporre le architetture a partire dal compito | 268 | 29–34 |

## 15 Reti neurali in pratica: MNIST e Moons

Pagina 273. [Capitolo](../lecture-notes/lezioni/ML_L16_L17/capitolo.tex) · [Unità](../lecture-notes/lezioni/ML_L16_L17/slide/) · [Manifest](../lecture-notes/lezioni/ML_L16_L17/lezione.json).

Fonte del corso nel notebook [`ML_L16_L17_L18_Esercitazione.ipynb`](../lecture-notes/slides/ML_L16_L17_L18_Esercitazione.ipynb).

| Sezione | Pagina | Unità in `slide/` |
| --- | ---: | --- |
| 15.1 Protocollo e strumenti comuni | 273 | 01–02 |
| 15.2 MNIST: dalle immagini alle due architetture | 276 | 03–05 |
| 15.3 MNIST: curve, mappe ed errori | 279 | 06–09 |
| 15.4 Moons: geometria, inizializzazione e gradienti | 285 | 10–14 |
| 15.5 Moons: normalizzazione e regolarizzazione | 293 | 15–19 |
| 15.6 Valutazione finale e interpretazione dei confronti | 298 | 20 |
| 15.7 Lezione 18: esercitazione finale su MNIST e Moons | 300 | 21 |

La sezione 15.7 corrisponde alla L18, cella 46 del notebook comune.
