"""Aussagen des Fließtexts zu einzelnen Fehlercodes (APERAK, CONTRL).

„… keine Syntaxfehlermeldung mit dem Fehlercode 26 (= Duplikat gefunden) versenden.“ steht nur im Text
der Kapitel, nicht in der Anwendungsübersicht. Gesammelt wird je Code der ganze Absatz.
"""

from __future__ import annotations

import re

from bdew_reader.kern import Seite, zeilen
from bdew_reader.kern.umbruch import verbinde_zeile

SCHRIFT_AB = 11.0        # Fließtext 12 pt; Kopf- und Fußzeile, Fußnoten und Tabellen sind kleiner
ABSATZ_LUECKE = 6.0      # pt zwischen zwei Zeilen; innerhalb eines Absatzes 4 pt
_AUFZAEHLUNG = re.compile(r"^[›•–-]\s+")
_NENNUNG = re.compile(r"Fehlercodes?\s+((?:Z\d{2}|\d{1,3})(?:(?:,\s*|\s+(?:und|oder|bzw\.)\s+)(?:Z\d{2}|\d{1,3}))*)(?![\w.])")
_CODE = re.compile(r"Z\d{2}|\d{1,3}")


class Fliesstext:
    """Sammelt die Absätze seitenübergreifend; Tabellenseiten nicht übergeben."""

    def __init__(self) -> None:
        self.absaetze: list[dict] = []
        self._offen = False

    def unterbrich(self) -> None:
        """Seite ohne Fließtext (Tabelle): Der nächste Absatz beginnt neu."""
        self._offen = False

    def nimm(self, seite: Seite) -> None:
        unten: float | None = None               # Unterkante der vorigen Zeile dieser Seite
        for z in zeilen([w for w in seite.woerter if w.groesse >= SCHRIFT_AB]):
            text = " ".join(w.text for w in z)
            if all(w.fett for w in z):           # Überschrift
                self._offen, unten = False, z[0].unten
                continue
            if unten is None:                    # oben auf der Seite: läuft der Absatz der Vorseite weiter?
                weiter = self._offen and not re.search(r"[.:!?]$", self.absaetze[-1]["text"])
            else:
                weiter = self._offen and z[0].oben - unten < ABSATZ_LUECKE
            if weiter and not _AUFZAEHLUNG.match(text):
                self.absaetze[-1]["text"] = verbinde_zeile(self.absaetze[-1]["text"], text)
            else:
                self.absaetze.append({"text": _AUFZAEHLUNG.sub("", text), "seite": seite.nummer})
            self._offen, unten = True, z[0].unten

    def fehlercode_hinweise(self) -> list[dict]:
        """Je Code und Absatz ein Eintrag; derselbe Absatz in mehreren Kapiteln steht einmal, mit allen Seiten."""
        ergebnis: dict[tuple[str, str], dict] = {}
        for a in self.absaetze:
            codes = [c for m in _NENNUNG.finditer(a["text"]) for c in _CODE.findall(m[1])]
            for code in dict.fromkeys(codes):
                e = ergebnis.setdefault((code, a["text"]), {"code": code, "text": a["text"], "seiten": []})
                if a["seite"] not in e["seiten"]:
                    e["seiten"].append(a["seite"])
        return sorted(ergebnis.values(), key=lambda e: (len(e["code"]), e["code"], e["seiten"]))
