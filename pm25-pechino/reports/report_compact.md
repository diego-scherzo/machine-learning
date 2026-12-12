# 1. Problema e dati

Come cambia l'errore nel prevedere il PM₂.₅ a **${horizon_hours} ore** aggiungendo le misure delle altre stazioni? Questo anticipo dà tempo per verificare un segnale e preparare una comunicazione in caso di picco. La previsione riguarda una concentrazione in µg/m³ sulla stessa stazione. Il protocollo assume che le misure dell'ora di emissione siano già disponibili.

Il dataset [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G) comprende **${station_count} stazioni**. Ogni riga rappresenta una stazione e un'ora. Prima dell'analisi abbiamo verificato la copertura del calendario e contato separatamente righe assenti e misure mancanti.

| Controllo | Esito |
| :--- | ---: |
| Coppie stazione-ora attese | ${expected_station_hours} |
| Coppie presenti nel calendario | ${observed_station_hours} |
| Coppie duplicate | ${duplicate_station_hours} |
| Coppie assenti | ${missing_station_hours} |
| Coppie fuori calendario | ${outside_station_hours} |
| Misure di PM₂.₅ mancanti, intero dataset | ${target_missing_count} (${target_missing_share}) |
| Misure di PM₂.₅ mancanti, sviluppo | ${development_missing_count} (${development_missing_share}) |

${figure_station_missingness}

**Figura 1.** Quota di misure di PM₂.₅ mancanti per stazione e mese di sviluppo. Ogni quota usa le righe della propria combinazione di stazione e mese. ${missing_run_findings}

## 1.1 Esplorazione del PM₂.₅

Nello sviluppo abbiamo **${exploration_observed} misure di PM₂.₅**. La mediana è **${exploration_median} µg/m³** e il 90° percentile è **${exploration_p90} µg/m³**. Il massimo osservato è **${pm25_max} µg/m³**. La regola dell'intervallo interquartile segnala **${pm25_upper_iqr_cases} misure** sopra la soglia descrittiva superiore. Manteniamo queste misure perché i picchi fanno parte del problema di previsione.

${figure_development_overview}

**Figura 2.** Distribuzione del PM₂.₅ e correlazioni di Pearson tra stazioni nello sviluppo. Ogni correlazione usa soltanto le ore con una misura in entrambe le stazioni.

${station_associations}

${monthly_figure}

**Figura 3.** Mediana e P90 mensili nello sviluppo. La variabilità nel tempo motiva una valutazione su blocchi cronologici.

# 2. Protocollo e modelli

## 2.1 Target e separazione temporale

Per una previsione emessa all'ora <i>t</i>, cerchiamo il PM₂.₅ della stessa stazione esattamente **${horizon_hours} ore dopo**. Se manca la misura futura, l'esempio rimane nel conteggio dei candidati e resta fuori dal calcolo dell'errore.

| Periodo delle osservazioni | Prima ora | Ultima ora | Righe |
| :--- | :--- | :--- | ---: |
| Sviluppo | ${development_start} | ${development_end} | ${development_count} |
| Test finale | ${test_first_hour} | ${test_last_hour} | ${test_count} |

L'ora del target determina il periodo a cui appartiene l'esempio. Nello sviluppo ci sono **${target_candidates} candidati**, di cui **${targets_available}** con target osservato. Usiamo blocchi cronologici con addestramento espansivo. In ciascun blocco entrano nell'addestramento solo i target osservati **prima della prima emissione del blocco**.

| Inizio blocco | Righe addestramento | Righe validazione | Celle mancanti → non finite, locale | Celle mancanti → non finite, altre stazioni |
| :--- | ---: | ---: | ---: | ---: |
${preprocessing_blocks}

Nelle ultime due colonne, i conteggi sono calcolati prima e dopo le trasformazioni di Ridge. La prima emissione della validazione è il **${first_preprocess_issue}**. L'ultimo target disponibile per stimare i parametri del primo blocco è del **${first_preprocess_last_label}**.

## 2.2 Ingressi, riferimento e modelli

Per isolare il contributo delle altre stazioni, ogni modello usa gli stessi target e gli stessi blocchi in entrambe le configurazioni.

| Configurazione | Ingressi disponibili all'emissione |
| :--- | :--- |
| Locale (${local_feature_count}) | Ritardi di PM₂.₅ di ${feature_lags} ore, calendario ciclico e meteorologia locale |
| Con altre stazioni (${network_feature_count}) | Ingressi locali, mediana, intervallo interquartile e conteggio delle misure contemporanee delle altre stazioni |

La **persistenza** usa la misura locale all'emissione come previsione per sei ore dopo. È il riferimento con cui confrontiamo i modelli sui casi in cui anche questa misura è disponibile.

**Ridge** usa una regressione lineare con penalità quadratica sui coefficienti. Fissiamo α = ${ridge_alpha}. Per ogni blocco stimiamo mediana, scala e codifica del vento sulle righe di addestramento. Imputiamo i valori numerici mancanti con la mediana e standardizziamo le variabili. La direzione del vento ha una colonna binaria per categoria.

Σ<sub>i</sub> (y<sub>i</sub> − ŷ<sub>i</sub>)² + α Σ<sub>j</sub> w<sub>j</sub>²

Il **gradient boosting a istogrammi** aggiunge alberi che correggono i residui del modello corrente. Fissiamo ${boosting_rounds} iterazioni, un tasso di apprendimento pari a ${boosting_learning_rate} e ${boosting_leaves} foglie al massimo per albero. Gli alberi gestiscono i mancanti e trattano il vento come categoria. Il numero di iterazioni è fisso per evitare una partizione interna casuale.

## 2.3 Risultati di validazione

Il MAE è la media degli errori assoluti e misura l'errore medio in µg/m³. L'RMSE è la radice della media degli errori al quadrato e dà maggior peso agli scarti grandi. Nei confronti appaiati, **Δ MAE = MAE con le altre stazioni − MAE locale**. Un valore sotto zero indica una riduzione dell'errore.

${figure_validation_mae_changes}

**Figura 4.** Variazione del MAE nei quattro blocchi cronologici, sui medesimi **${ridge_validation_rows} casi** per entrambi i modelli. Il MAE complessivo aggrega le perdite dei singoli casi.

| Modello | MAE locale | MAE altre | Δ MAE | RMSE locale | RMSE altre |
| :--- | ---: | ---: | ---: | ---: | ---: |
${validation_comparison}

Nel boosting la variazione di RMSE è **${boosting_rmse_change} µg/m³**. Nei **${ridge_common_rows} casi comuni**, la persistenza ha MAE **${persistence_mae}**, il boosting locale **${boosting_local_common_mae}** e quello con le altre stazioni **${boosting_network_common_mae} µg/m³**.

## 2.4 Contributo degli ingressi in validazione

Per misurare il contributo della **sola mediana**, confrontiamo tre insiemi di ingressi sulle stesse righe di sviluppo.

${figure_validation_ablation}

**Figura 5.** MAE di validazione per ciascun insieme di ingressi, sugli stessi ${ridge_validation_rows} casi.

| Modello | Locale | + mediana | + tutti e tre | Δ primo passo | Δ secondo passo |
| :--- | ---: | ---: | ---: | ---: | ---: |
${ablation_rows}

La versione estesa mostra anche la sensibilità ad α e al limite di foglie nei singoli blocchi.

# 3. Test finale

## 3.1 Risultati e confronto con la persistenza

Il test copre i target dal **${holdout_first_target}** al **${holdout_last_target}**.

La prima emissione è del **${holdout_first_forecast}**, mentre l'ultimo target usato per addestrare è del **${holdout_last_training_target}**. Addestriamo una volta ogni configurazione su **${holdout_training_rows} esempi** e teniamo fuori **${holdout_embargoed_targets} target osservati** a ridosso del confine. Durante il test i modelli restano fissi.

Su **${holdout_candidates} candidati**, **${holdout_observed}** hanno target osservato. Mancano ${holdout_missing_values} misure future e ${holdout_missing_rows} righe. La persistenza copre **${holdout_common} casi (${holdout_common_share})** sui quali possiamo confrontare tutti i metodi.

| Metodo | MAE, tutti | RMSE, tutti | MAE, comuni | RMSE, comuni |
| :--- | ---: | ---: | ---: | ---: |
${holdout_comparison}

Il Δ MAE del test è **${holdout_ridge_mae_change} µg/m³** per Ridge e **${holdout_boosting_mae_change} µg/m³** per il boosting. Gli scarti sono calcolati prima di arrotondare i valori. Il Δ RMSE del boosting è **${holdout_boosting_rmse_change} µg/m³**.

## 3.2 Dove cambiano gli errori

${figure_holdout_boosting_predictions}

**Figura 6.** PM₂.₅ osservato e previsto dal boosting sui **${holdout_observed} target osservati** nel test. La bisettrice indica uguaglianza tra previsione e osservazione. Il colore indica il numero di casi per cella in scala logaritmica.

Per separare gli episodi a concentrazione elevata usiamo soglie di **${intensity_p90} e ${intensity_p99} µg/m³**, corrispondenti a P90 e P99 degli esempi di addestramento.

| Fascia osservata | Casi | Modello | MAE locale | MAE altre | Δ MAE | RMSE locale | RMSE altre |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
${holdout_band_rows}

${holdout_tail_note} Usiamo la misura futura per assegnare la fascia. Per valutare un allarme servono anche mancate segnalazioni e falsi allarmi.

## 3.3 Variabilità del guadagno nel tempo

Calcoliamo il **Δ MAE** sugli stessi casi per le due configurazioni, sia nei blocchi di validazione sia nei mesi del test. Il confronto per periodo mostra quanto varia il guadagno quando cambiano le ore osservate.

${figure_period_variability}

**Figura 7.** Δ MAE nei blocchi di validazione e nei mesi del test, sulla stessa scala. La fascia azzurra indica una riduzione del MAE con le altre stazioni.

| Mese del test | Target osservati | Δ MAE Ridge | Δ MAE boosting |
| :--- | ---: | ---: | ---: |
${monthly_delta_rows}

Il Δ MAE del boosting varia da **${boosting_best_month_delta} µg/m³** (${boosting_best_month}) a **${boosting_worst_month_delta} µg/m³** (${boosting_worst_month}). Il risultato complessivo pesa ciascun caso allo stesso modo e sintetizza mesi di diversa numerosità.

## 3.4 Previsioni negative e vincolo fisico

Il PM₂.₅ è non negativo. Contiamo le previsioni negative del test e proviamo <code>max(0, previsione)</code> sui soli **${ridge_validation_rows} casi di validazione**.

| Metodo | Negative nel test | Cambiate in validazione | Δ MAE | Δ RMSE |
| :--- | ---: | ---: | ---: | ---: |
${bounds_compact_rows}

Gli scarti sono dopo meno prima sullo sviluppo, in µg/m³. Il test usa le previsioni originali.

# 4. Discussione e conclusioni

Nel test, aggiungendo le misure delle altre stazioni, la variazione relativa di MAE è **${holdout_ridge_relative_change} con Ridge** e **${holdout_boosting_relative_change} con il boosting**. Sui casi comuni il boosting con le altre stazioni ottiene **${holdout_boosting_network_common_mae} µg/m³**, rispetto a **${holdout_persistence_mae} µg/m³** della persistenza.

Il guadagno medio varia per stazione e livello di concentrazione. A **${ridge_worst_station}**, il Δ MAE di Ridge è **${ridge_worst_station_delta} µg/m³**. ${holdout_tail_note} In validazione, la sola mediana delle altre stazioni riduce il MAE di **${ridge_median_gain} µg/m³ con Ridge** e **${boosting_median_gain} µg/m³ con il boosting**.

I risultati riguardano le stazioni osservate, l'orizzonte di ${horizon_hours} ore e il periodo di test. Le metriche coprono gli esempi con misura futura disponibile. Nel test la misura manca nel **${holdout_missing_value_share}** dei candidati. Se queste assenze si concentrano in condizioni particolari, possono influire sulla stima degli errori.

Per valutare un sistema di allerta, un passo successivo è misurare i ritardi con cui arrivano i dati e valutare separatamente gli episodi sopra soglia. Il README descrive come ricreare l'ambiente con <code>uv</code> e rigenerare tabelle e figure. Il codice verifica l'impronta SHA-256 dell'archivio di origine.
