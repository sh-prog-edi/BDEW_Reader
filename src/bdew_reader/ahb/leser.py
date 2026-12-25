"""BDEW_AHB_PDF_READER: liest ein AHB-PDF.

Stand 0.5.0: Bedingungs- und Paketkatalog. Die Anwendungsfälle (Tabellenzeilen
mit Statusausdrücken je Prüfidentifikator) folgen.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

from bdew_reader.kern import lies_fusszeile, lies_seiten, zeilen
from bdew_reader.kern.text import trenne_zeichen
from bdew_reader.kern.titelblatt import datum
from bdew_reader.kern.umbruch import berichtige_trennung

from .anwendungsfaelle import baue_anwendungsfaelle, operanden_der_faelle
from .fliesstext import Fliesstext
from .verweise import Verweissammlung
from .zeilen import Zeilenleser
from .katalog import (
    Bedingung, art_der_bedingung, finde_paketkopf, finde_tabellenkoepfe, lies_bedingungsspalte,
    fortsetzung, loese_umbrueche, wortschatz_der_seite, lies_paketseiten, verbinde_zeile, verweise_in_pruefispalten,
)

SCHEMA = "bdew-reader/ahb/2"

_FORMAT = re.compile(r"^([A-Z]{6})_AHB", re.IGNORECASE)
_STAND_MIG = re.compile(r"Stand MIG:\s*(.+)$")
_PAKETVERWEIS_IN_TEXT = re.compile(r"\[(\d+)\]")


def lies_ahb(pfad: str | Path) -> dict:
    pfad = Path(pfad)
    katalog: dict[int, Bedingung] = {}
    paketseiten_mit_kopf = []
    offen: tuple[int, str, int] | None = None     # letzter Eintrag der Vorseite (Zelle kann weiterlaufen)
    vorige_tabellenseite = 0
    voriger_kopf = None                           # Spalten der letzten Tabelle (für Fortsetzungsseiten)
    fortsetzungsseiten: list[int] = []
    verwendet: dict[int, set[int]] = {}          # Bedingung → Seiten, auf denen sie in Prüfi-Spalten steht
    pakete_verwendet: dict[int, set[int]] = {}
    ub_verwendet: dict[int, set[int]] = {}        # übergreifende Bedingungen, definiert in den AF
    pruefis: list[str] = []
    tabellenseiten: list[int] = []
    ohne_spaltenueberschrift: list[int] = []
    paketseiten: list[int] = []
    version = stand = stand_mig = ""
    seitenzahl = 0

    zl = Zeilenleser()
    fliesstext = Fliesstext()

    # Bedingungstexte: aufgenommen wird am Ende, wenn der Wortschatz für die Umbrüche vollständig ist
    fundstellen: list[tuple[int, str, int, str]] = []

    def aufnehmen(nr: int, text: str, seite: int, ort: str) -> None:
        fundstellen.append((nr, text, seite, ort))

    wortschatz: set[str] = set()
    mitten: set[str] = set()
    vollstaendig: set[str] = set()
    for seite in lies_seiten(pfad):
        seitenzahl += 1
        alle, mitte, volle = wortschatz_der_seite(seite)
        wortschatz |= alle
        mitten |= mitte
        vollstaendig |= volle
        fuss = lies_fusszeile(seite)
        version = version or fuss.version
        stand = stand or fuss.stand
        if seite.nummer == 1:
            # Lesefassung mit Fehlerkorrekturen: „Stand:“ des Titelblatts; die Fußzeile kann noch das
            # Datum der Grundfassung tragen (IFTSTA 2.0h Stand 23.06.2025, Fußzeile 01.04.2025)
            stand = next((datum(m.group(1)) for z in zeilen(seite.woerter)
                          if (m := re.match(r"Stand:\s*(\S.*)$", " ".join(w.text for w in z)))), "") or stand
            for z in zeilen(seite.woerter):
                m = _STAND_MIG.search(" ".join(w.text for w in z))
                if m:
                    stand_mig = m.group(1).strip()
            continue

        paketkopf = finde_paketkopf(seite)
        if paketkopf is not None:
            zl.tabelle_endet()
            fliesstext.unterbrich()
            paketseiten.append(seite.nummer)
            paketseiten_mit_kopf.append((seite, paketkopf))
            continue

        koepfe = finde_tabellenkoepfe(seite)
        kopf = koepfe[0] if koepfe else None
        bereiche = []
        # Zelle der Vorseite kann nur weiterlaufen, wenn ihre Tabelle bis zum Seitenende ging
        fortsetzbar = voriger_kopf is not None and seite.nummer == vorige_tabellenseite + 1
        if fortsetzbar:
            weiter = fortsetzung(seite, voriger_kopf, kopf)
            if weiter is not None:
                bereiche.append(weiter)
                fortsetzungsseiten.append(seite.nummer)
        for k in koepfe:
            bereiche.append(k)
            if k.bedingung_erschlossen:
                ohne_spaltenueberschrift.append(seite.nummer)
            for p in k.pruefis:
                if p not in pruefis:
                    pruefis.append(p)
        if not bereiche:
            zl.tabelle_endet()
            fliesstext.nimm(seite)
            continue
        fliesstext.unterbrich()
        tabellenseiten.append(seite.nummer)
        for i, bereich in enumerate(bereiche):
            zl.lies(seite, bereich)
            uebertrag, eintraege = lies_bedingungsspalte(seite, bereich)
            if offen is not None:
                nr, text, s = offen
                if uebertrag and i == 0 and fortsetzbar:
                    text = verbinde_zeile(text, uebertrag)
                aufnehmen(nr, text, s, "tabelle")
                offen = None
            for nr, text in eintraege[:-1]:
                aufnehmen(nr, text, seite.nummer, "tabelle")
            if eintraege:
                offen = (eintraege[-1][0], eintraege[-1][1], seite.nummer)
            bed, pak, ub = verweise_in_pruefispalten(seite, bereich)
            for nr in bed:
                verwendet.setdefault(nr, set()).add(seite.nummer)
            for nr in pak:
                pakete_verwendet.setdefault(nr, set()).add(seite.nummer)
            for nr in ub:
                ub_verwendet.setdefault(nr, set()).add(seite.nummer)
        # Eine Kapitelüberschrift beendet die Tabelle: nur ein bis zum Seitenende
        # reichender Bereich setzt sich auf der nächsten Seite fort
        letzter = bereiche[-1]
        voriger_kopf = letzter if letzter.bis == math.inf else None
        vorige_tabellenseite = seite.nummer

    zl.tabelle_endet()
    if offen is not None:
        aufnehmen(offen[0], offen[1], offen[2], "tabelle")
    pakete, paket_texte = lies_paketseiten(paketseiten_mit_kopf)
    for nr, text, s in paket_texte:
        aufnehmen(nr, text, s, "paketuebersicht")

    for nr, text, s, ort in fundstellen:
        text = trenne_zeichen(loese_umbrueche(text, wortschatz, mitten, vollstaendig))
        katalog.setdefault(nr, Bedingung(nr=nr)).fuege_hinzu(text, s, ort)
    for p in pakete:
        p.hinweis = trenne_zeichen(loese_umbrueche(p.hinweis, wortschatz, mitten, vollstaendig))
        for eintrag in p.texte:
            eintrag[1] = trenne_zeichen(loese_umbrueche(eintrag[1], wortschatz, mitten, vollstaendig))

    # Paketvoraussetzungen verwenden ebenfalls Bedingungen
    for p in pakete:
        for nr in _PAKETVERWEIS_IN_TEXT.findall(p.voraussetzung):
            verwendet.setdefault(int(nr), set()).add(p.seite)

    m = _FORMAT.match(pfad.name)
    ergebnis = {
        "schema": SCHEMA,
        "dokument": {
            "datei": pfad.name,
            "format": m.group(1).upper() if m else "",
            "version": version,
            "stand": stand,
            "stand_mig": stand_mig,
            "seiten": seitenzahl,
        },
        "pruefidentifikatoren": pruefis,
        "bedingungen": [katalog[nr].als_dict() for nr in sorted(katalog)],
        "pakete": [p.als_dict() for p in sorted(pakete, key=lambda p: p.nr)],
        # übergreifende Bedingungen: nur verwendet, definiert in den Allgemeinen Festlegungen
        "verweise_allgemeine_festlegungen": [
            {"nr": f"UB{nr}", "seiten": sorted(s)} for nr, s in sorted(ub_verwendet.items())
        ],
        "pruefung": {},
    }
    ergebnis["pruefung"] = _pruefe(katalog, pakete, verwendet, pakete_verwendet, tabellenseiten, paketseiten)
    # Befund im Dokument: Spalte „Bedingung“ gefüllt, Überschrift fehlt (Kante erschlossen)
    ergebnis["pruefung"]["seiten_ohne_spaltenueberschrift"] = ohne_spaltenueberschrift
    ergebnis["pruefung"]["fortsetzungsseiten"] = fortsetzungsseiten
    for tab in zl.tabellen:
        for s in tab.spalten:
            s.name = berichtige_trennung(loese_umbrueche(s.name, wortschatz, mitten, vollstaendig), wortschatz)
            s.kommunikation = loese_umbrueche(s.kommunikation, wortschatz, mitten, vollstaendig)
        for z in tab.zeilen:
            z.beschreibung = loese_umbrueche(z.beschreibung, wortschatz, mitten, vollstaendig)
            z.abschnitt = loese_umbrueche(z.abschnitt, wortschatz, mitten, vollstaendig)

    faelle, status_befunde = baue_anwendungsfaelle(zl.tabellen)
    ergebnis["anwendungsfaelle"] = faelle

    # Verweise auf EBD und Codelisten (wörtlich, mit Fundstelle)
    verweise = Verweissammlung()
    for nr in sorted(katalog):
        verweise.aus_text(katalog[nr].text, {"ort": "bedingung", "bedingung": nr})
    for tab in zl.tabellen:
        for z in tab.zeilen:
            if z.art in ("datenelement", "code") and (z.code or z.beschreibung):
                stelle = {"ort": "zeile", "seite": z.seite, "nr": z.nr, "de": z.de}
                if z.code:
                    stelle["code"] = z.code
                verweise.aus_text(f"{z.code} {z.beschreibung}", stelle)
    ergebnis["verweise"] = verweise.als_dict()
    ergebnis["fehlercode_hinweise"] = fliesstext.fehlercode_hinweise()

    # Prüfung der Anwendungsfälle
    pr = ergebnis["pruefung"]
    zeilen_alle = [z for tab in zl.tabellen for z in tab.zeilen]
    arten: dict[str, int] = {}
    for z in zeilen_alle:
        arten[z.art] = arten.get(z.art, 0) + 1
    in_baeumen = {op["bedingung"] for op, _ in operanden_der_faelle(faelle) if "bedingung" in op}
    pakete_in_baeumen = {op["paket"] for op, _ in operanden_der_faelle(faelle) if "paket" in op}
    faelle_pruefis = {f.get("pruefi") for f in faelle}
    # „Ausdruck ohne Status“ ist ein Befund im Dokument (z. B. UTILTS S. 37: „[9P0..1]“ ohne X)
    unlesbar = [b for b in status_befunde if b["befund"].startswith("nicht lesbar")]
    pr.update({
        "anwendungsfaelle": len(faelle),
        "zeilen": len(zeilen_alle),
        "zeilen_je_art": arten,
        "pruefis_ohne_spalte": [p for p in pruefis if p not in faelle_pruefis],
        "ausdruck_ohne_text": sorted(in_baeumen - set(katalog)),
        "ausdruck_paket_ohne_eintrag": sorted(pakete_in_baeumen - {p.nr for p in pakete}),
        "status_befunde": status_befunde,
        "status_unlesbar": len(unlesbar),
    })
    pr["in_ordnung"] = (pr["in_ordnung"] and not pr["pruefis_ohne_spalte"] and not unlesbar
                        and not pr["ausdruck_ohne_text"] and bool(faelle))
    return ergebnis


def _pruefe(katalog, pakete, verwendet, pakete_verwendet, tabellenseiten, paketseiten) -> dict:
    ohne_text = sorted(set(verwendet) - set(katalog))
    unbenutzt = sorted(set(katalog) - set(verwendet))
    mit_varianten = sorted(nr for nr, b in katalog.items() if len(b.varianten) > 1)
    paketnummern = {p.nr for p in pakete}
    pakete_ohne_eintrag = sorted(set(pakete_verwendet) - paketnummern)
    pakete_unbenutzt = sorted(paketnummern - set(pakete_verwendet))
    doppelte_pakete = sorted({p.nr for p in pakete if sum(1 for q in pakete if q.nr == p.nr) > 1})
    arten: dict[str, int] = {}
    for nr in katalog:
        a = art_der_bedingung(nr)
        arten[a] = arten.get(a, 0) + 1
    return {
        "tabellenseiten": len(tabellenseiten),
        "paketseiten": paketseiten,
        "bedingungen": len(katalog),
        "bedingungen_je_art": arten,
        "pakete": len(pakete),
        "verwendet_ohne_text": [{"nr": nr, "seiten": sorted(verwendet[nr])[:10]} for nr in ohne_text],
        "text_ohne_verwendung": unbenutzt,
        "mit_varianten": mit_varianten,
        "pakete_ohne_eintrag": pakete_ohne_eintrag,
        "pakete_unbenutzt": pakete_unbenutzt,
        "pakete_doppelt": doppelte_pakete,
        # Abweichende Fassungen und unbenutzte Texte sind Befunde im Dokument, keine Lesefehler.
        "in_ordnung": bool(katalog) and not ohne_text and not pakete_ohne_eintrag and not doppelte_pakete,
    }
