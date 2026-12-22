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
from dataclasses import dataclass, field
from pathlib import Path

from bdew_reader.kern import Seite, Wort, lies_seiten, normalisiere, zeilen
from bdew_reader.kern.raster import Raster, Zelle, in_zelle, raster_der_seite
from bdew_reader.kern.umbruch import verbinde_zeile

SCHEMA = "bdew-reader/codeliste/1"

HOCH = 0.85           # Zeichen bis 85 % der Zeilenschrift gelten als hochgestellt (8 pt zu 10 pt, 6 zu 9)
RAND = 3.0            # pt: Toleranz an der linken Spaltenkante
KOPF_BEREICH = 60.0   # pt: Seitenkopf (Titel des Dokuments)
FUSS_BEREICH = 80.0   # pt über dem unteren Seitenrand: Fußzeile
FUSS_SCHRIFT = 7.5    # pt: Fußzeile „Version: … Seite n von m“

_KAPITEL = re.compile(r"^\d+(?:\.\d+)*$")
_CODE = re.compile(r"^\d[\d ]*\d$")


# --- Wörter mit Hochzahlen ------------------------------------------------------

@dataclass
class _Teil:
    text: str
    hoch: list[str] = field(default_factory=list)    # Fußnotenverweise


def _zerlege(w: Wort, grundgroesse: float) -> _Teil:
    """Trennt Hochzahlen vom Wort: „Marktlokation2“ → „Marktlokation“, [2]."""
    if not w.zeichen or not grundgroesse:
        return _Teil(w.text)
    normal, hoch, aktuell = [], [], []
    for c in w.zeichen:
        groesse = c[4] if len(c) > 4 else 0.0
        if groesse and groesse < HOCH * grundgroesse:
            aktuell.append(c[0])
        else:
            if aktuell:
                hoch.append("".join(aktuell))
                aktuell = []
            normal.append(c[0])
    if aktuell:
        hoch.append("".join(aktuell))
    hoch = [h.strip() for h in hoch if h.strip()]
    return _Teil(normalisiere("".join(normal)), [x for h in hoch for x in re.findall(r"\d+", h)])


def _grundgroesse(woerter: list[Wort]) -> float:
    groessen = [c[4] for w in woerter for c in w.zeichen if len(c) > 4 and c[4]]
    return max(groessen) if groessen else max((w.groesse for w in woerter), default=0.0)


def _text_mit_verweisen(woerter: list[Wort]) -> tuple[str, list[str]]:
    """Text eines Bereichs (Zelle, Absatz) zeilenweise; Hochzahlen getrennt."""
    if not woerter:
        return "", []
    grund = _grundgroesse(woerter)
    text, verweise = "", []
    gruppen = zeilen(woerter)
    if all(w.gedreht for w in woerter):
        # senkrechter Text: Zeilen stehen nebeneinander, von links nach rechts
        gruppen = [[w] for w in sorted(woerter, key=lambda w: (round(w.x0), w.oben))]
        spalten: list[list[Wort]] = []
        for w in sorted(woerter, key=lambda w: w.x0):
            if spalten and abs(spalten[-1][0].x0 - w.x0) < 2:
                spalten[-1].append(w)
            else:
                spalten.append([w])
        gruppen = [sorted(s, key=lambda w: -w.unten) for s in spalten]
    for z in gruppen:
        # Hochzahlen gegen die Schrift der eigenen Zeile prüfen: eine ganze Zeile in kleinerer
        # Schrift („(energetisch DE6063 = 47)“) ist keine Hochzahl; nur Ziffern allein in einer Zeile
        # (etwas höher gesetzt) werden gegen die Zelle geprüft
        zgrund = _grundgroesse(z)
        if all(re.fullmatch(r"[\d,\s]+", w.text) for w in z):
            zgrund = grund
        teile = [_zerlege(w, zgrund) for w in z]
        for t in teile:
            verweise.extend(t.hoch)
        zeile = " ".join(t.text for t in teile if t.text)
        if not zeile:
            continue
        text = verbinde_zeile(text, zeile) if text else zeile
    return text, list(dict.fromkeys(verweise))


# --- Tabellen -------------------------------------------------------------------

@dataclass
class _Tabelle:
    kapitel: str
    titel: str
    spalten: list[str]
    seiten: list[int]
    zeilen: list[dict] = field(default_factory=list)
    kopf_verweise: dict[str, list[str]] = field(default_factory=dict)
    kanten: list[float] = field(default_factory=list)


def _kanten(werte: list[float]) -> list[float]:
    ergebnis: list[float] = []
    for w in sorted(werte):
        if ergebnis and w - ergebnis[-1] < 1.5:
            continue
        ergebnis.append(w)
    return ergebnis


def _spalte(x: float, kanten: list[float]) -> int:
    for i in range(len(kanten) - 1):
        if x < kanten[i + 1]:
            return i
    return len(kanten) - 2


MIN_ZEILE = 6.0       # pt: niedrigere Bänder (Versatz zwischen Kopf und Daten) zählen zur nächsten Zeile


def _reihen(zellen: list[Zelle]) -> list[tuple[float, float]]:
    """Zeilenbänder der Datenzellen: die feinste Teilung aus Ober- und Unterkanten aller
    Datenzellen. Verbundene Zellen über mehrere Zeilen (z. B. „Wirkarbeit“ für Zählerstand,
    Vorschub, Lastgang) teilen die Zeile so nicht; ihr Text gilt für jede Zeile, die sie überdecken."""
    lagen = _kanten([y for z in zellen for y in (z.oben, z.unten)])
    baender: list[list[float]] = []
    for o, u in zip(lagen, lagen[1:]):
        if baender and baender[-1][1] - baender[-1][0] < MIN_ZEILE:
            baender[-1][1] = u
        else:
            baender.append([o, u])
    if len(baender) > 1 and baender[-1][1] - baender[-1][0] < MIN_ZEILE:
        baender[-2][1] = baender.pop()[1]
    # nur Bänder, in denen eine Zelle liegt
    return [(o, u) for o, u in baender if any(z.oben <= (o + u) / 2 <= z.unten for z in zellen)]


def _spaltennamen(r: Raster, woerter: list[Wort]) -> tuple[list[str], list[float], dict[str, list[str]], float]:
    """Spalten der Tabelle und ihr Name aus den Kopfzellen darüber („Messprodukt gegenüber MSB
    von Marktrolle bestellbar / NB“). Die Spaltenkanten kommen allein aus dem Kopf: Datenzeilen
    haben oft keine senkrechten Rahmen (nur nach der ersten Spalte), andere teilen eine Spalte
    in Unterzellen (Code | Text), die zur Spalte gehören.
    """
    kopf = [z for z in r.zellen if z.kopf]
    kanten = _kanten([r.x0, r.x1] + [x for z in kopf for x in (z.x0, z.x1)])
    n = len(kanten) - 1
    namen: list[list[str]] = [[] for _ in range(n)]
    verweise: dict[int, list[str]] = {}
    for z in sorted(kopf, key=lambda z: z.oben):
        text, vw = _text_mit_verweisen([w for w in woerter if in_zelle(w, z)])
        von, bis = _spalte(z.x0 + 1, kanten), _spalte(z.x1 - 1, kanten)
        for i in range(von, bis + 1):
            if text and (not namen[i] or namen[i][-1] != text):
                namen[i].append(text)
            if vw:
                verweise.setdefault(i, []).extend(vw)
    ergebnis = [" / ".join(x) if x else f"Spalte {i + 1}" for i, x in enumerate(namen)]
    gesehen: dict[str, int] = {}
    for i, name in enumerate(ergebnis):
        gesehen[name] = gesehen.get(name, 0) + 1
        if gesehen[name] > 1:
            ergebnis[i] = f"{name} ({gesehen[name]})"
    kv = {ergebnis[i]: list(dict.fromkeys(v)) for i, v in verweise.items()}
    unten = max((z.unten for z in kopf), default=r.oben)
    return ergebnis, kanten, kv, unten


def _datenzeilen(r: Raster, spalten: list[str], kanten: list[float], kopf_unten: float,
                 woerter: list[Wort], seite: int) -> list[dict]:
    daten = [z for z in r.zellen if not z.kopf and z.mitte_y > kopf_unten]
    ergebnis = []
    baender = _reihen(daten)
    for oben, unten in baender:
        verbunden_erste = False
        mitte = (oben + unten) / 2
        zellen_reihe = [z for z in daten if z.oben <= mitte <= z.unten]
        texte: dict[int, tuple[str, list[str]]] = {}
        for i in range(len(kanten) - 1):
            links, rechts = kanten[i], kanten[i + 1]
            spalte_zellen = [z for z in zellen_reihe if z.x0 < rechts - RAND and z.x1 > links + RAND]
            # über mehrere Zeilen verbundene Zelle: ganzer Zellinhalt für jede Zeile
            hoch = [z for z in spalte_zellen
                    if sum(1 for o, u in baender if z.oben <= (o + u) / 2 <= z.unten) > 1]
            if hoch:
                z = hoch[0]
                o, u = z.oben, z.unten
                if i == 0:
                    verbunden_erste = True
            else:
                o, u = oben, unten
            ws = [w for w in woerter if o <= (w.oben + w.unten) / 2 <= u and _spalte(w.x0 + RAND, kanten) == i]
            if not ws:
                continue
            # Unterzellen innerhalb der Spalte (Code | Text, untereinander): je Unterzelle lesen
            unter = [z for z in zellen_reihe if z.x0 >= links - 1.5 and z.x1 <= rechts + 1.5]
            if not hoch and len(unter) >= 2:
                teile, vw = [], []
                for z in sorted(unter, key=lambda z: (round(z.oben), z.x0)):
                    tx, v = _text_mit_verweisen([w for w in ws if in_zelle(w, z)])
                    if tx:
                        teile.append(tx)
                    vw.extend(v)
                texte[i] = (" ".join(teile), list(dict.fromkeys(vw)))
            else:
                texte[i] = _text_mit_verweisen(ws)
        werte: dict[str, str] = {}
        verweise: dict[str, list[str]] = {}
        for i, (text, vw) in texte.items():
            werte[spalten[i]] = text
            if vw:
                verweise[spalten[i]] = vw
        if not any(werte.values()):
            continue
        zeile = {"werte": {s: werte.get(s, "") for s in spalten}, "seite": seite}
        if verbunden_erste:
            zeile["_verbunden"] = True        # erste Spalte über mehrere Zeilen verbunden (nur intern)
        if verweise:
            zeile["fussnoten"] = verweise
        ergebnis.append(zeile)
    return ergebnis


def _haenge_an(zeile: dict, rest: dict) -> None:
    for s, v in rest["werte"].items():
        if v:
            zeile["werte"][s] = verbinde_zeile(zeile["werte"][s], v) if zeile["werte"][s] else v
    for s, vw in rest.get("fussnoten", {}).items():
        zeile.setdefault("fussnoten", {}).setdefault(s, []).extend(x for x in vw if x not in zeile["fussnoten"][s])
    zeile.setdefault("seiten_folge", []).append(rest["seite"])


def _gleicher_kopf(a: list[str], b: list[str]) -> bool:
    """Wiederholter Kopf auf der Folgeseite: gleiche Spaltenzahl, überwiegend gleiche Namen
    (Unterzeilen und verbundene Kopfzellen weichen teils ab)."""
    if len(a) != len(b):
        return False
    gleich = sum(_grundname(x) == _grundname(y) for x, y in zip(a, b))
    return gleich * 2 > len(a)


def _grundname(name: str) -> str:
    return re.sub(r" \(\d+\)$", "", name.split(" / ")[0])


# --- Seite ------------------------------------------------------------------------

def _ist_fusszeile(z: list[Wort], seite: Seite) -> bool:
    return max(w.groesse for w in z) <= FUSS_SCHRIFT or z[0].oben < KOPF_BEREICH


def _ueberschrift(z: list[Wort]) -> tuple[str, str] | None:
    if not z or not all(w.fett for w in z) or len(z) < 2:
        return None
    if not _KAPITEL.match(z[0].text) or z[0].x0 > 80:
        return None
    if any("..." in w.text for w in z):
        return None                       # Inhaltsverzeichnis
    return z[0].text, " ".join(w.text for w in z[1:])


def _marken_verbinden(z_liste: list[list[Wort]]) -> list[list[Wort]]:
    """Eine Fußnotenziffer steht oft etwas höher als ihr Text und bildet eine eigene Zeile
    („8“ bei 489 pt, „Die Artikel-ID …“ bei 492 pt): mit der folgenden Zeile verbinden."""
    ergebnis: list[list[Wort]] = []
    i = 0
    while i < len(z_liste):
        z = z_liste[i]
        if (i + 1 < len(z_liste) and len(z) == 1 and z[0].text.isdigit()
                and z_liste[i + 1][0].oben - z[0].oben < 6 and z[0].x1 <= z_liste[i + 1][0].x0 + 1
                and z[0].groesse < 0.95 * _grundgroesse(z_liste[i + 1])):
            ergebnis.append(z + z_liste[i + 1])
            i += 2
            continue
        ergebnis.append(z)
        i += 1
    return ergebnis


def _ist_marke(z: list[Wort], grund: float) -> bool:
    """Zeile beginnt mit einer Fußnotenziffer: Ziffern in kleinerer Schrift, hochgestellt
    gegenüber dem folgenden Text (8 pt zu 9 pt, 1–3 pt höher) oder deutlich kleiner."""
    erstes = z[0]
    if not erstes.zeichen or not erstes.zeichen[0][0].isdigit():
        return False
    groesse = erstes.zeichen[0][4] if len(erstes.zeichen[0]) > 4 else erstes.groesse
    if groesse < HOCH * grund:
        return True
    naechstes = next((w for w in z[1:] if w.groesse > groesse), None)
    ziffern = re.match(r"\d+", erstes.text)
    return (naechstes is not None and groesse < 0.95 * naechstes.groesse
            and naechstes.oben - erstes.oben > 1.0 and ziffern is not None and ziffern.group() == erstes.text)


def _fussnoten(z_liste: list[list[Wort]]) -> list[tuple[str, str]]:
    """Fußnoten unten auf der Seite: hochgestellte Ziffer am linken Rand, dann Text."""
    ergebnis: list[list] = []
    for z in z_liste:
        erstes = z[0]
        grund = _grundgroesse(z)
        teil = _zerlege(erstes, grund)
        if _ist_marke(z, grund):
            teil = _zerlege(erstes, max(grund, erstes.groesse / HOCH + 0.01))
            rest = " ".join([teil.text] + [w.text for w in z[1:]]).strip()
            ergebnis.append([teil.hoch[0], rest])
        elif ergebnis:
            ergebnis[-1][1] = verbinde_zeile(ergebnis[-1][1], " ".join(w.text for w in z))
    return [(n, t) for n, t in ergebnis]


_MONATE = {"januar": 1, "februar": 2, "märz": 3, "april": 4, "mai": 5, "juni": 6, "juli": 7, "august": 8,
           "september": 9, "oktober": 10, "november": 11, "dezember": 12}


def _datum(text: str) -> str:
    """„19.11.2026“ bleibt; „22. Mai 2015“ → „22.05.2015“; sonst der Text."""
    text = text.strip()
    if m := re.match(r"(\d{1,2})\.\s*([A-Za-zäöü]+)\s+(\d{4})$", text):
        monat = _MONATE.get(m.group(2).lower())
        if monat:
            return f"{int(m.group(1)):02d}.{monat:02d}.{m.group(3)}"
    return text


def _titelblatt(seite: Seite) -> dict:
    """Titel (größte Schrift), Version, „Stand:“, Publikations- bzw. Herausgabedatum."""
    d = {"titel": "", "version": "", "stand": "", "publikationsdatum": ""}
    for z in zeilen(seite.woerter):
        zeile = " ".join(w.text for w in z)
        if m := re.match(r"Version:\s*(\S+)", zeile):
            d["version"] = m.group(1)
        elif m := re.match(r"(?:Ursprüngliches\s+)?(?:Publikations|Herausgabe)datum:\s*(.+)$", zeile):
            d["publikationsdatum"] = _datum(m.group(1))
        elif m := re.match(r"Stand:\s*(.+)$", zeile):
            d["stand"] = _datum(m.group(1))
    groesste = max((w.groesse for w in seite.woerter if any(c.isalpha() for c in w.text)), default=0)
    titel = ""
    for z in zeilen(seite.woerter):
        if max(w.groesse for w in z) >= groesste - 0.5:
            zeile = " ".join(w.text for w in z)
            titel = verbinde_zeile(titel, zeile) if titel else zeile
    d["titel"] = titel
    if not d["stand"]:
        d["stand"] = d["publikationsdatum"]
    return d


def lies_codeliste(pfad: str | Path) -> dict:
    pfad = Path(pfad)
    dokument: dict = {}
    seitenzahl = 0
    kapitel: list[dict] = []
    aktuell = {"nummer": "", "titel": ""}
    tabellen: list[_Tabelle] = []
    fussnoten: dict[str, dict] = {}
    fussnoten_doppelt: list[str] = []

    for seite in lies_seiten(pfad):
        seitenzahl += 1
        if seite.nummer == 1:
            dokument = _titelblatt(seite)
            continue
        raster = raster_der_seite(seite)
        # Seitenkopf (Titel) und Fußzeile („Version: … Seite n von m“, 7 pt) weglassen;
        # kleine Schrift im Rumpf sind Hochzahlen und bleiben
        woerter = [w for w in seite.woerter
                   if not (w.oben < KOPF_BEREICH or (w.groesse <= FUSS_SCHRIFT and w.oben > seite.hoehe - FUSS_BEREICH))]
        in_tabelle = [w for w in woerter if any(in_zelle(w, r) for r in raster)]
        ids = {id(w) for w in in_tabelle}
        frei = [w for w in woerter if id(w) not in ids]
        links = min((w.x0 for w in frei), default=0.0)
        unter_letzter = max((r.unten for r in raster), default=0.0)

        # freier Text: Überschriften, Absätze, Fußnoten (Ereignisse nach Lage sortiert)
        ereignisse: list[tuple[float, str, object]] = [(r.oben, "tabelle", r) for r in raster]
        absatz: list[list[Wort]] = []
        fuss: list[list[Wort]] = []
        for z in _marken_verbinden(zeilen(frei)):
            u = _ueberschrift(z)
            if u:
                ereignisse.append((z[0].oben, "kapitel", u))
                continue
            erstes = z[0]
            ist_fuss = erstes.x0 < links + 20 and _ist_marke(z, _grundgroesse(z))
            if (ist_fuss or fuss) and z[0].oben > unter_letzter:
                fuss.append(z)
            else:
                ereignisse.append((z[0].oben, "absatz", z))
        for nr, text in _fussnoten(fuss):
            if nr in fussnoten and fussnoten[nr]["text"] != text:
                fussnoten_doppelt.append(nr)
            fussnoten.setdefault(nr, {"nr": nr, "text": text, "seite": seite.nummer})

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
                ws = [w for w in in_tabelle if in_zelle(w, r)]
                if any(z.kopf for z in r.zellen):
                    spalten, kanten, kv, kopf_unten = _spaltennamen(r, ws)
                    vorige = tabellen[-1] if tabellen else None
                    if (vorige and vorige.kapitel == aktuell["nummer"] and seite.nummer - 1 in vorige.seiten
                            and _gleicher_kopf(vorige.spalten, spalten)):
                        tab = vorige                 # Folgeseite mit wiederholtem Kopf
                        spalten = tab.spalten
                    else:
                        tab = _Tabelle(kapitel=aktuell["nummer"], titel=aktuell["titel"], spalten=spalten,
                                       seiten=[], kopf_verweise=kv)
                        tabellen.append(tab)
                    tab.kanten = kanten
                elif tabellen:
                    tab = tabellen[-1]               # Folgeseite ohne Kopf
                    spalten, kanten, kopf_unten = tab.spalten, tab.kanten, r.oben
                else:
                    continue
                if seite.nummer not in tab.seiten:
                    tab.seiten.append(seite.nummer)
                neue = _datenzeilen(r, spalten, kanten, kopf_unten, ws, seite.nummer)
                # Erste Zeile der Folgeseite ohne Wert in der ersten Spalte: entweder Rest einer über
                # den Seitenwechsel geteilten Zeile oder neue Zeile unter einer über mehrere Zeilen
                # verbundenen ersten Spalte („Masse [kg]“: ungestört, gestört | gesamt, OBIS S. 32/33)
                if neue and tab.zeilen and tab.zeilen[-1]["seite"] < seite.nummer and not neue[0]["werte"][spalten[0]]:
                    if tab.zeilen[-1].get("_verbunden"):
                        neue[0]["werte"][spalten[0]] = tab.zeilen[-1]["werte"][spalten[0]]
                    else:
                        _haenge_an(tab.zeilen[-1], neue.pop(0))
                tab.zeilen.extend(neue)

    for tb in tabellen:
        for z in tb.zeilen:
            z.pop("_verbunden", None)
    ergebnis: dict = {
        "schema": SCHEMA,
        "dokument": {"datei": pfad.name, **dokument, "seiten": seitenzahl},
        "kapitel": [{"nummer": k["nummer"], "titel": k["titel"], "seite": k["seite"], "text": k.get("text", [])}
                    for k in kapitel],
        "tabellen": [{"kapitel": t.kapitel, "titel": t.titel, "seiten": t.seiten, "spalten": t.spalten,
                      "kopf_fussnoten": t.kopf_verweise, "zeilen": t.zeilen} for t in tabellen],
        "fussnoten": sorted(fussnoten.values(), key=lambda f: int(f["nr"])),
    }
    zusammen = _trenne_verweise(ergebnis)
    ergebnis["codes"] = _codes(ergebnis["tabellen"])
    ergebnis["pruefung"] = _pruefe(ergebnis, fussnoten_doppelt)
    ergebnis["pruefung"]["fussnoten_ohne_trennung"] = zusammen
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
