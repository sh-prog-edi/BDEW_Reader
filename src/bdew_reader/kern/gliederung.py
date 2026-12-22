"""Gliederung: nummerierte Überschriften und Inhaltsverzeichnis.

Überschriften stehen fett am linken Rand: 69,5 pt auf Hochformat-, 85,1 pt auf manchen
Querformatseiten (Konfigurationen S. 60, OBIS S. 34). Das Inhaltsverzeichnis dient als
Gegenprobe: Jedes dort genannte Kapitel muss im Rumpf gefunden werden – sonst hingen die
Tabellen eines übersehenen Kapitels am vorherigen.
"""

from __future__ import annotations

import re

from .seite import Wort, zeilen, zeilentext
from .umbruch import verbinde_zeile

RAND = 90.0   # pt: Überschriften beginnen links davon

_NUMMER = re.compile(r"^\d+(?:\.\d+)*$")
# „4.10Summenmessung …“: Nummer ohne Abstand am Titel (Lokationsbündelstrukturen S. 36)
_NUMMER_AM_WORT = re.compile(r"^(\d+(?:\.\d+)+)([A-ZÄÖÜ]\S*)$")
_EINTRAG = re.compile(r"^(?P<nummer>\d+(?:\.\d+)*)\s+(?P<titel>\D.*)$")
_SEITENZAHL = re.compile(r"\s*\.{2,}\s*(?P<seite>\d+)$")


def ueberschrift(z: list[Wort]) -> tuple[str, str] | None:
    """(Nummer, Titel) einer nummerierten fetten Überschrift; Zeilen des Inhaltsverzeichnisses nicht."""
    if len(z) < 2 or not all(w.fett for w in z) or z[0].x0 > RAND or any("..." in w.text for w in z):
        return None
    if _NUMMER.match(z[0].text):
        nummer, erstes = z[0].text, []
    elif m := _NUMMER_AM_WORT.match(z[0].text):
        nummer, erstes = m.group(1), [m.group(2)]
    else:
        return None
    titel = ""
    for i, zeile in enumerate(zeilen(z[1:])):
        text = " ".join((erstes if i == 0 else []) + [w.text for w in zeile])
        titel = verbinde_zeile(titel, text) if titel else text
    return nummer, titel


def mit_fortsetzung(z_liste: list[list[Wort]]) -> list[list[Wort]]:
    """Überschriften über zwei Zeilen: folgende fette Zeile, eingerückt bis zum Titel, direkt darunter."""
    ergebnis: list[list[Wort]] = []
    for z in z_liste:
        if (ergebnis and ueberschrift(ergebnis[-1]) and z and all(w.fett for w in z)
                and not ueberschrift(z) and not _NUMMER.match(z[0].text) and abs(z[0].x0 - ergebnis[-1][1].x0) < 3
                and 0 < z[0].oben - ergebnis[-1][0].oben < 20):
            ergebnis[-1] = ergebnis[-1] + z
            continue
        ergebnis.append(z)
    return ergebnis


class Inhaltsverzeichnis:
    """Sammelt die Einträge der zusammenhängenden Verzeichnisseiten am Dokumentanfang."""

    def __init__(self) -> None:
        self.eintraege: list[dict] = []
        self._offen: list[str] | None = None
        self._zu_ende = False

    def nimm(self, woerter: list[Wort]) -> bool:
        """True, wenn die Seite zum Inhaltsverzeichnis gehört (und damit nicht zum Rumpf)."""
        if self._zu_ende:
            return False
        texte = [zeilentext(z) for z in zeilen(woerter)]
        if not any(_SEITENZAHL.search(t) for t in texte):
            self._zu_ende = bool(self.eintraege)
            return False
        for t in texte:
            if m := _EINTRAG.match(t):
                self._offen = [m.group("nummer"), m.group("titel")]
            elif self._offen:
                self._offen[1] += " " + t
            if self._offen and (s := _SEITENZAHL.search(self._offen[1])):
                self.eintraege.append({"nummer": self._offen[0], "titel": self._offen[1][:s.start()].strip(),
                                       "seite": int(s.group("seite"))})
                self._offen = None
        return True

    def pruefe(self, gefunden: dict[str, int]) -> dict:
        """Vergleich mit den gefundenen Kapiteln {Nummer: Seite}."""
        return {
            "inhalt_eintraege": len(self.eintraege),
            "kapitel_fehlt": [e for e in self.eintraege if e["nummer"] not in gefunden],
            "kapitel_seite_abweichend": [
                {"nummer": e["nummer"], "inhalt": e["seite"], "gefunden": gefunden[e["nummer"]]}
                for e in self.eintraege if gefunden.get(e["nummer"], e["seite"]) != e["seite"]],
        }
