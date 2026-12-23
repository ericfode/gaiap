"""gaiap wheel gives the turns that were worked out by hand, and the same as a second calculation."""

from functools import reduce
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from wheel_cases import CASES, CR, Case, EXPECTED, HOLDS, LOOPS, LOTS, MISSING, ONCE, PUT, TARGETS, WEEK, held, loop
from wheel_random import Story

PROGRAM = Path(sys.argv.pop(1)).resolve()
PLATES, DOCUMENT = (Path(__file__).resolve().parents[1] / path for path in ("examples/plates", "docs/wheel.md"))
HOUR, ROUNDS = 3_600_000, int(sys.argv.pop(1)) if sys.argv[1:] and sys.argv[1].isdigit() else 100

books = lambda case, **more: (case.events, case.policy(**more))
inside = lambda *path: lambda turn: reduce(lambda node, name: node and node[name], path, turn)
leak = lambda name: lambda turn: next(row["amount"] for row in turn["leaks"] if row["leak"] == name)
LISTS, LEAKS = ("received", "paid", "stock", "lost", "once", "outside"), ("losses", "fees", "tolls", "tax", "idle")
KEPT = {"credits": "credits", "claims": "claims", "debts": "debts", "goods": "goods", "back": "toPutBack"}
COLUMNS = {
    **{name: inside(name, "amount") for name in (*LISTS, "more", "kept")}, "left": inside("left"), "out": inside("paidOut"), "put": inside("putIn", "amount"), "work": inside("hoursMs"),
    **{name: inside("putIn", name) for name in ("own", "saved", "pushed", "unpaid", "ready")}, **{name: inside("kept", field) for name, field in KEPT.items()},
    **{name: inside("more", name) for name in ("hours", "use", "prices", "spared", "growth")}, "gaps": inside("trust", "gaps"), **{name: leak(name) for name in LEAKS},
    "payback": inside("payback"), "forecast": inside("forecast"), "verdict": inside("verdict"), "reason": inside("reason"), "holds": inside("holdsBack", "by"),
}
SCALE = {"payback": 10_000, "forecast": 10_000, "work": HOUR}


def typed(column, text):
    if column in ("verdict", "reason", "holds"):
        return text.replace("-", " ")
    return None if text == "-" else str(round(float(text) * SCALE.get(column, CR)))


def run(*words):
    done = subprocess.run([PROGRAM, *map(str, words)], text=True, capture_output=True)
    assert not done.returncode, f"{words}: {done.stderr}"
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
        cls.home = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.home.cleanup)
        cls.pages = {"weeks": cls.page("weeks", *weeks())} | {name: cls.page(name, *books(build())) for name, build in CASES.items()}

    @classmethod
    def page(cls, name, events, policy):
        folder = Path(cls.home.name) / name
        folder.mkdir(exist_ok=True)
        return turned(folder, events, policy)

    def test_every_case_gives_the_numbers_worked_out_by_hand(self):
        self.assertEqual(set(EXPECTED), set(self.pages))
        for name, table in EXPECTED.items():
            for number, (turn, row) in enumerate(zip(self.pages[name]["turns"], table[1:], strict=True), 1):
                for column, text in zip(table[0], row, strict=True):
                    with self.subTest(case=name, turn=number, column=column):
                        self.assertEqual(COLUMNS[column](turn), typed(column, text))
            self.adds_up(self.pages[name])

    def test_what_stands_beside_the_turns(self):
        for expected, read in ((LOOPS, lambda page: page["loops"]), (LOTS, lambda page: page["lots"]["rows"]), (TARGETS, lambda page: page["target"])):
            for name, rows in expected.items():
                with self.subTest(case=name):
                    self.assertEqual(read(self.pages[name]), rows)
        for expected, read in ((PUT, lambda turn: turn["putIn"]["rows"]), (ONCE, lambda turn: turn["once"]["rows"]), (MISSING, lambda turn: turn["missing"])):
            for (name, number), rows in expected.items():
                with self.subTest(case=name, turn=number):
                    self.assertEqual(read(self.pages[name]["turns"][number - 1]), rows)

    def test_a_long_list_tells_what_it_leaves_out(self):
        case = Case(1)
        for price in range(1, 31):
            case.ship(price + 1, each=price * CR)
        case.close()
        case.close()
        page = self.page("long", *books(case))
        self.adds_up(page)
        for cut in (page["turns"][0]["putIn"], page["turns"][1]["idle"], page["lots"]):
            self.assertEqual((cut["amount"], len(cut["rows"]), cut["rows"][0]["price"], cut["rest"]), ("46500", 25, "3000", {"count": "5", "amount": "1500"}))

    def test_the_document_tells_the_same(self):
        told = {cells[1].strip(" `"): [cell.strip() for cell in cells[2:-1]] for cells in (row.split("|") for row in reversed(DOCUMENT.read_text().splitlines()) if row.startswith("|"))}
        whole = lambda column: ["" if amount is None else f"{int(amount) // CR:,}" for amount in map(COLUMNS[column], self.pages["weeks"]["turns"])]
        for name, column in (("Received for plates", "received"), ("**Left over**", "left"), ("Put into a hauler", "put"), ("Kept", "kept"), ("More than the week before", "more")):
            self.assertEqual([cell.strip("*+") for cell in told[name]], whole(column))
        self.assertEqual(told["Verdict"], [turn["verdict"] for turn in self.pages["weeks"]["turns"]])
        for name in told.keys() & self.pages.keys():
            turns = self.pages[name]["turns"]
            self.assertEqual(told[name][1].replace(",", "").replace("−", "-"), " ".join(str(int(turn["left"]) // CR) for turn in turns))
            self.assertEqual(told[name][2], ", ".join(f"`{turn['verdict']}`" for turn in turns[1:] or turns))

    def test_what_holds_it_back(self):
        self.assertEqual([self.pages[name]["turns"][turn]["holdsBack"] for name, turn in (("weeks", 1), ("made", 0))], [HOLDS["dearer"], HOLDS["job"]])
        for name, (case, more) in held().items():
            with self.subTest(case=name):
                self.assertEqual(self.page("held", *books(case, **more))["turns"][0]["holdsBack"], HOLDS[name])

    def test_turns_of_any_length_add_up(self):
        for name in ("early", "yard", "across", "replaced", "own-fuel", "leaks"):
            case = CASES[name]()
            for hours in (1, 11, 24, 100, 333):
                with self.subTest(case=name, hours=hours):
                    page = self.page("cut", *books(case, turnMs=str(hours * HOUR)))
                    first = min(int(event["effectiveMs"]) for event in case.events)
                    self.assertEqual(len(page["turns"]), min(60, max(1, (case.end - first) // (hours * HOUR))))
                    self.assertEqual({int(turn["toMs"]) - int(turn["fromMs"]) for turn in page["turns"]}, {hours * HOUR})
                    self.adds_up(page)
                    if hours > 168 and len(self.pages[name]["turns"]) == 1:
                        self.assertEqual(*[[read(turn) for read in COLUMNS.values()] for turn in (page["turns"][0], self.pages[name]["turns"][0])])
        self.assertEqual(self.page("cut", *books(CASES["planned"](), turnMs=str(WEEK // 2)))["turns"][2]["forecast"], "40000")

    def test_a_policy_of_today_gives_the_same_turns(self):
        page = lambda week: self.page("today", weeks()[0], json.loads((PLATES / f"week-{week}.policy.json").read_text()))
        turns = page(4)["turns"]
        for name in COLUMNS.keys() - {"holds"}:
            self.assertEqual([COLUMNS[name](turn) for turn in turns], [COLUMNS[name](turn) for turn in self.pages["weeks"]["turns"]])
        self.assertEqual(page(3)["loops"], [loop("ore", 400, 400, 10000, before="5000")])

    def test_a_new_bid_does_not_hide_an_old_ask(self):
        for name, build in CASES.items():
            events, policy = books(build())
            ends = [turn["toMs"] for turn in self.pages[name]["turns"]]
            asks = [quote for quote in policy["quotes"] if quote["side"] == "ask" and quote["atMs"] == ends[-1]]
            sold = {(row["item"], row["place"]) for turn in self.pages[name]["turns"] for row in turn["received"]["rows"]}
            bids = [{**quote, "side": "bid", "price": "1", "depth": "1", "atMs": end} for quote in asks if (quote["item"], quote["place"]) not in sold for end in ends]
            plain, more = (self.page("asks", events, {**policy, "quotes": asks + quotes})["turns"] for quotes in ([], bids))
            for column in COLUMNS.keys() - {"holds", "reason"}:
                with self.subTest(case=name, column=column):
                    self.assertEqual([COLUMNS[column](turn) for turn in more], [COLUMNS[column](turn) for turn in plain])

    def test_random_weeks_agree_with_a_second_calculation(self):
        verdicts = set()
        for seed in range(ROUNDS):
            story = Story(seed)
            page = self.page("random", *books(story))
            self.adds_up(page)
            for number, (turn, told) in enumerate(zip(page["turns"], story.told(), strict=True), 1):
                verdicts.add(told["verdict"])
                for column in COLUMNS.keys() & told.keys():
                    with self.subTest(seed=seed, turn=number, column=column):
                        self.assertEqual(COLUMNS[column](turn), None if told[column] is None else str(told[column]))
        self.assertTrue(ROUNDS < 100 or len(verdicts) == 7, verdicts)

    def test_the_same_books_give_the_same_bytes_and_other_words_an_error(self):
        words = [Path(self.home.name) / "weeks" / name for name in ("journal", "policy")]
        self.assertEqual(run("wheel", *words), run("wheel", *words))
        self.assertRaisesRegex(AssertionError, "Usage: gaiap wheel JOURNAL.ndjson POLICY.json", run, "wheel", words[0])

    def adds_up(self, page):
        before, savings = None, 0
        for turn in page["turns"]:
            now = {name: int(read(turn)) for name, read in COLUMNS.items() if name not in ("verdict", "reason", "holds") and read(turn) is not None}
            for name in (*LISTS, "putIn"):
                self.assertEqual(int(turn[name]["amount"]), sum(int(row["amount"]) for row in [*turn[name]["rows"], turn[name]["rest"] or {"amount": 0}]))
            self.assertEqual(now["left"], now["received"] - now["paid"] + now["stock"] - now["lost"])
            self.assertEqual(now["left"] + now["once"] + now["outside"], now["put"] + now["out"] + now["kept"])
            self.assertEqual(now["kept"], sum(now[name] for name in KEPT))
            rows = [{name: int(row[name]) for name in ("price", "shelf", "replaces", "amount")} for row in turn["putIn"]["rows"]]
            self.assertTrue(all(row["amount"] == row["price"] - row["shelf"] - row["replaces"] >= 0 for row in rows))
            own = min(now["put"], max(0, now["left"]))
            saved = min(now["put"] - own, max(0, savings))
            self.assertEqual((now["own"], now["saved"], now["pushed"]), (own, saved, now["put"] - own - saved))
            rest = savings + now["left"] - now["put"]
            savings = max(0, rest - max(0, now["out"])) if rest > 0 else rest
            self.assertEqual(now["unpaid"], max(0, -savings))
            self.assertEqual(now["idle"], int(turn["idle"]["amount"]))
            self.assertEqual(turn["trust"]["books"], "sound" if int(turn["trust"]["share"] or 0) <= int(turn["trust"]["limit"]) else "unsure")
            if before:
                self.assertEqual(turn["fromMs"], before["toMs"])
                self.assertEqual(now["more"], now["left"] - int(before["left"]))
                self.assertEqual(now["more"], now["hours"] + now["use"] + now["prices"])
                self.assertEqual(now["growth"], now["more"] - now["prices"] - now["spared"])
                ready = int(before["putIn"]["ready"])
                self.assertIn(turn["payback"], (None, str(-(-ready * 10_000 // now["growth"])) if ready and now["growth"] > 0 else None))
            before = turn


if __name__ == "__main__":
    unittest.main()
