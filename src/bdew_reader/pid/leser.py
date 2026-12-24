"""BDEW_PID_PDF_READER: Anwendungsübersicht der Prüfidentifikatoren (PID-Übersicht).

Tabellen des Dokuments (Version 4.0):

1. „Prüfidentifikator zu Prozessschritt / API Webservice zu Prozessschritt“
   (A3 quer, je Zeile ein Prozessschritt; ein Prüfi kommt in mehreren Zeilen vor)
2. „Tupel-Übersicht“ (ZG-/ZO-Kennungen)
3. „Objekteigenschaften“ (OE-nn)
4. „Erweiterte Zuordnungslogik“ (EZ-nn)

Jede Tabellenseite trägt oben ihren Titel („Anwendungsübersicht der
Prüfidentifikatoren <Titel>“); daran werden die Seiten erkannt. Die Spalten
der Tabelle 1 ergeben sich aus den senkrechten Linien, weil Anzahl und Breite
je Version wechseln: Version 3.3 hat noch keine Spalten „Stelle der
Zuordnungsprüfung“ und „EBD-Code / Codeliste“ (Feld `spalten_fehlend`). In den
anderen Tabellen stehen sie fest, verankert an der wiederholten Kopfzeile. Eine Zeile
beginnt mit dem Wert der ersten Spalte (Lfd. Nr., ZG-/ZO-, OE-, EZ-Kennung);
Folgezeilen und Zellen über den Seitenwechsel werden angehängt. „--“ steht im
Dokument für „kein Eintrag“ und wird als leere Zeichenkette ausgegeben.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from bdew_reader.kern import Seite, Wort, lies_seiten, normalisiere, teile_an_kanten, zeilen
from bdew_reader.kern.seite import BERUEHRUNG, verbinde_woerter
from bdew_reader.kern.umbruch import UMBRUCH, _umbruch_ohne_strich, _wortkern, loese_umbrueche, verbinde_zeile, wortschatz_der_seite

SCHEMA = "bdew-reader/pid/1"

KOPF_BEREICH = 105.0        # Seitentitel und Tabellenkopf
FUSS_SCHRIFT_MAX = 6.0      # Fußzeile („EDI@Energy Anwendungsübersicht … Seite n“) 5,2 pt
TOLERANZ = 3.0
TEXT_EINZUG = 1.3           # pt: Text beginnt so weit rechts der Spaltenlinie
KANTE_TRENNUNG = 1.5   # pt: Zeichen ab hier links der Kante gehören schon zur nächsten Spalte

_FUSS = re.compile(r"Prüfidentifikatoren\s+(\d+\.\d+)\s+(\d{2}\.\d{2}\.\d{4})")
_LFD = re.compile(r"^\d+$")

# --- Tabellenbeschreibungen -------------------------------------------------
# (Feld, Stichwort der Kopfzeile, Versatz der Spaltenkante zum Stichwort)


@dataclass
class Tabelle:
    titel: str                          # Seitentitel nach „Anwendungsübersicht der …“
    schluessel: str                     # Name in der Ausgabe
    spalten: list[tuple[str, float]]    # (Feld, linke Kante relativ zur ersten Spalte)
    beginn: re.Pattern                  # Wert der ersten Spalte, der eine Zeile beginnt
    zeilenweise: tuple[str, ...] = ()   # Felder, deren Zeilen erhalten bleiben (Liste)
    spaeter: tuple[str, ...] = ()       # Felder, die es in älteren Versionen noch nicht gibt


# Tabelle 1: Kanten aus den senkrechten Linien; die Zahlen (Version 4.0) gelten nur, wenn
# Linien fehlen. „Stelle der Zuordnungsprüfung“, „Sparte Strom/Gas“ sind zentriert
TABELLE_1 = Tabelle(
    titel="Prüfidentifikator zu Prozessschritt", schluessel="prozessschritte",
    spalten=[("lfd_nr", 0), ("ahb", 27), ("beschreibung", 110), ("pruefi", 234), ("reaktion_auf", 266),
             ("prozessbeschreibung", 298), ("kapitel", 358), ("sequenzdiagramm", 407),
             ("prozessschritt", 507), ("aktion", 546), ("von", 637), ("an", 713),
             ("zuordnung_objekt", 790), ("zuordnung_geschaeftsvorfall", 848), ("erweiterte_zuordnung", 907),
             ("objekteigenschaft", 937), ("stelle_zuordnungspruefung", 967), ("sparte_strom", 996),
             ("sparte_gas", 1020), ("uebertragungsweg", 1034), ("api_kennung", 1065), ("code", 1106),
             ("fussnote", 1144)],
    beginn=_LFD, spaeter=("stelle_zuordnungspruefung", "code"),
)
TABELLE_2 = Tabelle(
    titel="Tupel-Übersicht", schluessel="tupel",
    spalten=[("kennung", 0), ("segmentangabe", 45), ("tupel", 148), ("bezeichnung", 336), ("nachrichtentyp", 468)],
    beginn=re.compile(r"^Z[GO]-[A-Z]+\d+$"), zeilenweise=("segmentangabe", "bezeichnung"),
)
TABELLE_3 = Tabelle(
    titel="Objekteigenschaften", schluessel="objekteigenschaften",
    spalten=[("kennung", 0), ("identifikator", 111), ("beschreibung", 215), ("segment", 418)],
    beginn=re.compile(r"^OE-\d+$"), zeilenweise=("segment",),
)
TABELLE_4 = Tabelle(
    titel="Erweiterte Zuordnungslogik", schluessel="erweiterte_zuordnungslogik",
    spalten=[("kennung", 0), ("logik", 45), ("voraussetzungen", 317)],
    beginn=re.compile(r"^EZ-\d+$"), zeilenweise=("logik",),
)
TABELLEN = [TABELLE_1, TABELLE_2, TABELLE_3, TABELLE_4]

# Erste Spalte: Stichwort der Kopfzeile, an dem die Kanten verankert sind
_ANKER = {"prozessschritte": "Lfd.", "tupel": "Tupel-Kenn-", "objekteigenschaften": "Objekteigenschaftsbezeichnung",
          "erweiterte_zuordnungslogik": "Erweiterte"}


def _titel(seite: Seite) -> str:
    oben = [z for z in zeilen(seite.woerter) if z[0].oben < 40]
    return " ".join(w.text for z in oben for w in z)


def _tabelle_der_seite(seite: Seite) -> Tabelle | None:
    titel = _titel(seite)
    if "Prüfidentifikatoren" not in titel:
        return None
    for t in TABELLEN:
        if t.titel in titel:
            return t
    return None


def _kopfanker(seite: Seite, tab: Tabelle) -> tuple[float, float] | None:
    """(x der ersten Spalte, Unterkante des Kopfes)."""
    anker = _ANKER[tab.schluessel]
    zs = [z for z in zeilen(seite.woerter) if 40 < z[0].oben < 120]
    for i, z in enumerate(zs):
        if z[0].text == anker:
            # Kopf endet vor der ersten Zeile, die mit einem Zeilenbeginn (Lfd. Nr., Kennung) anfängt
            erste = next((z2 for z2 in zeilen(seite.woerter) if z2[0].oben > z[0].oben
                          and tab.beginn.match(z2[0].text) and abs(z2[0].x0 - z[0].x0) <= TOLERANZ), None)
            unten = erste[0].oben - 0.5 if erste is not None else z[-1].unten
            return z[0].x0, unten
    return None


def _kanten(seite: Seite, tab: Tabelle, x_erste: float, kopf_unten: float) -> list[tuple[str, float]]:
    """Linke Kante je Spalte. Tabelle mit `spaeter`: aus den senkrechten Linien des Kopfes; die
    Anzahl der Spalten entscheidet, ob die späteren Felder da sind."""
    fest = [(f, x_erste + d) for f, d in tab.spalten]
    if not tab.spaeter:
        return fest
    xs: list[float] = []
    for x in sorted(li.x0 for li in seite.linien if abs(li.x1 - li.x0) < 1.0 and li.oben < kopf_unten <= li.unten + 2.0
                    or abs(li.x1 - li.x0) < 1.0 and 40 < li.oben < kopf_unten):
        if not xs or x - xs[-1] > 2.0:
            xs.append(x)
    felder = [f for f, _ in tab.spalten]
    if len(xs) == len(felder) + 1 - len(tab.spaeter):
        felder = [f for f in felder if f not in tab.spaeter]
    if len(xs) != len(felder) + 1:
        return fest
    return [(f, x + TEXT_EINZUG) for f, x in zip(felder, xs)]


# --- Zeilen -------------------------------------------------------------------

@dataclass
class _Zeile:
    seiten: list[int]
    zellen: dict[str, list[str]] = field(default_factory=dict)   # Feld → Zeilen
    rand: dict[str, float] = field(default_factory=dict)          # Feld → rechte Kante letztes Wort
    befunde: list[dict] = field(default_factory=list)


def _verbinde_beruehrende(ws: list[Wort]) -> list[Wort]:
    ergebnis: list[Wort] = []
    for w in sorted(ws, key=lambda w: w.x0):
        v = ergebnis[-1] if ergebnis else None
        if v is not None and abs(w.oben - v.oben) < 1.0 and -1.0 < w.x0 - v.x1 < BERUEHRUNG:
            ergebnis[-1] = verbinde_woerter(v, w)
        else:
            ergebnis.append(w)
    return ergebnis


def _ebenen(w: Wort) -> list[str]:
    """Übereinander gedruckte Texte in einem Wort (Zeichen überlappen sich, Grundlinien
    leicht versetzt): PID 4.0 S. 68, „G_0068“ über „--“. Ein Eintrag, wenn nichts überlappt."""
    z = w.zeichen
    if len(z) < 2 or not any(z[i][1] < z[i - 1][2] - 1.0 for i in range(1, len(z))):
        return [w.text]
    lagen: dict[float, list[str]] = {}
    for c in z:
        lagen.setdefault(round(c[3], 1), []).append(c[0])
    if len(lagen) < 2:
        return [w.text]
    return [normalisiere("".join(cs)) for _, cs in sorted(lagen.items())]


def _spalte(x0: float, kanten: list[tuple[str, float]]) -> str:
    feld = kanten[0][0]
    for f, k in kanten:
        if x0 >= k - TOLERANZ:
            feld = f
    return feld


def _lies_tabellenseite(seite: Seite, tab: Tabelle, zeilen_: list[_Zeile], legende: list[str],
                        mitten: set[str], vollstaendig: set[str]) -> list[str]:
    """Liest die Seite in `zeilen_` ein; gibt die Felder zurück, deren Spalte es dort gibt."""
    anker = _kopfanker(seite, tab)
    if anker is None:
        return []
    x_erste, kopf_unten = anker
    kanten = _kanten(seite, tab, x_erste, kopf_unten)
    rechte = {f: (kanten[i + 1][1] if i + 1 < len(kanten) else seite.breite) for i, (f, _) in enumerate(kanten)}
    in_legende = False
    for z in zeilen(seite.woerter):
        if z[0].oben <= kopf_unten or max(w.groesse for w in z) <= FUSS_SCHRIFT_MAX:
            continue
        if z[0].oben > seite.hoehe - 30:
            continue
        # „Legende:“ (Tabelle 4) beendet die Tabelle; der Text dahinter erklärt die Pfeilnotation
        if z[0].text == "Legende:" or in_legende:
            if in_legende:
                legende.append(" ".join(w.text for w in z))
            in_legende = True
            continue
        teile: dict[str, list[Wort]] = {}
        ueberdruckt: list[tuple[str, list[str]]] = []
        for w in (t for w in z for t in teile_an_kanten(w, [k for _, k in kanten[1:]], KANTE_TRENNUNG)):
            f = _spalte(w.x0, kanten)
            ebenen = _ebenen(w)
            if len(ebenen) > 1:
                ueberdruckt.append((f, ebenen))
                inhalt = [e for e in ebenen if _wert(e)] or ebenen[:1]
                w = Wort(text=" ".join(inhalt), x0=w.x0, x1=w.x1, oben=w.oben, unten=w.unten,
                         schrift=w.schrift, groesse=w.groesse, farbe=w.farbe)
            teile.setdefault(f, []).append(w)
        erste = teile.get(kanten[0][0], [])
        if erste and tab.beginn.match(erste[0].text) and erste[0].x0 <= x_erste + TOLERANZ:
            zeilen_.append(_Zeile(seiten=[seite.nummer]))
        elif not zeilen_:
            continue                      # Text vor der ersten Zeile (z. B. Erläuterung)
        zeile = zeilen_[-1]
        for f, ebenen in ueberdruckt:
            zeile.befunde.append({"art": "ueberdruckt", "feld": f, "seite": seite.nummer, "texte": ebenen})
        if seite.nummer not in zeile.seiten:
            zeile.seiten.append(seite.nummer)
        # Innerhalb einer Zelle aneinanderstoßende Wörter zusammenfügen: pdfplumber trennt bei
        # wechselnder Teilschrift („Überfü“ + „hrungszeitreihe“), und die Teile liegen in der
        # Zeichenreihenfolge nicht nebeneinander. Erst nach der Trennung an den Spaltenkanten,
        # damit Nachbarzellen nicht verschmelzen.
        teile = {f: _verbinde_beruehrende(ws) for f, ws in teile.items()}
        for f, ws in teile.items():
            mitten.update(_wortkern(w.text) for w in ws[1:])
            vollstaendig.update(_wortkern(w.text) for w in ws[:-1])
            teil = " ".join(w.text for w in ws)
            liste = zeile.zellen.setdefault(f, [])
            if f in tab.zeilenweise or not liste:
                liste.append(teil)
            elif _umbruch_ohne_strich(liste[-1], zeile.rand.get(f, 0), rechte[f] - TOLERANZ, teil):
                liste[-1] += UMBRUCH + teil
            else:
                liste[-1] = verbinde_zeile(liste[-1], teil)
            zeile.rand[f] = ws[-1].x1          # dieses PDF bricht auch hinter einem anderen Wort mitten im Wort um
    return [f for f, _ in kanten]


def _wert(text: str) -> str:
    return "" if text.strip() in ("--", "-", "–") else text.strip()


# --- Aufbereitung je Tabelle -------------------------------------------------

def _prozessschritt(z: dict) -> dict:
    d = {k: _wert(v) for k, v in z.items()}
    d["lfd_nr"] = int(d["lfd_nr"])
    d["sparte_strom"] = d.get("sparte_strom", "").upper() == "X"
    d["sparte_gas"] = d.get("sparte_gas", "").upper() == "X"
    # Spalte „Code“ trägt EBD-Code und Codeliste gemeinsam („E_3002 G_0067“)
    d["ebd"] = re.findall(r"\bE_\d{4}\b", d.get("code", ""))
    d["codelisten"] = re.findall(r"\b(?:[GS]_\d{4}|GS_\d{3})\b", d.get("code", ""))
    return d


_VORAUSSETZUNG = re.compile(r"^\[(\d+)\]\s*(.*)$")


def _ez(z: dict) -> dict:
    """Erweiterte Zuordnung: Logik zeilenweise; Voraussetzungen „[n] Text“ als Liste."""
    text = z.get("voraussetzungen", "")
    kopf, *eintraege = re.split(r"(?=\[\d+\]\s)", text)
    liste = []
    for e in eintraege:
        m = _VORAUSSETZUNG.match(e.strip())
        if m:
            liste.append({"nr": int(m.group(1)), "text": m.group(2).strip()})
    return {"kennung": z["kennung"], "logik": z.get("logik", []), "voraussetzungen_kopf": _wert(kopf),
            "voraussetzungen": liste}


def lies_pid(pfad: str | Path) -> dict:
    pfad = Path(pfad)
    roh: dict[str, list[_Zeile]] = {t.schluessel: [] for t in TABELLEN}
    legende: list[str] = []
    seiten_je: dict[str, list[int]] = {t.schluessel: [] for t in TABELLEN}
    wortschatz: set[str] = set()
    mitten: set[str] = set()
    vollstaendig: set[str] = set()
    version = stand = ""
    felder: set[str] = set()
    seitenzahl = 0
    for seite in lies_seiten(pfad):
        seitenzahl += 1
        alle, mitte, volle = wortschatz_der_seite(seite)
        wortschatz |= alle
        if not version:
            m = _FUSS.search(" ".join(w.text for w in seite.woerter if w.oben > seite.hoehe - 50))
            if m:
                version, stand = m.group(1), m.group(2)
        tab = _tabelle_der_seite(seite)
        if tab is None:
            mitten |= mitte
            vollstaendig |= volle
            continue
        seiten_je[tab.schluessel].append(seite.nummer)
        # In Tabellen zählt „mitten in der Zeile“ je Zelle, nicht je Seitenzeile
        gelesen = _lies_tabellenseite(seite, tab, roh[tab.schluessel], legende, mitten, vollstaendig)
        if tab is TABELLE_1:
            felder.update(gelesen)

    def zellen(z: _Zeile, tab: Tabelle) -> dict:
        d = {}
        for f, _ in tab.spalten:
            teile = [loese_umbrueche(t, wortschatz, mitten, vollstaendig) for t in z.zellen.get(f, [])]
            d[f] = [t for t in teile if _wert(t)] if f in tab.zeilenweise else " ".join(teile)
        return d

    ergebnis: dict = {
        "schema": SCHEMA,
        "dokument": {"datei": pfad.name, "version": version, "stand": stand, "seiten": seitenzahl},
    }
    schritte = [dict(_prozessschritt(zellen(z, TABELLE_1)), seiten=z.seiten, befunde=z.befunde)
                for z in roh["prozessschritte"]]
    ergebnis["prozessschritte"] = schritte
    # Spalten, die diese Version nicht führt: Ihre Felder sind leer, das heißt nicht „kein Eintrag“
    ergebnis["spalten_fehlend"] = [f for f, _ in TABELLE_1.spalten if f not in felder]
    ergebnis["tupel"] = [dict(zellen(z, TABELLE_2), seiten=z.seiten) for z in roh["tupel"]]
    ergebnis["objekteigenschaften"] = [dict(zellen(z, TABELLE_3), seiten=z.seiten) for z in roh["objekteigenschaften"]]
    ergebnis["erweiterte_zuordnungslogik"] = [dict(_ez(zellen(z, TABELLE_4)), seiten=z.seiten)
                                              for z in roh["erweiterte_zuordnungslogik"]]
    ergebnis["legende_erweiterte_zuordnungslogik"] = legende
    ergebnis["pruefidentifikatoren"] = _je_pruefi(schritte)
    ergebnis["pruefung"] = _pruefe(ergebnis, seiten_je)
    return ergebnis


def _je_pruefi(schritte: list[dict]) -> list[dict]:
    """Verdichtung je Prüfidentifikator: AHB, Beschreibung, Sparten, Übertragungswege, Lfd. Nr."""
    je: dict[str, dict] = {}
    for s in schritte:
        p = s.get("pruefi", "")
        if not re.fullmatch(r"\d{5}", p):
            continue
        e = je.setdefault(p, {"pruefi": p, "ahb": [], "beschreibung": [], "sparte_strom": False,
                              "sparte_gas": False, "uebertragungsweg": [], "lfd_nr": []})
        for k in ("ahb", "beschreibung", "uebertragungsweg"):
            if s.get(k) and s[k] not in e[k]:
                e[k].append(s[k])
        e["sparte_strom"] |= s["sparte_strom"]
        e["sparte_gas"] |= s["sparte_gas"]
        e["lfd_nr"].append(s["lfd_nr"])
    return sorted(je.values(), key=lambda e: e["pruefi"])


def _pruefe(e: dict, seiten_je: dict) -> dict:
    schritte = e["prozessschritte"]
    lfd = [s["lfd_nr"] for s in schritte]
    doppelt = sorted({n for n in lfd if lfd.count(n) > 1})
    pruefi_unklar = sorted({s["pruefi"] for s in schritte if s["pruefi"] and not re.fullmatch(r"\d{5}", s["pruefi"])})
    tupel = {t["kennung"] for t in e["tupel"]}
    oe = {o["kennung"] for o in e["objekteigenschaften"]}
    ez = {z["kennung"] for z in e["erweiterte_zuordnungslogik"]}

    def kennungen(text: str, muster: str) -> set[str]:
        return set(re.findall(muster, text))
    ohne_tupel = sorted({k for s in schritte for f in ("zuordnung_objekt", "zuordnung_geschaeftsvorfall")
                         for k in kennungen(s.get(f, ""), r"Z[GO]-[A-Z]+\d+") if k not in tupel})
    ohne_oe = sorted({k for s in schritte for k in kennungen(s.get("objekteigenschaft", ""), r"OE-\d+") if k not in oe})
    ohne_ez = sorted({k for s in schritte for k in kennungen(s.get("erweiterte_zuordnung", ""), r"EZ-\d+")
                      if k not in ez})
    return {
        "seiten": seiten_je,
        "prozessschritte": len(schritte),
        "pruefidentifikatoren": len(e["pruefidentifikatoren"]),
        "tupel": len(e["tupel"]), "objekteigenschaften": len(e["objekteigenschaften"]),
        "erweiterte_zuordnungslogik": len(e["erweiterte_zuordnungslogik"]),
        "lfd_nr_doppelt": doppelt,
        "pruefi_nicht_fuenfstellig": pruefi_unklar,
        "tupel_ohne_eintrag": ohne_tupel,
        "objekteigenschaft_ohne_eintrag": ohne_oe,
        "erweiterte_zuordnung_ohne_eintrag": ohne_ez,
        "ueberdruckt": [{"lfd_nr": s["lfd_nr"], **b} for s in schritte for b in s["befunde"]
                        if b["art"] == "ueberdruckt"],
        # Verweise ohne Eintrag sind Befunde im Dokument (z. B. ZG-T33), keine Lesefehler
        "in_ordnung": bool(schritte) and not doppelt and not pruefi_unklar,
    }
