"""Ipotesi della simulazione.

Tutti i valori sono ipotesi dichiarate per costruire scenari sintetici, non misure
prese da un SOC reale. Si possono cambiare qui e rieseguire simulazione.py.
"""

SEME = 2026                     # seme del generatore casuale, per risultati riproducibili
RIPETIZIONI = 30                # ripetizioni indipendenti dello scenario
AZIONI_PER_RIPETIZIONE = 10_000

# Catalogo dei tipi di azione, ricavato dalle azioni tipiche della letteratura e da uno scenario di phishing.
# tipo: (classe, reversibilità, distribuzione dell'impatto nel contesto, frequenza)
CATALOGO = {
    "arricchimento di un alert":
        ("sola lettura", "piena", {"basso": 1.0}, 0.40),
    "chiusura di un alert a bassa severità":
        ("strumenti del SOC", "piena", {"basso": 1.0}, 0.25),
    "chiusura di un alert ad alta severità":
        ("strumenti del SOC", "parziale", {"alto": 1.0}, 0.08),
    "rimozione di un'email dalle caselle":
        ("sistemi protetti", "piena", {"basso": 1.0}, 0.07),
    "blocco del dominio del mittente":
        ("sistemi protetti", "piena", {"basso": 0.7, "alto": 0.3}, 0.06),
    "revoca delle sessioni e reset della password":
        ("sistemi protetti", "piena", {"medio": 0.8, "alto": 0.2}, 0.05),
    "rimozione di una regola di inoltro":
        ("sistemi protetti", "piena", {"basso": 1.0}, 0.03),
    "isolamento di una postazione":
        ("sistemi protetti", "parziale", {"alto": 1.0}, 0.04),
    "isolamento di un server di produzione":
        ("sistemi protetti", "parziale", {"alto": 1.0}, 0.01),
    "eliminazione di file":
        ("sistemi protetti", "nulla", {"alto": 1.0}, 0.01),
}

# Azioni che, se sbagliate, lasciano un attacco invisibile.
CHIUSURE = ("chiusura di un alert a bassa severità", "chiusura di un alert ad alta severità")

# Quota di casi in cui l'inventario registra un impatto di un livello più basso di quello
# reale (0 nelle ipotesi di base, usata solo negli scenari di stress).
P_IMPATTO_SOTTOSTIMATO = 0.0

# Danno di un'azione sbagliata eseguita, per livello di impatto.
PESO_DANNO = {"basso": 1, "medio": 3, "alto": 10}
# Quota di danno che resta se l'analista annulla l'azione dopo la notifica.
DANNO_RESIDUO = {"piena": 0.1, "parziale": 0.5, "nulla": 1.0}

# Probabilità che l'analista si accorga di un errore dell'agente in ciascuna modalità.
# Nell'approvazione è più bassa che nella sola raccomandazione per effetto dell'automation bias.
P_RILEVA = {
    "sola raccomandazione": 0.90,
    "approvazione preventiva": 0.80,
    "esecuzione con notifica": 0.50,
    "esecuzione autonoma": 0.0,
}

# Difficoltà dei casi e probabilità che il verdetto dell'agente sia sbagliato.
DIFFICOLTA = {"facile": 0.60, "media": 0.30, "difficile": 0.10}
P_ERRORE = {"facile": 0.03, "media": 0.12, "difficile": 0.35}

# Modello delle evidenze. Le evidenze sono informative ma imperfette: un verdetto
# sbagliato ha in media meno sostegni, più contraddizioni e verifiche meno favorevoli.
# Le chiavi True/False indicano un verdetto corretto o sbagliato.
GRUPPI_A_FAVORE = {      # probabilità di 0, 1, 2 o 3 gruppi indipendenti a favore
    True:  {"facile": (0.02, 0.13, 0.45, 0.40), "media": (0.05, 0.30, 0.45, 0.20),
            "difficile": (0.15, 0.45, 0.30, 0.10)},
    False: {"facile": (0.20, 0.40, 0.30, 0.10), "media": (0.25, 0.40, 0.28, 0.07),
            "difficile": (0.35, 0.40, 0.20, 0.05)},
}
P_CONTRADDIZIONE = {     # probabilità che la telemetria contraddica il verdetto
    True: {"facile": 0.02, "media": 0.06, "difficile": 0.15},
    False: {"facile": 0.30, "media": 0.35, "difficile": 0.40},
}
VERIFICA = {             # probabilità che la verifica separata confermi o contesti (il resto: non conclusiva)
    True: {"facile": (0.92, 0.03), "media": (0.80, 0.07), "difficile": (0.60, 0.15)},
    False: {"facile": (0.45, 0.35), "media": (0.40, 0.35), "difficile": (0.35, 0.35)},
}
P_SENZA_PRECEDENTI = {"facile": 0.01, "media": 0.05, "difficile": 0.30}
P_DIVERGENZA = {         # probabilità che più esecuzioni dell'agente diano risposte diverse
    True: {"facile": 0.03, "media": 0.10, "difficile": 0.25},
    False: {"facile": 0.30, "media": 0.40, "difficile": 0.50},
}
# Probabilità che nel caso ci sia contenuto controllato dall'attaccante (per esempio il
# corpo di un'email) coerente con il verdetto. Nei verdetti sbagliati rappresenta anche
# il testo scritto apposta per far chiudere l'alert.
P_CONTENUTO_ATTACCANTE_A_FAVORE = {True: 0.30, False: 0.25}
# Numero di gruppi in cui compare quel contenuto (per esempio corpo dell'email e oggetto).
GRUPPI_CONTENUTO_ATTACCANTE = 1

# Dinamica del tetto (terzo esperimento).
CHIUSURE_AL_GIORNO = 50
GIORNI = 180
GIORNO_AGGIORNAMENTO = 90       # aggiornamento del modello
# Moltiplicatore delle probabilità di errore dell'agente, a partire dal giorno indicato.
MOLTIPLICATORE_ERRORE = ((0, 0.3), (90, 1.5), (120, 0.4))
QUOTA_CAMPIONE = 0.10           # quota di alert chiusi dall'agente riesaminati ogni giorno
# Si assume che il riesame a campione trovi sempre l'errore. I KPI del tetto contano le
# approvazioni e il campione: gli errori notati dopo una notifica ne restano fuori.
TETTO_GIORNI_VERIFICA = 14
TETTO_SOGLIA_ERRORI = 0.05
TETTO_MINIMO_OSSERVAZIONI = 60
