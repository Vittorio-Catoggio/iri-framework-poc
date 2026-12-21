"""Test basati sulle proprietà: Hypothesis genera a caso migliaia di ingressi
e controlla che le proprietà della regola, del metodo per l'incertezza e della
simulazione valgano per ciascuno.

Uso: python -m unittest -v test_proprieta
"""
import unittest

try:
    from hypothesis import given, settings
    from hypothesis import strategies as st
except ImportError:  # Hypothesis serve solo per questi test: senza, gli altri girano lo stesso
    raise unittest.SkipTest("Hypothesis non installato: pip install -r requirements-dev.txt")

import simulazione as sim
from incertezza import VERIFICHE, Evidenza, stima_incertezza
from iri import (AP, CLASSI, EA, EN, IMPATTO, INCERTEZZA, MODALITA, REVERSIBILITA, SR,
                 autonomia, modalita_applicata, regola)

COMBINAZIONI = st.tuples(st.sampled_from(CLASSI), st.sampled_from(IMPATTO),
                         st.sampled_from(REVERSIBILITA), st.sampled_from(INCERTEZZA))
EVIDENZA = st.builds(Evidenza, gruppo=st.sampled_from([f"gruppo {k}" for k in range(6)]),
                     sostiene=st.booleans(), controllata_da_attaccante=st.booleans())
CONTESTO = st.tuples(st.lists(EVIDENZA, max_size=15), st.sampled_from(VERIFICHE),
                     st.booleans(), st.booleans())


def livello(*argomenti, **opzioni):
    return INCERTEZZA.index(stima_incertezza(*argomenti, **opzioni))


@settings(max_examples=2000)
@given(COMBINAZIONI, st.sampled_from(MODALITA))
def tetto_e_garanzie(combinazione, tetto):
    classe, impatto, reversibilita, _ = combinazione
    modalita = modalita_applicata(*combinazione, tetto)
    assert autonomia(modalita) <= autonomia(regola(*combinazione)[0])
    if classe != "sola lettura" and (impatto == "alto" or reversibilita == "nulla"):
        assert modalita in (SR, AP)
    if classe == "sistemi protetti":
        assert modalita != EA


@settings(max_examples=3000)
@given(CONTESTO, EVIDENZA)
def una_evidenza_in_piu(contesto, nuova):
    evidenze, verifica, senza_precedenti, divergenza = contesto
    prima = livello(evidenze, verifica, senza_precedenti, divergenza)
    dopo = livello(evidenze + [nuova], verifica, senza_precedenti, divergenza)
    if nuova.controllata_da_attaccante and nuova.sostiene:
        assert dopo == prima          # il contenuto dell'attaccante non sostiene mai
    elif not nuova.sostiene:
        assert dopo >= prima          # una contraddizione non abbassa mai l'incertezza
    else:
        assert dopo <= prima          # un sostegno della telemetria non la alza mai


@settings(max_examples=3000)
@given(CONTESTO)
def segnali_che_possono_solo_alzare(contesto):
    evidenze, verifica, senza_precedenti, divergenza = contesto
    base = livello(evidenze, verifica, senza_precedenti, divergenza)
    assert livello(evidenze, verifica, senza_precedenti, True) >= base
    assert livello(evidenze, verifica, True, divergenza) >= base
    if verifica == "conferma":
        for altra in ("contesta", "non conclusiva"):
            assert livello(evidenze, altra, senza_precedenti, divergenza) >= base


@settings(max_examples=60, deadline=None)
@given(st.floats(0, 1), st.floats(0, 1), st.floats(0, 1), st.floats(0, 1), st.floats(0, 1),
       st.integers(0, 10_000))
def simulazione_con_ipotesi_casuali(p_sr, p_ap, p_en, p_errore, residuo, seme):
    p = sim.copia_parametri()
    p.AZIONI_PER_RIPETIZIONE = 400
    p.SEME = seme
    p.P_RILEVA.update({SR: p_sr, AP: p_ap, EN: p_en})
    p.P_ERRORE = {d: p_errore for d in p.P_ERRORE}
    p.DANNO_RESIDUO = {"piena": residuo, "parziale": max(residuo, 0.5), "nulla": 1.0}
    valore = {nome: {k: v[0] for k, v in misure.items()} for nome, misure in sim.confronto(p, 1).items()}
    assert valore["Tutto autonomo"]["decisioni"] == 0
    for misure in valore.values():
        assert 0 <= misure["danno"] <= valore["Tutto autonomo"]["danno"] + 1e-9
        assert misure["nascosti"] <= valore["Tutto autonomo"]["nascosti"] + 1e-9
    assert valore["IRI"]["decisioni"] <= valore["Tutto con approvazione"]["decisioni"]


class TestProprieta(unittest.TestCase):
    def test_tetto_e_garanzie(self):
        tetto_e_garanzie()

    def test_una_evidenza_in_piu(self):
        una_evidenza_in_piu()

    def test_segnali_che_possono_solo_alzare(self):
        segnali_che_possono_solo_alzare()

    def test_simulazione_con_ipotesi_casuali(self):
        simulazione_con_ipotesi_casuali()


if __name__ == "__main__":
    unittest.main()
