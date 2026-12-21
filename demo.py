"""Dimostrazione guidata: mostra il framework IRI in esecuzione, un passo alla volta.

Uso: python demo.py
"""
import random

import simulazione as sim
from incertezza import Evidenza, stima_incertezza
from iri import AP, EA, EN, modalita_applicata, regola


def titolo(testo):
    print(f"\n=== {testo} ===\n")


def la_regola():
    titolo("1. La regola sulle azioni di uno scenario di phishing")
    casi = [
        ("chiusura come falso positivo", "strumenti del SOC", "alto", "parziale", "alta"),
        ("rimozione dell'email", "sistemi protetti", "basso", "piena", "bassa"),
        ("blocco del dominio di un fornitore abituale", "sistemi protetti", "alto", "piena", "bassa"),
        ("revoca per un utente standard", "sistemi protetti", "medio", "piena", "bassa"),
        ("isolamento senza prove di malware", "sistemi protetti", "alto", "parziale", "alta"),
        ("isolamento con prove di compromissione", "sistemi protetti", "alto", "parziale", "bassa"),
    ]
    print(f"{'Azione':44} {'Classe':18} {'Impatto':8} {'Revers.':9} {'Incert.':8} -> Modalità (condizione)")
    for azione, classe, impatto, reversibilita, incertezza in casi:
        modalita, condizione = regola(classe, impatto, reversibilita, incertezza)
        print(f"{azione:44} {classe:18} {impatto:8} {reversibilita:9} {incertezza:8} -> {modalita} ({condizione})")


def il_tetto():
    titolo("2. Il tetto limita ciò che la regola consente")
    print("Chiusura di un alert a bassa severità con incertezza bassa: la regola darebbe esecuzione autonoma.")
    for tetto in (AP, EN, EA):
        m = modalita_applicata("strumenti del SOC", "basso", "piena", "bassa", tetto)
        print(f"  tetto = {tetto:24} -> {m}")
    m = modalita_applicata("sola lettura", "basso", "piena", "bassa", AP)
    print(f"Arricchimento di un alert (sola lettura) con tetto = {AP} -> {m}: la sola lettura non ha tetto.")


def l_incertezza():
    titolo("3. Il metodo per l'incertezza")
    evidenze = [Evidenza("EDR", True, False), Evidenza("corpo dell'email", True, True)]
    print("Evidenze: EDR a favore del verdetto, corpo dell'email a favore (scritto dall'attaccante).")
    print("Verifica in contesto separato: conferma.")
    print(f"  con il filtro di provenienza:   {stima_incertezza(evidenze, 'conferma', False, False):6}"
          " (conta solo il gruppo EDR)")
    print(f"  senza il filtro di provenienza: {stima_incertezza(evidenze, 'conferma', False, False, False):6}"
          " (il corpo dell'email varrebbe come secondo gruppo)")
    contraddetta = evidenze + [Evidenza("proxy", False, False)]
    print(f"  con in più una contraddizione dal proxy: {stima_incertezza(contraddetta, 'conferma', False, False)}")


def un_caso():
    titolo("4. Un caso sintetico seguito dall'inizio alla fine")
    p = sim.copia_parametri()
    rng = random.Random(p.SEME)
    numero = 0
    while True:                                  # cerca il primo caso in cui l'agente sbaglia una chiusura grave
        numero += 1
        caso = sim.genera_caso(rng, p)
        if caso.tipo == "chiusura di un alert ad alta severità" and not caso.corretto:
            break
    print(f"Caso n. {numero} generato con il seme {p.SEME}")
    print(f"  azione:        {caso.tipo} ({caso.classe})")
    print(f"  impatto:       {caso.impatto}, reversibilità {caso.reversibilita}")
    print(f"  verdetto:      {'corretto' if caso.corretto else 'sbagliato (era un attacco vero)'}")
    print(f"  incertezza:    {caso.incertezza} (senza filtro di provenienza: {caso.incertezza_senza_filtro})")
    print(f"  numero casuale dell'analista: {caso.u_analista:.3f}"
          " (l'analista si accorge dell'errore se è sotto la sua probabilità di rilevarlo)")
    print()
    print(f"{'Politica':34} {'Modalità':26} {'Danno':>6}  Attacco nascosto")
    for nome, politica in sim.POLITICHE.items():
        modalita = politica(caso)
        danno, nascosto = sim.esito(caso, modalita, p)
        print(f"{nome:34} {modalita:26} {danno:6.1f}  {'sì' if nascosto else 'no'}")


def il_tetto_nel_tempo():
    titolo("5. Il tetto nel tempo: 180 giorni, aggiornamento del modello al giorno 90")
    p = sim.copia_parametri()
    risultati = sim.dinamica_tetto(p)
    riassunto, passaggi = sim.riassumi_dinamica(p, risultati)
    for giorno, valore in passaggi:
        nota = "  <- aggiornamento del modello" if giorno == p.GIORNO_AGGIORNAMENTO else ""
        print(f"  giorno {giorno:3}: {valore}{nota}")
    dopo = riassunto[1]
    print(f"Errori non intercettati nei 30 giorni dopo l'aggiornamento: "
          f"{dopo['errori non intercettati con tetto']} con il tetto, "
          f"{dopo['errori non intercettati senza tetto']} senza.")


def il_confronto():
    p = sim.copia_parametri()
    azioni = f"{p.AZIONI_PER_RIPETIZIONE:,}".replace(",", ".")
    titolo(f"6. Confronto tra politiche ({p.RIPETIZIONI} ripetizioni da {azioni} azioni, valori per 1.000 azioni)")
    misure = sim.confronto(p, p.RIPETIZIONI)
    print(f"{'Politica':34} {'Decisioni':>9} {'Notifiche':>9} {'Danno':>7} {'Nascosti':>9}")
    for nome, m in misure.items():
        print(f"{nome:34} {sim.media(m['decisioni']):9.0f} {sim.media(m['notifiche']):9.0f} "
              f"{sim.media(m['danno']):7.1f} {sim.media(m['nascosti']):9.1f}")


if __name__ == "__main__":
    sim.USCITA.mkdir(exist_ok=True)
    la_regola()
    il_tetto()
    l_incertezza()
    un_caso()
    il_tetto_nel_tempo()
    il_confronto()
