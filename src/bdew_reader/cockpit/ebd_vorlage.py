"""EBD und Codelisten zum Prozessschritt aus einer neueren Anwendungsübersicht übernehmen.

Erst Version 4.0 der Anwendungsübersicht nennt je Prozessschritt EBD und Codeliste. Für Version 3.3
(Formatstand 202604) kommen sie aus der Version 4.0 als Vorlage, wenn dreierlei stimmt:

- derselbe Schritt: Prüfidentifikator, Sequenzdiagramm, Schrittnummer, von, an und Sparten,
- derselbe Schlüssel in beiden EBD-Dokumenten: gleiche prüfende Rolle und gleicher Name
  oder Abschnitt (Namen wechseln: E_0801 „MehrMinderMengen-Rechnung prüfen“ → „MMM-Rechnung prüfen“),
- der Schritt führt in der Vorlage überhaupt einen Schlüssel.

Der Schritt nennt die Herkunft unter ``ebd_aus``. Alles andere bleibt leer und wird gezählt.
"""

from __future__ import annotations

import re

#: „AD: …“, „UF MaBiS_005 …“ vor dem Namen des Sequenzdiagramms
_VORSATZ = re.compile(r"^(?:(?:AD|SD)\s*:|UF\s+MaBiS_\d+)\s*")


def _kern(text: str | None) -> str:
    return re.sub(r"[^a-z0-9äöüß]", "", _VORSATZ.sub("", (text or "").strip()).lower())


def _schritt(s: dict) -> tuple:
    return (s["pruefi"], _kern(s["sequenzdiagramm"]), s["prozessschritt"], _kern(s["von"]), _kern(s["an"]),
            s["sparte_strom"], s["sparte_gas"])


def _schluessel(ebd: dict) -> dict[str, dict]:
    return {e["code"]: e for art in ("ebd", "codelisten") for e in ebd[art]}


def _derselbe(a: dict | None, b: dict | None) -> bool:
    if a is None or b is None or (a.get("pruefende_rolle") or "") != (b.get("pruefende_rolle") or ""):
        return False
    # „… prüfen (Basiert auf Strom EBD: E_0459_…“ gehört nicht zum Namen
    name = [_kern(e["name"].split("(Basiert auf")[0]) for e in (a, b)]
    return name[0] == name[1] or _kern(a.get("abschnitt")) == _kern(b.get("abschnitt"))


def uebernimm_ebd(pid: dict, vorlage: dict, ebd: dict, ebd_vorlage: dict) -> dict:
    """Ergänzt ``pid["prozessschritte"]`` an Ort und Stelle; gibt die Zählung zurück."""
    if "code" not in pid.get("spalten_fehlend", []):
        raise ValueError(f"{pid['dokument']['datei']} nennt die EBD selbst")
    alt, neu = _schluessel(ebd), _schluessel(ebd_vorlage)
    schritte: dict[tuple, list[dict]] = {}
    for s in vorlage["prozessschritte"]:
        schritte.setdefault(_schritt(s), []).append(s)
    quelle = f"Anwendungsübersicht {vorlage['dokument']['version']} Stand {vorlage['dokument']['stand']}"
    z = {"uebernommen": 0, "ohne_sequenzdiagramm": 0, "nicht_in_der_vorlage": 0, "vorlage_ohne_ebd": 0,
         "schluessel_abweichend": []}
    for s in pid["prozessschritte"]:
        if not _kern(s["sequenzdiagramm"]):
            z["ohne_sequenzdiagramm"] += 1
            continue
        treffer = schritte.get(_schritt(s))
        if not treffer:
            z["nicht_in_der_vorlage"] += 1
            continue
        kennungen = list(dict.fromkeys(k for t in treffer for k in [*t["ebd"], *t["codelisten"]]))
        if not kennungen:
            z["vorlage_ohne_ebd"] += 1
            continue
        gleich = [k for k in kennungen if _derselbe(alt.get(k), neu.get(k))]
        for k in kennungen:
            if k not in gleich:
                z["schluessel_abweichend"].append({"lfd_nr": s["lfd_nr"], "pruefi": s["pruefi"], "schluessel": k})
        if gleich:
            s["ebd"] = [k for k in gleich if k.startswith("E_")]
            s["codelisten"] = [k for k in gleich if not k.startswith("E_")]
            s["ebd_aus"] = quelle
            z["uebernommen"] += 1
    return z
