# Esame di Machine Learning

Lo studio parte dalle basi e procede in parallelo su teoria e progetto. L'obiettivo è saper spiegare ogni passaggio matematico e statistico, ricostruire gli esperimenti e motivare le scelte durante la discussione di gruppo. Il vademecum locale richiede di saper discutere qualsiasi parte del lavoro, consegnare codice riproducibile e una relazione autosufficiente di circa dieci pagine, e dichiarare l'uso dell'IA. [Vademecum, §§ 5–7](../project/istructions/Vademecum_Machine_Learning_2026-2027.pdf)

## Dove trovare i materiali

| Percorso dalla radice | Contenuto |
| --- | --- |
| [`lecture-notes/slides/`](../lecture-notes/slides/) e [`lecture-notes/trascrizioni/`](../lecture-notes/trascrizioni/) | Slide, notebook e trascrizioni disponibili. Gli originali e le rielaborazioni già presenti restano consultabili in locale. |
| [`project/`](../project/) | Materiale integrativo dell'esame. `istructions/` contiene vademecum e catalogo dei dataset, `project-exemple/` l'esempio di progetto. |
| [`lecture-notes/lezioni/`](../lecture-notes/lezioni/) | Sorgenti LaTeX autorevoli della dispensa. Ogni capitolo ha un manifest `lezione.json`, un `capitolo.tex` e unità `slide/NN.tex`. |
| [`lecture-notes/output/pdf/Machine_Learning.pdf`](../lecture-notes/output/pdf/Machine_Learning.pdf) | Volume di studio locale di 301 pagine, ricomposto con Python, PyMuPDF e LuaLaTeX. `dispensa/` e `template/` contengono il generatore e lo stile. |
| [`pm25-pechino/`](../pm25-pechino/README.md) | Regressione a sei ore per il PM₂.₅ delle stazioni di Pechino. Python 3.13, uv, pandas, NumPy e scikit-learn per l'analisi, Matplotlib e fpdf2 per i grafici e la relazione. |
| [`pm25-pechino/data/raw/`](../pm25-pechino/data/raw/) | ZIP delle misure orarie, verificato e recuperabile da UCI. |
| [`pm25-pechino/outputs/`](../pm25-pechino/outputs/) | JSON con metriche e controlli, grafici e tabelle generati. I JSON sono il riferimento per i numeri degli esperimenti già eseguiti. |
| [`pm25-pechino/reports/`](../pm25-pechino/reports/) | Due edizioni della relazione, ciascuna con sorgente Markdown e PDF per la lettura. Entrambe usano gli stessi risultati. |
| [`contesto/`](./) | Indici, stato dello studio e dello sviluppo, richieste e registro. |

## Memoria condivisa

I Markdown di `contesto/` sono la memoria persistente comune a Codex e alle conversazioni del progetto ChatGPT **MACHINE LEARNING**. Conservano ciò che serve a riprendere il lavoro. Per una domanda precisa apri il riferimento corrispondente. Usa questo indice quando ti serve orientamento generale.

| Domanda | Dove leggere o aggiornare |
| --- | --- |
| A che punto siamo? Quali preferenze, vincoli e dubbi sono ancora rilevanti? | [STATO.md](STATO.md) |
| Quale richiesta è in discussione? È stata approvata, con quale perimetro e con quale esito? | [RICHIESTE.md](RICHIESTE.md), cercando l'ID |
| Che cosa è cambiato? Perché è stata presa una decisione? Come è stato risolto un problema? | [REGISTRO.md](REGISTRO.md), cercando l'ID o l'argomento |
| Dove si trova un concetto nella dispensa? Quale unità o fonte va consultata? | [MAPPA_DISPENSA.md](MAPPA_DISPENSA.md), cercando la sezione |
| Come funziona una scelta del PM₂.₅? Quali erano motivazione, evidenza e limiti? | [METODOLOGIA_PM25.md](METODOLOGIA_PM25.md), poi il solo passaggio pertinente di codice, relazione o output |

Conserva una sola descrizione per ogni fatto e usa rimandi tra i documenti. Distingui dichiarazioni e approvazioni dell'utente, evidenze tecniche e ipotesi. La memoria raccoglie sintesi, riferimenti e decisioni utili. I verbali completi, le conversazioni, i log, i dati personali superflui e i contenuti riservati restano fuori. Se una fonte storica manca, registra il limite solo quando incide sul lavoro.

I collegamenti a percorsi esclusi da Git si aprono nel workspace locale. Per discutere in ChatGPT una parte locale, fornisci il solo passaggio autorizzato indicando sezione e fonte. Per le procedure operative consulta il [README della dispensa](../lecture-notes/README.md) o il [README del progetto](../pm25-pechino/README.md).

## Aggiornare la memoria nei due sensi

1. **Da ChatGPT a Codex.** Se una conversazione di studio produce una proposta, una decisione, una preferenza durevole o un dubbio importante, chiedi a ChatGPT una scheda con il [modello di passaggio](RICHIESTE.md#modello-da-trasmettere-a-codex). Conferma esplicitamente le modifiche che vuoi eseguire e passa a Codex la sola scheda. Una proposta può essere registrata anche prima dell'approvazione.
2. **In Codex.** Collega la scheda alla voce esistente oppure assegna l'ID al momento della registrazione. Aggiorna la richiesta e il documento pertinente. Per una modifica approvata implementa il perimetro confermato, verifica l'esito e registra motivazione, risultato e fonti. Per una nota che richiede solo memoria aggiorna lo stato, il registro o il riferimento tecnico, secondo il contenuto.
3. **Da Codex a ChatGPT.** Dopo un push autorizzato sul branch di riferimento, ogni conversazione di **MACHINE LEARNING** può chiedere a GitHub la versione aggiornata dei file. Per riprendere un tema è sufficiente il suo ID, titolo o numero di sezione. Verifica il riferimento letto se una risposta dipende dalla revisione più recente.

## Confini del repository

Git è alla radice del workspace. Il primo perimetro comprende la guida allo studio, il codice, le dipendenze dichiarate, i sorgenti Markdown delle relazioni e i risultati consultabili del progetto, oltre alla pipeline editoriale. La dispensa integrale resta locale in attesa di verificare i diritti sul testo derivato, sui ritagli delle slide e sul codice del corso incorporati nel volume. La [mappa](MAPPA_DISPENSA.md) permette già di identificarne tutte le sezioni. Anche frontespizio nominativo, logo e PDF delle relazioni restano locali in attesa di verifica. Il [file delle esclusioni](../.gitignore) indica i percorsi esatti.

Quando è confermato il permesso di condividere una parte della dispensa, restringi le esclusioni ai percorsi che devono restare locali e aggiungi i sorgenti già esistenti di quella parte. L'accesso a testo, originali, figure e PDF va verificato per ogni tipo di materiale. La mappa deve indicare quali riferimenti sono disponibili nel repository. Per consultare il libro attraverso il connettore, privilegia i sorgenti testuali autorizzati.

## Collegare GitHub e ChatGPT

1. Da GitHub crea un repository vuoto con visibilità **Private**, per esempio `esame-machine-learning`. Lascia disattivate le opzioni per inizializzarlo con README, licenza o gitignore. Se disponi già di un repository dedicato, controlla prima visibilità, contenuto e cronologia. [Guida GitHub per importare un repository locale](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
2. Da PowerShell, nella radice di questo workspace, controlla l'elenco dei file versionati e il commit. Quando il perimetro è verificato e il push è autorizzato, sostituisci `OWNER/REPO` con il percorso privato effettivo. Il comando `remote add` vale alla prima associazione.

   ```powershell
   git status --short --branch
   git ls-files
   git log -1 --oneline
   git remote add origin https://github.com/OWNER/REPO.git
   git remote -v
   git push -u origin main
   ```

3. In ChatGPT apri **Impostazioni → Plugin** (o **App**, secondo l'interfaccia) e cerca **GitHub**. Seleziona **Connetti**, accedi all'account GitHub corretto e autorizza l'app ChatGPT sul solo repository dell'esame. [Collegare GitHub a ChatGPT](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt)
4. Apri **MACHINE LEARNING**. Dal menu **⋯ → Impostazioni del progetto → Istruzioni**, incolla il contenuto di [ISTRUZIONI_CHATGPT.md](../ISTRUZIONI_CHATGPT.md) e sostituisci `OWNER/REPO` con il nome effettivo. Le istruzioni si applicano alle conversazioni nel progetto. Per includere una chat già esistente, usa **Sposta nel progetto** se disponibile. [Progetti in ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt)
5. In una chat del progetto scegli **GitHub** dal menu **+** o richiamalo per nome. Se GitHub è disponibile solo in Deep Research, selezionalo come fonte in quella modalità. Controlla che la risposta citi file effettivamente recuperati. GitHub legge il repository su richiesta. Dopo un push, chiedi di recuperare di nuovo il file pertinente. [Accesso ai contenuti GitHub](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt)

> In `OWNER/REPO`, branch `main`, usa GitHub per leggere `contesto/README.md` e `contesto/STATO.md`. Dimmi quali file hai letto e qual è lo stato attuale. Apri poi la voce ML-002 nel registro e spiegami in una frase come riportare a Codex una decisione presa in questa chat.
