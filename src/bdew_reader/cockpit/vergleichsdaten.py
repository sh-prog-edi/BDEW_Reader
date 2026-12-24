"""MIG und Codelisten für den Versionsvergleich im EdifactGenerator.

``mig_dokument`` gibt ein MIG so wieder, wie es im Dokument steht: Segmente mit ihrer Gruppe,
Datenelementgruppen, Datenelemente, Codes, Anwendungshinweise und Bemerkungen, dazu UNA, UNB und UNZ
aus den Allgemeinen Festlegungen. ``mig_datei`` (edigen.py) dagegen ist für die Formulare aufbereitet.
"""

from __future__ import annotations

from .edigen import _mit_umschlag, quellenangabe

HISTORIE = "Änderungshistorie"


def _gruppen_der_segmente(struktur: list[dict]) -> dict[str, dict]:
    """Je Segment, das eine Segmentgruppe eröffnet: Nr → Zeile dieser Gruppe in der Nachrichtenstruktur."""
    ergebnis: dict[str, dict] = {}

    def lies(knoten: list[dict]) -> None:
        for k in knoten:
            if k["art"] != "gruppe":
                continue
            kinder = k.get("kinder") or []
            if kinder and kinder[0]["art"] == "segment":
                ergebnis[kinder[0]["nr"]] = k
            lies(kinder)

    lies(struktur)
    return ergebnis


def mig_dokument(mig: dict, service: dict | None = None) -> dict:
    gruppen = _gruppen_der_segmente(mig["struktur"])

    def element(e: dict) -> dict:
        d = {"id": e["bez"], "stelle": e["stelle"], "name": e["name"], "status_std": e.get("status_std") or "",
             "status": e.get("status_bdew") or ""}
        if e["art"] == "gruppe":
            return {**d, "komponenten": [element(k) for k in e.get("komponenten", [])]}
        return {**d, "format_std": e.get("format_std") or "", "format": e.get("format_bdew") or "",
                "anwendung": e.get("anwendung") or "",
                "codes": [[c["code"], c["name"], c.get("beschreibung") or ""] for c in e.get("codes", [])]}

    segmente = []
    for s, af in _mit_umschlag(mig, service):
        g = None if af else gruppen.get(s["nr"])
        beispiel = s.get("beispiel") or {}
        segmente.append({
            "nr": s["nr"], "segment": s["bez"], "name": s["name"], "status_std": s["status_std"], "status": s["status_bdew"],
            "max_wdh": s["maxwdh_bdew"], "gruppe": (s.get("pfad") or [""])[-1], "quelle": "af" if af else "mig",
            "gruppenkopf": {"name": g["inhalt"], "status_std": g["status_std"], "status": g["status_bdew"],
                            "max_wdh": g["maxwdh_bdew"]} if g else None,
            "seite": (s.get("seiten") or [None])[0], "bemerkung": s.get("bemerkung") or "",
            "beispiel": [*beispiel.get("segmente", []), *([beispiel["text"]] if beispiel.get("text") else [])],
            "elemente": [element(e) for e in s["elemente"]]})
    return {"schema": "bdew-reader/edigen-mig/1", "quelle": quellenangabe(mig["dokument"], "MIG"),
            "quelle_umschlag": (f"Allgemeine Festlegungen {service['dokument']['version']} Stand {service['dokument']['stand']}"
                                if service and any(s["quelle"] == "af" for s in segmente) else ""),
            "segmente": segmente}


def codelisten_datei(codelisten: list[dict]) -> dict:
    """Codelisten eines Formatstands: Tabellen mit den Texten ihrer Fußnoten, Kapiteltexte. Ohne Änderungshistorie."""
    ergebnis: dict[str, dict] = {}
    for cl in codelisten:
        d = cl["dokument"]
        noten = {f["nr"]: f["text"] for f in cl["fussnoten"]}

        def texte(verweise: dict | None) -> dict:
            return {spalte: [noten.get(n, f"Fußnote {n}") for n in nummern] for spalte, nummern in (verweise or {}).items()}

        name = d["titel"].removeprefix("EDI@Energy ").strip()
        if name in ergebnis:
            raise ValueError(f"{name}: zwei Fassungen angegeben ({ergebnis[name]['datei']}, {d['datei']})")
        ergebnis[name] = {
            "datei": d["datei"], "version": d["version"], "stand": d["stand"],
            "kapitel": [{"nummer": k["nummer"], "titel": k["titel"], "seite": k["seite"], "text": k["text"]}
                        for k in cl["kapitel"] if k["titel"] != HISTORIE],
            "tabellen": [{"kapitel": t["kapitel"], "titel": t["titel"], "spalten": t["spalten"],
                          "fussnoten": texte(t.get("kopf_fussnoten")),
                          "zeilen": [{"werte": [z["werte"].get(s, "") for s in t["spalten"]], "seite": z["seite"],
                                      **({"fussnoten": texte(z["fussnoten"])} if z.get("fussnoten") else {})}
                                     for z in t["zeilen"]]}
                         for t in cl["tabellen"] if t["titel"] != HISTORIE]}
    return {"schema": "bdew-reader/edigen-codelisten/1", "codelisten": dict(sorted(ergebnis.items()))}
