# iri-framework-poc

Proof of Concept del framework IRI (impatto, reversibilità, incertezza), che assegna a ogni azione proposta da un agente AI in un SOC una modalità di autonomia: sola raccomandazione, approvazione preventiva, esecuzione con notifica o esecuzione autonoma. Il framework è descritto nella tesi di laurea per cui il codice è stato scritto.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figure/framework_iri_scuro.svg">
  <img alt="Schema del framework IRI completo" src="figure/framework_iri_chiaro.svg">
</picture>

*Il framework IRI completo.*

## Video

Come funziona il codice, in poco più di tre minuti. Il video non ha audio.

https://github.com/user-attachments/assets/1fa94f2e-f4ea-4adf-b850-e30c3c45d57f

## Contenuto

| File | Che cosa fa |
|---|---|
| `demo.py` | Dimostrazione guidata: mostra regola, tetto, incertezza e simulazione in esecuzione |
| `iri.py` | Regola decisionale e tetto di autonomia di ogni tipo di azione |
| `incertezza.py` | Metodo per stimare l'incertezza a partire dalle evidenze |
| `verifica.py` | Verifica esaustiva delle proprietà della regola e del metodo per l'incertezza |
| `simulazione.py` | Confronto tra politiche su scenari sintetici, analisi di sensibilità e dinamica del tetto |
| `parametri.py` | Tutte le ipotesi della simulazione, in un solo posto |
| `test_iri.py` | Test automatici, tra cui il confronto con uno scenario di phishing e con le indicazioni della letteratura, e la verifica esaustiva |
| `test_proprieta.py` | Test basati sulle proprietà, con ingressi generati a caso da Hypothesis |
| `setup.cfg` | Configurazione del mutation testing con mutmut |
| `requirements-dev.txt` | Strumenti per l'analisi del codice, non necessari per la simulazione |
| `risultati/` | Risultati prodotti dagli script |
| `figure/` | Schema del framework IRI per il tema chiaro e per quello scuro |

## Come si esegue

Il codice usa solo la libreria standard ed è stato provato con Python 3.10, 3.11, 3.12 e 3.13.

```
python demo.py
python -m unittest -v
python verifica.py
python simulazione.py
```

Senza gli strumenti di `requirements-dev.txt` i test basati sulle proprietà vengono saltati e gli altri girano normalmente.

Il seme del generatore casuale è fisso, quindi ogni esecuzione produce gli stessi numeri.

## Che cosa si verifica

`verifica.py` controlla tutte le 81 combinazioni di classe, impatto, reversibilità e incertezza, ciascuna con tre valori del tetto. Per ogni caso verifica che la modalità sia unica, che la regola sia monotona (più impatto o incertezza, o meno reversibilità, non danno mai più autonomia), che le azioni ad alto impatto o irreversibili sui sistemi protetti e sugli strumenti del SOC non partano senza approvazione e che le azioni sui sistemi protetti passino sempre dall'analista. Controlla poi il metodo per l'incertezza su 49.152 configurazioni di evidenze: il contenuto controllato dall'attaccante, una contraddizione, un caso senza precedenti o una verifica negativa non devono mai abbassare il livello.

`simulazione.py` applica cinque politiche alle stesse azioni sintetiche: tutto autonomo, tutto con approvazione, soglia per classe di azione, IRI e IRI senza filtro di provenienza. Misura le decisioni chieste agli analisti, le notifiche, il danno pesato delle azioni sbagliate e gli attacchi nascosti da chiusure sbagliate. Ripete poi il confronto in dodici scenari che cambiano un'ipotesi alla volta, sei dei quali di stress (evidenze del tutto non informative, agente molto inaffidabile, notifiche quasi ignorate, nessun automation bias, iniezione forte, inventario impreciso), e simula 180 giorni di chiusure di alert per osservare il tetto prima e dopo un aggiornamento del modello.

`test_iri.py` controlla tra l'altro che la regola assegni le modalità attese alle azioni di uno scenario di phishing e porti alle indicazioni della letteratura per sei azioni tipiche, che i valori non previsti vengano rifiutati e che i risultati siano riproducibili.

## Analisi del codice

I test girano con Python 3.10, 3.11, 3.12 e 3.13. Gli strumenti di analisi richiedono Python 3.11 o successivo e si installano con `pip install -r requirements-dev.txt`. Con Python 3.10 i quattro test basati sulle proprietà vengono saltati.

```
python -m unittest -v                     # 30 test, compresa la verifica esaustiva
coverage run --branch -m unittest         # copertura dei test
coverage run --branch -a verifica.py      # aggiunge la verifica esaustiva
coverage run --branch -a simulazione.py   # aggiunge gli esperimenti
coverage report --omit="test_*"           # copertura del codice, file di test esclusi
mutmut run                                # mutation testing su iri.py e incertezza.py
```

Con i test e l'esecuzione dei due esperimenti la copertura complessiva del codice è del 96%. Le righe non eseguite sono un errore che la verifica esaustiva dimostra irraggiungibile e i rami di `verifica.py` che scattano solo se la regola è sbagliata. Nel mutation testing i test individuano 202 mutanti su 207. I 5 sopravvissuti non cambiano il comportamento del programma. I dettagli sono in `risultati/analisi_dinamica.md`.

## Limiti

Gli scenari sono sintetici e i parametri sono ipotesi dichiarate in `parametri.py`, non misure prese da un SOC reale. La simulazione presuppone che le evidenze siano informative, cioè che un verdetto sbagliato abbia in media meno sostegni e più contraddizioni di uno corretto, e non lo dimostra. Non modella i ritardi dell'analista né i suoi errori sui verdetti corretti. Nella dinamica del tetto le chiusure seguite hanno impatto basso, quindi gli errori trovati entrano nei KPI senza contare come errori gravi. Si assume inoltre che il riesame a campione trovi sempre l'errore, mentre gli errori notati dopo una notifica restano fuori dai KPI. I risultati mostrano come si comporta la regola sotto queste ipotesi e non sostituiscono una validazione su dati operativi.
