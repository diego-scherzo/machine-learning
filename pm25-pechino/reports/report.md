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

## 1.2 Dati e controllo di qualità

Nel dataset [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G) ogni riga rappresenta un'ora di osservazione presso una stazione. Per costruire il target dobbiamo quindi poter individuare la riga della stessa stazione esattamente ${horizon_hours} ore dopo. La prima riga letta chiarisce la struttura. I campi di stazione e calendario identificano il record, `PM2.5` contiene la concentrazione e le ultime colonne includono le misure meteorologiche associate al sito.

${evidence_source_row}

Il comando `uv run --locked pm25 inspect-data` verifica l'archivio e che tutti i CSV abbiano la stessa intestazione. Il riepilogo `outputs/data_quality.json` registra **${row_count} righe e ${column_count} colonne per ${station_count} stazioni**, dal ${first_timestamp} al ${last_timestamp}. Il totale dà la dimensione del dataset. Per stabilire se ciascuna misura futura è associabile a una riga univoca, controlliamo anche ogni coppia di stazione e ora. Un duplicato renderebbe ambigua la scelta del target e un'ora assente interromperebbe il calendario.

Nel calendario risultano **${observed_station_hours} coppie presenti su ${expected_station_hours} attese**, con ${duplicate_station_hours} coppie duplicate, ${missing_station_hours} assenti e ${outside_station_hours} fuori calendario. Il dettaglio per sito mostra come si arriva a questo risultato. «Righe» conta i record letti e «Presenti» conta le ore attese effettivamente trovate.

${evidence_station_hours}

Possiamo così cercare il target per stazione e ora esatta. La copertura del calendario verifica la presenza della riga. La disponibilità del PM₂.₅ al suo interno richiede il controllo successivo. L'archivio ispezionato è `${evidence_archive}` e la sua impronta SHA-256 registrata è `${evidence_archive_digest}`.

### Valori mancanti

Passiamo dalle righe alle singole misure. Nel PM<sub>2.5</sub> troviamo **${target_missing_count} valori mancanti (${target_missing_share})**. Il campo `missing_by_column` distingue le marcature `NA` dai campi vuoti e usa come denominatore le righe lette. L'ora resta quindi identificabile anche quando manca la misura che serve per verificare la previsione.

| Colonna | `NA` | Vuoti | Totale | Quota |
| :--- | ---: | ---: | ---: | ---: |
${missing_table_rows}

La quota di ogni colonna usa come denominatore le righe presenti nel dataset. Una misura mancante e una riga assente hanno conseguenze diverse. Nel primo caso conosciamo l'ora e la stazione e possiamo ancora disporre di altre variabili della riga. Nel secondo manca l'intera osservazione che dovrebbe fornire il valore all'ora cercata.

## 1.3 Disegno sperimentale

Usiamo il periodo di sviluppo per le scelte sui dati e sui modelli. Riserviamo le misure dal **${test_start}** come target del test finale. Il campo `observation_split` del riepilogo di qualità registra quante righe del CSV cadono nei due periodi. Questo conteggio parte dall'ora della riga, mentre l'assegnazione di una previsione richiede l'ora della misura futura.

| Periodo | Prima ora osservata | Ultima ora osservata | Righe |
| :--- | :--- | :--- | ---: |
| Sviluppo | ${development_start} | ${development_end} | ${development_count} |
| Test finale | ${test_first_hour} | ${test_last_hour} | ${test_count} |

L'ora della misura da prevedere determina il periodo a cui appartiene ciascun esempio. Confrontiamo le misure locali con l'aggiunta di quelle delle altre stazioni, a parità di modello e istanti di valutazione. La metrica principale è il **${primary_metric}**.

All'interno dello sviluppo, ciascun blocco di validazione rappresenta un periodo futuro rispetto alle osservazioni usate per addestrare. I risultati di questi blocchi mostrano come si comportano le configurazioni prima del test. Il test rappresenta una verifica successiva, con gli stessi criteri di confronto e con le configurazioni già fissate. L'ordine temporale riproduce la sequenza operativa in cui si addestra sui dati disponibili e si prevedono misure future.

## 1.4 Dati mancanti nello sviluppo

Nello sviluppo mancano **${development_missing_count} misure su ${development_count} osservazioni (${development_missing_share})**. Questa quota può nascondere periodi con molte più assenze. Per verificare dove si concentrano, confrontiamo stazioni e mesi usando il totale delle righe di ciascun gruppo, anche nei mesi di durata diversa. In `outputs/data_quality.json`, il campo `development_pm25_missing` conserva i numeratori e i denominatori su cui si basano la tabella e la mappa.

| Confronto | Gruppo | Mancanti su righe | Quota |
| :--- | :--- | ---: | ---: |
${development_missing_rows}

${figure_station_missingness}

**Figura 1.** Quota di PM₂.₅ mancante per stazione e mese. I denominatori sono le righe della combinazione mostrata.

La mappa mostra dove si concentrano le assenze che il totale dello sviluppo riassume in un'unica quota. Lungo una riga si segue una stazione nel tempo. Lungo una colonna si confrontano le stazioni nello stesso mese. Le celle più scure indicano quote più alte. La più scura, per Aotizhongxin a dicembre 2014, corrisponde a **357 misure mancanti su 744**. La concentrazione in alcuni periodi aiuta a capire perché la disponibilità degli ingressi, e quindi la copertura della persistenza, può cambiare da un mese all'altro.

### Ore consecutive senza misura di PM₂.₅

Due mesi con la stessa quota di assenze possono avere interruzioni molto diverse. Per distinguerle, raggruppiamo per stazione le ore adiacenti con riga presente e PM<sub>2.5</sub> mancante. Un'ora con una misura disponibile o senza alcuna riga interrompe la sequenza. Il campo `development_pm25_runs` conserva il numero di sequenze per durata e le ore che contengono.

| Durata (ore) | Sequenze | Ore senza misura |
| :--- | ---: | ---: |
${missing_run_rows}

${missing_run_findings} La presenza di sequenze prolungate va considerata quando valuteremo se e per quanto tempo usare l'ultima misura disponibile.

Una quota mensile può derivare da assenze isolate o da molte ore consecutive. Nel secondo caso una misura abbastanza recente da rappresentare l'ora di emissione può mancare per più previsioni di seguito. Il conteggio per durata documenta questa differenza e aiuta a leggere la copertura della persistenza nella sezione 2.1.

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

| Dato | Osservate | Mancanti | Media | DS | Q1 | Mediana | Q3 | P99 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
${numeric_rows}

${figure_development_histograms}

**Figura 3.** Istogrammi delle misure di sviluppo e del target futuro. La frequenza è in scala logaritmica.

Gli istogrammi mostrano la forma delle distribuzioni dietro le statistiche della tabella. Ogni gradino conta le misure comprese in un intervallo dell'asse orizzontale, espresso nell'unità della variabile del pannello. Sull'asse verticale, passare da 10 a 100 ha la stessa altezza che passare da 100 a 1.000. Nel PM₂.₅ si vede una coda verso le concentrazioni elevate, coerente con una media superiore alla mediana. Nelle precipitazioni prevalgono invece le misure vicine a zero. La figura motiva il controllo separato delle code e aiuta a interpretare le differenze di scala tra gli ingressi.

L'asimmetria descrive lo sbilanciamento della distribuzione e la curtosi in eccesso aiuta a leggere il peso delle code. La regola IQR segnala i valori sotto Q1 − 1,5 × IQR o sopra Q3 + 1,5 × IQR. Per il PM₂.₅ la tabella rileva **${pm25_upper_iqr_cases} misure** sopra il limite superiore. Includiamo le misure valide perché i picchi fanno parte del problema di previsione.

| Dato | Min | P01 | P90 | Max | Asimmetria | Curtosi eccesso | Sotto IQR | Sopra IQR |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
${tail_rows}

${figure_station_boxplots}

**Figura 4.** Boxplot per stazione. I punti esterni ai baffi sono omessi dal disegno per rendere leggibili i quartili. Restano nel conteggio e negli istogrammi.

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

## 2.4 Regressione Ridge

Per misurare il contributo delle altre stazioni partiamo da un modello lineare. Ridge minimizza la somma degli errori quadratici più una penalità sui coefficienti <i>w</i><sub>j</sub>. La penalità frena i coefficienti grandi, che possono rendere instabile la stima quando più ingressi contengono informazioni simili.

Σ<sub>i</sub> (y<sub>i</sub> − ŷ<sub>i</sub>)² + α Σ<sub>j</sub> w<sub>j</sub>²

Il primo termine misura quanto le previsioni si discostano dai target di addestramento. Il secondo cresce con la grandezza dei coefficienti. Aumentare α rende più costoso ottenere una piccola riduzione dell'errore attraverso coefficienti molto grandi. Questo è rilevante quando ritardi locali e misure di altre stazioni contengono parte dello stesso segnale.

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

${figure_validation_mae_changes}

**Figura 9.** Δ MAE per blocco, con le impostazioni di riferimento.

Il grafico serve a verificare se il risultato medio di validazione si ritrova nei singoli blocchi. Sull'asse orizzontale compare la data di inizio del blocco. Ogni punto sotto la linea tratteggiata dello zero indica che l'errore è diminuito con le altre stazioni. Tutti i punti sono sotto zero. In Ridge la riduzione è più ampia nel primo blocco e si attenua nei successivi. Nel boosting il contributo maggiore si osserva nel blocco che inizia a marzo 2016.

${figure_validation_ablation}

**Figura 10.** MAE all'aggiunta della mediana e poi dell'intervallo interquartile e del conteggio. Le configurazioni sono addestrate sulle stesse righe di ciascun blocco. I due scarti misurano il contributo predittivo delle aggiunte in questa sequenza.

Il primo tratto scende più del secondo per entrambi i modelli. In termini di MAE, la sola mediana riduce l'errore di **${ridge_median_gain} µg/m³** in Ridge e **${boosting_median_gain} µg/m³** nel boosting. Il confronto a tre passi permette di distinguere questa riduzione dal contributo congiunto di IQR e conteggio, che aggiungiamo quando la mediana è già disponibile.

| Modello | Locale | + mediana | + tutti e tre | Δ primo passo | Δ secondo passo |
| :--- | ---: | ---: | ---: | ---: | ---: |
${ablation_rows}

Il secondo scarto della tabella misura il contributo congiunto di IQR e conteggio una volta inclusa la mediana. Il suo valore dipende dall'ordine in cui entrano le variabili.

${figure_validation_sensitivity}

**Figura 11.** Sensibilità del MAE di validazione alla penalità di Ridge e al limite di foglie per albero nel boosting. Ogni prova varia un parametro e riusa gli stessi blocchi per entrambe le configurazioni.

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

# 3. Valutazione sul test finale

Qui applichiamo una sola volta le configurazioni scelte in validazione al periodo tenuto da parte. Lo scopo è stimare come si comportano i modelli su dati successivi a quelli usati per svilupparli. Oltre agli errori complessivi, osserviamo residui e previsioni per capire dove gli scarti si concentrano e quanto il confronto varia tra stazioni, mesi e fasce di concentrazione.

Per valutare i target dal **${holdout_first_target}** al **${holdout_last_target}**, `evaluate-test` addestra soltanto sui target noti prima della prima emissione. In `outputs/holdout_evaluation.json` vediamo che la prima previsione è del **${holdout_first_forecast}** e l'ultimo target di addestramento del **${holdout_last_training_target}**. Questa differenza lascia **${holdout_training_rows} esempi** di addestramento e tiene fuori **${holdout_embargoed_targets} target osservati** a ridosso del confine.

Riaddestriamo una volta ogni configurazione di Ridge e boosting, con le impostazioni fissate in validazione. Durante il test i modelli restano fissi e ogni previsione usa solo le misure disponibili fino all'ora di emissione.

Tenere fissi i modelli permette di confrontare le prestazioni durante l'intero periodo con un'unica procedura di addestramento. Gli ingressi si aggiornano a ogni emissione, per esempio quando diventa disponibile la misura attuale di PM₂.₅. I coefficienti di Ridge e gli alberi del boosting provengono invece dall'addestramento precedente al test.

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

**Figura 12.** Osservato contro previsto per Ridge. La bisettrice indica una previsione uguale alla misura.

Per Ridge, la cella più popolata si trova appena sopra la diagonale in entrambi i pannelli. Corrisponde a misure osservate di circa 3–20 µg/m³ e a previsioni di circa 20–37 µg/m³. A destra, dove l'osservato è più alto, si vedono anche celle sotto la diagonale. Il grafico permette quindi di localizzare sovrastime e sottostime che la media dei residui riassume insieme.

${figure_holdout_boosting_predictions}

**Figura 13.** Osservato contro previsto per il boosting. Le figure di Ridge e boosting condividono assi, scala logaritmica dei conteggi e gli stessi ${holdout_observed} target.

Per il boosting, la cella più popolata è quella attraversata dalla diagonale in cui misure e previsioni ricadono entrambe fra circa 3 e 20 µg/m³. Le celle più chiare e più lontane dalla diagonale mostrano errori meno frequenti. Questa lettura aiuta a capire perché va affiancato il confronto per fasce della sezione 3.4. Una fitta concentrazione di casi a basso PM₂.₅ rende infatti meno visibili gli scarti durante i picchi.

${figure_holdout_residuals}

**Figura 14.** Distribuzione dei residui nel test. Ridge è in blu e il boosting in terracotta. La traccia tratteggiata indica la configurazione locale. La frequenza è in scala logaritmica.

L'istogramma passa dall'incrocio tra misura e previsione alla distribuzione dello scarto con segno. Lo zero separa le sottostime a sinistra dalle sovrastime a destra. In entrambi i modelli la frequenza è massima vicino a zero, mentre la coda delle sottostime si estende più di quella delle sovrastime. La scala logaritmica rende visibili questi eventi rari. I residui medi in tabella restano piccoli in confronto agli scarti estremi, perché aggregano errori di entrambi i segni.

### Previsioni negative nel test

I modelli di regressione possono restituire concentrazioni negative. La tabella riporta quante ne abbiamo osservate nei casi con target disponibile e il valore minimo di ciascuna configurazione.

| Metodo | Casi valutati | Previsioni negative | Minimo (µg/m³) |
| :--- | ---: | ---: | ---: |
${negative_test_rows}

La numerosità e il minimo rispondono a due domande diverse. La prima misura quante volte il modello produce un valore fisicamente impossibile, il secondo quantifica il caso negativo più estremo. Per interpretare entrambi occorre il numero di casi valutati. La verifica in validazione della sezione 2.6 mostra separatamente l'effetto sulle metriche di una correzione a zero.

## 3.2 Variabilità tra stazioni

Per verificare se la riduzione del MAE è diffusa tra i siti, confrontiamo le due configurazioni all'interno di ciascuna stazione.

${figure_holdout_by_station}

**Figura 15.** Variazione del MAE per stazione. La numerosità è la stessa per i modelli confrontati all'interno di ogni gruppo.

Il grafico verifica quanto è diffuso tra i siti il beneficio osservato nel test complessivo. Ogni riga contiene il cerchio blu di Ridge e il rombo terracotta del boosting. L'etichetta <i>n</i> indica quanti target osservati contribuiscono al confronto. A sinistra della linea verticale il MAE diminuisce con le altre stazioni. Nel test qui riportato, tutti i rombi sono a sinistra dello zero e il punto di Ridge a Dingling è a destra.

| Stazione | Casi | Modello | MAE loc. | MAE altre | Δ MAE | RMSE loc. | RMSE altre |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${holdout_station_rows}

La tabella consente di quantificare questo caso. A **${ridge_worst_station}**, il Δ MAE di Ridge è **${ridge_worst_station_delta} µg/m<sup>3</sup>**. Le stazioni con più target osservati pesano di più nel MAE complessivo calcolato sui singoli casi.

## 3.3 Variabilità del guadagno nel tempo

Per ogni target osservato calcoliamo la differenza tra l'errore assoluto con le altre stazioni e quello locale. La media di queste differenze è il **Δ MAE**. Per vedere quanto cambia il guadagno nel tempo, confrontiamo i Δ MAE dei quattro blocchi di validazione con quelli dei mesi di test.

${figure_period_variability}

**Figura 16.** Δ MAE su una scala comune per i blocchi di validazione e i mesi del test. La fascia azzurra sotto lo zero indica una riduzione del MAE con le altre stazioni.

Il confronto affiancato mostra se l'andamento osservato in validazione si ritrova nel periodo successivo. Nel pannello di sinistra ogni punto riguarda un blocco e un modello stimato prima di quel blocco. Nel pannello di destra ogni punto riguarda un mese del target e i modelli rimangono fissi. La scala verticale comune rende confrontabile la distanza dallo zero, mentre i due assi orizzontali usano unità temporali diverse. Entrambe le linee restano nella fascia del miglioramento anche nel test, con un'ampiezza che varia da un mese all'altro.

${figure_holdout_by_month}

**Figura 17.** Variazione del MAE per mese del target nel test.

La disposizione per righe isola i singoli mesi e affianca i due modelli per ciascuno, insieme alla numerosità dei target. Più un punto è a sinistra, maggiore è la riduzione del MAE in quel mese. La graduatoria cambia nel tempo. A dicembre 2016 il rombo del boosting è più a sinistra del cerchio di Ridge, mentre a febbraio 2017 il punto più a sinistra è quello di Ridge.

| Mese | Casi | Modello | MAE loc. | MAE altre | Δ MAE | RMSE loc. | RMSE altre |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${holdout_month_rows}

Il Δ MAE del boosting varia da **${boosting_best_month_delta} µg/m<sup>3</sup>** (${boosting_best_month}) a **${boosting_worst_month_delta} µg/m<sup>3</sup>** (${boosting_worst_month}). Le numerosità in tabella indicano quanto ciascun mese contribuisce al Δ MAE complessivo, che pesa allo stesso modo i singoli casi.

## 3.4 Errori per fascia di concentrazione

Separiamo i casi per concentrazione osservata per capire come si comportano i modelli negli episodi con PM₂.₅ più alto.

${figure_holdout_by_band}

**Figura 18.** Variazione del MAE per fascia di PM₂.₅ osservato. P90 = ${intensity_p90} e P99 = ${intensity_p99} µg/m³ sono stimati sui ${intensity_training} target di addestramento. Ogni punto mostra un confronto appaiato all'interno della fascia.

Il grafico risponde alla domanda se le altre stazioni aiutino anche quando le concentrazioni sono elevate. L'asse verticale divide i casi nelle tre fasce di concentrazione osservata, mentre quello orizzontale misura il Δ MAE. Per entrambi i modelli, il punto della fascia da P99 in su è più lontano dallo zero, sul lato della riduzione dell'errore. La numerosità accanto alla fascia mostra che questo risultato riguarda una porzione molto più piccola del test rispetto alla fascia sotto P90.

| Fascia | Casi | Modello | MAE loc. | MAE altre | Δ MAE | RMSE loc. | RMSE altre |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${holdout_band_rows}

${holdout_tail_note}

Le soglie derivano dai target di addestramento. La fascia più alta comprende le osservazioni del test a partire da P99, inclusi i valori uguali alla soglia. La sua quota nel test dipende quindi dalle concentrazioni apparse in quel periodo. Un Δ MAE favorevole nella coda può convivere con un errore assoluto ancora elevato. Per leggere la qualità delle previsioni nei picchi servono entrambi i numeri, insieme alla numerosità della fascia.

Le fasce vengono assegnate usando la concentrazione conosciuta dopo l'emissione. Per un'allerta operativa occorrerebbe specificare anche una soglia di intervento e confrontare gli allarmi emessi con gli episodi poi osservati, contando sia gli episodi mancati sia i falsi allarmi.

### Variabilità del Δ MAE con i modelli fissi

${evidence_uncertainty}

Il ricampionamento descrive la variabilità legata ai giorni osservati nel test. Il procedimento non ristima i modelli e gli intervalli si riferiscono alla differenza di MAE, sulla rete e sul periodo analizzati.

# 4. Discussione e conclusioni

L'ultimo capitolo riunisce le evidenze per rispondere alla domanda iniziale. Distingue il risultato medio dai casi in cui il contributo delle altre stazioni cambia, chiarisce a quali dati e condizioni si applicano le conclusioni e indica quali verifiche servirebbero prima di interpretare il lavoro come uno strumento operativo.

Per prevedere il PM<sub>2.5</sub> a **${horizon_hours} ore**, abbiamo confrontato due configurazioni a parità di modello e di casi. Nel test, aggiungendo mediana, intervallo interquartile e conteggio delle misure delle altre stazioni, la variazione relativa di MAE è **${holdout_ridge_relative_change} con Ridge** e **${holdout_boosting_relative_change} con il boosting**. Le stime sono coerenti con il segnale condiviso tra le stazioni osservato nello sviluppo. Il confronto misura il valore predittivo di questi ingressi. Per studiare il trasporto degli inquinanti tra aree servirebbe un disegno in grado di separarlo da fattori comuni come il meteo.

Sui casi comuni il boosting con le altre stazioni ottiene un MAE di **${holdout_boosting_network_common_mae} µg/m<sup>3</sup>**, rispetto a **${holdout_persistence_mae} µg/m<sup>3</sup>** della persistenza. Il confronto tra Ridge e boosting riguarda le rispettive procedure complete, compreso il trattamento dei valori mancanti. Per misurare il contributo delle sole interazioni tra variabili servirebbe un confronto dedicato. Il MAE sintetizza l'entità media degli errori. L'RMSE aggiunge un riscontro sugli errori grandi, come mostra la diversa variazione rilevata per il boosting in validazione e nel test.

Il guadagno medio varia tra stazioni e fasce. A **${ridge_worst_station}**, il Δ MAE di Ridge è **${ridge_worst_station_delta} µg/m<sup>3</sup>**. ${holdout_tail_note} In validazione, la sola mediana delle altre stazioni riduce il MAE di **${ridge_median_gain} µg/m<sup>3</sup> con Ridge** e **${boosting_median_gain} µg/m<sup>3</sup> con il boosting**.

Le stime riguardano le **${station_count} stazioni osservate**, un orizzonte di ${horizon_hours} ore e il periodo di test. Le metriche coprono gli esempi con misura futura disponibile. Nel test la misura manca nel **${holdout_missing_value_share}** dei candidati. Se le assenze si concentrano in condizioni particolari, la loro esclusione può influire sulla stima dell'errore.

Durante il test prevediamo ore future negli stessi siti usati nello sviluppo. La prestazione in una stazione appena installata richiederebbe una verifica in cui quel sito fosse tenuto fuori dall'addestramento. Il confronto attuale risponde alla domanda posta per la rete osservata e documenta come cambia il guadagno al suo interno.

La disponibilità delle misure all'ora di emissione è un'ipotesi del protocollo. Per valutare l'uso in un sistema di allerta, un passo successivo sarebbe misurare i ritardi di disponibilità e verificare separatamente il comportamento delle previsioni negli episodi sopra soglia.

Il README riporta la sequenza completa per ricreare l'ambiente con <code>uv</code> e rigenerare gli output. Dalla cartella del progetto, ogni comando di analisi citato si esegue precedendolo con `uv run --locked pm25`. <code>config.toml</code> registra le impostazioni e i semi usati negli esperimenti.

Per risalire dai grafici alle singole previsioni si può partire da `outputs/analysis/holdout_predictions.csv.gz`. Le tabelle raggruppano quegli stessi casi per stazione, mese del target e fascia osservata. Il comando di generazione della relazione legge i risultati salvati dal progetto, così una revisione del testo o dell'impaginazione riutilizza le misure già calcolate.

# Riferimenti e uso dell'IA

Chen, S. (2017). *Beijing Multi-Site Air Quality*. UCI. [DOI 10.24432/C5RK5G](https://doi.org/10.24432/C5RK5G).<br>
scikit-learn. [Ridge](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html) e [gradient boosting a istogrammi](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html).

L'IA generativa ha supportato lo sviluppo e la verifica del codice, l'approfondimento metodologico e la redazione della relazione.
