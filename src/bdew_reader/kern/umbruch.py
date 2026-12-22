"""Zeilen einer Zelle verbinden: Silbentrennung, Umbruch ohne Trennstrich.

Gemeinsam für alle Leser mit schmalen Tabellenspalten (AHB, PID-Übersicht …).
"""

from __future__ import annotations

import re

from .seite import Seite, zeilen
from .text import verbinde

# Silbentrennung am Zeilenende („vor-“ + „handen“); Ergänzungsstrich („Ein- und Auszug“)
# und Bindestrich-Ketten („Ad-“ + „hoc-Steuerkanal“) bleiben
_TRENNUNG = re.compile(r"[a-zäöüß]-$")
_ERGAENZUNG = {"und", "oder", "bzw.", "sowie", "bis"}


# In schmalen Spalten brechen lange Wörter ohne Trennstrich um („normierte|r“,
# „Nachrichtenbeschreibun|g“). Erkennung: das letzte Wort reicht bis an den
# Spaltenrand, ist lang, endet auf einen Kleinbuchstaben, und die Folgezeile
# beginnt klein.
UMBRUCH_RAND = 6.0
# Vorläufige Marke für eine solche Stelle; aufgelöst wird am Ende mit dem
# Wortschatz des ganzen Dokuments (``loese_umbrueche``)
UMBRUCH = "\u200b"
_KURZE_WOERTER = {"zu", "in", "an", "um", "ab", "ob", "im", "am", "da", "so", "es", "er", "ja"}
UMBRUCH_WORTLAENGE = 8


def _umbruch_ohne_strich(vorher: str, letztes_x1: float, rand: float, danach: str) -> bool:
    if not vorher or not danach:
        return False
    letztes = vorher.rsplit(" ", 1)[-1]
    if letztes_x1 < rand - UMBRUCH_RAND or len(letztes) < UMBRUCH_WORTLAENGE:
        return False
    # Pfade umbrechen auch vor dem Schrägstrich („/maloId/…Negative|/“, PID-Übersicht)
    if letztes.startswith("/") and danach[:1] == "/":
        return True
    return letztes[-1].islower() and danach[:1].islower()


def _wortkern(text: str) -> str:
    return text.strip(".,;:()[]„“\"'/")


def loese_umbrueche(text: str, wortschatz: set[str], mitten: set[str] | None = None) -> str:
    """Löst Marken für Umbrüche ohne Trennstrich auf. Zusammengezogen wird, wenn
    das ganze Wort sonst im Dokument vorkommt, das Bruchstück nur 1–2 Buchstaben
    hat oder das Bruchstück nirgends mitten in einer Zeile steht (also nur als
    Rest eines umbrochenen Wortes vorkommt, z. B. „rmeldung“); sonst Leerzeichen
    („Nachrichtenaussteller| bzw.“)."""
    if UMBRUCH not in text:
        return text
    teile = text.split(UMBRUCH)
    ergebnis = teile[0]
    for teil in teile[1:]:
        links = ergebnis.rsplit(" ", 1)[-1]
        rechts = teil.split(" ", 1)[0]
        kern_rechts = _wortkern(rechts)
        zusammen = _wortkern(links + rechts)
        nur_rest = mitten is not None and kern_rechts not in mitten
        if zusammen in wortschatz or nur_rest or (len(kern_rechts) <= 2 and kern_rechts not in _KURZE_WOERTER):
            ergebnis += teil
        else:
            ergebnis += " " + teil
    return ergebnis


def wortschatz_der_seite(seite: Seite) -> tuple[set[str], set[str]]:
    """(alle Wörter, Wörter mitten in einer Zeile) der Seite."""
    alle, mitten = set(), set()
    for z in zeilen(seite.woerter):
        for i, w in enumerate(z):
            k = _wortkern(w.text)
            alle.add(k)
            if i > 0:
                mitten.add(k)
    return alle, mitten


def verbinde_zeile(vorher: str, danach: str) -> str:
    """Verbindet Zeilen einer Zelle; hebt die Silbentrennung zwischen Kleinbuchstaben auf."""
    erstes = danach.split(" ", 1)[0] if danach else ""
    # Folgewort mit eigenem Bindestrich im Wort: Kette wie „Ad-|hoc-Steuerkanal“,
    # „Lieferanten-ausfall-arbeits-|summen-zeitreihe“, Strich bleibt
    kette = re.search(r"-[A-Za-zÄÖÜäöüß0-9]", erstes) is not None
    if _TRENNUNG.search(vorher) and erstes[:1].islower() and erstes not in _ERGAENZUNG and not kette:
        return vorher[:-1] + danach
    if vorher.endswith("-") and erstes in _ERGAENZUNG:
        return vorher + " " + danach
    # „Syntaxfehler|-meldung“ (nicht bei einem Aufzählungsstrich „- Marktlokationen“)
    if vorher and danach.startswith("-") and danach[1:2].isalpha() and vorher[-1].isalpha():
        return vorher + danach
    return verbinde(vorher, danach)
