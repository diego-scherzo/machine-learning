# Richieste di modifica

| ID | Oggetto | Motivazione | File o sezioni | Risultato atteso | Stato |
| --- | --- | --- | --- | --- | --- |
| ML-001 | Predisposizione locale per l'esame | Collegare lo studio della dispensa al progetto e trasferire a Codex richieste circoscritte | `AGENTS.md`, `.gitignore`, `ISTRUZIONI_CHATGPT.md`, `contesto/`, Git locale | Contesto consultabile, unità della dispensa rintracciabili, perimetro Git verificato | completata |
| ML-002 | Memoria comune per MACHINE LEARNING | Riprendere decisioni, preferenze e lavoro verificato da più conversazioni | `AGENTS.md`, `ISTRUZIONI_CHATGPT.md`, Markdown in `contesto/` | Indice consultabile e passaggio bidirezionale senza trascrizioni. [Esito locale](REGISTRO.md#12-dicembre-2026--ml-002) | completata |
| ML-003 | Rendere più accessibile l'apertura della relazione estesa | Iniziare il progetto con una spiegazione semplice e orientare il lettore all'inizio di ogni capitolo | `pm25-pechino/reports/report.md`, `pm25-pechino/reports/relazione_estesa.pdf` | Aggiungere un'introduzione autonoma non numerata e aperture brevi ai quattro capitoli; rigenerare e verificare indice e PDF. [Esito locale](REGISTRO.md#13-dicembre-2026--ml-003) | completata |
| ML-004 | Scrivere il copione completo per la discussione orale | Esporre e saper difendere l'intero progetto davanti al professore | `pm25-pechino/reports/discorso.md`, `pm25-pechino/reports/discorso.pdf` | Terzo PDF più lungo dell'edizione estesa, con discorso completo, figure commentate e domande da provare. [Esito locale](REGISTRO.md#14-dicembre-2026--ml-004) | completata |
| ML-005 | Documentare l'intero procedimento nei tre PDF | Collegare ogni passaggio dell'analisi ai riscontri prodotti dal codice | Report, copione, generazione degli estratti e README di `pm25-pechino/` | Mostrare numeri e provenienza dalla lettura dei dati alla valutazione e alla diagnostica del test. [Esito locale](REGISTRO.md#14-dicembre-2026--ml-005) | completata |
| ML-006 | Integrare i riscontri nel testo e uniformare il carattere del codice | Rendere scorrevoli le spiegazioni e distinguere comandi e percorsi dalla prosa | Tre sorgenti Markdown e impaginatore PDF di `pm25-pechino/` | Legare ogni evidenza al passaggio che la interpreta e usare lo stesso monospaziato dei blocchi Python per i riferimenti tecnici. [Esito locale](REGISTRO.md#14-dicembre-2026--ml-006) | completata |
| ML-007 | Confrontare MAE di addestramento e validazione | Interpretare l'errore fuori campione tenendo conto dei periodi osservati | Valutazione cronologica, output di Ridge e boosting, tre PDF | Calcolare il MAE di addestramento per blocco e aggregato con gli stessi modelli stimati per la validazione. [Esito locale](REGISTRO.md#15-dicembre-2026--ml-007) | completata |
| ML-008 | Preparare la relazione per la consegna | La valutazione rispetto al vademecum rileva parti richieste assenti o deboli nell'edizione compatta. [Esito](REGISTRO.md#15-dicembre-2026--valutazione-per-la-consegna) | `report_compact.md`, codice del report, README, `config.toml`, `.gitignore` | Relazione di circa 10 pagine autosufficiente e progetto eseguibile da un clone | completata |
| ML-009 | Ricerca degli iperparametri, controllo delle iterazioni e residui | Il confronto con la dispensa (cap. 8 e 11) rileva che mancano una ricerca sistematica, la curva sulle iterazioni e la diagnostica dei residui. [Esito](REGISTRO.md#15-dicembre-2026--ml-009) | `tuning.py`, `residuals.py`, due comandi, relazione compatta, README | Ricerca solo su validazione, senza cambiare le impostazioni né usare il test per sceglierle | completata |
| ML-010 | Relazione estesa e copione orale completi | L'utente chiede di aggiornare relazione estesa e discorso, senza limiti di lunghezza, con l'intera pipeline spiegata e i grafici commentati. [Esito](REGISTRO.md#15-dicembre-2026--ml-010) | `report.md`, `discorso.md`, `report.py`, `presentation.py` | Nessun contenuto rimosso; numeri solo da output salvati | completata |
| ML-011 | Giustificare la scelta di due soli modelli | L'utente chiede quali altri modelli della dispensa erano applicabili e una giustificazione teorica dei due usati. [Esito](REGISTRO.md#15-dicembre-2026--ml-011) | `report.md`, `discorso.md` | Solo testo, nessun nuovo esperimento | completata |
| ML-012 | Integrazioni sul profilo dei dati | L'utente trasmette sei modifiche proposte dal tutor (ABT, cause dei mancanti, cardinalità, valori anomali validi e non validi, autocorrelazione, matrice di correlazione) e le approva con «applica tutto». [Esito](REGISTRO.md#15-dicembre-2026--ml-012) | `analysis.py`, `analysis_figures.py`, `report_details.py`, `presentation.py`, `__main__.py`, README, tre sorgenti Markdown | Calcoli solo sui dati di sviluppo, nessun riaddestramento, nessun uso del test | completata |
| ML-013 | Controllo sui target mancanti del test | L'utente chiede se l'esclusione crei un mismatch e approva la verifica con «vai esegui tutto», con risultato stampato nelle tre edizioni. [Esito](REGISTRO.md#16-dicembre-2026--ml-013) | `analysis.py`, `console_output.py`, `__main__.py`, moduli di relazione e copione, README, tre sorgenti Markdown | Verifica aggiunta dopo il test: nessun riaddestramento, nessun cambio di modelli o scelte, predizioni invariate | completata |
| ML-014 | Integrazioni di teoria dalla checklist | L'utente trasmette una checklist e, dopo la valutazione, approva con «aggiungi le cose che secondo te sono giuste». [Esito](REGISTRO.md#16-dicembre-2026--ml-014) | `report.md`, `discorso.md` | Solo testo, nessun nuovo esperimento; relazione compatta invariata | completata |
| ML-015 | Analisi sul test e riordino delle conclusioni | Dopo la valutazione di una seconda checklist l'utente approva con «fai tutte le cose che dici si e le cose che dici facoltativo»: Dingling, percentuali e residuo per fascia, riordino delle conclusioni, autocorrelazione dei residui. [Esito](REGISTRO.md#16-dicembre-2026--ml-015) | `residuals.py`, `console_output.py`, `report_evidence.py`, README, `report.md`, `discorso.md` | Analisi successive al test e descrittive: nessun riaddestramento o cambio di scelte, predizioni invariate, relazione compatta invariata | completata |
| ML-016 | Output a riscontro delle sequenze mancanti | L'utente nota che la quota delle sequenze di almeno sei ore è affermata senza l'output che la mostra | `data_checks.py`, moduli di relazione e copione, tre sorgenti Markdown | L'utente fissa la regola: l'output precede sempre il testo che ne cita i numeri. Blocchi spostati o aggiunti nei tre testi; solo stampa di risultati salvati, nessun calcolo sperimentale nuovo. Poi il controllo sui target mancanti passa accanto alle cause delle assenze; push autorizzato | completata |
| ML-017 | Riordino dei testi come progetto unico | L'utente chiede che le aggiunte siano integrate in ordine logico, non nell'ordine della chat | `report.md`, `report_compact.md`, `discorso.md` | Solo testo: spostamenti, fusione dei doppioni e rimozione delle diciture sull'ordine di lavoro. Il controllo sui target mancanti, l'autocorrelazione dei residui e le analisi per fascia e stazione restano successive al test (vedi ML-013 e ML-015) | completata |
| ML-018 | Ordine di esecuzione e coerenza del codice | L'utente chiede di valutare se il codice sembri scritto in sequenza con l'analisi e di rimuovere le incongruenze di esecuzione e di ordine. [Esito](REGISTRO.md#16-dicembre-2026--ml-018) | `src/pm25/` (nuovo `results.py`), README | Solo riorganizzazione: nessun cambio di calcoli, modelli o scelte; 40 file di output e tre PDF invariati | completata |
| ML-019 | Regola per le integrazioni future | L'utente chiede che ogni aggiunta a codice, testi e relazioni sia integrata nella tappa dell'analisi a cui appartiene | `pm25-pechino/AGENTS.md`, `STATO.md` | Solo regola di lavoro: ordina la presentazione, senza dichiarare tempi diversi da quelli reali | completata |
| ML-020 | Racconto passo per passo nei tre documenti | L'utente chiede una sequenza di che cosa è stato fatto, con le scelte motivate, la teoria a supporto e ogni output mostrato una sola volta nel punto in cui l'analisi arriva lì; approva la scaletta con «vai agisci come lo rifaresti e cambia tutto». [Esito](REGISTRO.md#16-dicembre-2026--ml-020) | `report.md`, `report_compact.md`, `discorso.md`, tre PDF, `src/pm25/` (nuovo `evidence.py`) | Riorganizzazione di testi e impaginazione: nessun cambio di calcoli, modelli o scelte | completata |
| ML-021 | Terzo modello: Random Forest | L'utente chiede di aggiungere la Random Forest, motivare i modelli usati ed esclusi e rifare tutto fino al test, e approva la proposta. [Esito](REGISTRO.md#17-dicembre-2026--ml-021) | `src/pm25/` (nuovo `forest.py`), `config.toml`, README, tre testi e PDF | Nuovo modello in validazione e test, senza ricerca degli iperparametri; risultati di Ridge e boosting invariati | completata |
| ML-022 | Grafici per rendere più chiaro il progetto | L'utente chiede di creare e aggiungere grafici dove aiutano la comprensione, dopo la proposta di un grafico del MAE e dell'importanza delle variabili. [Esito](REGISTRO.md#17-dicembre-2026--ml-022) | `src/pm25/` (nuovi `importance.py`, `overview_figures.py`), README, tre testi e PDF | Undici figure e un'analisi nuova in validazione; modelli e risultati precedenti invariati | completata |

ML-022, 17 dicembre 2026: dopo la proposta di un grafico a barre del MAE e dell'importanza delle variabili, l'utente scrive «Dove puoi per rendre piu chiaro il progetto crea ed aggiungi dei grafici». Non chiede commit né push.

ML-021, 17 dicembre 2026: l'utente approva l'aggiunta della Random Forest in validazione e test, con aggiornamento di codice, testi e PDF, senza push. Chiede di non scrivere nei documenti la frase sul momento dell'aggiunta.

ML-014 e ML-015, 16 dicembre 2026: l'utente approva le integrazioni di teoria e le analisi aggiuntive, poi autorizza il push.

ML-013, 16 dicembre 2026: l'utente approva il controllo sui target mancanti e il suo inserimento con output stampato. L'utente autorizza poi il push.

ML-012, 15 dicembre 2026: l'utente approva l'applicazione di tutte e sei le integrazioni, nelle tre edizioni, e autorizza il push su GitHub.

ML-011, 15 dicembre 2026: l'utente approva l'aggiunta della spiegazione sui modelli alternativi e sulla scelta di Ridge e boosting, in relazione estesa e copione.

ML-010, 15 dicembre 2026: l'utente toglie il vincolo di non modificare il copione orale e chiede relazione estesa e discorso completi, senza limiti di lunghezza e senza rimuovere contenuto.

ML-009, 15 dicembre 2026: l'utente approva l'aggiunta di ricerca, curva sulle iterazioni e residui; il segno del residuo resta quello dichiarato.

ML-008, 15 dicembre 2026: l'utente approva tutte le correzioni proposte. Configurazione e nomi si versionano, il logo resta escluso. Il copione orale non si modifica.

Gli stati ammessi sono `proposta`, `approvata`, `in lavorazione`, `completata` e `respinta`. Una proposta resta tale fino all'approvazione esplicita. Codex assegna il prossimo ID libero quando registra una nuova richiesta. Se la scheda riprende un ID esistente, aggiorna quella voce con data, decisione ed eventuale perimetro approvato. Marca una modifica come completata dopo implementazione e verifica. Collega l'esito nel registro e il commit quando disponibile. Le approvazioni per implementare e per sincronizzare via Git sono distinte.

## Modello da trasmettere a Codex

```markdown
### Titolo della scheda

- ID — se già registrata.
- Azione richiesta a Codex — registra una nota o una proposta, oppure implementa una modifica approvata.
- Decisione, proposta, preferenza o dubbio — sintesi in poche righe.
- Motivazione — ragione, eventuale alternativa discussa e riscontri.
- Provenienza — data e titolo della chat, più file, sezione, funzione, risultato o commit pertinente.
- Perimetro e risultato atteso — per le modifiche, indica i file e cosa deve risultare diverso.
- Verifiche — per le modifiche, indica i controlli di correttezza e riproducibilità.
- Approvazione — per una modifica, indica se manca oppure riporta data e perimetro confermati dall'utente.
```

Le note di sola memoria possono aggiornare [STATO.md](STATO.md), [REGISTRO.md](REGISTRO.md) o [METODOLOGIA_PM25.md](METODOLOGIA_PM25.md) senza aprire una richiesta di modifica. Conserva nel registro l'esito di una decisione significativa e un rimando alla fonte tecnica quando esiste.
