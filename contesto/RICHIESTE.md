# Richieste di modifica

| ID | Oggetto | Motivazione | File o sezioni | Risultato atteso | Stato |
| --- | --- | --- | --- | --- | --- |
| ML-001 | Predisposizione locale per l'esame | Collegare lo studio della dispensa al progetto e trasferire a Codex richieste circoscritte | `AGENTS.md`, `.gitignore`, `ISTRUZIONI_CHATGPT.md`, `contesto/`, Git locale | Contesto consultabile, unità della dispensa rintracciabili, perimetro Git verificato | completata |
| ML-002 | Memoria comune per MACHINE LEARNING | Riprendere decisioni, preferenze e lavoro verificato da più conversazioni | `AGENTS.md`, `ISTRUZIONI_CHATGPT.md`, Markdown in `contesto/` | Indice consultabile e passaggio bidirezionale senza trascrizioni. [Esito locale](REGISTRO.md#12-dicembre-2026--ml-002) | completata |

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
