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

Ogni riga è una stazione a una certa ora e le variabili si dividono in tre tipi:

- Il primo è il PM₂.₅, che compare in due ruoli diversi:
  - Come target da prevedere: è la concentrazione misurata nella stessa stazione sei ore dopo l'emissione.
  - Come variabile di ingresso, cioè la variabile che il modello usa per fare la previsione: entrano le misure di PM₂.₅ già disponibili all'ora di emissione, quella attuale e quelle di alcune ore prima.
- Il secondo tipo sono le misure meteorologiche, riferite alla stazione meteorologica più vicina a ciascun sito: temperatura, pressione, punto di rugiada, precipitazioni, velocità del vento e direzione del vento.
- Il terzo tipo è il calendario, cioè anno, mese, giorno e ora, da cui ricaviamo l'ora del giorno e il mese.

Il dataset contiene anche altre variabili inquinanti, ma non le usiamo. Se le aggiungessimo, non capiremmo più se a migliorare la previsione sono le altre stazioni o le nuove sostanze. Inoltre il PM₁₀ contiene già in parte il PM₂.₅, quindi sarebbe ridondante.

Osserviamo la prima riga printata dal codice.

${evidence_source_row}

La riga si riferisce alla stazione Aotizhongxin, all'ora 0 del primo marzo 2013, ed è la prima del primo file. Il PM₂.₅ vale 4, e nella stessa riga ci sono gli altri inquinanti e le misure meteorologiche: temperatura di meno 0,7, pressione 1023, vento da nord-nordovest con velocità 4,4. Ogni riga è quindi una fotografia di una stazione in un'ora, con tutte le variabili che abbiamo descritto.

I dodici file hanno la stessa struttura e il codice li legge uno dopo l'altro come un unico insieme di righe, senza modificare i file originali. Vediamo prima le dimensioni complessive e il periodo coperto.

${evidence_overview}

Il riepilogo conta **420.768 righe e 18 colonne**, cioè dodici stazioni per le ore di quattro anni.

Il periodo dei dati è noto, dal primo marzo 2013 alle 00:00 al 28 febbraio 2017 alle 23:00. Per questo motivo viene costruito l'elenco di tutte le ore di quel periodo, che sono 35.064, e lo confronta con le ore che trova nel file di ciascuna stazione. Il numero di ore attese è quindi calcolato dal calendario e non letto dai dati.

Le colonne si leggono così: `Rows` è il numero di righe del file, `Expected` le ore che dovrebbero esserci, `Observed` quelle effettivamente presenti. `Dupl.keys` conta le ore che compaiono più di una volta, `Missing` quelle attese che non si trovano e `Outside` quelle presenti ma fuori dal calendario.

${evidence_station_hours}

Le coppie attese e quelle presenti coincidono in tutti i siti, e non ci sono né duplicati né ore assenti né righe fuori calendario. Il calendario è quindi completo: per ogni stazione e per ogni ora esiste una riga. Questo ci serve perché il valore da prevedere si trova proprio nella riga della stessa stazione sei ore dopo. Ma una riga può esserci e avere la concentrazione mancante. Per questo contiamo, colonna per colonna, i valori mancanti, che nei file sono segnati come `NA`.

${evidence_missing_columns}

`NA` conta le celle con scritto "NA", `Blank` quelle lasciate completamente vuote. Contiamo anche le vuote per essere sicuri che nessuna misura mancante passi inosservata. In tutte le colonne `Blank` vale 0: nei file i mancanti sono sempre scritti come NA, quindi il conteggio è completo.

Per il PM₂.₅ il riepilogo registra **8.739 misure mancanti**, circa il 2,08% delle righe.

### 2.1 Dove si concentrano le misure mancanti

Mostriamo prima come sono divisi i dati e quanti valori mancano nello sviluppo.

${evidence_split}

${evidence_dev_missing}

Dopo il conteggio complessivo ci siamo chiesti come fossero distribuiti i valori mancanti del c, che è il nostro target, nel periodo di sviluppo, cioè prima del test, ed abbiamo 7.674 misure mancanti su 368.640 righe. Le altre 1.065 sono nel periodo di test. 

Guardiamo solo allo sviluppo poichè abbiamo diviso i dati in due periodi ed utilizziamo il primo periodo per capire i dati e per prendere le decisioni riguardo il come trattare i dati mancanti, quali ingressi usare, e come configurare i modelli. In questo modo evitiamo il *data leakage*, poichè il test deve dirci quanto bene il modello prevede dati che non ha mai visto. Se lo guardassimo mentre decidiamo, le nostre scelte si adatterebbero un po' al test, e l'errore finale ci sembrerebbe migliore di quello che avremmo davvero. Il confine poi è cronologico, perché dobbiamo prevedere il futuro: impariamo dal passato e valutiamo su un periodo successivo.

![Mappa delle misure mancanti](../outputs/analysis/figures/station_missingness.png)

**Figura 1.** Quota di misure di PM₂.₅ mancanti per stazione e mese nello sviluppo.

Ogni riga corrisponde a una stazione e ogni colonna a un mese. Un colore più scuro significa che in quella combinazione una quota maggiore di misure di PM₂.₅ è assente. Il denominatore è il numero di ore del gruppo. Questo permette di confrontare, per esempio, due mesi di durata diversa. In dicembre 2014, ad Aotizhongxin, mancano 357 misure su 744. Una singola cella mostra quindi una situazione molto più grave di quella suggerita dal dato complessivo.

${evidence_runs}

Abbiamo anche ricostruito la durata delle sequenze di assenze. Ad Aotizhongxin, nello stesso mese, la sequenza più lunga dura 343 ore. Per la previsione questo dettaglio conta. Dopo una sola ora mancante potremmo avere una misura recente nei ritardi. Durante una lunga interruzione possono mancare insieme la misura corrente e più misure passate. La persistenza, che vedremo fra poco, può lavorare solo quando trova la misura all'emissione. Come lo trattiamo? Non lo risolviamo riempiendo i buchi con valori inventati: ci limitiamo a gestirlo in modo esplicito, ed è giusto dire anche dove arriva il metodo.

Un'ora mancante isolata non crea problemi: l'esempio resta, e gli altri ritardi, il meteo e le altre stazioni continuano a fornire informazione. Il problema nasce con le sequenze lunghe, quando mancano insieme il valore attuale e i ritardi. Qui il trattamento dipende dal modello. Ridge sostituisce ogni valore mancante con la mediana calcolata sul solo addestramento. Il boosting invece accetta i valori mancanti così come sono e impara da solo come usarli. La persistenza, che ha bisogno proprio di quella misura, in quel caso non fa nessuna previsione: per questo la confrontiamo con gli altri metodi solo sui casi in cui tutti hanno una previsione.

I limiti sono due. Per Ridge, durante una lunga interruzione la mediana dice soltanto che la concentrazione è tipica, non quanto è alta davvero: la previsione si appoggia su meteo, calendario e altre stazioni. E non abbiamo provato altre strategie, come riportare avanti l'ultima misura disponibile o aggiungere una colonna che segnala l'assenza. Quindi non possiamo dire che la nostra sia la migliore. Il problema l'abbiamo documentato prima di scegliere come trattare gli ingressi, e i dettagli del trattamento li vediamo nella parte sulla preparazione degli ingressi per Ridge.

Quando il PM₂.₅ mancante è la risposta da prevedere, la conseguenza è diversa. L'esempio non può contribuire alla stima dell'errore perché ci manca il valore con cui confrontare la previsione. Anche per addestrare i modelli servono risposte osservate. La stessa assenza è quindi trattata in modo diverso a seconda del ruolo della misura e dell'ora a cui si riferisce.

### 2.2 Che cosa sappiamo delle cause delle assenze

C'è una cosa che non sappiamo: perché le misure mancano. Il dataset non dice se è stato un guasto, una manutenzione o un problema di trasmissione. Quindi non conosciamo le cause.

E non possiamo nemmeno dire che le assenze siano casuali, cioè che ogni misura abbia la stessa probabilità di mancare. I dati dicono il contrario. La quota cambia molto da una stazione e da un mese all'altro, come si vede nella mappa, e una parte delle assenze è fatta di ore consecutive: il 53 per cento delle ore senza misura sta in sequenze di almeno sei ore: nel riepilogo delle sequenze sono 4.085 ore su 7.674.

Non sappiamo nemmeno se una misura manca proprio perché il valore era molto alto, per esempio perché lo strumento si ferma quando la concentrazione è altissima. Con questi dati non si può controllare, perché la misura mancante non la vediamo.

Per questo non inventiamo il valore mancante del target. L'esempio resta fuori dall'addestramento e dal calcolo dell'errore. Per gli ingressi mancanti, Ridge usa la mediana e il boosting li accetta così come sono. Il limite è che misuriamo l'errore solo sulle ore in cui il valore c'è. Se i valori mancassero più spesso durante i picchi, l'errore vero potrebbe essere diverso da quello che misuriamo.

### 2.3 Dalle righe del dataset alla tabella di analisi

I modelli non leggono le righe dei CSV. Leggono una tabella in cui ogni riga è un esempio, con gli ingressi da una parte e il valore da prevedere dall'altra. Questa tabella si chiama Analytics Base Table, in breve ABT. Nessuno ce la dà già pronta: la costruiamo noi dai dodici CSV.

Il comando che costruisce gli ingressi riporta le righe condivise e il numero di variabili delle due versioni.

${evidence_features}

Nella nostra ABT ogni riga è una stazione e un'ora di emissione *t*. Tre colonne identificano l'esempio: stazione, ora di emissione e ora del target. Poi c'è il target, cioè il PM₂.₅ della stessa stazione all'ora *t* + 6. Le altre colonne sono le feature, cioè gli ingressi: 14 nella versione locale e 17 con le altre stazioni.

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

Per costruire un esempio, prendiamo una stazione e un'ora di emissione, che indichiamo con *t*. Cerchiamo poi la misura della stessa stazione all'ora esatta *t* + 6. Se la riga esiste e contiene il PM₂.₅, quello è il target. Se il valore manca, conserviamo lo stato di assenza. Sappiamo così da quale osservazione dovrebbe provenire la risposta e possiamo contarla separatamente.

Mi soffermo sull'ora esatta perché, in una serie importata da un CSV, sarebbe facile cercare semplicemente la sesta riga successiva. Quella scorciatoia funzionerebbe soltanto se l'ordine e la completezza del calendario fossero garantiti. La ricerca tramite stazione e orario rende esplicito il significato delle sei ore. Nel nostro dataset abbiamo verificato che il calendario è completo e possiamo distinguere il caso di una riga assente dal caso di una misura mancante.

Ecco il riepilogo del comando che costruisce i target.

${evidence_targets}

Abbiamo riservato al test i target dal **1° settembre 2016**. L'appartenenza al test dipende dall'ora della misura che prevediamo. Per esempio, ad Aotizhongxin una previsione emessa il 31 agosto alle 18 riguarda la mezzanotte del primo settembre. Quell'esempio fa quindi parte del test, benché parta da misure di agosto. In totale 72 emissioni precedenti alla data di confine hanno il target nel test. Sono sei ore per dodici stazioni.

Qui ci aiutano i conteggi di `build-targets`, in `outputs/development_targets.json`. Le 368.640 righe di sviluppo contano le osservazioni prima del confine. I candidati di previsione nello sviluppo sono 368.568, perché 72 di quelle emissioni guardano già a settembre. Di questi candidati, 360.894 hanno una misura futura disponibile. La tabella mostra anche le 72 emissioni finali per cui l'ora del target cade oltre il calendario.

C'è un ulteriore dettaglio che riprenderemo nella validazione. Consideriamo di nuovo la prima emissione del test alle 18. Le misure usate come risposte per addestrare il modello devono essere anteriori a quell'emissione. Il fatto che una concentrazione sia dell'ultimo giorno di agosto non basta. Se è stata misurata alle 22, alle 18 era ancora futura. Questo è il motivo per cui controlliamo insieme l'ora di emissione e l'ora del target prima di fare qualunque stima.

### 3.1 Come seguire un esempio nel programma

Se apriamo il codice, il passaggio da cercare è in `targets.py`. Le osservazioni sono organizzate per stazione e per ora. Per ogni emissione il programma calcola l'ora a sei ore di distanza. Controlla prima se quella data rientra nel calendario. Se appartiene al test, conta il candidato in base alla chiave stazione e ora. Per lo sviluppo, cerca il valore e registra lo stato della risposta. Una riga del file di sviluppo può così essere letta partendo da tre informazioni che conosciamo già, la stazione, l'ora della previsione e quella della misura attesa.

La separazione fra questi passaggi ci ha permesso di confrontare i totali prodotti da fasi diverse. Le 368.568 righe candidate vengono ritrovate quando costruiamo gli ingressi. I 360.894 target osservati nello sviluppo rappresentano le risposte potenzialmente usabili nel periodo di sviluppo. Nei singoli blocchi la disponibilità effettiva dipende anche dalla data. L'addestramento del test usa un numero inferiore perché deve rispettare l'ora della prima emissione. Presentare i conteggi in questo ordine permette di spiegare che cosa viene escluso e in quale fase.

## 4. Esplorazione delle misure nello sviluppo

### 4.1 Quanto cambiano i livelli nel tempo

${evidence_exploration}

A questo punto ci chiediamo quanto cambia la concentrazione durante lo sviluppo. Il riepilogo `outputs/pm25_exploration.json` conta 360.966 misure disponibili, con mediana 55 e novantesimo percentile 179 microgrammi per metro cubo. La mediana ci dà un livello tipico, mentre il novantesimo percentile ci porta verso la parte alta della distribuzione. Calcolandoli per mese, possiamo vedere se centro e coda cambiano insieme.

![PM₂.₅ per mese](../outputs/pm25_exploration.png)

**Figura 2.** Mediana e novantesimo percentile mensile del PM₂.₅ nello sviluppo.

Nel grafico la linea blu mostra il livello tipico del mese. Quella tratteggiata mostra il novantesimo percentile. Se le linee si allontanano, la parte alta della distribuzione si distacca dal centro. Per esempio, a dicembre 2015 il novantesimo percentile mensile arriva a 365 microgrammi per metro cubo. Vediamo così che due periodi possono avere condizioni diverse sia nel livello tipico sia nei picchi.

Questa figura giustifica una parte del protocollo. Vogliamo vedere come i modelli lavorano quando passano da mesi precedenti a mesi successivi. Valutare separatamente diversi periodi di sviluppo ci permette di osservare differenze che un singolo errore medio nasconderebbe.

### 4.2 Forma delle distribuzioni e differenze fra siti

Per capire quanto pesa quella parte alta, `analyze-data` raccoglie i conteggi degli istogrammi e dei boxplot in `outputs/analysis/development_diagnostics.json`. Guardiamo prima la distribuzione complessiva e poi vediamo che cosa cambia passando da un sito all'altro.

![Istogrammi delle misure](../outputs/analysis/figures/development_histograms.png)

**Figura 3.** Distribuzioni degli ingressi numerici e del target nello sviluppo. Frequenze in scala logaritmica.

Negli istogrammi ogni intervallo sull'asse orizzontale raccoglie valori simili. L'altezza indica quante misure cadono nell'intervallo. La scala verticale è logaritmica, quindi si vedono anche gli intervalli con pochi casi. Il PM₂.₅ ha una coda lunga verso destra. Molte concentrazioni sono basse o intermedie e alcune sono molto alte. Le precipitazioni hanno invece un forte accumulo vicino a zero. Il grafico mette in evidenza che gli ingressi hanno unità, scale e forme diverse.

${evidence_cardinality}

Negli istogrammi non si vede un'altra informazione, i valori distinti di ogni variabile, cioè la cardinalità, senza contare i mancanti. Il PM₂.₅ ha 865 valori distinti su circa 361 mila misure: molti valori si ripetono, quindi la risoluzione di misura è limitata. Le precipitazioni ne hanno 250 e la velocità del vento 115, la temperatura 603, la pressione 606 e il punto di rugiada 645. Il vento ha 16 direzioni e le stazioni sono 12. Nessuna variabile è costante.

Abbiamo usato anche la regola basata sull'intervallo interquartile per segnalare osservazioni lontane dal centro. Un valore elevato segnalato da quella regola può rappresentare un episodio reale. Prima di decidere se mantenerle, più avanti controlliamo se sono davvero valide. Riserviamo comunque un'analisi alle fasce alte del test. In questo modo possiamo dire sia quanto sbagliamo mediamente sia quanto sono grandi gli scarti quando il PM₂.₅ è elevato.

${evidence_stations}

![Boxplot delle stazioni](../outputs/analysis/figures/station_boxplots.png)

**Figura 4.** Distribuzione del PM₂.₅ per stazione tramite boxplot.

Nel boxplot la tacca al centro della scatola è la mediana. La scatola va dal primo al terzo quartile e contiene la metà centrale delle misure. Le stazioni hanno assi allineati e si possono confrontare direttamente. Dingling, per esempio, ha una mediana di 41 e una scatola più stretta di Dongsi, dove la mediana è 60. I punti esterni ai baffi sono omessi dal disegno per leggibilità e rimangono nelle analisi. Le differenze fra siti motivano il controllo per stazione dopo il test.

${evidence_wind}

![Frequenze del vento](../outputs/analysis/figures/wind_frequencies.png)

**Figura 5.** Distribuzione delle direzioni del vento nello sviluppo.

Con il vento ci interessa una variabile di tipo diverso. Le direzioni sono categorie e il grafico a barre mostra quante volte compare ciascuna. La barra di NE arriva a 34.581 osservazioni. A parte vediamo 812 direzioni mancanti. Questa figura prepara una scelta di preprocessing. Per usare il vento dobbiamo rappresentare categorie e assenze in modo adatto al modello, evitando di introdurre distanze arbitrarie fra sigle.

### 4.3 Quanto segnale condividono le stazioni

![Distribuzione e correlazioni](../outputs/analysis/figures/development_overview.png)

**Figura 6.** Distribuzione del PM₂.₅ e correlazioni contemporanee tra stazioni.

Questo grafico riunisce due osservazioni. A sinistra vediamo la coda della distribuzione complessiva. A destra vediamo come le stazioni tendono a muoversi insieme. Per stimare il coefficiente di Pearson di ogni coppia confrontiamo le sole ore in cui entrambe hanno un valore. Se due stazioni tendono ad avere, simultaneamente, concentrazioni sopra o sotto il proprio livello medio, la correlazione è positiva. Possono avere medie diverse e mostrare comunque questa concordanza.

![Matrice delle correlazioni](../outputs/analysis/figures/station_correlations.png)

**Figura 7.** Correlazioni di Pearson per coppia di stazioni nelle ore comuni.

Qui possiamo leggere meglio le singole coppie. Scegliamo una stazione sulla riga e una sulla colonna. Il colore più scuro corrisponde a una correlazione più vicina a uno. La scala cromatica è concentrata sui valori positivi che osserviamo. Quando leggiamo due coefficienti, teniamo presente che possono essere stimati su insiemi diversi di ore, perché la disponibilità cambia tra coppie.

Le correlazioni rendono plausibile l'utilità di un riepilogo delle altre stazioni. Se un fenomeno interessa molte zone, il valore di rete all'emissione può documentare quel contesto. Allo stesso tempo una forte correlazione contemporanea indica anche che parte dell'informazione può essere già presente nella misura locale. Per capire se resta un guadagno, dobbiamo confrontare le previsioni future, dopo aver già fornito al modello gli ingressi locali.

${evidence_bivariate}

![Ingressi all'emissione e concentrazione futura](../outputs/analysis/figures/development_associations.png)

**Figura 8.** PM₂.₅ futuro rispetto alla misura locale e alla mediana delle altre stazioni all'emissione.

Nei due pannelli ci sono gli stessi 356.603 casi completi e la stessa scala di colori. In verticale leggiamo il target a sei ore. In orizzontale a sinistra c'è il PM₂.₅ locale all'emissione, a destra la mediana delle altre stazioni in quello stesso istante. Ogni cella indica quante volte troviamo una certa combinazione. In entrambi i grafici i casi più densi sono in basso a sinistra. Per un ingresso intorno a 200, invece, troviamo concentrazioni future distribuite sia sopra sia sotto.

Questa dispersione fa capire perché la sola misura corrente, locale o di rete, dia un'informazione parziale.

### 4.4 Quanto somiglia il PM₂.₅ a se stesso nel tempo

Finora abbiamo guardato le stazioni tra loro. Ora guardiamo una stazione nel tempo. L'autocorrelazione è la correlazione tra il PM₂.₅ all'ora *t* e quello della stessa stazione *k* ore prima. Vicino a 1 significa che l'ora passata somiglia molto a quella attuale, vicino a 0 che non c'è più relazione lineare. La calcoliamo per ciascuna stazione da 0 a 48 ore, solo sui dati di sviluppo.

![Autocorrelazione del PM₂.₅](../outputs/analysis/figures/pm25_autocorrelation.png)

**Figura 9.** Autocorrelazione del PM₂.₅ nello sviluppo, da 0 a 48 ore, per stazione e in media.

*Indicare l'asse, poi la linea arancione, poi le tre linee tratteggiate.*

Sull'asse orizzontale c'è il ritardo in ore, su quello verticale l'autocorrelazione. Le linee blu sono le dodici stazioni e quasi si sovrappongono. La linea arancione è la media. Le linee tratteggiate sono i ritardi che usiamo come ingressi: 1, 6 e 24 ore.

| Ritardo (ore) | Media delle stazioni | Minimo | Massimo | Usato come ingresso |
| ---: | ---: | ---: | ---: | :--- |
${acf_rows}

A un'ora la media è ${acf_lag1}: l'ora precedente è quasi uguale a quella attuale, quindi il ritardo di un'ora ci dice soprattutto se la concentrazione sale o scende. A sei ore la media è ${acf_lag6}. È l'orizzonte della previsione. Il livello attuale è un buon riferimento ma non basta: elevando al quadrato il coefficiente, la relazione lineare spiega circa il ${acf_lag6_variance_share} della variabilità, e quindi resta spazio per gli altri ingressi.

A ventiquattro ore la media è ${acf_lag24}, una relazione moderata. Qui bisogna essere onesti: non c'è un picco. La curva passa da ${acf_lag23} a 23 ore a ${acf_lag24} a 24 e ${acf_lag25} a 25, quindi continua a scendere senza risalire. Con un ciclo giornaliero marcato ci aspetteremmo una piccola risalita. Forse la serie è dominata da episodi che durano più giorni, ma è un'interpretazione che non abbiamo verificato. Quindi il ritardo di 24 ore è motivato dall'idea di un ciclo giornaliero e non da questo grafico, e non abbiamo provato a toglierlo per misurarne il contributo. A 48 ore la media è ${acf_lag48}, una relazione debole, coerente con la scelta di fermarci a 24 ore. Ritardi più lunghi non li abbiamo provati.

Un'ultima cosa. I ritardi li avevamo scelti prima di calcolare questa curva. L'autocorrelazione li sostiene, chiaramente per 1 e 6 ore e solo in parte per 24, ma non li ha determinati.

### 4.5 Quanta informazione si ripete tra gli ingressi

Calcoliamo ora la correlazione di Pearson tra le ${correlation_feature_count} feature numeriche della versione con le altre stazioni: quattro di calendario, quattro ritardi del PM₂.₅, cinque misure meteorologiche e tre variabili di rete. La direzione del vento è una categoria e resta fuori. Usiamo gli esempi di sviluppo con il target disponibile. Il test non entra.

${evidence_correlations}

![Correlazioni tra le feature](../outputs/analysis/figures/feature_correlations.png)

**Figura 10.** Correlazioni di Pearson tra le feature numeriche dello sviluppo. «Rete» indica le variabili calcolate sulle altre stazioni.

*Indicare una cella, la diagonale e il blocco dei ritardi.*

Si legge incrociando una riga e una colonna. Blu e arancione scuri sono le relazioni lineari forti, le celle chiare sono relazioni deboli. Le coppie con coefficiente di almeno 0,7 in valore assoluto sono elencate nel blocco di output sopra.

Le coppie forti sono di due tipi. Il primo riguarda il PM₂.₅: i ritardi sono correlati tra loro, ${correlation_lag0_lag1} tra ritardo 0 e ritardo 1, e con la mediana delle altre stazioni, ${correlation_lag0_median} con il ritardo 0. Il secondo riguarda la stagione: temperatura, punto di rugiada, pressione e coseno del mese si muovono insieme durante l'anno.

Quando più ingressi portano la stessa informazione si parla di multicollinearità. In un modello lineare i coefficienti diventano instabili: piccole variazioni dei dati li cambiano molto e il singolo coefficiente è difficile da interpretare, anche se le previsioni possono restare stabili. Ridge limita il problema perché penalizza i coefficienti grandi, ed è uno dei motivi per cui partiamo da un modello lineare regolarizzato. Però la ricerca degli iperparametri ha mostrato che l'errore di Ridge cambia pochissimo con α. Quindi la ridondanza non sembra danneggiare le previsioni, ma i coefficienti non li abbiamo esaminati. Nel boosting gli alberi scelgono una variabile alla volta: la previsione non si destabilizza, ma il merito si divide tra ingressi simili. Per questo misuriamo il contributo della rete come differenza fra due configurazioni e non guardando il peso di una variabile.

Infine, la correlazione alta tra la mediana delle altre stazioni e il ritardo 0 dice che la rete porta in gran parte la stessa informazione della misura locale. È coerente con un miglioramento contenuto, ma non l'abbiamo testato separatamente. E Pearson misura solo relazioni lineari: non dice nulla sulla causalità.

### 4.6 Valori anomali validi e non validi

Torniamo alla regola dell'intervallo interquartile. Un valore anomalo è lontano dagli altri, ma non per questo è sbagliato. Un anomalo valido è un valore insolito ma reale, per esempio la concentrazione durante un forte episodio di inquinamento: contiene informazione e va tenuto. Un anomalo non valido nasce da un errore, come un guasto o un codice speciale, e andrebbe corretto o escluso. La regola segnala i valori insoliti, ma non dice in quale caso siamo. Facciamo due controlli.

Il primo cerca i valori fisicamente impossibili: concentrazioni nulle o negative, precipitazioni o vento negativi, punto di rugiada sopra la temperatura. Il risultato è nel blocco di output qui sotto.

Il secondo guarda se i valori alti sono sostenuti dalle misure vicine. Un picco reale lascia traccia: il PM₂.₅ cambia gradualmente da un'ora all'altra e le stazioni sono correlate. Un errore isolato comparirebbe in una sola stazione e in una sola ora. Per ogni misura sopra una soglia controlliamo se, nell'ora precedente della stessa stazione o nella mediana delle altre stazioni alla stessa ora, c'è un valore almeno pari al limite interquartile, il cui valore compare nel blocco qui sotto.

${evidence_extremes}

Il massimo è ${extreme_max_value} microgrammi per metro cubo, a ${extreme_max_station} il ${extreme_max_time}. Nell'ora precedente c'erano ${extreme_max_previous} e la mediana delle altre stazioni era ${extreme_max_others}: non è un valore isolato. È però un numero tondo, e potrebbe essere un limite di registrazione. Non abbiamo una fonte per verificarlo.

Quindi conserviamo i picchi, per tre ragioni. Non ci sono valori impossibili. Quasi tutte le misure più alte sono sostenute dall'ora precedente o dalle altre stazioni. E il compito comprende gli episodi intensi: toglierli renderebbe la valutazione più facile e meno rappresentativa. Restano ${extreme_limit_unsupported} misure di almeno ${extreme_limit} microgrammi per metro cubo e ${extreme_above_unsupported} sopra il limite interquartile senza questo sostegno. Non possiamo dire se siano errori. Le teniamo perché non abbiamo una prova contraria e sono poche, ma non abbiamo misurato il loro effetto sui risultati. E il controllo ha un limite: un errore che colpisse più stazioni o più ore consecutive passerebbe inosservato.

Nella prossima parte aggiungiamo la storia recente e il meteo, poi misuriamo quanto cambia l'errore quando il modello può usare anche le altre stazioni. A questo punto passo la parola a Liliana, che spiega come abbiamo costruito il confronto.

# Parte II. Come abbiamo confrontato i modelli

*Voce proposta: Liliana Maiello. Tenere visibile la sequenza riferimento semplice, ingressi, validazione e confronto. I modelli servono a isolare il contributo delle informazioni di rete.*

## 5. Persistenza e metriche

Grazie, Chiara. Una volta costruite le coppie tra ora di emissione e misura futura, possiamo misurare la qualità delle previsioni. Partiamo dalla regola più semplice. Se alle otto la centralina registra 80 microgrammi per metro cubo, prevediamo 80 anche alle due del pomeriggio. Questa regola si chiama persistenza. Rappresenta quello che otterremmo mantenendo la concentrazione attuale e funziona senza stimare parametri.

La persistenza è un riferimento concreto perché le misure vicine nel tempo possono assomigliarsi. Ecco l'output di `evaluate-persistence`, che salva i numeri in `outputs/persistence_baseline.json`.

${evidence_baseline}

Leggiamolo. Il comando conta 68.816 target osservati e 67.813 casi valutabili. Negli altri 1.003 casi manca la misura di partenza. Questa distinzione stabilisce quali ore possiamo usare per confrontare la regola semplice con Ridge e boosting.

Su questi casi la persistenza ottiene MAE 26,60 e RMSE 48,64. Per spiegare i due numeri, partiamo dal residuo. Se prevediamo 80 e osserviamo 100, il residuo è meno 20. Se prevediamo 120, è più 20. Il MAE prende il valore assoluto in entrambi i casi e ne fa la media. Qui indica una distanza media dalla misura futura di 26,60 microgrammi per metro cubo.

**MAE = (1/<i>n</i>) Σ<sub>i</sub> |ŷ<sub>i</sub> − <i>y</i><sub>i</sub>|.**

**RMSE = √[(1/<i>n</i>) Σ<sub>i</sub> (ŷ<sub>i</sub> − <i>y</i><sub>i</sub>)²].**

L'RMSE eleva al quadrato gli scarti, ne calcola la media e prende la radice. Se il singolo errore raddoppia, il suo contributo prima della radice quadruplica. La radice riporta la metrica nell'unità della concentrazione. Come esempio illustrativo, due errori assoluti di 10 e 30 danno un MAE di 20 e un RMSE di circa 22,36. Due errori di 20 danno lo stesso MAE e un RMSE di 20. Il MAE è la metrica principale del progetto e leggiamo l'RMSE accanto a esso per accorgerci di possibili variazioni negli scarti più grandi.

Distinguiamo poi due insiemi. Confrontiamo i modelli locale e di rete su tutti i target osservati, dato che entrambi producono una previsione per quegli esempi. Quando entra in gioco la persistenza usiamo l'intersezione dei casi valutabili. Se confrontassimo il punteggio di un metodo su tutte le ore con quello di un altro su un sottoinsieme, la differenza potrebbe dipendere dalle ore escluse. Applicare la stessa maschera ai due vettori di errori elimina questa ambiguità.

## 6. Due configurazioni degli ingressi

### 6.1 Che cosa sa la versione locale

La configurazione locale contiene 14 variabili in ingresso. Quattro rappresentano la concentrazione locale di PM₂.₅ con ritardi di 0, 1, 6 e 24 ore. Riprendendo l'esempio di una previsione alle otto, usiamo la concentrazione delle otto, delle sette, delle due di notte e delle otto del giorno prima, se sono disponibili. Il ritardo di sei ore è alle due di notte, mentre il target a sei ore è alle due del pomeriggio. Sono due punti opposti rispetto all'emissione.

I ritardi danno al modello più di una fotografia. Per esempio, una concentrazione corrente di 80 può seguire ore con valori inferiori oppure essere in discesa dopo un picco. I valori passati aiutano a distinguere questi casi. Il ritardo di 24 ore dà anche una misura della stessa ora del giorno precedente. Abbiamo fissato questo insieme per il confronto e i risultati riguardano quella scelta.

Perché proprio quei quattro ritardi? Ognuno risponde a una domanda diversa. Il ritardo zero è il livello attuale, lo stesso numero che userà la persistenza. Il ritardo di un'ora dice se la concentrazione sta salendo o scendendo. Il ritardo di sei ore copre una durata pari all'orizzonte e racconta che cosa è successo nel tempo che dobbiamo prevedere. Il ritardo di ventiquattro ore riprende la stessa ora del giorno prima, nell'idea che esista un ciclo giornaliero. Più avanti vedremo con l'autocorrelazione che questa idea, nei dati, non si vede chiaramente. Abbiamo tenuto la storia compatta apposta: con poche colonne è più semplice attribuire alle tre variabili di rete la differenza fra le due configurazioni. Non abbiamo provato altre combinazioni di ritardi, quindi non possiamo dire che questa sia la migliore.

Altre quattro colonne rappresentano ora e mese attraverso seno e coseno. Con i soli interi, le 23 e le 0 sarebbero molto lontane. Sul cerchio sono vicine. Per un ciclo di 24 ore prendiamo l'angolo 2π × ora / 24 e usiamo le due coordinate del punto sul cerchio. Per il mese facciamo lo stesso su un ciclo di dodici mesi. Lasciamo che il modello apprenda il contributo di queste informazioni di calendario.

Entrano infine temperatura, pressione, punto di rugiada, precipitazioni, velocità e direzione del vento all'emissione. In entrambe le configurazioni manteniamo la stessa storia locale, lo stesso calendario e lo stesso meteo. Così, quando misuriamo uno scarto, possiamo riferirlo alle tre colonne aggiuntive nel protocollo usato.

### 6.2 Che cosa aggiunge la versione con le altre stazioni

La versione di rete ha 17 colonne. Per ciascuna emissione cerchiamo il PM₂.₅ contemporaneo nelle altre undici stazioni. La stazione che stiamo prevedendo è esclusa dal riepilogo, perché compare già negli ingressi locali. Dalle misure disponibili calcoliamo la mediana, l'intervallo interquartile e il numero di stazioni osservate. La mediana descrive il livello centrale e l'intervallo interquartile descrive la dispersione della metà centrale. Il conteggio indica quante misure sostengono il riepilogo.

Immaginiamo che la stazione da prevedere legga 80 e che le altre osservazioni siano distribuite intorno a 40. In un secondo scenario la misura locale è sempre 80, ma le altre centraline registrano valori elevati. Il modello locale potrebbe ricevere ingressi simili. Quello di rete ha una variabile in più per distinguere i due contesti. Il senso del confronto è capire se questa distinzione migliora le previsioni quando la mettiamo alla prova.

Riprendiamo la prima riga che abbiamo visto. Nei file `outputs/development_targets.csv.gz` e `outputs/development_features.csv.gz` l'ora del target avanza di sei ore, mentre la misura locale all'emissione resta fra gli ingressi. I ritardi precedenti all'inizio del calendario rimangono vuoti. Nell'ultima riga vediamo invece che a quell'ora la mediana di rete usa undici stazioni.

${evidence_development_record}

Il conteggio serve anche a capire perché alcune colonne hanno più assenze di altre. Ecco i mancanti per colonna, come li riporta `build-features` in `outputs/development_features.json`.

${evidence_feature_summary}

Nelle 368.568 righe candidate vediamo 688 mediane mancanti e 732 intervalli interquartili mancanti. La differenza di 44 corrisponde ai casi con una sola misura di rete. Basta per la mediana, mentre per l'IQR ne richiediamo almeno due. È su ingressi come questi che interviene il preprocessing.

## 7. Validazione cronologica e trasformazioni

### 7.1 Quali righe possono entrare nell'addestramento

Nello sviluppo abbiamo quattro blocchi di validazione. Iniziano a gennaio, marzo, maggio e luglio 2016 e coprono intervalli distinti di circa due mesi. Per ogni blocco addestriamo sui dati disponibili prima della sua prima emissione e valutiamo poi sui target del blocco. La finestra di addestramento si espande. Quando passiamo al blocco seguente possiamo usare osservazioni precedenti che a quel punto sono divenute note.

Per capire il motivo del vincolo, pensiamo alla prima previsione di gennaio. Il primo target è alla mezzanotte del primo gennaio 2016, quindi la previsione corrispondente parte il 31 dicembre alle 18. Le risposte usate per addestrare devono essere anteriori alle 18. Una regola basata soltanto sul confine di mezzanotte ammetterebbe risposte dalle ultime ore del 31 dicembre, che alla prima emissione sono ancora future. Usiamo quindi il confine imposto dalla prima emissione effettiva.

Mescolare casualmente le righe farebbe perdere questa sequenza. Due ore vicine condividono parte degli ingressi e le stazioni mostrano associazioni contemporanee. Con una divisione casuale, tratti della stessa giornata finirebbero in entrambe le partizioni. La validazione cronologica ricostruisce l'ordine del compito che ci interessa. La stessa regola temporale vale per tutti i modelli e per entrambe le configurazioni.

### 7.2 Come prepariamo gli ingressi per Ridge

Ridge richiede ingressi numerici utilizzabili nella regressione. Per ogni colonna numerica sostituiamo le assenze con la mediana di addestramento, poi centriamo e scaliamo usando media e deviazione standard apprese sullo stesso addestramento dopo l'imputazione. Un valore standardizzato indica di quante deviazioni standard quell'ingresso si discosta dal suo livello medio. Questo rende le scale confrontabili quando penalizziamo i coefficienti.

Per la direzione del vento usiamo un indicatore binario per categoria. Una misura a nord-est attiva la colonna corrispondente, mentre una direzione mancante ha una categoria dedicata. Le categorie sono apprese dal train. Se nella validazione compare una categoria sconosciuta, la trasformazione la gestisce senza ricalcolare la codifica sul nuovo blocco.

Nel codice trattiamo preprocessing e modello come una sola pipeline. Con il metodo di addestramento stimiamo mediane, scale, categorie e coefficienti sulle righe del train. Durante la previsione riapplichiamo le trasformazioni già stimate. Se calcolassimo una mediana sull'intero dataset prima della divisione, le misure future contribuirebbero a una trasformazione disponibile alla data del train. Per questo impariamo anche il preprocessing dentro ciascun blocco.

Il controllo prima e dopo mostra le celle mancanti prima della trasformazione e verifica che gli ingressi prodotti per Ridge siano finiti. Conserviamo le stesse righe. Le misure usate per calcolare l'errore restano le concentrazioni future effettivamente osservate. Imputare una colonna d'ingresso ci aiuta a ottenere una previsione. Imputare il target sostituirebbe invece il dato con cui dovremmo verificare quella previsione.

### 7.3 Che cosa mostra il controllo sul primo blocco

Questo è l'output di `audit-preprocessing`, che salva `outputs/preprocessing_audit.json`. Lo leggiamo sul primo blocco, ma le stesse righe ci sono per tutti e quattro.

${evidence_preprocessing}

Nel primo blocco abbiamo 292.008 righe di addestramento e 17.126 target di validazione. L'ultimo target ammesso è alle 17 del 31 dicembre e il vincolo lascia fuori 70 target osservati vicini al confine. La mediana di addestramento della misura locale all'emissione è 58 microgrammi per metro cubo. Se un ingresso di quel tipo manca nella validazione, la pipeline usa quel valore prima di applicare la standardizzazione appresa sul train. Le altre colonne numeriche hanno ciascuna la propria mediana.

Per controllare l'effetto sulle variabili, leggiamo `outputs/preprocessing_audit.json`. Nel primo blocco passiamo da 665 celle mancanti nella configurazione locale e 689 in quella di rete a zero celle non finite in entrambe, conservando tutti i 17.126 esempi. Le colonne diventano 30 e 33 perché il vento entra con gli indicatori per categoria. Lo stesso controllo passa in tutti e quattro i blocchi.

In `preprocessing.py` possiamo seguire separatamente la maschera che sceglie le righe ammissibili e il trasformatore che le prepara per Ridge. Questa distinzione rende verificabile che completiamo gli ingressi usando il train e che valutiamo le previsioni con le misure future osservate.

## 8. Ridge e gradient boosting

### 8.1 Ridge, il modello lineare regolarizzato

Per ogni esempio, una regressione lineare costruisce la previsione sommando un'intercetta e i prodotti delle variabili per i rispettivi coefficienti. La funzione viene stimata dai dati di addestramento. Con Ridge, alla somma degli errori quadratici aggiungiamo la somma dei quadrati dei coefficienti, moltiplicata per un parametro α.

**Obiettivo di Ridge = Σ<sub>i</sub> (<i>y</i><sub>i</sub> − ŷ<sub>i</sub>)² + α Σ<sub>j</sub> <i>w</i><sub>j</sub>².**

Il primo termine serve a ricostruire bene le concentrazioni osservate. Il secondo rende costoso usare coefficienti molto grandi. Questo è utile quando un ritardo locale e un riepilogo delle altre stazioni contengono una parte dello stesso segnale. In una regressione non penalizzata due coefficienti grandi di segno opposto potrebbero compensarsi nel train, producendo una soluzione sensibile a piccole variazioni degli ingressi. La penalità favorisce soluzioni con pesi più contenuti.

Abbiamo usato α pari a uno come riferimento in entrambe le configurazioni. Ogni versione ha i propri coefficienti, perché viene addestrata sui propri ingressi. Ha però le stesse righe, la stessa regola temporale e la stessa penalità. Così il confronto all'interno di Ridge misura che cosa guadagniamo, o perdiamo, introducendo le tre colonne di rete. La sensibilità a valori diversi di α è stata esaminata separatamente nello sviluppo.

### 8.2 Gradient boosting a istogrammi

Come secondo modello abbiamo scelto il gradient boosting a istogrammi. Un albero di regressione costruisce regioni dello spazio degli ingressi con domande del tipo «la misura locale è inferiore a questa soglia?». Le ramificazioni successive permettono di usare le variabili in modo condizionato. Per esempio, il contributo della concentrazione di rete può variare quando quella locale è già alta. Gli alberi possono rappresentare relazioni di questa forma.

Il boosting parte da una previsione iniziale e aggiunge alberi in sequenza. Con la perdita quadratica, il nuovo albero approssima la correzione richiesta dai residui, intesi qui come osservato meno previsione corrente. Se un gruppo viene sottostimato, la correzione che serve a quel gruppo è positiva. Il tasso di apprendimento stabilisce quanta parte della correzione entra a ogni passo.

**<i>F</i><sub>m</sub>(<i>x</i>) = <i>F</i><sub>m−1</sub>(<i>x</i>) + η <i>h</i><sub>m</sub>(<i>x</i>).**

La variante a istogrammi raggruppa i valori numerici in intervalli quando cerca le soglie. Gestisce direttamente i valori mancanti e rappresentiamo il vento come categoria a partire dalle categorie dell'addestramento. Abbiamo fissato 100 iterazioni, un tasso pari a 0,1, al massimo 31 foglie per albero e il seme 42. L'arresto anticipato è disattivato per evitare una partizione interna casuale. Il numero di foglie limita la complessità delle correzioni che un albero può imparare.

Ridge e boosting rappresentano due modi diversi di usare gli stessi dati. Vogliamo vedere sia quale procedura produce errori più bassi sia se le informazioni delle altre stazioni risultano utili in entrambe. Il confronto tra famiglie include anche le differenze nella gestione degli ingressi. Per attribuire un divario alla sola non linearità servirebbe un esperimento che isolasse quella scelta.

### 8.3 Perché questi modelli, questa metrica e questi iperparametri

Abbiamo scelto due modelli con ipotesi molto diverse. Ridge è lineare: i coefficienti si leggono, e la penalità lo rende stabile quando molte colonne sono correlate, come i ritardi e le stazioni tra loro. Il boosting rappresenta soglie e interazioni, per esempio fra vento e concentrazione, senza che dobbiamo scriverle noi. Se le altre stazioni aiutano con entrambi, il risultato non dipende da un'unica famiglia di modelli. Resta però un avvertimento: quando confrontiamo Ridge e boosting confrontiamo procedure complete, compreso il modo in cui trattano i valori mancanti. Non possiamo attribuire la differenza alla sola non linearità.

Il MAE è la nostra metrica principale perché risponde alla domanda più diretta: di quanti microgrammi sbagliamo in media. L'RMSE pesa di più gli scarti grandi e lo leggiamo accanto, perché nei picchi gli errori sono enormi. C'è poi una distinzione che il professore potrebbe chiedere. Addestriamo con la perdita quadratica e valutiamo con il MAE. La perdita è ciò che il modello minimizza quando impara, la metrica è ciò che misuriamo dopo sui dati nuovi, e non devono coincidere. Una perdita assoluta o quantile sarebbe più coerente con il MAE ed è fra i passi successivi.

Quanto agli iperparametri, siamo partiti dai valori predefiniti di scikit-learn, uguali per le due configurazioni e per tutti i blocchi. La domanda riguarda gli ingressi a parità di modello, quindi non volevamo che una configurazione fosse ottimizzata più dell'altra. Ma «predefinito» non significa «giusto», e per questo nella sezione successiva li abbiamo messi alla prova.

### 8.4 Perché solo due modelli, e quali altri avremmo potuto usare

Questa è una domanda da aspettarsi, e conviene rispondere con ordine. Prima: quali altri modelli esistevano nella dispensa e si potevano applicare a una regressione. C'era la regressione lineare e la sua versione regolarizzata, Ridge. C'erano l'albero di regressione, la foresta casuale e il bagging. C'erano i k vicini, la macchina a vettori di supporto per la regressione, che si chiama SVR, e le reti neurali, comprese quelle ricorrenti, pensate per le sequenze. Non si potevano usare direttamente la regressione logistica, le SVM di classificazione e ID3, perché servono per prevedere classi. E PCA e le mappe dei dati non sono modelli di previsione: sono tecniche non supervisionate.

Seconda cosa: perché ne abbiamo scelti due. La nostra domanda riguarda gli ingressi, non il modello. Vogliamo sapere se aggiungere le altre stazioni cambia l'errore a parità di modello. Per rispondere non serve una gara fra tutti i modelli, servono pochi modelli ben motivati e con ipotesi diverse. Se il vantaggio compare in entrambi, non dipende da una sola famiglia.

Ridge è la linea di base lineare. I coefficienti si leggono, e la penalità è fatta per ingressi molto correlati, come i ritardi e le stazioni tra loro. Ha un solo iperparametro e, come abbiamo visto, quasi non influisce. Il boosting rappresenta soglie e interazioni, per esempio fra vento e concentrazione, senza che le scriviamo noi, gestisce da solo i valori mancanti e il vento come categoria, e su dati tabellari di questa dimensione è in genere fra le famiglie più forti. Attenzione al tono: questa è un'attesa teorica, non qualcosa che abbiamo misurato noi.

Terza cosa: perché non gli altri. L'albero singolo ha varianza alta e di solito è battuto da foreste e boosting. La foresta casuale è un modello ad alberi come il boosting, quindi darebbe una conferma più che un'ipotesi nuova. I k vicini dipendono dalla distanza e dalla scala, e con il vento categorico, ritardi e meteo correlati e centinaia di migliaia di righe sono costosi e poco robusti. La SVR con kernel ha un costo che cresce più che linearmente con le righe, ed è poco pratica a questa scala. Le reti neurali su dati tabellari richiedono molta messa a punto e sono meno leggibili, e la dispensa le usa su immagini e sequenze. Una rete ricorrente sarebbe coerente con la natura temporale dei dati, ma cambierebbe il disegno, perché i nostri ritardi costruiti a mano diventerebbero sequenze apprese.

Infine il limite, che va dichiarato per primo se ce lo chiedono: non abbiamo confrontato empiricamente altri modelli. È una giustificazione teorica e pratica, non un risultato. Il capitolo 10 della dispensa confronta foreste, boosting e SVR sullo stesso tipo di problema, e noi ne abbiamo due. La risposta onesta è che la domanda riguarda gli ingressi, e che una foresta casuale sarebbe un controllo di robustezza facile da aggiungere.

## 9. Risultati e controlli in validazione

### 9.1 Che cosa migliora sui blocchi di sviluppo

Ecco gli output di `evaluate-ridge` e `evaluate-boosting`, con i risultati salvati in `outputs/ridge_validation.json` e `outputs/boosting_validation.json`.

${evidence_ridge_validation}

${evidence_boosting_validation}

Sui 68.816 target di validazione chiediamo se aggiungere la rete riduce l'errore, mantenendo fissi modello e casi. Per questo sottraiamo il MAE locale dal MAE con la rete. Nei risultati di `evaluate-ridge` e `evaluate-boosting` troviamo Δ MAE di meno 1,06 per Ridge e meno 0,73 per il boosting. I segni negativi indicano una riduzione. Per capire se migliorano anche gli scarti grandi, leggiamo sulla stessa riga l'RMSE.

| Modello | MAE locale | MAE rete | Δ MAE | RMSE locale | RMSE rete |
| :--- | ---: | ---: | ---: | ---: | ---: |
${evidence_validation_rows}

Nel boosting vediamo un MAE più basso e un RMSE leggermente più alto, da 41,47 a 41,59. La riduzione media degli scarti assoluti può convivere con un peggioramento della media degli scarti quadratici. Questa tabella rende concreto il motivo per cui abbiamo affiancato le due metriche. Per capire quali casi producono la differenza, serve guardare gli errori individuali o per fascia.

C'è un altro esempio utile sui casi comuni della validazione. Le colonne per quel sottoinsieme nel riepilogo di Ridge danno un MAE di 26,86 per la versione locale contro 26,60 della persistenza. L'RMSE passa invece da 48,64 della persistenza a 44,08 di Ridge locale. Le due letture cambiano perché le metriche pesano diversamente gli errori. Con la rete Ridge arriva a 25,89 di MAE sullo stesso insieme.

![Δ MAE per blocco](../outputs/analysis/figures/validation_mae_changes.png)

**Figura 11.** Variazione del MAE per blocco di validazione.

Ogni punto corrisponde a un blocco. La linea dello zero rappresenta il caso in cui aggiungere la rete lascia uguale l'errore. Entrambi i modelli restano sotto zero in tutti e quattro i blocchi. In Ridge la riduzione è più pronunciata a gennaio e si attenua nei blocchi successivi. Per il boosting il vantaggio maggiore compare nel blocco di marzo. Osservare punti tutti sotto zero ci dice che il risultato medio si ripete nei blocchi studiati, con intensità diverse.

### 9.2 Dal train ai periodi successivi

Fin qui abbiamo confrontato la rete e la configurazione locale nei dati successivi al train. Ora verifichiamo quanto cambia l'errore rispetto alle righe sulle quali il modello è stato stimato. Per ciascun blocco facciamo un solo addestramento per configurazione. Con quel modello calcoliamo il MAE prima sulle righe del train e poi su quelle della validazione. I comandi di valutazione salvano entrambi i risultati. La colonna del train aggrega **${training_row_uses} usi di righe**. Con le finestre espansive, una stessa riga può contribuire in più blocchi. La validazione aggrega invece 68.816 target di periodi distinti.

| Configurazione | MAE addestramento | MAE validazione | Validazione − train |
| :--- | ---: | ---: | ---: |
${training_validation_rows}

Nel totale i quattro MAE di validazione sono più bassi. Se guardiamo il boosting con le altre stazioni nel blocco di marzo, però, passiamo da circa 25,84 sul train a 27,98 in validazione. In quello di luglio passiamo da 25,57 a 19,58. È lo stesso protocollo in periodi diversi. Anche la regola di persistenza, che non stima parametri, commette errori più bassi negli ultimi due blocchi. Per questo usiamo il divario come riscontro da interpretare insieme al calendario e ai punteggi fuori campione. Il confronto sul test resta la verifica del risultato su un periodo separato.

### 9.3 Quali colonne spiegano il guadagno osservato

Per capire quale passaggio pesa di più, con `analyze-validation` abbiamo provato ad aggiungere prima la mediana da sola. In `outputs/analysis/validation_sensitivity.json` il primo scarto vale circa meno 0,94 per Ridge e meno 0,67 per il boosting. Aggiungendo poi IQR e conteggio, il calo è più piccolo. Nel grafico sono i due tratti da leggere da sinistra a destra.

![Contributo delle variabili di rete](../outputs/analysis/figures/validation_ablation.png)

**Figura 12.** Confronto tra ingressi locali, aggiunta della mediana e aggiunta di tutte le variabili di rete.

| Modello | Locale | + mediana | Rete | Δ con mediana | Δ ulteriore |
| :--- | ---: | ---: | ---: | ---: | ---: |
${evidence_ablation_rows}

La parte maggiore del guadagno, in questa sequenza, arriva già con la mediana. Il secondo scarto rappresenta IQR e conteggio insieme, quando la mediana è già presente. Per isolare ciascuna variabile in un ordine diverso servirebbe un altro confronto.

### 9.4 Quanto dipende dalle impostazioni e dalle previsioni negative

![Sensibilità degli iperparametri](../outputs/analysis/figures/validation_sensitivity.png)

**Figura 13.** Sensibilità del MAE di validazione alla penalità di Ridge e al numero massimo di foglie del boosting.

Abbiamo variato α in Ridge e il limite delle foglie nel boosting, mantenendo gli stessi blocchi. Nei pannelli confrontiamo le due linee alla stessa impostazione. Con le penalità provate, lo scarto complessivo di Ridge cambia poco. Con i limiti di foglie provati, il boosting mantiene il vantaggio degli ingressi di rete con ampiezze diverse. I due assi verticali hanno scale differenti. Per confrontare le grandezze leggiamo le unità dei singoli pannelli e i valori riportati in tabella.

### 9.5 Ricerca degli iperparametri e curva sulle iterazioni

Fin qui abbiamo variato un parametro alla volta. Abbiamo poi fatto una ricerca vera, con il comando `tune-models`, sempre sui quattro blocchi di validazione e mai sul test. Per Ridge abbiamo provato sette valori di α, da 0,01 a 10.000. Per il boosting abbiamo incrociato tre tassi di apprendimento, 0,05, 0,1 e 0,2, tre limiti di foglie, 15, 31 e 63, e numeri di iterazioni da 25 a 500. In totale sono 63 combinazioni per ciascuna configurazione di ingressi. Il criterio è il MAE di validazione aggregato. Il codice controlla anche che la griglia, quando arriva alle impostazioni iniziali, riproduca esattamente i numeri già salvati. Se non coincidessero, la ricerca si fermerebbe.

Un dettaglio tecnico che aiuta a spiegarla: non addestriamo un modello diverso per ogni numero di iterazioni. Un boosting da 500 alberi contiene già al suo interno le previsioni a 25, a 50, a 100 alberi, perché ogni albero si somma ai precedenti. La funzione `staged_predict` ci restituisce quelle previsioni intermedie, e così calcoliamo l'errore a ogni tappa con un solo addestramento.

Questa è la tabella salvata in `outputs/analysis/hyperparameter_search.json`, con la combinazione migliore e la scelta iniziale per ciascun insieme di ingressi. La commentiamo dopo il grafico.

| Ingressi | Posizione | η | Foglie | Iterazioni | MAE validazione | MAE addestramento |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${search_rows}

![Ricerca degli iperparametri](../outputs/analysis/figures/hyperparameter_search.png)

**Figura 14.** MAE di validazione al variare di α in Ridge e delle iterazioni nel boosting con le altre stazioni.

*Indicare prima il pannello di sinistra, poi quello di destra, e per ultima la linea verticale.*

Il pannello di sinistra è Ridge, con una linea per la configurazione locale e una per quella con le altre stazioni. Sull'asse orizzontale c'è α in scala logaritmica, su quello verticale il MAE di validazione. La curva è praticamente piatta: tra α uguale a 0,01 e α uguale a 100 il MAE cambia meno di un millesimo di microgrammo. Peggiora soltanto con una penalità enorme, α uguale a 10.000, e anche lì di circa 0,20. Il motivo è che con variabili standardizzate e decine di migliaia di righe la penalità incide poco sulla stima. Quindi α uguale a 1 non è una scelta critica.

Il pannello di destra è il più istruttivo. Mostra il boosting con le altre stazioni e 31 foglie, con tre tassi di apprendimento, una curva per ciascuno. Seguiamo quella con tasso 0,1, che è la nostra scelta. La linea tratteggiata è l'errore sui dati di addestramento: scende di continuo, da circa 29,4 a 22,0 microgrammi passando da 25 a 500 alberi. Più alberi significa più capacità di adattarsi ai dati visti. La linea continua è l'errore di validazione: scende fino a un minimo di 23,82 a 100 iterazioni, e poi risale fino a 24,26. Quando le due linee si allontanano, il modello sta imparando particolarità dei periodi passati che non si ripetono. Questo è il sovradattamento. L'opposto, il sottoadattamento, è un modello troppo semplice, che sbaglia anche sui dati che ha visto. La linea verticale segna le 100 iterazioni che avevamo scelto all'inizio, e cade proprio sul minimo.

Qui possiamo chiudere anche una questione rimasta aperta. Nel confronto fra addestramento e validazione avevamo visto che l'errore di validazione era più basso di quello di addestramento. Non è un segnale di assenza di sovradattamento, perché dipende dai periodi, che hanno difficoltà diverse. Questa curva cambia soltanto la flessibilità, a parità di dati, ed è la verifica più pulita.

La tabella riporta, per ciascun insieme di ingressi, la combinazione migliore e la scelta iniziale con la sua posizione nella classifica. Con le altre stazioni la migliore è tasso 0,05, 31 foglie e 150 iterazioni, con 23,73 contro 23,82: un guadagno di 0,09 microgrammi, circa lo 0,4 per cento. La nostra scelta iniziale è nona su 63. Con gli ingressi locali la scelta iniziale è terza e la differenza dalla migliore è di un centesimo, 24,55 contro 24,54. Sono numeri molto più piccoli del contributo delle altre stazioni, e in più sono ottimistici, perché la migliore di sessantatré prove sullo stesso insieme tende sempre a sembrare migliore di quanto sia.

Ecco la decisione, che dobbiamo saper motivare: manteniamo le impostazioni iniziali. La ricerca mostra che la scelta non è critica e non cambia le conclusioni. E non abbiamo ripetuto il test con la combinazione migliore, perché cambiare le impostazioni dopo aver visto il test lo trasformerebbe in un secondo insieme di validazione. I limiti da dichiarare: la griglia varia solo alcuni parametri e non per esempio il numero minimo di esempi per foglia.

### 9.6 Controllo delle previsioni negative

Nello stesso controllo compare un limite pratico. Un modello di regressione può prevedere concentrazioni negative. In validazione osserviamo 1.722 previsioni sotto zero per Ridge locale e 1.575 con la rete, a fronte di 17 e 12 per il boosting. Per capire l'effetto sul punteggio, verifichiamo che i target siano non negativi e ricalcoliamo gli errori portando a zero solo le previsioni negative.

| Metodo | Cambiate in validazione | MAE prima → dopo | RMSE prima → dopo |
| :--- | ---: | ---: | ---: |
${evidence_bounds_rows}

Con un osservato di 5 e una previsione di meno 3, l'errore assoluto vale 8. Portando la previsione a zero diventa 5. Per ogni target non negativo vale lo stesso ragionamento, mentre le previsioni già valide restano uguali. La tabella quantifica questo effetto nella validazione. I punteggi principali del progetto usano le previsioni originali.

Fin qui abbiamo usato il periodo di sviluppo per costruire il confronto e fare i controlli. Passo la parola a Diego, che spiega che cosa troviamo applicando le impostazioni di riferimento al periodo riservato al test.

# Parte III. Risultati, limiti e risposta finale

*Voce proposta: Diego Scherzo. Mostrare prima il confronto complessivo, poi scegliere un grafico per spiegare perché la media va letta insieme alla diagnostica.*

## 10. Come abbiamo aperto il test

Grazie, Liliana. Dopo la validazione abbiamo fissato le configurazioni e siamo passati a un periodo successivo, separato dallo sviluppo. Il test copre le concentrazioni da prevedere dal primo settembre 2016 al 28 febbraio 2017. I quattro modelli del confronto, Ridge locale, Ridge di rete, boosting locale e boosting di rete, vengono riaddestrati una volta con le impostazioni di riferimento. Da quel momento in poi i parametri restano fissi. Ecco l'output di `evaluate-test`, da cui prendiamo tutti i numeri che seguono.

${evidence_holdout}

La prima previsione viene emessa il 31 agosto alle 18. L'ultimo target ammesso all'addestramento risale alle 17 dello stesso giorno. Restano 360.822 esempi osservati di addestramento. I 72 target di sviluppo fra le 18 e le 23 vengono lasciati fuori da questa stima. Questa esclusione è distinta dal conteggio delle 72 emissioni di agosto che prevedono target di settembre. Nel primo caso stiamo parlando dell'ora di una risposta potenzialmente usabile per addestrare. Nel secondo stiamo parlando dell'ora di partenza di un esempio del test.

Mentre scorrono i mesi del test, aggiorniamo gli ingressi che diventano disponibili all'ora di emissione. Per esempio, una misura locale di settembre può entrare nel ritardo zero di una previsione emessa a settembre. Quella misura era disponibile al momento in cui avremmo previsto. I coefficienti di Ridge e gli alberi del boosting restano quelli stimati prima della prima emissione del test. Questa distinzione tra aggiornare gli ingressi e aggiornare il modello è essenziale per leggere il protocollo.

Dei 52.128 candidati di test, 51.063 hanno un target osservato. I rimanenti 1.065, circa il 2,04%, hanno la riga presente e il PM₂.₅ futuro mancante. Per confrontare i modelli con la persistenza occorre anche la misura locale all'emissione. I casi comuni sono 50.435, cioè il 98,77% dei target osservati. Il codice salva le singole previsioni insieme a stazione, ora di emissione, ora del target e valore osservato. Possiamo quindi ricostruire le maschere usate per ciascun confronto.

## 11. Risposta numerica alla domanda

### 11.1 Stesso modello, diversi ingressi

Ora possiamo rispondere alla domanda iniziale. Sui 51.063 target osservati, il MAE scende con la rete da 37,49 a 35,98 per Ridge e da 34,65 a 33,60 per il boosting. In `outputs/holdout_evaluation.json` lo scarto è calcolato prima di arrotondare, quindi le riduzioni sono 1,51 e 1,04 microgrammi per metro cubo, pari al 4,04% e al 3,01%. Questi numeri vengono dalle colonne «tutti». Le colonne «comuni» servono invece per aggiungere la persistenza al confronto.

| Metodo | MAE, tutti | RMSE, tutti | MAE, comuni | RMSE, comuni |
| :--- | ---: | ---: | ---: | ---: |
${evidence_test_rows}

La risposta alla domanda iniziale è quindi che le misure di rete, riepilogate nel modo che abbiamo descritto, abbassano l'errore medio del test per entrambe le famiglie. Ridge guadagna di più dall'aggiunta in termini di Δ MAE. Il boosting con la rete è la configurazione con il MAE finale più basso. Sono due letture della stessa tabella. Una confronta il guadagno interno a un modello. L'altra confronta il livello finale degli errori tra procedure.

Nel test diminuisce anche l'RMSE di entrambi i modelli. Nel boosting passa da 58,89 a 57,42, mentre in validazione era leggermente aumentato. Sviluppo e test forniscono due riscontri su periodi diversi. Il risultato del test ci permette di dire come sono cambiati gli errori in quel periodo senza usare quei numeri per riscrivere le scelte fatte prima.

### 11.2 Confronto con la persistenza

Sui 50.435 casi comuni, la persistenza ottiene un MAE di 38,29, Ridge con la rete 35,85 e il boosting con la rete 33,49. Possiamo confrontare questi numeri direttamente perché ogni metodo è valutato sulle stesse stazioni alle stesse ore. Il boosting con la rete riduce l'errore medio assoluto di circa 4,80 rispetto alla regola che mantiene costante la misura all'emissione. In questa frase stiamo confrontando due procedure complete. I 4,80 includono quindi l'uso del modello, degli ingressi aggiuntivi locali e delle misure di rete. Il valore della rete all'interno del boosting si legge invece nel confronto fra le due versioni del boosting.

Quando esponiamo i risultati partiamo da una coppia di numeri e diciamo su quale insieme è calcolata. La tabella di tutti i target risponde alla domanda principale. Quella dei casi comuni permette di includere la regola di persistenza. La differenza fra 33,60 e 33,49 per la stessa configurazione dipende dall'insieme dei casi su cui facciamo la media. Si tratta delle stesse previsioni con due maschere di valutazione.

### 11.3 Come calcoliamo lo scarto appaiato

Come otteniamo il Δ MAE a partire dalle previsioni? Prendiamo il primo caso in `outputs/analysis/holdout_predictions.csv.gz` in cui possiamo confrontare tutti i metodi. Per ciascuno sottraiamo la stessa misura osservata. Così un residuo negativo indica una sottostima, uno positivo una sovrastima.

${evidence_test_record}

Qui Ridge locale sbaglia di 22,50 microgrammi per metro cubo e Ridge con la rete di 19,65. Il Δ dell'errore assoluto su quest'ora è circa meno 2,85. Ripetendo il calcolo e facendo la media di tutti gli scarti appaiati otteniamo il Δ MAE. È equivalente a calcolare prima i due MAE e poi sottrarli, perché le due medie usano gli stessi casi.

Nel progetto il calcolo avviene su decine di migliaia di coppie. Per studiare Dingling selezioniamo solo le coppie della stazione. Per studiare dicembre selezioniamo quelle il cui target ricade a dicembre. Per ricostruire il risultato complessivo da gruppi disgiunti, dobbiamo pesare la media di ogni gruppo con la sua numerosità. La stessa logica spiega perché un grande guadagno medio su 1.394 casi estremi può spostare meno il risultato complessivo di un guadagno modesto su decine di migliaia di ore.

Nel programma, `score_model` applica le maschere degli esempi osservati e comuni ai residui allineati. La diagnostica raggruppa poi le stesse previsioni già salvate. Quando proietto un grafico per stazione o per fascia, sto quindi mostrando un altro modo di leggere gli errori del test. I modelli e le relative previsioni sono quelli usati per il risultato complessivo.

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

Riportiamo anche R² come riscontro descrittivo. Confronta la somma degli errori quadratici del modello con quella della previsione costante pari alla media dei target del gruppo. Per il boosting con la rete vale circa 0,66 nel test. Il riferimento usato per definire R² serve a interpretare la scala del punteggio. Il riferimento operativo del nostro esperimento è invece la persistenza, che usa una misura disponibile all'emissione. Un R² di 0,66 non si legge come una percentuale di previsioni corrette.

Abbiamo verificato inoltre quante previsioni negative compaiono nel test, con `diagnose-test`.

${evidence_diagnose}

Sono 1.048 per Ridge locale, 988 per Ridge di rete, 26 per boosting locale e 21 per boosting di rete. I conteggi mostrano che il vincolo fisico resta un problema, soprattutto per Ridge. Il test ufficiale conserva gli output dei modelli così come sono stati prodotti. L'esercizio di riportare le previsioni a zero si trova nella validazione e serve a mostrare l'effetto misurato su quelle previsioni.

### 12.3 Che cosa dicono i residui

Finora abbiamo letto gli errori come medie. Per capire com'è fatto l'errore abbiamo aggiunto, con `diagnose-residuals`, una diagnostica dei residui. Usiamo la convenzione previsto meno osservato, la stessa della dispensa, quindi un residuo negativo è una sottostima. La figura usa i due modelli con le altre stazioni sui 51.063 target osservati.

![Diagnostica dei residui](../outputs/analysis/figures/residual_diagnostics.png)

**Figura 18.** Residui del test. Nei primi due pannelli, residuo contro previsione per Ridge e boosting. Nel terzo, grafico dei quantili contro una normale.

*Indicare prima il ventaglio che si apre a destra nei primi due pannelli, poi le code nel terzo.*

Nei primi due pannelli, uno per Ridge e uno per il boosting, in orizzontale c'è la previsione e in verticale il residuo. Se l'errore avesse la stessa grandezza a ogni livello, vedremmo una banda di larghezza costante attorno allo zero. Invece la nuvola si allarga verso destra: più alta è la previsione, più grande è l'errore. Si chiama eteroschedasticità. Con il boosting, la deviazione standard dei residui è circa 12 microgrammi nel quinto più basso delle previsioni e circa 98 nel più alto, quasi otto volte. In pratica non esiste un unico errore tipico. E un intervallo di previsione di larghezza fissa sarebbe sbagliato.

Il terzo pannello è un grafico dei quantili, con Ridge e boosting sovrapposti. Ordiniamo i residui e li confrontiamo con quelli che avrebbe una distribuzione normale con la stessa media e la stessa deviazione standard. Se fossero normali, i punti starebbero sulla diagonale. Al centro ci stanno, agli estremi se ne allontanano: gli errori grandi sono molto più frequenti e più grandi di quanto una normale prevederebbe, e la coda sinistra, quella delle sottostime, è più lunga.

| Modello | Residuo medio | Mediana | DS | Asimmetria | Curtosi in eccesso | R² |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${residual_rows}

La tabella lo conferma in numeri. Il residuo medio è vicino a zero, circa 0,27 per Ridge e meno 1,00 per il boosting, ma la mediana è positiva, circa 4,2 e 2,0. Significa che la maggior parte dei casi è lievemente sovrastimata e pochi casi molto sottostimati riportano la media verso zero. L'asimmetria è negativa, quindi gli errori più grandi sono sottostime. La curtosi in eccesso, che per una normale vale zero, qui è circa 11 e 12: le code sono pesanti.

Conseguenza metodologica: non usiamo test di normalità né intervalli che la presuppongono. L'incertezza la valutiamo ricampionando i giorni, come vedremo. Il MAE non richiede alcuna normalità, e per questo resta la metrica principale. Quanto all'R², vale circa 0,65 e 0,66: confronta l'errore quadratico del modello con quello di una previsione costante pari alla media. È una descrizione, non la percentuale di previsioni giuste, e il riferimento operativo del nostro esperimento resta la persistenza.

## 13. Dove cambia il guadagno

### 13.1 Da una stazione all'altra

![Δ MAE per stazione](../outputs/analysis/figures/holdout_by_station.png)

**Figura 19.** Differenza di MAE fra rete e locale per ciascuna stazione del test.

Per trovare un'eccezione alla media complessiva, guardiamo Dingling. Nel grafico il cerchio blu di Ridge cade a destra dello zero. La differenza lì è circa più 0,37 microgrammi per metro cubo. In quella stazione, quindi, la configurazione di rete peggiora leggermente il MAE di Ridge. I rombi del boosting, invece, restano a sinistra dello zero in tutti i siti osservati nel test. L'ampiezza cambia fra stazioni.

Il numero di casi accanto a ogni sito serve per capire il peso di quel risultato. Nel MAE complessivo ogni previsione ha lo stesso peso. Una stazione con più target osservati contribuisce quindi di più alla media. La lettura per sito risponde alla domanda «dove si osserva il vantaggio?» e affianca il risultato aggregato, che risponde a «in media, quanto cambia l'errore sui casi disponibili?».

### 13.2 Da un periodo all'altro

![Δ MAE nei periodi](../outputs/analysis/figures/period_variability.png)

**Figura 20.** Variazione del MAE nei blocchi di validazione e nei mesi del test.

L'ordinata è comune ai due pannelli. A sinistra ci sono i quattro blocchi di validazione e i modelli sono ristimati prima di ciascun blocco. A destra ci sono i mesi del test e i modelli rimangono fissi. In entrambi i pannelli la fascia azzurra sotto lo zero indica una riduzione del MAE. Entrambi i modelli ricadono in questa fascia in tutti i mesi di test. Le variazioni fra punti mostrano che la quantità di guadagno cambia.

![Δ MAE per mese](../outputs/analysis/figures/holdout_by_month.png)

**Figura 21.** Variazione del MAE per mese del target nel test.

Il grafico per mese rende più facile confrontare Ridge e boosting nello stesso periodo. A dicembre 2016 il rombo del boosting è più a sinistra del cerchio di Ridge. A febbraio 2017 succede l'opposto. Il modello che guadagna maggiormente dagli ingressi di rete cambia dunque da un mese all'altro. La numerosità riportata accanto ai mesi permette anche di capire quanto ciascun gruppo incide sul risultato complessivo. Questa analisi è descrittiva e fa riferimento ai mesi disponibili.

### 13.3 Durante gli episodi con concentrazioni elevate

![Δ MAE per fascia](../outputs/analysis/figures/holdout_by_band.png)

**Figura 22.** Variazione del MAE nelle fasce definite dal PM₂.₅ osservato.

Questa è la tabella di `diagnose-test` per fascia, da cui prendiamo i numeri.

| Fascia | Casi | Modello | MAE locale | MAE rete | Δ MAE | RMSE locale | RMSE rete |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${evidence_band_rows}

Per definire le fasce usiamo il novantesimo e il novantanovesimo percentile dell'addestramento finale, pari a 179 e 354 microgrammi per metro cubo. Usiamo poi il valore osservato per assegnare ogni caso del test alla sua fascia. Ci sono 42.674 casi sotto 179, 6.995 fra 179 incluso e 354 escluso e 1.394 da 354 in su. La fascia alta rappresenta circa il 2,73% dei target del test. È definita da un percentile dell'addestramento, quindi la sua frequenza nel test può essere diversa dall'uno per cento.

Nel grafico la fascia da P99 in su mostra il Δ MAE più negativo per entrambi i modelli. Quanto errore rimane dopo quel calo? Nel riepilogo di `diagnose-test` vediamo che in quella fascia Ridge passa da 152,75 a 148,63, e il boosting da 160,24 a 154,27. La rete aiuta e gli scarti medi restano molto alti.

Il boosting ha il MAE più basso sul test complessivo, mentre nella fascia alta il valore più basso è quello di Ridge con la rete. Per capire quale procedura funziona meglio dobbiamo quindi dire quale gruppo ci interessa. La fascia dipende dalla concentrazione misurata sei ore dopo. Per valutare un allarme, invece, dovremmo decidere con quali previsioni emetterlo e contare episodi rilevati, episodi mancati e falsi allarmi.

### 13.4 Perché i picchi vengono sottostimati e che cosa implica

Torniamo alla fascia da 354 in su. Il residuo medio lì è circa meno 145,5 per Ridge e meno 151,8 per il boosting, quasi uguale al MAE di quella fascia: quindi quasi tutto l'errore è sottostima sistematica. Il boosting, migliore in media, è peggiore di Ridge proprio qui. Le cause plausibili sono due, e le dichiariamo come ipotesi non verificate. La prima è la rarità di questi casi nell'addestramento. Un albero prevede la media dei casi che cadono in una foglia e non può superare i valori che ha visto. La seconda è che fra gli ingressi non c'è nessuna informazione sull'evoluzione futura del meteo, che nei picchi conta molto: un fronte di vento o la pioggia cambiano l'accumulo.

La conseguenza va detta senza giri di parole: con questi errori i modelli non sono adatti, da soli, a un sistema di allerta. E la fascia si assegna con la misura futura, che all'emissione non conosciamo. Per giudicare un allarme servirebbero una soglia, il conteggio degli episodi mancati e quello dei falsi allarmi.

Un'informazione più positiva viene dal conteggio per stazione. Aggiungere le altre stazioni riduce il MAE in 12 siti su 12 con il boosting e in 11 su 12 con Ridge. L'eccezione è Dingling, con più 0,37.

### 13.5 Perché l'errore nel test è più alto che in validazione

Una domanda che possono farci subito: perché i numeri del test, intorno a 34, sono peggiori di quelli della validazione, intorno a 24? Una risposta superficiale è «sovradattamento». I dati dicono altro: peggiora anche la persistenza, che non stima nessun parametro, da 26,60 a 38,29. Quindi è cambiato il periodo, non il modello.

| Periodo del target | Casi | Mediana | P90 | Casi ≥ 179 µg/m³ | MAE persistenza |
| :--- | ---: | ---: | ---: | ---: | ---: |
${period_shift_rows}

La validazione copre da gennaio ad agosto 2016, il test da settembre 2016 a febbraio 2017. Nel test la mediana è 58 contro 44, il P90 è 223 contro 133, e i casi sopra 179 sono il 16,4 per cento contro il 5,2. Poiché gli errori assoluti crescono con la concentrazione, come mostrano i residui, un periodo più inquinato è un periodo più difficile. Inoltre l'autunno e dicembre non compaiono mai in validazione. Questo ci obbliga a non leggere i punteggi di validazione come una stima dell'errore in autunno e inverno. E a dire che la lettura è a posteriori: non separa l'effetto della stagione da quello del particolare anno.

### 13.6 Quanto è stabile il guadagno: gli intervalli

Per sapere quanto il guadagno dipenda dai giorni osservati, abbiamo ricampionato blocchi di giorni consecutivi, tenendo insieme i due errori appaiati e lasciando i modelli fissi. Abbiamo fatto 10.000 repliche. La durata del blocco è una scelta, perché blocchi corti trattano i giorni come più indipendenti. Perciò abbiamo provato tre durate, 3, 7 e 14 giorni.

${interval_rows}

Con il blocco di sette giorni gli intervalli al 95 per cento sono da meno 1,83 a meno 1,12 per Ridge e da meno 1,56 a meno 0,56 per il boosting. Con 3 e con 14 giorni cambiano di poco. In tutti i casi stanno sotto lo zero: nel periodo del test il segno del guadagno non dipende da pochi giorni. Ma questi intervalli non includono l'incertezza dovuta alla stima dei modelli, che sono fissi, né quella verso altri anni o altre stazioni. Dicono che il guadagno è stabile nei giorni osservati, non che sarà uguale il prossimo inverno.

## 14. Limiti, riproducibilità e chiusura

### 14.1 Entro quali condizioni vale il risultato

Le conclusioni riguardano il periodo osservato, le dodici stazioni della rete, l'orizzonte di sei ore, i due modelli e il modo in cui abbiamo riassunto le misure esterne. Per valutare un sito nuovo servirebbe tenere fuori una stazione dall'addestramento e ricostruire il confronto per quel sito. Per studiare, per esempio, un orizzonte di dodici ore, dovremmo ricostruire i target, i confini temporali e le procedure di valutazione.

Inoltre l'errore si calcola sulle ore con misura futura osservata. Abbiamo mostrato che le assenze possono concentrarsi in gruppi e sequenze. Se l'assenza del target fosse più frequente in certe condizioni, l'errore osservato potrebbe rappresentare meno bene quelle condizioni. Questa è una ragione per riportare quanti casi sono esclusi insieme agli errori, soprattutto quando si confrontano sottogruppi.

Il protocollo assume che le misure dell'ora di emissione siano già consultabili. In un sistema reale bisognerebbe misurare eventuali ritardi e ripetere la valutazione usando solo i dati che arrivano in tempo. Un'altra distinzione riguarda la causalità. Stazioni che si muovono insieme possono condividere meteo o altri fenomeni. L'esperimento valuta se i loro dati aiutano a prevedere, all'interno di un confronto controllato di ingressi. Per attribuire un effetto fisico a una stazione o spiegare il trasporto degli inquinanti occorrerebbe un disegno diverso.

### 14.2 Associazione, capacità predittiva, causalità

Concludiamo distinguendo tre affermazioni che spesso si confondono. La prima è l'associazione: le stazioni hanno concentrazioni fortemente correlate, e questo è un fatto osservato nei dati. La seconda è la capacità predittiva: conoscere le altre stazioni all'ora di emissione riduce l'errore di previsione, in validazione e nel test, e questo è ciò che il nostro esperimento misura. La terza è la causalità, e quella non l'abbiamo dimostrata. Non possiamo dire che le concentrazioni di una stazione causino quelle di un'altra, né che si tratti di trasporto di inquinanti, perché meteo e fonti comuni possono produrre lo stesso segnale. E non possiamo dire che cosa succederebbe intervenendo sulle emissioni. Inoltre il guadagno è piccolo rispetto all'errore che resta: gli intervalli sostengono il suo segno, non la sua utilità operativa.

Riassumiamo anche i limiti, perché li abbiamo incontrati lungo tutto il percorso. C'è un solo periodo di test, di un autunno e un inverno. La validazione non contiene l'autunno e dicembre. Nel test manca la misura futura nel 2,04 per cento dei candidati, e se mancasse più spesso nei picchi gli errori sarebbero distorti. Non conosciamo le cause delle assenze e non possiamo assumere che siano casuali. Le stazioni sono le stesse in addestramento e in test, quindi non valutiamo una stazione nuova. Assumiamo che le misure all'ora di emissione siano disponibili senza ritardi. I picchi li abbiamo tenuti perché sostenuti dalle misure vicine, ma alcune misure molto alte restano senza sostegno e non sono verificate con una fonte indipendente. I ritardi sono stati fissati prima dell'analisi: l'autocorrelazione non mostra un picco a 24 ore e non abbiamo confrontato altre combinazioni. La ricerca degli iperparametri è limitata, non c'è meteo previsto fra gli ingressi, i modelli non sono aggiornati nei sei mesi di test e gli altri inquinanti non sono stati usati. E i dati sono di Pechino fra il 2013 e il 2017.

### 14.3 Come si può ricostruire quello che abbiamo appena mostrato

Il progetto è scritto in Python. Abbiamo separato il caricamento dei dati, i controlli, la costruzione dei target, quella degli ingressi, la validazione e il test. Le date, i ritardi e gli iperparametri sono nel file di configurazione. Il file di lock registra l'ambiente gestito da uv. L'impronta dell'archivio documenta il dato grezzo letto dagli script.

Nel codice dei target possiamo seguire l'associazione esatta fra stazione, emissione e misura futura. Nelle maschere di validazione si vede il controllo che esclude i target futuri al momento dell'addestramento. Nel test, la funzione di valutazione usa le stesse maschere per le due versioni di ciascun modello. Gli output salvati conservano i risultati e le previsioni da cui derivano le tabelle e i grafici. Se il professore ci chiede da dove viene il meno 1,51, possiamo partire dalle coppie di errori assoluti e ricalcolarne la differenza media.

Rispetto alla prima stesura, la sequenza comprende altri due comandi. `tune-models` esegue la ricerca degli iperparametri sulla validazione e salva `outputs/analysis/hyperparameter_search.json`. `diagnose-residuals` calcola la diagnostica dei residui del test e salva `outputs/analysis/residual_diagnostics.json`. Gli addestramenti usano gli stessi semi, e la relazione compatta legge entrambi i file per le figure sette e nove. Anche `analyze-data` produce ora autocorrelazione, matrice di correlazione tra le feature, cardinalità e controlli sui valori estremi, tutti nello stesso file `development_diagnostics.json`.

Se dobbiamo mostrare una sequenza di esecuzione, partiamo dal controllo dello ZIP e dal riepilogo di qualità. Mostriamo poi come i target e gli ingressi vengono costruiti sotto le regole temporali. Il passo successivo è la validazione di persistenza, Ridge e boosting. Il test produce il riepilogo generale e la diagnostica conserva i dati con cui realizziamo i grafici. L'ultimo comando legge quegli output per impaginare la relazione. Questa separazione consente di ripetere l'analisi quando cambia una scelta sperimentale e di rivedere il testo senza dover addestrare di nuovo i modelli.

### 14.4 Qual è il passo successivo più vicino alla domanda

Se dovessimo proseguire questo lavoro, partirei dalla disponibilità all'emissione. Abbiamo visto che la mediana delle altre stazioni aggiunge gran parte del vantaggio nello sviluppo. Prima di proporla in un'applicazione dovremmo verificare quante misure di rete sono davvero disponibili nell'ora in cui si vuole prevedere. Possiamo registrare, per ogni centralina, il tempo fra la misura e il momento in cui diventa utilizzabile. Poi ricostruiamo gli stessi ingressi rispettando quegli orari e confrontiamo di nuovo rete e locale sugli stessi esempi.

Possiamo anche formulare una seconda domanda, più vicina all'uso in caso di picco. Se l'obiettivo è preparare un avviso, serve concordare prima che cosa conta come episodio e qual è il costo di un episodio mancato rispetto a un falso allarme. Si possono quindi confrontare la regola di persistenza e i modelli usando la stessa soglia sugli stessi casi futuri. L'analisi per fasce ci ha indicato dove concentrarci e il disegno successivo permetterebbe di valutare direttamente la qualità delle decisioni.

In entrambi gli sviluppi conserveremmo il principio su cui si regge il nostro esperimento. Prima definiamo il compito e le informazioni ammissibili. Poi applichiamo a tutti i metodi gli stessi istanti e la stessa metrica. Il risultato del progetto è interpretabile proprio perché sappiamo quale cambiamento degli ingressi stavamo misurando.

### 14.5 Conclusione da pronunciare

Per concludere, siamo partiti da una domanda precisa. A sei ore, la conoscenza delle altre stazioni ci aiuta a prevedere il PM₂.₅ della stazione che stiamo osservando? Sul periodo di test la risposta è favorevole per entrambi i modelli. A parità di casi, il MAE scende di 1,51 microgrammi per metro cubo in Ridge e di 1,04 nel boosting. La mediana di rete spiega gran parte del vantaggio osservato nei confronti di validazione. Nel test vediamo anche che il beneficio cambia tra stazioni, mesi e livelli di concentrazione.

Il risultato applicativo va letto insieme agli errori rimasti. In particolare, durante gli episodi più intensi il guadagno relativo al confronto con il modello locale convive con scarti assoluti ancora grandi. Il nostro studio documenta quindi il valore predittivo di queste misure nella rete di Pechino e indica che credibilità operativa e qualità durante i picchi richiedono verifiche dedicate. Grazie.

# Domande del professore e risposte da provare

Questa parte serve a prepararsi alle interruzioni durante la discussione. Per ogni risposta conviene partire dal principio e chiudere con un esempio o un numero del progetto. Anche chi espone i risultati dovrebbe poter spiegare il preprocessing e chi introduce i dati dovrebbe saper interpretare il test.

## Domanda, dati e costruzione del problema

### Perché è un problema di regressione? Come diventerebbe una classificazione?

Prevediamo direttamente la concentrazione di PM₂.₅ in microgrammi per metro cubo. L'uscita è continua. Se volessimo prevedere l'evento «concentrazione sopra una soglia», potremmo definire un'etichetta binaria e valutare quanto bene distinguiamo le ore sopra soglia. Un'altra possibilità sarebbe applicare una soglia alla previsione di regressione e misurare gli allarmi ottenuti. In entrambi i casi cambierebbero l'obiettivo della valutazione e le metriche da presentare.

### Perché le altre stazioni dovrebbero servire se sono già correlate con quella locale?

Una correlazione alta significa che le misure tendono a muoversi insieme. Può lasciare ancora uno scarto informativo quando conosciamo gli ingressi locali. Per esempio, un innalzamento diffuso nella rete può accompagnare una situazione diversa da un innalzamento isolato. Se il modello locale cattura già tutto il segnale utile, il MAE con la rete può restare uguale o aumentare. Abbiamo quindi stimato il contributo sullo stesso compito futuro e sugli stessi esempi. Dingling con Ridge mostra che un peggioramento locale è possibile anche con un risultato complessivo favorevole.

### Perché conservare l'archivio e fare un controllo sulle chiavi?

L'archivio ci dà il punto di partenza riproducibile, perciò lo conserviamo e ne verifichiamo la corrispondenza byte per byte tramite l'impronta. Un controllo sulle chiavi ci permette poi di verificare che ogni stazione abbia esattamente la riga attesa per ciascuna ora. Se avessimo 100 righe, una duplicata e una mancante, il totale sarebbe comunque 100. Il conteggio delle coppie attese e presenti mostra invece la differenza. L'ispezione dei campi mancanti è successiva perché riguarda misure interne alle righe.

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

Gli ingressi e il target hanno ruoli diversi. Quando un ingresso manca, Ridge può usare la mediana appresa sul train e il boosting può gestire quel caso nativamente. La presenza di un target davvero misurato è invece necessaria per addestrare o misurare l'errore. Se manca la risposta, contiamo ed escludiamo quel singolo esempio dai calcoli che richiedono la risposta. Nel test questo riguarda 1.065 esempi. La chiave stazione e ora rimane documentata e possono essere valutati altri esempi dello stesso giorno.

### Come avete scelto i ritardi e perché non avete usato gli altri inquinanti?

Abbiamo scelto una storia locale compatta, con misura corrente, passato recente e misura alla stessa ora del giorno precedente. In questo modo è più semplice interpretare l'aggiunta delle tre colonne di rete. I ritardi li avevamo fissati prima. L'autocorrelazione li sostiene per 1 e 6 ore, ma a 24 ore non mostra un picco, quindi il ritardo 24 resta un'ipotesi non verificata. Il dataset include altri inquinanti. Potremmo aggiungerli a entrambe le configurazioni e ripetere il confronto cronologico per vedere se il contributo marginale della rete cambia. I risultati che presentiamo si riferiscono agli ingressi effettivamente provati.

### Che differenza c'è fra mediana, IQR e conteggio?

Se ho molte misure delle altre stazioni, la mediana mi dà un valore centrale che risente meno di una singola misura estrema rispetto alla media. La differenza fra terzo e primo quartile descrive la dispersione della metà centrale. Il conteggio dice quante misure erano disponibili. Anche quando due ore hanno la stessa mediana, possono differire perché i valori sono molto dispersi oppure perché contribuiscono poche stazioni. Nel confronto incrementale la mediana produce la parte più grande del guadagno osservato.

## Validazione, modelli e metriche

### Perché usare un confine prima dell'emissione?

Per addestrare una regressione devo conoscere le risposte degli esempi di train. Le 23 del 31 agosto precedono il primo target del test, che è a mezzanotte. Però sono successive alla nostra prima previsione delle 18. Usare a quell'ora la concentrazione delle 23 come risposta di addestramento incorporerebbe un'informazione ancora futura. Ecco perché nel test l'ultimo target ammesso è delle 17. Lo stesso criterio vale quando prepariamo ogni blocco di validazione.

### Le misure del test possono entrare nei ritardi?

Sì, purché siano disponibili quando emettiamo la relativa previsione. Una previsione fatta il 10 ottobre può usare un PM₂.₅ misurato il 9 ottobre come ritardo di 24 ore. In quel momento il valore è nel passato. Il modello non viene riaddestrato su ottobre e la previsione del 10 ottobre può dipendere dagli ingressi osservati fino a quel momento. Il vincolo temporale riguarda ciò che avremmo effettivamente saputo al momento della previsione.

### Perché calcolare mediana e standardizzazione dentro il train?

I valori di mediana, media e deviazione standard sono quantità stimate dai dati. Calcolarle prima di separare i periodi farebbe dipendere la trasformazione da osservazioni future. Le stimiamo sul train di ciascun blocco e applichiamo la trasformazione già stimata alla validazione. Consente anche di evitare che il confronto venga influenzato da scale diverse. Penalizzare allo stesso modo un coefficiente legato a una variabile in hPa e uno legato a una variabile in °C, senza tenere conto delle scale, renderebbe la penalizzazione dipendente dalle unità.

### Che cosa succede ad α quando cresce? Perché avete usato il valore 1?

Nell'obiettivo di Ridge, α moltiplica la penalità quadratica. Aumentare α rende generalmente meno conveniente stimare coefficienti grandi. Se la penalità è molto forte, il modello può rinunciare anche a variazioni utili spiegate dagli ingressi. α pari a uno è il riferimento dichiarato prima del confronto e usato in entrambe le versioni. Abbiamo poi provato sette valori, da 0,01 a 10.000, sui blocchi di validazione. Il MAE è piatto fino ad α uguale a 100, con differenze sotto il millesimo di microgrammo, e peggiora di circa 0,20 solo a 10.000. Quindi con questi ingressi il valore di α non è critico e il risultato non dipende da quella scelta.

### Che differenza c'è fra aumentare il numero di alberi e aumentare le foglie?

Un albero con più foglie può descrivere più regioni degli ingressi a ogni correzione. Con più iterazioni si possono aggiungere più correzioni in sequenza. Il tasso di apprendimento stabilisce quanto pesa ogni nuova correzione. Questi parametri cambiano la capacità della procedura di adattarsi ai dati. Nel progetto abbiamo fatto variare congiuntamente tasso di apprendimento, foglie e iterazioni, con 63 combinazioni sui blocchi di validazione. Il tasso e le iterazioni si compensano: con un tasso più basso servono più alberi. Il minimo di validazione a tasso 0,1 e 31 foglie sta a 100 iterazioni, e oltre quel punto l'errore di addestramento continua a scendere mentre quello di validazione risale.

### Perché il boosting può essere addestrato con perdita quadratica e valutato con il MAE?

La perdita di addestramento definisce il problema che il modello ottimizza quando impara. La metrica di valutazione definisce come misuriamo l'errore sui dati successivi. La perdita quadratica è quella usata dai due modelli nel fit. Il MAE mette in primo piano la distanza media in unità di concentrazione, utile per rispondere alla domanda che ci siamo posti. L'RMSE mostra in parallelo l'effetto degli scarti quadrati. Valutare con entrambe ci permette di vedere, come in validazione per il boosting, quando i due indicatori si muovono in direzioni diverse.

### Perché solo Ridge e boosting? Non potevate usare anche foresta casuale, k vicini o reti neurali?

Potevamo, e lo diciamo apertamente. La nostra domanda riguarda l'effetto degli ingressi a parità di modello, quindi abbiamo scelto due famiglie con ipotesi diverse: Ridge, lineare e leggibile, adatto a ingressi correlati, e il boosting, che rappresenta soglie e interazioni e gestisce i valori mancanti. Se il vantaggio compare in entrambe, non dipende da una sola famiglia. La foresta casuale è fatta di alberi come il boosting e darebbe una conferma più che un'ipotesi nuova. I k vicini dipendono dalla scala e sono costosi con centinaia di migliaia di righe. La SVR con kernel ha un costo che cresce con le righe. Le reti neurali su dati tabellari richiedono più messa a punto e sono meno leggibili. Non abbiamo però confrontato empiricamente questi modelli: è un limite, e una foresta casuale sarebbe un controllo di robustezza semplice da aggiungere.

### A che serve una baseline con un punteggio accanto a ogni modello?

La persistenza risponde alla stessa domanda di previsione usando la misura di partenza. Serve per sapere quanto errore si può ottenere con una regola semplice, già coerente con la natura oraria del problema. È valutabile solo quando ci sono sia la misura all'emissione sia quella futura. Per dire che il boosting di rete ha un MAE di 33,49 contro 38,29 della persistenza, uso i 50.435 casi comuni. Per dire che il boosting trae vantaggio dalle colonne di rete uso il confronto tra le due sue versioni sugli stessi target osservati.

## Interpretazione del test e possibili estensioni

### Il miglior modello è sempre il boosting con le altre stazioni?

Nel test complessivo ha il MAE più basso, 33,60 sui 51.063 casi. Quando la domanda riguarda concentrazioni da 354 in su, il MAE di Ridge con le altre stazioni è 148,63 contro 154,27 del boosting di rete. Il modello da preferire dipende dalla popolazione di casi e dalla metrica che ci interessano. Il dato complessivo è adatto alla domanda sul test intero e la diagnostica per fascia è adatta alla domanda sugli episodi intensi.

### Come leggiamo un miglioramento di un microgrammo per metro cubo?

È una riduzione dell'errore assoluto medio sulle coppie di previsioni dello stesso target. Per il boosting il valore è circa 1,04, pari al 3,01% del MAE locale. Il guadagno medio va valutato accanto al livello dell'errore residuo e alla sua distribuzione. Per un impiego pratico servirebbe specificare quale beneficio ci aspettiamo a fronte dei costi di acquisizione delle misure di rete e quale errore sarebbe accettabile, soprattutto vicino a una soglia di intervento.

### Quanto è stabile il risultato?

Abbiamo visto riduzioni del MAE in tutti i blocchi di validazione e in tutti i mesi di test, con differenze di intensità. Per approfondire la variabilità, il progetto ricampiona blocchi di giorni consecutivi mantenendo insieme, per ogni caso, i due errori appaiati.

${evidence_uncertainty}

Il controllo riguarda il ricampionamento del test osservato. Gli intervalli con blocchi da 3, 7 e 14 giorni stanno tutti sotto lo zero, e quindi il segno del guadagno non dipende da pochi giorni. Non includono l'incertezza dovuta alla stima dei modelli né quella verso altri periodi.

### Perché non cambiare il modello quando vedete che alcune previsioni sono negative?

Nel progetto abbiamo verificato prima il problema e poi calcolato l'effetto della correzione nello sviluppo. L'azzeramento delle sole previsioni negative è compatibile con target non negativi e migliora o lascia invariato il loro errore assoluto e quadratico. Un sistema che adotta quella regola la può fissare come parte della procedura prima di una valutazione futura. I risultati presentati qui conservano la convenzione sperimentale di valutare le previsioni originali e affiancarle al controllo sulle previsioni negative.

### Che cosa fareste per studiare una nuova stazione o un uso in tempo reale?

Per una stazione nuova separerei quel sito dall'addestramento e manterrei anche l'ordine temporale. Verificherei quali informazioni locali sono disponibili e definirei di nuovo le misure di rete rispetto al sito escluso. Per un uso in tempo reale misurerei il ritardo con cui arrivano le rilevazioni e ricostruirei gli ingressi usando gli orari di disponibilità effettiva. Se l'obiettivo è un avviso, fisserei una soglia e valuterei l'allarme rispetto agli episodi poi osservati. Sono domande diverse dalla stima del MAE a sei ore nelle stazioni già note.

### Una fascia definita dal P99 contiene per forza l'uno per cento del test?

Il P99 è stato stimato sulle concentrazioni future del train finale. Abbiamo fissato la soglia al valore 354 e classificato come appartenenti alla fascia alta tutti i target di test pari o superiori a quel valore. Anche a parità di distribuzione, con misure ripetute esattamente sulla soglia la quota può cambiare per via del criterio di inclusione. Nel nostro test abbiamo 1.394 casi su 51.063, circa il 2,73%. Questa è la quota osservata per una soglia fissa definita in addestramento.

### Il vantaggio può dipendere solo dal numero di centraline disponibili?

Il conteggio indica le misure disponibili e può portare informazione sulle condizioni in cui è stato calcolato il riepilogo. Nella verifica incrementale abbiamo isolato la sola mediana e poi aggiunto insieme IQR e conteggio. Vediamo che gran parte del guadagno compare già con la mediana. Se volessimo misurare il contributo del solo conteggio, dovremmo aggiungerlo o rimuoverlo in un confronto dedicato, mantenendo fisse le altre colonne. Il grafico già disponibile mostra il contributo congiunto del secondo passaggio.

### Dove si vede l'uso dell'IA e come difendete la correttezza dei risultati?

La relazione dichiara che l'IA generativa ha supportato sviluppo e verifica del codice, approfondimento metodologico e redazione. Per spiegare ogni risultato possiamo risalire al passaggio che lo produce. Per esempio, per verificare il confine temporale mostriamo la costruzione delle maschere e le prime date registrate. Per il Δ MAE mostriamo le concentrazioni osservate, le previsioni appaiate e la formula che aggrega le differenze degli errori. La discussione del progetto consiste anche nel saper ricostruire questi passaggi e indicare le condizioni sotto cui il risultato ha senso.

## Ricerca degli iperparametri, residui e interpretazione

### Perché non avete ottimizzato gli iperparametri prima del confronto?

Lo abbiamo fatto, ma dopo, come controllo. Volevamo che le due configurazioni usassero impostazioni identiche, per attribuire le differenze agli ingressi e non a quanto era stato ottimizzato ciascun modello. Poi abbiamo cercato su 63 combinazioni, solo sulla validazione. La migliore riduce il MAE di validazione di 0,09 con la rete, circa lo 0,4 per cento, ed è una stima ottimistica perché è la migliore di molte prove. Abbiamo quindi mantenuto le impostazioni iniziali e non abbiamo ripetuto il test.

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
