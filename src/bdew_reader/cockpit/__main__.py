"""Kommandozeile des Cockpits.

Aufruf:
    python -m bdew_reader.cockpit seiten <pdf> [<pdf> ...]
    python -m bdew_reader.cockpit mig <pdf> [<pdf> ...] --ausgabe <ordner>
    bdew-reader seiten|mig …
"""

from __future__ import annotations

import argparse
import sys

from bdew_reader import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bdew-reader", description="BDEW_Reader – Cockpit")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    unter = parser.add_subparsers(dest="kommando", required=True)

    p_seiten = unter.add_parser("seiten", help="Seiten und Fußzeilen eines PDF prüfen")
    p_seiten.add_argument("pdf", nargs="+", help="Pfad zu einem oder mehreren BDEW-PDF")

    p_mig = unter.add_parser("mig", help="MIG-PDF lesen und als JSON schreiben")
    p_mig.add_argument("pdf", nargs="+", help="Pfad zu einem oder mehreren MIG-PDF")
    p_mig.add_argument("--ausgabe", default="ausgabe", help="Zielordner für die JSON-Dateien (Standard: ausgabe)")

    args = parser.parse_args(argv)

    if args.kommando == "seiten":
        from .seitenpruefung import pruefe_seiten
        fehler = 0
        for pfad in args.pdf:
            bericht = pruefe_seiten(pfad)
            print(bericht.als_text())
            print()
            fehler += 0 if bericht.in_ordnung else 1
        return 1 if fehler else 0
    if args.kommando == "mig":
        return _mig(args.pdf, args.ausgabe)
    return 2


def _mig(pdfs: list[str], ausgabe: str) -> int:
    import json
    from pathlib import Path

    from bdew_reader.mig import lies_mig

    ziel = Path(ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    fehler = 0
    for pfad in pdfs:
        ergebnis = lies_mig(pfad)
        p = ergebnis["pruefung"]
        datei = ziel / (Path(pfad).stem + ".json")
        datei.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
        status = "in Ordnung" if p["in_ordnung"] else "PRÜFEN"
        print(f"{Path(pfad).name}")
        print(f"  Segmente Struktur/Layout: {p['segmente_struktur']}/{p['segmente_layout']}, "
              f"Gruppen: {p['gruppen_struktur']}, Datenelemente: {p['datenelemente']}, Codes: {p['codes']}")
        for liste in ("nur_in_struktur", "nur_im_layout", "doppelt_im_layout", "abweichungen", "warnungen"):
            for eintrag in p[liste][:10]:
                print(f"  {liste}: {eintrag}")
            if len(p[liste]) > 10:
                print(f"  {liste}: … {len(p[liste]) - 10} weitere")
        print(f"  Ergebnis: {status} → {datei}")
        fehler += 0 if p["in_ordnung"] else 1
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
