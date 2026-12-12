# Libro di Machine Learning

## Ambito e fonti

- Rispondi normalmente in italiano, in modo chiaro, preciso e pratico. Dai prima il risultato e documenta le verifiche effettivamente svolte.
- Lavora sulle lezioni autorizzate. I PDF originali risiedono in Slides/ e le eventuali trascrizioni in Trascrizioni/. Conservali integri. Il manifest lezione.json associa la lezione alle fonti e ai ritagli. Un PDF senza trascrizione è un caso previsto.
- Prima di redigere, usa estrai e prepara, poi confronta il testo estratto con tutte le pagine originali. Il testo PDF può presentare ligature, sillabazioni, apici e ordine di lettura errati. Leggi anche il testo integrato nelle figure.
- Leggi la trascrizione per intero, anche quando le proposte lessicali individuano corrispondenze. Registra i blocchi verificati in associazioni.json con l'impronta SHA-256 della fonte. Associa ogni passaggio disciplinare alla sezione più adatta e motiva in blocchi_esclusi le omissioni di servizio.

## Redazione del libro

- Ometti frontespizi, loghi, indici delle slide, divisori, saluti, riferimenti al programma, all'esame e all'organizzazione del corso. Registra in slide_omesse i numeri delle slide interamente di servizio. Una definizione, un esempio o un'introduzione alla materia va conservata anche se si trova su una slide iniziale o mista.
- In ogni capitolo.tex scrivi l'apertura, le sezioni tematiche, i raccordi e la chiusura. Richiama le trattazioni con \UnitaLibro{numero} nell'ordine del materiale originale. Usa \UnitaLibro*{numero} quando il titolo della sezione basta a orientare la lettura. L'indice navigabile del volume segue i capitoli e le sezioni tematiche.
- Mantieni un file LaTeX per ogni unità di fonte inclusa. Al suo interno \TitoloSlide e l'ambiente traduzione documentano la fonte e compaiono con genera --slide. Dopo \end{traduzione} scrivi la trattazione destinata al libro.
- Integra nel discorso definizioni, formule, significato dei simboli, condizioni, esempi, passaggi svolti e chiavi di lettura delle figure. Nel libro, presenta il contenuto di slide e trascrizioni in un'unica spiegazione continua, senza i relativi riquadri.
- Quando esiste una trascrizione, usa trascrizione_principale e aggiorna le associazioni verificate. Mantieni ragionamenti, esempi, numeri, eccezioni e qualificazioni nella trattazione. La vista per fonte conserva la possibilità di consultare il testo trascritto accanto alla spiegazione. Se occorre rettificare una notazione o un risultato della fonte, spiega la correzione nel punto in cui serve.
- In assenza di trascrizione, sviluppa la trattazione a partire dalla slide. Definisci i simboli e giustifica i passaggi matematici necessari. Aggiungi domande di verifica solo su richiesta.
- Per un notebook, mantieni l'ordine delle celle e inserisci integralmente ogni cella di codice con i suoi commenti, nel punto in cui serve. Spiega per ciascuna gli ingressi, le operazioni, i risultati e il legame con le celle precedenti. Chiarisci nel testo eventuali errori o limiti del codice originale. Verifica che ogni cella di codice compaia una volta nel PDF.
- Riproduci gli elementi visivi pertinenti una sola volta, con assi, legende, denominazioni e valori leggibili. Integra la traduzione delle etichette nel testo o nella didascalia. Mantieni una sola rappresentazione di una tabella quando la copia originale e quella tradotta riportano gli stessi dati.
- Scrivi per chi incontra l'argomento per la prima volta. Parti dal caso o dalla domanda che motiva il concetto, spiega come funziona e mostra come interpretare il risultato. Introduci termini e simboli quando servono. Una definizione deve aiutare a capire un passaggio, un esempio o una conseguenza.
- Alla prima introduzione di un argomento, chiarisci da quale problema nasce e perché serve proprio in quel punto. Riprendi il passaggio precedente quando spiega il legame. Inquadra poi l'argomento nel Machine Learning mostrando che cosa permette di capire, fare o decidere nella fase pertinente, come esplorare i dati, addestrare un modello o interpretare una previsione.
- Applica la stessa gerarchia nelle lezioni con e senza trascrizione. Collega il problema al concetto teorico con una breve apertura. Usa sottotitoli per calcoli, grafici e condizioni. Introduci gli esempi nel discorso e spiega quale principio illustrano. Dai spazio soprattutto al concetto, alle condizioni di validità e all'uso nel modello.
- Quando semplifichi un testo già redatto, confronta ogni sezione con la versione precedente. Conserva i contenuti disciplinari, compresi esempi, passaggi intermedi, condizioni e istruzioni per leggere grafici e schemi. Se un passaggio manca, reinseriscilo nel punto in cui serve e applica le stesse regole di spiegazione e impaginazione.
- Vai a capo quando cambia il passaggio del ragionamento e dedica ogni paragrafo a un'idea. Usa elenchi numerati per operazioni in sequenza e punti elenco per casi paralleli. Spiega in ogni voce il legame con ciò che precede, il motivo o la conseguenza. Dividi i passaggi di calcolo e spiega come leggere il numero ottenuto.
- Usa il grassetto per i concetti che introduci e per brevi etichette che facilitano la lettura degli elenchi. Usa il corsivo per il termine tecnico originale e le etichette originali di grafici o interfacce. Riserva la sottolineatura a brevi condizioni che cambiano la validità di un risultato o il modo di interpretarlo. Evita enfasi sovrapposte e frasi intere evidenziate.
- Usa fonti primarie per gli approfondimenti specifici e cita con link o DOI in prossimità del testo.
- Inserisci immagini, grafici, schemi ed eventuali formule della fonte nel punto in cui aiutano a seguire il ragionamento. Conserva assi, scale e legende. Ritaglia il PDF con le coordinate del manifest per mantenere vettori e risoluzione nativa. Per formule incorporate, conserva la fonte quando serve, ricomponile in LaTeX e controlla a vista tutti i simboli.

## Composizione e modifiche

- Mantieni codice, fonti, estratti, contenuti, istruzioni, template e PDF finali nelle rispettive directory. Definisci stile, font, colori, margini, numerazione, box e didascalie nel template centrale. Le dimensioni delle singole illustrazioni possono essere scelte in base alla leggibilità.
- Lavora sui sorgenti delle parti richieste. Usa genera per le anteprime. Pubblica ogni nuova lezione dentro output/pdf/Machine_Learning.pdf tramite libro, includendo tutte le lezioni già approvate. Il volume è l'unico PDF finale e usa un indice generale condiviso.
- Durante lo studio, il PDF pubblicato può contenere sottolineature ed evidenziazioni dell'utente. Per aggiornarlo usa libro, che trasferisce sul testo corretto le annotazioni salvate in VS Code. Se il trasferimento segnala un dubbio, conserva il PDF annotato e verifica il passaggio prima di ripubblicare.
- Automatizza estrazione, preparazione, compilazione e diagnostica. La redazione assistita si svolge in Codex sui file LaTeX, con revisione scientifica e controllo delle fonti. Conserva i sorgenti editoriali anche quando gli estratti rigenerabili sono disponibili.

## Verifica prima della consegna

- Controlla le unità di fonte incluse e omesse, la copertura disciplinare della trascrizione, l'ordine, le figure e i rimandi. Nel volume verifica la continuità dei capitoli, l'assenza dei riquadri delle fonti e la corrispondenza tra pagine stampate nell'indice e destinazioni.
- Rileggi ciascun capitolo dall'inizio alla fine. Verifica che il testo introduca i concetti nel loro contesto, definisca la notazione prima di usarla, spieghi i passaggi e permetta di leggere le figure e rifare i calcoli. Usa eventuali rimandi per collegare le trattazioni.
- Ricalcola gli esempi numerici, verifica definizioni, dimensioni e unità, e distingui le ipotesi didattiche dai risultati documentati.
- Compila il PDF e usa verifica per preparare il rapporto e le immagini di ogni pagina. Controlla le pagine renderizzate a dimensione adatta alla lettura. Verifica intestazioni, aperture e chiusure, matematica, didascalie, salti di pagina, indice e leggibilità delle figure. Correggi le criticità e ripeti compilazione e verifica prima della consegna.
- Registra le verifiche editoriali e le decisioni approvate. Aggiorna queste regole quando una correzione approvata è rilevante per le lezioni successive.
