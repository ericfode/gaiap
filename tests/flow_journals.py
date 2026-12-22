"""Write small journals by hand, one line per move, for tests/flow.py."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples" / "flow"))

from world import HOUR, policy, purpose, text

DIMS = ("place", "item", "lot", "purpose", "actor", "party")
KINDS = ("observed", "agreed", "allocated", "estimated", "asserted", "unexplained")


def dims(words):
    pairs = dict(word.split("=") for word in words)
    assert set(pairs) <= set(DIMS), words
    return {key: None if value == "-" else value for key, value in pairs.items()}


def move(line):
    left, right = (side.split() for side in line.split(" > "))
    unit, amount, source, *near = left
    target, *rest = right
    basis = next((word for word in rest if word in KINDS), "observed")
    clears = next((word.split("=", 1)[1] for word in rest if word.startswith("clears=")), None)
    far = [word for word in rest if word not in KINDS and not word.startswith("clears=")]
    return {"unit": unit, "amount": amount, "from": {"account": source, **dims(near)}, "to": {"account": target, **dims(far)}, "basis": basis, "clears": clears}


class Journal:
    def __init__(self):
        self.rows = []

    def add(self, name, hour, kind, at, moves, known=None, corrects=None, evidence=True, receipt=None):
        when = None if hour is None else int(hour * HOUR)
        seen = when if known is None else int(known * HOUR)
        earlier = next((row for row in self.rows if row["id"] == corrects), {"revision": 0})
        self.rows.append({
            "format": "gaiap-ledger/2", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": kind,
            "effectiveMs": text(when), "observedMs": text(seen), "admittedMs": text(seen), "revision": earlier["revision"] + 1, "corrects": corrects,
            "evidence": [receipt or f"receipt-{name}"] if evidence else [], "at": dims(at.split()),
            "moves": [move(line.strip()) for line in moves.strip().splitlines()]})

    def text(self):
        return "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in self.rows)
