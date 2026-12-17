# 1. La domanda

Come cambia l'errore nel prevedere il PM₂.₅ a **${horizon_hours} ore** aggiungendo le misure delle altre stazioni? Questo anticipo dà tempo per verificare un segnale e preparare una comunicazione in caso di picco. La previsione riguarda una concentrazione in µg/m³ sulla stessa stazione. Il protocollo assume che le misure dell'ora di emissione siano già disponibili.

Si tratta di una **regressione supervisionata su serie temporali**: il modello riceve le misure note all'ora di emissione e restituisce una concentrazione continua. Le variabili usate sono il PM₂.₅ della stazione, la meteorologia locale (temperatura in °C, pressione in hPa, punto di rugiada in °C, precipitazioni in mm, velocità del vento in m/s e direzione del vento), l'ora, il mese e un riepilogo del PM₂.₅ delle altre stazioni. Il dataset contiene anche PM10, SO₂, NO₂, CO e O₃. Restano fuori per delimitare il confronto, che riguarda il contributo delle altre stazioni a partire da un insieme locale ristretto. Non abbiamo verificato se quegli inquinanti ridurrebbero l'errore.

# 2. Dati e controllo di qualità

Nel dataset [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G) ogni riga identifica una stazione e un'ora. Per associare in modo univoco la misura futura ci serve una riga per ciascuna coppia, quindi controlliamo prima il calendario e poi le misure.

${evidence_overview}

${evidence_station_hours}

Tutte le coppie attese sono presenti nelle **${station_count} stazioni**, senza duplicati. Una riga può però avere la misura mancante, che contiamo colonna per colonna.

${evidence_missing_columns}

# 3. Divisione tra sviluppo e test

Dividiamo i dati in ordine di tempo prima di analizzarli. Se il test entrasse nelle scelte, l'errore finale sembrerebbe migliore del vero: è il **data leakage**, informazione del futuro che entra nella costruzione del modello.

${evidence_split}

Il test resta chiuso fino alla sezione che lo riguarda. Nello sviluppo guardiamo dove manca il PM₂.₅.

${evidence_dev_missing}

${figure_station_missingness}

**Figura 1.** Quota di misure di PM₂.₅ mancanti per stazione e mese di sviluppo. Ogni quota usa le righe della propria combinazione di stazione e mese.

${evidence_runs}

${missing_run_findings} Le assenze consecutive possono rendere indisponibili più ritardi locali nello stesso esempio.

**Cause delle assenze.** Il dataset non indica perché una misura manca, quindi non ne conosciamo le cause. Non possiamo assumere che le assenze siano completamente casuali: la quota cambia molto tra stazioni e mesi (Figura 1) e una parte forma sequenze di ore consecutive. Resta ignoto se l'assenza dipenda dal valore stesso, per esempio da un fermo dello strumento quando la concentrazione è molto alta.

Non inventiamo il PM₂.₅ mancante quando è il valore da prevedere: l'esempio è escluso dall'addestramento e dal calcolo dell'errore. Gli ingressi mancanti li trattiamo nella preparazione dei dati per i modelli.

# 4. Il target a sei ore

Per una previsione emessa all'ora <i>t</i> cerchiamo il PM₂.₅ della stessa stazione esattamente **${horizon_hours} ore dopo**.

${evidence_targets}

Distinguiamo **${target_candidates} candidati nello sviluppo** e **${targets_available} target osservati**. Solo questi ultimi hanno una misura con cui confrontare una previsione.

L'ora del target determina il periodo della previsione: nessun esempio di sviluppo usa una risposta che cade nel test.

# 5. Esplorazione nello sviluppo

${evidence_exploration}

${evidence_extremes}

Le **${exploration_observed} misure di sviluppo** hanno mediana **${exploration_median} µg/m³** e P90 **${exploration_p90} µg/m³**. La coda arriva a **${pm25_max} µg/m³** e contiamo **${pm25_upper_iqr_cases} misure** sopra la soglia interquartile (Q3 + 1,5 × IQR). Una misura sopra la soglia è anomala ma non per questo errata, quindi controlliamo se i valori alti sono validi. Non troviamo valori fisicamente impossibili (concentrazioni nulle o negative, precipitazioni o vento negativi, punto di rugiada sopra la temperatura: ${impossible_total} casi). Inoltre ${extreme_above_supported} delle ${extreme_above} misure sopra la soglia (${extreme_above_supported_share}) hanno, nell'ora precedente della stessa stazione o nella mediana delle altre stazioni, un valore almeno pari alla soglia: non sono letture isolate. Tra le ${extreme_limit_cases} misure di almeno ${extreme_limit} µg/m³ il sostegno c'è in ${extreme_limit_supported} casi e le ${extreme_limit_unsupported} rimanenti non le abbiamo potute verificare. Il massimo, ${extreme_max_value} µg/m³ (${extreme_max_station}, ${extreme_max_time}), ha ${extreme_max_previous} µg/m³ nell'ora precedente. Conserviamo questi picchi, anomali ma validi, perché vogliamo valutare anche gli episodi intensi. Il target è quindi sbilanciato: le concentrazioni elevate sono rare e le valutiamo anche separatamente. Il controllo non esclude errori che colpiscano più stazioni e non sostituisce una fonte indipendente.

${figure_development_overview}

**Figura 2.** Distribuzione del PM₂.₅ e correlazioni di Pearson tra stazioni nello sviluppo. Ogni correlazione usa soltanto le ore con una misura in entrambe le stazioni.

${station_associations}

${monthly_figure}

**Figura 3.** Mediana e P90 mensili nello sviluppo. La variabilità nel tempo motiva una valutazione su blocchi cronologici.

| Variabile | Osservate | Mancanti | Media | DS | Q1 | Mediana | Q3 | P99 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
${numeric_compact_rows}

Precipitazioni e velocità del vento sono asimmetriche, mentre la temperatura e il punto di rugiada coprono un intervallo ampio per effetto delle stagioni. Le scale diverse motivano la standardizzazione in Ridge. La direzione del vento è una categoria senza un ordine numerico. La colonna *Distinti* è la cardinalità: i valori diversi tra quelli osservati, mancanti esclusi. Il PM₂.₅ ne ha ${distinct_pm25} su ${exploration_observed} misure, quindi molti valori si ripetono e la risoluzione di misura è limitata. Gli altri valori distinti sono ${distinct_temp} per la temperatura, ${distinct_pres} per la pressione, ${distinct_dewp} per il punto di rugiada, ${distinct_rain} per le precipitazioni e ${distinct_wspm} per la velocità del vento. La direzione del vento ha ${wind_categories} categorie e le stazioni sono ${station_count}. Nessuna variabile è costante.

**Autocorrelazione del PM₂.₅.** È la correlazione tra il PM₂.₅ all'ora <i>t</i> e quello della stessa stazione all'ora <i>t</i> − <i>k</i>. La calcoliamo per ogni stazione da 0 a 48 ore sui soli dati di sviluppo (Figura 4).

${figure_pm25_autocorrelation}

**Figura 4.** Autocorrelazione del PM₂.₅ per stazione (linee blu) e media (arancione). Le linee tratteggiate segnano i ritardi usati come ingressi.

${evidence_autocorrelation}

La media è ${acf_lag1} a 1 ora, ${acf_lag6} a 6 ore, ${acf_lag24} a 24 ore e ${acf_lag48} a 48 ore, e le stazioni differiscono poco. La curva sostiene i ritardi 1 e 6: l'ora precedente è quasi identica a quella attuale e il livello attuale spiega circa il ${acf_lag6_variance_share} della variabilità a sei ore (il quadrato del coefficiente), quindi resta spazio per gli altri ingressi. A 24 ore la curva continua a scendere (da ${acf_lag23} a 23 ore a ${acf_lag25} a 25 ore) senza risalire: non si vede un ciclo giornaliero marcato, e il ritardo 24 resta un'ipotesi non verificata. I ritardi erano stati fissati prima di questo calcolo.

# 6. Persistenza e metriche

La baseline è la **persistenza**, cioè la misura locale all'emissione usata come previsione: non ha parametri e dice se un modello aggiunge qualcosa all'ultima osservazione. Non usiamo un riferimento stagionale, cioè il valore di 24 ore prima del target, perché è più lontano dal target della misura all'emissione: è una scelta motivata e non un confronto eseguito.

La metrica principale è il **MAE**, la media degli errori assoluti: è in µg/m³, si legge direttamente come errore orario medio ed è meno dominata dai pochi valori estremi. Affianchiamo l'**RMSE**, radice della media degli errori al quadrato, che dà maggior peso agli scarti grandi. Nei confronti appaiati, **Δ MAE = MAE con le altre stazioni − MAE locale**. Un valore sotto zero indica una riduzione dell'errore.

# 7. Ingressi e tabella di analisi

I modelli leggono una tabella con una riga per stazione e ora di emissione. Il comando che la costruisce conta le righe e gli ingressi delle due configurazioni.

${evidence_features}

Per isolare il contributo delle altre stazioni costruiamo due insiemi di ingressi sulle stesse **${feature_rows} righe di sviluppo**. La rete aggiunge tre variabili agli stessi ingressi locali.

| Configurazione | Ingressi disponibili all'emissione |
| :--- | :--- |
| Locale (${local_feature_count}) | Ritardi di PM₂.₅ di ${feature_lags} ore, calendario ciclico e meteorologia locale |
| Con altre stazioni (${network_feature_count}) | Ingressi locali, mediana, intervallo interquartile e conteggio delle misure contemporanee delle altre stazioni |

I ritardi descrivono il livello attuale (0 ore), la variazione recente (1 ora), l'andamento sulla stessa durata dell'orizzonte (6 ore) e il valore alla stessa ora del giorno precedente (24 ore). Ora e mese sono codificati con seno e coseno, così le 23 restano vicine alle 0 e dicembre a gennaio.

**Tabella di analisi.** I modelli non leggono le righe dei CSV ma una **Analytics Base Table (ABT)**: una riga per esempio, cioè per stazione e ora di emissione <i>t</i>, con le colonne di identificazione (stazione, ora di emissione e ora del target), il **target** (il PM₂.₅ della stessa stazione a <i>t</i> + ${horizon_hours}) e le **feature**: ${local_feature_count} per la configurazione locale (4 di calendario, 4 ritardi del PM₂.₅ e 6 meteorologiche) e ${network_feature_count} con le altre stazioni (più 3 di rete). Nello sviluppo la ABT ha ${feature_rows} righe, ${targets_available} con il target disponibile. È un file derivato e i CSV originali restano invariati.

**Correlazione tra gli ingressi.** Calcoliamo il coefficiente di Pearson tra le ${correlation_feature_count} feature numeriche della configurazione con le altre stazioni, su ${correlation_rows} esempi di sviluppo con il target disponibile. Sono ${correlation_strong_count} su ${correlation_pair_count} le coppie con |r| almeno 0,7 (la matrice completa è nella relazione estesa): i ritardi del PM₂.₅ tra loro (r = ${correlation_lag0_lag1} tra ritardo 0 e 1), i ritardi con la mediana delle altre stazioni (r = ${correlation_lag0_median} con il ritardo 0) e le variabili stagionali (temperatura, punto di rugiada, pressione e coseno del mese).

Questa ridondanza si chiama multicollinearità: in un modello lineare rende instabili i coefficienti, anche quando le previsioni restano stabili. Ridge penalizza i coefficienti grandi ed è uno dei motivi per cui partiamo da un modello lineare regolarizzato. La ricerca della sezione 10.3 mostra però che l'errore cambia pochissimo con α, quindi la ridondanza non sembra danneggiare le previsioni; i coefficienti non li abbiamo esaminati. Nel boosting la ridondanza divide il merito tra ingressi simili. L'alta correlazione tra la mediana delle altre stazioni e il ritardo 0 è coerente con un guadagno contenuto della rete, ma non l'abbiamo testata separatamente. Pearson misura solo relazioni lineari e non indica causalità.

# 8. Validazione cronologica

Usiamo blocchi cronologici con addestramento espansivo e ammettiamo in ciascun train solo i target osservati **prima della prima emissione del blocco**. Così nessun dato successivo all'emissione entra nella stima di mediane, scale, categorie o parametri. Le configurazioni e gli iperparametri si decidono su questi blocchi.

La prima emissione della validazione è il **${first_preprocess_issue}** e l'ultimo target usato per stimare i parametri del primo blocco è del **${first_preprocess_last_label}**. I quattro blocchi iniziano a gennaio, marzo, maggio e luglio 2016.

${figure_protocol_timeline}

**Figura 5.** Il protocollo nel tempo. In azzurro il periodo di addestramento, in rosso mattone i quattro blocchi di validazione, in verde il test. La linea tratteggiata è l'inizio del test.

# 9. I modelli

Confrontiamo tre modelli con ipotesi diverse: **Ridge**, lineare e leggibile, adatto a ingressi correlati; la **Random Forest**, media di molti alberi indipendenti; il **gradient boosting**, alberi costruiti in sequenza per correggere gli errori. I modelli ad alberi possono rappresentare soglie e interazioni, per esempio tra vento e concentrazione. Se le altre stazioni aiutano con tutti e tre, il risultato non dipende da una sola famiglia.

**Ridge** usa una regressione lineare con penalità quadratica sui coefficienti. Fissiamo α = ${ridge_alpha}. Per ogni blocco stimiamo mediana, scala e codifica del vento sulle righe di addestramento. Imputiamo i valori numerici mancanti con la mediana e standardizziamo le variabili. La direzione del vento ha una colonna binaria per categoria.

Σ<sub>i</sub> (y<sub>i</sub> − ŷ<sub>i</sub>)² + α Σ<sub>j</sub> w<sub>j</sub>²

La **Random Forest** fa la media di ${forest_trees} alberi, ciascuno addestrato su un campione di righe estratto con ripetizione e con un terzo delle variabili a ogni divisione, per avere alberi diversi; ogni foglia contiene almeno ${forest_leaf_rows} righe e il seme è fisso. Il vento ha una colonna binaria per categoria e i valori numerici mancanti restano tali.

Il **gradient boosting a istogrammi** aggiunge alberi che correggono i residui del modello corrente. Fissiamo ${boosting_rounds} iterazioni, un tasso di apprendimento pari a ${boosting_learning_rate} e ${boosting_leaves} foglie al massimo per albero. Gli alberi gestiscono i mancanti e trattano il vento come categoria. Il numero di iterazioni è fisso per evitare una partizione interna casuale. L'addestramento minimizza l'errore quadratico, mentre il confronto principale usa il MAE.

**Scelta degli iperparametri.** Per Ridge e boosting partiamo dai valori predefiniti di scikit-learn; per la foresta limitiamo variabili per divisione e righe per foglia. Le impostazioni sono uguali per le due configurazioni e per tutti i blocchi, perché la domanda riguarda gli ingressi a parità di modello. La sezione 10.3 confronta quelle di Ridge e boosting con una ricerca a griglia sui blocchi di validazione.

**Perché non altri modelli.** La regressione senza penalità darebbe con questi dati risultati vicini a Ridge; Lasso ed Elastic Net servono a scartare ingressi, che qui sono pochi e scelti; un albero singolo è instabile e il bagging è superato dalla sua variante, la foresta; k vicini e SVR con kernel sono costosi con centinaia di migliaia di righe; le reti neurali richiedono molta messa a punto e cambierebbero il disegno; i modelli di classificazione prevedono classi. Non li abbiamo addestrati: la scelta è motivata, non è un risultato.

# 10. Validazione: risultati e prove

## 10.1 Il confronto sui quattro blocchi

Nei confronti appaiati **Δ MAE = MAE con le altre stazioni − MAE locale**, sui medesimi **${ridge_validation_rows} casi** per i tre modelli. Un valore sotto zero indica una riduzione dell'errore.

| Modello | MAE locale | MAE altre | Δ MAE | RMSE locale | RMSE altre |
| :--- | ---: | ---: | ---: | ---: | ---: |
${validation_comparison}

Nel boosting la variazione di RMSE è **${boosting_rmse_change} µg/m³**. Per la Random Forest il Δ MAE è **${forest_mae_change} µg/m³**. Nei **${ridge_common_rows} casi comuni**, la persistenza ha MAE **${persistence_mae}**, il boosting locale **${boosting_local_common_mae}** e quello con le altre stazioni **${boosting_network_common_mae} µg/m³**.

Per confrontare adattamento e previsione fuori campione, ogni modello stimato produce anche previsioni sul train del proprio blocco. Ponderiamo il MAE per il numero di casi, contando ogni uso delle righe nelle finestre di train sovrapposte. Per Ridge e boosting il MAE di validazione aggregato è più basso di quello di addestramento, anche se per il boosting sale nei primi due blocchi; per la foresta è più alto. Il divario risente anche dei periodi osservati.

| Configurazione | MAE addestramento | MAE validazione | Validazione − train |
| :--- | ---: | ---: | ---: |
${training_validation_rows}

Un errore di addestramento molto più basso di quello di validazione indica sovradattamento. Succede alla foresta, che con alberi profondi si adatta molto ai dati visti; il suo errore di validazione resta comunque fra quello di Ridge e quello del boosting. Nel boosting non accade in aggregato, ma nei primi due blocchi peggiora fuori campione: non possiamo escludere un sovradattamento moderato, che la sezione 10.3 verifica. I modelli restano lontani dalle concentrazioni estreme, come mostra la sezione 11.4.

## 10.2 Contributo degli ingressi

Quanto del guadagno si ottiene già con la mediana? Aggiungiamo prima la mediana e poi IQR e conteggio, sugli stessi casi. Il primo passaggio riduce il MAE di **${ridge_median_gain} µg/m³ in Ridge**, **${forest_median_gain} µg/m³ nella foresta** e **${boosting_median_gain} µg/m³ nel boosting**.

| Modello | Locale | + mediana | + tutti e tre | Δ primo passo | Δ secondo passo |
| :--- | ---: | ---: | ---: | ---: | ---: |
${ablation_rows}

## 10.3 Ricerca degli iperparametri

Gli iperparametri non si apprendono dai dati di addestramento: si scelgono su dati diversi. Usiamo i blocchi cronologici di validazione e mai il test. Confrontiamo **${search_candidates} combinazioni di boosting** (tasso di apprendimento ${search_rates}, foglie ${search_leaves}, da ${search_iterations_min} a ${search_iterations_max} iterazioni) e **${search_ridge_count} valori di α** per Ridge, da ${search_ridge_alpha_min} a ${search_ridge_alpha_max}. Il criterio è il MAE di validazione aggregato. Il codice controlla che la griglia riproduca i risultati già salvati per le impostazioni iniziali. La Random Forest non entra nella ricerca.

| Ingressi | Posizione | η | Foglie | Iterazioni | MAE validazione | MAE addestramento |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${search_rows}

${figure_hyperparameter_search}

**Figura 6.** MAE di validazione al variare di α in Ridge e delle iterazioni nel boosting con le altre stazioni. La linea verticale segna le iterazioni scelte in partenza e la linea punteggiata è l'errore di addestramento con η = 0,1.

In Ridge il MAE di validazione cambia meno di **${search_ridge_plateau} µg/m³** tra α = ${search_ridge_alpha_min} e α = ${search_ridge_alpha_flat}. Peggiora solo con penalità molto forti (**${search_ridge_worst} µg/m³** a α = ${search_ridge_alpha_max}). Con questi ingressi la penalità conta poco.

Nel boosting la curva ha la forma attesa. Con η = 0,1 l'errore di addestramento scende da **${search_curve_train_first}** a **${search_curve_train_last} µg/m³** passando da ${search_iterations_min} a ${search_curve_last_iterations} iterazioni. Quello di validazione tocca il minimo (**${search_curve_validation_minimum} µg/m³**) a **${search_curve_minimum} iterazioni** e poi risale fino a **${search_curve_validation_last} µg/m³**. Dopo quel punto il modello si adatta ai dati visti più che a quelli futuri. Le ${boosting_rounds} iterazioni scelte in partenza coincidono con questo minimo.

La combinazione migliore riduce il MAE di validazione di **${search_gain_network} µg/m³** (${search_gain_share}) con le altre stazioni e di **${search_gain_local} µg/m³** con gli ingressi locali, rispetto alla scelta iniziale. Il vantaggio è molto più piccolo di quello delle altre stazioni (Δ MAE **${search_best_change} µg/m³** tra le due migliori combinazioni). Inoltre è stimato sugli stessi blocchi su cui si sceglie, quindi è ottimistico. **Manteniamo le impostazioni iniziali**: la ricerca mostra che la scelta non è critica e che non cambia le conclusioni. Non abbiamo ripetuto il test con la combinazione migliore.

# 11. Test finale e diagnosi

## 11.1 Risultati e confronto con la persistenza

Il test copre i target dal **${holdout_first_target}** al **${holdout_last_target}**.

La prima emissione è del **${holdout_first_forecast}**, mentre l'ultimo target usato per addestrare è del **${holdout_last_training_target}**. Addestriamo una volta ogni configurazione su **${holdout_training_rows} esempi** e teniamo fuori **${holdout_embargoed_targets} target osservati** a ridosso del confine. Durante il test i modelli restano fissi.

${evidence_test_counts}

Su **${holdout_candidates} candidati**, **${holdout_observed}** hanno target osservato. Mancano ${holdout_missing_values} misure future e ${holdout_missing_rows} righe. Il guadagno della rete si legge su tutti i target osservati (**${holdout_ridge_mae_change} µg/m³ per Ridge**, **${holdout_forest_mae_change} µg/m³ per la Random Forest** e **${holdout_boosting_mae_change} µg/m³ per il boosting**); la persistenza si confronta sui **${holdout_common} casi comuni (${holdout_common_share})**.

| Metodo | MAE, tutti | RMSE, tutti | MAE, comuni | RMSE, comuni |
| :--- | ---: | ---: | ---: | ---: |
${holdout_comparison}

Gli scarti sono calcolati prima dell'arrotondamento. Nel boosting il Δ RMSE è **${holdout_boosting_rmse_change} µg/m³**. Nel test scendono quindi sia il MAE sia la metrica che pesa maggiormente gli errori grandi.

${figure_test_mae}

**Figura 7.** MAE sul test nei casi comuni alla persistenza, con e senza le altre stazioni. L'asse non parte da zero, per rendere visibili le differenze.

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

**Figura 8.** PM₂.₅ osservato e previsto dal boosting sui **${holdout_observed} target osservati** nel test. La bisettrice indica uguaglianza tra previsione e osservazione. Il colore indica il numero di casi per cella in scala logaritmica.

Per separare gli episodi a concentrazione elevata usiamo soglie di **${intensity_p90} e ${intensity_p99} µg/m³**, corrispondenti a P90 e P99 degli esempi di addestramento.

| Fascia osservata | Casi | Modello | MAE locale | MAE altre | Δ MAE | RMSE locale | RMSE altre |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${holdout_band_rows}

${holdout_tail_note} Il residuo medio (previsto meno osservato) è **${peak_bias_ridge} µg/m³** per Ridge, **${peak_bias_forest} µg/m³** per la foresta e **${peak_bias_boosting} µg/m³** per il boosting: tutti sottostimano sistematicamente i picchi. In questa fascia i modelli ad alberi hanno anche un MAE peggiore di Ridge, pur essendo migliori in media. Cause plausibili, che non abbiamo verificato, sono la rarità di questi casi nell'addestramento e l'assenza di informazioni sull'evoluzione futura del meteo. **Con questi errori i modelli non sono adatti, da soli, a un sistema di allerta.** La fascia si assegna con la misura futura: per valutare un allarme servirebbero soglie, mancate segnalazioni e falsi allarmi.

Per stazione, aggiungere le altre riduce il MAE in **${ridge_improved_stations} siti su ${station_count}** con Ridge, **${forest_improved_stations} su ${station_count}** con la foresta e **${boosting_improved_stations} su ${station_count}** con il boosting. L'eccezione più sfavorevole per Ridge è **${ridge_worst_station}** (Δ MAE **${ridge_worst_station_delta} µg/m³**).

Per leggere gli errori con il segno, la Figura 9 mostra i residui (previsto meno osservato) rispetto alla previsione e ai quantili di una normale, per le configurazioni con le altre stazioni.

${figure_residual_diagnostics}

**Figura 9.** Residui del test. Nei primi tre pannelli, residuo contro previsione, con il numero di casi per cella in scala logaritmica. Nel quarto, quantili dei residui contro quantili di una normale con la stessa media e deviazione standard.

| Modello | Residuo medio | Mediana | DS | Asimmetria | Curtosi in eccesso | R² |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${residual_rows}

La media dei residui è vicina a zero, ma la mediana è positiva e l'asimmetria è negativa: gli errori più grandi sono sottostime dei picchi. La dispersione cresce con la previsione. Con il boosting la deviazione standard è **${residual_sd_low} µg/m³** nel quinto più basso delle previsioni e **${residual_sd_high} µg/m³** nel più alto, circa ${residual_sd_ratio} volte. Le code sono molto più pesanti di quelle di una normale, che ha curtosi in eccesso pari a 0, e il grafico dei quantili se ne allontana agli estremi. Per questo non ricorriamo a test o intervalli che assumono la normalità: l'incertezza della sezione 11.2 viene dal ricampionamento. Il MAE non assume la normalità e resta la metrica principale. L'R² dice quanto l'errore quadratico scende rispetto alla media dei target.

## 11.5 Il guadagno nel tempo

Calcoliamo il **Δ MAE** sugli stessi casi per le due configurazioni, sia nei blocchi di validazione sia nei mesi del test. Il confronto per periodo mostra quanto varia il guadagno quando cambiano le ore osservate.

${figure_period_variability}

**Figura 10.** Δ MAE nei blocchi di validazione e nei mesi del test, sulla stessa scala. La fascia azzurra indica una riduzione del MAE con le altre stazioni.

Il Δ MAE del boosting varia da **${boosting_best_month_delta} µg/m³** (${boosting_best_month}) a **${boosting_worst_month_delta} µg/m³** (${boosting_worst_month}). Il risultato complessivo pesa ciascun caso allo stesso modo e sintetizza mesi di diversa numerosità.

## 11.6 Previsioni negative

Il PM₂.₅ è non negativo. Contiamo le previsioni negative del test e proviamo <code>max(0, previsione)</code> sui soli **${ridge_validation_rows} casi di validazione**.

| Metodo | Negative nel test | Cambiate in validazione | Δ MAE | Δ RMSE |
| :--- | ---: | ---: | ---: | ---: |
${bounds_compact_rows}

Gli scarti sono dopo meno prima sullo sviluppo, in µg/m³. Il test usa le previsioni originali.

## 11.7 Le ore in cui manca il valore da prevedere

Gli errori riguardano le sole ore con target osservato. Se le misure mancassero soprattutto nei momenti più inquinati, gli errori veri sarebbero diversi. Guardiamo quindi che cosa misuravano le altre stazioni alla stessa ora, confrontando le ore senza target con quelle in cui c'è. È una verifica descrittiva: non cambia modelli né scelte.

${evidence_missing_targets}

Nel blocco, `missing` sono le ore senza target e `observed` quelle con target; `Context` conta le ore in cui almeno un'altra stazione era misurata. La soglia di ${missing_target_p90_limit} µg/m³ è il valore sotto cui cade il 90 per cento delle misure di addestramento.

Nelle ore con target mancante la mediana delle altre stazioni è ${missing_target_median} µg/m³, contro ${observed_target_median} nelle ore con target. La quota di ore da ${missing_target_p90_limit} µg/m³ in su è ${missing_target_share_p90}, contro ${observed_target_share_p90}. Non emergono quindi indizi che le misure manchino soprattutto nei momenti più inquinati.

Il controllo ha due limiti. Per ${missing_target_without_context} dei ${missing_target_cases} casi mancano anche tutte le altre stazioni, e su questi non possiamo dire nulla. Per gli altri descriviamo le condizioni generali di quell'ora, non il valore della stazione.

# 12. Discussione e conclusioni

Nel test, aggiungendo le misure delle altre stazioni, la variazione relativa di MAE è **${holdout_ridge_relative_change} con Ridge**, **${holdout_forest_relative_change} con la Random Forest** e **${holdout_boosting_relative_change} con il boosting**. Sui casi comuni il boosting con le altre stazioni ottiene **${holdout_boosting_network_common_mae} µg/m³**, rispetto a **${holdout_persistence_mae} µg/m³** della persistenza.

In risposta alla domanda iniziale, sulla rete e nel periodo osservati le misure delle altre stazioni riducono l'errore medio con tutti e tre i modelli. La riduzione è piccola rispetto all'errore che resta, e la scelta del modello e il periodo pesano di più. Gli intervalli della sezione 11.2 sostengono il segno del guadagno, non la sua utilità operativa.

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
- **Disponibilità delle misure** all'ora di emissione assunta, senza ritardi di trasmissione.
- **Modelli**: ricerca degli iperparametri limitata a α e a tre parametri del boosting, nessuna per la Random Forest, addestramento sull'errore quadratico, nessuna previsione meteorologica tra gli ingressi, modelli non aggiornati durante i sei mesi di test.
- **Ambito**: dati di Pechino dal 2013 al 2017, non trasferibili ad altre città o anni senza una nuova verifica.

I passi successivi sarebbero una valutazione su più anni, un addestramento con perdita assoluta o quantile per i picchi e una soglia di allarme valutata con mancate segnalazioni e falsi allarmi.

## 12.3 Riproducibilità

I risultati di questa relazione sono prodotti dal codice consegnato. Il file di configurazione fissa date, ritardi, iperparametri e semi casuali, il file di blocco delle dipendenze fissa le versioni e il README elenca i comandi nell'ordine di esecuzione, a partire dal download dei dati con verifica dell'impronta SHA-256.
