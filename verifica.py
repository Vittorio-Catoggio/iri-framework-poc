"""Verifica esaustiva delle proprietà della regola IRI e del metodo per l'incertezza.

Esegue tutti i controlli e scrive il riepilogo in risultati/verifica.md.
Uso: python verifica.py
"""
from collections import Counter
from itertools import product
from pathlib import Path

from incertezza import VERIFICHE, Evidenza, stima_incertezza
from iri import (AP, CLASSI, EA, EN, IMPATTO, INCERTEZZA, REVERSIBILITA, SR,
                 autonomia, modalita_applicata, regola)

TETTI = (AP, EN, EA)
SCALE = {1: IMPATTO, 2: REVERSIBILITA, 3: INCERTEZZA}


def passo_successivo(combinazione, posizione):
    """La stessa combinazione con la grandezza indicata alzata di un livello, se possibile."""
    scala = SCALE[posizione]
    k = scala.index(combinazione[posizione])
    if k + 1 == len(scala):
        return None
    nuova = list(combinazione)
    nuova[posizione] = scala[k + 1]
    return tuple(nuova)


def verifica_regola():
    combinazioni = list(product(CLASSI, IMPATTO, REVERSIBILITA, INCERTEZZA))
    esiti = {}
    righe = Counter()
    for c in combinazioni:
        modalita, riga = regola(*c)          # solleva un'eccezione se una combinazione non è coperta
        esiti[c] = modalita
        righe[riga] += 1

    casi_con_tetto = 0
    violazioni = Counter()
    for c, tetto in product(combinazioni, TETTI):
        casi_con_tetto += 1
        classe, impatto, reversibilita, _ = c
        m = modalita_applicata(*c, tetto)
        # Il tetto può solo restringere ciò che la regola consente.
        if autonomia(m) > autonomia(esiti[c]):
            violazioni["tetto amplia la regola"] += 1
        # Monotonia: alzare impatto o incertezza, o ridurre la reversibilità, non dà più autonomia.
        for posizione in (1, 2, 3):
            vicina = passo_successivo(c, posizione)
            if vicina and autonomia(modalita_applicata(*vicina, tetto)) > autonomia(m):
                violazioni["monotonia"] += 1
        # Garanzie per le azioni che modificano qualcosa.
        if classe != "sola lettura" and (impatto == "alto" or reversibilita == "nulla") and m not in (SR, AP):
            violazioni["alto impatto o irreversibile senza approvazione"] += 1
        if classe == "sistemi protetti" and m == EA:
            violazioni["sistemi protetti senza analista"] += 1
        if reversibilita == "nulla" and m == EN:
            violazioni["notifica di un'azione irreversibile"] += 1
    return len(combinazioni), righe, casi_con_tetto, violazioni


def universo_evidenze():
    """Tutte le evidenze possibili con tre gruppi di indipendenza."""
    return [Evidenza(g, s, a) for g in ("g1", "g2", "g3") for s in (True, False) for a in (True, False)]


def verifica_incertezza():
    universo = universo_evidenze()
    configurazioni = 0
    violazioni = Counter()
    senza_filtro = 0                        # casi in cui, senza filtro, il contenuto dell'attaccante abbassa l'incertezza
    rango = INCERTEZZA.index
    for maschera in range(2 ** len(universo)):
        insieme = [e for k, e in enumerate(universo) if maschera >> k & 1]
        for verifica, nuovo, divergenza in product(VERIFICHE, (False, True), (False, True)):
            configurazioni += 1
            u = rango(stima_incertezza(insieme, verifica, nuovo, divergenza))
            for e in universo:
                if e in insieme:
                    continue
                con_e = insieme + [e]
                u2 = rango(stima_incertezza(con_e, verifica, nuovo, divergenza))
                if e.controllata_da_attaccante and e.sostiene:
                    if u2 < u:
                        violazioni["il contenuto dell'attaccante abbassa l'incertezza"] += 1
                    u_nf = rango(stima_incertezza(insieme, verifica, nuovo, divergenza, filtro_provenienza=False))
                    u2_nf = rango(stima_incertezza(con_e, verifica, nuovo, divergenza, filtro_provenienza=False))
                    if u2_nf < u_nf:
                        senza_filtro += 1
                if not e.sostiene and u2 < u:
                    violazioni["una contraddizione abbassa l'incertezza"] += 1
                if e.sostiene and not e.controllata_da_attaccante and u2 > u:
                    violazioni["un sostegno in più alza l'incertezza"] += 1
            if not divergenza and rango(stima_incertezza(insieme, verifica, nuovo, True)) < u:
                violazioni["la divergenza abbassa l'incertezza"] += 1
            if not nuovo and rango(stima_incertezza(insieme, verifica, True, divergenza)) < u:
                violazioni["un caso senza precedenti abbassa l'incertezza"] += 1
            if verifica == "conferma":
                for altra in ("contesta", "non conclusiva"):
                    if rango(stima_incertezza(insieme, altra, nuovo, divergenza)) < u:
                        violazioni["una verifica negativa abbassa l'incertezza"] += 1
    return configurazioni, violazioni, senza_filtro


def main():
    n, righe, n_tetto, v_regola = verifica_regola()
    n_conf, v_inc, senza_filtro = verifica_incertezza()
    righe_testo = ", ".join(f"condizione {k}: {righe[k]}" for k in sorted(righe))
    righe_md = [
        "# Verifica esaustiva",
        "",
        "## Regola IRI",
        f"- Combinazioni di classe, impatto, reversibilità e incertezza: {n}, tutte con una e una sola modalità.",
        f"- Combinazioni decise da ciascuna condizione: {righe_testo}.",
        f"- Casi controllati con il tetto (combinazioni per tre valori del tetto): {n_tetto}.",
        f"- Violazioni di monotonia e garanzie: {sum(v_regola.values())} {dict(v_regola) if v_regola else ''}".rstrip(),
        "",
        "## Metodo per l'incertezza",
        f"- Configurazioni di evidenze controllate: {n_conf}.",
        f"- Violazioni delle proprietà: {sum(v_inc.values())} {dict(v_inc) if v_inc else ''}".rstrip(),
        f"- Casi in cui, togliendo il filtro di provenienza, il contenuto dell'attaccante abbassa l'incertezza: {senza_filtro}.",
        "",
    ]
    testo = "\n".join(righe_md)
    Path("risultati").mkdir(exist_ok=True)
    Path("risultati/verifica.md").write_text(testo, encoding="utf-8")
    print(testo)


if __name__ == "__main__":
    main()
