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

## Consultazione rapida

- Parti da [STATO.md](STATO.md) per sapere quali attività sono aperte e da [RICHIESTE.md](RICHIESTE.md) per controllare le approvazioni. [REGISTRO.md](REGISTRO.md) riporta le modifiche significative.
- Per la teoria, usa [MAPPA_DISPENSA.md](MAPPA_DISPENSA.md) per trovare pagina, capitolo, unità e fonte. Il [README della dispensa](../lecture-notes/README.md) descrive anteprime, compilazione, verifiche e migrazione delle annotazioni PDF.
- Per il progetto, usa [METODOLOGIA_PM25.md](METODOLOGIA_PM25.md) per arrivare al modulo, alla sezione della relazione o al JSON pertinente. I comandi per riprodurre le tappe sono nel [README del progetto](../pm25-pechino/README.md).
- I collegamenti a percorsi esclusi da Git si aprono nel workspace locale. Per consultare da ChatGPT una parte locale, usa un passaggio autorizzato indicando capitolo, sezione e unità. Le [istruzioni del tutor](../ISTRUZIONI_CHATGPT.md) descrivono come usare i riferimenti.

## Dallo studio alla modifica

1. Scegli un concetto della dispensa o una domanda sul progetto. Discutine con ChatGPT, usando i percorsi e i risultati come evidenza.
2. Se emerge una modifica, chiedi a ChatGPT una richiesta autosufficiente con il modello in [RICHIESTE.md](RICHIESTE.md). Decidi se approvarla e trasmetti a Codex la richiesta con il perimetro approvato.
3. Codex modifica le parti richieste, verifica il risultato e aggiorna i riferimenti, lo stato della richiesta e il registro pertinente.
4. Dopo la sincronizzazione autorizzata, chiedi a ChatGPT di rileggere i documenti aggiornati sul branch di riferimento. È sufficiente passare l'ID della richiesta oppure il riferimento alla sezione che stai studiando.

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
4. Crea un progetto ChatGPT, per esempio **Esame di Machine Learning**. Dal menu **⋯ → Impostazioni del progetto → Istruzioni**, incolla il contenuto di [ISTRUZIONI_CHATGPT.md](../ISTRUZIONI_CHATGPT.md) e sostituisci `OWNER/REPO` con il nome effettivo. In una chat del progetto usa GitHub dal menu **+** oppure richiamalo per nome. La disponibilità può variare in base al piano e al tipo di chat. Se è disponibile solo in Deep Research, usa GitHub come fonte in quella modalità. [Progetti in ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) · [Disponibilità di GitHub](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt)
5. Invia il prompt seguente e controlla che ChatGPT citi file effettivamente recuperati. GitHub viene consultato su richiesta. Per riprendere il lavoro dopo un push autorizzato, chiedi di leggere di nuovo lo stato o la richiesta interessata. [Accesso ai contenuti GitHub](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt)

> Usa GitHub per leggere `contesto/README.md` e `contesto/STATO.md` in `OWNER/REPO`, branch `main`. Dimmi quali file hai effettivamente letto, poi indicami da quale sezione della dispensa partire per capire come si costruisce il target PM₂.₅ a sei ore. Collega la sezione al modulo del progetto.
