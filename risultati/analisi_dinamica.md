# Analisi dinamica del codice

Eseguita con Python 3.13. I 30 test passano anche con Python 3.11 e 3.12. Con Python 3.10, per cui le versioni indicate di coverage.py e Hypothesis non sono disponibili, girano i 26 test che non usano Hypothesis.

## Test automatici
- `python -m unittest`: 30 test superati, tra cui il confronto con uno scenario di phishing e con le indicazioni della letteratura, la verifica esaustiva (81 combinazioni per 3 tetti, 49.152 configurazioni di evidenze) e quattro test basati sulle proprietà.
- Test basati sulle proprietà (Hypothesis): ogni esecuzione genera a caso 2.000 combinazioni con tetto, 3.000 insiemi di evidenze con un'evidenza aggiunta, 3.000 insiemi di evidenze con segnali di allarme e 60 simulazioni con ipotesi casuali. Nessuna violazione.

## Copertura (coverage.py, istruzioni e rami)
Misurata eseguendo i test, `verifica.py` e `simulazione.py`, con i file di test esclusi dal conteggio.

| File | Copertura | Righe non eseguite |
|---|---|---|
| incertezza.py | 100% | nessuna |
| iri.py | 98% | riga 57, l'errore per una combinazione non coperta, che la verifica esaustiva dimostra irraggiungibile |
| simulazione.py | 100% | nessuna |
| parametri.py | 100% | nessuna |
| verifica.py | 84% | i rami che registrano una violazione, eseguiti solo se la regola è sbagliata |
| Totale | 96% | |

## Mutation testing (mutmut 3.10 su iri.py e incertezza.py)
- 207 mutanti generati, 202 individuati dai test (97,6%).
- I 5 mutanti sopravvissuti sono equivalenti, cioè non cambiano il comportamento. Tre indeboliscono la quinta condizione della regola, che quando viene raggiunta è sempre vera. Uno cambia il confronto in `meno_autonoma` nel caso di due modalità uguali e uno cambia il messaggio dell'errore irraggiungibile.
- Tutti i mutanti non equivalenti sono stati individuati.

## Esecuzione in modalità di sviluppo
- `python -X dev -W error` su test, verifica e simulazione: nessun avviso.

## Profilazione (cProfile e tracemalloc)
- Simulazione completa: circa 10 secondi, con un picco di memoria di 7,4 MB.
- Il tempo va per lo più nella generazione dei casi sintetici, circa due terzi. Stima dell'incertezza e regola pesano circa un decimo ciascuna, il controllo dei valori in ingresso circa il 5%.
