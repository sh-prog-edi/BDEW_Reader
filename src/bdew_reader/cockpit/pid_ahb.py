"""Abgleich PID-Übersicht ↔ AHB: Prüfidentifikatoren in beiden Richtungen.

Eingaben sind die JSON-Ausgaben der Leser (``pid`` und ``ahb``); die Leser selbst
kennen einander nicht.
"""

from __future__ import annotations

import re

SCHEMA = "bdew-reader/abgleich-pid-ahb/1"


def _format(text: str) -> str:
    """„UTILMD AHB Strom“ → „UTILMD“; „SSQNOT zur Übermittlung …“ → „SSQNOT“."""
    m = re.match(r"\s*([A-Z]{6})\b", text)
    return m.group(1) if m else text.strip()


def pruefe_pid_gegen_ahb(pid: dict, ahbs: list[dict]) -> dict:
    """Gleicht die Prüfidentifikatoren der PID-Übersicht mit den Anwendungsfällen der AHB ab.

    - ``format_ohne_ahb``: Prüfi eines Formats, für das kein AHB übergeben wurde (z. B. SSQNOT:
      Format des DVGW auf Basis ORDRSP, kein BDEW-AHB) – Hinweis, kein Fehler
    - ``nur_pid``: Format hat ein AHB, der Prüfi fehlt darin
    - ``nur_ahb``: im AHB, aber nicht in der PID-Übersicht
    - ``ahb_abweichend``: Prüfi in einem AHB eines anderen Formats als in der PID-Übersicht angegeben
    """
    im_ahb: dict[str, list[dict]] = {}
    for a in ahbs:
        datei = a.get("dokument", {}).get("datei", "")
        fmt = datei.split("_", 1)[0]
        for fall in a.get("anwendungsfaelle", []):
            p = fall.get("pruefi")
            if p:
                im_ahb.setdefault(p, []).append({"datei": datei, "format": fmt, "name": fall.get("name", "")})
    im_pid = {e["pruefi"]: e for e in pid.get("pruefidentifikatoren", [])}

    # auch ein AHB ohne gelesene Anwendungsfälle zählt: Dann fehlen seine Prüfis, nicht das AHB
    formate_mit_ahb = {a.get("dokument", {}).get("datei", "").split("_", 1)[0] for a in ahbs}
    nur_pid, format_ohne_ahb = [], []
    for p in sorted(set(im_pid) - set(im_ahb)):
        e = {"pruefi": p, "ahb": im_pid[p]["ahb"], "beschreibung": im_pid[p]["beschreibung"]}
        if {_format(a) for a in im_pid[p]["ahb"]} & formate_mit_ahb:
            nur_pid.append(e)
        else:
            format_ohne_ahb.append(e)
    nur_ahb = [{"pruefi": p, "ahb": im_ahb[p]} for p in sorted(set(im_ahb) - set(im_pid))]
    abweichend = []
    for p in sorted(set(im_pid) & set(im_ahb)):
        formate_pid = {_format(a) for a in im_pid[p]["ahb"]}
        formate_ahb = {e["format"] for e in im_ahb[p]}
        if not formate_pid & formate_ahb:
            abweichend.append({"pruefi": p, "pid": sorted(formate_pid), "ahb": sorted(formate_ahb)})
    return {
        "schema": SCHEMA,
        "pid": pid.get("dokument", {}),
        "ahb": sorted(a.get("dokument", {}).get("datei", "") for a in ahbs),
        "anzahl": {"pid": len(im_pid), "ahb": len(im_ahb), "gemeinsam": len(set(im_pid) & set(im_ahb))},
        "format_ohne_ahb": format_ohne_ahb,
        "nur_pid": nur_pid,
        "nur_ahb": nur_ahb,
        "ahb_abweichend": abweichend,
        "in_ordnung": not nur_ahb and not abweichend,
    }
