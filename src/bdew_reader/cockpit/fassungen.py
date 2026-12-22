"""Auswahl der jeweils aktuellsten Fassung eines Dokuments.

Die BDEW-Pakete enthalten zu einem Dokument mehrere Fassungen: die zum Termin der
Formatumstellung gültige und darauf folgende Fehlerkorrekturen bzw. außerordentliche
Fassungen. Maßgeblich ist immer die aktuellste.

Erkennung über den Dateinamen:

    <FORMAT>_<MIG|AHB>[_<Strom|Gas>]_<Version>[_<Zusatz>…]_<JJJJMMTT>.pdf

Gruppe = Format, Dokumentart, Sparte, Version (Punkt und Unterstrich gleichwertig:
„1.1e“ = „1_1e“); innerhalb der Gruppe gilt das jüngste Datum am Ende des Namens.
Begleitdateien („_info_“) und Namen, die nicht passen, werden nicht ausgewählt und
gemeldet.
"""

from __future__ import annotations

import re
from pathlib import Path

_NAME = re.compile(
    r"^(?P<format>[A-Z]+)_(?P<art>MIG|AHB)_(?:(?P<sparte>Strom|Gas)_)?"
    r"(?P<version>[SG]?\d+[._]\d+[a-z]?)(?:_(?P<zusatz>.*?))?_(?P<datum>\d{8})$")


def erkenne(name: str) -> dict | None:
    """Merkmale aus dem Dateinamen (ohne Pfad); None, wenn das Muster nicht passt."""
    stamm = Path(name).stem
    m = _NAME.match(stamm)
    if m is None or "info" in (m.group("zusatz") or "").lower().split("_"):
        return None
    return {
        "format": m.group("format"), "art": m.group("art"), "sparte": m.group("sparte") or "",
        "version": m.group("version").replace(".", "_"), "zusatz": m.group("zusatz") or "",
        "datum": m.group("datum"),
    }


def waehle_aktuellste(namen: list[str]) -> tuple[list[str], list[tuple[str, str]]]:
    """(ausgewählt, [(übergangen, Grund)]) – je Gruppe die Fassung mit dem jüngsten Datum."""
    gruppen: dict[tuple, list[tuple[str, dict]]] = {}
    uebergangen: list[tuple[str, str]] = []
    for n in namen:
        merkmale = erkenne(Path(n).name)
        if merkmale is None:
            uebergangen.append((n, "Dateiname nicht als MIG/AHB-Fassung erkannt"))
            continue
        schluessel = (merkmale["format"], merkmale["art"], merkmale["sparte"], merkmale["version"])
        gruppen.setdefault(schluessel, []).append((n, merkmale))
    gewaehlt: list[str] = []
    for liste in gruppen.values():
        liste.sort(key=lambda x: x[1]["datum"])
        neueste = liste[-1]
        gewaehlt.append(neueste[0])
        for n, m in liste[:-1]:
            uebergangen.append((n, f"ältere Fassung ({m['datum']}), aktuell: {Path(neueste[0]).name}"))
    reihenfolge = {n: i for i, n in enumerate(namen)}
    return sorted(gewaehlt, key=reihenfolge.get), uebergangen
