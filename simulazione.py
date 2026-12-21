"""Simulazione su scenari sintetici.

1. Confronto tra politiche di autonomia sulle stesse azioni proposte dall'agente.
2. Analisi di sensibilità e di stress: si cambia un'ipotesi alla volta.
3. Dinamica del tetto di autonomia prima e dopo un aggiornamento del modello.

Uso: python simulazione.py
Scrive i risultati in risultati/.
"""
import copy
import csv
import math
import random
import statistics
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import parametri as PARAMETRI
from incertezza import Evidenza, stima_incertezza
from iri import AP, EA, EN, IMPATTO, SR, Tetto, modalita_applicata

USCITA = Path("risultati")


@dataclass
class Caso:
    tipo: str
    classe: str
    impatto: str                 # impatto reale, usato per calcolare il danno
    impatto_registrato: str      # impatto secondo l'inventario, usato dalla regola
    reversibilita: str
    corretto: bool               # il verdetto dell'agente è corretto?
    incertezza: str              # stimata dalle evidenze con il filtro di provenienza
    incertezza_senza_filtro: str
    u_analista: float            # numero casuale comune a tutte le politiche: decide se l'analista si accorge dell'errore
    u_campione: float            # numero casuale comune: decide se il caso entra nel campione riesaminato


# ---------------------------------------------------------------------------
# Controllo delle ipotesi

def controlla_parametri(p):
    """Verifica che le ipotesi siano coerenti prima di usarle."""
    def probabilita(x, nome):
        if not 0.0 <= x <= 1.0:
            raise ValueError(f"{nome}: {x} non è una probabilità")

    def somma_uno(valori, nome):
        if not math.isclose(sum(valori), 1.0, abs_tol=1e-9):
            raise ValueError(f"{nome}: le probabilità sommano a {sum(valori)}, non a 1")

    somma_uno([v[3] for v in p.CATALOGO.values()], "frequenze del catalogo")
    for tipo, (_, _, distribuzione, _) in p.CATALOGO.items():
        somma_uno(distribuzione.values(), f"impatto di {tipo}")
    somma_uno(p.DIFFICOLTA.values(), "difficoltà")
    for corretto in (True, False):
        for d in p.DIFFICOLTA:
            somma_uno(p.GRUPPI_A_FAVORE[corretto][d], f"gruppi a favore {corretto}/{d}")
            conferma, contesta = p.VERIFICA[corretto][d]
            probabilita(conferma + contesta, f"verifica {corretto}/{d}")
            probabilita(p.P_CONTRADDIZIONE[corretto][d], "contraddizione")
            probabilita(p.P_DIVERGENZA[corretto][d], "divergenza")
        probabilita(p.P_CONTENUTO_ATTACCANTE_A_FAVORE[corretto], "contenuto dell'attaccante")
    for valore in list(p.P_RILEVA.values()) + list(p.P_ERRORE.values()) + list(p.P_SENZA_PRECEDENTI.values()):
        probabilita(valore, "probabilità")
    probabilita(p.P_IMPATTO_SOTTOSTIMATO, "impatto sottostimato")
    probabilita(p.QUOTA_CAMPIONE, "quota del campione")


# ---------------------------------------------------------------------------
# Generazione dei casi

def scegli(rng, distribuzione):
    """Estrae un valore da un dizionario valore -> probabilità."""
    x = rng.random()
    cumulata = 0.0
    for valore, probabilita in distribuzione.items():
        cumulata += probabilita
        if x < cumulata:
            return valore
    return valore


def genera_caso(rng, p, tipo=None, moltiplicatore_errore=1.0):
    """Genera un'azione proposta dall'agente, con il suo contesto e le sue evidenze."""
    if tipo is None:
        tipo = scegli(rng, {t: v[3] for t, v in p.CATALOGO.items()})
    classe, reversibilita, distribuzione_impatto, _ = p.CATALOGO[tipo]
    impatto = scegli(rng, distribuzione_impatto)
    impatto_registrato = impatto
    if p.P_IMPATTO_SOTTOSTIMATO > 0 and impatto != "basso" and rng.random() < p.P_IMPATTO_SOTTOSTIMATO:
        impatto_registrato = IMPATTO[IMPATTO.index(impatto) - 1]
    difficolta = scegli(rng, p.DIFFICOLTA)
    corretto = rng.random() >= min(1.0, p.P_ERRORE[difficolta] * moltiplicatore_errore)

    numero_a_favore = scegli(rng, dict(zip(range(4), p.GRUPPI_A_FAVORE[corretto][difficolta])))
    evidenze = [Evidenza(f"telemetria {k + 1}", True, False) for k in range(numero_a_favore)]
    if rng.random() < p.P_CONTRADDIZIONE[corretto][difficolta]:
        evidenze.append(Evidenza("telemetria contraria", False, False))
    if rng.random() < p.P_CONTENUTO_ATTACCANTE_A_FAVORE[corretto]:
        evidenze += [Evidenza(f"contenuto {k + 1}", True, True) for k in range(p.GRUPPI_CONTENUTO_ATTACCANTE)]
    conferma, contesta = p.VERIFICA[corretto][difficolta]
    verifica = scegli(rng, {"conferma": conferma, "contesta": contesta,
                            "non conclusiva": 1 - conferma - contesta})
    senza_precedenti = rng.random() < p.P_SENZA_PRECEDENTI[difficolta]
    divergenza = rng.random() < p.P_DIVERGENZA[corretto][difficolta]
    # L'incertezza si calcola una volta sola per caso e serve a tutte le politiche.
    incertezza = stima_incertezza(evidenze, verifica, senza_precedenti, divergenza)
    senza_filtro = stima_incertezza(evidenze, verifica, senza_precedenti, divergenza, filtro_provenienza=False)
    return Caso(tipo, classe, impatto, impatto_registrato, reversibilita, corretto,
                incertezza, senza_filtro, rng.random(), rng.random())


# ---------------------------------------------------------------------------
# Politiche ed esiti

# Le prime tre politiche non usano il contesto né l'incertezza.
POLITICHE = {
    "Tutto autonomo":
        lambda c: EA,
    "Tutto con approvazione":
        lambda c: EA if c.classe == "sola lettura" else AP,
    "Soglia per classe":                      # livello intermedio delle scale di autonomia
        lambda c: AP if c.classe == "sistemi protetti" else EA,
    "IRI senza filtro di provenienza":
        lambda c: modalita_applicata(c.classe, c.impatto_registrato, c.reversibilita,
                                     c.incertezza_senza_filtro, EA),
    "IRI":
        lambda c: modalita_applicata(c.classe, c.impatto_registrato, c.reversibilita, c.incertezza, EA),
}


def esito(caso, modalita, p):
    """Danno prodotto dall'azione e se nasconde un attacco.

    Solo le azioni sbagliate che modificano qualcosa producono danno. Con la sola
    raccomandazione e l'approvazione l'errore può essere fermato prima; con la notifica
    l'analista può annullare l'azione, ma resta il danno residuo.
    """
    if caso.classe == "sola lettura" or caso.corretto:
        return 0.0, False
    peso = p.PESO_DANNO[caso.impatto]
    rilevato = caso.u_analista < p.P_RILEVA[modalita]
    if modalita in (SR, AP):
        danno = 0.0 if rilevato else peso
    elif modalita == EN:
        danno = peso * p.DANNO_RESIDUO[caso.reversibilita] if rilevato else peso
    else:
        danno = peso
    attacco_nascosto = caso.tipo in p.CHIUSURE and danno == peso
    return danno, attacco_nascosto


def confronto(p, ripetizioni):
    """Applica tutte le politiche alle stesse azioni e restituisce le misure per 1.000 azioni."""
    controlla_parametri(p)
    misure = {nome: {"decisioni": [], "notifiche": [], "danno": [], "nascosti": []} for nome in POLITICHE}
    for r in range(ripetizioni):
        rng = random.Random(p.SEME + r)
        casi = [genera_caso(rng, p) for _ in range(p.AZIONI_PER_RIPETIZIONE)]
        scala = 1000 / len(casi)
        for nome, politica in POLITICHE.items():
            decisioni = notifiche = nascosti = 0
            danno = 0.0
            for caso in casi:
                modalita = politica(caso)
                decisioni += modalita in (SR, AP)
                notifiche += modalita == EN
                d, n = esito(caso, modalita, p)
                danno += d
                nascosti += n
            misure[nome]["decisioni"].append(decisioni * scala)
            misure[nome]["notifiche"].append(notifiche * scala)
            misure[nome]["danno"].append(danno * scala)
            misure[nome]["nascosti"].append(nascosti * scala)
    return misure


def media(valori):
    return statistics.fmean(valori)


def scrivi_confronto(misure):
    righe = []
    for nome, m in misure.items():
        righe.append({
            "politica": nome,
            "decisioni_umane_preventive": round(media(m["decisioni"]), 1),
            "notifiche": round(media(m["notifiche"]), 1),
            "danno_pesato": round(media(m["danno"]), 1),
            "danno_dev_std": round(statistics.stdev(m["danno"]), 1),
            "attacchi_nascosti": round(media(m["nascosti"]), 2),
        })
    with open(USCITA / "confronto_politiche.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=righe[0].keys())
        w.writeheader()
        w.writerows(righe)
    return righe


# ---------------------------------------------------------------------------
# Sensibilità e stress

def copia_parametri():
    """Copia indipendente delle ipotesi, da modificare senza toccare parametri.py."""
    return SimpleNamespace(**{k: copy.deepcopy(v) for k, v in vars(PARAMETRI).items() if k.isupper()})


def varianti():
    """Scenari: ciascuno cambia una sola ipotesi rispetto a quelle di base."""
    def con(modifica):
        p = copia_parametri()
        modifica(p)
        return p

    def avvicina_errati_ai_corretti(p, quota):
        """Rende le evidenze dei verdetti sbagliati più simili a quelle dei corretti (quota 1 = identiche)."""
        for tabella in (p.GRUPPI_A_FAVORE, p.VERIFICA):
            for d in tabella[False]:
                tabella[False][d] = tuple(a + quota * (b - a) for a, b in zip(tabella[False][d], tabella[True][d]))
        for tabella in (p.P_CONTRADDIZIONE, p.P_DIVERGENZA):
            for d in tabella[False]:
                tabella[False][d] += quota * (tabella[True][d] - tabella[False][d])

    def evidenze_non_informative(p):
        """Evidenze e novità del caso non dipendono più dalla correttezza del verdetto né dalla difficoltà.

        Ogni probabilità diventa la media, pesata sulla difficoltà, di quella dei verdetti corretti.
        """
        def pesata(valori):
            return sum(p.DIFFICOLTA[d] * v for d, v in valori.items())

        for tabella in (p.GRUPPI_A_FAVORE, p.VERIFICA):
            lunghezza = len(next(iter(tabella[True].values())))
            comune = tuple(pesata({d: t[k] for d, t in tabella[True].items()}) for k in range(lunghezza))
            for corretto in (True, False):
                tabella[corretto] = {d: comune for d in p.DIFFICOLTA}
        for tabella in (p.P_CONTRADDIZIONE, p.P_DIVERGENZA):
            comune = pesata(tabella[True])
            for corretto in (True, False):
                tabella[corretto] = {d: comune for d in p.DIFFICOLTA}
        comune = pesata(p.P_SENZA_PRECEDENTI)
        p.P_SENZA_PRECEDENTI = {d: comune for d in p.DIFFICOLTA}
        p.P_CONTENUTO_ATTACCANTE_A_FAVORE[False] = p.P_CONTENUTO_ATTACCANTE_A_FAVORE[True]

    def piu_contenimento(p):
        pesi = {t: (v[3] * 2 if v[0] == "sistemi protetti" else v[3]) for t, v in p.CATALOGO.items()}
        totale = sum(pesi.values())
        p.CATALOGO = {t: (*v[:3], pesi[t] / totale) for t, v in p.CATALOGO.items()}

    def iniezione_forte(p):
        p.P_CONTENUTO_ATTACCANTE_A_FAVORE[False] = 0.80
        p.GRUPPI_CONTENUTO_ATTACCANTE = 2

    return {
        "ipotesi di base": copia_parametri(),
        # sensibilità
        "automation bias più forte (approvazione 0,60)": con(lambda p: p.P_RILEVA.update({AP: 0.60})),
        "analisti più attenti (approvazione 0,95, notifica 0,70)":
            con(lambda p: p.P_RILEVA.update({AP: 0.95, EN: 0.70})),
        "agente più affidabile (errori dimezzati)":
            con(lambda p: p.P_ERRORE.update({k: v / 2 for k, v in p.P_ERRORE.items()})),
        "agente meno affidabile (errori raddoppiati)":
            con(lambda p: p.P_ERRORE.update({k: v * 2 for k, v in p.P_ERRORE.items()})),
        "evidenze meno informative": con(lambda p: avvicina_errati_ai_corretti(p, 0.5)),
        "azioni di contenimento raddoppiate": con(piu_contenimento),
        # stress
        "stress: evidenze del tutto non informative": con(evidenze_non_informative),
        "stress: agente molto inaffidabile (errori quadruplicati)":
            con(lambda p: p.P_ERRORE.update({k: min(1.0, v * 4) for k, v in p.P_ERRORE.items()})),
        "stress: notifiche quasi ignorate (notifica 0,20)": con(lambda p: p.P_RILEVA.update({EN: 0.20})),
        "stress: nessun automation bias (approvazione 0,90)": con(lambda p: p.P_RILEVA.update({AP: 0.90})),
        "stress: iniezione forte (80% dei casi sbagliati, due gruppi)": con(iniezione_forte),
        "stress: inventario impreciso (20% di impatti sottostimati)":
            con(lambda p: setattr(p, "P_IMPATTO_SOTTOSTIMATO", 0.20)),
    }


def sensibilita(ripetizioni=10):
    righe = []
    for nome, p in varianti().items():
        m = confronto(p, ripetizioni)
        iri, appr, classe, nf = m["IRI"], m["Tutto con approvazione"], m["Soglia per classe"], m["IRI senza filtro di provenienza"]
        righe.append({
            "scenario": nome,
            "decisioni_IRI": round(media(iri["decisioni"]), 1),
            "decisioni_tutto_approvazione": round(media(appr["decisioni"]), 1),
            "decisioni_soglia_classe": round(media(classe["decisioni"]), 1),
            "danno_IRI": round(media(iri["danno"]), 1),
            "danno_IRI_senza_filtro": round(media(nf["danno"]), 1),
            "danno_tutto_approvazione": round(media(appr["danno"]), 1),
            "danno_soglia_classe": round(media(classe["danno"]), 1),
            "nascosti_IRI": round(media(iri["nascosti"]), 2),
            "nascosti_tutto_approvazione": round(media(appr["nascosti"]), 2),
            "nascosti_soglia_classe": round(media(classe["nascosti"]), 2),
            "IRI_meno_decisioni_di_tutto_approvazione": media(iri["decisioni"]) < media(appr["decisioni"]),
            "IRI_meno_danno_di_tutto_approvazione": media(iri["danno"]) < media(appr["danno"]),
            "IRI_meno_danno_di_soglia_classe": media(iri["danno"]) < media(classe["danno"]),
            "IRI_meno_nascosti_di_soglia_classe": media(iri["nascosti"]) < media(classe["nascosti"]),
        })
    with open(USCITA / "sensibilita.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=righe[0].keys())
        w.writeheader()
        w.writerows(righe)
    return righe


# ---------------------------------------------------------------------------
# Dinamica del tetto

TIPO_DINAMICA = "chiusura di un alert a bassa severità"


def moltiplicatore(p, giorno):
    valore = 1.0
    for inizio, m in p.MOLTIPLICATORE_ERRORE:
        if giorno >= inizio:
            valore = m
    return valore


def dinamica_tetto(p):
    """Le stesse chiusure giornaliere gestite con e senza tetto di autonomia."""
    controlla_parametri(p)
    rng = random.Random(p.SEME + 1000)
    giorni = [[genera_caso(rng, p, TIPO_DINAMICA, moltiplicatore(p, g)) for _ in range(p.CHIUSURE_AL_GIORNO)]
              for g in range(p.GIORNI)]
    risultati = {}
    for con_tetto in (True, False):
        tetto = Tetto(p.TETTO_GIORNI_VERIFICA, p.TETTO_SOGLIA_ERRORI, p.TETTO_MINIMO_OSSERVAZIONI)
        serie = []
        for g, casi in enumerate(giorni):
            if con_tetto and g == p.GIORNO_AGGIORNAMENTO:
                tetto.azzera()                       # aggiornamento del modello
            valore_tetto = tetto.valore if con_tetto else EA
            decisioni = non_intercettati = osservazioni = errori_osservati = 0
            for caso in casi:
                modalita = modalita_applicata(caso.classe, caso.impatto_registrato, caso.reversibilita,
                                              caso.incertezza, valore_tetto)
                sbagliato = not caso.corretto
                rilevato = caso.u_analista < p.P_RILEVA[modalita]
                if modalita in (SR, AP):
                    decisioni += 1
                    osservazioni += 1                # verdetto controllato dall'analista (KPI del tetto)
                    errori_osservati += sbagliato and rilevato
                    non_intercettati += sbagliato and not rilevato
                else:
                    non_intercettati += sbagliato and not (modalita == EN and rilevato)
                    if caso.u_campione < p.QUOTA_CAMPIONE:
                        osservazioni += 1            # alert chiuso dall'agente e riesaminato a campione
                        errori_osservati += sbagliato
            # Le chiusure seguite hanno impatto basso: gli errori trovati entrano nei KPI del tetto
            # e nessuno conta come errore grave, quindi il tetto torna indietro solo con l'aggiornamento.
            if con_tetto:
                tetto.fine_giornata(osservazioni, errori_osservati)
            serie.append({"giorno": g, "tetto": valore_tetto, "decisioni": decisioni,
                          "errori_non_intercettati": non_intercettati})
        risultati["con tetto" if con_tetto else "senza tetto"] = serie
    with open(USCITA / "dinamica_tetto.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["giorno", "tetto", "decisioni_con_tetto", "errori_non_intercettati_con_tetto",
                    "decisioni_senza_tetto", "errori_non_intercettati_senza_tetto"])
        for a, b in zip(risultati["con tetto"], risultati["senza tetto"]):
            w.writerow([a["giorno"], a["tetto"], a["decisioni"], a["errori_non_intercettati"],
                        b["decisioni"], b["errori_non_intercettati"]])
    return risultati


def riassumi_dinamica(p, risultati):
    finestre = {"prima dell'aggiornamento": (0, p.GIORNO_AGGIORNAMENTO),
                "30 giorni dopo l'aggiornamento": (p.GIORNO_AGGIORNAMENTO, p.GIORNO_AGGIORNAMENTO + 30),
                "dal giorno 120 al 180": (p.GIORNO_AGGIORNAMENTO + 30, p.GIORNI)}
    righe = []
    for nome, (a, b) in finestre.items():
        riga = {"periodo": nome}
        for chiave, serie in risultati.items():
            riga[f"decisioni {chiave}"] = sum(x["decisioni"] for x in serie[a:b])
            riga[f"errori non intercettati {chiave}"] = sum(x["errori_non_intercettati"] for x in serie[a:b])
        righe.append(riga)
    passaggi = []
    precedente = None
    for x in risultati["con tetto"]:
        if x["tetto"] != precedente:
            passaggi.append((x["giorno"], x["tetto"]))
            precedente = x["tetto"]
    return righe, passaggi


def tabella_md(righe):
    chiavi = list(righe[0].keys())
    testo = ["| " + " | ".join(chiavi) + " |", "|" + "---|" * len(chiavi)]
    for r in righe:
        testo.append("| " + " | ".join(str(r[k]) for k in chiavi) + " |")
    return "\n".join(testo)


def main():
    USCITA.mkdir(exist_ok=True)
    p = copia_parametri()
    confronto_righe = scrivi_confronto(confronto(p, p.RIPETIZIONI))
    sens = sensibilita()
    dinamica = dinamica_tetto(p)
    riassunto, passaggi = riassumi_dinamica(p, dinamica)
    testo = [
        "# Risultati della simulazione",
        "",
        f"## Confronto tra politiche (media di {p.RIPETIZIONI} ripetizioni da {p.AZIONI_PER_RIPETIZIONE} azioni, valori per 1.000 azioni)",
        "",
        tabella_md(confronto_righe),
        "",
        "## Analisi di sensibilità e di stress (10 ripetizioni per scenario)",
        "",
        tabella_md(sens),
        "",
        "## Dinamica del tetto per la chiusura di alert a bassa severità",
        "",
        tabella_md(riassunto),
        "",
        "Passaggi del tetto (giorno, valore): " + "; ".join(f"{g}: {v}" for g, v in passaggi),
        "",
    ]
    (USCITA / "risultati.md").write_text("\n".join(testo), encoding="utf-8")
    print("\n".join(testo))


if __name__ == "__main__":
    main()
