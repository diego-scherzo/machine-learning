# Parte I. Dal problema ai dati

## 1. Apertura e domanda di ricerca

Il nostro progetto riguarda la previsione del PM₂.₅ a Pechino, ovvero il particolato fine con diametro aerodinamico non superiore a 2,5 micrometri.

Abbiamo scelto questo tra i dataset proposti, perché ci permette di affrontare un problema reale, sia di rilevanza ambientale che sanitaria, caratterizzato da una dinamica temporale e spaziale.

L'obiettivo è prevedere la concentrazione di PM₂.₅ sei ore nel futuro, verificando se le informazioni delle altre stazioni di monitoraggio riducono l'errore rispetto all'utilizzo delle sole informazioni locali.

Si tratta di:

- un problema di regressione e non di classificazione, perché prevediamo un valore numerico continuo anziché una categoria;
- e di apprendimento supervisionato, perché durante l'addestramento conosciamo sia gli input sia i corrispondenti valori reali da prevedere.

Abbiamo scelto un orizzonte di sei ore immaginandoci come parte di un team a supporto delle autorità ambientali di Pechino, per consentire loro di anticipare situazioni critiche e informare tempestivamente la popolazione.

## 2. Dataset e controlli prima delle scelte

Per svolgere il lavoro abbiamo utilizzato il dataset Beijing Multi-Site Air Quality, pubblicato da UCI. È composto da dodici CSV, uno per stazione, con osservazioni orarie dal primo marzo 2013 al 28 febbraio 2017.

Ogni riga è una stazione in un'ora precisa, e le variabili si dividono in tre tipi:

- Il primo è il PM₂.₅, che compare in due ruoli diversi:
  - Come target da prevedere: è la concentrazione misurata nella stessa stazione sei ore dopo l'emissione.
  - Come ingresso, cioè informazione che il modello usa per fare la previsione: entrano le misure di PM₂.₅ della stessa stazione disponibili fino all'ora di emissione. È l'ora in cui facciamo la previsione, con le misure già disponibili a quel momento. Sono la misura di quell'ora e quelle di alcune ore prima, che chiamiamo ritardi.
- Il secondo tipo sono le misure meteorologiche, riferite alla stazione meteorologica più vicina a ciascun sito: temperatura, pressione, punto di rugiada, precipitazioni, velocità del vento e direzione del vento.
- Il terzo tipo è il calendario, cioè anno, mese, giorno e ora, da cui ricaviamo l'ora del giorno e il mese.

Il dataset contiene anche altre variabili inquinanti, ma non le usiamo. Se le aggiungessimo, non capiremmo più se a migliorare la previsione sono le altre stazioni o le nuove sostanze. Inoltre il PM₁₀ contiene già in parte il PM₂.₅, quindi sarebbe ridondante.

Ecco la prima riga stampata dal codice.

${evidence_source_row}

La riga si riferisce alla stazione Aotizhongxin, all'ora 0 del primo marzo 2013, ed è la prima del primo file. Il PM₂.₅ vale 4, e nella stessa riga ci sono gli altri inquinanti e le misure meteorologiche: temperatura di meno 0,7, pressione 1023, vento da nord-nordovest con velocità 4,4. Ogni riga è quindi una fotografia di una stazione in un'ora, con tutte le variabili che abbiamo descritto.

I dodici file hanno la stessa struttura e il codice li legge uno dopo l'altro come un unico insieme di righe, senza modificare i file originali. Vediamo prima le dimensioni complessive e il periodo coperto.

${evidence_overview}

Il riepilogo conta **420.768 righe e 18 colonne**, cioè dodici stazioni per le ore di quattro anni.

Il periodo dei dati è noto: va dal primo marzo 2013 alle 00:00 al 28 febbraio 2017 alle 23:00. Il programma costruisce quindi l'elenco di tutte le ore di quel periodo e lo confronta con le ore presenti nel file di ciascuna stazione. Il numero di ore attese viene dal calendario, non dai dati.

Le colonne si leggono così: `Rows` è il numero di righe del file, `Expected` le ore che dovrebbero esserci, `Observed` quelle effettivamente presenti. `Dupl.keys` conta le ore che compaiono più di una volta, `Missing` quelle attese che non si trovano e `Outside` quelle presenti ma fuori dal calendario.

${evidence_station_hours}

Le ore attese e quelle presenti coincidono in tutti i siti: non ci sono duplicati, ore assenti o righe fuori calendario. Quindi per ogni stazione e per ogni ora esiste una riga, e il valore da prevedere si trova nella riga della stessa stazione sei ore dopo. Però una riga può esistere e avere il PM₂.₅ mancante. Per questo contiamo, colonna per colonna, i valori mancanti, che nei file sono scritti come `NA`.

${evidence_missing_columns}

`NA` conta le celle con scritto NA, `Blank` quelle lasciate completamente vuote. Contiamo anche le vuote per essere sicuri che nessuna misura mancante passi inosservata. In tutte le colonne `Blank` vale 0: nei file i mancanti sono sempre scritti come NA, quindi il conteggio è completo.

Per il PM₂.₅ il riepilogo registra **8.739 misure mancanti** su 420.768 righe, cioè circa il 2,08%.

### 2.1 Dove si concentrano le misure mancanti

Mostriamo prima come sono divisi i dati e quanti valori mancano nello sviluppo.

${evidence_split}

${evidence_dev_missing}

Il dataset è diviso in due periodi. Lo **sviluppo** va da marzo 2013 ad agosto 2016 e serve a capire i dati, a scegliere come trattare i mancanti, quali ingressi usare e come configurare i modelli. Il **test** va da settembre 2016 a febbraio 2017 e lo lasciamo chiuso fino alla fine. Dopo il conteggio complessivo ci siamo chiesti come fossero distribuiti i valori mancanti del PM₂.₅, cioè del target, nello sviluppo: sono 7.674 su 368.640 righe. Le altre sono nel test.

Guardiamo solo lo sviluppo perché lo usiamo per capire i dati e per prendere le decisioni. Il test deve dire quanto bene il modello prevede dati che non ha mai visto. Se lo guardassimo mentre decidiamo, le scelte si adatterebbero al test e l'errore finale ci sembrerebbe migliore del vero. Questo errore si chiama *data leakage*, cioè informazione del futuro che entra nella costruzione del modello. Il confine tra i periodi è cronologico, perché in pratica si prevede il futuro: si impara dal passato e si valuta su un periodo successivo.

![Mappa delle misure mancanti](../outputs/analysis/figures/station_missingness.png)

**Figura 1.** Quota di misure di PM₂.₅ mancanti per stazione e mese nello sviluppo.

Ogni riga è una stazione e ogni colonna un mese. Ogni cella divide le ore senza misura di PM₂.₅ per le ore totali di quella stazione in quel mese, quindi un colore più scuro indica una quota più alta di assenze. Così possiamo confrontare mesi di lunghezza diversa. Per esempio, ad Aotizhongxin a dicembre 2014 mancano 357 misure su 744 ore, quasi la metà. Il dato complessivo del 2,08% nasconde quindi situazioni molto più concentrate.

${evidence_runs}

Nel blocco, una sequenza è un gruppo di ore consecutive senza misura nella stessa stazione. Le sequenze di almeno sei ore sono le righe 6-23 e 24+: contengono 1.675 + 2.410 = 4.085 ore su 7.674, cioè il 53 per cento delle ore senza misura.

Abbiamo anche misurato quanto durano le assenze consecutive. Ad Aotizhongxin, nello stesso mese, la più lunga dura 343 ore, circa 14 giorni. Questo conta per la previsione, perché il modello usa come ingressi le misure delle ore precedenti, cioè i ritardi. Ci sono due casi:

- se manca una sola ora, quella misura non c'è, ma le altre ore sono disponibili e il modello le usa;
- se mancano molte ore di seguito, può succedere che manchino insieme la misura dell'ora di emissione e quelle delle ore precedenti. Sono proprio le informazioni più vicine al momento della previsione, cioè quelle che il modello usa di più.

Non riempiamo i buchi con valori inventati. Il problema viene gestito in modo esplicito, e diciamo dove il metodo arriva.

Un'ora isolata non crea problemi, perché restano gli altri ritardi, il meteo e le altre stazioni. Il problema nasce con le sequenze lunghe, e qui il trattamento dipende dal modello. Ridge sostituisce i valori mancanti con la mediana calcolata sui soli dati di addestramento, cioè quelli usati per stimare il modello. Il boosting accetta i valori mancanti così come sono e impara da solo come usarli. La persistenza è la regola più semplice: prevede per sei ore dopo lo stesso valore misurato adesso, cioè la misura dell'ora di emissione. Senza quella misura, in questi casi, non può fare nessuna previsione. Perché la persistenza e non un **riferimento stagionale** lo spieghiamo nella sezione 5. Per questo la confrontiamo con gli altri metodi solo dove tutti hanno una previsione. Questo confronto serve a capire se i modelli valgono qualcosa: se Ridge e il boosting, con tutti i loro ingressi, non battono la persistenza, la complessità non serve. Non dimostra che i modelli funzionano in assoluto, ma dà un punto di partenza per leggere l'errore.

I limiti sono due. Durante una lunga interruzione la mediana indica il livello tipico della concentrazione, non quanto è alta davvero in quel momento. E non abbiamo provato altre strategie, come riportare avanti l'ultima misura disponibile o aggiungere una colonna che segnala l'assenza: quindi non possiamo dire che la nostra sia la migliore. I dettagli del trattamento sono nella sezione 7.2.

Se invece il PM₂.₅ mancante è il valore da prevedere, cioè il target, il trattamento cambia. Non lo riempiamo con una stima, perché sarebbe il dato che poi useremmo per giudicare la previsione. Procediamo così: la riga non entra nell'addestramento, perché manca la risposta da imparare; non entra nel calcolo dell'errore, perché manca il valore con cui confrontare la previsione; la contiamo a parte. Nella sezione 2.2 vediamo quanti sono nel test e in quali condizioni cadono. La stessa assenza viene quindi trattata in modo diverso a seconda che la misura sia un ingresso o il target.

### 2.2 Che cosa sappiamo delle cause delle assenze

C'è una cosa che non sappiamo: perché le misure mancano. Il dataset non dice se è stato un guasto, una manutenzione o un problema di trasmissione. Quindi non conosciamo le cause.

E non possiamo nemmeno dire che le assenze siano casuali, cioè che ogni misura abbia la stessa probabilità di mancare. I dati dicono il contrario: la quota cambia molto da una stazione e da un mese all'altro, come si vede nella mappa, e una parte delle assenze è fatta di ore consecutive. Come mostra il blocco di output della sezione 2.1, il 53 per cento delle ore senza misura, cioè 4.085 ore su 7.674, fa parte di sequenze di almeno sei ore.

Non sappiamo nemmeno se una misura manca proprio perché il valore era molto alto, per esempio perché lo strumento si ferma quando la concentrazione è altissima. Direttamente non si può controllare, perché la misura mancante non la vediamo. Possiamo però guardare, per la stessa ora, che cosa misuravano le altre stazioni. Lo abbiamo fatto sulle ore del test in cui manca il valore da prevedere, confrontandole con quelle in cui c'è. È un controllo aggiunto dopo la valutazione finale: non ha cambiato modelli né scelte.

${evidence_missing_targets}

Nel blocco, `missing` sono le ore senza target e `observed` quelle con target; `Context` conta le ore in cui almeno un'altra stazione era misurata. La soglia di ${missing_target_p90_limit} µg/m³ è il valore sotto cui cade il 90 per cento delle misure di addestramento.

Nelle ore con target mancante la mediana delle altre stazioni è ${missing_target_median} µg/m³, contro ${observed_target_median} nelle ore con target. La quota di ore da ${missing_target_p90_limit} µg/m³ in su è ${missing_target_share_p90}, contro ${observed_target_share_p90}. Non emergono quindi indizi che le misure manchino soprattutto nei momenti più inquinati.

Il controllo ha due limiti. Per ${missing_target_without_context} dei ${missing_target_cases} casi mancano anche tutte le altre stazioni, e su questi non possiamo dire nulla. Per gli altri descriviamo le condizioni generali di quell'ora, non il valore della stazione.

Per questo non inventiamo il valore mancante del target. L'esempio resta fuori dall'addestramento e dal calcolo dell'errore. Per gli ingressi mancanti, Ridge usa la mediana e il boosting li accetta così come sono. Il limite è che misuriamo l'errore solo sulle ore in cui il valore c'è. Se i valori mancassero più spesso durante i picchi, l'errore vero potrebbe essere diverso da quello che misuriamo.

### 2.3 Dalle righe del dataset alla tabella di analisi

I modelli non leggono le righe dei CSV. Leggono una tabella in cui ogni riga è un esempio, con gli ingressi da una parte e il valore da prevedere dall'altra. Questa tabella si chiama Analytics Base Table, in breve ABT. Nessuno ce la dà già pronta: la costruiamo noi dai dodici CSV.

Il comando che costruisce gli ingressi riporta le righe condivise e il numero di variabili delle due versioni.

${evidence_features}

Nella nostra ABT ogni riga è una stazione e un'ora di emissione *t*. Tre colonne identificano l'esempio: stazione, ora di emissione e ora del target. Poi c'è il target, cioè il PM₂.₅ della stessa stazione all'ora *t* + 6, cioè sei ore dopo l'emissione. Le altre colonne sono le feature, cioè gli ingressi: 14 nella versione locale e 17 con le altre stazioni.

| Gruppo di colonne | Colonne | Numero |
| :--- | :--- | ---: |
| Identificazione | station, forecast_time, target_time | 3 |
| Target | target_pm25 | 1 |
| Calendario | hour_sin, hour_cos, month_sin, month_cos | 4 |
| PM₂.₅ locale | pm25_lag_0h, pm25_lag_1h, pm25_lag_6h, pm25_lag_24h | 4 |
| Meteorologia | temp, pres, dewp, rain, wspm, wind_direction | 6 |
| Altre stazioni | other_pm25_median, other_pm25_iqr, other_pm25_count | 3 |

*Indicare le tre righe che cambiano fra locale e rete: le ultime tre.*

La ABT di sviluppo è il file `outputs/development_features.csv.gz`. Ha 368.568 righe e per 360.894 il target è disponibile. I CSV originali non li tocchiamo e non salviamo un unico CSV unito: la ABT è un file derivato. Per il test la stessa struttura si costruisce con le stesse definizioni, al momento della valutazione finale.

## 3. Costruzione del target e confine del test

Per costruire un esempio, prendiamo una stazione e un'ora di emissione, che indichiamo con *t*. Cerchiamo poi la misura della stessa stazione all'ora esatta *t* + 6. Se la riga esiste e contiene il PM₂.₅, quello è il target. Se il valore manca, registriamo che il target è assente, così possiamo contare questi casi a parte.

Cerchiamo l'ora esatta e non la sesta riga successiva, perché in un file importato la riga successiva non corrisponde sempre a sei ore dopo. La ricerca per stazione e ora rende esplicito il significato delle sei ore. Abbiamo verificato che il calendario è completo, quindi possiamo distinguere una riga assente da una misura mancante.

Ecco il riepilogo del comando che costruisce i target.

${evidence_targets}

Un esempio appartiene al test se il suo target cade dal 1° settembre 2016 in poi, anche se la previsione è emessa in agosto. Per esempio, ad Aotizhongxin una previsione emessa il 31 agosto alle 18 ha il target alla mezzanotte del primo settembre, quindi fa parte del test, benché parta da misure di agosto. In tutto ci sono 72 emissioni di agosto con il target a settembre: sei ore per dodici stazioni.

Qui ci aiutano i conteggi di `build-targets`, in `outputs/development_targets.json`. Le 368.640 righe dello sviluppo corrispondono alle ore osservate prima del confine. Togliendo le 72 emissioni il cui target cade già a settembre restano 368.568 candidati. Di questi, 360.894 hanno una misura futura disponibile. Le ultime 72 emissioni del calendario, di fine febbraio 2017, hanno il target oltre la fine dei dati e non si possono usare.

C'è un dettaglio che riprenderemo nella validazione. La prima previsione del test è emessa il 31 agosto alle 18. Per addestrare il modello usiamo solo risposte il cui valore era già noto a quell'ora. Una misura dell'ultimo giorno di agosto non basta: se è stata registrata alle 22, alle 18 non era ancora nota. Per questo controlliamo insieme l'ora di emissione e l'ora del target prima di ogni stima.

### 3.1 Come seguire un esempio nel programma

Se apriamo `targets.py`, troviamo la logica. Per ogni emissione il programma calcola l'ora del target, sei ore dopo. Controlla che quell'ora sia nel calendario. Poi, per lo sviluppo, cerca la misura di quella stazione a quell'ora e registra se è presente o mancante. Così ogni riga del file di sviluppo si legge con tre informazioni: stazione, ora di emissione e ora del target.

Separare questi passaggi ci permette di controllare che i totali coincidano tra una fase e l'altra. Le 368.568 righe candidate ricompaiono quando costruiamo gli ingressi. Di queste, 360.894 hanno una misura futura disponibile: sono le risposte che possiamo usare nello sviluppo. Nei singoli blocchi di validazione il numero cambia ancora, perché ogni blocco può usare solo risposte già note alla sua data di emissione. Presentare i conteggi in questo ordine mostra che cosa viene escluso e in quale fase.

## 4. Esplorazione delle misure nello sviluppo

### 4.1 Quanto cambiano i livelli nel tempo

${evidence_exploration}

A questo punto ci chiediamo quanto cambia la concentrazione durante lo sviluppo. Il riepilogo `outputs/pm25_exploration.json` conta 360.966 misure di PM₂.₅, cioè tutte le ore con un valore misurato, con mediana 55 e novantesimo percentile 179 microgrammi per metro cubo. La mediana indica il livello tipico. Il novantesimo percentile è il valore sotto cui cade il 90 per cento delle misure, quindi indica la parte alta della distribuzione. Calcolandoli mese per mese, vediamo se il livello tipico e la parte alta cambiano insieme.

![PM₂.₅ per mese](../outputs/pm25_exploration.png)

**Figura 2.** Mediana e novantesimo percentile mensile del PM₂.₅ nello sviluppo.

Nel grafico la linea blu mostra il livello tipico del mese. Quella tratteggiata mostra il novantesimo percentile. Se le linee si allontanano, la parte alta della distribuzione si distacca dal centro. Per esempio, a dicembre 2015 il novantesimo percentile mensile arriva a 365 microgrammi per metro cubo. Vediamo così che due periodi possono avere condizioni diverse sia nel livello tipico sia nei picchi.

Questa figura motiva una parte del protocollo: i mesi differiscono, e vogliamo vedere se i modelli reggono quando cambia il periodo. Valutare separatamente diversi periodi ci permette di vedere differenze che un errore medio unico nasconderebbe.

### 4.2 Forma delle distribuzioni e differenze fra siti

Per capire quanto pesa quella parte alta, `analyze-data` raccoglie i conteggi degli istogrammi e dei boxplot in `outputs/analysis/development_diagnostics.json`. Guardiamo prima la distribuzione complessiva e poi vediamo che cosa cambia passando da un sito all'altro.

![Istogrammi delle misure](../outputs/analysis/figures/development_histograms.png)

**Figura 3.** Distribuzioni degli ingressi numerici e del target nello sviluppo. Frequenze in scala logaritmica.

Negli istogrammi ogni intervallo sull'asse orizzontale raccoglie valori simili. L'altezza indica quante misure cadono nell'intervallo. La scala verticale è logaritmica, quindi si vedono anche gli intervalli con pochi casi. Il PM₂.₅ ha una coda lunga verso destra. Molte concentrazioni sono basse o intermedie e alcune sono molto alte. Le precipitazioni hanno invece un forte accumulo vicino a zero. Il grafico mette in evidenza che gli ingressi hanno unità, scale e forme diverse.

${evidence_cardinality}

Gli istogrammi non mostrano un'altra informazione: quanti valori diversi assume ciascuna variabile, cioè la cardinalità, esclusi i mancanti. Il PM₂.₅ ha 865 valori distinti su circa 361 mila misure: molti valori si ripetono, quindi la risoluzione di misura è limitata. Le precipitazioni ne hanno 250 e la velocità del vento 115, la temperatura 603, la pressione 606 e il punto di rugiada 645. Il vento ha 16 direzioni e le stazioni sono 12. Nessuna variabile è costante.

La regola dell'intervallo interquartile (IQR, cioè la distanza tra il primo e il terzo quartile) segnala i valori lontani dal centro. Un valore segnalato può però essere un episodio reale. Nella sezione 4.6 controlliamo se è valido.

${evidence_stations}

L'ultima colonna, «Mean r», è la media delle correlazioni di Pearson tra la stazione e ciascuna delle altre undici: più è vicina a 1, più le sue misure si muovono insieme a quelle degli altri siti.

![Boxplot delle stazioni](../outputs/analysis/figures/station_boxplots.png)

**Figura 4.** Distribuzione del PM₂.₅ per stazione tramite boxplot.

Nel boxplot la tacca al centro della scatola è la mediana. La scatola va dal primo al terzo quartile e contiene la metà centrale delle misure. Le stazioni hanno assi allineati e si possono confrontare direttamente. Dingling, per esempio, ha una mediana di 41 e una scatola più stretta di Dongsi, dove la mediana è 60. I punti esterni ai baffi sono omessi dal disegno per leggibilità e rimangono nelle analisi. Le differenze fra siti giustificano l'analisi per stazione sul test (sezione 13.1).

${evidence_wind}

![Frequenze del vento](../outputs/analysis/figures/wind_frequencies.png)

**Figura 5.** Distribuzione delle direzioni del vento nello sviluppo.

Il vento è una variabile di tipo diverso. Le direzioni sono sigle, non numeri, quindi non ha senso calcolarne una distanza. Il grafico a barre mostra quante volte compare ciascuna direzione: la barra di NE arriva a 34.581 osservazioni, e le 812 direzioni mancanti sono indicate a parte. Questo grafico prepara una scelta di preprocessing: trasformare le direzioni in colonne 0/1, una per categoria (sezione 7.2).

### 4.3 Quanto segnale condividono le stazioni

![Distribuzione e correlazioni](../outputs/analysis/figures/development_overview.png)

**Figura 6.** Distribuzione del PM₂.₅ e correlazioni contemporanee tra stazioni.

Questo grafico riunisce due osservazioni. A sinistra vediamo la coda della distribuzione complessiva. A destra vediamo come le stazioni tendono a muoversi insieme. Il coefficiente di Pearson misura quanto due serie si muovono insieme, da −1 a +1. Per ogni coppia usiamo solo le ore in cui entrambe hanno un valore. Se una stazione sta sopra la propria media nelle stesse ore in cui l'altra sta sopra la sua, la correlazione è positiva. Le due medie possono comunque essere diverse.

![Matrice delle correlazioni](../outputs/analysis/figures/station_correlations.png)

**Figura 7.** Correlazioni di Pearson per coppia di stazioni nelle ore comuni.

Qui possiamo leggere meglio le singole coppie. Scegliamo una stazione sulla riga e una sulla colonna. Il colore più scuro corrisponde a una correlazione più vicina a uno. La scala cromatica è concentrata sui valori positivi che osserviamo. Quando leggiamo due coefficienti, teniamo presente che possono essere stimati su insiemi diversi di ore, perché la disponibilità cambia tra coppie.

Le correlazioni suggeriscono che un riepilogo delle altre stazioni può contenere informazione utile: se un episodio interessa più zone, la situazione nelle altre stazioni all'ora di emissione descrive il contesto. Ma una correlazione forte significa anche che la misura locale contiene già parte di quella informazione. Per sapere se resta un guadagno, dobbiamo confrontare le previsioni con e senza le altre stazioni, a parità di ingressi locali.

${evidence_bivariate}

![Ingressi all'emissione e concentrazione futura](../outputs/analysis/figures/development_associations.png)

**Figura 8.** PM₂.₅ futuro rispetto alla misura locale e alla mediana delle altre stazioni all'emissione.

Nei due pannelli ci sono gli stessi 356.603 casi con tutti i valori disponibili. In verticale c'è il target a sei ore. In orizzontale, a sinistra c'è il PM₂.₅ locale all'ora di emissione, a destra la mediana delle altre stazioni nella stessa ora. Ogni cella conta quanti casi cadono in quella combinazione, e il colore più scuro indica un conteggio più alto. In entrambi i grafici i casi più frequenti stanno in basso a sinistra. Ma per un ingresso intorno a 200, il target futuro può stare sia sopra sia sotto.

Questa dispersione mostra che la sola misura attuale, locale o di rete, dà un'informazione parziale.

### 4.4 Quanto somiglia il PM₂.₅ a se stesso nel tempo

Finora abbiamo guardato le stazioni tra loro. Ora guardiamo una stazione nel tempo. L'autocorrelazione è la correlazione tra il PM₂.₅ all'ora *t* e quello della stessa stazione *k* ore prima. Un valore vicino a 1 vuol dire che l'ora passata somiglia molto a quella attuale; vicino a 0 che non c'è più relazione lineare. La calcoliamo per ciascuna stazione da 0 a 48 ore, solo sui dati di sviluppo.

![Autocorrelazione del PM₂.₅](../outputs/analysis/figures/pm25_autocorrelation.png)

**Figura 9.** Autocorrelazione del PM₂.₅ nello sviluppo, da 0 a 48 ore, per stazione e in media.

*Indicare l'asse, poi la linea arancione, poi le tre linee tratteggiate.*

Sull'asse orizzontale c'è il ritardo in ore, su quello verticale l'autocorrelazione. Le linee blu sono le dodici stazioni e quasi si sovrappongono. La linea arancione è la media. Le linee tratteggiate segnano i ritardi usati come ingressi: 1, 6 e 24 ore.

| Ritardo (ore) | Media delle stazioni | Minimo | Massimo | Usato come ingresso |
| ---: | ---: | ---: | ---: | :--- |
${acf_rows}

A un'ora la media è ${acf_lag1}: l'ora precedente è quasi uguale a quella attuale, quindi il ritardo di un'ora ci dice soprattutto se la concentrazione sta salendo o scendendo. A sei ore la media è ${acf_lag6}. È l'orizzonte della previsione. Il livello attuale è un buon riferimento ma non basta: elevando al quadrato il coefficiente otteniamo la quota di variabilità spiegata dalla relazione lineare, circa il ${acf_lag6_variance_share}. Resta quindi spazio per gli altri ingressi.

A ventiquattro ore la media è ${acf_lag24}, una relazione moderata. Qui bisogna essere onesti: non c'è un picco. La curva passa da ${acf_lag23} a 23 ore a ${acf_lag24} a 24 e ${acf_lag25} a 25, quindi continua a scendere senza risalire. Con un ciclo giornaliero marcato ci aspetteremmo una piccola risalita. Forse la serie è dominata da episodi che durano più giorni, ma è un'interpretazione che non abbiamo verificato. Quindi il ritardo di 24 ore è motivato dall'idea di un ciclo giornaliero e non da questo grafico, e non abbiamo provato a toglierlo per misurarne il contributo. A 48 ore la media è ${acf_lag48}, una relazione debole, coerente con la scelta di fermarci a 24 ore. Ritardi più lunghi non li abbiamo provati.

Un'ultima cosa. I ritardi li avevamo scelti prima di calcolare questa curva. L'autocorrelazione li sostiene, chiaramente per 1 e 6 ore e solo in parte per 24, ma non li ha determinati.

### 4.5 Quanta informazione si ripete tra gli ingressi

Calcoliamo ora la correlazione di Pearson tra le ${correlation_feature_count} feature numeriche della versione con le altre stazioni: quattro di calendario, quattro ritardi del PM₂.₅, cinque misure meteorologiche e tre variabili di rete. La direzione del vento è una categoria e non entra nel calcolo. Usiamo solo gli esempi dello sviluppo con il target disponibile: il test non entra.

${evidence_correlations}

![Correlazioni tra le feature](../outputs/analysis/figures/feature_correlations.png)

**Figura 10.** Correlazioni di Pearson tra le feature numeriche dello sviluppo. «Rete» indica le variabili calcolate sulle altre stazioni.

*Indicare una cella, la diagonale e il blocco dei ritardi.*

Si legge incrociando una riga e una colonna. Blu e arancione scuri sono le relazioni lineari forti, le celle chiare sono relazioni deboli. Le coppie con coefficiente di almeno 0,7 in valore assoluto sono elencate nel blocco di output sopra.

Le coppie forti sono di due tipi. Il primo riguarda il PM₂.₅: i ritardi sono correlati tra loro. Il ritardo 0, cioè la misura all'ora di emissione, è correlato con il ritardo di un'ora a ${correlation_lag0_lag1}, e con la mediana delle altre stazioni a ${correlation_lag0_median}. Il secondo riguarda la stagione: temperatura, punto di rugiada, pressione e coseno del mese si muovono insieme durante l'anno.

Quando più ingressi portano la stessa informazione si parla di multicollinearità. In un modello lineare i coefficienti diventano instabili: piccole variazioni dei dati li cambiano molto, e il singolo coefficiente è difficile da interpretare, anche se le previsioni possono restare stabili. Ridge limita il problema perché penalizza i coefficienti grandi, ed è uno dei motivi per cui partiamo da un modello lineare regolarizzato. Però la ricerca degli iperparametri (sezione 9.5) mostra che l'errore di Ridge cambia pochissimo al variare di α. Quindi la ridondanza non sembra danneggiare le previsioni, ma i coefficienti non li abbiamo esaminati. Nel boosting gli alberi scelgono una variabile alla volta: la previsione non si destabilizza, ma il merito si divide tra ingressi simili. Per questo misuriamo il contributo della rete come differenza fra due configurazioni e non guardando il peso di una variabile.

Infine, la correlazione alta tra la mediana delle altre stazioni e il ritardo 0 dice che la rete porta in gran parte la stessa informazione della misura locale. È coerente con un miglioramento contenuto, ma non l'abbiamo testato separatamente. E Pearson misura solo relazioni lineari: non dice nulla sulla causalità.

### 4.6 Valori anomali validi e non validi

Torniamo alla regola dell'IQR. Un valore anomalo è lontano dagli altri, ma non per questo è sbagliato. Un anomalo valido è un valore insolito ma reale, per esempio la concentrazione durante un forte episodio di inquinamento: contiene informazione e va tenuto. Un anomalo non valido nasce da un errore, come un guasto o un codice speciale, e andrebbe corretto o escluso. La regola segnala i valori insoliti, ma non dice in quale caso siamo. Facciamo quindi due controlli.

Il primo cerca i valori fisicamente impossibili: concentrazioni nulle o negative, precipitazioni o vento negativi, punto di rugiada sopra la temperatura. Il risultato è nel blocco di output qui sotto.

Il secondo guarda se i valori alti sono sostenuti dalle misure vicine. Un picco reale lascia traccia: il PM₂.₅ cambia gradualmente da un'ora all'altra e le stazioni sono correlate. Un errore isolato comparirebbe in una sola stazione e in una sola ora. Per ogni misura sopra il limite interquartile controlliamo se anche l'ora precedente della stessa stazione, oppure la mediana delle altre stazioni alla stessa ora, è sopra quel limite. Il risultato è nel blocco qui sotto.

${evidence_extremes}

Il massimo è ${extreme_max_value} microgrammi per metro cubo, a ${extreme_max_station} il ${extreme_max_time}. Nell'ora precedente c'erano ${extreme_max_previous} e la mediana delle altre stazioni era ${extreme_max_others}: non è un valore isolato. È però un numero tondo, e potrebbe essere un limite di registrazione. Non abbiamo una fonte per verificarlo.

Quindi conserviamo i picchi, per tre ragioni. Non ci sono valori impossibili. Quasi tutte le misure più alte sono sostenute dall'ora precedente o dalle altre stazioni. E il compito comprende gli episodi intensi: toglierli renderebbe la valutazione più facile e meno rappresentativa. Restano ${extreme_limit_unsupported} misure di almeno ${extreme_limit} microgrammi per metro cubo e ${extreme_above_unsupported} sopra il limite interquartile senza questo sostegno. Non possiamo dire se siano errori. Le teniamo perché non abbiamo una prova contraria e sono poche, ma non abbiamo misurato il loro effetto sui risultati. E il controllo ha un limite: un errore che colpisse più stazioni o più ore consecutive passerebbe inosservato.

Nella parte successiva confrontiamo i modelli con e senza le altre stazioni. A questo punto passo la parola a Liliana, che spiega come abbiamo costruito il confronto.

# Parte II. Come abbiamo confrontato i modelli

*Voce proposta: Liliana Maiello. Tenere visibile la sequenza riferimento semplice, ingressi, validazione e confronto. I modelli servono a isolare il contributo delle informazioni di rete.*

## 5. Persistenza e metriche

Grazie, Chiara. Una volta costruite le coppie tra ora di emissione e misura futura, possiamo misurare la qualità delle previsioni. Partiamo dalla regola più semplice. Se alle otto la centralina registra 80 microgrammi per metro cubo, prevediamo 80 anche alle due del pomeriggio. Questa regola si chiama persistenza: mantiene la concentrazione attuale come previsione e non stima alcun parametro.

Perché proprio la persistenza e non un **riferimento stagionale**? Per dati orari, un riferimento stagionale userebbe il valore di ventiquattro ore prima del target, cioè il ciclo di un giorno. Noi però dobbiamo prevedere sei ore avanti, e la misura dell'ora di emissione è sei ore prima del target: è più vicina al target e contiene l'informazione più recente. Il **riferimento stagionale** guarda invece a ventiquattro ore prima del target, quindi a diciotto ore prima dell'emissione. Se i dati avessero un ciclo giornaliero forte, il **riferimento stagionale** potrebbe essere competitivo, ed è per questo che lo consideriamo un'alternativa seria. Non l'abbiamo però misurato, quindi non possiamo dire che sia peggiore. La nostra scelta è motivata, non un risultato: la persistenza è la regola più semplice e usa la misura più recente disponibile.

La persistenza è un riferimento concreto perché le misure vicine nel tempo possono assomigliarsi. Ecco l'output di `evaluate-persistence`, che salva i numeri in `outputs/persistence_baseline.json`.

${evidence_baseline}

Leggiamolo. Il comando conta 68.816 target osservati e 67.813 casi valutabili. Negli altri 1.003 casi manca la misura all'ora di emissione, quindi la persistenza non può fare previsione. Solo i 67.813 casi valutabili permettono di calcolarla, e quindi di confrontarla con Ridge e boosting.

Su questi casi la persistenza ottiene MAE 26,60 e RMSE 48,64. Per spiegare i due numeri, partiamo dal residuo. Se prevediamo 80 e osserviamo 100, il residuo è meno 20. Se prevediamo 120, è più 20. Il MAE prende il valore assoluto in entrambi i casi e ne fa la media. Qui indica una distanza media dalla misura futura di 26,60 microgrammi per metro cubo.

**MAE = (1/<i>n</i>) Σ<sub>i</sub> |ŷ<sub>i</sub> − <i>y</i><sub>i</sub>|.**

**RMSE = √[(1/<i>n</i>) Σ<sub>i</sub> (ŷ<sub>i</sub> − <i>y</i><sub>i</sub>)²].**

L'RMSE eleva al quadrato gli scarti, ne calcola la media e prende la radice. Se il singolo errore raddoppia, il suo contributo prima della radice quadruplica. La radice riporta la metrica nell'unità della concentrazione. Come esempio illustrativo, due errori assoluti di 10 e 30 danno un MAE di 20 e un RMSE di circa 22,36. Due errori di 20 danno lo stesso MAE e un RMSE di 20. Il MAE è la metrica principale del progetto e leggiamo l'RMSE accanto a esso per accorgerci di possibili variazioni negli scarti più grandi.

Distinguiamo poi due insiemi. Confrontiamo i modelli locale e di rete su tutti i target osservati, perché entrambi producono una previsione per quegli esempi. Quando confrontiamo con la persistenza usiamo i casi comuni, cioè quelli in cui tutti i metodi hanno una previsione. Se confrontassimo il punteggio di un metodo su tutte le ore con quello di un altro su un sottoinsieme, la differenza potrebbe dipendere dalle ore escluse. Usare gli stessi casi per tutti elimina questa ambiguità.

## 6. Due configurazioni degli ingressi

### 6.1 Che cosa sa la versione locale

La configurazione locale contiene 14 variabili in ingresso. Quattro rappresentano la concentrazione locale di PM₂.₅ con ritardi di 0, 1, 6 e 24 ore. Riprendendo l'esempio della previsione alle otto, usiamo la misura delle otto (ritardo 0), delle sette (ritardo 1), delle due di notte (ritardo 6) e delle otto del giorno prima (ritardo 24), quando disponibili. Il target, cioè il valore da prevedere, è alle due del pomeriggio, sei ore dopo l'emissione.

I ritardi danno al modello più di una fotografia. Per esempio, una concentrazione corrente di 80 può seguire ore con valori inferiori oppure essere in discesa dopo un picco. I valori passati aiutano a distinguere questi casi. Il ritardo di 24 ore dà anche una misura della stessa ora del giorno precedente. Abbiamo fissato questo insieme per il confronto e i risultati riguardano quella scelta.

Perché proprio quei quattro ritardi? Ognuno risponde a una domanda diversa. Il ritardo zero è il livello attuale, lo stesso numero che userà la persistenza. Il ritardo di un'ora dice se la concentrazione sta salendo o scendendo. Il ritardo di sei ore ricopre le sei ore che precedono l'emissione, un intervallo della stessa lunghezza dell'orizzonte. Il ritardo di ventiquattro ore riprende la stessa ora del giorno prima, nell'idea che esista un ciclo giornaliero. Più avanti vedremo con l'autocorrelazione che questa idea, nei dati, non si vede chiaramente. Abbiamo tenuto la storia breve apposta: con poche colonne locali è più semplice attribuire alle tre variabili di rete la differenza tra le due versioni. Non abbiamo provato altre combinazioni di ritardi, quindi non possiamo dire che questa sia la migliore.

Altre quattro colonne rappresentano ora e mese attraverso seno e coseno. Servono a rappresentare un ciclo: con i soli numeri interi, le 23 e le 0 sembrerebbero lontane, mentre sul cerchio sono vicine. Per un ciclo di 24 ore prendiamo l'angolo 2π × ora / 24 e usiamo le due coordinate del punto sul cerchio. Per il mese facciamo lo stesso su un ciclo di dodici mesi. Lasciamo che il modello apprenda il contributo di queste informazioni di calendario.

Entrano infine temperatura, pressione, punto di rugiada, precipitazioni, velocità e direzione del vento all'emissione. In entrambe le configurazioni manteniamo la stessa storia locale, lo stesso calendario e lo stesso meteo. Così la differenza tra le due versioni dipende solo dalle tre colonne di rete.

### 6.2 Che cosa aggiunge la versione con le altre stazioni

La versione di rete ha 17 colonne. Per ogni emissione prendiamo il PM₂.₅ misurato nello stesso istante nelle altre undici stazioni. La stazione che stiamo prevedendo è esclusa, perché compare già negli ingressi locali. Con i valori disponibili calcoliamo tre riepiloghi: la mediana, l'intervallo interquartile e il numero di stazioni con misura. La mediana descrive il livello centrale, l'intervallo interquartile la dispersione della metà centrale. Il conteggio indica quante misure sostengono il riepilogo.

**Perché tre riepiloghi e non undici colonne.** Il modello è unico per tutte le stazioni, e le «altre undici» cambiano secondo la stazione da prevedere: una stessa colonna indicherebbe centraline diverse da un esempio all'altro. Mediana, IQR e conteggio hanno invece sempre lo stesso significato, restano calcolabili quando qualche stazione non ha la misura e aggiungono solo tre ingressi. Il prezzo è che perdiamo l'informazione su quale stazione ha misurato che cosa, per esempio quella sopravento. Non abbiamo provato le colonne separate.

**Perché non gli altri inquinanti.** Il dataset contiene anche PM₁₀, SO₂, NO₂, CO e O₃. Non li usiamo perché la domanda riguarda un solo cambiamento: aggiungere il PM₂.₅ delle altre stazioni. Con più variabili il confronto sarebbe più ampio, e dovremmo aggiungerle a entrambe le configurazioni. È una scelta di perimetro e non un risultato: non abbiamo verificato se quegli inquinanti ridurrebbero l'errore.

Immaginiamo che la stazione da prevedere legga 80 e che le altre osservazioni siano distribuite intorno a 40. In un secondo scenario la misura locale è sempre 80, ma le altre centraline registrano valori elevati. Il modello locale potrebbe ricevere ingressi simili. Quello di rete ha una variabile in più per distinguere i due contesti. Il senso del confronto è capire se questa distinzione migliora le previsioni quando la mettiamo alla prova.

Torniamo alla riga di prima. Nei file `outputs/development_targets.csv.gz` e `outputs/development_features.csv.gz` ogni esempio ha l'ora del target avanzata di sei ore, mentre la misura locale all'emissione è tra gli ingressi. I ritardi che cadono prima dell'inizio del calendario restano vuoti. In una riga con tutte le altre stazioni osservate, la mediana di rete si basa su undici valori.

${evidence_development_record}

Il conteggio serve anche a capire perché alcune colonne hanno più assenze di altre. Ecco i mancanti per colonna, come li riporta `build-features` in `outputs/development_features.json`.

${evidence_feature_summary}

Nelle 368.568 righe candidate vediamo 688 mediane mancanti e 732 intervalli interquartili mancanti. La differenza di 44 corrisponde ai casi con una sola misura di rete: basta per la mediana, ma per l'IQR ne servono almeno due. Per questi ingressi interviene il preprocessing (sezione 7.2).

## 7. Validazione cronologica e trasformazioni

### 7.1 Quali righe possono entrare nell'addestramento

Per scegliere le impostazioni senza toccare il test, dividiamo lo sviluppo in quattro blocchi di validazione. Ogni blocco copre circa due mesi e viene trattato come se fosse futuro. Iniziano a gennaio, marzo, maggio e luglio 2016. Per ogni blocco addestriamo il modello solo con i dati precedenti alla sua prima emissione, e lo valutiamo sui target del blocco. Il periodo di addestramento cresce a ogni blocco: al blocco successivo usiamo anche le osservazioni del blocco precedente, perché a quel punto sono già note.

Per capire il vincolo, pensiamo alla prima previsione di gennaio. Il primo target del blocco è a mezzanotte del primo gennaio 2016, quindi la sua previsione parte il 31 dicembre alle 18, sei ore prima. Il modello può usare solo risposte il cui valore era già noto alle 18 del 31 dicembre. Un confine fissato a mezzanotte lascerebbe entrare valori delle ultime ore del 31 dicembre, che a quell'ora erano ancora futuri. Per questo fissiamo il confine sull'ora di emissione effettiva.

Se mescolassimo le righe a caso, ore vicine finirebbero sia nell'addestramento sia nella validazione. Due ore vicine hanno ingressi in comune e concentrazioni simili, quindi il modello vedrebbe in anticipo quasi la risposta. La validazione cronologica evita questo problema, e la stessa regola temporale vale per tutti i modelli e per entrambe le configurazioni.

### 7.2 Come prepariamo gli ingressi per Ridge

Ridge lavora solo con numeri, senza valori mancanti. Per ogni colonna numerica sostituiamo le assenze con la mediana dell'addestramento (imputazione). Poi standardizziamo: sottraiamo la media e dividiamo per la deviazione standard, entrambe stimate sull'addestramento. Un valore standardizzato dice di quante deviazioni standard l'ingresso si allontana dalla media. Così le colonne hanno scale confrontabili quando penalizziamo i coefficienti.

Per il vento usiamo una colonna 0/1 per ciascuna direzione: per esempio NE vale 1 quando il vento viene da nord-est e 0 altrimenti. Le assenze hanno una categoria propria. Le categorie sono quelle viste nell'addestramento. Il controllo conta anche le righe di validazione con una direzione mai vista nell'addestramento: nei nostri blocchi sono zero.

Nel codice, mediane, medie, deviazioni standard e categorie vengono stimate solo sull'addestramento, e poi riapplicate alla validazione o al test. Se calcolassimo una mediana sull'intero dataset prima di dividere, le misure future contribuirebbero a una trasformazione usata per il passato. Per questo il preprocessing viene stimato dentro ciascun blocco.

Il controllo riporta quante celle mancano prima della trasformazione e verifica che, dopo, tutti gli ingressi siano numeri finiti. Non tocca il target: le misure usate per calcolare l'errore restano le concentrazioni future osservate. Imputare una colonna d'ingresso ci permette di ottenere una previsione. Imputare il target, invece, cancellerebbe il dato con cui verifichiamo la previsione.

### 7.3 Che cosa mostra il controllo sul primo blocco

Questo è l'output di `audit-preprocessing`, che salva `outputs/preprocessing_audit.json`. Lo leggiamo sul primo blocco, ma le stesse righe ci sono per tutti e quattro.

${evidence_preprocessing}

Nel primo blocco abbiamo 292.008 righe di addestramento e 17.126 target di validazione. L'ultimo target ammesso è alle 17 del 31 dicembre: il vincolo esclude 70 target osservati che sarebbero noti solo dopo la prima emissione del blocco, quindi non possiamo usarli per addestrare. La mediana della misura locale all'emissione, calcolata sull'addestramento, è 58 microgrammi per metro cubo. Se nella validazione manca questo ingresso, usiamo 58 come valore di riempimento. Le altre colonne numeriche hanno ciascuna la propria mediana.

**Perché la mediana e non la media.** La mediana è il valore centrale dei dati ordinati. Pochi valori molto alti, come nei picchi di inquinamento, spostano la media ma quasi non spostano la mediana. Per questo come valore di riempimento usiamo la mediana, che rappresenta meglio un'ora tipica quando la distribuzione ha una coda lunga.

Nel primo blocco le celle mancanti passano da 665 (configurazione locale) e 689 (rete) a zero, e nessun esempio viene perso: restano tutti i 17.126. Le colonne passano a 30 e 33 perché il vento diventa un insieme di indicatori 0/1. Lo stesso controllo passa in tutti e quattro i blocchi.

Nel file `preprocessing.py` sono separati due passaggi: il filtro che seleziona le righe ammissibili, e il trasformatore che prepara gli ingressi per Ridge. Così si verifica che le trasformazioni siano stimate sull'addestramento e che l'errore sia calcolato sulle misure future osservate.

## 8. Ridge e gradient boosting

### 8.1 Ridge, il modello lineare regolarizzato

Una regressione lineare prevede il valore sommando una costante, l'intercetta, e il prodotto di ciascun ingresso per il proprio coefficiente. I coefficienti si stimano sui dati di addestramento. Con Ridge, alla somma degli errori quadratici aggiungiamo la somma dei quadrati dei coefficienti, moltiplicata per α, un parametro che regola la penalità.

**Obiettivo di Ridge = Σ<sub>i</sub> (<i>y</i><sub>i</sub> − ŷ<sub>i</sub>)² + α Σ<sub>j</sub> <i>w</i><sub>j</sub>².**

Il primo termine serve a ricostruire bene le concentrazioni osservate. Il secondo rende costoso usare coefficienti molto grandi. Questo è utile perché ritardi e riepilogo di rete contengono in parte lo stesso segnale. In una regressione non penalizzata due coefficienti grandi di segno opposto potrebbero compensarsi nell'addestramento, producendo una soluzione sensibile a piccole variazioni degli ingressi. La penalità favorisce soluzioni con pesi più contenuti.

Abbiamo usato α pari a uno come riferimento in entrambe le configurazioni. Ogni versione ha i propri coefficienti, perché viene addestrata sui propri ingressi. Ha però le stesse righe, la stessa regola temporale e la stessa penalità. Così il confronto all'interno di Ridge misura che cosa guadagniamo, o perdiamo, introducendo le tre colonne di rete. La sensibilità a valori diversi di α è discussa nella sezione 9.4.

**Il compromesso tra bias e varianza.** La varianza indica quanto il modello cambierebbe se lo stimassimo su dati di addestramento diversi. Il bias è l'errore sistematico di un modello troppo vincolato. Aumentando α i coefficienti si riducono: la varianza scende e il bias cresce. Con α = 0 non c'è penalità.

**Perché Ridge e non le alternative lineari.** La regressione lineare ordinaria (OLS, minimi quadrati) minimizza solo gli errori quadratici. Ridge aggiunge la penalità L2, sui quadrati dei coefficienti. Lasso usa la penalità L1, sui valori assoluti, e può portare alcuni coefficienti esattamente a zero, cioè escludere ingressi. Elastic Net combina le due. Scegliamo Ridge perché gli ingressi sono pochi, scelti da noi e correlati tra loro: vogliamo ridurre i coefficienti instabili, non selezionare variabili. Sull'errore la penalità conta però pochissimo: nella ricerca su α il MAE è quasi identico tra una penalità quasi nulla (0,01) e valori molto più grandi (fino a 100), quindi non ci aspettiamo differenze apprezzabili rispetto a OLS. OLS, Lasso ed Elastic Net non li abbiamo addestrati: la scelta è motivata dalla teoria.

### 8.2 Gradient boosting a istogrammi

Come secondo modello abbiamo scelto il gradient boosting a istogrammi. Un albero di regressione costruisce regioni dello spazio degli ingressi con domande del tipo «la misura locale è inferiore a questa soglia?». Le ramificazioni successive permettono di usare le variabili in modo condizionato. Per esempio, il contributo della concentrazione di rete può variare quando quella locale è già alta. Gli alberi possono rappresentare relazioni di questa forma.

Il boosting parte da una previsione iniziale e aggiunge alberi in sequenza. Con la perdita quadratica, ogni nuovo albero approssima la correzione che serve ancora, cioè gli scarti tra osservato e previsione corrente. Qui il segno è l'opposto di quello usato per i residui nella sezione 12.3, dove il residuo è previsto meno osservato. Se un gruppo viene sottostimato, la correzione che serve a quel gruppo è positiva. Il tasso di apprendimento stabilisce quanta parte della correzione entra a ogni passo.

**<i>F</i><sub>m</sub>(<i>x</i>) = <i>F</i><sub>m−1</sub>(<i>x</i>) + η <i>h</i><sub>m</sub>(<i>x</i>).**

La variante a istogrammi raggruppa i valori numerici in intervalli quando cerca le soglie. Gestisce direttamente i valori mancanti, e il vento lo rappresentiamo come categoria, a partire dalle categorie dell'addestramento. Abbiamo fissato 100 iterazioni, un tasso pari a 0,1, al massimo 31 foglie per albero e il seme 42, che rende il risultato ripetibile. L'arresto anticipato, che fermerebbe il boosting prima delle 100 iterazioni, è disattivato. Il numero massimo di foglie limita quante regioni può distinguere ogni albero.

Ridge e boosting rappresentano due modi diversi di usare gli stessi dati. Vogliamo vedere sia quale procedura produce errori più bassi sia se le informazioni delle altre stazioni risultano utili in entrambe. Il confronto tra famiglie include anche le differenze nella gestione degli ingressi. Per attribuire un divario alla sola non linearità servirebbe un esperimento che isolasse quella scelta.

### 8.3 Perché questi modelli, questa metrica e questi iperparametri

Abbiamo scelto due modelli con ipotesi molto diverse. Ridge è lineare: i coefficienti si leggono, e la penalità lo rende stabile quando molte colonne sono correlate, come i ritardi e le stazioni tra loro. Il boosting rappresenta soglie e interazioni, per esempio fra vento e concentrazione, senza che dobbiamo scriverle noi. Se le altre stazioni aiutano con entrambi, il risultato non dipende da un'unica famiglia di modelli. Resta però un avvertimento: quando confrontiamo Ridge e boosting confrontiamo procedure complete, compreso il modo in cui trattano i valori mancanti. Non possiamo attribuire la differenza alla sola non linearità.

Il MAE è la nostra metrica principale perché risponde alla domanda più diretta: di quanti microgrammi sbagliamo in media. L'RMSE pesa di più gli scarti grandi e lo leggiamo accanto, perché nei picchi gli errori sono enormi. C'è poi una distinzione che può venire fuori in domanda: addestriamo con la perdita quadratica, cioè la funzione che il modello cerca di rendere piccola, e valutiamo con il MAE. Le due non devono coincidere: la perdita guida l'addestramento, la metrica misura la qualità sui dati nuovi. Una perdita assoluta o quantile sarebbe più coerente con il MAE ed è fra i passi successivi.

Quanto agli iperparametri, siamo partiti dai valori predefiniti di scikit-learn, uguali per le due configurazioni e per tutti i blocchi. La domanda riguarda gli ingressi a parità di modello, quindi non volevamo che una configurazione fosse ottimizzata più dell'altra. Ma «predefinito» non significa «giusto», e per questo nella sezione successiva li abbiamo messi alla prova.

### 8.4 Perché solo due modelli, e quali altri avremmo potuto usare

Questa è una domanda da aspettarsi, e conviene rispondere con ordine. Prima: quali altri modelli esistevano nella dispensa del corso e si potevano applicare a una regressione. C'era la regressione lineare e la sua versione regolarizzata, Ridge. C'erano l'albero di regressione, la foresta casuale e il bagging. C'erano i k vicini, la macchina a vettori di supporto per la regressione, che si chiama SVR, e le reti neurali, comprese quelle ricorrenti, pensate per le sequenze. Non si potevano usare direttamente la regressione logistica, le SVM di classificazione e ID3, perché servono per prevedere classi. E PCA e le mappe dei dati non sono modelli di previsione: sono tecniche non supervisionate.

Seconda cosa: perché ne abbiamo scelti due. La nostra domanda riguarda gli ingressi, non il modello. Vogliamo sapere se aggiungere le altre stazioni cambia l'errore a parità di modello. Per rispondere non serve una gara fra tutti i modelli, servono pochi modelli ben motivati e con ipotesi diverse. Se il vantaggio compare in entrambi, non dipende da una sola famiglia.

Ridge è la linea di base lineare. I coefficienti si leggono, e la penalità serve proprio per ingressi molto correlati, come i ritardi e le stazioni tra loro. Ha un solo iperparametro, α, che nella ricerca influisce poco. Il boosting rappresenta soglie e interazioni, per esempio fra vento e concentrazione, senza che le scriviamo noi. Gestisce da solo i valori mancanti e il vento come categoria, e su dati tabellari di questa dimensione è in genere fra le famiglie più forti. Questa è un'attesa teorica, non un risultato che abbiamo misurato.

Terza cosa: perché non gli altri. L'albero singolo ha varianza alta e di solito è battuto da foreste e boosting. La foresta casuale è un modello ad alberi come il boosting, quindi darebbe una conferma più che un'ipotesi nuova. I k vicini dipendono dalla distanza e dalla scala, e con il vento trattato come categoria, ritardi e meteo correlati e centinaia di migliaia di righe sono costosi e poco robusti. La SVR con kernel ha un costo che cresce più che linearmente con le righe, ed è poco pratica a questa scala. Le reti neurali su dati tabellari richiedono molta messa a punto e sono meno leggibili, e la dispensa le usa su immagini e sequenze. Una rete ricorrente sarebbe coerente con la natura temporale dei dati, ma cambierebbe il disegno, perché i nostri ritardi costruiti a mano diventerebbero sequenze apprese.

Infine il limite, che va dichiarato per primo se ce lo chiedono: non abbiamo confrontato empiricamente altri modelli. È una giustificazione teorica e pratica, non un risultato. Il capitolo 10 della dispensa confronta foreste, boosting e SVR sullo stesso tipo di problema, e noi ne abbiamo due. La risposta onesta è che la domanda riguarda gli ingressi, e che una foresta casuale sarebbe un controllo di robustezza facile da aggiungere.

## 9. Risultati e controlli in validazione

### 9.1 Che cosa migliora sui blocchi di sviluppo

Ecco gli output di `evaluate-ridge` e `evaluate-boosting`, con i risultati salvati in `outputs/ridge_validation.json` e `outputs/boosting_validation.json`.

${evidence_ridge_validation}

${evidence_boosting_validation}

Sui 68.816 target di validazione confrontiamo la rete con la configurazione locale, tenendo fissi modello e casi. Per ogni modello calcoliamo la differenza tra il MAE con la rete e il MAE locale, che chiamiamo Δ MAE. Nei risultati troviamo un Δ MAE di meno 1,06 per Ridge e di meno 0,73 per il boosting. Il segno negativo indica una riduzione dell'errore. Accanto leggiamo l'RMSE, per capire se migliorano anche gli scarti grandi.

| Modello | MAE locale | MAE rete | Δ MAE | RMSE locale | RMSE rete |
| :--- | ---: | ---: | ---: | ---: | ---: |
${evidence_validation_rows}

Nel boosting il MAE scende mentre l'RMSE sale leggermente, da 41,47 a 41,59. La riduzione media degli scarti assoluti può convivere con un peggioramento della media degli scarti quadratici. Questa tabella rende concreto il motivo per cui abbiamo affiancato le due metriche. Per capire quali casi producono la differenza, serve guardare gli errori individuali o per fascia.

Un altro esempio riguarda i casi comuni alla persistenza. Su questi casi la versione locale di Ridge ha un MAE di 26,86, contro 26,60 della persistenza: in validazione, quindi, Ridge locale fa peggio della regola semplice. Con la rete, Ridge arriva a 25,89 di MAE, e batte la persistenza. Il RMSE della versione locale scende invece da 48,64 della persistenza a 44,08. Le due metriche possono dare letture diverse perché pesano diversamente gli errori grandi.

![Δ MAE per blocco](../outputs/analysis/figures/validation_mae_changes.png)

**Figura 11.** Variazione del MAE per blocco di validazione.

Ogni punto corrisponde a un blocco. La linea dello zero rappresenta il caso in cui aggiungere la rete lascia uguale l'errore. Entrambi i modelli restano sotto zero in tutti e quattro i blocchi. In Ridge la riduzione è più pronunciata a gennaio e si attenua nei blocchi successivi. Per il boosting il vantaggio maggiore compare nel blocco di marzo. Osservare punti tutti sotto zero ci dice che il risultato medio si ripete nei blocchi studiati, con intensità diverse.

### 9.2 Dall'addestramento ai periodi successivi

Fin qui abbiamo confrontato rete e configurazione locale sui dati successivi all'addestramento, cioè sui dati di validazione. Ora verifichiamo quanto cambia l'errore rispetto alle righe su cui il modello è stato stimato. Per ciascun blocco facciamo un solo addestramento per configurazione. Con quel modello calcoliamo il MAE prima sulle righe dell'addestramento e poi su quelle della validazione. I comandi di valutazione salvano entrambi i risultati. La colonna dell'addestramento aggrega **${training_row_uses} usi di righe**. Poiché il periodo di addestramento cresce a ogni blocco, una stessa riga può entrare in più blocchi. La validazione aggrega invece 68.816 target di periodi distinti.

| Configurazione | MAE addestramento | MAE validazione | Validazione − addestramento |
| :--- | ---: | ---: | ---: |
${training_validation_rows}

Complessivamente il MAE di validazione è più basso di quello di addestramento. Se guardiamo però il boosting con le altre stazioni nel blocco di marzo, passiamo da circa 25,84 sull'addestramento a 27,98 in validazione. In quello di luglio passiamo da 25,57 a 19,58. È lo stesso protocollo in periodi diversi. Anche la persistenza, che non stima parametri, mostra errori più bassi negli ultimi due blocchi: il calendario conta. Per questo il divario va letto insieme ai periodi, e il confronto sul test resta la verifica su un periodo separato.

### 9.3 Quali colonne spiegano il guadagno osservato

Per capire quale passaggio pesa di più, con `analyze-validation` abbiamo aggiunto gli ingressi in due tappe: prima solo la mediana, poi IQR e conteggio. Il primo passaggio, dal locale alla mediana, riduce il MAE di circa 0,94 per Ridge e di 0,67 per il boosting. Il secondo, che aggiunge IQR e conteggio, riduce meno. Nel grafico sono le due frecce da leggere da sinistra a destra.

![Contributo delle variabili di rete](../outputs/analysis/figures/validation_ablation.png)

**Figura 12.** Confronto tra ingressi locali, aggiunta della mediana e aggiunta di tutte le variabili di rete.

| Modello | Locale | + mediana | Rete | Δ con mediana | Δ ulteriore |
| :--- | ---: | ---: | ---: | ---: | ---: |
${evidence_ablation_rows}

La parte maggiore del guadagno, in questa sequenza, arriva già con la mediana. Il secondo scarto misura IQR e conteggio insieme, dopo la mediana. Per isolare ciascuna variabile in un ordine diverso servirebbe un altro confronto.

Questo tipo di prova si chiama **studio di ablazione** (ablation study): si aggiunge o si toglie un gruppo di ingressi, tenendo fissi modello e casi, per vedere quanto contribuisce. È diverso dall'analisi di sensibilità, che tiene fissi gli ingressi e varia un iperparametro per vedere se il risultato cambia, e dall'ottimizzazione degli iperparametri, che cerca il valore con l'errore più basso.

### 9.4 Quanto dipende dalle impostazioni e dalle previsioni negative

![Sensibilità degli iperparametri](../outputs/analysis/figures/validation_sensitivity.png)

**Figura 13.** Sensibilità del MAE di validazione alla penalità di Ridge e al numero massimo di foglie del boosting.

Abbiamo variato α in Ridge e il numero massimo di foglie nel boosting, mantenendo gli stessi quattro blocchi. In ogni pannello confrontiamo la configurazione locale e quella di rete alla stessa impostazione. Con le penalità provate, il MAE di Ridge cambia poco. Con i limiti di foglie provati, il boosting con la rete resta migliore del locale, con ampiezze diverse. I due assi verticali hanno scale diverse: per confrontare le grandezze leggiamo le unità di ciascun pannello.

### 9.5 Ricerca degli iperparametri e curva sulle iterazioni

Fin qui abbiamo variato un parametro alla volta. Abbiamo poi fatto una ricerca vera, con il comando `tune-models`, sempre sui quattro blocchi di validazione e mai sul test. Per Ridge abbiamo provato sette valori di α, da 0,01 a 10.000; α regola la penalità. Per il boosting abbiamo provato tutte le combinazioni di tre tassi di apprendimento (0,05, 0,1 e 0,2), tre limiti di foglie (15, 31 e 63) e sette numeri di iterazioni tra 25 e 500: 3 × 3 × 7 = 63 combinazioni per ciascuna configurazione di ingressi. Il criterio di scelta è il MAE di validazione complessivo. Il codice controlla anche che, alle impostazioni iniziali, la ricerca ritrovi esattamente i numeri già salvati: se non succedesse, la ricerca si fermerebbe.

Un dettaglio tecnico che aiuta a spiegarla: non addestriamo un modello diverso per ogni numero di iterazioni. Un boosting da 500 alberi contiene già al suo interno le previsioni a 25, a 50, a 100 alberi, perché ogni albero si somma ai precedenti. La funzione `staged_predict` ci restituisce quelle previsioni intermedie, e così calcoliamo l'errore a ogni tappa con un solo addestramento.

Questa è la tabella salvata in `outputs/analysis/hyperparameter_search.json`, con la combinazione migliore e la scelta iniziale per ciascun insieme di ingressi. La commentiamo dopo il grafico.

| Ingressi | Posizione | η | Foglie | Iterazioni | MAE validazione | MAE addestramento |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${search_rows}

![Ricerca degli iperparametri](../outputs/analysis/figures/hyperparameter_search.png)

**Figura 14.** MAE di validazione al variare di α in Ridge e delle iterazioni nel boosting con le altre stazioni.

*Indicare prima il pannello di sinistra, poi quello di destra, e per ultima la linea verticale.*

Il pannello di sinistra è Ridge, con una linea per la configurazione locale e una per quella con le altre stazioni. Sull'asse orizzontale c'è α in scala logaritmica, su quello verticale il MAE di validazione. La curva è praticamente piatta: tra α uguale a 0,01 e α uguale a 100 il MAE cambia meno di un millesimo di microgrammo. Peggiora soltanto con una penalità enorme, α uguale a 10.000, e anche lì di circa 0,20. Il motivo è che con variabili standardizzate e decine di migliaia di righe la penalità incide poco sulla stima. Quindi α uguale a 1 non è una scelta critica.

Il pannello di destra è il più istruttivo. Mostra il boosting con la rete e 31 foglie, al variare delle iterazioni, cioè del numero di alberi. Ci sono tre tassi di apprendimento, con una curva per ciascuno. Seguiamo quella con tasso 0,1, che è la nostra scelta. La linea tratteggiata è l'errore sui dati di addestramento: scende di continuo, da circa 29,4 a 22,0 microgrammi passando da 25 a 500 alberi. Più alberi significa più capacità di adattarsi ai dati visti. La linea continua è l'errore di validazione: scende fino a un minimo di 23,82 a 100 iterazioni, e poi risale fino a 24,26. Quando le due linee si allontanano, il modello sta imparando particolarità dei periodi passati che non si ripetono. Questo è il sovradattamento. L'opposto, il sottoadattamento, è un modello troppo semplice, che sbaglia anche sui dati che ha visto. La linea verticale segna le 100 iterazioni che avevamo scelto all'inizio, e cade proprio sul minimo.

Qui chiudiamo una questione aperta. Prima avevamo visto che in validazione l'errore è a volte più basso che sull'addestramento. Questo non dimostra l'assenza di sovradattamento, perché i periodi hanno difficoltà diverse. La curva, invece, cambia solo la flessibilità del modello, a parità di dati: è il confronto più pulito.

La tabella riporta, per ciascun insieme di ingressi, la combinazione migliore e la scelta iniziale, con la sua posizione in classifica, cioè quante combinazioni fanno meglio. Con le altre stazioni la migliore ha tasso di apprendimento 0,05, 31 foglie e 150 iterazioni: 23,73 contro 23,82, un guadagno di 0,09 microgrammi, circa lo 0,4 per cento. La nostra scelta iniziale è nona su 63. Con gli ingressi locali la scelta iniziale è terza, e la differenza dalla migliore è di un centesimo: 24,55 contro 24,54. Sono differenze molto più piccole del contributo delle altre stazioni. In più sono ottimistiche, perché la migliore di sessantatré prove sullo stesso insieme tende sempre a sembrare migliore di quanto sia.

Ecco la decisione, che dobbiamo saper motivare: manteniamo le impostazioni iniziali. La ricerca mostra che la scelta non è critica e non cambia le conclusioni. Non abbiamo ripetuto il test con la combinazione migliore: sceglieremmo le impostazioni guardando il test, che allora non sarebbe più un test. I limiti da dichiarare: la griglia varia solo alcuni parametri e non, per esempio, il numero minimo di esempi per foglia.

### 9.6 Controllo delle previsioni negative

Nello stesso controllo compare un limite pratico: un modello di regressione può prevedere concentrazioni negative, che sono impossibili. In validazione osserviamo 1.722 previsioni sotto zero per Ridge locale e 1.575 con la rete, a fronte di 17 e 12 per il boosting. Per misurarne l'effetto, portiamo a zero solo le previsioni negative e ricalcoliamo gli errori. Questo è lecito perché i target non sono mai negativi.

| Metodo | Cambiate in validazione | MAE prima → dopo | RMSE prima → dopo |
| :--- | ---: | ---: | ---: |
${evidence_bounds_rows}

Con un osservato di 5 e una previsione di meno 3, l'errore assoluto vale 8. Portando la previsione a zero, diventa 5. Se il target non è negativo, portare a zero una previsione negativa non può far crescere l'errore; le previsioni già positive restano invariate. La tabella quantifica questo effetto nella validazione. I punteggi principali del progetto usano le previsioni originali.

Fin qui abbiamo usato il periodo di sviluppo per costruire il confronto e fare i controlli. Passo la parola a Diego, che spiega che cosa troviamo applicando le impostazioni di riferimento al periodo riservato al test.

# Parte III. Risultati, limiti e risposta finale

*Voce proposta: Diego Scherzo. Mostrare prima il confronto complessivo, poi scegliere un grafico per spiegare perché la media va letta insieme alla diagnostica.*

## 10. Come abbiamo aperto il test

Grazie, Liliana. Dopo la validazione abbiamo fissato le configurazioni e siamo passati a un periodo successivo, separato dallo sviluppo. Il test copre i target dal primo settembre 2016 al 28 febbraio 2017. I quattro modelli del confronto, Ridge locale, Ridge di rete, boosting locale e boosting di rete, vengono riaddestrati una volta con le impostazioni di riferimento. Da quel momento in poi i parametri restano fissi. Ecco l'output di `evaluate-test`, da cui prendiamo tutti i numeri che seguono.

${evidence_holdout}

La prima previsione del test è emessa il 31 agosto alle 18. Per addestrare il modello usiamo solo target già noti a quell'ora: l'ultimo ammesso è quello delle 17 dello stesso giorno. Restano così 360.822 esempi osservati di addestramento. I 72 target di sviluppo fra le 18 e le 23 del 31 agosto vengono esclusi, perché a quell'ora non erano ancora noti. Non vanno confusi con le 72 emissioni di agosto il cui target cade a settembre: quelle appartengono al test, e la loro previsione parte da agosto.

Durante il test aggiorniamo gli ingressi con le misure disponibili a ciascuna ora di emissione. Per esempio, il ritardo zero di una previsione di settembre è la misura di quell'ora. I coefficienti di Ridge e gli alberi del boosting, invece, restano quelli stimati prima del test. Distinguere aggiornare gli ingressi da aggiornare il modello è essenziale per leggere il protocollo.

Dei 52.128 candidati di test, 51.063 hanno un target osservato. Negli altri 1.065 la riga c'è, ma il PM₂.₅ futuro manca. Per confrontare con la persistenza serve anche la misura all'ora di emissione: i casi che hanno tutto sono 50.435, cioè il 98,77% dei target osservati. Il codice salva ogni previsione con stazione, ora di emissione, ora del target e valore osservato. Così possiamo ricostruire i casi usati in ciascun confronto.

Sulle ore in cui il target manca abbiamo già mostrato il controllo con le altre stazioni, nella sezione 2.2.

## 11. Risposta numerica alla domanda

### 11.1 Stesso modello, diversi ingressi

Ora possiamo rispondere alla domanda iniziale. Sui 51.063 target osservati, il MAE scende con la rete da 37,49 a 35,98 per Ridge e da 34,65 a 33,60 per il boosting. In `outputs/holdout_evaluation.json` lo scarto è calcolato prima di arrotondare, quindi le riduzioni sono 1,51 e 1,04 microgrammi per metro cubo, pari al 4,04% e al 3,01%. Questi valori vengono dalla colonna «tutti», cioè dai target osservati su tutto il test. La colonna «comuni» serve invece per aggiungere la persistenza al confronto.

| Metodo | MAE, tutti | RMSE, tutti | MAE, comuni | RMSE, comuni |
| :--- | ---: | ---: | ---: | ---: |
${evidence_test_rows}

La risposta alla domanda iniziale è quindi che le misure di rete, riepilogate nel modo che abbiamo descritto, abbassano l'errore medio del test per entrambe le famiglie. In termini di Δ MAE, Ridge guadagna di più con la rete. Il boosting con la rete è la configurazione con il MAE finale più basso. Sono due letture della stessa tabella: una confronta il guadagno interno a un modello, l'altra il livello finale degli errori tra procedure.

Nel test diminuisce anche l'RMSE di entrambi i modelli. Nel boosting passa da 58,89 a 57,42, mentre in validazione era leggermente aumentato. Sviluppo e test forniscono due riscontri su periodi diversi. Il risultato del test ci permette di dire come sono cambiati gli errori in quel periodo senza usare quei numeri per riscrivere le scelte fatte prima.

### 11.2 Confronto con la persistenza

Sui 50.435 casi comuni, la persistenza ottiene un MAE di 38,29, Ridge con la rete 35,85 e il boosting con la rete 33,49. Possiamo confrontare questi numeri direttamente, perché ogni metodo è valutato sulle stesse stazioni alle stesse ore. Il boosting con la rete riduce il MAE di circa 4,80 rispetto alla persistenza. Questo confronto mette a confronto due procedure complete: il modello, con tutti i suoi ingressi, contro la sola misura attuale. Il contributo della rete da solo si legge invece nel confronto tra il boosting locale e quello di rete.

Ogni numero va letto insieme all'insieme di casi su cui è calcolato. La tabella su tutti i target risponde alla domanda principale. Quella sui casi comuni include anche la persistenza. La differenza fra 33,60 e 33,49 per lo stesso boosting dipende solo dai casi su cui facciamo la media: sono le stesse previsioni, valutate su due insiemi di casi diversi.

### 11.3 Come calcoliamo lo scarto appaiato

Come si ottiene il Δ MAE a partire dalle singole previsioni? Prendiamo il primo caso di `holdout_predictions.csv.gz` in cui possiamo confrontare tutti i metodi. Per ciascun metodo calcoliamo la previsione meno la misura osservata, cioè il residuo. Così un residuo negativo indica una sottostima, uno positivo una sovrastima.

${evidence_test_record}

Per quel caso, Ridge locale sbaglia di 22,50 microgrammi per metro cubo e Ridge con la rete di 19,65. La differenza tra i due errori assoluti è circa meno 2,85. Ripetiamo il calcolo per tutti i casi e facciamo la media di queste differenze: otteniamo il Δ MAE. È lo stesso risultato che si ottiene calcolando prima i due MAE e poi sottraendoli, perché usano gli stessi casi.

Nel progetto il calcolo avviene su decine di migliaia di coppie. Per studiare Dingling selezioniamo solo le coppie della stazione. Per studiare dicembre selezioniamo quelle il cui target ricade a dicembre. Per ricostruire il risultato complessivo da gruppi disgiunti, dobbiamo pesare la media di ogni gruppo con il numero di casi che contiene. Per questo un grande guadagno medio sui pochi casi estremi può spostare meno il risultato complessivo di un guadagno modesto su decine di migliaia di ore.

Nel programma, `score_model` applica ai residui allineati le maschere, cioè i filtri che selezionano i casi osservati e quelli comuni. La diagnostica raggruppa poi le stesse previsioni già salvate. Quando mostriamo un grafico per stazione o per fascia, leggiamo gli stessi errori da un'altra angolazione: modelli e previsioni sono quelli del risultato complessivo.

Il riepilogo `outputs/analysis/holdout_diagnostics.json` conserva quelle aggregazioni. Nei prossimi grafici le usiamo per vedere dove il vantaggio medio si riduce o cambia segno.

## 12. Leggere le previsioni e gli errori

### 12.1 Dove stanno sovrastime e sottostime

![Ridge, osservato e previsto](../outputs/analysis/figures/holdout_ridge_predictions.png)

**Figura 15.** Confronto osservato e previsto per Ridge su tutti i target osservati del test.

Questo grafico rende visibile come si forma l'errore. In orizzontale c'è il PM₂.₅ osservato, in verticale quello previsto. Se i due valori coincidono, il caso cade sulla diagonale. Sopra la diagonale il modello sovrastima e sotto la diagonale sottostima. Il colore indica quante previsioni si concentrano nella stessa cella. Nei pannelli confrontiamo locale e rete con gli stessi assi e gli stessi target.

In Ridge la cella più popolata si trova poco sopra la diagonale. Raccoglie misure osservate di circa 3–20 microgrammi per metro cubo e previsioni di circa 20–37. Spostandoci verso destra vediamo anche sottostime di concentrazioni alte. Quindi un singolo numero medio non descrive in quale direzione il modello sbagli a diversi livelli di PM₂.₅.

![Boosting, osservato e previsto](../outputs/analysis/figures/holdout_boosting_predictions.png)

**Figura 16.** Confronto osservato e previsto per il boosting sui medesimi target del grafico di Ridge.

Nel boosting la cella più affollata è attraversata dalla diagonale, con osservato e previsto entrambi circa tra 3 e 20. È un riscontro visivo sulla zona dove si concentrano molti casi. Le celle più chiare e lontane mostrano che restano scarti importanti. Il grafico usa una scala logaritmica dei conteggi. Per valutare quanto bene prevediamo gli episodi rari bisogna leggerlo insieme ai risultati per fascia, che separano esplicitamente le concentrazioni alte.

### 12.2 Che cosa aggiunge la distribuzione dei residui

![Distribuzione dei residui](../outputs/analysis/figures/holdout_residuals.png)

**Figura 17.** Distribuzioni dei residui del test, previsione meno osservazione.

Qui ogni caso è ridotto a uno scarto con segno. Lo zero separa le sottostime, a sinistra, dalle sovrastime, a destra. Le curve si concentrano attorno a zero e la coda delle sottostime si estende più di quella delle sovrastime. La scala logaritmica aiuta a vedere le code. Per Ridge con le altre stazioni, il residuo medio è circa più 0,27, mentre il MAE è 35,98. Un residuo medio vicino a zero è compatibile con errori rilevanti perché i segni opposti si compensano nella media.

Riportiamo anche R² come riscontro descrittivo. Misura quanto l'errore quadratico del modello è inferiore a quello di una previsione costante, uguale alla media dei target del test. Per il boosting con la rete vale circa 0,66. Non è la percentuale di previsioni corrette, e il confronto operativo del progetto resta quello con la persistenza.

Abbiamo verificato inoltre quante previsioni negative compaiono nel test, con `diagnose-test`.

${evidence_diagnose}

Sono 1.048 per Ridge locale, 988 per Ridge di rete, 26 per boosting locale e 21 per boosting di rete. Il vincolo fisico resta quindi un problema, soprattutto per Ridge. Il test conserva gli output dei modelli così come sono stati prodotti. L'effetto di portare a zero le previsioni negative è misurato solo in validazione (sezione 9.6).

### 12.3 Che cosa dicono i residui

Finora abbiamo letto gli errori come medie. Per capire com'è fatto l'errore abbiamo aggiunto, con `diagnose-residuals`, una diagnostica dei residui. Il residuo è la previsione meno l'osservazione, quindi un residuo negativo è una sottostima. La figura usa i due modelli con le altre stazioni sui 51.063 target osservati.

![Diagnostica dei residui](../outputs/analysis/figures/residual_diagnostics.png)

**Figura 18.** Residui del test. Nei primi due pannelli, residuo contro previsione per Ridge e boosting. Nel terzo, grafico dei quantili contro una normale.

*Indicare prima il ventaglio che si apre a destra nei primi due pannelli, poi le code nel terzo.*

Nei primi due pannelli, uno per Ridge e uno per il boosting, in orizzontale c'è la previsione e in verticale il residuo. Se l'errore avesse la stessa grandezza a ogni livello, vedremmo una banda di larghezza costante attorno allo zero. Invece la nuvola si allarga verso destra: più alta è la previsione, più grande è l'errore. Si chiama eteroschedasticità, cioè una variabilità degli errori che cambia con il livello della previsione. Con il boosting, la deviazione standard dei residui è circa 12 microgrammi nel quinto più basso delle previsioni e circa 98 nel più alto, quasi otto volte. In pratica non esiste un unico errore tipico, e un intervallo di previsione di larghezza fissa sarebbe sbagliato.

Il terzo pannello è un grafico dei quantili, con Ridge e boosting sovrapposti. Ordiniamo i residui e li confrontiamo con quelli che avrebbe una distribuzione normale con la stessa media e la stessa deviazione standard. Se fossero normali, i punti starebbero sulla diagonale. Al centro i punti stanno quasi sulla diagonale; agli estremi se ne allontanano. Gli errori grandi sono quindi molto più frequenti e più grandi di quanto una normale prevederebbe, e la coda sinistra, quella delle sottostime, è più lunga.

| Modello | Residuo medio | Mediana | DS | Asimmetria | Curtosi in eccesso | R² |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${residual_rows}

La tabella lo conferma in numeri. Il residuo medio è vicino a zero, circa 0,27 per Ridge e meno 1,00 per il boosting, ma la mediana è positiva, circa 4,2 e 2,0. Significa che la maggior parte dei casi è lievemente sovrastimata e che pochi casi molto sottostimati riportano la media verso zero. L'asimmetria è negativa, quindi la coda più lunga è quella delle sottostime. La curtosi in eccesso, che per una normale vale zero, qui è circa 11 e 12: le code sono pesanti.

Conseguenza metodologica: non usiamo test di normalità né intervalli che la presuppongono. L'incertezza la valutiamo ricampionando i giorni, come vedremo. Il MAE non richiede alcuna normalità, e per questo resta la metrica principale. Quanto all'R², vale circa 0,65 e 0,66: confronta l'errore quadratico del modello con quello di una previsione costante pari alla media. È una descrizione, non la percentuale di previsioni giuste, e il riferimento operativo del nostro esperimento resta la persistenza.

### 12.4 Gli errori hanno memoria?

L'**autocorrelazione dei residui** misura quanto l'errore a una certa ora somiglia all'errore di alcune ore prima nella stessa stazione; il numero di ore si chiama ritardo. Non è l'autocorrelazione del PM₂.₅ vista nell'esplorazione, che riguarda le concentrazioni: qui guardiamo gli errori che restano dopo la previsione. Per ogni stazione calcoliamo la correlazione di Pearson sulle ore in cui ci sono entrambi i residui, poi facciamo la media delle dodici stazioni.

${evidence_residual_acf}

A un'ora di ritardo la correlazione è alta, ${acf_ridge_1} per Ridge e ${acf_boosting_1} per il boosting. Era atteso: prevediamo a 6 ore, quindi quando facciamo una previsione non conosciamo ancora gli errori delle cinque precedenti, e un evento imprevisto colpisce più previsioni consecutive. Anche un buon modello mostrerebbe questa somiglianza fino a 5 ore.

Da 6 ore di ritardo in poi l'errore precedente è già noto quando prevediamo, e una correlazione forte indicherebbe informazione non sfruttata. A 6 ore troviamo ${acf_ridge_6} e ${acf_boosting_6}, a 24 ore ${acf_ridge_24} e ${acf_boosting_24}. Sono valori piccoli: in media non resta una forte dipendenza lineare. Tra le stazioni i valori cambiano, a 6 ore da ${acf_ridge_6_min} a ${acf_ridge_6_max} per Ridge e da ${acf_boosting_6_min} a ${acf_boosting_6_max} per il boosting. Non abbiamo valutato se siano distinguibili da zero, e la correlazione non coglie i legami non lineari. È un controllo fatto sul test già visto: non cambia modelli né scelte.

## 13. Dove cambia il guadagno

### 13.1 Da una stazione all'altra

${evidence_station_change}

![Δ MAE per stazione](../outputs/analysis/figures/holdout_by_station.png)

**Figura 19.** Differenza di MAE fra rete e locale per ciascuna stazione del test.

Per trovare un'eccezione alla media complessiva, guardiamo Dingling. Nel grafico il cerchio blu di Ridge cade a destra dello zero. La differenza lì è circa più 0,37 microgrammi per metro cubo. In quella stazione, quindi, la configurazione di rete peggiora leggermente il MAE di Ridge. I rombi del boosting, invece, restano a sinistra dello zero in tutti i siti osservati nel test. L'ampiezza cambia fra stazioni.

Il numero di casi accanto a ogni sito serve per capire il peso di quel risultato. Nel MAE complessivo ogni previsione ha lo stesso peso. Una stazione con più target osservati contribuisce quindi di più alla media. La lettura per sito risponde alla domanda «dove si osserva il vantaggio?» e affianca il risultato aggregato, che risponde a «in media, quanto cambia l'errore sui casi disponibili?».

**Il caso Dingling.** È l'unica stazione in cui Ridge peggiora con le altre stazioni (Δ MAE ${dingling_ridge_change} µg/m³), mentre il boosting migliora (${dingling_boosting_change}). Nello sviluppo ha la mediana del PM₂.₅ più bassa, ${dingling_median} µg/m³, e la correlazione media più bassa con le altre stazioni, ${dingling_correlation} (colonna «Mean r» del blocco delle stazioni nella sezione 4).

Nel test, aggiungendo le altre stazioni, il residuo medio di Ridge a Dingling passa da ${dingling_ridge_bias_local} a ${dingling_ridge_bias_network} µg/m³: il residuo è previsione meno osservazione, quindi la sovrastima media cresce.

Una possibile spiegazione è che le misure delle altre stazioni, in media più alte, spingano verso l'alto le previsioni di un sito più pulito. Per Ridge la sovrastima media cresce soprattutto nelle tre stazioni con la mediana più bassa: Dingling, Huairou e Changping. Huairou e Changping però migliorano comunque il MAE, pur avendo correlazioni simili (${huairou_correlation} e ${changping_correlation}). Queste caratteristiche quindi non bastano a spiegare il peggioramento: è un'ipotesi, non una causa dimostrata.

### 13.2 Da un periodo all'altro

![Δ MAE nei periodi](../outputs/analysis/figures/period_variability.png)

**Figura 20.** Variazione del MAE nei blocchi di validazione e nei mesi del test.

L'ordinata è comune ai due pannelli. A sinistra ci sono i quattro blocchi di validazione e i modelli sono ristimati prima di ciascun blocco. A destra ci sono i mesi del test e i modelli rimangono fissi. In entrambi i pannelli la fascia azzurra sotto lo zero indica una riduzione del MAE. Entrambi i modelli ricadono in questa fascia in tutti i mesi di test. Le variazioni fra punti mostrano che la quantità di guadagno cambia.

![Δ MAE per mese](../outputs/analysis/figures/holdout_by_month.png)

**Figura 21.** Variazione del MAE per mese del target nel test.

Il grafico per mese rende più facile confrontare Ridge e boosting nello stesso periodo. A dicembre 2016 il rombo del boosting è più a sinistra del cerchio di Ridge. A febbraio 2017 succede l'opposto. Il modello che guadagna maggiormente dagli ingressi di rete cambia dunque da un mese all'altro. La numerosità riportata accanto ai mesi permette anche di capire quanto ciascun gruppo incide sul risultato complessivo. Questa analisi è descrittiva e fa riferimento ai mesi disponibili.

### 13.3 Durante gli episodi con concentrazioni elevate

${evidence_band_change}

![Δ MAE per fascia](../outputs/analysis/figures/holdout_by_band.png)

**Figura 22.** Variazione del MAE nelle fasce definite dal PM₂.₅ osservato.

Questa è la tabella di `diagnose-test` per fascia, da cui prendiamo i numeri.

| Fascia | Casi | Modello | MAE locale | MAE rete | Δ MAE | RMSE locale | RMSE rete |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${evidence_band_rows}

Per definire le fasce usiamo il 90° e il 99° percentile dell'addestramento finale: sono i valori sotto cui cade il 90 e il 99 per cento delle misure di addestramento, cioè 179 e 354 microgrammi per metro cubo. Usiamo poi il valore osservato per assegnare ogni caso del test alla sua fascia. Ci sono 42.674 casi sotto 179, 6.995 fra 179 incluso e 354 escluso e 1.394 da 354 in su. La fascia alta rappresenta circa il 2,73% dei target del test. È definita da un percentile dell'addestramento, quindi la sua frequenza nel test può essere diversa dall'uno per cento.

Nel grafico la fascia da P99 in su mostra il Δ MAE più negativo per entrambi i modelli. Quanto errore rimane dopo quel calo? Nel riepilogo di `diagnose-test` vediamo che in quella fascia il MAE di Ridge passa da 152,75 a 148,63 con la rete, e quello del boosting da 160,24 a 154,27. La rete aiuta, e gli scarti medi restano molto alti.

Il boosting ha il MAE più basso sul test complessivo, mentre nella fascia alta il valore più basso è quello di Ridge con la rete. Per capire quale procedura funziona meglio dobbiamo quindi dire quale gruppo ci interessa. La fascia si assegna con il valore osservato sei ore dopo, cioè con il target. Per valutare un allarme, invece, dovremmo decidere con quali previsioni emetterlo e contare episodi rilevati, episodi mancati e falsi allarmi.

Il Δ MAE in microgrammi non basta per confrontare fasce con errori molto diversi: quattro microgrammi contano di più su un errore di 30 che su uno di 150. Il **miglioramento percentuale** è il Δ MAE diviso per il MAE locale della stessa fascia. Il **residuo medio** è la media di previsione meno osservazione: positivo indica sovrastima, negativo sottostima.

Per Ridge il guadagno più grande in microgrammi è nella fascia da P99 in su, ma in percentuale è il più piccolo: ${gain_share_ridge_high}, contro ${gain_share_ridge_low} sotto P90 e ${gain_share_ridge_mid} tra P90 e P99. Per il boosting la fascia da P99 in su resta la migliore anche in percentuale: ${gain_share_boosting_high}, contro ${gain_share_boosting_low} e ${gain_share_boosting_mid}. Sono tutti miglioramenti piccoli.

Il residuo medio cambia segno. Con le altre stazioni, sotto P90 i modelli sovrastimano in media (${band_bias_ridge_low} Ridge, ${band_bias_boosting_low} boosting), tra P90 e P99 sottostimano (${band_bias_ridge_mid} e ${band_bias_boosting_mid}) e da P99 in su sottostimano molto di più (${band_bias_ridge_high} e ${band_bias_boosting_high}). Le altre stazioni riducono di poco lo scarto medio, senza cambiare questo andamento. Va letto con cautela: le fasce dipendono dal valore osservato, e un modello che non riproduce tutte le oscillazioni tende per questo solo motivo a stare sopra i valori bassi e sotto quelli alti. All'emissione il valore osservato non si conosce, quindi questo segno non si può usare per correggere le previsioni.

### 13.4 Perché i picchi vengono sottostimati e che cosa implica

Torniamo alla fascia da 354 in su. Qui il residuo medio, cioè previsione meno osservato, è circa meno 145,5 per Ridge e meno 151,8 per il boosting: quasi uguale al MAE della fascia. Quindi quasi tutto l'errore è una sottostima sistematica. Il boosting, migliore in media, è peggiore di Ridge proprio qui. Le cause plausibili sono due, e le dichiariamo come ipotesi non verificate. La prima è la rarità di questi casi nell'addestramento. Un albero prevede la media dei casi che cadono in una foglia e non può superare i valori che ha visto. La seconda è che fra gli ingressi non c'è nessuna informazione sull'evoluzione futura del meteo, che nei picchi conta molto: un fronte di vento o la pioggia cambiano l'accumulo.

La conseguenza va detta senza giri di parole: con questi errori i modelli non sono adatti, da soli, a un sistema di allerta. E la fascia si assegna con la misura futura, che all'emissione non conosciamo. Per giudicare un allarme servirebbero una soglia, il conteggio degli episodi mancati e quello dei falsi allarmi.

Un'informazione più positiva viene dal conteggio per stazione. Aggiungere le altre stazioni riduce il MAE in 12 siti su 12 con il boosting e in 11 su 12 con Ridge. L'eccezione è Dingling, dove Ridge peggiora di 0,37.

### 13.5 Perché l'errore nel test è più alto che in validazione

Una domanda che possono farci subito: perché i numeri del test, intorno a 34, sono peggiori di quelli della validazione, intorno a 24? Una risposta superficiale è «sovradattamento». I dati dicono altro: peggiora anche la persistenza, che non stima nessun parametro, da 26,60 a 38,29. Quindi è cambiato il periodo, non il modello.

| Periodo del target | Casi | Mediana | P90 | Casi ≥ 179 µg/m³ | MAE persistenza |
| :--- | ---: | ---: | ---: | ---: | ---: |
${period_shift_rows}

La validazione copre da gennaio ad agosto 2016, il test da settembre 2016 a febbraio 2017. Nel test la mediana è 58 contro 44, il P90 è 223 contro 133, e i casi sopra 179 sono il 16,4 per cento contro il 5,2. Poiché gli errori assoluti crescono con la concentrazione, come mostrano i residui, un periodo più inquinato è un periodo più difficile. Inoltre nei blocchi di validazione non compaiono autunno e inverno 2016. Questo ci obbliga a non leggere i punteggi di validazione come una stima dell'errore in autunno e inverno. Questa lettura è a posteriori: non separa l'effetto della stagione da quello del particolare anno.

### 13.6 Quanto è stabile il guadagno: gli intervalli

Per capire quanto il guadagno dipenda dai giorni osservati, abbiamo ricampionato blocchi di giorni consecutivi, tenendo insieme le coppie di errori dello stesso caso e lasciando i modelli fissi. Ripetiamo l'estrazione 10.000 volte. La durata del blocco è una scelta: blocchi corti trattano i giorni come più indipendenti di quanto siano. Per questo proviamo tre durate: 3, 7 e 14 giorni.

${interval_rows}

Con blocchi di sette giorni, l'intervallo al 95 per cento del Δ MAE va da meno 1,83 a meno 1,12 per Ridge, e da meno 1,56 a meno 0,56 per il boosting. Cioè, nel 95 per cento delle repliche il guadagno cade in quella gamma. Con 3 e con 14 giorni cambiano di poco. In tutti i casi gli intervalli stanno sotto lo zero: nel periodo del test il segno del guadagno non dipende da pochi giorni. Ma questi intervalli non includono l'incertezza dovuta alla stima dei modelli, che sono fissi, né quella verso altri anni o altre stazioni. Dicono che il guadagno è stabile nei giorni osservati, non che sarà uguale il prossimo inverno.

## 14. Limiti, riproducibilità e chiusura

### 14.1 Quanto conta il risultato in pratica

Conviene distinguere tre piani. **La metrica:** nel test il MAE scende di circa 1–1,5 µg/m³ su errori di oltre 30. **L'evidenza statistica:** gli intervalli ottenuti ricampionando i giorni stanno sotto lo zero, quindi nel periodo osservato il segno del guadagno è stabile; questo non dice che il guadagno sia grande. **L'utilità operativa:** un MAE più basso non garantisce un sistema di allerta affidabile, perché i picchi restano sottostimati e non abbiamo valutato soglie di allarme.

### 14.2 Associazione, capacità predittiva, causalità

Concludiamo distinguendo tre affermazioni che spesso si confondono. La prima è l'associazione: le stazioni hanno concentrazioni fortemente correlate, e questo è un fatto osservato nei dati. La seconda è la capacità predittiva: conoscere le altre stazioni all'ora di emissione riduce l'errore di previsione, in validazione e nel test, e questo è ciò che il nostro esperimento misura. La terza è la causalità, e quella non l'abbiamo dimostrata. Non possiamo dire che le concentrazioni di una stazione causino quelle di un'altra, né che si tratti di trasporto di inquinanti, perché meteo e fonti comuni possono produrre lo stesso segnale. E non possiamo dire che cosa succederebbe intervenendo sulle emissioni. Inoltre il guadagno è piccolo rispetto all'errore che resta: gli intervalli sostengono il suo segno, non la sua utilità operativa.

### 14.3 I limiti: entro quali condizioni vale il risultato

Le conclusioni riguardano il periodo osservato, le dodici stazioni della rete, l'orizzonte di sei ore, i due modelli e il modo in cui abbiamo riassunto le altre stazioni. Per valutare un sito nuovo servirebbe tenere fuori una stazione dall'addestramento e ricostruire il confronto per quel sito. Per studiare, per esempio, un orizzonte di dodici ore, dovremmo ricostruire i target, i confini temporali e le procedure di valutazione.

Inoltre l'errore si calcola solo sulle ore in cui il target è osservato. Abbiamo mostrato che le assenze possono concentrarsi in gruppi e sequenze. Se l'assenza del target fosse più frequente in certe condizioni, l'errore osservato potrebbe rappresentare meno bene quelle condizioni. Il controllo della sezione 2.2 non mostra che i target mancanti cadano nelle ore più inquinate, ma non copre tutti i casi. Questa è una ragione per riportare quanti casi sono esclusi insieme agli errori, soprattutto quando si confrontano sottogruppi.

Il protocollo assume che le misure dell'ora di emissione siano disponibili in tempo reale. In un sistema vero bisognerebbe misurare il ritardo con cui arrivano i dati e ripetere la valutazione usando solo ciò che è arrivato in tempo. Un'altra distinzione riguarda la causalità. Stazioni che si muovono insieme possono condividere meteo o altri fenomeni. L'esperimento valuta se i loro dati aiutano a prevedere, all'interno di un confronto controllato di ingressi. Per attribuire un effetto fisico a una stazione o spiegare il trasporto degli inquinanti occorrerebbe un disegno diverso.

Riassumiamo anche i limiti, perché li abbiamo incontrati lungo tutto il percorso. C'è un solo periodo di test, di un autunno e un inverno. La validazione non contiene autunno e inverno 2016. Nel test manca la misura futura nel 2,04 per cento dei candidati: se mancasse più spesso nei picchi, gli errori sarebbero distorti. Dalle altre stazioni non emerge questo segnale, per i casi in cui possiamo guardarlo. Non conosciamo le cause delle assenze e non possiamo assumere che siano casuali. Nei picchi l'errore resta molto grande ed è quasi tutto sottostima. Le stazioni sono le stesse in addestramento e in test, quindi non valutiamo una stazione nuova. Assumiamo che le misure all'ora di emissione siano disponibili senza ritardi. I picchi li abbiamo tenuti perché sostenuti dalle misure vicine, ma alcune misure molto alte restano senza sostegno e non sono verificate con una fonte indipendente. I ritardi sono stati scelti prima dell'analisi: l'autocorrelazione non mostra un picco a 24 ore, e non abbiamo confrontato altre combinazioni. La ricerca degli iperparametri è limitata, non c'è meteo previsto fra gli ingressi, i modelli non sono aggiornati nei sei mesi di test e gli altri inquinanti non sono stati usati. E i dati sono di Pechino fra il 2013 e il 2017.

### 14.4 Come si può ricostruire quello che abbiamo appena mostrato

Il progetto è scritto in Python. Abbiamo separato il caricamento dei dati, i controlli, la costruzione dei target, quella degli ingressi, la validazione e il test. Le date, i ritardi e gli iperparametri sono nel file di configurazione. Il file di lock registra l'ambiente gestito da uv. L'impronta digitale dell'archivio, cioè il suo hash, permette di verificare che i dati letti dagli script siano quelli originali.

Nel codice dei target possiamo seguire l'associazione esatta fra stazione, emissione e misura futura. Nelle maschere di validazione si vede il controllo che esclude i target futuri al momento dell'addestramento. Nel test, la funzione di valutazione usa le stesse maschere per le due versioni di ciascun modello. Gli output salvati conservano i risultati e le previsioni da cui derivano le tabelle e i grafici. Se il professore ci chiede da dove viene il meno 1,51, possiamo partire dalle coppie di errori assoluti e ricalcolarne la differenza media.

Rispetto alla prima stesura, la sequenza comprende altri due comandi. `tune-models` esegue la ricerca degli iperparametri sulla validazione e salva `outputs/analysis/hyperparameter_search.json`. `diagnose-residuals` calcola la diagnostica dei residui del test, compresa l'autocorrelazione, e salva `outputs/analysis/residual_diagnostics.json`. Gli addestramenti usano gli stessi semi, e la relazione compatta legge entrambi i file per le figure sette e nove. Anche `analyze-data` produce ora autocorrelazione, matrice di correlazione tra le feature, cardinalità e controlli sui valori estremi, tutti nello stesso file `development_diagnostics.json`.

Se dobbiamo mostrare una sequenza di esecuzione, partiamo dal controllo dello ZIP e dal riepilogo di qualità. Mostriamo poi come i target e gli ingressi vengono costruiti sotto le regole temporali. Il passo successivo è la validazione di persistenza, Ridge e boosting. Il test produce il riepilogo generale e la diagnostica conserva i dati con cui realizziamo i grafici. L'ultimo comando legge quegli output per impaginare la relazione. Questa separazione consente di ripetere l'analisi quando cambia una scelta sperimentale e di rivedere il testo senza dover addestrare di nuovo i modelli.

### 14.5 Qual è il passo successivo più vicino alla domanda

Se dovessimo proseguire questo lavoro, partirei dalla disponibilità all'emissione. Abbiamo visto che in validazione la mediana delle altre stazioni aggiunge gran parte del vantaggio. Prima di proporla in un'applicazione dovremmo verificare quante misure di rete sono davvero disponibili nell'ora in cui si vuole prevedere. Possiamo registrare, per ogni centralina, il tempo fra la misura e il momento in cui diventa utilizzabile. Poi ricostruiamo gli stessi ingressi rispettando quegli orari e confrontiamo di nuovo rete e locale sugli stessi esempi.

Possiamo anche formulare una seconda domanda, più vicina all'uso in caso di picco. Se l'obiettivo è preparare un avviso, serve concordare prima che cosa conta come episodio e qual è il costo di un episodio mancato rispetto a un falso allarme. Si possono quindi confrontare la regola di persistenza e i modelli usando la stessa soglia sugli stessi casi futuri. L'analisi per fasce ci ha indicato dove concentrarci e il disegno successivo permetterebbe di valutare direttamente la qualità delle decisioni.

In entrambi gli sviluppi conserveremmo il principio su cui si regge il nostro esperimento. Prima definiamo il compito e le informazioni ammissibili. Poi applichiamo a tutti i metodi gli stessi istanti e la stessa metrica. Il risultato del progetto è interpretabile proprio perché sappiamo quale cambiamento degli ingressi stavamo misurando.

### 14.6 Conclusione da pronunciare

Per concludere, siamo partiti da una domanda precisa. A sei ore, la conoscenza delle altre stazioni ci aiuta a prevedere il PM₂.₅ della stazione che stiamo osservando? Sul periodo di test la risposta è favorevole per entrambi i modelli. A parità di casi, il MAE scende di 1,51 microgrammi per metro cubo in Ridge e di 1,04 nel boosting. La mediana delle altre stazioni spiega gran parte del vantaggio osservato in validazione. Nel test vediamo anche che il beneficio cambia tra stazioni, mesi e livelli di concentrazione.

Il risultato applicativo va letto insieme agli errori rimasti. In particolare, durante gli episodi più intensi il guadagno relativo al confronto con il modello locale convive con scarti assoluti ancora grandi. Il nostro studio documenta quindi il valore predittivo di queste misure nella rete di Pechino e indica che credibilità operativa e qualità durante i picchi richiedono verifiche dedicate. Grazie.

# Domande del professore e risposte da provare

Questa parte serve a prepararsi alle interruzioni durante la discussione. Per ogni risposta conviene partire dal principio e chiudere con un esempio o un numero del progetto. Anche chi espone i risultati dovrebbe poter spiegare il preprocessing e chi introduce i dati dovrebbe saper interpretare il test.

## Domanda, dati e costruzione del problema

### Perché è un problema di regressione? Come diventerebbe una classificazione?

Prevediamo direttamente la concentrazione di PM₂.₅ in microgrammi per metro cubo. L'uscita è continua. Se volessimo prevedere l'evento «concentrazione sopra una soglia», potremmo definire un'etichetta binaria e valutare quanto bene distinguiamo le ore sopra soglia. Un'altra possibilità sarebbe applicare una soglia alla previsione di regressione e misurare gli allarmi ottenuti. In entrambi i casi cambierebbero l'obiettivo della valutazione e le metriche da presentare.

### Perché le altre stazioni dovrebbero servire se sono già correlate con quella locale?

Una correlazione alta significa che le misure tendono a muoversi insieme. Può lasciare ancora uno scarto informativo quando conosciamo gli ingressi locali. Per esempio, un innalzamento diffuso nella rete può accompagnare una situazione diversa da un innalzamento isolato. Se il modello locale cattura già tutto il segnale utile, il MAE con la rete può restare uguale o aumentare. Abbiamo quindi stimato il contributo sullo stesso compito futuro e sugli stessi esempi. Dingling con Ridge mostra che un peggioramento locale è possibile anche con un risultato complessivo favorevole.

### Perché conservare l'archivio e fare un controllo sulle chiavi?

L'archivio è il punto di partenza riproducibile: lo conserviamo e ne verifichiamo la corrispondenza byte per byte con l'impronta digitale. Il controllo sulle chiavi verifica invece che ogni stazione abbia esattamente una riga per ogni ora. Il totale delle righe non basta: se una stazione avesse una riga duplicata e un'ora mancante, il totale resterebbe uguale. Per questo confrontiamo le coppie attese con quelle presenti. L'ispezione dei campi mancanti viene dopo, perché riguarda i valori dentro le righe.

### Che cos'è la tabella di analisi, o ABT, e come è fatta la vostra?

È la tabella su cui lavorano i modelli: una riga per esempio, con le colonne di identificazione, il target e le feature. Nella nostra, una riga è una stazione e un'ora di emissione. Le colonne sono stazione, ora di emissione e ora del target, poi il PM₂.₅ a sei ore dopo come target e 14 feature locali o 17 con le altre stazioni. Nello sviluppo ha 368.568 righe, 360.894 con il target disponibile. È un file derivato dai CSV, che restano invariati.

### Perché non assumete che i valori mancanti siano casuali?

Perché i dati non lo sostengono. La quota di PM₂.₅ mancante cambia molto fra stazioni e mesi e il 53 per cento delle ore senza misura sta in sequenze di almeno sei ore. Le cause non le conosciamo, e non sappiamo se l'assenza dipenda dal valore stesso. Per questo non stimiamo il target mancante e misuriamo l'errore solo dove il valore c'è. Lo dichiariamo come limite.

### Che cosa dice l'autocorrelazione sui ritardi che avete scelto?

La media delle stazioni è 0,97 a un'ora, 0,76 a sei ore, 0,40 a ventiquattro e 0,14 a quarantotto. Sostiene i ritardi 1 e 6. A 24 ore la curva continua a scendere senza picco, quindi non vediamo un ciclo giornaliero marcato e il ritardo 24 resta un'ipotesi. I ritardi erano fissati prima e non abbiamo confrontato altre combinazioni in validazione.

### Come avete trattato i valori anomali? Non erano errori?

Prima li abbiamo controllati. Non ci sono valori impossibili, e il 92 per cento delle misure sopra il limite interquartile ha nell'ora precedente o nelle altre stazioni un valore almeno pari al limite. Per le misure di almeno 500 microgrammi per metro cubo succede in 665 casi su 672. Le conserviamo perché sono episodi reali e perché il compito li comprende. Le sette misure senza sostegno non le abbiamo verificate con una fonte indipendente, e non abbiamo misurato il loro effetto.

### La correlazione fra gli ingressi è un problema per i modelli?

Per Ridge è il motivo della penalità: con ingressi molto correlati i coefficienti sono instabili, e Ridge li frena. Nei nostri dati 12 coppie su 120 hanno correlazione di almeno 0,7, per esempio ritardo 0 e ritardo 1 a 0,97. Però l'errore di Ridge cambia pochissimo con α, quindi per la previsione non sembra un problema serio. I coefficienti non li abbiamo esaminati. Per il boosting non destabilizza la previsione, ma divide il merito fra ingressi simili.

### Avete imputato i target mancanti o eliminato interi giorni?

Gli ingressi e il target hanno ruoli diversi. Quando un ingresso manca, Ridge può usare la mediana appresa sull'addestramento e il boosting può gestire quel caso nativamente. La presenza di un target davvero misurato è invece necessaria per addestrare o misurare l'errore. Se manca la risposta, contiamo ed escludiamo quel singolo esempio dai calcoli che richiedono la risposta. Nel test questo riguarda 1.065 esempi. La chiave stazione e ora rimane documentata e possono essere valutati altri esempi dello stesso giorno.

### Come avete scelto i ritardi e perché non avete usato gli altri inquinanti?

Abbiamo scelto una storia locale compatta, con misura corrente, passato recente e misura alla stessa ora del giorno precedente. In questo modo è più semplice interpretare l'aggiunta delle tre colonne di rete. I ritardi li avevamo fissati prima. L'autocorrelazione li sostiene per 1 e 6 ore, ma a 24 ore non mostra un picco, quindi il ritardo 24 resta un'ipotesi non verificata. Il dataset include altri inquinanti. Potremmo aggiungerli a entrambe le configurazioni e ripetere il confronto cronologico per vedere se il contributo marginale della rete cambia. I risultati che presentiamo si riferiscono agli ingressi effettivamente provati.

### Che differenza c'è fra mediana, IQR e conteggio?

Se ho molte misure delle altre stazioni, la mediana mi dà un valore centrale che risente meno di una singola misura estrema rispetto alla media. La differenza fra terzo e primo quartile descrive la dispersione della metà centrale. Il conteggio dice quante misure erano disponibili. Anche quando due ore hanno la stessa mediana, possono differire perché i valori sono molto dispersi oppure perché contribuiscono poche stazioni. Nel confronto incrementale la mediana produce la parte più grande del guadagno osservato.

## Validazione, modelli e metriche

### Perché usare un confine prima dell'emissione?

Per addestrare il modello usiamo solo risposte già note alla data della previsione. Il 31 agosto alle 23 è un'ora del calendario di sviluppo, ma per la previsione delle 18 quella misura è ancora futura. Usarla come risposta di addestramento significherebbe inserire un'informazione che alle 18 non c'era. Per questo nel test l'ultimo target ammesso è quello delle 17. Lo stesso criterio vale per ogni blocco di validazione.

### Le misure del test possono entrare nei ritardi?

Sì, purché siano disponibili quando emettiamo la relativa previsione. Una previsione fatta il 10 ottobre può usare un PM₂.₅ misurato il 9 ottobre come ritardo di 24 ore. In quel momento il valore è nel passato. Il modello non viene riaddestrato su ottobre e la previsione del 10 ottobre può dipendere dagli ingressi osservati fino a quel momento. Il vincolo temporale riguarda ciò che avremmo effettivamente saputo al momento della previsione.

### Perché calcolare mediana e standardizzazione dentro l'addestramento?

Mediana, media e deviazione standard sono quantità stimate dai dati. Se le calcolassimo prima di separare i periodi, la trasformazione dipenderebbe da osservazioni future. Le stimiamo quindi sull'addestramento di ciascun blocco e applichiamo la trasformazione già stimata alla validazione. La standardizzazione serve anche per un altro motivo: senza di essa la penalità di Ridge dipenderebbe dalle unità di misura. Una variabile espressa in unità più grandi avrebbe un coefficiente numericamente più piccolo, quindi sarebbe penalizzata meno.

### Che cosa succede ad α quando cresce? Perché avete usato il valore 1?

Nell'obiettivo di Ridge, α moltiplica la penalità quadratica. Aumentare α rende generalmente meno conveniente stimare coefficienti grandi. Se la penalità è molto forte, il modello può rinunciare anche a variazioni utili spiegate dagli ingressi. α pari a uno è il riferimento dichiarato prima del confronto e usato in entrambe le versioni. Abbiamo poi provato sette valori, da 0,01 a 10.000, sui blocchi di validazione. Il MAE è piatto fino ad α uguale a 100, con differenze sotto il millesimo di microgrammo, e peggiora di circa 0,20 solo a 10.000. Quindi con questi ingressi il valore di α non è critico e il risultato non dipende da quella scelta.

### Che differenza c'è fra aumentare il numero di alberi e aumentare le foglie?

Un albero con più foglie può descrivere più regioni degli ingressi a ogni correzione. Con più iterazioni si possono aggiungere più correzioni in sequenza. Il tasso di apprendimento stabilisce quanto pesa ogni nuova correzione. Questi parametri cambiano la capacità della procedura di adattarsi ai dati. Nel progetto abbiamo fatto variare congiuntamente tasso di apprendimento, foglie e iterazioni, con 63 combinazioni sui blocchi di validazione. Il tasso e le iterazioni si compensano: con un tasso più basso servono più alberi. Il minimo di validazione a tasso 0,1 e 31 foglie sta a 100 iterazioni, e oltre quel punto l'errore di addestramento continua a scendere mentre quello di validazione risale.

### Perché il boosting può essere addestrato con perdita quadratica e valutato con il MAE?

La perdita di addestramento definisce il problema che il modello ottimizza quando impara. La metrica di valutazione definisce come misuriamo l'errore sui dati successivi. La perdita quadratica è quella usata dai due modelli nel fit. Il MAE mette in primo piano la distanza media in unità di concentrazione, utile per rispondere alla domanda che ci siamo posti. L'RMSE mostra in parallelo l'effetto degli scarti quadrati. Valutare con entrambe ci permette di vedere, come in validazione per il boosting, quando i due indicatori si muovono in direzioni diverse.

### Perché solo Ridge e boosting? Non potevate usare anche foresta casuale, k vicini o reti neurali?

Potevamo, e lo diciamo apertamente. La nostra domanda riguarda l'effetto degli ingressi a parità di modello, quindi abbiamo scelto due famiglie con ipotesi diverse: Ridge, lineare e leggibile, adatto a ingressi correlati, e il boosting, che rappresenta soglie e interazioni e gestisce i valori mancanti. Se il vantaggio compare in entrambe, non dipende da una sola famiglia. La foresta casuale è fatta di alberi come il boosting e darebbe una conferma più che un'ipotesi nuova. I k vicini dipendono dalla scala e sono costosi con centinaia di migliaia di righe. La SVR con kernel ha un costo che cresce con le righe. Le reti neurali su dati tabellari richiedono più messa a punto e sono meno leggibili. Non abbiamo però confrontato empiricamente questi modelli: è un limite, e una foresta casuale sarebbe un controllo di robustezza semplice da aggiungere.

### A che cosa serve la persistenza?

La persistenza è il riferimento più semplice: usa la misura all'ora di emissione come previsione. Ci dice quanto errore si ottiene senza alcun modello. Non l'abbiamo confrontata con un **riferimento stagionale** perché quest'ultimo usa un'informazione più lontana dal target, ventiquattro ore prima invece di sei. Funziona solo quando la misura all'emissione c'è, e per questo la confrontiamo con i modelli sui casi in cui tutti hanno una previsione. Per dire che il boosting di rete ha un MAE di 33,49 contro 38,29 della persistenza usiamo i 50.435 casi comuni. Per dire che il boosting trae vantaggio dalle colonne di rete confrontiamo le sue due versioni sugli stessi target osservati.

## Interpretazione del test e possibili estensioni

### Il miglior modello è sempre il boosting con le altre stazioni?

Nel test complessivo il boosting con la rete ha il MAE più basso: 33,60 sui 51.063 casi. Se guardiamo solo le concentrazioni da 354 in su, il MAE di Ridge con le altre stazioni è 148,63, contro 154,27 del boosting di rete. Quale modello preferire dipende quindi dalla domanda: il dato complessivo risponde al test intero, la diagnostica per fascia risponde agli episodi intensi.

### Come leggiamo un miglioramento di un microgrammo per metro cubo?

È una riduzione dell'errore assoluto medio sulle coppie di previsioni dello stesso target. Per il boosting il valore è circa 1,04, pari al 3,01% del MAE locale. Il guadagno medio va valutato accanto al livello dell'errore residuo e alla sua distribuzione. Per un impiego pratico servirebbe specificare quale beneficio ci aspettiamo a fronte dei costi di acquisizione delle misure di rete e quale errore sarebbe accettabile, soprattutto vicino a una soglia di intervento.

### Quanto è stabile il risultato?

Abbiamo visto riduzioni del MAE in tutti i blocchi di validazione e in tutti i mesi di test, con differenze di intensità. Per approfondire la variabilità, il progetto ricampiona blocchi di giorni consecutivi mantenendo insieme, per ogni caso, i due errori appaiati.

${evidence_uncertainty}

Il controllo riguarda il ricampionamento del test osservato. Gli intervalli con blocchi da 3, 7 e 14 giorni stanno tutti sotto lo zero, e quindi il segno del guadagno non dipende da pochi giorni. Non includono l'incertezza dovuta alla stima dei modelli né quella verso altri periodi.

### Perché non cambiare il modello quando vedete che alcune previsioni sono negative?

Le previsioni negative sono impossibili, quindi le abbiamo misurate. Se il target non è negativo, portare a zero una previsione negativa non aumenta mai l'errore assoluto né quello quadratico. Abbiamo misurato l'effetto nella validazione. Un sistema reale può adottare la stessa regola come parte della procedura. I risultati presentati usano le previsioni originali, e l'effetto della correzione è riportato a parte.

### Che cosa fareste per studiare una nuova stazione o un uso in tempo reale?

Per una stazione nuova separerei quel sito dall'addestramento e manterrei anche l'ordine temporale. Verificherei quali informazioni locali sono disponibili e definirei di nuovo le misure di rete rispetto al sito escluso. Per un uso in tempo reale misurerei il ritardo con cui arrivano le rilevazioni e ricostruirei gli ingressi usando gli orari di disponibilità effettiva. Se l'obiettivo è un avviso, fisserei una soglia e valuterei l'allarme rispetto agli episodi poi osservati. Sono domande diverse dalla stima del MAE a sei ore nelle stazioni già note.

### Una fascia definita dal P99 contiene per forza l'uno per cento del test?

Il P99 è stato stimato sulle concentrazioni future dell'addestramento finale. Abbiamo fissato la soglia al valore 354 e classificato come appartenenti alla fascia alta tutti i target di test pari o superiori a quel valore. Anche a parità di distribuzione, con misure ripetute esattamente sulla soglia la quota può cambiare per via del criterio di inclusione. Nel nostro test abbiamo 1.394 casi su 51.063, circa il 2,73%. Questa è la quota osservata per una soglia fissa definita in addestramento.

### Il vantaggio può dipendere solo dal numero di centraline disponibili?

Il conteggio indica le misure disponibili e può portare informazione sulle condizioni in cui è stato calcolato il riepilogo. Nella verifica incrementale abbiamo isolato la sola mediana e poi aggiunto insieme IQR e conteggio. Vediamo che gran parte del guadagno compare già con la mediana. Se volessimo misurare il contributo del solo conteggio, dovremmo aggiungerlo o rimuoverlo in un confronto dedicato, mantenendo fisse le altre colonne. Il grafico già disponibile mostra il contributo congiunto del secondo passaggio.

### Dove si vede l'uso dell'IA e come difendete la correttezza dei risultati?

La relazione dichiara che l'IA generativa ha supportato sviluppo e verifica del codice, approfondimento metodologico e redazione. Per spiegare ogni risultato possiamo risalire al passaggio che lo produce. Per esempio, per verificare il confine temporale mostriamo la costruzione delle maschere e le prime date registrate. Per il Δ MAE mostriamo le concentrazioni osservate, le previsioni appaiate e la formula che aggrega le differenze degli errori. La discussione del progetto consiste anche nel saper ricostruire questi passaggi e indicare le condizioni sotto cui il risultato ha senso.

## Ricerca degli iperparametri, residui e interpretazione

### Perché non avete ottimizzato gli iperparametri prima del confronto?

Lo abbiamo fatto, ma come controllo e dopo il confronto principale. Volevamo che le due configurazioni usassero impostazioni identiche, per attribuire le differenze agli ingressi e non a quanto era stato ottimizzato ciascun modello. Poi abbiamo cercato su 63 combinazioni, solo sulla validazione. La combinazione migliore migliora di 0,09 microgrammi la nostra scelta iniziale, circa lo 0,4 per cento. È una stima ottimistica, perché è la migliore di molte prove. Abbiamo quindi mantenuto le impostazioni iniziali e non abbiamo ripetuto il test.

### Come avete capito se c'è sovradattamento?

Dalla curva del boosting sulle iterazioni. L'errore di addestramento scende sempre e quello di validazione scende fino a 100 iterazioni, poi risale. Il confronto grezzo fra errore di addestramento e di validazione è ingannevole, perché i periodi hanno difficoltà diverse. La curva, che cambia solo la flessibilità a parità di dati, è più affidabile.

### Perché il test è peggiore della validazione?

Perché è un periodo più difficile, non perché i modelli siano peggiori. Peggiora anche la persistenza, da 26,60 a 38,29, e nel test i casi sopra 179 microgrammi sono il 16,4 per cento contro il 5,2. Inoltre il test contiene mesi autunnali e invernali che la validazione non contiene.

### Che cosa mostrano i residui e perché non fate test di normalità?

Mostrano che l'errore cresce con la previsione, circa otto volte fra il quinto più basso e quello più alto, che le code sono pesanti e che gli errori più grandi sono sottostime. Con code così pesanti la normalità non regge, e comunque non ci serve: il MAE e il ricampionamento per blocchi non la richiedono.

### Perché il boosting è peggiore di Ridge sui picchi?

Non lo abbiamo verificato. Le ipotesi sono la rarità dei picchi nell'addestramento, perché un albero non può prevedere valori più alti di quelli che ha visto, e l'assenza di informazioni sul meteo futuro. Un test diretto richiederebbe, per esempio, un addestramento con perdita quantile o con più peso ai casi elevati.

### I vostri risultati dimostrano che una stazione influenza l'altra?

No. Dimostrano che le misure delle altre stazioni aiutano a prevedere. Può dipendere da meteo e sorgenti comuni. Per parlare di trasporto servirebbe un disegno diverso, in grado di separarlo dai fattori comuni.

### Usereste questi modelli per un allarme?

Da soli no. Nella fascia sopra 354 il MAE è circa 150 e la sottostima media è di circa 145: gran parte degli episodi più gravi sarebbe mancata o ridimensionata. Per valutare un allarme bisognerebbe fissare una soglia e contare episodi rilevati, mancati e falsi allarmi.

### Perché non avete usato gli altri inquinanti?

È una scelta di perimetro per isolare il contributo del PM₂.₅ delle altre stazioni. Non abbiamo verificato se aggiungerli cambierebbe il contributo della rete. Lo diciamo come limite.

# Riferimenti per ripassare e ritrovare i risultati

Per preparare la parte sui dati, nella dispensa del corso ripassare le sezioni 2.4–2.6, da p. 29, sulla tabella di analisi e sui controlli di qualità. Per i grafici sulle associazioni, le sezioni 3.2–3.3, da p. 47, aiutano a spiegare Pearson, scala e scelta del campione.

Per preparare la parte sui modelli, partire dalla sezione 7.1, p. 117, per la regressione lineare, e dalla 10.3, p. 184, per Ridge. Per alberi e boosting, usare le sezioni 5.3–5.5, da p. 83. I passaggi centrali per l'intero gruppo sono la sezione 8.2, p. 133, sulle partizioni e la sezione 8.5, p. 142, sulle metriche di regressione.

Per la parte sul test, leggere le sezioni 11.4–11.5, da p. 212, per collegare i residui al guadagno misurato su casi comuni. La relazione estesa contiene le tabelle complete, i frammenti di codice e le interpretazioni delle 22 figure. I numeri del progetto si possono verificare in `outputs/data_quality.json`, `outputs/development_targets.json`, `outputs/holdout_evaluation.json` e nei riepiloghi sotto `outputs/analysis/`. Il controllo di variabilità si trova in `outputs/holdout_uncertainty.json`. La ricerca degli iperparametri si trova in `outputs/analysis/hyperparameter_search.json` e la diagnostica dei residui in `outputs/analysis/residual_diagnostics.json`. Per le basi teoriche della validazione e dell'ottimizzazione degli iperparametri, ripassare la sezione 11 della dispensa, p. 194 e seguenti, e per la differenza fra perdita e metrica la sezione 13.4, p. 246.

La fonte dei dati è **Chen, S. (2017), Beijing Multi-Site Air Quality, UCI**. Il dataset è identificato dal DOI 10.24432/C5RK5G.
