# Stato dello studio e dello sviluppo

Aggiornato il 17 dicembre 2026.

| Area | Stato rilevato | Riferimento |
| --- | --- | --- |
| Progetto | Pipeline con persistenza, Ridge, Random Forest (ML-021) e boosting. I tre PDF includono ricerca degli iperparametri, residui, confronto tra periodi (ML-009, ML-010) e profilo dei dati con ABT, autocorrelazione, correlazione tra ingressi e valori anomali (ML-012). I tre documenti seguono la stessa scaletta in dodici passi, con ogni risultato mostrato una sola volta (ML-020): la compatta ha 19 pagine e 10 figure, l'estesa 55 pagine e 27 figure, il copione 54 pagine (ML-022, con importanza per permutazione in estesa e copione). Aperto: il vademecum indica circa 10 pagine per la relazione e circa 15 minuti per la presentazione. | [Metodologia e risultati](METODOLOGIA_PM25.md) · [Copione orale](../pm25-pechino/reports/discorso.pdf) · [Registro ML-007](REGISTRO.md#15-dicembre-2026--ml-007) |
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
| Progetto | Mantenere `pm25-pechino/` autonomo e dedicato al progetto universitario. Le decisioni metodologiche importanti vanno motivate e approvate prima dell'implementazione. |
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
