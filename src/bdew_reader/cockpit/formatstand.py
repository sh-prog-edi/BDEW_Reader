"""Alle Dokumente eines Formatstands in einem Zug lesen und für den EdifactGenerator ausgeben.

Welche Fassungen zusammengehören, legt ein Manifest fest (JSON, Pfade relativ zum Manifest):

    {"schema": "bdew-reader/manifest/1",
     "formatstaende": {
       "FV2610": {"dokumente": [
         {"art": "ahb", "datei": "FV2610/AHB_UTILMD_S2.2_12361.pdf",
          "name": "UTILMD_AHB_Strom_2_2_Fehlerkorrektur_20261119.pdf", "sha256": "…"}, …]},
       "FV2604": {"dokumente": […], "ebd_je_schritt_aus": "FV2610"}}}

``art``: ahb, mig, codeliste (beliebig viele), af (genau eines), ebd, pid (höchstens eines).
``name`` (optional) ist der Dokumentname, unter dem gelesen wird – die Leser entnehmen ihm Format,
Sparte und Fassung. ``sha256`` (optional) wird vor dem Lesen geprüft. ``ebd_je_schritt_aus`` nennt
den Formatstand, aus dem das EBD je Prozessschritt kommt, wenn die eigene Anwendungsübersicht es
nicht führt (Version 3.3).

Ein Dokument, das in mehreren Formatständen gilt, wird nur einmal gelesen. Jedes Dokument liest ein
eigener Prozess mit Zeit- und Speichergrenze. „Nicht lesbar“ ist auch ein Dokument, das die Grenzen
überschreitet oder in dem der Leser nichts findet (leere Seiten, unbekannter Aufbau).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import multiprocessing
import re
import shutil
import time
from multiprocessing.connection import Connection, wait
from pathlib import Path

SCHEMA = "bdew-reader/manifest/1"
SCHEMA_BERICHT = "bdew-reader/bericht-formatstand/1"
SCHEMA_AENDERUNGEN = "bdew-reader/edigen-aenderungen/1"
HISTORIE = "historie"            # Unterordner je Dokument, getrennt von der JSON des Lesers
EINZELN = {"af": (1, 1), "ebd": (0, 1), "pid": (0, 1)}
ARTEN = {"ahb", "mig", "codeliste", *EINZELN}
#: Grenzen je Dokument. Das größte (UTILMD AHB Strom, über 1.000 Seiten) braucht wenige Minuten und unter 500 MB
ZEITLIMIT = 20                   # Minuten
SPEICHER = 3072                  # MB, nur unter Linux
#: Was ein Dokument der Art mindestens enthält: Dateiendung, Feld der JSON, Bezeichnung
INHALT = {"ahb": (("", "anwendungsfaelle", "Anwendungsfälle"),), "mig": (("", "segmente", "Segmente"),),
          "codeliste": (("", "tabellen", "Tabellen"),), "ebd": (("", "ebd", "EBD"),),
          "pid": (("", "prozessschritte", "Prozessschritte"),),
          "af": (("_UB", "ub_bedingungen", "übergreifenden Bedingungen"), ("_Servicesegmente", "segmente", "Service-Segmente"))}


class ManifestFehler(ValueError):
    pass


def lies_manifest(pfad: str | Path) -> dict[str, dict]:
    """Geprüftes Manifest: Formatstand → {"dokumente": […mit absoluter "datei" und "name"], "ebd_je_schritt_aus"}."""
    pfad = Path(pfad)
    try:
        roh = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ManifestFehler(f"{pfad}: nicht lesbar ({e})") from None
    if roh.get("schema") != SCHEMA:
        raise ManifestFehler(f"{pfad}: Schema {SCHEMA} erwartet, gefunden {roh.get('schema')}")
    fehler: list[str] = []
    ergebnis: dict[str, dict] = {}
    staende = roh.get("formatstaende") or {}
    for fv, stand in staende.items():
        if not re.fullmatch(r"[A-Za-z0-9_-]+", fv):
            fehler.append(f"Formatstand {fv!r}: als Ordnername nicht erlaubt")
            continue
        dokumente, namen = [], set()
        for d in stand.get("dokumente", []):
            name = d.get("name") or Path(d.get("datei", "")).name
            if d.get("art") not in ARTEN:
                fehler.append(f"{fv}: {name}: unbekannte Art {d.get('art')!r}")
            if not d.get("datei") or Path(name).name != name or not name.lower().endswith(".pdf"):
                fehler.append(f"{fv}: {name!r}: PDF mit einfachem Dateinamen erwartet")
            elif not (pfad.parent / d["datei"]).is_file():
                fehler.append(f"{fv}: {d['datei']} fehlt")
            if name in namen:
                fehler.append(f"{fv}: {name} doppelt")
            namen.add(name)
            dokumente.append({"art": d.get("art"), "name": name, "sha256": d.get("sha256"),
                              "datei": pfad.parent / d.get("datei", "")})
        for art, (mindestens, hoechstens) in EINZELN.items():
            n = sum(d["art"] == art for d in dokumente)
            if not mindestens <= n <= hoechstens:
                fehler.append(f"{fv}: {n} Dokumente der Art {art}, erwartet "
                              + (str(hoechstens) if mindestens == hoechstens else f"höchstens {hoechstens}"))
        for art in ("ahb", "mig"):
            if not any(d["art"] == art for d in dokumente):
                fehler.append(f"{fv}: kein Dokument der Art {art}")
        vorlage = stand.get("ebd_je_schritt_aus")
        if vorlage and vorlage not in staende:
            fehler.append(f"{fv}: ebd_je_schritt_aus nennt unbekannten Formatstand {vorlage!r}")
        ergebnis[fv] = {"dokumente": dokumente, "ebd_je_schritt_aus": vorlage}
    if not ergebnis:
        fehler.append("kein Formatstand angegeben")
    if fehler:
        raise ManifestFehler(f"{pfad}:\n  " + "\n  ".join(fehler))
    return ergebnis


def _sha256(pfad: Path) -> str:
    with pfad.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def ohne_inhalt(art: str, ordner: Path) -> list[str]:
    """Bezeichnungen der Angaben, die der Leser in einem Dokument dieser Art gar nicht gefunden hat."""
    fehlt = []
    for endung, feld, name in INHALT[art]:
        inhalt = json.loads(_json(ordner, endung).read_text(encoding="utf-8"))[feld]
        if feld in ("anwendungsfaelle", "tabellen"):             # Überschriften allein sind kein Inhalt
            inhalt = [z for x in inhalt for z in x["zeilen"]]
        if not inhalt:
            fehlt.append(name)
    return fehlt


def _lies(art: str, pdf: str, ziel: str) -> tuple[int, str]:
    """Ein Dokument lesen (läuft in einem eigenen Prozess). (0 in Ordnung, 1 Befunde, 2 nicht lesbar; Ausgabe)."""
    from . import __main__ as cockpit

    ausgabe = io.StringIO()
    with contextlib.redirect_stdout(ausgabe):
        try:
            if art == "ahb":
                code = cockpit._ahb([pdf], ziel)
            elif art == "mig":
                code = cockpit._mig([pdf], ziel)
            elif art == "codeliste":
                code = cockpit._codelisten([pdf], ziel)
            elif art == "ebd":
                code = cockpit._ebd([pdf], None, ziel)
            elif art == "pid":
                code = cockpit._pid(pdf, None, ziel)
            else:
                code = max(cockpit._ub(pdf, ziel), cockpit._service(pdf, ziel))
            if fehlt := ohne_inhalt(art, Path(ziel)):
                print(f"{Path(pdf).name}: nicht lesbar (keine {', keine '.join(fehlt)} gefunden)")
                code = 2
        except Exception as e:  # noqa: BLE001 – ein unlesbares Dokument soll die übrigen nicht aufhalten
            print(f"{Path(pdf).name}: nicht lesbar ({type(e).__name__}: {e})")
            code = 2
        if code < 2:
            try:
                code = max(code, cockpit._historie([pdf], str(Path(ziel) / HISTORIE)))
            except Exception as e:  # noqa: BLE001 – die Änd-IDs sind Beiwerk; ohne sie bleibt der Rest brauchbar
                print(f"  Befund: Änderungshistorie nicht lesbar ({type(e).__name__}: {e})")
                code = 1
    return code, ausgabe.getvalue()


def _prozess(verbindung: Connection, speicher: int, *auftrag: str) -> None:
    """Rumpf des Leseprozesses: Grenze setzen, lesen, (Code, Ausgabe) zurückgeben."""
    if speicher:
        try:
            import resource
            resource.setrlimit(resource.RLIMIT_AS, (speicher << 20, speicher << 20))
        except (ImportError, ValueError, OSError):               # Windows kennt die Grenze nicht
            pass
    verbindung.send(_lies(*auftrag))
    verbindung.close()


def lies_parallel(auftraege: list[tuple[str, str, str]], jobs: int, zeitlimit: float = ZEITLIMIT, speicher: int = SPEICHER,
                  fertig=lambda nr, code, ausgabe: None, rumpf=_prozess) -> None:
    """Aufträge (Art, PDF, Ordner) in je einem Prozess lesen, höchstens ``jobs`` zugleich. ``fertig`` erhält
    die Ergebnisse in der Reihenfolge der Aufträge. Ein Prozess, der abbricht oder ``zeitlimit`` (Minuten)
    überschreitet, macht nur sein Dokument „nicht lesbar“."""
    offen, laufend, ergebnis, naechstes = list(enumerate(auftraege)), {}, {}, 0
    try:
        while offen or laufend:
            while offen and len(laufend) < jobs:
                nr, auftrag = offen.pop(0)
                hier, dort = multiprocessing.Pipe(duplex=False)
                p = multiprocessing.Process(target=rumpf, args=(dort, speicher, *auftrag))
                p.start()
                dort.close()                                     # sonst bleibt ein Abbruch unbemerkt
                laufend[hier] = (nr, p, time.monotonic() + zeitlimit * 60)
            rest = min(ende for _, _, ende in laufend.values()) - time.monotonic()
            bereit = wait(list(laufend), timeout=max(0.0, rest))
            for hier, (nr, p, ende) in list(laufend.items()):
                name = Path(auftraege[nr][1]).name
                if hier in bereit:
                    try:
                        ergebnis[nr] = hier.recv()
                    except EOFError:
                        p.join()
                        ergebnis[nr] = 2, f"{name}: nicht lesbar (Leseprozess abgebrochen, Exit {p.exitcode})\n"
                elif time.monotonic() >= ende:
                    p.kill()
                    ergebnis[nr] = 2, f"{name}: nicht lesbar (nach {zeitlimit:g} Minuten abgebrochen)\n"
                else:
                    continue
                p.join()
                hier.close()
                del laufend[hier]
            while naechstes in ergebnis:
                fertig(naechstes, *ergebnis.pop(naechstes))
                naechstes += 1
    finally:
        for _, p, _ in laufend.values():
            p.kill()


def lies_dokumente(manifest: dict[str, dict], arbeit: Path, jobs: int, zeitlimit: float = ZEITLIMIT,
                   speicher: int = SPEICHER) -> dict[tuple[str, str, str], dict]:
    """Jedes Dokument einmal lesen. Schlüssel (Art, Name, Prüfsumme) → {"code", "ausgabe", "ordner"}."""
    auftraege: dict[tuple[str, str, str], Path] = {}
    for fv, stand in manifest.items():
        for d in stand["dokumente"]:
            summe = _sha256(d["datei"])
            if d["sha256"] and d["sha256"] != summe:
                raise ManifestFehler(f"{fv}: {d['name']}: Prüfsumme weicht vom Manifest ab")
            d["schluessel"] = (d["art"], d["name"], summe)
            auftraege[d["schluessel"]] = d["datei"]
    # große Dokumente zuerst: sie bestimmen die Dauer
    reihenfolge = sorted(auftraege, key=lambda k: -auftraege[k].stat().st_size)
    ergebnis: dict[tuple[str, str, str], dict] = {}
    laeufe = []
    for k in reihenfolge:
        art, name, summe = k
        ordner = arbeit / "gelesen" / f"{art}-{summe[:16]}"
        shutil.rmtree(ordner, ignore_errors=True)
        ordner.mkdir(parents=True)
        pdf = ordner / name                                      # unter dem Dokumentnamen lesen
        shutil.copyfile(auftraege[k], pdf)
        laeufe.append((art, str(pdf), str(ordner)))

    def fertig(nr: int, code: int, ausgabe: str) -> None:
        Path(laeufe[nr][1]).unlink()
        print(ausgabe, end="", flush=True)
        ergebnis[reihenfolge[nr]] = {"code": code, "ausgabe": ausgabe, "ordner": Path(laeufe[nr][2])}

    lies_parallel(laeufe, jobs, zeitlimit, speicher, fertig)
    return ergebnis


def _json(ordner: Path, endung: str = "") -> Path:
    treffer = [p for p in sorted(ordner.glob("*.json")) if p.stem.endswith(endung)]
    if len(treffer) != 1:
        raise RuntimeError(f"{ordner}: eine Datei *{endung}.json erwartet, gefunden {len(treffer)}")
    return treffer[0]


def aenderungen(dokumente: list[dict], gelesen: dict) -> dict:
    """Änderungshistorien aller Dokumente eines Formatstands; ``name`` und ``sha256`` wie im Manifest."""
    eintraege = []
    for d in dokumente:
        datei = next((gelesen[d["schluessel"]]["ordner"] / HISTORIE).glob("*.json"), None)
        eintraege.append({"art": d["art"], "name": d["name"], "sha256": d["schluessel"][2],
                          "eintraege": json.loads(datei.read_text(encoding="utf-8"))["eintraege"] if datei else []})
    return {"schema": SCHEMA_AENDERUNGEN, "dokumente": eintraege}


def baue_formatstand(fv: str, manifest: dict[str, dict], gelesen: dict, arbeit: Path, ausgabe: Path) -> dict:
    """Ein Formatstand aus den gelesenen Dokumenten: Abgleiche und Ausgabe für den EdifactGenerator."""
    from . import __main__ as cockpit
    from . import ablage
    from .ebd_ahb import pruefe_ahb_gegen_ebd
    from .pid_ahb import pruefe_pid_gegen_ahb

    basis = arbeit / fv
    shutil.rmtree(basis, ignore_errors=True)
    je_art: dict[str, list[Path]] = {}
    for art in ("ahb", "mig", "codeliste"):
        (basis / art).mkdir(parents=True)
    for d in manifest[fv]["dokumente"]:
        ordner = gelesen[d["schluessel"]]["ordner"]
        if d["art"] in ("ahb", "mig", "codeliste"):
            ziel = basis / d["art"] / _json(ordner).name
            shutil.copyfile(_json(ordner), ziel)
            je_art.setdefault(d["art"], []).append(ziel)
        else:
            je_art[d["art"]] = [ordner]

    def einzeln(art: str, stand: str = fv) -> str | None:
        d = next((d for d in manifest[stand]["dokumente"] if d["art"] == art), None)
        return str(_json(gelesen[d["schluessel"]]["ordner"])) if d else None

    befunde: list[str] = []
    ahbs = [json.loads(p.read_text(encoding="utf-8")) for p in je_art["ahb"]]
    pid, ebd = einzeln("pid"), einzeln("ebd")
    if pid:
        a = pruefe_pid_gegen_ahb(json.loads(Path(pid).read_text(encoding="utf-8")), ahbs)
        befunde += [f"Prüfidentifikator {e['pruefi']} nur im AHB, nicht in der Anwendungsübersicht" for e in a["nur_ahb"]]
        befunde += [f"Prüfidentifikator {e['pruefi']} ({', '.join(e['ahb'])}) laut Anwendungsübersicht, aber in keinem AHB"
                    for e in a["nur_pid"]]
        befunde += [f"Prüfidentifikator {e['pruefi']} im AHB {'/'.join(e['ahb'])}, laut Anwendungsübersicht "
                    f"{'/'.join(e['pid'])}" for e in a["ahb_abweichend"]]
    if ebd:
        a = pruefe_ahb_gegen_ebd(json.loads(Path(ebd).read_text(encoding="utf-8")), ahbs)
        befunde += [f"{e.get('ebd') or e['codeliste']} fehlt im EBD-Dokument ({', '.join(e['ahb'])})"
                    for e in a["ebd_fehlt"] + a["codeliste_fehlt"]]
    for b in befunde:
        print(f"  Befund {fv}: {b}")

    verweise = None
    if je_art.get("codeliste"):
        if cockpit._verweise(str(basis / "ahb"), str(basis / "codeliste"), str(basis / "verweise")):
            befunde.append("Verweise der AHB auf Codelisten nicht vollständig zugeordnet")
        verweise = str(basis / "verweise" / "AHB_Codelisten.json")
    af = je_art["af"][0]
    vorlage = manifest[fv]["ebd_je_schritt_aus"]
    code = cockpit._edigen(argparse.Namespace(
        ahb=str(basis / "ahb"), mig=str(basis / "mig"), ub=str(_json(af, "_UB")), service=str(_json(af, "_Servicesegmente")),
        codelisten=[str(p) for p in je_art.get("codeliste", [])], verweise=verweise, ebd=ebd, pid=pid,
        pid_vorlage=einzeln("pid", vorlage) if vorlage and pid and ebd else None,
        ebd_vorlage=einzeln("ebd", vorlage) if vorlage and pid and ebd else None,
        formatstand=fv, ausgabe=str(basis / "edigen")))
    if code:
        befunde.append("Ausgabe für den EdifactGenerator mit Befunden (siehe Protokoll)")
    if pid:                                          # wie gelesen, ohne die aus der Vorlage übernommenen EBD
        shutil.copyfile(pid, basis / "edigen" / ablage.anwendungsuebersicht(fv))
    datei = basis / "edigen" / ablage.aenderungen(fv)
    datei.write_text(json.dumps(aenderungen(manifest[fv]["dokumente"], gelesen), ensure_ascii=False, indent=1), encoding="utf-8")
    uebernimm(basis / "edigen", ausgabe, fv)
    return {"befunde": befunde, "pruefis": len(list((basis / "edigen" / fv).glob("**/ahb/*.json")))}


def uebernimm(quelle: Path, ausgabe: Path, fv: str) -> None:
    """Fertige Ausgabe in den Zielordner legen. Dateien früherer Läufe, die es nicht mehr gibt, entfallen –
    aber nur solche, die aus den PDF stammen (``meta.layout``); fremde Dateien bleiben liegen."""
    for datei in sorted((ausgabe / fv).glob("**/ahb/*.json")):
        if not (quelle / datei.relative_to(ausgabe)).exists():
            meta = json.loads(datei.read_text(encoding="utf-8")).get("meta") or {}
            if meta.get("layout") == "pdf":
                datei.unlink()
    for name in ("mig.json", "mig_dokument.json", "ahb_dokument.json", "anwendungsuebersicht.json"):
        for datei in (ausgabe / fv).rglob(name):
            datei.unlink()
    for datei in sorted(quelle.rglob("*.json")):
        ziel = ausgabe / datei.relative_to(quelle)
        ziel.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(datei, ziel)


def lauf(manifest_datei: str, ausgabe: str, arbeit: str, jobs: int, bericht_datei: str | None = None,
         zeitlimit: float = ZEITLIMIT, speicher: int = SPEICHER) -> int:
    """0 in Ordnung, 1 Befunde (Ausgabe geschrieben), 2 Fehler (Ausgabe unverändert)."""
    try:
        manifest = lies_manifest(manifest_datei)
        gelesen = lies_dokumente(manifest, Path(arbeit), jobs, zeitlimit, speicher)
    except ManifestFehler as e:
        print(f"Manifest: {e}")
        return 2
    dokumente = []
    for fv, stand in manifest.items():
        for d in stand["dokumente"]:
            g = gelesen[d["schluessel"]]
            zeilen = [z.strip() for z in g["ausgabe"].splitlines()]
            if g["code"] < 2:                        # erste Zeile nennt nur Datei und Umfang
                zeilen = [z for z in zeilen[1:] if not re.match(r"Hinweis|Ergebnis|\S+\.pdf: Änderungshistorie", z)]
            dokumente.append({"formatstand": fv, "art": d["art"], "name": d["name"],
                              "ergebnis": ("in Ordnung", "Befunde", "nicht lesbar")[g["code"]],
                              "befunde": zeilen if g["code"] else []})
    bericht = {"schema": SCHEMA_BERICHT, "dokumente": dokumente, "formatstaende": {}}
    unlesbar = sorted({d["name"] for d in dokumente if d["ergebnis"] == "nicht lesbar"})
    if not unlesbar:
        for fv in manifest:
            print(f"\n=== {fv}")
            bericht["formatstaende"][fv] = baue_formatstand(fv, manifest, gelesen, Path(arbeit), Path(ausgabe))
    if bericht_datei:
        Path(bericht_datei).parent.mkdir(parents=True, exist_ok=True)
        Path(bericht_datei).write_text(json.dumps(bericht, ensure_ascii=False, indent=1), encoding="utf-8")
    if unlesbar:
        print(f"\nErgebnis: FEHLER, nicht lesbar: {', '.join(unlesbar)}; Ausgabe unverändert")
        return 2
    mit_befund = sorted({d["name"] for d in dokumente if d["ergebnis"] == "Befunde"})
    n = sum(len(s["befunde"]) for s in bericht["formatstaende"].values())
    print(f"\nErgebnis: {len(gelesen)} Dokumente gelesen, "
          + ", ".join(f"{fv} {s['pruefis']} Prüfis" for fv, s in bericht["formatstaende"].items())
          + (f"; PRÜFEN: {', '.join(mit_befund)}" if mit_befund else "") + (f"; {n} Befunde beim Abgleich" if n else "")
          + f" → {ausgabe}")
    return 1 if mit_befund or n else 0
