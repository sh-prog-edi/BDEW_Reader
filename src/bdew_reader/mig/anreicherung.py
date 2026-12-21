"""Abgeleitete Angaben je Segment: Kennung und Bezüge aus der Bemerkung."""

from __future__ import annotations

import re

from .modell import Element, Segment

# Verweise auf Datenelemente („DE3039“, „DE 1154“) und Datenelementgruppen („C517“)
_VERWEIS_DE = re.compile(r"\bDE\s?(\d{4})\b")
_VERWEIS_DEG = re.compile(r"\b([CS]\d{3})\b")


def kennung(segment: Segment, mehrfach: bool = True) -> str:
    """Segmentkennung aus dem Qualifier.

    Kommt ein Segment im Dokument mehrfach vor (BDEW führt jede Ausprägung als
    eigene Nr) und steht an seiner ersten Stelle (bzw. in der ersten Komponente
    der ersten Datenelementgruppe) genau ein Code, ist das der Qualifier:
    ``NAD+MS``, ``RFF+AGO``, ``DTM+137``. Sonst nur die Segmentkennung (``BGM``).
    """
    if not mehrfach or not segment.elemente:
        return segment.bez
    erstes = segment.elemente[0]
    if erstes.art == "gruppe":
        if not erstes.komponenten:
            return segment.bez
        erstes = erstes.komponenten[0]
    if len(erstes.codes) == 1:
        return f"{segment.bez}+{erstes.codes[0].code}"
    return segment.bez


def _alle_elemente(elemente: list[Element]):
    for e in elemente:
        yield e
        yield from e.komponenten


_ORDNUNG = {"erste": 1, "zweite": 2, "dritte": 3, "vierte": 4, "fünfte": 5}
_VERWEIS_ORDNUNG = re.compile(r"\b(erste|zweite|dritte|vierte|fünfte)[nrsm]?\s+DE\s?(\d{4})\b", re.IGNORECASE)
# Absatz, der sich auf den vorigen bezieht („Diese Information wird in DE1154 übermittelt.“)
_RUECKBEZUG = re.compile(r"^(?:Diese[rsmn]?|Dies|Dabei|Hierbei)\b")


def _abschnitte(bemerkung: str) -> list[str]:
    """Absätze der Bemerkung; ein Absatz mit Rückbezug wird mit dem vorigen verbunden."""
    absaetze = [a.strip() for a in bemerkung.split("\n") if a.strip()]
    ergebnis: list[str] = []
    for i, a in enumerate(absaetze):
        if i > 0 and _RUECKBEZUG.match(a):
            ergebnis.append(f"{absaetze[i - 1]}\n{a}")
        else:
            ergebnis.append(a)
    return ergebnis


def ordne_bemerkung_zu(segment: Segment) -> None:
    """Hängt Absätze der Bemerkung, die ein Datenelement oder eine
    Datenelementgruppe des Segments nennen, an dieses Element an.

    - Zugeordnet wird der ganze Absatz (Kontext), bei Rückbezug („Diese …“)
      zusammen mit dem vorigen Absatz.
    - Kommt ein Datenelement mehrfach vor (z. B. DE4440 in FTX), wählen
      Ordnungszahlen („Erstes DE4440“, „im zweiten DE4440“) das Vorkommen aus.
    """
    if not segment.bemerkung:
        return
    nach_bez: dict[str, list[Element]] = {}
    for e in _alle_elemente(segment.elemente):
        nach_bez.setdefault(e.bez, []).append(e)
    for abschnitt in _abschnitte(segment.bemerkung):
        mit_ordnung: dict[str, set[int]] = {}
        for wort, bez in _VERWEIS_ORDNUNG.findall(abschnitt):
            mit_ordnung.setdefault(bez, set()).add(_ORDNUNG[wort.lower()])
        ohne_ordnung = _VERWEIS_ORDNUNG.sub("", abschnitt)
        genannt = set(_VERWEIS_DE.findall(abschnitt)) | set(_VERWEIS_DEG.findall(abschnitt))
        for bez in genannt:
            kandidaten = nach_bez.get(bez, [])
            if bez in mit_ordnung and not re.search(rf"\bDE\s?{bez}\b", ohne_ordnung):
                kandidaten = [e for i, e in enumerate(kandidaten, 1) if i in mit_ordnung[bez]]
            for e in kandidaten:
                if abschnitt not in e.bezuege_bemerkung:
                    e.bezuege_bemerkung.append(abschnitt)


def reichere_an(segmente: list[Segment]) -> None:
    anzahl: dict[str, int] = {}
    for s in segmente:
        anzahl[s.bez] = anzahl.get(s.bez, 0) + 1
    for s in segmente:
        s.kennung = kennung(s, anzahl[s.bez] > 1)
        ordne_bemerkung_zu(s)
