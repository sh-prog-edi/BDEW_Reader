"""Übergreifende Bedingungen [UB1]–[UB3] aus den Allgemeinen Festlegungen.

Kapitel 3.8 „Bedingung für prozessuale Zeitangaben (DTM-Segment DE2380)“: Tabelle im
Querformat mit den Spalten Bezeichnung | Darstellung | Bedingungen | Einfache
Übersetzung; der Kopf wiederholt sich auf jeder Seite, ein Eintrag beginnt mit
„Bedingung [UBn]“ in der Spalte Bezeichnung. Die Darstellung ist ein Ausdruck wie
im AHB (z. B. „([931] ∧ [932] [490]) ⊻ ([931] ∧ [933] [491])“), die Spalte
Bedingungen definiert die darin verwendeten Bedingungen ([490], [931] …).
"""

from __future__ import annotations

import re
from pathlib import Path

from bdew_reader.kern import Wort, lies_fusszeile, lies_seiten, zeilen

from .ausdruck import parse_ausdruck
from .katalog import art_der_bedingung, verbinde_zeile

SCHEMA = "bdew-reader/ub/1"

TEXT_MIN = 10.0             # Tabellentext 11–12 pt; Fußnoten (8–9 pt) und Fußzeile (7 pt) gehören nicht dazu
SPALTE_TOLERANZ = 3.0
_UB = re.compile(r"^\[UB(\d+)\]$")
_NR = re.compile(r"^\[(\d+)\]$")


def _kopf(seite) -> dict | None:
    """Spaltenkanten aus der Kopfzeile „Bezeichnung … Darstellung … Bedingungen … Einfache Übersetzung“."""
    for z in zeilen(seite.woerter):
        texte = [w.text for w in z]
        if {"Bezeichnung", "Darstellung", "Bedingungen", "Einfache"} <= set(texte):
            x = {w.text: w.x0 for w in z}
            return {"oben": z[0].oben, "darstellung": x["Darstellung"], "bedingungen": x["Bedingungen"],
                    "uebersetzung": x["Einfache"]}
    return None


def _ist_kopfzeile(z: list[Wort]) -> bool:
    text = " ".join(w.text for w in z)
    return (text == "ordnete Bedingung" or text.startswith("Diese Beschreibung")
            or text.startswith("der Geschäftsvorfälle"))


def _spalte(w: Wort, kopf: dict) -> str:
    if w.x0 >= kopf["uebersetzung"] - SPALTE_TOLERANZ:
        return "uebersetzung"
    if w.x0 >= kopf["bedingungen"] - SPALTE_TOLERANZ:
        return "bedingungen"
    if w.x0 >= kopf["darstellung"] - SPALTE_TOLERANZ:
        return "darstellung"
    return "bezeichnung"


def lies_ub_bedingungen(pfad: str | Path) -> dict:
    pfad = Path(pfad)
    eintraege: list[dict] = []
    version = stand = ""
    for seite in lies_seiten(pfad):
        fuss = lies_fusszeile(seite)
        version, stand = version or fuss.version, stand or fuss.stand
        kopf = _kopf(seite)
        if kopf is None:
            continue
        # Körper: unter dem Kopf; dessen Folgezeilen („ordnete Bedingung“, Unterzeilen
        # „Diese Beschreibung … verbindlich.“) überspringen; eine Fußnote (kleine Ziffer
        # links, Text in normaler Größe) beendet die Tabelle der Seite
        for z in zeilen(seite.woerter):
            if z[0].oben <= kopf["oben"] or _ist_kopfzeile(z):
                continue
            if z[0].groesse < TEXT_MIN and z[0].text.isdigit() and z[0].x0 < kopf["darstellung"]:
                break
            z = [w for w in z if w.groesse >= TEXT_MIN]
            if not z:
                continue
            teile: dict[str, list[Wort]] = {}
            for w in z:
                teile.setdefault(_spalte(w, kopf), []).append(w)
            bez = teile.get("bezeichnung", [])
            if len(bez) >= 2 and bez[0].text == "Bedingung" and _UB.match(bez[1].text):
                eintraege.append({"nr": f"UB{_UB.match(bez[1].text).group(1)}", "bezeichnung": "",
                                  "darstellung": "", "bedingungen": [], "uebersetzung": "",
                                  "seiten": []})
                bez = bez[2:]
            if not eintraege:
                continue
            e = eintraege[-1]
            if seite.nummer not in e["seiten"]:
                e["seiten"].append(seite.nummer)
            if bez:
                e["bezeichnung"] = verbinde_zeile(e["bezeichnung"], " ".join(w.text for w in bez))
            if teile.get("darstellung"):
                e["darstellung"] = verbinde_zeile(e["darstellung"], " ".join(w.text for w in teile["darstellung"]))
            if teile.get("uebersetzung"):
                e["uebersetzung"] = verbinde_zeile(e["uebersetzung"], " ".join(w.text for w in teile["uebersetzung"]))
            bed = teile.get("bedingungen", [])
            if bed:
                m = _NR.match(bed[0].text)
                if m and bed[0].x0 <= kopf["bedingungen"] + 4:
                    e["bedingungen"].append({"nr": int(m.group(1)), "text": " ".join(w.text for w in bed[1:])})
                elif e["bedingungen"]:
                    b = e["bedingungen"][-1]
                    b["text"] = verbinde_zeile(b["text"], " ".join(w.text for w in bed))
    befunde: list[str] = []
    for e in eintraege:
        e["ausdruck"], bef = parse_ausdruck(e["darstellung"])
        befunde += [f"[{e['nr']}] {b}" for b in bef]
        for b in e["bedingungen"]:
            b["art"] = art_der_bedingung(b["nr"])
        verwendet = {int(n) for n in re.findall(r"\[(\d+)\]", e["darstellung"])}
        definiert = {b["nr"] for b in e["bedingungen"]}
        for nr in sorted(verwendet - definiert):
            befunde.append(f"[{e['nr']}] Bedingung [{nr}] verwendet, aber nicht definiert")
    return {
        "schema": SCHEMA,
        "dokument": {"datei": pfad.name, "version": version, "stand": stand},
        "ub_bedingungen": eintraege,
        "pruefung": {"anzahl": len(eintraege), "befunde": befunde, "in_ordnung": bool(eintraege) and not befunde},
    }
