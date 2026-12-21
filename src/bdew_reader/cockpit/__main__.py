"""Kommandozeile des Cockpits.

Aufruf:
    python -m bdew_reader.cockpit seiten <pdf> [<pdf> ...]
    bdew-reader seiten <pdf> [<pdf> ...]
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
    return 2


if __name__ == "__main__":
    sys.exit(main())
