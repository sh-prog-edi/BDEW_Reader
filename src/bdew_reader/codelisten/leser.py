"""Leser für BDEW-Codelisten (PDF).

Aufbau (Codeliste der Konfigurationen 1.4 u. a., Word-Vorlage des BDEW):
- Titelblatt: Titel, „Version:“, „Ursprüngliches Publikationsdatum:“, bei
  Fehlerkorrekturen „Stand:“.
- Kopfzeile je Seite mit dem Titel, Fußzeile „Version: … Seite n von m“ (7 pt).
- Kapitel: fette Überschrift mit Nummer am linken Rand.
- Tabellen: jede Zelle ist ein gefülltes Rechteck, Kopfzellen blaugrau, Datenzellen
  weiß (siehe ``kern.raster``). Der Kopf wird auf Folgeseiten wiederholt.
- Fußnoten: hochgestellte Ziffern (ca. 2/3 der Schriftgröße) in Zellen und Kopf;
  der Fußnotentext steht unten auf der Seite (Ziffer 8 pt, Text 12 pt), fortlaufend
  nummeriert über das ganze Dokument.
"""

from __future__ import annotations

import re
from pathlib import Path

from bdew_reader.kern import Wort, lies_seiten, zeilen
from bdew_reader.kern.seite import schliesse_wortluecken
from bdew_reader.kern.gliederung import Inhaltsverzeichnis, mit_fortsetzung, ueberschrift
from bdew_reader.kern.raster import Raster, in_zelle, raster_der_seite
from bdew_reader.kern.tabelle import (
    Tabelle, fuege_raster_an, fussnoten, grundgroesse, ist_marke, marken_verbinden, zeilen_bereinigen,
)
from bdew_reader.kern.titelblatt import titelblatt
from bdew_reader.kern.umbruch import Wortschatz, verbinde_zeile

SCHEMA = "bdew-reader/codeliste/1"

KOPF_BEREICH = 60.0   # pt: Seitenkopf (Titel des Dokuments)
FUSS_BEREICH = 80.0   # pt über dem unteren Seitenrand: Fußzeile
FUSS_SCHRIFT = 7.5    # pt: Fußzeile „Version: … Seite n von m“

_CODE = re.compile(r"^\d[\d ]*\d$")


def fusszeile_ab(woerter: list[Wort], hoehe: float) -> float:
    """Oberkante der Fußzeile, erkannt an „Seite: n“ (Standardlastprofile 2015: Verbandsadresse in 8 pt), sonst Seitenende."""
    unten = [w for w in woerter if w.oben > hoehe - FUSS_BEREICH]
    marken = [w.oben for w in unten if w.text in ("Seite", "Seite:")
              and any(z.text.isdigit() and 0 < z.x0 - w.x0 < 60 and abs(z.oben - w.oben) < 2 for z in unten)]
    return max(marken) - 2 if marken else hoehe


def lies_codeliste(pfad: str | Path) -> dict:
    pfad = Path(pfad)
    dokument: dict = {}
    seitenzahl = 0
    kapitel: list[dict] = []
    aktuell = {"nummer": "", "titel": ""}
    tabellen: list[Tabelle] = []
    noten: dict[str, dict] = {}
    fussnoten_doppelt: list[str] = []
    inhalt = Inhaltsverzeichnis()

    alle_seiten = list(lies_seiten(pfad))
    for seite in alle_seiten:
        seite.woerter = schliesse_wortluecken(seite.woerter)
    wortschatz = Wortschatz(alle_seiten)
    for seite in alle_seiten:
        seitenzahl += 1
        if seite.nummer == 1:
            dokument = titelblatt(seite)
            continue
        if inhalt.nimm(seite.woerter):
            continue
        raster = raster_der_seite(seite)
        fuss_ab = fusszeile_ab(seite.woerter, seite.hoehe)
        # Seitenkopf (Titel) und Fußzeile („Version: … Seite n von m“, 7 pt) weglassen;
        # kleine Schrift im Rumpf sind Hochzahlen und bleiben
        woerter = [w for w in seite.woerter
                   if not (w.oben < KOPF_BEREICH or w.oben >= fuss_ab or (w.groesse <= FUSS_SCHRIFT and w.oben > seite.hoehe - FUSS_BEREICH))]
        in_tabelle = [w for w in woerter if any(in_zelle(w, r) for r in raster)]
        ids = {id(w) for w in in_tabelle}
        frei = [w for w in woerter if id(w) not in ids]
        links = min((w.x0 for w in frei), default=0.0)
        unter_letzter = max((r.unten for r in raster), default=0.0)

        # freier Text: Überschriften, Absätze, Fußnoten (Ereignisse nach Lage sortiert)
        ereignisse: list[tuple[float, str, object]] = [(r.oben, "tabelle", r) for r in raster]
        fuss: list[list[Wort]] = []
        legende = False        # fett beginnender Absatz unter den Fußnoten („X: für die Nutzung …“): Text
        for z in mit_fortsetzung(marken_verbinden(zeilen(frei))):
            u = ueberschrift(z)
            if u:
                ereignisse.append((z[0].oben, "kapitel", u))
                continue
            erstes = z[0]
            ist_fuss = erstes.x0 < links + 20 and ist_marke(z, grundgroesse(z))
            legende = not ist_fuss and (legende or bool(fuss) and erstes.fett)
            if (ist_fuss or fuss and not legende) and z[0].oben > unter_letzter:
                fuss.append(z)
            else:
                ereignisse.append((z[0].oben, "absatz", z))
        for nr, text in fussnoten(fuss):
            if nr in noten and noten[nr]["text"] != text:
                fussnoten_doppelt.append(nr)
            noten.setdefault(nr, {"nr": nr, "text": text, "seite": seite.nummer})

        for _, art, obj in sorted(ereignisse, key=lambda e: e[0]):
            if art == "kapitel":
                nummer, titel = obj  # type: ignore[misc]
                aktuell = {"nummer": nummer, "titel": titel, "seite": seite.nummer, "text": []}
                kapitel.append(aktuell)
            elif art == "absatz":
                if kapitel:
                    zeile = " ".join(w.text for w in obj)  # type: ignore[union-attr]
                    t = aktuell.setdefault("text", [])
                    if t and not t[-1].endswith((".", ":")):
                        t[-1] = verbinde_zeile(t[-1], zeile)
                    else:
                        t.append(zeile)
            else:
                r: Raster = obj  # type: ignore[assignment]
                fuege_raster_an(tabellen, r, [w for w in in_tabelle if in_zelle(w, r)], seite.nummer,
                                aktuell["nummer"], aktuell["titel"], wortschatz=wortschatz)

    zeilen_bereinigen(tabellen)
    ergebnis: dict = {
        "schema": SCHEMA,
        "dokument": {"datei": pfad.name, **dokument, "seiten": seitenzahl},
        "kapitel": [{"nummer": k["nummer"], "titel": k["titel"], "seite": k["seite"], "text": k.get("text", [])}
                    for k in kapitel],
        "tabellen": [{"kapitel": t.kontext, "titel": t.titel, "seiten": t.seiten, "spalten": t.spalten,
                      "kopf_fussnoten": t.kopf_fussnoten, "zeilen": t.zeilen} for t in tabellen],
        "fussnoten": sorted(noten.values(), key=lambda f: int(f["nr"])),
    }
    zusammen = _trenne_verweise(ergebnis)
    ergebnis["codes"] = _codes(ergebnis["tabellen"])
    ergebnis["pruefung"] = _pruefe(ergebnis, fussnoten_doppelt)
    ergebnis["pruefung"]["fussnoten_ohne_trennung"] = zusammen
    ergebnis["pruefung"].update(inhalt.pruefe({k["nummer"]: k["seite"] for k in kapitel}))
    if ergebnis["pruefung"]["kapitel_fehlt"]:
        ergebnis["pruefung"]["in_ordnung"] = False
    return ergebnis


# --- Codes und Prüfung ----------------------------------------------------------

def pruefziffer(ziffern: str) -> int:
    """Prüfziffer der 13-stelligen Codes (9991 …): Modulo 10, Gewichte 2, 1, 2, … von rechts,
    Produkte ohne Quersumme. Aus den Codes der Codeliste der Konfigurationen 1.4 ermittelt
    (135 von 136 Codes stimmen), keine veröffentlichte Festlegung – Abweichungen sind Hinweise."""
    summe = sum(int(z) * (2 if i % 2 == 0 else 1) for i, z in enumerate(reversed(ziffern)))
    return (10 - summe % 10) % 10


def _codes(tabellen: list[dict]) -> list[dict]:
    """Codes aus der ersten Spalte, wenn deren Kopf „Code“ enthält (Leerzeichen nur zur Lesbarkeit)."""
    codes = []
    for i, t in enumerate(tabellen):
        if not t["spalten"] or "Code" not in t["spalten"][0]:
            continue
        erste = t["spalten"][0]
        for z in t["zeilen"]:
            wert = z["werte"].get(erste, "")
            if _CODE.match(wert):
                codes.append({"code": wert.replace(" ", ""), "darstellung": wert, "kapitel": t["kapitel"],
                              "tabelle": i, "seite": z["seite"]})
    return codes


def _trenne_verweise(e: dict) -> list[dict]:
    """Hochzahlen ohne Trennzeichen („2829“ = 28 und 29, S. 60): Verweis, den es als Fußnote
    nicht gibt, der sich aber in zwei aufeinanderfolgende vorhandene Fußnoten teilen lässt."""
    definiert = {f["nr"] for f in e["fussnoten"]}
    befunde = []

    def teile(nr: str) -> list[str]:
        if nr in definiert:
            return [nr]
        for i in range(1, len(nr)):
            a, b = nr[:i], nr[i:]
            if a in definiert and b in definiert and int(b) == int(a) + 1:
                return [a, b]
        return [nr]

    def bearbeite(verweise: dict, wo: dict) -> None:
        for s, liste in verweise.items():
            neu = [x for nr in liste for x in teile(nr)]
            if neu != liste:
                befunde.append({**wo, "spalte": s, "gedruckt": liste, "gelesen": neu})
                verweise[s] = neu

    for t in e["tabellen"]:
        bearbeite(t["kopf_fussnoten"], {"kapitel": t["kapitel"], "kopf": True})
        for z in t["zeilen"]:
            if "fussnoten" in z:
                bearbeite(z["fussnoten"], {"kapitel": t["kapitel"], "seite": z["seite"]})
    return befunde


def _pruefe(e: dict, fussnoten_doppelt: list[str]) -> dict:
    definiert = {f["nr"] for f in e["fussnoten"]}
    verwendet = set()
    for t in e["tabellen"]:
        for v in t["kopf_fussnoten"].values():
            verwendet.update(v)
        for z in t["zeilen"]:
            for v in z.get("fussnoten", {}).values():
                verwendet.update(v)
    alle_codes = [c["code"] for c in e["codes"]]
    doppelt = sorted({c for c in alle_codes if alle_codes.count(c) > 1})
    pz_falsch = [c["darstellung"] for c in e["codes"]
                 if len(c["code"]) == 13 and pruefziffer(c["code"][:-1]) != int(c["code"][-1])]
    return {
        "kapitel": len(e["kapitel"]),
        "tabellen": len(e["tabellen"]),
        "zeilen": sum(len(t["zeilen"]) for t in e["tabellen"]),
        "codes": len(e["codes"]),
        "fussnoten": len(e["fussnoten"]),
        "fussnote_ohne_text": sorted(verwendet - definiert, key=int),
        "fussnote_unbenutzt": sorted(definiert - verwendet, key=int),
        "fussnote_doppelt": sorted(set(fussnoten_doppelt), key=int),
        "code_doppelt": doppelt,
        "pruefziffer_falsch": pz_falsch,
        "in_ordnung": bool(e["tabellen"]) and not (verwendet - definiert),
    }
