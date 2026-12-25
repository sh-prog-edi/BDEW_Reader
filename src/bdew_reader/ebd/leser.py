"""Leser für „Entscheidungsbaum-Diagramme und Codelisten für die Antwortnachrichten“ (PDF).

Aufbau (EBD 4.3, Word-Vorlage des BDEW, Tabellenseiten quer):
- Kapitel je Prozess („6 GPKE“), darunter Abschnitte je Aktivitäts- bzw. Sequenzdiagramm
  („AD: Kündigung“, fett, eingerückt), darunter je Entscheidung eine nummerierte Überschrift
  „6.2.1 E_0614_Kündigung Vertrag prüfen“ (EBD) bzw. „8.1.1.2 S_0054_Ablehnung Kündigung MSB“
  (Codeliste der Antwortcodes; Präfixe E_, S_, G_, GS_).
- EBD-Tabelle: Kopfzeile „Prüfende Rolle: LF | Kommentar aus AD: LFA“, dann
  Nr. | Prüfschritt | Prüfergebnis | Code | Hinweis. Nr. und Prüfschritt über die Zeilen des
  Prüfschritts verbunden, je Ergebnis („ja → 20“, „nein“ + Code A01 + Hinweis) eine Zeile.
- Codeliste: Code | Nutzung | [Bedingung …] | Name.
- EBD ohne Tabelle: Text („Derzeit ist für diese Entscheidung kein Entscheidungsbaum
  notwendig …“, „Diese Codeliste befindet sich noch im Datenformat.“).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from bdew_reader.kern import Wort, lies_seiten, zeilen
from bdew_reader.kern.seite import schliesse_wortluecken
from bdew_reader.kern.gliederung import Inhaltsverzeichnis, mit_fortsetzung, ueberschrift
from bdew_reader.kern.raster import Raster, Zelle, in_zelle, raster_der_seite
from bdew_reader.kern.tabelle import (
    Tabelle, fuege_raster_an, fussnoten, grundgroesse, ist_marke, marken_verbinden, text_mit_verweisen,
    zeilen_bereinigen,
)
from bdew_reader.kern.titelblatt import titelblatt
from bdew_reader.kern.umbruch import berichtige_trennung, verbinde_zeile, wortschatz_der_seite

SCHEMA = "bdew-reader/ebd/1"

KOPF_BEREICH = 60.0   # pt: Seitenkopf (Titel des Dokuments)
FUSS_BEREICH = 80.0   # pt über dem unteren Seitenrand: Fußzeile
FUSS_SCHRIFT = 7.5    # pt

_NUMMER = re.compile(r"^\d+(?:\.\d+)*$")
_SCHLUESSEL = re.compile(r"^(?P<code>(?:E|S|G|GS)_\d{3,4})_?\s*(?P<name>.*)$")
_BASIERT = re.compile(r"\(Basiert auf (?:[\w ]*?)EBD:?\s*(?P<code>E_\d{4})[_ ]?(?P<name>[^)]*)\)")
_EBD_VERWEIS = re.compile(r"\bE_\d{4}(?!\d)")
_ERGEBNIS = re.compile(r"^(?P<ergebnis>ja|nein)\b\s*(?P<rest>.*)$", re.IGNORECASE)
_SPRUNG = re.compile(r"→\s*(\d+|Ende\b)")
# Markierung der Nr. (Legende in E_0406: Grau Kopf-, Grün Positions-, Gelb Summenebene)
_FARBEN = {(0.749,): "grau", (0.851,): "grau", (0.0, 1.0, 0.0): "grün", (1.0, 1.0, 0.0): "gelb"}
# Antwortcode als einzelnes Wort („A01“, „Z19“, „ZB3“) – für die Gegenprobe gegen den Tabellentext
_CODE = re.compile(r"^(?:[A-Z]\d{2}|[A-Z]{2}\d)$")
_ROLLE = re.compile(r"^Prüfende Rolle:\s*(?P<rolle>.*)$")
_KOMMENTAR = re.compile(r"^Kommentar aus (?P<quelle>AD|SD):\s*(?P<text>.*)$")


# --- Überschriften --------------------------------------------------------------

def _abschnitt(z: list[Wort]) -> str | None:
    """Abschnitt je Aktivitäts-/Sequenzdiagramm: fett, eingerückt, ohne Nummer („AD: Kündigung“)."""
    if not z or not all(w.fett for w in z) or _NUMMER.match(z[0].text) or not 100 < z[0].x0 < 130:
        return None
    text = " ".join(w.text for w in z)
    if _ROLLE.match(text) or text.startswith(("Code ", "Nr. ")):
        return None
    return text


# --- EBD-Tabelle -------------------------------------------------------------------

def _kopf_rolle(r: Raster, woerter: list[Wort]) -> tuple[dict, Raster]:
    """Kopfzellen „Prüfende Rolle: …“ und „Kommentar aus AD: …“ lesen und aus dem Raster nehmen."""
    meta: dict = {}
    bleiben = []
    rolle: Zelle | None = None
    for z in r.zellen:
        if z.kopf:
            text, _ = text_mit_verweisen([w for w in woerter if in_zelle(w, z)])
            if m := _ROLLE.match(text):
                meta["pruefende_rolle"] = m.group("rolle").strip()
                rolle = z
                continue
            if m := _KOMMENTAR.match(text):
                meta["kommentar"] = {"quelle": m.group("quelle"), "text": m.group("text").strip()}
                continue
            # Zelle neben der Rolle: „entspricht NB der Sparte Strom“ (E_0443, E_3004)
            if rolle is not None and abs(z.oben - rolle.oben) < 2 and abs(z.unten - rolle.unten) < 2:
                if text:
                    meta["pruefende_rolle"] += ", " + text
                continue
        # leerer Reststreifen neben der Rolle, wenn die Kopfzeile schmaler ist als die Tabelle (E_0622)
        if (rolle is not None and not z.kopf and abs(z.oben - rolle.oben) < 2 and abs(z.unten - rolle.unten) < 2
                and not any(in_zelle(w, z) for w in woerter)):
            continue
        bleiben.append(z)
    return meta, Raster(x0=r.x0, oben=min((z.oben for z in bleiben), default=r.oben), x1=r.x1, unten=r.unten,
                        kanten=r.kanten, zellen=bleiben)


def _ist_ebd_tabelle(spalten: list[str]) -> bool:
    namen = [s.split(" / ")[0].rstrip(".").lower() for s in spalten]
    return namen[:3] == ["nr", "prüfschritt", "prüfergebnis"]


def _schritte(tabs: list[Tabelle]) -> tuple[list[dict], list[dict]]:
    """Prüfschritte aus den Zeilen der EBD-Tabellen eines EBD: Zeilen mit gleicher Nr. bilden einen
    Schritt, je Zeile ein Ergebnis. Zeilen nur mit Hinweis bzw. Prüfschritt setzen das vorige
    Ergebnis bzw. den Prüfschritt fort (Seitenwechsel). Zeilen ohne Nummer und Ergebnis
    („Je Marktlokation“) sind Zwischentitel für die folgenden Schritte. Liefert (Schritte, Befunde)."""
    schritte: list[dict] = []
    befunde: list[dict] = []
    zwischentitel = ""
    for tab in tabs:
        nr_s, frage_s, erg_s, code_s, hinweis_s = (tab.spalten + [""] * 5)[:5]
        for z in (t for zeile in tab.zeilen for t in _teile_zeile(zeile, tab.spalten)):
            if "zwischentitel" in z:
                zwischentitel = z["zwischentitel"]
                continue
            w = z["werte"]
            nr = w.get(nr_s, "").strip()
            frage = w.get(frage_s, "").strip()
            erg, code, hinweis = (w.get(x, "").strip() for x in (erg_s, code_s, hinweis_s))
            if nr and not nr[0].isdigit() and not (erg or code or hinweis):
                zwischentitel = " ".join(x for x in (nr, frage) if x)
                continue
            if not nr and schritte:
                nr = schritte[-1]["nr"]        # Fortsetzung ohne Nr. (Seitenwechsel)
            # eigener Prüfschritt: andere Nr. – oder gleiche Nr. („7*“) mit eigener Zelle im Prüfschritt
            gruppe = (z.get("_gruppen") or [None, None])[1]
            neu = (not schritte or schritte[-1]["nr"] != nr
                   or (gruppe is not None and schritte[-1].get("_gruppe") not in (None, gruppe)
                       and z["seite"] == schritte[-1]["seiten"][-1]
                       and bool(frage) and frage not in schritte[-1]["frage"]))
            if neu:
                s = {"nr": nr, "frage": frage, "ergebnisse": [], "seiten": [z["seite"]], "_gruppe": gruppe}
                if m := re.match(r"^(\d+)\W+$", nr):
                    s["nummer"] = m.group(1)   # „7*“
                if zwischentitel:
                    s["zwischentitel"] = zwischentitel
                    zwischentitel = ""
                if z.get("farbe"):
                    s["markierung"] = _FARBEN.get(tuple(z["farbe"]), ",".join(map(str, z["farbe"])))
                schritte.append(s)
            s = schritte[-1]
            if frage and frage != s["frage"] and frage not in s["frage"]:
                if s["frage"] and s["frage"] in frage:
                    s["frage"] = frage                 # verbundene Zelle, auf der Folgeseite fortgesetzt
                else:
                    s["frage"] = verbinde_zeile(s["frage"], frage) if s["frage"] else frage
            if z["seite"] not in s["seiten"]:
                s["seiten"].append(z["seite"])
            if not erg and not code:
                if hinweis and s["ergebnisse"]:
                    v = s["ergebnisse"][-1]
                    if hinweis not in v["hinweis"]:
                        v["hinweis"] = verbinde_zeile(v["hinweis"], hinweis) if v["hinweis"] else hinweis
                elif hinweis:
                    s["hinweis"] = verbinde_zeile(s.get("hinweis", ""), hinweis) if s.get("hinweis") else hinweis
                continue
            e = _ergebnis(erg, code, hinweis)
            if e is None:
                befunde.append({"art": "ergebnis_unlesbar", "nr": nr, "seite": z["seite"],
                                "text": " | ".join((erg, code, hinweis))})
                continue
            if s["ergebnisse"] and _gleich(s["ergebnisse"][-1], e):
                continue                         # gleiche Zeile durch verbundene Zellen doppelt
            s["ergebnisse"].append(e)
    for s in schritte:
        s.pop("_gruppe", None)
    return schritte, befunde


def _eigene_zeile(vorige: dict, erste: dict) -> bool:
    """Erste Zeile einer Folgeseite ohne Nr.: eigenes Ergebnis, wenn dort ein Prüfergebnis
    („ja“, „nein“, „→ n“) oder ein Code steht – sonst Fortsetzung der vorigen Zeile."""
    werte = list(erste["werte"].values())
    erg = werte[2].strip() if len(werte) > 2 else ""
    code = werte[3].strip() if len(werte) > 3 else ""
    return bool(_ERGEBNIS.match(erg) or erg.startswith("→") or code)


def _eigener_code(vorige: dict, erste: dict) -> bool:
    """Codeliste, erste Zeile einer Folgeseite ohne Code: eigener Eintrag nur mit „Nutzung“."""
    werte = list(erste["werte"].values())
    return len(werte) > 1 and bool(werte[1].strip())


def _teile_zeile(z: dict, spalten: list[str]) -> list[dict]:
    """Eine Tabellenzeile mit mehreren Prüfergebnissen in einer Zelle („ja → 150“ / „nein → 160“,
    ohne Rahmen dazwischen) in eine Zeile je Ergebnis teilen – nach der Höhe der Textzeilen."""
    lage = z.get("_lage", {})
    erg_s = spalten[2] if len(spalten) > 2 else ""
    starts = [(s, y) for s, y, text in lage.get(erg_s, []) if _ERGEBNIS.match(text) or text.startswith("→")]
    if len(starts) < 2:
        return [z]
    teile = []
    for i, (s0, y0) in enumerate(starts):
        s1, y1 = starts[i + 1] if i + 1 < len(starts) else (10 ** 6, 10 ** 6)
        werte = dict(z["werte"])
        for sp in spalten[2:]:
            zeilen_sp = [text for s, y, text in lage.get(sp, [])
                         if (s, y) >= (s0, y0 - 2) and (s, y) < (s1, y1 - 2)]
            werte[sp] = " ".join(zeilen_sp)
        teile.append({**z, "werte": werte})
    return teile


def _gleich(a: dict, b: dict) -> bool:
    return all(a.get(k) == b.get(k) for k in ("ergebnis", "folge", "code", "hinweis"))


def _ergebnis(ergebnis: str, code: str, hinweis: str) -> dict | None:
    """„ja → 20“, „nein“ + Code „A01“ + Hinweis, „ja EBD E_0621_…“ (Verweis auf ein anderes EBD)."""
    m = _ERGEBNIS.match(ergebnis.strip())
    if m is not None:
        wert, rest = m.group("ergebnis").lower(), m.group("rest")
    elif ergebnis.strip() in ("--", "-"):
        wert, rest = "", ""                   # ohne Prüfergebnis, nur Code (E_0060)
    elif _SPRUNG.match(ergebnis.strip()) or (not ergebnis.strip() and code.strip()):
        wert, rest = "", ergebnis.strip()     # ohne Bedingung: „→ 110“ (Schritt wird immer fortgesetzt)
    else:
        return None
    e: dict = {"ergebnis": wert, "folge": None, "code": None, "hinweis": hinweis.strip()}
    if sp := _SPRUNG.search(rest):
        e["folge"] = sp.group(1)
        rest = (rest[:sp.start()] + rest[sp.end():]).strip()
    code = code.strip()
    if sp := _SPRUNG.search(code):           # Sprungmarke in der Spalte Code („A25 → 140“)
        e["folge"] = e["folge"] or sp.group(1)
        code = (code[:sp.start()] + code[sp.end():]).strip()
    if code:
        e["code"] = code
    if rest:
        e["zusatz"] = rest                   # z. B. „EBD E_0621_Prüfen, ob …“
    verweise = sorted(set(_EBD_VERWEIS.findall(" ".join([rest, code, hinweis]))))
    if verweise:
        e["ebd_verweise"] = verweise
    return e


# --- Dokument ---------------------------------------------------------------------

def lies_ebd(pfad: str | Path) -> dict:
    pfad = Path(pfad)
    dokument: dict = {}
    seitenzahl = 0
    kapitel: list[dict] = []
    abschnitt = ""
    eintraege: list[dict] = []              # EBD und Codelisten in Dokumentreihenfolge
    aktuell: dict | None = None
    tabellen: list[Tabelle] = []
    tabelle_von: dict[int, dict] = {}        # id(Tabelle) → Eintrag
    noten: dict[str, dict] = {}

    def neuer_eintrag(nummer: str, titel: str, seite: int) -> dict:
        m = _SCHLUESSEL.match(titel)
        code, name = m.group("code"), m.group("name").strip()
        e: dict = {"code": code, "art": "ebd" if code.startswith("E_") else "codeliste", "nummer": nummer,
                   "name": name, "kapitel": kapitel[-1]["nummer"] if kapitel else "", "abschnitt": abschnitt,
                   "seiten": [seite], "text": []}
        if b := _BASIERT.search(name):
            e["basiert_auf"] = b.group("code")
            e["name"] = name[:b.start()].strip()
        return e

    inhalt = Inhaltsverzeichnis()
    codes_im_pdf: dict[int, set[str]] = {}
    wortschatz: set[str] = set()
    for seite in lies_seiten(pfad):
        seite.woerter = schliesse_wortluecken(seite.woerter)
        wortschatz |= wortschatz_der_seite(seite)[0]
        seitenzahl += 1
        if seite.nummer == 1:
            dokument = titelblatt(seite)
            continue
        if inhalt.nimm(seite.woerter):
            continue
        woerter = [w for w in seite.woerter
                   if not (w.oben < KOPF_BEREICH or (w.groesse <= FUSS_SCHRIFT and w.oben > seite.hoehe - FUSS_BEREICH))]
        raster = raster_der_seite(seite)
        # Raster in einer Zelle eines anderen (Textrahmen im Prüfschritt) zählen nicht
        raster = [r for r in raster if not any(o is not r and o.x0 <= r.x0 + 1 and o.x1 >= r.x1 - 1
                                               and o.oben <= r.oben + 1 and o.unten >= r.unten - 1 for o in raster)]
        in_tabelle = [w for w in woerter if any(in_zelle(w, r) for r in raster)]
        ids = {id(w) for w in in_tabelle}
        frei = [w for w in woerter if id(w) not in ids]
        links = min((w.x0 for w in frei), default=0.0)
        unter_letzter = max((r.unten for r in raster), default=0.0)

        ereignisse: list[tuple[float, str, object]] = [(r.oben, "tabelle", r) for r in raster]
        fuss: list[list[Wort]] = []
        for z in mit_fortsetzung(marken_verbinden(zeilen(frei))):
            if u := ueberschrift(z):
                ereignisse.append((z[0].oben, "ueberschrift", u))
                continue
            if a := _abschnitt(z):
                ereignisse.append((z[0].oben, "abschnitt", a))
                continue
            if (z[0].x0 < links + 20 and ist_marke(z, grundgroesse(z)) or fuss) and z[0].oben > unter_letzter:
                fuss.append(z)
                continue
            ereignisse.append((z[0].oben, "absatz", z))
        for nr, text in fussnoten(fuss):
            noten.setdefault(nr, {"nr": nr, "text": text, "seite": seite.nummer})

        for _, art, obj in sorted(ereignisse, key=lambda e: e[0]):
            if art == "ueberschrift":
                nummer, titel = obj  # type: ignore[misc]
                if _SCHLUESSEL.match(titel):
                    aktuell = neuer_eintrag(nummer, titel, seite.nummer)
                    eintraege.append(aktuell)
                else:
                    kapitel.append({"nummer": nummer, "titel": titel, "seite": seite.nummer})
                    aktuell = None
                    if "." not in nummer:
                        abschnitt = ""
            elif art == "abschnitt":
                abschnitt = obj  # type: ignore[assignment]
            elif art == "absatz":
                if aktuell is not None:
                    zeile = " ".join(w.text for w in obj)  # type: ignore[union-attr]
                    t = aktuell["text"]
                    if t and not t[-1].endswith((".", ":", "!", "?")):
                        t[-1] = verbinde_zeile(t[-1], zeile)
                    else:
                        t.append(zeile)
                    if seite.nummer not in aktuell["seiten"]:
                        aktuell["seiten"].append(seite.nummer)
            else:
                if aktuell is None:
                    continue
                r: Raster = obj  # type: ignore[assignment]
                ws = [w for w in in_tabelle if in_zelle(w, r)]
                codes_im_pdf.setdefault(id(aktuell), set()).update(w.text for w in ws if _CODE.match(w.text))
                meta, r = _kopf_rolle(r, ws)
                for k, v in meta.items():
                    aktuell.setdefault(k, v)
                if not r.zellen:
                    continue
                tab = fuege_raster_an(tabellen, r, ws, seite.nummer, aktuell["code"] + "@" + aktuell["nummer"],
                                      mit_lage=True,
                                      neue_zeile=_eigene_zeile if aktuell["art"] == "ebd" else _eigener_code)
                if tab is not None:
                    tabelle_von[id(tab)] = aktuell
                    if seite.nummer not in aktuell["seiten"]:
                        aktuell["seiten"].append(seite.nummer)

    befunde: list[dict] = []
    je_eintrag: dict[int, list[Tabelle]] = {}
    for t in tabellen:
        je_eintrag.setdefault(id(tabelle_von[id(t)]), []).append(t)
    for e in eintraege:
        tabs = je_eintrag.get(id(e), [])
        ebd_tabs = [t for t in tabs if e["art"] == "ebd" and _ist_ebd_tabelle(t.spalten)]
        cl_tabs = [t for t in tabs if e["art"] == "codeliste" and t.spalten and t.spalten[0].startswith("Code")]
        if ebd_tabs:
            e["spalten"] = ebd_tabs[0].spalten
            e["schritte"], b = _schritte(ebd_tabs)
            befunde.extend({**x, "ebd": e["code"]} for x in b)
        if cl_tabs:
            e["spalten"] = cl_tabs[0].spalten
            e["eintraege"] = [dict(z["werte"], seite=z["seite"], **({"fussnoten": z["fussnoten"]}
                                                                    if z.get("fussnoten") else {}))
                              for t in cl_tabs for z in t.zeilen]
            if any(t.spalten != cl_tabs[0].spalten for t in cl_tabs[1:]):
                befunde.append({"art": "spalten_abweichend", "codeliste": e["code"]})
        weitere = [{"seiten": t.seiten, "spalten": t.spalten, "zeilen": t.zeilen}
                   for t in tabs if t not in ebd_tabs and t not in cl_tabs]
        if weitere:
            e["weitere_tabellen"] = weitere
    # Codelisten unter einem EBD (Nummer als Präfix: 8.1.1 E_0200 → 8.1.1.1 S_0090)
    for e in eintraege:
        if e["art"] == "codeliste":
            for x in eintraege:
                if x["art"] == "ebd" and e["nummer"].startswith(x["nummer"] + "."):
                    e["ebd"] = x["code"]
                    x.setdefault("codelisten", []).append(e["code"])

    zeilen_bereinigen(tabellen)
    # Gegenprobe: jeder Code, der im PDF in einer Tabelle des Eintrags steht, muss im Ergebnis stehen –
    # sonst ist eine Tabelle (oder ein Teil davon) nicht gelesen worden
    for e in eintraege:
        text = json.dumps(e, ensure_ascii=False)
        if verloren := sorted(c for c in codes_im_pdf.get(id(e), ()) if not re.search(rf"\b{c}\b", text)):
            befunde.append({"art": "code_nicht_gelesen", "eintrag": e["code"], "nummer": e["nummer"], "codes": verloren})
    ergebnis: dict = {
        "schema": SCHEMA,
        "dokument": {"datei": pfad.name, **dokument, "seiten": seitenzahl},
        "kapitel": kapitel,
        "ebd": [e for e in eintraege if e["art"] == "ebd"],
        "codelisten": [e for e in eintraege if e["art"] == "codeliste"],
        "fussnoten": sorted(noten.values(), key=lambda f: int(f["nr"])),
    }
    for e in ergebnis["ebd"] + ergebnis["codelisten"]:
        e.pop("art", None)
    for art in ("ebd", "codelisten", "fussnoten"):
        ergebnis[art] = _berichtige(ergebnis[art], wortschatz)
    ergebnis["pruefung"] = _pruefe(ergebnis, befunde)
    gefunden: dict[str, int] = {k["nummer"]: k["seite"] for k in kapitel}
    for e in eintraege:
        gefunden.setdefault(e["nummer"], e["seiten"][0])
    ergebnis["pruefung"].update(inhalt.pruefe(gefunden))
    if ergebnis["pruefung"]["kapitel_fehlt"]:
        ergebnis["pruefung"]["in_ordnung"] = False
    return ergebnis


def _berichtige(wert, wortschatz: set[str]):
    """Alle Texte eines Ergebnisses: stehen gebliebene Trennstriche (``berichtige_trennung``) und der
    Abstand vor dem Doppelpunkt („Hinweis : z. B.“, andere Schrift im PDF)."""
    if isinstance(wert, str):
        return re.sub(r"(?<=[a-zäöüß]) :(?=\s|$)", ":", berichtige_trennung(wert, wortschatz))
    if isinstance(wert, list):
        return [_berichtige(w, wortschatz) for w in wert]
    if isinstance(wert, dict):
        return {k: _berichtige(w, wortschatz) for k, w in wert.items()}
    return wert


def _pruefe(e: dict, befunde: list[dict]) -> dict:
    """Sprünge auf vorhandene Schritte, Ergebnis ohne Folge und Code, Verweise auf vorhandene EBD."""
    vorhanden = {x["code"] for x in e["ebd"]}
    sprung_ohne_ziel, ohne_ausgang, verweis_unbekannt, ruecksprung = [], [], [], []
    doppelt = sorted({x["code"] for x in e["ebd"] if sum(y["code"] == x["code"] for y in e["ebd"]) > 1})
    for x in e["ebd"]:
        nummern = [s.get("nummer", s["nr"]) for s in x.get("schritte", [])]
        for s in x.get("schritte", []):
            for r in s["ergebnisse"]:
                if r["folge"] and r["folge"] != "Ende" and r["folge"] not in nummern:
                    sprung_ohne_ziel.append({"ebd": x["code"], "nr": s["nr"], "folge": r["folge"]})
                eigene = s.get("nummer", s["nr"])
                if r["folge"] and eigene.isdigit() and r["folge"].isdigit() and int(r["folge"]) <= int(eigene):
                    ruecksprung.append({"ebd": x["code"], "nr": s["nr"], "folge": r["folge"]})
                if not r["folge"] and not r["code"] and not r.get("zusatz") and not r.get("ebd_verweise"):
                    ohne_ausgang.append({"ebd": x["code"], "nr": s["nr"], "ergebnis": r["ergebnis"]})
                for v in r.get("ebd_verweise", []):
                    if v not in vorhanden:
                        verweis_unbekannt.append({"ebd": x["code"], "nr": s["nr"], "verweis": v})
        if x.get("basiert_auf") and x["basiert_auf"] not in vorhanden:
            verweis_unbekannt.append({"ebd": x["code"], "basiert_auf": x["basiert_auf"]})
    mehrfach = []
    je_code: dict[str, list[dict]] = {}
    for c in e["codelisten"]:
        je_code.setdefault(c["code"], []).append(c)
    for code, liste in sorted(je_code.items()):
        if len(liste) > 1:
            inhalte = {repr([{k: v for k, v in z.items() if k not in ("seite", "fussnoten")}
                             for z in c.get("eintraege", [])]) for c in liste}
            mehrfach.append({"codeliste": code, "nummern": [c["nummer"] for c in liste], "gleich": len(inhalte) == 1})
    ohne_tabelle = [x["code"] for x in e["ebd"] if "schritte" not in x and not x["text"] and not x.get("codelisten")]
    cl_ohne = [x["code"] for x in e["codelisten"] if "eintraege" not in x]
    return {
        "ebd": len(e["ebd"]),
        "ebd_mit_tabelle": sum("schritte" in x for x in e["ebd"]),
        "ebd_nur_text": sum("schritte" not in x and bool(x["text"]) for x in e["ebd"]),
        "ebd_nur_codelisten": sum("schritte" not in x and not x["text"] and bool(x.get("codelisten"))
                                  for x in e["ebd"]),
        "schritte": sum(len(x.get("schritte", [])) for x in e["ebd"]),
        "codelisten": len(e["codelisten"]),
        "codelisten_eintraege": sum(len(x.get("eintraege", [])) for x in e["codelisten"]),
        "ebd_ohne_tabelle": ohne_tabelle,
        "codeliste_ohne_tabelle": cl_ohne,
        "ebd_doppelt": doppelt,
        "codeliste_mehrfach": mehrfach,
        "sprung_ohne_ziel": sprung_ohne_ziel,
        "ruecksprung": ruecksprung,
        "ende_ohne_code": ohne_ausgang,
        "ebd_verweis_unbekannt": verweis_unbekannt,
        "befunde": befunde,
        "in_ordnung": bool(e["ebd"]) and not sprung_ohne_ziel and not befunde,
    }
