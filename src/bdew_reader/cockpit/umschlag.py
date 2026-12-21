"""Umschlag einer Nachricht: Service-Segmente UNA, UNB, UNZ zuordnen.

Die MIG enthalten UNA/UNB/UNZ in der Regel nicht (Ausnahme: MSCONS führt
UNB und UNZ selbst). Maßgeblich dafür sind die Allgemeinen Festlegungen.

Regel:
- Führt das MIG ein Service-Segment selbst, gilt das MIG (spezielleres Dokument).
- Sonst wird das Segment aus den Allgemeinen Festlegungen übernommen.
- Abweichungen zwischen MIG und Allgemeinen Festlegungen werden gemeldet.

Die Nr wird nicht erfunden: Segmente aus den Allgemeinen Festlegungen behalten
deren Nr („1“, „2“, „1141“).

Begründete Abweichung: Nennt die Bemerkung der Allgemeinen Festlegungen zum
abweichenden Datenelement die Nachricht selbst (z. B. DE0026: „In der Nachricht
MSCONS ist eine Angabe erforderlich.“), wird der Absatz als Begründung mitgegeben.
"""

from __future__ import annotations

import copy
import re

UMSCHLAG = (("UNA", "vor"), ("UNB", "vor"), ("UNZ", "nach"))
VORRANG = "Service-Segmente des MIG vor denen der Allgemeinen Festlegungen"

_KOPFFELDER = ("status_std", "maxwdh_std", "status_bdew", "maxwdh_bdew", "ebene", "name")
_ELEMENTFELDER = ("status_std", "status_bdew", "format_std", "format_bdew")


def _flach(segment: dict) -> list[dict]:
    ergebnis = []
    for e in segment.get("elemente", []):
        ergebnis.append(e)
        ergebnis.extend(e.get("komponenten", []))
    return ergebnis


def _begruendung(af_element: dict, nachricht: str | None) -> str | None:
    """Absatz der AF-Bemerkung zum Element, der die Nachricht nennt."""
    if not nachricht:
        return None
    muster = re.compile(rf"\b{re.escape(nachricht)}\b")
    for absatz in af_element.get("bezuege_bemerkung", []):
        if muster.search(absatz):
            return absatz
    return None


def _befund(text: str, begruendung: str | None = None) -> dict:
    return {"text": text, "begruendung": begruendung}


def vergleiche(mig_segment: dict, af_segment: dict, nachricht: str | None = None) -> list[dict]:
    """Unterschiede zwischen dem Service-Segment des MIG und dem der Allgemeinen Festlegungen.

    ``nachricht``: Nachrichtentyp (z. B. ``MSCONS``) für die Suche nach einer Begründung.
    Ergebnis: Liste von ``{"text": …, "begruendung": Absatz oder None}``.
    """
    bez = mig_segment["bez"]
    befunde = []
    for feld in _KOPFFELDER:
        if mig_segment.get(feld) != af_segment.get(feld):
            befunde.append(_befund(f"{bez}: {feld} MIG={mig_segment.get(feld)!r}, AF={af_segment.get(feld)!r}"))
    a, b = _flach(mig_segment), _flach(af_segment)
    if [(e["stelle"], e["bez"]) for e in a] != [(e["stelle"], e["bez"]) for e in b]:
        befunde.append(_befund(f"{bez}: Datenelemente verschieden, MIG={[e['bez'] for e in a]}, "
                               f"AF={[e['bez'] for e in b]}"))
        return befunde
    for x, y in zip(a, b):
        ort = f"{bez} {x['bez']} {x['stelle']}"
        grund = _begruendung(y, nachricht)
        for feld in _ELEMENTFELDER:
            if x.get(feld, "") != y.get(feld, ""):
                befunde.append(_befund(f"{ort}: {feld} MIG={x.get(feld, '')!r}, AF={y.get(feld, '')!r}", grund))
        codes_x = [c["code"] for c in x.get("codes", [])]
        codes_y = [c["code"] for c in y.get("codes", [])]
        if codes_x != codes_y:
            befunde.append(_befund(f"{ort}: Codes MIG={codes_x}, AF={codes_y}", grund))
    return befunde


def ordne_umschlag_zu(mig: dict, service: dict) -> dict:
    """Ergänzt die MIG-Ausgabe um den Schlüssel ``umschlag``.

    ``mig``: Ausgabe von ``lies_mig``; ``service``: Ausgabe von ``lies_servicesegmente``.
    Gibt ``mig`` (verändert) zurück.
    """
    af = {s["bez"]: s for s in service.get("segmente", [])}
    eigene = {s["bez"]: s for s in mig.get("segmente", []) if s["bez"] in af or s["bez"] in ("UNA", "UNB", "UNZ")}
    umschlag = {
        "quelle": service.get("dokument", {}),
        "vorrang": VORRANG,
        "vor": [],
        "nach": [],
        "fehlt": [],
        "abweichungen": [],
    }
    for bez, lage in UMSCHLAG:
        if bez in eigene:
            segment, herkunft = eigene[bez], "mig"
            if bez in af:
                nachricht = mig.get("dokument", {}).get("format") or None
                umschlag["abweichungen"].extend(vergleiche(segment, af[bez], nachricht))
        elif bez in af:
            segment, herkunft = af[bez], "allgemeine_festlegungen"
        else:
            umschlag["fehlt"].append(bez)
            continue
        umschlag[lage].append({"bez": bez, "herkunft": herkunft, "segment": copy.deepcopy(segment)})
    mig["umschlag"] = umschlag
    return mig
