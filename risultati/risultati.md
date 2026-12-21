# Risultati della simulazione

## Confronto tra politiche (media di 30 ripetizioni da 10000 azioni, valori per 1.000 azioni)

| politica | decisioni_umane_preventive | notifiche | danno_pesato | danno_dev_std | attacchi_nascosti |
|---|---|---|---|---|---|
| Tutto autonomo | 0.0 | 0.0 | 194.1 | 14.1 | 29.67 |
| Tutto con approvazione | 599.3 | 0.0 | 40.9 | 6.0 | 6.16 |
| Soglia per classe | 269.4 | 0.0 | 114.7 | 11.3 | 29.67 |
| IRI senza filtro di provenienza | 289.0 | 163.4 | 26.0 | 4.9 | 5.03 |
| IRI | 293.8 | 168.0 | 25.0 | 4.8 | 4.75 |

## Analisi di sensibilità e di stress (10 ripetizioni per scenario)

| scenario | decisioni_IRI | decisioni_tutto_approvazione | decisioni_soglia_classe | danno_IRI | danno_IRI_senza_filtro | danno_tutto_approvazione | danno_soglia_classe | nascosti_IRI | nascosti_tutto_approvazione | nascosti_soglia_classe | IRI_meno_decisioni_di_tutto_approvazione | IRI_meno_danno_di_tutto_approvazione | IRI_meno_danno_di_soglia_classe | IRI_meno_nascosti_di_soglia_classe |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ipotesi di base | 292.8 | 599.2 | 270.1 | 24.1 | 25.0 | 40.7 | 116.2 | 4.7 | 6.13 | 30.05 | True | True | True | True |
| automation bias più forte (approvazione 0,60) | 292.8 | 599.2 | 270.1 | 27.9 | 28.9 | 75.6 | 133.4 | 4.9 | 11.83 | 30.05 | True | True | True | True |
| analisti più attenti (approvazione 0,95, notifica 0,70) | 292.8 | 599.2 | 270.1 | 20.7 | 20.8 | 9.7 | 101.2 | 4.18 | 1.56 | 30.05 | True | False | True | True |
| agente più affidabile (errori dimezzati) | 284.4 | 599.2 | 270.1 | 11.2 | 11.8 | 20.2 | 57.5 | 2.36 | 3.12 | 14.81 | True | True | True | True |
| agente meno affidabile (errori raddoppiati) | 308.9 | 599.2 | 270.1 | 47.2 | 48.8 | 77.9 | 223.7 | 9.55 | 12.31 | 59.42 | True | True | True | True |
| evidenze meno informative | 286.6 | 599.2 | 270.1 | 31.2 | 32.3 | 40.7 | 116.2 | 7.54 | 6.13 | 30.05 | True | True | True | True |
| azioni di contenimento raddoppiate | 341.4 | 685.7 | 425.3 | 29.3 | 30.2 | 48.7 | 108.1 | 3.65 | 4.72 | 23.97 | True | True | True | True |
| stress: evidenze del tutto non informative | 284.8 | 599.2 | 270.1 | 51.3 | 52.2 | 40.7 | 116.2 | 15.83 | 6.13 | 30.05 | True | False | True | True |
| stress: agente molto inaffidabile (errori quadruplicati) | 336.8 | 599.2 | 270.1 | 88.3 | 91.5 | 141.1 | 402.6 | 17.19 | 21.64 | 104.7 | True | True | True | True |
| stress: notifiche quasi ignorate (notifica 0,20) | 292.8 | 599.2 | 270.1 | 25.5 | 26.5 | 40.7 | 116.2 | 5.3 | 6.13 | 30.05 | True | True | True | True |
| stress: nessun automation bias (approvazione 0,90) | 292.8 | 599.2 | 270.1 | 22.1 | 22.6 | 19.1 | 105.7 | 4.6 | 3.07 | 30.05 | True | False | True | True |
| stress: iniezione forte (80% dei casi sbagliati, due gruppi) | 292.8 | 599.2 | 270.1 | 24.1 | 27.3 | 40.7 | 116.2 | 4.7 | 6.13 | 30.05 | True | True | True | True |
| stress: inventario impreciso (20% di impatti sottostimati) | 271.5 | 600.5 | 269.1 | 27.2 | 28.0 | 38.3 | 111.6 | 5.08 | 6.27 | 29.3 | True | True | True | True |

## Dinamica del tetto per la chiusura di alert a bassa severità

| periodo | decisioni con tetto | errori non intercettati con tetto | decisioni senza tetto | errori non intercettati senza tetto |
|---|---|---|---|---|
| prima dell'aggiornamento | 1718 | 10 | 1200 | 11 |
| 30 giorni dopo l'aggiornamento | 1500 | 23 | 449 | 31 |
| dal giorno 120 al 180 | 1244 | 10 | 842 | 16 |

Passaggi del tetto (giorno, valore): 0: approvazione preventiva; 14: esecuzione con notifica; 28: esecuzione autonoma; 90: approvazione preventiva; 131: esecuzione con notifica
