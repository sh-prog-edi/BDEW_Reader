"""Kommandozeile des Cockpits.

Aufruf:
    python -m bdew_reader.cockpit seiten <pdf> [<pdf> ...]
    python -m bdew_reader.cockpit mig <pdf> [<pdf> ...] --ausgabe <ordner> [--af <allgemeine-festlegungen.pdf>]
    python -m bdew_reader.cockpit service <allgemeine-festlegungen.pdf> --ausgabe <ordner>
    python -m bdew_reader.cockpit ahb <pdf> [<pdf> ...] --ausgabe <ordner>
    python -m bdew_reader.cockpit ub <allgemeine-festlegungen.pdf> --ausgabe <ordner>
    python -m bdew_reader.cockpit verknuepfe <ahb-json-ordner> <mig-json-ordner> [--ub <ub-json>] --ausgabe <ordner>
    python -m bdew_reader.cockpit formatstand <manifest.json> --ausgabe <ordner>
    python -m bdew_reader.cockpit historie <pdf> [<pdf> ...] --ausgabe <ordner>
    bdew-reader seiten|mig|service|ahb|ub|verknuepfe|formatstand|historie …
"""

from __future__ import annotations

import argparse
import os
import re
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
    p_mig.add_argument("--alle-fassungen", action="store_true",
                       help="alle übergebenen Fassungen lesen (Standard: je Dokument nur die aktuellste)")

    p_service = unter.add_parser("service", help="Service-Segmente (UNA, UNB, UNZ) aus den Allgemeinen Festlegungen lesen")
    p_service.add_argument("pdf", help="Pfad zum PDF der Allgemeinen Festlegungen")
    p_service.add_argument("--ausgabe", default="ausgabe", help="Zielordner für die JSON-Datei (Standard: ausgabe)")

    p_ahb = unter.add_parser("ahb", help="AHB-PDF lesen (Kataloge, Anwendungsfälle, Verweise) und als JSON schreiben")
    p_ahb.add_argument("pdf", nargs="+", help="Pfad zu einem oder mehreren AHB-PDF")
    p_ahb.add_argument("--ausgabe", default="ausgabe", help="Zielordner für die JSON-Dateien (Standard: ausgabe)")
    p_ahb.add_argument("--alle-fassungen", action="store_true",
                       help="alle übergebenen Fassungen lesen (Standard: je Dokument nur die aktuellste)")

    p_ub = unter.add_parser("ub", help="Übergreifende Bedingungen [UB1]–[UB3] aus den Allgemeinen Festlegungen lesen")
    p_ub.add_argument("pdf", help="Pfad zum PDF der Allgemeinen Festlegungen")
    p_ub.add_argument("--ausgabe", default="ausgabe", help="Zielordner für die JSON-Datei (Standard: ausgabe)")

    p_vk = unter.add_parser("verknuepfe", help="AHB mit MIG verknüpfen und prüfen (JSON-Ausgaben der Leser)")
    p_vk.add_argument("ahb", help="Ordner mit AHB-JSON (Kommando ahb)")
    p_vk.add_argument("mig", help="Ordner mit MIG-JSON (Kommando mig)")
    p_vk.add_argument("--ub", help="UB-JSON (Kommando ub): prüft, dass jede verwendete [UBn] definiert ist")
    p_vk.add_argument("--ausgabe", default="ausgabe", help="Zielordner für die Berichte (Standard: ausgabe)")

    p_cl = unter.add_parser("codeliste", help="Codelisten-PDF lesen (Kapitel, Tabellen, Fußnoten, Codes)")
    p_cl.add_argument("pdf", nargs="+", help="Pfad zu einem oder mehreren Codelisten-PDF")
    p_cl.add_argument("--ausgabe", default="ausgabe", help="Zielordner für die JSON-Dateien (Standard: ausgabe)")
    p_cl.add_argument("--alle-fassungen", action="store_true",
                      help="alle übergebenen Fassungen lesen (Standard: je Dokument nur die aktuellste)")

    p_vw = unter.add_parser("verweise", help="Verweise der AHB-Bedingungen auf Codelisten auflösen und prüfen")
    p_vw.add_argument("ahb", help="Ordner mit AHB-JSON (Kommando ahb)")
    p_vw.add_argument("codelisten", help="Ordner mit Codelisten-JSON (Kommando codeliste)")
    p_vw.add_argument("--ausgabe", default="ausgabe", help="Zielordner für den Bericht (Standard: ausgabe)")

    p_eg = unter.add_parser("edigen", help="je Prüfidentifikator eine JSON für den EdifactGenerator schreiben")
    p_eg.add_argument("ahb", help="Ordner mit AHB-JSON (Kommando ahb)")
    p_eg.add_argument("mig", help="Ordner mit MIG-JSON (Kommando mig)")
    p_eg.add_argument("--ub", help="JSON der UB-Bedingungen (Kommando ub)")
    p_eg.add_argument("--codelisten", nargs="+", metavar="JSON",
                      help="JSON der Codelisten dieses Formatstands (Kommando codeliste), je Codeliste eine Fassung")
    p_eg.add_argument("--verweise", help="AHB_Codelisten.json (Kommando verweise)")
    p_eg.add_argument("--ebd", help="JSON des EBD-Dokuments (Kommando ebd)")
    p_eg.add_argument("--pid", help="JSON der Anwendungsübersicht (Kommando pid)")
    p_eg.add_argument("--pid-vorlage", help="neuere Anwendungsübersicht mit EBD je Prozessschritt; nur, wenn --pid keine "
                                            "nennt (Version 3.3), zusammen mit --ebd und --ebd-vorlage")
    p_eg.add_argument("--ebd-vorlage", help="JSON des EBD-Dokuments zur --pid-vorlage")
    p_eg.add_argument("--service", help="JSON der Service-Segmente (Kommando service): UNA, UNB, UNZ je Format")
    p_eg.add_argument("--formatstand", required=True, help="Ordnername des Formatstands, z. B. FV2610")
    p_eg.add_argument("--ausgabe", default="ausgabe/edigen", help="Zielordner (Standard: ausgabe/edigen)")

    p_ebd = unter.add_parser("ebd", help="EBD und Codelisten der Antwortcodes lesen")
    p_ebd.add_argument("pdf", nargs="+", help="Pfad zum PDF „Entscheidungsbaum-Diagramme und Codelisten …“")
    p_ebd.add_argument("--ahb", help="Ordner mit AHB-JSON (Kommando ahb): Verweise auf EBD und Codelisten prüfen")
    p_ebd.add_argument("--ausgabe", default="ausgabe", help="Zielordner für die JSON-Dateien (Standard: ausgabe)")
    p_ebd.add_argument("--alle-fassungen", action="store_true",
                       help="alle übergebenen Fassungen lesen (Standard: nur die aktuellste)")

    p_pid = unter.add_parser("pid", help="PID-Übersicht (Prüfidentifikatoren zu Prozessschritten) lesen")
    p_pid.add_argument("pdf", help="Pfad zum PDF der Anwendungsübersicht der Prüfidentifikatoren")
    p_pid.add_argument("--ahb", help="Ordner mit AHB-JSON (Kommando ahb): Prüfis in beiden Richtungen abgleichen")
    p_pid.add_argument("--ausgabe", default="ausgabe", help="Zielordner für die JSON-Dateien (Standard: ausgabe)")

    p_hi = unter.add_parser("historie", help="Änderungshistorie (Änd-IDs) am Ende eines Dokuments lesen")
    p_hi.add_argument("pdf", nargs="+", help="Pfad zu einem oder mehreren BDEW-PDF jeder Art")
    p_hi.add_argument("--ausgabe", default="ausgabe", help="Zielordner für die JSON-Dateien (Standard: ausgabe)")

    p_fs = unter.add_parser("formatstand", help="alle Dokumente eines Formatstands laut Manifest lesen und für den "
                                                "EdifactGenerator ausgeben (alle Schritte in einem)")
    p_fs.add_argument("manifest", help="JSON-Datei: welche Dokumente zu welchem Formatstand gehören")
    p_fs.add_argument("--ausgabe", default="ausgabe/edigen", help="Zielordner (Standard: ausgabe/edigen)")
    p_fs.add_argument("--arbeit", default="ausgabe/arbeit", help="Ordner für Zwischenergebnisse (Standard: ausgabe/arbeit)")
    p_fs.add_argument("--jobs", type=int, default=os.cpu_count() or 1,
                      help="gleichzeitig gelesene Dokumente (Standard: Anzahl der Prozessoren)")
    p_fs.add_argument("--bericht", metavar="JSON", help="Befunde je Dokument und Formatstand als JSON schreiben")
    p_fs.add_argument("--zeitlimit", type=float, default=20, metavar="MINUTEN",
                      help="je Dokument; danach gilt es als nicht lesbar (Standard: 20)")
    p_fs.add_argument("--speicher", type=int, default=3072, metavar="MB",
                      help="je Dokument, nur unter Linux; 0 ohne Grenze (Standard: 3072)")

    args = parser.parse_args(argv)
    if hasattr(args, "pdf") and isinstance(args.pdf, list):
        args.pdf = _muster_aufloesen(args.pdf)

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
        return _mig(_fassungen(args.pdf, args.alle_fassungen), args.ausgabe, args.af)
    if args.kommando == "service":
        return _service(args.pdf, args.ausgabe)
    if args.kommando == "ahb":
        return _ahb(_fassungen(args.pdf, args.alle_fassungen), args.ausgabe)
    if args.kommando == "ub":
        return _ub(args.pdf, args.ausgabe)
    if args.kommando == "codeliste":
        return _codelisten(_fassungen_dokumente(args.pdf, args.alle_fassungen), args.ausgabe)
    if args.kommando == "verweise":
        return _verweise(args.ahb, args.codelisten, args.ausgabe)
    if args.kommando == "formatstand":
        from .formatstand import lauf
        return lauf(args.manifest, args.ausgabe, args.arbeit, max(1, args.jobs), args.bericht, args.zeitlimit, args.speicher)
    if args.kommando == "historie":
        return _historie(args.pdf, args.ausgabe)
    if args.kommando == "edigen":
        return _edigen(args)
    if args.kommando == "ebd":
        return _ebd(_fassungen_dokumente(args.pdf, args.alle_fassungen), args.ahb, args.ausgabe)
    if args.kommando == "pid":
        return _pid(args.pdf, args.ahb, args.ausgabe)
    if args.kommando == "verknuepfe":
        return _verknuepfe(args.ahb, args.mig, args.ub, args.ausgabe)
    return 2


def _muster_aufloesen(pfade: list[str]) -> list[str]:
    """PowerShell und cmd übergeben „*.pdf“ unverändert: Muster hier auflösen."""
    import glob

    ergebnis: list[str] = []
    for p in pfade:
        if any(z in p for z in "*?["):
            ergebnis.extend(sorted(glob.glob(p)))
        else:
            ergebnis.append(p)
    return ergebnis


def _fassungen(pdfs: list[str], alle: bool) -> list[str]:
    """Je Dokument nur die aktuellste Fassung (Fehlerkorrektur, außerordentliche Fassung …)."""
    if alle:
        return pdfs
    from .fassungen import waehle_aktuellste

    gewaehlt, uebergangen = waehle_aktuellste(pdfs)
    for pfad, grund in uebergangen:
        print(f"übergangen: {pfad} – {grund}")
    if uebergangen:
        print()
    return gewaehlt


def _fassungen_dokumente(pdfs: list[str], alle: bool) -> list[str]:
    """Wie ``_fassungen`` für Dokumente ohne MIG/AHB-Namensmuster (Codelisten …)."""
    if alle:
        return pdfs
    from .fassungen import waehle_aktuellste_dokumente

    gewaehlt, uebergangen = waehle_aktuellste_dokumente(pdfs)
    for pfad, grund in uebergangen:
        print(f"übergangen: {pfad} – {grund}")
    if uebergangen:
        print()
    return gewaehlt


def _codelisten(pdfs: list[str], ausgabe: str) -> int:
    import json
    from pathlib import Path

    from bdew_reader.codelisten import lies_codeliste

    ziel = Path(ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    fehler = 0
    for pdf in pdfs:
        ergebnis = lies_codeliste(pdf)
        datei = ziel / (Path(pdf).stem + ".json")
        datei.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
        d, p = ergebnis["dokument"], ergebnis["pruefung"]
        print(f"{Path(pdf).name}: {d['titel']}, Version {d['version']}, Stand {d['stand']}, {d['seiten']} Seiten")
        print(f"  Kapitel {len(ergebnis['kapitel'])}, Tabellen {len(ergebnis['tabellen'])}, "
              f"Zeilen {sum(len(t['zeilen']) for t in ergebnis['tabellen'])}, Codes {len(ergebnis['codes'])}, "
              f"Fußnoten {len(ergebnis['fussnoten'])}")
        for schluessel, text in (("fussnote_ohne_text", "Fußnote ohne Text"),
                                 ("fussnote_doppelt", "Fußnote doppelt mit anderem Text"),
                                 ("fussnote_unbenutzt", "Hinweis: Fußnote in keiner Tabelle verwendet"),
                                 ("pruefziffer_falsch", "Hinweis: Prüfziffer weicht ab"),
                                 ("code_doppelt", "Hinweis: Code in mehreren Tabellen")):
            if p.get(schluessel):
                print(f"  {text}: {', '.join(map(str, p[schluessel]))}")
        _kapitelpruefung(p)
        for b in p.get("fussnoten_ohne_trennung", []):
            print(f"  Hinweis: Hochzahlen ohne Trennung S. {b.get('seite', '')} {b['spalte']}: "
                  f"{'/'.join(b['gedruckt'])} gelesen als {', '.join(b['gelesen'])}")
        print(f"  Ergebnis: {'in Ordnung' if p['in_ordnung'] else 'PRÜFEN'} → {datei}")
        fehler += 0 if p["in_ordnung"] else 1
    return 1 if fehler else 0


def _historie(pdfs: list[str], ausgabe: str) -> int:
    import json
    from pathlib import Path

    from bdew_reader.historie import lies_historie

    ziel = Path(ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    fehler = 0
    for pdf in pdfs:
        ergebnis = lies_historie(pdf)
        datei = ziel / (Path(pdf).stem + "_Historie.json")
        datei.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
        d, p = ergebnis["dokument"], ergebnis["pruefung"]
        print(f"{Path(pdf).name}: Änderungshistorie"
              + (f" ab S. {d['beginn']}, {len(ergebnis['eintraege'])} Einträge" if d["beginn"] else ""))
        for b in p["befunde"]:
            print(f"  Befund: {b}")
        for h in p["hinweise"]:
            print(f"  Hinweis: {h}")
        print(f"  Ergebnis: {'in Ordnung' if p['in_ordnung'] else 'PRÜFEN'} → {datei}")
        fehler += 0 if p["in_ordnung"] else 1
    return 1 if fehler else 0


def _kapitelpruefung(p: dict) -> None:
    """Abweichungen zwischen Inhaltsverzeichnis und gefundenen Kapiteln ausgeben."""
    for k in p.get("kapitel_fehlt", []):
        print(f"  Kapitel des Inhaltsverzeichnisses nicht gefunden: {k['nummer']} {k['titel']} (S. {k['seite']})")
    for k in p.get("kapitel_seite_abweichend", []):
        print(f"  Hinweis: Kapitel {k['nummer']} steht auf S. {k['gefunden']}, "
              f"laut Inhaltsverzeichnis auf S. {k['inhalt']}")


def _lies_json(ordner: str, schema: str) -> list[tuple]:
    """(Pfad, Inhalt) der JSON-Dateien eines Ordners mit dem Schema (z. B. „bdew-reader/ahb/“).

    Liegen dort noch Ausgaben älterer Fassungen (frühere Läufe), gilt je Dokument nur die aktuellste.
    """
    import json
    from pathlib import Path

    from .fassungen import nur_aktuellste

    alle = [(f, json.loads(f.read_text(encoding="utf-8"))) for f in sorted(Path(ordner).glob("*.json"))]
    passend = [(f, d) for f, d in alle if isinstance(d, dict) and str(d.get("schema", "")).startswith(schema)]
    gewaehlt, uebergangen = nur_aktuellste([d["dokument"]["datei"] for _, d in passend])
    for name, grund in uebergangen:
        print(f"übergangen: {name} – {grund}")
    return [(f, d) for f, d in passend if d["dokument"]["datei"] in gewaehlt]


def _verweise(ahb_ordner: str, codelisten_ordner: str, ausgabe: str) -> int:
    import json
    from pathlib import Path

    from .ahb_codelisten import verknuepfe_ahb_codelisten

    ahbs = [d for _, d in _lies_json(ahb_ordner, "bdew-reader/ahb/")]
    codelisten = [d for _, d in _lies_json(codelisten_ordner, "bdew-reader/codeliste/")]
    if not ahbs or not codelisten:
        print(f"keine Eingaben: {len(ahbs)} AHB in {ahb_ordner}, {len(codelisten)} Codelisten in {codelisten_ordner}")
        return 2
    ergebnis = verknuepfe_ahb_codelisten(ahbs, codelisten)
    ziel = Path(ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    datei = ziel / "AHB_Codelisten.json"
    datei.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    n = ergebnis["anzahl"]
    print(f"{len(codelisten)} Codelisten, {n['ahb']} AHB, davon {n['ahb_mit_verweis']} mit Verweis auf eine Codeliste")
    for a in ergebnis["ahb"]:
        bezuege = [b for c in a["bedingungen"] for b in c["bezuege"]]
        print(f"  {a['datei']}: {len(a['bedingungen'])} Bedingungen, {sum(bool(b['codes']) for b in bezuege)} Bezüge "
              f"mit Codes, davon {sum(bool(b['codes']) and not b['offen'] for b in bezuege)} ohne offene Punkte")
    print(f"  Bezüge {n['bezuege']}, zugeordnet {n['zugeordnet']}, mit Codes {n['mit_codes']} "
          f"(ohne offene Punkte {n['mit_codes_ohne_offene_punkte']}), Fundstellen in Tabellenzeilen {n['zeilen']}")
    for a in ergebnis["ahb"]:
        for c in a["bedingungen"]:
            for b in c["bezuege"]:
                if je := b.get("codes_je_pruefi"):
                    zusatz = f", dazu {len(b['codes_ohne_pruefi'])} für alle" if b["codes_ohne_pruefi"] else ""
                    print(f"  je Prüfidentifikator {a['datei'].split('_AHB')[0]} [{c['nr']}]: "
                          + ", ".join(f"{p} {len(codes)}" for p, codes in je.items()) + zusatz)
    for x in ergebnis["befunde"]:
        print(f"  Befund {x['ahb']} [{x.get('bedingung', '–')}]: {x['text']}")
    for x in ergebnis["hinweise"]:
        print(f"  Hinweis {x['ahb']} [{x['bedingung']}]: {x['text']}")
    print(f"  Ergebnis: {'in Ordnung' if ergebnis['in_ordnung'] else 'PRÜFEN'} → {datei}")
    return 0 if ergebnis["in_ordnung"] else 1


def _edigen(args) -> int:
    import json
    from collections import Counter
    from pathlib import Path

    from . import ablage
    from .ebd_vorlage import uebernimm_ebd
    from .edigen import Export, ahb_dokument, ebd_datei, formatname, mig_datei
    from .vergleichsdaten import codelisten_datei, mig_dokument
    from .verknuepfung import ordne_mig_zu

    def datei(pfad: str | None, schema: str) -> dict | None:
        if not pfad:
            return None
        d = json.loads(Path(pfad).read_text(encoding="utf-8"))
        if not str(d.get("schema", "")).startswith(schema):
            raise SystemExit(f"{pfad}: erwartet Schema {schema}…, gefunden {d.get('schema')}")
        return d

    ebd, pid = datei(args.ebd, "bdew-reader/ebd/"), datei(args.pid, "bdew-reader/pid/")
    if args.pid_vorlage:
        if not (pid and ebd and args.ebd_vorlage):
            raise SystemExit("--pid-vorlage braucht --pid, --ebd und --ebd-vorlage")
        z = uebernimm_ebd(pid, datei(args.pid_vorlage, "bdew-reader/pid/"), ebd,
                          datei(args.ebd_vorlage, "bdew-reader/ebd/"))
        print(f"EBD je Prozessschritt aus der Vorlage: {z['uebernommen']} Schritte, {z['nicht_in_der_vorlage']} nicht in "
              f"der Vorlage, {z['ohne_sequenzdiagramm']} ohne Sequenzdiagramm")
        for x in z["schluessel_abweichend"]:
            print(f"  Hinweis: {x['pruefi']} Lfd. Nr. {x['lfd_nr']}: {x['schluessel']} in beiden EBD-Dokumenten verschieden, "
                  "nicht übernommen")
    elif pid and "code" in pid.get("spalten_fehlend", []):
        print(f"  Hinweis: Anwendungsübersicht {pid['dokument']['version']} nennt keine EBD je Prozessschritt "
              "(--pid-vorlage, --ebd-vorlage)")
    export = Export(ub=datei(args.ub, "bdew-reader/ub/"),
                    verweise=datei(args.verweise, "bdew-reader/verknuepfung-ahb-codelisten/"), ebd=ebd, pid=pid)
    ahbs = [d for _, d in _lies_json(args.ahb, "bdew-reader/ahb/")]
    migs = [d for _, d in _lies_json(args.mig, "bdew-reader/mig/")]
    service = datei(args.service, "bdew-reader/servicesegmente/")
    fv = args.formatstand
    ziel = Path(args.ausgabe) / fv

    def schreibe(ort: Path, d: dict) -> None:
        pfad = Path(args.ausgabe) / ort
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")

    geschrieben: set[str] = set()
    fehler = 0
    befunde: dict[tuple, list[str]] = {}
    for ahb in ahbs:
        name = ahb["dokument"]["datei"]
        faelle = [f for f in ahb["anwendungsfaelle"] if f.get("pruefi")]
        if not faelle:
            schreibe(ablage.ahb_dokument(fv, formatname(ahb["dokument"])), ahb_dokument(ahb))
            print(f"{name}: ohne Prüfidentifikatoren, {len(ahb['anwendungsfaelle'])} Anwendungsfälle in einer Datei")
            continue
        mig, grund = ordne_mig_zu(ahb, migs)
        if mig is None:
            print(f"{name}: kein MIG zugeordnet: {grund}")
            fehler += 1
            continue
        zaehler: Counter = Counter()
        for fall in faelle:
            d = export.pruefi_datei(ahb, mig, fall)
            schreibe(ablage.pruefi(fv, formatname(ahb["dokument"]), fall["pruefi"]), d)
            geschrieben.add(fall["pruefi"])
            zaehler["zeilen"] += len(d["lines"])
            zaehler["erlaubt"] += len(d["erlaubte_codes"])
            zaehler["antwort"] += len(d["antwortcodes"])
            zaehler["prozess"] += bool(d["prozessschritte"])
            for b in d["befunde"]:
                befunde.setdefault((name, *b.values()), []).append(fall["pruefi"])
        print(f"{name}: {len(faelle)} Prüfis, {zaehler['zeilen']} Zeilen, {zaehler['erlaubt']} Codelisten-Bezüge, "
              f"{zaehler['antwort']} EBD/Antwortcodelisten, {zaehler['prozess']} Prüfis mit Prozessschritten")
    for mig in migs:
        schreibe(ablage.mig(fv, formatname(mig["dokument"])), mig_datei(mig, service))
        schreibe(ablage.mig_dokument(fv, formatname(mig["dokument"])), mig_dokument(mig, service))
    if args.codelisten:
        schreibe(ablage.codelisten(fv), codelisten_datei([datei(c, "bdew-reader/codeliste/") for c in args.codelisten]))
    if ebd:
        schreibe(ablage.ebd(fv), ebd_datei(ebd))
    for (name, art, *rest), pruefis in befunde.items():
        zeile = f"{name}: {' '.join(str(x) for x in rest if x)} ({', '.join(pruefis[:6])}{' …' if len(pruefis) > 6 else ''})"
        if art == "schluessel_nicht_im_ebd_dokument":
            print(f"  Hinweis: Schlüssel nicht im EBD-Dokument – {zeile}")
        else:
            print(f"  Befund {art} – {zeile}")
            fehler += 1
    if service is None:
        print("  Hinweis: ohne --service fehlen UNA, UNB und UNZ in den MIG-Dateien (Ausnahme: MSCONS)")
    alt = sorted(f.stem for f in ziel.glob("**/ahb/*.json") if f.stem not in geschrieben)
    if alt:
        print(f"  Hinweis: im Zielordner liegen Dateien aus früheren Läufen: {', '.join(alt)}")
    print(f"  Ergebnis: {len(geschrieben)} Prüfis, {len(migs)} MIG, {'in Ordnung' if not fehler else 'PRÜFEN'} → {ziel}")
    return 1 if fehler else 0


def _ebd(pdfs: list[str], ahb_ordner: str | None, ausgabe: str) -> int:
    import json
    from pathlib import Path

    from bdew_reader.ebd import lies_ebd

    ziel = Path(ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    fehler = 0
    for pdf in pdfs:
        ergebnis = lies_ebd(pdf)
        datei = ziel / (Path(pdf).stem + ".json")
        datei.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
        d, p = ergebnis["dokument"], ergebnis["pruefung"]
        print(f"{Path(pdf).name}: Version {d['version']}, Stand {d['stand']}, {d['seiten']} Seiten")
        print(f"  EBD {p['ebd']} (mit Tabelle {p['ebd_mit_tabelle']}, nur Text {p['ebd_nur_text']}, "
              f"nur Codelisten {p['ebd_nur_codelisten']}), Prüfschritte {p['schritte']}, "
              f"Codelisten {p['codelisten']} mit {p['codelisten_eintraege']} Einträgen")
        for schluessel, text in (("ebd_ohne_tabelle", "Hinweis: EBD ohne Tabelle, Text und Codeliste"),
                                 ("codeliste_ohne_tabelle", "Hinweis: Codeliste ohne Tabelle"),
                                 ("ebd_doppelt", "EBD doppelt")):
            if p[schluessel]:
                print(f"  {text}: {', '.join(p[schluessel])}")
        for x in p["sprung_ohne_ziel"]:
            print(f"  Sprung ohne Ziel: {x['ebd']} Nr. {x['nr']} → {x['folge']}")
        for x in p["ebd_verweis_unbekannt"]:
            print(f"  Verweis auf unbekanntes EBD: {x}")
        for x in p["befunde"]:
            print(f"  Befund: {x}")
        if p["ruecksprung"]:
            print(f"  Hinweis: {len(p['ruecksprung'])} Rücksprünge (Schleifen je Position/Zeitraum)")
        if p["ende_ohne_code"]:
            print(f"  Hinweis: {len(p['ende_ohne_code'])} Ergebnisse ohne Folgeschritt und Code (Ende ohne Antwort)")
        for x in p["codeliste_mehrfach"]:
            print(f"  Hinweis: Codeliste {x['codeliste']} mehrfach ({', '.join(x['nummern'])}), "
                  f"{'gleich' if x['gleich'] else 'UNTERSCHIEDLICH'}")
        _kapitelpruefung(p)
        ok = p["in_ordnung"]
        print(f"  Ergebnis: {'in Ordnung' if ok else 'PRÜFEN'} → {datei}")
        if ahb_ordner:
            from .ebd_ahb import pruefe_ahb_gegen_ebd
            ahbs = [d for _, d in _lies_json(ahb_ordner, "bdew-reader/ahb/")]
            ab = pruefe_ahb_gegen_ebd(ergebnis, ahbs)
            datei_ab = ziel / (Path(pdf).stem + "_abgleich_AHB.json")
            datei_ab.write_text(json.dumps(ab, ensure_ascii=False, indent=1), encoding="utf-8")
            n = ab["anzahl"]
            print(f"  Abgleich mit {len(ahbs)} AHB: EBD in AHB {n['ebd_in_ahb']}, Codelisten in AHB {n['codelisten_in_ahb']}")
            for x in ab["ebd_fehlt"]:
                print(f"    EBD fehlt im Dokument: {x['ebd']} ({', '.join(x['ahb'])})")
            for x in ab["codeliste_fehlt"]:
                print(f"    Codeliste fehlt im Dokument: {x['codeliste']} ({', '.join(x['ahb'])})")
            print(f"  Abgleich: {'in Ordnung' if ab['in_ordnung'] else 'PRÜFEN'} → {datei_ab}")
            ok = ok and ab["in_ordnung"]
        fehler += 0 if ok else 1
    return 1 if fehler else 0


def _pid(pdf: str, ahb_ordner: str | None, ausgabe: str) -> int:
    import json
    from pathlib import Path

    from bdew_reader.pid import lies_pid

    ergebnis = lies_pid(pdf)
    ziel = Path(ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    datei = ziel / (Path(pdf).stem + ".json")
    datei.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    d, p = ergebnis["dokument"], ergebnis["pruefung"]
    print(f"{Path(pdf).name}: Version {d['version']}, Stand {d['stand']}, {d['seiten']} Seiten")
    print(f"  Prozessschritte {p['prozessschritte']}, Prüfidentifikatoren {p['pruefidentifikatoren']}, "
          f"Tupel {p['tupel']}, Objekteigenschaften {p['objekteigenschaften']}, "
          f"Erweiterte Zuordnungslogik {p['erweiterte_zuordnungslogik']}")
    for schluessel, text in (("lfd_nr_doppelt", "Lfd. Nr. doppelt"),
                             ("pruefi_nicht_fuenfstellig", "Prüfi nicht fünfstellig"),
                             ("tupel_ohne_eintrag", "Befund: Tupel ohne Eintrag in der Tupel-Übersicht"),
                             ("objekteigenschaft_ohne_eintrag", "Befund: Objekteigenschaft ohne Eintrag"),
                             ("erweiterte_zuordnung_ohne_eintrag", "Befund: Erweiterte Zuordnung ohne Eintrag")):
        if p[schluessel]:
            print(f"  {text}: {', '.join(map(str, p[schluessel]))}")
    for b in p["ueberdruckt"]:
        print(f"  Befund: Lfd. Nr. {b['lfd_nr']} S. {b['seite']} Spalte {b['feld']} überdruckt: "
              f"{' / '.join(b['texte'])}")
    ok = p["in_ordnung"]
    print(f"  Ergebnis: {'in Ordnung' if ok else 'PRÜFEN'} → {datei}")

    if ahb_ordner:
        from .pid_ahb import pruefe_pid_gegen_ahb
        ahbs = [d for _, d in _lies_json(ahb_ordner, "bdew-reader/ahb/")]
        abgleich = pruefe_pid_gegen_ahb(ergebnis, ahbs)
        datei_ab = ziel / (Path(pdf).stem + "_abgleich_AHB.json")
        datei_ab.write_text(json.dumps(abgleich, ensure_ascii=False, indent=1), encoding="utf-8")
        n = abgleich["anzahl"]
        print(f"  Abgleich mit {len(ahbs)} AHB: PID {n['pid']}, AHB {n['ahb']}, gemeinsam {n['gemeinsam']}")
        for e in abgleich["format_ohne_ahb"]:
            print(f"    ohne AHB (Format nicht übergeben): {e['pruefi']} ({', '.join(e['ahb'])})")
        for e in abgleich["nur_pid"]:
            print(f"    nur PID: {e['pruefi']} ({', '.join(e['ahb'])})")
        for e in abgleich["nur_ahb"]:
            print(f"    nur AHB: {e['pruefi']} ({', '.join(x['datei'] for x in e['ahb'])})")
        for e in abgleich["ahb_abweichend"]:
            print(f"    AHB abweichend: {e['pruefi']} PID {e['pid']} / AHB {e['ahb']}")
        print(f"  Abgleich: {'in Ordnung' if abgleich['in_ordnung'] else 'PRÜFEN'} → {datei_ab}")
        ok = ok and abgleich["in_ordnung"]
    return 0 if ok else 1


def _ub(pdf: str, ausgabe: str) -> int:
    import json
    from pathlib import Path

    from bdew_reader.ahb.ub import lies_ub_bedingungen

    ergebnis = lies_ub_bedingungen(pdf)
    ziel = Path(ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    datei = ziel / (Path(pdf).stem + "_UB.json")
    datei.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    d, p = ergebnis["dokument"], ergebnis["pruefung"]
    print(f"{Path(pdf).name}: Version {d['version']}, Stand {d['stand']}")
    for e in ergebnis["ub_bedingungen"]:
        print(f"  [{e['nr']}] S. {', '.join(map(str, e['seiten']))}: {e['darstellung']}")
        print(f"        Bedingungen: {', '.join(f'[{b['nr']}]' for b in e['bedingungen'])}")
    for b in p["befunde"]:
        print(f"  Befund: {b}")
    print(f"  Ergebnis: {'in Ordnung' if p['in_ordnung'] else 'PRÜFEN'} → {datei}")
    return 0 if p["in_ordnung"] else 1


def _verknuepfe(ahb_ordner: str, mig_ordner: str, ub_datei: str | None, ausgabe: str) -> int:
    import json
    from pathlib import Path

    from .verknuepfung import ordne_mig_zu, pruefe_ub, verknuepfe

    ahbs = _lies_json(ahb_ordner, "bdew-reader/ahb/")
    migs = [d for _, d in _lies_json(mig_ordner, "bdew-reader/mig/")]
    ub = json.loads(Path(ub_datei).read_text(encoding="utf-8")) if ub_datei else None
    ziel = Path(ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    fehler = 0
    for f, ahb in ahbs:
        mig, zuordnung = ordne_mig_zu(ahb, migs)
        print(f"{ahb['dokument']['datei']}")
        if mig is None:
            print(f"  kein MIG zugeordnet: {zuordnung}")
            fehler += 1
            continue
        bericht = verknuepfe(ahb, mig)
        bericht["zuordnung"] = zuordnung
        if ub is not None:
            bericht["ub"] = pruefe_ub(ahb, ub)
        datei = ziel / (f.stem + "__" + Path(mig["dokument"]["datei"]).stem + ".json")
        datei.write_text(json.dumps(bericht, ensure_ascii=False, indent=1), encoding="utf-8")
        z = bericht["zaehlung"]
        print(f"  MIG: {mig['dokument']['datei']} ({zuordnung})")
        print(f"  geprüft: {z['segmentgruppen']} Segmentgruppen, {z['segmente']} Segmente, "
              f"{z['datenelemente']} Datenelemente, {z['codes']} Codes")
        for b in bericht["befunde"]:
            stelle = " ".join(x for x in (b["nr"], b["segment"], b["de"], b["code"]) if x)
            faelle = ", ".join(b["anwendungsfaelle"][:5]) + (" …" if len(b["anwendungsfaelle"]) > 5 else "")
            print(f"  {b['art']}: {stelle} – {b['text']} (S. {', '.join(map(str, b['seiten'][:5]))}; {faelle})")
        if bericht["mig_segmente_ohne_anwendungsfall"]:
            print(f"  MIG-Segmente ohne Anwendungsfall: {', '.join(bericht['mig_segmente_ohne_anwendungsfall'])}")
        if ub is not None:
            for b in bericht["ub"]["befunde"]:
                print(f"  UB: {b}")
        ok = bericht["in_ordnung"] and (ub is None or bericht["ub"]["in_ordnung"])
        print(f"  Ergebnis: {'in Ordnung' if ok else 'PRÜFEN'} → {datei}")
        fehler += 0 if ok else 1
    return 1 if fehler else 0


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
