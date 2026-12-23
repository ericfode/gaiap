"""Check gaiap flows with journals worked out by hand, with every booked example, and with random books that a second calculation in Python works out too."""

import json
import random
import re
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor
from itertools import permutations
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from flow_journals import HOUR, Journal, back, policy, purpose
from flow_judge import against, halves, trails
from flow_random import told_otherwise, world
from flow_twin import Twin

PROGRAM = sys.argv.pop(1) if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "gaiap"
PLATES, CASH = ROOT / "examples" / "plates", "asset:cash place=treasury"
FITS = Draft202012Validator(json.loads((ROOT / "schema" / "flows-v1.schema.json").read_text()))
OPEN = f"cr 100000 equity:opening > {CASH}"
ASKS = dict(re.findall(r"^\| `([a-z-]+)` \|.*\| ([^|]+\?) \|$", (ROOT / "docs" / "flows.md").read_text(), re.M))
NO_GAP = dict.fromkeys(("creditsFound", "creditsMissing", "goodsFound", "goodsMissing", "olderExplained"), "0")


def ask(*words):
    return subprocess.run([PROGRAM, *map(str, words)], capture_output=True, text=True, timeout=100)


def answer(*words):
    done = ask(*words)
    if done.returncode:
        raise AssertionError(done.stderr)
    return done.stdout


def judged(journal, rules, close=True, pick=None, other=None):
    with tempfile.TemporaryDirectory() as home:
        books, says, same = Path(home) / "journal.ndjson", Path(home) / "policy.json", Path(home) / "same.ndjson"
        books.write_text(journal)
        same.write_text(other or journal)
        says.write_text(json.dumps(rules))
        flows = lambda *words, rows="all": json.loads(answer("flows", books, says, "--rows", rows, *words))
        page, twin, times = flows(), Twin(journal, rules), rules["period"]
        wrong = against(page, twin, close) + (trails(flows, page, journal, rules, pick) if pick else [])
        for cut in {pick([entry.time for entry in twin.entries if int(times["fromMs"]) < entry.time < int(times["toMs"])] or [None])} - {None} if pick else ():
            parts = []
            for side in "toMs", "fromMs":
                says.write_text(json.dumps({**rules, "period": {**times, side: str(cut)}}))
                parts.append(flows())
            says.write_text(json.dumps(rules))
            wrong += [("halves", cut, *row) for row in halves(page, *parts)]
        wrong += [("otherwise", *words) for words in ((), ("--end", "held")) if answer("flows", books, says, *words) != answer("flows", same, says, *words)]
        told = {row["kind"] for row in page["findings"]["rows"]} | {row["because"] for row in page["jobs"]} | {end["end"] for row in page["origins"]["rows"] for end in row["ends"]["rows"]}
        return wrong[:5], told


def drawn(seed):
    scale = (1_000_003, 1_000_003, 1_000_003, 1)[seed % 4]
    made, rules = world(seed, scale)
    return seed, *judged(made.book.text(), rules, scale > 1, random.Random(seed).choice if scale > 1 else None, told_otherwise(made, rules))


def booked(case):
    events, rules = case
    return events.name, *judged(answer("book", events, rules), json.loads(rules.read_text()), pick=random.Random(events.name).choice)


def books(*rows):
    made = Journal()
    for at, (hour, words, *lines) in enumerate(rows):
        made.add(f"e{at + 1}", hour, words, *lines)
    return made


def bought(item, units, cost, payer=CASH):
    return f"cr {cost} {payer} > asset:stock item={item}", f"item:{item} {units} in:bought > held:free"


def sold(item, units, cost, price):
    return f"cr {price} revenue:goods item={item} > {CASH}", f"cr {cost} asset:stock item={item} > expense:goods item={item}", f"item:{item} {units} held:free > out:sold"


def used(item, units, cost, word="supplies"):
    return f"cr {cost} asset:stock item={item} > expense:{word}", f"item:{item} {units} held:free > out:used"


def paid(amount, word):
    return f"cr {amount} {CASH} > expense:{word}"


def begun(lot, kind="run", ship=None):
    return [f"count 1 memo:contra lot={lot} > memo:open:{kind} lot={lot}", *([f"count 1 memo:contra lot={ship} > memo:open:busy lot={ship}"] if ship else [])]


def done(lot, kind="run", ship=None):
    return [f"count 1 memo:open:{kind} lot={lot} > memo:contra lot={lot}", *([f"count 1 memo:open:busy lot={ship} > memo:contra lot={ship}"] if ship else [])]


def ship(lot, cost, kind="hauler"):
    return f"cr {cost} {CASH} > asset:plant lot={lot} item={kind}", f"item:{kind} 1 in:bought > held:service lot={lot}"


class Case(unittest.TestCase):
    maxDiff = None

    def files(self, journal, rules):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        text = journal if isinstance(journal, str) else journal.text()
        for name, words in (("journal.ndjson", text), ("policy.json", json.dumps(rules))):
            (folder / name).write_text(words)
        return folder / "journal.ndjson", folder / "policy.json", text

    def flows(self, journal, rules, *words):
        books, says, text = self.files(journal, rules)
        told = lambda *words, rows="all": json.loads(answer("flows", books, says, "--rows", rows, *words))
        self.assertEqual(against(told(), Twin(text, rules)), [])
        self.assertEqual(trails(told, told(), text, rules, random.Random(len(text)).choice), [])
        page = json.loads(answer("flows", books, says, *words))
        FITS.validate(page)
        self.assertEqual([row["asks"] for row in page.get("findings", {"rows": []})["rows"]], [ASKS[row["kind"]] for row in page.get("findings", {"rows": []})["rows"]])
        return page

    def refused(self, journal, rules, *words):
        books, says, _ = self.files(journal, rules)
        done = ask("flows", books, says, *words)
        self.assertEqual((done.returncode != 0, done.stdout), (True, ""))
        return done.stderr

    def job(self, page, name):
        [row] = [row for row in page["jobs"] if row["id"] == name]
        return row

    def lot(self, page, name):
        [row] = [row for row in page["lots"]["rows"] if row["id"] == name]
        return row

    def shelves(self, page):
        return {(row["item"], row["place"], row["lot"]): tuple(row[name] for name in ("units", "unpriced", "cost", "job", "used", "by")) for row in page["stock"]["rows"]}

    def went(self, page, unit="cr"):
        return {(row["from"], row["to"], row["what"], row["job"]): int(row["amount"]) for row in page["went"]["rows"] if row["unit"] == unit}

    def handed(self, page):
        return {(row["from"], row["to"], row["item"]): (int(row["units"]), int(row["cost"])) for row in page["handed"]["rows"]}

    def lines(self, rows):
        return {row["name"] + (f" {row['what']}" if row["what"] else ""): int(row["amount"]) for row in rows}


def ends(rows, unit=None):
    return {(row["end"], row["name"], row["job"], row["place"] or row["lot"]): int(row["amount"]) for row in rows if unit is None or row["unit"] == unit}


class Plates(Case):
    def week(self, number, *words):
        rules = PLATES / f"week-{number}.policy.json"
        return self.flows(answer("book", PLATES / "events.ndjson", rules), json.loads(rules.read_text()), *words)

    def test_the_first_week_as_worked_out_by_hand(self):
        page = self.week(1)
        self.assertEqual(self.went(page), {("opening", "credits", None, None): 200000, ("sales", "credits", "plate", "sell-plates"): 120000, ("credits", "stock", "fuel", "bring-ore"): 20000,
            ("credits", "stock", "fuel", "sell-plates"): 20000, ("credits", "fees", None, "smelt"): 10000, ("credits", "equipment", "hauler", "plates"): 70000, ("credits", "kept", None, None): 200000})
        self.assertEqual(self.went(page, "item:ore"), {("mined", "stock", None, "bring-ore"): 200, ("stock", "made-into", None, "smelt"): 200})
        self.assertEqual(self.went(page, "item:plate"), {("made", "stock", None, "smelt"): 100, ("stock", "sold", None, "sell-plates"): 100})
        self.assertEqual(self.handed(page), {("bring-ore", "smelt", "ore"): (200, 20000), ("smelt", "sell-plates", "plate"): (100, 30000)})
        self.assertEqual({row["id"]: (int(row["result"]), row["verdict"]) for row in page["jobs"]},
            {"plates": (0, "earns"), "bring-ore": (0, "feeds"), "smelt": (0, "feeds"), "sell-plates": (70000, "earns"), None: (0, "unknown")})
        self.assertEqual({row["id"]: int(row["equipment"]) for row in page["jobs"] if row["equipment"] != "0"}, {"plates": 70000, None: 340000})
        self.assertEqual(self.lines(self.job(page, "sell-plates")["costs"]), {"cost-of-sales plate": 50000})
        self.assertEqual([(row["id"], row["ship"], int(row["result"]), int(row["holds"])) for row in page["lots"]["rows"]],
            [("ore-1-1", "ship:hauler-1", 0, 0), ("plates-1", "smelter-1", 0, 0), ("sale-1-2", "ship:hauler-2", 70000, 0)])
        cargo = lambda name, way: {(row["item"], row["place"]): (int(row["units"]), int(row["cost"])) for row in self.lot(page, name)[way]}
        self.assertEqual((cargo("ore-1-1", "took"), cargo("ore-1-1", "gave")), ({("fuel", "foundry"): (40, 20000), ("ore", "foundry"): (200, 0)}, {("ore", "foundry"): (200, 20000)}))
        self.assertEqual((cargo("sale-1-2", "took"), cargo("sale-1-2", "gave")), ({("fuel", "foundry"): (40, 20000), ("plate", "foundry"): (100, 30000)}, {("plate", "aurora"): (100, 50000)}))
        self.assertEqual({row["id"]: int(row["cost"]) for row in page["assets"]["rows"]}, {"ship:hauler-1": 70000, "ship:hauler-2": 70000, "ship:hauler-3": 70000, "smelter-1": 200000})
        self.assertEqual({(row["job"], row["ship"], row["state"]): int(row["ms"]) for row in page["hours"]["rows"]}, {("bring-ore", "ship:hauler-1", "work"): 40 * HOUR, ("sell-plates", "ship:hauler-2", "work"): 40 * HOUR})

    def test_every_sum_of_the_first_week_holds(self):
        self.assertEqual([(row["id"], int(row["left"]), int(row["right"])) for row in self.week(1)["checks"]], [(name, sum, sum) for name, sum in (("credits-in-and-out", 200000), ("goods-in-and-out", 4),
            ("results-of-all-jobs", 70000), ("gaps-of-all-jobs", 0), ("costs-still-held", 410000), ("every-origin-has-its-ends", 460000), ("what-each-job-was-handed", 460000), ("what-each-trip-took-and-gave", 100000), ("hours-of-all-ships", 80 * HOUR))])

    def test_each_week_leaves_what_the_example_says_and_no_ship_rests(self):
        for week, result, kept, given in ((1, 70000, 200000, 50000), (2, 120000, 250000, 100000), (3, 140000, 390000, 100000), (4, 140000, 530000, 100000)):
            with self.subTest(week=week):
                page = self.week(week)
                self.assertEqual(int(self.job(page, "sell-plates")["result"]), result)
                self.assertEqual(self.went(page)["credits", "kept", None, None], kept)
                self.assertEqual(sum(cost for _, cost in self.handed(page).values()), given)
                self.assertEqual(page["findings"], {"rows": [], "rest": None})

    def test_one_credit_goes_forward_and_one_plate_goes_back(self):
        credit = self.week(1, "--trace", "ore-1-1-fuel")
        self.assertEqual(ends(credit["ends"]["rows"], "cr"), {("sold", "cost-of-sales", "sell-plates", None): 20000})
        self.assertEqual([(row["entry"], row["from"]["name"], row["to"]["name"], int(row["amount"]), int(row["of"])) for row in credit["ahead"]["rows"] if row["unit"] == "cr"],
            [("ore-1-1-fuel", "bought", "stock", 20000, 20000), ("ore-1-1-burn", "stock", "fuel", 20000, 20000), ("ore-1-1-land", "fuel", "stock", 20000, 20000),
                ("plates-1-start", "stock", "stock", 20000, 20000), ("plates-1-done", "stock", "work-in-progress", 20000, 20000), ("plates-1-done", "work-in-progress", "stock", 20000, 20000),
                ("sale-1-2-start", "stock", "stock", 20000, 30000), ("sale-1-2-land", "stock", "stock", 20000, 30000), ("sale-1-2-paid", "stock", "cost-of-sales", 20000, 50000)])
        [sale] = [row for row in credit["ends"]["rows"] if row["unit"] == "cr"]
        self.assertEqual((sale["of"], sale["received"]), ("50000", "120000"))
        plate = self.week(1, "--trace", "sale-1-2-paid")
        self.assertEqual({(row["key"], row["entry"]): int(row["amount"]) for row in plate["starts"]["rows"]}, {("cr,bought,fuel,foundry,bring-ore,kestrel", "ore-1-1-fuel"): 20000,
            ("cr,paid,fees,foundry,smelt,yard", "plates-1-fee"): 10000, ("cr,bought,fuel,foundry,sell-plates,kestrel", "sale-1-2-fuel"): 20000, ("item:plate,made,plate,foundry,smelt,", "plates-1-done"): 100})
        self.assertEqual(plate["entry"]["evidence"], ["receipt-sale-1-2-paid"])


class Rules(Case):
    def test_goods_leave_a_shelf_in_proportion_to_who_brought_them(self):
        page = self.flows(books((1, "purpose=a place=aurora", *bought("ore", 10, 100)), (2, "purpose=b place=aurora", *bought("ore", 30, 500)), (3, "purpose=c place=aurora", *used("ore", 20, 300))), policy("a", "b", "c"))
        self.assertEqual(self.handed(page), {("a", "c", "ore"): (5, 50), ("b", "c", "ore"): (15, 250)})
        self.assertEqual([int(self.job(page, name)["stock"]) for name in "abc"], [50, 250, 0])
        self.assertEqual(self.lines(self.job(page, "c")["costs"]), {"supplies": 300})
        [shelf] = page["stock"]["rows"]
        self.assertEqual([shelf[name] for name in ("item", "place", "units", "cost", "job", "used", "by", "sinceMs", "last")], ["ore", "aurora", "20", "300", "b", "20", "c", str(3 * HOUR), "e3"])
        [shelf] = self.flows(books(*((at, f"purpose={name} place=aurora", *bought("ore", 10, 100)) for at, name in enumerate("ba"))), policy("a", "b"))["stock"]["rows"]
        self.assertEqual((shelf["job"], shelf["used"], shelf["by"]), ("a", "0", None))

    def test_goods_on_credit_come_from_whom_it_is_owed_to(self):
        page = self.flows(books((1, "purpose=a place=aurora", *bought("ore", 5, 50, payer="liability:payable party=vega"))), policy("a"))
        self.assertEqual([row["key"] for row in page["origins"]["rows"]], ["cr,bought,ore,aurora,a,vega", "item:ore,bought,ore,aurora,a,"])
        page = self.flows(books((1, "purpose=a", f"cr 9 {CASH} > expense:fee party=yard")), policy("a"))
        self.assertEqual([row["key"] for row in page["origins"]["rows"]], ["cr,paid,fees,,a,yard"])

    def test_goods_are_used_when_they_leave_the_place(self):
        aside, back = ("asset:stock item=fuel lot=-", "held:free lot=-"), ("asset:stock item=fuel", "held:reserved")
        shift = lambda units, near, far: (f"cr {units} {near[0]} > {far[0]}", f"item:fuel {units} {near[1]} > {far[1]}")
        made = books((1, "purpose=a place=aurora", *bought("fuel", 100, 100)), (2, "purpose=b place=aurora lot=ask-1", *shift(40, aside, back)),
            (3, "purpose=b place=aurora lot=ask-1", *(line.replace("held:free", "held:reserved") for line in sold("fuel", 10, 10, 30))),
            (4, "purpose=a place=aurora lot=ask-2", *shift(20, aside, back)), (5, "purpose=a place=aurora lot=ask-2", *shift(20, back, aside)), (6, "purpose=a place=aurora", *used("fuel", 5, 5)),
            (7, "purpose=c place=aurora", "cr 4 asset:stock item=fuel > asset:stock item=fuel place=borealis", "item:fuel 4 held:free > held:free place=borealis"),
            (8, "purpose=c place=aurora", "cr 2 asset:stock item=fuel > expense:loss", "item:fuel 2 held:free > out:lost"), (9, "purpose=a place=borealis", *used("fuel", 1, 1)),
            (10, "purpose=a place=borealis", "cr 1 expense:supplies > asset:stock item=fuel", "item:fuel 1 out:used > held:free"))
        made.add("e6/r2", 6, "purpose=a place=aurora", "cr 3 expense:supplies > asset:stock item=fuel", "item:fuel 3 out:used > held:free", corrects="e6", known=9)
        self.assertEqual(self.shelves(self.flows(made, policy("a", "b", "c"))), {("fuel", "aurora", None): ("52", "0", "52", "a", "16", "b"), ("fuel", "aurora", "ask-1"): ("30", "0", "30", "b", "0", None),
            ("fuel", "borealis", None): ("4", "0", "4", "c", "0", None)})

    def test_goods_set_aside_for_nobody_stay_on_their_shelf(self):
        shelf = [(hour, f"purpose={job} place=aurora", *bought("ore", 10, 100)) for hour, job in ((1, "a"), (2, "b"))]
        page = self.flows(books(*shelf, (3, "purpose=c place=aurora", "item:ore 10 held:free > held:reserved"), (4, "purpose=a place=aurora", *used("ore", 10, 100))), policy("a", "b", "c"))
        self.assertEqual((self.handed(page), self.shelves(page)), ({}, {("ore", "aurora", None): ("10", "0", "100", "b", "10", "a")}))

    def test_every_cost_has_a_shelf_and_every_unknown_cost_says_so(self):
        page = self.flows(books((1, "purpose=a place=aurora", "item:ore 5 in:mined > held:free"), (2, "purpose=a place=aurora", "item:bar 5 in:mined > held:free", "unpriced:bar 5 in:mined > held:free"),
            (3, "purpose=b place=aurora", f"cr 20 {CASH} > asset:stock item=plate"), (4, "purpose=a place=aurora", *bought("plate", 3, 30)), (5, "purpose=a place=aurora", *used("plate", 3, 30))), policy("a", "b"))
        self.assertEqual(self.shelves(page), {("ore", "aurora", None): ("5", "0", "0", "a", "0", None), ("bar", "aurora", None): ("5", "5", None, "a", "0", None), ("plate", "aurora", None): ("0", "0", "20", "b", "3", "a")})
        self.assertEqual({row["item"]: (row["sinceMs"], row["last"]) for row in page["stock"]["rows"]}, {"ore": (str(HOUR), "e1"), "bar": (str(2 * HOUR), "e2"), "plate": (str(5 * HOUR), "e5")})

    def test_a_job_uses_its_own_goods_first(self):
        page = self.flows(books((1, "purpose=a place=aurora", *bought("ore", 10, 100)), (2, "purpose=b place=aurora", *bought("ore", 30, 500)), (3, "purpose=b place=aurora", *used("ore", 20, 300))), policy("a", "b"))
        self.assertEqual((self.handed(page), int(self.job(page, "a")["stock"]), int(self.job(page, "b")["stock"])), ({}, 100, 200))

    def test_a_trip_sells_its_own_cargo_first(self):
        trip = lambda hour, lot: (hour, f"purpose=a lot={lot} place=aurora", f"cr 100 {CASH} > asset:wip:fuel", "cr 100 asset:wip:fuel > asset:stock item=ore lot=-", "item:ore 10 in:mined > held:free lot=-")
        rows = trip(1, "run-1"), trip(2, "run-2"), (3, "purpose=a lot=run-2 place=aurora", *(line.replace(" > expense", " lot=- > expense").replace("held:free", "held:free lot=-") for line in sold("ore", 10, 100, 500)))
        back = 4, "purpose=a lot=run-2 place=aurora", f"cr 200 {CASH} > revenue:goods item=ore", "cr 40 expense:goods item=ore > asset:stock item=ore lot=-", "item:ore 4 out:sold > held:free lot=-"
        for more, result, holds, received, units in (((), 400, 0, "500", "10"), ((back,), 240, 40, "300", "6")):
            page = self.flows(books(*rows, *more), policy("a"))
            self.assertEqual({row["id"]: (int(row["result"]), int(row["holds"])) for row in page["lots"]["rows"]}, {"run-1": (0, 100), "run-2": (result, holds)})
            [ore] = self.lot(page, "run-2")["gave"]
            self.assertEqual((ore["units"], ore["cost"], ore["received"], ore["sold"]["units"]), ("10", "100", received, units))

    def test_a_price_is_for_what_was_sold_and_for_nothing_beside_it(self):
        dug = [(hour, f"purpose=a lot={lot} place=quarry", *begun(lot), "item:ore 5 in:mined > held:transit place=-") for hour, lot in ((1, "run-1"), (2, "run-2"))]
        sale, raid = ("purpose=a place=aurora", f"cr 100 revenue:goods item=ore > {CASH}", "item:ore 5 held:transit lot=run-1 place=- > out:sold"), "item:ore 5 held:transit lot=run-2 place=- > out:lost lot=run-2"
        for more in ((3, *sale, raid),), ((3, "purpose=a", raid), (4, *sale, back(raid))):
            page = self.flows(books(*dug, *more), policy("a"))
            self.assertEqual([[row["received"] for row in self.lot(page, name)["gave"]] for name in ("run-1", "run-2")], [["100"], ["0"]])

    def test_more_leaves_than_was_there_and_the_next_delivery_fills_the_hole(self):
        page = self.flows(books((1, "purpose=a place=aurora", "item:ore 10 held:free > out:used"), (2, "purpose=b place=aurora", *bought("ore", 15, 150))), policy("a", "b"))
        self.assertEqual(self.went(page, "item:ore"), {("overdrawn", "stock", None, "a"): 10, ("bought", "stock", None, "b"): 15, ("stock", "used", None, "a"): 10, ("stock", "overdrawn", None, "b"): 10, ("stock", "kept", None, None): 5})
        self.assertEqual([(row["units"], row["cost"]) for row in page["stock"]["rows"]], [("5", "150")])

    def test_what_is_made_in_one_entry_takes_its_parts_first(self):
        page = self.flows(books((1, "purpose=mine place=foundry", *bought("ore", 10, 100)), (2, "purpose=smelt place=foundry", "item:plates 5 in:made > held:free", f"cr 20 {CASH} > asset:stock item=plates",
            "cr 100 asset:stock item=ore > asset:stock item=plates", "item:ore 10 held:free > out:spent")), policy("mine", "smelt"))
        self.assertEqual(self.handed(page), {("mine", "smelt", "ore"): (10, 100)})
        self.assertEqual([(row["item"], row["units"], row["cost"], row["job"]) for row in page["stock"]["rows"]], [("plates", "5", "120", "smelt")])
        self.assertEqual([(row["how"], row["item"], row["units"]) for row in self.job(page, "smelt")["got"]], [("made", "plates", "5")])

    def test_parts_that_pass_a_shelf_on_their_way_come_before_the_product(self):
        page = self.flows(books((1, "purpose=smelt lot=job-1 place=foundry", *begun("job-1", "job"), f"cr 100 {CASH} > asset:wip"), (2, "purpose=mine place=foundry", "cr 200 equity:opening > asset:stock item=ore"),
            (3, "purpose=smelt lot=job-1 place=foundry", "cr 200 asset:stock item=ore lot=- > asset:stock item=ore", "cr 200 asset:stock item=ore > asset:wip", "cr 90 asset:wip > asset:stock item=plates lot=-")), policy("mine", "smelt"))
        self.assertEqual({(row["key"].split(",")[1], end["name"]): int(end["amount"]) for row in page["origins"]["rows"] for end in row["ends"]["rows"]},
            {("paid", "stock"): 30, ("paid", "work-in-progress"): 70, ("opening", "stock"): 60, ("opening", "work-in-progress"): 140})

    def test_a_craft_waits_for_the_parts_that_another_makes_in_the_same_entry(self):
        page = self.flows(books((1, "purpose=smelt place=foundry", *bought("ore", 10, 100)), (2, "purpose=smelt place=foundry", "item:bar 5 held:free > out:spent", "item:plate 1 in:made > held:free", "item:ore 10 held:free > out:spent", "item:bar 5 in:made > held:free",
            "cr 100 asset:stock item=bar > asset:stock item=plate", "cr 100 asset:stock item=ore > asset:stock item=bar")), policy("smelt"))
        self.assertEqual(self.went(page, "item:bar"), {("made", "stock", None, "smelt"): 5, ("stock", "made-into", None, "smelt"): 5})
        self.assertEqual([(row["item"], row["units"], row["cost"]) for row in page["stock"]["rows"]], [("plate", "1", "100")])

    def test_a_craft_uses_what_another_made_in_the_same_tick(self):
        crafts = [(2, "purpose=smelt place=foundry", f"item:{made} 5 in:made > held:free", f"item:{part} 5 held:free > out:spent") for made, part in (("plate", "bar"), ("bar", "ore"))]
        page = self.flows(books(*((1, f"purpose={job} place=foundry", *bought(item, 5, 50)) for job, item in (("trade", "bar"), ("mine", "ore"))), *crafts), policy("trade", "mine", "smelt"))
        self.assertEqual(self.handed(page), {("mine", "smelt", "ore"): (5, 0)})

    def test_goods_that_make_more_of_themselves_are_used_before_the_new_ones_are_there(self):
        for tank, work in ("", ""), (" lot=tank-1", " lot=job-1"):
            page = self.flows(books((1, "purpose=mine place=foundry", *(line + tank for line in bought("fuel", 10, 100))),
                (2, f"purpose=refine place=foundry{work}", f"item:fuel 12 in:made > held:free{tank}", f"item:fuel 10 held:free{tank} > out:spent")), policy("mine", "refine"))
            self.assertEqual(self.handed(page), {("mine", "refine", "fuel"): (10, 0)})
            self.assertEqual([(row["job"], row["units"]) for row in page["stock"]["rows"]], [("refine", "12")])

    def test_goods_that_arrive_and_leave_in_one_entry_arrive_first(self):
        page = self.flows(books((1, "purpose=a place=aurora", *bought("ore", 10, 100)), (2, "purpose=b place=aurora", *used("ore", 4, 40), *bought("ore", 10, 100))), policy("a", "b"))
        self.assertEqual((self.handed(page), int(self.job(page, "a")["stock"]), int(self.job(page, "b")["stock"])), ({}, 100, 60))

    def test_goods_that_arrive_beside_a_craft_are_there_for_it(self):
        for how, payer in ("bought", CASH), ("mined", "asset:wip"):
            page = self.flows(books((1, "purpose=mine place=foundry", *bought("ore", 10, 100)), (2, "purpose=smelt lot=job-1 place=foundry", *begun("job-1", "job"), f"cr 300 {CASH} > asset:wip"),
                (3, "purpose=smelt lot=job-1 place=foundry", f"cr 300 {payer} > asset:stock item=ore lot=-", f"item:ore 10 in:{how} > held:free lot=-", "cr 200 asset:stock item=ore lot=- > asset:wip", "item:ore 10 held:free lot=- > out:spent",
                    "item:plates 5 in:made > held:free lot=-", "cr 500 asset:wip > asset:stock item=plates lot=-")), policy("mine", "smelt"))
            self.assertEqual(self.handed(page), {}, how)

    def test_what_a_craft_made_is_there_for_the_sale_beside_it(self):
        page = self.flows(books((1, "purpose=mine place=foundry", *bought("ore", 10, 100), *bought("plates", 5, 900)), (2, "purpose=smelt place=foundry", "item:ore 10 held:free > out:spent", "cr 100 asset:stock item=ore > asset:stock item=plates",
            "item:plates 5 in:made > held:free", *sold("plates", 5, 100, 400))), policy("mine", "smelt"))
        self.assertEqual(self.handed(page), {("mine", "smelt", "ore"): (10, 100)})

    def test_within_one_tick_goods_come_in_before_they_go_out(self):
        shelves = (1, "purpose=a place=aurora", "item:ore 5 in:mined > held:free"), (1, "purpose=b place=borealis", "item:ore 6 in:mined > held:free")
        for lines in permutations(("item:ore 5 held:free place=aurora > out:used purpose=c", "item:ore 5 held:free place=borealis > held:free place=aurora purpose=b")):
            for rows in [(2, "", *lines)], [(2, "", line) for line in lines]:
                self.assertEqual(self.handed(self.flows(books(*shelves, *rows), policy("a", "b", "c"))), {("a", "c", "ore"): (3, 0), ("b", "c", "ore"): (2, 0)})

    def test_a_tick_puts_a_purchase_a_craft_and_a_sale_in_their_order(self):
        rows = (1, "purpose=buy place=foundry", *bought("ore", 10, 100)), (1, "purpose=sell place=foundry", *sold("plates", 5, 100, 400)), (1, "purpose=smelt place=foundry", "item:plates 5 in:made > held:free", "item:ore 10 held:free > out:spent",
            "cr 100 asset:stock item=ore > asset:stock item=plates")
        for order in permutations(rows):
            page = self.flows(books(*order), policy("buy", "sell", "smelt"))
            self.assertEqual(self.handed(page), {("buy", "smelt", "ore"): (10, 100), ("smelt", "sell", "plates"): (5, 100)})
            self.assertEqual(self.went(page, "item:ore"), {("bought", "stock", None, "buy"): 10, ("stock", "made-into", None, "smelt"): 10})

    def test_to_and_fro_in_one_tick_begins_where_the_goods_are(self):
        dug = lambda job, place: (1, f"purpose={job} place={place}", "item:ore 10 in:mined > held:free")
        there, again = [(2, f"purpose={job}", f"item:ore 10 held:free place={near} > held:free place={far}") for near, far, job in (("aurora", "borealis", "c"), ("borealis", "aurora", "d"))]
        told = lambda *rows: self.flows(books(*rows), policy("a", "b", "c", "d"))
        for order in permutations((there, again)):
            page = told(dug("a", "aurora"), *order)
            self.assertEqual((self.handed(page), self.went(page, "item:ore")), ({("a", "c", "ore"): (10, 0), ("c", "d", "ore"): (10, 0)}, {("mined", "stock", None, "a"): 10, ("stock", "kept", None, None): 10}))
        both = dug("a", "aurora"), dug("b", "borealis")
        self.assertEqual(self.handed(told(*both, there, again)), {("a", "c", "ore"): (10, 0), ("b", "d", "ore"): (5, 0), ("c", "d", "ore"): (5, 0)})
        self.assertEqual(self.handed(told(*both, again, there)), {("b", "d", "ore"): (10, 0), ("a", "c", "ore"): (5, 0), ("d", "c", "ore"): (5, 0)})
        self.assertEqual(self.went(told(again, there), "item:ore"), {("overdrawn", "stock", None, "d"): 10, ("stock", "overdrawn", None, "c"): 10})

    def test_goods_that_are_moved_twice_and_used_in_one_tick_are_missing_once(self):
        for order in permutations([(1, "purpose=a", f"item:ore 10 held:free place={near} > {far}") for near, far in (("quarry", "held:free place=foundry"), ("foundry", "held:free place=aurora"), ("aurora", "out:used"))]):
            self.assertEqual(self.went(self.flows(books(*order), policy("a")), "item:ore"), {("overdrawn", "stock", None, "a"): 10, ("stock", "used", None, "a"): 10})

    def test_a_count_comes_last_in_its_tick(self):
        shelf = [(1, f"purpose={job} place=aurora", *bought("ore", 10, 100)) for job in "ab"]
        short, spent = (2, "place=aurora", "cr 40 asset:stock item=ore > equity:unidentified item=ore", "item:ore 4 held:free > out:missing"), (2, "purpose=b place=aurora", *used("ore", 10, 100))
        extra, more = (2, "purpose=c place=aurora", "item:ore 5 in:found > held:free"), (2, "purpose=b place=aurora", "item:ore 25 held:free > out:used")
        told = lambda *rows: self.flows(books(*shelf, *rows), policy("a", "b", "c"))
        for order in permutations((0, 1)):
            page = told(*((short, spent)[at] for at in order))
            self.assertEqual((self.handed(page), [self.job(page, name)["missing"] for name in "ab"]), ({}, ["40", "0"]))
            self.assertEqual(self.handed(self.flows(books(shelf[0], *((extra, spent)[at] for at in order)), policy("a", "b", "c"))), {("a", "b", "ore"): (10, 100)})
            page = told(*((extra, more)[at] for at in order))
            self.assertEqual((self.handed(page), self.went(page, "item:ore")), ({("a", "b", "ore"): (10, 0), ("c", "b", "ore"): (5, 0)},
                {("bought", "stock", None, "a"): 10, ("bought", "stock", None, "b"): 10, ("unexplained", "stock", None, "c"): 5, ("stock", "used", None, "b"): 25}))

    def test_nothing_waits_for_what_a_count_finds(self):
        shelves = [(1, f"purpose={job} place={place}", "item:ore 10 in:mined > held:free") for job, place in (("a", "borealis"), ("b", "aurora"))]
        tick = (2, "purpose=c place=aurora", "item:ore 10 held:free > out:used"), (2, "purpose=a", "item:ore 10 held:free place=borealis > held:free place=aurora"), (2, "place=borealis", "item:ore 1 in:found > held:free")
        for order in permutations(tick):
            self.assertEqual(self.handed(self.flows(books(*shelves, *order), policy("a", "b", "c"))), {("a", "c", "ore"): (5, 0), ("b", "c", "ore"): (5, 0)})

    def test_a_count_and_its_explanation_can_stand_in_one_tick(self):
        page = self.flows(books((1, "purpose=a place=aurora", *bought("ore", 10, 100)), (2, "purpose=a place=aurora", "item:ore 4 held:free > out:missing", "cr 40 asset:stock item=ore > equity:unidentified item=ore"),
            (2, "purpose=b place=aurora", "item:ore 4 out:missing > out:given clears=e2:0", "cr 40 equity:unidentified item=ore > expense:aid item=ore clears=e2:1")), policy("a", "b"))
        self.assertEqual((page["gaps"], self.went(page, "item:ore")), (NO_GAP, {("bought", "stock", None, "a"): 10, ("stock", "given", None, "b"): 4, ("stock", "kept", None, None): 6}))
        self.assertEqual({row["key"].split(",")[1]: ends(row["ends"]["rows"]) for row in page["origins"]["rows"] if row["key"].startswith("item:ore,")}, {"bought": {("held", "free", "a", "aurora"): 6, ("given", "given", "b", None): 4}})

    def test_goods_that_a_record_brings_back_are_there_for_all_in_that_tick(self):
        dug = [(1, f"purpose={job} place=aurora", f"item:ore {units} in:mined > held:free") for job, units in (("a", 10), ("b", 4))]
        page = self.flows(books(*dug, (2, "purpose=b place=aurora", "item:ore 4 held:free > out:missing"), (3, "purpose=c place=aurora", "item:ore 10 held:free > out:used"),
            (3, "purpose=b place=aurora", "item:ore 4 out:missing > held:free clears=e3:0")), policy("a", "b", "c"))
        self.assertEqual(self.handed(page), {("a", "b", "ore"): (3, 0), ("a", "c", "ore"): (5, 0), ("b", "c", "ore"): (5, 0)})

    def test_two_sales_in_one_tick_have_their_own_prices(self):
        dug = [(1, f"purpose=a lot={lot} place=quarry", *begun(lot), "item:ore 5 in:mined > held:transit place=-") for lot in ("run-1", "run-2")]
        sales = [(2, "purpose=a place=aurora", f"cr {price} revenue:goods item=ore > {CASH}", f"item:ore 5 held:transit lot={lot} place=- > out:sold") for lot, price in (("run-1", 100), ("run-2", 300))]
        page = self.flows(books(*dug, *sales), policy("a"))
        self.assertEqual({row["id"]: [gave["received"] for gave in row["gave"]] for row in page["lots"]["rows"]}, {"run-1": ["100"], "run-2": ["300"]})

    def test_entries_of_one_tick_are_named_once_and_in_their_order(self):
        rows = [(0, "", OPEN), (1, "purpose=a", "item:ore 5 held:free place=aurora > out:used"), (1, "purpose=a", "item:ore 5 in:mined place=quarry > out:used", "item:ore 5 held:free place=borealis > out:used"),
            (1, "purpose=a", *(f"item:ore 9 in:mined > held:free place={place}" for place in ("aurora", "borealis")))]
        page = self.flows(books(*rows), policy("a"))
        [used] = [row for row in page["went"]["rows"] if row["to"] == "used"]
        self.assertEqual((used["amount"], used["count"], used["entries"]), ("15", "2", ["e2", "e3"]))
        self.assertEqual({row["place"]: row["last"] for row in page["stock"]["rows"]}, {"aurora": "e2", "borealis": "e3"})

    def test_of_two_that_take_from_one_shelf_the_first_in_the_file_takes_first(self):
        both, gone, back = [(1, f"purpose={job} place=aurora", "item:ore 5 in:mined > held:free") for job in "ab"], (2, "", "item:ore 5 held:free place=aurora > out:used purpose=c"), (2, "", "item:ore 5 held:free place=aurora > in:bought purpose=b")
        self.assertEqual(self.handed(self.flows(books(*both, gone, back), policy("a", "b", "c"))), {("a", "c", "ore"): (3, 0), ("b", "c", "ore"): (2, 0), ("a", "b", "ore"): (2, 0)})
        self.assertEqual(self.handed(self.flows(books(*both, back, gone), policy("a", "b", "c"))), {("a", "c", "ore"): (5, 0)})

    def test_what_is_found_never_makes_up_for_what_is_missing(self):
        rows = [(0, "", OPEN), (1, "purpose=a", f"cr 50 {CASH} > equity:unidentified"), (2, "purpose=a", f"cr 30 equity:unidentified > {CASH}"), (3, "purpose=a place=aurora", *bought("ore", 10, 100)),
            (4, "purpose=a place=aurora", "cr 40 asset:stock item=ore > equity:unidentified item=ore", "item:ore 4 held:free > out:missing")]
        page = self.flows(books(*rows), policy("a"))
        self.assertEqual(page["gaps"], {**NO_GAP, "creditsFound": "30", "creditsMissing": "50", "goodsMissing": "40"})
        self.assertEqual([self.job(page, "a")[name] for name in ("found", "missing", "result")], ["30", "90", "0"])

    def test_a_record_that_explains_credits_closes_the_gap_of_the_job_that_missed_them(self):
        rows = (0, "", OPEN), (1, "purpose=a", f"cr 50 {CASH} > equity:unidentified:missing"), (2, "purpose=b", "cr 20 equity:unidentified:missing > expense:fee clears=e2:0"), (3, "purpose=b", f"cr 30 equity:unidentified:missing > {CASH} clears=e2:0")
        page = self.flows(books(*rows[:3]), policy("a", "b"))
        self.assertEqual((page["gaps"], self.job(page, "a")["missing"], self.lines(self.job(page, "b")["costs"])), ({**NO_GAP, "creditsMissing": "30"}, "30", {"fees": 20}))
        self.assertEqual(self.went(page), {("opening", "credits", None, None): 100000, ("credits", "unexplained", "missing", "a"): 30, ("credits", "fees", None, "b"): 20, ("credits", "kept", None, None): 99950})
        self.assertEqual(self.went(self.flows(books(*rows), policy("a", "b"))), {("opening", "credits", None, None): 100000, ("credits", "fees", None, "b"): 20, ("credits", "kept", None, None): 99980})
        later = self.flows(books(*rows), policy("a", "b", start=1, stop=9))
        self.assertEqual((later["gaps"], self.lines(self.job(later, "b")["costs"])), ({**NO_GAP, "olderExplained": "50"}, {"fees": 20}))
        self.assertEqual(self.went(later), {("opening", "credits", None, None): 99950, ("unexplained", "credits", "missing", "b"): 30, ("credits", "kept", None, None): 99980})

    def test_a_record_that_explains_goods_closes_the_gap_it_names_and_no_other(self):
        missed = lambda hour, place, units, cost: (hour, f"place={place}", f"cr {cost} asset:stock item=ore > equity:unidentified:missing item=ore", f"item:ore {units} held:free > out:missing")
        rows = (1, "purpose=a place=aurora", *bought("ore", 10, 100)), (1, "purpose=b place=borealis", *bought("ore", 10, 100)), missed(2, "aurora", 4, 40), missed(3, "borealis", 5, 50)
        given_up = 4, "place=aurora", "cr 30 equity:unidentified:missing item=ore > expense:shrinkage item=ore clears=e3:0", "item:ore 3 out:missing > out:lost clears=e3:1"
        page = self.flows(books(*rows, given_up), policy("a", "b"))
        self.assertEqual({name: (self.job(page, name)["missing"], self.job(page, name)["result"], self.job(page, name)["stock"]) for name in "ab"}, {"a": ("10", "-30", "60"), "b": ("50", "0", "50")})
        self.assertEqual({way: units for way, units in self.went(page, "item:ore").items() if way[0] == "stock"}, {("stock", "lost", None, "a"): 3, ("stock", "unexplained", None, "a"): 1, ("stock", "unexplained", None, "b"): 5, ("stock", "kept", None, None): 11})
        self.assertEqual([(row["kind"], row["amount"], row["place"], row["entries"]) for row in page["findings"]["rows"]], [("unexplained", "50", "borealis", ["e4"]), ("loss", "30", None, ["e5"]), ("unexplained", "10", "aurora", ["e3"])])
        made = books(*rows, given_up)
        made.add("e5/r2", 4, "place=aurora", "cr 30 expense:shrinkage item=ore > equity:unidentified:missing item=ore", "item:ore 3 out:lost > out:missing", corrects="e5", known=6)
        self.assertEqual({name: self.job(self.flows(made, policy("a", "b")), name)["missing"] for name in "ab"}, {"a": "40", "b": "50"})

    def test_lines_of_one_entry_between_the_same_shelves_are_one_gap_each_way(self):
        lines = "item:ore 4 held:free > out:missing", "item:ore 5 held:free > out:missing", f"cr 50 {CASH} > equity:unidentified", f"cr 30 equity:unidentified > {CASH}"
        page = self.flows(books((0, "", OPEN), (1, "purpose=a place=aurora", *bought("ore", 10, 100)), (2, "place=aurora", *lines),
            (3, "place=aurora", "item:ore 3 out:missing > out:lost clears=e3:1", "item:ore 4 out:missing > held:free clears=e3:0", "cr 30 revenue:service > equity:unidentified clears=e3:3")), policy("a"))
        self.assertEqual({way: units for way, units in self.went(page, "item:ore").items() if way[0] == "stock"}, {("stock", "lost", None, "a"): 3, ("stock", "unexplained", None, "a"): 2, ("stock", "kept", None, None): 5})
        self.assertEqual(page["gaps"], {**NO_GAP, "creditsMissing": "50"})
        self.assertEqual(self.went(page), {("opening", "credits", None, None): 100000, ("credits", "stock", "ore", "a"): 100, ("credits", "unexplained", None, None): 50, ("services", "credits", None, None): 30, ("credits", "kept", None, None): 99880})

    def test_a_receipt_for_what_was_found_says_where_the_credits_went(self):
        rows = (1, "place=aurora", "cr 90 equity:unidentified:found item=ore > asset:stock item=ore", "item:ore 9 in:found > held:free"), (2, "purpose=a place=aurora", f"cr 90 {CASH} > equity:unidentified:found item=ore clears=e1:0", "item:ore 9 in:bought > in:found clears=e1:1")
        page = self.flows(books(rows[0]), policy("a"))
        self.assertEqual((page["gaps"]["goodsFound"], self.went(page, "item:ore"), {row["key"]: (row["added"], ends(row["ends"]["rows"])) for row in page["origins"]["rows"]}), ("90", {("unexplained", "stock", None, None): 9, ("stock", "kept", None, None): 9},
            {"cr,unexplained,ore,aurora,,": ("90", {("held", "stock", None, "aurora"): 90}), "item:ore,unexplained,ore,aurora,,": ("9", {("held", "free", None, "aurora"): 9})}))
        page = self.flows(books(*rows), policy("a"))
        self.assertEqual((set(page["gaps"].values()), self.went(page), self.went(page, "item:ore"), page["findings"]["rows"]), ({"0"}, {("credits", "stock", "ore", "a"): 90, ("kept", "credits", None, None): 90},
            {("bought", "stock", None, "a"): 9, ("stock", "kept", None, None): 9}, []))

        page = self.flows(books(*rows), policy("a", start=1))
        self.assertEqual((page["gaps"], self.went(page)), ({**NO_GAP, "olderExplained": "-90"}, {("credits", "stock", "ore", "a"): 90, ("kept", "credits", None, None): 90}))

    def test_what_was_found_and_is_gone_again_is_no_new_gap(self):
        page = self.flows(books((1, "purpose=a place=aurora", "item:ore 9 in:found > held:free"), (2, "purpose=a place=aurora", "item:ore 3 held:free > in:found clears=e1:0", "item:ore 2 held:free > in:found")), policy("a"))
        self.assertEqual(self.went(page, "item:ore"), {("unexplained", "stock", None, "a"): 6, ("stock", "unexplained", None, "a"): 2, ("stock", "kept", None, None): 4})
        self.assertEqual([(row["what"], row["amount"], row["entries"]) for row in page["findings"]["rows"]], [("found", "6", ["e1"]), ("missing", "2", ["e2"])])

    def test_missing_goods_that_turn_up_again_are_the_old_ones(self):
        page = self.flows(books((3, "purpose=a place=aurora", *bought("ore", 10, 100)), (4, "place=aurora", "cr 40 asset:stock item=ore > equity:unidentified item=ore", "item:ore 4 held:free > out:missing"),
            (5, "place=aurora", "cr 40 equity:unidentified item=ore > asset:stock item=ore clears=e2:0", "item:ore 4 out:missing > held:free")), policy("a"))
        self.assertEqual((set(page["gaps"].values()), int(self.job(page, "a")["stock"])), ({"0"}, 100))
        [origin] = [row for row in page["origins"]["rows"] if row["key"].startswith("cr,")]
        self.assertEqual((origin["key"], ends(origin["ends"]["rows"])), ("cr,bought,ore,aurora,a,", {("held", "stock", "a", "aurora"): 100}))

    def test_missing_goods_that_turn_up_later_stand_with_what_was_found(self):
        page = self.flows(books((1, "purpose=a place=aurora", *bought("ore", 10, 100)), (2, "purpose=a place=aurora", "item:ore 5 held:free > out:missing"), (4, "purpose=a place=aurora", "item:ore 3 in:found > held:free"),
            (5, "purpose=a place=aurora", "item:ore 4 out:missing > held:free clears=e2:0"), (6, "purpose=a place=aurora", "item:ore 2 in:found > held:free", "item:ore 1 out:missing > held:free clears=e2:0")), policy("a", start=3))
        self.assertEqual([(row["from"], row["to"], row["job"], row["amount"], row["count"], row["entries"]) for row in page["went"]["rows"] if row["unit"] == "item:ore"],
            [("opening", "stock", None, "5", "0", []), ("stock", "kept", None, "15", "0", []), ("unexplained", "stock", "a", "10", "3", ["e3", "e4", "e5"])])

    def test_a_correction_stands_in_the_place_of_what_it_corrects(self):
        made = books((1, "purpose=a", paid(100, "fee")), (2, "purpose=a", paid(7, "tax")))
        made.add("e1/r2", 1, "purpose=b", f"cr 100 expense:fee purpose=a > {CASH}", f"cr 60 {CASH} > expense:fee", corrects="e1", known=5)
        made.add("e2/r2", 2, "purpose=a", f"cr 7 expense:tax > {CASH}", corrects="e2", known=5)
        page = self.flows(made, policy("a", "b"))
        self.assertEqual([self.lines(self.job(page, name)["costs"]) for name in "ab"], [{}, {"fees": 60}])
        [fee] = self.job(page, "b")["costs"]
        self.assertEqual(fee["entries"], ["e1"])
        for name, said in ("e1/r2", "e1"), ("fix/r2d", "fix/r2d"), ("fix/r", "fix/r"):
            named = books((1, "purpose=a", paid(100, "fee")))
            named.add(name, 1, "purpose=a", f"cr 40 expense:fee > {CASH}", corrects="e1", known=5)
            [fee] = self.job(self.flows(named, policy("a")), "a")["costs"]
            self.assertEqual((fee["amount"], fee["entries"]), ("60", [said]))
        before = self.flows(made, policy("a", "b", start=0, stop=4))
        self.assertEqual([self.lines(self.job(before, name)["costs"]) for name in "ab"], [{"fees": 100, "tax": 7}, {}])

    def test_a_file_may_name_a_correction_before_what_it_corrects(self):
        made = books((1, "purpose=a", paid(100, "fee")), (2, "purpose=a", paid(7, "tax")))
        made.add("e1/r2", 1, "purpose=a", f"cr 100 expense:fee > {CASH}", paid(60, "fee"), corrects="e1", known=5)
        made.add("e1/r3", 1, "purpose=b", f"cr 60 expense:fee purpose=a > {CASH}", paid(30, "fee"), corrects="e1/r2", known=6)
        for order in permutations(made.rows):
            made.rows = list(order)
            page = self.flows(made, policy("a", "b"))
            self.assertEqual((page["entries"], *(self.lines(self.job(page, name)["costs"]) for name in "ab")), ("2", {"tax": 7}, {"fees": 30}), [row["id"] for row in order])

    def test_a_corrected_entry_reads_as_if_it_had_been_right_at_first(self):
        at, lines = "purpose=a place=aurora", (*bought("ore", 10, 100), "item:ore 4 held:free > out:used", "item:ore 1 out:used > held:free", paid(9, "fee"), back(paid(2, "fee")))
        wrong = books((1, at, paid(70, "tax")), (2, at, *used("ore", 3, 30)))
        wrong.add("e1/r2", 1, at, back(paid(70, "tax")), *lines, corrects="e1", known=2)
        self.assertEqual(*(self.flows(made, policy("a")) for made in (wrong, books((1, at, *lines), (2, at, *used("ore", 3, 30))))))

    def test_a_correction_changes_the_line_it_means_and_no_other(self):
        missed = lambda hour, job, amount: (hour, f"purpose={job}", f"cr {amount} {CASH} > equity:unidentified")
        back = lambda amount, entry: f"cr {amount} equity:unidentified > {CASH} clears={entry}:0"
        made = books((0, "", OPEN), missed(1, "a", 100), missed(2, "b", 50), (3, "purpose=a", back(60, "e2"), back(10, "e3"), f"cr 5 {CASH} > equity:unidentified", paid(9, "fee")))
        made.add("e4/r2", 3, "purpose=a", back(20, "e3"), f"cr 12 expense:fee > {CASH}", corrects="e4", known=5)
        page = self.flows(made, policy("a", "b"))
        self.assertEqual({name: (self.job(page, name)["missing"], self.lines(self.job(page, name)["costs"])) for name in "ab"}, {"a": ("45", {"fees": -3}), "b": ("20", {})})
        made = books((1, "purpose=a", paid(50, "fee")), (2, "purpose=a", f"cr 9 expense:supplies > {CASH}"))
        made.add("e2/r2", 2, "purpose=a", "cr 4 expense:fee > expense:supplies", corrects="e2", known=5)
        self.assertEqual(self.lines(self.job(self.flows(made, policy("a")), "a")["costs"]), {"fees": 46, "supplies": -5})
        both = lambda size: (f"cr {size} {CASH} > equity:unidentified", f"cr {size} equity:unidentified > {CASH}")
        made = books((1, "purpose=a", *both(60)))
        made.add("e1/r2", 1, "purpose=a", *both(60), *both(40), corrects="e1", known=5)
        found = self.job(self.flows(made, policy("a")), "a")
        self.assertEqual((found["found"], found["missing"]), ("40", "40"))

    def test_an_entry_without_a_time_is_named_and_left_out(self):
        page = self.flows(books((None, "purpose=a", paid(100, "fee")), (2, "purpose=a", paid(7, "tax"))), policy("a"))
        self.assertEqual((page["undated"], page["entries"], self.lines(self.job(page, "a")["costs"])), (["e1"], "1", {"tax": 7}))
        made = books((1, "purpose=a", paid(100, "fee")), (2, "purpose=a", paid(7, "tax")))
        made.add("e1/r2", 1, "purpose=a", f"cr 100 expense:fee > {CASH}", corrects="e1")["admittedMs"] = None
        self.assertEqual([self.flows(made, policy("a"))[name] for name in ("undated", "entries")], [["e1"], "1"])

    def test_what_explains_a_gap_without_a_time_moves_no_credits(self):
        made = books((0, "", OPEN))
        made.add("e2", None, "purpose=a", f"cr 50 {CASH} > equity:unidentified:missing", known=1)
        made.add("e3", 2, "purpose=b", "cr 20 equity:unidentified:missing > expense:fee clears=e2:0")
        page = self.flows(made, policy("a", "b"))
        self.assertEqual((page["undated"], page["gaps"], self.lines(self.job(page, "b")["costs"])), (["e2"], {**NO_GAP, "olderExplained": "20"}, {"fees": 20}))
        self.assertEqual(self.went(page), {("opening", "credits", None, None): 100000, ("credits", "kept", None, None): 100000})

    def test_goods_that_were_missing_before_the_period_became_credits_in_it(self):
        gone = 2, "purpose=a place=aurora", "cr 100 asset:stock item=ore > equity:unidentified item=ore", "item:ore 10 held:free > out:missing"
        told = 4, "purpose=a place=aurora", f"cr 100 equity:unidentified item=ore > {CASH} clears=e3:0", "item:ore 10 out:missing > out:sold clears=e3:1"
        page = self.flows(books((0, "", OPEN), (1, "purpose=a place=aurora", *bought("ore", 10, 100)), gone, told), policy("a", start=3))
        self.assertEqual(self.went(page), {("opening", "credits", None, None): 99900, ("stock", "credits", "ore", "a"): 100, ("credits", "kept", None, None): 100000})

    def test_a_record_explains_the_gap_as_it_was_corrected(self):
        made = books((1, "purpose=a", paid(20, "fee")), (3, "purpose=b", "cr 20 equity:unidentified > expense:tax clears=e1/r2:1"))
        made.add("e1/r2", 1, "purpose=a", f"cr 20 expense:fee > {CASH}", f"cr 20 {CASH} > equity:unidentified", corrects="e1", known=2)
        page = self.flows(made, policy("a", "b"))
        self.assertEqual((page["gaps"], self.lines(self.job(page, "b")["costs"])), (NO_GAP, {"tax": 20}))
        made = books((1, "purpose=a", f"cr 10 {CASH} > equity:unidentified"), (3, "purpose=b", "cr 10 equity:unidentified > expense:fee clears=e1:0"))
        made.add("e1/r2", 1, "purpose=a", f"cr 15 equity:unidentified > {CASH}", corrects="e1", known=2)
        self.assertEqual(self.flows(made, policy("a", "b"))["gaps"], {**NO_GAP, "creditsFound": "15"})

    def test_a_period_begins_with_what_was_there(self):
        page = self.flows(books((1, "purpose=a place=aurora", OPEN, *bought("ore", 10, 100)), (2, "purpose=a place=aurora", *sold("ore", 4, 40, 90)), (12, "purpose=b place=aurora", *used("ore", 5, 50)),
            (13, "purpose=a place=aurora", f"cr 90 {CASH} > revenue:goods item=ore", "cr 40 expense:goods item=ore > asset:stock item=ore", "item:ore 4 out:sold > held:free")), policy("a", "b", start=10))
        self.assertEqual(self.went(page), {("opening", "credits", None, None): 99990, ("credits", "sales", "ore", "a"): 90, ("credits", "kept", None, None): 99900})
        self.assertEqual(self.went(page, "item:ore"), {("opening", "stock", None, None): 6, ("stock", "used", None, "b"): 5, ("sold", "stock", None, "a"): 4, ("stock", "kept", None, None): 5})
        self.assertEqual(self.handed(page), {("a", "b", "ore"): (5, 50)})
        [origin] = [row for row in page["origins"]["rows"] if row["key"] == "cr,bought,ore,aurora,a,"]
        self.assertEqual((origin["opening"], origin["added"], ends(origin["ends"]["rows"])), ("60", "0", {("used", "supplies", "b", None): 50, ("sold", "cost-of-sales", "a", None): -40, ("held", "stock", "a", "aurora"): 50}))
        self.assertEqual((int(self.job(page, "a")["result"]), int(self.job(page, "b")["result"])), (-50, -50))

    def test_entries_count_in_the_order_of_their_hours(self):
        made = books((4, "purpose=b place=aurora", "item:ore 5 held:free > out:used"))
        made.add("late", 3, "purpose=a place=aurora", "item:ore 5 in:mined > held:free", known=9)
        page = self.flows(made, policy("a", "b"))
        self.assertEqual((self.went(page, "item:ore"), self.handed(page)), ({("mined", "stock", None, "a"): 5, ("stock", "used", None, "b"): 5}, {("a", "b", "ore"): (5, 0)}))

    def test_a_job_that_the_policy_does_not_know_has_a_row_wherever_the_books_name_it(self):
        used = 3, "purpose=a place=aurora", "item:ore 5 held:free > out:used"
        for line, *more in ((paid(9, "fee"),), (f"ms {HOUR} time:available > time:work",), ("metric:bars 4 outcome:measured > outcome:achieved",), (f"cr 9 {CASH} > asset:lent lot=loan-1",), (f"cr 9 {CASH} > equity:unidentified",),
                ("cr 9 asset:lent lot=loan-1 > equity:unidentified",),
                (f"cr 9 {CASH} > asset:stock item=ore", 2), ("item:ore 5 in:mined > held:free", 2, used)):
            with self.subTest(line=line):
                page = self.flows(books((1, "purpose=x place=aurora", line), *more[1:]), policy("a", start=more[0] if more else 0))
                self.assertEqual([row["id"] for row in page["jobs"]][:2], ["a", "x"])

    def test_what_comes_after_the_period_changes_nothing(self):
        rows = [(0, "", OPEN), (1, "purpose=a place=aurora", *bought("ore", 10, 100)), (2, "purpose=b place=aurora", "item:ore 4 held:free > held:reserved lot=ask-1"), (3, "purpose=b lot=ask-1", "cr 50 memo:contra > memo:committed"),
            (4, "purpose=b place=aurora", *used("ore", 5, 50))]
        later = (6, "purpose=a place=aurora lot=ask-1", f"cr 5 {CASH} > asset:stock item=ore"), (7, "purpose=b lot=ask-1", f"cr 50 {CASH} > asset:restricted"), (8, "purpose=c place=aurora", *ship("ship:1", 9))
        one, other = (self.flows(books(*rows, *more), policy("a", purpose("b", revisions=[(0, "active", 10)]), stop=5)) for more in ((), later))
        self.assertEqual(one, other)
        self.assertEqual(([row["kind"] for row in one["findings"]["rows"]], self.shelves(one)[("ore", "aurora", None)][0]), (["over-budget"], "5"))

    def test_a_period_holds_its_last_hour_and_not_its_first(self):
        made = books(*((hour, "purpose=a", paid(amount, "fee")) for hour, amount in ((2, 1), (3, 10), (5, 100), (6, 1000))))
        for known, amount in (7, 10_000), (8, 100_000):
            made.add(f"late-{known}", 4, "purpose=a", paid(amount, "fee"), known=known)
        self.assertEqual(self.lines(self.job(self.flows(made, policy("a", start=2, stop=5, known=7)), "a")["costs"]), {"fees": 10_110})

    def test_a_trip_that_ended_when_the_period_began_belongs_to_the_one_before(self):
        made = books((1, "purpose=a lot=run-1", *begun("run-1"), f"cr 10 {CASH} > asset:wip:fuel"), (3, "purpose=a lot=run-1", "cr 10 asset:wip:fuel > expense:fuel", *done("run-1")))
        self.assertEqual([[row["id"] for row in self.flows(made, policy("a", start=start))["lots"]["rows"]] for start in (2, 3)], [["run-1"], []])

    def test_a_refund_is_less_cost_and_a_bill_without_a_job_stays_apart(self):
        page = self.flows(books((0, "", OPEN), (1, "purpose=a", paid(20, "fee"), paid(30, "fee")), (2, "purpose=a", f"cr 20 expense:fee > {CASH}"), (3, "", paid(90, "upkeep")), (4, "", paid(30, "tax purpose=a"), paid(60, "tax purpose=b"))), policy("a", "b"))
        self.assertEqual(self.went(page), {("opening", "credits", None, None): 100000, ("credits", "fees", None, "a"): 30, ("credits", "upkeep", None, None): 90, ("credits", "tax", None, "a"): 30, ("credits", "tax", None, "b"): 60,
            ("credits", "kept", None, None): 99790})
        built = self.flows(books((1, "purpose=a lot=job-1", *begun("job-1", "job"), f"cr 20 {CASH} > asset:wip:fee"), (2, "purpose=a lot=job-1", f"cr 5 asset:wip:fee > {CASH}")), policy("a"))
        self.assertEqual(self.went(built), {("credits", "fees", None, "a"): 15, ("kept", "credits", None, None): 15})
        self.assertEqual((self.job(page, None)["title"], self.job(page, None)["verdict"]), ("No purpose", "unknown"))
        self.assertEqual([(row["amount"], row["count"], row["entries"]) for row in self.job(page, "a")["costs"]], [("30", "2", ["e2", "e3"]), ("30", "1", ["e5"])])

    def test_debts_claims_and_owners_are_not_results(self):
        page = self.flows(books((1, "party=vega", f"cr 500 liability:borrowed lot=loan-1 > {CASH}"), (2, "party=vega", f"cr 900 equity:contributed > {CASH}"), (3, "party=vega", f"cr 200 {CASH} > liability:borrowed lot=loan-1"),
            (4, "party=vega", f"cr 100 {CASH} > equity:distributed"), (5, "party=kestrel", f"cr 300 {CASH} > asset:lent lot=loan-2"), (6, "purpose=a", "cr 80 revenue:service > asset:receivable lot=bill-1"),
            (7, "purpose=a", f"cr 80 asset:receivable lot=bill-1 > {CASH}"), (8, "", f"cr 30 {CASH} > asset:cash place=aurora")), policy("a"))
        self.assertEqual(self.went(page), {("debts", "credits", "borrowings", None): 500, ("contributed", "credits", None, None): 900, ("credits", "debts", "borrowings", None): 200, ("credits", "distributed", None, None): 100,
            ("credits", "claims", "loans", None): 300, ("claims", "credits", "receivables", "a"): 80, ("credits", "kept", None, None): 880})
        self.assertEqual({row["id"]: int(row["result"]) for row in page["jobs"]}, {"a": 80, None: 0})

    def test_a_ship_is_one_asset_with_what_is_fitted_to_it(self):
        fit = "cr 50 asset:stock item=drill > asset:plant lot=ship:1 item=drill", "item:drill 1 held:free > held:service lot=ship:1"
        rows = [(1, "purpose=a place=aurora", *ship("ship:1", 500)), (2, "purpose=a place=aurora", *bought("drill", 1, 50)), (3, "purpose=a place=aurora", *fit),
            (4, "purpose=a lot=run-1", *begun("run-1", ship="ship:1"), *(f"ms {hours * HOUR} time:available > time:{state}" for hours, state in ((3, "work"), (1, "idle"), (2, "offline"))), *done("run-1", ship="ship:1"))]
        page = self.flows(books(*rows), policy("a"))
        self.assertEqual([[row[name] for name in ("id", "kind", "place", "units", "cost", "job", "trip", "last", "workedMs")] for row in page["assets"]["rows"]], [["ship:1", "hauler", "aurora", "1", "550", "a", None, "e4", str(3 * HOUR)]])
        self.assertEqual([(row["kind"], row["state"]) for row in page["hours"]["rows"]], [("hauler", state) for state in ("idle", "offline", "work")])
        lost = self.flows(books(*rows, (5, "purpose=a place=aurora", "cr 500 asset:plant lot=ship:1 item=hauler > expense:loss:pirates", "cr 50 asset:plant lot=ship:1 item=drill > expense:loss:pirates",
            "item:hauler 1 held:service lot=ship:1 > out:lost", "item:drill 1 held:service lot=ship:1 > out:lost")), policy("a"))
        self.assertEqual((lost["assets"]["rows"], self.lines(self.job(lost, "a")["lost"]), self.job(lost, "a")["equipment"]), ([], {"casualties pirates": 550}, "0"))
        late = self.flows(books(*rows[:1], (2, "purpose=a place=aurora", "cr 500 asset:plant lot=ship:1 item=hauler > expense:loss", "item:hauler 1 held:service lot=ship:1 > out:lost"),
            (3, "purpose=b place=aurora", f"cr 40 {CASH} > asset:plant lot=ship:1 item=hauler")), policy("a", "b", stop=400))
        self.assertEqual([[row[name] for name in ("id", "kind", "units", "cost", "job", "last")] for row in late["assets"]["rows"]], [["ship:1", "hauler", "0", "40", "b", "e3"]])
        painted = self.flows(books(*rows[:1], (3, "purpose=b place=aurora", f"cr 40 {CASH} > asset:plant lot=ship:1 item=paint")), policy("a", "b"))
        self.assertEqual([[row[name] for name in ("id", "units", "cost", "job", "last")] for row in painted["assets"]["rows"]], [["ship:1", "1", "540", "a", "e1"]])
        self.assertNotIn("idle-ship", [row["kind"] for row in late["findings"]["rows"]])

    def test_a_ship_is_what_the_books_call_it_first(self):
        fitted = "item:laser 1 in:bought > held:service lot=ship:1"
        made = books((2, "purpose=a place=aurora", *ship("ship:1", 100, "miner")), (3, "purpose=a place=aurora", fitted), (9, "purpose=a place=aurora", *ship("ship:1", 7, "barge")))
        made.add("e1/r2", 2, "purpose=a place=aurora", *map(back, ship("ship:1", 100, "miner")), *ship("ship:1", 100, "hauler"), corrects="e1", known=4)
        for order in permutations(made.rows):
            made.rows = list(order)
            page = self.flows(made, policy("a", stop=5))
            self.assertEqual([(row["id"], row["kind"], row["place"], row["units"], row["cost"]) for row in page["assets"]["rows"]], [("ship:1", "hauler", "aurora", "1", "100")], [row["id"] for row in order])
        counted = (3, "purpose=a place=aurora", "item:miner 1 held:service lot=ship:1 > out:missing"), (4, "purpose=a place=borealis", "item:barge 1 in:found > held:service lot=ship:1", "item:laser 1 in:bought > held:service lot=ship:1")
        page = self.flows(books((2, "purpose=a place=aurora", *ship("ship:1", 100, "miner")), *counted), policy("a"))
        self.assertEqual([(row["id"], row["kind"], row["place"], row["units"], row["cost"]) for row in page["assets"]["rows"]], [("ship:1", "barge", "borealis", "1", "100")])

    def test_a_ship_has_a_kind_when_only_its_goods_say_it(self):
        page = self.flows(books((1, "purpose=a place=aurora", f"cr 500 {CASH} > asset:plant lot=ship:1", "item:hauler 1 in:bought > held:service lot=ship:1"), (2, "purpose=a", f"ms {HOUR} time:available > time:work lot=ship:1"),
            (3, "purpose=a place=aurora", "cr 500 asset:plant lot=ship:1 > expense:loss:pirates", "item:hauler 1 held:service lot=ship:1 > out:lost")), policy("a"))
        self.assertEqual([(row["ship"], row["kind"]) for row in page["hours"]["rows"]], [("ship:1", "hauler")])

    def test_equipment_without_a_name_is_counted_by_kind_and_place(self):
        put = lambda hour, job, place, item, units, cost: (hour, f"purpose={job} place={place}", f"cr {cost} {CASH} > asset:plant item={item}", f"item:{item} {units} in:bought > held:service")
        page = self.flows(books(put(1, "a", "aurora", "laser", 2, 200), put(2, "b", "borealis", "drill", 3, 90), put(3, "b", "borealis", "laser", 1, 100)), policy("a", "b"))
        self.assertEqual([tuple(row[name] for name in ("id", "kind", "place", "units", "cost", "job", "last")) for row in page["assets"]["rows"]],
            [(None, "drill", "borealis", "3", "90", "b", "e2"), (None, "laser", "aurora", "2", "200", "a", "e1"), (None, "laser", "borealis", "1", "100", "b", "e3")])

    def test_a_trip_tells_what_it_took_what_it_gave_and_what_it_lost(self):
        at = "purpose=a lot=run-1"
        page = self.flows(books((0, "purpose=b place=quarry", *bought("ore", 10, 100)), (1, f"{at} place=quarry", *begun("run-1", ship="ship:1"), f"cr 20 {CASH} > asset:wip:fuel"),
            (2, f"{at} place=quarry", "cr 100 asset:stock item=ore lot=- > asset:stock item=ore place=-", "item:ore 10 held:free lot=- > held:transit place=-"),
            (3, at, "cr 40 asset:stock item=ore > expense:loss:pirates", "item:ore 4 held:transit > out:lost"), (4, f"{at} place=aurora", f"cr 30 revenue:service:mail > {CASH}"),
            (5, f"{at} place=aurora", "cr 30 asset:stock item=ore place=- > asset:stock item=ore lot=-", "cr 20 asset:wip:fuel place=quarry > asset:stock item=ore lot=-", "item:ore 3 held:transit place=- > held:free lot=-"),
            (6, f"{at} place=aurora", f"cr 90 revenue:goods item=ore > {CASH}", "cr 30 asset:stock item=ore place=- > expense:goods item=ore", "item:ore 3 held:transit place=- > out:sold"),
            (7, f"{at} place=aurora", *done("run-1", ship="ship:1"))), policy("a", "b"))
        lot = self.lot(page, "run-1")
        self.assertEqual([lot[name] for name in ("kind", "job", "ship", "begunMs", "endedMs", "route")], ["run", "a", "ship:1", str(HOUR), str(7 * HOUR), ["quarry", "aurora"]])
        self.assertEqual([(row["how"], row["from"], row["item"], row["place"], row["units"], row["cost"]) for row in lot["took"]], [("stock", "b", "ore", "quarry", "10", "100")])
        self.assertEqual([self.lines(lot[name]) for name in ("received", "costs", "lost")], [{"services mail": 30}, {"fuel": 20}, {"casualties pirates": 40}])
        self.assertEqual((lot["result"], lot["holds"]), ("50", "50"))
        self.assertEqual({(row["item"], row["place"]): (row["units"], row["cost"], row["received"], row["sold"]["units"], row["lost"]["units"], row["held"]["cost"]) for row in lot["gave"]},
            {("ore", None): ("4", "40", "0", "0", "4", "0"), ("ore", "aurora"): ("6", "80", "90", "3", "0", "50")})

    def test_what_a_trip_received_and_gave_back_is_no_line_of_it(self):
        fee = f"cr 30 revenue:service:mail > {CASH}"
        page = self.flows(books((1, "purpose=a lot=run-1", *begun("run-1"), fee), (2, "purpose=a lot=run-1", back(fee))), policy("a"))
        self.assertEqual((self.lot(page, "run-1")["received"], self.job(page, "a")["received"]), ([], []))

    def test_a_trip_has_the_ship_that_it_took_last(self):
        taken = "count 1 memo:contra lot=ship:2 > memo:open:busy lot=ship:2", "count 1 memo:open:busy lot=ship:1 > memo:contra lot=ship:1"
        page = self.flows(books((1, "purpose=a lot=run-1", *begun("run-1", ship="ship:1")), (2, "purpose=a lot=run-1", *taken)), policy("a"))
        self.assertEqual(self.lot(page, "run-1")["ship"], "ship:2")

    def test_a_trip_can_begin_and_end_in_one_tick(self):
        for order in permutations(((1, "purpose=a lot=run-1", *begun("run-1")), (1, "purpose=a lot=run-1", *done("run-1")))):
            self.assertEqual(self.lot(self.flows(books(*order), policy("a")), "run-1")["endedMs"], str(HOUR))

    def test_only_a_mark_opens_a_trip_or_takes_a_ship(self):
        page = self.flows(books((1, "purpose=a lot=run-9", paid(9, "fee:run"))), policy("a"))
        self.assertEqual((page["lots"]["rows"], self.lines(self.job(page, "a")["costs"])), ([], {"fees run": 9}))
        page = self.flows(books((1, "purpose=a lot=run-1", *begun("run-1", ship="ship:1"), f"cr 5 {CASH} > asset:wip:busy")), policy("a"))
        self.assertEqual(self.lot(page, "run-1")["ship"], "ship:1")

    def test_a_building_is_work_until_it_stands(self):
        site = "asset:plant:building lot=build-1"
        rows = (1, "purpose=a lot=build-1", *begun("build-1", "build"), f"cr 100 {CASH} > {site}"), (3, "purpose=a lot=build-1", f"cr 100 {site} > asset:plant lot=smelter-1 item=smelter", *done("build-1", "build"))
        for known, work, equipment, kinds in ((1, "100", "0", []), (2, "0", "100", ["smelter"])):
            page = self.flows(books(*rows[:known]), policy("a"))
            self.assertEqual(([self.job(page, "a")[name] for name in ("work", "equipment")], [row["kind"] for row in page["assets"]["rows"]]), ([work, equipment], kinds))

    def test_what_is_wasted_is_a_loss(self):
        page = self.flows(books((1, "purpose=a place=aurora", *bought("ore", 10, 100)), (2, "purpose=a place=aurora", "cr 30 asset:stock item=ore > expense:waste", "item:ore 3 held:free > out:lost")), policy("a"))
        self.assertEqual((self.job(page, "a")["costs"], self.lines(self.job(page, "a")["lost"]), self.job(page, "a")["result"]), ([], {"waste": 30}, "-30"))
        self.assertEqual([ends(row["ends"]["rows"]) for row in page["origins"]["rows"] if row["key"].startswith("cr,")], [{("held", "stock", "a", "aurora"): 70, ("wasted", "waste", "a", None): 30}])

    def test_lists_go_by_name_whatever_the_file_has_first(self):
        first = (1, "purpose=b lot=run-2 place=borealis", *begun("run-2"), paid(5, "fee"), "item:plates 1 in:looted > held:free lot=-", "item:ore 2 in:mined > held:free lot=-", f"ms {HOUR} time:available > time:work lot=ship:2")
        page = self.flows(books(first, (2, "purpose=b lot=run-2 place=aurora", paid(6, "fee")), (3, "purpose=a lot=run-1", *begun("run-1"), f"ms {HOUR} time:available > time:work lot=ship:1")), policy("b", "a"))
        self.assertEqual([row["id"] for row in page["lots"]["rows"]], ["run-1", "run-2"])
        self.assertEqual([(row["job"], row["ship"]) for row in page["hours"]["rows"]], [("a", "ship:1"), ("b", "ship:2")])
        self.assertEqual([(row["name"], row["place"], row["amount"]) for row in self.lot(page, "run-2")["costs"]], [("fees", "aurora", "6"), ("fees", "borealis", "5")])
        self.assertEqual([row["item"] for row in self.lot(page, "run-2")["gave"]], ["ore", "plates"])

    def test_a_trip_shares_the_price_takes_from_one_place_and_gives_at_another(self):
        loaded = [(at, f"purpose=a lot=run-{at}", *begun(f"run-{at}"), "item:ore 5 held:free lot=- place=quarry > held:transit place=aurora", "cr 50 asset:stock item=ore lot=- place=quarry > asset:stock item=ore place=aurora") for at in (1, 2)]
        landed = [(3, f"lot=run-{at} place=aurora", "item:ore 5 held:transit > held:free lot=-", "cr 50 asset:stock item=ore > asset:stock item=ore lot=-") for at in (1, 2)]
        page = self.flows(books((0, "purpose=b place=quarry", *bought("ore", 10, 100)), *loaded, *landed, (4, "place=aurora", *sold("ore", 10, 100, 300)), (5, "lot=run-1", paid(4, "fee"))), policy("a", "b"))
        for name in ("run-1", "run-2"):
            [ore], [took] = self.lot(page, name)["gave"], self.lot(page, name)["took"]
            self.assertEqual((took["place"], ore["place"], ore["received"]), ("quarry", "aurora", "150"))
        self.assertEqual(self.lines(self.job(page, "a")["costs"])["fees"], 4)

    def test_a_right_is_equipment_until_it_is_used_up(self):
        page = self.flows(books((1, "purpose=a", f"cr 90 {CASH} > asset:right lot=berth-1"), (2, "purpose=a", "cr 30 asset:right lot=berth-1 > expense:upkeep")), policy("a"))
        self.assertEqual([self.job(page, "a")[name] for name in ("equipment", "result")], ["60", "-30"])
        self.assertEqual([[row[name] for name in ("id", "kind", "place", "units", "cost", "job", "last")] for row in page["assets"]["rows"]], [["berth-1", "rights", None, "0", "60", "a", "e2"]])
        page = self.flows(books((1, "purpose=a place=aurora", *ship("ship:1", 500), *(f"cr {cost} {CASH} > asset:right:{name} lot=ship:1" for name, cost in (("berth", 90), ("cover", 20))))), policy("a"))
        self.assertEqual([[row[name] for name in ("id", "kind", "units", "cost")] for row in page["assets"]["rows"]], [["ship:1", "hauler", "1", "500"], ["ship:1", "rights", "0", "110"]])

    def test_hours_tokens_and_goals_stand_beside_the_money(self):
        page = self.flows(books((1, "purpose=a actor=pilot-1", f"ms {2 * HOUR} time:available > time:work lot=run-1", f"count 1 memo:contra lot=run-1 > memo:open:run lot=run-1"),
            (2, "purpose=a actor=pilot-2", "tokens 700 operator:budget > operator:spent", "cr 9 operator:budget > operator:spent", "metric:bars 4 outcome:measured > outcome:achieved", "metric:nuts 2 outcome:measured > outcome:achieved")), policy(purpose("a", goals=[("bars", 5), ("rods", 3)])))
        self.assertEqual((self.went(page, "tokens"), self.went(page)), ({("budget", "spent", None, "a"): 700}, {}))
        self.assertEqual((self.job(page, "a")["reached"], self.job(page, "a")["pilots"]), ([{"metric": "bars", "achieved": "4", "goal": "5"}, {"metric": "nuts", "achieved": "2", "goal": None}, {"metric": "rods", "achieved": None, "goal": "3"}], "2"))
        self.assertEqual([(row["job"], row["state"], row["ms"]) for row in page["hours"]["rows"]], [("a", "work", str(2 * HOUR))])
        self.assertEqual(self.flows(books(*((hour, "purpose=a lot=ship:1", line) for hour, line in ((1, "ms 5 time:available > time:work"), (2, "ms 5 time:work > time:available")))), policy("a"))["hours"]["rows"], [])


class Verdicts(Case):
    SHELF, BARS = (1, "purpose=a place=aurora", *bought("ore", 10, 100)), lambda count, metric="bars": (2, "purpose=a", f"metric:{metric} {count} outcome:measured > outcome:achieved")
    BLANK = "unpriced:ore 5 in:mined > held:free", "unpriced:ore 5 held:free > out:sold"
    PLANT, EARNED = (1, "purpose=a place=aurora", *ship("ship:1", 500)), lambda price: (3, "purpose=a", f"cr {price} revenue:service > {CASH}")

    def test_every_reason_has_its_small_book(self):
        order, bars, both = {"level": "order"}, {"goals": [("bars", 5)]}, {"goals": [("bars", 5), ("rods", 3)]}
        for (verdict, because), words, *rows in (
            (("unknown", "It sold goods, and nobody knows what they had cost"), {}, (1, "purpose=a place=aurora", "item:ore 5 in:mined > held:free", self.BLANK[0]),
                (2, "purpose=a place=aurora", f"cr 50 revenue:goods item=ore > {CASH}", "item:ore 5 held:free > out:sold", self.BLANK[1]), (3, "purpose=a", paid(50, "fee"))),
            (("serves", "It reached every goal"), bars, (1, "purpose=a", paid(50, "fee")), Verdicts.BARS(5)),
            (("costs", "It did not reach its goal"), bars, (1, "purpose=a", paid(50, "fee")), Verdicts.BARS(4), Verdicts.EARNED(20)),
            (("costs", "It did not reach its goal"), both, Verdicts.BARS(5), Verdicts.BARS(2, metric="rods")),
            (("unknown", "Nobody recorded how far it came"), both, Verdicts.BARS(5)),
            (("unknown", "Nobody recorded how far it came"), {"goals": [("bars", 0)]}, (1, "purpose=a", paid(50, "fee"))),
            (("serves", "It reached every goal"), {"goals": [("bars", 0)]}, Verdicts.BARS(1)),
            (("unknown", "Nobody recorded how far it came"), {**order, **bars}, (1, "purpose=a", paid(50, "fee")), Verdicts.EARNED(20)),
            (("feeds", "Other jobs use what it brings"), bars, self.SHELF, (2, "purpose=b place=aurora", *used("ore", 10, 100))),
            (("earns", "It received no less than it used up"), bars, (1, "purpose=a", paid(50, "fee")), Verdicts.BARS(4), Verdicts.EARNED(50)),
            (("earns", "It received no less than it used up"), {"aim": "earn", **bars}, (1, "purpose=a", paid(50, "fee")), Verdicts.EARNED(50)),
            (("costs", "It used up more than it received"), {"aim": "earn", **bars}, (1, "purpose=a", paid(50, "fee")), Verdicts.BARS(5), Verdicts.EARNED(49)),
            (("costs", "It used up credits and nothing came back"), {"aim": "earn", **order, **bars}, (1, "purpose=a", paid(50, "fee")), Verdicts.BARS(4)),
            (("unfinished", "Its work or its goods are still open"), order, (2, "purpose=a", paid(50, "fee")), self.SHELF),
            (("unfinished", "Its work or its goods are still open"), order, (1, "purpose=a lot=run-1", *begun("run-1"))),
            (("unfinished", "It has not reached its goal yet"), {**order, **bars}, (1, "purpose=a", paid(50, "fee")), Verdicts.BARS(4)),
            (("costs", "It did not reach its goal"), {**order, **bars, "revisions": [(0, "active", None), (9, "closed", None)]}, (1, "purpose=a", paid(50, "fee")), Verdicts.BARS(4)),
            (("feeds", "Other jobs use what it brings"), {}, self.SHELF, (2, "purpose=b place=aurora", *used("ore", 10, 100))),
            (("unfinished", "What it has is not used or sold yet"), {}, self.SHELF),
            (("costs", "It used up credits and nothing came back"), {}, (1, "purpose=a", paid(50, "fee"))),
            (("serves", "What it built is there"), {"aim": "build", "level": "project"}, self.PLANT),
            (("unknown", "It only holds equipment"), {}, self.PLANT),
            (("unknown", "It has hours or goods, and no goal says what they were for"), {}, (1, "purpose=a", f"ms {HOUR} time:available > time:work")),
            (("unknown", "Nothing happened"), {}, (1, "purpose=b", paid(50, "fee")))):
            with self.subTest(because=because, words=words):
                row = self.job(self.flows(books(*rows), policy(purpose("a", **words), "b")), "a")
                self.assertEqual((row["verdict"], row["because"]), (verdict, because))

    def test_who_gave_goods_that_cost_nothing_did_something(self):
        page = self.flows(books((1, "purpose=a place=aurora", "item:ore 5 in:mined > held:free"), (3, "purpose=b place=aurora", "item:ore 5 held:free > out:used")), policy("a", "b", start=2))
        self.assertEqual((self.handed(page), self.job(page, "a")["because"]), ({("a", "b", "ore"): (5, 0)}, "It has hours or goods, and no goal says what they were for"))
        page = self.flows(books((1, "purpose=a place=aurora", "item:ore 5 in:mined > held:free"), (3, "purpose=a place=aurora", "item:ore 5 held:free > out:sold")), policy("a", start=2))
        self.assertEqual((self.job(page, "a")["got"], self.job(page, "a")["because"]), ([], "It has hours or goods, and no goal says what they were for"))

    def test_a_job_answers_for_the_jobs_below_it(self):
        page = self.flows(books(self.SHELF, (2, "purpose=b place=aurora", *sold("ore", 10, 100, 90))), policy("whole", purpose("a", parent="whole"), purpose("b", parent="whole")))
        self.assertEqual({row["id"]: (row["verdict"], row["result"]) for row in page["jobs"]}, {"whole": ("costs", "0"), "a": ("feeds", "0"), "b": ("costs", "-10")})


class Findings(Case):
    def found(self, *rows, purposes=("a", "b"), **words):
        page = self.flows(books(*rows), policy(*purposes, **words))
        out = []
        for row in page["findings"]["rows"]:
            near = " ".join(f"{name}={row[name]}" for name in ("what", "job", "item", "place", "party") if row[name])
            out.append((row["kind"], row["amount"] and int(row["amount"]), row["unit"], int(row["sinceMs"]) // HOUR, near, (row["lots"] or {"names": []})["names"], row["entries"]))
        return out

    def test_a_loss_and_a_gap_name_their_cause(self):
        shelf = (1, "purpose=a place=aurora", *bought("ore", 10, 100))
        lost = 2, "purpose=a place=aurora", "cr 40 asset:stock item=ore > expense:loss:pirates", "item:ore 4 held:free > out:lost"
        self.assertEqual(self.found(shelf, lost, (3, "purpose=a", paid(70, "aid"))), [("loss", 40, "cr", 2, "what=casualties: pirates job=a", [], ["e2"])])
        self.assertEqual(self.found(shelf, lost, (3, "purpose=a place=aurora", "cr 40 expense:loss:pirates > asset:stock item=ore", "item:ore 4 out:lost > held:free")), [])
        gone = lambda hour, units, way: (hour, "purpose=a place=aurora", f"cr {10 * units} asset:stock item=ore > expense:{way} item=ore", f"item:ore {units} held:free > out:lost")
        self.assertEqual([row[:5] for row in self.found(shelf, gone(2, 1, "shrinkage"), gone(3, 4, "loss"))], [("loss", 40, "cr", 3, "what=casualties: ore job=a"), ("loss", 10, "cr", 2, "what=shrinkage: ore job=a")])
        self.assertEqual(self.found(shelf, (2, "purpose=a place=aurora", "cr 30 asset:stock item=ore > equity:unidentified item=ore", "item:ore 3 held:free > out:missing"), (3, "", f"cr 20 equity:unidentified > {CASH}")),
            [("unexplained", 30, "cr", 2, "what=missing job=a item=ore place=aurora", [], ["e2"]), ("unexplained", 20, "cr", 3, "what=found place=treasury", [], ["e3"])])

    def test_what_is_missing_is_one_question_for_each_place_and_good(self):
        shelf = (1, "purpose=a place=aurora", *bought("ore", 10, 100)), (1, "purpose=b place=aurora", *bought("ore", 30, 300))
        missed = lambda hour: (hour, "place=aurora", "cr 40 asset:stock item=ore > equity:unidentified:missing item=ore", "item:ore 4 held:free > out:missing")
        self.assertEqual(self.found(*shelf, missed(2), missed(3)), [("unexplained", 80, "cr", 2, "what=missing job=b item=ore place=aurora", [], ["e3", "e4"])])
        self.assertEqual(self.found((1, "purpose=a place=aurora", "item:ore 9 in:mined > held:free"), (2, "place=aurora", "item:ore 4 held:free > out:missing")), [("unexplained", 4, "item:ore", 2, "what=missing job=a item=ore place=aurora", [], ["e2"])])
        self.assertEqual(self.found((1, "purpose=a place=aurora", *ship("ship:1", 500)), (2, "place=aurora", "cr 500 asset:plant lot=ship:1 item=hauler > equity:unidentified:missing lot=ship:1 item=hauler", "item:hauler 1 held:service lot=ship:1 > out:missing lot=ship:1")),
            [("unexplained", 500, "cr", 2, "what=missing job=a item=hauler place=aurora", ["ship:1"], ["e2"])])
        self.assertEqual(self.found((1, "purpose=a place=aurora", "cr 40 equity:unidentified > asset:stock item=ore", "item:ore 4 in:found > held:free")), [("unexplained", 40, "cr", 1, "what=found job=a item=ore place=aurora", [], ["e1"])])

    def test_goods_without_a_cost_are_told_once_they_are_used(self):
        mined = (1, "purpose=a place=aurora", "item:ore 9 in:mined > held:free", "unpriced:ore 9 in:mined > held:free")
        gone = lambda units, way: (2, "purpose=b place=aurora", f"item:ore {units} held:free > out:{way}", f"unpriced:ore {units} held:free > out:{way}")
        self.assertEqual(self.found(mined, gone(5, "used")), [("unpriced-input", 5, "item:ore", 2, "what=used job=b item=ore", [], ["e2"])])
        self.assertEqual(self.found(mined, gone(5, "lost")), [])

    def test_pilots_who_wait_a_quarter_of_the_time(self):
        spent = lambda idle: [(1, "purpose=a", f"ms {(100 - idle) * HOUR} time:available > time:work"), (2, "purpose=a", f"ms {idle * HOUR} time:available > time:idle"), (3, "purpose=b", f"ms {300 * HOUR} time:available > time:travel")]
        self.assertEqual(self.found(*spent(25)), [("idle-time", 25 * HOUR, "ms", 2, "job=a", [], ["e2"])])
        self.assertEqual(self.found(*spent(24)), [])
        waits = f"ms {HOUR} time:available > time:idle"
        self.assertEqual(self.found((1, "purpose=a", waits), (2, "purpose=a", back(waits))), [])

    def test_a_ship_rests_only_when_no_trip_has_it(self):
        fleet = [(1, "purpose=a place=aurora", *ship(name, 500)) for name in ("ship:1", "ship:2")] + [(1, "purpose=a place=aurora", *ship("hall-1", 900, "hall"))]
        self.assertEqual(self.found(*fleet, stop=169), [("idle-ship", 1000, "cr", 1, "what=hauler job=a place=aurora", ["ship:1", "ship:2"], ["e1", "e2"])])
        self.assertEqual(self.found(*fleet), [])
        flown = (2, "purpose=a lot=run-1", *begun("run-1", ship="ship:1"))
        self.assertEqual([row[1:3] + (row[5],) for row in self.found(*fleet, flown, stop=99, idle=24) if row[0] == "idle-ship"], [(500, "cr", ["ship:2"])])
        back = (80, "purpose=a lot=run-1", *done("run-1", ship="ship:1"))
        self.assertEqual([row[5] for row in self.found(*fleet, flown, back, stop=103, idle=24)], [["ship:2"]])
        self.assertEqual([row[5] for row in self.found(*fleet, flown, back, stop=104, idle=24)], [["ship:1", "ship:2"]])
        self.assertEqual([row[5] for row in self.found(*fleet, (80, "purpose=b", f"ms {HOUR} time:available > time:work lot=ship:2"), stop=103, idle=24)], [["ship:1"]])
        self.assertEqual([row[5] for row in self.found(*fleet, (80, "purpose=b lot=ship:2", f"ms {HOUR} time:available > time:idle"), stop=103, idle=24) if row[0] == "idle-ship"], [["ship:1", "ship:2"]])
        undone = (2, "purpose=b", f"ms {HOUR} time:available > time:work lot=ship:2"), (80, "purpose=b", f"ms {HOUR} time:work lot=ship:2 > time:available")
        self.assertEqual([row[5] for row in self.found(*fleet, *undone, stop=103, idle=24)], [["ship:1", "ship:2"]])

    def test_stock_rests_above_what_is_to_be_kept(self):
        shelf = (1, "purpose=a place=aurora", *bought("ore", 10, 100))
        self.assertEqual(self.found(shelf, stop=25, idle=24), [("still-stock", 100, "cr", 1, "job=a item=ore place=aurora", [], ["e1"])])
        self.assertEqual(self.found(shelf, stop=24, idle=24), [])
        self.assertEqual([row[1] for row in self.found(shelf, stop=25, idle=24, keep=[("ore", "aurora", 4)])], [60])
        self.assertEqual(self.found(shelf, stop=25, idle=24, keep=[("ore", "aurora", 10)]), [])
        self.assertEqual(self.found(shelf, (5, "purpose=a place=aurora", *used("ore", 1, 10)), stop=25, idle=24), [])
        self.assertEqual([row[:3] for row in self.found((1, "purpose=a place=aurora", "item:ore 9 in:looted > held:free"), stop=25, idle=24)], [("still-stock", 9, "item:ore")])
        aside = lambda kind: (1, "purpose=a place=aurora", f"count 1 memo:contra lot=ask-1 > memo:open:{kind} lot=ask-1", "item:ore 9 in:looted > held:reserved lot=ask-1", "cr 9 revenue:service > asset:stock item=ore lot=ask-1")
        self.assertEqual([[(row[0], *row[5]) for row in self.found(aside(kind), stop=25, idle=24)] for kind in ("ask", "unresolved")], [[("still-stock", "ask-1")], [("unresolved", "ask-1")]])

    def test_credits_set_aside_claims_and_lost_answers_wait(self):
        aside = lambda kind: (1, "purpose=a party=vega", f"count 1 memo:contra lot=bid-1 > memo:open:{kind} lot=bid-1", f"cr 70 {CASH} > asset:restricted place=aurora lot=bid-1")
        self.assertEqual(self.found(aside("bid"), stop=25, idle=24), [("still-credits", 70, "cr", 1, "what=bid job=a party=vega", ["bid-1"], ["e1"])])
        self.assertEqual(self.found(aside("bid"), stop=24, idle=24), [])
        self.assertEqual(self.found(aside("bid"), (20, "party=vega", f"cr 30 {CASH} > asset:restricted place=aurora lot=bid-1"), stop=25, idle=24), [("still-credits", 100, "cr", 1, "what=bid job=a party=vega", ["bid-1"], ["e1", "e2"])])
        self.assertEqual([row[0] for row in self.found((*aside("job"), "count 1 memo:contra lot=bid-1 > memo:open:product:plates lot=bid-1"), stop=25, idle=24)], ["unfinished-job"])
        back = (20, "party=vega", f"cr 30 asset:restricted place=aurora lot=bid-1 > {CASH}")
        self.assertEqual([[row[:4] for row in self.found(aside("bid"), back, stop=stop, idle=24)] for stop in (43, 44)], [[], [("still-credits", 40, "cr", 20)]])
        self.assertEqual(self.found(aside("unresolved")), [("unresolved", 70, "cr", 1, "what=unresolved job=a party=vega", ["bid-1"], ["e1"])])
        settled = (2, "party=vega", "count 1 memo:open:unresolved lot=bid-1 > memo:contra lot=bid-1")
        self.assertEqual([row[:4] for row in self.found(aside("unresolved"), settled, stop=26, idle=24)], [("still-credits", 70, "cr", 2)])
        for cost, more, amount in ((0, (), None), (100, (f"cr 7 {CASH} > asset:restricted lot=ask-1", "cr 40 asset:stock item=ore > asset:stock item=ore lot=ask-1"), 47)):
            rows = (1, "purpose=a place=aurora", *(bought("ore", 10, cost)[not cost:])), (2, "purpose=a place=aurora", "count 1 memo:contra lot=ask-1 > memo:open:unresolved lot=ask-1", "item:ore 4 held:free > held:reserved lot=ask-1", *more)
            self.assertEqual(self.found(*rows), [("unresolved", amount, "cr", 2, "what=unresolved job=a", ["ask-1"], ["e2"])])
        self.assertEqual(self.found((1, "purpose=a place=aurora", *bought("ore", 10, 100)), (2, "purpose=a party=vega", "count 1 memo:contra > memo:open:unresolved")), [("unresolved", None, "cr", 2, "what=unresolved job=a party=vega", [], ["e2"])])
        bill = (1, "purpose=a party=vega", "cr 80 revenue:service > asset:receivable lot=bill-1")
        self.assertEqual(self.found(bill, stop=25, idle=24), [("old-claim", 80, "cr", 1, "job=a party=vega", ["bill-1"], ["e1"])])
        flies = (1, "purpose=a lot=run-1", *begun("run-1", ship="ship:1")), (5, "purpose=a party=vega", "cr 80 revenue:service > asset:receivable lot=ship:1")
        self.assertEqual([row[:4] for row in self.found(*flies, stop=29, idle=24) if row[0] == "old-claim"], [("old-claim", 80, "cr", 5)])
        due = lambda hour: (1, "party=vega", f"clock {hour * HOUR} memo:contra lot=bill-1 > memo:due lot=bill-1")
        self.assertEqual([len(self.found(bill, due(hour), stop=25, idle=24)) for hour in (25, 26)], [1, 0])
        self.assertEqual([row[:2] for row in self.found(bill, due(5), (6, "party=vega", f"cr 30 asset:receivable lot=bill-1 > {CASH}"), stop=9)], [("old-claim", 50)])
        again = (5, "party=vega", f"cr 80 asset:receivable lot=bill-1 > {CASH}"), (6, "purpose=b party=kestrel", "cr 50 revenue:service > asset:receivable lot=bill-1")
        self.assertEqual(self.found(bill, *again, stop=30, idle=24), [("old-claim", 50, "cr", 6, "job=b party=kestrel", ["bill-1"], ["e3"])])

    def test_a_trip_is_late_after_a_week_or_twice_the_longest(self):
        trip = lambda name, hour: (hour, f"purpose=a lot={name}", *begun(name), f"cr 10 {CASH} > asset:wip:fuel place=aurora")
        self.assertEqual(self.found(trip("run-9", 1), stop=25, idle=24), [("unfinished-job", 10, "cr", 1, "what=run job=a", ["run-9"], ["e1"])])
        self.assertEqual(self.found(trip("run-9", 1), stop=24, idle=24), [])
        before = [row for at in range(3) for row in (trip(f"run-{at}", at), (at + 2, f"purpose=a lot=run-{at}", "cr 10 asset:wip:fuel place=aurora > expense:fuel", *done(f"run-{at}")))]
        self.assertEqual([[row[5] for row in self.found(*sorted(before), trip("run-9", 10), stop=stop)] for stop in (16, 14)], [[["run-9"]], []])
        self.assertEqual(self.found(*sorted(before[:4]), trip("run-9", 10), stop=99), [])

    def trip(self, name, price, *more, hour=5):
        at, ore = f"purpose=a lot={name}", "asset:stock item=ore lot=-"
        return ((hour, f"{at} place=quarry", *begun(name), f"cr 50 {CASH} > asset:wip:fuel", "item:ore 10 in:mined > held:free lot=-", f"cr 50 asset:wip:fuel > {ore}"),
            (hour + 1, at, f"cr 50 {ore} place=quarry > {ore} place=aurora", "item:ore 10 held:free lot=- place=quarry > held:free lot=- place=aurora"),
            (hour + 2, f"{at} place=aurora", f"cr {price} revenue:goods item=ore > {CASH}", f"cr 50 {ore} > expense:goods item=ore", "item:ore 10 held:free lot=- > out:sold", *more, *done(name)))

    def test_a_route_loses_without_its_accidents(self):
        trip = self.trip
        self.assertEqual(self.found(*trip("run-1", 30), *trip("run-2", 45)), [("losing-route", 25, "cr", 5, "what=quarry > aurora job=a", ["run-1", "run-2"], ["e1", "e4"])])
        used = (7, "purpose=a lot=run-1 place=aurora", "cr 50 asset:stock item=ore lot=- > expense:supplies", "item:ore 10 held:free lot=- > out:used", *done("run-1"))
        self.assertEqual([self.found(*trip("run-1", 30)[:2], used), self.found(*trip("run-1", 50))], [[], []])
        near = (5, "purpose=a lot=run-1 place=aurora", *begun("run-1"), f"cr 50 {CASH} > asset:wip:fuel", "cr 50 asset:wip:fuel > asset:stock item=ore lot=-", "item:ore 10 in:mined > held:free lot=-")
        self.assertEqual(self.found(near, trip("run-1", 30)[2]), [])
        self.assertEqual(self.found(*trip("run-1", 60, paid(30, "loss:pirates"))), [("loss", 30, "cr", 7, "what=casualties: pirates job=a", [], ["e3"])])

    def test_a_question_names_the_eight_largest_and_each_entry_once(self):
        nine, behind = range(1, 10), lambda *rows: [(row[0], row[3], *row[5:]) for row in self.found(*rows, idle=24)]
        runs, last = [f"run-{at}" for at in nine[1:]], [f"e{at}" for at in nine[1:]]
        self.assertEqual(behind(*((at, "purpose=a", f"cr {10 * at} {CASH} > equity:unidentified") for at in nine)), [("unexplained", 1, [], last)])
        self.assertEqual(behind(*((at, f"purpose=a lot=run-{at}", *begun(f"run-{at}"), f"cr {10 * at} {CASH} > asset:wip:fuel") for at in nine)), [("unfinished-job", 9, runs, last)])
        self.assertEqual(behind(*(row for at in nine for row in self.trip(f"run-{at}", 50 - at, hour=3 * at))), [("losing-route", 3, runs, [f"e{at}" for at in range(4, 26, 3)])])
        self.assertEqual(behind(*((at, "purpose=a place=aurora", *ship(f"ship:{at}", 10 * at)) for at in nine)), [("idle-ship", 9, [f"ship:{at}" for at in nine[1:]], last)])
        self.assertEqual(behind((1, "purpose=a place=aurora", *ship("ship:1", 100), *ship("ship:3", 100)), (2, "purpose=a place=aurora", *ship("ship:2", 100))), [("idle-ship", 2, ["ship:1", "ship:2", "ship:3"], ["e1", "e2"])])

    def test_only_what_is_spent_needs_a_purpose(self):
        self.assertEqual(self.found((1, "", paid(90, "fee")), (2, "", f"ms {HOUR} time:available > time:work"), (3, "", f"cr 40 {CASH} > equity:distributed"), (4, "", f"cr 30 {CASH} > asset:lent lot=loan-1", f"clock {900 * HOUR} memo:contra lot=loan-1 > memo:due lot=loan-1"),
            (5, "", f"ms {HOUR} time:available > time:offline"), (6, "", f"cr 5 {CASH} > equity:opening"), (7, "", paid(8, "tax")), (8, "", f"cr 8 expense:tax > {CASH}")),
            [("no-purpose", 90, "cr", 1, "what=fees", [], ["e1"]), ("no-purpose", HOUR, "ms", 2, "what=work", [], ["e2"])])

    def test_a_ceiling_counts_what_is_spent_and_what_is_set_aside(self):
        rows = [(1, "purpose=b", paid(60, "fee")), (2, "purpose=b", f"cr 50 {CASH} > asset:restricted place=aurora lot=bid-1")]
        told = lambda ceiling, *more: [row[:5] for row in self.found(*rows, *more, stop=9, purposes=(purpose("a", revisions=[(0, "active", ceiling)]), purpose("b", parent="a")))]
        self.assertEqual(told(100), [("over-budget", 10, "cr", 2, "job=a")])
        self.assertEqual(told(110), [])
        self.assertEqual(told(100, (3, "purpose=b", f"cr 50 asset:restricted place=aurora lot=bid-1 > {CASH}")), [])
        self.assertEqual([row[:2] for row in told(100, (3, "purpose=b", "cr 50 asset:restricted place=aurora lot=bid-1 > expense:loss:pirates"))], [("loss", 50), ("over-budget", 10)])
        self.assertEqual(told(100, (3, "purpose=b", paid(10, "fee"))), [("over-budget", 20, "cr", 2, "job=a")])
        explained = (3, "", f"cr 30 {CASH} > equity:unidentified"), (4, "purpose=b", "cr 30 equity:unidentified > expense:fee clears=e3:0")
        self.assertEqual(told(120, *explained), [("over-budget", 20, "cr", 4, "job=a")])

    SHELF = (30, "purpose=a place=aurora", *bought("ore", 10, 100))

    def test_a_sale_goes_down_the_bids_and_uses_them_up(self):
        bids = ("ore", "aurora", "bid", 10, 5, 30), ("ore", "aurora", "bid", 9, 20, 30)
        told = lambda *sales: [row[:4] for row in self.found(self.SHELF, *((31 + at, "purpose=a place=aurora", *sold("ore", units, 10 * units, price)) for at, (units, price) in enumerate(sales)), quotes=bids)]
        self.assertEqual([told((10, 95)), told((5, 50), (5, 45)), told((5, 50), (5, 40)), told((5, 60), (5, 40))], [[], [], [("better-bid", 5, "cr", 32)], [("better-bid", 10, "cr", 32)]])

    def test_a_better_bid_was_open_that_day_for_as_many_units(self):
        sale = 31, "purpose=b place=aurora", *sold("ore", 10, 100, 50)
        told = lambda *bids, more=(), **words: [row[:5] for row in self.found(self.SHELF, sale, *more, quotes=[("ore", place, "bid", *offer) for place, *offer in bids], **words)]
        better = lambda amount: [("better-bid", amount, "cr", 31, "job=b item=ore place=aurora")]
        self.assertEqual([told(("aurora", 8, 4, hour)) for hour in (40, 7, 6)], [better(12), better(12), []])
        self.assertEqual([told(("aurora", 5, 4, 30)), told(("borealis", 8, 4, 30)), told(("desk", 8, 40, 30), places=[("desk", "counter", "aurora")])], [[], [], better(30)])
        self.assertEqual([told(("aurora", 9, 2, 30), ("aurora", 7, 3, 30)), told(("aurora", 10, 5, 21), ("aurora", 8, 40, 40)), told(("aurora", 10, 5, 22), ("aurora", 8, 40, 40))], [better(14), better(30), better(25)])
        both = 31, "purpose=b place=aurora", *sold("ore", 10, 100, 50), *bought("ore", 9, 90), "item:ore 3 held:free > held:free place=borealis"
        self.assertEqual([row[:2] for row in self.found(self.SHELF, both, quotes=[("ore", "aurora", "bid", 8, 40, 30)])], [("better-bid", 30)])
        self.assertEqual([row[:4] for row in told(("aurora", 8, 15, 40), more=[(31, "purpose=a place=aurora", *sold("ore", 10, 100, 50))])], [("better-bid", 30, "cr", 31), ("better-bid", 15, "cr", 31)])
        bids = [("ore", "aurora", "bid", 8, 40, 30)]
        for half in "item:ore 10 held:free > out:sold", f"cr 50 revenue:goods item=ore > {CASH}":
            self.assertEqual(self.found(self.SHELF, (31, "purpose=a place=aurora", half), quotes=bids), [])
        missed = 31, "place=aurora", "cr 100 asset:stock item=ore > equity:unidentified item=ore", "item:ore 10 held:free > out:missing"
        record = 32, "purpose=b", "cr 100 equity:unidentified item=ore > expense:goods item=ore clears=e2:0", "item:ore 10 out:missing > out:sold clears=e2:1", f"cr 50 revenue:goods item=ore > {CASH}"
        self.assertEqual([row[:5] for row in self.found(self.SHELF, missed, record, quotes=bids)], [("better-bid", 30, "cr", 32, "job=b item=ore place=aurora")])

    def test_what_was_brought_had_a_cheaper_source(self):
        trip = 30, "purpose=a lot=run-1 place=aurora", f"cr 100 {CASH} > asset:wip:fuel", "cr 100 asset:wip:fuel > asset:stock item=ore lot=-", "item:ore 10 in:mined > held:free lot=-"
        told = lambda row, *asks: [row[:5] for row in self.found(row, quotes=[("ore", "aurora", "ask", *offer) for offer in asks])]
        self.assertEqual([told(trip, (7, 4, 40)), told(trip, (12, 9, 40), (7, 4, 40)), told(trip, (10, 4, 40)), told(self.SHELF, (7, 4, 40))], [[("cheaper-source", 12, "cr", 30, "job=a item=ore place=aurora")], [], [], []])
        self.assertEqual(told(trip[:-1], (7, 4, 40)), [])
        self.assertEqual(self.found(trip, quotes=[("ore", "aurora", "sold", 7, 4, 40)]), [])
        half = lambda hour, job, lot, units: (hour, f"purpose={job} lot={lot} place=aurora", f"cr {10 * units} {CASH} > asset:stock item=ore lot=-", f"item:ore {units} in:mined > held:free lot=-")
        self.assertEqual([row[:5] for row in self.found(half(30, "a", "run-1", 4), half(31, "b", "run-2", 10), half(32, "a", "run-1", 6), *((2, f"purpose={job} lot={lot}", *begun(lot)) for job, lot in (("a", "run-1"), ("b", "run-2"))),
            quotes=[("ore", "aurora", "ask", 7, 10, 33)])], [("cheaper-source", 30, "cr", 31, "job=b item=ore place=aurora")])
        lands, run = "held:free place=aurora lot=-", "purpose=a lot=run-1"
        at_once = (20, run, "item:ore 10 in:mined > held:transit"), (30, run, "cr 100 asset:wip:fuel > asset:stock item=ore place=aurora lot=-", f"item:ore 6 held:transit > {lands}"), (30, run, f"item:ore 4 held:transit > {lands}"), (30, run, f"cr 100 {CASH} > asset:wip:fuel")
        self.assertEqual(self.found(*at_once, quotes=[("ore", "aurora", "ask", 7, 4, 40)]), [("cheaper-source", 12, "cr", 30, "job=a item=ore place=aurora", [], ["e3"])])
        ended = (3, "purpose=a lot=run-1", *begun("run-1")), (5, "purpose=a lot=run-1", *done("run-1")), trip
        self.assertEqual([len(self.found(*ended, start=start, quotes=[("ore", "aurora", "ask", 7, 4, 40)])) for start in (4, 5)], [1, 0])
        self.assertEqual([[row[0] for row in self.found(trip, (40, "purpose=a lot=run-1", paid(1, "fee")), start=start, stop=99, quotes=[("ore", "aurora", "ask", 7, 4, 40)])] for start in (29, 30)], [["cheaper-source"], ["still-stock"]])


class Trails(Case):
    ROWS = ((1, "purpose=a place=aurora party=vega", *bought("ore", 10, 100)), (2, "purpose=b place=aurora", *bought("ore", 30, 500)), (3, "purpose=c place=aurora", *used("ore", 20, 300)),
        (4, "purpose=b place=aurora", *sold("ore", 4, 60, 90)))

    def trail(self, *words, rows=ROWS, **rules):
        page = self.flows(books(*rows), policy("a", "b", "c", **rules), *words)
        units = [unit for unit in ("cr", "item:ore") if any(row["key"].startswith(f"{unit},") for row in page["starts"]["rows"]) or any(row["unit"] == unit for row in page["ends"]["rows"])]
        starts = {(row["key"].split(",")[0], row["key"].split(",")[4], row["entry"]): int(row["amount"]) for row in page["starts"]["rows"]}
        return page, starts, {unit: {way[:1] + way[2:3]: amount for way, amount in ends(page["ends"]["rows"], unit).items()} for unit in units}

    def test_an_entry_shows_what_came_before_it_and_what_came_of_it(self):
        page, starts, came = self.trail("--trace", "e1")
        self.assertEqual((starts, came), ({("cr", "a", "e1"): 100, ("item:ore", "a", "e1"): 10}, {"cr": {("held", "a"): 50, ("used", "c"): 50}, "item:ore": {("held", "a"): 5, ("used", "c"): 5}}))
        self.assertEqual((page["asked"], page["entry"]["id"], [move["amount"] for move in page["entry"]["moves"]], page["starts"]["rows"][0]["evidence"]), ({"trace": "e1"}, "e1", ["100", "10"], ["receipt-e1"]))
        self.assertEqual([(row["entry"], row["amount"], row["of"]) for row in page["ahead"]["rows"]], [("e1", "100", "100"), ("e1", "10", "10"), ("e3", "50", "300"), ("e3", "5", "20")])
        page, starts, came = self.trail("--trace", "e3")
        self.assertEqual((starts, came), ({("cr", "a", "e1"): 50, ("cr", "b", "e2"): 250, ("item:ore", "a", "e1"): 5, ("item:ore", "b", "e2"): 15}, {"cr": {("used", "c"): 300}, "item:ore": {("used", "c"): 20}}))

    def test_a_trail_leaves_out_what_carried_nothing_of_it(self):
        sales = (3, "purpose=c place=aurora", *sold("ore", 4, 40, 90)), (4, "purpose=c place=borealis", *sold("ore", 6, 100, 120))
        for words, steps, came in (("--trace", "e1"), ["e1", "e1", "e3", "e3"], [("40", "40", "90"), ("4", "4", "90")]), (("--origin", "cr,bought,ore,aurora,a,vega"), ["e1", "e3"], [("40", "40", "90")]):
            page = self.trail(*words, rows=(self.ROWS[0], (2, "purpose=b place=borealis", *bought("ore", 30, 500)), *sales))[0]
            self.assertEqual([row["entry"] for row in page["ahead"]["rows"]], steps)
            self.assertEqual([(row["amount"], row["of"], row["received"]) for row in page["ends"]["rows"] if row["end"] == "sold"], came)

    def test_an_origin_goes_forward_and_an_end_goes_back(self):
        page, starts, came = self.trail("--origin", "cr,bought,ore,aurora,b,")
        self.assertEqual((starts, came, page["back"]["rows"]), ({("cr", "b", "e2"): 500}, {"cr": {("held", "b"): 190, ("used", "c"): 250, ("sold", "b"): 60}}, []))
        [sale] = [row for row in page["ends"]["rows"] if row["end"] == "sold"]
        self.assertEqual((sale["amount"], sale["of"], sale["received"]), ("60", "60", "90"))
        self.assertEqual(self.trail("--end", "used")[1], {("cr", "a", "e1"): 50, ("cr", "b", "e2"): 250, ("item:ore", "a", "e1"): 5, ("item:ore", "b", "e2"): 15})
        self.assertEqual(self.trail("--end", "held", "--purpose", "a")[1], {("cr", "a", "e1"): 50, ("item:ore", "a", "e1"): 5})
        self.assertEqual(self.trail("--purpose", "a", "--end", "sold")[1:], ({}, {}))
        empty = (1, "purpose=a place=aurora", "item:ore 10 held:free > out:used"), (2, "purpose=b place=aurora", *bought("ore", 15, 150))
        self.assertEqual(self.trail("--end", "overdrawn", rows=empty)[1:], ({("item:ore", "b", "e2"): 10}, {"item:ore": {("overdrawn", "b"): 10}}))

    def test_what_was_sold_and_what_came_back_can_be_even(self):
        cargo = lambda lot: f"held:transit lot={lot}"
        page = self.flows(books((1, "purpose=a", *(f"item:ore 5 in:mined > {cargo(lot)}" for lot in ("run-1", "run-2"))), (2, "purpose=a", f"item:ore 5 {cargo('run-1')} > out:sold"), (4, "purpose=a", f"item:ore 5 out:sold > {cargo('run-1')}"),
            (5, "purpose=a", f"item:ore 5 {cargo('run-2')} > out:sold")), policy("a", start=3), "--end", "sold")
        self.assertEqual((page["starts"]["rows"], page["ends"]["rows"]), ([], []))

    def test_a_hole_that_was_filled_before_the_period_is_no_end_in_it(self):
        rows = (1, "purpose=a place=aurora", "item:ore 10 held:free > out:used"), (2, "purpose=b place=aurora", *bought("ore", 15, 150))
        told = [self.flows(books(*rows), policy("a", "b", start=start), "--end", "overdrawn") for start in (1, 2)]
        self.assertEqual([[(row["entry"], row["amount"]) for row in page["starts"]["rows"]] for page in told], [[("e2", "10")], []])

    def test_each_kind_of_goods_brought_its_own_price(self):
        rows = (*self.ROWS[:2], (3, "purpose=b place=aurora", *bought("tea", 1, 7)), (4, "purpose=b place=aurora", *sold("ore", 40, 600, 900), *sold("tea", 1, 7, 50)))
        page = self.trail("--trace", "e1", rows=rows)[0]
        self.assertEqual([(row["amount"], row["of"], row["received"]) for row in page["ends"]["rows"]], [("100", "600", "900"), ("10", "40", "900")])

    def test_moves_that_go_the_same_way_in_one_entry_are_one_line(self):
        owed = (1, "purpose=a place=aurora", f"cr 60 {CASH} > asset:stock item=ore", "cr 40 liability:payable lot=bill-1 > asset:stock item=ore", "item:ore 10 in:bought > held:free")
        lines = lambda page, name: [(row["entry"], row["amount"], row["of"]) for row in page[name]["rows"]]
        self.assertEqual(lines(self.trail("--trace", "e2", rows=(owed, (2, "purpose=a place=aurora", *sold("ore", 5, 50, 80))))[0], "back"), [("e1", "50", "100"), ("e1", "5", "10"), ("e2", "50", "50"), ("e2", "5", "5")])
        landed = (1, "purpose=a lot=run-1 place=aurora", *begun("run-1"), f"cr 40 {CASH} > asset:stock item=ore lot=-", "item:ore 4 in:mined > held:free lot=-")
        cost, units = (lambda amount: f"cr {amount} asset:stock item=ore lot=- > expense:goods item=ore"), "item:ore 4 held:free lot=- > out:sold"
        page = self.trail("--trace", "e1", rows=(landed, (2, "purpose=a place=aurora", *bought("ore", 6, 90)), (3, "purpose=a lot=run-1 place=aurora", cost(40), cost(60), units, units, f"cr 160 revenue:goods item=ore > {CASH}")))[0]
        self.assertEqual((lines(page, "ahead"), [(row["amount"], row["of"], row["received"]) for row in page["ends"]["rows"]]), ([("e1", "40", "40"), ("e1", "4", "4"), ("e3", "40", "100"), ("e3", "4", "8")], [("40", "100", "160"), ("4", "8", "160")]))

    def test_what_a_sale_received_is_for_all_that_it_sold(self):
        came = lambda made: [(row["amount"], row["of"], row["received"]) for row in self.flows(made, policy("a", "b"), "--trace", "e1")["ends"]["rows"] if row["end"] == "sold"]
        shelf = (1, "purpose=a place=aurora", *bought("ore", 10, 100))
        self.assertEqual(came(books(shelf, (2, "purpose=b place=borealis", *bought("ore", 6, 90)), (3, "purpose=a", "cr 50 asset:stock item=ore place=aurora > expense:goods item=ore", "cr 45 asset:stock item=ore place=borealis > expense:goods item=ore purpose=b",
            "item:ore 5 held:free place=aurora > out:sold", "item:ore 3 held:free place=borealis > out:sold purpose=b", f"cr 160 revenue:goods item=ore > {CASH}"))), [("50", "95", "160"), ("5", "8", "160")])
        made = books(shelf, (2, "purpose=a place=aurora", *sold("ore", 10, 100, 160)))
        given_back = f"cr 64 {CASH} > revenue:goods item=ore", "cr 40 expense:goods item=ore > asset:stock item=ore", "item:ore 4 out:sold > held:free"
        made.add("e2/r2", 2, "purpose=a place=aurora", *given_back, corrects="e2", known=5)
        for one in made, books(shelf, (2, "purpose=a place=aurora", *sold("ore", 10, 100, 160), *given_back)):
            self.assertEqual(came(one), [("60", "60", "96"), ("6", "6", "96")])

    def test_what_came_back_after_the_period_began_is_taken_off(self):
        back = (5, "purpose=b place=aurora", f"cr 45 {CASH} > revenue:goods item=ore", "cr 30 expense:goods item=ore > asset:stock item=ore", "item:ore 2 out:sold > held:free")
        self.assertEqual(self.trail("--end", "sold", rows=(*self.ROWS, back))[1:], ({("cr", "b", "e2"): 30, ("item:ore", "b", "e2"): 2}, {"cr": {("sold", "b"): 30}, "item:ore": {("sold", "b"): 2}}))
        self.assertEqual(self.trail("--end", "sold", rows=(*self.ROWS, back), start=4)[1:], ({("cr", "b", "e2"): -30, ("item:ore", "b", "e2"): -2}, {"cr": {("sold", "b"): -30}, "item:ore": {("sold", "b"): -2}}))
        for words in ("--trace", "e2"), ("--origin", "cr,bought,ore,aurora,b,"), ("--end", "sold"):
            [sale] = [row for row in self.trail(*words, rows=(*self.ROWS, back))[0]["ends"]["rows"] if row["end"] == "sold" and row["unit"] == "cr"]
            self.assertEqual((sale["amount"], sale["of"], sale["received"], sale["count"], sale["entries"]), ("30", "60", "90", "2", ["e4", "e5"]))
        [fuel] = self.trail("--end", "held", rows=((1, "purpose=a", f"cr 9 {CASH} > asset:wip:fuel"),))[0]["ends"]["rows"]
        self.assertEqual((fuel["amount"], fuel["count"], fuel["entries"]), ("9", "0", []))

    def test_goods_that_came_back_before_their_sale_reach_the_buyer_with_the_sale(self):
        back = (1, "purpose=b place=aurora", f"cr 45 {CASH} > revenue:goods item=ore", "cr 30 expense:goods item=ore > asset:stock item=ore", "item:ore 2 out:sold > held:free")
        page = self.trail("--trace", "e1", rows=(back, (2, "purpose=b place=aurora", *sold("ore", 2, 30, 45))))[0]
        self.assertEqual([(row["amount"], row["of"], row["received"], row["entries"]) for row in page["ends"]["rows"] if row["end"] == "sold"], [("30", "30", "45", ["e2"]), ("2", "2", "45", ["e2"])])


class Words(Case):
    def test_a_question_it_cannot_answer_is_refused_by_name(self):
        rows = books((1, "purpose=a place=aurora", *bought("ore", 10, 100)), (None, "purpose=a", paid(5, "fee")), (200, "purpose=a", paid(5, "fee")))
        for words, says in ((("--odd", "1"), "Unknown option --odd"), (("--rows",), "--rows needs a value"), (("--rows", "few"), "Expected a count or all, not few"), (("--trace", "e9"), "No entry e9 in these books and this period"),
                (("--trace", "e3"), "No entry e3 in these books and this period"), (("--trace", "e2"), "Entry e2 has no time"), (("--origin", "cr,bought"), "No origin cr,bought. The report lists every key under origins"),
                (("--end", "eaten"), "Unknown end eaten. Known ends: held, sold, used, made-into, given, taxed, paid-out, returned, wasted, lost, unexplained, overdrawn"), (("--purpose", "a"), "Ask one question at a time"),
                (("--end", "held", "--trace", "e1"), "Ask one question at a time"), (("--end", "held", "--purpose", "z"), "The books never name the purpose z"), (("more.ndjson",), "Usage: gaiap flows")):
            with self.subTest(words=words):
                self.assertIn(says, self.refused(rows, policy("a"), *words))
        self.assertIn("The journal is about lantern, the policy about kestrel", self.refused(rows, {**policy("a"), "entity": "kestrel"}))

    def test_an_amount_that_cannot_be_is_refused_with_its_entry(self):
        hours = books((1, "purpose=a", f"ms {HOUR} time:available > time:work lot=ship:1"), (2, "purpose=a", f"ms {2 * HOUR} time:work lot=ship:1 > time:available"))
        self.assertIn("Corrections leave less than no time as work for a with ship:1", self.refused(hours, policy("a")))
        self.assertIn("e3: ", self.refused(books(*((at, "purpose=a place=aurora", *bought("ore", 1, 2 ** 63 - 1)) for at in (1, 2, 3))), policy("a")))

    def test_a_long_list_keeps_the_largest_and_sums_the_rest(self):
        rows = books(*((at, f"purpose=job-{at} place=aurora", *bought("ore", at, 100 * at)) for at in range(1, 7)), (7, "purpose=a", f"ms {HOUR} time:available > time:work", f"ms {2 * HOUR} time:available > time:wait"))
        page = self.flows(rows, policy("a"), "--rows", "1")
        self.assertEqual([(page[name]["rest"], len(page[name]["rows"])) for name in ("went", "hours", "stock", "origins")], [({"count": "13", "cr": "2100"}, 1), ({"count": "1", "ms": str(HOUR)}, 1), (None, 1), ({"count": "11", "cr": "1500"}, 1)])
        self.assertEqual((page["went"]["rows"][0]["amount"], page["hours"]["rows"][0]["state"], page["origins"]["rows"][0]["added"]), ("2100", "wait", "600"))
        self.assertEqual(self.flows(rows, policy("a"), "--rows", "all"), self.flows(rows, policy("a")))
        blank = lambda hour, units, way: (hour, "purpose=a place=aurora", f"item:ore {units} {way}", f"unpriced:ore {units} {way}")
        asked = self.flows(books((1, "purpose=a", paid(20, "loss:theft")), (2, "purpose=a", paid(30, "loss:pirates")), blank(3, 90, "in:mined > held:free"), blank(4, 50, "held:free > out:used")), policy("a"), "--rows", "1")["findings"]
        self.assertEqual(([(row["kind"], row["what"]) for row in asked["rows"]], asked["rest"]), ([("loss", "casualties: pirates")], {"count": "2", "cr": "20"}))

    def test_a_line_names_its_eight_largest_entries(self):
        def line(*amounts):
            [row] = self.job(self.flows(books(*((at + 1, "purpose=a", paid(amount, "fee")) for at, amount in enumerate(amounts))), policy("a")), "a")["costs"]
            return row["amount"], row["count"], row["entries"]
        self.assertEqual(line(20, 50, 10, 90, 30, 80, 40, 70, 60, 100), ("550", "10", ["e2", "e4", "e5", "e6", "e7", "e8", "e9", "e10"]))
        self.assertEqual(line(*[10] * 10), ("100", "10", ["e1", "e2", "e3", "e4", "e5", "e6", "e7", "e8"]))
        self.assertEqual(line(*[10] * 8, 20), ("100", "9", ["e1", "e2", "e3", "e4", "e5", "e6", "e7", "e9"]))
        [idle] = self.flows(books(*((0, "purpose=a place=aurora", *ship(f"ship:{at}", 100)) for at in range(1, 10))), policy("a"))["findings"]["rows"]
        self.assertEqual((idle["lots"], idle["count"], idle["entries"]), ({"count": "9", "names": [f"ship:{at}" for at in range(1, 9)]}, "9", [f"e{at}" for at in range(1, 9)]))

    def test_an_entry_counts_once_and_only_where_it_moved_something(self):
        page = self.flows(books((1, "purpose=a place=borealis", "item:ore 4 out:used > held:free"), (2, "purpose=a place=aurora", "item:ore 10 held:free > out:used"),
            (3, "purpose=a place=borealis", *bought("ore", 6, 60)), (4, "purpose=b place=borealis", "item:ore 10 held:free > held:free place=aurora")), policy("a", "b"))
        self.assertEqual([(row["from"], row["to"], row["job"], row["amount"], row["count"], row["entries"]) for row in page["went"]["rows"] if "overdrawn" in (row["from"], row["to"])],
            [("overdrawn", "stock", "a", "10", "1", ["e2"]), ("stock", "overdrawn", "b", "10", "1", ["e4"])])

    def test_the_same_books_print_the_same_bytes(self):
        made, rules = world(7)
        first = self.files(made.book, rules)[:2]
        for name in ("purposes", "places", "quotes", "keep"):
            random.Random(name).shuffle(rules[name])
        again = self.files(made.book, rules)[:2]
        self.assertEqual(len({answer("flows", *files) for files in (first, first, again)}), 1)
        self.assertEqual(len({answer("flows", *files, "--end", "used") for files in (first, first, again)}), 1)


class Page(Case):
    TEXT, FORMATS = ((ROOT / "docs" / name).read_text() for name in ("flows.md", "formats.md"))
    CODE = {name: (ROOT / "crates" / "flow" / "src" / f"{name}.rt").read_text() for name in ("verdict", "findings", "roles")}

    def table(self, head):
        rows = self.TEXT.split(f"\n| {head}")[1].split("\n\n")[0].splitlines()[2:]
        return [[cell.strip().strip("`*") for cell in row.strip("|").split("|")] for row in rows]

    def printed(self):
        home, pages = Path(self.enterContext(tempfile.TemporaryDirectory())), []
        for line in (*re.findall("^gaiap (.*)$", self.TEXT, re.M), "flows lantern.ndjson examples/plates/week-1.policy.json --trace ore-1-1-fuel"):
            words, _, name = line.partition(" > ")
            pages.append(answer(*(home / word if word == "lantern.ndjson" else ROOT / word if "/" in word else word for word in words.split())))
            if name:
                (home / name).write_text(pages.pop())
        return [json.loads(page) for page in pages]

    def test_the_picture_and_the_two_walks_are_what_the_program_prints(self):
        page, plate, credit = self.printed()
        went, amount = self.went(page), lambda text: round(float(text.replace(",", "")) * 100)
        start, sales, kept, hauler, fuel, carry, fee = (went[way] for way in (("opening", "credits", None, None), ("sales", "credits", "plate", "sell-plates"), ("credits", "kept", None, None),
            ("credits", "equipment", "hauler", "plates"), ("credits", "stock", "fuel", "bring-ore"), ("credits", "stock", "fuel", "sell-plates"), ("credits", "fees", None, "smelt")))
        widths = {int(at): int(width) for ats, width in re.findall(r"linkStyle ([\d,]+) .*stroke-width:(\d+)px", self.TEXT) for at in ats.split(",")}
        self.assertEqual([widths[at] * 5000 for at in sorted(widths)], [start, sales, kept, hauler, fuel, fee, carry, fuel, fuel + fee])
        self.assertEqual([amount(text) for text in re.findall(r'<br/>(?:<b>)?([\d,]+)(?:</b>)?"', self.TEXT)], [start, start + sales, sales, kept, hauler, fuel, fuel + fee, fuel + fee + carry])
        self.assertEqual([amount(text) for text in re.findall(r'-- "[a-z]+ (\d+)" ---', self.TEXT)], [fuel, fee, carry])
        self.assertEqual({row[0]: amount(row[4]) for row in self.table("Entry | What happens")}, {row["entry"]: int(row["of"]) for row in credit["ahead"]["rows"] if row["unit"] == "cr"})
        parts = self.table("| Entry | 100 plates")
        self.assertEqual({row[1]: amount(row[2]) for row in parts[:3]}, {row["entry"]: int(row["amount"]) for row in plate["starts"]["rows"] if row["key"].startswith("cr,")})
        [sale] = [row for row in plate["ends"]["rows"] if row["unit"] == "cr"]
        self.assertEqual([amount(row[2]) for row in parts[3:]], [int(sale["amount"]), int(sale["received"])])
        self.assertEqual([amount(row[2]) for row in parts], [100 * amount(row[3]) for row in parts])
        size = {"cr": 100, "units": 1, "hours": HOUR}
        self.assertEqual([(row[0], int(row[2].split()[0].replace(",", "")) * size[row[2].split()[1]]) for row in self.table("`checks` | Both sides")], [(row["id"], int(row["left"])) for row in page["checks"]])

    def test_every_word_and_every_field_is_explained(self):
        said = lambda file, words: re.findall(words, self.CODE[file])
        self.assertEqual([tuple(row[:2]) for row in self.table("`verdict` | `because`")], said("verdict", r'\("([a-z]+)", "([^"]+)"\)'))
        self.assertEqual({row[0]: row[3] for row in self.table("`kind` | It is there when")}, dict(said("findings", r'\n    \("([a-z-]+)", "([^"]+)"\)')))
        self.assertEqual({name for row in self.table("`end`") for name in row[::2]}, set(said("roles", r'\(End::\w+, "([a-z-]+)"\)')))
        fields = {name for kind, shape in FITS.schema["$defs"].items() if not kind.startswith("rest") for name in shape.get("properties", {})}
        told = set(re.findall("`([^`]+)`", self.TEXT.split("## Every field")[1].split("## Sums")[0]))
        self.assertEqual((fields - told, told - set(re.findall('"([^"]+)"', json.dumps(FITS.schema)))), (set(), {"credits", "budget", "--trace"}))

    def test_the_formats_show_what_the_program_prints(self):
        def within(part, whole):
            if isinstance(part, dict):
                return all(name in whole and within(own, whole[name]) for name, own in part.items())
            return all(any(within(own, other) for other in whole) for own in part) if isinstance(part, list) else part == whole
        page, _, credit = self.printed()
        for name, whole in (("## gaiap-flows/1", page), ("### gaiap-trace/1", credit)):
            shown = json.loads(self.FORMATS.split(f"\n{name}\n")[1].split("```json\n")[1].split("```")[0])
            self.assertTrue(within(shown, whole), name)


class Second(unittest.TestCase):
    maxDiff = None

    def told(self, work, cases):
        with ProcessPoolExecutor(4) as pool:
            rows = list(pool.map(work, cases))
        self.assertEqual([row[:2] for row in rows if row[1]], [])
        return set().union(*(row[2] for row in rows))

    def test_every_booked_example_is_told_the_same_way_twice(self):
        cases = [(PLATES / "events.ndjson", PLATES / f"week-{week}.policy.json") for week in (1, 2, 3, 4)] + [(ROOT / "examples" / "lantern" / "events.ndjson", ROOT / "examples" / "lantern" / "policy.json")]
        stories = sorted((ROOT / "examples" / "book" / "cases").glob("*.ndjson"))
        self.assertGreater(len(stories), 30)
        self.told(booked, cases + [(story, ROOT / "examples" / "book" / "policy.json") for story in stories])

    def test_random_books_are_told_the_same_way_twice_and_reach_every_word(self):
        named = lambda file, words: set(re.findall(words, (ROOT / "crates" / "flow" / "src" / file).read_text()))
        words = [named("findings.rt", r'\n    \("([a-z-]+)", "'), named("verdict.rt", r'\("[a-z]+", "([^"]+)"\)'), named("roles.rt", r'\(End::\w+, "([a-z-]+)"\)')]
        self.assertEqual([len(group) for group in words], [15, 16, 12])
        self.assertEqual(set().union(*words) - self.told(drawn, range(480)), set())


if __name__ == "__main__":
    unittest.main()
