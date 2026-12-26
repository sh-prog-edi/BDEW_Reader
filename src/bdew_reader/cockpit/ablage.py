"""Ablage der Dateien für den EdifactGenerator: Formatstand / Gruppierung / Nachricht.

    FV2610/Stammdaten/UTILMD/Strom/ahb/55001.json     je Prüfidentifikator
    FV2610/Servicenachrichten/APERAK/ahb_dokument.json  AHB ohne Prüfidentifikatoren (APERAK, CONTRL)
    FV2610/Stammdaten/UTILMD/Strom/mig.json           Segmentaufbau für die Formulare
    FV2610/Stammdaten/UTILMD/Strom/mig_dokument.json  MIG, wie es im Dokument steht
    FV2610/Codelisten/codelisten.json                 eigenständige Codelisten
    FV2610/Codelisten/EBD/ebd.json                    EBD-Dokument
    FV2610/anwendungsuebersicht.json                  Anwendungsübersicht der Prüfidentifikatoren
    FV2610/aenderungen.json                           Änderungshistorie (Änd-IDs) aller Dokumente

Gruppierungen nach „Gruppierungen der EDI@Energy-Dokumente“ 2.2 (BDEW, 24.11.2025). COMDIS steht dort
auch unter „Formatübergreifende Dokumente“; hier nur unter „Rechnungsstellung“.
"""

from __future__ import annotations

from pathlib import Path

GRUPPIERUNGEN = {
    "Berichte": ("IFTSTA", "INSRPT"),
    "Bestellvorgang": ("ORDCHG", "ORDERS", "ORDRSP", "QUOTES", "REQOTE"),
    "Bewegungsdaten": ("MSCONS",),
    "Rechnungsstellung": ("COMDIS", "INVOIC", "PRICAT", "REMADV"),
    "Servicenachrichten": ("APERAK", "CONTRL"),
    "Stammdaten": ("PARTIN", "UTILMD", "UTILTS"),
}
#: Nachricht einer Gruppierung, die der BDEW noch nicht zugeordnet hat
OHNE_GRUPPIERUNG = "Weitere"


def nachrichtenordner(formatname: str) -> Path:
    """„UTILMD_STROM“ → Stammdaten/UTILMD/Strom, „ORDERS“ → Bestellvorgang/ORDERS."""
    nachricht, _, sparte = formatname.partition("_")
    gruppe = next((g for g, n in GRUPPIERUNGEN.items() if nachricht in n), OHNE_GRUPPIERUNG)
    return Path(gruppe, nachricht, *([sparte.capitalize()] if sparte else []))


def pruefi(fv: str, formatname: str, nummer: str) -> Path:
    return Path(fv) / nachrichtenordner(formatname) / "ahb" / f"{nummer}.json"


def ahb_dokument(fv: str, formatname: str) -> Path:
    return Path(fv) / nachrichtenordner(formatname) / "ahb_dokument.json"


def mig(fv: str, formatname: str) -> Path:
    return Path(fv) / nachrichtenordner(formatname) / "mig.json"


def mig_dokument(fv: str, formatname: str) -> Path:
    return Path(fv) / nachrichtenordner(formatname) / "mig_dokument.json"


def codelisten(fv: str) -> Path:
    return Path(fv, "Codelisten", "codelisten.json")


def ebd(fv: str) -> Path:
    return Path(fv, "Codelisten", "EBD", "ebd.json")


def aenderungen(fv: str) -> Path:
    return Path(fv, "aenderungen.json")


def anwendungsuebersicht(fv: str) -> Path:
    return Path(fv, "anwendungsuebersicht.json")
