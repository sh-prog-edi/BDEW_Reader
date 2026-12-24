"""EBD je Prozessschritt aus einer neueren Anwendungsübersicht."""

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.cockpit.ebd_vorlage import uebernimm_ebd  # noqa: E402


def schritt(nr=1, seq="Lieferende", ebd=(), listen=(), **mehr):
    return {"lfd_nr": nr, "pruefi": "55008", "sequenzdiagramm": seq, "prozessschritt": "2", "von": "NB", "an": "LF",
            "sparte_strom": True, "sparte_gas": False, "ebd": list(ebd), "codelisten": list(listen), **mehr}


def pid(*schritte, alt=False):
    return {"dokument": {"datei": "PID.pdf", "version": "3.3" if alt else "4.0", "stand": "19.11.2026"},
            "spalten_fehlend": ["code"] if alt else [], "prozessschritte": list(schritte)}


def ebd(name="Abmeldung prüfen", rolle="NB", abschnitt="AD: Lieferende"):
    return {"ebd": [{"code": "E_0609", "name": name, "pruefende_rolle": rolle, "abschnitt": abschnitt}],
            "codelisten": [{"code": "S_0055", "name": "Antwort", "abschnitt": abschnitt}]}


class TestVorlage(unittest.TestCase):
    def uebernimm(self, alt, neu, e_alt=None, e_neu=None):
        p = pid(copy.deepcopy(alt), alt=True)
        z = uebernimm_ebd(p, pid(neu), e_alt or ebd(), e_neu or ebd())
        return p["prozessschritte"][0], z

    def test_gleicher_schritt(self):
        s, z = self.uebernimm(schritt(seq="UF MaBiS_005 Liefer-ende"), schritt(9, ebd=["E_0609"], listen=["S_0055"]))
        self.assertEqual((s["ebd"], s["codelisten"]), (["E_0609"], ["S_0055"]))
        self.assertEqual(s["ebd_aus"], "Anwendungsübersicht 4.0 Stand 19.11.2026")
        self.assertEqual(z["uebernommen"], 1)

    def test_anderer_schritt(self):
        for anders in ({"prozessschritt": "3"}, {"an": "MSB"}, {"sparte_gas": True}, {"pruefi": "55009"}):
            with self.subTest(anders):
                s, z = self.uebernimm(schritt(**anders), schritt(ebd=["E_0609"]))
                self.assertEqual((s["ebd"], z["nicht_in_der_vorlage"]), ([], 1))

    def test_ohne_sequenzdiagramm(self):
        s, z = self.uebernimm(schritt(seq=""), schritt(seq="", ebd=["E_0609"]))
        self.assertEqual((s["ebd"], z["ohne_sequenzdiagramm"]), ([], 1))

    def test_schluessel_in_beiden_dokumenten(self):
        neu = schritt(ebd=["E_0609"])
        # umbenannt im selben Abschnitt oder verschoben unter demselben Namen: derselbe Schlüssel
        self.assertEqual(self.uebernimm(schritt(), neu, ebd("MMM-Rechnung prüfen"))[0]["ebd"], ["E_0609"])
        self.assertEqual(self.uebernimm(schritt(), neu, ebd("Abmeldung prüfen (Basiert auf Strom EBD: E_1", abschnitt="X"))[0]["ebd"],
                         ["E_0609"])
        # anderer Inhalt oder andere prüfende Rolle: nicht übernehmen, aber melden
        for e in (ebd("Rechnung prüfen", abschnitt="AD: X"), ebd(rolle="LF")):
            s, z = self.uebernimm(schritt(), neu, e)
            self.assertEqual((s["ebd"], [x["schluessel"] for x in z["schluessel_abweichend"]]), ([], ["E_0609"]))

    def test_uebersicht_mit_eigenen_ebd(self):
        with self.assertRaises(ValueError):
            uebernimm_ebd(pid(schritt()), pid(schritt()), ebd(), ebd())


if __name__ == "__main__":
    unittest.main()
