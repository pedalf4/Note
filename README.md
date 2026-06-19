# Note — Gmail Organizer

Script per riorganizzare automaticamente la inbox di un account Gmail (es. `pedalf4@gmail.com`)
applicando regole configurabili: etichettatura per mittente/dominio/parole chiave, archiviazione
automatica di promozioni vecchie, raggruppamento newsletter, ecc.

## Setup

1. **Crea credenziali OAuth** nella [Google Cloud Console](https://console.cloud.google.com/apis/credentials):
   - Abilita la **Gmail API** per il progetto.
   - Crea un client OAuth di tipo "Desktop app".
   - Scarica il file JSON e salvalo come `credentials.json` nella root del progetto
     (il file è ignorato da git, non verrà mai committato).

2. **Installa le dipendenze**:

   ```bash
   pip install -r requirements.txt
   ```

3. **Copia e personalizza le regole**:

   ```bash
   cp config.example.yaml config.yaml
   ```

   Modifica `config.yaml` definendo le query Gmail e le azioni desiderate (vedi commenti nel file).

## Uso

Prima esecuzione in modalità anteprima (nessuna modifica viene applicata):

```bash
python gmail_organizer.py --dry-run
```

Al primo avvio si aprirà il browser per autorizzare l'app sull'account Gmail; il token viene
salvato in `token.json` per le esecuzioni successive.

Quando i risultati dell'anteprima sono corretti, applica le regole:

```bash
python gmail_organizer.py
```

## Note

- Le azioni disponibili per regola sono `add_labels`, `remove_labels`, `archive` (rimuove
  l'etichetta INBOX) e `mark_read` (rimuove l'etichetta UNREAD).
- Le query usano la sintassi di ricerca nativa di Gmail, quindi puoi testarle prima direttamente
  nella barra di ricerca di Gmail.
- `credentials.json` e `token.json` contengono dati sensibili e non vengono mai committati nel
  repository.
