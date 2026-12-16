# Introduzione

Ogni giorno una rete di stazioni registra la qualità dell'aria. Queste misure descrivono ciò che è accaduto, ma possono anche aiutarci a stimare che cosa succederà nelle ore successive. In questo progetto usiamo il **machine learning** per affrontare proprio questo passaggio: partiamo da esempi con misure note e chiediamo a un modello di imparare una relazione utile a prevedere una concentrazione futura.

Il caso di studio riguarda il PM₂.₅ nelle stazioni di Pechino. Per ogni stazione vogliamo stimare la concentrazione sei ore dopo l'ora in cui emettiamo la previsione. Confrontiamo due modi di descrivere ciò che il modello sa in quel momento: le sole misure locali e le stesse misure arricchite con informazioni provenienti dalle altre stazioni. La domanda non presume che più informazioni migliorino necessariamente la previsione: il loro contributo va misurato.

Per rendere il confronto comprensibile e verificabile, procediamo in ordine. Prima descriviamo i dati e controlliamo quali misure sono disponibili. Poi costruiamo gli esempi di previsione, definiamo un riferimento semplice e valutiamo due modelli durante lo sviluppo. Solo dopo aver fissato le configurazioni, le confrontiamo su un periodo di test separato. I risultati vengono letti con attenzione anche quando cambiano tra stazioni, mesi e livelli di concentrazione.

Il progetto mostra così sia come si costruisce una previsione sia come si giudica la qualità delle evidenze ottenute. Una differenza di errore, da sola, non dimostra che le altre stazioni siano la causa del cambiamento né che il modello sia già pronto per un sistema di allerta. Alla fine esplicitiamo che cosa i risultati permettono di concludere e quali verifiche resterebbero necessarie.

# 1. Impostazione dello studio

Questo capitolo definisce il problema prima di introdurre gli algoritmi. Presenta il dataset, controlla la disponibilità e la qualità delle osservazioni, spiega come identifichiamo la concentrazione futura da prevedere e descrive le misure nello sviluppo. Questi passaggi servono a chiarire che cosa rappresenta ogni esempio e su quali dati poggiano i confronti successivi.

## 1.1 Problema e obiettivo

La domanda dello studio è: **come cambia l'errore nel prevedere il PM<sub>2.5</sub> a ${horizon_hours} ore quando aggiungiamo le misure delle altre stazioni, mantenendo uguali modello e protocollo?** Il confronto riguarda le stazioni già osservate e lascia aperto l'esito.

L'anticipo di ${horizon_hours} ore dà tempo per verificare un segnale e preparare una comunicazione in caso di picco. Si tratta di una regressione su serie temporali. All'ora di emissione prevediamo, per la stessa stazione, la concentrazione di PM<sub>2.5</sub> ${horizon_hours} ore dopo, espressa in µg/m<sup>3</sup>. Usiamo le misure disponibili fino all'emissione, assumendo che quelle di quell'ora siano già accessibili.

L'orizzonte è una scelta operativa fissata prima del confronto. Mantenerlo uguale per tutti i metodi consente di attribuire le differenze di errore agli ingressi e ai modelli messi a confronto, a parità di compito. La previsione restituisce una concentrazione continua. Per usarla in un'allerta servirebbe anche una regola che traduca la concentrazione prevista in una decisione.

La concentrazione di PM₂.₅ è caratterizzata da una dinamica spazio-temporale. Dal punto di vista temporale, le concentrazioni osservate nelle ore precedenti possono fornire informazioni utili sulla loro evoluzione futura. Dal punto di vista spaziale, stazioni differenti possono registrare fenomeni comuni di inquinamento, anche in relazione alle condizioni meteorologiche e ai processi di accumulo e dispersione degli inquinanti.

Queste considerazioni motivano l'utilizzo delle misure storiche locali, delle variabili meteorologiche e delle informazioni provenienti dalle altre stazioni. L'obiettivo è verificare sperimentalmente il contributo predittivo di queste ultime, senza attribuire alle associazioni osservate un significato causale.

### Che cosa prevediamo e con quali variabili

Formalmente il problema è una **regressione**: l'uscita da prevedere è un numero continuo, la concentrazione di PM<sub>2.5</sub> in µg/m<sup>3</sup>, e non una classe. Ogni esempio è identificato da una stazione e da un'ora di emissione <i>t</i>. Gli ingressi sono le informazioni disponibili fino a <i>t</i>, il target è il PM<sub>2.5</sub> della stessa stazione all'ora <i>t</i> + ${horizon_hours}. Se volessimo prevedere l'evento «concentrazione sopra una soglia» dovremmo definire un'etichetta binaria o applicare una soglia alla previsione di regressione, e cambierebbero anche le metriche. In questo studio la soglia non entra nel compito: serve soltanto, più avanti, per descrivere gli episodi elevati.

Le variabili del dataset sono di tre tipi. Il **PM<sub>2.5</sub>** è sia la variabile da prevedere sia, con ritardi, un ingresso. Le **variabili meteorologiche** sono temperatura, pressione, punto di rugiada, precipitazioni, velocità del vento e direzione del vento. La direzione è una categoria senza ordine numerico, perché «nord» non è maggiore di «est». Il calendario (ora e mese) è ricavato dalla data. Il dataset contiene anche altri inquinanti (PM<sub>10</sub>, SO<sub>2</sub>, NO<sub>2</sub>, CO e O<sub>3</sub>) che **non usiamo**. È una scelta di perimetro: vogliamo isolare il contributo del PM<sub>2.5</sub> delle altre stazioni e mantenere i due insiemi di ingressi confrontabili e leggibili. Non abbiamo verificato se, aggiungendo gli altri inquinanti a entrambe le configurazioni, il contributo della rete cambierebbe: è un confronto possibile, ma non è stato eseguito.

## 1.2 Dati e controllo di qualità

Nel dataset [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G) ogni riga rappresenta un'ora di osservazione presso una stazione. Per costruire il target dobbiamo quindi poter individuare la riga della stessa stazione esattamente ${horizon_hours} ore dopo. La prima riga letta chiarisce la struttura. I campi di stazione e calendario identificano il record, `PM2.5` contiene la concentrazione e le ultime colonne includono le misure meteorologiche associate al sito.

${evidence_source_row}

${evidence_overview}

Il comando `uv run --locked pm25 inspect-data` verifica l'archivio e che tutti i CSV abbiano la stessa intestazione. Il riepilogo `outputs/data_quality.json` registra **${row_count} righe e ${column_count} colonne per ${station_count} stazioni**, dal ${first_timestamp} al ${last_timestamp}. Il totale dà la dimensione del dataset. Per stabilire se ciascuna misura futura è associabile a una riga univoca, controlliamo anche ogni coppia di stazione e ora. Un duplicato renderebbe ambigua la scelta del target e un'ora assente interromperebbe il calendario.

Nel calendario risultano **${observed_station_hours} coppie presenti su ${expected_station_hours} attese**, con ${duplicate_station_hours} coppie duplicate, ${missing_station_hours} assenti e ${outside_station_hours} fuori calendario. Il dettaglio per sito mostra come si arriva a questo risultato. «Righe» conta i record letti e «Presenti» conta le ore attese effettivamente trovate.

${evidence_station_hours}

Possiamo così cercare il target per stazione e ora esatta. La copertura del calendario verifica la presenza della riga. La disponibilità del PM₂.₅ al suo interno richiede il controllo successivo. L'archivio ispezionato è `${evidence_archive}` e la sua impronta SHA-256 registrata è `${evidence_archive_digest}`.

### Valori mancanti

${evidence_missing_columns}

Passiamo dalle righe alle singole misure. Nel PM<sub>2.5</sub> troviamo **${target_missing_count} valori mancanti (${target_missing_share})**. Il campo `missing_by_column` distingue le marcature `NA` dai campi vuoti e usa come denominatore le righe lette. L'ora resta quindi identificabile anche quando manca la misura che serve per verificare la previsione.

| Colonna | `NA` | Vuoti | Totale | Quota |
| :--- | ---: | ---: | ---: | ---: |
${missing_table_rows}

La quota di ogni colonna usa come denominatore le righe presenti nel dataset. Una misura mancante e una riga assente hanno conseguenze diverse. Nel primo caso conosciamo l'ora e la stazione e possiamo ancora disporre di altre variabili della riga. Nel secondo manca l'intera osservazione che dovrebbe fornire il valore all'ora cercata.

### Dalle righe del dataset alla tabella di analisi

Le righe dei CSV descrivono che cosa è stato misurato, ma i modelli non lavorano su quelle righe. Hanno bisogno di una tabella in cui ogni riga è un esempio, con da una parte gli ingressi e dall'altra la risposta da prevedere. Questa tabella si chiama **Analytics Base Table (ABT)**. Non ci viene data: la costruiamo noi a partire dai dodici CSV, e su di essa addestriamo e valutiamo i modelli.

La nostra ABT ha questa struttura:

- **una riga per esempio**, cioè per una stazione e un'ora di emissione <i>t</i>;
- **colonne di identificazione**: stazione, ora di emissione e ora del target, che permettono di risalire alla riga del dataset;
- **il target**, `target_pm25`: il PM<sub>2.5</sub> della stessa stazione all'ora <i>t</i> + ${horizon_hours};
- **le feature**, cioè gli ingressi, calcolate con le informazioni disponibili fino a <i>t</i>: ${local_feature_count} per la configurazione locale e ${network_feature_count} per quella con le altre stazioni.

| Gruppo di colonne | Colonne | Numero |
| :--- | :--- | ---: |
| Identificazione | station, forecast_time, target_time | 3 |
| Target | `target_pm25` | 1 |
| Calendario | hour_sin, hour_cos, month_sin, month_cos | 4 |
| PM₂.₅ locale | pm25_lag_0h, pm25_lag_1h, pm25_lag_6h, pm25_lag_24h | 4 |
| Meteorologia | temp, pres, dewp, rain, wspm, wind_direction | 6 |
| Altre stazioni | other_pm25_median, other_pm25_iqr, other_pm25_count | 3 |

Il target viene aggiunto da `build-targets` (sezione 1.5) e le feature da `build-features` (sezione 2.2). Il risultato è `outputs/development_features.csv.gz`, con **${feature_rows} righe**, di cui ${targets_available} con il target disponibile. I CSV originali non vengono modificati e non salviamo un unico CSV unito: la ABT è un file derivato. Per il test la stessa struttura è costruita con le stesse definizioni al momento della valutazione finale (capitolo 3). Una riga può avere feature mancanti. Un target mancante, invece, esclude l'esempio dall'addestramento e dal calcolo dell'errore.

## 1.3 Disegno sperimentale

${evidence_split}

Usiamo il periodo di sviluppo per le scelte sui dati e sui modelli. Riserviamo le misure dal **${test_start}** come target del test finale. Il campo `observation_split` del riepilogo di qualità registra quante righe del CSV cadono nei due periodi. Questo conteggio parte dall'ora della riga, mentre l'assegnazione di una previsione richiede l'ora della misura futura.

| Periodo | Prima ora osservata | Ultima ora osservata | Righe |
| :--- | :--- | :--- | ---: |
| Sviluppo | ${development_start} | ${development_end} | ${development_count} |
| Test finale | ${test_first_hour} | ${test_last_hour} | ${test_count} |

L'ora della misura da prevedere determina il periodo a cui appartiene ciascun esempio. Confrontiamo le misure locali con l'aggiunta di quelle delle altre stazioni, a parità di modello e istanti di valutazione. La metrica principale è il **${primary_metric}**.

All'interno dello sviluppo, ciascun blocco di validazione rappresenta un periodo futuro rispetto alle osservazioni usate per addestrare. I risultati di questi blocchi mostrano come si comportano le configurazioni prima del test. Il test rappresenta una verifica successiva, con gli stessi criteri di confronto e con le configurazioni già fissate. L'ordine temporale riproduce la sequenza operativa in cui si addestra sui dati disponibili e si prevedono misure future.

## 1.4 Dati mancanti nello sviluppo

${evidence_dev_missing}

Nello sviluppo mancano **${development_missing_count} misure su ${development_count} osservazioni (${development_missing_share})**. Questa quota può nascondere periodi con molte più assenze. Per verificare dove si concentrano, confrontiamo stazioni e mesi usando il totale delle righe di ciascun gruppo, anche nei mesi di durata diversa. In `outputs/data_quality.json`, il campo `development_pm25_missing` conserva i numeratori e i denominatori su cui si basano la tabella e la mappa.

| Confronto | Gruppo | Mancanti su righe | Quota |
| :--- | :--- | ---: | ---: |
${development_missing_rows}

${figure_station_missingness}

**Figura 1.** Quota di PM₂.₅ mancante per stazione e mese. I denominatori sono le righe della combinazione mostrata.

La mappa mostra dove si concentrano le assenze che il totale dello sviluppo riassume in un'unica quota. Lungo una riga si segue una stazione nel tempo. Lungo una colonna si confrontano le stazioni nello stesso mese. Le celle più scure indicano quote più alte. La più scura, per Aotizhongxin a dicembre 2014, corrisponde a **357 misure mancanti su 744**. La concentrazione in alcuni periodi aiuta a capire perché la disponibilità degli ingressi, e quindi la copertura della persistenza, può cambiare da un mese all'altro.

### Ore consecutive senza misura di PM₂.₅

Due mesi con la stessa quota di assenze possono avere interruzioni molto diverse. Per distinguerle, raggruppiamo per stazione le ore adiacenti con riga presente e PM<sub>2.5</sub> mancante. Un'ora con una misura disponibile o senza alcuna riga interrompe la sequenza. Il campo `development_pm25_runs` conserva il numero di sequenze per durata e le ore che contengono.

${evidence_runs}

| Durata (ore) | Sequenze | Ore senza misura |
| :--- | ---: | ---: |
${missing_run_rows}

${missing_run_findings} La presenza di sequenze prolungate va considerata quando valuteremo se e per quanto tempo usare l'ultima misura disponibile.

Una quota mensile può derivare da assenze isolate o da molte ore consecutive. Nel secondo caso una misura abbastanza recente da rappresentare l'ora di emissione può mancare per più previsioni di seguito. Il conteggio per durata documenta questa differenza e aiuta a leggere la copertura della persistenza nella sezione 2.1.

### Che cosa sappiamo delle cause delle assenze

Il dataset non spiega perché una misura manca. Non c'è una colonna che distingua un guasto dello strumento da una manutenzione o da un problema di trasmissione, e non abbiamo altre fonti. **Non conosciamo quindi le cause delle assenze.**

Non possiamo nemmeno assumere che le assenze siano completamente casuali (in inglese *missing completely at random*), cioè che ogni misura abbia la stessa probabilità di mancare, qualunque siano la stazione, il periodo e il livello di inquinamento. I dati vanno nella direzione opposta: la quota di PM<sub>2.5</sub> mancante cambia molto da stazione a stazione e da mese a mese (Figura 1) e una parte delle assenze forma sequenze di ore consecutive (tabella precedente). Se le assenze fossero sparse a caso, ci aspetteremmo quote simili ovunque e sequenze quasi sempre brevi.

Resta ignoto se l'assenza dipenda dal valore stesso, per esempio se uno strumento si ferma più spesso quando la concentrazione è molto alta. Direttamente non si può controllare, perché la misura mancante non la vediamo. Possiamo però guardare, per la stessa ora, che cosa misuravano le altre stazioni. Lo abbiamo fatto sulle ore del test in cui manca il valore da prevedere, confrontandole con quelle in cui c'è. È un controllo aggiunto dopo la valutazione finale: non ha cambiato modelli né scelte.

${evidence_missing_targets}

Nel blocco, `missing` sono le ore senza target e `observed` quelle con target; `Context` conta le ore in cui almeno un'altra stazione era misurata. La soglia di ${missing_target_p90_limit} µg/m³ è il valore sotto cui cade il 90 per cento delle misure di addestramento.

Nelle ore con target mancante la mediana delle altre stazioni è ${missing_target_median} µg/m³, contro ${observed_target_median} nelle ore con target. La quota di ore da ${missing_target_p90_limit} µg/m³ in su è ${missing_target_share_p90}, contro ${observed_target_share_p90}. Non emergono quindi indizi che le misure manchino soprattutto nei momenti più inquinati.

Il controllo ha due limiti. Per ${missing_target_without_context} dei ${missing_target_cases} casi mancano anche tutte le altre stazioni, e su questi non possiamo dire nulla. Per gli altri descriviamo le condizioni generali di quell'ora, non il valore della stazione.

Per questo non inventiamo il PM<sub>2.5</sub> mancante del target: gli esempi senza target non entrano nell'addestramento né nel calcolo dell'errore (sezione 1.5). Per gli ingressi mancanti Ridge usa la mediana dell'addestramento (sezione 2.3), mentre il boosting a istogrammi di scikit-learn accetta direttamente i valori mancanti. Sono scelte pratiche e non assunzioni sulle cause. Il limite è che misuriamo l'errore soltanto sulle ore con il target disponibile: se le assenze fossero più frequenti durante gli episodi intensi, l'errore reale potrebbe essere diverso da quello misurato (capitolo 4).

## 1.5 Costruzione del target

Per una previsione emessa all'ora <i>t</i>, `build-targets` cerca il PM<sub>2.5</sub> della stessa stazione esattamente **${horizon_hours} ore dopo**. Per ciascun esempio di sviluppo scrive la misura e il suo stato in `outputs/development_targets.csv.gz`. Il riepilogo `outputs/development_targets.json` distingue **${targets_available} misure disponibili** da **${target_missing_measurement} assenze di misura in righe presenti**. Questi ultimi esempi contano fra i candidati, ma non hanno una risposta da usare per addestrare o misurare l'errore.

| Esito del controllo | Conteggio |
| :--- | ---: |
| Esempi candidati nello sviluppo | ${target_candidates} |
| Con misura del target disponibile | ${targets_available} |
| Con riga presente e misura mancante | ${target_missing_measurement} |
| Con riga assente all'ora del target | ${target_missing_row} |
| Candidati al test per orario del target | ${target_test_candidates} |
| Con riga assente all'ora del target nel test | ${target_test_missing_rows} |
| Emissioni con orario del target oltre il calendario | ${target_outside_calendar} |

Il confine tra sviluppo e test si applica all'**ora del target**. Ci sono **${target_crossings} emissioni** prima del confine la cui misura futura ricade già nel test. ${target_boundary_example}

Il codice esporta le misure del target di sviluppo e annota i casi mancanti. In questa fase il conteggio dei candidati al test usa le chiavi stazione-ora. Le misure future del test vengono lette durante la valutazione finale.

Il blocco seguente parte dalle osservazioni già raggruppate per stazione. Ogni giro del ciclo prende un'ora di emissione e calcola `target_time` aggiungendo l'orizzonte. La ricerca per ora esatta mantiene la distanza temporale anche quando un'osservazione manca nel calendario.

Il controllo su `calendar_end` conta le emissioni che porterebbero oltre la fine delle osservazioni. Il ramo relativo a `cutoff` conta i candidati al test e passa all'emissione successiva. Nello sviluppo, la ricerca nella serie separa i casi `missing_row`, `missing_value` e `available`. L'ultima parte del blocco scrive nel CSV la coppia di orari, il valore e lo stato, così i casi possono essere ricostruiti a partire dal file.

${code_target}

## 1.6 Esplorazione delle misure nello sviluppo

Nelle **${exploration_observed} misure disponibili** nello sviluppo, la mediana è **${exploration_median} µg/m<sup>3</sup>** e il 90° percentile è **${exploration_p90} µg/m<sup>3</sup>**. Per verificare se i livelli tipici e quelli alti cambiano nel tempo, `explore-data` ricalcola entrambi gli indicatori per mese e li registra in `outputs/pm25_exploration.json`. In **${exploration_peak_month}** il P90 raggiunge **${exploration_peak_p90} µg/m<sup>3</sup>**. Un mese con questa coda può mettere alla prova il modello in condizioni diverse da quelle del resto dello sviluppo.

${monthly_figure}

**Figura 2.** Mediana e P90 mensili calcolati sulle misure di PM₂.₅ di tutte le stazioni. La variabilità osservata motiva l'uso di blocchi cronologici.

Il grafico verifica quanto cambiano le concentrazioni da un periodo all'altro. A una stessa data, la linea blu mostra il livello tipico del mese e la linea tratteggiata terracotta indica il livello raggiunto nella parte alta della distribuzione. Dove la distanza fra le linee aumenta, le concentrazioni alte si allontanano dal livello tipico. Il massimo del P90 mensile segnalato sopra coincide con un mese in cui questa distanza è ampia. La validazione a blocchi permette di vedere come si comportano i modelli in periodi con distribuzioni diverse.

### Distribuzioni, code e differenze tra stazioni

Per capire che cosa nasconde la mediana, `analyze-data` conta i valori disponibili per ciascuna variabile e ne descrive centro e coda in `outputs/analysis/development_diagnostics.json`. Leggiamo i quartili assieme al P99 per riconoscere una coda di concentrazioni elevate. Temperatura e punto di rugiada sono in °C, pressione in hPa, precipitazioni in mm e velocità del vento in m/s.

| Dato | Osservate | Mancanti | Distinti | Media | DS | Q1 | Mediana | Q3 | P99 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
${numeric_rows}

La colonna *Distinti* è la **cardinalità** di ogni variabile: quanti valori diversi compaiono tra quelli osservati, senza contare i mancanti. Serve a capire che tipo di variabile abbiamo davanti. Il PM<sub>2.5</sub> ha ${distinct_pm25} valori distinti su ${exploration_observed} misure: molti valori si ripetono, il che indica una risoluzione di misura limitata. Precipitazioni (${distinct_rain}) e velocità del vento (${distinct_wspm}) ne hanno meno delle altre variabili meteorologiche, temperatura (${distinct_temp}), pressione (${distinct_pres}) e punto di rugiada (${distinct_dewp}). Le categorie sono ${wind_categories} per la direzione del vento, mancanti esclusi, e ${station_count} per la stazione. Nessuna variabile è costante, quindi ognuna può portare informazione.

${figure_development_histograms}

**Figura 3.** Istogrammi delle misure di sviluppo e del target futuro. La frequenza è in scala logaritmica.

Gli istogrammi mostrano la forma delle distribuzioni dietro le statistiche della tabella. Ogni gradino conta le misure comprese in un intervallo dell'asse orizzontale, espresso nell'unità della variabile del pannello. Sull'asse verticale, passare da 10 a 100 ha la stessa altezza che passare da 100 a 1.000. Nel PM₂.₅ si vede una coda verso le concentrazioni elevate, coerente con una media superiore alla mediana. Nelle precipitazioni prevalgono invece le misure vicine a zero. La figura motiva il controllo separato delle code e aiuta a interpretare le differenze di scala tra gli ingressi.

L'asimmetria descrive lo sbilanciamento della distribuzione e la curtosi in eccesso aiuta a leggere il peso delle code. La regola IQR segnala i valori sotto Q1 − 1,5 × IQR o sopra Q3 + 1,5 × IQR. Per il PM₂.₅ la tabella rileva **${pm25_upper_iqr_cases} misure** sopra il limite superiore. Prima di decidere se conservarle, verifichiamo in fondo alla sezione se sono valori validi o errori (paragrafo «Valori anomali validi e non validi»).

| Dato | Min | P01 | P90 | Max | Asimmetria | Curtosi eccesso | Sotto IQR | Sopra IQR |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
${tail_rows}

${figure_station_boxplots}

**Figura 4.** Boxplot per stazione. I punti esterni ai baffi sono omessi dal disegno per rendere leggibili i quartili. Restano nel conteggio e negli istogrammi.

${evidence_development_stations}

| Stazione | Misure | Q1 | Mediana | Q3 | Fuori dai baffi |
| :--- | ---: | ---: | ---: | ---: | ---: |
${station_box_rows}

Il boxplot mostra quanto le distribuzioni delle singole stazioni differiscono dietro l'istogramma complessivo. La tacca terracotta indica la mediana, mentre la scatola da Q1 a Q3 contiene il 50% centrale delle misure. Usando la stessa scala orizzontale, si vede che a Dingling la mediana è **41 µg/m³** e la scatola è più stretta di quella di Dongsi, dove la mediana è **60 µg/m³**. Le differenze di livello e dispersione motivano il confronto per stazione nel test finale.

### Direzione del vento

Contiamo la frequenza delle direzioni del vento per descrivere come sono distribuite le categorie di questa variabile, usata come ingresso in entrambe le configurazioni.

Le sigle rappresentano direzioni. Assegnare loro interi secondo l'ordine alfabetico introdurrebbe una distanza numerica priva del significato che serve al modello. Nella sezione 2.3 vediamo la rappresentazione per indicatori usata da Ridge. Nel boosting il tipo categorico è impostato direttamente nel codice.

${figure_wind_frequencies}

**Figura 5.** Frequenze delle direzioni del vento nello sviluppo. Le misure mancanti sono conteggiate a parte.

Il grafico a barre mostra la disponibilità delle categorie di vento che il modello dovrà rappresentare. La barra più alta è quella di NE, con **34.581 righe**. La barra terracotta raccoglie le **812 righe senza direzione registrata**. La sua presenza rende visibile il gruppo di osservazioni che il preprocessing di Ridge associa a una categoria dedicata.

| Direzione | Righe |
| :--- | ---: |
${wind_rows}

### Misure contemporanee tra stazioni

Per ogni coppia calcoliamo la correlazione di Pearson sulle ore in cui entrambe le stazioni hanno una misura disponibile. Ogni coefficiente usa quindi il proprio insieme di ore in comune.

Un coefficiente positivo elevato indica che, nelle ore comuni, le due serie tendono ad avere valori alti e bassi insieme rispetto ai rispettivi livelli medi. Due serie possono mostrare questo comportamento anche con livelli medi diversi.

${figure_development_overview}

**Figura 6.** Distribuzione del PM₂.₅ e correlazioni contemporanee nello sviluppo. La frequenza dell'istogramma è in scala logaritmica.

L'accostamento sintetizza due osservazioni che guidano l'esperimento. L'istogramma mostra la rarità delle concentrazioni alte. La matrice mostra associazioni positive tra stazioni. Queste associazioni motivano una prova con le misure di rete, mentre la coda della distribuzione motiva un controllo dei risultati anche sui casi meno frequenti.

${figure_station_correlations}

**Figura 7.** Correlazioni di Pearson tra stazioni. Il triangolo inferiore mostra ciascuna coppia una volta, usando le ore in cui entrambe le stazioni hanno una misura.

Incrociando una riga e una colonna si legge il valore per una coppia precisa. Le tonalità più scure corrispondono ai coefficienti più vicini a 1. La scala cromatica è concentrata sui valori positivi osservati, così rimangono distinguibili anche differenze piccole. ${station_associations} La tabella aggiunge il numero di ore effettivamente condivise da ogni coppia. Questo dettaglio permette di risalire dal colore alle misure su cui si basa il coefficiente.

| Prima stazione | Seconda stazione | Ore comuni | r |
| :--- | :--- | ---: | ---: |
${station_pair_rows}

${figure_development_associations}

**Figura 8.** PM₂.₅ futuro rispetto alla misura locale e alla mediana delle altre stazioni all'emissione. Entrambi i pannelli usano gli stessi **${development_pair_count} casi completi**. Il colore indica la frequenza per cella in scala logaritmica.

Il grafico passa dall'accordo tra stazioni alla relazione con il target a ${horizon_hours} ore. Ogni cella conta i casi con un valore all'emissione e un target futuro nei due intervalli indicati dagli assi. Nei due pannelli cambiano soltanto gli ingressi sull'asse orizzontale, mentre casi e scala cromatica sono comuni. In entrambi la zona più scura è in basso a sinistra, dove sia l'ingresso sia il target hanno concentrazioni basse.

Seguendo una colonna attorno a 200 µg/m³, si osservano target distribuiti sia sopra sia sotto quel livello. Questa dispersione mostra quanto può variare il PM₂.₅ futuro anche quando si parte dalla stessa fascia di concentrazione. Nella sezione 2.2 combiniamo la misura all'emissione con altre informazioni disponibili, tra cui i ritardi e la meteorologia. Il contributo della mediana di rete viene poi misurato in validazione insieme a questi ingressi.

### Autocorrelazione del PM₂.₅

I ritardi usati come ingressi (0, 1, 6 e 24 ore) sono stati fissati in partenza. Per vedere che cosa dicono i dati, calcoliamo l'**autocorrelazione**: la correlazione di Pearson tra il PM<sub>2.5</sub> all'ora <i>t</i> e quello della stessa stazione all'ora <i>t</i> − <i>k</i>, dove <i>k</i> è il ritardo. Un valore vicino a 1 significa che l'ora passata somiglia molto a quella attuale, un valore vicino a 0 che non c'è più una relazione lineare. La calcoliamo per ciascuna delle dodici stazioni, da 0 a 48 ore, solo sui dati di sviluppo e solo sulle ore in cui entrambe le misure sono disponibili (`analyze-data`, campo `autocorrelation`).

${figure_pm25_autocorrelation}

**Figura 9.** Autocorrelazione del PM₂.₅ nello sviluppo, da 0 a 48 ore. Ogni linea blu è una stazione, la linea arancione è la media delle stazioni e le linee tratteggiate segnano i ritardi usati come ingressi (1, 6 e 24 ore).

**Come leggere il grafico.** L'asse orizzontale è il ritardo in ore e quello verticale l'autocorrelazione. Le dodici linee blu quasi si sovrappongono: stazioni diverse hanno lo stesso andamento. La curva parte da 1 al ritardo 0 e scende in modo regolare. Più la curva è alta a un certo ritardo, più la misura di quell'ora passata somiglia a quella attuale.

| Ritardo (ore) | Media delle stazioni | Minimo | Massimo | Usato come ingresso |
| ---: | ---: | ---: | ---: | :--- |
${acf_rows}

- **1 ora (${acf_lag1}).** L'ora precedente è quasi uguale a quella attuale. Il ritardo 1 aggiunge al ritardo 0 soprattutto l'informazione sulla direzione della variazione, cioè se la concentrazione sale o scende.
- **6 ore (${acf_lag6}).** È l'orizzonte di previsione. Il livello attuale è un buon riferimento ma non basta: il quadrato di questo coefficiente indica che la relazione lineare con il valore di sei ore dopo spiega circa il ${acf_lag6_variance_share} della variabilità, quindi resta spazio per gli altri ingressi.
- **12 ore (${acf_lag12}).** La relazione si indebolisce in fretta.
- **24 ore (${acf_lag24}).** La relazione è moderata e non c'è un picco: la curva passa da ${acf_lag23} a 23 ore a ${acf_lag24} a 24 ore e ${acf_lag25} a 25 ore, quindi continua a scendere senza risalire. Con un ciclo giornaliero marcato ci aspetteremmo una piccola risalita intorno alle 24 ore. Qui non si vede, forse perché la serie è dominata da episodi di inquinamento che durano più giorni, ma è un'interpretazione che non abbiamo verificato. Il ritardo 24 è quindi motivato dall'idea di un ciclo giornaliero e non da questo grafico, e non abbiamo provato a toglierlo per misurarne il contributo.
- **48 ore (${acf_lag48}).** Dopo due giorni la relazione è debole. È coerente con la scelta di fermarsi a 24 ore, ma non abbiamo provato ritardi più lunghi.

I ritardi erano stati scelti prima di calcolare questa curva: l'autocorrelazione li sostiene, chiaramente per 1 e 6 ore e solo in parte per 24, ma non li ha determinati. Misura inoltre soltanto relazioni lineari, sul PM<sub>2.5</sub> grezzo che include stagioni ed episodi. Per scegliere i ritardi servirebbe confrontare le combinazioni in validazione, cosa che non abbiamo fatto.

### Correlazione tra gli ingressi

Per capire quanta informazione si ripete tra gli ingressi, calcoliamo la correlazione di Pearson tra le **${correlation_feature_count} feature numeriche** della configurazione con le altre stazioni: le quattro di calendario, i quattro ritardi del PM<sub>2.5</sub>, le cinque misure meteorologiche numeriche e le tre variabili di rete. La direzione del vento è una categoria e non entra. Usiamo i ${correlation_rows} esempi di sviluppo con il target disponibile e ogni coefficiente usa le righe in cui entrambe le variabili sono presenti. Non entra nessun dato del test.

${figure_feature_correlations}

**Figura 10.** Correlazioni di Pearson tra le feature numeriche dello sviluppo (triangolo inferiore). Il blu indica una correlazione positiva e l'arancione una negativa. I coefficienti sono scritti nelle celle. «Rete» indica le variabili calcolate sulle altre stazioni.

**Come leggere il grafico.** Incrociando una riga e una colonna si legge il coefficiente della coppia. Le celle più scure, blu o arancioni, sono le coppie con una relazione lineare forte: due variabili con |r| vicino a 1 portano quasi la stessa informazione. Le celle chiare indicano una relazione lineare debole. Le coppie con |r| almeno 0,7 sono ${correlation_strong_count} su ${correlation_pair_count}.

| Prima variabile | Seconda variabile | r |
| :--- | :--- | ---: |
${correlation_pair_rows}

Le coppie forti formano due gruppi. Il primo riguarda il PM<sub>2.5</sub>: i ritardi sono correlati tra loro (r = ${correlation_lag0_lag1} tra ritardo 0 e ritardo 1) e con la mediana delle altre stazioni (r = ${correlation_lag0_median} con il ritardo 0). Il secondo riguarda la stagione: temperatura, punto di rugiada, pressione e coseno del mese si muovono insieme durante l'anno.

**Che cosa significa per i modelli.** Quando più ingressi portano informazione simile si parla di **multicollinearità**. In un modello lineare i coefficienti di variabili molto correlate diventano instabili: piccole variazioni nei dati possono cambiarli molto, e il valore del singolo coefficiente è difficile da interpretare, anche se le previsioni possono restare stabili. Ridge limita il problema perché penalizza i coefficienti grandi (sezione 2.4): è uno dei motivi per cui partiamo da un modello lineare regolarizzato. La ricerca della sezione 2.7 mostra però che l'errore di Ridge cambia pochissimo al variare di α. La ridondanza non sembra quindi danneggiare le previsioni. Non abbiamo però esaminato i coefficienti, che sono la parte che la multicollinearità rende instabile. Nel boosting gli alberi scelgono una variabile alla volta e la ridondanza non destabilizza la previsione, ma divide il merito tra ingressi simili: per questo non interpretiamo il peso di una singola variabile e misuriamo il contributo della rete come differenza tra due configurazioni.

La correlazione elevata tra la mediana delle altre stazioni e il ritardo 0 dice che la rete porta in gran parte la stessa informazione della misura locale. È coerente con un miglioramento dell'errore contenuto, ma non abbiamo testato questa spiegazione separatamente. Il coefficiente di Pearson misura soltanto relazioni lineari e non dice nulla sulla causalità.

### Valori anomali validi e non validi

Un valore anomalo (*outlier*) è lontano dagli altri, ma non per questo è sbagliato. Distinguiamo due casi. Un **anomalo valido** è un valore insolito ma reale, per esempio la concentrazione durante un forte episodio di inquinamento: contiene informazione e va conservato. Un **anomalo non valido** nasce da un errore, come un guasto dello strumento, una trascrizione sbagliata o un codice speciale, e andrebbe corretto o escluso. La regola IQR segnala i valori insoliti ma non decide in quale dei due casi siamo. Facciamo due controlli.

**1. Valori fisicamente impossibili.** Contiamo le concentrazioni nulle o negative, le precipitazioni o velocità del vento negative e i punti di rugiada superiori alla temperatura. Il totale è **${impossible_total}** casi.

**2. Valori sostenuti dalle misure vicine.** Un picco reale lascia traccia: il PM<sub>2.5</sub> cambia gradualmente da un'ora all'altra (autocorrelazione ${acf_lag1} a un'ora) e le stazioni sono correlate tra loro. Un errore isolato, invece, comparirebbe in una sola stazione e in una sola ora. Per ogni misura sopra una soglia controlliamo quindi se, nell'ora precedente della stessa stazione o nella mediana delle altre stazioni alla stessa ora, compare un valore almeno pari al limite IQR (${extreme_fence} µg/m<sup>3</sup>).

| Misure controllate | Casi | Con ora precedente o altre stazioni sopra il limite |
| :--- | ---: | ---: |
| Sopra il limite IQR (${extreme_fence} µg/m³) | ${extreme_above} | ${extreme_above_supported} (${extreme_above_supported_share}) |
| Almeno ${extreme_limit} µg/m³ | ${extreme_limit_cases} | ${extreme_limit_supported} |

Il massimo, **${extreme_max_value} µg/m<sup>3</sup>** a ${extreme_max_station} il ${extreme_max_time}, ha ${extreme_max_previous} µg/m<sup>3</sup> nell'ora precedente e ${extreme_max_others} µg/m<sup>3</sup> come mediana delle altre stazioni: non è un valore isolato. È però un numero tondo e potrebbe essere anche un limite di registrazione. Non abbiamo una fonte per verificarlo.

**Decisione.** Conserviamo i picchi per tre ragioni. Non troviamo valori impossibili. Quasi tutte le misure più alte sono sostenute dall'ora precedente o dalle altre stazioni. Infine il compito comprende gli episodi intensi: toglierli renderebbe la valutazione più facile e meno rappresentativa. Restano ${extreme_limit_unsupported} misure di almeno ${extreme_limit} µg/m<sup>3</sup> e ${extreme_above_unsupported} sopra il limite IQR senza questo sostegno. Non possiamo dire se siano errori. Le conserviamo perché non abbiamo una prova contraria e sono poche rispetto alle ${exploration_observed} misure, ma non abbiamo misurato il loro effetto sui risultati. Il controllo ha un limite: un errore che colpisse più stazioni o più ore consecutive passerebbe inosservato, e una verifica indipendente richiederebbe una fonte esterna. Come sbagliano i modelli sui picchi è discusso nella sezione 3.4.

# 2. Valutazione sperimentale

Qui prepariamo il confronto: descriviamo ingressi e preprocessing, presentiamo Ridge e boosting e li valutiamo in ordine temporale per scegliere le configurazioni da portare al test.

## 2.1 Riferimento di persistenza

Per prevedere il PM<sub>2.5</sub> a **${horizon_hours} ore**, la persistenza usa la misura della stessa stazione all'ora di emissione. È un riferimento senza parametri da stimare. La misuriamo sui blocchi cronologici di sviluppo, assegnando ogni esempio al blocco in cui cade l'ora del target.

La persistenza risponde alla domanda operativa «quanto sbaglieremmo mantenendo per altre ${horizon_hours} ore la concentrazione misurata all'emissione?». La copertura è quindi la quota dei target osservati per cui è disponibile anche quella misura.

Su un insieme di <i>n</i> casi valutabili, indichiamo con <i>e</i><sub>i</sub> = ŷ<sub>i</sub> − <i>y</i><sub>i</sub> il residuo della previsione <i>i</i>. Usiamo il valore assoluto per misurare la distanza dalla misura futura e il quadrato per dare più peso agli scarti grandi.

MAE = (1/<i>n</i>) Σ<sub>i</sub> |<i>e</i><sub>i</sub>|

RMSE = √[(1/<i>n</i>) Σ<sub>i</sub> <i>e</i><sub>i</sub><sup>2</sup>]

Entrambe le metriche sono in µg/m<sup>3</sup>. Il MAE risponde direttamente alla domanda sull'entità media dell'errore orario. Nel calcolo dell'RMSE, raddoppiare lo scarto di un singolo caso quadruplica il suo contributo prima della radice. Per questo leggiamo le due misure insieme quando i picchi di inquinamento possono generare errori molto grandi.

Il riepilogo di `evaluate-persistence` separa i **${persistence_observed} target osservati** dalle **${persistence_scored} previsioni valutabili (${persistence_coverage})**. Nei restanti ${persistence_missing_origin} casi manca la misura di partenza. Questa differenza definisce il sottoinsieme su cui includiamo la persistenza nel confronto (`outputs/persistence_baseline.json`).

| Date del target | Target osservati | Casi valutati | Copertura | MAE |
| :--- | ---: | ---: | ---: | ---: |
${persistence_blocks}

Su questi casi il riferimento raggiunge **MAE ${persistence_mae} µg/m<sup>3</sup>** e **RMSE ${persistence_rmse} µg/m<sup>3</sup>**, aggregando gli errori delle singole previsioni. Il confronto comune verifica se Ridge e boosting riescono a fare meglio della misura più recente sulle stesse ore. Il confronto fra i soli modelli include anche le ore senza misura locale all'emissione.

## 2.2 Variabili in ingresso

Per misurare il contributo della rete, `build-features` mantiene gli stessi **${feature_rows} esempi di sviluppo** in entrambe le configurazioni. In `outputs/development_features.csv.gz` ogni riga conserva stazione, ora di emissione e target. Alle colonne locali affianchiamo le tre variabili di rete, così possiamo cambiare gli ingressi mantenendo fisso il compito.

- **Configurazione locale (${local_feature_count} variabili).** Usiamo il PM<sub>2.5</sub> locale con ritardi di ${feature_lags} ore. Il ritardo zero è la misura all'emissione. Ora del giorno e mese sono codificati con seno e coseno per rappresentarne il ciclo. Aggiungiamo temperatura, pressione, punto di rugiada, precipitazioni, velocità e direzione del vento misurati all'emissione.
- **Configurazione con le altre stazioni (${network_feature_count} variabili).** Alle variabili locali aggiungiamo mediana, intervallo interquartile e numero di misure di PM<sub>2.5</sub> disponibili nelle altre stazioni alla stessa ora. Il conteggio indica quante stazioni contribuiscono al riepilogo. Per calcolare l'intervallo interquartile richiediamo almeno due misure.

I ritardi hanno come riferimento l'ora di emissione. Il ritardo di sei ore legge <i>t</i> − 6, mentre la misura da prevedere è a <i>t</i> + 6. La codifica con seno e coseno conserva inoltre la vicinanza di ore come le 23 e le 0 dopo il cambio di giorno. Lo stesso criterio rappresenta dicembre e gennaio come mesi consecutivi.

Nel riepilogo delle altre stazioni la mediana descrive il livello centrale e l'IQR quanto sono disperse le concentrazioni. Il conteggio distingue, per esempio, una mediana ottenuta da una sola centralina da una calcolata su molte misure. La stazione per cui emettiamo la previsione contribuisce già agli ingressi locali ed è esclusa da questo riepilogo.

**Perché tre riepiloghi e non undici colonne.** Il modello è unico per tutte le stazioni, e le «altre undici» cambiano secondo la stazione da prevedere: una stessa colonna indicherebbe centraline diverse da un esempio all'altro. Mediana, IQR e conteggio hanno invece sempre lo stesso significato, restano calcolabili quando qualche stazione non ha la misura e aggiungono solo tre ingressi. Il prezzo è che perdiamo l'informazione su quale stazione ha misurato che cosa, per esempio quella sopravento. Non abbiamo provato le colonne separate.

**Perché non gli altri inquinanti.** Il dataset contiene anche PM₁₀, SO₂, NO₂, CO e O₃. Non li usiamo perché la domanda riguarda un solo cambiamento: aggiungere il PM₂.₅ delle altre stazioni. Con più variabili il confronto sarebbe più ampio, e dovremmo aggiungerle a entrambe le configurazioni. È una scelta di perimetro e non un risultato: non abbiamo verificato se quegli inquinanti ridurrebbero l'errore.

**Perché proprio questi ritardi.** I ritardi sono 0, 1, 6 e 24 ore e ciascuno ha un ruolo. Il ritardo 0 è il livello attuale, lo stesso numero usato dalla persistenza. Il ritardo 1 descrive la variazione recente, cioè se la concentrazione sta salendo o scendendo. Il ritardo 6 copre una durata pari all'orizzonte e dice che cosa è successo nell'intervallo di tempo che dobbiamo prevedere. Il ritardo 24 riprende la stessa ora del giorno precedente, nell'ipotesi che esista un ciclo giornaliero. L'autocorrelazione della sezione 1.6 sostiene i ritardi 1 e 6, ma non mostra un picco a 24 ore: il contributo del ritardo 24 resta da verificare. È una storia locale compatta: tenerla piccola rende più semplice attribuire alle tre variabili di rete le differenze di errore. Non abbiamo provato altre combinazioni di ritardi, quindi non possiamo dire che questa sia la migliore.

L'allineamento per ora esatta lascia vuoto un ritardo quando manca la misura corrispondente. `outputs/development_features.json` quantifica queste celle e mostra anche le assenze nel riepilogo di rete. La tabella indica a quali ingressi dovrà essere applicato un trattamento.

| Variabile | Mancanti | Quota |
| :--- | ---: | ---: |
${feature_coverage_rows}

Nel file degli ingressi i valori mancanti conservano un campo vuoto e la direzione del vento resta testuale.

**Traccia di un esempio reale.** Affianchiamo la prima riga del CSV, mostrata nella sezione 1.2, alla riga corrispondente nei due file derivati. Le celle vuote dei ritardi rimangono tali fino alla trasformazione del modello. Inseriamo il valore futuro nella colonna del target e usiamo come ingressi soltanto i valori all'emissione o precedenti. Le concentrazioni sono in µg/m³.

${evidence_development_record}

## 2.3 Preprocessing e finestre di addestramento

Per preparare Ridge, sostituiamo i mancanti numerici con la mediana della rispettiva colonna. Poi centriamo e scaliamo le variabili numeriche per far sì che la penalizzazione di Ridge sia applicata a variabili su scale confrontabili. Codifichiamo la direzione del vento con una colonna binaria per categoria e rappresentiamo le direzioni mancanti con una categoria dedicata.

La standardizzazione sottrae la media e divide per la deviazione standard stimate per ciascun ingresso numerico dopo l'imputazione. Un coefficiente della regressione può così essere riferito alla variazione di un'unità standardizzata. Poiché Ridge penalizza il quadrato dei coefficienti, la scelta della scala incide sulla penalizzazione effettiva di ogni ingresso.

La funzione `make_preprocessor` riceve i nomi delle colonne della configurazione e prepara due trasformazioni. `numeric` definisce in sequenza l'imputazione e la standardizzazione. `categorical` gestisce la direzione del vento con una categoria per le assenze e un indicatore per ciascuna categoria appresa. `ColumnTransformer` riunisce i due gruppi. Le statistiche e le categorie vengono apprese al momento di `fit`, sulle righe del blocco di addestramento.

${code_preprocessor}

Per ogni blocco stimiamo questi parametri sulle sole righe di addestramento con target osservato. Usiamo soltanto i target disponibili **prima della prima emissione del blocco di validazione**. Nel primo blocco la prima emissione è il **${first_preprocess_issue}** e l'ultimo target usato per stimare le trasformazioni è del **${first_preprocess_last_label}**. Questa regola tiene fuori ${first_preprocess_gap} target osservati a ridosso del confine. La mediana di addestramento del PM<sub>2.5</sub> locale all'emissione è **${first_preprocess_median} µg/m<sup>3</sup>**.

I blocchi di addestramento si espandono nel tempo. Quando si passa al blocco successivo, possono entrare nell'addestramento anche target di precedenti blocchi di validazione, una volta trascorsa la loro ora di osservazione. Ogni validazione usa un intervallo distinto definito dalle date del target.

La funzione `iter_chronological_folds` produce per ogni blocco le maschere delle righe da addestrare e da valutare. In `validation`, un esempio entra se ha un target disponibile compreso fra l'inizio del blocco incluso e la fine esclusa. Il codice cerca poi la prima ora di emissione delle previsioni di quel blocco. La soglia `train_before` è il minimo fra questa ora e l'inizio del blocco. La maschera `train` ammette solo target anteriori a tale soglia. Il conteggio `embargoed` rende visibili i target osservati che questa regola tiene fuori a ridosso del confine.

${code_folds}

In `outputs/preprocessing_audit.json`, `audit-preprocessing` registra insieme le numerosità temporali e lo stato delle celle prima e dopo la trasformazione. Il controllo dà zero ingressi non finiti per entrambe le configurazioni in ogni blocco e conferma che il confronto mantiene le stesse righe.

| Inizio blocco | Righe addestramento | Righe validazione | Locale, prima → dopo | Con altre stazioni, prima → dopo |
| :--- | ---: | ---: | ---: | ---: |
${preprocessing_blocks}

Le ultime due colonne riportano le celle mancanti in validazione prima della trasformazione e le celle non finite dopo. Entrambe le configurazioni mantengono le stesse righe di validazione.

Lo zero dopo la trasformazione indica che gli ingressi prodotti per Ridge sono tutti finiti. La tabella documenta l'effetto sulle variabili in ingresso. L'errore di previsione si calcola in seguito, usando le misure effettivamente osservate come target.

**Perché la mediana e non la media.** La mediana è il valore centrale dei dati ordinati. Pochi valori molto alti, come nei picchi di inquinamento, spostano la media ma quasi non spostano la mediana. Per questo come valore di riempimento usiamo la mediana, che rappresenta meglio un'ora tipica quando la distribuzione ha una coda lunga.

## 2.4 Regressione Ridge

Per misurare il contributo delle altre stazioni partiamo da un modello lineare. Ridge minimizza la somma degli errori quadratici più una penalità sui coefficienti <i>w</i><sub>j</sub>. La penalità frena i coefficienti grandi, che possono rendere instabile la stima quando più ingressi contengono informazioni simili.

Σ<sub>i</sub> (y<sub>i</sub> − ŷ<sub>i</sub>)² + α Σ<sub>j</sub> w<sub>j</sub>²

Il primo termine misura quanto le previsioni si discostano dai target di addestramento. Il secondo cresce con la grandezza dei coefficienti. Aumentare α rende più costoso ottenere una piccola riduzione dell'errore attraverso coefficienti molto grandi. Questo è rilevante quando ritardi locali e misure di altre stazioni contengono parte dello stesso segnale. La matrice di correlazione della sezione 1.6 mostra che accade: la mediana delle altre stazioni e il ritardo 0 hanno r = ${correlation_lag0_median}.

**Il compromesso tra bias e varianza.** La varianza indica quanto il modello cambierebbe se lo stimassimo su dati di addestramento diversi. Il bias è l'errore sistematico di un modello troppo vincolato. Aumentando α i coefficienti si riducono: la varianza scende e il bias cresce. Con α = 0 non c'è penalità.

**Perché Ridge e non le alternative lineari.** La regressione lineare ordinaria (OLS, minimi quadrati) minimizza solo gli errori quadratici. Ridge aggiunge la penalità L2, sui quadrati dei coefficienti. Lasso usa la penalità L1, sui valori assoluti, e può portare alcuni coefficienti esattamente a zero, cioè escludere ingressi. Elastic Net combina le due. Scegliamo Ridge perché gli ingressi sono pochi, scelti da noi e correlati tra loro: vogliamo ridurre i coefficienti instabili, non selezionare variabili. Sull'errore la penalità conta però pochissimo: nella ricerca su α il MAE è quasi identico tra una penalità quasi nulla (0,01) e valori molto più grandi (fino a 100), quindi non ci aspettiamo differenze apprezzabili rispetto a OLS. OLS, Lasso ed Elastic Net non li abbiamo addestrati: la scelta è motivata dalla teoria.

Fissiamo **α = ${ridge_alpha}** per entrambe le configurazioni prima del confronto. In ogni blocco stimiamo di nuovo trasformazioni e coefficienti sulle stesse righe di addestramento. La differenza Δ MAE è il MAE con le altre stazioni meno quello locale, in µg/m<sup>3</sup>. Calcoliamo gli scarti prima di arrotondare.

La funzione `fit_ridge` costruisce la pipeline e ne stima trasformazioni e coefficienti usando soltanto le righe di addestramento. Restituisce una funzione di previsione che riapplica la stessa pipeline sia alle righe di addestramento, per misurare l'adattamento, sia alle righe del blocco successivo, per misurare l'errore fuori campione. Aggiungere le tre colonne di rete cambia gli ingressi della pipeline.

${code_ridge}

Con le righe e la penalità fissate, `evaluate-ridge` restituisce un **Δ MAE di ${ridge_mae_change} µg/m<sup>3</sup>**, segno che la rete abbassa l'errore medio. I risultati per blocco in `outputs/ridge_validation.json` mostrano come varia il guadagno nei singoli periodi.

| Date del target | Casi | MAE locale | MAE con altre stazioni | Δ MAE |
| :--- | ---: | ---: | ---: | ---: |
${ridge_blocks}

Per includere la persistenza passiamo dai **${ridge_validation_rows} casi di validazione** ai **${ridge_common_rows} casi comuni**, con PM<sub>2.5</sub> locale disponibile anche all'emissione. In questo modo le differenze di MAE e RMSE si riferiscono agli stessi target.

| Metodo | MAE, tutti | RMSE, tutti | MAE, comuni | RMSE, comuni |
| :--- | ---: | ---: | ---: | ---: |
${ridge_comparison}

Sui casi comuni, lo scarto di MAE rispetto alla persistenza è **${ridge_local_vs_persistence} µg/m<sup>3</sup>** per Ridge locale e **${ridge_network_vs_persistence} µg/m<sup>3</sup>** per Ridge con le altre stazioni.

## 2.5 Gradient boosting

Un modello ad alberi può apprendere relazioni non lineari. Nel gradient boosting con perdita quadratica, ogni albero <i>h</i><sub>m</sub> impara a correggere i residui del modello corrente.

<i>F</i><sub>m</sub>(<i>x</i>) = <i>F</i><sub>m−1</sub>(<i>x</i>) + η <i>h</i><sub>m</sub>(<i>x</i>)

L'albero aggiunto al passo <i>m</i> stima una correzione che può cambiare a seconda degli ingressi. Il tasso di apprendimento η determina la frazione di quella correzione che entra nella previsione aggiornata. Il numero massimo di foglie limita quante regioni distinte può rappresentare ciascun albero.

La variante a istogrammi raggruppa i valori numerici in intervalli per valutare le soglie. Gli alberi gestiscono i mancanti e trattano la direzione del vento come categoria. Prevediamo anche i **${persistence_missing_origin} casi** senza PM<sub>2.5</sub> locale all'emissione.

Fissiamo **${boosting_rounds} iterazioni**, **η = ${boosting_learning_rate}** e al massimo **${boosting_leaves} foglie per albero**. Il numero fisso di iterazioni evita la partizione casuale per l'arresto anticipato. Usiamo le stesse righe di Ridge.

La funzione `fit_boosting` apprende le categorie del vento e gli alberi dalle righe di addestramento. La funzione di previsione restituita riusa lo stesso tipo categorico e gli stessi alberi quando viene chiamata sul train o sulla validazione. Con `categorical_features="from_dtype"` il modello riconosce la colonna dichiarata categorica. La perdita quadratica guida l'addestramento e `early_stopping=False` mantiene fisso il numero di iterazioni.

${code_boosting}

Sulle stesse ore, `outputs/boosting_validation.json` mostra un calo di MAE aggiungendo la rete in ciascun blocco. Complessivamente, però, l'RMSE varia di **${boosting_rmse_change} µg/m<sup>3</sup>**. Il riscontro invita a leggere insieme i due errori prima di concludere che la rete migliori anche gli scarti grandi.

| Date del target | Casi | MAE locale | MAE con altre stazioni | Δ MAE |
| :--- | ---: | ---: | ---: | ---: |
${boosting_blocks}

La tabella confronta entrambi i modelli su tutti i **${ridge_validation_rows} casi**. Tutti gli errori sono espressi in µg/m<sup>3</sup>. Le colonne «altre» includono le misure delle altre stazioni.

| Modello | MAE locale | MAE altre | Δ MAE | RMSE locale | RMSE altre |
| :--- | ---: | ---: | ---: | ---: | ---: |
${validation_comparison}

Sui **${ridge_common_rows} casi comuni**, il MAE è **${boosting_local_common_mae}** per il boosting locale, **${boosting_network_common_mae}** con le altre stazioni e **${persistence_mae}** per la persistenza. Il modello con la rete è il migliore dei tre in questo confronto di validazione.

La tabella consente due letture. In ciascuna riga, il Δ MAE misura l'effetto dell'aggiunta degli ingressi per quel modello. Tra righe, i MAE delle configurazioni con gli stessi ingressi confrontano Ridge e boosting. In validazione il MAE del boosting scende aggiungendo le altre stazioni, mentre l'RMSE sale leggermente. Le due metriche sintetizzano gli stessi scarti con un peso diverso per gli errori grandi.

### Perché questi modelli, questa metrica e questi iperparametri

**Due modelli con ipotesi diverse.** Ridge è lineare e i suoi coefficienti si possono leggere. La penalità è adatta a ingressi molto correlati, come i ritardi e le stazioni tra loro. Il gradient boosting rappresenta invece soglie e interazioni, per esempio tra vento e concentrazione, senza che dobbiamo specificarle. Se la rete aiuta con entrambi, il risultato non dipende da un'unica famiglia di modelli. Le differenze di livello tra i due modelli riguardano le procedure complete, compreso il trattamento dei valori mancanti, e non vanno attribuite alla sola non linearità.

**MAE e RMSE.** Il MAE è la distanza media in µg/m<sup>3</sup> e risponde direttamente alla domanda sull'entità dell'errore orario. È la metrica primaria perché ogni caso conta in proporzione al proprio scarto. L'RMSE pesa di più gli scarti grandi e lo leggiamo accanto al MAE perché gli episodi di inquinamento producono errori molto grandi. I modelli sono addestrati con la perdita quadratica e valutati con il MAE. La perdita definisce che cosa il modello ottimizza quando impara, la metrica che cosa misuriamo sui dati successivi. Una perdita assoluta o quantile sarebbe più coerente con il MAE ed è tra i passi successivi.

**Iperparametri.** Gli iperparametri (α per Ridge, tasso di apprendimento, foglie e iterazioni per il boosting) non si stimano dai dati di addestramento. Siamo partiti dai valori predefiniti di scikit-learn, uguali per le due configurazioni e per tutti i blocchi, perché la domanda riguarda gli ingressi a parità di modello. La sezione 2.7 confronta questa scelta con una ricerca sui blocchi di validazione.

### Quali altri modelli erano possibili e perché ne usiamo due

La dispensa presenta più famiglie di modelli. Il nostro problema è una regressione tabellare su centinaia di migliaia di righe, e per questo si potevano usare: la regressione lineare e la sua versione regolarizzata (sezioni 7.1 e 10.3), l'albero di regressione (5.3–5.4), la foresta casuale e il bagging (5.5, 10.2), i k vicini per regressione (6.2–6.3), la macchina a vettori di supporto per regressione, SVR (7.5, 10.2), la regressione con funzioni di base e interazioni (7.3, 10.3) e le reti neurali, anche ricorrenti (capitoli 12–14). Non erano applicabili alla regressione la regressione logistica (7.4), le SVM di classificazione e ID3 (5.1), che servono per classi, e neppure PCA, kernel PCA e le mappe dei dati (3.4, 3.5, 4.1), che sono tecniche non supervisionate e non producono una previsione. Per usarli in un disegno a classi dovremmo definire un evento, per esempio il superamento di una soglia.

**Il criterio di scelta.** La domanda dello studio riguarda gli ingressi: cambia qualcosa se aggiungiamo le altre stazioni, a parità di modello? Per rispondere servono pochi modelli ben motivati e con ipotesi diverse, perché se il vantaggio compare con entrambi non dipende da una sola famiglia. Per questo non cerchiamo il modello migliore in assoluto e non facciamo una gara tra tutti i candidati.

**Ridge.** È la linea di base lineare. I coefficienti si possono leggere e la penalità quadratica è pensata per ingressi molto correlati, come i ritardi e le stazioni tra loro. Con ingressi standardizzati è stabile e veloce, e ha un solo iperparametro, che la ricerca della sezione 2.7 mostra poco influente. Ci dice quanto si ottiene con una relazione lineare tra ingressi e target.

**Gradient boosting a istogrammi.** Rappresenta soglie e interazioni, per esempio fra vento e concentrazione, senza che dobbiamo specificarle. Gestisce nativamente i valori mancanti e il vento come categoria, non richiede di scalare gli ingressi ed è veloce su dati di questa dimensione. Su dati tabellari è in genere tra le famiglie più forti. Questa è un'attesa teorica e non un risultato che abbiamo misurato qui.

**Perché non gli altri.**

| Modello | Motivo dell'esclusione | Controllo possibile |
| :--- | :--- | :--- |
| Albero singolo | Varianza alta e prestazioni in genere inferiori a quelle di foreste e boosting (5.4–5.5) | Poco informativo |
| Foresta casuale | È un modello ad alberi come il boosting: darebbe una conferma più che un'ipotesi nuova | Il più naturale da aggiungere |
| k vicini | Dipende da distanza e scala. Con vento categorico, ritardi e meteo correlati e centinaia di migliaia di righe è costoso e poco robusto (6.1, 6.6) | Sì, ma costoso |
| SVR con kernel | Il costo cresce più che linearmente con le righe e a questa scala è poco pratico. Con kernel lineare sarebbe vicino a Ridge | Solo su un campione |
| Reti neurali | Su dati tabellari di questa dimensione richiedono molta messa a punto e sono meno leggibili. La dispensa le usa su immagini e sequenze (cap. 15) | Una rete ricorrente cambierebbe il disegno |
| Regressione logistica, SVM | Servono per la classificazione | Entrano solo con il disegno a eventi |

**Limite da dichiarare.** Non abbiamo confrontato empiricamente altri modelli. La scelta di Ridge e boosting è una giustificazione teorica e pratica, non un risultato. Il capitolo 10 della dispensa confronta foreste, boosting e SVR sullo stesso problema. Una foresta casuale sarebbe un controllo di robustezza semplice da aggiungere. Una rete ricorrente sarebbe coerente con la natura temporale dei dati, ma cambierebbe il disegno, perché i ritardi costruiti a mano diventerebbero sequenze apprese.

### MAE di addestramento e di validazione

Per distinguere quanto bene il modello si adatta ai dati che ha visto da come prevede nei periodi successivi, calcoliamo il MAE su entrambi gli insiemi. In ciascun blocco e per ogni configurazione, `evaluate-ridge` ed `evaluate-boosting` stimano il modello una volta sulle righe di addestramento e lo usano per prevedere su entrambe le partizioni. I riepiloghi di validazione salvano i punteggi per blocco e complessivi, con il MAE di addestramento nel campo `training_mae`.

Nel complesso il MAE di validazione è inferiore a quello di addestramento in tutte e quattro le configurazioni. Nella tabella, ogni errore assoluto ha lo stesso peso all'interno della propria colonna. I **${ridge_validation_rows} casi di validazione** appartengono a blocchi distinti. Le **${training_row_uses} valutazioni sul train** contano ogni uso di una riga, anche quando questa ricompare in più finestre di addestramento espansive. La differenza nell'ultima colonna è calcolata prima di arrotondare, in µg/m³.

| Configurazione | MAE addestramento | MAE validazione | Validazione − train |
| :--- | ---: | ---: | ---: |
${training_validation_rows}

Il riepilogo aggregato nasconde un cambio di segno. Per il boosting il MAE aumenta passando dal train ai primi due blocchi di validazione, poi diminuisce negli ultimi due. Ridge ha un MAE di validazione più basso in tutti i blocchi. Nella tabella seguente ogni cella riporta il passaggio da addestramento a validazione per lo stesso modello stimato.

| Inizio blocco | Ridge locale | Ridge rete | Boosting locale | Boosting rete |
| :--- | ---: | ---: | ---: | ---: |
${training_validation_fold_rows}

La persistenza, che non stima parametri, registra anch'essa errori più bassi negli ultimi due blocchi (sezione 2.1). Questo mostra che l'errore può cambiare da un periodo all'altro anche per una regola fissa. Il divario osservato tra train e validazione combina la capacità di adattamento del modello con la diversa composizione temporale dei campioni. Per giudicare la generalizzazione consideriamo quindi anche i singoli blocchi e il test finale.

## 2.6 Contributo degli ingressi e sensibilità in validazione

Il calo medio di MAE solleva due domande. Quanto del beneficio compare nei singoli periodi? Quanto dipende dagli ingressi scelti o dagli iperparametri? Per rispondere, `analyze-validation` riusa gli stessi **${ridge_validation_rows} target** e salva i confronti in `outputs/analysis/validation_sensitivity.json`.

Questo tipo di prova si chiama **studio di ablazione** (ablation study): si aggiunge o si toglie un gruppo di ingressi, tenendo fissi modello e casi, per vedere quanto contribuisce. È diverso dall'analisi di sensibilità, che tiene fissi gli ingressi e varia un iperparametro per vedere se il risultato cambia, e dall'ottimizzazione degli iperparametri, che cerca il valore con l'errore più basso.

${figure_validation_mae_changes}

**Figura 11.** Δ MAE per blocco, con le impostazioni di riferimento.

Il grafico serve a verificare se il risultato medio di validazione si ritrova nei singoli blocchi. Sull'asse orizzontale compare la data di inizio del blocco. Ogni punto sotto la linea tratteggiata dello zero indica che l'errore è diminuito con le altre stazioni. Tutti i punti sono sotto zero. In Ridge la riduzione è più ampia nel primo blocco e si attenua nei successivi. Nel boosting il contributo maggiore si osserva nel blocco che inizia a marzo 2016.

${figure_validation_ablation}

**Figura 12.** MAE all'aggiunta della mediana e poi dell'intervallo interquartile e del conteggio. Le configurazioni sono addestrate sulle stesse righe di ciascun blocco. I due scarti misurano il contributo predittivo delle aggiunte in questa sequenza.

Il primo tratto scende più del secondo per entrambi i modelli. In termini di MAE, la sola mediana riduce l'errore di **${ridge_median_gain} µg/m³** in Ridge e **${boosting_median_gain} µg/m³** nel boosting. Il confronto a tre passi permette di distinguere questa riduzione dal contributo congiunto di IQR e conteggio, che aggiungiamo quando la mediana è già disponibile.

| Modello | Locale | + mediana | + tutti e tre | Δ primo passo | Δ secondo passo |
| :--- | ---: | ---: | ---: | ---: | ---: |
${ablation_rows}

Il secondo scarto della tabella misura il contributo congiunto di IQR e conteggio una volta inclusa la mediana. Il suo valore dipende dall'ordine in cui entrano le variabili.

${figure_validation_sensitivity}

**Figura 13.** Sensibilità del MAE di validazione alla penalità di Ridge e al limite di foglie per albero nel boosting. Ogni prova varia un parametro e riusa gli stessi blocchi per entrambe le configurazioni.

Il grafico verifica se il vantaggio degli ingressi di rete resta visibile al variare della complessità del modello. In ciascun pannello si leggono le due tracce alla stessa impostazione. La distanza verticale fra la linea tratteggiata locale e quella continua con le altre stazioni misura lo scarto di MAE. Le ordinate dei due pannelli hanno scale diverse. Conviene quindi leggere i valori sull'asse prima di confrontare l'ampiezza delle variazioni fra Ridge e boosting.

| Modello | Valore | MAE locale | MAE altre | Δ MAE |
| :--- | ---: | ---: | ---: | ---: |
${sensitivity_rows}

La tabella seguente rende visibile il Δ MAE di ciascun blocco per ogni valore e per le configurazioni con la sola mediana delle altre stazioni.

${sensitivity_folds_table}

Per Ridge, le penalità provate lasciano quasi invariato il Δ MAE complessivo. Nel boosting il vantaggio degli ingressi di rete resta visibile con i diversi limiti di foglie, pur cambiando di entità. Le prove sono circoscritte ai valori riportati e ai blocchi di sviluppo. Il test usa le impostazioni del confronto principale.

### Vincolo di non negatività in validazione

Per valutare una correzione fisicamente motivata, il codice verifica prima che tutti i target di validazione siano non negativi. Dopo questo controllo sostituiamo le sole previsioni negative con zero. Ricalcoliamo le metriche sugli stessi ${ridge_validation_rows} target usando gli stessi modelli addestrati.

Il blocco riceve due vettori allineati. `prediction` contiene le previsioni originali e `truth` i target osservati per quelle righe. `np.maximum(0, prediction)` modifica le sole previsioni sotto zero. Sottraendo `truth` da entrambi i vettori si ottengono due serie di residui confrontabili sugli stessi casi. Le due chiamate a `score_errors` ricalcolano MAE e RMSE.

${code_bounds}

| Metodo | Cambiate in validazione | MAE prima → dopo | RMSE prima → dopo |
| :--- | ---: | ---: | ---: |
${bounds_rows}

| Metodo | Inizio blocco | Casi | Cambiate | Δ MAE dopo − prima | Δ RMSE dopo − prima |
| :--- | :--- | ---: | ---: | ---: | ---: |
${bounds_fold_rows}

Una previsione <i>p</i> sotto zero dista <i>y</i> − <i>p</i> da una concentrazione osservata <i>y</i> non negativa. Sostituendo <i>p</i> con zero, la distanza diventa <i>y</i> e quindi scende. Le previsioni già non negative conservano lo stesso errore. L'esperimento mostra quanto spesso interviene la correzione e quanto cambia il punteggio sulle previsioni di validazione. Le metriche ufficiali del test usano le previsioni originali.

## 2.7 Ricerca degli iperparametri e curva sulle iterazioni

I valori di partenza sono ragionevoli, ma non sono stati scelti da una procedura. Per sapere quanto la scelta pesi, `tune-models` confronta in validazione **${search_ridge_count} valori di α** per Ridge, da ${search_ridge_alpha_min} a ${search_ridge_alpha_max}, e **${search_candidates} combinazioni di boosting**: tasso di apprendimento ${search_rates}, foglie ${search_leaves} e un numero di iterazioni da ${search_iterations_min} a ${search_iterations_max}. Il criterio è il MAE di validazione aggregato sui quattro blocchi cronologici, con addestramento espansivo, mai il test. Il comando ricostruisce le impostazioni iniziali dentro la griglia e controlla che riproducano i MAE già salvati: se non coincidessero, la ricerca si fermerebbe. I risultati sono in `outputs/analysis/hyperparameter_search.json`.

Per le iterazioni non addestriamo un modello per ciascun valore. Un boosting con 500 iterazioni contiene al suo interno le previsioni a 25, 50, 100 e così via, perché ogni albero si aggiunge ai precedenti. `staged_predict` restituisce queste previsioni intermedie e permette di calcolare l'errore a ogni tappa con un solo addestramento per combinazione, blocco e insieme di ingressi.

${figure_hyperparameter_search}

**Figura 14.** MAE di validazione al variare di α in Ridge (pannello sinistro, scala logaritmica) e delle iterazioni nel boosting con le altre stazioni (pannello destro). La linea verticale segna le iterazioni scelte in partenza. La linea punteggiata è l'errore di addestramento con η = 0,1.

**Come leggere il grafico.** Nel pannello di Ridge l'asse orizzontale è α in scala logaritmica e quello verticale il MAE di validazione. La curva è piatta per quasi tutta la scala: il MAE cambia meno di **${search_ridge_plateau} µg/m³** tra α = ${search_ridge_alpha_min} e α = ${search_ridge_alpha_flat} e peggiora solo con una penalità molto forte (**${search_ridge_worst} µg/m³** a α = ${search_ridge_alpha_max}). Con ingressi standardizzati e una numerosità di decine di migliaia di righe la penalità incide poco sulla stima, e quindi α = ${ridge_alpha} non è una scelta critica. Nel pannello del boosting ogni linea continua è l'errore di validazione per un tasso di apprendimento (0,05, 0,1 e 0,2, con 31 foglie) e la punteggiata l'errore di addestramento con η = 0,1. Le curve con tassi diversi hanno il minimo a numeri di iterazioni diversi: più basso è il tasso, più alberi servono. Per Ridge, le due linee sono le configurazioni locale e con le altre stazioni. Con η = 0,1 l'errore di addestramento scende da **${search_curve_train_first}** a **${search_curve_train_last} µg/m³** passando da ${search_iterations_min} a ${search_curve_last_iterations} iterazioni: più alberi permettono di adattarsi meglio ai dati visti. L'errore di validazione tocca invece il minimo (**${search_curve_validation_minimum} µg/m³**) a **${search_curve_minimum} iterazioni** e poi risale fino a **${search_curve_validation_last} µg/m³**. Le due curve che si divaricano sono il segno classico di sovradattamento: oltre il minimo il modello impara particolarità dei periodi passati che non si ripetono. Le ${boosting_rounds} iterazioni scelte in partenza coincidono con questo minimo, quindi il modello di partenza non è né troppo semplice né troppo complesso per questi ingressi.

Che cosa significa **sovradattamento** e **sottoadattamento**? Un modello troppo semplice sbaglia anche sui dati di addestramento (sottoadattamento). Uno troppo flessibile li riproduce molto bene e sbaglia sui dati nuovi (sovradattamento). L'errore di addestramento scende sempre con la flessibilità, quello di validazione scende e poi risale: il punto più basso è il compromesso. La sezione 2.5 aveva mostrato un MAE di validazione inferiore a quello di addestramento in aggregato, e ci aveva avvisato che il confronto risente dei periodi. La curva del grafico, che varia soltanto la flessibilità a parità di dati, è la verifica più pulita.

| Ingressi | Posizione | η | Foglie | Iterazioni | MAE validazione | MAE addestramento |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${search_rows}

La tabella riporta le combinazioni migliori e la posizione della scelta iniziale nella classifica. La combinazione migliore riduce il MAE di validazione di **${search_gain_network} µg/m³** (${search_gain_share}) con le altre stazioni e di **${search_gain_local} µg/m³** con gli ingressi locali, rispetto alla scelta iniziale. Il vantaggio è piccolo: nell'ordine di grandezza del Δ MAE di una frazione di µg/m³ e molto inferiore al contributo delle altre stazioni (Δ MAE **${search_best_change} µg/m³** tra le due migliori combinazioni). Inoltre è stimato sugli stessi blocchi su cui si sceglie, e quindi è ottimistico, perché la migliore di tante prove tende a sembrare migliore di quanto sia.

**Decisione.** Manteniamo le impostazioni iniziali. La ricerca mostra che la scelta non è critica e che non cambia le conclusioni sulla rete. Non abbiamo ripetuto il test con la combinazione migliore: cambiare le impostazioni dopo aver visto il test lo renderebbe un secondo insieme di validazione. Limiti: la griglia varia soltanto alcuni parametri (non il numero minimo di esempi per foglia né la regolarizzazione interna del boosting) e usa la stessa partizione cronologica per scegliere e per stimare.

# 3. Valutazione sul test finale

Qui applichiamo una sola volta le configurazioni scelte in validazione al periodo tenuto da parte. Lo scopo è stimare come si comportano i modelli su dati successivi a quelli usati per svilupparli. Oltre agli errori complessivi, osserviamo residui e previsioni per capire dove gli scarti si concentrano e quanto il confronto varia tra stazioni, mesi e fasce di concentrazione.

Per valutare i target dal **${holdout_first_target}** al **${holdout_last_target}**, `evaluate-test` addestra soltanto sui target noti prima della prima emissione. In `outputs/holdout_evaluation.json` vediamo che la prima previsione è del **${holdout_first_forecast}** e l'ultimo target di addestramento del **${holdout_last_training_target}**. Questa differenza lascia **${holdout_training_rows} esempi** di addestramento e tiene fuori **${holdout_embargoed_targets} target osservati** a ridosso del confine.

Riaddestriamo una volta ogni configurazione di Ridge e boosting, con le impostazioni fissate in validazione. Durante il test i modelli restano fissi e ogni previsione usa solo le misure disponibili fino all'ora di emissione.

Tenere fissi i modelli permette di confrontare le prestazioni durante l'intero periodo con un'unica procedura di addestramento. Gli ingressi si aggiornano a ogni emissione, per esempio quando diventa disponibile la misura attuale di PM₂.₅. I coefficienti di Ridge e gli alberi del boosting provengono invece dall'addestramento precedente al test.

${evidence_test_counts}

Su **${holdout_candidates} candidati** osserviamo **${holdout_observed} target**. Mancano ${holdout_missing_values} misure future e ${holdout_missing_rows} righe. I modelli coprono i target osservati. Usiamo i ${holdout_common} casi (${holdout_common_share}) coperti dalla persistenza per confrontare tutti i metodi.

La funzione `score_model` riceve i due vettori di residui già costruiti nello stesso ordine. `observed` seleziona le righe con target osservato e produce le colonne «tutti». `common` seleziona il sottoinsieme in cui è disponibile anche la persistenza e produce le colonne «comuni». In entrambe le chiamate, l'istruzione applica la stessa maschera ai due vettori prima di passarli a `compare_errors`. Il confronto riguarda così sempre gli stessi esempi.

${code_test_scores}

| Metodo | MAE, tutti | RMSE, tutti | MAE, comuni | RMSE, comuni |
| :--- | ---: | ---: | ---: | ---: |
${holdout_comparison}

In µg/m<sup>3</sup>, la variazione di MAE con le altre stazioni è **${holdout_ridge_mae_change}** per Ridge e **${holdout_boosting_mae_change}** per il boosting. Calcoliamo gli scarti prima di arrotondare. L'RMSE del boosting varia di **${holdout_boosting_rmse_change} µg/m<sup>3</sup>** nel test e di **${boosting_rmse_change} µg/m<sup>3</sup>** in validazione.

Sui casi comuni possiamo leggere nella stessa colonna l'errore dei modelli e quello della persistenza. I trattini della persistenza nelle colonne «tutti» indicano che le sue previsioni sono valutabili solo sul sottoinsieme comune. I risultati sui casi comuni e quelli su tutti i target descrivono insiemi diversi di ore, perciò i confronti fra metodi vanno letti entro la stessa colonna.

## 3.1 Previsioni e residui

Il MAE indica la distanza media, ma perde il segno dello scarto. Per recuperarlo, partiamo da una previsione effettiva di `outputs/analysis/holdout_predictions.csv.gz`. È il primo caso in cui possiamo confrontare tutti i metodi, persistenza compresa. Sottraendo la stessa misura osservata otteniamo residui positivi per le sovrastime e negativi per le sottostime. Tutti i valori sono in µg/m³.

${evidence_test_record}

In questo caso Ridge produce residui negativi e il boosting residui positivi. Il MAE media i valori assoluti, quindi conta entrambe le direzioni di errore. Per verificare se questi comportamenti ricorrono nel test, `diagnose-test` aggrega tutte le previsioni e salva i risultati in `outputs/analysis/holdout_diagnostics.json`.

Per capire dove cambiano gli errori, esaminiamo le singole previsioni delle configurazioni fissate. Salviamo stazione, ora di emissione, ora del target e valore osservato per poter riprodurre i confronti. Usiamo il residuo **previsto meno osservato**. Un residuo medio positivo indica sovrastima media. Il coefficiente R² misura la riduzione dell'errore quadratico rispetto alla previsione costante pari alla media dei target del gruppo. MAE, RMSE e residui medi sono in µg/m³.

Residui positivi e negativi possono compensarsi nella media. Per esempio, un residuo medio vicino a zero è compatibile con sovrastime e sottostime individuali molto ampie. Il MAE conta la grandezza di entrambe. Il riferimento di R² usa la media dei target del gruppo per costruire il denominatore. R² pari a uno indica previsioni esatte, pari a zero indica lo stesso errore quadratico di quel riferimento e un valore negativo indica un errore quadratico maggiore.

| Metodo | Casi osservati | MAE | RMSE | Residuo medio | R² |
| :--- | ---: | ---: | ---: | ---: | ---: |
${diagnostic_all_rows}

| Metodo | Casi comuni | MAE | RMSE | Residuo medio | R² |
| :--- | ---: | ---: | ---: | ---: | ---: |
${diagnostic_common_rows}

I grafici osservato-previsto mostrano in quali intervalli di concentrazione si concentrano gli scarti sintetizzati dal MAE. L'asse orizzontale riporta il PM₂.₅ misurato e quello verticale la previsione. Sopra la diagonale il modello sovrastima la misura e sotto la diagonale la sottostima. Un colore più scuro rappresenta più casi nella stessa cella. In ogni figura, i pannelli affiancati permettono di confrontare la configurazione locale e quella con le altre stazioni a parità di scala.

${figure_holdout_ridge_predictions}

**Figura 15.** Osservato contro previsto per Ridge. La bisettrice indica una previsione uguale alla misura.

Per Ridge, la cella più popolata si trova appena sopra la diagonale in entrambi i pannelli. Corrisponde a misure osservate di circa 3–20 µg/m³ e a previsioni di circa 20–37 µg/m³. A destra, dove l'osservato è più alto, si vedono anche celle sotto la diagonale. Il grafico permette quindi di localizzare sovrastime e sottostime che la media dei residui riassume insieme.

${figure_holdout_boosting_predictions}

**Figura 16.** Osservato contro previsto per il boosting. Le figure di Ridge e boosting condividono assi, scala logaritmica dei conteggi e gli stessi ${holdout_observed} target.

Per il boosting, la cella più popolata è quella attraversata dalla diagonale in cui misure e previsioni ricadono entrambe fra circa 3 e 20 µg/m³. Le celle più chiare e più lontane dalla diagonale mostrano errori meno frequenti. Questa lettura aiuta a capire perché va affiancato il confronto per fasce della sezione 3.4. Una fitta concentrazione di casi a basso PM₂.₅ rende infatti meno visibili gli scarti durante i picchi.

${figure_holdout_residuals}

**Figura 17.** Distribuzione dei residui nel test. Ridge è in blu e il boosting in terracotta. La traccia tratteggiata indica la configurazione locale. La frequenza è in scala logaritmica.

L'istogramma passa dall'incrocio tra misura e previsione alla distribuzione dello scarto con segno. Lo zero separa le sottostime a sinistra dalle sovrastime a destra. In entrambi i modelli la frequenza è massima vicino a zero, mentre la coda delle sottostime si estende più di quella delle sovrastime. La scala logaritmica rende visibili questi eventi rari. I residui medi in tabella restano piccoli in confronto agli scarti estremi, perché aggregano errori di entrambi i segni.

### Diagnostica dei residui

I grafici osservato-previsto mostrano dove stanno gli scarti, ma non dicono se i residui hanno una forma regolare. `diagnose-residuals` li riassume con convenzione **previsto meno osservato**, la stessa della dispensa, e salva i risultati in `outputs/analysis/residual_diagnostics.json`. Usa le configurazioni con le altre stazioni sui ${holdout_observed} target osservati.

${figure_residual_diagnostics}

**Figura 18.** Residui del test. Nei primi due pannelli (Ridge e boosting), residuo contro previsione, con il numero di casi per cella in scala logaritmica. Nel terzo, quantili dei residui contro quantili di una normale con la stessa media e deviazione standard.

**Come leggere i primi due pannelli (Ridge e boosting).** In orizzontale c'è la previsione, in verticale il residuo. Se gli errori fossero della stessa grandezza a ogni livello, vedremmo una banda di larghezza costante attorno allo zero. La nuvola si allarga invece verso destra: quando il modello prevede concentrazioni alte, sbaglia di più. Questa dispersione crescente si chiama **eteroschedasticità**. Con il boosting la deviazione standard dei residui è **${residual_sd_low} µg/m³** nel quinto più basso delle previsioni e **${residual_sd_high} µg/m³** nel più alto, circa ${residual_sd_ratio} volte. Le conseguenze sono pratiche: un unico numero di errore tipico non vale a ogni livello di concentrazione, e un intervallo di previsione di larghezza fissa sarebbe sbagliato.

**Come leggere il terzo pannello.** È un grafico dei quantili (Q-Q). Ordiniamo i residui e li confrontiamo con i quantili di una normale con la stessa media e deviazione standard. Se i residui fossero normali, i punti starebbero sulla diagonale. Qui centro e code si separano: ai due estremi i punti si allontanano dalla retta, perché gli errori grandi sono molto più frequenti e più grandi di quanto una normale prevederebbe. La coda sinistra, cioè le sottostime, è più lunga di quella destra.

| Modello | Residuo medio | Mediana | DS | Asimmetria | Curtosi in eccesso | R² |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${residual_rows}

La tabella lo conferma con numeri. Il residuo medio è vicino a zero, ma la mediana è positiva: la maggior parte dei casi è lievemente sovrastimata e pochi casi molto sottostimati riportano la media vicino allo zero. L'asimmetria è negativa, cioè gli errori più grandi sono sottostime. La curtosi in eccesso, che per una normale vale 0, è molto più alta: le code sono pesanti. Per questo **non ricorriamo a test di normalità né a intervalli che la assumono**, e l'incertezza della sezione 3.4 viene dal ricampionamento dei giorni. Il MAE non assume la normalità e resta la metrica principale. L'R² confronta l'errore quadratico del modello con quello di una previsione costante pari alla media dei target. Vale circa 0,65–0,66 per i due modelli con la rete, ma è un riscontro descrittivo: il riferimento operativo dello studio è la persistenza, e un R² di 0,66 non è la percentuale di previsioni corrette.

### Autocorrelazione dei residui

L'**autocorrelazione dei residui** misura quanto l'errore a una certa ora somiglia all'errore di alcune ore prima nella stessa stazione; il numero di ore si chiama ritardo. Non è l'autocorrelazione del PM₂.₅ vista nell'esplorazione, che riguarda le concentrazioni: qui guardiamo gli errori che restano dopo la previsione. Per ogni stazione calcoliamo la correlazione di Pearson sulle ore in cui ci sono entrambi i residui, poi facciamo la media delle dodici stazioni.

${evidence_residual_acf}

A un'ora di ritardo la correlazione è alta, ${acf_ridge_1} per Ridge e ${acf_boosting_1} per il boosting. Era atteso: prevediamo a 6 ore, quindi quando facciamo una previsione non conosciamo ancora gli errori delle cinque precedenti, e un evento imprevisto colpisce più previsioni consecutive. Anche un buon modello mostrerebbe questa somiglianza fino a 5 ore.

Da 6 ore di ritardo in poi l'errore precedente è già noto quando prevediamo, e una correlazione forte indicherebbe informazione non sfruttata. A 6 ore troviamo ${acf_ridge_6} e ${acf_boosting_6}, a 24 ore ${acf_ridge_24} e ${acf_boosting_24}. Sono valori piccoli: in media non resta una forte dipendenza lineare. Tra le stazioni i valori cambiano, a 6 ore da ${acf_ridge_6_min} a ${acf_ridge_6_max} per Ridge e da ${acf_boosting_6_min} a ${acf_boosting_6_max} per il boosting. Non abbiamo valutato se siano distinguibili da zero, e la correlazione non coglie i legami non lineari. È un controllo fatto sul test già visto: non cambia modelli né scelte.

### Previsioni negative nel test

I modelli di regressione possono restituire concentrazioni negative. La tabella riporta quante ne abbiamo osservate nei casi con target disponibile e il valore minimo di ciascuna configurazione.

| Metodo | Casi valutati | Previsioni negative | Minimo (µg/m³) |
| :--- | ---: | ---: | ---: |
${negative_test_rows}

La numerosità e il minimo rispondono a due domande diverse. La prima misura quante volte il modello produce un valore fisicamente impossibile, il secondo quantifica il caso negativo più estremo. Per interpretare entrambi occorre il numero di casi valutati. La verifica in validazione della sezione 2.6 mostra separatamente l'effetto sulle metriche di una correzione a zero.

## 3.2 Variabilità tra stazioni

Per verificare se la riduzione del MAE è diffusa tra i siti, confrontiamo le due configurazioni all'interno di ciascuna stazione.

${evidence_station_change}

${figure_holdout_by_station}

**Figura 19.** Variazione del MAE per stazione. La numerosità è la stessa per i modelli confrontati all'interno di ogni gruppo.

Il grafico verifica quanto è diffuso tra i siti il beneficio osservato nel test complessivo. Ogni riga contiene il cerchio blu di Ridge e il rombo terracotta del boosting. L'etichetta <i>n</i> indica quanti target osservati contribuiscono al confronto. A sinistra della linea verticale il MAE diminuisce con le altre stazioni. Nel test qui riportato, tutti i rombi sono a sinistra dello zero e il punto di Ridge a Dingling è a destra.

| Stazione | Casi | Modello | MAE loc. | MAE altre | Δ MAE | RMSE loc. | RMSE altre |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${holdout_station_rows}

La tabella consente di quantificare questo caso. A **${ridge_worst_station}**, il Δ MAE di Ridge è **${ridge_worst_station_delta} µg/m<sup>3</sup>**. Le stazioni con più target osservati pesano di più nel MAE complessivo calcolato sui singoli casi.

**Il caso Dingling.** È l'unica stazione in cui Ridge peggiora con le altre stazioni (Δ MAE ${dingling_ridge_change} µg/m³), mentre il boosting migliora (${dingling_boosting_change}). Nello sviluppo ha la mediana del PM₂.₅ più bassa, ${dingling_median} µg/m³, e la correlazione media più bassa con le altre stazioni, ${dingling_correlation} (colonna «Mean r» del blocco nella sezione 1.6).

Nel test, aggiungendo le altre stazioni, il residuo medio di Ridge a Dingling passa da ${dingling_ridge_bias_local} a ${dingling_ridge_bias_network} µg/m³: il residuo è previsione meno osservazione, quindi la sovrastima media cresce.

Una possibile spiegazione è che le misure delle altre stazioni, in media più alte, spingano verso l'alto le previsioni di un sito più pulito. Per Ridge la sovrastima media cresce soprattutto nelle tre stazioni con la mediana più bassa: Dingling, Huairou e Changping. Huairou e Changping però migliorano comunque il MAE, pur avendo correlazioni simili (${huairou_correlation} e ${changping_correlation}). Queste caratteristiche quindi non bastano a spiegare il peggioramento: è un'ipotesi, non una causa dimostrata.

## 3.3 Variabilità del guadagno nel tempo

Per ogni target osservato calcoliamo la differenza tra l'errore assoluto con le altre stazioni e quello locale. La media di queste differenze è il **Δ MAE**. Per vedere quanto cambia il guadagno nel tempo, confrontiamo i Δ MAE dei quattro blocchi di validazione con quelli dei mesi di test.

${figure_period_variability}

**Figura 20.** Δ MAE su una scala comune per i blocchi di validazione e i mesi del test. La fascia azzurra sotto lo zero indica una riduzione del MAE con le altre stazioni.

Il confronto affiancato mostra se l'andamento osservato in validazione si ritrova nel periodo successivo. Nel pannello di sinistra ogni punto riguarda un blocco e un modello stimato prima di quel blocco. Nel pannello di destra ogni punto riguarda un mese del target e i modelli rimangono fissi. La scala verticale comune rende confrontabile la distanza dallo zero, mentre i due assi orizzontali usano unità temporali diverse. Entrambe le linee restano nella fascia del miglioramento anche nel test, con un'ampiezza che varia da un mese all'altro.

${figure_holdout_by_month}

**Figura 21.** Variazione del MAE per mese del target nel test.

La disposizione per righe isola i singoli mesi e affianca i due modelli per ciascuno, insieme alla numerosità dei target. Più un punto è a sinistra, maggiore è la riduzione del MAE in quel mese. La graduatoria cambia nel tempo. A dicembre 2016 il rombo del boosting è più a sinistra del cerchio di Ridge, mentre a febbraio 2017 il punto più a sinistra è quello di Ridge.

| Mese | Casi | Modello | MAE loc. | MAE altre | Δ MAE | RMSE loc. | RMSE altre |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${holdout_month_rows}

Il Δ MAE del boosting varia da **${boosting_best_month_delta} µg/m<sup>3</sup>** (${boosting_best_month}) a **${boosting_worst_month_delta} µg/m<sup>3</sup>** (${boosting_worst_month}). Le numerosità in tabella indicano quanto ciascun mese contribuisce al Δ MAE complessivo, che pesa allo stesso modo i singoli casi.

## 3.4 Errori per fascia di concentrazione

Separiamo i casi per concentrazione osservata per capire come si comportano i modelli negli episodi con PM₂.₅ più alto.

${evidence_band_change}

${figure_holdout_by_band}

**Figura 22.** Variazione del MAE per fascia di PM₂.₅ osservato. P90 = ${intensity_p90} e P99 = ${intensity_p99} µg/m³ sono stimati sui ${intensity_training} target di addestramento. Ogni punto mostra un confronto appaiato all'interno della fascia.

Il grafico risponde alla domanda se le altre stazioni aiutino anche quando le concentrazioni sono elevate. L'asse verticale divide i casi nelle tre fasce di concentrazione osservata, mentre quello orizzontale misura il Δ MAE. Per entrambi i modelli, il punto della fascia da P99 in su è più lontano dallo zero, sul lato della riduzione dell'errore. La numerosità accanto alla fascia mostra che questo risultato riguarda una porzione molto più piccola del test rispetto alla fascia sotto P90.

| Fascia | Casi | Modello | MAE loc. | MAE altre | Δ MAE | RMSE loc. | RMSE altre |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${holdout_band_rows}

${holdout_tail_note}

Le soglie derivano dai target di addestramento. La fascia più alta comprende le osservazioni del test a partire da P99, inclusi i valori uguali alla soglia. La sua quota nel test dipende quindi dalle concentrazioni apparse in quel periodo. Un Δ MAE favorevole nella coda può convivere con un errore assoluto ancora elevato. Per leggere la qualità delle previsioni nei picchi servono entrambi i numeri, insieme alla numerosità della fascia.

Le fasce vengono assegnate usando la concentrazione conosciuta dopo l'emissione. Per un'allerta operativa occorrerebbe specificare anche una soglia di intervento e confrontare gli allarmi emessi con gli episodi poi osservati, contando sia gli episodi mancati sia i falsi allarmi.

### Miglioramento percentuale e residuo per fascia

Il Δ MAE in microgrammi non basta per confrontare fasce con errori molto diversi: quattro microgrammi contano di più su un errore di 30 che su uno di 150. Il **miglioramento percentuale** è il Δ MAE diviso per il MAE locale della stessa fascia. Il **residuo medio** è la media di previsione meno osservazione: positivo indica sovrastima, negativo sottostima.

Per Ridge il guadagno più grande in microgrammi è nella fascia da P99 in su, ma in percentuale è il più piccolo: ${gain_share_ridge_high}, contro ${gain_share_ridge_low} sotto P90 e ${gain_share_ridge_mid} tra P90 e P99. Per il boosting la fascia da P99 in su resta la migliore anche in percentuale: ${gain_share_boosting_high}, contro ${gain_share_boosting_low} e ${gain_share_boosting_mid}. Sono tutti miglioramenti piccoli.

Il residuo medio cambia segno. Con le altre stazioni, sotto P90 i modelli sovrastimano in media (${band_bias_ridge_low} Ridge, ${band_bias_boosting_low} boosting), tra P90 e P99 sottostimano (${band_bias_ridge_mid} e ${band_bias_boosting_mid}) e da P99 in su sottostimano molto di più (${band_bias_ridge_high} e ${band_bias_boosting_high}). Le altre stazioni riducono di poco lo scarto medio, senza cambiare questo andamento. Va letto con cautela: le fasce dipendono dal valore osservato, e un modello che non riproduce tutte le oscillazioni tende per questo solo motivo a stare sopra i valori bassi e sotto quelli alti. All'emissione il valore osservato non si conosce, quindi questo segno non si può usare per correggere le previsioni.

### Sottostima dei picchi e uso come allerta

${holdout_tail_note} Nella fascia da P99 in su il residuo medio (previsto meno osservato) è **${peak_bias_ridge} µg/m³** per Ridge e **${peak_bias_boosting} µg/m³** per il boosting: entrambi sottostimano sistematicamente i picchi, di circa la stessa entità del MAE di quella fascia. Qui il boosting, migliore in media, ha un MAE peggiore di Ridge. Le cause plausibili, che non abbiamo verificato, sono la rarità di questi casi nell'addestramento e l'assenza tra gli ingressi di informazioni sull'evoluzione futura del meteo (una previsione di vento o di pioggia cambierebbe molto l'accumulo). Un albero di regressione prevede inoltre la media delle risposte nelle foglie e non può superare i valori che ha visto. **Con questi errori i modelli non sono adatti, da soli, a un sistema di allerta.** La fascia si assegna con la misura futura, che all'emissione non conosciamo: per valutare un allarme servirebbero una soglia, il conteggio degli episodi mancati e dei falsi allarmi.

Per stazione, aggiungere le altre riduce il MAE in **${ridge_improved_stations} siti su ${station_count}** con Ridge e in **${boosting_improved_stations} su ${station_count}** con il boosting. L'eccezione più sfavorevole per Ridge è **${ridge_worst_station}** (Δ MAE **${ridge_worst_station_delta} µg/m³**).

### Variabilità del Δ MAE con i modelli fissi

${evidence_uncertainty}

Il procedimento dipende dalla durata del blocco: blocchi corti trattano i giorni come più indipendenti, blocchi lunghi preservano una correlazione più estesa. Ripetiamo quindi il calcolo con tre durate (3, 7 e 14 giorni) e con 10.000 repliche. La tabella riporta il Δ MAE e l'intervallo percentile al 95% per ciascuna.

${interval_rows}

Con tutte e tre le durate gli intervalli di entrambi i modelli stanno sotto lo zero: nel periodo di test il segno del guadagno non dipende da pochi giorni. Gli intervalli non includono l'incertezza dovuta alla stima dei modelli, che qui sono fissi, né quella verso altri anni o altre stazioni. Dicono che il guadagno è stabile nei giorni osservati, non che sarà uguale in un altro inverno.

Il ricampionamento descrive la variabilità legata ai giorni osservati nel test. Il procedimento non ristima i modelli e gli intervalli si riferiscono alla differenza di MAE, sulla rete e sul periodo analizzati.

## 3.5 Perché l'errore nel test è più alto che in validazione

Tutti i metodi sbagliano di più nel test che in validazione, compresa la persistenza, che non stima alcun parametro. Questo indica che il cambio riguarda i dati e non i modelli. Confrontiamo le concentrazioni osservate nei due periodi, con la soglia ${intensity_p90} µg/m³ (P90 dell'addestramento finale).

| Periodo del target | Casi | Mediana | P90 | Casi ≥ ${intensity_p90} µg/m³ | MAE persistenza |
| :--- | ---: | ---: | ---: | ---: | ---: |
${period_shift_rows}

La validazione copre da gennaio ad agosto 2016 e il test da settembre 2016 a febbraio 2017: l'autunno e dicembre non compaiono mai in validazione. Nel test le concentrazioni elevate sono molto più frequenti e gli errori assoluti crescono con la concentrazione, come mostra la diagnostica dei residui. I punteggi di validazione non vanno quindi letti come stima dell'errore in autunno e inverno. La lettura è a posteriori e non separa l'effetto della stagione da quello del particolare anno.

# 4. Discussione e conclusioni

L'ultimo capitolo riunisce le evidenze per rispondere alla domanda iniziale. Distingue il risultato medio dai casi in cui il contributo delle altre stazioni cambia, chiarisce a quali dati e condizioni si applicano le conclusioni e indica quali verifiche servirebbero prima di interpretare il lavoro come uno strumento operativo.

### Risposta alla domanda

Per prevedere il PM<sub>2.5</sub> a **${horizon_hours} ore**, abbiamo confrontato due configurazioni a parità di modello e di casi. Nel test, aggiungendo mediana, intervallo interquartile e conteggio delle misure delle altre stazioni, la variazione relativa di MAE è **${holdout_ridge_relative_change} con Ridge** e **${holdout_boosting_relative_change} con il boosting**. Le stime sono coerenti con il segnale condiviso tra le stazioni osservato nello sviluppo. Il confronto misura il valore predittivo di questi ingressi. Per studiare il trasporto degli inquinanti tra aree servirebbe un disegno in grado di separarlo da fattori comuni come il meteo.

Sui casi comuni il boosting con le altre stazioni ottiene un MAE di **${holdout_boosting_network_common_mae} µg/m<sup>3</sup>**, rispetto a **${holdout_persistence_mae} µg/m<sup>3</sup>** della persistenza. Il confronto tra Ridge e boosting riguarda le rispettive procedure complete, compreso il trattamento dei valori mancanti. Per misurare il contributo delle sole interazioni tra variabili servirebbe un confronto dedicato. Il MAE sintetizza l'entità media degli errori. L'RMSE aggiunge un riscontro sugli errori grandi, come mostra la diversa variazione rilevata per il boosting in validazione e nel test.

### Interpretazione dei risultati

Il guadagno medio varia tra stazioni e fasce. A **${ridge_worst_station}**, il Δ MAE di Ridge è **${ridge_worst_station_delta} µg/m<sup>3</sup>**. ${holdout_tail_note} In validazione, la sola mediana delle altre stazioni riduce il MAE di **${ridge_median_gain} µg/m<sup>3</sup> con Ridge** e **${boosting_median_gain} µg/m<sup>3</sup> con il boosting**. Varia anche nel tempo: nei mesi di test il Δ MAE del boosting va da ${boosting_best_month_delta} a ${boosting_worst_month_delta} µg/m³. Tra i due modelli, il boosting ha l'errore complessivo più basso, mentre Ridge guadagna di più dalle altre stazioni (Δ MAE ${holdout_ridge_mae_change} contro ${holdout_boosting_mae_change}) ed è migliore nella fascia da P99 in su.

### Che cosa si può concludere: associazione, previsione e causalità

Distinguiamo tre affermazioni. **Associazione**: le stazioni hanno concentrazioni fortemente correlate, e questa è una proprietà osservata dei dati. **Capacità predittiva**: conoscere le altre stazioni all'ora di emissione riduce l'errore di previsione, in validazione e nel test, ed è ciò che questo studio misura. **Causalità**: i risultati non dimostrano che le concentrazioni di una stazione causino quelle di un'altra, né che si tratti di trasporto di inquinanti, perché meteo e fonti comuni possono produrre lo stesso segnale. Non permettono neppure di dire che cosa accadrebbe intervenendo sulle emissioni. La riduzione è inoltre piccola rispetto all'errore che resta: il segno del guadagno è sostenuto dagli intervalli, la sua utilità operativa no.

### Rilevanza pratica

Conviene distinguere tre piani. **La metrica:** nel test il MAE scende di circa 1–1,5 µg/m³ su errori di oltre 30. **L'evidenza statistica:** gli intervalli ottenuti ricampionando i giorni stanno sotto lo zero, quindi nel periodo osservato il segno del guadagno è stabile; questo non dice che il guadagno sia grande. **L'utilità operativa:** un MAE più basso non garantisce un sistema di allerta affidabile, perché i picchi restano sottostimati e non abbiamo valutato soglie di allarme.

### Limiti e possibili distorsioni

Le stime riguardano le **${station_count} stazioni osservate**, un orizzonte di ${horizon_hours} ore e il periodo di test. Le metriche coprono gli esempi con misura futura disponibile. Nel test la misura manca nel **${holdout_missing_value_share}** dei candidati. Se le assenze si concentrano in condizioni particolari, la loro esclusione può influire sulla stima dell'errore.

Durante il test prevediamo ore future negli stessi siti usati nello sviluppo. La prestazione in una stazione appena installata richiederebbe una verifica in cui quel sito fosse tenuto fuori dall'addestramento. Il confronto attuale risponde alla domanda posta per la rete osservata e documenta come cambia il guadagno al suo interno.

La disponibilità delle misure all'ora di emissione è un'ipotesi del protocollo. Per valutare l'uso in un sistema di allerta, un passo successivo sarebbe misurare i ritardi di disponibilità e verificare separatamente il comportamento delle previsioni negli episodi sopra soglia.

- **Un solo periodo di test**, di un autunno e un inverno. Il guadagno può cambiare in altri anni o stagioni.
- **Validazione incompleta sulle stagioni**: non contiene i mesi autunnali né dicembre (sezione 3.5).
- **Valori mancanti**: nel test manca la misura futura nel **${holdout_missing_value_share}** dei candidati. Non conosciamo le cause delle assenze e non possiamo assumere che siano casuali (sezione 1.4). Se si concentrano in condizioni particolari, per esempio durante gli episodi intensi, gli errori calcolati possono essere distorti. Il controllo sulle altre stazioni non mostra questo segnale, ma non copre tutti i casi.
- **Valori anomali**: conserviamo i picchi perché non risultano impossibili e quasi tutti sono sostenuti dalle misure vicine (sezione 1.6). Alcune misure molto alte restano senza sostegno e non sono state verificate con una fonte indipendente.
- **Picchi**: da P99 in su l'errore resta molto grande ed è quasi tutto sottostima (sezione 3.4), quindi i modelli non bastano da soli per un'allerta.
- **Stesse stazioni** in addestramento e test: non valutiamo una stazione nuova.
- **Disponibilità** delle misure all'ora di emissione assunta, senza ritardi di trasmissione.
- **Ritardi e ridondanza**: i ritardi 0, 1, 6 e 24 sono stati fissati prima dell'analisi. L'autocorrelazione sostiene 1 e 6 ma non mostra un picco a 24 ore, e non abbiamo confrontato altre combinazioni di ritardi. Gli ingressi sono molto correlati tra loro (sezione 1.6).
- **Modelli e ricerca**: ricerca degli iperparametri limitata a α e a tre parametri del boosting, addestramento sull'errore quadratico, nessuna previsione meteorologica tra gli ingressi, modelli non aggiornati durante i sei mesi di test, altri inquinanti non usati.
- **Ambito**: dati di Pechino dal 2013 al 2017, non trasferibili ad altre città o anni senza una nuova verifica.

### Sviluppi futuri

I passi successivi più vicini alla domanda sono una valutazione su più anni, un addestramento con perdita assoluta o quantile per i picchi, la misura dei ritardi di disponibilità delle stazioni e una soglia di allarme valutata con mancate segnalazioni e falsi allarmi.

### Come ricostruire i risultati

Il README riporta la sequenza completa per ricreare l'ambiente con <code>uv</code> e rigenerare gli output. Dalla cartella del progetto, ogni comando di analisi citato si esegue precedendolo con `uv run --locked pm25`. <code>config.toml</code> registra le impostazioni e i semi usati negli esperimenti.

Per risalire dai grafici alle singole previsioni si può partire da `outputs/analysis/holdout_predictions.csv.gz`. Le tabelle raggruppano quegli stessi casi per stazione, mese del target e fascia osservata. Il comando di generazione della relazione legge i risultati salvati dal progetto, così una revisione del testo o dell'impaginazione riutilizza le misure già calcolate.

# Riferimenti e uso dell'IA

Chen, S. (2017). *Beijing Multi-Site Air Quality*. UCI. [DOI 10.24432/C5RK5G](https://doi.org/10.24432/C5RK5G).<br>
scikit-learn. [Ridge](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html) e [gradient boosting a istogrammi](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html).

L'IA generativa ha supportato lo sviluppo e la verifica del codice, l'approfondimento metodologico e la redazione della relazione.
