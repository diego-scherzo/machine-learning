# Introduzione

Ogni giorno una rete di stazioni registra la qualità dell'aria. Queste misure descrivono ciò che è accaduto, ma possono anche aiutarci a stimare che cosa succederà nelle ore successive. In questo progetto usiamo il **machine learning** per affrontare proprio questo passaggio: partiamo da esempi con misure note e chiediamo a un modello di imparare una relazione utile a prevedere una concentrazione futura.

Il caso di studio riguarda il PM₂.₅ nelle stazioni di Pechino. Per ogni stazione vogliamo stimare la concentrazione sei ore dopo l'ora in cui emettiamo la previsione. Confrontiamo due modi di descrivere ciò che il modello sa in quel momento: le sole misure locali e le stesse misure arricchite con informazioni provenienti dalle altre stazioni. La domanda non presume che più informazioni migliorino necessariamente la previsione: il loro contributo va misurato.

Il lavoro segue l'ordine in cui si svolge un'analisi, e la relazione lo ripercorre passo per passo: la domanda, i dati e la loro qualità, la divisione tra sviluppo e test, il target, l'esplorazione, il riferimento semplice, gli ingressi, la validazione, i modelli, le prove in validazione, il test e le conclusioni. In ogni passo diciamo perché serve, con la teoria di supporto, che cosa abbiamo fatto, quale output ha prodotto il codice, che cosa ci leggiamo e che cosa decidiamo.

Il progetto mostra così sia come si costruisce una previsione sia come si giudica la qualità delle evidenze ottenute. Una differenza di errore, da sola, non dimostra che le altre stazioni siano la causa del cambiamento né che il modello sia già pronto per un sistema di allerta. Alla fine esplicitiamo che cosa i risultati permettono di concludere e quali verifiche resterebbero necessarie.

# 1. La domanda dello studio

La domanda dello studio è: **come cambia l'errore nel prevedere il PM<sub>2.5</sub> a ${horizon_hours} ore quando aggiungiamo le misure delle altre stazioni, mantenendo uguali modello e protocollo?** Il confronto riguarda le stazioni già osservate e lascia aperto l'esito.

L'anticipo di ${horizon_hours} ore dà tempo per verificare un segnale e preparare una comunicazione in caso di picco. Si tratta di una regressione su serie temporali. All'ora di emissione prevediamo, per la stessa stazione, la concentrazione di PM<sub>2.5</sub> ${horizon_hours} ore dopo, espressa in µg/m<sup>3</sup>. Usiamo le misure disponibili fino all'emissione, assumendo che quelle di quell'ora siano già accessibili.

L'orizzonte è una scelta operativa fissata prima del confronto. Mantenerlo uguale per tutti i metodi consente di attribuire le differenze di errore agli ingressi e ai modelli messi a confronto, a parità di compito. La previsione restituisce una concentrazione continua. Per usarla in un'allerta servirebbe anche una regola che traduca la concentrazione prevista in una decisione.

La concentrazione di PM₂.₅ è caratterizzata da una dinamica spazio-temporale. Dal punto di vista temporale, le concentrazioni osservate nelle ore precedenti possono fornire informazioni utili sulla loro evoluzione futura. Dal punto di vista spaziale, stazioni differenti possono registrare fenomeni comuni di inquinamento, anche in relazione alle condizioni meteorologiche e ai processi di accumulo e dispersione degli inquinanti.

Queste considerazioni motivano l'utilizzo delle misure storiche locali, delle variabili meteorologiche e delle informazioni provenienti dalle altre stazioni. L'obiettivo è verificare sperimentalmente il contributo predittivo di queste ultime, senza attribuire alle associazioni osservate un significato causale.

Formalmente il problema è una **regressione**: l'uscita da prevedere è un numero continuo, la concentrazione di PM<sub>2.5</sub> in µg/m<sup>3</sup>, e non una classe. Ogni esempio è identificato da una stazione e da un'ora di emissione <i>t</i>. Gli ingressi sono le informazioni disponibili fino a <i>t</i>, il target è il PM<sub>2.5</sub> della stessa stazione all'ora <i>t</i> + ${horizon_hours}. Se volessimo prevedere l'evento «concentrazione sopra una soglia» dovremmo definire un'etichetta binaria o applicare una soglia alla previsione di regressione, e cambierebbero anche le metriche. In questo studio la soglia non entra nel compito: serve soltanto, più avanti, per descrivere gli episodi elevati.

Le variabili del dataset sono di tre tipi. Il **PM<sub>2.5</sub>** è sia la variabile da prevedere sia, con ritardi, un ingresso. Le **variabili meteorologiche** sono temperatura, pressione, punto di rugiada, precipitazioni, velocità del vento e direzione del vento. La direzione è una categoria senza ordine numerico, perché «nord» non è maggiore di «est». Il calendario (ora e mese) è ricavato dalla data. Il dataset contiene anche altri inquinanti: quali ingressi usare lo decidiamo quando li costruiamo (sezione 7).

**Che cosa decidiamo.** Il compito è una regressione a sei ore. Alla domanda si risponde confrontando, a parità di modello e di casi, gli ingressi locali con gli stessi ingressi arricchiti dalle altre stazioni.

# 2. Dati e controllo di qualità

Prima di costruire esempi di previsione dobbiamo sapere che cosa c'è nei file: quante righe, se per ogni stazione e ora ne esiste una e una sola, e quali misure mancano. Un duplicato renderebbe ambigua la risposta da prevedere e un'ora assente interromperebbe il calendario.

Nel dataset [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G) ogni riga rappresenta un'ora di osservazione presso una stazione. Per costruire il target dobbiamo quindi poter individuare la riga della stessa stazione esattamente ${horizon_hours} ore dopo. La prima riga letta dal codice chiarisce la struttura. I campi di stazione e calendario identificano il record, `PM2.5` contiene la concentrazione e le ultime colonne includono le misure meteorologiche associate al sito.

${evidence_source_row}

Il comando `uv run --locked pm25 inspect-data` verifica l'archivio e che tutti i CSV abbiano la stessa intestazione, poi salva il riepilogo in `outputs/data_quality.json`.

${evidence_overview}

Il totale dà la dimensione del dataset, ma non dice se le righe sono quelle giuste. Il periodo dei dati è noto, quindi possiamo contare le ore attese per ogni stazione e confrontarle con quelle presenti. «Rows» è il numero di righe del file, «Expected» le ore che dovrebbero esserci, «Observed» quelle presenti, «Dupl.keys» le ore ripetute, «Missing» quelle assenti e «Outside» quelle fuori dal calendario.

${evidence_station_hours}

Le ore attese e quelle presenti coincidono in tutte le **${station_count} stazioni**: **${observed_station_hours} coppie presenti su ${expected_station_hours} attese**, con ${duplicate_station_hours} duplicate, ${missing_station_hours} assenti e ${outside_station_hours} fuori calendario. Possiamo così cercare un valore per stazione e ora esatta. L'archivio ispezionato è `${evidence_archive}` e la sua impronta SHA-256 registrata è `${evidence_archive_digest}`.

Una riga può però esistere e avere la misura mancante. Contiamo quindi, colonna per colonna, le celle scritte come `NA` e quelle vuote.

${evidence_missing_columns}

Nel PM<sub>2.5</sub> troviamo **${target_missing_count} valori mancanti (${target_missing_share})**. Una misura mancante e una riga assente hanno conseguenze diverse. Nel primo caso conosciamo comunque stazione e ora e disponiamo delle altre variabili della riga. Nel secondo mancherebbe l'intera osservazione.

**Che cosa decidiamo.** La struttura permette di cercare i valori per stazione e ora. I mancanti vanno studiati a parte, e lo facciamo dopo aver separato il periodo di test.

# 3. Divisione tra sviluppo e test

Il test deve dire quanto bene un modello prevede dati che non ha mai visto. Se lo guardassimo mentre scegliamo come trattare i mancanti, quali ingressi usare o come configurare i modelli, le scelte si adatterebbero al test e l'errore finale sembrerebbe migliore del vero. Questo problema si chiama **data leakage**: informazione del futuro che entra nella costruzione del modello. Per questo dividiamo i dati prima di analizzarli, e li dividiamo in ordine di tempo, perché nella realtà si impara dal passato e si prevede il futuro.

${evidence_split}

Usiamo il periodo di sviluppo per le scelte sui dati e sui modelli. Riserviamo le misure dal **${test_start}** come target del test finale. Il campo `observation_split` del riepilogo di qualità registra quante righe del CSV cadono nei due periodi. Questo conteggio parte dall'ora della riga, mentre l'assegnazione di una previsione richiede l'ora della misura futura.

L'ora della misura da prevedere determina il periodo a cui appartiene ciascun esempio. Confrontiamo le misure locali con l'aggiunta di quelle delle altre stazioni, a parità di modello e istanti di valutazione. La metrica principale è il **${primary_metric}**.

**Che cosa decidiamo.** Il test va dal **${test_start}** in poi e non entra nell'addestramento né nella scelta delle impostazioni. Fino a quel punto usiamo il solo sviluppo.

## 3.1 Dove mancano le misure nello sviluppo

${evidence_dev_missing}

Nello sviluppo mancano **${development_missing_count} misure su ${development_count} osservazioni (${development_missing_share})**. Questa quota può nascondere periodi con molte più assenze. Per verificare dove si concentrano, confrontiamo stazioni e mesi usando il totale delle righe di ciascun gruppo, anche nei mesi di durata diversa. La mappa mostra ogni stazione in ogni mese.

${figure_station_missingness}

**Figura 1.** Quota di PM₂.₅ mancante per stazione e mese. I denominatori sono le righe della combinazione mostrata.

La mappa mostra dove si concentrano le assenze che il totale dello sviluppo riassume in un'unica quota. Lungo una riga si segue una stazione nel tempo. Lungo una colonna si confrontano le stazioni nello stesso mese. Le celle più scure indicano quote più alte. La più scura, per Aotizhongxin a dicembre 2014, corrisponde a **357 misure mancanti su 744**. La concentrazione in alcuni periodi aiuta a capire perché la disponibilità degli ingressi, e quindi la copertura della persistenza, può cambiare da un mese all'altro.

## 3.2 Ore consecutive senza misura

Due mesi con la stessa quota di assenze possono avere interruzioni molto diverse. Per distinguerle, raggruppiamo per stazione le ore adiacenti con riga presente e PM<sub>2.5</sub> mancante. Un'ora con una misura disponibile o senza alcuna riga interrompe la sequenza.

${evidence_runs}

${missing_run_findings} La presenza di sequenze prolungate va considerata quando valuteremo se e per quanto tempo usare l'ultima misura disponibile.

${figure_missing_runs}

**Figura 2.** Sequenze di ore consecutive senza PM₂.₅ nello sviluppo, raggruppate per durata. A sinistra quante sono, a destra quante ore coprono in totale.

Le interruzioni di una sola ora sono le più numerose, 1.459. Le 39 sequenze di almeno 24 ore, pochissime, coprono da sole 2.410 ore: contare le sequenze e contare le ore dà due quadri diversi.

Una quota mensile può derivare da assenze isolate o da molte ore consecutive. Nel secondo caso una misura abbastanza recente da rappresentare l'ora di emissione può mancare per più previsioni di seguito.

## 3.3 Che cosa sappiamo delle cause delle assenze

Il dataset non spiega perché una misura manca. Non c'è una colonna che distingua un guasto dello strumento da una manutenzione o da un problema di trasmissione, e non abbiamo altre fonti. **Non conosciamo quindi le cause delle assenze.**

Non possiamo nemmeno assumere che le assenze siano completamente casuali (in inglese *missing completely at random*), cioè che ogni misura abbia la stessa probabilità di mancare, qualunque siano la stazione, il periodo e il livello di inquinamento. I dati vanno nella direzione opposta: la quota di PM<sub>2.5</sub> mancante cambia molto da stazione a stazione e da mese a mese (Figura 1) e una parte delle assenze forma sequenze di ore consecutive (blocco precedente). Se le assenze fossero sparse a caso, ci aspetteremmo quote simili ovunque e sequenze quasi sempre brevi.

Resta ignoto se l'assenza dipenda dal valore stesso, per esempio se uno strumento si ferma più spesso quando la concentrazione è molto alta. Direttamente non si può controllare, perché la misura mancante non la vediamo. Un controllo indiretto, con quello che misurano le altre stazioni alla stessa ora, lo facciamo sui casi del test (sezione 11.11).

**Che cosa decidiamo.** Non inventiamo il PM<sub>2.5</sub> mancante quando è il valore da prevedere: gli esempi senza target non entrano nell'addestramento né nel calcolo dell'errore, e li contiamo a parte. Quando invece manca un ingresso, lo trattiamo nella preparazione dei dati per i modelli (sezione 9.2). Sono scelte pratiche e non assunzioni sulle cause.

# 4. Il target a sei ore

Ogni esempio ha bisogno della risposta giusta: il PM<sub>2.5</sub> della stessa stazione sei ore dopo. Per una previsione emessa all'ora <i>t</i>, `build-targets` cerca il PM<sub>2.5</sub> della stessa stazione esattamente **${horizon_hours} ore dopo**. Per ciascun esempio di sviluppo scrive la misura e il suo stato in `outputs/development_targets.csv.gz`.

${evidence_targets}

Il riepilogo `outputs/development_targets.json` distingue **${targets_available} misure disponibili** da **${target_missing_measurement} assenze di misura in righe presenti**. Questi ultimi esempi contano fra i candidati, ma non hanno una risposta da usare per addestrare o misurare l'errore.

Il confine tra sviluppo e test si applica all'**ora del target**. Ci sono **${target_crossings} emissioni** prima del confine la cui misura futura ricade già nel test. ${target_boundary_example}

Il codice esporta le misure del target di sviluppo e annota i casi mancanti. In questa fase il conteggio dei candidati al test usa le chiavi stazione-ora. Le misure future del test vengono lette durante la valutazione finale.

Il blocco seguente parte dalle osservazioni già raggruppate per stazione. Ogni giro del ciclo prende un'ora di emissione e calcola `target_time` aggiungendo l'orizzonte. La ricerca per ora esatta mantiene la distanza temporale anche quando un'osservazione manca nel calendario.

Il controllo su `calendar_end` conta le emissioni che porterebbero oltre la fine delle osservazioni. Il ramo relativo a `cutoff` conta i candidati al test e passa all'emissione successiva. Nello sviluppo, la ricerca nella serie separa i casi `missing_row`, `missing_value` e `available`. L'ultima parte del blocco scrive nel CSV la coppia di orari, il valore e lo stato, così i casi possono essere ricostruiti a partire dal file.

${code_target}

**Che cosa decidiamo.** L'assegnazione a sviluppo o test segue l'ora del target e non l'ora di emissione. Nessun esempio di sviluppo usa una risposta che cade nel test.

# 5. Esplorazione delle misure nello sviluppo

L'esplorazione serve a capire che cosa il modello dovrà prevedere e da quali informazioni potrà farlo: come cambiano i livelli nel tempo, che forma hanno le distribuzioni, quanto si somigliano le stazioni, quanto il presente somiglia al passato e se i valori estremi sono reali.

## 5.1 I livelli cambiano nel tempo

${evidence_exploration}

Nelle **${exploration_observed} misure disponibili** nello sviluppo, la mediana è **${exploration_median} µg/m<sup>3</sup>** e il 90° percentile è **${exploration_p90} µg/m<sup>3</sup>**. La mediana è il livello tipico. Il 90° percentile (P90) è il valore sotto cui cade il 90 per cento delle misure. Per verificare se cambiano nel tempo, `explore-data` li ricalcola entrambi per mese. In **${exploration_peak_month}** il P90 raggiunge **${exploration_peak_p90} µg/m<sup>3</sup>**. Un mese con questa coda può mettere alla prova il modello in condizioni diverse da quelle del resto dello sviluppo.

${monthly_figure}

**Figura 3.** Mediana e P90 mensili calcolati sulle misure di PM₂.₅ di tutte le stazioni.

Il grafico verifica quanto cambiano le concentrazioni da un periodo all'altro. A una stessa data, la linea blu mostra il livello tipico del mese e la linea tratteggiata terracotta indica il livello raggiunto nella parte alta della distribuzione. Dove la distanza fra le linee aumenta, le concentrazioni alte si allontanano dal livello tipico. Il massimo del P90 mensile segnalato sopra coincide con un mese in cui questa distanza è ampia. La validazione a blocchi permette di vedere come si comportano i modelli in periodi con distribuzioni diverse.

## 5.2 Distribuzioni, code e differenze tra stazioni

Per capire che cosa nasconde la mediana, `analyze-data` conta i valori disponibili per ciascuna variabile e ne descrive centro e coda in `outputs/analysis/development_diagnostics.json`. Leggiamo i quartili assieme al P99 per riconoscere una coda di concentrazioni elevate. Temperatura e punto di rugiada sono in °C, pressione in hPa, precipitazioni in mm e velocità del vento in m/s.

| Dato | Osservate | Mancanti | Distinti | Media | DS | Q1 | Mediana | Q3 | P99 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
${numeric_rows}

La colonna *Distinti* è la **cardinalità** di ogni variabile: quanti valori diversi compaiono tra quelli osservati, senza contare i mancanti. Serve a capire che tipo di variabile abbiamo davanti. Il PM<sub>2.5</sub> ha ${distinct_pm25} valori distinti su ${exploration_observed} misure: molti valori si ripetono, il che indica una risoluzione di misura limitata. Precipitazioni (${distinct_rain}) e velocità del vento (${distinct_wspm}) ne hanno meno delle altre variabili meteorologiche, temperatura (${distinct_temp}), pressione (${distinct_pres}) e punto di rugiada (${distinct_dewp}). Le categorie sono ${wind_categories} per la direzione del vento, mancanti esclusi, e ${station_count} per la stazione. Nessuna variabile è costante, quindi ognuna può portare informazione.

${figure_development_histograms}

**Figura 4.** Istogrammi delle misure di sviluppo e del target futuro. La frequenza è in scala logaritmica.

Gli istogrammi mostrano la forma delle distribuzioni dietro le statistiche della tabella. Ogni gradino conta le misure comprese in un intervallo dell'asse orizzontale, espresso nell'unità della variabile del pannello. Sull'asse verticale, passare da 10 a 100 ha la stessa altezza che passare da 100 a 1.000. Nel PM₂.₅ si vede una coda verso le concentrazioni elevate, coerente con una media superiore alla mediana. Nelle precipitazioni prevalgono invece le misure vicine a zero. La figura motiva il controllo separato delle code e aiuta a interpretare le differenze di scala tra gli ingressi.

L'asimmetria descrive lo sbilanciamento della distribuzione e la curtosi in eccesso aiuta a leggere il peso delle code. La regola IQR segnala i valori sotto Q1 − 1,5 × IQR o sopra Q3 + 1,5 × IQR.

| Dato | Min | P01 | P90 | Max | Asimmetria | Curtosi eccesso | Sotto IQR | Sopra IQR |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
${tail_rows}

Per il PM₂.₅ la tabella rileva **${pm25_upper_iqr_cases} misure** sopra il limite superiore. Prima di decidere se conservarle, verifichiamo più avanti se sono valori validi o errori (sezione 5.6).

${figure_station_boxplots}

**Figura 5.** Boxplot per stazione. I punti esterni ai baffi sono omessi dal disegno per rendere leggibili i quartili. Restano nel conteggio e negli istogrammi.

${evidence_stations}

Nel blocco, «Mean r» è la media delle correlazioni di Pearson tra la stazione e ciascuna delle altre undici.

Il boxplot mostra quanto le distribuzioni delle singole stazioni differiscono dietro l'istogramma complessivo. La tacca terracotta indica la mediana, mentre la scatola da Q1 a Q3 contiene il 50% centrale delle misure. Usando la stessa scala orizzontale, si vede che a Dingling la mediana è **41 µg/m³** e la scatola è più stretta di quella di Dongsi, dove la mediana è **60 µg/m³**. Le differenze di livello e dispersione motivano il confronto per stazione nel test finale (sezione 11.8).

## 5.3 La direzione del vento

Contiamo la frequenza delle direzioni del vento per descrivere come sono distribuite le categorie di questa variabile, usata come ingresso in entrambe le configurazioni.

Le sigle rappresentano direzioni. Assegnare loro interi secondo l'ordine alfabetico introdurrebbe una distanza numerica priva del significato che serve al modello. Per questo la tratteremo come categoria.

${evidence_wind}

${figure_wind_frequencies}

**Figura 6.** Frequenze delle direzioni del vento nello sviluppo. Le misure mancanti sono conteggiate a parte.

Il grafico a barre mostra la disponibilità delle categorie di vento che il modello dovrà rappresentare. La barra più alta è quella di NE, con **34.581 righe**. La barra terracotta raccoglie le **812 righe senza direzione registrata**. La sua presenza rende visibile il gruppo di osservazioni a cui daremo una categoria dedicata.

## 5.4 Le stazioni si muovono insieme

Per ogni coppia calcoliamo la correlazione di Pearson sulle ore in cui entrambe le stazioni hanno una misura disponibile. Ogni coefficiente usa quindi il proprio insieme di ore in comune.

Un coefficiente positivo elevato indica che, nelle ore comuni, le due serie tendono ad avere valori alti e bassi insieme rispetto ai rispettivi livelli medi. Due serie possono mostrare questo comportamento anche con livelli medi diversi.

${figure_station_correlations}

**Figura 7.** Correlazioni di Pearson tra stazioni. Il triangolo inferiore mostra ciascuna coppia una volta, usando le ore in cui entrambe le stazioni hanno una misura.

Incrociando una riga e una colonna si legge il valore per una coppia precisa. Le tonalità più scure corrispondono ai coefficienti più vicini a 1. La scala cromatica è concentrata sui valori positivi osservati, così rimangono distinguibili anche differenze piccole. ${station_associations}

Queste associazioni motivano la prova con le misure delle altre stazioni. Una correlazione forte significa però anche che la misura locale contiene già parte della stessa informazione: se resti un guadagno si può sapere solo confrontando le previsioni. Guardiamo intanto come il valore futuro dipende dalla misura locale e dalla mediana delle altre stazioni, cioè il valore centrale delle loro misure alla stessa ora.

${evidence_bivariate}

${figure_development_associations}

**Figura 8.** PM₂.₅ futuro rispetto alla misura locale e alla mediana delle altre stazioni all'emissione. Entrambi i pannelli usano gli stessi **${development_pair_count} casi completi**. Il colore indica la frequenza per cella in scala logaritmica.

Il grafico passa dall'accordo tra stazioni alla relazione con il target a ${horizon_hours} ore. Ogni cella conta i casi con un valore all'emissione e un target futuro nei due intervalli indicati dagli assi. Nei due pannelli cambiano soltanto gli ingressi sull'asse orizzontale, mentre casi e scala cromatica sono comuni. In entrambi la zona più scura è in basso a sinistra, dove sia l'ingresso sia il target hanno concentrazioni basse.

Seguendo una colonna attorno a 200 µg/m³, si osservano target distribuiti sia sopra sia sotto quel livello. Questa dispersione mostra quanto può variare il PM₂.₅ futuro anche quando si parte dalla stessa fascia di concentrazione. Servono quindi altre informazioni, tra cui le misure delle ore precedenti e la meteorologia.

## 5.5 Il presente somiglia al passato

Un ritardo è il valore di alcune ore prima. I ritardi che useremo come ingressi (0, 1, 6 e 24 ore) sono stati fissati in partenza. Per vedere che cosa dicono i dati, calcoliamo l'**autocorrelazione**: la correlazione di Pearson tra il PM<sub>2.5</sub> all'ora <i>t</i> e quello della stessa stazione all'ora <i>t</i> − <i>k</i>, dove <i>k</i> è il ritardo. Un valore vicino a 1 significa che l'ora passata somiglia molto a quella attuale, un valore vicino a 0 che non c'è più una relazione lineare. La calcoliamo per ciascuna delle dodici stazioni, da 0 a 48 ore, solo sui dati di sviluppo e solo sulle ore in cui entrambe le misure sono disponibili (`analyze-data`, campo `autocorrelation`).

${figure_pm25_autocorrelation}

**Figura 9.** Autocorrelazione del PM₂.₅ nello sviluppo, da 0 a 48 ore. Ogni linea blu è una stazione, la linea arancione è la media delle stazioni e le linee tratteggiate segnano i ritardi usati come ingressi (1, 6 e 24 ore).

**Come leggere il grafico.** L'asse orizzontale è il ritardo in ore e quello verticale l'autocorrelazione. Le dodici linee blu quasi si sovrappongono: stazioni diverse hanno lo stesso andamento. La curva parte da 1 al ritardo 0 e scende in modo regolare. Più la curva è alta a un certo ritardo, più la misura di quell'ora passata somiglia a quella attuale.

${evidence_autocorrelation}

- **1 ora (${acf_lag1}).** L'ora precedente è quasi uguale a quella attuale. Il ritardo 1 aggiunge al ritardo 0 soprattutto l'informazione sulla direzione della variazione, cioè se la concentrazione sale o scende.
- **6 ore (${acf_lag6}).** È l'orizzonte di previsione. Il livello attuale è un buon riferimento ma non basta: il quadrato di questo coefficiente indica che la relazione lineare con il valore di sei ore dopo spiega circa il ${acf_lag6_variance_share} della variabilità, quindi resta spazio per gli altri ingressi.
- **12 ore (${acf_lag12}).** La relazione si indebolisce in fretta.
- **24 ore (${acf_lag24}).** La relazione è moderata e non c'è un picco: la curva passa da ${acf_lag23} a 23 ore a ${acf_lag24} a 24 ore e ${acf_lag25} a 25 ore, quindi continua a scendere senza risalire. Con un ciclo giornaliero marcato ci aspetteremmo una piccola risalita intorno alle 24 ore. Qui non si vede, forse perché la serie è dominata da episodi di inquinamento che durano più giorni, ma è un'interpretazione che non abbiamo verificato. Il ritardo 24 è quindi motivato dall'idea di un ciclo giornaliero e non da questo grafico, e non abbiamo provato a toglierlo per misurarne il contributo.
- **48 ore (${acf_lag48}).** Dopo due giorni la relazione è debole. È coerente con la scelta di fermarsi a 24 ore, ma non abbiamo provato ritardi più lunghi.

I ritardi erano stati scelti prima di calcolare questa curva: l'autocorrelazione li sostiene, chiaramente per 1 e 6 ore e solo in parte per 24, ma non li ha determinati. Misura inoltre soltanto relazioni lineari, sul PM<sub>2.5</sub> grezzo che include stagioni ed episodi. Per scegliere i ritardi servirebbe confrontare le combinazioni in validazione, cosa che non abbiamo fatto.

## 5.6 Valori anomali validi e non validi

Un valore anomalo (*outlier*) è lontano dagli altri, ma non per questo è sbagliato. Distinguiamo due casi. Un **anomalo valido** è un valore insolito ma reale, per esempio la concentrazione durante un forte episodio di inquinamento: contiene informazione e va conservato. Un **anomalo non valido** nasce da un errore, come un guasto dello strumento, una trascrizione sbagliata o un codice speciale, e andrebbe corretto o escluso. La regola IQR segnala i valori insoliti ma non decide in quale dei due casi siamo. Facciamo due controlli.

**1. Valori fisicamente impossibili.** Contiamo le concentrazioni nulle o negative, le precipitazioni o velocità del vento negative e i punti di rugiada superiori alla temperatura. Il totale è **${impossible_total}** casi.

**2. Valori sostenuti dalle misure vicine.** Un picco reale lascia traccia: il PM<sub>2.5</sub> cambia gradualmente da un'ora all'altra (autocorrelazione ${acf_lag1} a un'ora) e le stazioni sono correlate tra loro. Un errore isolato, invece, comparirebbe in una sola stazione e in una sola ora. Per ogni misura sopra una soglia controlliamo quindi se, nell'ora precedente della stessa stazione o nella mediana delle altre stazioni alla stessa ora, compare un valore almeno pari al limite IQR.

${evidence_extremes}

Il massimo, **${extreme_max_value} µg/m<sup>3</sup>** a ${extreme_max_station} il ${extreme_max_time}, ha ${extreme_max_previous} µg/m<sup>3</sup> nell'ora precedente e ${extreme_max_others} µg/m<sup>3</sup> come mediana delle altre stazioni: non è un valore isolato. È però un numero tondo e potrebbe essere anche un limite di registrazione. Non abbiamo una fonte per verificarlo.

**Decisione.** Conserviamo i picchi per tre ragioni. Non troviamo valori impossibili. Quasi tutte le misure più alte sono sostenute dall'ora precedente o dalle altre stazioni. Infine il compito comprende gli episodi intensi: toglierli renderebbe la valutazione più facile e meno rappresentativa. Restano ${extreme_limit_unsupported} misure di almeno ${extreme_limit} µg/m<sup>3</sup> e ${extreme_above_unsupported} sopra il limite IQR senza questo sostegno. Non possiamo dire se siano errori. Le conserviamo perché non abbiamo una prova contraria e sono poche rispetto alle ${exploration_observed} misure, ma non abbiamo misurato il loro effetto sui risultati. Il controllo ha un limite: un errore che colpisse più stazioni o più ore consecutive passerebbe inosservato, e una verifica indipendente richiederebbe una fonte esterna. Come sbagliano i modelli sui picchi è discusso nella sezione 11.10.

**Che cosa decidiamo.** I livelli cambiano molto tra i periodi, quindi la valutazione va fatta su più blocchi di tempo. Le altre stazioni e le ore precedenti contengono informazione utile. I picchi sono compatibili con episodi reali e restano nei dati.

# 6. Il riferimento di persistenza e le metriche

Un errore da solo non dice se un modello è buono. Serve un riferimento semplice, che ogni modello deve battere, e serve dire come misuriamo l'errore.

Per prevedere il PM<sub>2.5</sub> a **${horizon_hours} ore**, la persistenza usa la misura della stessa stazione all'ora di emissione. È un riferimento senza parametri da stimare. La misuriamo sui blocchi cronologici di sviluppo, cioè periodi successivi dello sviluppo (sezione 8), assegnando ogni esempio al blocco in cui cade l'ora del target.

La persistenza risponde alla domanda operativa «quanto sbaglieremmo mantenendo per altre ${horizon_hours} ore la concentrazione misurata all'emissione?». La copertura è quindi la quota dei target osservati per cui è disponibile anche quella misura.

**Perché la persistenza e non un riferimento stagionale.** Per dati orari, un riferimento stagionale userebbe il valore di ventiquattro ore prima del target, cioè il ciclo di un giorno. Noi però dobbiamo prevedere sei ore avanti, e la misura dell'ora di emissione è sei ore prima del target: è più vicina al target e contiene l'informazione più recente. Il **riferimento stagionale** guarda invece a ventiquattro ore prima del target, quindi a diciotto ore prima dell'emissione. Se i dati avessero un ciclo giornaliero forte, il **riferimento stagionale** potrebbe essere competitivo, ed è per questo che lo consideriamo un'alternativa seria. Non l'abbiamo però misurato, quindi non possiamo dire che sia peggiore. La nostra scelta è motivata, non un risultato: la persistenza è la regola più semplice e usa la misura più recente disponibile.

Su un insieme di <i>n</i> casi valutabili, indichiamo con <i>e</i><sub>i</sub> = ŷ<sub>i</sub> − <i>y</i><sub>i</sub> il residuo della previsione <i>i</i>. Usiamo il valore assoluto per misurare la distanza dalla misura futura e il quadrato per dare più peso agli scarti grandi.

MAE = (1/<i>n</i>) Σ<sub>i</sub> |<i>e</i><sub>i</sub>|

RMSE = √[(1/<i>n</i>) Σ<sub>i</sub> <i>e</i><sub>i</sub><sup>2</sup>]

Entrambe le metriche sono in µg/m<sup>3</sup>. Il MAE risponde direttamente alla domanda sull'entità media dell'errore orario. Nel calcolo dell'RMSE, raddoppiare lo scarto di un singolo caso quadruplica il suo contributo prima della radice. Per questo leggiamo le due misure insieme quando i picchi di inquinamento possono generare errori molto grandi.

`evaluate-persistence` applica il riferimento a tutto lo sviluppo e conta a parte le ore in cui la misura di partenza manca.

${evidence_baseline}

Il riepilogo di `evaluate-persistence` separa i **${persistence_observed} target osservati** dalle **${persistence_scored} previsioni valutabili (${persistence_coverage})**. Nei restanti ${persistence_missing_origin} casi manca la misura di partenza. Questa differenza definisce il sottoinsieme su cui includiamo la persistenza nel confronto.

Su questi casi il riferimento raggiunge **MAE ${persistence_mae} µg/m<sup>3</sup>** e **RMSE ${persistence_rmse} µg/m<sup>3</sup>**, aggregando gli errori delle singole previsioni. Il confronto comune verifica se i modelli riescono a fare meglio della misura più recente sulle stesse ore. Il confronto fra i soli modelli include anche le ore senza misura locale all'emissione.

**Che cosa decidiamo.** La metrica principale è il MAE, affiancato dall'RMSE. La persistenza si confronta con gli altri metodi solo sui casi in cui tutti hanno una previsione.

# 7. Gli ingressi e la tabella di analisi

Per misurare il contributo della rete, `build-features` mantiene gli stessi **${feature_rows} esempi di sviluppo** in entrambe le configurazioni. In `outputs/development_features.csv.gz` ogni riga conserva stazione, ora di emissione e target. Alle colonne locali affianchiamo le tre variabili di rete, così possiamo cambiare gli ingressi mantenendo fisso il compito.

Il comando che costruisce gli ingressi stampa le righe condivise, il numero di variabili delle due versioni e, per ogni colonna, quanti valori mancano.

${evidence_feature_summary}

- **Configurazione locale (${local_feature_count} variabili).** Usiamo il PM<sub>2.5</sub> locale con ritardi di ${feature_lags} ore. Il ritardo zero è la misura all'emissione. Ora del giorno e mese sono codificati con seno e coseno per rappresentarne il ciclo. Aggiungiamo temperatura, pressione, punto di rugiada, precipitazioni, velocità e direzione del vento misurati all'emissione.

- **Configurazione con le altre stazioni (${network_feature_count} variabili).** Alle variabili locali aggiungiamo mediana, intervallo interquartile e numero di misure di PM<sub>2.5</sub> disponibili nelle altre stazioni alla stessa ora. Il conteggio indica quante stazioni contribuiscono al riepilogo. Per calcolare l'intervallo interquartile richiediamo almeno due misure.

I ritardi hanno come riferimento l'ora di emissione. Il ritardo di sei ore legge <i>t</i> − 6, mentre la misura da prevedere è a <i>t</i> + 6. La codifica con seno e coseno conserva inoltre la vicinanza di ore come le 23 e le 0 dopo il cambio di giorno. Lo stesso criterio rappresenta dicembre e gennaio come mesi consecutivi.

**Perché proprio questi ritardi.** I ritardi sono 0, 1, 6 e 24 ore e ciascuno ha un ruolo. Il ritardo 0 è il livello attuale, lo stesso numero usato dalla persistenza. Il ritardo 1 descrive la variazione recente, cioè se la concentrazione sta salendo o scendendo. Il ritardo 6 copre una durata pari all'orizzonte e dice che cosa è successo nell'intervallo di tempo che dobbiamo prevedere. Il ritardo 24 riprende la stessa ora del giorno precedente, nell'ipotesi che esista un ciclo giornaliero. L'autocorrelazione della sezione 5.5 sostiene i ritardi 1 e 6, ma non mostra un picco a 24 ore: il contributo del ritardo 24 resta da verificare. È una storia locale compatta: tenerla piccola rende più semplice attribuire alle tre variabili di rete le differenze di errore. Non abbiamo provato altre combinazioni di ritardi, quindi non possiamo dire che questa sia la migliore.

Nel riepilogo delle altre stazioni la mediana descrive il livello centrale e l'IQR quanto sono disperse le concentrazioni. Il conteggio distingue, per esempio, una mediana ottenuta da una sola centralina da una calcolata su molte misure. La stazione per cui emettiamo la previsione contribuisce già agli ingressi locali ed è esclusa da questo riepilogo.

**Perché tre riepiloghi e non undici colonne.** Il modello è unico per tutte le stazioni, e le «altre undici» cambiano secondo la stazione da prevedere: una stessa colonna indicherebbe centraline diverse da un esempio all'altro. Mediana, IQR e conteggio hanno invece sempre lo stesso significato, restano calcolabili quando qualche stazione non ha la misura e aggiungono solo tre ingressi. Il prezzo è che perdiamo l'informazione su quale stazione ha misurato che cosa, per esempio quella sopravento. Non abbiamo provato le colonne separate.

**Perché non gli altri inquinanti.** Il dataset contiene anche PM₁₀, SO₂, NO₂, CO e O₃. Non li usiamo perché la domanda riguarda un solo cambiamento: aggiungere il PM₂.₅ delle altre stazioni. Con più variabili il confronto sarebbe più ampio, e dovremmo aggiungerle a entrambe le configurazioni. È una scelta di perimetro e non un risultato: non abbiamo verificato se quegli inquinanti ridurrebbero l'errore.

## 7.1 La tabella di analisi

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

Il target viene aggiunto da `build-targets` (sezione 4) e le feature da `build-features`. Il risultato è `outputs/development_features.csv.gz`, con **${feature_rows} righe**, di cui ${targets_available} con il target disponibile. I CSV originali non vengono modificati e non salviamo un unico CSV unito: la ABT è un file derivato. Per il test la stessa struttura è costruita con le stesse definizioni al momento della valutazione finale (sezione 11). Una riga può avere feature mancanti. Un target mancante, invece, esclude l'esempio dall'addestramento e dal calcolo dell'errore.

L'allineamento per ora esatta lascia vuoto un ritardo quando manca la misura corrispondente. `outputs/development_features.json` quantifica queste celle e mostra anche le assenze nel riepilogo di rete. La tabella indica a quali ingressi dovrà essere applicato un trattamento.

Nel file degli ingressi i valori mancanti conservano un campo vuoto e la direzione del vento resta testuale.

**Traccia di un esempio reale.** Affianchiamo la prima riga del CSV, mostrata nella sezione 2, alla riga corrispondente nei due file derivati. Le celle vuote dei ritardi rimangono tali fino alla trasformazione del modello. Inseriamo il valore futuro nella colonna del target e usiamo come ingressi soltanto i valori all'emissione o precedenti. Le concentrazioni sono in µg/m³.

${evidence_development_record}

## 7.2 Quanta informazione si ripete tra gli ingressi

Per capire quanta informazione si ripete tra gli ingressi, calcoliamo la correlazione di Pearson tra le **${correlation_feature_count} feature numeriche** della configurazione con le altre stazioni: le quattro di calendario, i quattro ritardi del PM<sub>2.5</sub>, le cinque misure meteorologiche numeriche e le tre variabili di rete. La direzione del vento è una categoria e non entra. Usiamo i ${correlation_rows} esempi di sviluppo con il target disponibile e ogni coefficiente usa le righe in cui entrambe le variabili sono presenti. Non entra nessun dato del test.

${evidence_correlations}

${figure_feature_correlations}

**Figura 10.** Correlazioni di Pearson tra le feature numeriche dello sviluppo (triangolo inferiore). Il blu indica una correlazione positiva e l'arancione una negativa. «Rete» indica le variabili calcolate sulle altre stazioni.

**Come leggere il grafico.** Incrociando una riga e una colonna si legge il coefficiente della coppia. Le celle più scure, blu o arancioni, sono le coppie con una relazione lineare forte: due variabili con |r| vicino a 1 portano quasi la stessa informazione. Le celle chiare indicano una relazione lineare debole. Le coppie con |r| almeno 0,7 sono ${correlation_strong_count} su ${correlation_pair_count}.

Le coppie forti formano due gruppi. Il primo riguarda il PM<sub>2.5</sub>: i ritardi sono correlati tra loro (r = ${correlation_lag0_lag1} tra ritardo 0 e ritardo 1) e con la mediana delle altre stazioni (r = ${correlation_lag0_median} con il ritardo 0). Il secondo riguarda la stagione: temperatura, punto di rugiada, pressione e coseno del mese si muovono insieme durante l'anno.

**Che cosa significa.** Quando più ingressi portano informazione simile si parla di **multicollinearità**. In un modello lineare i coefficienti di variabili molto correlate diventano instabili: piccole variazioni nei dati possono cambiarli molto, e il singolo coefficiente è difficile da interpretare, anche se le previsioni possono restare stabili. Ne teniamo conto quando scegliamo i modelli (sezione 9.1).

La correlazione elevata tra la mediana delle altre stazioni e il ritardo 0 dice che la rete porta in gran parte la stessa informazione della misura locale. È coerente con un miglioramento dell'errore contenuto, ma non abbiamo testato questa spiegazione separatamente. Il coefficiente di Pearson misura soltanto relazioni lineari e non dice nulla sulla causalità.

**Che cosa decidiamo.** Due configurazioni sulle stesse righe: ${local_feature_count} ingressi locali, oppure gli stessi più tre riepiloghi delle altre stazioni, per un totale di ${network_feature_count}.

# 8. La validazione cronologica

Per confrontare scelte diverse senza toccare il test dividiamo lo sviluppo in quattro blocchi di validazione, che iniziano a gennaio, marzo, maggio e luglio 2016. Ogni blocco è trattato come se fosse futuro.

Per capire il vincolo, pensiamo alla prima previsione di gennaio. Il primo target del blocco è a mezzanotte del primo gennaio 2016, quindi la sua previsione parte il 31 dicembre alle 18, sei ore prima. Il modello può usare solo risposte il cui valore era già noto alle 18 del 31 dicembre. Un confine fissato a mezzanotte lascerebbe entrare valori delle ultime ore del 31 dicembre, che a quell'ora erano ancora futuri. Per questo fissiamo il confine sull'ora di emissione effettiva.

Se mescolassimo le righe a caso, ore vicine finirebbero sia nell'addestramento sia nella validazione. Due ore vicine hanno ingressi in comune e concentrazioni simili, quindi il modello vedrebbe in anticipo quasi la risposta. La validazione cronologica evita questo problema, e la stessa regola temporale vale per tutti i modelli e per entrambe le configurazioni.

${figure_protocol_timeline}

**Figura 11.** Il protocollo nel tempo. In azzurro il periodo di addestramento, in rosso mattone i quattro blocchi di validazione, in verde il test. La linea tratteggiata è l'inizio del test.

Ogni riga del disegno è un addestramento: il tratto colorato che segue la parte azzurra è il periodo su cui il modello viene valutato. L'ultima riga è il test.

I blocchi di addestramento si espandono nel tempo. Quando si passa al blocco successivo, possono entrare nell'addestramento anche target di precedenti blocchi di validazione, una volta trascorsa la loro ora di osservazione. Ogni validazione usa un intervallo distinto definito dalle date del target.

La funzione `iter_chronological_folds` produce per ogni blocco le maschere delle righe da addestrare e da valutare. In `validation`, un esempio entra se ha un target disponibile compreso fra l'inizio del blocco incluso e la fine esclusa. Il codice cerca poi la prima ora di emissione delle previsioni di quel blocco. La soglia `train_before` è il minimo fra questa ora e l'inizio del blocco. La maschera `train` ammette solo target anteriori a tale soglia. Il conteggio `embargoed` rende visibili i target osservati che questa regola tiene fuori a ridosso del confine.

${code_folds}

**Che cosa decidiamo.** Ogni modello si addestra solo con risposte già note alla prima emissione del blocco, e l'addestramento si allarga da un blocco al successivo.

# 9. I modelli

## 9.1 Quali modelli e perché

La dispensa presenta più famiglie di modelli. Il nostro problema è una regressione tabellare su centinaia di migliaia di righe, e per questo si potevano usare: la regressione lineare e la sua versione regolarizzata (nella dispensa, sezioni 7.1 e 10.3), l'albero di regressione (5.3–5.4), la foresta casuale e il bagging (5.5, 10.2), i k vicini per regressione (6.2–6.3), la macchina a vettori di supporto per regressione, SVR (7.5, 10.2), la regressione con funzioni di base e interazioni (7.3, 10.3) e le reti neurali, anche ricorrenti (capitoli 12–14). Non erano applicabili alla regressione la regressione logistica (7.4), le SVM di classificazione e ID3 (5.1), che servono per classi, e neppure PCA, kernel PCA e le mappe dei dati (3.4, 3.5, 4.1), che sono tecniche non supervisionate e non producono una previsione. Per usarli in un disegno a classi dovremmo definire un evento, per esempio il superamento di una soglia.

**Il criterio di scelta.** La domanda dello studio riguarda gli ingressi: cambia qualcosa se aggiungiamo le altre stazioni, a parità di modello? Per rispondere servono pochi modelli ben motivati e con ipotesi diverse, perché se il vantaggio compare con tutti non dipende da una sola famiglia. Per questo non facciamo una gara fra tutti i candidati.

**I tre modelli che usiamo.**

| Modello | Come funziona | Perché lo usiamo |
| :--- | :--- | :--- |
| Ridge | Somma pesata degli ingressi, con una penalità sui pesi grandi | È il riferimento lineare, leggibile, adatto a ingressi molto correlati |
| Random Forest | Media di molti alberi costruiti indipendentemente l'uno dall'altro | Coglie soglie e interazioni riducendo l'instabilità del singolo albero |
| Gradient boosting | Alberi costruiti in sequenza, ciascuno corregge gli errori dei precedenti | Coglie soglie e interazioni concentrandosi su ciò che resta da spiegare |

Ridge è lineare. La foresta e il boosting usano entrambi gli alberi ma li combinano in modo opposto, in parallelo nel primo caso e in sequenza nel secondo. Se la rete aiuta con tutti e tre, il risultato non dipende da un'unica famiglia di modelli. Le differenze di livello tra i modelli riguardano le procedure complete, compreso il trattamento dei valori mancanti, e non vanno attribuite a una sola caratteristica.

**Perché non gli altri.**

| Modello | Motivo dell'esclusione |
| :--- | :--- |
| Regressione lineare senza penalità (OLS) | Con questi dati la penalità di Ridge incide pochissimo (sezione 10.5): ci aspettiamo risultati molto vicini |
| Lasso | Serve soprattutto a scartare ingressi; i nostri sono pochi e scelti uno per uno |
| Elastic Net | Combina le penalità di Ridge e Lasso; non abbiamo il bisogno di selezione che la giustificherebbe |
| Regressione con funzioni di base e interazioni | Soglie e interazioni andrebbero scritte a mano; gli alberi le trovano da soli (7.3, 10.3) |
| Albero singolo | Varianza alta e prestazioni in genere inferiori a foreste e boosting (5.4–5.5) |
| Bagging di alberi | La Random Forest è la sua variante che rende gli alberi più diversi (5.5) |
| k vicini | Dipende da distanza e scala; con vento a categorie e centinaia di migliaia di righe è costoso e poco robusto (6.1, 6.6) |
| SVR con kernel | Il costo cresce più che linearmente con le righe e a questa scala è poco pratico; con kernel lineare sarebbe vicino a Ridge |
| Reti neurali | Richiedono molta messa a punto e sono meno leggibili; una rete ricorrente cambierebbe il disegno, perché i ritardi scelti da noi diventerebbero sequenze apprese (capitoli 12–15) |
| Regressione logistica, SVM di classificazione | Prevedono classi, non una concentrazione |

**Limite da dichiarare.** I modelli esclusi non li abbiamo addestrati: la loro esclusione è una motivazione teorica e pratica, non un risultato.

**Perdita e metrica.** I modelli sono addestrati con la perdita quadratica e valutati con il MAE. La perdita definisce che cosa il modello ottimizza quando impara, la metrica che cosa misuriamo sui dati successivi. Una perdita assoluta o quantile sarebbe più coerente con il MAE ed è tra i passi successivi.

**Iperparametri.** Sono le impostazioni che non si stimano dai dati di addestramento: α per Ridge; numero di alberi, variabili per divisione e righe per foglia per la foresta; tasso di apprendimento, foglie e iterazioni per il boosting. Per Ridge e boosting partiamo dai valori predefiniti di scikit-learn. Per la foresta i predefiniti userebbero tutte le variabili a ogni divisione e foglie con una sola riga: ne usiamo un terzo, così gli alberi sono diversi tra loro, e almeno 20 righe per foglia, per non inseguire singole ore. Le impostazioni sono uguali per le due configurazioni e per tutti i blocchi, perché la domanda riguarda gli ingressi a parità di modello. La sezione 10.5 confronta quelle di Ridge e boosting con una ricerca sui blocchi di validazione.

## 9.2 La preparazione degli ingressi per Ridge

Il modello lineare lavora solo con numeri e non accetta valori mancanti. Sostituiamo i mancanti numerici con la mediana della rispettiva colonna. Poi centriamo e scaliamo le variabili numeriche per far sì che la penalizzazione di Ridge sia applicata a variabili su scale confrontabili. Codifichiamo la direzione del vento con una colonna binaria per categoria e rappresentiamo le direzioni mancanti con una categoria dedicata.

**Perché la mediana e non la media.** La mediana è il valore centrale dei dati ordinati. Pochi valori molto alti, come nei picchi di inquinamento, spostano la media ma quasi non spostano la mediana. Per questo come valore di riempimento usiamo la mediana, che rappresenta meglio un'ora tipica quando la distribuzione ha una coda lunga.

La standardizzazione sottrae la media e divide per la deviazione standard stimate per ciascun ingresso numerico dopo l'imputazione. Un coefficiente della regressione può così essere riferito alla variazione di un'unità standardizzata. Poiché Ridge penalizza il quadrato dei coefficienti, la scelta della scala incide sulla penalizzazione effettiva di ogni ingresso.

La funzione `make_preprocessor` riceve i nomi delle colonne della configurazione e prepara due trasformazioni. `numeric` definisce in sequenza l'imputazione e la standardizzazione. `categorical` gestisce la direzione del vento con una categoria per le assenze e un indicatore per ciascuna categoria appresa. `ColumnTransformer` riunisce i due gruppi. Le statistiche e le categorie vengono apprese al momento di `fit`, sulle righe del blocco di addestramento.

${code_preprocessor}

Per ogni blocco stimiamo questi parametri sulle sole righe di addestramento con target osservato. Usiamo soltanto i target disponibili **prima della prima emissione del blocco di validazione**. Nel primo blocco la prima emissione è il **${first_preprocess_issue}** e l'ultimo target usato per stimare le trasformazioni è del **${first_preprocess_last_label}**. Questa regola tiene fuori ${first_preprocess_gap} target osservati a ridosso del confine. La mediana di addestramento del PM<sub>2.5</sub> locale all'emissione è **${first_preprocess_median} µg/m<sup>3</sup>**.

${evidence_preprocessing}

`audit-preprocessing` registra insieme le numerosità temporali e lo stato delle celle prima e dopo la trasformazione. Il controllo dà zero ingressi non finiti per entrambe le configurazioni in ogni blocco e conferma che il confronto mantiene le stesse righe.

Lo zero dopo la trasformazione indica che gli ingressi prodotti per Ridge sono tutti finiti. La tabella documenta l'effetto sulle variabili in ingresso. L'errore di previsione si calcola in seguito, usando le misure effettivamente osservate come target.

Il limite di questo riempimento è che, durante una lunga interruzione, la mediana indica il livello tipico e non quanto è alta davvero la concentrazione in quel momento. Non abbiamo provato altre strategie, come riportare avanti l'ultima misura o aggiungere una colonna che segnala l'assenza. La Random Forest e il boosting, invece, accettano i valori numerici mancanti così come sono.

## 9.3 Regressione Ridge

Per misurare il contributo delle altre stazioni partiamo da un modello lineare. Ridge minimizza la somma degli errori quadratici più una penalità sui coefficienti <i>w</i><sub>j</sub>. La penalità frena i coefficienti grandi, che possono rendere instabile la stima quando più ingressi contengono informazioni simili.

Σ<sub>i</sub> (y<sub>i</sub> − ŷ<sub>i</sub>)² + α Σ<sub>j</sub> w<sub>j</sub>²

Il primo termine misura quanto le previsioni si discostano dai target di addestramento. Il secondo cresce con la grandezza dei coefficienti. Aumentare α rende più costoso ottenere una piccola riduzione dell'errore attraverso coefficienti molto grandi. Questo è rilevante quando ritardi locali e misure di altre stazioni contengono parte dello stesso segnale. La matrice di correlazione della sezione 7.2 mostra che accade: la mediana delle altre stazioni e il ritardo 0 hanno r = ${correlation_lag0_median}.

**Il compromesso tra bias e varianza.** La varianza indica quanto il modello cambierebbe se lo stimassimo su dati di addestramento diversi. Il bias è l'errore sistematico di un modello troppo vincolato. Aumentando α i coefficienti si riducono: la varianza scende e il bias cresce. Con α = 0 non c'è penalità.

**Perché Ridge e non le alternative lineari.** La regressione lineare ordinaria (OLS, minimi quadrati) minimizza solo gli errori quadratici. Ridge aggiunge la penalità L2, sui quadrati dei coefficienti. Lasso usa la penalità L1, sui valori assoluti, e può portare alcuni coefficienti esattamente a zero, cioè escludere ingressi. Elastic Net combina le due. Scegliamo Ridge perché gli ingressi sono pochi, scelti da noi e correlati tra loro: vogliamo ridurre i coefficienti instabili, non selezionare variabili. Quanto la penalità incida sull'errore lo misura la ricerca su α della sezione 10.5. OLS, Lasso ed Elastic Net non li abbiamo addestrati: la scelta è motivata dalla teoria.

Fissiamo **α = ${ridge_alpha}** per entrambe le configurazioni prima del confronto. In ogni blocco stimiamo di nuovo trasformazioni e coefficienti sulle stesse righe di addestramento. La differenza Δ MAE è il MAE con le altre stazioni meno quello locale, in µg/m<sup>3</sup>. Calcoliamo gli scarti prima di arrotondare.

La funzione `fit_ridge` costruisce la pipeline e ne stima trasformazioni e coefficienti usando soltanto le righe di addestramento. Restituisce una funzione di previsione che riapplica la stessa pipeline sia alle righe di addestramento, per misurare l'adattamento, sia alle righe del blocco successivo, per misurare l'errore fuori campione. Aggiungere le tre colonne di rete cambia gli ingressi della pipeline.

${code_ridge}

## 9.4 Random Forest

Un albero di regressione divide i dati con domande del tipo «la misura locale è sotto 80?» e, in ogni gruppo finale, detto foglia, prevede la media delle risposte. Un albero solo cambia molto se cambiano un po' i dati: ha una **varianza alta**. La Random Forest costruisce <i>B</i> alberi e ne fa la media.

<i>F</i>(<i>x</i>) = (1/<i>B</i>) Σ<sub>b</sub> <i>h</i><sub>b</sub>(<i>x</i>)

Ogni albero <i>h</i><sub>b</sub> viene addestrato su un campione di righe estratto con ripetizione, detto **bootstrap**, e a ogni divisione sceglie solo fra un sottoinsieme casuale delle variabili. Così gli alberi sbagliano in modo diverso tra loro e la media riduce la varianza (dispensa, 5.5 e 10.2).

Fissiamo **${forest_trees} alberi**, **un terzo delle variabili** a ogni divisione e almeno **${forest_leaf_rows} righe per foglia**, con un seme casuale fisso perché rieseguendo si ottengano gli stessi numeri. La direzione del vento diventa una colonna 0/1 per categoria, come per Ridge. I valori numerici mancanti restano tali: a ogni divisione l'albero sceglie da quale parte mandarli.

La funzione `fit_forest` stima la codifica del vento e gli alberi sulle sole righe di addestramento e restituisce la funzione di previsione.

${code_forest}

## 9.5 Gradient boosting a istogrammi

Un modello ad alberi può apprendere relazioni non lineari. Nel gradient boosting con perdita quadratica, ogni albero <i>h</i><sub>m</sub> impara a correggere i residui del modello corrente.

<i>F</i><sub>m</sub>(<i>x</i>) = <i>F</i><sub>m−1</sub>(<i>x</i>) + η <i>h</i><sub>m</sub>(<i>x</i>)

L'albero aggiunto al passo <i>m</i> stima una correzione che può cambiare a seconda degli ingressi. Il tasso di apprendimento η determina la frazione di quella correzione che entra nella previsione aggiornata. Il numero massimo di foglie limita quante regioni distinte può rappresentare ciascun albero.

La variante a istogrammi raggruppa i valori numerici in intervalli per valutare le soglie. Gli alberi gestiscono i mancanti e trattano la direzione del vento come categoria. Prevediamo anche i **${persistence_missing_origin} casi** senza PM<sub>2.5</sub> locale all'emissione.

Fissiamo **${boosting_rounds} iterazioni**, **η = ${boosting_learning_rate}** e al massimo **${boosting_leaves} foglie per albero**. Il numero fisso di iterazioni evita la partizione casuale per l'arresto anticipato. Usiamo le stesse righe di Ridge.

La funzione `fit_boosting` apprende le categorie del vento e gli alberi dalle righe di addestramento. La funzione di previsione restituita riusa lo stesso tipo categorico e gli stessi alberi quando viene chiamata sul train o sulla validazione. Con `categorical_features="from_dtype"` il modello riconosce la colonna dichiarata categorica. La perdita quadratica guida l'addestramento e `early_stopping=False` mantiene fisso il numero di iterazioni.

${code_boosting}

# 10. La validazione: risultati e prove

Ora addestriamo i modelli sui blocchi cronologici e leggiamo quanto cambiano gli errori aggiungendo le altre stazioni. Poi mettiamo alla prova il risultato: l'errore sull'addestramento, il contributo dei singoli ingressi, le impostazioni e le previsioni impossibili.

## 10.1 Il confronto sui quattro blocchi

Chiamiamo **Δ MAE** il MAE con le altre stazioni meno il MAE locale, in µg/m<sup>3</sup>, calcolato prima di arrotondare. Un valore sotto zero indica una riduzione dell'errore. Ecco l'output dei tre comandi di valutazione.

${evidence_ridge_validation}

${evidence_forest_validation}

${evidence_boosting_validation}

Il Δ MAE è sotto zero in tutti i blocchi per tutti e tre i modelli: sull'insieme dei **${ridge_validation_rows} casi** vale **${ridge_mae_change} µg/m<sup>3</sup>** per Ridge, **${forest_mae_change}** per la Random Forest e, per il boosting, quanto stampa il suo blocco. Nel boosting però l'RMSE varia di **${boosting_rmse_change} µg/m<sup>3</sup>**: l'errore medio scende, mentre gli scarti grandi non migliorano. Sui **${ridge_common_rows} casi comuni** alla persistenza, Ridge locale differisce da essa di **${ridge_local_vs_persistence} µg/m<sup>3</sup>** e Ridge con le altre stazioni di **${ridge_network_vs_persistence} µg/m<sup>3</sup>**: senza la rete il modello lineare fa peggio della regola semplice. La foresta la batte già con gli ingressi locali. Il boosting con la rete, a **${boosting_network_common_mae} µg/m<sup>3</sup>** contro **${persistence_mae}**, è il migliore.

## 10.2 Addestramento contro validazione

Per distinguere quanto bene il modello si adatta ai dati che ha visto da come prevede nei periodi successivi, calcoliamo il MAE su entrambi gli insiemi. In ciascun blocco e per ogni configurazione, `evaluate-ridge`, `evaluate-forest` ed `evaluate-boosting` stimano il modello una volta sulle righe di addestramento e lo usano per prevedere su entrambe le partizioni. I punteggi sono nelle righe «Training MAE» dei tre blocchi di output qui sopra.

${figure_training_validation}

**Figura 12.** MAE di addestramento (cerchio vuoto) e di validazione (cerchio pieno) per i tre modelli, con e senza le altre stazioni.

La lunghezza di ogni segmento è il divario tra i due errori, e la posizione del cerchio pieno rispetto a quello vuoto ne dice il verso.

Per Ridge e boosting il MAE di validazione complessivo è inferiore a quello di addestramento; per la Random Forest è superiore. Le righe di addestramento contate sono **${training_row_uses}**, perché una riga che ricorre in più finestre conta ogni volta. La foresta ha alberi profondi, che riproducono molto bene i dati visti: il suo errore di addestramento è il più basso dei tre e il divario si vede soprattutto nei primi due blocchi. Anche il riepilogo del boosting nasconde un cambio di segno: il suo MAE aumenta passando dall'addestramento ai primi due blocchi di validazione, poi diminuisce negli ultimi due. Ridge ha un MAE di validazione più basso dell'addestramento in tutti i blocchi.

La persistenza, che non stima parametri, registra anch'essa errori più bassi negli ultimi due blocchi (sezione 6). Questo mostra che l'errore può cambiare da un periodo all'altro anche per una regola fissa. Il divario osservato tra train e validazione combina la capacità di adattamento del modello con la diversa composizione temporale dei campioni. Per giudicare la generalizzazione consideriamo quindi anche i singoli blocchi e il test finale.

## 10.3 Quali ingressi producono il guadagno

Quanta parte del guadagno dipende da quali ingressi? Per rispondere, `analyze-validation` riusa gli stessi **${ridge_validation_rows} target** e aggiunge le variabili di rete in due tappe: prima la sola mediana, poi l'intervallo interquartile e il conteggio.

Questo tipo di prova si chiama **studio di ablazione** (ablation study): si aggiunge o si toglie un gruppo di ingressi, tenendo fissi modello e casi, per vedere quanto contribuisce. È diverso dall'analisi di sensibilità, che tiene fissi gli ingressi e varia un iperparametro per vedere se il risultato cambia, e dall'ottimizzazione degli iperparametri, che cerca il valore con l'errore più basso.

| Modello | Locale | + mediana | + tutti e tre | Δ primo passo | Δ secondo passo |
| :--- | ---: | ---: | ---: | ---: | ---: |
${ablation_rows}

La sola mediana riduce l'errore di **${ridge_median_gain} µg/m³** in Ridge, di **${forest_median_gain} µg/m³** nella Random Forest e di **${boosting_median_gain} µg/m³** nel boosting: è la parte maggiore del guadagno. Il secondo scarto della tabella misura il contributo congiunto di IQR e conteggio una volta inclusa la mediana. Il suo valore dipende dall'ordine in cui entrano le variabili.

${figure_ablation_steps}

**Figura 13.** MAE di validazione aggiungendo gli ingressi di rete in due tappe. Ogni pannello ha la propria scala verticale.

Le scale verticali sono diverse, quindi tra un pannello e l'altro si confrontano i numeri scritti sui punti e non le altezze.

L'ablazione dice quanto vale aggiungere le misure di rete riaddestrando il modello. Resta una seconda domanda: a quali ingressi si appoggia il modello già stimato? La misuriamo con l'**importanza per permutazione** (permutation importance). Sui casi di validazione rimescoliamo a caso i valori di un ingresso tra le righe dello stesso blocco, così il legame tra quell'ingresso e il target si rompe, e ricalcoliamo il MAE senza riaddestrare. Più il MAE sale, più le previsioni dipendevano da quell'ingresso. `analyze-importance` lo fa per i modelli con le altre stazioni, ripete il rimescolamento cinque volte e riporta l'aumento medio. Oltre ai singoli ingressi rimescoliamo quattro famiglie intere: il PM₂.₅ della stazione (i ritardi), le altre stazioni (mediana, IQR e conteggio), il meteo e il calendario.

${evidence_importance}

${figure_permutation_importance}

**Figura 14.** Aumento del MAE di validazione quando un ingresso, o una famiglia di ingressi, viene rimescolato. Barre più lunghe indicano che il modello si appoggia di più a quell'ingresso.

Le due famiglie di PM₂.₅ sono le più importanti. Rimescolando le altre stazioni il MAE sale di 9,98 µg/m³ in Ridge, 10,10 nella foresta e 9,29 nel boosting; rimescolando i ritardi della stazione sale di 7,85, 9,84 e 7,73. Il meteo viene dopo e il calendario pesa poco. Tra i singoli ingressi spiccano la mediana delle altre stazioni e il PM₂.₅ all'ora di emissione (ritardo zero).

Questi aumenti sono molto più grandi del guadagno di circa 1 µg/m³ visto nell'ablazione, e non c'è contraddizione. Nell'ablazione il modello viene riaddestrato senza la rete e recupera buona parte dell'informazione dagli altri ingressi. Qui il modello resta quello stimato con la rete e riceve valori sbagliati.

Due avvertenze. In Ridge rimescolare il solo ritardo zero pesa più che rimescolare tutti i ritardi insieme (12,98 contro 7,85): la nostra interpretazione è che il rimescolamento di un solo ritardo crei righe in cui la misura attuale è incompatibile con quelle delle ore precedenti. Per questo gli aumenti non si sommano e gli ingressi molto correlati vanno letti per famiglie. Inoltre l'importanza descrive come il modello usa gli ingressi, non che cosa causa il PM₂.₅.

## 10.4 Quanto dipende dalle impostazioni

${figure_validation_sensitivity}

**Figura 15.** Sensibilità del MAE di validazione alla penalità di Ridge e al limite di foglie per albero nel boosting. Ogni prova varia un parametro e riusa gli stessi blocchi per entrambe le configurazioni.

Il grafico verifica se il vantaggio degli ingressi di rete resta visibile al variare della complessità del modello. In ciascun pannello si leggono le due tracce alla stessa impostazione. La distanza verticale fra la linea tratteggiata locale e quella continua con le altre stazioni misura lo scarto di MAE. Le ordinate dei due pannelli hanno scale diverse. Conviene quindi leggere i valori sull'asse prima di confrontare l'ampiezza delle variazioni fra Ridge e boosting.

Per Ridge, le penalità provate lasciano quasi invariato il Δ MAE complessivo. Nel boosting il vantaggio degli ingressi di rete resta visibile con i diversi limiti di foglie, pur cambiando di entità. Le prove sono circoscritte ai valori riportati e ai blocchi di sviluppo; per la Random Forest non abbiamo variato le impostazioni.

## 10.5 La ricerca degli iperparametri

I valori di partenza sono ragionevoli, ma non sono stati scelti da una procedura. Per sapere quanto la scelta pesi, `tune-models` confronta in validazione **${search_ridge_count} valori di α** per Ridge, da ${search_ridge_alpha_min} a ${search_ridge_alpha_max}, e **${search_candidates} combinazioni di boosting**: tasso di apprendimento ${search_rates}, foglie ${search_leaves} e un numero di iterazioni da ${search_iterations_min} a ${search_iterations_max}. Il criterio è il MAE di validazione aggregato sui quattro blocchi cronologici, con addestramento espansivo, mai il test. Il comando ricostruisce le impostazioni iniziali dentro la griglia e controlla che riproducano i MAE già salvati: se non coincidessero, la ricerca si fermerebbe. I risultati sono in `outputs/analysis/hyperparameter_search.json`.

Per le iterazioni non addestriamo un modello per ciascun valore. Un boosting con 500 iterazioni contiene al suo interno le previsioni a 25, 50, 100 e così via, perché ogni albero si aggiunge ai precedenti. `staged_predict` restituisce queste previsioni intermedie e permette di calcolare l'errore a ogni tappa con un solo addestramento per combinazione, blocco e insieme di ingressi.

| Ingressi | Posizione | η | Foglie | Iterazioni | MAE validazione | MAE addestramento |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${search_rows}

${figure_hyperparameter_search}

**Figura 16.** MAE di validazione al variare di α in Ridge (pannello sinistro, scala logaritmica) e delle iterazioni nel boosting con le altre stazioni (pannello destro). La linea verticale segna le iterazioni scelte in partenza. La linea punteggiata è l'errore di addestramento con η = 0,1.

**Pannello di Ridge.** L'asse orizzontale è α in scala logaritmica e quello verticale il MAE di validazione; le due linee sono le configurazioni locale e con le altre stazioni. La curva è piatta per quasi tutta la scala: il MAE cambia meno di **${search_ridge_plateau} µg/m³** tra α = ${search_ridge_alpha_min} e α = ${search_ridge_alpha_flat} e peggiora solo con una penalità molto forte (**${search_ridge_worst} µg/m³** a α = ${search_ridge_alpha_max}). Con ingressi standardizzati e decine di migliaia di righe la penalità incide poco sulla stima, quindi α = ${ridge_alpha} non è una scelta critica.

**Ridge a confronto con OLS.** Tra una penalità quasi nulla (α = 0,01) e valori molto più grandi il MAE è quasi identico. Non ci aspettiamo quindi differenze apprezzabili rispetto alla regressione lineare senza penalità (OLS), che non abbiamo addestrato.

**Pannello del boosting.** Ogni linea continua è l'errore di validazione per un tasso di apprendimento (0,05, 0,1 e 0,2, con 31 foglie) e la punteggiata è l'errore di addestramento con η = 0,1. Più basso è il tasso, più alberi servono per arrivare al minimo. Con η = 0,1 l'errore di addestramento scende da **${search_curve_train_first}** a **${search_curve_train_last} µg/m³** passando da ${search_iterations_min} a ${search_curve_last_iterations} iterazioni. L'errore di validazione tocca invece il minimo (**${search_curve_validation_minimum} µg/m³**) a **${search_curve_minimum} iterazioni** e poi risale fino a **${search_curve_validation_last} µg/m³**. Le ${boosting_rounds} iterazioni scelte in partenza coincidono con questo minimo.

Che cosa significa **sovradattamento** e **sottoadattamento**? Un modello troppo semplice sbaglia anche sui dati di addestramento (sottoadattamento). Uno troppo flessibile li riproduce molto bene e sbaglia sui dati nuovi (sovradattamento). L'errore di addestramento scende sempre con la flessibilità, quello di validazione scende e poi risale: il punto più basso è il compromesso. La sezione 10.2 ha mostrato un MAE di validazione inferiore a quello di addestramento in aggregato, e ci ha avvisato che il confronto risente dei periodi. La curva del grafico, che varia soltanto la flessibilità a parità di dati, è la verifica più pulita.

La tabella riporta le combinazioni migliori e la posizione della scelta iniziale nella classifica. La combinazione migliore riduce il MAE di validazione di **${search_gain_network} µg/m³** (${search_gain_share}) con le altre stazioni e di **${search_gain_local} µg/m³** con gli ingressi locali, rispetto alla scelta iniziale. Il vantaggio è piccolo: nell'ordine di grandezza del Δ MAE di una frazione di µg/m³ e molto inferiore al contributo delle altre stazioni (Δ MAE **${search_best_change} µg/m³** tra le due migliori combinazioni). Inoltre è stimato sugli stessi blocchi su cui si sceglie, e quindi è ottimistico, perché la migliore di tante prove tende a sembrare migliore di quanto sia.

**Decisione.** Manteniamo le impostazioni iniziali. La ricerca mostra che la scelta non è critica e che non cambia le conclusioni sulla rete. Non abbiamo ripetuto il test con la combinazione migliore: cambiare le impostazioni dopo aver visto il test lo renderebbe un secondo insieme di validazione. La ricerca riguarda Ridge e boosting: la Random Forest resta con le impostazioni della sezione 9.4. Limiti: la griglia varia soltanto alcuni parametri (non il numero minimo di esempi per foglia né la regolarizzazione interna del boosting) e usa la stessa partizione cronologica per scegliere e per stimare.

## 10.6 Le previsioni negative in validazione

Il PM<sub>2.5</sub> non può essere negativo, ma un modello di regressione può prevederlo. Per valutare una correzione fisicamente motivata, il codice verifica prima che tutti i target di validazione siano non negativi. Dopo questo controllo sostituiamo le sole previsioni negative con zero. Ricalcoliamo le metriche sugli stessi ${ridge_validation_rows} target usando gli stessi modelli addestrati.

Il blocco riceve due vettori allineati. `prediction` contiene le previsioni originali e `truth` i target osservati per quelle righe. `np.maximum(0, prediction)` modifica le sole previsioni sotto zero. Sottraendo `truth` da entrambi i vettori si ottengono due serie di residui confrontabili sugli stessi casi. Le due chiamate a `score_errors` ricalcolano MAE e RMSE.

${code_bounds}

| Metodo | Cambiate in validazione | MAE prima → dopo | RMSE prima → dopo |
| :--- | ---: | ---: | ---: |
${bounds_rows}

La Random Forest non ha previsioni da correggere: ogni sua previsione è una media di concentrazioni osservate, che non sono mai negative.

Una previsione <i>p</i> sotto zero dista <i>y</i> − <i>p</i> da una concentrazione osservata <i>y</i> non negativa. Sostituendo <i>p</i> con zero, la distanza diventa <i>y</i> e quindi scende. Le previsioni già non negative conservano lo stesso errore. L'esperimento mostra quanto spesso interviene la correzione e quanto cambia il punteggio sulle previsioni di validazione. Le metriche del test usano le previsioni originali.

# 11. Il test finale e la diagnosi degli errori

Applichiamo ora i tre modelli, con le impostazioni usate in validazione, al periodo tenuto da parte. Lo scopo è stimare come si comportano i modelli su dati successivi a quelli usati per svilupparli. Oltre agli errori complessivi, osserviamo residui e previsioni per capire dove gli scarti si concentrano e quanto il confronto varia tra stazioni, mesi e fasce di concentrazione.

Per valutare i target dal **${holdout_first_target}** al **${holdout_last_target}**, `evaluate-test` addestra soltanto sui target noti prima della prima emissione. La prima previsione è del **${holdout_first_forecast}** e l'ultimo target di addestramento del **${holdout_last_training_target}**.

Riaddestriamo una volta ogni configurazione di Ridge, Random Forest e boosting, con le impostazioni usate in validazione. Durante il test i modelli restano fissi e ogni previsione usa solo le misure disponibili fino all'ora di emissione.

Tenere fissi i modelli permette di confrontare le prestazioni durante l'intero periodo con un'unica procedura di addestramento. Gli ingressi si aggiornano a ogni emissione, per esempio quando diventa disponibile la misura attuale di PM₂.₅. I coefficienti di Ridge e gli alberi della foresta e del boosting provengono invece dall'addestramento precedente al test.

## 11.1 La risposta sul test

La funzione `score_model` riceve i due vettori di residui già costruiti nello stesso ordine. `observed` seleziona le righe con target osservato e produce i risultati «overall» del blocco. `common` seleziona il sottoinsieme in cui è disponibile anche la persistenza e produce i risultati «common». In entrambe le chiamate, l'istruzione applica la stessa maschera ai due vettori prima di passarli a `compare_errors`. Il confronto riguarda così sempre gli stessi esempi.

${code_test_scores}

${evidence_holdout}

Il confine fra l'ultimo target di addestramento e la prima previsione lascia **${holdout_training_rows} esempi** di addestramento e tiene fuori **${holdout_embargoed_targets} target osservati** a ridosso del confine.

Su **${holdout_candidates} candidati** osserviamo **${holdout_observed} target**. Mancano ${holdout_missing_values} misure future e ${holdout_missing_rows} righe. Le righe «overall» del blocco usano tutti i target osservati. Le righe «common» usano i ${holdout_common} casi (${holdout_common_share}) coperti anche dalla persistenza.

In µg/m<sup>3</sup>, la variazione di MAE con le altre stazioni è **${holdout_ridge_mae_change}** per Ridge, **${holdout_forest_mae_change}** per la Random Forest e **${holdout_boosting_mae_change}** per il boosting. Calcoliamo gli scarti prima di arrotondare. L'RMSE del boosting varia di **${holdout_boosting_rmse_change} µg/m<sup>3</sup>** nel test e di **${boosting_rmse_change} µg/m<sup>3</sup>** in validazione.

La persistenza compare solo sui casi comuni, perché solo lì è valutabile. I risultati sui casi comuni e quelli su tutti i target descrivono insiemi diversi di ore, perciò i metodi vanno confrontati sullo stesso insieme.

${figure_test_mae}

**Figura 17.** MAE sul test nei casi comuni alla persistenza, con e senza le altre stazioni. L'asse non parte da zero, per rendere visibili le differenze.

Nel disegno il salto tra Ridge e i due modelli ad alberi è più grande del guadagno che ciascun modello ottiene dalle altre stazioni.

## 11.2 Quanto è stabile il guadagno

Il Δ MAE è una media su un solo periodo. Per capire quanto dipenda dai giorni osservati ricampioniamo blocchi di giorni consecutivi, tenendo insieme i due errori di ogni caso e lasciando i modelli fissi.

Il procedimento dipende dalla durata del blocco: blocchi corti trattano i giorni come più indipendenti, blocchi lunghi preservano una correlazione più estesa. Ripetiamo quindi il calcolo con tre durate (3, 7 e 14 giorni) e con 10.000 repliche. La tabella riporta il Δ MAE e l'intervallo percentile al 95% per ciascuna.

${interval_rows}

${figure_mae_intervals}

**Figura 18.** Δ MAE sul test (punto) e intervallo al 95% per blocchi di 3, 7 e 14 giorni. La linea spessa è la durata principale, 7 giorni.

Gli intervalli dei tre modelli si sovrappongono: il disegno sostiene il segno del guadagno di ciascuno, non una classifica tra i tre guadagni.

Con tutte e tre le durate gli intervalli di tutti e tre i modelli stanno sotto lo zero: nel periodo di test il segno del guadagno non dipende da pochi giorni. Gli intervalli non includono l'incertezza dovuta alla stima dei modelli, che qui sono fissi, né quella verso altri anni o altre stazioni. Dicono che il guadagno è stabile nei giorni osservati, non che sarà uguale in un altro inverno.

Il ricampionamento descrive la variabilità legata ai giorni osservati nel test. Il procedimento non ristima i modelli e gli intervalli si riferiscono alla differenza di MAE, sulla rete e sul periodo analizzati.

## 11.3 Perché l'errore nel test è più alto che in validazione

Tutti i metodi sbagliano di più nel test che in validazione, compresa la persistenza, che non stima alcun parametro. Questo indica che il cambio riguarda i dati e non i modelli. Confrontiamo le concentrazioni osservate nei due periodi, con la soglia ${intensity_p90} µg/m³ (P90 dell'addestramento finale).

| Periodo del target | Casi | Mediana | P90 | Casi ≥ ${intensity_p90} µg/m³ | MAE persistenza |
| :--- | ---: | ---: | ---: | ---: | ---: |
${period_shift_rows}

La validazione copre da gennaio ad agosto 2016 e il test da settembre 2016 a febbraio 2017: l'autunno e dicembre non compaiono mai in validazione. Nel test le concentrazioni elevate sono molto più frequenti e gli errori assoluti crescono con la concentrazione, come mostra la diagnostica dei residui (sezione 11.5). I punteggi di validazione non vanno quindi letti come stima dell'errore in autunno e inverno. La lettura è a posteriori e non separa l'effetto della stagione da quello del particolare anno.

## 11.4 Le singole previsioni

Il MAE indica la distanza media, ma perde il segno dello scarto. Per recuperarlo, partiamo da una previsione effettiva salvata dal test. È il primo caso in cui possiamo confrontare tutti i metodi, persistenza compresa. Sottraendo la stessa misura osservata otteniamo residui positivi per le sovrastime e negativi per le sottostime. Tutti i valori sono in µg/m³.

${evidence_test_record}

In questo caso Ridge produce residui negativi, la foresta e il boosting residui positivi. Il MAE media i valori assoluti, quindi conta entrambe le direzioni di errore. Per verificare se questi comportamenti ricorrono nel test, `diagnose-test` aggrega tutte le previsioni.

Residui positivi e negativi possono compensarsi nella media. Per esempio, un residuo medio vicino a zero è compatibile con sovrastime e sottostime individuali molto ampie. Il MAE conta la grandezza di entrambe. Il riferimento di R² usa la media dei target del gruppo per costruire il denominatore. R² pari a uno indica previsioni esatte, pari a zero indica lo stesso errore quadratico di quel riferimento e un valore negativo indica un errore quadratico maggiore.

${figure_forecast_example}

**Figura 19.** PM₂.₅ misurato e previsioni con le altre stazioni ad Aotizhongxin, nelle due settimane attorno al valore più alto misurato in quella stazione nel test.

La finestra è scelta attorno a un massimo, quindi mostra un momento difficile e non un campione rappresentativo del test. Le tre previsioni seguono le salite e le discese lente. Sul picco più alto arrivano dopo e restano molto più basse: a sei ore di distanza gli ingressi non contengono ancora quella salita in tutta la sua ampiezza. Questa spiegazione è una lettura del disegno, non una prova.

I grafici osservato-previsto mostrano in quali intervalli di concentrazione si concentrano gli scarti sintetizzati dal MAE. L'asse orizzontale riporta il PM₂.₅ misurato e quello verticale la previsione. Sopra la diagonale il modello sovrastima la misura e sotto la diagonale la sottostima. Un colore più scuro rappresenta più casi nella stessa cella. In ogni figura, i pannelli affiancati permettono di confrontare la configurazione locale e quella con le altre stazioni a parità di scala.

${figure_holdout_ridge_predictions}

**Figura 20.** Osservato contro previsto per Ridge. La bisettrice indica una previsione uguale alla misura.

Per Ridge, la cella più popolata si trova appena sopra la diagonale in entrambi i pannelli. Corrisponde a misure osservate di circa 3–20 µg/m³ e a previsioni di circa 20–37 µg/m³. A destra, dove l'osservato è più alto, si vedono anche celle sotto la diagonale. Il grafico permette quindi di localizzare sovrastime e sottostime che la media dei residui riassume insieme.

${figure_holdout_forest_predictions}

**Figura 21.** Osservato contro previsto per la Random Forest, con gli stessi assi e target.

La foresta concentra i casi più numerosi sulla diagonale, fra circa 3 e 20 µg/m³ sia osservati sia previsti, e non ha previsioni negative.

${figure_holdout_boosting_predictions}

**Figura 22.** Osservato contro previsto per il boosting. Le figure dei tre modelli condividono assi, scala logaritmica dei conteggi e gli stessi ${holdout_observed} target.

Per il boosting, la cella più popolata è quella attraversata dalla diagonale in cui misure e previsioni ricadono entrambe fra circa 3 e 20 µg/m³. Le celle più chiare e più lontane dalla diagonale mostrano errori meno frequenti. Questa lettura aiuta a capire perché va affiancato il confronto per fasce della sezione 11.10. Una fitta concentrazione di casi a basso PM₂.₅ rende infatti meno visibili gli scarti durante i picchi.

## 11.5 La forma dei residui

I grafici osservato-previsto mostrano dove stanno gli scarti, ma non dicono se i residui hanno una forma regolare. `diagnose-residuals` li riassume con convenzione **previsto meno osservato**, la stessa della dispensa,. Usa le configurazioni con le altre stazioni sui ${holdout_observed} target osservati.

${figure_residual_diagnostics}

**Figura 23.** Residui del test. Nei primi tre pannelli (Ridge, Random Forest e boosting), residuo contro previsione, con il numero di casi per cella in scala logaritmica. Nel quarto, quantili dei residui contro quantili di una normale con la stessa media e deviazione standard.

**Come leggere i primi tre pannelli.** In orizzontale c'è la previsione, in verticale il residuo. Se gli errori fossero della stessa grandezza a ogni livello, vedremmo una banda di larghezza costante attorno allo zero. La nuvola si allarga invece verso destra: quando il modello prevede concentrazioni alte, sbaglia di più. Questa dispersione crescente si chiama **eteroschedasticità**. Con il boosting la deviazione standard dei residui è **${residual_sd_low} µg/m³** nel quinto più basso delle previsioni e **${residual_sd_high} µg/m³** nel più alto, circa ${residual_sd_ratio} volte. Le conseguenze sono pratiche: un unico numero di errore tipico non vale a ogni livello di concentrazione, e un intervallo di previsione di larghezza fissa sarebbe sbagliato.

**Come leggere il quarto pannello.** È un grafico dei quantili (Q-Q). Ordiniamo i residui e li confrontiamo con i quantili di una normale con la stessa media e deviazione standard. Se i residui fossero normali, i punti starebbero sulla diagonale. Qui centro e code si separano: ai due estremi i punti si allontanano dalla retta, perché gli errori grandi sono molto più frequenti e più grandi di quanto una normale prevederebbe. La coda sinistra, cioè le sottostime, è più lunga di quella destra.

| Modello | Residuo medio | Mediana | DS | Asimmetria | Curtosi in eccesso | R² |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${residual_rows}

La tabella lo conferma con numeri. Il residuo medio è vicino a zero, ma la mediana è positiva: la maggior parte dei casi è lievemente sovrastimata e pochi casi molto sottostimati riportano la media vicino allo zero. L'asimmetria è negativa, cioè gli errori più grandi sono sottostime. La curtosi in eccesso, che per una normale vale 0, è molto più alta: le code sono pesanti. Per questo **non ricorriamo a test di normalità né a intervalli che la assumono**, e l'incertezza della sezione 11.2 viene dal ricampionamento dei giorni. Il MAE non assume la normalità e resta la metrica principale. L'R² confronta l'errore quadratico del modello con quello di una previsione costante pari alla media dei target. Vale circa 0,65–0,66 per i tre modelli con la rete, ma è un riscontro descrittivo: il riferimento operativo dello studio è la persistenza, e un R² di 0,66 non è la percentuale di previsioni corrette.

## 11.6 Gli errori si somigliano nel tempo

L'**autocorrelazione dei residui** misura quanto l'errore a una certa ora somiglia all'errore di alcune ore prima nella stessa stazione; il numero di ore si chiama ritardo. Non è l'autocorrelazione del PM₂.₅ vista nell'esplorazione, che riguarda le concentrazioni: qui guardiamo gli errori che restano dopo la previsione. Per ogni stazione calcoliamo la correlazione di Pearson sulle ore in cui ci sono entrambi i residui, poi facciamo la media delle dodici stazioni.

${evidence_residual_acf}

${figure_residual_autocorrelation}

**Figura 24.** Autocorrelazione dei residui sul test per ritardi da 1 a 48 ore, media delle dodici stazioni, modelli con le altre stazioni.

A un'ora di ritardo la correlazione è alta, ${acf_ridge_1} per Ridge, ${acf_forest_1} per la foresta e ${acf_boosting_1} per il boosting. Era atteso: prevediamo a 6 ore, quindi quando facciamo una previsione non conosciamo ancora gli errori delle cinque precedenti, e un evento imprevisto colpisce più previsioni consecutive. Anche un buon modello mostrerebbe questa somiglianza fino a 5 ore.

Da 6 ore di ritardo in poi l'errore precedente è già noto quando prevediamo, e una correlazione forte indicherebbe informazione non sfruttata. A 6 ore troviamo ${acf_ridge_6}, ${acf_forest_6} e ${acf_boosting_6}, a 24 ore ${acf_ridge_24}, ${acf_forest_24} e ${acf_boosting_24}, sempre nell'ordine Ridge, foresta, boosting. Sono valori piccoli: in media non resta una forte dipendenza lineare. Tra le stazioni i valori cambiano, a 6 ore da ${acf_ridge_6_min} a ${acf_ridge_6_max} per Ridge da ${acf_forest_6_min} a ${acf_forest_6_max} per la foresta e da ${acf_boosting_6_min} a ${acf_boosting_6_max} per il boosting. Non abbiamo valutato se siano distinguibili da zero, e la correlazione non coglie i legami non lineari. È una verifica descrittiva sul test: non cambia modelli né scelte.

## 11.7 Le previsioni negative nel test

Contiamo quante previsioni negative compaiono nei casi con target disponibile.

${evidence_diagnose}

Il vincolo di non negatività resta quindi un problema, soprattutto per Ridge; la foresta non produce valori negativi. L'effetto di portare a zero queste previsioni lo abbiamo misurato in validazione (sezione 10.6); sul test le previsioni restano come sono state prodotte.

## 11.8 Il guadagno stazione per stazione

Per verificare se la riduzione del MAE è diffusa tra i siti, confrontiamo le due configurazioni all'interno di ciascuna stazione.

${evidence_station_change}

Nel blocco, `dMAE` è il MAE con le altre stazioni meno quello locale; `bL` e `bN` sono il residuo medio (previsione meno osservazione) delle due configurazioni.

${figure_station_change}

**Figura 25.** Δ MAE sul test per stazione. Un punto a sinistra dello zero indica che le altre stazioni aiutano.

Per stazione, aggiungere le altre riduce il MAE in **${ridge_improved_stations} siti su ${station_count}** con Ridge, **${forest_improved_stations} su ${station_count}** con la foresta e **${boosting_improved_stations} su ${station_count}** con il boosting. Le stazioni con più target osservati pesano di più nel MAE complessivo, calcolato sui singoli casi.

**Il caso Dingling.** È l'unica stazione in cui Ridge peggiora con le altre stazioni (Δ MAE ${dingling_ridge_change} µg/m³), mentre la foresta e il boosting migliorano (${dingling_forest_change} e ${dingling_boosting_change}). Nello sviluppo ha la mediana del PM₂.₅ più bassa, ${dingling_median} µg/m³, e la correlazione media più bassa con le altre stazioni, ${dingling_correlation} (colonna «Mean r» del blocco nella sezione 5.2).

Nel test, aggiungendo le altre stazioni, il residuo medio di Ridge a Dingling passa da ${dingling_ridge_bias_local} a ${dingling_ridge_bias_network} µg/m³: il residuo è previsione meno osservazione, quindi la sovrastima media cresce.

Una possibile spiegazione è che le misure delle altre stazioni, in media più alte, spingano verso l'alto le previsioni di un sito più pulito. Per Ridge la sovrastima media cresce soprattutto nelle tre stazioni con la mediana più bassa: Dingling, Huairou e Changping. Huairou e Changping però migliorano comunque il MAE, pur avendo correlazioni simili (${huairou_correlation} e ${changping_correlation}). Queste caratteristiche quindi non bastano a spiegare il peggioramento: è un'ipotesi, non una causa dimostrata.

## 11.9 Il guadagno mese per mese

Per ogni target osservato calcoliamo la differenza tra l'errore assoluto con le altre stazioni e quello locale. La media di queste differenze è il **Δ MAE**. Per vedere quanto cambia il guadagno nel tempo, confrontiamo i Δ MAE dei quattro blocchi di validazione con quelli dei mesi di test.

${figure_period_variability}

**Figura 26.** Δ MAE su una scala comune per i blocchi di validazione e i mesi del test. La fascia azzurra sotto lo zero indica una riduzione del MAE con le altre stazioni.

Il confronto affiancato mostra se l'andamento osservato in validazione si ritrova nel periodo successivo. Nel pannello di sinistra ogni punto riguarda un blocco e un modello stimato prima di quel blocco. Nel pannello di destra ogni punto riguarda un mese del target e i modelli rimangono fissi. La scala verticale comune rende confrontabile la distanza dallo zero, mentre i due assi orizzontali usano unità temporali diverse. Le tre linee restano nella fascia del miglioramento anche nel test, con un'ampiezza che varia da un mese all'altro.

| Mese | Casi | Modello | MAE loc. | MAE altre | Δ MAE | RMSE loc. | RMSE altre |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${holdout_month_rows}

Il Δ MAE del boosting varia da **${boosting_best_month_delta} µg/m<sup>3</sup>** (${boosting_best_month}) a **${boosting_worst_month_delta} µg/m<sup>3</sup>** (${boosting_worst_month}). Le numerosità in tabella indicano quanto ciascun mese contribuisce al Δ MAE complessivo, che pesa allo stesso modo i singoli casi. La graduatoria del guadagno cambia nel tempo: a settembre, ottobre e febbraio guadagna di più Ridge, negli altri tre mesi la Random Forest.

## 11.10 Gli episodi con concentrazioni elevate

Separiamo i casi per concentrazione osservata per capire come si comportano i modelli negli episodi con PM₂.₅ più alto.

Il Δ MAE in microgrammi non basta per confrontare fasce con errori molto diversi: quattro microgrammi contano di più su un errore di 30 che su uno di 150. Il **miglioramento percentuale** è il Δ MAE diviso per il MAE locale della stessa fascia. Il **residuo medio** è la media di previsione meno osservazione: positivo indica sovrastima, negativo sottostima.

${evidence_band_change}

${figure_band_errors}

**Figura 27.** Errore assoluto medio e residuo medio sul test per fascia di concentrazione osservata, modelli con le altre stazioni.

Le soglie P90 = ${intensity_p90} e P99 = ${intensity_p99} µg/m³ sono stimate sui ${intensity_training} target di addestramento, e la fascia di ogni caso dipende dal valore osservato.

La fascia più alta comprende le osservazioni del test a partire da P99, inclusi i valori uguali alla soglia. La sua quota nel test dipende quindi dalle concentrazioni apparse in quel periodo. Un Δ MAE favorevole nella coda può convivere con un errore assoluto ancora elevato. Per leggere la qualità delle previsioni nei picchi servono entrambi i numeri, insieme alla numerosità della fascia.

Per Ridge il guadagno più grande in microgrammi è nella fascia da P99 in su, ma in percentuale è il più piccolo: ${gain_share_ridge_high}, contro ${gain_share_ridge_low} sotto P90 e ${gain_share_ridge_mid} tra P90 e P99. Per la foresta e il boosting la fascia da P99 in su è la migliore anche in percentuale: ${gain_share_forest_high} contro ${gain_share_forest_low} e ${gain_share_forest_mid} per la prima, ${gain_share_boosting_high} contro ${gain_share_boosting_low} e ${gain_share_boosting_mid} per il secondo. Sono tutti miglioramenti piccoli.

Il residuo medio cambia segno. Con le altre stazioni, sotto P90 i modelli sovrastimano in media (${band_bias_ridge_low} Ridge, ${band_bias_forest_low} foresta, ${band_bias_boosting_low} boosting), tra P90 e P99 sottostimano (${band_bias_ridge_mid}, ${band_bias_forest_mid} e ${band_bias_boosting_mid}) e da P99 in su sottostimano molto di più (${band_bias_ridge_high}, ${band_bias_forest_high} e ${band_bias_boosting_high}). Le altre stazioni riducono di poco lo scarto medio, senza cambiare questo andamento. Va letto con cautela: le fasce dipendono dal valore osservato, e un modello che non riproduce tutte le oscillazioni tende per questo solo motivo a stare sopra i valori bassi e sotto quelli alti. All'emissione il valore osservato non si conosce, quindi questo segno non si può usare per correggere le previsioni.

**Sottostima dei picchi e uso come allerta.** Nella fascia da P99 in su il residuo medio (previsto meno osservato) è **${peak_bias_ridge} µg/m³** per Ridge, **${peak_bias_forest} µg/m³** per la foresta e **${peak_bias_boosting} µg/m³** per il boosting: tutti sottostimano sistematicamente i picchi, di circa la stessa entità del MAE di quella fascia. Qui i due modelli ad alberi hanno un MAE peggiore di Ridge, e la foresta, che ha il guadagno più grande dalle altre stazioni, resta la peggiore in assoluto. Le cause plausibili, che non abbiamo verificato, sono la rarità di questi casi nell'addestramento e l'assenza tra gli ingressi di informazioni sull'evoluzione futura del meteo (una previsione di vento o di pioggia cambierebbe molto l'accumulo). Un albero prevede inoltre la media delle risposte in una foglia, e la foresta, che media molti alberi, non può uscire dall'intervallo dei valori visti. **Con questi errori i modelli non sono adatti, da soli, a un sistema di allerta.** La fascia si assegna con la misura futura, che all'emissione non conosciamo: per valutare un allarme servirebbero una soglia, il conteggio degli episodi mancati e dei falsi allarmi.

## 11.11 Le ore in cui manca il valore da prevedere

Gli errori appena letti riguardano le sole ore con target osservato. Se le misure mancassero soprattutto nei momenti più inquinati, gli errori veri sarebbero diversi. La misura mancante non la vediamo, ma possiamo guardare che cosa misuravano le altre stazioni alla stessa ora, confrontando le ore senza target con quelle in cui c'è. È una verifica descrittiva: non cambia modelli né scelte.

${evidence_missing_targets}

Nel blocco, `missing` sono le ore senza target e `observed` quelle con target; `Context` conta le ore in cui almeno un'altra stazione era misurata. La soglia di ${missing_target_p90_limit} µg/m³ è il valore sotto cui cade il 90 per cento delle misure di addestramento.

Nelle ore con target mancante la mediana delle altre stazioni è ${missing_target_median} µg/m³, contro ${observed_target_median} nelle ore con target. La quota di ore da ${missing_target_p90_limit} µg/m³ in su è ${missing_target_share_p90}, contro ${observed_target_share_p90}. Non emergono quindi indizi che le misure manchino soprattutto nei momenti più inquinati.

Il controllo ha due limiti. Per ${missing_target_without_context} dei ${missing_target_cases} casi mancano anche tutte le altre stazioni, e su questi non possiamo dire nulla. Per gli altri descriviamo le condizioni generali di quell'ora, non il valore della stazione.

# 12. Discussione e conclusioni

## 12.1 La risposta alla domanda

Per prevedere il PM<sub>2.5</sub> a **${horizon_hours} ore**, abbiamo confrontato due configurazioni a parità di modello e di casi. Nel test, aggiungendo mediana, intervallo interquartile e conteggio delle misure delle altre stazioni, la variazione relativa di MAE è **${holdout_ridge_relative_change} con Ridge**, **${holdout_forest_relative_change} con la Random Forest** e **${holdout_boosting_relative_change} con il boosting**. Le stime sono coerenti con il segnale condiviso tra le stazioni osservato nello sviluppo. Il confronto misura il valore predittivo di questi ingressi. Per studiare il trasporto degli inquinanti tra aree servirebbe un disegno in grado di separarlo da fattori comuni come il meteo.

Sui casi comuni il boosting con le altre stazioni ottiene un MAE di **${holdout_boosting_network_common_mae} µg/m<sup>3</sup>**, rispetto a **${holdout_persistence_mae} µg/m<sup>3</sup>** della persistenza. Il confronto tra i tre modelli riguarda le rispettive procedure complete, compreso il trattamento dei valori mancanti. Per misurare il contributo delle sole interazioni tra variabili servirebbe un confronto dedicato. Il MAE sintetizza l'entità media degli errori. L'RMSE aggiunge un riscontro sugli errori grandi, come mostra la diversa variazione rilevata per il boosting in validazione e nel test.

Il guadagno medio varia tra stazioni e fasce. A **${ridge_worst_station}**, il Δ MAE di Ridge è **${ridge_worst_station_delta} µg/m<sup>3</sup>**. In validazione, la sola mediana delle altre stazioni riduce il MAE di **${ridge_median_gain} µg/m<sup>3</sup> con Ridge** e **${boosting_median_gain} µg/m<sup>3</sup> con il boosting**. Varia anche nel tempo: nei mesi di test il Δ MAE del boosting va da ${boosting_best_month_delta} a ${boosting_worst_month_delta} µg/m³. Tra i tre modelli, il boosting ha l'errore complessivo più basso e la foresta gli è molto vicina, mentre Ridge guadagna di più dalle altre stazioni (Δ MAE ${holdout_ridge_mae_change} contro ${holdout_forest_mae_change} e ${holdout_boosting_mae_change}) ed è migliore nella fascia da P99 in su.

## 12.2 Che cosa si può concludere

Distinguiamo tre affermazioni. **Associazione**: le stazioni hanno concentrazioni fortemente correlate, e questa è una proprietà osservata dei dati. **Capacità predittiva**: conoscere le altre stazioni all'ora di emissione riduce l'errore di previsione, in validazione e nel test, ed è ciò che questo studio misura. **Causalità**: i risultati non dimostrano che le concentrazioni di una stazione causino quelle di un'altra, né che si tratti di trasporto di inquinanti, perché meteo e fonti comuni possono produrre lo stesso segnale. Non permettono neppure di dire che cosa accadrebbe intervenendo sulle emissioni.

Conviene distinguere tre piani. **La metrica:** nel test il MAE scende di circa 1–1,5 µg/m³ su errori di oltre 30. **L'evidenza statistica:** gli intervalli ottenuti ricampionando i giorni stanno sotto lo zero, quindi nel periodo osservato il segno del guadagno è stabile; questo non dice che il guadagno sia grande. **L'utilità operativa:** un MAE più basso non garantisce un sistema di allerta affidabile, perché i picchi restano sottostimati e non abbiamo valutato soglie di allarme.

## 12.3 Limiti e possibili distorsioni

- **Un solo periodo di test**, di un autunno e un inverno. Il guadagno può cambiare in altri anni o stagioni.
- **Validazione incompleta sulle stagioni**: non contiene i mesi autunnali né dicembre (sezione 11.3).
- **Valori mancanti**: nel test manca la misura futura nel **${holdout_missing_value_share}** dei candidati. Non conosciamo le cause delle assenze e non possiamo assumere che siano casuali (sezione 3.3). Se si concentrano in condizioni particolari, per esempio durante gli episodi intensi, gli errori calcolati possono essere distorti. Il controllo sulle altre stazioni (sezione 11.11) non mostra questo segnale, ma non copre tutti i casi. Le metriche coprono solo gli esempi con misura futura disponibile.
- **Valori anomali**: conserviamo i picchi perché non risultano impossibili e quasi tutti sono sostenuti dalle misure vicine (sezione 5.6). Alcune misure molto alte restano senza sostegno e non sono state verificate con una fonte indipendente.
- **Picchi**: da P99 in su l'errore resta molto grande ed è quasi tutto sottostima (sezione 11.10), quindi i modelli non bastano da soli per un'allerta.
- **Stesse stazioni** in addestramento e test: non valutiamo una stazione nuova. Per farlo servirebbe tenerla fuori dall'addestramento.
- **Disponibilità** delle misure all'ora di emissione: è un'ipotesi del protocollo, senza ritardi di trasmissione.
- **Ritardi e ridondanza**: i ritardi 0, 1, 6 e 24 sono stati fissati prima dell'analisi. L'autocorrelazione sostiene 1 e 6 ma non mostra un picco a 24 ore, e non abbiamo confrontato altre combinazioni di ritardi. Gli ingressi sono molto correlati tra loro (sezione 7.2).
- **Modelli e ricerca**: ricerca degli iperparametri limitata a α e a tre parametri del boosting, nessuna per la Random Forest, addestramento sull'errore quadratico, nessuna previsione meteorologica tra gli ingressi, modelli non aggiornati durante i sei mesi di test, altri inquinanti non usati.
- **Ambito**: ${station_count} stazioni, orizzonte di ${horizon_hours} ore, un periodo di test. I dati di Pechino dal 2013 al 2017 non sono trasferibili ad altre città o anni senza una nuova verifica.

## 12.4 Sviluppi e riproducibilità

I passi successivi più vicini alla domanda sono una valutazione su più anni, un addestramento con perdita assoluta o quantile per i picchi, la misura dei ritardi di disponibilità delle stazioni e una soglia di allarme valutata con mancate segnalazioni e falsi allarmi.

Il README riporta la sequenza completa per ricreare l'ambiente con <code>uv</code> e rigenerare gli output. Dalla cartella del progetto, ogni comando di analisi citato si esegue precedendolo con `uv run --locked pm25`. <code>config.toml</code> registra le impostazioni e i semi usati negli esperimenti.

Per risalire dai grafici alle singole previsioni si può partire da `outputs/analysis/holdout_predictions.csv.gz`. Le tabelle raggruppano quegli stessi casi per stazione, mese del target e fascia osservata. Il comando di generazione della relazione legge i risultati salvati dal progetto, così una revisione del testo o dell'impaginazione riutilizza le misure già calcolate.

# Riferimenti e uso dell'IA

Chen, S. (2017). *Beijing Multi-Site Air Quality*. UCI. [DOI 10.24432/C5RK5G](https://doi.org/10.24432/C5RK5G).<br>
scikit-learn. [Ridge](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html), [Random Forest](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html) e [gradient boosting a istogrammi](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html).

L'IA generativa ha supportato lo sviluppo e la verifica del codice, l'approfondimento metodologico e la redazione della relazione.
