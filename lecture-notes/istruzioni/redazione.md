# Traccia per la redazione assistita in Codex

Apri la pagina originale, confrontala con il testo estratto e individua titolo, paragrafi, etichette, legende, formule e figure. Controlla le pagine adiacenti per stabilire a quali concetti già trattati fare riferimento.

Elenca in slide_omesse le pagine di servizio prive di contenuto disciplinare, come frontespizi, indici delle slide, divisori, avvisi sul corso e saluti. Togli i riferimenti organizzativi anche dalle pagine miste. Prepara le slide incluse usando i numeri originali, con apertura_compatta impostata a true.

Nel manoscritto capitolo.tex raggruppa le unità in sezioni tematiche, nello stesso ordine delle fonti. Introduci il problema del capitolo, chiarisci che cosa risolve ogni sezione e collega l'ultimo risultato al passo successivo. Richiama ciascuna trattazione con \UnitaLibro{numero}, oppure con \UnitaLibro*{numero} quando il sottotitolo ripeterebbe il titolo della sezione.

Conserva \TitoloSlide{Titolo} e l'ambiente traduzione all'inizio del file dell'unità. Servono alla consultazione per fonte con genera --slide. Dopo \end{traduzione} inizia il testo del libro. Distribuisci definizioni, formule, ipotesi, significato dei simboli, esempi e indicazioni per leggere le figure nel punto del discorso in cui servono. Spiega come si usa ogni elemento e come si interpreta il risultato. Quando un passaggio è già spiegato, collegati alla trattazione pertinente.

Se esiste una trascrizione, imposta trascrizione_principale a true. Usa i passaggi disciplinari associati per costruire la spiegazione del libro, con gli esempi, i dati e le precisazioni pertinenti. Integra dal materiale visivo ciò che serve per capire il concetto. Il testo originale associato è consultabile nell'anteprima della singola fonte.

Per rendere leggibile la trascrizione, conserva l'ordine dei passaggi, separa i paragrafi lunghi al confine fra periodi e usa il grassetto con moderazione. In associazioni.json, impaginazione indica i titoli originali, le formule isolate e i concetti da mettere in evidenza. Un valore nullo in titoli indica che l'intero blocco è un titolo. Un valore testuale indica il titolo esatto all'inizio di un blocco misto. Mantieni le parole, i simboli e gli indicatori degli elenchi della fonte.

Se manca la trascrizione, sviluppa la trattazione dalla slide e conserva relazioni, dati, sigle e grado di certezza dell'originale. Evita titoli duplicati, piè di pagina delle slide e introduzioni generiche. Introduci simboli e ipotesi prima dei risultati. Usa un esempio solo quando rende più chiaro un passaggio.

Usa senza_trattazione solo se il contenuto disciplinare è già spiegato nella trattazione circostante o in una didascalia esplicativa. Aggiungi domande di verifica solo su richiesta. Usa \Paragrafo per articolare la trattazione, \Figura{chiave}{frazione larghezza}{didascalia} per i ritagli originali e \Coppia{chiave}{chiave}{didascalia} quando devono essere letti insieme.

Scrivi pensando a chi vede il concetto per la prima volta. Spiega quale problema risolve, come si passa dai dati al risultato e come si legge il risultato. Collega ogni definizione al passaggio in cui serve. Quando il testo ha già un esempio, riprendilo per rendere concreto il ragionamento. Presenta i simboli prima di usarli e spiega i passaggi del calcolo.

Prima di introdurre un concetto, dai il contesto essenziale per capire perché compare. Riprendi il caso, il problema aperto o il passaggio precedente a cui risponde. Dopo averlo spiegato, chiarisci che cosa cambia nel lavoro di Machine Learning. A seconda dell'argomento, mostra quali dati si possono usare, quale scelta del modello si può motivare, quale verifica si può fare o come si può leggere un risultato.

Applica lo stesso impianto didattico in ogni sezione. Usa \GuidaLettura per partire dal problema concreto. Usa \Paragrafo per calcolo, confronto, verifica o interpretazione. Con \EsempioFonte indica quale caso proviene dalla slide. \Esempio introduce un caso illustrativo nella redazione. Tratta brevemente gli esempi e dedica il testo soprattutto al ragionamento teorico.

Se rivedi un testo già redatto, confrontalo con la versione precedente prima di pubblicare. Verifica che esempi, precisazioni, termini, passaggi di calcolo e indicazioni per leggere le figure siano ancora presenti. Reintegra ogni passaggio disciplinare mancante nella spiegazione a cui appartiene.

Vai a capo quando cambia l'idea. Usa `enumerate` per una sequenza di passaggi e `itemize` per casi o criteri paralleli. Mantieni in prosa i collegamenti che richiedono una spiegazione continua. Ogni voce deve spiegare il proprio ruolo o effetto.

Usa `\textbf` per la prima introduzione di un concetto e per le etichette brevi degli elenchi, `\textit` per il lessico tecnico originale e le etichette riportate dalla fonte, `\underline` per una breve condizione decisiva. Le tre enfasi hanno funzioni distinte. Controlla a vista che aiutino a ritrovare i passaggi durante lo studio.

Leggi l'intero elenco dei blocchi nel file associazioni.proposte.json e il PDF originale. Registra le associazioni verificate e, in blocchi_esclusi, i motivi delle omissioni. Per un blocco misto conserva il passaggio disciplinare. Collega al testo eventuali citazioni e segnala ogni punto illeggibile pertinente.

Mantieni le scritte incorporate nei ritagli, comprese assi e legende. Spiega in italiano le etichette che servono per leggere la figura. Inserisci ciascuna tabella o figura di contenuto una sola volta. Confronta ogni formula con la fonte. Al termine ricomponi il volume con tutte le lezioni già pubblicate e la parte nuova.

Prima di pubblicare, leggi il capitolo compilato. Segui il filo da una sezione alla successiva. Controlla che si possa capire perché nasce ogni argomento, leggere le figure e rifare i calcoli usando la trattazione. Verifica che l'indice riporti i numeri di pagina corretti e che la compilazione del libro escluda i riquadri delle fonti.
