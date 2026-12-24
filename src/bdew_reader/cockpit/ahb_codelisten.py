"""Verknüpfung AHB ↔ Codelisten: Verweise in den Bedingungen auflösen.

Bedingungen wie „Es sind nur die Produkt-Codes erlaubt, die in der Codeliste der
Konfigurationen im Kapitel 7 "…" die in der Spalte "Ebene" mit dem Wert "Messlokation"
vorhanden sind.“ werden zerlegt in Codeliste, Kapitel, Spalte und Wert, gegen die
gelesenen Codelisten geprüft und in die betroffenen Codes aufgelöst.

Verlangt die Bedingung den „entsprechenden Prüfidentifikator“, nennt ``codes_je_pruefi`` die Codes je
Anwendungsfall (siehe ``codeliste_pruefi``).

Was die Bedingung darüber hinaus verlangt und hier nicht entschieden werden kann
(Bezug auf ein anderes Segment, Erläuterungstext …), steht unter
``offen``; die Codes sind dann nur die Obermenge.

Eingaben sind die JSON-Ausgaben der Leser (``ahb`` und ``codeliste``).
"""

from __future__ import annotations

import re

from bdew_reader.ahb.verweise import finde_verweise

from .codebezeichnungen import bezeichnungen
from .codeliste_pruefi import PruefiSpalten, codes_der_zeile

SCHEMA = "bdew-reader/verknuepfung-ahb-codelisten/1"

_ANFUEHRUNG = str.maketrans({"„": '"', "“": '"', "”": '"', "‟": '"', "«": '"', "»": '"'})
_LISTE = re.compile(r"Codeliste\s+(?:der|des)\s+|Codeliste\s+OBIS\b")
_KAPITEL = re.compile(
    r"(?:Kapitels?|Kap\.?)\s*(?:(?P<nr>\d+(?:\.\d+)*)\.?)?(?:\s*\"(?P<titel>[^\"]+)\")?")
# zwischen Kapitel und Codeliste: „Kapitel 2.1 "…" der Codeliste“, „Kap. 5.1 des Dokumentes "Codeliste“
_ZUR_FOLGENDEN = re.compile(r"^\s*(?:in\s+)?(?:der|des\s+Dokumente?s)\s*\"?(?:EDI@Energy\s*)?$")
_SPALTE = re.compile(r"Spalte\s+\"(?P<a>[^\"]+)\"|\"Spalte\s+(?P<b>[^\"]+)\"|Spalte\s+(?P<c>[A-Za-z][\w/\-]*)")
_MERKMAL = re.compile(r"mit\s+dem\s+(?P<spalte>Auslöser|Übertragungsweg)\s+\"(?P<wert>[^\"]+)\"")
_CODE_IN_SPALTE = re.compile(r"^(?P<spalte>.+?)\s+(?P<code>\d{13})\b")
_WERT_DANACH = re.compile(r"^\s*,?\s*mit\s+dem\s+Wert\s+\"([^\"]+)\"")
_X_DANACH = re.compile(r"^\s*(?:jeweils\s+)?(?:mit\s+)?(?:ein(?:em)?\s+)?\"?(X)\"?(?=\s|$|\.)")
_WERT_DAVOR = re.compile(r"\"(\w+)\"\s+in\s+der\s*$")
_BEFUELLT = re.compile(r"^\s*mit\s+einem\s+Code\s+befüllt")
_ERLAUBT = re.compile(r"^(?:Hinweis:\s*)?(?:Es\s+(?:sind|ist)\s+(?:weiterhin\s+)?(?:nur|ausschließlich)\b"
                      r"|Zulässig\s+sind\s+ausschließlich|Erlaubte\s+Codes|Messprodukt-Code\s+aus)")
_OFFEN = (
    ("pruefidentifikator", re.compile(r"Prüfidentifikator")),
    ("bezug_auf_anderes_segment", re.compile(r"derselben\s+Zeile\s+wie|(?:zu\s+dem|zur)\s+(?:in|im)\s+(?:derselben|DE)")),
    ("weitere_bedingung", re.compile(r"\bweiterhin\b|ggf\.\s+enthaltene\s+Bedingung|Kombination\s+gemäß"
                                     r"|mit\s+selbständiger\s+Änderungsmöglichkeit")),
    ("bildungsvorschrift", re.compile(r"Bildungsvorschrift")),
    ("mindestumfang", re.compile(r"Mindestumfang")),
    ("marktrolle", re.compile(r"jeweilige\s+Marktrolle")),
)
_PLATZHALTER = re.compile(r"[A-Za-z]{2,}-|-[A-Za-z]{2,}")   # „Messprodukt-Code-01“, „1-08-1-AGS-KG“
_FUELLWOERTER = {"der", "des", "die", "und", "für", "den", "deutschen", "energiemarkt", "codeliste", "codelisten",
                 "edi", "energy", "bdew", "zu", "von"}


def _norm(text: str) -> str:
    return re.sub(r"[^0-9a-zäöüß]", "", text.lower())


def _glatt(text: str) -> str:
    """Anführungszeichen vereinheitlichen; doppelt gesetzte Umlautpunkte („Ü̈ bertragungsweg“) entfernen."""
    return re.sub(r"(?<=[ÄÖÜäöü])\u0308\s*", "", text.translate(_ANFUEHRUNG))


def _woerter(name: str) -> frozenset[str]:
    teile = re.split(r"[^0-9a-zäöüß]+", name.lower())
    return frozenset(t.rstrip("n") for t in teile if t and t not in _FUELLWOERTER)


def _unter(nummer: str, kapitel: str) -> bool:
    return nummer == kapitel or nummer.startswith(kapitel + ".")


# --- Codelisten --------------------------------------------------------------------

class Codelisten:
    """Die gelesenen Codelisten mit Suche nach Name, Kapitel und Spalte."""

    def __init__(self, listen: list[dict]) -> None:
        self.listen = listen

    def finde(self, name: str) -> tuple[dict | None, str]:
        """Codeliste zum Namen im AHB und ggf. das Kapitel, das so heißt
        („Codeliste der Standard-Messprodukte Gas“ = Kapitel 3 der Konfigurationen)."""
        gesucht = _woerter(name)
        if not gesucht:
            return None, ""
        for d in self.listen:
            titel = d["dokument"].get("titel", "")
            if _woerter(titel) == gesucht or _norm(titel) == _norm(name):   # auch „Verwendungszweck e“
                return d, ""
        for d in self.listen:
            for k in d["kapitel"]:
                if k["titel"].startswith("Codeliste") and _woerter(k["titel"]) == gesucht:
                    return d, k["nummer"]
        treffer = [d for d in self.listen if (t := _woerter(d["dokument"].get("titel", "")))
                   and (t <= gesucht or gesucht <= t)]
        return (treffer[0], "") if len(treffer) == 1 else (None, "")


def _tabellen(liste: dict, kapitel: list[str]) -> list[dict]:
    """Tabellen der Kapitel samt Unterkapiteln; ohne Kapitel alle außer der Änderungshistorie."""
    if kapitel:
        return [t for t in liste["tabellen"] if any(_unter(t["kapitel"], k) for k in kapitel)]
    historie = {k["nummer"] for k in liste["kapitel"] if k["titel"].startswith("Änderungshistorie")}
    return [t for t in liste["tabellen"] if t["kapitel"] not in historie]


def _spalten(tabelle: dict, name: str) -> list[str]:
    """Spalten zum Namen im AHB: ganzer Name, Teil einer mehrzeiligen Überschrift, enthalten."""
    n = _norm(name)
    if not n:
        return []
    alle = tabelle["spalten"]
    return ([s for s in alle if _norm(s) == n]
            or [s for s in alle if n in [_norm(x) for x in s.split(" / ")]]
            or ([s for s in alle if n in _norm(s)] if len(n) > 3 else []))


def _codespalten(tabellen: list[dict]) -> list[str | None]:
    """Je Tabelle die Spalte mit dem Code. Artikelnummern: „BDEW-Artikelnummer“ bzw. „ID“; Tabellen
    ohne diese Spalten (Kundengruppen, Preisdifferenzierung) enthalten dort nur Bausteine einer ID."""
    artikel = [next((s for s in ("BDEW-Artikelnummer", "ID") if s in t["spalten"]), None) for t in tabellen]
    if any(artikel):
        return artikel
    return [next((s for s in t["spalten"] if "code" in s.lower()), None) for t in tabellen]


def _passt(zelle: str, f: dict) -> bool:
    if f["art"] == "befuellt":
        return bool(re.search(r"\d{4}", zelle))
    if re.fullmatch(r"\d{13}", f["wert"]):
        return f["wert"] in re.sub(r"\s", "", zelle)
    return _norm(zelle) == _norm(f["wert"])


# --- Zerlegung des Bedingungstextes ------------------------------------------------

def zerlege_bedingung(text: str) -> list[dict]:
    """Bezüge eines Bedingungstextes: [{"name", "kapitel": [{"nummer", "titel"}], "spalten", "filter"}]."""
    t = _glatt(text)
    kapitel = [m for m in _KAPITEL.finditer(t) if m.group("nr") or m.group("titel")]
    in_titel = [(m.start("titel"), m.end("titel")) for m in kapitel if m.group("titel")]
    listen = []
    for m in _LISTE.finditer(t):
        if any(a <= m.start() < b for a, b in in_titel):
            continue                                  # „Kapitel 2 "Codeliste der Artikelnummer"“
        if m.group(0).endswith("OBIS"):
            name = "Codeliste OBIS"
        else:
            v = [x for x in finde_verweise(t[m.start():]) if x["art"] == "codeliste"]
            name = v[0]["name"] if v else ""
        if name:
            listen.append((m.start(), name))
    if not listen:
        return []

    bezuege: list[dict] = []
    je_name: dict[str, dict] = {}
    for _, name in listen:
        if name not in je_name:
            je_name[name] = {"name": name, "kapitel": [], "spalten": [], "filter": [], "ohne_filter": []}
            bezuege.append(je_name[name])

    def bezug(anfang: int, ende: int) -> dict:
        danach = [(p, n) for p, n in listen if p >= ende]
        davor = [(p, n) for p, n in listen if p < anfang]
        if danach and (not davor or _ZUR_FOLGENDEN.match(t[ende:danach[0][0]])):
            return je_name[danach[0][1]]
        return je_name[davor[-1][1]]

    for m in kapitel:
        k = {"nummer": m.group("nr") or "", "titel": (m.group("titel") or "").strip()}
        ziel = bezug(m.start(), m.end())["kapitel"]
        if k not in ziel:
            ziel.append(k)

    spalten = list(_SPALTE.finditer(t))
    offen: list[tuple[dict, str]] = []                # „sowohl Spalte A als auch Spalte B jeweils ein X“
    for i, m in enumerate(spalten):
        name = (m.group("a") or m.group("b") or m.group("c")).strip()
        rest = t[m.end():spalten[i + 1].start() if i + 1 < len(spalten) else len(t)]
        b = bezug(m.start(), m.end())
        f: dict | None = None
        if c := _CODE_IN_SPALTE.match(name):
            name, f = c.group("spalte"), {"art": "wert", "wert": c.group("code")}
        elif w := _WERT_DANACH.match(rest):
            f = {"art": "wert", "wert": w.group(1).strip()}
        elif _BEFUELLT.match(rest):
            f = {"art": "befuellt"}
        elif w := _WERT_DAVOR.search(t[:m.start()]):
            f = {"art": "wert", "wert": w.group(1)}
        elif (w := _X_DANACH.match(rest)) and not re.search(r"in\s+der\s*$", rest):
            f = {"art": "wert", "wert": w.group(1)}
        b["spalten"].append(name)
        if f is None and re.match(r"^\s*als\s+auch\s+in\s+der\s*$", rest):
            offen.append((b, name))
            continue
        if f is not None:
            for b2, n2 in offen:
                b2["filter"].append({"spalte": n2, **f})
            b["filter"].append({"spalte": name, **f})
        elif not re.search(r"in\s+der\s*$", rest):    # sonst Gruppe: Spalte "… bestellbar" … in der Spalte "NB"
            b["ohne_filter"].append(name)
        offen = []
    for m in _MERKMAL.finditer(t):
        b = bezug(m.start(), m.end())
        b["spalten"].append(m.group("spalte"))
        b["filter"].append({"spalte": m.group("spalte"), "art": "wert", "wert": m.group("wert").strip()})
    return bezuege


# --- Auflösung ---------------------------------------------------------------------

def _je_pruefi(liste: dict, tabellen: list[dict], codespalten: list[str | None], text: str,
               verwendet: list[str]) -> dict | None:
    """Codes je Prüfidentifikator, beschränkt auf die Anwendungsfälle, die die Bedingung verwenden;
    None, wenn die Tabellen keine Prüfidentifikatoren nennen."""
    texte = {k["nummer"]: k["text"] for k in liste["kapitel"]}
    noten = {f["nr"]: f["text"] for f in liste.get("fussnoten", [])}
    je: dict[str, list[str]] = {p: [] for p in verwendet}
    einschraenkungen: list[dict] = []
    ohne: list[str] = []
    frei: set[tuple[str, str]] = set()        # (Prüfi, Code) in einer Zeile ohne Einschränkung
    gefunden = False
    # INVOIC [40]: „… mit dem entsprechenden Prüfidentifikator versehen sind oder Artikel-ID aus der Codeliste …“
    auch_artikel_id = re.search(r"oder\s+Artikel-ID\s+aus\s+der\s+Codeliste", text)
    for t, cs in zip(tabellen, codespalten):
        ps = PruefiSpalten(t, texte.get(t["kapitel"], []), noten)
        for z in t["zeilen"]:
            codes = codes_der_zeile(z, cs)
            if not ps.vorhanden:
                if auch_artikel_id and cs == "ID":
                    ohne.extend(c for c in codes if c not in ohne)
                continue
            gefunden = True
            pruefis, grenzen = ps.zeile(z)
            for p in pruefis:
                if p in je:
                    je[p].extend(c for c in codes if c not in je[p])
            begrenzt = {p for g in grenzen for p in g["pruefidentifikatoren"]}
            frei |= {(p, c) for p in pruefis if p not in begrenzt for c in codes}
            for g in grenzen:
                einschraenkungen.extend({"pruefidentifikator": p, "codes": codes, "art": g["art"], "text": g["text"]}
                                        for p in g["pruefidentifikatoren"] if p in je)
    if not gefunden:
        return None
    for g in einschraenkungen:
        g["codes"] = [c for c in g["codes"] if (g["pruefidentifikator"], c) not in frei]
    einschraenkungen = [g for g in einschraenkungen if g["codes"]]
    return {"codes_je_pruefi": je, "codes_ohne_pruefi": ohne, "einschraenkungen": einschraenkungen}


def _loese_auf(b: dict, text: str, listen: Codelisten, melde, verwendet: list[str]) -> dict:
    liste, kapitel_name = listen.finde(b["name"])
    e: dict = {"name": b["name"], "codeliste": None, "kapitel": [], "spalten": [], "filter": b["filter"],
               "codes": None, "offen": []}
    if liste is None:
        melde("codeliste_unbekannt", f"„{b['name']}“ nicht unter den übergebenen Codelisten")
        return e
    titel = {k["nummer"]: k["titel"] for k in liste["kapitel"]}
    e["codeliste"] = liste["dokument"]["datei"]
    nummern: list[str] = []
    fehlt = False
    for k in b["kapitel"] or ([{"nummer": kapitel_name, "titel": ""}] if kapitel_name else []):
        nr = k["nummer"]
        if not nr:
            n = _norm(k["titel"])
            nr = next((x for x, y in titel.items() if _norm(y) == n), "") or next(
                (x for x, y in titel.items() if _norm(y) and (n in _norm(y) or _norm(y) in n)), "")
        if nr not in titel:
            fehlt = True
            melde("kapitel_fehlt", f"Kapitel {k['nummer'] or '„' + k['titel'] + '“'} fehlt in {e['codeliste']}")
            continue
        eintrag = {"nummer": nr, "titel": titel[nr]}
        if k["titel"]:
            a, c = _norm(k["titel"]), _norm(titel[nr])
            if a not in c and c not in a and not _woerter(titel[nr]) <= _woerter(k["titel"]):
                eintrag["titel_im_ahb"] = k["titel"]
                melde("kapitel_titel_abweichend", f"Kapitel {nr}: AHB „{k['titel']}“, Codeliste „{titel[nr]}“")
        e["kapitel"].append(eintrag)
        nummern.append(nr)
    if fehlt and not nummern:
        return e

    tabellen = _tabellen(liste, nummern)
    kapitelnamen: list[str] = []
    if not tabellen:
        texte = [x for k in liste["kapitel"] if any(_unter(k["nummer"], n) for n in nummern) for x in k["text"]]
        melde("kapitel_ohne_tabelle", f"Kapitel {', '.join(nummern)} ohne Tabelle: {' '.join(texte)[:160]}")
    else:
        for name in dict.fromkeys(b["spalten"]):
            gefunden = list(dict.fromkeys(s for t in tabellen for s in _spalten(t, name)))
            # „im Kapitel 6.1 "Anmeldung …" in der Spalte "Anmeldung …"“ (UTILMD Strom 2.1 [292]): Als
            # Spalte ist die Überschrift des Kapitels genannt, sie grenzt nicht weiter ein
            if not gefunden and any(_norm(name) and _norm(name) in _norm(k["titel"]) for k in e["kapitel"]):
                melde("spalte_ist_kapitel", f"Spalte „{name}“ ist die Überschrift des Kapitels {', '.join(nummern)}")
                kapitelnamen.append(name)
                continue
            e["spalten"].append({"im_ahb": name, "spalten": gefunden})
            if not gefunden:
                e["offen"].append("spalte")
                melde("spalte_fehlt", f"Spalte „{name}“ fehlt in {e['codeliste']}, Kapitel {', '.join(nummern) or '–'}")

    for grund, muster in _OFFEN:
        if muster.search(text):
            e["offen"].append(grund)
    codespalten = _codespalten(tabellen)
    for name in b["ohne_filter"]:
        if name in kapitelnamen or any(s in codespalten for t in tabellen for s in _spalten(t, name)):
            continue
        e["offen"].append("erlaeuterung" if name == "Erläuterung" else "spalte_nicht_ausgewertet")
    e["offen"] = list(dict.fromkeys(e["offen"]))

    # „Mindestumfang … aus den genannten Messprodukt-Codes dem Kapitel 5.1“: Kombinationen, keine Codeliste;
    # „in derselben Zeile wie der Produkt-Code“: gesucht ist nicht der Code der Zeile
    if "mindestumfang" in e["offen"] or re.search(r"derselben\s+Zeile\s+wie", text):
        return e
    if "pruefidentifikator" in e["offen"] and (je := _je_pruefi(liste, tabellen, codespalten, text, verwendet)):
        e["offen"].remove("pruefidentifikator")
        e.update(je)
        for p, codes in je["codes_je_pruefi"].items():
            if not codes and not je["codes_ohne_pruefi"]:
                melde("pruefi_ohne_code", f"{p} verwendet die Bedingung, {e['codeliste']} nennt dafür keinen Code")
        if "OBIS" not in b["name"]:
            e["codes"] = list(dict.fromkeys(
                c for codes in [*je["codes_je_pruefi"].values(), je["codes_ohne_pruefi"]] for c in codes))
            if any(_PLATZHALTER.search(c) for c in e["codes"]):
                e["offen"].append("bildungsvorschrift")
            return e
    # Codes: Zeilen der Tabellen, die alle Filter erfüllen. OBIS-Kennzahlen enthalten Platzhalter
    # (b = Kanal, e = Tarif) und werden nicht als Codes aufgelöst.
    if "OBIS" in b["name"]:
        e["offen"].append("obis_platzhalter")
        return e
    if "spalte" in e["offen"]:
        return e
    codes: list[str] = []
    getroffen = [False] * len(b["filter"])
    for t, cs in zip(tabellen, codespalten):
        zuordnung = [_spalten(t, f["spalte"]) for f in b["filter"]]
        if not all(zuordnung):
            continue
        for z in t["zeilen"]:
            ok = [any(_passt(z["werte"].get(s, ""), f) for s in sp) for f, sp in zip(b["filter"], zuordnung)]
            getroffen = [a or c for a, c in zip(getroffen, ok)]
            if all(ok) and cs:
                codes.extend(c for c in codes_der_zeile(z, cs) if c not in codes)
    for f, treffer in zip(b["filter"], getroffen):
        if tabellen and not treffer:
            melde("wert_fehlt", f"Spalte „{f['spalte']}“ enthält nirgends „{f.get('wert', 'einen Code')}“ "
                                f"({e['codeliste']}, Kapitel {', '.join(nummern) or '–'})")
    if any(_PLATZHALTER.search(c) for c in codes):
        e["offen"].append("bildungsvorschrift")
    e["codes"] = codes
    return e


def _verwendung(ahb: dict) -> dict[int, list[str]]:
    """Bedingung → Prüfidentifikatoren, in deren Statusausdrücken sie steht (auch über Pakete)."""
    def nummern(x, schluessel: str) -> set[int]:
        if isinstance(x, dict):
            eigen = {x[schluessel]} if isinstance(x.get(schluessel), int) else set()
            return eigen.union(*(nummern(v, schluessel) for v in x.values()))
        if isinstance(x, list):
            return set().union(*(nummern(v, schluessel) for v in x))
        return set()

    pakete = {p["nr"]: set(p.get("bedingungen", [])) for p in ahb.get("pakete", [])}
    ergebnis: dict[int, set[str]] = {}
    for fall in ahb.get("anwendungsfaelle", []):
        if not fall.get("pruefi"):
            continue                                  # APERAK, CONTRL: ohne Prüfidentifikator
        bedingungen: set[int] = set()
        for z in fall["zeilen"]:
            status = z.get("status", {})
            bedingungen |= nummern(status, "bedingung")
            for p in nummern(status, "paket"):
                bedingungen |= pakete.get(f"{p}P", set())
        for n in bedingungen:
            ergebnis.setdefault(n, set()).add(fall["pruefi"])
    return {n: sorted(p) for n, p in ergebnis.items()}


HINWEISE = {"spalte_ist_kapitel", "kapitel_titel_abweichend", "kapitel_ohne_tabelle", "pruefi_ohne_code"}


def _bezeichnungen(codelisten: list[dict], bezuege: list[dict]) -> dict[str, dict[str, dict]]:
    """{Datei der Codeliste: {Code: {"text", "kapitel", "titel"}}} zu den Codes, die ein Bezug nennt."""
    codes: dict[str, set[str]] = {}
    for b in bezuege:
        je = b.get("codes_je_pruefi") or {}
        for liste in (b["codes"] or [], b.get("codes_ohne_pruefi") or [], *je.values()):
            codes.setdefault(b["codeliste"], set()).update(liste)
    ergebnis = {}
    for d in codelisten:
        if datei_codes := codes.get(d["dokument"]["datei"]):
            alle = bezeichnungen(d, _codespalten)
            ergebnis[d["dokument"]["datei"]] = {c: alle[c] for c in alle if c in datei_codes}
    return ergebnis


def verknuepfe_ahb_codelisten(ahbs: list[dict], codelisten: list[dict]) -> dict:
    listen = Codelisten(codelisten)
    ergebnis_ahb, befunde = [], []
    for a in ahbs:
        datei = a.get("dokument", {}).get("datei", "")
        verwendung = _verwendung(a)
        bedingungen = []
        for bed in a.get("bedingungen", []):
            bezuege = zerlege_bedingung(bed["text"])
            if not bezuege:
                continue

            def melde(art: str, text: str, nr=bed["nr"]) -> None:
                befunde.append({"art": art, "ahb": datei, "bedingung": nr, "text": text})

            bedingungen.append({
                "nr": bed["nr"], "text": bed["text"],
                "bedeutung": "erlaubte_codes" if _ERLAUBT.match(bed["text"]) else "bezug",
                "pruefidentifikatoren": verwendung.get(bed["nr"], []),
                "bezuege": [_loese_auf(b, bed["text"], listen, melde, verwendung.get(bed["nr"], []))
                            for b in bezuege],
            })
        zeilen = []
        for v in a.get("verweise", {}).get("codeliste", []):
            stellen = [f for f in v["fundstellen"] if f["ort"] == "zeile"]
            if not stellen:
                continue
            liste, _ = listen.finde(v["name"])
            if liste is None:
                befunde.append({"art": "codeliste_unbekannt", "ahb": datei, "zeile": stellen[0],
                                "text": f"„{v['name']}“ nicht unter den übergebenen Codelisten"})
            zeilen.append({"name": v["name"], "codeliste": liste["dokument"]["datei"] if liste else None,
                           "fundstellen": stellen})
        if bedingungen or zeilen:
            ergebnis_ahb.append({"datei": datei, "bedingungen": bedingungen, "zeilen": zeilen})

    alle = [b for a in ergebnis_ahb for c in a["bedingungen"] for b in c["bezuege"]]
    fehler = [b for b in befunde if b["art"] not in HINWEISE]
    return {
        "schema": SCHEMA,
        "codelisten": [d["dokument"] for d in codelisten],
        "bezeichnungen": _bezeichnungen(codelisten, alle),
        "ahb": ergebnis_ahb,
        "anzahl": {
            "ahb": len(ahbs), "ahb_mit_verweis": len(ergebnis_ahb),
            "bedingungen": sum(len(a["bedingungen"]) for a in ergebnis_ahb),
            "bezuege": len(alle), "zugeordnet": sum(b["codeliste"] is not None for b in alle),
            "mit_codes": sum(bool(b["codes"]) for b in alle),
            "mit_codes_ohne_offene_punkte": sum(bool(b["codes"]) and not b["offen"] for b in alle),
            "je_pruefi_aufgeloest": sum("codes_je_pruefi" in b for b in alle),
            "zeilen": sum(len(z["fundstellen"]) for a in ergebnis_ahb for z in a["zeilen"]),
        },
        "befunde": fehler,
        "hinweise": [b for b in befunde if b["art"] in HINWEISE],
        "in_ordnung": not fehler,
    }
