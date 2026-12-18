# Stato dello studio e dello sviluppo

Aggiornato il 18 dicembre 2026.

| Area | Stato rilevato | Riferimento |
| --- | --- | --- |
| Progetto | Pipeline con persistenza, Ridge, Random Forest (ML-021), boosting, k-NN pesato, regressione logistica per i superamenti e PCA delle stazioni (ML-028), le cui prime due componenti sono l'ingresso di rete di tutti i modelli (ML-032). I tre PDF includono ricerca degli iperparametri, residui, confronto tra periodi, profilo dei dati e simulazione retrospettiva delle segnalazioni con livelli scelti mediante F1 sui blocchi di validazione (ML-029). I testi sono stati armonizzati in ML-030. I documenti seguono dodici passi (ML-020) e hanno indice cliccabile e capitoli su pagine nuove (ML-025). Compatta 36 pagine e 13 figure, estesa 66 pagine e 31 figure, copione 63 pagine e 31 figure (ML-033: DQR, target ed esplorazione approfonditi). Aperto: il vademecum indica circa 10 pagine per la relazione e circa 15 minuti per la presentazione. | [Metodologia e risultati](METODOLOGIA_PM25.md) · [Relazione estesa](../pm25-pechino/reports/relazione_estesa.pdf) · [Copione orale](../pm25-pechino/reports/discorso.pdf) |
| Dispensa | Volume locale di 301 pagine, 15 capitoli e 76 sezioni, con le lezioni 16–18 nello stesso capitolo. Sorgenti e manifest disponibili per interventi puntuali. | [Mappa](MAPPA_DISPENSA.md) |
| Studio | Progressi e dubbi personali ancora da comunicare. | Aggiornare qui dopo indicazione dell'utente. |
| Sviluppo | Flusso locale e memoria condivisa predisposti. Valutazione per la consegna completata. Correzioni di ML-008 applicate alla relazione compatta. | [Richieste](RICHIESTE.md) · [Registro](REGISTRO.md) |
| ChatGPT e GitHub | L'utente ha creato il progetto **MACHINE LEARNING**. Il remoto `origin` è collegato. Resta da confermare la prova di lettura da una chat del progetto. | [Configurazione](README.md#collegare-github-e-chatgpt) |

## Preferenze confermate

Preferenze espresse nelle richieste Codex del 12 dicembre 2026. La [scheda di passaggio](RICHIESTE.md#modello-da-trasmettere-a-codex) permette di aggiornarle se l'utente ne conferma altre.

| Ambito | Preferenza e motivazione |
| --- | --- |
| Studio | Partire dalle basi e studiare teoria e pratica in parallelo, per saper spiegare e valutare autonomamente le scelte. ChatGPT fa da tutor, Codex attua il lavoro tecnico. I progressi di studio si registrano quando li comunica l'utente. |
| Dispensa | Studiare dal volume unico, correggere singoli paragrafi o capitoli preservando la coerenza e distinguere materiale del corso e approfondimenti. I sorgenti in `lecture-notes/lezioni/` permettono interventi puntuali. |
| Progetto | Mantenere `pm25-pechino/` autonomo e dedicato al progetto universitario. Integrare le migliorie motivate nella tappa pertinente. La nuova regola del progetto richiede approvazione preventiva per cambiamenti a scelte o risultati consolidati, confine del test o push. |
| Coordinamento | Usare conversazioni distinte per materia, progetto, coordinamento e approfondimenti. Conservare decisioni, ragioni e riferimenti nei Markdown esistenti, così da trasferire solo il contesto necessario tra le chat e Codex. |
| Integrazioni | Ogni aggiunta a codice, testi e relazioni va inserita nella tappa dell'analisi a cui appartiene, non in coda nell'ordine delle richieste (16 dicembre 2026). La [regola del progetto](../pm25-pechino/AGENTS.md) dice come. |

## Punti aperti

- Verificare i permessi di condivisione della dispensa e dei componenti di frontespizio, e indicare il repository privato da autorizzare. Per ora ChatGPT avrà la mappa dopo il primo push. Il testo completo e le fonti della dispensa restano locali.
- L'ambiente `pm25-pechino/.venv` funziona: il 15 dicembre ha eseguito l'intera pipeline.
- `config.toml` è versionato, il logo resta locale. Restano da confermare le motivazioni aggiunte con ML-008 e l'approvazione del docente per dataset e proposta.
- Alcuni manifest iniziali usano `Slides/` e `Trascrizioni/`, mentre sul disco i nomi sono minuscoli. Windows risolve i riferimenti. Una compilazione da verificare su filesystem case-sensitive potrebbe richiedere un allineamento dei percorsi.
- Il singolo file `lecture-notes/ML_L15/slide/07.tex` è una variante quasi identica all'unità in `lecture-notes/lezioni/ML_L15/slide/07.tex`, percorso usato dal volume. Estratti, anteprime e PDF archiviati sono derivati da consultare per recuperi o verifiche.
- Domande metodologiche da discutere durante lo studio. Quali ingressi sono disponibili in tempo reale? Come cambia l'errore con una scelta diversa dei lag? Come interpretare MAE e RMSE quando variano in direzioni opposte? La [guida al progetto](METODOLOGIA_PM25.md#limiti-e-domande-da-discutere) distingue evidenza e approfondimenti.

Per riprendere le scelte pregresse usa i [riferimenti verificati](REGISTRO.md#riferimenti-allo-stato-precedente). Eventuali motivazioni o approvazioni non documentate restano da confermare.

## Prossimi passi

1. Per partire dallo studio, scegliere una sezione della dispensa o un passaggio della pipeline e comunicarlo a ChatGPT.
2. Per abilitare la consultazione dal repository, seguire [la procedura](README.md#collegare-github-e-chatgpt) dopo aver deciso il perimetro di condivisione.
3. Quando emerge una decisione utile da conservare, passare a Codex la [scheda](RICHIESTE.md#modello-da-trasmettere-a-codex) con l'eventuale approvazione.
