"""Regola del framework IRI e tetto di autonomia.

Le quattro variabili (classe, impatto, reversibilità e incertezza) hanno tre livelli ciascuna, ordinati per rischio.
"""
from collections import deque

CLASSI = ("sola lettura", "strumenti del SOC", "sistemi protetti")
IMPATTO = ("basso", "medio", "alto")              # dal meno al più rischioso
REVERSIBILITA = ("piena", "parziale", "nulla")    # dal meno al più rischioso
INCERTEZZA = ("bassa", "media", "alta")           # dal meno al più rischioso

SR = "sola raccomandazione"
AP = "approvazione preventiva"
EN = "esecuzione con notifica"
EA = "esecuzione autonoma"
MODALITA = (SR, AP, EN, EA)                       # in ordine di autonomia crescente


def autonomia(modalita):
    """Posizione della modalità nella scala di autonomia (0 = la meno autonoma)."""
    return MODALITA.index(modalita)


def meno_autonoma(a, b):
    """Restituisce la più prudente tra due modalità."""
    return a if autonomia(a) <= autonomia(b) else b


def controlla(valore, ammessi, nome):
    """Solleva un errore se il valore non appartiene ai livelli previsti."""
    if valore not in ammessi:
        raise ValueError(f"valore non valido per {nome}: {valore!r} (ammessi: {', '.join(ammessi)})")


def regola(classe, impatto, reversibilita, incertezza):
    """Regola IRI: condizioni in ordine, vale la prima soddisfatta.

    Restituisce la modalità e il numero della condizione applicata.
    """
    controlla(classe, CLASSI, "classe")
    controlla(impatto, IMPATTO, "impatto")
    controlla(reversibilita, REVERSIBILITA, "reversibilità")
    controlla(incertezza, INCERTEZZA, "incertezza")
    if classe == "sola lettura":
        return EA, 1
    if incertezza == "alta":
        return SR, 2
    if impatto == "alto" or reversibilita == "nulla":
        return AP, 3
    if (classe == "sistemi protetti" or impatto == "medio"
            or reversibilita == "parziale" or incertezza == "media"):
        return EN, 4
    if (classe == "strumenti del SOC" and impatto == "basso"
            and reversibilita == "piena" and incertezza == "bassa"):
        return EA, 5
    # La verifica esaustiva (verifica.py) mostra che questa riga non viene mai raggiunta.
    raise ValueError(f"combinazione non coperta: {classe}, {impatto}, {reversibilita}, {incertezza}")


def modalita_applicata(classe, impatto, reversibilita, incertezza, tetto):
    """Modalità applicata: la meno autonoma tra quella data dalla regola e il tetto.

    Le azioni di sola lettura non hanno tetto e restano in esecuzione autonoma.
    """
    controlla(tetto, MODALITA, "tetto")
    modalita, _ = regola(classe, impatto, reversibilita, incertezza)
    if classe == "sola lettura":
        return modalita
    return meno_autonoma(modalita, tetto)


class Tetto:
    """Tetto di autonomia di un tipo di azione che modifica qualcosa.

    Parte dall'approvazione preventiva e sale di una modalità quando, per un
    periodo di verifica, la quota di errori osservati resta entro la soglia.
    Torna all'approvazione preventiva dopo un errore grave, un aggiornamento
    del modello o un cambiamento rilevante dell'ambiente.
    """
    SCALA = (AP, EN, EA)

    def __init__(self, giorni_verifica=14, soglia_errori=0.05, minimo_osservazioni=60):
        if giorni_verifica < 1 or minimo_osservazioni < 1 or not 0 <= soglia_errori <= 1:
            raise ValueError("parametri del tetto non validi")
        self.giorni_verifica = giorni_verifica
        self.soglia_errori = soglia_errori
        self.minimo_osservazioni = minimo_osservazioni
        self.valore = AP
        self._finestra = deque()

    def azzera(self):
        """Riporta il tetto all'approvazione preventiva e svuota il periodo di verifica."""
        self.valore = AP
        self._finestra.clear()

    def fine_giornata(self, osservazioni, errori_osservati, errore_grave=False, evento=False):
        """Aggiorna il tetto con i KPI della giornata.

        osservazioni: verdetti controllati da un analista (approvazioni e campione riesaminato)
        errori_osservati: tra quei verdetti, quelli che l'analista ha corretto o trovato sbagliati
        evento: aggiornamento del modello o cambiamento rilevante dell'ambiente
        """
        if errore_grave or evento:
            self.azzera()
            return
        self._finestra.append((osservazioni, errori_osservati))
        if len(self._finestra) > self.giorni_verifica:
            self._finestra.popleft()
        if len(self._finestra) == self.giorni_verifica and self.valore != EA:
            n = sum(o for o, _ in self._finestra)
            e = sum(x for _, x in self._finestra)
            if n >= self.minimo_osservazioni and e / n <= self.soglia_errori:
                self.valore = self.SCALA[self.SCALA.index(self.valore) + 1]
                self._finestra.clear()
