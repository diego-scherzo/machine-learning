# Registro delle modifiche significative

## 12 dicembre 2026 · ML-002

Integrata la memoria del progetto **MACHINE LEARNING** nei Markdown esistenti per dare continuità a più conversazioni. Le decisioni passano a Codex tramite una scheda breve, con evidenze e approvazione esplicita se serve implementare. Il ritorno verso ChatGPT avviene leggendo i documenti pertinenti dal repository privato dopo un push autorizzato. Registrate le preferenze dichiarate e i precedenti verificabili. [Richieste](RICHIESTE.md) · [Protocollo](README.md#aggiornare-la-memoria-nei-due-sensi)

## 12 dicembre 2026 · ML-001

Creati contesto di studio, guida metodologica, mappa della dispensa, stato, richieste e istruzioni per ChatGPT. Impostato Git alla radice per mantenere nello stesso repository il contesto e il progetto, con esclusioni per fonti e derivati didattici, artefatti locali e dati ricaricabili. I numeri della guida provengono dai JSON preesistenti. L'inventario è in [STATO.md](STATO.md). Commit locale `2f9821e`.

## Riferimenti allo stato precedente

- **Dispensa, lettura continua.** Le rielaborazioni sono state unite in sezioni tematiche per facilitare la lettura del volume. Il confronto con l'edizione precedente ha permesso di recuperare spiegazioni, condizioni ed esempi persi durante la revisione. Restano disponibili le unità sorgente e le associazioni con le trascrizioni per il riscontro puntuale. [Verifica editoriale locale](../lecture-notes/lezioni/verifica-volume.md#verifiche-delle-edizioni-precedenti) · [Regole editoriali](../lecture-notes/AGENTS.md)
- **Dispensa, aggiornamento del PDF.** Il comando `libro` trasferisce i segni testuali al nuovo impaginato. Quando un passaggio riscritto rende ambiguo il trasferimento, conserva il PDF annotato e segnala il punto da verificare. La lezione 18 è stata integrata in § 15.7 dallo stesso notebook di L16–17. Gli approfondimenti sulla validazione usano gli output salvati e dichiarano l'esempio ipotetico. [Annotazioni](../lecture-notes/README.md#studiare-e-annotare-in-vs-code) · [Verifica dell'aggiornamento L18](../lecture-notes/lezioni/verifica-volume.md#aggiornamento-con-la-lezione-18)
- **PM₂.₅, scelte sperimentali.** Le ragioni documentate per orizzonte, ordine temporale, confronto appaiato e modelli sono raccolte nella [guida metodologica](METODOLOGIA_PM25.md), che rimanda alla [relazione estesa](../pm25-pechino/reports/report.md) e ai risultati. Le domande ancora aperte restano nella guida e nello stato.

Questi riferimenti vengono dagli artefatti verificati, dalla cronologia Git disponibile e dalle indicazioni dell'utente nella conversazione corrente. Le conversazioni precedenti alla configurazione del workspace non erano disponibili come fonti verificabili. Gli artefatti attestano i risultati e le scelte che documentano. Eventuali motivazioni o approvazioni ulteriori richiedono una fonte.

Per una nuova voce registra data, ID se presente, decisione o modifica, motivazione, riscontri, effetti e commit quando disponibile. Se una decisione supera una voce precedente, cita il riferimento precedente e aggiorna il solo documento che descrive lo stato corrente.
