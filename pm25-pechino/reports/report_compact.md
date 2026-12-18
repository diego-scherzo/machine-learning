# 1. La domanda

**Contesto e motivazione.** L’[Organizzazione mondiale della sanità](https://www.who.int/news-room/fact-sheets/detail/ambient-(outdoor)-air-quality-and-health) indica il particolato fine come causa di malattie cardiovascolari, respiratorie e tumori. Immaginiamo un servizio cittadino che a ogni ora stima, per ogni centralina, il PM₂.₅ di **${horizon_hours} ore** dopo. Chi gestisce le attività all’aperto di una scuola vicina potrebbe decidere alle otto se confermare quella delle due. Un superamento non segnalato lascia le persone esposte, un falso allarme fa rinunciare senza motivo. È uno scenario che orienta lo studio e non un servizio realizzato. Il protocollo assume che le misure dell’ora di emissione siano già disponibili.

**Domande.** Le misure delle altre stazioni riducono l’errore rispetto a storia locale, meteo e calendario? Il risultato vale per famiglie di modelli diverse? Si possono anticipare i superamenti, e con quanti falsi allarmi? Dove il modello sbaglia di più?

**Natura del problema.** È una **regressione supervisionata su serie temporali**: il modello riceve le misure note all’ora di emissione e restituisce una concentrazione. Le dodici serie diventano una tabella con un esempio per stazione e ora, e un solo modello serve tutte le stazioni. Si affianca una **classificazione binaria**, superamento o no di una soglia a sei ore, ricavata dalle concentrazioni previste oppure da una regressione logistica. Le righe vicine nel tempo si somigliano, quindi la valutazione rispetta l’ordine cronologico. L’obiettivo è predire, non stabilire cause.

**Utilità.** I risultati danno una stima per stazione con il suo errore medio, una simulazione delle segnalazioni, una misura di quanto aiutino le altre stazioni e indicazioni sulla qualità dei dati della rete.

# 2. Dati e controllo di qualità

Il dataset [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G) contiene le misure orarie di dodici siti dal marzo 2013 al febbraio 2017. Secondo UCI, l’aria è misurata dal centro di monitoraggio ambientale di Pechino e il meteo viene dalla stazione meteorologica più vicina. Un’osservazione è una stazione in un’ora.

| Variabili | Significato e unità | Ruolo |
| :--- | :--- | :--- |
| year, month, day, hour, station | Tempo e sito | Chiave; mese e ora sono ingressi |
| `PM2.5` | Particolato fine, µg/m³ | Target, ritardi e componenti delle altre stazioni |
| PM10, SO2, NO2, CO, O3 | Altri inquinanti, µg/m³ | Non usati come ingressi |
| TEMP, DEWP, PRES, RAIN | °C, °C, hPa, mm | Ingressi |
| wd, WSPM | Direzione e velocità (m/s) del vento | Ingressi |

Gli altri inquinanti restano fuori per isolare il contributo delle altre stazioni; non abbiamo verificato se ridurrebbero l’errore. Per associare in modo univoco la misura futura serve una riga per ogni coppia stazione-ora, quindi controlliamo prima il calendario e poi le misure.

${evidence_overview}

${evidence_station_hours}

Tutte le coppie attese sono presenti nelle **${station_count} stazioni**, senza duplicati. Una riga può però avere la misura mancante, che contiamo colonna per colonna.

${evidence_missing_columns}

# 3. Divisione tra sviluppo e test

Dividiamo i dati in ordine di tempo prima di analizzarli. Se il test entrasse nelle scelte, l'errore finale sembrerebbe migliore del vero: è il **data leakage**, informazione del futuro che entra nella costruzione del modello.

${evidence_split}

La divisione è un **hold-out cronologico**: un solo confine su una data, sviluppo prima e test dopo. Non è casuale, perché ore vicine sono molto simili e una divisione a caso farebbe sembrare l'errore più basso del vero. Il test dura sei mesi, da autunno a inverno, e le stazioni sono le stesse del periodo di sviluppo: misuriamo la previsione del futuro di queste stazioni, non di stazioni nuove.

**Data Quality Report.** Per ogni variabile dello sviluppo contiamo valori, mancanti e valori distinti (la **cardinalità**) e ne riassumiamo la distribuzione.

${evidence_dqr_numeric}

${evidence_dqr_categorical}

Le assenze restano sotto il 6%, con il massimo per il CO. Negli inquinanti la media supera la mediana: poche ore molto alte allungano la coda. Il CO ha solo 132 valori distinti, quindi è registrato in modo più grossolano. Nessuna variabile è costante.

${evidence_consistency}

Ci sono tre segnali da conoscere. In 21.156 ore il PM₂.₅ supera il PM₁₀, di cui fa parte: la causa non è documentata e indica un’incertezza di misura. Due coppie di stazioni hanno meteo identico. Il CO ripete 43 volte il valore 10.000, forse un limite di registrazione, da verificare.

Guardiamo poi dove manca il PM₂.₅.

${evidence_dev_missing}

${figure_station_missingness}

**Figura 1.** Quota di misure di PM₂.₅ mancanti per stazione e mese di sviluppo. Ogni quota usa le righe della propria combinazione di stazione e mese.

${evidence_runs}

${missing_run_findings} Le assenze consecutive possono rendere indisponibili più ritardi locali nello stesso esempio.

**Cause delle assenze.** Il dataset non indica perché una misura manca, quindi non ne conosciamo le cause. Non possiamo assumere che le assenze siano completamente casuali: la quota cambia molto tra stazioni e mesi (Figura 1) e una parte forma sequenze di ore consecutive. Resta ignoto se l'assenza dipenda dal valore stesso, per esempio da un fermo dello strumento quando la concentrazione è molto alta.

**Piano di qualità.** Il target mancante esclude l’esempio e non viene ricostruito. Gli ingressi mancanti prendono la mediana di addestramento in Ridge, k-NN e logistica; foresta e boosting li gestiscono. Il vento mancante è una categoria. I picchi e i valori sospetti si conservano.

**Bias e limiti del dataset.** Dodici siti di una sola città fra 2013 e 2017, senza sorgenti di emissione, traffico, previsioni del meteo né ora di pubblicazione delle misure. Le assenze non sono uniformi e il test copre un solo autunno-inverno.

# 4. Il target a sei ore

Per una previsione emessa all'ora <i>t</i> cerchiamo il PM₂.₅ della stessa stazione esattamente **${horizon_hours} ore dopo**.

${evidence_targets}

Distinguiamo **${target_candidates} candidati nello sviluppo** e **${targets_available} target osservati**. Solo questi ultimi hanno una misura con cui confrontare una previsione.

L'ora del target determina il periodo della previsione: nessun esempio di sviluppo usa una risposta che cade nel test.

# 5. Esplorazione nello sviluppo

${evidence_exploration}

${evidence_extremes}

Le **${exploration_observed} misure di sviluppo** hanno mediana **${exploration_median} µg/m³** e P90 **${exploration_p90} µg/m³**. La coda arriva a **${pm25_max} µg/m³** e contiamo **${pm25_upper_iqr_cases} misure** sopra la soglia interquartile (Q3 + 1,5 × IQR). Una misura sopra la soglia è anomala ma non per questo errata, quindi controlliamo se i valori alti sono validi. Non troviamo valori fisicamente impossibili (concentrazioni nulle o negative, precipitazioni o vento negativi, punto di rugiada sopra la temperatura: ${impossible_total} casi). Inoltre ${extreme_above_supported} delle ${extreme_above} misure sopra la soglia (${extreme_above_supported_share}) hanno, nell'ora precedente della stessa stazione o nella mediana delle altre stazioni, un valore almeno pari alla soglia: non sono letture isolate. Tra le ${extreme_limit_cases} misure di almeno ${extreme_limit} µg/m³ il sostegno c'è in ${extreme_limit_supported} casi e le ${extreme_limit_unsupported} rimanenti non le abbiamo potute verificare. Il massimo, ${extreme_max_value} µg/m³ (${extreme_max_station}, ${extreme_max_time}), ha ${extreme_max_previous} µg/m³ nell'ora precedente. Conserviamo questi picchi, anomali ma validi, perché vogliamo valutare anche gli episodi intensi. Il controllo non esclude errori che colpiscano più stazioni e non sostituisce una fonte indipendente.

**Sbilanciamento del target.** L’evento è una concentrazione a sei ore di almeno 179 µg/m³, il P90 dei target di sviluppo.

${evidence_target}

${figure_target_balance}

**Figura 2.** Target con la soglia e quota di superamenti per mese, ora e stazione.

Gli eventi sono il 10%, uno ogni nove non eventi: rispondere sempre «no» sarebbe corretto nel 90% dei casi senza segnalare nulla, perciò valutiamo recall, precisione e F1. La quota va dall’1,1% di agosto al 18,8% di ottobre, quindi gli avvisi contano soprattutto in autunno e inverno. Il 35,1% dei superamenti con misura nota parte da un valore sotto soglia, che la sola ultima misura non anticipa. Gli episodi durano in mediana quattro ore, meno dell’orizzonte.

${evidence_conditions}

Con vento fino a 1 m/s la soglia è superata nel 15,2% dei casi, oltre 5 m/s nello 0,1%; con pioggia nel 2,3% contro il 10,3%. Sono associazioni, coerenti con ristagno e pulizia dell’aria, che sostengono il meteo tra gli ingressi.

${figure_development_overview}

**Figura 3.** Correlazioni di Pearson tra stazioni nello sviluppo. Ogni correlazione usa soltanto le ore con una misura in entrambe le stazioni.

${station_associations}

L’**analisi delle componenti principali** (PCA) permette di studiare insieme le oscillazioni delle dodici stazioni. Ciascuna componente è una combinazione pesata delle serie, costruita per rappresentare la maggiore variabilità possibile lungo una nuova direzione. La prima (PC1) spiega la quota più ampia. Si standardizza ogni serie, riportandola a media zero e deviazione standard unitaria, e si utilizzano le ore di sviluppo in cui tutte le stazioni sono misurate.

${evidence_components}

${figure_station_components}

**Figura 4.** Quota di variabilità di ogni componente e peso delle stazioni nelle prime due.

Nelle 24.937 ore complete, PC1 spiega l’89,7% della variabilità complessiva e ha pesi positivi e simili per tutte le stazioni, descrivendo un’oscillazione condivisa. PC2 spiega il 4,0% e mette in evidenza differenze fra gruppi di stazioni. Insieme arrivano al 93,7%: la rete si può quindi riassumere con due variabili, ed è in questa forma che entra nei modelli (sezione 7).

${monthly_figure}

**Figura 5.** Mediana e P90 mensili nello sviluppo. La variabilità nel tempo motiva una valutazione su blocchi cronologici.

Le scale diverse fra le variabili motivano la standardizzazione in Ridge, k-NN e logistica. La direzione del vento è una categoria senza un ordine numerico.

**Autocorrelazione del PM₂.₅.** È la correlazione tra il PM₂.₅ all'ora <i>t</i> e quello della stessa stazione all'ora <i>t</i> − <i>k</i>. La calcoliamo per ogni stazione da 0 a 48 ore sui soli dati di sviluppo (Figura 6).

${figure_pm25_autocorrelation}

**Figura 6.** Autocorrelazione del PM₂.₅ per stazione (linee blu) e media (arancione). Le linee tratteggiate segnano i ritardi usati come ingressi.

${evidence_autocorrelation}

La media è ${acf_lag1} a 1 ora, ${acf_lag6} a 6 ore, ${acf_lag24} a 24 ore e ${acf_lag48} a 48 ore, e le stazioni differiscono poco. La curva sostiene i ritardi 1 e 6: l'ora precedente è quasi identica a quella attuale e il livello attuale spiega circa il ${acf_lag6_variance_share} della variabilità a sei ore (il quadrato del coefficiente), quindi resta spazio per gli altri ingressi. A 24 ore la curva continua a scendere (da ${acf_lag23} a 23 ore a ${acf_lag25} a 25 ore) senza risalire: non si vede un ciclo giornaliero marcato, e il ritardo 24 resta un'ipotesi non verificata. I ritardi erano stati fissati prima di questo calcolo.

**Che cosa ne ricaviamo.** La coda lunga porta a scegliere il MAE e a guardare i picchi a parte. La rarità degli eventi richiede recall e precisione. I superamenti che partono sotto soglia e l’autocorrelazione di 0,76 a sei ore dicono che l’ultima misura è informativa ma non basta. Le stazioni correlate si riassumono in due componenti. Nell’uso immaginato servirebbero soprattutto avvisi nella stagione fredda e una previsione del meteo.

# 6. Persistenza e metriche

La baseline è la **persistenza**, cioè la misura locale all'emissione usata come previsione: non ha parametri e dice se un modello aggiunge qualcosa all'ultima osservazione. Non usiamo un riferimento stagionale, cioè il valore di 24 ore prima del target, perché è più lontano dal target della misura all'emissione: è una scelta motivata e non un confronto eseguito.

La metrica principale è il **MAE**, la media degli errori assoluti: è in µg/m³, si legge direttamente come errore orario medio ed è meno dominata dai pochi valori estremi. Affianchiamo l'**RMSE**, radice della media degli errori al quadrato, che dà maggior peso agli scarti grandi. Nei confronti appaiati, **Δ MAE = MAE con le altre stazioni − MAE locale**. Un valore sotto zero indica una riduzione dell'errore.

Per valutare i superamenti, si definisce un **evento** quando la concentrazione a sei ore raggiunge il 90° percentile (P90) dei target di addestramento. Il **livello di avviso** determina invece quando si simula una segnalazione. Può essere un valore della concentrazione prevista, della misura attuale per la persistenza o della probabilità stimata dalla logistica. Per esempio, un livello di avviso di 155 µg/m³ può anticipare alcuni superamenti della soglia di 179 µg/m³. Il **recall** è la quota di eventi individuati e la **precisione** la quota di segnalazioni corrette. Per tutti i metodi si sceglie in validazione il livello che massimizza la **F1 = 2PR / (P + R)**, media armonica di precisione P e recall R.

# 7. Ingressi e tabella di analisi

I modelli leggono una tabella con una riga per stazione e ora di emissione. Il comando che la costruisce conta le righe e gli ingressi delle due configurazioni.

${evidence_features}

Per isolare il contributo delle altre stazioni costruiamo due insiemi di ingressi sulle stesse **${feature_rows} righe di sviluppo**. La configurazione con le altre stazioni aggiunge agli stessi ingressi locali le prime due **componenti principali** del PM₂.₅ delle altre undici stazioni, misurato all'ora di emissione.

| Configurazione | Ingressi disponibili all'emissione |
| :--- | :--- |
| Locale (${local_feature_count}) | Ritardi di PM₂.₅ di ${feature_lags} ore, calendario ciclico e meteorologia locale |
| Con altre stazioni (${network_feature_count}) | Ingressi locali e prime due componenti principali del PM₂.₅ contemporaneo delle altre stazioni |

I ritardi descrivono il livello attuale (0 ore), la variazione recente (1 ora), l'andamento sulla stessa durata dell'orizzonte (6 ore) e il valore alla stessa ora del giorno precedente (24 ore). Ora e mese sono codificati con seno e coseno, così le 23 restano vicine alle 0 e dicembre a gennaio.

Le stazioni sono molto correlate, perciò undici colonne separate ripeterebbero in gran parte la stessa informazione. Ogni componente è una somma pesata delle undici serie standardizzate. La prima descrive il livello comune, la seconda la principale differenza fra gruppi di stazioni.

**Tabella di analisi.** I modelli non leggono le righe dei CSV ma una **Analytics Base Table (ABT)**: una riga per esempio, cioè per stazione e ora di emissione <i>t</i>, con le colonne di identificazione (stazione, ora di emissione e ora del target), il **target** (il PM₂.₅ della stessa stazione a <i>t</i> + ${horizon_hours}) e le **feature**: ${local_feature_count} per la configurazione locale (4 di calendario, 4 ritardi del PM₂.₅ e 6 meteorologiche) e ${network_feature_count} con le altre stazioni (più le 2 componenti di rete). La tabella salvata conserva la misura di ciascuna delle dodici stazioni all'emissione, una per colonna: le componenti si calcolano da queste, esclusa la stazione da prevedere, con pesi stimati sull'addestramento (sezione 9). Nello sviluppo la ABT ha ${feature_rows} righe, ${targets_available} con il target disponibile. È un file derivato e i CSV originali restano invariati.

**Correlazione tra gli ingressi.** Calcoliamo il coefficiente di Pearson tra le ${correlation_feature_count} feature numeriche della configurazione con le altre stazioni, su ${correlation_rows} esempi di sviluppo con il target disponibile. Sono ${correlation_strong_count} su ${correlation_pair_count} le coppie con |r| almeno 0,7 (la matrice completa è nella relazione estesa): i ritardi del PM₂.₅ tra loro (r = ${correlation_lag0_lag1} tra ritardo 0 e 1), i ritardi con la prima componente delle altre stazioni (r = ${correlation_lag0_component} con il ritardo 0) e le variabili stagionali (temperatura, punto di rugiada, pressione e coseno del mese).

Questa ridondanza si chiama multicollinearità: in un modello lineare rende instabili i coefficienti, anche quando le previsioni restano stabili. Ridge penalizza i coefficienti grandi ed è uno dei motivi per cui partiamo da un modello lineare regolarizzato. La ricerca della sezione 10.3 mostra però che l'errore cambia pochissimo con α, quindi la ridondanza non sembra danneggiare le previsioni; i coefficienti non li abbiamo esaminati. Nel boosting la ridondanza divide il merito tra ingressi simili. L'alta correlazione tra la prima componente e il ritardo 0 è coerente con un guadagno contenuto della rete, ma non l'abbiamo testata separatamente. Pearson misura solo relazioni lineari e non indica causalità.

# 8. Validazione cronologica

Usiamo blocchi cronologici con addestramento espansivo e ammettiamo in ciascun train solo i target osservati **prima della prima emissione del blocco**. Così nessun dato successivo all'emissione entra nella stima di mediane, scale, componenti principali, categorie o parametri. Le configurazioni e gli iperparametri si decidono su questi blocchi.

La prima emissione della validazione è il **${first_preprocess_issue}** e l'ultimo target usato per stimare i parametri del primo blocco è del **${first_preprocess_last_label}**. I quattro blocchi iniziano a gennaio, marzo, maggio e luglio 2016.

${figure_protocol_timeline}

**Figura 7.** Il protocollo nel tempo. In azzurro il periodo di addestramento, in rosso mattone i quattro blocchi di validazione, in verde il test. La linea tratteggiata è l'inizio del test.

# 9. I modelli

Si confrontano quattro famiglie di regressione. **Ridge** rappresenta una relazione lineare regolarizzata, utile con ingressi correlati. La **Random Forest** combina le previsioni di molti alberi diversificati, mentre il **gradient boosting** costruisce alberi in sequenza per correggere gli errori. Il **k-NN pesato** utilizza direttamente i casi passati più simili. Gli alberi permettono di rappresentare soglie e interazioni fra variabili. Il confronto verifica se il contributo delle misure di rete emerge con diverse modalità di apprendimento.

**Le componenti delle altre stazioni.** Per ogni blocco, e per ogni stazione da prevedere, si stima la PCA delle altre undici sulle sole righe di addestramento. Una misura mancante prende la mediana di addestramento di quella stazione, ogni serie si standardizza e si tengono le prime due componenti. Gli stessi pesi si applicano poi ai dati successivi e tutti i modelli ricevono le stesse due colonne.

${evidence_input_components}

Le due componenti conservano fra il ${input_variance_low} e il ${input_variance_high} della variabilità delle undici stazioni, considerando ogni stazione da prevedere e ogni blocco.

**Ridge** usa una regressione lineare con penalità quadratica sui coefficienti. Fissiamo α = ${ridge_alpha}. Per ogni blocco stimiamo mediana, scala e codifica del vento sulle righe di addestramento. Imputiamo i valori numerici mancanti con la mediana e standardizziamo le variabili. La direzione del vento ha una colonna binaria per categoria.

Σ<sub>i</sub> (y<sub>i</sub> − ŷ<sub>i</sub>)² + α Σ<sub>j</sub> w<sub>j</sub>²

La **Random Forest** fa la media di ${forest_trees} alberi, ciascuno addestrato su un campione di righe estratto con ripetizione e con un terzo delle variabili a ogni divisione, per avere alberi diversi; ogni foglia contiene almeno ${forest_leaf_rows} righe e il seme è fisso. Il vento ha una colonna binaria per categoria e i valori numerici mancanti restano tali.

Il **gradient boosting a istogrammi** aggiunge alberi che correggono i residui del modello corrente. Fissiamo ${boosting_rounds} iterazioni, un tasso di apprendimento pari a ${boosting_learning_rate} e ${boosting_leaves} foglie al massimo per albero. Gli alberi gestiscono i mancanti e trattano il vento come categoria. Il numero di iterazioni è fisso per evitare una partizione interna casuale. L'addestramento minimizza l'errore quadratico, mentre il confronto principale usa il MAE.

Il **k-NN pesato** ricerca nell’addestramento le <i>k</i> situazioni più simili al caso da prevedere, misurando la distanza euclidea tra gli ingressi. La previsione è una media dei target dei vicini, pesata con l’inverso della distanza per dare più importanza ai casi simili. Si applica lo stesso preprocessing di Ridge, poiché le scale delle variabili influenzano le distanze.

ŷ = Σ<sub>i</sub> w<sub>i</sub> y<sub>i</sub> / Σ<sub>i</sub> w<sub>i</sub>, con w<sub>i</sub> = 1 / d<sub>i</sub>

Nella formula, y<sub>i</sub> indica il target del vicino i, d<sub>i</sub> la sua distanza e w<sub>i</sub> il peso. Se vi sono vicini a distanza zero, contribuiscono soltanto questi. Un numero ridotto di vicini rende la previsione più sensibile ai singoli esempi, mentre un numero elevato può attenuare anche differenze informative. Si confrontano cinque valori di k compresi tra 10 e 200 in validazione.

${evidence_knn_search}

Il MAE di validazione è minimo con **k = ${knn_neighbors}** in entrambe le configurazioni, e usiamo questo valore.

Per la classificazione dei superamenti si stima anche una **regressione logistica**. Si assegna etichetta 1 ai target pari o superiori al P90 dell’addestramento ed etichetta 0 agli altri. La funzione logistica trasforma la somma degli ingressi pesati in una probabilità p compresa fra 0 e 1. La segnalazione è simulata quando p raggiunge il livello di probabilità scelto in validazione.

p = 1 / (1 + exp(−(w<sub>0</sub> + Σ<sub>j</sub> w<sub>j</sub> x<sub>j</sub>)))

**Scelta degli iperparametri.** Per Ridge e boosting partiamo dai valori predefiniti di scikit-learn; per la foresta limitiamo variabili per divisione e righe per foglia; per la logistica usiamo la stessa penalità quadratica con intensità 1. Le impostazioni sono uguali per le due configurazioni e per tutti i blocchi, perché la domanda riguarda gli ingressi a parità di modello. La sezione 10.3 confronta quelle di Ridge e boosting con una ricerca a griglia sui blocchi di validazione.

La selezione delle famiglie copre relazioni lineari, modelli ad alberi e metodi basati sulla somiglianza. Altre procedure, fra cui Lasso, SVR e reti neurali, richiederebbero scelte ulteriori sulla regolarizzazione, sulla rappresentazione degli ingressi o sulla struttura del modello. Il loro rendimento rimane da valutare sperimentalmente.

# 10. Validazione: risultati e prove

## 10.1 Il confronto sui quattro blocchi

Nei confronti appaiati **Δ MAE = MAE con le altre stazioni − MAE locale**, sui medesimi **${ridge_validation_rows} casi** per i quattro modelli. Un valore sotto zero indica una riduzione dell'errore.

| Modello | MAE locale | MAE altre | Δ MAE | RMSE locale | RMSE altre |
| :--- | ---: | ---: | ---: | ---: | ---: |
${validation_comparison}

Con la rete scendono sia il MAE sia l’RMSE in tutte e quattro le famiglie. Per la Random Forest il Δ MAE è **${forest_mae_change} µg/m³**. Nei **${ridge_common_rows} casi comuni**, la persistenza ha MAE **${persistence_mae}**, il boosting locale **${boosting_local_common_mae}** e quello con le altre stazioni **${boosting_network_common_mae} µg/m³**.

Per Ridge, Random Forest e boosting, si calcola anche il MAE sulle righe di addestramento di ciascun blocco. L’aggregazione conta ogni uso delle righe, che possono ricomparire nelle finestre sovrapposte. Per il k-NN pesato questo confronto è poco informativo: ciascuna riga di addestramento ritrova se stessa a distanza zero e tende a riprodurre il proprio target. Per Ridge e boosting il MAE di validazione aggregato è minore di quello di addestramento, anche se per il boosting sale nei primi due blocchi. Per la foresta è invece maggiore. Il divario dipende anche dalle caratteristiche dei periodi osservati.

| Configurazione | MAE addestramento | MAE validazione | Validazione − train |
| :--- | ---: | ---: | ---: |
${training_validation_rows}

Un errore di addestramento molto più basso di quello di validazione indica sovradattamento. Succede alla foresta, che con alberi profondi si adatta molto ai dati visti; il suo errore di validazione resta comunque fra quello di Ridge e quello del boosting. Nel boosting non accade in aggregato, ma nei primi due blocchi peggiora fuori campione: non possiamo escludere un sovradattamento moderato, che la sezione 10.3 verifica. I modelli restano lontani dalle concentrazioni estreme, come mostra la sezione 11.4.

## 10.2 Contributo degli ingressi

Per vedere quanto un modello già stimato usi ciascun gruppo di ingressi si rimescolano, nella finestra di validazione, le righe delle colonne del gruppo e si misura di quanto sale il MAE (**importanza per permutazione**). Le due componenti si rimescolano insieme.

${evidence_importance}

Le due componenti sono il gruppo più importante per Ridge (+13,17 µg/m³), foresta (+11,36) e boosting (+11,61), quasi interamente per la prima, cioè per il livello comune della rete. Nel k-NN pesano di più i ritardi locali (+10,81 contro +5,74). Gli aumenti descrivono quanto un modello già stimato si appoggia a un gruppo di ingressi: non si sommano e non indicano cause.

## 10.3 Ricerca degli iperparametri

Gli iperparametri non si apprendono dai dati di addestramento: si scelgono su dati diversi. Usiamo i blocchi cronologici di validazione e mai il test. Confrontiamo **${search_candidates} combinazioni di boosting** (tasso di apprendimento ${search_rates}, foglie ${search_leaves}, da ${search_iterations_min} a ${search_iterations_max} iterazioni) e **${search_ridge_count} valori di α** per Ridge, da ${search_ridge_alpha_min} a ${search_ridge_alpha_max}. Il criterio è il MAE di validazione aggregato. Il codice controlla che la griglia riproduca i risultati già salvati per le impostazioni iniziali. La Random Forest non entra nella ricerca. Il numero di vicini del k-NN è già stato scelto nella sezione 9.

| Ingressi | Posizione | η | Foglie | Iterazioni | MAE validazione | MAE addestramento |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${search_rows}

${figure_hyperparameter_search}

**Figura 8.** MAE di validazione al variare di α in Ridge e delle iterazioni nel boosting con le altre stazioni. La linea verticale segna le iterazioni scelte in partenza e la linea punteggiata è l'errore di addestramento con η = 0,1.

In Ridge il MAE di validazione cambia meno di **${search_ridge_plateau} µg/m³** tra α = ${search_ridge_alpha_min} e α = ${search_ridge_alpha_flat}. Peggiora solo con penalità molto forti (**${search_ridge_worst} µg/m³** a α = ${search_ridge_alpha_max}). Con questi ingressi la penalità conta poco.

Nel boosting la curva ha la forma attesa. Con η = 0,1 l'errore di addestramento scende da **${search_curve_train_first}** a **${search_curve_train_last} µg/m³** passando da ${search_iterations_min} a ${search_curve_last_iterations} iterazioni. Quello di validazione tocca il minimo (**${search_curve_validation_minimum} µg/m³**) a **${search_curve_minimum} iterazioni** e poi risale fino a **${search_curve_validation_last} µg/m³**. Dopo quel punto il modello si adatta ai dati visti più che a quelli futuri. Le ${boosting_rounds} iterazioni scelte in partenza coincidono con questo minimo.

La combinazione migliore riduce il MAE di validazione di **${search_gain_network} µg/m³** (${search_gain_share}) con le altre stazioni e di **${search_gain_local} µg/m³** con gli ingressi locali, rispetto alla scelta iniziale. Il vantaggio è molto più piccolo di quello delle altre stazioni (Δ MAE **${search_best_change} µg/m³** tra le due migliori combinazioni). Inoltre è stimato sugli stessi blocchi su cui si sceglie, quindi è ottimistico. **Manteniamo le impostazioni iniziali**: la ricerca mostra che la scelta non è critica e che non cambia le conclusioni. Non abbiamo ripetuto il test con la combinazione migliore.

## 10.4 I livelli di avviso in validazione

L’**AUC**, area sotto la curva ROC, misura quanto bene il punteggio distingue gli eventi dagli altri casi. Vale 1 per un ordinamento perfetto e circa 0,5 per un ordinamento casuale. La **precisione media** (AP) riassume la precisione ai diversi livelli di recall. Entrambe valutano l’ordinamento senza fissare un singolo livello di avviso.

${evidence_logistic}

Sui 68.816 target osservati di validazione, la rete porta l’AUC della logistica da 0,943 a 0,946 e la precisione media da 0,579 a 0,603. Il confronto dei livelli di avviso comprende invece i 67.813 casi comuni anche alla persistenza, con 3.218 eventi.

${evidence_alert_levels}

Usando il P90 di ciascun addestramento anche come livello di avviso, le regressioni individuano circa il 44–51% degli eventi. Massimizzando la F1, si selezionano livelli fra 150 e 165 µg/m³, che portano il recall al 57–65% riducendo la precisione. La persistenza utilizza 185 µg/m³ e la logistica una probabilità di 0,30. Questi livelli sono applicati alle previsioni del test.

# 11. Test finale e diagnosi

## 11.1 Risultati e confronto con la persistenza

Il test copre i target dal **${holdout_first_target}** al **${holdout_last_target}**.

La prima emissione è del **${holdout_first_forecast}**, mentre l'ultimo target usato per addestrare è del **${holdout_last_training_target}**. Addestriamo una volta ogni configurazione su **${holdout_training_rows} esempi** e teniamo fuori **${holdout_embargoed_targets} target osservati** a ridosso del confine. Durante il test i modelli restano fissi.

${evidence_test_counts}

Su **${holdout_candidates} candidati**, **${holdout_observed}** hanno target osservato. Mancano ${holdout_missing_values} misure future e ${holdout_missing_rows} righe. Il guadagno della rete si legge su tutti i target osservati (**${holdout_ridge_mae_change} µg/m³ per Ridge**, **${holdout_forest_mae_change} µg/m³ per la Random Forest**, **${holdout_boosting_mae_change} µg/m³ per il boosting** e **${holdout_knn_mae_change} µg/m³ per il k-NN**); la persistenza si confronta sui **${holdout_common} casi comuni (${holdout_common_share})**.

| Metodo | MAE, tutti | RMSE, tutti | MAE, comuni | RMSE, comuni |
| :--- | ---: | ---: | ---: | ---: |
${holdout_comparison}

Gli scarti sono calcolati prima dell'arrotondamento. Nel boosting il Δ RMSE è **${holdout_boosting_rmse_change} µg/m³**. Nel test scendono quindi sia il MAE sia la metrica che pesa maggiormente gli errori grandi.

${figure_test_mae}

**Figura 9.** MAE sul test nei casi comuni alla persistenza, con e senza le altre stazioni. L'asse non parte da zero, per rendere visibili le differenze.

## 11.2 Quanto è stabile il guadagno

Per quantificare l'incertezza ricampioniamo blocchi di giorni consecutivi, tenendo insieme gli errori appaiati e i modelli fissi (10.000 repliche, intervalli percentili al 95%).

${interval_rows}

Tutti gli intervalli stanno sotto zero, con le tre durate di blocco: nel periodo di test il guadagno medio non dipende da pochi giorni. Gli intervalli non includono l'incertezza dovuta alla stima dei modelli né quella verso altri anni.

## 11.3 Perché l'errore è più alto che in validazione

Tutti i metodi sbagliano di più nel test, compresa la persistenza, che non stima alcun parametro. Il confronto tra le concentrazioni osservate nei due periodi mostra che il test è un periodo più difficile.

| Periodo del target | Casi | Mediana | P90 | Casi ≥ ${intensity_p90} µg/m³ | MAE persistenza |
| :--- | ---: | ---: | ---: | ---: | ---: |
${period_shift_rows}

La validazione copre da gennaio ad agosto 2016 e il test da settembre 2016 a febbraio 2017: l'autunno e dicembre non compaiono in validazione. Nel test sono molto più frequenti le concentrazioni elevate, sulle quali gli errori assoluti sono maggiori. I punteggi di validazione non vanno quindi letti come stima dell'errore in autunno e inverno. Questa lettura descrive i periodi a posteriori e non separa l'effetto della stagione da quello del particolare anno.

## 11.4 Dove cambiano gli errori

Per capire che cosa nasconde la media affianchiamo il grafico osservato-previsto ai risultati per fascia di concentrazione, per stazione e per mese.

${figure_holdout_boosting_predictions}

**Figura 10.** PM₂.₅ osservato e previsto dal boosting sui **${holdout_observed} target osservati** nel test. La bisettrice indica uguaglianza tra previsione e osservazione. Il colore indica il numero di casi per cella in scala logaritmica.

Per separare gli episodi a concentrazione elevata usiamo soglie di **${intensity_p90} e ${intensity_p99} µg/m³**, corrispondenti a P90 e P99 degli esempi di addestramento.

| Fascia osservata | Casi | Modello | MAE locale | MAE altre | Δ MAE | RMSE locale | RMSE altre |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${holdout_band_rows}

${holdout_tail_note} Il residuo medio (previsto meno osservato) è **${peak_bias_ridge} µg/m³** per Ridge, **${peak_bias_forest} µg/m³** per la foresta, **${peak_bias_boosting} µg/m³** per il boosting e **${peak_bias_knn} µg/m³** per il k-NN. Nella fascia estrema prevalgono le sottostime; boosting e Ridge hanno MAE quasi uguali, più bassi di quelli di foresta e k-NN. La rarità di questi casi nell’addestramento e l’assenza di informazioni sull’evoluzione futura del meteo sono possibili fattori da verificare.

Per stazione, aggiungere le altre riduce il MAE in **${ridge_improved_stations} siti su ${station_count}** con Ridge, **${forest_improved_stations} su ${station_count}** con la foresta, **${boosting_improved_stations} su ${station_count}** con il boosting e **${knn_improved_stations} su ${station_count}** con il k-NN. Il guadagno più piccolo di Ridge si ha a **${ridge_worst_station}** (Δ MAE **${ridge_worst_station_delta} µg/m³**).

Per leggere gli errori con il segno, la Figura 11 mostra i residui (previsto meno osservato) rispetto alla previsione e ai quantili di una normale, per le configurazioni con le altre stazioni.

${figure_residual_diagnostics}

**Figura 11.** Residui del test. Nei primi quattro pannelli, residuo contro previsione, con il numero di casi per cella in scala logaritmica. Nel quinto, quantili dei residui contro quantili di una normale con la stessa media e deviazione standard.

| Modello | Residuo medio | Mediana | DS | Asimmetria | Curtosi in eccesso | R² |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${residual_rows}

La media dei residui è vicina a zero, ma la mediana è positiva e l'asimmetria è negativa: gli errori più grandi sono sottostime dei picchi. La dispersione cresce con la previsione. Con il boosting la deviazione standard è **${residual_sd_low} µg/m³** nel quinto più basso delle previsioni e **${residual_sd_high} µg/m³** nel più alto, circa ${residual_sd_ratio} volte. Le code sono molto più pesanti di quelle di una normale, che ha curtosi in eccesso pari a 0, e il grafico dei quantili se ne allontana agli estremi. Per questo non ricorriamo a test o intervalli che assumono la normalità: l'incertezza della sezione 11.2 viene dal ricampionamento. Il MAE non assume la normalità e resta la metrica principale. L'R² dice quanto l'errore quadratico scende rispetto alla media dei target.

## 11.5 Il guadagno nel tempo

Calcoliamo il **Δ MAE** sugli stessi casi per le due configurazioni, sia nei blocchi di validazione sia nei mesi del test. Il confronto per periodo mostra quanto varia il guadagno quando cambiano le ore osservate.

${figure_period_variability}

**Figura 12.** Δ MAE nei blocchi di validazione e nei mesi del test, sulla stessa scala. La fascia azzurra indica una riduzione del MAE con le altre stazioni.

Il Δ MAE del boosting varia da **${boosting_best_month_delta} µg/m³** (${boosting_best_month}) a **${boosting_worst_month_delta} µg/m³** (${boosting_worst_month}). Il risultato complessivo pesa ciascun caso allo stesso modo e sintetizza mesi di diversa numerosità.

## 11.6 Previsioni negative

Il PM₂.₅ è non negativo. Contiamo le previsioni negative del test e proviamo <code>max(0, previsione)</code> sui soli **${ridge_validation_rows} casi di validazione**.

| Metodo | Negative nel test | Cambiate in validazione | Δ MAE | Δ RMSE |
| :--- | ---: | ---: | ---: | ---: |
${bounds_compact_rows}

Gli scarti sono dopo meno prima sullo sviluppo, in µg/m³. Il test usa le previsioni originali.

## 11.7 La segnalazione dei superamenti

Si applicano alle previsioni salvate del test i livelli della sezione 10.4, sugli stessi ${holdout_common} casi per tutti i metodi. La soglia dell’evento è il P90 dell’addestramento finale, pari a 179 µg/m³. Si distinguono i superamenti «già alti», con misura all’emissione alla soglia o superiore, da quelli «nuovi», con misura iniziale sotto soglia.

${evidence_alerts}

Su 8.322 eventi osservati, la persistenza ne segnala il 67,1% con precisione del 71,3%. I modelli raggiungono un recall fra il 69,4% e l’80,4%, con precisione dal 65,5% al 73,3%. Il boosting di rete (79,8% di recall e 69,7% di precisione) ottiene valori vicini alla logistica di rete (79,4% e 69,1%). Fra i 2.518 superamenti con misura iniziale sotto soglia, il boosting di rete individua il 47,4%, mentre la persistenza non ne individua alcuno con il livello selezionato. Il confronto riguarda la situazione iniziale e quella a sei ore.

Si ripete il confronto per soglie dell’evento da 50 a 350 µg/m³, scegliendo in validazione i livelli della persistenza e dei regressori per ciascuna soglia. Per l’evento al P90 si confrontano anche le curve precisione-recall, inclusa la logistica, e si stima l’incertezza con 10.000 repliche di bootstrap appaiato a blocchi di sette giorni.

${evidence_alert_sweep}

${figure_alert_curves}

**Figura 13.** In alto, recall e precisione al variare della soglia dell'evento. In basso, evento al P90 e tutti i livelli di avviso; i rombi indicano quelli scelti in validazione.

Al P90 il recall dei modelli di rete supera quello della persistenza di 5,8–13,3 punti percentuali, con intervalli al 95% che escludono lo zero. Le differenze di precisione hanno invece intervalli che comprendono lo zero. Gli intervalli del confronto fra boosting e logistica comprendono lo zero per entrambe le metriche. Il confronto è retrospettivo e il progetto non riceve misure in tempo reale né invia allarmi. La regola F1 è stata introdotta dopo una prima esplorazione del test, pur calcolando i livelli solo in validazione.

## 11.8 Le ore in cui manca il valore da prevedere

Gli errori riguardano le sole ore con target osservato. Se le misure mancassero soprattutto nei momenti più inquinati, gli errori veri sarebbero diversi. Guardiamo quindi che cosa misuravano le altre stazioni alla stessa ora, confrontando le ore senza target con quelle in cui c'è. È una verifica descrittiva: non cambia modelli né scelte.

${evidence_missing_targets}

Nel blocco, `missing` sono le ore senza target e `observed` quelle con target; `Context` conta le ore in cui almeno un'altra stazione era misurata. La soglia di ${missing_target_p90_limit} µg/m³ è il valore sotto cui cade il 90 per cento delle misure di addestramento.

Nelle ore con target mancante la mediana delle altre stazioni è ${missing_target_median} µg/m³, contro ${observed_target_median} nelle ore con target. La quota di ore da ${missing_target_p90_limit} µg/m³ in su è ${missing_target_share_p90}, contro ${observed_target_share_p90}. Non emergono quindi indizi che le misure manchino soprattutto nei momenti più inquinati.

Il controllo ha due limiti. Per ${missing_target_without_context} dei ${missing_target_cases} casi mancano anche tutte le altre stazioni, e su questi non possiamo dire nulla. Per gli altri descriviamo le condizioni generali di quell'ora, non il valore della stazione.

# 12. Discussione e conclusioni

Nel test, aggiungendo le misure delle altre stazioni, la variazione relativa di MAE è **${holdout_ridge_relative_change} con Ridge**, **${holdout_forest_relative_change} con la Random Forest**, **${holdout_boosting_relative_change} con il boosting** e **${holdout_knn_relative_change} con il k-NN**. Sui casi comuni il boosting con le altre stazioni ottiene **${holdout_boosting_network_common_mae} µg/m³**, rispetto a **${holdout_persistence_mae} µg/m³** della persistenza.

In risposta alla domanda iniziale, sulla rete e nel periodo osservati le misure delle altre stazioni riducono l'errore medio con tutti e quattro i modelli. La riduzione è piccola rispetto all'errore che resta, e la scelta del modello e il periodo pesano di più. Gli intervalli della sezione 11.2 sostengono il segno del guadagno, non la sua utilità operativa.

La simulazione dei superamenti mostra che con i livelli scelti in validazione si possono individuare più eventi rispetto alla persistenza, con prestazioni vicine fra boosting e logistica di rete. Rimane tuttavia il compromesso fra superamenti mancati e falsi allarmi. Anche i metodi con il recall più alto mancano circa un evento su cinque.

## 12.1 Che cosa si può concludere

- **Associazione.** Le stazioni hanno concentrazioni fortemente correlate. È una proprietà osservata dei dati.
- **Capacità predittiva.** Conoscere le altre stazioni all'ora di emissione riduce l'errore di previsione in validazione e nel test. È ciò che questo studio misura.
- **Causalità.** I risultati non dimostrano che le concentrazioni di una stazione causino quelle di un'altra, né che si tratti di trasporto di inquinanti: meteo e fonti comuni possono produrre lo stesso segnale. Non permettono neanche di dire che cosa accadrebbe intervenendo sulle emissioni.

## 12.2 Limiti e possibili distorsioni

- **Un solo periodo di test**, di un autunno e un inverno. Il guadagno può cambiare in altri anni o stagioni.
- **Validazione incompleta sulle stagioni**: non contiene mesi autunnali né dicembre.
- **Valori mancanti**: nel test manca la misura futura nel **${holdout_missing_value_share}** dei candidati. Non conosciamo le cause delle assenze e non possiamo assumere che siano casuali. Se le assenze si concentrano in condizioni particolari, per esempio durante gli episodi intensi, gli errori calcolati possono essere distorti.
- **Anomalie e ritardi**: alcune misure molto alte non hanno sostegno nelle misure vicine e non sono state verificate con una fonte indipendente. I ritardi sono stati fissati prima dell'analisi: l'autocorrelazione non mostra un picco a 24 ore e non abbiamo confrontato altre combinazioni.
- **Stesse stazioni** in addestramento e test: non valutiamo una stazione nuova.
- **Sintesi della rete**: le due componenti non conservano l'identità delle singole centraline. Quando le altre stazioni non hanno misure, si calcolano su valori mediani di addestramento e il modello non distingue questo caso.
- **Disponibilità delle misure** all'ora di emissione assunta, senza ritardi di trasmissione.
- **Modelli**: ricerca degli iperparametri limitata a α, a tre parametri del boosting e al numero di vicini, nessuna per la Random Forest e la logistica, addestramento sull'errore quadratico, nessuna previsione meteorologica tra gli ingressi, modelli non aggiornati durante i sei mesi di test.
- **Ambito**: dati di Pechino dal 2013 al 2017, non trasferibili ad altre città o anni senza una nuova verifica.

Un sistema di allerta operativo richiederebbe una soglia d’intervento concordata, la valutazione del costo dei superamenti mancati e dei falsi allarmi, la verifica dei tempi reali di disponibilità delle misure, un processo che acquisisca i dati e distribuisca gli avvisi, e una verifica indipendente su dati futuri. Per mitigare le sottostime dei picchi si potrebbero inoltre confrontare l’addestramento con perdita quadratica, assoluta e quantile.

## 12.3 Riproducibilità

I risultati di questa relazione sono prodotti dal codice consegnato. Il file di configurazione fissa date, ritardi, iperparametri e semi casuali, il file di blocco delle dipendenze fissa le versioni e il README elenca i comandi nell'ordine di esecuzione, a partire dal download dei dati con verifica dell'impronta SHA-256.
