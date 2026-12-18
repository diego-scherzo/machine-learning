# Parte I. Dal problema ai dati

*Chiara Matarazzo. Per la presentazione segui i passaggi «Da dire». Le spiegazioni, i risultati completi e i grafici accanto a ciascun passaggio servono per prepararsi e rispondere alle domande.*

## 1. Che cosa vogliamo prevedere

**Da dire.** Partiamo dal motivo. L’Organizzazione mondiale della sanità indica il particolato fine come causa di malattie cardiovascolari, respiratorie e tumori. Immaginiamo chi organizza le attività all’aperto di una scuola vicino a una centralina di Pechino. Alle otto del mattino deve decidere se confermare l’attività delle due del pomeriggio. La centralina dice quanto PM₂.₅ c’è adesso, a noi serve sapere quanto ce ne sarà fra sei ore.

Il PM₂.₅ è il particolato con diametro aerodinamico fino a 2,5 micrometri, e la sua concentrazione si misura in microgrammi per metro cubo (µg/m³). Lo scenario orienta lo studio e non descrive un servizio esistente. Sei ore lasciano il tempo di controllare il segnale, avvisare e spostare l’attività. Gli errori possibili sono due: un superamento non segnalato lascia le persone esposte, un falso allarme fa rinunciare senza motivo. Assumiamo che le misure dell’ora di emissione siano già disponibili; il dataset non registra quando sono state pubblicate.

**Da dire.** Abbiamo quattro domande. Le misure delle altre centraline migliorano la previsione rispetto a storia locale, meteo e calendario? Succede con modelli diversi? Riusciamo ad anticipare i superamenti, e con quanti falsi allarmi? E dove il modello sbaglia di più?

Chiamiamo *t* l’ora in cui facciamo la previsione e *t* + 6 l’ora della misura futura. È un problema di **regressione** perché la risposta è una concentrazione numerica. L’apprendimento è **supervisionato** perché per gli esempi di addestramento abbiniamo agli ingressi la concentrazione poi misurata. I dati sono dodici serie orarie in parallelo, che trasformiamo in una tabella con un esempio per stazione e ora. Un solo modello serve tutte le stazioni. Le righe vicine nel tempo si somigliano, quindi la valutazione rispetta l’ordine cronologico. L’obiettivo è prevedere, non stabilire le cause.

**Da dire.** Oltre a stimare quanti microgrammi ci saranno, vogliamo capire se possiamo prevedere che la concentrazione sarà elevata. Fissiamo una soglia e distinguiamo due risposte, superamento oppure no. Questo è un problema di **classificazione**. Valutiamo che cosa accadrebbe simulando delle segnalazioni sulle misure storiche.

I risultati servono ad avere una stima per stazione con il suo errore, a contare superamenti intercettati e falsi allarmi, a sapere quanto aiutano le altre stazioni e a segnalare problemi nei dati della rete.

## 2. Da quali dati partiamo

**Da dire.** Usiamo quattro anni di misure orarie di dodici stazioni di Pechino. Prima di fare previsioni abbiamo controllato che ogni stazione avesse una riga per ogni ora del calendario. La distinzione è importante. Una riga può esserci anche quando la misura del PM₂.₅ manca.

Il dataset *Beijing Multi-Site Air Quality*, pubblicato da UCI, contiene dodici CSV, uno per stazione, dal 1° marzo 2013 al 28 febbraio 2017. Oltre al PM₂.₅ ci sono altri inquinanti e le misure della stazione meteorologica più vicina. La prima riga mostra com’è fatto un record.

${evidence_source_row}

| Variabili | Significato e unità | Ruolo |
| :--- | :--- | :--- |
| year, month, day, hour, station | Tempo e sito | Chiave; mese e ora sono ingressi |
| `PM2.5` | Particolato fine, µg/m³ | Target, ritardi e componenti delle altre stazioni |
| PM10, SO2, NO2, CO, O3 | Altri inquinanti, µg/m³ | Non usati come ingressi |
| TEMP, DEWP, PRES, RAIN | Temperatura e punto di rugiada in °C, pressione in hPa, pioggia in mm | Ingressi |
| wd, WSPM | Direzione del vento e velocità in m/s | Ingressi |

Un’osservazione è una stazione in un’ora. Secondo la documentazione UCI, l’aria è misurata dal centro di monitoraggio ambientale di Pechino e il meteo viene dalla stazione meteorologica più vicina a ogni sito. Gli altri inquinanti restano fuori per isolare il contributo delle altre stazioni; non abbiamo verificato se ridurrebbero l’errore.

Ad Aotizhongxin, alla mezzanotte del 1° marzo 2013, il PM₂.₅ è 4 µg/m³, la temperatura è −0,7 °C e il vento viene da nord-nordovest. Il caricatore legge tutti i file dall’archivio e restituisce il riepilogo seguente.

${evidence_overview}

Ci sono 420.768 righe e 18 colonne. Il totale da solo potrebbe nascondere un’ora saltata e un’altra ripetuta. Il codice costruisce quindi un calendario atteso e confronta le ore una per una, separatamente per ogni stazione.

${evidence_station_hours}

Per tutti i siti coincidono ore attese e ore osservate. Duplicati, ore assenti e ore fuori calendario sono a zero. Il controllo successivo riguarda il contenuto delle celle. La colonna `NA` conta le misure registrate come mancanti e `Blank` conta le celle vuote.

${evidence_missing_columns}

Le assenze sono tutte indicate da `NA`. Per il PM₂.₅ ne contiamo 8.739, circa il 2,08% delle righe. Questo conteggio riguarda l’intero archivio. Per capire come si distribuiscono le assenze nell’analisi usiamo il periodo di sviluppo.

## 3. Come separiamo passato e futuro

**Da dire.** Abbiamo lasciato gli ultimi sei mesi come test. Nello sviluppo costruiamo il confronto e controlliamo le impostazioni. Nel test misuriamo l’errore su un periodo successivo. Mescolare a caso le righe farebbe perdere questa sequenza. Due ore adiacenti si somigliano e la valutazione potrebbe diventare più facile di una previsione reale.

${evidence_split}

Lo sviluppo comprende le misure da marzo 2013 ad agosto 2016, il test da settembre 2016 a febbraio 2017. Accantonare l’ultimo periodo è un **hold-out cronologico**. Il test copre le stesse dodici stazioni e sei mesi senza l’estate. I risultati riguardano perciò la previsione futura in quei siti e in quel periodo. La sezione 8 spiega come applichiamo lo stesso principio all’interno dello sviluppo.

### 3.1 Il report di qualità dei dati

**Da dire.** Prima di modellare facciamo una scheda di ogni variabile: quante misure ha, quante mancano, quanti valori diversi assume e come si distribuisce. Si chiama Data Quality Report, e lo calcoliamo sul solo sviluppo.

${evidence_dqr_numeric}

${evidence_dqr_categorical}

`Miss%` è la quota di mancanti e `Card.` la **cardinalità**, cioè il numero di valori diversi. Le assenze restano sotto il 6%, con il massimo per il CO. Negli inquinanti la media supera la mediana, perché poche ore molto alte allungano la coda. Il CO ha solo 132 valori distinti, quindi è registrato in modo più grossolano. La direzione del vento ha sedici categorie senza una prevalente. Nessuna variabile è costante.

### 3.2 Dove si concentrano le misure mancanti

${evidence_dev_missing}

![Mappa delle misure mancanti](../outputs/analysis/figures/station_missingness.png)

**Figura 1.** Quota di PM₂.₅ mancante per stazione e mese nello sviluppo.

Le 7.674 misure mancanti dello sviluppo sono distribuite in modo disomogeneo. Ogni cella del grafico mostra la quota di ore senza misura in un sito e in un mese. Ad Aotizhongxin, a dicembre 2014, ne mancano 357 su 744, quasi una su due. La media complessiva nasconde interruzioni concentrate.

**Da dire.** Guardate questa cella della mappa. In quel mese, ad Aotizhongxin, manca quasi una misura su due. Se manca un ingresso possiamo ancora fare una previsione, usando il trattamento previsto dal modello. Se manca la misura delle due del pomeriggio, la previsione si può produrre ma su quel caso non abbiamo una risposta con cui giudicarla.

### 3.3 Quanto durano le interruzioni

${evidence_runs}

![Sequenze mancanti per durata](../outputs/analysis/figures/missing_runs.png)

**Figura 2.** Numero di sequenze di ore mancanti, a sinistra, e ore totali coperte, a destra.

Un’interruzione è una sequenza di ore consecutive senza misura nella stessa stazione. Quelle di un’ora sono le più frequenti, 1.459. Le 39 interruzioni di almeno un giorno coprono 2.410 ore. Sommando anche quelle tra 6 e 23 ore si arriva a 4.085 ore, il 53% delle assenze nello sviluppo. La più lunga, ad Aotizhongxin, dura 343 ore. In un’interruzione lunga possono mancare contemporaneamente più misure della storia recente che vorremmo usare per prevedere.

### 3.4 I valori che non tornano

${evidence_consistency}

**Da dire.** Un valore presente può comunque essere sbagliato. Il PM₂.₅ è una parte del PM₁₀, quindi non dovrebbe superarlo, e invece succede nel 5,86% delle ore. La causa non è documentata: lo teniamo presente come incertezza della misura. Due coppie di stazioni hanno il meteo identico, quindi l’informazione meteorologica indipendente è meno di quanto sembri. Ci sono poi poche sequenze di valori costanti e il CO ripete 43 volte il valore 10.000, forse un limite di registrazione, da verificare.

### 3.5 Come trattiamo i problemi e quali limiti restano

Le concentrazioni mancanti si accumulano in certi siti e mesi, e i dati lasciano aperte le cause. La distinzione pratica è tra **ingresso** e **target**. Un ingresso mancante prende la mediana di addestramento in Ridge, k-NN e logistica, mentre foresta e boosting lo gestiscono da soli; il vento mancante diventa una categoria. Con il target mancante perdiamo la risposta da imparare o da usare per misurare l’errore, quindi l’esempio resta fuori. I picchi e i valori sospetti si conservano.

**Da dire.** Il dataset ha limiti che nessun trattamento corregge. Sono dodici siti di una sola città fra 2013 e 2017. Mancano le sorgenti di emissione, il traffico, le previsioni del meteo e l’ora in cui le misure sono state pubblicate. Il test copre un solo autunno-inverno.

## 4. Come costruiamo la risposta a sei ore

${evidence_targets}

**Da dire.** Per ogni ora di emissione cerchiamo, nella stessa stazione, la misura all’ora esatta *t* + 6. Per esempio, una previsione emessa il 31 agosto alle 18 riguarda la mezzanotte del 1° settembre. Quel caso appartiene al test perché la misura che vogliamo prevedere è di settembre, anche se gli ingressi sono di agosto.

Il programma usa stazione e data con ora come chiave, così l’associazione conserva il significato di «sei ore» anche nel caso in cui una riga manchi. Dalle 368.640 righe di agosto 2016 o precedenti, 72 emissioni hanno un target a settembre. Nello sviluppo restano 368.568 candidati, di cui 360.894 con risposta misurata. Le ultime 72 emissioni di febbraio 2017 hanno invece il target oltre il calendario dell’archivio. I conteggi e gli stati del target vengono da `build-targets` e da `outputs/development_targets.json`.

## 5. Che cosa ci dicono le misure nello sviluppo

### 5.1 Il livello tipico e gli episodi alti

${evidence_exploration}

![PM₂.₅ per mese](../outputs/pm25_exploration.png)

**Figura 3.** Mediana e 90° percentile mensile del PM₂.₅ nello sviluppo.

**Da dire.** I mesi possono essere molto diversi. La mediana descrive il livello centrale e il 90° percentile indica fino a dove arriva circa il 90% delle misure. Nel grafico i due valori cambiano durante l’anno. Perciò misuriamo l’errore su più periodi e, alla fine, guardiamo a parte gli episodi più intensi.

Sulle 360.966 misure osservate nello sviluppo, la mediana è 55 µg/m³ e il 90° percentile è 179 µg/m³. Guardando il singolo mese, a dicembre 2015 il 90° percentile arriva a 365 µg/m³. Le statistiche mensili descrivono le misure disponibili, prima di selezionare le righe di previsione.

${evidence_target}

![Target e quota di superamenti](../outputs/analysis/figures/target_balance.png)

**Figura 4.** Target con la soglia e quota di superamenti per mese, ora e stazione.

La soglia è il P90 dei target di sviluppo, 179 µg/m³, e l’evento è «fra sei ore saremo almeno a quel livello». La distribuzione è molto asimmetrica: media 78,1 e mediana 55,0.

**Da dire.** Il superamento è un caso raro, uno ogni dieci. Se rispondessimo sempre «no» avremmo ragione nel 90% dei casi senza avvisare mai: per questo guardiamo quanti eventi troviamo e quante segnalazioni sono giuste. La rarità poi cambia con il mese, dall’1% di agosto al 19% di ottobre. E il 35% dei superamenti parte da un valore ancora sotto soglia: guardare solo l’ultima misura non basta.

Gli episodi, cioè le ore consecutive sopra soglia in una stazione, durano in mediana quattro ore, meno delle sei dell’orizzonte. Tra le stazioni la quota va dal 7,5% di Dingling all’11,6% di Dongsi.

### 5.2 Come si distribuiscono le misure

![Istogrammi delle misure](../outputs/analysis/figures/development_histograms.png)

**Figura 5.** Distribuzioni degli ingressi numerici e del target nello sviluppo. Frequenze in scala logaritmica.

L’istogramma conta quante misure cadono in ciascun intervallo. La scala logaritmica rende visibili anche i casi rari. Per il PM₂.₅ la coda si allunga verso destra, con pochi valori molto alti. Le precipitazioni si concentrano vicino a zero.

${evidence_stations}

![Boxplot delle stazioni](../outputs/analysis/figures/station_boxplots.png)

**Figura 6.** Distribuzione del PM₂.₅ per stazione nello sviluppo.

Nel boxplot la tacca è la mediana e la scatola contiene il 50% centrale delle misure. Dingling ha una mediana di 41 µg/m³ e una scatola più stretta di Dongsi, dove la mediana è 60. I punti esterni ai baffi sono omessi dal disegno per leggibilità e restano nelle analisi. Nella tabella, `Mean r` è la media delle correlazioni di ciascun sito con gli altri undici.

### 5.3 Vento, pioggia e superamenti

${evidence_wind}

${evidence_conditions}

![Vento e superamenti](../outputs/analysis/figures/wind_frequencies.png)

**Figura 7.** In alto, frequenza delle direzioni del vento. In basso, superamenti sei ore dopo per direzione e velocità.

Il grafico in alto conta le categorie; per esempio NE compare 34.581 volte, e a parte ci sono le 812 direzioni mancanti. Assegnare numeri alle sigle introdurrebbe un ordine che non esiste, quindi il vento entra come variabile categorica.

**Da dire.** Le frequenze da sole non dicono se il vento conta. Abbiamo guardato che cosa succede sei ore dopo. Con vento quasi fermo la soglia viene superata nel 15% dei casi, con vento forte praticamente mai, e con la pioggia molto meno. È un’associazione, coerente con l’idea che l’aria ferma faccia accumulare l’inquinamento, ma non una prova della causa.

### 5.4 Che cosa hanno in comune stazioni diverse

![Matrice delle correlazioni](../outputs/analysis/figures/station_correlations.png)

**Figura 8.** Correlazioni di Pearson tra stazioni, calcolate sulle ore osservate in entrambe.

Pearson misura quanto due serie tendono a salire o scendere insieme in modo lineare. Se due stazioni tendono a stare sopra la propria media nelle stesse ore, la correlazione è positiva anche quando le medie sono diverse. Una correlazione alta suggerisce che le centraline descrivano in parte lo stesso fenomeno. Per capire se la rete aggiunga informazione utile serve il confronto tra previsioni.

**Da dire.** La matrice ci fa vedere se due stazioni tendono a muoversi insieme. Possiamo fare un passo in più e chiederci se esiste un andamento comune a tutta la rete. Per questo usiamo l’analisi delle componenti principali, o PCA. Costruiamo nuove variabili che riassumono le variazioni delle dodici serie.

${evidence_components}

![Componenti principali delle stazioni](../outputs/analysis/figures/station_components.png)

**Figura 9.** Quota di variabilità di ogni componente, a sinistra, e peso delle stazioni nelle prime due, a destra.

Ogni **componente principale** è una somma pesata delle misure delle stazioni dopo la standardizzazione. Portiamo ciascuna serie a media zero e deviazione standard uno, affinché le stazioni con oscillazioni più ampie non dominino il calcolo. Usiamo le 24.937 ore con misure contemporanee in tutti i siti. La prima componente, PC1, rappresenta la massima quota di variabilità possibile. La seconda spiega la parte maggiore della variabilità rimanente lungo una direzione ortogonale.

**Da dire.** Guardate la prima componente. Da sola spiega l’89,7% della variabilità. Nel grafico di destra vediamo che tutte le stazioni hanno pesi positivi e abbastanza simili, tra 0,27 e 0,30. Quando i loro livelli salgono insieme, sale anche questa componente. La seconda, che spiega il 4%, mette in evidenza differenze tra gruppi di stazioni. Insieme fanno il 93,7%. Per questo nei modelli le altre stazioni entrano con due componenti principali, invece che con una colonna per centralina.

${evidence_bivariate}

![Ingressi all’emissione e concentrazione futura](../outputs/analysis/figures/development_associations.png)

**Figura 10.** PM₂.₅ futuro rispetto alla misura locale e alla prima componente delle altre stazioni all’emissione.

Nei due pannelli il valore futuro è in verticale. In orizzontale leggiamo l’osservazione locale a sinistra e la prima componente delle altre stazioni a destra, sugli stessi 356.607 casi completi. La componente è un punteggio senza unità di misura, quindi i due assi hanno scale diverse. Il colore indica la densità di casi. Fissato un ingresso intorno a 200 µg/m³, si osserva ancora un ampio ventaglio di valori futuri.

**Da dire.** Le stazioni spesso salgono e scendono insieme. Questo rende la rete interessante, ma parte dell’informazione è già nella misura locale. Inoltre, se adesso misuriamo 200, nel grafico vediamo che sei ore dopo possiamo trovare valori molto diversi. Il confronto tra le due versioni del modello ci dirà se la rete riduce quell’incertezza.

### 5.5 Quanto contano le ore recenti

![Autocorrelazione del PM₂.₅](../outputs/analysis/figures/pm25_autocorrelation.png)

**Figura 11.** Autocorrelazione del PM₂.₅ per stazione e media delle dodici stazioni, da 0 a 48 ore.

${evidence_autocorrelation}

Prendiamo due misure della stessa stazione distanti un’ora e confrontiamole. Ripetendo il confronto su tutto lo sviluppo otteniamo l’**autocorrelazione** a un’ora. In figura la curva media vale ${acf_lag1} a un’ora e ${acf_lag6} a sei ore. La concentrazione attuale è quindi un buon punto di partenza, con una relazione che si indebolisce all’aumentare della distanza. Il quadrato della correlazione esprime la quota di variabilità spiegata da una regressione lineare semplice sulle stesse coppie. Il ${acf_lag6_variance_share} riportato qui è calcolato dalla correlazione media e va letto come indicazione descrittiva.

Intorno alle 24 ore la media passa da ${acf_lag23} a ${acf_lag24} e poi a ${acf_lag25}. A 48 ore scende a ${acf_lag48}. I ritardi erano stati scelti prima del grafico. La curva sostiene l’uso della storia recente, mentre il ritardo di 24 ore rappresenta la stessa ora del giorno precedente senza un picco evidente nella curva. Il progetto non confronta combinazioni alternative.

### 5.6 Come controlliamo i valori estremi

Un valore distante dalla maggioranza può essere un episodio reale. Il primo controllo segnala misure sospette secondo le regole del codice, fra cui PM₂.₅ non positivo, precipitazioni o velocità del vento negative e punto di rugiada sopra la temperatura. Il secondo cerca un riscontro per le concentrazioni sopra il limite superiore dell’intervallo interquartile. Il limite è il terzo quartile più una volta e mezzo la distanza tra il terzo e il primo quartile. Un valore alto ha un riscontro quando la misura dell’ora precedente nella stessa stazione o la mediana delle altre stazioni nella stessa ora raggiunge quel limite.

${evidence_extremes}

Il massimo è ${extreme_max_value} µg/m³, a ${extreme_max_station} il ${extreme_max_time}. L’ora precedente vale ${extreme_max_previous} e la mediana di rete ${extreme_max_others}. Non compaiono casi segnalati dai controlli fisici elencati e gran parte delle concentrazioni più alte ha un riscontro nelle misure vicine. Conserviamo i picchi perché fanno parte del problema di previsione. Restano ${extreme_limit_unsupported} valori di almeno ${extreme_limit} µg/m³ e ${extreme_above_unsupported} sopra il limite interquartile senza quel riscontro. Il controllo dà un indizio di coerenza. La conferma dei singoli picchi, inclusa l’eventualità di un limite di registrazione del massimo, richiederebbe una fonte indipendente.

### 5.7 Che cosa ci portiamo ai modelli

**Da dire.** L’esplorazione ci ha lasciato quattro indicazioni. I valori alti sono pochi, quindi l’errore medio va affiancato dall’analisi dei picchi. I superamenti sono rari, quindi contano recall e precisione. L’ultima misura è informativa ma non basta. E le stazioni si muovono insieme, quindi possiamo riassumerle con due componenti. Nell’uso che immaginiamo, gli avvisi servirebbero soprattutto nella stagione fredda.

| Osservazione | Conseguenza |
| :--- | :--- |
| Target asimmetrico | MAE principale, errori per fascia |
| Eventi al 10%, variabili fra i mesi | Recall, precisione e F1 |
| 35% dei superamenti da sotto soglia | Ingressi oltre l’ultima misura |
| Stazioni molto correlate | Due componenti principali |
| Vento e pioggia associati ai superamenti | Meteo fra gli ingressi |
| Assenze a blocchi | Imputazione stimata sull’addestramento |

**Passaggio di voce.** Sappiamo quindi che la concentrazione recente è informativa e che le stazioni spesso si muovono insieme. Passo la parola a Liliana, che spiega come abbiamo misurato il contributo delle altre stazioni.

# Parte II. Come abbiamo confrontato i modelli

*Liliana Maiello. Per spiegare il confronto, riparti dall’esempio delle otto del mattino e tieni visibile la linea del tempo.*

## 6. Il riferimento più semplice e il modo di misurare gli errori

**Da dire.** Se alle otto misuro 80 microgrammi per metro cubo, posso prevedere 80 anche per le due del pomeriggio. È la persistenza e sfrutta il fatto che la concentrazione tende a cambiare gradualmente. Per misurare quanto sbagliamo usiamo soprattutto il MAE. Se alle due osserviamo 100, il nostro errore assoluto è 20. Il MAE fa la media di queste distanze.

La persistenza non richiede addestramento. È un riferimento naturale perché usa l’ultima misura locale, già informativa a sei ore. Un possibile riferimento giornaliero userebbe la misura della stessa ora del giorno precedente rispetto al target, cioè 18 ore prima dell’emissione, un’informazione più lontana dal target. Per questo il nostro riferimento è la persistenza.

${evidence_baseline}

In validazione abbiamo 68.816 target osservati. In 1.003 casi manca la misura all’emissione, quindi la persistenza si valuta sui 67.813 casi rimanenti. Ottiene un MAE di 26,60 µg/m³ e un RMSE di 48,64 µg/m³. Per confrontare un modello con la persistenza usiamo le stesse righe. Quando confrontiamo locale e rete, usiamo tutti i casi con target osservato, perché entrambe le configurazioni gestiscono anche ingressi mancanti.

Indichiamo con ŷ<sub>i</sub> la previsione del caso <i>i</i>, con <i>y</i><sub>i</sub> la misura osservata e con <i>n</i> il numero di casi. La differenza ŷ<sub>i</sub> − <i>y</i><sub>i</sub> è il **residuo**, negativo quando sottostimiamo.

**MAE = (1/<i>n</i>) Σ<sub>i</sub> |ŷ<sub>i</sub> − <i>y</i><sub>i</sub>|.**

**RMSE = √[(1/<i>n</i>) Σ<sub>i</sub> (ŷ<sub>i</sub> − <i>y</i><sub>i</sub>)²].**

Il MAE mette sullo stesso piano sovrastime e sottostime della stessa entità. L’RMSE fa la media dei quadrati degli scarti e prende la radice per tornare alla stessa unità della concentrazione. Con gli scarti al quadrato gli errori grandi pesano di più. Le due metriche possono quindi muoversi in direzioni diverse.

### 6.1 Come misuriamo le segnalazioni

**Da dire.** Per capire se le previsioni potrebbero aiutare a segnalare concentrazioni elevate, dobbiamo misurare due cose. Quanti superamenti riusciamo a individuare? E, quando segnaliamo un superamento, quante volte abbiamo ragione?

Un **evento** è una concentrazione a sei ore pari o superiore al **P90**, il 90° percentile dei target di addestramento. Il P90 cambia fra i blocchi di validazione, perché viene calcolato sul rispettivo addestramento. Nel test vale 179 µg/m³.

Il **livello di avviso** è il valore al quale simuliamo la segnalazione. Immaginiamo che alle otto del mattino il modello preveda 155 µg/m³ per le due del pomeriggio. Possiamo decidere di segnalare anche questa previsione se riteniamo che indichi un rischio di superamento di 179 µg/m³. La soglia definisce ciò che conta come evento osservato, mentre il livello di avviso stabilisce quando il metodo dà il segnale. La persistenza usa come punteggio la misura attuale e la regressione logistica una probabilità.

Il **recall** è la quota dei superamenti osservati che riusciamo a segnalare. La **precisione** è la quota delle nostre segnalazioni che risulta corretta. Se abbassiamo il livello di avviso, possiamo trovare più eventi, ma rischiamo di segnalare anche più casi in cui l’evento non si verifica. Per scegliere il livello usiamo la **F1**, una media armonica delle due misure, F1 = 2PR / (P + R). È alta quando entrambe sono alte. Confrontiamo diversi livelli in validazione e applichiamo la stessa regola a ogni metodo.

## 7. Che cosa sa il modello quando fa la previsione

${evidence_feature_summary}

**Da dire.** Per ciascun modello prepariamo due versioni. La prima conosce la storia del PM₂.₅ locale, il meteo misurato e il calendario. La seconda riceve anche le altre centraline alla stessa ora, riassunte in due componenti principali. La prima dice quanto è alto il livello comune della rete, la seconda coglie la principale differenza fra gruppi di stazioni. Confrontando le due versioni sugli stessi casi possiamo misurare il vantaggio di queste informazioni.

### 7.1 Dall’archivio alla tabella di analisi

La **tabella di analisi**, o ABT (*Analytics Base Table*), mette insieme ciò che sappiamo all’emissione e la risposta da prevedere. In una previsione emessa alle otto, i ritardi locali di 0, 1, 6 e 24 ore corrispondono alle misure delle otto, delle sette, delle due di notte e delle otto del giorno prima. Insieme danno al modello il livello attuale e il contesto delle ore precedenti.

| Gruppo | Colonne | Numero |
| :--- | :--- | ---: |
| Identificazione | station, forecast_time, target_time | 3 |
| Target | target_pm25 | 1 |
| Calendario | hour_sin, hour_cos, month_sin, month_cos | 4 |
| PM₂.₅ locale | pm25_lag_0h, pm25_lag_1h, pm25_lag_6h, pm25_lag_24h | 4 |
| Meteorologia | temp, pres, dewp, rain, wspm, wind_direction | 6 |
| Altre stazioni | network_pc1, network_pc2 | 2 |

Ora e mese sono ciclici. Rappresentarli con seno e coseno li dispone su un cerchio, dove le 23 e le 0 sono vicine. Il meteo descrive le condizioni all’emissione con temperatura, pressione, punto di rugiada, precipitazioni, velocità e direzione del vento. Sommati alla storia, calendario e meteo portano la configurazione locale a 14 ingressi.

### 7.2 Che cosa aggiunge la rete

La versione di rete arriva a 16 ingressi. Le due componenti riguardano le altre undici stazioni, escludendo quella da prevedere, così il segnale locale e quello di rete restano distinti. Le undici serie sono molto correlate e come colonne separate ripeterebbero in gran parte la stessa informazione. Ogni componente è una somma pesata delle misure standardizzate. Non conserva l’identità delle singole centraline. Gli altri inquinanti restano fuori dal confronto, centrato sul valore aggiunto del PM₂.₅ di rete.

${evidence_development_record}

Questa è una riga di `outputs/development_features.csv.gz`. La tabella di sviluppo contiene 368.568 candidati, di cui 360.894 con target. Le misure delle altre stazioni sono salvate una per colonna, e le componenti si calcolano da queste prima di ogni stima. Tra i candidati, 688 non hanno alcuna misura delle altre stazioni: in quel caso le componenti si calcolano su valori mediani di addestramento.

### 7.3 Quanto si somigliano gli ingressi

${evidence_correlations}

![Correlazioni tra le feature](../outputs/analysis/figures/feature_correlations.png)

**Figura 12.** Correlazioni di Pearson tra le ${correlation_feature_count} variabili numeriche della versione di rete, sui casi di sviluppo con target osservato.

Ogni cella confronta l’ingresso della riga con quello della colonna. La misura all’emissione è correlata a ${correlation_lag0_lag1} con quella di un’ora prima e a ${correlation_lag0_component} con la prima componente delle altre stazioni. Nel blocco con coefficienti di almeno 0,7 in valore assoluto compaiono anche associazioni tra meteo e mese. Quando più ingressi contengono molto segnale in comune, una regressione può avere difficoltà a stabilire quale peso assegnare a ciascuno. Questa **multicollinearità** motiva l’uso della penalizzazione in Ridge.

## 8. Come facciamo pratica senza usare il test per scegliere

**Da dire.** All’interno dello sviluppo simuliamo quattro volte una previsione sul futuro. Per ogni blocco addestriamo sui dati che sarebbero stati disponibili prima della prima previsione. Per esempio, se la previsione parte alle 18 del 31 dicembre, il dato delle 23 di quel giorno è ancora futuro e resta fuori dall’addestramento.

![Blocchi di validazione e test nel tempo](../outputs/analysis/figures/protocol_timeline.png)

**Figura 13.** Finestre crescenti di addestramento in azzurro, blocchi di validazione in rosso mattone e test finale in verde.

I quattro blocchi iniziano a gennaio, marzo, maggio e luglio 2016, ciascuno con circa due mesi di **target**. Per entrare nell’addestramento, un target deve essere osservato e avere un orario strettamente precedente alla prima **emissione** del blocco. Per il target del 1° gennaio a mezzanotte, la prima emissione è il 31 dicembre alle 18 e l’ultimo target utilizzabile è quello delle 17. Passando al blocco seguente cresce la finestra di addestramento. Il protocollo è lo stesso per tutte le configurazioni.

## 9. Come imparano i modelli

**Da dire.** Per prevedere la concentrazione usiamo quattro modi diversi di imparare. Ridge assegna un peso a ogni ingresso e somma i contributi. La Random Forest fa la media di molti alberi, e ciascun albero divide gli esempi con domande a soglia. Il boosting aggiunge alberi uno dopo l’altro per correggere gli errori che rimangono. Il k-NN cerca nel passato le situazioni più simili a quella di oggi e ne fa la media. Così possiamo vedere se la rete aiuta sia con un modello lineare sia con modelli capaci di rappresentare soglie e interazioni.

### 9.1 Perché queste procedure

Un modello lineare offre un riferimento semplice e la penalizzazione di Ridge stabilizza i coefficienti in presenza di ingressi correlati. I due modelli ad alberi permettono, per esempio, che il contributo del vento cambi quando cambia il livello di inquinamento. Usano gli alberi in modo diverso, per media nella foresta e per correzioni successive nel boosting. Un singolo albero sarebbe un confronto con una procedura più semplice, mentre Lasso sarebbe indicato se volessimo anche selezionare le colonne. Il k-NN aggiunge una procedura basata sulle distanze, senza coefficienti né alberi. XGBoost e AdaBoost sono parenti del boosting già usato. Per SVR con kernel e reti neurali ci sarebbero altri costi di calcolo o di messa a punto da valutare. Queste alternative non sono state sperimentate.

Gli errori al quadrato guidano l’addestramento, mentre il MAE è il criterio principale per leggere la qualità delle previsioni future. La **perdita** è il criterio usato per stimare il modello. La **metrica** risponde alla domanda con cui valutiamo il risultato, qui di quanto sbagliamo in media.

### 9.2 Come prepariamo gli ingressi

Il primo passaggio riguarda tutti i modelli. Per ogni stazione da prevedere stimiamo la PCA delle altre undici sul solo addestramento. Una misura mancante prende la mediana di addestramento di quella stazione, poi ogni serie viene standardizzata e teniamo le prime due componenti. Gli stessi pesi si applicano ai dati successivi.

${evidence_input_components}

Le due componenti conservano fra il ${input_variance_low} e il ${input_variance_high} della variabilità delle undici stazioni.

Per Ridge, k-NN e logistica servono altri passaggi. Se manca una misura numerica, Ridge usa la mediana della colonna stimata sul solo addestramento. La mediana risente poco dei picchi. Poi sottraiamo la media e dividiamo per la deviazione standard, stimate dopo l’imputazione sull’addestramento. La **standardizzazione** rende confrontabili gli aumenti di una deviazione standard nelle diverse colonne e permette di penalizzare i coefficienti su scale confrontabili.

Per il vento creiamo indicatori 0/1, uno per categoria. Una misura da nord-est attiva l’indicatore NE. I mancanti hanno una categoria esplicita e le direzioni sconosciute sono gestite dall’encoder. Mediane, scale, pesi delle componenti e categorie si apprendono sull’addestramento di ciascun blocco e si riapplicano al periodo successivo. Calcolarle prima della divisione farebbe entrare informazione futura nelle trasformazioni.

${evidence_preprocessing}

Nel primo blocco ci sono 292.008 esempi di addestramento e 17.126 target di validazione. Il vincolo temporale tiene fuori 70 target osservati. Se manca il PM₂.₅ locale all’emissione, usiamo la mediana di addestramento di 58 µg/m³. Da 665 celle mancanti nel locale e 689 nella rete si passa a zero, mantenendo tutte le righe. Gli indicatori del vento portano gli ingressi a 30 colonne nel locale e 32 nella rete. Il controllo riporta anche le direzioni nuove, che sono zero nei blocchi osservati. Durante un’interruzione lunga la mediana offre un valore tipico. La sua adeguatezza rispetto ad altre imputazioni resta da confrontare.

Il k-NN e la regressione logistica ricevono gli ingressi preparati nello stesso modo.

**Da dire.** La regola del tempo vale anche prima che il modello cominci a imparare. Se a Ridge manca una misura, dobbiamo sostituirla con un valore stimato. Nel primo blocco, per il PM₂.₅ locale all’emissione, quel valore è 58. L’abbiamo calcolato con il solo addestramento e poi applicato alle ore di validazione.

### 9.3 Ridge e il peso della penalità

Una regressione lineare somma un’intercetta e il prodotto di ogni ingresso per il suo peso. Indichiamo con <i>w</i><sub>j</sub> il peso dell’ingresso <i>j</i> e con α l’intensità della penalità. Ridge minimizza questa somma.

**Σ<sub>i</sub> (<i>y</i><sub>i</sub> − ŷ<sub>i</sub>)² + α Σ<sub>j</sub> <i>w</i><sub>j</sub>².**

Il primo termine premia l’accordo con le misure. Il secondo rende costosi i pesi grandi. Con ingressi simili, per esempio due ritardi vicini, pesi grandi e di segno opposto possono compensarsi sui dati visti. La penalità riduce la sensibilità dei pesi a piccole variazioni nei dati. Aumentare α impone un vincolo più forte, che può aumentare l’errore sistematico di un modello troppo rigido. Con α = 0 si ottiene il criterio dei minimi quadrati ordinari. Usiamo α = 1 per entrambe le configurazioni e controlliamo la sensibilità in validazione.

### 9.4 Random Forest

Un albero di regressione può chiedere se la concentrazione all’emissione supera una soglia e poi separare gli esempi in altri gruppi. Nei gruppi finali, detti **foglie**, prevede la media dei target degli esempi assegnati. Per diversificare gli alberi, la foresta addestra ciascuno su un campione di righe estratte con ripetizione e valuta un sottoinsieme casuale delle variabili a ogni divisione.

**<i>F</i>(<i>x</i>) = (1/<i>B</i>) Σ<sub>b</sub> <i>h</i><sub>b</sub>(<i>x</i>).**

Per una riga di ingressi <i>x</i>, <i>h</i><sub>b</sub> è la previsione dell’albero <i>b</i> e <i>B</i> è il numero di alberi. La media riduce la variabilità se gli alberi commettono errori diversi. Usiamo ${forest_trees} alberi, circa un terzo delle variabili candidate a ogni divisione, almeno ${forest_leaf_rows} righe per foglia e seme 42. Il vento è codificato con indicatori. Per le variabili numeriche gli alberi gestiscono i mancanti durante le divisioni.

### 9.5 Gradient boosting a istogrammi

Il boosting parte da una previsione costante e costruisce un albero che suggerisce come correggerla. Con la perdita quadratica la correzione è guidata da osservato meno previsione corrente. In un gruppo sottostimato, per esempio, la correzione tende a essere positiva.

**<i>F</i><sub>m</sub>(<i>x</i>) = <i>F</i><sub>m−1</sub>(<i>x</i>) + η <i>h</i><sub>m</sub>(<i>x</i>).**

<i>F</i><sub>m−1</sub> è la previsione corrente, <i>h</i><sub>m</sub> la correzione proposta dal nuovo albero e η la frazione di quella correzione che aggiungiamo. La variante a istogrammi raggruppa i valori numerici in intervalli per cercare le soglie. Gestisce direttamente i numerici mancanti e usa le categorie del vento apprese nell’addestramento. Fissiamo 100 iterazioni, η = 0,1, al massimo 31 foglie per albero e seme 42. Disattiviamo l’arresto anticipato per evitare una partizione interna casuale.

### 9.6 I k vicini pesati

**Da dire.** Il k-NN parte da una domanda intuitiva. In passato, quando abbiamo avuto condizioni simili a quelle di oggi, quale concentrazione abbiamo osservato sei ore dopo? Per fare una previsione cerca le situazioni più simili nell’addestramento e dà più importanza a quelle che assomigliano maggiormente al caso attuale.

Misuriamo la somiglianza con la **distanza euclidea** fra gli ingressi, cioè la radice della somma delle differenze al quadrato. Selezioniamo le <i>k</i> righe a distanza minore e calcoliamo una media dei loro target. Il peso di un vicino cresce quando la sua distanza diminuisce.

**ŷ = Σ<sub>i</sub> <i>w</i><sub>i</sub> <i>y</i><sub>i</sub> / Σ<sub>i</sub> <i>w</i><sub>i</sub>, con <i>w</i><sub>i</sub> = 1 / <i>d</i><sub>i</sub>.**

Nella formula, y<sub>i</sub> è la concentrazione futura osservata per il vicino i, d<sub>i</sub> è la distanza e w<sub>i</sub> il suo peso. La somma dei pesi al denominatore rende il risultato una media ponderata. Se troviamo vicini a distanza zero, usiamo soltanto questi. Standardizziamo gli ingressi perché, senza una scala comune, una variabile con numeri molto grandi potrebbe dominare la distanza.

Come scegliamo quanti vicini usare? Proviamo 10, 25, 50, 100 e 200 sui blocchi di validazione della sezione 8.

${evidence_knn_search}

Con pochi vicini la previsione risente molto dei singoli esempi. Con molti vicini è più stabile, ma può attenuare anche i picchi. Nel nostro confronto il MAE più basso si ottiene con <i>k</i> = ${knn_neighbors}, sia per la configurazione locale sia per quella di rete.

Ogni famiglia prepara gli ingressi a modo suo, quindi quando le confrontiamo stiamo confrontando procedure complete, compreso il trattamento dei mancanti.

### 9.7 La regressione logistica per le segnalazioni

**Da dire.** Per valutare i superamenti possiamo anche imparare direttamente la probabilità che accadano. Usiamo la regressione logistica. Le assegniamo come risposta 1 quando la concentrazione futura raggiunge la soglia P90 dell’addestramento e 0 quando rimane sotto.

La logistica calcola una somma pesata degli ingressi, come una regressione lineare, e la trasforma con una funzione chiamata sigmoide. Il risultato è un numero fra zero e uno, interpretabile come probabilità stimata dell’evento.

**<i>p</i> = 1 / (1 + exp(−(<i>w</i><sub>0</sub> + Σ<sub>j</sub> <i>w</i><sub>j</sub> <i>x</i><sub>j</sub>))).**

Nella formula, w<sub>0</sub> è l’intercetta e w<sub>j</sub> il coefficiente associato all’ingresso x<sub>j</sub>. Prepariamo gli ingressi come per Ridge e usiamo una penalità quadratica di intensità 1. Per trasformare la probabilità in una decisione ci serve un livello di avviso, che scegliamo con la F1.

## 10. Che cosa impariamo dalla validazione

### 10.1 Il confronto principale

${evidence_ridge_validation}

${evidence_forest_validation}

${evidence_boosting_validation}

${evidence_knn_validation}

**Da dire.** Nei quattro blocchi di validazione il MAE scende con la rete in tutti e quattro i modelli. Sul totale scende anche l’RMSE. Nel primo blocco, però, per il boosting e il k-NN l’RMSE sale leggermente: è un esempio concreto del motivo per cui leggiamo entrambe le metriche.

Il Δ MAE è il MAE della rete meno quello locale. Vale −1,44 µg/m³ per Ridge, −1,35 per la foresta, −1,04 per il boosting e −1,23 per il k-NN. Il segno meno indica un vantaggio della rete. Sui casi comuni alla persistenza, che ha MAE 26,60, Ridge locale ha MAE 26,86 e con la rete scende a 25,47. La foresta arriva a 25,01 con i soli ingressi locali e a 23,68 con la rete, mentre il boosting di rete ha il MAE più basso, 23,35. Il k-NN passa da 26,59 con i soli ingressi locali a 25,37 con la rete.

### 10.2 Addestramento e validazione hanno periodi diversi

![Errore di addestramento e di validazione](../outputs/analysis/figures/training_validation.png)

**Figura 14.** MAE di addestramento (vuoto) e validazione (pieno) per Ridge, foresta e boosting.

Il k-NN non compare in questo confronto perché, se ripetessimo la previsione su una riga di addestramento, ritroveremmo anche quella stessa riga a distanza zero. L’errore sarebbe molto basso per il modo in cui è costruito il modello. Il confronto fuori campione ci dice invece come si comporta quando deve prevedere casi nuovi.

Il grafico confronta gli errori degli stessi modelli sui dati usati per stimarli e sui blocchi successivi. La finestra crescente produce ${training_row_uses} usi di righe di addestramento, perché uno stesso esempio può contribuire in più blocchi. I 68.816 target di validazione appartengono invece a blocchi distinti. La foresta di rete passa da 20,40 in addestramento a 23,81 in validazione. Ridge e boosting hanno un MAE aggregato più basso in validazione. Per il boosting di rete, il blocco di marzo passa da 25,49 a 27,57 e quello di luglio da 25,23 a 19,26. Anche la persistenza migliora negli ultimi due blocchi. Il divario aggregato riflette sia l’adattamento del modello sia la diversa difficoltà dei periodi. La curva sulle iterazioni nella sezione 10.4 isola meglio il primo aspetto.

### 10.3 Quanto pesano gli ingressi

Con l’**importanza per permutazione** ci chiediamo invece quanto la previsione dipenda da un ingresso a modello già stimato. Nei blocchi di validazione riassegniamo i valori di un ingresso, o di un gruppo di ingressi, tra le righe dello stesso blocco. Calcoliamo di quanto sale il MAE con il modello fisso. Ripetiamo il rimescolamento cinque volte.

${evidence_importance}

![Importanza per permutazione](../outputs/analysis/figures/permutation_importance.png)

**Figura 15.** Aumento del MAE quando si rimescolano gli ingressi dei modelli di rete in validazione.

Le barre più lunghe sono quelle delle altre stazioni e dei ritardi locali. Rimescolando insieme le due componenti, il MAE aumenta di 13,17 µg/m³ in Ridge, 11,36 nella foresta e 11,61 nel boosting. Nel k-NN pesano di più i ritardi locali, 10,81 contro 5,74 delle componenti, e il meteo, 5,51, è quasi alla pari. Quasi tutto l’effetto delle componenti viene dalla prima, cioè dal livello comune della rete. La permutazione altera i valori che un modello già stimato si aspetta: gli aumenti descrivono quanto il modello si appoggia a un ingresso e non si sommano. In Ridge il solo ritardo zero pesa 12,13 contro 5,84 per tutti i ritardi insieme. Una spiegazione plausibile è che rimescolando una sola colonna si creino combinazioni incoerenti con la storia locale.

**Da dire.** Abbiamo anche guardato da quali informazioni i modelli dipendono di più. Se rimescoliamo le due componenti delle altre stazioni, in Ridge, foresta e boosting l’errore sale di oltre 11 microgrammi. Conta soprattutto la prima, cioè il livello comune della rete. Il k-NN invece si appoggia di più alla storia locale.

### 10.4 Che cosa cambia variando le impostazioni

![Sensibilità degli iperparametri](../outputs/analysis/figures/validation_sensitivity.png)

**Figura 16.** MAE al variare della penalità di Ridge e del limite di foglie per il boosting.

Variando un parametro alla volta, il MAE di Ridge cambia poco e il boosting di rete mantiene il vantaggio sui limiti di foglie provati. La ricerca più ampia usa gli stessi quattro blocchi e sceglie in base al MAE complessivo. Proviamo sette valori di α, da 0,01 a 10.000. Per ogni configurazione del boosting incrociamo tre tassi, tre limiti di foglie e sette numeri di iterazioni, per 63 combinazioni. `staged_predict` riusa lo stesso addestramento per leggere le previsioni a diversi numeri di iterazioni. La ricerca controlla che alle impostazioni iniziali tornino i risultati salvati.

| Ingressi | Posizione | η | Foglie | Iterazioni | MAE validazione | MAE addestramento |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${search_rows}

![Ricerca degli iperparametri](../outputs/analysis/figures/hyperparameter_search.png)

**Figura 17.** MAE al variare di α per Ridge e delle iterazioni del boosting di rete.

Per Ridge la curva resta quasi piatta fino ad α = 100. Con α = 10.000 il MAE cresce di circa 0,19 µg/m³. La ricerca misura una penalizzazione molto debole a 0,01. I minimi quadrati ordinari, con α esattamente a zero, non sono stati stimati.

Per il boosting di rete con tasso 0,1 e 31 foglie, aumentando le iterazioni da 25 a 500 il MAE di addestramento scende da circa 29,2 a 21,6. In validazione scende fino a 23,51 a 100 iterazioni e poi risale a 23,84. Continuare a migliorare sui dati visti peggiorando sui dati successivi è un segnale di **sovradattamento**. Qui lo vediamo variando le iterazioni sugli stessi blocchi.

**Da dire.** Nel grafico del boosting, seguiamo la linea dell’errore di addestramento. Scende man mano che aggiungiamo alberi. La linea della validazione scende fino a un certo punto e poi risale. Da lì in poi, aggiungere correzioni aiuta sui dati già visti e peggiora sui dati successivi. È il segnale di sovradattamento più chiaro che abbiamo osservato.

La combinazione migliore per il boosting di rete usa tasso 0,05, 31 foglie e 150 iterazioni. Il MAE passa da 23,51 a 23,46, con 0,05 µg/m³ di miglioramento in validazione. Nel locale passa da 24,55 a 24,54. La miglior combinazione è scelta sugli stessi blocchi usati per misurarla, quindi il guadagno osservato può risultare ottimistico. Manteniamo impostazioni comuni a locale e rete per il confronto principale. La ricerca riguarda Ridge e boosting. La foresta usa una configurazione fissa.

### 10.5 Che cosa succede alle previsioni negative

| Metodo | Cambiate in validazione | MAE prima → dopo | RMSE prima → dopo |
| :--- | ---: | ---: | ---: |
${evidence_bounds_rows}

Ridge produce 1.722 previsioni negative nel locale e 1.539 con la rete, contro 17 e 24 per il boosting. La foresta e il k-NN prevedono medie di concentrazioni osservate e rimangono sopra zero. Portare a zero una previsione negativa la avvicina al target, che è positivo. La tabella misura quanto cambia l’errore con questa correzione in validazione. I punteggi principali si riferiscono alle previsioni originali.

### 10.6 I livelli di avviso in validazione

${evidence_logistic}

L’**AUC**, l’area sotto la curva ROC, misura quanto bene la logistica assegna punteggi più alti agli eventi che ai casi senza superamento. Un valore di 1 indica un ordinamento perfetto e circa 0,5 un ordinamento casuale. La **precisione media** (AP) riassume la precisione mentre cambia il recall. Sui 68.816 casi di validazione, aggiungendo la rete, l’AUC passa da 0,943 a 0,946 e la precisione media da 0,579 a 0,603. Il successivo confronto dei livelli comprende i 67.813 casi comuni alla persistenza.

${evidence_alert_levels}

**Da dire.** Se pretendiamo che la concentrazione prevista raggiunga il P90 per segnalare un evento, i modelli trovano circa la metà dei superamenti. Proviamo allora altri livelli e scegliamo per ognuno quello con la F1 più alta. Per le regressioni otteniamo livelli fra 150 e 165 microgrammi per metro cubo. Per la persistenza il livello è 185, per la logistica una probabilità del 30%. Così una previsione può segnalare anche un possibile superamento che sarebbe altrimenti sottostimato. Applichiamo al test i livelli calcolati sulla validazione.

**Passaggio di voce.** In validazione il segnale di rete aiuta tutti e quattro i modelli di regressione. Diego mostra adesso che cosa succede nel periodo di test e dove rimangono gli errori più grandi.

# Parte III. Che cosa abbiamo trovato nel test

*Diego Scherzo. Per l’orale mostra il confronto sul MAE e poi il grafico per fasce, così si vede anche dove la previsione rimane più difficile.*

## 11. Il test finale e la diagnosi degli errori

${evidence_holdout}

**Da dire.** Nel test valutiamo i target da settembre 2016 a febbraio 2017. Addestriamo una volta ogni configurazione sui dati ammissibili prima della prima previsione. Nei mesi successivi aggiorniamo gli ingressi con le nuove misure orarie, usando i coefficienti e gli alberi stimati all’inizio.

La prima emissione è il 31 agosto alle 18. L’ultimo target di addestramento ammesso è quello delle 17. Rimangono 360.822 esempi osservati. Le 72 risposte di sviluppo fra le 18 e le 23 sono escluse dall’addestramento finale. Le 72 emissioni fatte in quelle ore usano invece gli ingressi di agosto per prevedere target di settembre. Sono casi del test.

Dei 52.128 candidati, 51.063 hanno un target osservato e 1.065 hanno il PM₂.₅ futuro mancante. Per valutare anche la persistenza servono entrambe le misure, quella futura e quella all’emissione. I casi comuni sono 50.435, il 98,77% dei target osservati.

### 11.1 Quanto migliora la previsione

**Da dire.** Sul test le informazioni delle altre centraline abbassano il MAE di tutti e quattro i modelli. Ridge ottiene il guadagno più grande aggiungendo la rete, circa due microgrammi per metro cubo. Il boosting con la rete è quello con l’errore medio più basso, circa 32,7. Sono due domande diverse. Per misurare quanto aiuta la rete confrontiamo le due versioni dello stesso modello. Per trovare l’errore più basso confrontiamo le procedure complete.

Sui 51.063 target osservati, Ridge passa da 37,49 a 35,34 µg/m³ di MAE, la foresta da 34,89 a 33,15, il boosting da 34,65 a 32,71 e il k-NN da 37,11 a 35,40. Sottraendo i valori prima di arrotondarli, le riduzioni sono 2,15, 1,74, 1,93 e 1,71 µg/m³, pari al 5,74%, 4,99%, 5,57% e 4,62%. Nel test anche l’RMSE scende per tutti e quattro. Nel boosting, per esempio, passa da 58,89 a 55,88 µg/m³.

![MAE sul test dei metodi a confronto](../outputs/analysis/figures/test_mae.png)

**Figura 18.** MAE del test sui casi comuni alla persistenza. L’asse orizzontale è troncato per mostrare meglio le differenze.

Sulle stesse 50.435 righe la persistenza ha MAE 38,29, la foresta di rete 33,14 e il boosting di rete 32,69 µg/m³. Il vantaggio di 5,60 µg/m³ del boosting sulla persistenza include il modello e tutti gli ingressi. Quello di 1,93 µg/m³, misurato sui target osservati nel confronto interno al boosting, riguarda le sole informazioni aggiunte dalla rete.

### 11.2 Come si calcola lo scarto caso per caso

${evidence_test_record}

Nella prima riga del test comune riportata dal codice, Ridge locale ha un errore assoluto di 22,50 µg/m³ e Ridge con la rete di 17,42. Per quel caso lo scarto è quindi circa −5,07 µg/m³. Facciamo lo stesso per ogni coppia di previsioni con la stessa stazione e la stessa ora. La media degli scarti coincide con la differenza dei due MAE perché i due modelli sono valutati sulle stesse righe. Le coppie vengono dalle previsioni salvate in `holdout_predictions.csv.gz`.

![Due settimane di previsioni](../outputs/analysis/figures/forecast_example.png)

**Figura 19.** Misure e previsioni di rete ad Aotizhongxin nelle due settimane attorno al massimo osservato in quella stazione nel test.

Per leggere il grafico, fissiamo prima l’ora in cui si verifica il massimo e confrontiamo le linee in quel punto. I modelli seguono alcune variazioni lente e sottostimano il massimo. La finestra è scelta apposta intorno al picco e serve a illustrare un caso difficile. I risultati per fascia misurano il comportamento sugli episodi alti del test nel loro insieme.

### 11.3 Quanto dipende dai giorni osservati

**Da dire.** Per capire se il guadagno dipende soprattutto dai giorni che ci sono capitati nel test, ricampioniamo gruppi di giorni consecutivi. Teniamo sempre insieme i due errori della stessa previsione. Anche variando la durata dei gruppi, gli intervalli del guadagno restano dalla parte del miglioramento.

In un episodio prolungato, molte righe vicine possono avere errori simili. Ricampionarle una per una perderebbe quella dipendenza. Il **bootstrap a blocchi** costruisce 10.000 repliche del Δ MAE ricampionando periodi consecutivi con tutte le stazioni e mantenendo fisse le previsioni dei modelli. La durata principale è sette giorni. Ripetiamo il calcolo con tre e quattordici per vedere quanto la conclusione dipende dalla durata.

${interval_rows}

![Intervalli del guadagno](../outputs/analysis/figures/mae_intervals.png)

**Figura 20.** Δ MAE e intervalli al 95% per blocchi di tre, sette e quattordici giorni. La linea più spessa indica sette giorni.

A sette giorni gli intervalli sono [−2,65, −1,61] per Ridge, [−2,38, −1,15] per la foresta, [−2,76, −1,26] per il boosting e [−2,38, −1,13] per il k-NN, in µg/m³. Tutti restano sotto zero anche con le altre durate. Gli intervalli descrivono la variabilità temporale su questo test a modelli fissi. Per stabilire una graduatoria tra i guadagni servirebbe confrontarli direttamente. Per estendere il risultato ad altri anni o siti servirebbero dati di valutazione diversi.

### 11.4 Perché validazione e test hanno errori diversi

| Periodo del target | Casi | Mediana | P90 | Casi ≥ 179 µg/m³ | MAE persistenza |
| :--- | ---: | ---: | ---: | ---: | ---: |
${period_shift_rows}

Nel test la mediana dei target sale da 44 a 58 µg/m³ e il 90° percentile da 133 a 223. La quota di casi da 179 µg/m³ in su passa dal 5,2% al 16,4%. Anche la persistenza, che non stima parametri, peggiora da 26,60 a 38,29 µg/m³. Questo è un indizio che la difficoltà del periodo contribuisca al divario. Il confronto è descrittivo e include insieme stagione e anno. Il solo divario fra errore di validazione e test non consente di quantificare il sovradattamento.

**Da dire.** In test gli errori sono più alti che in validazione. Succede anche alla persistenza, che applica sempre la stessa regola. Nel test troviamo più ore con concentrazione alta. Questo ci dà un indizio sulla difficoltà del periodo e ci porta a guardare separatamente gli errori nelle diverse fasce.

### 11.5 Dove i modelli sbagliano

![Ridge, osservato e previsto](../outputs/analysis/figures/holdout_ridge_predictions.png)

**Figura 21.** PM₂.₅ osservato e previsto da Ridge, con e senza rete.

Sull’asse orizzontale leggiamo il valore osservato e su quello verticale la previsione. Sulla diagonale i due valori coincidono. Sopra la diagonale il modello sovrastima e sotto sottostima. Il colore conta i casi per cella in scala logaritmica. In Ridge la cella più popolata sta poco sopra la diagonale, con osservazioni circa fra 3 e 20 µg/m³ e previsioni fra 20 e 37.

![Random Forest, osservato e previsto](../outputs/analysis/figures/holdout_forest_predictions.png)

**Figura 22.** PM₂.₅ osservato e previsto dalla Random Forest sugli stessi casi.

La cella più popolata della foresta è attraversata dalla diagonale, nella fascia fra circa 3 e 20 µg/m³. Restano scarti importanti verso le concentrazioni alte.

![Boosting, osservato e previsto](../outputs/analysis/figures/holdout_boosting_predictions.png)

**Figura 23.** PM₂.₅ osservato e previsto dal boosting sugli stessi casi.

![k-NN, osservato e previsto](../outputs/analysis/figures/holdout_knn_predictions.png)

**Figura 24.** PM₂.₅ osservato e previsto dal k-NN sugli stessi casi.

Anche nel boosting la cella più popolata è vicina alla diagonale fra 3 e 20 µg/m³. Ai livelli più alti molte celle stanno sotto la diagonale. Le fasce della sezione 11.10 quantificano i casi più intensi, che hanno meno peso nel colpo d’occhio sul grafico.

### 11.6 Quanto variano i residui

![Diagnostica dei residui](../outputs/analysis/figures/residual_diagnostics.png)

**Figura 25.** Residuo contro previsione per i quattro modelli di rete e confronto dei quantili con una distribuzione normale.

Ricordiamo che un residuo negativo indica una sottostima. La nuvola dei residui si apre al crescere della previsione. Nel boosting la deviazione standard è circa 11 µg/m³ nel quinto di previsioni più basso e 95 in quello più alto. Questo comportamento si chiama **eteroschedasticità**. La dispersione dell’errore dipende dal livello previsto, quindi una banda d’incertezza della stessa ampiezza a ogni livello sarebbe poco informativa.

L’ultimo pannello confronta i quantili dei residui osservati con quelli di una normale. Alle estremità i punti si allontanano dalla diagonale. La distanza rende visibili gli errori estremi che la normale di riferimento rappresenta male.

| Modello | Residuo medio | Mediana | DS | Asimmetria | Curtosi in eccesso | R² |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${residual_rows}

Medie vicine a zero convivono con mediane positive, perché alcune sottostime molto grandi possono compensare sovrastime più piccole. L’asimmetria negativa e la curtosi in eccesso elevata sono coerenti con code pesanti e una coda più pronunciata sul lato delle sottostime. L’R² confronta l’errore quadratico con quello di una previsione costante pari alla media dei target del campione. Il confronto con la persistenza risponde alla domanda operativa su un riferimento disponibile all’emissione.

### 11.7 Quanto si somigliano gli errori nel tempo

${evidence_residual_acf}

![Autocorrelazione dei residui](../outputs/analysis/figures/residual_autocorrelation.png)

**Figura 26.** Autocorrelazione dei residui da 1 a 48 ore, in media sulle dodici stazioni.

Qui confrontiamo gli errori della stessa centralina a distanza di alcune ore. A un’ora le correlazioni sono ${acf_ridge_1} per Ridge, ${acf_forest_1} per la foresta, ${acf_boosting_1} per il boosting e ${acf_knn_1} per il k-NN. Più previsioni consecutive possono mancare lo stesso episodio. Inoltre quando facciamo una previsione a sei ore, la risposta di una previsione emessa soltanto un’ora prima è ancora futura.

A sei ore l’errore della previsione precedente comincia a essere osservabile, se la misura arriva puntuale. Qui le correlazioni medie sono ${acf_ridge_6}, ${acf_forest_6}, ${acf_boosting_6} e ${acf_knn_6}. A 24 ore sono ${acf_ridge_24}, ${acf_forest_24}, ${acf_boosting_24} e ${acf_knn_24}. Tra stazioni, a sei ore, gli intervalli dei valori osservati vanno da ${acf_ridge_6_min} a ${acf_ridge_6_max} per Ridge, da ${acf_forest_6_min} a ${acf_forest_6_max} per la foresta, da ${acf_boosting_6_min} a ${acf_boosting_6_max} per il boosting e da ${acf_knn_6_min} a ${acf_knn_6_max} per il k-NN. Sono correlazioni descrittive. Il progetto non verifica se si possa sfruttarle per correggere nuove previsioni.

### 11.8 Quante previsioni scendono sotto zero

${evidence_diagnose}

Nel test le previsioni negative sono 1.048 per Ridge locale e 1.033 per Ridge di rete, 26 e 40 per il boosting e zero per la foresta e per il k-NN. L’analisi mostra la frequenza con cui le previsioni violano il vincolo fisico. L’effetto di portarle a zero è stato misurato in validazione nella sezione 10.5.

### 11.9 Quanto cambia il vantaggio tra stazioni e mesi

${evidence_station_change}

![Guadagno per stazione](../outputs/analysis/figures/station_change.png)

**Figura 27.** Δ MAE per stazione. A sinistra dello zero il MAE diminuisce con la rete.

Tutti e quattro i modelli riducono il MAE in tutte le dodici stazioni. Il guadagno più piccolo di Ridge è a Dingling, con Δ MAE ${dingling_ridge_change} µg/m³, mentre per foresta, boosting e k-NN è ${dingling_forest_change}, ${dingling_boosting_change} e ${dingling_knn_change}. Nello sviluppo Dingling ha la mediana più bassa, ${dingling_median} µg/m³, e la correlazione media più bassa con gli altri siti, ${dingling_correlation}. Il residuo medio di Ridge passa da ${dingling_ridge_bias_local} a ${dingling_ridge_bias_network} µg/m³, quindi cresce la sovrastima media.

Una spiegazione possibile è che il livello comune della rete spinga verso l’alto la previsione per un sito con concentrazioni più basse. Anche a Huairou e Changping, con correlazioni medie simili (${huairou_correlation} e ${changping_correlation}), la sovrastima media cresce, ma il MAE scende di più. Le caratteristiche osservate sono quindi indizi da approfondire. Nel MAE complessivo ogni previsione ha lo stesso peso, perciò le stazioni con più target osservati pesano di più.

![Δ MAE nei periodi](../outputs/analysis/figures/period_variability.png)

**Figura 28.** Variazione del MAE nei quattro blocchi di validazione e nei sei mesi di test.

A sinistra i modelli sono ristimati prima di ogni blocco. A destra i modelli sono fissi in tutti i mesi. Le differenze restano sotto zero, con ampiezze diverse. Nel test il guadagno più grande si vede a dicembre per il boosting e a febbraio per Ridge.

### 11.10 Errori nei picchi

${evidence_band_change}

![Errore per fascia di concentrazione](../outputs/analysis/figures/band_errors.png)

**Figura 29.** MAE e residuo medio dei modelli di rete, per fascia di concentrazione osservata.

**Da dire.** Il punto più delicato emerge quando guardiamo le concentrazioni più alte. La rete aiuta anche in quella fascia, soprattutto il boosting, ma le previsioni rimangono spesso molto sotto le misure. Lì boosting e Ridge con la rete sono quasi alla pari, con un errore medio di circa 148 microgrammi, contro circa 33 sull’intero test.

Fissiamo le soglie sull’addestramento finale. Il 90° percentile è 179 µg/m³ e il 99° è 354 µg/m³. Nel test contiamo 42.674 casi sotto 179, 6.995 da 179 a meno di 354 e 1.394 da 354 in su. Il 2,73% cade nella fascia alta. La soglia è il 99° percentile dell’addestramento e la quota nel test dipende dalla distribuzione del periodo.

Nella fascia superiore il MAE di Ridge passa da 152,75 a 148,45 µg/m³, quello della foresta da 164,60 a 158,05, quello del boosting da 160,24 a 148,20 e quello del k-NN da 164,07 a 158,91. Per leggere il miglioramento percentuale dividiamo la riduzione per il MAE locale della stessa fascia. Sotto P90, tra P90 e P99 e da P99 in su, il guadagno percentuale è rispettivamente ${gain_share_ridge_low}, ${gain_share_ridge_mid} e ${gain_share_ridge_high} in Ridge, ${gain_share_forest_low}, ${gain_share_forest_mid} e ${gain_share_forest_high} nella foresta, ${gain_share_boosting_low}, ${gain_share_boosting_mid} e ${gain_share_boosting_high} nel boosting, ${gain_share_knn_low}, ${gain_share_knn_mid} e ${gain_share_knn_high} nel k-NN.

Con la rete, i residui medi sotto P90 sono ${band_bias_ridge_low}, ${band_bias_forest_low}, ${band_bias_boosting_low} e ${band_bias_knn_low} µg/m³, nell’ordine Ridge, foresta, boosting e k-NN. Tra P90 e P99 diventano ${band_bias_ridge_mid}, ${band_bias_forest_mid}, ${band_bias_boosting_mid} e ${band_bias_knn_mid}. Da P99 in su scendono a ${band_bias_ridge_high}, ${band_bias_forest_high}, ${band_bias_boosting_high} e ${band_bias_knn_high}. In quest’ultima fascia la loro entità è vicina al MAE. Gran parte dell’errore viene da sottostime. Le fasce dipendono dal valore osservato dopo l’emissione, quindi questa diagnostica serve a capire gli errori a posteriori.

La rarità dei picchi e l’assenza di previsioni meteorologiche tra gli ingressi sono possibili spiegazioni da verificare.

### 11.11 Che cosa sappiamo sulle ore senza target

${evidence_missing_targets}

Usiamo le altre stazioni all’ora del **target** come contesto per le ore in cui manca la misura futura locale. Nei casi senza target ma con contesto disponibile, la mediana della rete è ${missing_target_median} µg/m³. Negli altri casi con contesto e target osservato è ${observed_target_median} µg/m³. Alla soglia di ${missing_target_p90_limit} µg/m³ le quote sono ${missing_target_share_p90} e ${observed_target_share_p90}. Tra i casi che possiamo confrontare, il contesto di rete non indica una concentrazione delle assenze nelle ore con livelli di rete più alti. Per ${missing_target_without_context} dei ${missing_target_cases} casi mancanti non è disponibile neppure il contesto. In ogni caso il confronto riguarda le altre stazioni, quindi lascia aperta la distribuzione delle concentrazioni locali mancanti.

### 11.12 La segnalazione dei superamenti

**Da dire.** Torniamo alla domanda sui superamenti. Prendiamo le previsioni già ottenute per il test e simuliamo le segnalazioni con i livelli scelti in validazione. Poi, per ogni stazione e ogni ora, controlliamo se sei ore dopo la concentrazione osservata ha raggiunto 179 microgrammi per metro cubo.

Torniamo all’esempio delle otto del mattino e delle due del pomeriggio. Tra i casi in cui alle due il PM₂.₅ è almeno pari alla soglia, distinguiamo quelli con misura delle otto già alta da quelli in cui alle otto siamo ancora sotto soglia. Nel riepilogo questi ultimi sono indicati come eventi «nuovi».

${evidence_alerts}

![Eventi segnalati e precisione delle allerte](../outputs/analysis/figures/alert_scores.png)

**Figura 30.** A sinistra, recall e precisione delle segnalazioni ai livelli scelti in validazione. A destra, recall dei superamenti in base al livello misurato all’emissione.

**Da dire.** La persistenza avrebbe segnalato il 67% dei superamenti, con una precisione del 71%. Tutti i modelli ne trovano di più, fino all’80%, ma quanto sono corrette le segnalazioni cambia da modello a modello. Il boosting e la logistica con la rete raggiungono percentuali molto vicine. Guardate anche il pannello di destra. Quando alle otto la misura è ancora sotto la soglia, la persistenza con il livello scelto non segnala nessuno dei superamenti delle due. Il boosting con la rete ne individua circa il 47%. Qui vediamo il valore di una previsione rispetto alla sola osservazione del momento.

Per leggere i numeri del riepilogo, i 50.435 casi comuni comprendono 8.322 eventi. Il boosting di rete ne segnala 6.638, ne manca 1.684 e produce 2.891 falsi allarmi. Il recall si calcola dividendo 6.638 per 8.322. La precisione si calcola dividendo 6.638 per tutte le segnalazioni, pari a 6.638 più 2.891.

Nei 2.518 superamenti con misura iniziale sotto soglia, aggiungere la rete porta il recall dall’8,6% al 21,8% per Ridge, dal 34,2% al 45,4% per la foresta, dal 34,4% al 47,4% per il boosting e dal 30,3% al 37,8% per la logistica. Nel k-NN scende leggermente, dal 40,6% al 39,2%, mentre il livello di avviso cresce da 150 a 160 µg/m³. È importante ricordare che cambiano sia gli ingressi sia il livello scelto. La precisione media, che considera l’ordinamento dei punteggi a diversi livelli di avviso, migliora con la rete per tutti. Queste percentuali confrontano la misura iniziale con quella a sei ore. Per sapere quanto prima inizi davvero un episodio servirebbe studiare anche le ore intermedie.

Per vedere quanto conti la definizione di evento, proviamo soglie da 50 a 350 µg/m³. Per ciascuna soglia scegliamo in validazione i livelli della persistenza e dei regressori. La regressione logistica è confrontata con gli altri modelli per l’evento al P90. Stimiamo inoltre l’incertezza delle differenze di recall e precisione al P90 con 10.000 ricampionamenti appaiati di blocchi di sette giorni, come per il MAE.

${evidence_alert_sweep}

![Precisione e quota di eventi segnalati](../outputs/analysis/figures/alert_curves.png)

**Figura 31.** In alto, recall e precisione al variare della soglia dell’evento. In basso, evento al P90 e tutti i livelli di avviso; i rombi indicano quelli scelti in validazione.

**Da dire.** I due pannelli ci raccontano due cose diverse. In alto cambiamo la soglia che definisce l’evento, quindi cambiano anche i superamenti che cerchiamo. In basso teniamo fermo il P90 e spostiamo soltanto il livello di avviso. Possiamo vedere quanta precisione otteniamo, per esempio, se vogliamo trovare circa il 67% dei superamenti come la persistenza. Le curve dei modelli indicano una precisione intorno al 75–76%, contro il 71% della persistenza.

Questa lettura a parità di recall è fatta sulle curve del test ed è descrittiva. Alle soglie più alte l’ordine fra i metodi cambia da una soglia all’altra, perché in validazione il livello è scelto su pochi eventi.

Gli intervalli al 95% aiutano a capire quanto siano stabili le differenze osservate. Il recall di tutti i modelli di rete supera quello della persistenza di 5,8–13,3 punti percentuali, con intervalli interamente positivi. Per la precisione, gli intervalli comprendono lo zero in tutti i casi. Fra boosting e logistica di rete, entrambe le differenze hanno intervalli che comprendono lo zero. I risultati sono vicini e non dimostrano l'equivalenza dei metodi.

Confrontando le versioni locale e di rete, il recall aumenta per Ridge (+3,6 punti), foresta (+4,9), boosting (+5,1) e logistica (+2,0). Per il k-NN il recall diminuisce di 1,7 punti e la precisione aumenta di 3,6. I dati dei singoli gruppi «già alti» e «nuovi» sono descrittivi.

**Da dire.** Abbiamo valutato quanto le previsioni potrebbero aiutare a riconoscere concentrazioni elevate. Non abbiamo costruito un sistema di allerta, perché lavoriamo su dati storici e non inviamo avvisi reali. Per farlo servirebbero una soglia di intervento condivisa, una scelta che tenga conto di quanto pesano i falsi allarmi e gli eventi mancati, misure disponibili in tempo utile e un processo che produca e invii gli avvisi.

La scelta del criterio F1 è stata introdotta dopo una prima analisi dei risultati sul test, anche se i livelli sono calcolati soltanto in validazione. Prima di un impiego operativo occorrerebbe quindi verificare la procedura su un periodo futuro indipendente.

## 12. Che cosa possiamo concludere

**Da dire.** Per le dodici stazioni osservate, aggiungere le informazioni delle altre centraline migliora la previsione a sei ore con tutti e quattro i modelli. Abbiamo visto inoltre che si possono individuare più superamenti rispetto alla persistenza. Anche il boosting e la logistica, che ottengono i recall più alti, mancano circa un superamento su cinque. Il risultato ci aiuta a capire come le previsioni potrebbero supportare una futura allerta e quali errori rimangono da affrontare. Grazie.

Il risultato vale per i siti osservati, l’orizzonte di sei ore, i modelli e gli ingressi provati e un unico periodo di test da settembre a febbraio. Le altre stazioni entrano attraverso due componenti, che non conservano l’identità delle singole centraline. Quando le altre stazioni non hanno misure, le componenti si calcolano su valori mediani di addestramento e il modello non distingue questo caso. Il 2,04% dei candidati di test ha il target mancante. Per trasferire il confronto a una nuova stazione, servirebbe tenerla fuori dall’addestramento e misurare le previsioni su di essa. Per verificare l’uso in tempo reale, la prima prova sarebbe ricostruire gli ingressi con gli orari effettivi di disponibilità delle misure.

Per ricostruire il lavoro, `config.toml` conserva date, ritardi e iperparametri, mentre `uv.lock` fissa le dipendenze. Il caricatore verifica l’impronta dell’archivio. I comandi e il loro ordine sono nel README del progetto. Gli output salvati consentono di ricavare le previsioni per stazione e ora, ricalcolare i residui, ripetere il confronto sui casi comuni e ricostruire la simulazione delle segnalazioni sopra soglia con `diagnose-alerts`.

# Domande da preparare per la discussione

## Dati e costruzione del problema

### Che cosa contiene il vostro Data Quality Report?

Per ogni variabile dello sviluppo, quante misure ha, quante mancano, quanti valori distinti assume e come si distribuisce. Accanto controlliamo le incoerenze: PM₂.₅ superiore al PM₁₀ nel 5,86% delle ore, meteo identico in due coppie di stazioni, poche sequenze di valori costanti e massimi ripetuti.

### La variabile target è sbilanciata?

Sì. La distribuzione è asimmetrica e, con la soglia a 179 µg/m³, gli eventi sono il 10% dei casi, fra l’1% di agosto e il 19% di ottobre. Per questo non usiamo l’accuratezza: guardiamo recall, precisione e F1 e scegliamo il livello di avviso in validazione. Non abbiamo ricampionato le classi né pesato gli errori.

### Perché parlate di regressione?

La risposta principale è una concentrazione numerica, quindi il problema è di regressione. Per i superamenti ci interessa invece una risposta binaria: l’evento si verifica oppure no. Possiamo partire dalle concentrazioni previste e applicare una regola di segnalazione, oppure stimare direttamente la probabilità dell’evento con una regressione logistica.

### Perché controllare ogni chiave stazione e ora?

Il totale delle righe resterebbe identico se avessimo un’ora duplicata e un’ora mancante. Controllando il calendario per ogni stazione possiamo associare ogni previsione alla misura dell’ora esatta.

### Come trattate un ingresso o un target mancante?

Per gli ingressi numerici Ridge, k-NN e logistica usano la mediana appresa sull’addestramento e gli alberi gestiscono i mancanti al loro interno. Fanno eccezione le altre stazioni: prima di calcolare le componenti, una misura mancante prende la mediana di addestramento per tutti i modelli. Il target è la misura che serve a imparare o a giudicare la previsione. Se manca, quel caso si conta a parte e resta fuori dall’addestramento e dall’errore.

### Perché la correlazione tra le stazioni non basta a rispondere alla domanda?

Misura quanto due centraline si muovono insieme. Per capire se conoscere le altre aiuti a prevedere la concentrazione futura, confrontiamo due configurazioni dello stesso modello sulle stesse righe.

## Validazione, modelli e metriche

### Quale orario decide se il caso è di test?

L’ora del target decide a quale periodo appartiene la previsione. La prima ora di emissione del periodo fissa l’ultimo dato utilizzabile per addestrare. I target di addestramento devono avere un’ora strettamente precedente.

### Una misura del test può essere usata come ingresso?

Sì. Una previsione fatta a ottobre usa le osservazioni arrivate entro la sua emissione, comprese quelle di ottobre. I parametri dei modelli rimangono quelli stimati prima della prima emissione del test.

### Perché imparare la standardizzazione solo sull’addestramento?

Media e deviazione standard dipendono dalle misure. Stimarle anche con il periodo futuro cambierebbe la trasformazione usando informazioni indisponibili all’epoca della previsione.

### Come distinguete foresta e boosting?

La foresta addestra alberi su campioni diversi e ne media le previsioni. Il boosting aggiunge correzioni in sequenza. Più foglie rendono ogni correzione più articolata, più iterazioni aggiungono passaggi e il tasso di apprendimento stabilisce il peso di ciascun passaggio.

### Perché usate la PCA?

Per ridurre la dimensionalità. Le undici stazioni diverse da quella da prevedere sono molto correlate, e due componenti ne conservano oltre il 90% della variabilità. I modelli ricevono due colonne al posto di undici.

### Come fate a non usare il futuro nel calcolare le componenti?

I pesi, le mediane, le medie e le deviazioni standard si stimano sulle righe di addestramento di ogni blocco e si applicano poi ai dati successivi. Nel test si stimano una sola volta, sui dati precedenti alla prima emissione.

### La logistica è un modello migliore degli altri per le allerte?

Nel nostro confronto boosting e logistica di rete ottengono recall e precisione molto vicini e gli intervalli delle differenze comprendono lo zero. Prima di preferire uno dei due, valuterei quanto pesano i falsi allarmi e i superamenti mancati. La precisione media del boosting è leggermente più alta. Questo mostra che anche le previsioni numeriche possono essere informative per una decisione di superamento.

### Perché il livello di avviso non è uguale alla soglia dell’evento?

Se la concentrazione futura sarà 180 µg/m³, il modello potrebbe prevederne 155. Segnalando soltanto da 180, perderemmo quell’evento. Con un livello più basso possiamo riconoscerne di più, ma rischiamo più falsi allarmi. Per questo scegliamo il livello in validazione con la F1.

### Perché avete mantenuto le impostazioni del confronto principale?

Le impostazioni comuni tengono fisso il modello mentre variano gli ingressi. La ricerca su Ridge e boosting misura quanto dipendono da quelle scelte. Nel boosting il migliore guadagno osservato è piccolo rispetto alla differenza tra locale e rete.

### Qual è il segnale di sovradattamento più chiaro?

Nel boosting, aumentando le iterazioni oltre il minimo di validazione, la stima migliora ancora sui dati di addestramento ma peggiora sui dati futuri degli stessi blocchi. La prova tiene fissi i periodi mentre cambia la flessibilità del modello.

## Lettura dei risultati

### Il boosting è sempre il modello migliore?

Ha il MAE più basso sull’intero test. Nella fascia di concentrazione più alta Ridge con la rete è quasi alla pari, e nelle segnalazioni il recall più alto è della foresta. Il risultato dipende dal gruppo di casi e dalla metrica che ci interessa.

### Un P99 identifica esattamente l’uno per cento del test?

La soglia è stimata sull’addestramento. Quanti target del test superano quella soglia dipende dal periodo di test, oltre che dalla regola adottata per i valori uguali alla soglia.

### Che cosa significa guadagnare circa due microgrammi per metro cubo?

È quanto diminuisce in media l’errore assoluto confrontando le due configurazioni dello stesso modello. Lo leggiamo nel contesto di un MAE sopra 30 µg/m³ e degli errori ancora grandi sui picchi.

### Si può dedurre che una stazione ne influenzi un’altra?

Il risultato stabilisce che le misure di rete migliorano la previsione nel confronto svolto. Per capire se esiste un effetto causale servirebbe distinguere fenomeni come fonti comuni, meteo e trasporto degli inquinanti.

### Usereste il modello per un’allerta?

Abbiamo simulato le segnalazioni sul test. Per un vero servizio di allerta sceglierei con i destinatari la soglia di intervento e il costo dei due tipi di errore. Verificherei quando arrivano le misure, realizzerei il processo che genera e invia gli avvisi e lo proverei su dati indipendenti e cronologicamente successivi. La diagnostica mostra che diversi superamenti rimangono difficili da prevedere.

### Come verificate il lavoro e come dichiarate l’uso dell’IA?

La relazione contiene la dichiarazione d’uso. Per verificare un risultato scegliamo una riga di previsione salvata, controlliamo stazione e orario e ricostruiamo il residuo. Con tutte le righe ammissibili si ricavano poi le metriche e il confronto appaiato.

# Riferimenti per prepararsi

- Per la tabella di analisi, la qualità dei dati e le correlazioni, ripassare le sezioni 2.4–2.6 e 3.2–3.3 della dispensa.
- Per i modelli, consultare le sezioni 5.3–5.5 sugli alberi, 6.2–6.3 sul k-NN, 7.1 sulla regressione lineare, 7.4 sulla logistica e 10.3 su Ridge. La PCA è nella sezione 3.4, matrice di confusione e curva ROC nelle sezioni 8.3–8.4. Le sezioni 8.2, 8.5, 11 e 13.4 collegano partizioni, metriche, validazione e perdita di addestramento.
- Per i riscontri del progetto, partire da `outputs/data_quality.json`, `outputs/development_targets.json` e `outputs/holdout_evaluation.json`. Gli intervalli sono in `outputs/holdout_uncertainty.json`. Ricerca degli iperparametri e residui sono in `outputs/analysis/hyperparameter_search.json` e `outputs/analysis/residual_diagnostics.json`.
- Fonte dei dati. Chen, S. (2017), *Beijing Multi-Site Air Quality*, UCI Machine Learning Repository. DOI 10.24432/C5RK5G.
