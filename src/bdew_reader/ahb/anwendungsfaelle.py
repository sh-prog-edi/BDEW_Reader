"""Anwendungsfälle: Zeilen der Tabellen je Prüfidentifikator.

Je Spalte (Prüfi) einer Tabelle entsteht ein Anwendungsfall mit allen Zeilen,
in denen die Spalte etwas enthält (Status bzw. Operand mit Ausdruck).
Abschnittszeilen und Segmentgruppenzeilen ohne Eintrag bleiben als Kontext
erhalten, wenn der Abschnitt für den Prüfi genutzt wird.
"""

from __future__ import annotations

from .ausdruck import operanden, parse_zelle
from .zeilen import Tabelle


def baue_anwendungsfaelle(tabellen: list[Tabelle]) -> tuple[list[dict], list[dict]]:
    """Ergebnis: (Anwendungsfälle, Befunde der Statusausdrücke)."""
    faelle: dict[str, dict] = {}
    befunde: list[dict] = []
    for tab in tabellen:
        for spalte in tab.spalten:
            fall = faelle.get(spalte.schluessel)
            if fall is None:
                fall = faelle[spalte.schluessel] = {
                    "pruefi": spalte.pruefi, "name": spalte.name, "kommunikation": spalte.kommunikation,
                    "seiten": [], "zeilen": [],
                }
            for s in tab.seiten:
                if s not in fall["seiten"]:
                    fall["seiten"].append(s)
            fall["zeilen"].extend(_zeilen_der_spalte(tab, spalte.schluessel, befunde))
    ergebnis = []
    for f in faelle.values():
        if not f["pruefi"]:
            del f["pruefi"]
        if not f["kommunikation"]:
            del f["kommunikation"]
        ergebnis.append(f)
    return ergebnis, befunde


def _zeilen_der_spalte(tab: Tabelle, schluessel: str, befunde: list[dict]) -> list[dict]:
    ergebnis: list[dict] = []
    block: list[dict] = []             # Zeilen des laufenden Abschnitts
    genutzt = False

    def abschliessen() -> None:
        if genutzt:
            ergebnis.extend(block)

    for z in tab.zeilen:
        if z.art == "abschnitt":
            abschliessen()
            block, genutzt = [], False
        text = z.status.get(schluessel, "")
        if not text and z.art not in ("abschnitt", "segmentgruppe"):
            continue
        d = z.als_dict()
        if text:
            zelle = parse_zelle(text)
            d["status"] = zelle
            genutzt = True
            for b in zelle.get("befunde", []):
                befunde.append({"seite": z.seite, "spalte": schluessel, "text": text, "befund": b})
            for spalte, b in z.befunde:
                if spalte == schluessel:
                    befunde.append({"seite": z.seite, "spalte": schluessel, "text": text, "befund": b})
        block.append(d)
    abschliessen()
    return ergebnis


def operanden_der_faelle(faelle: list[dict]):
    """(Operand, Seite) aller Statusausdrücke."""
    for f in faelle:
        for z in f["zeilen"]:
            for teil in z.get("status", {}).get("teile", []):
                for op in operanden(teil.get("ausdruck") or {}):
                    yield op, z["seite"]
