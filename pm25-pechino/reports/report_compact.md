# 1. Problema e dati

Come cambia l'errore nel prevedere il PM₂.₅ a **${horizon_hours} ore** aggiungendo le misure delle altre stazioni? Questo anticipo dà tempo per verificare un segnale e preparare una comunicazione in caso di picco. La previsione riguarda una concentrazione in µg/m³ sulla stessa stazione. Il protocollo assume che le misure dell'ora di emissione siano già disponibili.

Si tratta di una **regressione supervisionata su serie temporali**: il modello riceve le misure note all'ora di emissione e restituisce una concentrazione continua. Le variabili usate sono il PM₂.₅ della stazione, la meteorologia locale (temperatura in °C, pressione in hPa, punto di rugiada in °C, precipitazioni in mm, velocità del vento in m/s e direzione del vento), l'ora, il mese e un riepilogo del PM₂.₅ delle altre stazioni. Il dataset contiene anche PM10, SO₂, NO₂, CO e O₃. Restano fuori per delimitare il confronto, che riguarda il contributo delle altre stazioni a partire da un insieme locale ristretto. Non abbiamo verificato se quegli inquinanti ridurrebbero l'errore.

Nel dataset [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G) ogni riga identifica una stazione e un'ora. Per associare in modo univoco la misura futura ci serve una riga per ciascuna coppia. Il controllo sull'archivio trova tutte le coppie attese nelle **${station_count} stazioni**, senza duplicati. La presenza di una riga lascia comunque aperta la disponibilità della misura al suo interno, che contiamo a parte.

| Controllo | Esito |
| :--- | ---: |
| Righe × colonne lette | ${evidence_dimensions} |
| Coppie stazione-ora attese | ${expected_station_hours} |
| Coppie presenti nel calendario | ${observed_station_hours} |
| Coppie duplicate | ${duplicate_station_hours} |
| Coppie assenti | ${missing_station_hours} |
| Coppie fuori calendario | ${outside_station_hours} |
| Misure di PM₂.₅ mancanti, intero dataset | ${target_missing_count} (${target_missing_share}) |
| Misure di PM₂.₅ mancanti, sviluppo | ${development_missing_count} (${development_missing_share}) |

${figure_station_missingness}

**Figura 1.** Quota di misure di PM₂.₅ mancanti per stazione e mese di sviluppo. Ogni quota usa le righe della propria combinazione di stazione e mese.

${missing_run_findings} Le assenze consecutive possono rendere indisponibili più ritardi locali nello stesso esempio.

## 1.1 Esplorazione del PM₂.₅

Le **${exploration_observed} misure di sviluppo** hanno mediana **${exploration_median} µg/m³** e P90 **${exploration_p90} µg/m³**. La coda arriva a **${pm25_max} µg/m³** e contiamo **${pm25_upper_iqr_cases} misure** sopra la soglia interquartile (Q3 + 1,5 × IQR). Manteniamo i valori validi perché vogliamo valutare anche gli episodi intensi. Il target è quindi sbilanciato: le concentrazioni elevate sono rare e le valutiamo anche separatamente. Il valore massimo non è stato verificato con una fonte indipendente.

${figure_development_overview}

**Figura 2.** Distribuzione del PM₂.₅ e correlazioni di Pearson tra stazioni nello sviluppo. Ogni correlazione usa soltanto le ore con una misura in entrambe le stazioni.

${station_associations}

${monthly_figure}

**Figura 3.** Mediana e P90 mensili nello sviluppo. La variabilità nel tempo motiva una valutazione su blocchi cronologici.

## 1.2 Variabili numeriche nello sviluppo

| Variabile | Osservate | Mancanti | Media | DS | Q1 | Mediana | Q3 | P99 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
${numeric_rows}

Precipitazioni e velocità del vento sono asimmetriche, mentre la temperatura e il punto di rugiada coprono un intervallo ampio per effetto delle stagioni. Le scale diverse motivano la standardizzazione in Ridge. La direzione del vento è una categoria senza un ordine numerico. Le stazioni sono fortemente correlate tra loro e i ritardi ripetono in parte la stessa informazione: questa ridondanza è il motivo per cui il modello lineare di partenza penalizza i coefficienti.

# 2. Protocollo e modelli

## 2.1 Target e separazione temporale

Per una previsione emessa all'ora <i>t</i> cerchiamo il PM₂.₅ della stessa stazione esattamente **${horizon_hours} ore dopo**. Distinguiamo **${target_candidates} candidati nello sviluppo** e **${targets_available} target osservati**. Solo questi ultimi hanno una misura con cui confrontare una previsione.

| Periodo delle osservazioni | Prima ora | Ultima ora | Righe |
| :--- | :--- | :--- | ---: |
| Sviluppo | ${development_start} | ${development_end} | ${development_count} |
| Test finale | ${test_first_hour} | ${test_last_hour} | ${test_count} |

L'ora del target determina il periodo della previsione. Usiamo blocchi cronologici con addestramento espansivo e ammettiamo in ciascun train solo i target osservati **prima della prima emissione del blocco**. Così nessun dato successivo all'emissione entra nella stima di mediane, scale, categorie o parametri. Il test resta separato: le configurazioni e gli iperparametri si decidono sui blocchi di validazione.

La prima emissione della validazione è il **${first_preprocess_issue}** e l'ultimo target usato per stimare i parametri del primo blocco è del **${first_preprocess_last_label}**. I quattro blocchi iniziano a gennaio, marzo, maggio e luglio 2016.

## 2.2 Ingressi, riferimento e modelli

Per isolare il contributo delle altre stazioni costruiamo due insiemi di ingressi sulle stesse **${feature_rows} righe di sviluppo**. La rete aggiunge tre variabili agli stessi ingressi locali.

| Configurazione | Ingressi disponibili all'emissione |
| :--- | :--- |
| Locale (${local_feature_count}) | Ritardi di PM₂.₅ di ${feature_lags} ore, calendario ciclico e meteorologia locale |
| Con altre stazioni (${network_feature_count}) | Ingressi locali, mediana, intervallo interquartile e conteggio delle misure contemporanee delle altre stazioni |

I ritardi descrivono il livello attuale (0 ore), la variazione recente (1 ora), l'andamento sulla stessa durata dell'orizzonte (6 ore) e il valore alla stessa ora del giorno precedente (24 ore). Ora e mese sono codificati con seno e coseno, così le 23 restano vicine alle 0 e dicembre a gennaio.

La baseline è la **persistenza**, cioè la misura locale all'emissione usata come previsione: non ha parametri e dice se un modello aggiunge qualcosa all'ultima osservazione. I casi che hanno anche questa misura formano il confronto comune con i modelli. Confrontiamo poi due famiglie con ipotesi diverse: **Ridge**, lineare e leggibile, adatto a ingressi correlati, e il **gradient boosting**, che può rappresentare soglie e interazioni, per esempio tra vento e concentrazione.

**Ridge** usa una regressione lineare con penalità quadratica sui coefficienti. Fissiamo α = ${ridge_alpha}. Per ogni blocco stimiamo mediana, scala e codifica del vento sulle righe di addestramento. Imputiamo i valori numerici mancanti con la mediana e standardizziamo le variabili. La direzione del vento ha una colonna binaria per categoria.

Σ<sub>i</sub> (y<sub>i</sub> − ŷ<sub>i</sub>)² + α Σ<sub>j</sub> w<sub>j</sub>²

Il **gradient boosting a istogrammi** aggiunge alberi che correggono i residui del modello corrente. Fissiamo ${boosting_rounds} iterazioni, un tasso di apprendimento pari a ${boosting_learning_rate} e ${boosting_leaves} foglie al massimo per albero. Gli alberi gestiscono i mancanti e trattano il vento come categoria. Il numero di iterazioni è fisso per evitare una partizione interna casuale. L'addestramento minimizza l'errore quadratico, mentre il confronto principale usa il MAE.

**Scelta degli iperparametri.** Partiamo dai valori predefiniti di scikit-learn, uguali per le due configurazioni e per tutti i blocchi, perché la domanda riguarda gli ingressi a parità di modello. La sezione 2.5 li confronta con una ricerca a griglia sui blocchi di validazione.

## 2.3 Risultati di validazione

La metrica principale è il **MAE**, la media degli errori assoluti: è in µg/m³, si legge direttamente come errore orario medio ed è meno dominata dai pochi valori estremi. Affianchiamo l'**RMSE**, radice della media degli errori al quadrato, che dà maggior peso agli scarti grandi. Nei confronti appaiati, **Δ MAE = MAE con le altre stazioni − MAE locale**. Un valore sotto zero indica una riduzione dell'errore.

${figure_validation_mae_changes}

**Figura 4.** Variazione del MAE nei quattro blocchi cronologici, sui medesimi **${ridge_validation_rows} casi** per entrambi i modelli. Il MAE complessivo aggrega le perdite dei singoli casi.

Il Δ MAE è sotto zero per entrambi i modelli in ogni blocco. Per confrontare il guadagno medio e gli scarti grandi affianchiamo MAE e RMSE.

| Modello | MAE locale | MAE altre | Δ MAE | RMSE locale | RMSE altre |
| :--- | ---: | ---: | ---: | ---: | ---: |
${validation_comparison}

Nel boosting la variazione di RMSE è **${boosting_rmse_change} µg/m³**. Nei **${ridge_common_rows} casi comuni**, la persistenza ha MAE **${persistence_mae}**, il boosting locale **${boosting_local_common_mae}** e quello con le altre stazioni **${boosting_network_common_mae} µg/m³**.

Per confrontare adattamento e previsione fuori campione, ogni modello stimato produce anche previsioni sul train del proprio blocco. Ponderiamo il MAE per il numero di casi, contando ogni uso delle righe nelle finestre di train sovrapposte. Il MAE di validazione aggregato è più basso in tutti e quattro i casi, ma per il boosting sale nei primi due blocchi. Il divario risente anche dei periodi osservati.

| Configurazione | MAE addestramento | MAE validazione | Validazione − train |
| :--- | ---: | ---: | ---: |
${training_validation_rows}

Un errore di addestramento molto più basso di quello di validazione indicherebbe sovradattamento. In aggregato non accade, ma nei primi due blocchi il boosting peggiora fuori campione: non possiamo escludere un sovradattamento moderato, che la sezione 2.5 verifica. Il boosting ha errori di addestramento più bassi di Ridge, che con la sola forma lineare si adatta meno ai dati. I modelli restano comunque lontani dalle concentrazioni estreme, come mostra la sezione 3.3.

## 2.4 Contributo degli ingressi in validazione

Quanto del guadagno si ottiene già con la mediana? Aggiungiamo prima la mediana e poi IQR e conteggio, sugli stessi casi. Il primo passaggio riduce il MAE di **${ridge_median_gain} µg/m³ in Ridge** e **${boosting_median_gain} µg/m³ nel boosting**.

${figure_validation_ablation}

**Figura 5.** MAE di validazione per ciascun insieme di ingressi, sugli stessi ${ridge_validation_rows} casi.

| Modello | Locale | + mediana | + tutti e tre | Δ primo passo | Δ secondo passo |
| :--- | ---: | ---: | ---: | ---: | ---: |
${ablation_rows}

## 2.5 Ricerca degli iperparametri

Gli iperparametri non si apprendono dai dati di addestramento: si scelgono su dati diversi. Usiamo i blocchi cronologici di validazione e mai il test. Confrontiamo **${search_candidates} combinazioni di boosting** (tasso di apprendimento ${search_rates}, foglie ${search_leaves}, da ${search_iterations_min} a ${search_iterations_max} iterazioni) e **${search_ridge_count} valori di α** per Ridge, da ${search_ridge_alpha_min} a ${search_ridge_alpha_max}. Il criterio è il MAE di validazione aggregato. Il codice controlla che la griglia riproduca i risultati già salvati per le impostazioni iniziali.

${figure_hyperparameter_search}

**Figura 6.** MAE di validazione al variare di α in Ridge e delle iterazioni nel boosting con le altre stazioni. La linea verticale segna le iterazioni scelte in partenza e la linea punteggiata è l'errore di addestramento con η = 0,1.

In Ridge il MAE di validazione cambia meno di **${search_ridge_plateau} µg/m³** tra α = ${search_ridge_alpha_min} e α = ${search_ridge_alpha_flat}. Peggiora solo con penalità molto forti (**${search_ridge_worst} µg/m³** a α = ${search_ridge_alpha_max}). Con questi ingressi la penalità conta poco.

Nel boosting la curva ha la forma attesa. Con η = 0,1 l'errore di addestramento scende da **${search_curve_train_first}** a **${search_curve_train_last} µg/m³** passando da ${search_iterations_min} a ${search_curve_last_iterations} iterazioni. Quello di validazione tocca il minimo (**${search_curve_validation_minimum} µg/m³**) a **${search_curve_minimum} iterazioni** e poi risale fino a **${search_curve_validation_last} µg/m³**. Dopo quel punto il modello si adatta ai dati visti più che a quelli futuri. Le ${boosting_rounds} iterazioni scelte in partenza sono vicine a questo minimo.

| Ingressi | Posizione | η | Foglie | Iterazioni | MAE validazione | MAE addestramento |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${search_rows}

La combinazione migliore riduce il MAE di validazione di **${search_gain_network} µg/m³** (${search_gain_share}) con le altre stazioni e di **${search_gain_local} µg/m³** con gli ingressi locali, rispetto alla scelta iniziale. Il vantaggio è molto più piccolo di quello delle altre stazioni (Δ MAE **${search_best_change} µg/m³** tra le due migliori combinazioni). Inoltre è stimato sugli stessi blocchi su cui si sceglie, quindi è ottimistico. **Manteniamo le impostazioni iniziali**: la ricerca mostra che la scelta non è critica e che non cambia le conclusioni. Non abbiamo ripetuto il test con la combinazione migliore.

# 3. Test finale

## 3.1 Risultati e confronto con la persistenza

Il test copre i target dal **${holdout_first_target}** al **${holdout_last_target}**.

La prima emissione è del **${holdout_first_forecast}**, mentre l'ultimo target usato per addestrare è del **${holdout_last_training_target}**. Addestriamo una volta ogni configurazione su **${holdout_training_rows} esempi** e teniamo fuori **${holdout_embargoed_targets} target osservati** a ridosso del confine. Durante il test i modelli restano fissi.

Su **${holdout_candidates} candidati**, **${holdout_observed}** hanno target osservato. Mancano ${holdout_missing_values} misure future e ${holdout_missing_rows} righe. Il guadagno della rete si legge su tutti i target osservati (**${holdout_ridge_mae_change} µg/m³ per Ridge** e **${holdout_boosting_mae_change} µg/m³ per il boosting**); la persistenza si confronta sui **${holdout_common} casi comuni (${holdout_common_share})**.

| Metodo | MAE, tutti | RMSE, tutti | MAE, comuni | RMSE, comuni |
| :--- | ---: | ---: | ---: | ---: |
${holdout_comparison}

Gli scarti sono calcolati prima dell'arrotondamento. Nel boosting il Δ RMSE è **${holdout_boosting_rmse_change} µg/m³**. Nel test scendono quindi sia il MAE sia la metrica che pesa maggiormente gli errori grandi.

## 3.2 Perché l'errore nel test è più alto che in validazione

Tutti i metodi sbagliano di più nel test, compresa la persistenza, che non stima alcun parametro. Il confronto tra le concentrazioni osservate nei due periodi mostra che il test è un periodo più difficile.

| Periodo del target | Casi | Mediana | P90 | Casi ≥ ${intensity_p90} µg/m³ | MAE persistenza |
| :--- | ---: | ---: | ---: | ---: | ---: |
${period_shift_rows}

La validazione copre da gennaio ad agosto 2016 e il test da settembre 2016 a febbraio 2017: l'autunno e dicembre non compaiono in validazione. Nel test sono molto più frequenti le concentrazioni elevate, sulle quali gli errori assoluti sono maggiori. I punteggi di validazione non vanno quindi letti come stima dell'errore in autunno e inverno. Questa lettura descrive i periodi a posteriori e non separa l'effetto della stagione da quello del particolare anno.

## 3.3 Dove cambiano gli errori

Per capire che cosa nasconde la media affianchiamo il grafico osservato-previsto ai risultati per fascia di concentrazione, per stazione e per mese.

${figure_holdout_boosting_predictions}

**Figura 7.** PM₂.₅ osservato e previsto dal boosting sui **${holdout_observed} target osservati** nel test. La bisettrice indica uguaglianza tra previsione e osservazione. Il colore indica il numero di casi per cella in scala logaritmica.

Per separare gli episodi a concentrazione elevata usiamo soglie di **${intensity_p90} e ${intensity_p99} µg/m³**, corrispondenti a P90 e P99 degli esempi di addestramento.

| Fascia osservata | Casi | Modello | MAE locale | MAE altre | Δ MAE | RMSE locale | RMSE altre |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${holdout_band_rows}

${holdout_tail_note} Il residuo medio (previsto meno osservato) è **${peak_bias_ridge} µg/m³** per Ridge e **${peak_bias_boosting} µg/m³** per il boosting: entrambi sottostimano sistematicamente i picchi. In questa fascia il boosting ha anche un MAE peggiore di Ridge, pur essendo migliore in media. Cause plausibili, che non abbiamo verificato, sono la rarità di questi casi nell'addestramento e l'assenza di informazioni sull'evoluzione futura del meteo. **Con questi errori i modelli non sono adatti, da soli, a un sistema di allerta.** La fascia si assegna con la misura futura: per valutare un allarme servirebbero soglie, mancate segnalazioni e falsi allarmi.

Per stazione, aggiungere le altre riduce il MAE in **${ridge_improved_stations} siti su ${station_count}** con Ridge e in **${boosting_improved_stations} su ${station_count}** con il boosting. L'eccezione più sfavorevole per Ridge è **${ridge_worst_station}** (Δ MAE **${ridge_worst_station_delta} µg/m³**).

Per leggere gli errori con il segno, la figura 8 mostra i residui (previsto meno osservato) rispetto alla previsione e ai quantili di una normale, per le configurazioni con le altre stazioni.

${figure_residual_diagnostics}

**Figura 8.** Residui del test. A sinistra, residuo contro previsione, con il numero di casi per cella in scala logaritmica. A destra, quantili dei residui contro quantili di una normale con la stessa media e deviazione standard.

| Modello | Residuo medio | Mediana | DS | Asimmetria | Curtosi in eccesso | R² |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
${residual_rows}

La media dei residui è vicina a zero, ma la mediana è positiva e l'asimmetria è negativa: gli errori più grandi sono sottostime dei picchi. La dispersione cresce con la previsione. Con il boosting la deviazione standard è **${residual_sd_low} µg/m³** nel quinto più basso delle previsioni e **${residual_sd_high} µg/m³** nel più alto, circa ${residual_sd_ratio} volte. Le code sono molto più pesanti di quelle di una normale, che ha curtosi in eccesso pari a 0, e il grafico dei quantili se ne allontana agli estremi. Per questo non ricorriamo a test o intervalli che assumono la normalità: l'incertezza della sezione 3.4 viene dal ricampionamento. Il MAE non assume la normalità e resta la metrica principale. L'R² dice quanto l'errore quadratico scende rispetto alla media dei target.

## 3.4 Variabilità del guadagno nel tempo

Calcoliamo il **Δ MAE** sugli stessi casi per le due configurazioni, sia nei blocchi di validazione sia nei mesi del test. Il confronto per periodo mostra quanto varia il guadagno quando cambiano le ore osservate.

${figure_period_variability}

**Figura 9.** Δ MAE nei blocchi di validazione e nei mesi del test, sulla stessa scala. La fascia azzurra indica una riduzione del MAE con le altre stazioni.

Il Δ MAE del boosting varia da **${boosting_best_month_delta} µg/m³** (${boosting_best_month}) a **${boosting_worst_month_delta} µg/m³** (${boosting_worst_month}). Il risultato complessivo pesa ciascun caso allo stesso modo e sintetizza mesi di diversa numerosità.

Per quantificare l'incertezza ricampioniamo blocchi di giorni consecutivi, tenendo insieme gli errori appaiati e i modelli fissi (10.000 repliche, intervalli percentili al 95%).

${interval_rows}

Tutti gli intervalli stanno sotto zero, con le tre durate di blocco: nel periodo di test il guadagno medio non dipende da pochi giorni. Gli intervalli non includono l'incertezza dovuta alla stima dei modelli né quella verso altri anni.

## 3.5 Previsioni negative e vincolo fisico

Il PM₂.₅ è non negativo. Contiamo le previsioni negative del test e proviamo <code>max(0, previsione)</code> sui soli **${ridge_validation_rows} casi di validazione**.

| Metodo | Negative nel test | Cambiate in validazione | Δ MAE | Δ RMSE |
| :--- | ---: | ---: | ---: | ---: |
${bounds_compact_rows}

Gli scarti sono dopo meno prima sullo sviluppo, in µg/m³. Il test usa le previsioni originali.

# 4. Discussione e conclusioni

Nel test, aggiungendo le misure delle altre stazioni, la variazione relativa di MAE è **${holdout_ridge_relative_change} con Ridge** e **${holdout_boosting_relative_change} con il boosting**. Sui casi comuni il boosting con le altre stazioni ottiene **${holdout_boosting_network_common_mae} µg/m³**, rispetto a **${holdout_persistence_mae} µg/m³** della persistenza.

In risposta alla domanda iniziale, sulla rete e nel periodo osservati le misure delle altre stazioni riducono l'errore medio con entrambi i modelli. La riduzione è piccola rispetto all'errore che resta, e la scelta del modello e il periodo pesano di più. Gli intervalli della sezione 3.4 sostengono il segno del guadagno, non la sua utilità operativa.

## 4.1 Che cosa si può concludere

- **Associazione.** Le stazioni hanno concentrazioni fortemente correlate. È una proprietà osservata dei dati.
- **Capacità predittiva.** Conoscere le altre stazioni all'ora di emissione riduce l'errore di previsione in validazione e nel test. È ciò che questo studio misura.
- **Causalità.** I risultati non dimostrano che le concentrazioni di una stazione causino quelle di un'altra, né che si tratti di trasporto di inquinanti: meteo e fonti comuni possono produrre lo stesso segnale. Non permettono neanche di dire che cosa accadrebbe intervenendo sulle emissioni.

## 4.2 Limiti e possibili distorsioni

- **Un solo periodo di test**, di un autunno e un inverno. Il guadagno può cambiare in altri anni o stagioni.
- **Validazione incompleta sulle stagioni**: non contiene mesi autunnali né dicembre.
- **Valori mancanti**: nel test manca la misura futura nel **${holdout_missing_value_share}** dei candidati. Se le assenze si concentrano in condizioni particolari, per esempio durante gli episodi intensi, gli errori calcolati possono essere distorti.
- **Stesse stazioni** in addestramento e test: non valutiamo una stazione nuova.
- **Disponibilità delle misure** all'ora di emissione assunta, senza ritardi di trasmissione.
- **Modelli**: ricerca degli iperparametri limitata a α e a tre parametri del boosting, addestramento sull'errore quadratico, nessuna previsione meteorologica tra gli ingressi, modelli non aggiornati durante i sei mesi di test.
- **Ambito**: dati di Pechino dal 2013 al 2017, non trasferibili ad altre città o anni senza una nuova verifica.

I passi successivi sarebbero una valutazione su più anni, un addestramento con perdita assoluta o quantile per i picchi e una soglia di allarme valutata con mancate segnalazioni e falsi allarmi.

## 4.3 Riproducibilità

I risultati di questa relazione sono prodotti dal codice consegnato. Il file di configurazione fissa date, ritardi, iperparametri e semi casuali, il file di blocco delle dipendenze fissa le versioni e il README elenca i comandi nell'ordine di esecuzione, a partire dal download dei dati con verifica dell'impronta SHA-256.
