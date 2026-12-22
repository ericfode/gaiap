"""gaiap wheel gives the turns that were worked out by hand."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from wheel_cases import CASES, EXPECTED

PROGRAM = Path(sys.argv.pop(1)).resolve()
PLATES = Path(__file__).resolve().parents[1] / "examples" / "plates"
HOUR = 3_600_000

inside = lambda *path: lambda turn: value(turn, path)
leak = lambda name: lambda turn: next(row["amount"] for row in turn["leaks"] if row["leak"] == name)
COLUMNS = {
    **{name: inside(name, "amount") for name in ("received", "paid", "stock", "lost", "once", "outside", "more", "kept")}, "left": inside("left"), "out": inside("paidOut"), "put": inside("putIn", "amount"),
    **{name: inside("putIn", name) for name in ("own", "saved", "pushed", "unpaid", "ready")}, **{name: inside("kept", name) for name in ("credits", "claims", "debts", "goods")}, "back": inside("kept", "toPutBack"),
    **{name: inside("more", name) for name in ("hours", "use", "prices", "spared", "growth")}, "gaps": inside("trust", "gaps"), **{name: leak(name) for name in ("losses", "fees", "tolls", "tax", "idle")},
}
WORDS = {"verdict": inside("verdict"), "reason": inside("reason"), "holds": inside("holdsBack", "by")}


def value(node, path):
    for name in path:
        node = node and node[name]
    return node


def shown(turn, column, text):
    if column in WORDS:
        return WORDS[column](turn), text.replace("-", " ")
    if column in ("payback", "forecast"):
        return turn[column], None if text == "-" else str(round(float(text) * 10_000))
    if column == "work":
        return turn["hoursMs"], str(int(text) * HOUR)
    return COLUMNS[column](turn), None if text == "-" else str(round(float(text) * 100))


def run(*words):
    done = subprocess.run([PROGRAM, *map(str, words)], text=True, capture_output=True)
    if done.returncode:
        raise AssertionError(f"{words}: {done.stderr}")
    return done.stdout


def turned(folder, events, policy):
    (folder / "events").write_text("".join(json.dumps(event) + "\n" for event in events))
    (folder / "policy").write_text(json.dumps(policy))
    (folder / "journal").write_text(run("book", folder / "events", folder / "policy"))
    return json.loads(run("wheel", folder / "journal", folder / "policy"))


def weeks():
    policies = [json.loads((PLATES / f"week-{week}.policy.json").read_text()) for week in (1, 2, 3, 4)]
    return [json.loads(line) for line in (PLATES / "events.ndjson").read_text().splitlines()], {**policies[3], "quotes": [quote for policy in policies for quote in policy["quotes"]]}


class Wheel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            cls.pages = {"weeks": turned(Path(folder), *weeks())}
            for name, build in CASES.items():
                (Path(folder) / name).mkdir()
                case = build()
                cls.pages[name] = turned(Path(folder) / name, case.events, case.policy())

    def test_every_case_gives_the_numbers_worked_out_by_hand(self):
        for name, table in EXPECTED.items():
            columns, *rows = [row.split() for row in table.strip().splitlines()]
            turns = self.pages[name]["turns"]
            self.assertEqual(len(turns), len(rows), name)
            for number, (turn, row) in enumerate(zip(turns, rows), 1):
                for column, text in zip(columns, row, strict=True):
                    with self.subTest(case=name, turn=number, column=column):
                        self.assertEqual(*shown(turn, column, text))


if __name__ == "__main__":
    unittest.main()
