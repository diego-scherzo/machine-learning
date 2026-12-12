# Stato dello studio e dello sviluppo

Aggiornato il 12 dicembre 2026.

| Area | Stato rilevato | Riferimento |
| --- | --- | --- |
| Progetto | Pipeline con persistenza, Ridge e boosting. Risultati di validazione, test, sensibilità e diagnostica disponibili. Relazioni compatta ed estesa presenti in locale. | [Metodologia e risultati](METODOLOGIA_PM25.md) |
| Dispensa | Volume locale di 301 pagine, 15 capitoli e 76 sezioni, con le lezioni 16–18 nello stesso capitolo. Sorgenti e manifest disponibili per interventi puntuali. | [Mappa](MAPPA_DISPENSA.md) |
| Studio | Progressi e dubbi personali ancora da comunicare. | Aggiornare qui dopo indicazione dell'utente. |
| Sviluppo | Nessuna modifica tecnica o didattica approvata oltre alla predisposizione del workspace. | [Richieste](RICHIESTE.md) · [Registro](REGISTRO.md) |
| GitHub | Workspace predisposto in locale. Associazione al remoto, primo push e prova di lettura dal progetto ChatGPT in attesa. | [Avvio GitHub](README.md#collegare-github-e-chatgpt) |

## Decisioni operative

- Studio e documenti di coordinamento alla radice e in `contesto/`. Le cartelle esistenti conservano i propri percorsi.
- Il volume si studia in PDF e si modifica nei sorgenti `lecture-notes/lezioni/`. I risultati sperimentali si consultano nei JSON del progetto.
- Le modifiche metodologiche richiedono approvazione. I progressi di studio si registrano quando li comunica l'utente.

## Punti aperti

- Verificare i permessi di condivisione della dispensa e dei componenti di frontespizio, e indicare il repository privato da autorizzare. Per ora ChatGPT avrà la mappa dopo il primo push. Il testo completo e le fonti della dispensa restano locali.
- L'ambiente `pm25-pechino/.venv` punta a un interprete Python gestito che qui non è presente. Prima di rieseguire la pipeline in una futura modifica, ricrea l'ambiente con il comando `uv sync --locked --managed-python` del [README](../pm25-pechino/README.md).
- Alcuni manifest iniziali usano `Slides/` e `Trascrizioni/`, mentre sul disco i nomi sono minuscoli. Windows risolve i riferimenti. Una compilazione da verificare su filesystem case-sensitive potrebbe richiedere un allineamento dei percorsi.
- Il singolo file `lecture-notes/ML_L15/slide/07.tex` è una variante quasi identica all'unità in `lecture-notes/lezioni/ML_L15/slide/07.tex`, percorso usato dal volume. Estratti, anteprime e PDF archiviati sono derivati da consultare per recuperi o verifiche.
- Domande metodologiche da discutere durante lo studio. Quali ingressi sono disponibili in tempo reale? Come cambia l'errore con una scelta diversa dei lag? Come interpretare MAE e RMSE quando variano in direzioni opposte? La [guida al progetto](METODOLOGIA_PM25.md#limiti-e-domande-da-discutere) distingue evidenza e approfondimenti.

## Prossimi passi

1. Per partire dallo studio, scegliere una sezione della dispensa o un passaggio della pipeline e comunicarlo a ChatGPT.
2. Per abilitare la consultazione dal repository, seguire [la procedura](README.md#collegare-github-e-chatgpt) dopo aver deciso il perimetro di condivisione.
3. Quando nasce una modifica, registrare la proposta in [RICHIESTE.md](RICHIESTE.md) e aggiornarne lo stato quando viene presa una decisione.
