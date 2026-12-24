"""Statusausdrücke der Prüfi-Spalten als Baum.

Eine Zelle enthält einen oder mehrere AHB-Status (Muss, Soll, Kann) bzw.
Operanden (X), jeweils optional gefolgt von einem Ausdruck aus Bedingungen:

    Muss [1] ∧ ([2] ∨ [3])        X [931] [494]        Soll [9P0..1]

Regeln nach den Allgemeinen Festlegungen (Kap. 6.4.6, 6.9):

- Operatoren ∧ (UND), ∨ (ODER), ⊻ (XODER). Eine Rangfolge ist **nicht**
  festgelegt; bei unterschiedlichen Operatoren ist die Gewichtung durch runde
  Klammern vorgegeben. Ketten mit gemischten Operatoren ohne Klammern werden
  daher nicht aufgelöst, sondern als Knoten ``gemischt`` mit Befund geliefert.
  Ausnahme: Ist das ungeklammerte Glied ein Hinweis (500–899), gilt er für den
  ganzen übrigen Ausdruck (Lesart A); der Hinweis ist nicht Teil der
  Voraussetzung (AF 6.4.6), die Voraussetzung bleibt also eindeutig.
- Zwischen Formatbedingungen und nachfolgenden Voraussetzungen steht **kein**
  Operator („[931] ∧ [932] [490]“). Solche Folgen werden als Knoten ``folge``
  abgebildet; die Auslegung (Format gilt, wenn die Voraussetzung erfüllt ist)
  bleibt dem Verwender.
- Operanden: Bedingung ``[n]``, Paket ``[nPx..y]`` (auch ``[nP]``),
  übergreifende Bedingung ``[UBn]``.

Knoten (JSON):
    {"bedingung": 931}   {"paket": 9, "min": 0, "max": 1}   {"paket": 2, "min": 0, "max": "n"}   {"ub": 1}
    {"und": [...]}   {"oder": [...]}   {"xoder": [...]}   {"folge": [...]}
    {"gemischt": [...], "operatoren": ["∧", "∨"]}
"""

from __future__ import annotations

import re

# AHB-Status (Segmentgruppe, Segment) und Operanden (Datenelement, Code; AF 6.3:
# M, S, K = Muss, Soll, Kann, wenn die Nutzung vom Status des Segments abweicht)
STATUS = ("Muss", "Soll", "Kann", "X", "M", "S", "K")
OPERATOREN = {"∧": "und", "∨": "oder", "⊻": "xoder"}

_KLAMMER_INNEN = re.compile(r"\[([^\[\]]*)\]")
_TOKEN = re.compile(r"\[[^\[\]]*\]|[∧∨⊻()]|[^\s\[\]∧∨⊻()]+")
_BEDINGUNG = re.compile(r"^\[(\d+)\]$")
_PAKET = re.compile(r"^\[(\d+)P(?:(\d+)\.\.(\d+|n))?\]$")
_UB = re.compile(r"^\[UB(\d+)\]$")


class Ausdrucksfehler(ValueError):
    pass


def zerlege(text: str) -> list[str]:
    """Token einer Zelle; Leerzeichen innerhalb eckiger Klammern (Umbruch) entfernt."""
    text = _KLAMMER_INNEN.sub(lambda m: "[" + re.sub(r"\s+", "", m.group(1)) + "]", text)
    return _TOKEN.findall(text)


# Im Dokument steht vereinzelt der Buchstabe „V“ statt ∨ (INVOIC S. 52)
_ERSATZ_OPERATOR = {"V": "∨"}
# … und ein kleines „x“ statt des Operanden X (PARTIN S. 80)
# … oder „Mus“ statt „Muss“ (REQOTE 1.1 S. 30)
_ERSATZ_STATUS = {"x": "X", "Mus": "Muss"}


def _operand(token: str) -> dict | None:
    m = _BEDINGUNG.match(token)
    if m:
        return {"bedingung": int(m.group(1))}
    m = _PAKET.match(token)
    if m:
        d = {"paket": int(m.group(1))}
        if m.group(2) is not None:
            # Obergrenze „n“ = unbegrenzt (UTILMD Strom: [2P0..n])
            d["min"] = int(m.group(2))
            d["max"] = "n" if m.group(3) == "n" else int(m.group(3))
        return d
    m = _UB.match(token)
    if m:
        return {"ub": int(m.group(1))}
    return None


class _Parser:
    def __init__(self, token: list[str]) -> None:
        self.t = token
        self.i = 0
        self.befunde: list[str] = []

    def _naechstes(self) -> str | None:
        return self.t[self.i] if self.i < len(self.t) else None

    def _beginnt_operand(self) -> bool:
        n = self._naechstes()
        return n is not None and (n == "(" or _operand(n) is not None)

    def ausdruck(self) -> dict:
        teile = [self.kette()]
        while self._beginnt_operand():          # Folge ohne Operator
            teile.append(self.kette())
        return teile[0] if len(teile) == 1 else {"folge": teile}

    def kette(self) -> dict:
        teile = [self.atom()]
        ops: list[str] = []
        while self._naechstes() in OPERATOREN:
            ops.append(self.t[self.i])
            self.i += 1
            teile.append(self.atom())
        if not ops:
            return teile[0]
        if len(set(ops)) == 1:
            return {OPERATOREN[ops[0]]: _flach(OPERATOREN[ops[0]], teile)}
        aufgeloest = self._hinweise_lesart_a(teile, ops)
        if aufgeloest is not None:
            return aufgeloest
        self.befunde.append("unterschiedliche Operatoren ohne Klammern: " + " ".join(ops))
        return {"gemischt": teile, "operatoren": ops}

    def _hinweise_lesart_a(self, teile: list[dict], ops: list[str]) -> dict | None:
        """Hinweis mit ∧ ohne Klammer in einer Kette mit ⊻/∨ (z. B. „[522] ∧ ([2] ∧ [18]) ⊻ [19]“).

        Ein Hinweis ist nicht Teil der Voraussetzung (AF 6.4.6); seine Zuordnung ist nach
        Festlegung (Lesart A, 22.12.2026) der ganze übrige Ausdruck:
        ``{"und": [Hinweis, Rest]}``. Bleiben danach gemischte Operatoren, ist nichts aufgelöst.
        """
        teile, ops = list(teile), list(ops)
        hinweise: list[tuple[int, dict]] = []
        i = 0
        while i < len(teile) and len(teile) > 1:
            links = ops[i - 1] if i > 0 else None
            rechts = ops[i] if i < len(ops) else None
            if _nur_hinweise(teile[i]) and "∧" in (links, rechts):
                hinweise.append((i, teile.pop(i)))
                ops.pop(i - 1 if links == "∧" else i)
                continue
            i += 1
        if not hinweise or len(set(ops)) > 1:
            return None
        rest = teile[0] if not ops else {OPERATOREN[ops[0]]: _flach(OPERATOREN[ops[0]], teile)}
        vorne = [h for k, h in hinweise if k == 0]
        hinten = [h for k, h in hinweise if k != 0]
        nummern = ", ".join(_hinweistext(h) for _, h in hinweise)
        self.befunde.append(f"Hinweis {nummern} ohne Klammer – Lesart A: gilt für den ganzen Ausdruck")
        return {"und": _flach("und", vorne + [rest] + hinten)}

    def atom(self) -> dict:
        n = self._naechstes()
        if n is None:
            raise Ausdrucksfehler("Operand fehlt am Ende")
        if n == "(":
            self.i += 1
            inner = self.ausdruck()
            if self._naechstes() != ")":
                raise Ausdrucksfehler("schließende Klammer fehlt")
            self.i += 1
            return inner
        op = _operand(n)
        if op is None:
            raise Ausdrucksfehler(f"unerwartetes Zeichen „{n}“")
        self.i += 1
        return op


def _ist_hinweis(knoten: dict) -> bool:
    return 500 <= knoten.get("bedingung", -1) <= 899


def _nur_hinweise(knoten: dict) -> bool:
    """Bedingung 500–899 oder ein Ausdruck, der nur aus solchen besteht."""
    ops = list(operanden(knoten))
    return bool(ops) and all(_ist_hinweis(o) for o in ops)


def _hinweistext(knoten: dict) -> str:
    return "/".join(f"[{o['bedingung']}]" for o in operanden(knoten))


def _flach(art: str, teile: list[dict]) -> list[dict]:
    """[1] ∧ ([2] ∧ [3]) → und[1, 2, 3]"""
    ergebnis = []
    for t in teile:
        if len(t) == 1 and art in t:
            ergebnis.extend(t[art])
        else:
            ergebnis.append(t)
    return ergebnis


def parse_zelle(text: str) -> dict:
    """Zelle → {"text", "teile": [{"status", "ausdruck"?}], "befunde"?}.

    Ein Teil beginnt mit einem Status (Muss, Soll, Kann, X); der Ausdruck reicht
    bis zum nächsten Status. Fehler werden als Befund gemeldet, der Text bleibt
    erhalten.
    """
    ergebnis: dict = {"text": text, "teile": []}
    befunde: list[str] = []
    token = zerlege(text)
    # in Teile je Status schneiden
    gruppen: list[tuple[str, list[str]]] = []
    for k, tok in enumerate(token):
        if tok in _ERSATZ_OPERATOR and 0 < k < len(token) - 1:
            befunde.append(f"„{tok}“ als {_ERSATZ_OPERATOR[tok]} gelesen")
            tok = _ERSATZ_OPERATOR[tok]
        if tok in _ERSATZ_STATUS:
            befunde.append(f"„{tok}“ als {_ERSATZ_STATUS[tok]} gelesen")
            tok = _ERSATZ_STATUS[tok]
        if tok in STATUS:
            gruppen.append((tok, []))
        elif gruppen:
            gruppen[-1][1].append(tok)
        else:
            gruppen.append(("", [tok]))
    for status, rest in gruppen:
        teil: dict = {"status": status} if status else {}
        if not status:
            befunde.append("Ausdruck ohne Status")
        if rest:
            p = _Parser(rest)
            try:
                teil["ausdruck"] = p.ausdruck()
                if p.i < len(rest):
                    raise Ausdrucksfehler(f"unerwartetes Zeichen „{rest[p.i]}“")
            except Ausdrucksfehler as e:
                teil.pop("ausdruck", None)
                befunde.append(f"nicht lesbar ({e}): {' '.join(rest)}")
            befunde.extend(p.befunde)
        ergebnis["teile"].append(teil)
    if befunde:
        ergebnis["befunde"] = befunde
    return ergebnis


def parse_ausdruck(text: str) -> tuple[dict | None, list[str]]:
    """Ausdruck ohne Status (z. B. Darstellung einer übergreifenden Bedingung) → (Baum, Befunde)."""
    token = zerlege(text)
    if not token:
        return None, []
    p = _Parser(token)
    try:
        baum = p.ausdruck()
        if p.i < len(token):
            raise Ausdrucksfehler(f"unerwartetes Zeichen „{token[p.i]}“")
    except Ausdrucksfehler as e:
        return None, [f"nicht lesbar ({e}): {text}"]
    return baum, p.befunde


def operanden(knoten: dict):
    """Alle Operanden eines Baums (für Prüfungen)."""
    if not knoten:
        return
    if any(k in knoten for k in ("bedingung", "paket", "ub")):
        yield knoten
        return
    for k, v in knoten.items():
        if isinstance(v, list):
            for t in v:
                if isinstance(t, dict):
                    yield from operanden(t)
