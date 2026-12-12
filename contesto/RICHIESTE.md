# Richieste di modifica

| ID | Oggetto | Motivazione | File o sezioni | Risultato atteso | Stato |
| --- | --- | --- | --- | --- | --- |
| ML-001 | Predisposizione locale per l'esame | Collegare lo studio della dispensa al progetto e trasferire a Codex richieste circoscritte | `AGENTS.md`, `.gitignore`, `ISTRUZIONI_CHATGPT.md`, `contesto/`, Git locale | Contesto consultabile, unità della dispensa rintracciabili, perimetro Git verificato | completata |

Usa il prossimo ID libero. Gli stati ammessi sono `proposta`, `approvata`, `in lavorazione`, `completata` e `respinta`. Una proposta discussa resta tale fino all'approvazione esplicita. Per ogni modifica approvata annota data e perimetro. Marca la richiesta come completata dopo l'implementazione e la verifica, indicando l'esito e il commit se disponibile. Registra eventuali limitazioni.

## Modello da trasmettere a Codex

```markdown
### ML-___ · Oggetto della modifica

- Stato — proposta
- Motivazione — problema riscontrato e riferimenti che lo documentano.
- File o sezioni — percorsi, capitolo, unità LaTeX, funzione o output pertinente.
- Perimetro — intervento richiesto e dipendenze da controllare.
- Risultato atteso — esito osservabile.
- Verifiche — come controllare correttezza, coerenza e riproducibilità.
- Approvazione — data e perimetro approvato, dopo conferma dell'utente.
- Esito — verifiche svolte, limitazioni e commit o voce di registro, a lavoro concluso.
```
