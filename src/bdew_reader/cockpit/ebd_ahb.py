"""Abgleich AHB ↔ EBD-Dokument: Verweise der AHB auf EBD (E_nnnn) und Codelisten der
Antwortcodes (G_/S_nnnn) gegen die Einträge des EBD-Dokuments.

Eingaben sind die JSON-Ausgaben der Leser (``ahb`` und ``ebd``).
"""

from __future__ import annotations

SCHEMA = "bdew-reader/abgleich-ahb-ebd/1"


def pruefe_ahb_gegen_ebd(ebd: dict, ahbs: list[dict]) -> dict:
    ebd_codes = {e["code"] for e in ebd.get("ebd", [])}
    cl_codes = {c["code"] for c in ebd.get("codelisten", [])}
    fehlend_ebd: dict[str, list[str]] = {}
    fehlend_cl: dict[str, list[str]] = {}
    verwendet_ebd: set[str] = set()
    verwendet_cl: set[str] = set()
    for a in ahbs:
        datei = a.get("dokument", {}).get("datei", "")
        v = a.get("verweise", {})
        for e in v.get("ebd", []):
            verwendet_ebd.add(e["kennung"])
            if e["kennung"] not in ebd_codes:
                fehlend_ebd.setdefault(e["kennung"], []).append(datei)
        for c in v.get("codeliste_nr", []):
            verwendet_cl.add(c["kennung"])
            if c["kennung"] not in cl_codes:
                fehlend_cl.setdefault(c["kennung"], []).append(datei)
    return {
        "schema": SCHEMA,
        "ebd_dokument": ebd.get("dokument", {}),
        "ahb": sorted(a.get("dokument", {}).get("datei", "") for a in ahbs),
        "anzahl": {"ebd_im_dokument": len(ebd_codes), "codelisten_im_dokument": len(cl_codes),
                   "ebd_in_ahb": len(verwendet_ebd), "codelisten_in_ahb": len(verwendet_cl)},
        "ebd_fehlt": [{"ebd": k, "ahb": sorted(set(v))} for k, v in sorted(fehlend_ebd.items())],
        "codeliste_fehlt": [{"codeliste": k, "ahb": sorted(set(v))} for k, v in sorted(fehlend_cl.items())],
        "in_ordnung": not fehlend_ebd and not fehlend_cl,
    }
