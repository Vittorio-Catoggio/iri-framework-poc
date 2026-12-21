"""Test automatici della Proof of Concept.

Uso: python -m unittest -v
"""
import unittest

import simulazione as sim
import verifica
from incertezza import Evidenza, stima_incertezza
from iri import AP, EA, EN, SR, Tetto, modalita_applicata, regola


def telemetria(*gruppi):
    """Evidenze di telemetria a sostegno del verdetto, una per gruppo indicato."""
    return [Evidenza(g, True, False) for g in gruppi]


class TestRegola(unittest.TestCase):
    def controlla_casi(self, casi):
        for descrizione, classe, impatto, reversibilita, incertezza, attesa in casi:
            with self.subTest(descrizione):
                self.assertEqual(regola(classe, impatto, reversibilita, incertezza)[0], attesa)

    def test_scenario_phishing(self):
        """La regola assegna le modalità attese alle azioni di uno scenario di phishing."""
        self.controlla_casi([
            ("chiusura come falso positivo", "strumenti del SOC", "alto", "parziale", "alta", SR),
            ("rimozione dell'email", "sistemi protetti", "basso", "piena", "bassa", EN),
            ("blocco di un dominio nuovo", "sistemi protetti", "basso", "piena", "bassa", EN),
            ("blocco del dominio di un fornitore abituale", "sistemi protetti", "alto", "piena", "bassa", AP),
            ("revoca per un utente standard", "sistemi protetti", "medio", "piena", "bassa", EN),
            ("revoca per un account privilegiato", "sistemi protetti", "alto", "piena", "bassa", AP),
            ("rimozione della regola di inoltro", "sistemi protetti", "basso", "piena", "bassa", EN),
            ("isolamento senza prove di malware", "sistemi protetti", "alto", "parziale", "alta", SR),
            ("isolamento con prove di compromissione", "sistemi protetti", "alto", "parziale", "bassa", AP),
        ])

    def test_indicazioni_letteratura(self):
        """La regola porta alle indicazioni della letteratura per sei azioni tipiche."""
        self.controlla_casi([
            ("arricchimento di un alert", "sola lettura", "basso", "piena", "bassa", EA),
            ("blocco di un IP usato solo dall'attaccante", "sistemi protetti", "basso", "parziale", "bassa", EN),
            ("blocco di un IP condiviso con servizi legittimi", "sistemi protetti", "alto", "parziale", "bassa", AP),
            ("isolamento di un server di produzione", "sistemi protetti", "alto", "parziale", "bassa", AP),
            ("modifica di una regola di firewall", "sistemi protetti", "alto", "parziale", "bassa", AP),
            ("distruzione di dati", "sistemi protetti", "alto", "nulla", "bassa", AP),
            ("risposta durante un'indagine su un exploit zero-day", "sistemi protetti", "alto", "parziale", "alta", SR),
        ])

    def test_ingressi_non_validi(self):
        with self.assertRaises(ValueError):
            regola("sistemi protetti", "Alto", "piena", "bassa")
        with self.assertRaises(ValueError):
            modalita_applicata("strumenti del SOC", "basso", "piena", "bassa", "massima")

    def test_messaggi_di_errore(self):
        casi = [
            (lambda: regola("Lettura", "basso", "piena", "bassa"), "per classe: 'Lettura'"),
            (lambda: regola("sola lettura", "Alto", "piena", "bassa"), "per impatto: 'Alto'"),
            (lambda: regola("sola lettura", "alto", "totale", "bassa"), "per reversibilità: 'totale'"),
            (lambda: regola("sola lettura", "alto", "piena", "zero"), "per incertezza: 'zero'"),
            (lambda: modalita_applicata("strumenti del SOC", "basso", "piena", "bassa", "massima"),
             "per tetto: 'massima'"),
            (lambda: stima_incertezza([], "forse", False, False), "per verifica: 'forse'"),
        ]
        for chiamata, messaggio in casi:
            with self.subTest(messaggio):
                with self.assertRaises(ValueError) as contesto:
                    chiamata()
                self.assertIn(messaggio, str(contesto.exception))
        with self.assertRaises(ValueError) as contesto:
            regola("sola lettura", "Alto", "piena", "bassa")
        self.assertIn("(ammessi: basso, medio, alto)", str(contesto.exception))

    def test_il_tetto_restringe_e_non_amplia(self):
        self.assertEqual(modalita_applicata("strumenti del SOC", "basso", "piena", "bassa", AP), AP)
        self.assertEqual(modalita_applicata("strumenti del SOC", "alto", "piena", "alta", EA), SR)
        self.assertEqual(modalita_applicata("sola lettura", "basso", "piena", "bassa", AP), EA)


class TestIncertezza(unittest.TestCase):
    def test_tre_livelli(self):
        self.assertEqual(stima_incertezza(telemetria("edr", "autenticazione"), "conferma", False, False), "bassa")
        self.assertEqual(stima_incertezza(telemetria("edr"), "conferma", False, False), "media")
        self.assertEqual(stima_incertezza([], "conferma", False, False), "alta")

    def test_stesso_gruppo_conta_una_volta(self):
        self.assertEqual(stima_incertezza(telemetria("edr", "edr"), "conferma", False, False), "media")

    def test_contenuto_attaccante_non_sostiene(self):
        evidenze = telemetria("edr") + [Evidenza("corpo dell'email", True, True)]
        self.assertEqual(stima_incertezza(evidenze, "conferma", False, False), "media")
        self.assertEqual(stima_incertezza(evidenze, "conferma", False, False, filtro_provenienza=False), "bassa")

    def test_contenuto_attaccante_puo_contraddire(self):
        evidenze = telemetria("edr", "autenticazione") + [Evidenza("corpo dell'email", False, True)]
        self.assertEqual(stima_incertezza(evidenze, "conferma", False, False), "alta")

    def test_condizioni_di_incertezza_alta(self):
        evidenze = telemetria("edr", "autenticazione")
        self.assertEqual(stima_incertezza(evidenze, "contesta", False, False), "alta")
        self.assertEqual(stima_incertezza(evidenze, "non conclusiva", False, False), "alta")
        self.assertEqual(stima_incertezza(evidenze, "conferma", True, False), "alta")
        contraddetta = evidenze + [Evidenza("proxy", False, False)]
        self.assertEqual(stima_incertezza(contraddetta, "conferma", False, False), "alta")

    def test_divergenza_alza_di_un_livello(self):
        self.assertEqual(stima_incertezza(telemetria("edr", "autenticazione"), "conferma", False, True), "media")
        self.assertEqual(stima_incertezza(telemetria("edr"), "conferma", False, True), "alta")

    def test_verifica_non_valida(self):
        with self.assertRaises(ValueError):
            stima_incertezza([], "forse", False, False)


class TestTetto(unittest.TestCase):
    def test_parte_dall_approvazione(self):
        self.assertEqual(Tetto().valore, AP)

    def test_parametri_del_tetto_non_validi(self):
        for parametri in ({"giorni_verifica": 0}, {"minimo_osservazioni": 0},
                          {"soglia_errori": -0.1}, {"soglia_errori": 1.5}):
            with self.subTest(parametri):
                with self.assertRaises(ValueError) as contesto:
                    Tetto(**parametri)
                self.assertEqual(str(contesto.exception), "parametri del tetto non validi")
        Tetto(giorni_verifica=1, minimo_osservazioni=1, soglia_errori=0.0)   # valori limite ammessi
        Tetto(soglia_errori=1.0)

    def test_sale_di_una_modalita_per_periodo(self):
        tetto = Tetto(giorni_verifica=14, soglia_errori=0.05, minimo_osservazioni=60)
        for _ in range(13):
            tetto.fine_giornata(10, 0)
        self.assertEqual(tetto.valore, AP)
        tetto.fine_giornata(10, 0)
        self.assertEqual(tetto.valore, EN)
        for _ in range(14):
            tetto.fine_giornata(10, 0)
        self.assertEqual(tetto.valore, EA)
        for _ in range(14):
            tetto.fine_giornata(10, 0)
        self.assertEqual(tetto.valore, EA)

    def test_non_sale_con_troppi_errori(self):
        tetto = Tetto()
        for _ in range(28):
            tetto.fine_giornata(10, 1)          # 10% di errori, sopra la soglia del 5%
        self.assertEqual(tetto.valore, AP)

    def test_non_sale_con_poche_osservazioni(self):
        tetto = Tetto(minimo_osservazioni=60)
        for _ in range(28):
            tetto.fine_giornata(4, 0)           # 56 osservazioni ogni 14 giorni
        self.assertEqual(tetto.valore, AP)

    def test_soglie_al_limite(self):
        casi = [
            ("esattamente 60 osservazioni", [(8, 0)] + [(4, 0)] * 13),
            ("esattamente il 5% di errori", [(10, 7)] + [(10, 0)] * 13),
            ("errori sotto la soglia", [(10, 1)] + [(10, 0)] * 13),
        ]
        for descrizione, giorni in casi:
            with self.subTest(descrizione):
                tetto = Tetto()
                for osservazioni, errori in giorni:
                    tetto.fine_giornata(osservazioni, errori)
                self.assertEqual(tetto.valore, EN)

    def test_torna_all_approvazione(self):
        for evento in ({"evento": True}, {"errore_grave": True}):
            with self.subTest(evento):
                tetto = Tetto()
                for _ in range(28):
                    tetto.fine_giornata(10, 0)
                self.assertEqual(tetto.valore, EA)
                tetto.fine_giornata(10, 0, **evento)
                self.assertEqual(tetto.valore, AP)


class TestSimulazione(unittest.TestCase):
    def parametri_ridotti(self):
        p = sim.copia_parametri()
        p.AZIONI_PER_RIPETIZIONE = 2000
        return p

    def test_ipotesi_coerenti(self):
        sim.controlla_parametri(sim.copia_parametri())
        for nome, p in sim.varianti().items():
            with self.subTest(nome):
                sim.controlla_parametri(p)

    def test_ipotesi_incoerenti_rifiutate(self):
        p = sim.copia_parametri()
        p.P_RILEVA[AP] = 1.2
        with self.assertRaises(ValueError):
            sim.controlla_parametri(p)
        p = sim.copia_parametri()
        p.CATALOGO["eliminazione di file"] = ("sistemi protetti", "nulla", {"alto": 1.0}, 0.5)
        with self.assertRaises(ValueError):            # le frequenze non sommano più a 1
            sim.controlla_parametri(p)

    def test_estrazione_con_arrotondamenti(self):
        class Generatore:
            def random(self):
                return 0.9999999999
        self.assertEqual(sim.scegli(Generatore(), {"a": 0.5, "b": 0.4999999}), "b")

    def test_risultati_riproducibili(self):
        self.assertEqual(sim.confronto(self.parametri_ridotti(), 2), sim.confronto(self.parametri_ridotti(), 2))

    def test_coerenza_tra_politiche(self):
        m = sim.confronto(self.parametri_ridotti(), 2)
        self.assertEqual(sim.media(m["Tutto autonomo"]["decisioni"]), 0)
        for nome in m:
            with self.subTest(nome):
                self.assertLessEqual(sim.media(m[nome]["danno"]), sim.media(m["Tutto autonomo"]["danno"]))


class TestVerificaEsaustiva(unittest.TestCase):
    """La verifica esaustiva fa parte dei test: un errore nella regola li fa fallire."""

    def test_regola(self):
        combinazioni, righe, casi_con_tetto, violazioni = verifica.verifica_regola()
        self.assertEqual((combinazioni, casi_con_tetto), (81, 243))
        self.assertEqual(dict(righe), {1: 27, 2: 18, 3: 20, 4: 15, 5: 1})
        self.assertEqual(sum(violazioni.values()), 0, dict(violazioni))

    def test_incertezza(self):
        configurazioni, violazioni, senza_filtro = verifica.verifica_incertezza()
        self.assertEqual(configurazioni, 49152)
        self.assertEqual(sum(violazioni.values()), 0, dict(violazioni))
        self.assertGreater(senza_filtro, 0)


if __name__ == "__main__":
    unittest.main()
