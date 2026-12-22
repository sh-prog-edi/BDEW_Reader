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


# --- Weitere Dokumente (Codelisten, EBD …) ------------------------------------------------
#
# Deren Namen folgen keinem festen Muster („Codeliste-Konfigurationen_1_4_Fehlerkorrektur_20261119“,
# „Codeliste europaeischer Laendercodes_1_0_20170401“ / „Codeliste_europäischer_Ländercode_1.0_
# Fehlerkorrektur_20230330“). Gruppe = Name ohne Datum und ohne Zusätze, vereinheitlicht
# (Umlaute, Trennzeichen, Groß-/Kleinschreibung, Plural-s); jüngstes Datum gewinnt.

_ZUSAETZE = {"fehlerkorrektur", "lesefassung", "konsolidierte", "ausserordentliche", "außerordentliche", "info"}
_DATUM = re.compile(r"[_ ](\d{8})$")


def _gruppenname(stamm: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFC", stamm).lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        s = s.replace(a, b)
    woerter = [w for w in re.split(r"[^a-z0-9]+", s) if w and w not in _ZUSAETZE]
    woerter = [w[:-1] if len(w) > 6 and w.endswith("s") else w for w in woerter]
    return " ".join(woerter)


def waehle_aktuellste_dokumente(namen: list[str]) -> tuple[list[str], list[tuple[str, str]]]:
    """Wie ``waehle_aktuellste`` für Dokumente ohne MIG/AHB-Namensmuster; Begleitdateien
    („_info_“) und Namen ohne Datum am Ende werden übergangen."""
    gruppen: dict[str, list[tuple[str, str]]] = {}
    uebergangen: list[tuple[str, str]] = []
    for n in namen:
        stamm = Path(n).stem
        m = _DATUM.search(stamm)
        if m is None:
            uebergangen.append((n, "kein Datum am Ende des Dateinamens"))
            continue
        if "info" in re.split(r"[^a-z]+", stamm.lower()):
            uebergangen.append((n, "Begleitdatei (info)"))
            continue
        gruppen.setdefault(_gruppenname(stamm[:m.start()]), []).append((n, m.group(1)))
    gewaehlt: list[str] = []
    for liste in gruppen.values():
        liste.sort(key=lambda x: x[1])
        gewaehlt.append(liste[-1][0])
        for n, datum in liste[:-1]:
            uebergangen.append((n, f"ältere Fassung ({datum}), aktuell: {Path(liste[-1][0]).name}"))
    reihenfolge = {n: i for i, n in enumerate(namen)}
    return sorted(gewaehlt, key=reihenfolge.get), uebergangen


def nur_aktuellste(namen: list[str]) -> tuple[set[str], list[tuple[str, str]]]:
    """Auswahl unter schon gelesenen Dokumenten: ältere Fassungen entfallen, Namen ohne
    erkennbares Muster bleiben erhalten. MIG/AHB nach ihrem Namensmuster, alle übrigen wie Codelisten."""
    mig_ahb = [n for n in namen if erkenne(n)]
    andere = [n for n in namen if not erkenne(n)]
    uebergangen = [x for liste in (waehle_aktuellste(mig_ahb)[1], waehle_aktuellste_dokumente(andere)[1])
                   for x in liste if x[1].startswith("ältere Fassung")]
    return set(namen) - {n for n, _ in uebergangen}, uebergangen
