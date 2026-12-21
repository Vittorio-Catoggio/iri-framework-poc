"""Metodo per stimare l'incertezza a partire dalle evidenze."""
from dataclasses import dataclass

from iri import INCERTEZZA, controlla

VERIFICHE = ("conferma", "contesta", "non conclusiva")


@dataclass(frozen=True)
class Evidenza:
    gruppo: str                      # gruppo di indipendenza: stessa fonte o stessa osservazione
    sostiene: bool                   # True se sostiene il verdetto, False se lo contraddice
    controllata_da_attaccante: bool  # True per contenuto che l'attaccante può scrivere


def alza(livello):
    """Alza l'incertezza di un livello, senza superare «alta»."""
    return INCERTEZZA[min(INCERTEZZA.index(livello) + 1, len(INCERTEZZA) - 1)]


def stima_incertezza(evidenze, verifica, senza_precedenti, divergenza, filtro_provenienza=True):
    """Livello di incertezza secondo le regole del metodo.

    Alta: un gruppo contraddice il verdetto, nessun gruppo lo sostiene, il caso non ha
    precedenti oppure la verifica in contesto separato lo contesta o non è conclusiva.
    Bassa: almeno due gruppi lo sostengono, nessuno lo contraddice e la verifica conferma.
    Media: negli altri casi.
    Il contenuto controllato dall'attaccante può contraddire il verdetto, mai sostenerlo.
    La divergenza tra più esecuzioni dell'agente può solo alzare il livello.
    Con filtro_provenienza=False il filtro è disattivato: serve solo per il confronto.
    """
    controlla(verifica, VERIFICHE, "verifica")
    valide = [e for e in evidenze
              if not (filtro_provenienza and e.controllata_da_attaccante and e.sostiene)]
    a_favore = {e.gruppo for e in valide if e.sostiene}
    contro = {e.gruppo for e in valide if not e.sostiene}
    if contro or not a_favore or senza_precedenti or verifica != "conferma":
        livello = "alta"
    elif len(a_favore) >= 2:
        livello = "bassa"
    else:
        livello = "media"
    if divergenza:
        livello = alza(livello)
    return livello
