# Parte I. Dal problema ai dati

## 1. La domanda di ricerca

Il nostro progetto riguarda la previsione del PM₂.₅ a Pechino, ovvero il particolato fine con diametro aerodinamico non superiore a 2,5 micrometri.

Abbiamo scelto questo dataset perché ci permette di affrontare un problema reale, di rilevanza ambientale e sanitaria, con una dinamica temporale e spaziale.

L'obiettivo è prevedere la concentrazione di PM₂.₅ sei ore nel futuro, verificando se le informazioni delle altre stazioni riducono l'errore rispetto alle sole informazioni locali.

Si tratta di:

- un problema di regressione e non di classificazione, perché prevediamo un valore numerico continuo anziché una categoria;
- e di apprendimento supervisionato, perché durante l'addestramento conosciamo sia gli input sia i valori reali da prevedere.

Abbiamo scelto sei ore immaginandoci a supporto delle autorità ambientali di Pechino, per anticipare situazioni critiche e informare la popolazione.

## 2. Dataset e controlli di qualità

Usiamo il dataset Beijing Multi-Site Air Quality, pubblicato da UCI: dodici CSV, uno per stazione, con osservazioni orarie dal primo marzo 2013 al 28 febbraio 2017.

Ogni riga è una stazione in un'ora precisa, e le variabili sono di tre tipi:

- Il PM₂.₅, che ha due ruoli:
  - target da prevedere: la concentrazione misurata nella stessa stazione sei ore dopo l'emissione;
  - ingresso, cioè informazione che il modello usa: le misure della stessa stazione disponibili fino all'ora di emissione, cioè l'ora in cui facciamo la previsione. Sono la misura di quell'ora e quelle di alcune ore prima, che chiamiamo ritardi.
- Le misure meteorologiche della stazione meteorologica più vicina: temperatura, pressione, punto di rugiada, precipitazioni, velocità e direzione del vento.
- Il calendario, da cui ricaviamo l'ora del giorno e il mese.

Il dataset contiene anche altri inquinanti: se usarli lo decidiamo quando costruiamo gli ingressi.

Ecco la prima riga stampata dal codice.

${evidence_source_row}

È la stazione Aotizhongxin, ora 0 del primo marzo 2013. Il PM₂.₅ vale 4, e nella stessa riga ci sono gli altri inquinanti e il meteo: temperatura meno 0,7, pressione 1023, vento da nord-nordovest a 4,4. Il codice legge i dodici file come un unico insieme di righe, senza modificarli. Vediamo dimensioni e periodo.

${evidence_overview}

Sono **420.768 righe e 18 colonne**, cioè dodici stazioni per le ore di quattro anni.

Il programma costruisce l'elenco di tutte le ore del periodo, che viene dal calendario e non dai dati, e lo confronta con le ore presenti in ciascun file. `Rows` è il numero di righe, `Expected` le ore attese, `Observed` quelle presenti. `Dupl.keys` conta le ore ripetute, `Missing` le attese che non si trovano e `Outside` le presenti fuori calendario.

${evidence_station_hours}

Attese e presenti coincidono in tutti i siti: nessun duplicato, nessuna ora assente. Quindi per ogni stazione e ora esiste una riga, e il valore da prevedere sta nella riga della stessa stazione sei ore dopo. Una riga può però avere il PM₂.₅ mancante, scritto `NA` nei file, e per questo contiamo i mancanti colonna per colonna.

${evidence_missing_columns}

`NA` conta le celle con scritto NA, `Blank` quelle completamente vuote. `Blank` vale 0 ovunque: i mancanti sono sempre scritti come NA, quindi il conteggio è completo.

Per il PM₂.₅ ci sono **8.739 misure mancanti** su 420.768 righe, circa il 2,08%.

## 3. La divisione tra sviluppo e test

Prima di guardare i dati da vicino li dividiamo in due periodi.

${evidence_split}

Lo **sviluppo** va da marzo 2013 ad agosto 2016 e serve a capire i dati, a trattare i mancanti, a scegliere gli ingressi e a configurare i modelli. Il **test** va da settembre 2016 a febbraio 2017 e non lo usiamo né per addestrare né per scegliere le impostazioni.

Il test deve dire quanto bene il modello prevede dati mai visti. Se lo guardassimo mentre decidiamo, le scelte si adatterebbero al test e l'errore finale sembrerebbe migliore del vero. Questo errore si chiama *data leakage*: informazione del futuro che entra nella costruzione del modello. Il confine è cronologico perché in pratica si prevede il futuro: si impara dal passato e si valuta su un periodo successivo.

### 3.1 Dove mancano le misure nello sviluppo

${evidence_dev_missing}

Nello sviluppo mancano 7.674 misure di PM₂.₅ su 368.640 righe, e vogliamo vedere come sono distribuite. Le altre assenze sono nel test.

![Mappa delle misure mancanti](../outputs/analysis/figures/station_missingness.png)

**Figura 1.** Quota di misure di PM₂.₅ mancanti per stazione e mese nello sviluppo.

Ogni riga è una stazione, ogni colonna un mese. Ogni cella divide le ore senza misura per le ore totali di quella stazione in quel mese, e un colore più scuro indica una quota più alta. Ad Aotizhongxin a dicembre 2014 mancano 357 misure su 744 ore, quasi la metà: il 2,08% complessivo nasconde situazioni molto più concentrate.

### 3.2 Quanto durano le assenze

${evidence_runs}

Nel blocco, una sequenza è un gruppo di ore consecutive senza misura nella stessa stazione. Le sequenze di almeno sei ore sono le righe 6-23 e 24+: contengono 1.675 + 2.410 = 4.085 ore su 7.674, cioè il 53 per cento delle ore senza misura.

![Sequenze mancanti per durata](../outputs/analysis/figures/missing_runs.png)

**Figura 2.** Sequenze di ore consecutive senza PM₂.₅ nello sviluppo, raggruppate per durata. A sinistra quante sono, a destra quante ore coprono in totale.

Le interruzioni di una sola ora sono le più numerose, 1.459. Le 39 sequenze di almeno 24 ore coprono da sole 2.410 ore.

Ad Aotizhongxin, nello stesso mese, la sequenza più lunga dura 343 ore, circa 14 giorni. Per la previsione ci sono due casi:

- se manca una sola ora, le altre ore sono disponibili e il modello le usa;
- se ne mancano molte di seguito, possono mancare insieme la misura dell'ora di emissione e quelle precedenti, cioè le informazioni più vicine alla previsione, quelle che il modello usa di più.

### 3.3 Che cosa sappiamo delle cause, e che cosa decidiamo

Il dataset non dice perché le misure mancano: guasto, manutenzione o trasmissione. Non conosciamo le cause.

Non possiamo nemmeno dire che le assenze siano casuali, cioè che ogni misura abbia la stessa probabilità di mancare. La quota cambia molto da stazione a stazione e da mese a mese, e il 53 per cento delle ore senza misura, 4.085 su 7.674, sta in sequenze di almeno sei ore.

Non sappiamo se una misura manchi proprio perché il valore era molto alto: direttamente non si può controllare, perché la misura mancante non la vediamo. Un controllo indiretto lo facciamo sul test, con le altre stazioni alla stessa ora (sezione 11.13).

Decidiamo quindi di non inventare il valore mancante quando è quello da prevedere: l'esempio non entra nell'addestramento né nell'errore, e lo contiamo a parte. Quando manca un ingresso, lo trattiamo nella preparazione dei dati (sezione 9.2).

## 4. Il target a sei ore

Per costruire un esempio prendiamo una stazione e un'ora di emissione, che indichiamo con *t*, e cerchiamo la misura della stessa stazione all'ora esatta *t* + 6. Se la riga esiste e ha il PM₂.₅, quello è il target. Se il valore manca, registriamo il target come assente e lo contiamo a parte.

Cerchiamo l'ora esatta e non la sesta riga successiva, perché in un file importato la riga successiva non corrisponde sempre a sei ore dopo. Poiché il calendario è completo, distinguiamo una riga assente da una misura mancante.

Ecco il riepilogo del comando che costruisce i target.

${evidence_targets}

Un esempio appartiene al test se il suo target cade dal 1° settembre 2016 in poi, anche se la previsione è emessa in agosto. Ad Aotizhongxin, la previsione emessa il 31 agosto alle 18 ha il target alla mezzanotte del primo settembre: fa parte del test, benché parta da misure di agosto. Le emissioni di agosto con il target a settembre sono 72, sei ore per dodici stazioni.

I conteggi di `build-targets` stanno in `outputs/development_targets.json`. Le 368.640 righe dello sviluppo, tolte le 72 emissioni con il target a settembre, lasciano 368.568 candidati, di cui 360.894 con misura futura disponibile. Le ultime 72 emissioni del calendario, di fine febbraio 2017, hanno il target oltre la fine dei dati e non si usano.

### 4.1 Come seguire un esempio nel programma

In `targets.py`, per ogni emissione il programma calcola l'ora del target, controlla che sia nel calendario e, per lo sviluppo, cerca la misura di quella stazione a quell'ora, registrandola come presente o mancante. Ogni riga ha quindi stazione, ora di emissione e ora del target.

## 5. L'esplorazione nello sviluppo

Ora guardiamo che cosa il modello dovrà prevedere e da quali informazioni potrà farlo.

### 5.1 Quanto cambiano i livelli nel tempo

${evidence_exploration}

`outputs/pm25_exploration.json` conta 360.966 misure di PM₂.₅, con mediana 55 e novantesimo percentile 179 microgrammi per metro cubo. La mediana è il livello tipico, il novantesimo percentile è il valore sotto cui cade il 90 per cento delle misure, cioè la parte alta. Calcolandoli mese per mese vediamo se cambiano insieme.

![PM₂.₅ per mese](../outputs/pm25_exploration.png)

**Figura 3.** Mediana e novantesimo percentile mensile del PM₂.₅ nello sviluppo.

La linea blu è il livello tipico del mese, quella tratteggiata il novantesimo percentile. A dicembre 2015 il novantesimo percentile arriva a 365 microgrammi per metro cubo. Due periodi possono quindi differire sia nel livello tipico sia nei picchi. Per questo valutiamo i modelli anche su periodi separati: un errore medio unico nasconderebbe queste differenze.

### 5.2 Forma delle distribuzioni e differenze fra siti

`analyze-data` raccoglie i conteggi di istogrammi e boxplot in `outputs/analysis/development_diagnostics.json`. Guardiamo prima la distribuzione complessiva, poi le differenze fra siti.

![Istogrammi delle misure](../outputs/analysis/figures/development_histograms.png)

**Figura 4.** Distribuzioni degli ingressi numerici e del target nello sviluppo. Frequenze in scala logaritmica.

In un istogramma l'altezza indica quante misure cadono in ogni intervallo; la scala verticale è logaritmica, quindi si vedono anche gli intervalli con pochi casi. Il PM₂.₅ ha una coda lunga a destra: molte concentrazioni basse o intermedie e alcune molto alte. Le precipitazioni si accumulano vicino a zero. Gli ingressi hanno quindi unità, scale e forme diverse.

${evidence_cardinality}

La cardinalità è il numero di valori distinti di ciascuna variabile, esclusi i mancanti. Il PM₂.₅ ne ha 865 su circa 361 mila misure, quindi la risoluzione di misura è limitata; nessuna variabile è costante.

La regola dell'intervallo interquartile (IQR, la distanza tra primo e terzo quartile) segnala i valori lontani dal centro, ma un valore segnalato può essere un episodio reale: lo controlliamo nella sezione 5.6.

${evidence_stations}

«Mean r» è la media delle correlazioni di Pearson tra la stazione e le altre undici: più è vicina a 1, più le sue misure si muovono con quelle degli altri siti.

![Boxplot delle stazioni](../outputs/analysis/figures/station_boxplots.png)

**Figura 5.** Distribuzione del PM₂.₅ per stazione tramite boxplot.

La tacca al centro della scatola è la mediana; la scatola va dal primo al terzo quartile e contiene la metà centrale delle misure. Dingling ha mediana 41 e una scatola più stretta di Dongsi, dove la mediana è 60. I punti esterni ai baffi sono omessi dal disegno per leggibilità ma restano nelle analisi. Le differenze fra siti giustificano l'analisi per stazione sul test (sezione 11.9).

### 5.3 La direzione del vento

${evidence_wind}

![Frequenze del vento](../outputs/analysis/figures/wind_frequencies.png)

**Figura 6.** Distribuzione delle direzioni del vento nello sviluppo.

Le direzioni sono sigle, non numeri, e non ha senso calcolarne una distanza. Il grafico conta le osservazioni per direzione: NE arriva a 34.581, e le 812 mancanti sono indicate a parte. Ne segue una scelta di preprocessing: colonne 0/1, una per categoria (sezione 9.2).

### 5.4 Quanto si muovono insieme le stazioni

Il coefficiente di Pearson misura quanto due serie si muovono insieme, da −1 a +1. Per ogni coppia usiamo solo le ore in cui entrambe hanno un valore. Se due stazioni stanno sopra la propria media nelle stesse ore, la correlazione è positiva, anche se le medie sono diverse.

![Matrice delle correlazioni](../outputs/analysis/figures/station_correlations.png)

**Figura 7.** Correlazioni di Pearson per coppia di stazioni nelle ore comuni.

Più il colore è scuro, più la correlazione è vicina a uno. Le coppie possono essere stimate su ore diverse, perché la disponibilità cambia.

Se un episodio interessa più zone, le altre stazioni all'ora di emissione descrivono il contesto. Ma una correlazione forte significa anche che la misura locale contiene già parte di quell'informazione. Per sapere se resta un guadagno confrontiamo le previsioni con e senza le altre stazioni, a parità di ingressi locali.

${evidence_bivariate}

![Ingressi all'emissione e concentrazione futura](../outputs/analysis/figures/development_associations.png)

**Figura 8.** PM₂.₅ futuro rispetto alla misura locale e alla mediana delle altre stazioni all'emissione.

I due pannelli usano gli stessi 356.603 casi completi. In verticale c'è il target a sei ore; in orizzontale, a sinistra il PM₂.₅ locale all'emissione, a destra la mediana delle altre stazioni. Ogni cella conta i casi e il colore più scuro indica un conteggio più alto. I casi più frequenti stanno in basso a sinistra, ma per un ingresso intorno a 200 il target può stare sia sopra sia sotto. La sola misura attuale, locale o di rete, dà quindi un'informazione parziale.

### 5.5 Quanto il PM₂.₅ somiglia a se stesso nel tempo

Ora guardiamo una stazione nel tempo. L'autocorrelazione è la correlazione tra il PM₂.₅ all'ora *t* e quello della stessa stazione *k* ore prima: vicina a 1 se l'ora passata somiglia molto all'attuale, vicina a 0 se non c'è relazione lineare. La calcoliamo per ciascuna stazione da 0 a 48 ore, solo nello sviluppo.

![Autocorrelazione del PM₂.₅](../outputs/analysis/figures/pm25_autocorrelation.png)

**Figura 9.** Autocorrelazione del PM₂.₅ nello sviluppo, da 0 a 48 ore, per stazione e in media.

*Indicare l'asse, poi la linea arancione, poi le tre linee tratteggiate.*

Sull'asse orizzontale c'è il ritardo in ore. Le linee blu sono le dodici stazioni, quasi sovrapposte; la linea arancione è la media; le linee tratteggiate segnano i ritardi usati come ingressi: 1, 6 e 24 ore.

${evidence_autocorrelation}

A un'ora la media è ${acf_lag1}: l'ora precedente è quasi uguale all'attuale, quindi il ritardo di un'ora dice soprattutto se la concentrazione sale o scende. A sei ore, l'orizzonte della previsione, la media è ${acf_lag6}: elevando al quadrato otteniamo la quota di variabilità spiegata dalla relazione lineare, circa il ${acf_lag6_variance_share}. Il livello attuale non basta e resta spazio per gli altri ingressi.

A ventiquattro ore la media è ${acf_lag24} e non c'è un picco: la curva passa da ${acf_lag23} a 23 ore a ${acf_lag24} a 24 e ${acf_lag25} a 25, continuando a scendere. Il ritardo di 24 ore è quindi motivato dall'idea di un ciclo giornaliero e non da questo grafico, e non abbiamo provato a toglierlo. A 48 ore la media è ${acf_lag48}, una relazione debole, coerente con la scelta di fermarci a 24.

I ritardi li avevamo scelti prima di calcolare questa curva: l'autocorrelazione li sostiene, chiaramente per 1 e 6 ore e solo in parte per 24, ma non li ha determinati.

### 5.6 Valori anomali validi e non validi

Un valore anomalo è lontano dagli altri, ma non per questo è sbagliato. Un anomalo valido è insolito ma reale, per esempio la concentrazione durante un forte episodio di inquinamento: va tenuto. Un anomalo non valido nasce da un errore, come un guasto o un codice speciale, e andrebbe corretto o escluso. La regola dell'IQR non dice in quale caso siamo, quindi facciamo due controlli.

Il primo cerca i valori fisicamente impossibili: concentrazioni nulle o negative, precipitazioni o vento negativi, punto di rugiada sopra la temperatura.

Il secondo guarda se i valori alti sono sostenuti dalle misure vicine. Un picco reale lascia traccia, perché il PM₂.₅ cambia gradualmente e le stazioni sono correlate; un errore isolato comparirebbe in una sola stazione e ora. Per ogni misura sopra il limite interquartile controlliamo se anche l'ora precedente della stessa stazione, oppure la mediana delle altre stazioni alla stessa ora, è sopra quel limite. I risultati sono nel blocco.

${evidence_extremes}

Il massimo è ${extreme_max_value} microgrammi per metro cubo, a ${extreme_max_station} il ${extreme_max_time}. Nell'ora precedente c'erano ${extreme_max_previous} e la mediana delle altre stazioni era ${extreme_max_others}: non è isolato. È però un numero tondo e potrebbe essere un limite di registrazione, ma non abbiamo una fonte per verificarlo.

Conserviamo i picchi: non ci sono valori impossibili, quasi tutte le misure più alte sono sostenute dall'ora precedente o dalle altre stazioni, e il compito comprende gli episodi intensi. Restano ${extreme_limit_unsupported} misure di almeno ${extreme_limit} microgrammi per metro cubo e ${extreme_above_unsupported} sopra il limite interquartile senza questo sostegno: non possiamo dire se siano errori e non abbiamo misurato il loro effetto. Un errore su più stazioni o più ore consecutive passerebbe inosservato.

Nella parte successiva confrontiamo i modelli con e senza le altre stazioni. Passo la parola a Liliana, che spiega come abbiamo costruito il confronto.

# Parte II. Come abbiamo confrontato i modelli

*Voce proposta: Liliana Maiello. Tenere visibile la sequenza riferimento semplice, ingressi, validazione e confronto. I modelli servono a isolare il contributo delle informazioni di rete.*

## 6. La persistenza e le metriche

Grazie, Chiara. Ora che abbiamo le coppie tra ora di emissione e misura futura, misuriamo la qualità delle previsioni. Partiamo dalla regola più semplice. Se alle otto la centralina registra 80 microgrammi per metro cubo, prevediamo 80 anche alle due del pomeriggio. Si chiama persistenza: mantiene la concentrazione attuale come previsione e non stima alcun parametro.

Perché la persistenza e non un **riferimento stagionale**? Per dati orari, quello stagionale userebbe il valore di ventiquattro ore prima del target, cioè il ciclo di un giorno, quindi diciotto ore prima dell'emissione. La misura dell'ora di emissione è invece sei ore prima del target e contiene l'informazione più recente. Con un ciclo giornaliero forte il **riferimento stagionale** potrebbe essere competitivo, ed è un'alternativa seria. Non l'abbiamo misurato, quindi non diciamo che sia peggiore: la nostra scelta è motivata, non un risultato.

Ecco l'output di `evaluate-persistence`, che salva i numeri in `outputs/persistence_baseline.json`.

${evidence_baseline}

Il comando conta 68.816 target osservati e 67.813 casi valutabili: negli altri 1.003 manca la misura all'ora di emissione, quindi la persistenza non può prevedere. Su questi casi ottiene MAE 26,60 e RMSE 48,64.

Partiamo dal residuo. Se prevediamo 80 e osserviamo 100, il residuo è meno 20; se prevediamo 120, è più 20. Il MAE prende il valore assoluto e ne fa la media: qui è la distanza media dalla misura futura, 26,60 microgrammi per metro cubo.

**MAE = (1/<i>n</i>) Σ<sub>i</sub> |ŷ<sub>i</sub> − <i>y</i><sub>i</sub>|.**

**RMSE = √[(1/<i>n</i>) Σ<sub>i</sub> (ŷ<sub>i</sub> − <i>y</i><sub>i</sub>)²].**

L'RMSE eleva al quadrato gli scarti, ne fa la media e prende la radice, quindi pesa di più gli errori grandi. Il MAE è la metrica principale e leggiamo l'RMSE accanto per accorgerci degli scarti grandi.

Distinguiamo poi due insiemi. Locale e rete li confrontiamo su tutti i target osservati. Con la persistenza usiamo i casi comuni, quelli in cui tutti i metodi hanno una previsione: altrimenti la differenza potrebbe dipendere dalle ore escluse.

## 7. Gli ingressi e la tabella di analisi

Il comando che costruisce gli ingressi stampa le righe condivise, il numero di variabili delle due versioni e, per ogni colonna, quanti valori mancano.

${evidence_feature_summary}

### 7.1 Che cosa sa la versione locale

La configurazione locale ha 14 variabili. Quattro sono il PM₂.₅ locale con ritardi di 0, 1, 6 e 24 ore. Con la previsione delle otto usiamo la misura delle otto (ritardo 0), delle sette (1), delle due di notte (6) e delle otto del giorno prima (24), quando disponibili. Il target è alle due del pomeriggio.

I ritardi danno più di una fotografia. Lo zero è il livello attuale, lo stesso della persistenza; l'uno dice se la concentrazione sale o scende; il sei copre le ore che precedono l'emissione; il ventiquattro riprende la stessa ora del giorno prima, nell'idea di un ciclo giornaliero che l'autocorrelazione non mostra chiaramente (sezione 5). Teniamo la storia breve per attribuire alle tre variabili di rete la differenza tra le versioni; altre combinazioni di ritardi non le abbiamo provate.

Altre quattro colonne sono ora e mese con seno e coseno, che rappresentano un ciclo: con i soli interi, le 23 e le 0 sembrerebbero lontane, mentre sul cerchio sono vicine.

Entrano infine temperatura, pressione, punto di rugiada, precipitazioni, velocità e direzione del vento all'emissione. Storia locale, calendario e meteo sono uguali nelle due configurazioni, quindi la differenza dipende solo dalle tre colonne di rete.

### 7.2 Che cosa aggiunge la versione con le altre stazioni

La versione di rete ha 17 colonne. Per ogni emissione prendiamo il PM₂.₅ misurato nello stesso istante nelle altre undici stazioni, escludendo quella da prevedere, già presente negli ingressi locali. Calcoliamo tre riepiloghi: la mediana, che descrive il livello centrale; l'intervallo interquartile, la dispersione della metà centrale; e il conteggio delle stazioni con misura, che indica quante misure sostengono il riepilogo.

**Perché tre riepiloghi e non undici colonne.** Il modello è unico per tutte le stazioni e le «altre undici» cambiano con la stazione da prevedere: una stessa colonna indicherebbe centraline diverse da un esempio all'altro. I tre riepiloghi hanno sempre lo stesso significato e restano calcolabili quando qualche stazione non ha la misura. Il prezzo è perdere l'informazione su quale stazione ha misurato che cosa, per esempio quella sopravento. Non abbiamo provato le colonne separate.

**Perché non gli altri inquinanti.** Ci sono anche PM₁₀, SO₂, NO₂, CO e O₃, ma la domanda riguarda un solo cambiamento: il PM₂.₅ delle altre stazioni. Con più variabili dovremmo aggiungerle a entrambe le configurazioni. È una scelta di perimetro, non un risultato: non abbiamo verificato se ridurrebbero l'errore.

### 7.3 La tabella di analisi

I modelli non leggono le righe dei CSV, ma una tabella in cui ogni riga è un esempio, con gli ingressi da una parte e il valore da prevedere dall'altra. Si chiama Analytics Base Table, ABT, e la costruiamo noi dai dodici CSV.

Nella nostra ABT ogni riga è una stazione e un'ora di emissione *t*. Tre colonne identificano l'esempio: stazione, ora di emissione e ora del target. Poi c'è il target, il PM₂.₅ della stessa stazione all'ora *t* + 6. Le altre colonne sono le feature, cioè gli ingressi: 14 nella versione locale e 17 con le altre stazioni.

| Gruppo di colonne | Colonne | Numero |
| :--- | :--- | ---: |
| Identificazione | station, forecast_time, target_time | 3 |
| Target | target_pm25 | 1 |
| Calendario | hour_sin, hour_cos, month_sin, month_cos | 4 |
| PM₂.₅ locale | pm25_lag_0h, pm25_lag_1h, pm25_lag_6h, pm25_lag_24h | 4 |
| Meteorologia | temp, pres, dewp, rain, wspm, wind_direction | 6 |
| Altre stazioni | other_pm25_median, other_pm25_iqr, other_pm25_count | 3 |

*Indicare le tre righe che cambiano fra locale e rete: le ultime tre.*

La ABT di sviluppo è `outputs/development_features.csv.gz`: 368.568 righe, di cui 360.894 con il target disponibile. I CSV originali non si toccano e la ABT è un file derivato. Per il test la stessa struttura si costruisce con le stesse definizioni, al momento della valutazione finale.

${evidence_development_record}

Nelle 368.568 righe candidate ci sono 688 mediane mancanti e 732 intervalli interquartili mancanti. La differenza di 44 sono i casi con una sola misura di rete: basta per la mediana, ma per l'IQR ne servono almeno due. Di questi ingressi si occupa la preparazione dei dati (sezione 9.2).

### 7.4 Quanta informazione si ripete tra gli ingressi

Calcoliamo la correlazione di Pearson tra le ${correlation_feature_count} feature numeriche della versione di rete: quattro di calendario, quattro ritardi del PM₂.₅, cinque meteorologiche e tre di rete. La direzione del vento è una categoria e non entra. Usiamo solo gli esempi di sviluppo con il target disponibile: il test non entra.

${evidence_correlations}

![Correlazioni tra le feature](../outputs/analysis/figures/feature_correlations.png)

**Figura 10.** Correlazioni di Pearson tra le feature numeriche dello sviluppo. «Rete» indica le variabili calcolate sulle altre stazioni.

*Indicare una cella, la diagonale e il blocco dei ritardi.*

Si incrocia una riga con una colonna: blu e arancione scuri sono relazioni lineari forti, le celle chiare deboli. Le coppie con coefficiente di almeno 0,7 in valore assoluto sono elencate nel blocco.

Sono di due tipi. I ritardi del PM₂.₅ sono correlati tra loro: il ritardo 0 con quello di un'ora a ${correlation_lag0_lag1} e con la mediana delle altre stazioni a ${correlation_lag0_median}. E temperatura, punto di rugiada, pressione e coseno del mese si muovono insieme durante l'anno.

Quando più ingressi portano la stessa informazione si parla di multicollinearità: in un modello lineare i coefficienti diventano instabili e il singolo coefficiente è difficile da interpretare, anche se le previsioni possono restare stabili. Ne teniamo conto nella scelta dei modelli (sezione 9.1).

La correlazione alta tra la mediana delle altre stazioni e il ritardo 0 dice che la rete porta in gran parte la stessa informazione della misura locale. È coerente con un miglioramento contenuto, ma non l'abbiamo testato separatamente. E Pearson misura solo relazioni lineari, non la causalità.

## 8. La validazione cronologica

Per scegliere le impostazioni senza toccare il test dividiamo lo sviluppo in quattro blocchi di validazione, di circa due mesi ciascuno, che iniziano a gennaio, marzo, maggio e luglio 2016. Ogni blocco è trattato come futuro: addestriamo solo con i dati precedenti alla sua prima emissione e valutiamo sui suoi target. L'addestramento cresce a ogni blocco, perché le osservazioni del blocco precedente a quel punto sono note.

Per la prima previsione di gennaio, il primo target è a mezzanotte del primo gennaio 2016 e la previsione parte il 31 dicembre alle 18. Il modello può usare solo risposte già note a quell'ora: un confine a mezzanotte lascerebbe entrare le ultime ore del 31 dicembre, ancora future. Per questo fissiamo il confine sull'ora di emissione effettiva.

Mescolare le righe a caso farebbe finire ore vicine, con ingressi e concentrazioni simili, sia nell'addestramento sia nella validazione. La stessa regola temporale vale per tutti i modelli e per entrambe le configurazioni.

![Blocchi di validazione e test nel tempo](../outputs/analysis/figures/protocol_timeline.png)

**Figura 11.** Il protocollo nel tempo. In azzurro il periodo di addestramento, in rosso mattone i quattro blocchi di validazione, in verde il test. La linea tratteggiata è l'inizio del test.

Ogni riga del disegno è un addestramento: il tratto colorato che segue la parte azzurra è il periodo su cui il modello viene valutato. L'ultima riga è il test.

## 9. I modelli

### 9.1 Quali modelli e perché

Questa è una domanda da aspettarsi, e rispondiamo in tre passi. Primo: i modelli della dispensa applicabili a una regressione sono la regressione lineare e Ridge, l'albero di regressione, la foresta casuale e il bagging, i k vicini, la macchina a vettori di supporto per la regressione (SVR) e le reti neurali, anche ricorrenti. Regressione logistica, SVM di classificazione e ID3 prevedono classi, e PCA e mappe dei dati sono tecniche non supervisionate.

Secondo: perché ne usiamo tre. La domanda riguarda gli ingressi, non il modello: vogliamo sapere se le altre stazioni cambiano l'errore a parità di modello. Servono pochi modelli ben motivati, con ipotesi diverse: se il vantaggio compare con tutti, non dipende da una sola famiglia.

Il primo è Ridge, la linea di base lineare: i coefficienti si leggono e la penalità serve per ingressi molto correlati, come ritardi e stazioni. Ha un solo iperparametro, α, che mettiamo alla prova nella sezione 10.5. Il secondo è la Random Forest, la foresta casuale: tanti alberi indipendenti, di cui si fa la media. Il terzo è il gradient boosting: alberi costruiti uno dopo l'altro, ciascuno corregge gli errori dei precedenti. Foresta e boosting rappresentano soglie e interazioni, per esempio fra vento e concentrazione, senza che le scriviamo noi, ma combinano gli alberi in modo opposto.

Terzo: perché non gli altri. La regressione senza penalità darebbe risultati molto vicini a Ridge. Lasso ed Elastic Net servono a scartare ingressi, che qui sono pochi. Le funzioni di base con interazioni ci farebbero scrivere a mano ciò che gli alberi trovano da soli. Albero singolo e bagging sono la base di foresta e boosting. K vicini e SVR con kernel sono costosi con centinaia di migliaia di righe. Le reti neurali richiedono molta messa a punto e sono meno leggibili, e una ricorrente cambierebbe il disegno. I modelli esclusi non li abbiamo addestrati: la loro esclusione è una motivazione teorica e pratica, non un risultato.

Il MAE è la metrica principale perché risponde alla domanda più diretta: di quanti microgrammi sbagliamo in media. Addestriamo però con la perdita quadratica, la funzione che il modello cerca di rendere piccola: la perdita guida l'addestramento, la metrica misura la qualità sui dati nuovi. Una perdita assoluta sarebbe più coerente con il MAE ed è fra i passi successivi.

Per gli iperparametri, Ridge e boosting partono dai valori predefiniti di scikit-learn. Per la foresta ne usiamo un terzo delle variabili a ogni divisione, per avere alberi diversi, e almeno venti righe per foglia. Le impostazioni sono uguali per le due configurazioni e per tutti i blocchi, e quelle di Ridge e boosting le mettiamo alla prova nella sezione 10.5. Confrontando modelli diversi confrontiamo procedure complete, compreso il trattamento dei mancanti.

### 9.2 Come prepariamo gli ingressi per Ridge

Ridge lavora solo con numeri, senza mancanti. Sostituiamo le assenze di ogni colonna numerica con la mediana dell'addestramento (imputazione), poi standardizziamo: sottraiamo la media e dividiamo per la deviazione standard, entrambe stimate sull'addestramento. Un valore standardizzato dice di quante deviazioni standard si allontana dalla media, così le colonne hanno scale confrontabili quando penalizziamo i coefficienti.

**Perché la mediana e non la media.** Pochi valori molto alti, come nei picchi, spostano la media ma quasi non la mediana, che rappresenta meglio un'ora tipica quando la distribuzione ha una coda lunga.

Per il vento usiamo una colonna 0/1 per direzione, per esempio NE vale 1 quando il vento viene da nord-est. Le assenze hanno una categoria propria, e le categorie sono quelle viste nell'addestramento. Il controllo conta anche le righe di validazione con una direzione mai vista: nei nostri blocchi sono zero.

Mediane, medie, deviazioni standard e categorie sono stimate solo sull'addestramento e riapplicate a validazione e test. Calcolare una mediana sull'intero dataset prima di dividere farebbe contribuire le misure future a una trasformazione usata per il passato, quindi il preprocessing è stimato dentro ciascun blocco. Il controllo conta le celle mancanti prima della trasformazione e verifica che dopo tutti gli ingressi siano numeri finiti. Non tocca il target: imputarlo cancellerebbe il dato con cui verifichiamo la previsione.

Questo è l'output di `audit-preprocessing`, letto sul primo blocco; le stesse righe ci sono per tutti e quattro.

${evidence_preprocessing}

Il primo blocco ha 292.008 righe di addestramento e 17.126 target di validazione. L'ultimo target ammesso è alle 17 del 31 dicembre: il vincolo esclude 70 target osservati noti solo dopo la prima emissione. La mediana della misura locale all'emissione, sull'addestramento, è 58 microgrammi per metro cubo, e se in validazione manca questo ingresso usiamo 58. Le altre colonne hanno ciascuna la propria mediana.

Le celle mancanti passano da 665 (locale) e 689 (rete) a zero, senza perdere esempi: restano tutti i 17.126. Le colonne passano a 30 e 33 perché il vento diventa un insieme di indicatori 0/1. Lo stesso controllo passa in tutti e quattro i blocchi. In `preprocessing.py` il filtro che seleziona le righe ammissibili è separato dal trasformatore che prepara gli ingressi.

I limiti sono due. Durante una lunga interruzione la mediana indica il livello tipico, non quanto la concentrazione è alta in quel momento. E non abbiamo provato altre strategie, come riportare avanti l'ultima misura o aggiungere una colonna che segnala l'assenza. Foresta e boosting accettano invece i numerici mancanti così come sono.

### 9.3 Ridge, il modello lineare regolarizzato

Una regressione lineare prevede sommando una costante, l'intercetta, e il prodotto di ogni ingresso per il suo coefficiente, stimato sull'addestramento. Con Ridge, alla somma degli errori quadratici aggiungiamo la somma dei quadrati dei coefficienti moltiplicata per α, il parametro che regola la penalità.

**Obiettivo di Ridge = Σ<sub>i</sub> (<i>y</i><sub>i</sub> − ŷ<sub>i</sub>)² + α Σ<sub>j</sub> <i>w</i><sub>j</sub>².**

Il primo termine ricostruisce le concentrazioni osservate, il secondo rende costosi i coefficienti molto grandi. È utile perché ritardi e riepilogo di rete contengono in parte lo stesso segnale: senza penalità due coefficienti grandi di segno opposto potrebbero compensarsi nell'addestramento, e la soluzione sarebbe sensibile a piccole variazioni.

Usiamo α = 1 in entrambe le configurazioni. Ognuna ha i propri coefficienti, ma stesse righe, stessa regola temporale e stessa penalità, quindi il confronto misura che cosa guadagniamo introducendo le tre colonne di rete. La sensibilità ad α la controlliamo nella sezione 10.4.

**Il compromesso tra bias e varianza.** La varianza indica quanto il modello cambierebbe stimandolo su dati diversi; il bias è l'errore sistematico di un modello troppo vincolato. Aumentando α i coefficienti si riducono: la varianza scende e il bias cresce. Con α = 0 non c'è penalità.

**Perché Ridge e non le alternative lineari.** OLS minimizza solo gli errori quadratici; Lasso usa una penalità sui valori assoluti che può azzerare coefficienti, cioè escludere ingressi; Elastic Net le combina. I nostri ingressi sono pochi, scelti da noi e correlati: vogliamo ridurre i coefficienti instabili, non selezionare variabili.

### 9.4 Random Forest

L'albero di regressione divide i dati con domande come «la misura locale è inferiore a questa soglia?» e in ogni gruppo finale, la foglia, prevede la media dei valori osservati. Un albero solo è instabile: se i dati cambiano un po', cambia molto. Ha una varianza alta.

La Random Forest ne costruisce molti e fa la media delle previsioni.

**<i>F</i>(<i>x</i>) = (1/<i>B</i>) Σ<sub>b</sub> <i>h</i><sub>b</sub>(<i>x</i>).**

Per rendere diversi gli alberi, ognuno vede un campione di righe estratto con ripetizione, il bootstrap, e a ogni divisione sceglie solo fra una parte delle variabili, presa a caso. Sbagliano in modo diverso e la media riduce la varianza.

Fissiamo ${forest_trees} alberi, un terzo delle variabili a ogni divisione e almeno ${forest_leaf_rows} righe per foglia, con un seme casuale fisso per ottenere gli stessi numeri a ogni esecuzione. Il vento diventa una colonna 0/1 per direzione, come per Ridge, mentre i numerici mancanti restano tali: a ogni divisione l'albero decide da quale parte mandarli.

### 9.5 Gradient boosting a istogrammi

Anche nel boosting il mattone è l'albero di regressione, e le ramificazioni successive permettono di usare le variabili in modo condizionato: il contributo della rete può variare quando la misura locale è già alta.

Il boosting parte da una previsione iniziale e aggiunge alberi in sequenza. Con la perdita quadratica, ogni nuovo albero approssima la correzione ancora necessaria, cioè gli scarti tra osservato e previsione corrente: se un gruppo è sottostimato, la correzione è positiva. Il tasso di apprendimento stabilisce quanta parte della correzione entra a ogni passo.

**<i>F</i><sub>m</sub>(<i>x</i>) = <i>F</i><sub>m−1</sub>(<i>x</i>) + η <i>h</i><sub>m</sub>(<i>x</i>).**

La variante a istogrammi raggruppa i valori numerici in intervalli quando cerca le soglie, gestisce direttamente i mancanti e tratta il vento come categoria, a partire da quelle dell'addestramento. Fissiamo 100 iterazioni, tasso 0,1, al massimo 31 foglie per albero e seme 42. L'arresto anticipato, che fermerebbe il boosting prima delle 100 iterazioni, è disattivato.

Il confronto tra famiglie include anche le differenze nella gestione degli ingressi: per attribuire un divario alla sola non linearità servirebbe un esperimento che isolasse quella scelta.

## 10. La validazione: risultati e prove

### 10.1 Che cosa migliora sui blocchi di sviluppo

Ecco gli output di `evaluate-ridge`, `evaluate-forest` ed `evaluate-boosting`, con i risultati salvati nei tre file di validazione sotto `outputs/`.

${evidence_ridge_validation}

${evidence_forest_validation}

${evidence_boosting_validation}

Sui 68.816 target di validazione confrontiamo la rete con la configurazione locale, tenendo fissi modello e casi. La differenza tra il MAE con la rete e quello locale è il Δ MAE: meno 1,06 per Ridge, meno 0,80 per la foresta e meno 0,73 per il boosting. Il segno negativo indica una riduzione dell'errore. Accanto leggiamo l'RMSE, per vedere se migliorano anche gli scarti grandi.

Nel boosting il MAE scende mentre l'RMSE sale leggermente, da 41,47 a 41,59: la media degli scarti assoluti può migliorare anche se peggiora quella degli scarti quadratici. È il motivo per cui affianchiamo le due metriche; per capire quali casi producono la differenza servono gli errori individuali o per fascia.

Sui casi comuni alla persistenza, che ha MAE 26,60, Ridge locale fa peggio con 26,86; con la rete arriva a 25,89 e la batte. La foresta la batte già locale, con 25,01, e con la rete arriva a 24,28; il boosting con la rete è il migliore, con 23,70.

### 10.2 Dall'addestramento ai periodi successivi

Fin qui abbiamo confrontato rete e locale sui dati di validazione. Ora vediamo quanto cambia l'errore rispetto alle righe su cui il modello è stato stimato. Per ciascun blocco e configurazione facciamo un solo addestramento e calcoliamo il MAE prima sull'addestramento e poi sulla validazione; i comandi salvano entrambi i risultati. L'addestramento aggrega **${training_row_uses} usi di righe**, perché con la finestra che cresce una stessa riga può entrare in più blocchi. La validazione aggrega invece 68.816 target di periodi distinti.

![Errore di addestramento e di validazione](../outputs/analysis/figures/training_validation.png)

**Figura 12.** MAE di addestramento (cerchio vuoto) e di validazione (cerchio pieno) per i tre modelli, con e senza le altre stazioni.

La lunghezza di ogni segmento è il divario tra i due errori, e la posizione del cerchio pieno rispetto a quello vuoto ne dice il verso.

Per Ridge e boosting il MAE di validazione complessivo è più basso di quello di addestramento. Per la foresta è il contrario: con le altre stazioni sbaglia 20,70 in addestramento e 24,36 in validazione, perché i suoi alberi profondi si adattano molto ai dati visti. Il boosting con le altre stazioni, nel blocco di marzo, passa da circa 25,84 sull'addestramento a 27,98 in validazione; in quello di luglio da 25,57 a 19,58. È lo stesso protocollo in periodi diversi, e anche la persistenza, che non stima parametri, ha errori più bassi negli ultimi due blocchi: il calendario conta. Il divario va quindi letto insieme ai periodi, e il test resta la verifica su un periodo separato.

### 10.3 Quali ingressi producono il guadagno

Con `analyze-validation` abbiamo aggiunto gli ingressi in due tappe: prima solo la mediana, poi IQR e conteggio. Il primo passaggio, dal locale alla mediana, riduce il MAE di circa 0,94 per Ridge, 0,79 per la foresta e 0,67 per il boosting. Il secondo riduce meno.

| Modello | Locale | + mediana | Rete | Δ con mediana | Δ ulteriore |
| :--- | ---: | ---: | ---: | ---: | ---: |
${evidence_ablation_rows}

La parte maggiore del guadagno arriva già con la mediana. Il secondo scarto misura IQR e conteggio insieme, dopo la mediana: per isolare ciascuna variabile servirebbe un altro ordine.

Questa prova si chiama **studio di ablazione**: si aggiunge o si toglie un gruppo di ingressi, tenendo fissi modello e casi, per vedere quanto contribuisce. È diversa dall'analisi di sensibilità, che tiene fissi gli ingressi e varia un iperparametro, e dall'ottimizzazione degli iperparametri, che cerca il valore con l'errore più basso.

![Ingressi di rete aggiunti in due tappe](../outputs/analysis/figures/ablation_steps.png)

**Figura 13.** MAE di validazione aggiungendo gli ingressi di rete in due tappe. Ogni pannello ha la propria scala verticale.

Le scale verticali sono diverse, quindi tra un pannello e l'altro si confrontano i numeri scritti sui punti e non le altezze.

L'ablazione dice quanto vale la rete riaddestrando il modello. Resta una seconda domanda: a quali ingressi si appoggia il modello già stimato? La misuriamo con l'**importanza per permutazione**. Sui casi di validazione rimescoliamo a caso i valori di un ingresso tra le righe dello stesso blocco, rompendo il suo legame con il target, e ricalcoliamo il MAE senza riaddestrare: più sale, più le previsioni dipendevano da quell'ingresso. `analyze-importance` lo fa per i modelli con le altre stazioni, con cinque rimescolamenti, per ogni ingresso e per quattro famiglie: il PM₂.₅ della stazione (i ritardi), le altre stazioni, il meteo e il calendario.

${evidence_importance}

![Importanza per permutazione](../outputs/analysis/figures/permutation_importance.png)

**Figura 14.** Aumento del MAE di validazione quando un ingresso, o una famiglia di ingressi, viene rimescolato. Barre più lunghe indicano che il modello si appoggia di più a quell'ingresso.

Le due famiglie di PM₂.₅ sono le più importanti. Rimescolando le altre stazioni il MAE sale di 9,98 µg/m³ in Ridge, 10,10 nella foresta e 9,29 nel boosting; rimescolando i ritardi della stazione di 7,85, 9,84 e 7,73. Il meteo viene dopo e il calendario pesa poco. Tra i singoli ingressi spiccano la mediana delle altre stazioni e il PM₂.₅ all'ora di emissione.

Questi aumenti sono molto più grandi del guadagno di circa 1 µg/m³ dell'ablazione, senza contraddizione: nell'ablazione il modello viene riaddestrato senza la rete e recupera l'informazione dagli altri ingressi, qui resta quello stimato con la rete e riceve valori sbagliati.

Due avvertenze. In Ridge rimescolare il solo ritardo zero pesa più che rimescolare tutti i ritardi insieme (12,98 contro 7,85): la nostra interpretazione è che un solo ritardo rimescolato crei righe in cui la misura attuale è incompatibile con quelle delle ore precedenti. Per questo gli aumenti non si sommano e gli ingressi correlati vanno letti per famiglie. Inoltre l'importanza descrive come il modello usa gli ingressi, non che cosa causa il PM₂.₅.

### 10.4 Quanto dipende dalle impostazioni

![Sensibilità degli iperparametri](../outputs/analysis/figures/validation_sensitivity.png)

**Figura 15.** Sensibilità del MAE di validazione alla penalità di Ridge e al numero massimo di foglie del boosting.

Abbiamo variato α in Ridge e il numero massimo di foglie nel boosting, sugli stessi quattro blocchi, confrontando in ogni pannello locale e rete. Con le penalità provate il MAE di Ridge cambia poco; con i limiti di foglie provati il boosting con la rete resta migliore del locale. I due assi verticali hanno scale diverse, quindi si leggono le unità di ciascun pannello. Per la foresta non abbiamo variato le impostazioni.

### 10.5 La ricerca degli iperparametri

Fin qui abbiamo variato un parametro alla volta. Con `tune-models` facciamo una ricerca vera, sui quattro blocchi di validazione e mai sul test. Per Ridge proviamo sette valori di α, da 0,01 a 10.000. Per il boosting tutte le combinazioni di tre tassi di apprendimento (0,05, 0,1 e 0,2), tre limiti di foglie (15, 31 e 63) e sette numeri di iterazioni tra 25 e 500: 3 × 3 × 7 = 63 combinazioni per ciascuna configurazione di ingressi. Il criterio è il MAE di validazione complessivo. Il codice controlla che, alle impostazioni iniziali, la ricerca ritrovi i numeri già salvati; altrimenti si ferma.

Non addestriamo un modello per ogni numero di iterazioni: un boosting da 500 alberi contiene già le previsioni a 25, 50 o 100 alberi, che `staged_predict` restituisce con un solo addestramento.

Questa è la tabella salvata in `outputs/analysis/hyperparameter_search.json`, con la combinazione migliore e la scelta iniziale per ciascun insieme di ingressi. La commentiamo dopo il grafico.

| Ingressi | Posizione | η | Foglie | Iterazioni | MAE validazione | MAE addestramento |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${search_rows}

![Ricerca degli iperparametri](../outputs/analysis/figures/hyperparameter_search.png)

**Figura 16.** MAE di validazione al variare di α in Ridge e delle iterazioni nel boosting con le altre stazioni.

*Indicare prima il pannello di sinistra, poi quello di destra, e per ultima la linea verticale.*

Il pannello di sinistra è Ridge, con una linea per il locale e una per la rete. Sull'asse orizzontale c'è α in scala logaritmica, su quello verticale il MAE di validazione. La curva è praticamente piatta: tra α = 0,01 e α = 100 il MAE cambia meno di un millesimo di microgrammo, e peggiora solo con α = 10.000, di circa 0,20. Con variabili standardizzate e decine di migliaia di righe la penalità incide poco, quindi α = 1 non è una scelta critica. Con una penalità quasi nulla (α = 0,01) il MAE è quasi identico: non ci aspettiamo differenze apprezzabili rispetto alla regressione senza penalità (OLS), che non abbiamo addestrato.

Il pannello di destra è il più istruttivo: boosting con la rete e 31 foglie, al variare delle iterazioni, con una curva per ciascuno dei tre tassi. Seguiamo quella con tasso 0,1, la nostra scelta. La linea tratteggiata è l'errore di addestramento: scende di continuo, da circa 29,4 a 22,0 microgrammi passando da 25 a 500 alberi, perché più alberi si adattano meglio ai dati visti. La linea continua è l'errore di validazione: scende fino a un minimo di 23,82 a 100 iterazioni e poi risale fino a 24,26. Quando le linee si allontanano il modello impara particolarità dei periodi passati che non si ripetono: è il sovradattamento. L'opposto, il sottoadattamento, è un modello troppo semplice, che sbaglia anche sui dati visti. La linea verticale segna le 100 iterazioni scelte all'inizio e cade proprio sul minimo.

Qui chiudiamo una questione aperta: in validazione l'errore è a volte più basso che sull'addestramento, ma questo non dimostra l'assenza di sovradattamento, perché i periodi hanno difficoltà diverse. La curva cambia solo la flessibilità del modello a parità di dati ed è il confronto più pulito.

Con le altre stazioni la combinazione migliore ha tasso 0,05, 31 foglie e 150 iterazioni: 23,73 contro 23,82, un guadagno di 0,09 microgrammi, circa lo 0,4 per cento; la scelta iniziale è nona su 63. Con gli ingressi locali è terza, a un centesimo dalla migliore: 24,55 contro 24,54. Sono differenze molto più piccole del contributo delle altre stazioni, e ottimistiche, perché la migliore di sessantatré prove sugli stessi dati sembra sempre migliore di quanto sia.

La decisione è mantenere le impostazioni iniziali: la scelta non è critica e non cambia le conclusioni. Non ripetiamo il test con la combinazione migliore, perché sceglieremmo guardando il test. La ricerca riguarda Ridge e boosting; la foresta resta con le impostazioni della sezione 9.4.

### 10.6 Le previsioni negative

Un modello di regressione può prevedere concentrazioni negative, impossibili. In validazione abbiamo 1.722 previsioni sotto zero per Ridge locale e 1.575 con la rete, contro 17 e 12 per il boosting. Per misurarne l'effetto portiamo a zero le sole previsioni negative e ricalcoliamo gli errori: è lecito, perché i target non sono mai negativi.

| Metodo | Cambiate in validazione | MAE prima → dopo | RMSE prima → dopo |
| :--- | ---: | ---: | ---: |
${evidence_bounds_rows}

La foresta non ha previsioni da correggere: fa la media di concentrazioni osservate, mai negative.

Azzerare una previsione negativa non può far crescere l'errore, perché il target non è negativo, e le previsioni già positive restano invariate. I punteggi principali usano le previsioni originali.

Fin qui abbiamo usato lo sviluppo per costruire il confronto e fare i controlli. Passo la parola a Diego, che spiega che cosa troviamo applicando le impostazioni di riferimento al periodo riservato al test.

# Parte III. Risultati, limiti e risposta finale

*Voce proposta: Diego Scherzo. Mostrare prima il confronto complessivo, poi scegliere un grafico per spiegare perché la media va letta insieme alla diagnostica.*

## 11. Il test finale e la diagnosi degli errori

Grazie, Liliana. Passiamo a un periodo successivo, separato dallo sviluppo: i target dal primo settembre 2016 al 28 febbraio 2017. Le sei configurazioni, cioè Ridge, Random Forest e boosting, ciascuna locale e con le altre stazioni, vengono riaddestrate una volta con le impostazioni usate in validazione, e da quel momento i parametri restano fissi. Ecco l'output di `evaluate-test`, da cui prendiamo tutti i numeri che seguono.

${evidence_holdout}

La prima previsione del test è emessa il 31 agosto alle 18, e per addestrare usiamo solo target già noti a quell'ora: l'ultimo ammesso è quello delle 17. Restano 360.822 esempi osservati. I 72 target di sviluppo fra le 18 e le 23 del 31 agosto sono esclusi perché a quell'ora non erano noti. Non vanno confusi con le 72 emissioni di agosto il cui target cade a settembre: quelle appartengono al test.

Durante il test aggiorniamo gli ingressi con le misure disponibili a ciascuna ora di emissione: il ritardo zero di una previsione di settembre è la misura di quell'ora. I coefficienti di Ridge e gli alberi di foresta e boosting restano invece quelli stimati prima del test. Aggiornare gli ingressi non è aggiornare il modello.

Dei 52.128 candidati di test, 51.063 hanno un target osservato; negli altri 1.065 la riga c'è ma il PM₂.₅ futuro manca. Per confrontare con la persistenza serve anche la misura all'emissione: i casi completi sono 50.435, il 98,77% dei target osservati. Il codice salva ogni previsione con stazione, ora di emissione, ora del target e valore osservato, così possiamo ricostruire i casi usati in ogni confronto.

### 11.1 La risposta alla domanda

Sui 51.063 target osservati il MAE scende con la rete da 37,49 a 35,98 per Ridge, da 34,89 a 33,71 per la foresta e da 34,65 a 33,60 per il boosting. Calcolando lo scarto prima di arrotondare, le riduzioni sono 1,51, 1,18 e 1,04 microgrammi per metro cubo, pari al 4,04%, 3,38% e 3,01%. Vengono dalle righe «overall» del blocco, cioè da tutti i target osservati; le righe «common» aggiungono la persistenza.

Le misure di rete, riepilogate come abbiamo descritto, abbassano quindi l'errore medio del test per tutti e tre i modelli. Ridge guadagna di più con la rete, e il boosting con la rete ha il MAE finale più basso: sono due letture dello stesso blocco, il guadagno interno a un modello e il livello finale tra procedure.

Nel test scende anche l'RMSE di tutti i modelli: nel boosting da 58,89 a 57,42, mentre in validazione era leggermente salito. I numeri del test non li usiamo per cambiare le impostazioni.

Sui 50.435 casi comuni la persistenza ha MAE 38,29, Ridge con la rete 35,85, la foresta con la rete 33,60 e il boosting con la rete 33,49. I numeri sono confrontabili perché ogni metodo è valutato sulle stesse stazioni alle stesse ore. Il boosting con la rete riduce il MAE di circa 4,80 rispetto alla persistenza: è il confronto tra due procedure complete, il modello con tutti i suoi ingressi contro la sola misura attuale. Il contributo della sola rete si legge invece tra boosting locale e di rete.

![MAE sul test dei metodi a confronto](../outputs/analysis/figures/test_mae.png)

**Figura 17.** MAE sul test nei casi comuni alla persistenza, con e senza le altre stazioni. L'asse non parte da zero, per rendere visibili le differenze.

Nel disegno il salto tra Ridge e i due modelli ad alberi è più grande del guadagno che ciascun modello ottiene dalle altre stazioni.

### 11.2 Come si ottiene lo scarto appaiato

Prendiamo il primo caso di `holdout_predictions.csv.gz` in cui possiamo confrontare tutti i metodi. Per ciascun metodo calcoliamo previsione meno misura osservata, cioè il residuo: negativo indica una sottostima, positivo una sovrastima.

${evidence_test_record}

Per quel caso Ridge locale sbaglia di 22,50 microgrammi per metro cubo e Ridge con la rete di 19,65: la differenza tra i due errori assoluti è circa meno 2,85. La foresta e il boosting, invece, sovrastimano. Ripetendo il calcolo per tutti i casi e facendo la media di queste differenze otteniamo il Δ MAE, lo stesso risultato che si ha calcolando prima i due MAE e poi sottraendoli, perché usano gli stessi casi.

`score_model` applica ai residui allineati le maschere che selezionano i casi osservati e quelli comuni. La diagnostica raggruppa le stesse previsioni già salvate, quindi i grafici per stazione o per fascia leggono gli stessi errori da un'altra angolazione.

![Due settimane di previsioni](../outputs/analysis/figures/forecast_example.png)

**Figura 18.** PM₂.₅ misurato e previsioni con le altre stazioni ad Aotizhongxin, nelle due settimane attorno al valore più alto misurato in quella stazione nel test.

La finestra è scelta attorno a un massimo, quindi mostra un momento difficile e non un campione rappresentativo del test. Le tre previsioni seguono le salite e le discese lente. Sul picco più alto arrivano dopo e restano molto più basse: a sei ore di distanza gli ingressi non contengono ancora quella salita in tutta la sua ampiezza. Questa spiegazione è una lettura del disegno, non una prova.

### 11.3 Quanto è stabile il guadagno

Per vedere quanto il guadagno dipenda dai giorni osservati ricampioniamo blocchi di giorni consecutivi, tenendo insieme le coppie di errori dello stesso caso e lasciando i modelli fissi, con 10.000 estrazioni. La durata del blocco è una scelta, perché blocchi corti trattano i giorni come più indipendenti di quanto siano: proviamo 3, 7 e 14 giorni.

${interval_rows}

![Intervalli del guadagno](../outputs/analysis/figures/mae_intervals.png)

**Figura 19.** Δ MAE sul test (punto) e intervallo al 95% per blocchi di 3, 7 e 14 giorni. La linea spessa è la durata principale, 7 giorni.

Gli intervalli dei tre modelli si sovrappongono: il disegno sostiene il segno del guadagno di ciascuno, non una classifica tra i tre guadagni.

Con blocchi di sette giorni l'intervallo al 95 per cento del Δ MAE va da meno 1,83 a meno 1,12 per Ridge, da meno 1,65 a meno 0,69 per la foresta e da meno 1,56 a meno 0,56 per il boosting; con 3 e 14 giorni cambia poco. Sono sempre sotto lo zero: nel test il segno del guadagno non dipende da pochi giorni. Non includono però l'incertezza dovuta alla stima dei modelli, che sono fissi, né quella verso altri anni o altre stazioni.

### 11.4 Perché l'errore nel test è più alto che in validazione

Una domanda possibile: perché i numeri del test, intorno a 34, sono peggiori di quelli della validazione, intorno a 24? Non è sovradattamento: peggiora anche la persistenza, che non stima parametri, da 26,60 a 38,29. È cambiato il periodo, non il modello.

| Periodo del target | Casi | Mediana | P90 | Casi ≥ 179 µg/m³ | MAE persistenza |
| :--- | ---: | ---: | ---: | ---: | ---: |
${period_shift_rows}

La validazione copre da gennaio ad agosto 2016, il test da settembre 2016 a febbraio 2017. Nel test la mediana è 58 contro 44, il P90 223 contro 133, e i casi sopra 179 sono il 16,4 per cento contro il 5,2. Gli errori assoluti crescono con la concentrazione (sezione 11.6), quindi un periodo più inquinato è più difficile. Inoltre nei blocchi di validazione non compaiono autunno e inverno 2016, perciò non leggiamo i punteggi di validazione come stima dell'errore in quelle stagioni. È una lettura a posteriori: non separa l'effetto della stagione da quello del particolare anno.

### 11.5 Dove stanno sovrastime e sottostime

![Ridge, osservato e previsto](../outputs/analysis/figures/holdout_ridge_predictions.png)

**Figura 20.** Confronto osservato e previsto per Ridge su tutti i target osservati del test.

In orizzontale c'è il PM₂.₅ osservato, in verticale quello previsto. Se coincidono, il caso cade sulla diagonale; sopra la diagonale il modello sovrastima, sotto sottostima. Il colore indica quante previsioni cadono nella stessa cella. I pannelli confrontano locale e rete con gli stessi assi e target.

In Ridge la cella più popolata sta poco sopra la diagonale, con misure osservate di circa 3–20 microgrammi per metro cubo e previsioni di circa 20–37; verso destra compaiono sottostime di concentrazioni alte.

![Random Forest, osservato e previsto](../outputs/analysis/figures/holdout_forest_predictions.png)

**Figura 21.** Confronto osservato e previsto per la Random Forest sugli stessi target.

La foresta ha la cella più affollata sulla diagonale, con osservato e previsto fra circa 3 e 20, e non produce mai valori negativi.

![Boosting, osservato e previsto](../outputs/analysis/figures/holdout_boosting_predictions.png)

**Figura 22.** Confronto osservato e previsto per il boosting sui medesimi target del grafico di Ridge.

Nel boosting la cella più affollata è attraversata dalla diagonale, con osservato e previsto entrambi tra circa 3 e 20. Le celle più chiare e lontane mostrano che restano scarti importanti. La scala dei conteggi è logaritmica, e per giudicare gli episodi rari bisogna leggere il grafico insieme ai risultati per fascia (sezione 11.11).

### 11.6 Che cosa dicono i residui

Finora abbiamo letto gli errori come medie. Con `diagnose-residuals` guardiamo com'è fatto l'errore. Il residuo è la previsione meno l'osservazione, quindi negativo è una sottostima. La figura usa i tre modelli con le altre stazioni sui 51.063 target osservati.

![Diagnostica dei residui](../outputs/analysis/figures/residual_diagnostics.png)

**Figura 23.** Residui del test. Nei primi tre pannelli, residuo contro previsione per Ridge, Random Forest e boosting. Nel quarto, grafico dei quantili contro una normale.

*Indicare prima il ventaglio che si apre a destra nei primi tre pannelli, poi le code nel quarto.*

Nei primi tre pannelli, uno per modello, in orizzontale c'è la previsione e in verticale il residuo. Se l'errore avesse la stessa grandezza a ogni livello, vedremmo una banda di larghezza costante attorno allo zero. La nuvola invece si allarga verso destra: più alta è la previsione, più grande è l'errore. Si chiama eteroschedasticità, cioè una variabilità degli errori che cambia con il livello della previsione. Nel boosting la deviazione standard dei residui è circa 12 microgrammi nel quinto più basso delle previsioni e circa 98 nel più alto, quasi otto volte: non esiste un unico errore tipico, e un intervallo di previsione di larghezza fissa sarebbe sbagliato.

Il quarto pannello è un grafico dei quantili: confronta i residui ordinati con quelli di una normale e, se fossero normali, i punti starebbero sulla diagonale. Al centro ci stanno quasi, agli estremi se ne allontanano: gli errori grandi sono più frequenti di quanto una normale prevederebbe, e la coda sinistra, quella delle sottostime, è più lunga.

| Modello | Residuo medio | Mediana | DS | Asimmetria | Curtosi in eccesso | R² |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${residual_rows}

La tabella lo conferma. Il residuo medio è vicino a zero, circa 0,27 per Ridge, meno 0,73 per la foresta e meno 1,00 per il boosting, ma la mediana è positiva, circa 4,2, 2,6 e 2,0: la maggior parte dei casi è lievemente sovrastimata e pochi casi molto sottostimati riportano la media verso zero. L'asimmetria è negativa, quindi la coda più lunga è quella delle sottostime. La curtosi in eccesso, zero per una normale, è circa 11 per Ridge e 12 per i due modelli ad alberi: le code sono pesanti.

Per questo non usiamo test di normalità né intervalli che la presuppongono: l'incertezza la valutiamo ricampionando i giorni. L'R², circa 0,65 per Ridge e 0,66 per foresta e boosting, confronta l'errore quadratico del modello con quello di una previsione costante pari alla media: non è la percentuale di previsioni giuste, e il riferimento operativo resta la persistenza.

### 11.7 Gli errori hanno memoria?

L'**autocorrelazione dei residui** misura quanto l'errore a una certa ora somiglia all'errore di alcune ore prima nella stessa stazione; il numero di ore è il ritardo. Non è l'autocorrelazione del PM₂.₅ dell'esplorazione, che riguarda le concentrazioni: qui guardiamo gli errori che restano dopo la previsione. Per ogni stazione calcoliamo la correlazione di Pearson sulle ore in cui ci sono entrambi i residui, poi facciamo la media delle dodici stazioni.

${evidence_residual_acf}

![Autocorrelazione dei residui](../outputs/analysis/figures/residual_autocorrelation.png)

**Figura 24.** Autocorrelazione dei residui sul test per ritardi da 1 a 48 ore, media delle dodici stazioni, modelli con le altre stazioni.

A un'ora di ritardo la correlazione è alta: ${acf_ridge_1} per Ridge, ${acf_forest_1} per la foresta e ${acf_boosting_1} per il boosting. Era atteso: prevediamo a 6 ore e non conosciamo ancora gli errori delle cinque precedenti, e un evento imprevisto colpisce più previsioni consecutive. Anche un buon modello mostrerebbe questa somiglianza fino a 5 ore.

Da 6 ore in poi l'errore precedente è già noto, e una correlazione forte indicherebbe informazione non sfruttata. A 6 ore troviamo ${acf_ridge_6}, ${acf_forest_6} e ${acf_boosting_6}, a 24 ore ${acf_ridge_24}, ${acf_forest_24} e ${acf_boosting_24}, nell'ordine Ridge, foresta, boosting: valori piccoli, quindi in media non resta una forte dipendenza lineare. Tra le stazioni, a 6 ore, vanno da ${acf_ridge_6_min} a ${acf_ridge_6_max} per Ridge, da ${acf_forest_6_min} a ${acf_forest_6_max} per la foresta e da ${acf_boosting_6_min} a ${acf_boosting_6_max} per il boosting. Non abbiamo valutato se siano distinguibili da zero, e la correlazione non coglie i legami non lineari. È una verifica descrittiva che non cambia modelli né scelte.

### 11.8 Le previsioni negative nel test

Con `diagnose-test` contiamo le previsioni negative del test.

${evidence_diagnose}

Sono 1.048 per Ridge locale, 988 per Ridge di rete, 26 per boosting locale, 21 per boosting di rete e nessuna per la foresta: il vincolo fisico resta un problema, soprattutto per Ridge. Nel test conserviamo gli output dei modelli come prodotti; l'effetto di azzerare le previsioni negative è misurato solo in validazione (sezione 10).

### 11.9 Il guadagno stazione per stazione

${evidence_station_change}

Nel blocco, `dMAE` è il MAE con le altre stazioni meno quello locale; `bL` e `bN` sono il residuo medio (previsione meno osservazione) delle due configurazioni.

![Guadagno per stazione](../outputs/analysis/figures/station_change.png)

**Figura 25.** Δ MAE sul test per stazione. Un punto a sinistra dello zero indica che le altre stazioni aiutano.

Aggiungere le altre stazioni riduce il MAE in 12 siti su 12 con la foresta e con il boosting e in 11 su 12 con Ridge. L'eccezione è Dingling: la differenza di Ridge è circa più 0,37 microgrammi per metro cubo, quindi lì la rete peggiora leggermente il MAE. L'ampiezza cambia fra stazioni. Nel MAE complessivo ogni previsione pesa uguale, quindi una stazione con più target osservati contribuisce di più: la lettura per sito risponde a «dove si osserva il vantaggio?», quella aggregata a «in media, quanto cambia l'errore?».

**Il caso Dingling.** È l'unica stazione in cui Ridge peggiora con le altre stazioni (Δ MAE ${dingling_ridge_change} µg/m³), mentre la foresta e il boosting migliorano (${dingling_forest_change} e ${dingling_boosting_change}). Nello sviluppo ha la mediana del PM₂.₅ più bassa, ${dingling_median} µg/m³, e la correlazione media più bassa con le altre stazioni, ${dingling_correlation} (colonna «Mean r» del blocco delle stazioni nella sezione 4).

Nel test, aggiungendo le altre stazioni, il residuo medio di Ridge a Dingling passa da ${dingling_ridge_bias_local} a ${dingling_ridge_bias_network} µg/m³: la sovrastima media cresce.

Una possibile spiegazione è che le misure delle altre stazioni, in media più alte, spingano verso l'alto le previsioni di un sito più pulito. Per Ridge la sovrastima cresce soprattutto nelle tre stazioni con la mediana più bassa: Dingling, Huairou e Changping. Ma Huairou e Changping migliorano comunque il MAE, pur con correlazioni simili (${huairou_correlation} e ${changping_correlation}). Queste caratteristiche non bastano a spiegare il peggioramento: è un'ipotesi, non una causa dimostrata.

### 11.10 Il guadagno mese per mese

![Δ MAE nei periodi](../outputs/analysis/figures/period_variability.png)

**Figura 26.** Variazione del MAE nei blocchi di validazione e nei mesi del test.

L'ordinata è comune ai due pannelli. A sinistra i quattro blocchi di validazione, con i modelli ristimati prima di ciascun blocco; a destra i mesi del test, con i modelli fissi. La fascia azzurra sotto lo zero indica una riduzione del MAE, e i tre modelli vi ricadono in tutti i mesi di test, con quantità che cambiano.

La graduatoria cambia nel tempo: a settembre, ottobre e febbraio guadagna di più Ridge, negli altri tre mesi la foresta. È un'analisi descrittiva sui mesi disponibili.

### 11.11 Gli episodi con concentrazioni elevate

Il Δ MAE in microgrammi non basta per confrontare fasce con errori molto diversi: quattro microgrammi contano di più su un errore di 30 che su uno di 150. Il **miglioramento percentuale** è il Δ MAE diviso per il MAE locale della stessa fascia. Il **residuo medio** è la media di previsione meno osservazione: positivo indica sovrastima, negativo sottostima.

${evidence_band_change}

![Errore per fascia di concentrazione](../outputs/analysis/figures/band_errors.png)

**Figura 27.** Errore assoluto medio e residuo medio sul test per fascia di concentrazione osservata, modelli con le altre stazioni.

Le fasce sono definite dal 90° e dal 99° percentile dell'addestramento finale, cioè 179 e 354 microgrammi per metro cubo, e ogni caso del test è assegnato dal valore osservato. Ci sono 42.674 casi sotto 179, 6.995 fra 179 incluso e 354 escluso e 1.394 da 354 in su: la fascia alta è circa il 2,73% dei target del test, non l'uno per cento, perché il percentile è stimato sull'addestramento.

La fascia da P99 in su ha il Δ MAE più negativo per tutti e tre i modelli, ma l'errore che rimane è grande: il MAE di Ridge passa da 152,75 a 148,63 con la rete, quello della foresta da 164,60 a 156,69 e quello del boosting da 160,24 a 154,27. Il boosting è il migliore sul test complessivo, ma nella fascia alta il più basso è Ridge con la rete: dipende dal gruppo che ci interessa.

Per Ridge il guadagno più grande in microgrammi è nella fascia da P99 in su, ma in percentuale è il più piccolo: ${gain_share_ridge_high}, contro ${gain_share_ridge_low} sotto P90 e ${gain_share_ridge_mid} tra P90 e P99. Per la foresta e il boosting la fascia da P99 in su è la migliore anche in percentuale: ${gain_share_forest_high} contro ${gain_share_forest_low} e ${gain_share_forest_mid} per la prima, ${gain_share_boosting_high} contro ${gain_share_boosting_low} e ${gain_share_boosting_mid} per il secondo. Sono comunque miglioramenti piccoli.

Il residuo medio cambia segno. Con le altre stazioni, sotto P90 i modelli sovrastimano in media (${band_bias_ridge_low} Ridge, ${band_bias_forest_low} foresta, ${band_bias_boosting_low} boosting), tra P90 e P99 sottostimano (${band_bias_ridge_mid}, ${band_bias_forest_mid} e ${band_bias_boosting_mid}) e da P99 in su sottostimano molto di più (${band_bias_ridge_high}, ${band_bias_forest_high} e ${band_bias_boosting_high}). Le altre stazioni riducono di poco lo scarto medio, senza cambiare l'andamento. Va letto con cautela: le fasce dipendono dal valore osservato, e un modello che non riproduce tutte le oscillazioni tende per questo solo motivo a stare sopra i valori bassi e sotto quelli alti. All'emissione il valore osservato non si conosce, quindi questo segno non serve a correggere le previsioni.

### 11.12 Perché i picchi vengono sottostimati e che cosa implica

Nella fascia da 354 in su il residuo medio è circa meno 145,5 per Ridge, meno 155,4 per la foresta e meno 151,8 per il boosting, quasi uguale al MAE della fascia: quasi tutto l'errore è sottostima sistematica. Foresta e boosting, migliori in media, sono peggiori di Ridge proprio qui. Le cause plausibili, ipotesi non verificate, sono due. La rarità di questi casi nell'addestramento: un albero prevede la media dei casi in una foglia e non può superare i valori che ha visto. E l'assenza fra gli ingressi di informazioni sull'evoluzione futura del meteo, che nei picchi conta molto: un fronte di vento o la pioggia cambiano l'accumulo.

La conseguenza va detta chiaramente: con questi errori i modelli non sono adatti, da soli, a un sistema di allerta. Per giudicare un allarme servirebbero una soglia, il conteggio degli episodi mancati e quello dei falsi allarmi.

### 11.13 Le ore in cui manca il valore da prevedere

Gli errori appena letti riguardano le sole ore con target osservato. Se le misure mancassero soprattutto nei momenti più inquinati, l'errore vero sarebbe diverso. La misura mancante non la vediamo, ma possiamo guardare che cosa misuravano le altre stazioni alla stessa ora, confrontando le ore senza target con quelle con target. È una verifica descrittiva, che non cambia modelli né scelte.

${evidence_missing_targets}

Nel blocco, `missing` sono le ore senza target e `observed` quelle con target; `Context` conta le ore in cui almeno un'altra stazione era misurata. La soglia di ${missing_target_p90_limit} µg/m³ è il valore sotto cui cade il 90 per cento delle misure di addestramento.

Nelle ore con target mancante la mediana delle altre stazioni è ${missing_target_median} µg/m³, contro ${observed_target_median} nelle ore con target. La quota di ore da ${missing_target_p90_limit} µg/m³ in su è ${missing_target_share_p90}, contro ${observed_target_share_p90}. Non emergono indizi che le misure manchino soprattutto nei momenti più inquinati.

Il controllo ha due limiti. Per ${missing_target_without_context} dei ${missing_target_cases} casi mancano anche tutte le altre stazioni, e su questi non possiamo dire nulla. Per gli altri descriviamo le condizioni generali di quell'ora, non il valore della stazione.

## 12. Che cosa concludiamo

### 12.1 Associazione, previsione, causalità

Distinguiamo tre affermazioni che spesso si confondono. L'associazione: le stazioni hanno concentrazioni fortemente correlate, un fatto osservato nei dati. La capacità predittiva: conoscere le altre stazioni all'ora di emissione riduce l'errore, in validazione e nel test, ed è ciò che l'esperimento misura. La causalità, che non abbiamo dimostrato: non possiamo dire che le concentrazioni di una stazione causino quelle di un'altra, né che si tratti di trasporto di inquinanti, perché meteo e fonti comuni possono produrre lo stesso segnale, né che cosa succederebbe intervenendo sulle emissioni. Inoltre il guadagno è piccolo rispetto all'errore che resta: gli intervalli sostengono il suo segno, non la sua utilità operativa.

### 12.2 Quanto conta il risultato in pratica

Tre piani. **La metrica:** nel test il MAE scende di circa 1–1,5 µg/m³ su errori di oltre 30. **L'evidenza statistica:** gli intervalli ottenuti ricampionando i giorni stanno sotto lo zero, quindi nel periodo osservato il segno è stabile, ma questo non dice che il guadagno sia grande. **L'utilità operativa:** un MAE più basso non garantisce un sistema di allerta affidabile, perché i picchi restano sottostimati e non abbiamo valutato soglie di allarme.

### 12.3 I limiti: entro quali condizioni vale il risultato

Le conclusioni riguardano il periodo osservato, le dodici stazioni, l'orizzonte di sei ore, i tre modelli e il modo in cui abbiamo riassunto le altre stazioni. Per un orizzonte diverso, come dodici ore, dovremmo ricostruire target, confini temporali e valutazione.

C'è un solo periodo di test, di un autunno e un inverno, e la validazione non contiene l'autunno né dicembre. Nel test manca la misura futura nel 2,04 per cento dei candidati: se mancasse più spesso nei picchi gli errori sarebbero distorti, e dalle altre stazioni non emerge questo segnale per i casi in cui possiamo guardarlo. Non conosciamo le cause delle assenze e non possiamo assumere che siano casuali. Nei picchi l'errore resta molto grande ed è quasi tutto sottostima. Le stazioni sono le stesse in addestramento e in test, quindi non valutiamo una stazione nuova, e assumiamo che le misure all'emissione siano disponibili senza ritardi. Alcune misure molto alte restano senza sostegno e non sono verificate con una fonte indipendente. I ritardi sono stati scelti prima dell'analisi, senza confrontare altre combinazioni. La ricerca degli iperparametri è limitata e non riguarda la foresta, non c'è meteo previsto fra gli ingressi, i modelli non sono aggiornati nei sei mesi di test e gli altri inquinanti non sono usati. I dati sono di Pechino fra il 2013 e il 2017.

### 12.4 Come si ricostruisce il lavoro e qual è il passo successivo

Il progetto è scritto in Python, con caricamento dei dati, controlli, target, ingressi, validazione e test separati. Date, ritardi e iperparametri sono nel file di configurazione, il file di lock registra l'ambiente gestito da uv, e l'impronta digitale (hash) dell'archivio verifica che i dati letti siano quelli originali. Gli output salvati conservano risultati e previsioni da cui derivano tabelle e grafici: il meno 1,51 si ricostruisce dalle coppie di errori assoluti. I comandi si eseguono nell'ordine di questo discorso, lo stesso di `pm25 --help`.

Se proseguissimo, partirei dalla disponibilità all'emissione. In validazione la mediana delle altre stazioni dà gran parte del vantaggio: prima di proporla in un'applicazione dovremmo verificare quante misure di rete sono davvero disponibili nell'ora della previsione, registrando per ogni centralina il tempo fra misura e disponibilità, e ripetere il confronto tra rete e locale con quegli orari.

Una seconda domanda riguarda l'uso nei picchi. Per preparare un avviso serve concordare che cosa conta come episodio e il costo di un episodio mancato rispetto a un falso allarme, poi confrontare persistenza e modelli con la stessa soglia sugli stessi casi futuri. L'analisi per fasce ci ha indicato dove concentrarci.

In entrambi i casi conserveremmo il principio del nostro esperimento: definire prima il compito e le informazioni ammissibili, poi applicare a tutti i metodi gli stessi istanti e la stessa metrica.

### 12.5 Conclusione da pronunciare

Per concludere, siamo partiti da una domanda precisa. A sei ore, la conoscenza delle altre stazioni ci aiuta a prevedere il PM₂.₅ della stazione che stiamo osservando? Sul periodo di test la risposta è favorevole con tutti e tre i modelli. A parità di casi, il MAE scende di 1,51 microgrammi per metro cubo in Ridge, di 1,18 nella foresta e di 1,04 nel boosting. La mediana delle altre stazioni spiega gran parte del vantaggio osservato in validazione, e il beneficio cambia tra stazioni, mesi e livelli di concentrazione.

Il risultato va letto insieme agli errori rimasti: negli episodi più intensi il guadagno rispetto al modello locale convive con scarti assoluti ancora grandi. Il nostro studio documenta il valore predittivo di queste misure nella rete di Pechino e indica che credibilità operativa e qualità nei picchi richiedono verifiche dedicate. Grazie.

# Domande del professore e risposte da provare

Risposte brevi, da allargare con la sezione indicata tra parentesi. Anche chi espone i risultati deve saper spiegare il preprocessing, e chi introduce i dati deve saper leggere il test.

## Domanda, dati e costruzione del problema

### Perché è un problema di regressione? Come diventerebbe una classificazione?

Prevediamo direttamente la concentrazione, che è un numero continuo. Diventerebbe una classificazione definendo un evento, per esempio «sopra una soglia», e cambierebbero le metriche (sezione 1).

### Perché le altre stazioni dovrebbero servire se sono già correlate con quella locale?

Una correlazione alta dice che si muovono insieme, non che la misura locale contenga tutta l'informazione. Per saperlo confrontiamo le previsioni con e senza, sugli stessi casi (sezione 5).

### Perché fare un controllo sulle chiavi stazione-ora?

Perché il totale delle righe non basta: una riga duplicata e un'ora mancante lascerebbero lo stesso totale (sezione 2).

### Perché non assumete che i valori mancanti siano casuali?

Perché la quota cambia molto tra stazioni e mesi e molte assenze sono consecutive. Le cause non le conosciamo (sezione 3).

### Avete imputato i target mancanti?

No. Un target inventato sarebbe il dato con cui poi giudichiamo la previsione. Escludiamo quel solo esempio e lo contiamo (sezione 3).

### Che differenza c'è fra mediana, intervallo interquartile e conteggio?

La mediana è il livello centrale, l'intervallo interquartile la dispersione della metà centrale, il conteggio quante stazioni hanno contribuito (sezione 7).

## Validazione, modelli e metriche

### Perché il confine è sull'ora di emissione?

Perché si può usare solo ciò che era noto in quel momento: per una previsione delle 18, la misura delle 23 dello stesso giorno è ancora futura (sezione 8).

### Le misure del test possono entrare nei ritardi?

Sì, se sono disponibili quando emettiamo quella previsione. Il modello però non viene riaddestrato (sezione 11).

### Perché mediana e standardizzazione si calcolano dentro l'addestramento?

Perché sono quantità stimate dai dati: calcolate sull'intero dataset userebbero misure future (sezione 9.2).

### Che differenza c'è fra aumentare il numero di alberi e aumentare le foglie?

Più foglie rendono ogni correzione più articolata, più alberi aggiungono correzioni in sequenza. Il tasso di apprendimento stabilisce quanto pesa ciascuna (sezione 9.5).

### Che differenza c'è fra Random Forest e gradient boosting?

La foresta costruisce alberi indipendenti e ne fa la media, per ridurre la varianza. Il boosting li costruisce in sequenza, ciascuno per correggere gli errori dei precedenti (sezioni 9.4 e 9.5).

### Perché il confronto non usa gli iperparametri ottimizzati?

Perché le due configurazioni devono avere impostazioni identiche, e la ricerca mostra che il guadagno possibile è molto piccolo (sezione 10.5).

### Come avete capito se c'è sovradattamento?

Dalla curva del boosting sulle iterazioni, che cambia solo la flessibilità a parità di dati (sezione 10.5).

## Interpretazione del test e possibili estensioni

### Il miglior modello è sempre il boosting con le altre stazioni?

Sul test complessivo sì, con la foresta molto vicina. Nella fascia più alta ha un errore minore Ridge con le altre stazioni (sezione 11.11).

### Come leggiamo un miglioramento di un microgrammo per metro cubo?

È una riduzione media piccola rispetto a un errore di oltre 30. Il suo segno è stabile, la sua utilità operativa non è dimostrata (sezione 12.1).

### Che cosa fareste per una stazione nuova o per un uso in tempo reale?

Per una stazione nuova la terrei fuori dall'addestramento. Per il tempo reale misurerei con quanto ritardo arrivano i dati e rifarei il confronto (sezione 12.4).

### Una fascia definita dal P99 contiene per forza l'uno per cento del test?

No. La soglia è stimata sull'addestramento e nel test la quota osservata è diversa (sezione 11.11).

### Dove si vede l'uso dell'IA e come difendete la correttezza dei risultati?

La relazione lo dichiara. Ogni numero si ricostruisce dal comando che lo stampa e dalle previsioni salvate (sezione 12.4).

### I risultati dimostrano che una stazione influenza l'altra?

No. Dimostrano che aiutano a prevedere. Meteo e sorgenti comuni possono produrre lo stesso segnale (sezione 12.1).

### Usereste questi modelli per un allarme?

Da soli no: nella fascia più alta sottostimano molto (sezione 11.12).

# Riferimenti per ripassare e ritrovare i risultati

Per preparare la parte sui dati, nella dispensa del corso ripassare le sezioni 2.4–2.6, da p. 29, sulla tabella di analisi e sui controlli di qualità. Per i grafici sulle associazioni, le sezioni 3.2–3.3, da p. 47, aiutano a spiegare Pearson, scala e scelta del campione.

Per preparare la parte sui modelli, partire dalla sezione 7.1, p. 117, per la regressione lineare, e dalla 10.3, p. 184, per Ridge. Per alberi e boosting, usare le sezioni 5.3–5.5, da p. 83. I passaggi centrali per l'intero gruppo sono la sezione 8.2, p. 133, sulle partizioni e la sezione 8.5, p. 142, sulle metriche di regressione.

Per la parte sul test, leggere le sezioni 11.4–11.5, da p. 212, per collegare i residui al guadagno misurato su casi comuni. La relazione estesa contiene le tabelle complete, i frammenti di codice e le interpretazioni delle figure. I numeri del progetto si possono verificare in `outputs/data_quality.json`, `outputs/development_targets.json`, `outputs/holdout_evaluation.json` e nei riepiloghi sotto `outputs/analysis/`. Il controllo di variabilità si trova in `outputs/holdout_uncertainty.json`. La ricerca degli iperparametri si trova in `outputs/analysis/hyperparameter_search.json` e la diagnostica dei residui in `outputs/analysis/residual_diagnostics.json`. Per le basi teoriche della validazione e dell'ottimizzazione degli iperparametri, ripassare la sezione 11 della dispensa, p. 194 e seguenti, e per la differenza fra perdita e metrica la sezione 13.4, p. 246.

La fonte dei dati è **Chen, S. (2017), Beijing Multi-Site Air Quality, UCI**. Il dataset è identificato dal DOI 10.24432/C5RK5G.
