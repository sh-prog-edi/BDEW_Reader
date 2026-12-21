"""Nachrichtenstruktur des MIG lesen und als Baum aufbauen.

Zeilenaufbau (vor der Spalte „Inhalt“):
    Segment: Zähler Nr Bez StatusStd StatusBDEW MaxWdhStd MaxWdhBDEW Ebene
    Gruppe:  Zähler    Bez StatusStd StatusBDEW MaxWdhStd MaxWdhBDEW Ebene
Inhalte können auf der Folgezeile weiterlaufen.
"""

from __future__ import annotations

import re

from bdew_reader.kern import Seite, verbinde, zeilen, zeilentext

from .modell import StrukturEintrag

_ZAEHLER = re.compile(r"^\d{4}$")
_NR = re.compile(r"^\d{5}$")
_GRUPPE = re.compile(r"^SG\d+$")
_SEGMENT = re.compile(r"^[A-Z]{3}$")
_STATUS = re.compile(r"^[MCRODN]$")
_ZAHL = re.compile(r"^\d+$")


def ist_strukturseite(seite: Seite) -> bool:
    for z in zeilen(seite.woerter):
        texte = [w.text for w in z]
        if texte[:3] == ["Zähler", "Nr", "Bez"] and "Inhalt" in texte:
            return True
    return False


def _inhalt_x(seite: Seite) -> float | None:
    for z in zeilen(seite.woerter):
        texte = [w.text for w in z]
        if texte[:3] == ["Zähler", "Nr", "Bez"] and "Inhalt" in texte:
            return z[texte.index("Inhalt")].x0 - 4
    return None


def lies_strukturzeilen(seiten: list[Seite]) -> tuple[list[StrukturEintrag], list[str]]:
    """Liest alle Zeilen der Nachrichtenstruktur in Dokumentreihenfolge."""
    eintraege: list[StrukturEintrag] = []
    warnungen: list[str] = []
    for seite in seiten:
        grenze = _inhalt_x(seite)
        if grenze is None:
            continue
        kopf_gesehen = False
        for z in zeilen(seite.woerter):
            texte = [w.text for w in z]
            if texte[:3] == ["Zähler", "Nr", "Bez"]:
                kopf_gesehen = True
                continue
            if not kopf_gesehen or z[0].oben >= seite.hoehe - 60:
                continue
            links = [w.text for w in z if w.x0 < grenze]
            inhalt = zeilentext(w for w in z if w.x0 >= grenze)
            if not links:
                if eintraege and inhalt:
                    eintraege[-1].inhalt = verbinde(eintraege[-1].inhalt, inhalt)
                continue
            e = _parse(links, inhalt, seite.nummer)
            if e is None:
                warnungen.append(f"S. {seite.nummer}: Strukturzeile nicht erkannt: {zeilentext(z)}")
            else:
                eintraege.append(e)
    return eintraege, warnungen


def _parse(t: list[str], inhalt: str, seite: int) -> StrukturEintrag | None:
    if len(t) == 8 and _ZAEHLER.match(t[0]) and _NR.match(t[1]) and _SEGMENT.match(t[2]):
        zaehler, nr, bez, rest = t[0], t[1], t[2], t[3:]
        art = "segment"
    elif len(t) == 7 and _ZAEHLER.match(t[0]) and _GRUPPE.match(t[1]):
        zaehler, nr, bez, rest = t[0], None, t[1], t[2:]
        art = "gruppe"
    else:
        return None
    st_std, st_bdew, mw_std, mw_bdew, ebene = rest
    if not (_STATUS.match(st_std) and _STATUS.match(st_bdew)
            and _ZAHL.match(mw_std) and _ZAHL.match(mw_bdew) and _ZAHL.match(ebene)):
        return None
    return StrukturEintrag(
        art=art, zaehler=zaehler, nr=nr, bez=bez,
        status_std=st_std, status_bdew=st_bdew,
        maxwdh_std=int(mw_std), maxwdh_bdew=int(mw_bdew),
        ebene=int(ebene), inhalt=inhalt, seite=seite,
    )


def baue_baum(eintraege: list[StrukturEintrag]) -> list[StrukturEintrag]:
    """Verschachtelt die Einträge über die Ebene.

    Regeln (UN/EDIFACT): Das Startsegment einer Gruppe steht auf der Ebene der
    Gruppe, alle weiteren Segmente der Gruppe eine Ebene tiefer. Eine Gruppe
    endet, sobald ein Eintrag mit kleinerer Ebene folgt, eine Gruppe gleicher
    Ebene beginnt oder ein Segment gleicher Ebene kommt, das nicht ihr
    Startsegment ist.
    """
    wurzel: list[StrukturEintrag] = []
    offen: list[StrukturEintrag] = []      # Stapel offener Gruppen

    def ablage() -> list[StrukturEintrag]:
        return offen[-1].kinder if offen else wurzel

    for e in eintraege:
        e.kinder = []
        if e.art == "gruppe":
            while offen and offen[-1].ebene >= e.ebene:
                offen.pop()
            ablage().append(e)
            offen.append(e)
        else:
            while offen:
                g = offen[-1]
                if g.ebene > e.ebene:
                    offen.pop()
                elif g.ebene == e.ebene:
                    if not g.kinder:        # Startsegment der Gruppe
                        break
                    offen.pop()
                else:
                    break
            ablage().append(e)
    return wurzel


def segmentpfade(baum: list[StrukturEintrag]) -> dict[str, list[str]]:
    """Nr → Pfad der Gruppen (z. B. ``["SG4", "SG5"]``)."""
    pfade: dict[str, list[str]] = {}

    def lauf(knoten: list[StrukturEintrag], pfad: list[str]) -> None:
        for k in knoten:
            if k.art == "segment":
                pfade[k.nr] = pfad
            else:
                lauf(k.kinder, [*pfad, k.bez])

    lauf(baum, [])
    return pfade
