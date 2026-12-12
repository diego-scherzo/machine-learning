# Libro di Machine Learning

Progetto Python e LuaLaTeX per preparare un unico volume di Machine Learning. I capitoli guidano dalla definizione del problema alla preparazione dei dati, ai modelli, alla valutazione e alle reti neurali. Le spiegazioni integrano i contenuti disciplinari delle slide, delle trascrizioni disponibili e dei notebook del corso.

## Avvio

Usa Python 3.11 o successivo e una distribuzione LaTeX con LuaLaTeX nel PATH. Su Windows, da questa cartella in PowerShell:

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m dispensa estrai ML_L1
.\.venv\Scripts\python.exe -m dispensa prepara ML_L1
.\.venv\Scripts\python.exe -m dispensa libro ML_L1 ML_L2 ML_L3 ML_L4 ML_L5 ML_L6 ML_L7 ML_L8 ML_L9_L10 ML_L11 ML_L12 ML_L13 ML_L14 ML_L15 ML_L16_L17
.\.venv\Scripts\python.exe -m dispensa verifica ML_L1 ML_L2 ML_L3 ML_L4 ML_L5 ML_L6 ML_L7 ML_L8 ML_L9_L10 ML_L11 ML_L12 ML_L13 ML_L14 ML_L15 ML_L16_L17
~~~

Su altri sistemi usa .venv/bin/python. Per una distribuzione TeX Live minimale, predisponi i pacchetti fontspec, unicode-math, babel-italian, tex-gyre, lm-math, geometry, microtype, needspace, fancyhdr, hyperref, booktabs, fvextra, psnfss, zapfding, tcolorbox e le relative dipendenze. Per indicare un eseguibile specifico usa --latex con il percorso. In Codex su Windows la sandbox può impedire la risoluzione della distribuzione TinyTeX. Se kpsewhich non risolve i pacchetti, esegui la compilazione in PowerShell fuori dalla sandbox oppure consenti l'esecuzione del comando di compilazione.

Per riusare le dipendenze già scaricate in questa cartella durante il pilota, imposta PYTHONPATH con $env:PYTHONPATH = (Join-Path $PWD '.deps') e usa python nei comandi.

Il PDF finale è output/pdf/Machine_Learning.pdf. Le versioni autonome precedenti si trovano in archivio/pdf-separati/. I log si trovano in build/log/. I sorgenti sono UTF-8.

## Struttura

| Percorso | Contenuto |
| --- | --- |
| Slides/ e Trascrizioni/ | Fonti originali del corso |
| dispensa/ | Estrazione, associazione delle trascrizioni, schede per Codex, compilazione e verifica |
| estratti/ | Testo con coordinate, rendering delle fonti e figure PDF ritagliate, con SHA-256 nel relativo indice |
| lezioni/ | Manifest, manoscritti dei capitoli, trattazioni LaTeX per unità di fonte e associazioni con le trascrizioni |
| istruzioni/ | Traccia per la redazione assistita |
| template/ | Stile LaTeX comune |
| output/pdf/ | Volume unico pubblicato |
| build/ | Schede di redazione, anteprime, log e immagini per la verifica |

## Aggiungere o modificare una lezione

1. Crea lezioni/<ID>/lezione.json con numero di capitolo, titolo, metadati, posizione del PDF, numero di pagine e percorso della trascrizione. Usa null se manca. Elenca in slide_omesse i numeri originali delle slide di servizio e imposta apertura_compatta a true. Se è presente la trascrizione, imposta trascrizione_principale a true.
2. Avvia estrai e apri le immagini delle slide. Per una figura, configura una chiave univoca e i campi pagina e area nel manifest. L'area è in punti PDF e segue [sinistra, alto, destra, basso], con origine in alto a sinistra. Nel JSON di ciascuna slide, immagini e aree_vettoriali aiutano a localizzare la regione. Il ritaglio mantiene le immagini alla risoluzione nativa e i tratti vettoriali dove presenti. Il recupero delle formule include le posizioni dei frammenti testuali e i candidati da controllare visivamente. Per un documento scansionato o per formule rasterizzate, usa il rendering come fonte per trascrivere la notazione in LaTeX e il ritaglio per conservare l'originale. Il programma estrae automaticamente il testo dotato di livello testuale.
3. Usa prepara per creare le schede per Codex in build/redazione/<ID>/. Redigi le unità in lezioni/<ID>/slide/. Conserva \TitoloSlide e l'ambiente traduzione per la vista della singola fonte. La trattazione dopo \end{traduzione} confluisce nel capitolo e integra i contenuti disciplinari della slide e del parlato.
4. Scrivi lezioni/<ID>/capitolo.tex con apertura, sezioni tematiche `\section{Titolo}`, raccordi e chiusura. Nei titoli delle sezioni usa testo semplice. Inserisci le trattazioni con `\UnitaLibro{numero}` nell'ordine delle fonti. Usa `\UnitaLibro*{numero}` per proseguire direttamente sotto il titolo della sezione.
5. Compila con libro e controlla il risultato con verifica. Consulta le immagini e il rapporto in build/verifica/Machine_Learning/. Confronta i contenuti con le fonti e ricontrolla formule, numeri e didascalie dopo le correzioni.

Per intervenire su un paragrafo, modifica il file dell'unità corrispondente. Per esempio, per rivedere la slide 7:

~~~powershell
.\.venv\Scripts\python.exe -m dispensa prepara ML_L1 --slide 7
.\.venv\Scripts\python.exe -m dispensa genera ML_L1 --slide 7
.\.venv\Scripts\python.exe -m dispensa libro ML_L1 ML_L2 ML_L3 ML_L4 ML_L5 ML_L6 ML_L7 ML_L8 ML_L9_L10 ML_L11 ML_L12 ML_L13 ML_L14 ML_L15 ML_L16_L17
~~~

Il secondo comando crea l'anteprima della singola fonte in build/anteprime/ con il numero originale. Esegui genera senza --slide per l'anteprima del capitolo con le sezioni del libro. Il terzo comando ricompone il volume. Estrazione e ritagli vengono aggiornati al cambio della fonte o delle aree. Usa estrai con --forza per ricalcolare manualmente gli estratti.

### Notebook Jupyter

Per una fonte con risultati salvati in un file .ipynb, indica il percorso in `notebook` e associa le celle numerate ai passaggi della trattazione in `gruppi_celle`. Nel conteggio `slide` indica il numero di gruppi. Per ogni grafico, indica la sezione in `pagina` e la posizione originale in `cella` e `output`, contando da 1. Il manifest di ML_L9_L10 mostra un caso completo.

Se la stessa cella conserva più copie di un grafico, elenca le posizioni ripetute in `duplicati` nella voce della figura. L'estrazione verifica che dimensioni e pixel coincidano. Il manifest ML_L11 contiene due casi.

`estrai` recupera il testo, le celle di codice integrali e gli output PNG già salvati senza eseguire il notebook. Le figure del notebook entrano nel PDF come immagini RGB opache, alla risoluzione originale. `prepara` elenca celle, risultati e figure per ciascuna sezione. Inserisci ogni cella di codice con `\CodiceCella{numero}`. La compilazione controlla la presenza e l'ordine delle celle. Spiega ingressi, operazioni e risultati accanto al codice.

### Trascrizioni

Sono supportati testo UTF-8 (.txt o .md), sottotitoli .srt e .vtt, PDF con livello di testo e paragrafi testuali Word (.docx). I paragrafi, le pagine o i cue vengono trasformati in blocchi numerati, con posizione o timecode. prepara propone le corrispondenze lessicali e conserva l'intero elenco dei blocchi in associazioni.proposte.json. I candidati vanno riesaminati in Codex, in particolare quando slide e parlato hanno lingue diverse.

Per salvare la corrispondenza, crea lezioni/<ID>/associazioni.json con la proprietà sha256 della proposta e un oggetto slide. Ogni chiave è il numero della slide e ogni valore è una lista ordinata di ID dei blocchi verificati. Una lista vuota indica che la slide è stata esaminata e non ha blocchi pertinenti. Per esempio:

~~~json
{
  "sha256": "<valore reale da associazioni.proposte.json>",
  "slide": {"2": [2, 3], "3": [4, 5]},
  "blocchi_esclusi": {"1": "Frontespizio della trascrizione."}
}
~~~

In modalità trascrizione_principale, verifica richiede che ogni blocco sia associato a una slide inclusa oppure abbia un motivo in blocchi_esclusi. Per un blocco misto conserva il passaggio disciplinare. Esegui di nuovo prepara dopo il riesame. Se il file originale cambia, il programma segnala che le selezioni devono essere ricontrollate.

Le associazioni verificate permettono di rintracciare i passaggi usati nel capitolo e di consultare il testo della fonte con genera --slide. Per omettere un passaggio di servizio dentro un blocco misto, passaggi_esclusi associa al numero del blocco il testo esatto da omettere e il motivo.

### Libro completo

Quando aggiungi una lezione, includi nella compilazione sia quelle già pubblicate sia quella nuova. Il volume comprende quindici capitoli. Il nono riunisce L9 e L10. I capitoli dal decimo al quattordicesimo corrispondono alle lezioni da L11 a L15. Il quindicesimo integra le esercitazioni L16 e L17 su MNIST e Moons e si chiude con la discussione e le prove di validazione della L18, tratte dallo stesso notebook.

~~~powershell
.\.venv\Scripts\python.exe -m dispensa libro ML_L1 ML_L2 ML_L3 ML_L4 ML_L5 ML_L6 ML_L7 ML_L8 ML_L9_L10 ML_L11 ML_L12 ML_L13 ML_L14 ML_L15 ML_L16_L17
.\.venv\Scripts\python.exe -m dispensa verifica ML_L1 ML_L2 ML_L3 ML_L4 ML_L5 ML_L6 ML_L7 ML_L8 ML_L9_L10 ML_L11 ML_L12 ML_L13 ML_L14 ML_L15 ML_L16_L17
~~~

Il comando ricompone output/pdf/Machine_Learning.pdf con il template comune, un solo indice navigabile e numerazione continua delle pagine. L'ordine deriva dal numero di capitolo nel manifest.

### Studiare e annotare in VS Code

Apri la cartella del progetto in VS Code e leggi direttamente output/pdf/Machine_Learning.pdf. Le impostazioni di questa cartella associano quel file a Cursor PDF. Per sottolineare, seleziona il testo e usa **Underline**. Per evidenziare usa **Highlight**. Salva con **Ctrl+S** e conferma **Save**.

Prima di chiedere a Codex una modifica, salva i segni e indica la sezione o incolla il passaggio da chiarire. Codex aggiorna i sorgenti e pubblica con python -m dispensa libro. Attendi la fine della pubblicazione prima di aggiungere altri segni. Il visualizzatore ricarica lo stesso PDF quando cambia sul disco. Se il testo si è spostato, usa il titolo della sezione o la ricerca per ritrovare il passaggio.

Il comando libro cerca nel nuovo impaginato il testo delle annotazioni salvate. Usa il contesto per distinguere occorrenze ripetute e ricrea sul testo le sottolineature, le evidenziazioni e gli altri segni testuali standard. Quando il testo selezionato è riscritto, la corrispondenza è ambigua oppure il segno è un disegno o una nota indipendente dal testo, il comando conserva il PDF annotato e segnala il punto da verificare. La copia prima dell'ultimo aggiornamento con annotazioni è in build/annotazioni/Machine_Learning-precedente.pdf.

Per l'anteprima di una fonte con una traduzione più lunga del foglio, usa l'opzione [lunga] all'apertura dell'ambiente traduzione.

## Controllo qualità

La compilazione controlla l'ordine delle unità e delle celle di codice, le figure dichiarate, i riferimenti, i glifi e gli sconfinamenti LaTeX. verifica controlla l'indice tematico, l'assenza dei riquadri delle fonti nel libro, le associazioni delle trascrizioni e i ritagli contro la regione originale a 288 dpi. Genera le pagine PNG per l'ispezione. La verifica editoriale confronta testo, simboli, esempi e layout con le fonti.

Per eseguire i test del flusso con fonti sintetiche, usa Python con -m unittest discover -s tests. I test coprono i ritagli vettoriali, la revisione dei blocchi da sottotitoli, l'anteprima di una slide e la composizione di più capitoli. La parte di compilazione richiede LuaLaTeX.
