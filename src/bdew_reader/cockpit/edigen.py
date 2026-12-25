"""Ausgabe für den EdifactGenerator: je Prüfidentifikator eine JSON-Datei, je Format der Segmentaufbau.

Die Dateien haben den Aufbau der Zwischendaten des EdifactGenerators
(``ahbdaten/<FV>/<Prüfi>.json`` und ``ahbdaten/mig/<FV>/<FORMAT>.json``) und führen zusätzlich,
was die anderen Leser zum Anwendungsfall wissen:

- ``quellen``: Dokument, Fassung und Stand je Quelle
- ``erlaubte_codes``: Codes aus den Codelisten je Bedingung (Kommando ``verweise``)
- ``antwortcodes``: EBD und Codelisten der Antwortcodes, auf die AHB oder PID-Übersicht verweisen
- ``prozessschritte``: Zeilen der Anwendungsübersicht der Prüfidentifikatoren

Jede Zeile führt die Stelle des Datenelements im Segment (Element, Komponente; ab 0 hinter dem
Segmentkennzeichen). Das AHB nennt sie nicht; sie ergibt sich über die Nr des Segments aus dem MIG.
"""

from __future__ import annotations

import re

from bdew_reader.ahb.verweise import finde_verweise

from .umschlag import ordne_umschlag_zu

SCHEMA = "bdew-reader/edigen/1"


# --- MIG: Stellen der Datenelemente -------------------------------------------------

def _stelle(mig_stelle: list[int]) -> list[int]:
    return [mig_stelle[0] - 1, mig_stelle[1] - 1 if len(mig_stelle) > 1 else 0]


def _de_name(d: dict) -> str:
    """Name eines Datenelements: der kurze Name aus der Spalte „Anwendung“ des MIG („Prüfidentifikator“
    statt „Referenz, Identifikation“); ganze Sätze dort sind Erläuterungen, dann der Name der Norm."""
    a = re.split(r"\s+(?=(?:Dieses|Diese|Dieser|Hier|Bei)\s)", (d.get("anwendung") or "").strip())[0]
    # vor dem Namen aufgezählte Codes: „Wasserstoffspeicher, Pumpspeicher, Batteriespeicher Speicherart“
    for c in d.get("codes", []):
        if a.startswith(c["name"]) and len(a) > len(c["name"]) and a[len(c["name"])] in ", ":
            a = a[len(c["name"]):].lstrip(", ")
    return a if a and len(a) <= 80 and not re.search(r"[.:=]\s|[.:]$|\b(?:ist|wird|werden|sind)\b", a) else d["name"]


def datenelemente(segment: dict) -> list[dict]:
    """Datenelemente eines MIG-Segments in Reihenfolge, Komponenten aufgelöst."""
    ergebnis = []
    for e in segment["elemente"]:
        for d in (e.get("komponenten") or []) if e["art"] == "gruppe" else [e]:
            ergebnis.append({"de": d["bez"], "stelle": _stelle(d["stelle"]), "name": _de_name(d),
                             "format": d.get("format_bdew") or "", "status": d.get("status_bdew") or "",
                             "codes": {c["code"] for c in d.get("codes", [])}})
    return ergebnis


def ordne_stellen_zu(zeilen: list[dict], elemente: list[dict]) -> list[dict | None]:
    """Je AHB-Zeile eines Segments das Datenelement des MIG.

    Beide Dokumente führen die Datenelemente in derselben Reihenfolge. Kommt ein Datenelement
    mehrfach vor (STS DE9013, CAV DE7110 …), entscheidet der Code; ein Code, der nicht zum
    laufenden Vorkommen gehört oder dort schon stand, beginnt das nächste."""
    ergebnis: list[dict | None] = []
    i = -1                                   # laufendes Datenelement
    gesehen: set[str] = set()
    for z in zeilen:
        de, code = z["de"], z.get("code")
        laufend = elemente[i] if i >= 0 else None
        fortsetzung = (laufend is not None and laufend["de"] == de and z["art"] == "code"
                       and code not in gesehen and (not laufend["codes"] or code in laufend["codes"]))
        if not fortsetzung:
            spaeter = [k for k in range(i + 1, len(elemente)) if elemente[k]["de"] == de]
            passend = [k for k in spaeter if code and code in elemente[k]["codes"]]
            if passend or (spaeter and z["art"] != "code"):
                i = (passend or spaeter)[0]
                gesehen = set()
            elif laufend is None or laufend["de"] != de:
                ergebnis.append(None)
                continue
        if code:
            gesehen.add(code)
        ergebnis.append(elemente[i])
    return ergebnis


def _mit_umschlag(mig: dict, service: dict | None) -> list[tuple[dict, bool]]:
    """Segmente der Nachricht samt UNA, UNB, UNZ: (Segment, aus den Allgemeinen Festlegungen).

    Führt das MIG ein Service-Segment selbst (MSCONS), gilt das MIG."""
    eigene = [(s, False) for s in mig["segmente"]]
    if not service:
        return eigene
    umschlag = ordne_umschlag_zu({"dokument": mig["dokument"], "segmente": mig["segmente"]}, service)["umschlag"]
    vor, nach = ([({**e["segment"], "nr": e["segment"]["nr"].zfill(5)}, True) for e in umschlag[lage]
                  if e["herkunft"] != "mig"] for lage in ("vor", "nach"))
    return vor + eigene + nach


def mig_datei(mig: dict, service: dict | None = None) -> dict:
    """Segmentaufbau eines Formats (``ahbdaten/mig/<FV>/<FORMAT>.json``); ``service``: Ausgabe des
    Kommandos ``service`` (UNA, UNB, UNZ aus den Allgemeinen Festlegungen)."""
    def element(d: dict, af: bool) -> dict:
        e = {"art": "D", "id": d["bez"], "name": d["name"] if af else _de_name(d), "statusStd": d.get("status_std") or "",
             "status": d.get("status_bdew") or "", "formatStd": d.get("format_std") or "",
             "format": d.get("format_bdew") or d.get("format_std") or ""}
        if d.get("codes"):
            e["codes"] = [[c["code"], c["name"]] for c in d["codes"]]
        return e

    segmente = []
    for s, af in _mit_umschlag(mig, service):
        beispiele = (s.get("beispiel") or {}).get("segmente") or [""]
        segmente.append({
            "tag": s["bez"], "nummer": s["nr"], "zaehler": s["zaehler"], "ebene": str(s["ebene"]), "name": s["name"],
            "statusStd": s["status_std"], "status": s["status_bdew"],
            "maxWdhStd": str(s["maxwdh_std"]), "maxWdh": str(s["maxwdh_bdew"]),
            "beispiel": beispiele[0], "gruppen": list(s.get("pfad") or []),
            "elemente": [element(e, af) if e["art"] != "gruppe" else
                         {"art": "C", "id": e["bez"], "name": e["name"], "statusStd": e.get("status_std") or "",
                          "status": e.get("status_bdew") or "",
                          "komponenten": [element(k, af) for k in e.get("komponenten", [])]}
                         for e in s["elemente"]]})
    gruppen: dict[str, dict] = {}

    def sammle(knoten: list[dict]) -> None:
        for k in knoten:
            if k["art"] == "gruppe":
                gruppen.setdefault(k["bez"], {"name": k["inhalt"], "status": k["status_bdew"],
                                              "maxWdh": str(k["maxwdh_bdew"])})
                sammle(k.get("kinder", []))

    sammle(mig["struktur"])
    return {"version": mig["dokument"]["version"], "segmente": segmente, "gruppen": gruppen,
            "quelle": quellenangabe(mig["dokument"], "MIG")}


# --- Quellen ------------------------------------------------------------------------

def ebd_datei(ebd: dict) -> dict:
    """EBD und Codelisten für den Versionsvergleich: Prüfschritte, Ergebnisse, Einträge – ohne Seitenbilder."""
    listen: dict[str, dict] = {}
    for e in ebd["codelisten"]:                   # dieselbe Codeliste kann in mehreren Kapiteln stehen
        ziel = listen.setdefault(e["code"], {"name": e["name"], "abschnitte": [], "eintraege": []})
        if e["abschnitt"] and e["abschnitt"] not in ziel["abschnitte"]:
            ziel["abschnitte"].append(e["abschnitt"])
        for x in e.get("eintraege", []):
            zeile = {k: v for k, v in x.items() if k != "seite"}
            if zeile not in ziel["eintraege"]:
                ziel["eintraege"].append(zeile)
        for t in e.get("text") or []:             # „Hinweis: …“, „Es ist die Codeliste G_0079 zu nutzen.“
            if t not in ziel.setdefault("text", []):
                ziel["text"].append(t)
    return {
        "schema": "bdew-reader/edigen-ebd/1",
        "dokument": ebd["dokument"],
        "ebd": {e["code"]: {"name": e["name"], "abschnitt": e["abschnitt"], "rolle": e.get("pruefende_rolle") or "",
                            "seite": e["seiten"][0] if e["seiten"] else None, "text": e.get("text") or [],
                            "schritte": [{"nr": s["nr"], "frage": s["frage"], "ergebnisse": s["ergebnisse"]}
                                         for s in e.get("schritte") or []]} for e in ebd["ebd"]},
        "codelisten": listen,
    }


def quellenangabe(dokument: dict, art: str) -> str:
    """„UTILMD AHB Strom 2.2 Fehlerkorrektur Stand 19.11.2026“"""
    datei = dokument["datei"]
    zusatz = ("Fehlerkorrektur" if "Fehlerkorrektur" in datei
              else "außerordentliche Veröffentlichung" if re.search(r"außerordentliche|ausserordentliche", datei) else "")
    sparte = next((s for s in ("Strom", "Gas") if f"_{s}_" in datei), "")
    return " ".join(t for t in (dokument["format"], art, sparte, dokument["version"], zusatz,
                                "Stand", dokument["stand"]) if t)


def formatname(dokument: dict) -> str:
    """Dateiname im Ordner ``mig``: UTILMD getrennt nach Strom und Gas."""
    sparte = next((s for s in ("Strom", "Gas") if f"_{s}_" in dokument["datei"]), "")
    return dokument["format"] + (f"_{sparte.upper()}" if sparte else "")


def ahb_dokument(ahb: dict) -> dict:
    """AHB ohne Prüfidentifikatoren (APERAK, CONTRL): Anwendungsfälle mit ihren Zeilen, wie sie im Dokument
    stehen, alle Bedingungen und die Aussagen des Fließtexts zu Fehlercodes."""
    def zeile(z: dict) -> dict:
        return {**{k: v for k, v in z.items() if k != "status"}, "status": z.get("status", {}).get("text", "")}

    return {"schema": "bdew-reader/edigen-ahb/1",
            "meta": {"format": ahb["dokument"]["format"], "version": ahb["dokument"]["version"],
                     "quelle": quellenangabe(ahb["dokument"], "AHB"), "layout": "pdf"},
            "anwendungsfaelle": [{"name": f["name"], "zeilen": [zeile(z) for z in f["zeilen"]]}
                                 for f in ahb["anwendungsfaelle"]],
            "bedingungen": {str(b["nr"]): b["text"] for b in ahb["bedingungen"]},
            "fehlercode_hinweise": ahb.get("fehlercode_hinweise", [])}


# --- Anwendungsfall -----------------------------------------------------------------

def _nummern(x, schluessel: str) -> set[int]:
    if isinstance(x, dict):
        eigen = {x[schluessel]} if isinstance(x.get(schluessel), int) else set()
        return eigen.union(*(_nummern(v, schluessel) for v in x.values()))
    if isinstance(x, list):
        return set().union(*(_nummern(v, schluessel) for v in x))
    return set()


class Export:
    """Setzt die Dateien aus den Ausgaben der Leser zusammen; alles außer AHB und MIG ist optional."""

    def __init__(self, ub: dict | None = None, verweise: dict | None = None, ebd: dict | None = None,
                 pid: dict | None = None) -> None:
        self.ub = {int(e["nr"][2:]): e["darstellung"] for e in ub["ub_bedingungen"]} if ub else {}
        self.verweise = {a["datei"]: a for a in verweise["ahb"]} if verweise else {}
        self.codelisten = {d["datei"]: d for d in verweise["codelisten"]} if verweise else {}
        self.bezeichnungen: dict[str, dict] = (verweise or {}).get("bezeichnungen", {})
        self.ebd = ebd
        self.schluessel: dict[str, dict] = {}
        for art in ("codelisten", "ebd"):
            for e in (ebd or {}).get(art, []):
                self.schluessel.setdefault(e["code"], e)
        # gemeinsame Überschrift: „E_2007_Anzeige Gerätewechselabsicht prüfen und E_2008_Prüfen, ob …“
        for e in [e for art in ("codelisten", "ebd") for e in (ebd or {}).get(art, [])]:
            for v in finde_verweise(e["name"]):
                if "kennung" in v:
                    self.schluessel.setdefault(v["kennung"], e)
        self.pid = pid
        self.schritte: dict[str, list[dict]] = {}
        for s in (pid or {}).get("prozessschritte", []):
            self.schritte.setdefault(s["pruefi"], []).append(s)
        self.ub_dokument = ub["dokument"] if ub else None

    # Zeilen im Format des EdifactGenerators
    def _zeilen(self, fall: dict, mig: dict, texte: dict[int, str], befunde: list[dict]) -> list[dict]:
        segmente = {s["nr"]: s for s in mig["segmente"]}
        ergebnis: list[dict] = []
        abschnitt = ""
        offen = None                              # Nr der zuletzt gelesenen Segmentzeile

        def bedingungstext(status: dict) -> str:
            zeilen = [f"[{n}] {texte[n]}" for n in sorted(_nummern(status, "bedingung")) if n in texte]
            zeilen += [f"[UB{n}] {self.ub[n]}" for n in sorted(_nummern(status, "ub")) if n in self.ub]
            return "\n".join(zeilen)

        def neu(z: dict, **mehr) -> None:
            status = z.get("status", {})
            ergebnis.append({
                "ahb_expression": status.get("text", ""), "data_element": None, "name": "", "value_pool_entry": None,
                "section_name": abschnitt, "segment_code": z.get("segment"), "segment_group_key": z.get("gruppe"),
                "segment_id": z.get("nr"), "conditions": bedingungstext(status), "seite": z["seite"], **mehr,
                "_z": z})

        zeilen = fall["zeilen"]
        i = 0
        while i < len(zeilen):
            z = zeilen[i]
            i += 1
            if z["art"] == "abschnitt":
                abschnitt = z["abschnitt"]
            elif z["art"] == "segmentgruppe":
                neu(z)
            elif z["art"] == "segment":
                offen = z["nr"]
                s = segmente.get(z["nr"])
                if s is None:
                    befunde.append({"art": "segment_nicht_im_mig", "nr": z["nr"], "segment": z["segment"]})
                neu(z, **({"status_mig": s["status_bdew"], "max_wdh": s["maxwdh_bdew"]} if s else {}))
            else:
                if z["nr"] != offen:              # Datenelemente ohne ihre Segmentzeile: Status ging beim Lesen verloren
                    befunde.append({"art": "segmentzeile_fehlt", "nr": z["nr"], "segment": z["segment"]})
                    offen = z["nr"]
                block = [z]
                while i < len(zeilen) and zeilen[i]["art"] in ("datenelement", "code") and zeilen[i]["nr"] == z["nr"]:
                    block.append(zeilen[i])
                    i += 1
                self._datenelemente(block, segmente.get(z["nr"]), neu, befunde)
        for n, e in enumerate(ergebnis, 1):
            e["index"] = n
        return ergebnis

    @staticmethod
    def _datenelemente(block: list[dict], segment: dict | None, neu, befunde: list[dict]) -> None:
        zuordnung = ordne_stellen_zu(block, datenelemente(segment)) if segment else [None] * len(block)
        vorher: dict | None = None
        for z, d in zip(block, zuordnung):
            if segment and d is None:
                befunde.append({"art": "datenelement_nicht_im_mig", "nr": z["nr"], "segment": z["segment"],
                                "de": z["de"], "code": z.get("code") or ""})
            mehr = {"data_element": z["de"]}
            if d:
                mehr |= {"stelle": d["stelle"]}
            if z.get("code"):
                beginnt = (d is not vorher) if d else z["art"] != "code"
                if beginnt:                       # Kopfzeile mit dem Namen des Datenelements
                    neu(z, **mehr, name=d["name"] if d else "", **({"format": d["format"]} if d else {}))
                neu(z, **mehr, value_pool_entry=z["code"], name=z.get("beschreibung", ""))
            else:
                neu(z, **mehr, name=z.get("beschreibung", ""), **({"format": d["format"]} if d else {}))
            vorher = d

    def _erlaubte_codes(self, datei: str, pruefi: str, zeilen: list[dict], pakete: dict[str, dict]) -> list[dict]:
        ergebnis = []
        for b in self.verweise.get(datei, {}).get("bedingungen", []):
            if pruefi not in b["pruefidentifikatoren"]:
                continue
            stellen = []
            for e in zeilen:
                status = e["_z"].get("status", {})
                ueber_paket = any(b["nr"] in pakete.get(f"{p}P", {}).get("bedingungen", [])
                                  for p in _nummern(status, "paket"))
                if b["nr"] in _nummern(status, "bedingung") or ueber_paket:
                    stellen.append(e["index"])
            for x in b["bezuege"]:
                je = x.get("codes_je_pruefi")
                codes = x["codes"] if je is None else je.get(pruefi, []) + x["codes_ohne_pruefi"]
                ergebnis.append({
                    "bedingung": b["nr"], "bedeutung": b["bedeutung"], "zeilen": stellen,
                    "codeliste": x["codeliste"], "kapitel": [k["nummer"] for k in x["kapitel"]],
                    "filter": x["filter"], "codes": codes, "offen": x["offen"],
                    "einschraenkungen": [{k: v for k, v in g.items() if k != "pruefidentifikator"}
                                         for g in x.get("einschraenkungen", []) if g["pruefidentifikator"] == pruefi]})
        return ergebnis

    def _codebezeichnungen(self, erlaubt: list[dict]) -> dict[str, dict]:
        """{Code: {"text", "kapitel", "titel", "codeliste"}} zu allen Codes unter ``erlaubte_codes``."""
        ergebnis = {}
        for e in erlaubt:
            texte = self.bezeichnungen.get(e["codeliste"], {})
            for c in e["codes"] or []:
                if c in texte and c not in ergebnis:
                    ergebnis[c] = {**texte[c], "codeliste": e["codeliste"]}
        return ergebnis

    def _antwortcodes(self, pruefi: str, zeilen: list[dict]) -> list[dict]:
        """EBD und Codelisten (E_, G_, S_, GS_) mit ihren Codes; ``herkunft``: ahb und/oder pid."""
        gefunden: dict[str, list[str]] = {}

        def merke(text: str, herkunft: str) -> None:
            for v in finde_verweise(text):
                if "kennung" in v and herkunft not in gefunden.setdefault(v["kennung"], []):
                    gefunden[v["kennung"]].append(herkunft)

        for e in zeilen:
            merke(" ".join((e["value_pool_entry"] or "", e["name"], e["conditions"])), "ahb")
        for s in self.schritte.get(pruefi, []):
            for k in [*s["ebd"], *s["codelisten"]]:
                merke(k if isinstance(k, str) else " ".join(map(str, k.values())), "pid")
        ergebnis = []
        for kennung, herkunft in sorted(gefunden.items()):
            e = self.schluessel.get(kennung)
            eintrag = {"schluessel": kennung, "herkunft": herkunft, "name": e["name"] if e else None, "codes": []}
            for z in (e or {}).get("eintraege", []):
                bedingung = " ".join(v for k, v in z.items() if k.startswith("Bedingung") and v)
                eintrag["codes"].append({"code": z["Code"], "text": z.get("Name", ""), "nutzung": z.get("Nutzung", "")}
                                        | ({"bedingung": bedingung} if bedingung else {}))
            for schritt in (e or {}).get("schritte", []):
                for r in schritt["ergebnisse"]:
                    neu = {"code": r["code"], "text": r["hinweis"]}
                    if r["code"] and neu not in eintrag["codes"]:
                        eintrag["codes"].append(neu)
            ergebnis.append(eintrag)
        return ergebnis

    def pruefi_datei(self, ahb: dict, mig: dict, fall: dict) -> dict:
        texte = {b["nr"]: b["text"] for b in ahb["bedingungen"]}
        pakete = {p["nr"]: p for p in ahb["pakete"]}
        befunde: list[dict] = []
        zeilen = self._zeilen(fall, mig, texte, befunde)
        pruefi, datei = fall["pruefi"], ahb["dokument"]["datei"]
        erlaubt = self._erlaubte_codes(datei, pruefi, zeilen, pakete)
        antworten = self._antwortcodes(pruefi, zeilen)
        quellen = {"ahb": ahb["dokument"], "mig": mig["dokument"]}
        if self.ub_dokument:
            quellen["allgemeine_festlegungen"] = self.ub_dokument
        if self.ebd and antworten:
            quellen["ebd"] = self.ebd["dokument"]
        if self.pid:
            quellen["pid"] = self.pid["dokument"]
        if listen := [self.codelisten[c] for c in dict.fromkeys(e["codeliste"] for e in erlaubt) if c in self.codelisten]:
            quellen["codelisten"] = listen
        for e in antworten:
            if self.ebd and e["name"] is None:
                befunde.append({"art": "schluessel_nicht_im_ebd_dokument", "schluessel": e["schluessel"]})
        for z in zeilen:
            del z["_z"]
        return {
            "schema": SCHEMA,
            "meta": {"pruefidentifikator": pruefi, "description": fall["name"], "direction": fall.get("kommunikation", ""),
                     "quelle": quellenangabe(ahb["dokument"], "AHB"), "vorrang": True, "layout": "pdf"},
            "bedingungen": {str(n): t for n, t in sorted(texte.items())},
            "pakete": {p["nr"]: p["voraussetzung"] or "--" for p in ahb["pakete"]},
            "paket_texte": {p["nr"]: p["text"] for p in ahb["pakete"]},
            "lines": zeilen,
            "quellen": quellen,
            "erlaubte_codes": erlaubt,
            "codebezeichnungen": self._codebezeichnungen(erlaubt),
            "antwortcodes": antworten,
            "prozessschritte": self.schritte.get(pruefi, []),
            "befunde": befunde,
        }
