"""Leser für „Entscheidungsbaum-Diagramme und Codelisten für die Antwortnachrichten“ (PDF) → JSON.

Darf nur ``bdew_reader.kern`` importieren.
"""

from .leser import SCHEMA, lies_ebd

__all__ = ["SCHEMA", "lies_ebd"]
