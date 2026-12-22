"""Kommandozeile des Cockpits.

Aufruf:
    python -m bdew_reader.cockpit seiten <pdf> [<pdf> ...]
    python -m bdew_reader.cockpit mig <pdf> [<pdf> ...] --ausgabe <ordner> [--af <allgemeine-festlegungen.pdf>]
    python -m bdew_reader.cockpit service <allgemeine-festlegungen.pdf> --ausgabe <ordner>
    python -m bdew_reader.cockpit ahb <pdf> [<pdf> ...] --ausgabe <ordner>
    bdew-reader seiten|mig|service|ahb …
"""

from __future__ import annotations

import re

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
    p_mig.add_argument("--af", help="PDF der Allgemeinen Festlegungen: ordnet jeder Nachricht UNA, UNB, UNZ zu")

    p_service = unter.add_parser("service", help="Service-Segmente (UNA, UNB, UNZ) aus den Allgemeinen Festlegungen lesen")
    p_service.add_argument("pdf", help="Pfad zum PDF der Allgemeinen Festlegungen")
    p_service.add_argument("--ausgabe", default="ausgabe", help="Zielordner für die JSON-Datei (Standard: ausgabe)")

    p_ahb = unter.add_parser("ahb", help="AHB-PDF lesen (Kataloge, Anwendungsfälle, Verweise) und als JSON schreiben")
    p_ahb.add_argument("pdf", nargs="+", help="Pfad zu einem oder mehreren AHB-PDF")
    p_ahb.add_argument("--ausgabe", default="ausgabe", help="Zielordner für die JSON-Dateien (Standard: ausgabe)")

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
        return _mig(args.pdf, args.ausgabe, args.af)
    if args.kommando == "service":
        return _service(args.pdf, args.ausgabe)
    if args.kommando == "ahb":
        return _ahb(args.pdf, args.ausgabe)
    return 2


def _ahb(pdfs: list[str], ausgabe: str) -> int:
    import json
    from pathlib import Path

    from bdew_reader.ahb import lies_ahb

    ziel = Path(ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    fehler = 0
    for pfad in pdfs:
        ergebnis = lies_ahb(pfad)
        p = ergebnis["pruefung"]
        datei = ziel / (Path(pfad).stem + ".json")
        datei.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
        d = ergebnis["dokument"]
        print(f"{Path(pfad).name}")
        print(f"  Version {d['version']}, Stand {d['stand']}, Stand MIG: {d['stand_mig'] or '-'}")
        print(f"  Tabellenseiten: {p['tabellenseiten']}, Prüfidentifikatoren: {len(ergebnis['pruefidentifikatoren'])}, "
              f"Bedingungen: {p['bedingungen']} {p['bedingungen_je_art']}, Pakete: {p['pakete']}")
        print(f"  Anwendungsfälle: {p['anwendungsfaelle']}, Zeilen: {p['zeilen']} {p['zeilen_je_art']}")
        v = ergebnis["verweise"]
        print(f"  Verweise: EBD {len(v['ebd'])}, Codelisten-Nr. {len(v['codeliste_nr'])}, "
              f"benannte Codelisten {len(v['codeliste'])}")
        for nr in p["pruefis_ohne_spalte"]:
            print(f"  Prüfi ohne Anwendungsfall: {nr}")
        if p["ausdruck_ohne_text"]:
            print(f"  in Ausdrücken ohne Text: {', '.join(f'[{n}]' for n in p['ausdruck_ohne_text'])}")
        arten: dict[str, list] = {}
        for b in p["status_befunde"]:
            art = re.sub(r"\[\d+\](?:/\[\d+\])*", "[n]", b["befund"].split(":")[0].split(" (")[0])
            arten.setdefault(art, []).append(b)
        for art, liste in arten.items():
            stellen = ", ".join(sorted({f"S. {b['seite']}" for b in liste}, key=lambda s: int(s[3:]))[:8])
            vorsatz = "nicht lesbar" if art.startswith("nicht lesbar") else "Befund"
            print(f"  {vorsatz} – {art}: {len(liste)}× ({stellen})")
        ub = [u["nr"] for u in ergebnis["verweise_allgemeine_festlegungen"]]
        if ub:
            print(f"  Verweise auf die Allgemeinen Festlegungen: {', '.join(ub)}")
        for nr in p["verwendet_ohne_text"]:
            print(f"  verwendet ohne Text: [{nr['nr']}] (S. {', '.join(str(s) for s in nr['seiten'])})")
        if p["pakete_ohne_eintrag"]:
            print(f"  Pakete ohne Eintrag in der Übersicht: {p['pakete_ohne_eintrag']}")
        if p["pakete_doppelt"]:
            print(f"  Pakete doppelt: {p['pakete_doppelt']}")
        if p["mit_varianten"]:
            print(f"  Befund – abweichende Fassungen: {', '.join(f'[{n}]' for n in p['mit_varianten'])}")
        if p["text_ohne_verwendung"]:
            print(f"  Befund – Text ohne Verwendung: {', '.join(f'[{n}]' for n in p['text_ohne_verwendung'])}")
        if p.get("seiten_ohne_spaltenueberschrift"):
            s = p["seiten_ohne_spaltenueberschrift"]
            print(f"  Befund – Spalte „Bedingung“ ohne Überschrift auf {len(s)} Seite(n): {', '.join(map(str, s))}")
        if p["pakete_unbenutzt"]:
            print(f"  Befund – Pakete ohne Verwendung: {', '.join(f'[{n}P]' for n in p['pakete_unbenutzt'])}")
        print(f"  Ergebnis: {'in Ordnung' if p['in_ordnung'] else 'PRÜFEN'} → {datei}")
        fehler += 0 if p["in_ordnung"] else 1
    return 1 if fehler else 0


def _service(pdf: str, ausgabe: str) -> int:
    import json
    from pathlib import Path

    from bdew_reader.mig import lies_servicesegmente

    ziel = Path(ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    ergebnis = lies_servicesegmente(pdf)
    p = ergebnis["pruefung"]
    datei = ziel / (Path(pdf).stem + "_Servicesegmente.json")
    datei.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    print(Path(pdf).name)
    print(f"  Seiten: {', '.join(str(s) for s in p['seiten'])}")
    print(f"  Segmente: {', '.join(p['segmente'])}")
    for w in p["warnungen"]:
        print(f"  warnung: {w}")
    print(f"  Ergebnis: {'in Ordnung' if p['in_ordnung'] else 'PRÜFEN'} → {datei}")
    return 0 if p["in_ordnung"] else 1


def _mig(pdfs: list[str], ausgabe: str, af: str | None = None) -> int:
    import json
    from pathlib import Path

    from bdew_reader.mig import lies_mig, lies_servicesegmente

    from .umschlag import ordne_umschlag_zu

    ziel = Path(ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    service = None
    if af:
        service = lies_servicesegmente(af)
        if not service["pruefung"]["in_ordnung"]:
            print(f"Service-Segmente aus {Path(af).name} nicht in Ordnung: {service['pruefung']}")
            return 1
    fehler = 0
    for pfad in pdfs:
        ergebnis = lies_mig(pfad)
        if service is not None:
            ordne_umschlag_zu(ergebnis, service)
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
        if "umschlag" in ergebnis:
            u = ergebnis["umschlag"]
            teile = [f"{e['bez']} ({'MIG' if e['herkunft'] == 'mig' else 'AF'})" for e in u["vor"] + u["nach"]]
            print(f"  Umschlag: {', '.join(teile)}" + (f"; fehlt: {', '.join(u['fehlt'])}" if u["fehlt"] else ""))
            for a in u["abweichungen"]:
                if a["begruendung"]:
                    print(f"  Abweichung MIG/AF (laut AF begründet): {a['text']}")
                    print(f"    AF: {a['begruendung']}")
                else:
                    print(f"  Abweichung MIG/AF: {a['text']}")
        print(f"  Ergebnis: {status} → {datei}")
        fehler += 0 if p["in_ordnung"] else 1
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
