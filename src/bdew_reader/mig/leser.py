"""BDEW_MIG_PDF_READER: liest ein MIG-PDF vollständig."""

from __future__ import annotations

import re
from pathlib import Path

from bdew_reader.kern import Seite, ist_grau, lies_fusszeile, lies_seiten
from bdew_reader.kern.umbruch import schliesse_bindestrich, wortschatz_der_seite

from .anreicherung import reichere_an
from .layout import ist_aenderungshistorie, ist_layoutseite, lies_layout
from .struktur import baue_baum, ist_strukturseite, lies_strukturzeilen, segmentpfade

SCHEMA = "bdew-reader/mig/1"
SCHEMA_SERVICE = "bdew-reader/servicesegmente/1"

_FORMAT = re.compile(r"^([A-Z]{6})_MIG", re.IGNORECASE)


def _ohne_legende(seite: Seite) -> Seite:
    """Entfernt die graue Legende am Seitenende."""
    return Seite(seite.nummer, seite.breite, seite.hoehe,
                 [w for w in seite.woerter if not ist_grau(w.farbe)])


def _berichtige_codes(segmente: list, woerter: set[str]) -> None:
    """Texte der Codes: Leerzeichen hinter dem Bindestrich („MP- ID“, CONTRL 2.0b, UCI DE0085 Code 23)."""
    for s in segmente:
        for e in s.elemente:
            for d in (e, *e.komponenten):
                for c in d.codes:
                    c.name = schliesse_bindestrich(c.name, woerter)
                    c.beschreibung = schliesse_bindestrich(c.beschreibung, woerter)


def lies_mig(pfad: str | Path) -> dict:
    pfad = Path(pfad)
    struktur_seiten: list[Seite] = []
    layout_seiten: list[Seite] = []
    version = stand = ""
    seitenzahl = 0
    im_layout = False
    for roh in lies_seiten(pfad):
        seitenzahl += 1
        seite = _ohne_legende(roh)
        fuss = lies_fusszeile(seite)
        version = version or fuss.version
        stand = stand or fuss.stand
        if seite.quer:                              # Diagramm, Änderungshistorie
            if ist_aenderungshistorie(seite):
                im_layout = False
            continue
        if ist_aenderungshistorie(seite):
            im_layout = False
            continue
        if ist_layoutseite(seite):
            im_layout = True
        if im_layout:
            layout_seiten.append(seite)
        elif ist_strukturseite(seite):
            struktur_seiten.append(seite)

    eintraege, w_struktur = lies_strukturzeilen(struktur_seiten)
    baum = baue_baum(eintraege)
    pfade = segmentpfade(baum)
    segmente, w_layout = lies_layout(layout_seiten)
    _berichtige_codes(segmente, set().union(*(wortschatz_der_seite(s)[0] for s in layout_seiten)))
    reichere_an(segmente)

    m = _FORMAT.match(pfad.name)
    ergebnis = {
        "schema": SCHEMA,
        "dokument": {
            "datei": pfad.name,
            "format": m.group(1).upper() if m else "",
            "version": version,
            "stand": stand,
            "seiten": seitenzahl,
        },
        "struktur": [e.als_dict() for e in baum],
        "segmente": [],
        "pruefung": {},
    }
    for s in segmente:
        d = s.als_dict()
        d["pfad"] = pfade.get(s.nr)
        ergebnis["segmente"].append(d)
    ergebnis["pruefung"] = pruefe(eintraege, segmente, pfade, w_struktur + w_layout)
    return ergebnis


def pruefe(eintraege, segmente, pfade, warnungen) -> dict:
    """Selbstprüfung: Struktur und Layout müssen übereinstimmen."""
    struktur = {e.nr: e for e in eintraege if e.art == "segment"}
    layout = {}
    doppelt = []
    for s in segmente:
        if s.nr in layout:
            doppelt.append(s.nr)
        layout[s.nr] = s
    befunde: list[str] = []
    nur_struktur = sorted(set(struktur) - set(layout))
    nur_layout = sorted(set(layout) - set(struktur))
    for nr in sorted(set(struktur) & set(layout)):
        a, b = struktur[nr], layout[nr]
        for feld in ("zaehler", "bez", "status_std", "status_bdew", "maxwdh_std", "maxwdh_bdew", "ebene"):
            if getattr(a, feld) != getattr(b, feld):
                befunde.append(f"Nr {nr}: {feld} Struktur={getattr(a, feld)!r} Layout={getattr(b, feld)!r}")
        pfad = pfade.get(nr) or []
        innerste = pfad[-1] if pfad else None
        if b.gruppe is not None and innerste is not None and b.gruppe != innerste:
            befunde.append(f"Nr {nr}: Gruppe laut Layout {b.gruppe}, laut Struktur {innerste}")
        if not b.elemente:
            befunde.append(f"Nr {nr}: keine Datenelemente gelesen")

    def zaehle(elemente):
        n_el = n_code = 0
        for e in elemente:
            if e.art == "gruppe":
                a, c = zaehle(e.komponenten)
                n_el += a
                n_code += c
            else:
                n_el += 1
                n_code += len(e.codes)
        return n_el, n_code

    n_el = n_code = 0
    for s in segmente:
        a, c = zaehle(s.elemente)
        n_el += a
        n_code += c
    return {
        "segmente_struktur": len(struktur),
        "gruppen_struktur": sum(1 for e in eintraege if e.art == "gruppe"),
        "segmente_layout": len(layout),
        "datenelemente": n_el,
        "codes": n_code,
        "nur_in_struktur": nur_struktur,
        "nur_im_layout": nur_layout,
        "doppelt_im_layout": doppelt,
        "abweichungen": befunde,
        "warnungen": warnungen,
        "in_ordnung": not (nur_struktur or nur_layout or doppelt or befunde or warnungen),
    }


def lies_servicesegmente(pfad: str | Path) -> dict:
    """Liest die Service-Segmente (UNA, UNB, UNZ) aus den Allgemeinen Festlegungen.

    Erkannt werden die Seiten mit Segmentkopf und Elementtabelle; dazwischen
    liegende Folgeseiten (Tabelle läuft weiter) werden mitgelesen.
    """
    from bdew_reader.kern import zeilen

    pfad = Path(pfad)
    alle: list[Seite] = []
    mit_tabelle: list[int] = []
    version = stand = ""
    for roh in lies_seiten(pfad):
        seite = _ohne_legende(roh)
        fuss = lies_fusszeile(seite)
        version = version or fuss.version
        stand = stand or fuss.stand
        alle.append(seite)
        texte = [[w.text for w in z] for z in zeilen(seite.woerter)]
        kopf = any(t[:3] == ["Zähler", "Nr", "Bez"] and "Name" in t for t in texte)
        tabelle = any(t[:4] == ["Bez", "Name", "St", "Format"] for t in texte)
        if kopf and tabelle:
            mit_tabelle.append(seite.nummer)
    auswahl = [s for s in alle if mit_tabelle and mit_tabelle[0] <= s.nummer <= mit_tabelle[-1]]
    segmente, warnungen = lies_layout(auswahl)
    reichere_an(segmente)
    return {
        "schema": SCHEMA_SERVICE,
        "dokument": {"datei": pfad.name, "version": version, "stand": stand, "seiten": len(alle)},
        "segmente": [s.als_dict() for s in segmente],
        "pruefung": {
            "seiten": [s.nummer for s in auswahl],
            "segmente": [s.bez for s in segmente],
            "warnungen": warnungen,
            "in_ordnung": bool(segmente) and not warnungen,
        },
    }
