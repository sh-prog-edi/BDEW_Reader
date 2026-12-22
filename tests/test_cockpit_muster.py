"""Muster in Pfadangaben (PowerShell löst „*.pdf“ nicht auf)."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.cockpit.__main__ import _muster_aufloesen  # noqa: E402


class TestMuster(unittest.TestCase):
    def test_muster(self):
        with tempfile.TemporaryDirectory() as d:
            for n in ("a.pdf", "b.pdf", "c.txt"):
                (Path(d) / n).write_text("x")
            pfade = _muster_aufloesen([str(Path(d) / "*.pdf"), "fest.pdf"])
            self.assertEqual([Path(p).name for p in pfade], ["a.pdf", "b.pdf", "fest.pdf"])


if __name__ == "__main__":
    unittest.main()
