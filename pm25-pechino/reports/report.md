# Sintesi

Lo studio valuta se le misure di PM₂.₅ delle altre stazioni di Pechino migliorino la previsione della concentrazione nella stazione osservata a sei ore. Per ciascun modello confrontiamo, sugli stessi casi, una configurazione con storia locale, meteo e calendario con una che aggiunge le prime due componenti principali del PM₂.₅ delle altre stazioni all’ora di emissione. Si utilizzano Ridge, Random Forest, gradient boosting a istogrammi e k vicini pesati (k-NN), con blocchi cronologici di validazione e un periodo successivo riservato al test.

Nel periodo di test la configurazione di rete riduce l’errore assoluto medio in tutti e quattro i modelli. Ridge ottiene la maggiore riduzione rispetto alla propria versione locale, mentre il boosting con gli ingressi di rete registra l’errore medio più basso. Il risultato mostra che le misure delle altre stazioni contengono informazione utile per prevedere il PM₂.₅ nelle dodici stazioni e nei sei mesi esaminati. L’analisi delle componenti principali, condotta sui dati di sviluppo, mostra che le stazioni condividono gran parte della variabilità, perciò due componenti bastano a conservarne oltre il 90%.

Lo studio esamina inoltre la capacità dei modelli di prevedere concentrazioni elevate con lo stesso anticipo di sei ore. Si definisce un evento quando il PM₂.₅ futuro raggiunge il 90° percentile dell’addestramento. Per simulare le segnalazioni si confrontano la concentrazione prevista dai modelli di regressione e la probabilità di superamento stimata da una regressione logistica con livelli di decisione scelti in validazione, massimizzando la F1. Nel test, i modelli individuano dal 69,4% all’80,4% dei superamenti, rispetto al 67,1% della persistenza, con una precisione compresa fra il 65,5% e il 73,3%. Il boosting e la logistica di rete ottengono prestazioni vicine, mentre rimangono difficili da prevedere le concentrazioni più estreme.

La valutazione delle segnalazioni si svolge a posteriori su dati storici. Il progetto non realizza un sistema di allerta operativo e non invia avvisi. I risultati aiutano a comprendere in quali condizioni le previsioni potrebbero supportare una futura allerta. Un’applicazione reale richiederebbe una soglia di intervento condivisa, una scelta del livello di avviso orientata ai costi degli errori, la verifica dei tempi di disponibilità delle misure, un servizio di comunicazione e una valutazione su dati futuri indipendenti.

# 1. La domanda dello studio

## 1.1 Il contesto che immaginiamo e perché studiarlo

L’Organizzazione mondiale della sanità indica il particolato fine come causa di malattie cardiovascolari, respiratorie e tumori. Il PM₂.₅ è il particolato con diametro aerodinamico fino a 2,5 micrometri e la sua concentrazione nell’aria si misura in µg/m³. Una centralina dice quanto ce n’è adesso. Chi deve organizzare le ore successive avrebbe bisogno di sapere quanto ce ne sarà.

Il contesto che immaginiamo è un servizio ambientale cittadino che, a ogni ora, stima per ciascuna centralina la concentrazione di sei ore dopo. Un possibile destinatario è chi gestisce le attività all’aperto di una scuola vicina alla centralina. Alle otto del mattino deve decidere se confermare l’attività delle due del pomeriggio. Sei ore lasciano il tempo di controllare il segnale, avvisare e spostare l’attività. Le decisioni possibili comportano due errori diversi. Un superamento non segnalato lascia le persone esposte. Una segnalazione sbagliata fa rinunciare a un’attività senza motivo e, se si ripete, toglie credibilità agli avvisi. Il progetto misura entrambi gli errori e non stabilisce quanto pesi ciascuno, perché dipende da chi decide.

Lo scenario serve a orientare lo studio e non descrive un servizio esistente. L’analisi assume che le misure dell’ora di emissione siano già accessibili quando si fa la previsione. Il dataset non registra quando ogni misura è stata pubblicata, quindi l’assunzione resta da verificare.

## 1.2 Le domande dello studio

La rete di Pechino conta più centraline. L’inquinamento si sposta e interessa aree estese, quindi ciò che le altre stazioni misurano adesso potrebbe anticipare ciò che accadrà nella stazione che interessa. Da questa idea nascono quattro domande.

1. Le misure contemporanee delle altre stazioni riducono l’errore della previsione a sei ore, rispetto a storia locale, meteo e calendario?
2. Il risultato resta lo stesso con famiglie di modelli diverse?
3. Le previsioni permettono di anticipare le concentrazioni elevate, e con quanti falsi allarmi?
4. In quali stazioni, periodi e livelli di concentrazione il modello sbaglia di più?

## 1.3 La natura del problema di apprendimento

Si indica con <i>t</i> l’ora di emissione e con <i>y</i><sub>s,t</sub> la concentrazione nella stazione <i>s</i> a quell’ora. Il valore da prevedere, o **target**, è <i>y</i><sub>s,t+h</sub>, con orizzonte <i>h</i> fissato a **${horizon_hours} ore**.

Il compito principale è una **regressione supervisionata**: la risposta è una grandezza numerica e, in addestramento, a ogni insieme di ingressi è associata la concentrazione poi misurata. Il secondo compito è una **classificazione binaria**, con le classi «la soglia sarà superata» e «non sarà superata» a sei ore. Si può decidere la classe partendo dalla concentrazione prevista oppure stimando direttamente la probabilità dell’evento. Le due strategie sono confrontate sugli stessi periodi con le metriche della sezione 6.1.

I dati sono dodici serie temporali orarie misurate in parallelo. Le trasformiamo in una tabella in cui ogni riga è un esempio, fatto di una stazione, un’ora di emissione, gli ingressi noti in quel momento e il valore di sei ore dopo. Il modello prevede direttamente quell’ora, senza passare dalle cinque intermedie. Per le dodici stazioni si stima un solo modello, che non riceve il nome della stazione tra gli ingressi. Le righe non sono indipendenti, perché ore vicine si somigliano e stazioni diverse condividono la stessa giornata. Per questo la valutazione divide i dati in ordine di tempo e il ricampionamento dell’incertezza lavora a blocchi di giorni. L’obiettivo è predittivo: un ingresso utile alla previsione non per questo è una causa dell’inquinamento.

## 1.4 A cosa possono servire i risultati

Nel contesto immaginato i risultati servono a quattro cose. La prima è una stima numerica per stazione, da accompagnare con l’errore medio misurato. La seconda è la simulazione delle segnalazioni, che per un dato livello di avviso dice quanti superamenti si intercettano e quante segnalazioni sono sbagliate. La terza riguarda la conoscenza del fenomeno, cioè quanta informazione utile viene dalle altre stazioni rispetto alla storia locale. La quarta riguarda i dati stessi: dove mancano, dove sono incoerenti e quali stazioni condividono il meteo sono indicazioni per chi gestisce la rete. L’uso operativo richiederebbe le verifiche elencate nella sezione 12.2.

# 2. Dati e controllo di qualità

## 2.1 Le osservazioni e le variabili

Il dataset *Beijing Multi-Site Air Quality* raccoglie dodici CSV orari, uno per stazione, dal 1° marzo 2013 al 28 febbraio 2017, ed è distribuito con licenza CC BY 4.0. Secondo la documentazione UCI, le misure di qualità dell’aria vengono dal centro di monitoraggio ambientale di Pechino e quelle meteorologiche dalla stazione dell’amministrazione meteorologica cinese più vicina a ciascun sito. Un’osservazione è la coppia formata da una stazione e un’ora. Il primo record permette di vedere com’è fatta.

${evidence_source_row}

| Variabile | Significato e unità | Tipo | Ruolo nel progetto |
| :--- | :--- | :--- | :--- |
| `No` | Numero di riga nel file | Identificativo | Non usata |
| year, month, day, hour | Data e ora della misura | Temporali | Chiave; mese e ora diventano ingressi |
| `station` | Nome del sito, dodici valori | Categorica | Chiave; non è un ingresso |
| `PM2.5` | Particolato fino a 2,5 µm, µg/m³ | Continua | Target, ritardi locali e componenti delle altre stazioni |
| `PM10` | Particolato fino a 10 µm, µg/m³ | Continua | Controllo di coerenza |
| SO2, NO2, CO, O3 | Gas inquinanti, µg/m³ | Continue | Non usate come ingressi |
| TEMP, DEWP | Temperatura e punto di rugiada, °C | Continue | Ingressi |
| `PRES` | Pressione atmosferica, hPa | Continua | Ingresso |
| `RAIN` | Precipitazione, mm | Continua | Ingresso |
| `wd` | Direzione del vento | Categorica | Ingresso |
| `WSPM` | Velocità del vento, m/s | Continua | Ingresso |

PM10 e i gas restano fuori dagli ingressi per tenere ristretto l’insieme locale, così il confronto isola il contributo delle altre stazioni. Non è stato verificato se ridurrebbero l’errore.

## 2.2 Calendario e valori mancanti

Il comando `inspect-data` verifica l’intestazione comune e legge i CSV dall’archivio `${evidence_archive}`. L’identità del file è controllata tramite l’impronta SHA-256 `${evidence_archive_digest}`. Il riepilogo è salvato in `outputs/data_quality.json`.

${evidence_overview}

Un conteggio totale potrebbe coincidere con il numero atteso anche in presenza di un’ora mancante e di un duplicato. Il controllo confronta quindi le chiavi stazione-ora con un calendario costruito indipendentemente dai file. Le colonne `Expected` e `Observed` distinguono ore attese e presenti. `Dupl.keys`, `Missing` e `Outside` indicano duplicati, ore assenti e ore fuori dal periodo dichiarato.

${evidence_station_hours}

Le ${observed_station_hours} coppie osservate coincidono con le ${expected_station_hours} attese nelle ${station_count} stazioni. I conteggi per duplicati, ore assenti e ore fuori calendario sono rispettivamente ${duplicate_station_hours}, ${missing_station_hours} e ${outside_station_hours}. È quindi possibile associare una previsione all’ora esatta del target senza ambiguità sulla riga.

Una riga presente può comunque contenere una misura assente. Il riepilogo distingue i marcatori `NA` dalle celle vuote.

${evidence_missing_columns}

Per il PM₂.₅ il conteggio è di ${target_missing_count} misure, pari al ${target_missing_share}.

# 3. Divisione tra sviluppo e test

Il protocollo riserva l’ultimo periodo come **hold-out cronologico**. Nello sviluppo si impostano il confronto e le analisi di validazione. Sul periodo successivo si misura la prestazione delle configurazioni fissate. Una separazione casuale delle singole righe potrebbe collocare in addestramento osservazioni vicine ai casi di valutazione o temporalmente successive. Il confine cronologico rispecchia la disponibilità delle informazioni quando il modello è chiamato a prevedere.

${evidence_split}

Il test inizia il **${test_start}**, sulla base dell’ora del **target**. Il riepilogo precedente conta le righe originali in base all’ora dell’osservazione. I conteggi dei casi di previsione, che legano due orari, sono presentati nella sezione 4. Il periodo finale va da settembre 2016 a febbraio 2017 e include le stesse stazioni dello sviluppo. La prestazione stimata è quindi riferita al futuro di siti già osservati e a sei mesi del calendario.

## 3.1 Report di qualità dei dati

Il **Data Quality Report** (DQR) riassume ogni variabile prima di modellare: quanti valori ha, quanti mancano, quanti sono diversi fra loro (la **cardinalità**) e come si distribuiscono. Lo calcoliamo sul solo sviluppo, per non guardare il periodo di test.

${evidence_dqr_numeric}

${evidence_dqr_categorical}

Le assenze restano sotto il 6% in tutte le variabili. Il CO è la più incompleta, con il 5,28%, mentre le misure meteorologiche sono quasi complete. Negli inquinanti la media supera la mediana: la maggior parte delle ore ha valori moderati e poche ore molto alte spostano la media. I massimi sono lontani dal terzo quartile, per esempio 999 contro 108 per il PM₂.₅. Il CO ha solo 132 valori distinti fra 100 e 10.000, segno che è registrato con una risoluzione più grossolana degli altri gas. La direzione del vento ha sedici categorie e nessuna prevale: la più frequente copre il 9,4% delle ore. Le stazioni hanno tutte lo stesso numero di righe. Nessuna variabile è costante.

## 3.2 Disponibilità del PM₂.₅ nello sviluppo

${evidence_dev_missing}

${figure_station_missingness}

**Figura 1.** Quota di PM₂.₅ mancante per stazione e mese. Ogni quota usa come denominatore le ore attese per il sito e il mese corrispondenti.

Nello sviluppo mancano ${development_missing_count} misure di PM₂.₅ su ${development_count} osservazioni, pari al ${development_missing_share}. La Figura 1 mostra che la disponibilità varia sensibilmente. Ad Aotizhongxin, nel dicembre 2014, mancano 357 misure su 744. Una quota media relativamente bassa può quindi convivere con lunghi periodi in cui la storia locale è incompleta.

## 3.3 Durata delle interruzioni

Il controllo raggruppa, per ciascuna stazione, le ore adiacenti con riga presente e PM₂.₅ mancante. Una misura disponibile o un’interruzione del calendario chiuderebbe la sequenza.

${evidence_runs}

${figure_missing_runs}

**Figura 2.** Interruzioni nello sviluppo, raggruppate per durata. A sinistra è riportato il numero di sequenze. A destra si contano le ore coperte complessivamente da ogni gruppo.

${missing_run_findings} Le sequenze di un’ora sono 1.459, mentre 39 interruzioni di almeno un giorno coprono 2.410 ore. Il numero di interruzioni descrive la frequenza delle interruzioni osservate. Le ore che essi coprono descrivono invece quanto a lungo le previsioni possono perdere insieme più misure recenti.

## 3.4 Incoerenze, valori sospetti e ridondanze

Un valore presente può comunque essere sbagliato. Questi controlli confrontano tra loro colonne, stazioni e ore consecutive.

${evidence_consistency}

Il PM₂.₅ è una parte del PM₁₀, quindi non dovrebbe superarlo. Succede invece in 21.156 ore, il 5,86% di quelle con entrambe le misure, e in 14.412 lo scarto supera 10 µg/m³. La documentazione non ne indica la causa. Possibili spiegazioni, da verificare, sono strumenti o tempi di campionamento diversi. L’indicazione è che il PM₂.₅ ha un’incertezza di misura, che nessun modello può eliminare.

Changping e Dingling hanno serie meteorologiche identiche, come Dongsi e Tiantan, coerentemente con l’abbinamento alla stazione meteorologica più vicina. Il meteo dei dodici siti contiene quindi meno informazione indipendente di quanto il numero di colonne faccia pensare.

Le sequenze di almeno dodici ore con lo stesso PM₂.₅ sono 16, per 282 ore: possono indicare uno strumento bloccato, ma sono una quota minima dei dati. Il massimo del CO, 10.000, compare 43 volte. Un valore tondo ripetuto fa pensare a un limite di registrazione, ipotesi che richiederebbe la scheda dello strumento. I controlli sui valori fisicamente impossibili e sui picchi di PM₂.₅ sono nella sezione 5.6.

## 3.5 Piano di qualità dei dati

La tabella raccoglie le criticità e il trattamento adottato. Conserviamo i dati originali: le trasformazioni si applicano agli ingressi dei modelli.

| Criticità | Dove | Trattamento | Conseguenza |
| :--- | :--- | :--- | :--- |
| PM₂.₅ mancante all’ora del target | Target | Esempio escluso da addestramento e metrica | L’errore si misura solo dove il valore esiste |
| Ritardi o meteo mancanti | Ingressi | Mediana di addestramento per Ridge, k-NN e logistica; foresta e boosting gestiscono i mancanti | Dopo lunghe interruzioni l’ingresso è poco informativo |
| Direzione del vento mancante | `wd` | Categoria dedicata | Nessuna riga persa |
| PM₂.₅ mancante in altre stazioni | Componenti | Mediana di addestramento prima della PCA | La componente è meno fedele in quelle ore |
| Concentrazioni molto alte | PM₂.₅ | Conservate | Gli errori sui picchi si analizzano a parte |
| PM₂.₅ superiore al PM₁₀ | PM₂.₅, PM₁₀ | Nessuna correzione; il PM₁₀ non è un ingresso | Incertezza di misura sul target |
| Massimi ripetuti e sequenze costanti | CO, PM₂.₅ | Conservati | Da verificare con la fonte |
| Meteo identico tra due coppie di siti | Meteo | Nessuna correzione | Meno informazione indipendente |
| Scale molto diverse | Variabili numeriche | Standardizzazione in Ridge, k-NN e logistica | Penalità e distanze confrontabili |
| Superamenti rari | Evento | Recall, precisione e F1; livello di avviso scelto in validazione | La sola accuratezza non basta |

Il target mancante non viene ricostruito: riempirlo sostituirebbe con una stima proprio la misura usata per imparare o per verificare. Le assenze cambiano con sito e mese e le loro cause non sono note, compresa l’eventuale relazione con la concentrazione. La sezione 11.11 esamina indirettamente questo aspetto nel test.

## 3.6 Possibili bias e limiti del dataset

I dati descrivono dodici siti di una sola città fra il 2013 e il 2017. Non dicono come si comporterebbe il modello altrove, in una stazione nuova o negli anni successivi, in cui emissioni e controlli possono essere cambiati. Mancano le sorgenti di emissione, il traffico, le previsioni meteorologiche e l’ora di pubblicazione delle misure. Le ore senza misura non sono distribuite in modo uniforme, quindi alcune condizioni possono essere rappresentate meno di altre. Il periodo di test comprende un solo autunno-inverno.

# 4. Il target a sei ore

Per un’emissione all’ora <i>t</i>, l’algoritmo cerca la riga della stessa stazione con orario esatto <i>t</i> + ${horizon_hours}. La corrispondenza usa una chiave esplicita, così l’orizzonte conserva il suo significato anche se un’ora manca dal file. La costruzione distingue il caso con misura disponibile, il caso con riga presente e misura mancante e l’eventuale assenza della riga. Sono esclusi gli orari il cui target cadrebbe oltre il calendario dell’archivio.

${evidence_targets}

Nel periodo di sviluppo si ottengono ${targets_available} target osservati e ${target_missing_measurement} assenze di misura in righe presenti. Sono inoltre ${target_crossings} le emissioni precedenti alla data di separazione il cui target ricade a test già iniziato. ${target_boundary_example} Al momento della costruzione degli esempi di sviluppo, il conteggio dei candidati di test si basa sulle chiavi temporali. Il valore futuro dei casi di test è acquisito per la valutazione finale.

${code_target}

# 5. Esplorazione delle misure nello sviluppo

L’esplorazione descrive il livello delle concentrazioni, la frequenza dei valori estremi e la relazione delle misure nel tempo e tra siti. Le statistiche di questa sezione sono calcolate sullo sviluppo. Questi controlli forniscono il contesto per leggere il confronto predittivo e gli errori nei diversi periodi.

## 5.1 Il target: distribuzione e sbilanciamento

${evidence_exploration}

${monthly_figure}

**Figura 3.** Mediana e 90° percentile (P90) mensili del PM₂.₅ nello sviluppo, aggregando le misure disponibili di tutte le stazioni.

La mediana descrive il centro della distribuzione. Il P90 indica il livello al di sotto del quale cade circa il 90% delle osservazioni. Nello sviluppo le ${exploration_observed} misure disponibili hanno mediana ${exploration_median} µg/m³ e P90 ${exploration_p90} µg/m³. Nel mese di ${exploration_peak_month} il P90 mensile raggiunge ${exploration_peak_p90} µg/m³. Seguendo entrambe le curve si vede che possono cambiare sia la concentrazione tipica sia l’ampiezza dei livelli elevati. Per questo la media degli errori verrà letta insieme ai risultati per periodo.

Per passare dalla descrizione alla segnalazione serve definire l’evento. Prendiamo come soglia il P90 dei target di sviluppo, 179 µg/m³: l’evento è «fra sei ore la concentrazione sarà almeno pari alla soglia». Il comando `analyze-data` conta quanto è raro e quando accade.

${evidence_target}

${figure_target_balance}

**Figura 4.** In alto, distribuzione del target con la soglia in arancione e quota di superamenti per mese. In basso, quota di superamenti per ora del target e per stazione.

La distribuzione è fortemente asimmetrica: la media, 78,1 µg/m³, supera la mediana, 55,0, e l’asimmetria vale 2,01. Con il logaritmo scenderebbe a −0,42. Lavoriamo comunque sulla scala originale, così l’errore resta leggibile in µg/m³; una trasformazione del target è un’alternativa non provata. Per la regressione lo sbilanciamento significa che i valori alti sono pochi esempi, che i modelli tendono a sottostimare: la sezione 11.10 lo misura.

Per la classificazione gli eventi sono il 10,0% dei casi, circa uno ogni nove non eventi. La quota deriva dalla scelta del P90, ma la conseguenza resta: rispondere sempre «nessun superamento» sarebbe corretto nel 90% dei casi senza segnalare nulla. Per questo valutiamo recall, precisione e F1 invece dell’accuratezza. Non abbiamo ricampionato le classi né pesato gli errori; il compromesso si regola con il livello di avviso.

Lo sbilanciamento non è costante. La quota di eventi va dall’1,1% di agosto al 18,8% di ottobre e al 18,6% di dicembre, con valori alti anche in novembre e a febbraio. Tra le stazioni va dal 7,5% di Dingling all’11,6% di Dongsi, mentre l’ora del giorno cambia poco, da 8,2% a 11,8%. Nel contesto immaginato, quindi, gli avvisi servirebbero soprattutto in autunno e inverno, che sono anche le stagioni del test.

Due risultati riguardano direttamente l’uso. Quando la misura all’emissione è sotto la soglia, l’evento sei ore dopo ha probabilità 3,9%, contro il 65,1% quando è già sopra. Il 35,1% dei superamenti con misura nota parte però da un valore sotto soglia: una regola che guarda solo l’ultima misura, con la stessa soglia, non può anticiparli. Inoltre gli episodi, cioè le ore consecutive sopra soglia in una stazione, sono 4.279 e durano in mediana quattro ore; il 39,2% arriva a sei. Molti episodi sono quindi più brevi dell’orizzonte. Le ore mancanti interrompono un episodio, perciò il conteggio può spezzarne alcuni.

## 5.2 Distribuzioni e differenze tra stazioni

Il report della sezione 3.1 riassume centro e dispersione. La forma delle distribuzioni si legge dagli istogrammi e dalle misure di coda.

${figure_development_histograms}

**Figura 5.** Distribuzioni degli ingressi numerici e del target nello sviluppo. La scala logaritmica delle frequenze rende visibili anche le classi meno popolate.

La distribuzione del PM₂.₅ ha una coda destra pronunciata, le precipitazioni si concentrano vicino a zero e la temperatura ha due massimi, coerenti con l’alternanza delle stagioni. Le variabili differiscono per scala, unità e forma.

L’**intervallo interquartile** (IQR) è Q3 − Q1. La convenzione usata nei boxplot segnala come insolite le osservazioni fuori dall’intervallo fra Q1 − 1,5 × IQR e Q3 + 1,5 × IQR. La tabella affianca questi conteggi all’asimmetria e alla curtosi in eccesso, che descrivono la forma delle distribuzioni e il peso delle code.

| Variabile | P01 | P90 | Asimmetria | Curtosi in eccesso | Sotto il limite | Sopra il limite |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${tail_rows}

Il controllo segnala ${pm25_upper_iqr_cases} misure di PM₂.₅ sopra il limite superiore. Per interpretare valori così alti occorre confrontarli con altri riscontri, come nella sezione 5.6.

${figure_station_boxplots}

**Figura 6.** Distribuzione del PM₂.₅ per stazione. La scatola va da Q1 a Q3 e la tacca centrale è la mediana. I punti esterni ai baffi sono omessi dalla figura per leggibilità.

${evidence_stations}

Dingling presenta una mediana più bassa e una distribuzione centrale più stretta di Dongsi. La tabella dà anche la correlazione media di ciascun sito con gli altri, indicata da `Mean r`. Le differenze di livello e dispersione motivano una lettura degli errori disaggregata per stazione.

## 5.3 Vento, pioggia e superamenti

${evidence_wind}

Sapere quanto è frequente ogni direzione non dice se conta per il PM₂.₅. Per ciascuna condizione osservata all’emissione contiamo quindi quante volte, sei ore dopo, la soglia è superata.

${evidence_conditions}

${figure_wind_frequencies}

**Figura 7.** In alto, frequenza delle direzioni del vento. In basso, quota di superamenti sei ore dopo per direzione e per velocità del vento all’emissione.

Con vento fino a 1 m/s la soglia è superata nel 15,2% dei casi, fra 3 e 5 m/s nell’1,5% e oltre 5 m/s nello 0,1%. Le direzioni da est ed est-nord-est arrivano a circa il 15%, contro il 5,3% del nord-ovest. Con pioggia la quota è 2,3%, senza pioggia 10,3%. Una lettura plausibile è che il ristagno favorisca l’accumulo e che il vento forte o la pioggia puliscano l’aria, ma queste associazioni non dimostrano un meccanismo. Sostengono la presenza del meteo tra gli ingressi. Il modello conosce però solo il meteo dell’emissione: un cambio di vento nelle sei ore successive resta fuori.

La direzione è una categoria senza ordine numerico: assegnare interi alle sigle introdurrebbe un ordine estraneo al loro significato. La sezione 9.2 descrive la codifica.

## 5.4 Associazioni fra stazioni e con il valore futuro

Il coefficiente di Pearson misura l’associazione lineare fra due variabili. Due stazioni possono avere medie anche molto diverse e presentare comunque una correlazione positiva se tendono a essere sopra o sotto le rispettive medie nelle stesse ore.

${figure_station_correlations}

**Figura 8.** Correlazioni di Pearson fra stazioni, calcolate sulle ore con misura disponibile in entrambe. Il triangolo inferiore mostra una volta ciascuna coppia.

${station_associations} Le associazioni indicano che una parte del segnale è condivisa su più siti. Per verificare se la rete aggiunga informazione alla misura locale, occorre confrontare le previsioni delle due configurazioni sugli stessi casi.

La matrice di correlazione descrive le relazioni fra coppie di stazioni. Per esaminare il comportamento complessivo della rete si applica l’**analisi delle componenti principali** (PCA). L’idea è costruire nuove variabili che riassumano le oscillazioni delle dodici serie. Ogni componente principale è una combinazione lineare delle misure standardizzate, cioè una somma in cui ciascuna stazione contribuisce con un peso. La prima componente (PC1) è costruita in modo da rappresentare la massima quota di variabilità possibile. Le componenti successive rappresentano la variabilità rimanente lungo direzioni tra loro ortogonali. Per dare alle stazioni una scala confrontabile, ogni serie è riportata a media zero e deviazione standard unitaria. Il calcolo usa le sole ore di sviluppo con tutte le misure disponibili.

${evidence_components}

${figure_station_components}

**Figura 9.** A sinistra la quota di variabilità di ogni componente, a destra il peso delle stazioni nelle prime due.

Nelle 24.937 ore complete, su 30.714 ore di sviluppo, PC1 spiega l’89,7% della variabilità totale e le prime due componenti ne spiegano il 93,7%. Nel pannello di destra della Figura 9, i pesi di PC1 sono tutti positivi e simili, compresi fra 0,27 e 0,30. Quando le concentrazioni standardizzate delle stazioni aumentano insieme, aumenta anche il valore della componente. PC1 descrive quindi la principale oscillazione condivisa dalla rete. PC2 spiega il 4,0% e attribuisce pesi di segno opposto a gruppi di stazioni, tra cui Changping, Dingling e Huairou da una parte, Wanshouxigong e Tiantan dall’altra.

Le prime due componenti raccolgono quindi quasi tutta la variabilità comune. Questo suggerisce di portare le altre stazioni nei modelli attraverso due componenti, invece che con una colonna per centralina: la sezione 7 definisce gli ingressi e la sezione 9.2 la stima sul solo addestramento.

${evidence_bivariate}

${figure_development_associations}

**Figura 10.** PM₂.₅ futuro rispetto alla misura locale e alla prima componente delle altre stazioni all’emissione, sugli stessi ${development_pair_count} casi completi. I due assi orizzontali hanno scale diverse, perché la componente è un punteggio senza unità di misura. Il colore indica la frequenza di ciascuna cella in scala logaritmica.

In entrambi i pannelli le concentrazioni future tendono a crescere con il valore all’emissione. Per uno stesso valore in ascissa si osserva però un ampio ventaglio di target. Le due misure descrivono il livello presente e forniscono indizi sulla concentrazione futura, con un’incertezza che il solo esame della relazione bivariata non quantifica.

## 5.5 Dipendenza temporale

L’**autocorrelazione** al ritardo di <i>k</i> ore è la correlazione fra misure della stessa stazione distanti <i>k</i> ore. Per ciascun ritardo si usano coppie osservate e si media il coefficiente calcolato per stazione.

${figure_pm25_autocorrelation}

**Figura 11.** Autocorrelazione del PM₂.₅ da 0 a 48 ore. La linea arancione è la media delle stazioni e le verticali indicano i ritardi positivi usati come ingressi.

${evidence_autocorrelation}

L’autocorrelazione media vale ${acf_lag1} a un’ora, ${acf_lag6} a sei ore e ${acf_lag12} a dodici. L’elevata associazione a breve distanza è coerente con l’uso della misura corrente e delle ore vicine. Il quadrato della correlazione media a sei ore, pari a circa ${acf_lag6_variance_share}, è un’indicazione descrittiva della forza del legame lineare. La quota spiegata da una regressione lineare semplice si ottiene dal quadrato della correlazione della stessa coppia di serie.

A 24 ore la media è ${acf_lag24}, fra ${acf_lag23} a 23 ore e ${acf_lag25} a 25. Il grafico non mostra un massimo giornaliero a quel ritardo. Il ritardo di 24 ore, fissato prima di questa analisi, rappresenta la stessa ora del giorno precedente. A 48 ore la media scende a ${acf_lag48}. L’analisi descrive la dipendenza lineare delle misure osservate. Per stabilire il contributo dei singoli ritardi occorrerebbe un confronto fra configurazioni che li variano.

## 5.6 Controllo delle concentrazioni estreme

Per decidere se mantenere i valori segnalati dall’IQR si considerano due riscontri. Il primo conta le violazioni delle regole di qualità adottate nel codice, fra cui PM₂.₅ non positivo, precipitazioni o velocità del vento negative e punto di rugiada sopra la temperatura. Il secondo verifica se, per una concentrazione anomala, la misura della stessa stazione all’ora precedente o la mediana delle altre stazioni alla stessa ora raggiunge a sua volta la soglia IQR.

${evidence_extremes}

Le regole di qualità segnalano ${impossible_total} casi. Il massimo, pari a ${extreme_max_value} µg/m³, è osservato a ${extreme_max_station} il ${extreme_max_time}. La misura dell’ora precedente è ${extreme_max_previous} µg/m³ e la mediana delle altre stazioni è ${extreme_max_others} µg/m³. Il picco è coerente con concentrazioni elevate nelle vicinanze temporali o spaziali. Un eventuale limite dello strumento richiederebbe documentazione indipendente.

I valori elevati sono conservati perché costituiscono parte del problema di previsione e in gran parte trovano riscontro nelle misure vicine. Restano ${extreme_limit_unsupported} osservazioni da ${extreme_limit} µg/m³ in su e ${extreme_above_unsupported} sopra il limite IQR prive del riscontro definito. Il controllo misura la coerenza interna dell’archivio. Una verifica dell’attendibilità delle singole osservazioni richiederebbe una fonte indipendente e un’analisi dell’effetto di eventuali esclusioni.

## 5.7 Che cosa ci insegna l’esplorazione

L’esplorazione serve a decidere come modellare e a capire che cosa ci si può aspettare. La tabella lega ogni osservazione alle sue conseguenze.

| Che cosa si osserva | Per il modello | Per l’uso immaginato |
| :--- | :--- | :--- |
| Target asimmetrico, pochi valori molto alti | MAE come criterio principale, RMSE accanto, errori per fascia | I picchi sono i casi più difficili e più importanti |
| Eventi al 10%, dall’1% al 19% secondo il mese | Recall, precisione e F1 al posto dell’accuratezza | Gli avvisi contano soprattutto in autunno e inverno |
| Il 35% dei superamenti parte sotto soglia | Servono ingressi oltre l’ultima misura | La sola persistenza avvisa tardi |
| Autocorrelazione 0,76 a sei ore | Ritardi fra gli ingressi e persistenza come riferimento | La misura attuale è informativa ma non basta |
| Stazioni molto correlate, 93,7% in due componenti | Le altre stazioni entrano con due componenti | L’inquinamento interessa la città nel suo insieme |
| Più superamenti con vento debole, meno con pioggia | Meteo fra gli ingressi | Una previsione del meteo sarebbe un’aggiunta utile |
| Livelli diversi fra le stazioni | Risultati letti anche per stazione | Lo stesso errore pesa diversamente nei siti |
| Assenze a blocchi | Imputazione stimata sull’addestramento | Va verificata la disponibilità in tempo reale |

# 6. Riferimento di persistenza e metriche

La **persistenza** usa la concentrazione locale all’ora di emissione come previsione per sei ore dopo. Se alle otto la centralina registra 80 µg/m³, la regola prevede 80 µg/m³ alle due del pomeriggio. È un riferimento senza parametri da stimare e sfrutta il legame con la misura più recente mostrato nella Figura 11. Un riferimento giornaliero userebbe la misura della stessa ora del giorno precedente rispetto al target, quindi 18 ore prima dell’emissione. Quella regola resta un’alternativa da valutare.

Per il caso <i>i</i>, siano <i>y</i><sub>i</sub> il valore osservato, ŷ<sub>i</sub> quello previsto ed <i>e</i><sub>i</sub> il residuo, pari a ŷ<sub>i</sub> − <i>y</i><sub>i</sub>. Una sottostima ha residuo negativo. Su <i>n</i> casi si calcolano due metriche.

**MAE = (1/<i>n</i>) Σ<sub>i</sub> |<i>e</i><sub>i</sub>|.**

**RMSE = √[(1/<i>n</i>) Σ<sub>i</sub> <i>e</i><sub>i</sub>²].**

Il **MAE** risponde direttamente alla domanda «di quanto si discosta in media la previsione dalla misura?». L’**RMSE** attribuisce maggiore peso agli scarti grandi tramite il quadrato e la radice riporta il risultato in µg/m³. Il criterio principale dello studio è il **${primary_metric}**, con l’RMSE a complemento.

${evidence_baseline}

In validazione, la persistenza è valutabile su ${persistence_scored} dei ${persistence_observed} target osservati, con copertura del ${persistence_coverage}. Nei ${persistence_missing_origin} casi rimanenti manca la misura locale all’emissione. Sui casi disponibili ottiene MAE ${persistence_mae} µg/m³ e RMSE ${persistence_rmse} µg/m³. Il confronto con la persistenza usa il sottoinsieme comune. Il confronto fra le due configurazioni dello stesso modello usa tutti i target osservati, perché entrambe gestiscono anche ingressi mancanti.

## 6.1 Le misure per segnalare i superamenti

Per valutare le segnalazioni occorre distinguere il fenomeno che si vuole prevedere dalla regola con cui lo si segnala. Si definisce un **evento** quando la concentrazione osservata sei ore dopo l’emissione è pari o superiore al 90° percentile (P90) dei target di addestramento. In ciascun blocco di validazione il percentile è stimato sul relativo addestramento. Per il test si utilizza quello dell’addestramento finale.

Ogni metodo produce un punteggio. Per i modelli di regressione è la concentrazione prevista, per la persistenza la concentrazione osservata all’emissione e per la regressione logistica la probabilità stimata dell’evento. La segnalazione simulata viene conteggiata quando tale punteggio raggiunge il **livello di avviso**. Per esempio, con un evento definito da una concentrazione di almeno 179 µg/m³, si potrebbe decidere di segnalare anche una previsione di 155 µg/m³. Un livello inferiore alla soglia dell’evento può consentire di individuare superamenti che il modello tenderebbe a sottostimare, aumentando anche il rischio di falsi allarmi.

Si possono verificare quattro esiti. Una segnalazione corretta corrisponde a un evento osservato, un evento mancato è un superamento che il metodo non segnala, un falso allarme è una segnalazione a cui non segue il superamento e una mancata segnalazione corretta corrisponde all’assenza dell’evento. Il **recall** misura la quota degli eventi osservati che il metodo riesce a individuare. La **precisione** risponde alla domanda complementare, cioè quale quota delle segnalazioni è effettivamente corretta.

**Recall = segnalazioni corrette / (segnalazioni corrette + eventi mancati).**

**Precisione = segnalazioni corrette / (segnalazioni corrette + falsi allarmi).**

Abbassando il livello di avviso, il numero di eventi individuati può aumentare, insieme al numero di falsi allarmi. La scelta richiede quindi un criterio comune. Si utilizza la **F1**, media armonica di precisione <i>P</i> e recall <i>R</i>.

**F1 = 2<i>PR</i> / (<i>P</i> + <i>R</i>).**

La misura assume valori elevati quando entrambe le metriche sono elevate e penalizza le situazioni in cui una delle due è molto bassa. Per ciascun metodo si sceglie in validazione il livello che massimizza la F1, senza attribuire una diversa importanza alle due metriche. Si confrontano livelli di concentrazione da 20 a 400 µg/m³, a passi di 5, oppure probabilità da 0,05 a 0,95, a passi di 0,05. In caso di parità si seleziona il livello inferiore. La F1 è un criterio sperimentale comune, mentre un’applicazione operativa potrebbe richiedere una diversa ponderazione dei due tipi di errore.

Per valutare la capacità di distinguere gli eventi a prescindere da un singolo livello di avviso, si usano anche due metriche basate sull’ordinamento dei punteggi. La **curva ROC** mette in relazione il recall con la quota di casi senza evento erroneamente segnalati. La sua area (ROC AUC) è pari a 1 quando tutti gli eventi ricevono punteggi superiori a quelli dei non eventi e si attesta intorno a 0,5 per un ordinamento casuale. La **precisione media** (AP) riassume la precisione lungo la curva precisione-recall, ponderandola per gli incrementi di recall. Questa misura è particolarmente informativa quando gli eventi sono poco frequenti. A differenza delle metriche calcolate a un livello fisso, AUC e AP caratterizzano la capacità del punteggio di ordinare i casi.

# 7. Costruzione degli ingressi e tabella di analisi

## 7.1 Configurazione locale e configurazione di rete

La configurazione **locale** include la storia del PM₂.₅ nella stazione da prevedere, le condizioni meteorologiche all’emissione e due variabili cicliche di calendario. La versione **di rete** conserva questi ingressi e aggiunge due componenti principali delle misure contemporanee delle altre stazioni. Gli altri inquinanti presenti nell’archivio restano fuori dal confronto, centrato sul valore incrementale della concentrazione di PM₂.₅ della rete.

${evidence_feature_summary}

La versione locale ha ${local_feature_count} ingressi. I ritardi di ${feature_lags} ore descrivono il livello all’emissione e la storia recente e includono la stessa ora del giorno precedente. Nell’esempio di una previsione emessa alle otto, sono le misure delle otto, delle sette, delle due di notte e delle otto del giorno prima. Con seno e coseno, l’ora del giorno e il mese sono rappresentati su due cicli. La fine e l’inizio di ciascun ciclo rimangono vicini, come per le ore 23 e 0. Le misure meteorologiche comprendono temperatura, pressione, punto di rugiada, precipitazioni, velocità e direzione del vento.

La versione di rete ha ${network_feature_count} ingressi: ai ${local_feature_count} locali si aggiungono le prime due componenti principali del PM₂.₅ delle altre undici stazioni, misurato all’emissione. La stazione da prevedere è esclusa, così il segnale locale e quello di rete restano distinti. La sezione 5.4 ha mostrato che le serie sono molto correlate: come undici colonne separate ripeterebbero in gran parte la stessa informazione. La prima componente descrive il livello comune, la seconda la principale differenza fra gruppi di stazioni. Sono combinazioni delle serie che conservano la massima variabilità, scelte senza guardare il valore da prevedere, e non conservano l’identità delle singole centraline.

## 7.2 Struttura della tabella di analisi

La **tabella di analisi** (*Analytics Base Table*, ABT) raccoglie in un record l’identità dell’esempio, il target e gli ingressi. I metadati rendono possibile allineare previsioni, misure e residui. Stazione e orari identificano il record. Le colonne predittive sono quelle indicate come calendario, storia locale, meteorologia e, nella seconda configurazione, rete.

| Gruppo | Colonne | Numero |
| :--- | :--- | ---: |
| Identificazione | station, forecast_time, target_time | 3 |
| Target | target_pm25 | 1 |
| Calendario | hour_sin, hour_cos, month_sin, month_cos | 4 |
| PM₂.₅ locale | pm25_lag_0h, pm25_lag_1h, pm25_lag_6h, pm25_lag_24h | 4 |
| Meteorologia | temp, pres, dewp, rain, wspm, wind_direction | 6 |
| Altre stazioni | network_pc1, network_pc2 | 2 |

${evidence_development_record}

L’esempio consente di seguire il primo record dell’archivio (sezione 2) fino alla previsione delle sei. La misura all’emissione è disponibile, mentre i ritardi anteriori all’inizio dell’archivio mancano. Il valore delle sei è registrato separatamente come target. Il file derivato `outputs/development_features.csv.gz` contiene ${feature_rows} righe candidate. Per le altre stazioni conserva le misure all’emissione, una colonna `pm25_at_` per ciascuna delle dodici: `network_pc1` e `network_pc2` si calcolano da queste, esclusa la stazione da prevedere, con pesi stimati sull’addestramento. La stessa struttura è ricostruita in fase di test con le definizioni usate nello sviluppo.

## 7.3 Ridondanza tra ingressi

La matrice di Pearson considera le variabili numeriche della configurazione di rete sugli esempi di sviluppo con target osservato. Per ciascuna coppia si usano le righe in cui i due ingressi sono entrambi disponibili. La direzione del vento, categorica, è esclusa.

${evidence_correlations}

${figure_feature_correlations}

**Figura 12.** Matrice delle correlazioni fra ingressi numerici. Il blu indica associazioni positive e l’arancione associazioni negative.

Tra le ${correlation_feature_count} variabili numeriche, considerate sui ${correlation_rows} esempi ammissibili, ${correlation_strong_count} coppie su ${correlation_pair_count} hanno un coefficiente di almeno 0,7 in valore assoluto. La misura all’emissione ha correlazione ${correlation_lag0_lag1} con quella di un’ora prima e ${correlation_lag0_component} con la prima componente delle altre stazioni. In un modello lineare, ingressi molto simili possono rendere instabili i singoli coefficienti, perché più combinazioni di pesi producono previsioni vicine. Questa **multicollinearità** motiva la penalizzazione di Ridge. La ridondanza è anche una possibile spiegazione del contributo incrementale contenuto della rete. Per verificare questa ipotesi servirebbe un confronto che vari il grado di ridondanza fra gli ingressi.

# 8. La validazione cronologica

Nello sviluppo si adottano quattro blocchi distinti di **validazione**, costituiti dai target da gennaio a febbraio, da marzo ad aprile, da maggio a giugno e da luglio ad agosto del 2016. Prima di ogni blocco si stimano preprocessing e modello usando soltanto i target già disponibili al momento in cui iniziano le previsioni del blocco. La finestra di addestramento si espande ai blocchi seguenti, quando i target dei periodi precedenti diventano ammissibili.

${figure_protocol_timeline}

**Figura 13.** Finestre di addestramento in azzurro, blocchi di validazione in rosso mattone e periodo finale di test in verde.

L’ora del target determina l’appartenenza a un blocco. L’ora della prima emissione determina invece la disponibilità delle risposte di addestramento. Per prevedere la mezzanotte del 1° gennaio si emette la previsione alle 18 del 31 dicembre. A quell’ora, il valore delle 23 del 31 dicembre è ancora futuro, anche se appartiene al giorno precedente al blocco. Per evitare che questa informazione entri nella stima, la funzione `iter_chronological_folds` ammette soltanto target osservati con ora strettamente anteriore alla soglia `train_before`.

${code_folds}

La stessa regola temporale si applica ai quattro modelli, alla regressione logistica e alle due configurazioni. I blocchi di validazione consentono di osservare differenze fra periodi senza usare il test per scegliere impostazioni. Il campione finale verifica il comportamento su mesi successivi.

# 9. Modelli e preparazione degli ingressi

## 9.1 Scelta delle famiglie di modelli

La scelta delle famiglie di regressione consente di confrontare strategie di previsione diverse. Ridge rappresenta una relazione lineare con coefficienti regolarizzati, utile come riferimento in presenza di ingressi correlati. Random Forest e gradient boosting apprendono relazioni non lineari mediante alberi e possono rappresentare interazioni fra variabili. Per esempio, un albero può utilizzare il vento in modo differente a seconda del livello di PM₂.₅ già osservato. Il k-NN pesato utilizza invece i target delle situazioni passate più simili al caso attuale. Il confronto delle due configurazioni all’interno di ogni famiglia permette di verificare se il beneficio delle misure di rete sia comune a differenti strategie di previsione. Per la valutazione dei superamenti si aggiunge la regressione logistica, che stima direttamente la probabilità dell’evento.

Fra le alternative, il Lasso sarebbe indicato se l’obiettivo comprendesse la selezione degli ingressi. La foresta è già un’estensione del *bagging* di alberi, e un albero singolo avrebbe fornito un riferimento di complessità inferiore. XGBoost e AdaBoost appartengono alla stessa famiglia del boosting già usato. SVR con kernel e modelli sequenziali avrebbero introdotto ulteriori scelte di rappresentazione, calcolo e messa a punto. Queste alternative non sono state valutate.

Ridge, foresta e boosting utilizzano criteri di addestramento basati sugli scarti quadratici, mentre il MAE rimane il criterio principale per confrontare le previsioni fuori campione. Il k-NN costruisce ogni previsione a partire dai casi vicini. La regressione logistica apprende invece i coefficienti attraverso una funzione di perdita che valuta quanto le probabilità assegnate siano coerenti con le classi osservate, con una penalità quadratica sui coefficienti.

## 9.2 Preparazione degli ingressi

La configurazione di rete richiede anzitutto di calcolare le componenti, con la stessa procedura per tutti i modelli. Per ogni stazione da prevedere si stima la PCA delle altre undici sulle sole righe di addestramento: una misura mancante prende la mediana di addestramento di quella stazione, ogni serie si standardizza e si tengono le prime due componenti. Gli stessi pesi si applicano poi ai dati successivi. La funzione `fit_inputs` esegue questo passaggio a ogni stima, in validazione e nel test.

${evidence_input_components}

Le due componenti conservano fra il ${input_variance_low} e il ${input_variance_high} della variabilità delle undici stazioni, considerando ogni stazione da prevedere e ogni blocco.

Ridge, k-NN e regressione logistica richiedono inoltre ingressi numerici finiti. Per ciascuna colonna numerica si sostituiscono le assenze con la mediana di addestramento, poco sensibile alla coda destra della distribuzione. Poi si sottrae la media della colonna imputata e si divide per la deviazione standard. La **standardizzazione** rende confrontabili le scale dei coefficienti sottoposti a penalità in Ridge e nella logistica. Nel k-NN permette inoltre di confrontare le distanze senza attribuire un peso dominante alle variabili che hanno unità di misura numericamente più grandi.

La direzione del vento è rappresentata con indicatori binari (*one-hot encoding*), uno per categoria appresa. È prevista una categoria esplicita per l’assenza e l’encoder gestisce le categorie sconosciute. Trasformazioni e regressione vengono stimate nella stessa pipeline. In ogni blocco si apprendono mediane, statistiche di scala, pesi delle componenti e categorie solo sull’addestramento e si applicano ai dati successivi. Così le distribuzioni future non contribuiscono a costruire gli ingressi.

${code_preprocessor}

${evidence_preprocessing}

Nel primo blocco la prima emissione è il ${first_preprocess_issue} e l’ultimo target di addestramento è del ${first_preprocess_last_label}. Il vincolo lascia fuori ${first_preprocess_gap} target osservati a ridosso del confine. La mediana della misura locale all’emissione, stimata sull’addestramento, è ${first_preprocess_median} µg/m³. Applicando il trattamento, gli ingressi di validazione diventano tutti finiti senza perdere righe. Le categorie del vento aumentano il numero di colonne. L’imputazione rimane un’approssimazione, soprattutto quando una lunga interruzione priva il modello di diverse misure recenti insieme.

## 9.3 Regressione Ridge

La previsione lineare somma un’intercetta e i prodotti fra ogni ingresso e il rispettivo coefficiente. Ridge cerca pesi che riproducano le concentrazioni osservate e rimangano di entità contenuta. Indicando con <i>w</i><sub>j</sub> il coefficiente dell’ingresso <i>j</i> e con α l’intensità della penalità, si minimizza l’obiettivo seguente.

**Σ<sub>i</sub> (<i>y</i><sub>i</sub> − ŷ<sub>i</sub>)² + α Σ<sub>j</sub> <i>w</i><sub>j</sub>².**

Il primo termine misura la distanza dai target di addestramento. Il secondo rende costose le combinazioni con coefficienti grandi, che possono comparire quando ingressi simili si compensano. Una penalità più forte tende a ridurre la sensibilità dei pesi ai dati utilizzati. Se eccessiva, limita anche il contributo di segnali utili. Con α = 0 si ottiene il criterio dei minimi quadrati ordinari. Si usa α = ${ridge_alpha} in entrambe le configurazioni e se ne valuta la sensibilità nella sezione 10.

${code_ridge}

## 9.4 Random Forest

Un albero di regressione divide gli esempi con domande come «il PM₂.₅ all’emissione supera questa soglia?». In ciascuna foglia, cioè un gruppo finale di esempi, la previsione è la media dei target assegnati. La foresta costruisce più alberi a partire da campioni con ripetizione delle righe di addestramento e, a ogni divisione, considera un sottoinsieme casuale delle variabili. Questo produce alberi diversi. La media riduce la variabilità quando gli alberi commettono errori parzialmente diversi.

**<i>F</i>(<i>x</i>) = (1/<i>B</i>) Σ<sub>b</sub> <i>h</i><sub>b</sub>(<i>x</i>).**

Per una riga di ingressi <i>x</i>, <i>h</i><sub>b</sub> è la previsione del singolo albero e <i>B</i> il numero di alberi. La configurazione usa ${forest_trees} alberi, circa un terzo degli ingressi candidati a ogni divisione, almeno ${forest_leaf_rows} righe per foglia e seme 42. Il vincolo di dimensione delle foglie limita la stima su gruppi molto piccoli. Il vento è codificato con indicatori. Per le misure numeriche mancanti gli alberi scelgono la direzione da seguire durante le divisioni.

${code_forest}

## 9.5 Gradient boosting a istogrammi

Il boosting costruisce una prima previsione costante e aggiunge alberi in sequenza. Con perdita quadratica, ogni albero approssima la correzione indicata dalla differenza fra osservazione e previsione corrente. Un gruppo sottostimato tende così a ricevere una correzione positiva. Il tasso di apprendimento η determina la parte di correzione applicata.

**<i>F</i><sub>m</sub>(<i>x</i>) = <i>F</i><sub>m−1</sub>(<i>x</i>) + η <i>h</i><sub>m</sub>(<i>x</i>).**

<i>F</i><sub>m−1</sub> è la previsione dopo le prime <i>m</i> − 1 correzioni e <i>h</i><sub>m</sub> è la correzione proposta dall’albero corrente. La variante a istogrammi raggruppa i valori numerici in intervalli per ricercare le soglie. Gestisce direttamente i numerici mancanti e tratta il vento come categoria appresa sull’addestramento. Si fissano ${boosting_rounds} iterazioni, η = ${boosting_learning_rate}, al massimo ${boosting_leaves} foglie per albero e seme 42. L’arresto anticipato è disattivato per evitare una partizione interna casuale.

${code_boosting}

## 9.6 k vicini pesati

Il metodo dei **k vicini più prossimi** (k-NN) utilizza le situazioni osservate in passato come riferimento per una nuova previsione. Per esempio, per stimare il PM₂.₅ di una stazione alle due del pomeriggio, ricerca nell’addestramento le <i>k</i> righe che presentano condizioni più simili a quelle delle otto del mattino. La somiglianza è misurata attraverso la distanza euclidea fra i vettori degli ingressi, cioè la radice della somma delle differenze al quadrato. I target di questi casi sono le concentrazioni osservate sei ore dopo le rispettive emissioni. Nella variante pesata, il contributo di ciascun target cresce al diminuire della distanza.

**ŷ(<i>x</i>) = Σ<sub>i</sub> <i>w</i><sub>i</sub> <i>y</i><sub>i</sub> / Σ<sub>i</sub> <i>w</i><sub>i</sub>, con <i>w</i><sub>i</sub> = 1 / <i>d</i>(<i>x</i>, <i>x</i><sub>i</sub>).**

Nella formula, <i>x</i> rappresenta gli ingressi del nuovo caso, <i>x</i><sub>i</sub> quelli del vicino <i>i</i>, <i>y</i><sub>i</sub> il suo target e <i>w</i><sub>i</sub> il peso. Il denominatore normalizza i pesi, ottenendo una media ponderata. Se esistono vicini a distanza zero, la procedura assegna peso soltanto a questi. Gli ingressi sono preparati come nella sezione 9.2, con componenti, imputazione, standardizzazione e codifica del vento. Poiché i target sono concentrazioni non negative e la previsione è una loro media pesata, anche il risultato è non negativo.

Il numero <i>k</i> regola il grado di adattamento ai dati. Con pochi vicini, la previsione è più sensibile ai singoli casi e alle loro eventuali anomalie. Con molti vicini, la media è più stabile, ma può attenuare differenze rilevanti e picchi. Si confrontano quindi 10, 25, 50, 100 e 200 vicini sui blocchi cronologici di validazione della sezione 8.

${evidence_knn_search}

Fra i valori esaminati, il minimo MAE di validazione si ottiene con <i>k</i> = ${knn_neighbors}, sia per la configurazione locale sia per quella di rete. Si mantiene quindi lo stesso numero di vicini per entrambe. Il risultato della ricerca riguarda la griglia esplorata e i blocchi di validazione utilizzati per la scelta.

${code_knn}

Le procedure differiscono quindi sia per il modo in cui rappresentano la relazione fra ingressi e target sia per la preparazione degli ingressi. Le differenze di errore fra famiglie riguardano il risultato dell’intera procedura. Il valore aggiunto della rete si legge invece confrontando le due configurazioni entro la stessa famiglia.

## 9.7 Regressione logistica per i superamenti

La regressione logistica affronta direttamente la domanda sulla probabilità del superamento futuro. Per addestrarla, alla concentrazione osservata si associa l’etichetta 1 quando raggiunge il P90 dell’addestramento e 0 negli altri casi. Come in una regressione lineare, il modello calcola una somma pesata degli ingressi. Applica poi la funzione logistica, detta anche sigmoide, che trasforma tale somma in un valore compreso fra 0 e 1.

**<i>p</i>(<i>x</i>) = 1 / (1 + exp(−(<i>w</i><sub>0</sub> + Σ<sub>j</sub> <i>w</i><sub>j</sub> <i>x</i><sub>j</sub>))).**

Nella formula <i>x</i><sub>j</sub> è il valore del singolo ingresso, <i>w</i><sub>j</sub> il suo coefficiente e <i>w</i><sub>0</sub> l’intercetta. Il risultato <i>p</i>(<i>x</i>) è la probabilità stimata dell’evento. Si apprende una versione locale e una di rete con lo stesso preprocessing di Ridge. Il P90 è ricalcolato sull’addestramento di ciascuna stima e la penalità quadratica ha intensità 1. La probabilità diventa una decisione binaria applicando il livello di avviso scelto secondo il criterio F1 della sezione 10.6.

${code_logistic}

# 10. Risultati in validazione

## 10.1 Confronto tra configurazioni

Indichiamo con **Δ MAE** la differenza tra MAE di rete e MAE locale, calcolata prima dell’arrotondamento. Un valore negativo indica una riduzione dell’errore. La tabella aggrega i ${ridge_validation_rows} target osservati nei quattro blocchi. Tutte le metriche sono in µg/m³.

| Modello | MAE locale | MAE rete | Δ MAE | RMSE locale | RMSE rete |
| :--- | ---: | ---: | ---: | ---: | ---: |
${validation_comparison}

Con gli ingressi di rete MAE e RMSE scendono in tutte le famiglie. Il MAE diminuisce anche in ciascun blocco, come si vede dal pannello di validazione della Figura 28. L’RMSE di un singolo blocco può invece salire: succede nel primo, per il boosting e il k-NN. Il criterio più sensibile agli scarti grandi può quindi muoversi diversamente dall’errore assoluto medio.

Sui ${ridge_common_rows} casi in cui è disponibile anche la persistenza, il MAE di Ridge locale supera la persistenza di ${ridge_local_vs_persistence} µg/m³. La differenza fra Ridge di rete e persistenza è ${ridge_network_vs_persistence} µg/m³. Il k-NN locale è alla pari con la persistenza, 26,59 contro 26,60 µg/m³, e con la rete scende a 25,37. La Random Forest supera il riferimento già con gli ingressi locali. Il MAE più basso è quello del boosting di rete, pari a ${boosting_network_common_mae} µg/m³ rispetto ai ${persistence_mae} µg/m³ della persistenza. Le misure di dettaglio per modello e blocco sono registrate in `outputs/ridge_validation.json`, `outputs/forest_validation.json`, `outputs/boosting_validation.json` e `outputs/knn_validation.json`.

## 10.2 Errori di addestramento e validazione

${figure_training_validation}

**Figura 14.** MAE di addestramento (cerchio vuoto) e validazione (cerchio pieno) per le sei configurazioni con un errore di addestramento.

Per il k-NN pesato il confronto fra errore di addestramento e di validazione ha un significato diverso. Ogni riga di addestramento può ritrovare se stessa a distanza zero, ottenendo un errore di ricostruzione molto basso per il meccanismo stesso della previsione. Per questo motivo non si riporta il suo MAE di addestramento. Per gli altri modelli, il MAE di addestramento e quello di validazione di ciascun blocco sono calcolati con la stessa stima. Il riepilogo di addestramento conta ${training_row_uses} usi di righe, perché una riga può comparire in più finestre crescenti. I target di validazione ricadono invece in intervalli disgiunti.

Nella Random Forest il MAE aggregato aumenta passando dall’addestramento alla validazione. Nelle altre due famiglie il MAE aggregato di validazione è più basso e, per il boosting, il divario cambia segno dopo i primi due blocchi. Anche la persistenza ha errori più bassi negli ultimi due blocchi, pur essendo una regola fissa. Il divario fra le due partizioni riflette quindi sia l’adattamento del modello sia la diversa difficoltà dei periodi. La curva sulle iterazioni nella sezione 10.4 valuta l’effetto della flessibilità mantenendo i periodi di confronto fissi.

## 10.3 Contributo degli ingressi

L’**importanza per permutazione** valuta quanto un modello già addestrato usi un insieme di ingressi. Nella stessa finestra di validazione si rimescolano le righe di un ingresso, oppure quelle di un gruppo con un’unica permutazione comune alle sue colonne, come le due componenti di rete. Si conserva così la distribuzione dei valori della colonna, mentre cambia l’abbinamento con la riga originale. Il MAE si ricalcola con lo stesso modello e il risultato è mediato su cinque rimescolamenti.

${evidence_importance}

${figure_permutation_importance}

**Figura 15.** Aumento del MAE di validazione dopo il rimescolamento di singoli ingressi e famiglie, nelle configurazioni di rete.

Le altre stazioni e i ritardi locali sono i gruppi che producono gli aumenti maggiori. In Ridge, foresta e boosting il gruppo di rete è il primo, con aumenti di 13,17, 11,36 e 11,61 µg/m³, dovuti quasi per intero alla prima componente. Nel k-NN i ritardi locali pesano di più, 10,81 µg/m³ contro 5,74 per la rete, e il meteo, 5,51, è quasi alla pari con la rete. La permutazione presenta combinazioni alterate a un modello fisso. Per esempio, in Ridge il rimescolamento del singolo ritardo zero aumenta il MAE più del rimescolamento congiunto dei ritardi, 12,13 contro 5,84. Una possibile spiegazione è la perdita della coerenza fra misura corrente e storia recente. Gli aumenti vanno interpretati tenendo conto della dipendenza fra ingressi e non sono additivi.

## 10.4 Sensibilità e ricerca degli iperparametri

L’analisi di sensibilità varia un’impostazione alla volta, prima α in Ridge e poi il limite di foglie per albero nel boosting. Una ricerca su griglia considera invece combinazioni di più impostazioni e seleziona quelle con MAE complessivo più basso in validazione.

${figure_validation_sensitivity}

**Figura 16.** MAE di validazione al variare della penalità di Ridge e del limite di foglie del boosting, per locale e rete.

Nel confronto a un parametro, Ridge varia di poco e il boosting con rete mantiene il vantaggio nei limiti di foglie provati. La foresta usa una configurazione fissa. La ricerca di Ridge esamina ${search_ridge_count} valori di α da ${search_ridge_alpha_min} a ${search_ridge_alpha_max}. Per il boosting si incrociano i tassi ${search_rates}, i limiti di foglie ${search_leaves} e le iterazioni da ${search_iterations_min} a ${search_iterations_max}, per ${search_candidates} combinazioni in ciascuna configurazione di ingressi. Le previsioni ai diversi numeri di iterazioni si ottengono dalla stessa sequenza di alberi con `staged_predict`. Il programma verifica che per le impostazioni di riferimento si ritrovino i risultati già salvati.

| Ingressi | Posizione | η | Foglie | Iterazioni | MAE validazione | MAE addestramento |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${search_rows}

${figure_hyperparameter_search}

**Figura 17.** MAE al variare di α per Ridge (a sinistra) e delle iterazioni del boosting di rete (a destra). La verticale marca le iterazioni della configurazione di riferimento. La linea tratteggiata indica il MAE di addestramento per η = 0,1.

Fino ad α = ${search_ridge_alpha_flat}, la variazione del MAE di Ridge è di circa ${search_ridge_plateau} µg/m³. Tra gli ultimi due valori provati, il MAE di rete aumenta di circa ${search_ridge_worst} µg/m³. La ricerca comprende un valore di α vicino a zero, ma il caso dei minimi quadrati ordinari con α esattamente nullo non è stato stimato.

Con tasso 0,1 nel boosting di rete, il MAE di addestramento scende da ${search_curve_train_first} a ${search_curve_train_last} µg/m³ a ${search_curve_last_iterations} iterazioni. Il MAE di validazione scende fino a ${search_curve_validation_minimum} µg/m³ a ${search_curve_minimum} iterazioni e poi risale a ${search_curve_validation_last} µg/m³. Il progressivo miglioramento sui dati visti, accompagnato da un peggioramento fuori campione, è il segnale di sovradattamento in questa prova.

La combinazione migliore in validazione migliora il MAE del boosting di rete di ${search_gain_network} µg/m³ (circa ${search_gain_share}) e quello locale di ${search_gain_local} µg/m³. Se si confrontano i minimi ottenuti ottimizzando separatamente le due configurazioni, il Δ MAE è ${search_best_change} µg/m³. Quel confronto include anche le diverse impostazioni selezionate. Si conservano le impostazioni di riferimento per confrontare locale e rete a parità di iperparametri. Il guadagno della ricerca è stimato sugli stessi blocchi usati per individuare la combinazione migliore.

## 10.5 Previsioni negative

La concentrazione è vincolata inferiormente da zero. Una procedura di regressione come Ridge può comunque produrre previsioni negative. In validazione si valuta una correzione che sostituisce ogni previsione negativa con zero prima di calcolare le metriche.

${code_bounds}

| Metodo | Cambiate in validazione | MAE prima → dopo | RMSE prima → dopo |
| :--- | ---: | ---: | ---: |
${bounds_rows}

Per un target non negativo, portare una previsione negativa a zero può solo ridurre l’errore assoluto. La Random Forest e il k-NN restituiscono medie di concentrazioni osservate e non hanno prodotto previsioni da correggere. I risultati principali utilizzano le previsioni originali. La prova quantifica separatamente quanto la correzione cambierebbe le metriche di validazione.

## 10.6 Segnalazioni in validazione

Si valuta innanzitutto la capacità della regressione logistica di assegnare probabilità più elevate ai casi in cui si osserva un superamento. Questa prima analisi comprende tutti i target osservati dei blocchi di validazione, anche quando manca la misura locale all’emissione.

${evidence_logistic}

Fra le 68.816 righe di validazione si osservano 3.297 eventi (circa il 4,8%). Aggiungendo la rete, l’AUC passa da 0,943 a 0,946 e la precisione media da 0,579 a 0,603. I due incrementi indicano una migliore capacità di ordinare gli eventi rispetto ai casi senza superamento. Con un livello di probabilità pari a 0,5, tuttavia, si segnalano solo il 47,3% degli eventi nella configurazione locale e il 48,3% in quella di rete. Il risultato evidenzia l’importanza della scelta del livello di avviso.

Il confronto successivo comprende tutti i metodi, sugli stessi 67.813 casi di validazione in cui è disponibile anche la persistenza. Sono presenti 3.218 eventi. La soglia dell’evento è il P90 del relativo addestramento, che nei quattro blocchi vale rispettivamente 187, 185, 186 e 182 µg/m³. La tabella mostra, per i metodi che prevedono una concentrazione, le prestazioni ottenute quando livello di avviso e soglia dell’evento coincidono. Accanto sono riportati i risultati del livello selezionato massimizzando la F1 sui casi aggregati.

${evidence_alert_levels}

Quando il livello coincide con il P90, le regressioni individuano dal 44% al 51% circa degli eventi. Con il criterio F1, i livelli scelti per le regressioni sono compresi fra 150 e 165 µg/m³ e il recall sale al 57–65%, a fronte di una riduzione della precisione. Per la persistenza il livello selezionato è 185 µg/m³, per la logistica una probabilità di 0,30. Le F1 più alte sono ottenute da Ridge di rete (0,643), logistica di rete (0,642) e Ridge locale (0,631). Le differenze sono contenute e riferite agli stessi blocchi su cui si seleziona il livello. I valori vengono poi applicati alle previsioni del test.

# 11. Il test finale e la diagnosi degli errori

## 11.1 Prestazioni sul periodo riservato

Ciascuna configurazione è addestrata una volta sui target osservati prima della prima emissione di test. Durante il test i modelli rimangono fissi e gli ingressi si aggiornano a ogni emissione con le misure disponibili a quell’ora. Il riepilogo distingue i casi candidati, quelli con risposta osservata e quelli valutabili anche con la persistenza.

| Indicatore | Riepilogo del test |
| :--- | :--- |
| Intervallo dei target | Dal ${holdout_first_target} al ${holdout_last_target} |
| Prima emissione e ultimo target di addestramento | ${holdout_first_forecast} e ${holdout_last_training_target} |
| Addestramento finale | ${holdout_training_rows} esempi ammessi e ${holdout_embargoed_targets} target osservati esclusi al confine |
| Copertura dei target | ${holdout_observed} target osservati su ${holdout_candidates} candidati |
| Target assenti | ${holdout_missing_values} misure mancanti e ${holdout_missing_rows} righe assenti |
| Casi comuni alla persistenza | ${holdout_common}, pari al ${holdout_common_share} dei target osservati |

Le metriche «tutti» usano tutti i target osservati. Le metriche «comuni» sono calcolate sul sottoinsieme coperto anche dalla persistenza. La funzione `score_model` applica le stesse maschere ai due vettori di residui, così locale e rete sono sempre confrontati sulle stesse righe. I conteggi vengono da `outputs/holdout_evaluation.json`.

${code_test_scores}

| Metodo | MAE tutti | RMSE tutti | MAE comuni | RMSE comuni |
| :--- | ---: | ---: | ---: | ---: |
${holdout_comparison}

Aggiungendo la rete, il Δ MAE è **${holdout_ridge_mae_change} µg/m³** per Ridge, **${holdout_forest_mae_change} µg/m³** per la Random Forest, **${holdout_boosting_mae_change} µg/m³** per il boosting e **${holdout_knn_mae_change} µg/m³** per il k-NN. Le variazioni relative sono rispettivamente ${holdout_ridge_relative_change}, ${holdout_forest_relative_change}, ${holdout_boosting_relative_change} e ${holdout_knn_relative_change}. Scende anche l’RMSE nelle quattro famiglie. Il risultato ha lo stesso segno in validazione, dove le due metriche scendono insieme.

${figure_test_mae}

**Figura 18.** MAE del test sui casi comuni alla persistenza. L’asse orizzontale è troncato per rendere leggibili le differenze.

Sui casi comuni il boosting di rete ha MAE ${holdout_boosting_network_common_mae} µg/m³, contro ${holdout_persistence_mae} µg/m³ della persistenza. La foresta di rete ha un MAE vicino a quello del boosting. Il divario rispetto al riferimento riguarda l’intera procedura, compresi modello e ingressi. Il valore incrementale della rete è misurato dal confronto entro lo stesso modello.

## 11.2 Incertezza del guadagno medio

Per ogni caso si considera la differenza **appaiata** fra l’errore assoluto del modello di rete e quello locale. Appaiare significa sottrarre gli errori della stessa stazione e dello stesso orario. La media di queste differenze coincide con il Δ MAE, perché entrambi i MAE pesano allo stesso modo gli stessi casi.

Nel test possono esserci giorni contigui con condizioni ed errori simili. Il **bootstrap a blocchi** ricampiona quindi gruppi di giorni consecutivi, mantenendo nello stesso blocco tutte le stazioni e le coppie di errori osservate. Per ogni durata si simulano 10.000 repliche e si prendono i percentili 2,5 e 97,5 del Δ MAE ricampionato. La durata principale è sette giorni. I blocchi da tre e quattordici giorni servono a verificare la sensibilità a tale scelta.

${interval_rows}

${figure_mae_intervals}

**Figura 19.** Stima del Δ MAE e intervallo percentile al 95% per le tre durate dei blocchi. Il segmento spesso corrisponde a sette giorni.

Per i quattro modelli, gli intervalli restano sotto zero alle durate provate. Il segno del miglioramento regge, quindi, a diverse ipotesi sulla durata della dipendenza temporale. Gli intervalli quantificano la variabilità associata al periodo di test con modelli fissi. Generalizzare ad altre epoche, stazioni o campioni di addestramento richiederebbe nuovi confronti. Per ordinare con precisione i guadagni delle quattro famiglie servirebbe inoltre stimare direttamente la differenza fra i rispettivi Δ MAE.

## 11.3 Differenze tra validazione e test

| Periodo del target | Casi | Mediana | P90 | Casi ≥ ${intensity_p90} µg/m³ | MAE persistenza |
| :--- | ---: | ---: | ---: | ---: | ---: |
${period_shift_rows}

Nel test la mediana e il P90 sono più elevati che in validazione. Aumenta anche la quota di concentrazioni oltre ${intensity_p90} µg/m³, soglia fissata dal P90 dell’addestramento finale. Il MAE della persistenza cresce pur mantenendo la stessa regola. Questo riscontro, insieme agli errori più ampi nelle fasce elevate, è coerente con una maggiore difficoltà del periodo finale. La validazione va da gennaio ad agosto 2016, il test da settembre 2016 a febbraio 2017. Le differenze osservate possono dipendere dalla composizione stagionale e dalle caratteristiche di quei mesi specifici.

## 11.4 Dalle singole previsioni alla distribuzione degli errori

${evidence_test_record}

La prima riga confrontabile del test mostra come ricavare il Δ MAE. Il target è 7,00 µg/m³ e Ridge locale prevede −15,50 µg/m³, con residuo −22,50 µg/m³. La versione di rete ha errore assoluto 17,42 µg/m³, per uno scarto appaiato di circa −5,07 µg/m³. Per il Δ MAE complessivo si ripete la sottrazione su tutte le coppie e si calcola la media. La riga è ricavata da `outputs/analysis/holdout_predictions.csv.gz`.

${figure_forecast_example}

**Figura 20.** PM₂.₅ osservato e previsioni di rete ad Aotizhongxin nelle due settimane attorno alla concentrazione massima osservata in quella stazione nel test.

La finestra della Figura 20 è centrata su un episodio estremo per illustrare il comportamento dei modelli vicino a un picco. Nell’esempio le previsioni seguono alcune variazioni di fondo e sottostimano nettamente il massimo. Per valutare quanto la sottostima sia diffusa nell’intero test si considerano le distribuzioni di tutti i casi osservati e la diagnostica per fascia.

${figure_holdout_ridge_predictions}

**Figura 21.** PM₂.₅ osservato e previsto per Ridge. Sopra la bisettrice la previsione eccede la misura e sotto la sottostima.

${figure_holdout_forest_predictions}

**Figura 22.** PM₂.₅ osservato e previsto per Random Forest.

${figure_holdout_boosting_predictions}

**Figura 23.** PM₂.₅ osservato e previsto per il boosting.

${figure_holdout_knn_predictions}

**Figura 24.** PM₂.₅ osservato e previsto per il k-NN. Le quattro figure condividono assi, scala logaritmica dei conteggi e ${holdout_observed} target.

Nelle quattro figure, il colore indica il numero di casi in ciascuna cella. In Ridge la cella più popolata si trova poco sopra la bisettrice in corrispondenza delle basse concentrazioni. Per Random Forest e boosting la cella più popolata è più vicina all’accordo con le misure. Verso concentrazioni osservate maggiori compaiono scarti ampi sotto la bisettrice in tutte le famiglie. La sezione 11.10 quantifica questo andamento.

## 11.5 Distribuzione e dispersione dei residui

${figure_residual_diagnostics}

**Figura 25.** Residuo contro previsione per i modelli di rete nei primi quattro pannelli. Nel quinto, confronto fra i quantili dei residui e quelli di una normale con media e deviazione standard corrispondenti.

La nuvola dei residui si allarga per previsioni più alte. Per il boosting, la deviazione standard dei residui è ${residual_sd_low} µg/m³ nel quinto di previsioni più basso e ${residual_sd_high} µg/m³ nel più alto, circa ${residual_sd_ratio} volte tanto. Questa **eteroschedasticità** indica che la dispersione dell’errore dipende dal livello previsto. Per rappresentare l’incertezza di una singola previsione servirebbe quindi una verifica della copertura distinta per livelli di concentrazione.

Il grafico Q-Q confronta i quantili osservati con quelli di una distribuzione normale. Se le due distribuzioni avessero la stessa forma, i punti seguirebbero la diagonale. Le deviazioni più evidenti si osservano alle estremità, con una coda più pronunciata sul lato delle sottostime.

| Modello | Residuo medio | Mediana | DS | Asimmetria | Curtosi in eccesso | R² |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${residual_rows}

I residui medi vicini a zero convivono con mediane positive e asimmetria negativa. Sovrastime relativamente frequenti possono essere compensate da sottostime meno frequenti e più grandi. La curtosi in eccesso elevata, pari a zero nel riferimento normale, è coerente con le code osservate nel grafico. L’R² confronta l’errore quadratico con quello di una previsione costante pari alla media dei target del campione. Il confronto con la persistenza risponde alla domanda separata su una previsione di riferimento effettivamente costruibile all’emissione.

## 11.6 Dipendenza temporale degli errori

L’autocorrelazione dei residui è calcolata per le configurazioni di rete. Per ciascun ritardo si confrontano gli errori della stessa stazione su ore per cui entrambi sono osservati. Il valore riportato in figura è la media fra le stazioni.

${evidence_residual_acf}

${figure_residual_autocorrelation}

**Figura 26.** Autocorrelazione dei residui mediata sulle dodici stazioni per ritardi da 1 a 48 ore.

A un’ora la correlazione media è ${acf_ridge_1} per Ridge, ${acf_forest_1} per la foresta, ${acf_boosting_1} per il boosting e ${acf_knn_1} per il k-NN. Previsioni emesse a breve distanza possono sottostimare lo stesso episodio. Inoltre, all’emissione, l’errore di una previsione emessa meno di sei ore prima riguarda un target ancora futuro.

A sei ore le correlazioni scendono rispettivamente a ${acf_ridge_6}, ${acf_forest_6}, ${acf_boosting_6} e ${acf_knn_6}. A 24 ore valgono ${acf_ridge_24}, ${acf_forest_24}, ${acf_boosting_24} e ${acf_knn_24}. Tra stazioni, a sei ore, i valori osservati vanno da ${acf_ridge_6_min} a ${acf_ridge_6_max} in Ridge, da ${acf_forest_6_min} a ${acf_forest_6_max} nella foresta, da ${acf_boosting_6_min} a ${acf_boosting_6_max} nel boosting e da ${acf_knn_6_min} a ${acf_knn_6_max} nel k-NN. Il controllo è descrittivo. Per valutare se gli errori già osservabili possano migliorare le emissioni successive, occorrerebbe provare una correzione su un periodo separato.

## 11.7 Previsioni negative nel test

${evidence_diagnose}

Le previsioni sotto zero si concentrano in Ridge, con 1.048 casi nella configurazione locale e 1.033 in quella di rete. Nel boosting i casi sono rispettivamente 26 e 40. La foresta e il k-NN restano entro i valori positivi delle concentrazioni su cui fanno la media. Il conteggio misura la frequenza della violazione fisica nel test. La prova sulla modifica delle metriche è stata condotta in validazione (sezione 10.5).

## 11.8 Confronto tra stazioni

${evidence_station_change}

${figure_station_change}

**Figura 27.** Δ MAE per stazione nel test. Un punto a sinistra dello zero indica una riduzione del MAE con gli ingressi di rete.

Il MAE cala in ${ridge_improved_stations} stazioni con Ridge, ${forest_improved_stations} con la Random Forest, ${boosting_improved_stations} con il boosting e ${knn_improved_stations} con il k-NN. Nel riepilogo, `dMAE` è il Δ MAE e `bL` e `bN` sono i residui medi di locale e rete. Nel punteggio complessivo ogni previsione ha lo stesso peso, perciò la numerosità di target di ciascun sito ne determina il contributo. Il risultato per stazione mostra dove il vantaggio medio si traduce in un miglioramento locale.

Il guadagno più piccolo di Ridge si ha a Dingling, con Δ MAE ${dingling_ridge_change} µg/m³, mentre foresta, boosting e k-NN ottengono rispettivamente ${dingling_forest_change}, ${dingling_boosting_change} e ${dingling_knn_change} µg/m³. Nello sviluppo Dingling ha la mediana più bassa, ${dingling_median} µg/m³, e la correlazione media più bassa con le altre stazioni, ${dingling_correlation}. Il residuo medio di Ridge passa da ${dingling_ridge_bias_local} a ${dingling_ridge_bias_network} µg/m³ aggiungendo la rete, con un aumento della sovrastima. Si può ipotizzare che il livello comune della rete spinga verso l’alto la previsione di un sito con concentrazioni più basse. Anche a Huairou e Changping, che hanno correlazioni medie simili (${huairou_correlation} e ${changping_correlation}), la sovrastima media cresce, ma la riduzione del MAE è più ampia. Le statistiche aggregate suggeriscono quindi un’ipotesi da approfondire a livello di singole previsioni.

## 11.9 Confronto tra periodi

${figure_period_variability}

**Figura 28.** Δ MAE su una scala comune per i quattro blocchi di validazione e per i sei mesi di test.

| Mese | Casi | Modello | MAE locale | MAE rete | Δ MAE | RMSE locale | RMSE rete |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${holdout_month_rows}

Il segno della variazione resta favorevole alla rete in ciascun mese di test per tutti i modelli. L’entità cambia nel tempo. Per il boosting, il Δ MAE passa da ${boosting_best_month_delta} µg/m³ in ${boosting_best_month} a ${boosting_worst_month_delta} µg/m³ in ${boosting_worst_month}. Nel pannello di validazione i modelli sono ristimati prima di ogni blocco, mentre nell’ultimo periodo rimangono fissi. La figura confronta la direzione e l’entità del guadagno con questa differenza di protocollo.

## 11.10 Errori per fascia di concentrazione

Per individuare gli episodi più difficili, i casi di test vengono suddivisi per concentrazione **osservata**. Le soglie sono fissate prima del confronto usando i ${intensity_training} target di addestramento finale. Il P90 è ${intensity_p90} µg/m³ e il P99 ${intensity_p99} µg/m³. Il numero di osservazioni che ricadono in ogni fascia nel test dipende dalla distribuzione del periodo. Il guadagno percentuale è la riduzione di MAE divisa per il MAE locale della stessa fascia.

${evidence_band_change}

${figure_band_errors}

**Figura 29.** MAE e residuo medio dei modelli di rete per fascia di concentrazione osservata.

La rete riduce il MAE in tutte le fasce e per tutti i modelli. La fascia da P99 in su è quella con l’errore residuo più elevato. Lì la riduzione assoluta va da 4,30 µg/m³ per Ridge a 12,04 per il boosting. In Ridge i guadagni percentuali dal basso all’alto sono ${gain_share_ridge_low}, ${gain_share_ridge_mid} e ${gain_share_ridge_high}. Nella foresta sono ${gain_share_forest_low}, ${gain_share_forest_mid} e ${gain_share_forest_high}. Nel boosting sono ${gain_share_boosting_low}, ${gain_share_boosting_mid} e ${gain_share_boosting_high}, nel k-NN ${gain_share_knn_low}, ${gain_share_knn_mid} e ${gain_share_knn_high}. La riduzione assoluta e quella relativa rispondono a domande diverse quando il livello di partenza del MAE cambia molto.

Il residuo medio riportato nel riepilogo per fascia è positivo sotto P90 e negativo nelle fasce superiori. Nei casi da P99 in su è vicino, in valore assoluto, al MAE della fascia. Quasi tutto l’errore in quel gruppo è quindi riconducibile a sottostime. Nella fascia estrema il boosting di rete ha il MAE più basso, con Ridge quasi alla pari, ed è il boosting ad averlo anche sull’intero test. La divisione per concentrazione osservata è una diagnosi retrospettiva. Inoltre, condizionando sugli estremi osservati, una previsione con dinamica più attenuata tende già per costruzione a restare sotto i massimi o sopra i minimi.

La rarità degli episodi estremi nell’addestramento e l’uso delle sole condizioni meteorologiche all’emissione sono possibili fattori da verificare.

## 11.11 Casi senza target osservato

Il MAE misura la prestazione sulle righe in cui è disponibile la concentrazione futura. Se l’assenza del target fosse legata al valore mancante, l’errore calcolato su queste righe potrebbe differire da quello di tutti i candidati. Si usa quindi, come controllo descrittivo, la mediana delle altre stazioni all’ora del target, escludendo la stazione da valutare. La misura di contesto è usata a posteriori per la diagnosi.

${evidence_missing_targets}

La mediana di contesto è ${missing_target_median} µg/m³ nelle ore con target mancante e ${observed_target_median} µg/m³ nelle ore con target osservato. Da ${missing_target_p90_limit} µg/m³ in su le quote sono rispettivamente ${missing_target_share_p90} e ${observed_target_share_p90}. Fra i casi con contesto disponibile, le misure di rete non mostrano un addensamento delle assenze nelle ore con concentrazione di rete più elevata. Inoltre, in ${missing_target_without_context} dei ${missing_target_cases} casi senza target manca anche il contesto. Per tutti i target assenti, il dato della rete descrive il contesto e lascia sconosciuta la concentrazione locale. Il controllo non identifica il meccanismo delle assenze.

## 11.12 Segnalazione dei superamenti

Il comando `diagnose-alerts` applica alle previsioni già salvate del test i livelli selezionati in validazione nella sezione 10.6. Il confronto riguarda i ${holdout_common} casi comuni a tutti i metodi. La soglia dell’evento è il P90 dell’addestramento finale, pari a 179 µg/m³. Per comprendere quanto le previsioni possano anticipare concentrazioni elevate, si separano i superamenti in due gruppi. Nel primo, denominato «già alti», anche la misura all’emissione è pari o superiore alla soglia. Nel secondo, denominato «nuovi», la misura all’emissione è inferiore. Ogni coppia stazione-ora è un caso distinto, comprese le ore consecutive di uno stesso episodio.

${evidence_alerts}

${figure_alert_scores}

**Figura 30.** A sinistra, recall e precisione delle segnalazioni ai livelli scelti in validazione. A destra, quota di superamenti segnalati per livello osservato all’emissione.

Gli eventi sono 8.322, pari al 16,5% dei casi comuni. La persistenza, con livello di avviso di 185 µg/m³, ne individua il 67,1%, con una precisione del 71,3%. Per ciascuna configurazione di apprendimento il recall è maggiore, compreso fra il 69,4% e l’80,4%, mentre la precisione varia dal 65,5% al 73,3%.

Il boosting di rete offre un esempio concreto. Con un livello di avviso di 155 µg/m³, si simulano 6.638 segnalazioni corrette, 1.684 eventi mancati e 2.891 falsi allarmi. Il recall è 6.638 / 8.322 = 79,8% e la precisione è 6.638 / (6.638 + 2.891) = 69,7%. La logistica di rete raggiunge rispettivamente il 79,4% e il 69,1%. I due metodi ottengono quindi valori vicini, con circa un evento mancato su cinque. La foresta di rete ha il recall più alto, 80,4%, con una precisione del 69,0%.

Dei superamenti osservati, 5.804 appartengono al gruppo con misura all’emissione già alta e 2.518 al gruppo con misura iniziale sotto soglia. La persistenza non riesce a segnalare i secondi, poiché usa la misura iniziale come previsione e il livello selezionato, 185 µg/m³, è superiore alla soglia di 179 µg/m³. I modelli riescono invece a individuarne una parte, dall’8,6% di Ridge locale al 47,4% del boosting di rete. Questo è un riscontro del potenziale informativo delle previsioni quando la misura iniziale è ancora sotto soglia. L’analisi confronta due istanti distanti sei ore. L’inizio effettivo e la durata dell’episodio richiederebbero lo studio delle ore intermedie.

L’aggiunta della rete aumenta il recall di questo gruppo per Ridge, foresta, boosting e logistica. Per k-NN si osserva una lieve diminuzione dal 40,6% al 39,2%, insieme a un livello di avviso più alto (160 anziché 150 µg/m³). Il confronto combina quindi l’effetto della configurazione e quello del livello selezionato. Considerando invece la precisione media (AP), che riassume l’ordinamento dei punteggi a differenti livelli, si osserva un aumento con la rete in tutte le famiglie. Si passa da 0,751 a 0,770 per Ridge, da 0,764 a 0,788 per la foresta, da 0,768 a 0,791 per il boosting, da 0,752 a 0,775 per k-NN e da 0,754 a 0,774 per la logistica.

Si esplora anche la sensibilità del confronto alla definizione dell’evento. La soglia osservata viene fatta variare da 50 a 350 µg/m³, a passi di 10. Per ogni soglia si selezionano nuovamente in validazione i livelli di avviso dei modelli di regressione e della persistenza. La logistica stimata per il P90 è invece inclusa nel confronto dei livelli di avviso per quell’evento specifico. Si stima inoltre l’incertezza delle differenze al P90 con 10.000 repliche di bootstrap appaiato a blocchi di sette giorni, come per il MAE. Il ricampionamento confronta gli esiti sugli stessi casi e mantiene fissi i modelli e i livelli selezionati.

${evidence_alert_sweep}

${figure_alert_curves}

**Figura 31.** In alto, recall e precisione dei modelli di rete e della persistenza al variare della soglia dell’evento; la linea verticale indica il P90. In basso, evento fisso al P90 e tutti i possibili livelli di avviso; i rombi indicano quelli scelti in validazione.

Il pannello superiore della Figura 31 mostra come cambiano le prestazioni quando si ridefinisce l’evento. Per esempio, a 150 µg/m³ il boosting di rete ottiene un recall dell’80% e una precisione del 75%, contro il 77% e il 70% della persistenza. A 300 µg/m³ l’ordine cambia: il boosting ha un recall del 66% contro il 69% della persistenza, con una precisione del 48% contro il 46%. Alle soglie elevate, la scarsità degli eventi di validazione può rendere meno stabile la scelta dei livelli.

Nel pannello inferiore l’evento resta invece il superamento del P90 e varia soltanto il livello di avviso. In prossimità del recall della persistenza (67%), le curve dei modelli indicano una precisione intorno al 75–76%, rispetto al 71% della persistenza. Questa lettura descrive il compromesso osservato sul test e non costituisce una nuova selezione dei livelli.

Per tutti i modelli di rete, il guadagno di recall rispetto alla persistenza è compreso fra 5,8 e 13,3 punti percentuali, con intervalli al 95% interamente positivi. Per la precisione, gli intervalli delle differenze comprendono lo zero in tutti i casi. Le differenze di recall e precisione tra logistica e boosting di rete hanno entrambe intervalli che comprendono lo zero. I dati non evidenziano quindi una differenza netta fra i due metodi, senza che ciò costituisca una verifica di equivalenza.

Nel confronto tra configurazioni locale e di rete, gli intervalli sostengono un aumento del recall per Ridge (+3,6 punti), foresta (+4,9), boosting (+5,1) e logistica (+2,0). Per k-NN il recall è inferiore di 1,7 punti e la precisione superiore di 3,6 punti. Questi intervalli riguardano il complesso degli eventi al P90. Le percentuali nei gruppi «già alti» e «nuovi» sono risultati descrittivi.

L’analisi rappresenta una simulazione retrospettiva di possibili segnalazioni. Il progetto non costituisce un sistema di allerta operativo, non acquisisce dati in tempo reale e non invia notifiche. Il P90 è un riferimento statistico interno allo studio. La scelta dei livelli mediante F1 è stata introdotta dopo l’esame dei risultati preliminari sul test, anche se il loro calcolo utilizza esclusivamente la validazione. Per verificare una futura regola operativa occorrerebbe quindi un periodo cronologicamente successivo e indipendente da tutte le esplorazioni effettuate.

# 12. Discussione e conclusioni

## 12.1 Risposta alla domanda di ricerca

Per le dodici stazioni e il periodo di test analizzati, le misure contemporanee delle altre stazioni hanno valore predittivo aggiuntivo. A parità di modello e target osservati, tutti e quattro i modelli riducono il MAE e gli intervalli appaiati a blocchi sostengono il segno del guadagno nel periodo considerato. Questa informazione entra nei modelli attraverso due componenti principali delle altre stazioni.

La correlazione fra siti descrive un segnale condiviso. Il confronto delle previsioni misura quanto è utile conoscerlo all’emissione. L’interpretazione causale richiederebbe un disegno distinto, in grado di separare l’eventuale trasporto degli inquinanti dai fattori comuni, come il meteo o le sorgenti di emissione.

La classificazione dei superamenti completa la valutazione predittiva. Con i livelli di avviso selezionati in validazione, tutti i modelli individuano una quota di eventi maggiore della persistenza, con un compromesso fra capacità di rilevamento e falsi allarmi. Il boosting e la logistica di rete presentano prestazioni vicine, mostrando che anche una previsione numerica può essere utilizzata per simulare una decisione di classe. I modelli prevedono parte dei superamenti con misura iniziale sotto soglia, ma anche quelli con il recall più alto ne mancano complessivamente circa uno su cinque. L’utilità pratica delle regole va valutata alla luce delle sottostime nei picchi e dei costi delle segnalazioni errate.

## 12.2 Limiti e sviluppi

Il disegno permette di valutare un periodo futuro nelle stazioni già osservate. Un periodo di test più lungo permetterebbe di verificare la stabilità del guadagno fra stagioni e anni. Una valutazione su siti esclusi dall’addestramento risponderebbe invece alla domanda sul trasferimento a nuove stazioni. L’orizzonte di sei ore, i ritardi locali e la sintesi di rete delimitano la portata del confronto. Le due componenti non conservano l’identità delle singole centraline e, quando le altre stazioni non hanno misure, si calcolano su valori mediani di addestramento: il modello non distingue questo caso. Attribuire un ruolo ai singoli ritardi o agli altri inquinanti richiederebbe aggiungerli o rimuoverli in validazione in modo controllato.

Nel test manca il target per il ${holdout_missing_value_share} dei candidati. Il controllo indirettamente basato sulle altre stazioni copre soltanto i casi in cui è disponibile una misura di contesto. Per ridurre le sottostime si potrebbe confrontare la perdita quadratica con perdite assolute o quantili.

Per trasformare la simulazione della sezione 11.12 in un sistema operativo, occorrerebbe anzitutto concordare con i destinatari la soglia d’intervento e l’importanza relativa dei superamenti mancati e dei falsi allarmi. Questi elementi determinerebbero il criterio di scelta del livello di avviso. Servirebbe inoltre conoscere gli orari effettivi di disponibilità delle misure, perché il dataset registra l’ora della misurazione ma lascia sconosciuta quella della pubblicazione. Infine, si dovrebbe realizzare il processo di acquisizione dei dati, produzione delle previsioni e invio degli avvisi, verificandone e monitorandone il funzionamento su dati futuri indipendenti.

## 12.3 Riproducibilità

`config.toml` registra orizzonte, confini temporali, ritardi, iperparametri e semi. `uv.lock` fissa le dipendenze. Il README documenta l’ordine dei comandi per rigenerare gli output. Per riprodurre le metriche del test si può partire da `outputs/analysis/holdout_predictions.csv.gz`, allineando i metodi per stazione e ora del target. Le tabelle per stazione, mese e fascia derivano dai medesimi residui. Il comando `select-alert-levels` sceglie in validazione i livelli di avviso e `diagnose-alerts` li applica alle previsioni del test, salvando conteggi, metriche e intervalli in `outputs/analysis/alert_diagnosis.json`. La generazione della relazione usa i risultati sperimentali salvati.

# Riferimenti e uso dell'IA

Chen, S. (2017). *Beijing Multi-Site Air Quality*. UCI Machine Learning Repository. [DOI 10.24432/C5RK5G](https://doi.org/10.24432/C5RK5G).

World Health Organization (2024). *Ambient (outdoor) air pollution*. Scheda informativa del 24 ottobre 2024. [who.int](https://www.who.int/news-room/fact-sheets/detail/ambient-(outdoor)-air-quality-and-health).

Documentazione di scikit-learn per le implementazioni di riferimento. [Ridge](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html) · [RandomForestRegressor](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html) · [HistGradientBoostingRegressor](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html) · [KNeighborsRegressor](https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.KNeighborsRegressor.html) · [LogisticRegression](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html) · [PCA](https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.PCA.html).

L’IA generativa ha supportato lo sviluppo e la verifica del codice, l’approfondimento metodologico e la redazione della relazione.
