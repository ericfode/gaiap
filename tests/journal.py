"""Random journals that the program must read and print like this model, and planted mistakes that it must refuse."""

import copy
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest


PROGRAM = Path(sys.argv.pop(1)).resolve()
DIMS = ["place", "item", "lot", "purpose", "actor", "party"]
TAKES = {
    "cr": {
        "asset:cash": ["place"], "asset:receivable": ["lot", "party"], "asset:stock": ["place", "item", "lot"],
        "liability:payable": ["lot", "party"], "equity:opening": ["party"], "equity:unidentified:found": ["place", "item", "lot"],
        "equity:unidentified:missing": ["place", "item", "lot"],
        "revenue:goods": DIMS, "expense:goods": DIMS, "expense:fee": DIMS,
    },
    "item:water": {
        "held:free": ["place", "lot"], "in:opening": ["place"], "in:bought": ["place", "lot", "purpose", "actor", "party"],
        "out:sold": ["place", "lot", "purpose", "actor", "party"], "out:used": ["place", "lot", "purpose", "actor"],
        "in:found": ["place", "lot"], "out:missing": ["place", "lot"],
    },
}
WORDS = {
    "place": ["aurora", "borealis", "treasury", "hold:kestrel-2"], "item": ["water", "ore"], "lot": ["job:plates-7", "loan/1"],
    "purpose": ["guest-water"], "actor": ["pilot-1", "pilot-2", "x" * 192], "party": ["vega", "kestrel"],
}
GAPS = ["equity:unidentified", "in:found", "out:missing"]
BASES = ["observed", "agreed", "allocated", "estimated", "asserted", "unexplained"]
CLOCKS = ["effectiveMs", "observedMs", "admittedMs"]
KEYS = ["format", "entity", "source", "epoch", "id", "kind", *CLOCKS, "revision", "corrects", "evidence", "at", "moves"]


def gap(end):
    return next((code for code in GAPS if end["account"].startswith(code)), None)


def cell(end, at, unit):
    return {"account": end["account"], **{d: end.get(d, at.get(d)) for d in DIMS if d in TAKES[unit][end["account"]]}}


def printed(entry):
    row = {key: entry[key] for key in KEYS}
    row["at"] = {d: entry["at"][d] for d in DIMS if entry["at"].get(d) is not None}
    row["moves"] = []
    for move in entry["moves"]:
        ends = {}
        for side in ("from", "to"):
            own = cell(move[side], entry["at"], move["unit"])
            ends[side] = {key: value for key, value in own.items() if key == "account" or value != entry["at"].get(key)}
        row["moves"].append({"unit": move["unit"], "amount": move["amount"], **ends, "basis": move["basis"], "clears": move["clears"]})
    return json.dumps(row, separators=(",", ":")) + "\n"


def entry(name, admitted, moves, **changes):
    return {"format": "gaiap-ledger/2", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": "count",
            "effectiveMs": "10", "observedMs": "20", "admittedMs": str(admitted), "revision": 1, "corrects": None,
            "evidence": [f"proof:{name}"], "at": {"place": "treasury"}, "moves": moves, **changes}


def move(amount, before, after, clears=None, **changes):
    return {"unit": "cr", "amount": str(amount), "from": {"account": before}, "to": {"account": after},
            "basis": "observed", "clears": clears, **changes}


BOOKS = [
    entry("start", 30, [move(1000, "equity:opening", "asset:cash")]),
    entry("receipt", 30, [move(500, "equity:unidentified:found", "asset:cash")]),
    entry("found", 40, [move(300, "revenue:goods", "equity:unidentified:found", "receipt:0")]),
    entry("again", 50, [move(900, "equity:opening", "asset:cash")], corrects="start", revision=2),
]


def at(line, path, value):
    def change(rows):
        *steps, last = path.split(".")
        place = rows[line]
        for step in steps:
            place = place[int(step) if step.isdigit() else step]
        place[last] = value
    return change


def more(name, admitted, moves, **changes):
    return lambda rows: rows.append(entry(name, admitted, moves, **changes))


GOODS = [move(3, "held:free", "out:missing", unit="item:water")]
UNITS = ["cr", "ms", "tokens", "micro_usd", "count", "clock", "item:ore", "unpriced:ore", "metric:guests", "share:lantern", "debt:bond"]
FITS = {
    ("asset:cash", "expense:fee"): "cr", ("liability:payable", "revenue:goods"): "cr", ("held:free", "out:used"): "item:ore unpriced:ore", ("custody:owner", "in:bought"): "item:ore unpriced:ore",
    ("time:available", "time:work"): "ms", ("operator:budget", "operator:spent"): "tokens micro_usd ms cr", ("outcome:measured", "outcome:achieved"): "metric:guests",
    ("memo:contra", "holder:register"): "cr count clock item:ore share:lantern debt:bond",
}
SALE = [move(1, "revenue:goods", "asset:cash")]
REFUSED = [
    (lambda rows: rows.clear(), "Empty journal"),
    (lambda rows: rows[1].pop("id"), "Line 2: Missing field id"),
    (lambda rows: rows[1]["moves"][0].pop("basis"), "Line 2: moves 1: Missing field basis"),
    (at(1, "note", "x"), "Line 2: Unexpected field note"),
    (at(1, "at.colour", "blue"), "Line 2: at: Unexpected field colour"),
    (at(1, "at", "aurora"), "Line 2: at: Expected an object"),
    (at(1, "format", "gaiap-ledger/1"), "Line 2: format: gaiap-ledger/2 belongs here, not gaiap-ledger/1"),
    *[(at(1, field, "vega"), "Line 2: Mixed journal scope") for field in ("entity", "source", "epoch")],
    (at(1, "id", "two words"), "Line 2: id: Invalid public identifier"),
    (at(1, "id", "x" * 193), "Line 2: id: Invalid public identifier"),
    (at(1, "id", ""), "Line 2: id: Invalid public identifier"),
    (at(1, "at.place", "caf\u00e9"), "Line 2: at: place: Invalid public identifier"),
    (at(1, "id", "start"), "Line 2: Conflicting entry identity"),
    (at(1, "moves", []), "Line 2: An entry needs a move"),
    (at(1, "moves.0.amount", "0"), "Line 2: A move needs a positive amount"),
    (at(1, "moves.0.amount", "007"), "Line 2: moves 1: amount: Noncanonical decimal string"),
    (at(1, "moves.0.amount", "+7"), "Line 2: moves 1: amount: Noncanonical decimal string"),
    (at(1, "moves.0.amount", str(2**63)), "Line 2: moves 1: amount: 9223372036854775808 is too large"),
    (at(1, "moves.0.amount", "-7"), "Line 2: moves 1: amount: Below zero"),
    (at(1, "moves.0.amount", "1.5"), "Line 2: moves 1: amount: Expected a decimal string"),
    (at(1, "moves.0.amount", ""), "Line 2: moves 1: amount: Expected a decimal string"),
    (at(1, "moves.0.amount", 7), "Line 2: moves 1: amount: Expected a decimal string"),
    (at(1, "moves.0.amount", None), "Line 2: moves 1: amount: Expected a decimal string"),
    (at(1, "moves.0.unit", "item:water"), "Line 2: Account cannot hold this unit"),
    (at(1, "moves.0.basis", "guessed"), "Line 2: moves 1: basis: guessed is not one of observed, agreed, allocated, estimated, asserted, unexplained"),
    (at(1, "moves.0.to.account", "asset:gold"), "Line 2: moves 1: to: account: Account asset:gold is outside the standard chart"),
    (at(1, "moves.0.to.account", "equity:unidentified:found"), "Line 2: A move needs two different cells"),
    *[(lambda rows, clocks=clocks: rows[1].update(clocks), "Line 2: Impossible clocks") for clocks in ({"observedMs": "9"}, {"admittedMs": "19"}, {"observedMs": None, "admittedMs": "9"})],
    (at(1, "revision", 2), "Line 2: Invalid revision link"),
    (at(1, "revision", 0), "Line 2: Invalid revision link"),
    (at(1, "revision", "1"), "Line 2: revision: Expected an integer"),
    (at(1, "corrects", "start"), "Line 2: Invalid revision link"),
    (at(1, "evidence", ["a", "b", "a"]), "Line 2: Repeated evidence reference"),
    (at(3, "corrects", "nothing"), "again: Missing corrected entry"),
    (at(3, "effectiveMs", "11"), "again: Correction order or period mismatch"),
    (at(3, "admittedMs", "29"), "again: Correction order or period mismatch"),
    (at(3, "revision", 3), "again: Correction order or period mismatch"),
    (at(3, "revision", 0), "again: Correction order or period mismatch"),
    (more("third", 60, SALE, corrects="start", revision=2), "third: Forked correction"),
    (at(2, "moves.0.clears", "nothing:0"), "Missing entry nothing"),
    (at(2, "moves.0.clears", "receipt:1"), "Missing clearing move"),
    (at(2, "moves.0.clears", "receipt"), "Malformed clearing reference"),
    (at(2, "moves.0.clears", "start:0"), "A clearing root touches an unexplained account once"),
    (at(2, "moves.0.clears", "found:0"), "A clearing move cannot be a root"),
    (at(2, "moves.0.to.account", "asset:cash"), "found: A clearing move goes back to what its root opened"),
    (more("used", 60, GOODS + [move(3, "out:missing", "out:used", "receipt:0", unit="item:water")]), "used: A clearing move goes back to what its root opened"),
    (lambda rows: rows.extend([entry("gone", 60, GOODS), entry("used", 70, [move(3, "out:missing", "out:used", "gone:0", unit="item:ore")])]), "used: A clearing move goes back to what its root opened"),
    (more("used", 60, GOODS + [move(3, "out:missing", "out:used", "used:0", unit="item:water")]), "used: Clearing precedes the original"),
    (at(2, "effectiveMs", "9"), "found: Clearing precedes the original"),
    (at(2, "moves.0.amount", "501"), "found: Cleared more than was open"),
    (more("rest", 60, [move(201, "revenue:goods", "equity:unidentified:found", "receipt:0")]), "rest: Cleared more than was open"),
    (at(1, "admittedMs", "41"), "found: Clearing precedes the original"),
]
BROKEN = [
    (lambda line: line[:-1], "This is no JSON: expected `,` or `}`"),
    (lambda line: line[:6], "This is no JSON: expected a proper string"),
    (lambda line: line + "{", "This is no JSON: expected the end of the input"),
    (lambda line: line.replace('"at"', '"id"'), "id stands twice"),
    (lambda line: line.replace('"revision": 1', '"revision": 01'), "This is no JSON: expected a JSON value"),
    (lambda line: line.replace('"revision": 1', '"revision": 1.0'), "revision: Expected an integer"),
    (lambda line: line.replace('"revision": 1', '"revision": -1'), "revision: Below zero"),
    (lambda line: line.replace('"revision": 1', '"revision": tru'), "This is no JSON: expected a JSON value"),
    (lambda line: line.replace("receipt", "re\tceipt"), "This is no JSON: expected a proper string"),
    (lambda line: line.replace("receipt", "\\ud800"), "This is no JSON: expected a proper string"),
    (lambda line: line.replace("receipt", "\\ud800\\u0041"), "This is no JSON: expected a proper string"),
    (lambda line: line.replace("receipt", "\\x41"), "This is no JSON: expected a proper string"),
    (lambda line: line.replace('"evidence": [', '"evidence": [,'), "This is no JSON: expected a JSON value"),
    (lambda line: line.replace('"evidence": [', '"evidence": ' + "[" * 65), "This is no JSON: expected at most 64 levels of nesting"),
    (lambda line: "", "This is no JSON: expected a JSON value"),
    (lambda line: "[]", "Missing field format"),
]


class World:
    def __init__(self, seed):
        self.pick = random.Random(seed)
        self.entries = []
        self.open = {}

    def dims(self, chance):
        kept = [d for d in DIMS if self.pick.random() < chance]
        return {d: None if self.pick.random() < 0.15 else self.pick.choice(WORDS[d]) for d in kept}

    def move(self, at):
        unit = self.pick.choice(list(TAKES))
        while True:
            ends = [{"account": self.pick.choice(list(TAKES[unit])), **self.dims(0.2)} for _ in "ab"]
            if cell(ends[0], at, unit) != cell(ends[1], at, unit):
                amount = self.pick.choice([1, 2**63 - 1, self.pick.randrange(1, 10**6)])
                return {"unit": unit, "amount": str(amount), "from": ends[0], "to": ends[1],
                        "basis": self.pick.choice(BASES), "clears": None}

    def entry(self):
        number = len(self.entries)
        clocks = sorted(self.pick.randrange(10**6 * number, 10**6 * (number + 1)) for _ in CLOCKS)
        at = self.dims(0.4)
        entry = {
            "format": "gaiap-ledger/2", "entity": "lantern", "source": "books", "epoch": "s1", "id": f"e{number}",
            "kind": self.pick.choice(["buy", "sell", "count"]), "revision": 1, "corrects": None,
            **{key: None if self.pick.random() < 0.1 else str(time) for key, time in zip(CLOCKS, clocks)},
            "evidence": self.pick.sample(["fill-1", "fill-2", "vote:3", "log.4"], self.pick.randrange(4)),
            "at": at, "moves": [self.move(at) for _ in range(self.pick.randrange(1, 5))],
        }
        self.correct(entry)
        self.clear(entry)
        for index, move in enumerate(entry["moves"]):
            sides = [side for side in ("from", "to") if gap(move[side])]
            if move["clears"] is None and len(sides) == 1:
                self.open[f"{entry['id']}:{index}"] = [int(move["amount"]), move["unit"], sides[0], move[sides[0]]["account"]]
        self.entries.append(entry)

    def correct(self, entry):
        corrected = {e["corrects"] for e in self.entries}
        waiting = [e for e in self.entries if e["id"] not in corrected]
        if waiting and self.pick.random() < 0.2:
            prior = self.pick.choice(waiting)
            entry.update(corrects=prior["id"], revision=prior["revision"] + 1, effectiveMs=prior["effectiveMs"])

    def clear(self, entry):
        if self.open and self.pick.random() < 0.3 and entry["corrects"] is None:
            name = self.pick.choice(sorted(self.open))
            left, unit, side, account = self.open[name]
            amount = self.pick.randrange(1, left + 1)
            other = {"account": "revenue:goods" if unit == "cr" else "out:used"}
            ends = {"from": other, "to": {"account": account}} if side == "from" else {"from": {"account": account}, "to": other}
            entry["moves"].append({"unit": unit, "amount": str(amount), **ends, "basis": "observed", "clears": name})
            self.open[name][0] -= amount
            if not self.open[name][0]:
                del self.open[name]

    def text(self, value):
        gap = " \t"[self.pick.randrange(2)] if self.pick.random() < 0.1 else ""
        if isinstance(value, dict):
            rows = list(value.items())
            self.pick.shuffle(rows)
            return gap + "{" + ",".join(f"{self.text(k)}:{self.text(v)}" for k, v in rows) + gap + "}"
        if isinstance(value, list):
            return gap + "[" + ",".join(map(self.text, value)) + gap + "]"
        if isinstance(value, str):
            return gap + '"' + "".join(f"\\u{ord(c):04x}" if self.pick.random() < 0.02 else c for c in value) + '"' + gap
        return gap + json.dumps(value) + gap


class Journal(unittest.TestCase):
    def run_on(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "journal.ndjson"
            path.write_text(text)
            return subprocess.run([PROGRAM, "journal", path], capture_output=True, text=True, timeout=60)

    def test_random_journals_print_like_the_model(self):
        for seed in range(40):
            with self.subTest(seed=seed):
                world = World(seed)
                for _ in range(30):
                    world.entry()
                lines = [world.text(entry) for entry in world.entries]
                for entry in world.pick.sample(world.entries, 5):
                    lines.append(world.text(entry))
                expected = "".join(map(printed, world.entries))
                read = self.run_on("\n".join(lines))
                self.assertEqual((read.returncode, read.stderr, read.stdout), (0, "", expected))
                again = self.run_on(expected)
                self.assertEqual(again.stdout, expected)

    def refuse(self, text, message):
        read = self.run_on(text)
        self.assertEqual((read.returncode, read.stdout), (1, ""), read.stderr)
        self.assertIn(message, read.stderr)

    def test_books_without_a_mistake_pass(self):
        read = self.run_on("\n".join(map(json.dumps, BOOKS)))
        self.assertEqual((read.returncode, read.stdout), (0, "".join(map(printed, BOOKS))), read.stderr)

    def test_each_account_takes_its_own_units(self):
        for ends, takes in FITS.items():
            for unit in UNITS:
                read = self.run_on(json.dumps(entry("start", 30, [move(5, *ends, unit=unit)])))
                self.assertEqual(read.stderr, "" if unit in takes.split() else "GAIAP: Line 1: Account cannot hold this unit\n", (ends, unit))

    def test_each_planted_mistake_is_refused(self):
        for change, message in REFUSED:
            with self.subTest(message=message):
                rows = copy.deepcopy(BOOKS)
                change(rows)
                self.refuse("\n".join(map(json.dumps, rows)), message)

    def test_each_broken_line_is_refused(self):
        for change, message in BROKEN:
            with self.subTest(message=message):
                lines = list(map(json.dumps, BOOKS))
                broken = change(lines[1])
                self.assertNotEqual(broken, lines[1])
                lines[1] = broken
                self.refuse("\n".join(lines), f"GAIAP: Line 2: {message}")


if __name__ == "__main__":
    unittest.main()
