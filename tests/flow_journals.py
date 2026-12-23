"""Write small journals and policies by hand, one line per move, for tests/flow.py."""

import json

HOUR = 3_600_000
DIMS = ("place", "item", "lot", "purpose", "actor", "party")
KINDS = ("observed", "agreed", "allocated", "estimated", "asserted", "unexplained")
PLACES = (("quarry", "mine"), ("foundry", "refinery"), ("aurora", "station"), ("borealis", "station"), ("treasury", "account"))


def text(value):
    return None if value is None else str(int(value))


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


def back(line):
    unit, amount, rest = line.split(" ", 2)
    return f"{unit} {amount} {' > '.join(reversed(rest.split(' > ')))}"


class Journal:
    def __init__(self):
        self.rows = []

    def add(self, name, hour, at, *lines, known=None, corrects=None, kind="note"):
        when = None if hour is None else hour * HOUR
        seen = when if known is None else known * HOUR
        revision = next((row["revision"] for row in self.rows if row["id"] == corrects), 0) + 1
        self.rows.append({"format": "gaiap-ledger/2", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": kind, "effectiveMs": text(when), "observedMs": text(seen),
            "admittedMs": text(seen), "revision": revision, "corrects": corrects, "evidence": [f"receipt-{name}"], "at": dims(at.split()), "moves": [move(line) for line in lines]})
        return self.rows[-1]

    def text(self):
        return "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in self.rows)


def purpose(name, parent=None, aim="make", level="standing", goals=(), revisions=()):
    return {"id": name, "parent": parent, "title": name.replace("-", " ").capitalize(), "level": level, "aim": aim, "goals": [{"metric": metric, "amount": str(amount)} for metric, amount in goals],
        "revisions": [{"revision": at + 1, "effectiveMs": text(hour * HOUR), "admittedMs": text(hour * HOUR), "status": status, "officer": "steward", "authority": f"vote-{at + 1}", "ceiling": text(ceiling)}
            for at, (hour, status, ceiling) in enumerate(revisions)]}


def policy(*purposes, start=0, stop=168, known=None, quotes=(), keep=(), idle=None, places=()):
    return {"format": "gaiap-policy/1", "entity": "lantern", "period": {"fromMs": text(start * HOUR), "toMs": text(stop * HOUR), "knownByMs": text((known or stop) * HOUR)},
        "purposes": [row if isinstance(row, dict) else purpose(row) for row in purposes], "places": [{"id": name, "parent": parent, "kind": kind} for name, kind, parent in
            (*((name, kind, None) for name, kind in PLACES), *places)], **({"limits": {"idleMs": text(idle * HOUR)}} if idle is not None else {}),
        "keep": [{"item": item, "place": place, "units": str(units)} for item, place, units in keep],
        "quotes": [{"item": item, "place": place, "side": side, "price": str(price), "depth": text(depth), "atMs": text(hour * HOUR)} for item, place, side, price, depth, hour in quotes]}
