"""Compare the books made from the rows of ecdysis with stories and sums worked out by hand, with ecdysis's own totals and with a second calculation."""

import json
import re
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import ecdysis_rows
from ecdysis_cases import CASES, RULES, STOCK
from ecdysis_random import Morning, counted
from ecdysis_rows import HOUR, START, Books, World, ran

ROOT = Path(__file__).resolve().parents[1]
WORLDS, PAGE = ROOT / "examples/ecdysis", (ROOT / "docs/ecdysis.md").read_text()
FILES = {"one file": ["lantern/rows"], "two files": ["lantern/first-hour", "lantern/the-rest"], "late": ["late/rows"], "every rule": ["every-rule/rows"]}
SEEDS = range(40)

FUEL, ORE = 200, 7 * 200
STEEL, WATER = ORE + 3000, 20 * 1000 + 4 * 900 + 6 * FUEL
OLD_WATER = 20 * 1400 + 4 * 1200 + 16 * 1200
KEPT = 4 * (OLD_WATER + 16 * WATER // 24) // 56
LANTERN = {
    "revenue:goods": -(4 * 1500 + 3 * 3000 + 3000 + 4000),
    "revenue:service:bounty": -7500,
    "revenue:service:salvage": -1000,
    "revenue:service:freight": -1200,
    "revenue:recovery:insurance": -20000,
    "expense:goods": 4 * WATER // 24 + 1 + 4 * STEEL // 10 + 2 * STEEL // 10 + 150,
    "expense:aid": WATER // 24,
    "expense:fuel": (2 + 8) * FUEL,
    "expense:fee": 95 + 200 + 150 + 100,
    "expense:fee:listing": 100,
    "expense:premium": 1500,
    "expense:loss:pirate": (39 + 11) * FUEL,
    "expense:upkeep:station": 2 * KEPT,
    "equity:opening": -(500_000 + 130_000 + 1100 - 5000 + 2_000_000 + 250 * FUEL + OLD_WATER + 5 * 1200 + 3 * 2400),
    "equity:contributed": -(10_000 + 30 * FUEL),
    "equity:unidentified:found": -800,
    "equity:unidentified:missing": 2 * FUEL + KEPT // 2 + 1 + 2400,
    "asset:cash": 524_455 + 81_850,
    "asset:restricted": 2000,
    "asset:advance:tax": 2500,
    "asset:plant": 2_000_000 + 25_000 + 2 * STEEL // 10 + 15_000,
}
ORDERS = {"guard-lanes": 28_500 - 1500 - 50 * FUEL, "lantern-steel": 16_000 - 250 - 2 * FUEL - 2790, "trade-water": 6000 - 4134 - 1033 - 395, "carry-freight": 1200 - 8 * FUEL, "-": -2 * KEPT}
OPEN = {"lantern": {("gift", "item:water"): -1}, "every-rule": {
    ("ship-bids", "cr"): 700, ("job", "item:water"): 4, ("shipment", "cr"): 700, ("job", "cr"): 1000, ("shipment", "item:ore"): 3, ("gift", "item:water"): -2, ("commission", "cr"): 700,
    ("commission", "item:ore"): 3, ("gift", "cr"): 200, ("gift", "item:ore"): 3, ("mission", "cr"): 700, ("mission", "item:ore"): 3}}

BALANCE, INCOME, FLOW, WEALTH = "balance_sheet", "income_statement", "cash_flow", "wealth"
COMPARED = {
    "Credits at the start": ([(FLOW, "openingCashCenti")], 631_100),
    "Credits that owners paid in": ([(FLOW, "financingCashFlowCenti")], 10_000),
    "Credits at the end": ([(FLOW, "closingCashCenti")], ["asset:cash"]),
    "In the treasury": ([(WEALTH, "treasuryCenti")], 524_455),
    "In wallets": ([(WEALTH, "walletsCenti")], 81_850),
    "Set aside with a parcel": ([("trial_balance", "Assets — Committed Funds")], ["asset:restricted"]),
    "Tax paid ahead": ([("trial_balance", "Assets — Tax Prepayments")], ["asset:advance:tax"]),
    "Stock": ([(BALANCE, "currentAssetsCenti"), -606_305, -2000, -2500], ["asset:stock"]),
    "Ships and stations": ([(BALANCE, "capitalAssetsCenti")], ["asset:plant"]),
    "**All that is owned**": ([(BALANCE, "totalAssetsCenti")], ["asset:"]),
    "Revenue": ([(INCOME, "totalRevenueCenti")], ["revenue:"]),
    "Goods": ([("trial_balance", "COGS — Market Purchases")], ["expense:goods", "expense:fee:listing"]),
    "Fuel": ([("trial_balance", "COGS — Fuel")], ["expense:fuel"]),
    "Work in plants": ([("trial_balance", "COGS — Facility Labor")], []),
    "Market fees": ([("trial_balance", "COGS — Market & Service Fees")], ["expense:fee"]),
    "Insurance": ([("trial_balance", "OpEx — Other")], ["expense:premium"]),
    "Upkeep of the station": ([("trial_balance", "OpEx — Station Active MRO"), ("trial_balance", "OpEx — Station MRO Variance")], ["expense:upkeep:station"]),
    "Goods that vanished": ([("trial_balance", "OpEx — Lockbox Physical Shrinkage")], []),
    "Goods given away": ([], ["expense:aid"]),
    "Goods lost with a ship": ([], ["expense:loss:pirate"]),
    "Price changes of the stock": ([(INCOME, "netNonOperatingCenti")], []),
    "**Result**": ([(INCOME, "netIncomeCenti")], ["revenue:", "expense:"]),
    "Trade water into Aurora": ("trade-water", "trade-water"),
    "Make steel at Foundry": ("lantern-steel", "lantern-steel"),
    "Guard the lanes": ("guard-lanes", "guard-lanes"),
    "Carry freight for others": ("carry-freight", "carry-freight"),
    "Without an order": ([], "-"),
}
COSTS = {"Goods", "Fuel", "Work in plants", "Market fees", "Insurance", "Upkeep of the station", "Goods that vanished", "Goods given away", "Goods lost with a ship"}

LEVEL = {"itemId": "ore", "priceCenti": 300, "qty": 40}
ORE_RUN = f"""
book aurora 0 {json.dumps({"bids": [LEVEL, {**LEVEL, "ownerTag": "lantern"}], "asks": [{**LEVEL, "priceCenti": 400, "qty": 9}], "observedAtByItem": [{"itemId": "ore", "atMs": START - 5}]})}
order feed {{"title":"Feed Aurora","kind":"upkeep"}}
order trade {{"title":"Bring ore","kind":"logistics","parent":"feed","pilots":2,"credits":50000,"flows":[{{"resourceId":"item:aurora:ore","unitsPerHr":2.5}},{{"resourceId":"item:borealis:ore","unitsPerHr":-9}}],"made":[[-60,"incumbent"],[1800,"incumbent"]]}}
order done {{"status":"archived","given":-7200,"ended":-3600}}
order dream {{"status":"draft"}}
had 90 fuel tank
had 9000 cr wallet
30 read @borealis
60 spacemolt/buy @borealis {{"item_id":"ore","quantity":20,"fills":[{{"quantity":20,"price_each":2,"counterparty":"vega"}}]}}
  4000 cr wallet > expense:market_purchase
  20 ore revenue:purchase_volume > hold
300 spacemolt/travel @aurora
  5 fuel tank > expense:fuel_burn
900 spacemolt_storage/deposit @aurora
  20 ore hold > shelf
"""
POLICY = {
    "purposes": [
        {"id": "dream", "parent": None, "title": "dream", "level": "order", "aim": "earn", "plan": [], "revisions": [(1, 0, 0, "paused", "dream-r1", None)]},
        {"id": "feed", "parent": None, "title": "Feed Aurora", "level": "standing", "aim": "support", "plan": [], "revisions": [(1, 0, 0, "active", "feed-r1", None)]},
        {"id": "trade", "parent": "feed", "title": "Bring ore", "level": "order", "aim": "move", "plan": [("hours", "2"), ("units:ore", "5")],
         "revisions": [(1, -60, -60, "active", "trade-r1", "50000"), (2, 1800, 1800, "active", "trade-r2", "50000")]},
    ],
    "uses": [("ore", "borealis", "supply")],
    "quotes": [("ore", "aurora", "ask", "400", "9", -5), ("ore", "aurora", "bid", "300", "40", -5)],
    "ways": [("carry:ore:borealis:aurora", "20 ore aurora", ["5 fuel borealis", "20 ore borealis"], "0", "hauler", "600000")],
}

REFUSED = (
    ("the last line is missing", lambda rows: rows[:-1], "has no end line, so it is cut short"),
    ("the first line is missing", lambda rows: rows[1:], "does not start with its export line"),
    ("a posting is missing", lambda rows: [row for at, row in enumerate(rows) if '"line_no":1' not in row], "postings: 1 rows, but the end line says 2. Export the file again"),
    ("another kind of file", lambda rows: [rows[0].replace("gaiap-ecdysis/1", "gaiap-ecdysis/9"), *rows[1:]], "is no gaiap-ecdysis/1"),
    ("a line that psql did not write", lambda rows: [*rows[:2], "SET", *rows[2:]], "line 3: not a line of rows.sql"),
    ("no epoch", lambda rows: [row for row in rows if '"game_epochs"' not in row], "No epoch covers the moment this file begins"),
)
WORDS = (
    (["--entity", "lantern", "--out", "OUT"], "Usage: gaiap import ROWS"),
    (["ROWS", "--out", "OUT"], "Usage: gaiap import ROWS"),
    (["ROWS", "--entity", "lantern"], "Usage: gaiap import ROWS"),
    (["ROWS", "--entity", "lantern", "--out"], "--out needs a value"),
    (["ROWS", "--entity", "lantern", "--out", "OUT", "--fast"], "There is no --fast"),
    (["nowhere.ndjson", "--entity", "lantern", "--out", "OUT"], "nowhere.ndjson"),
)


def credits(amount):
    return f"{'-' if amount < 0 else ''}{abs(amount) // 100:,}.{abs(amount) % 100:02}"


class Case(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home, self.runs = Path(home.name), 0

    def folder(self):
        self.runs += 1
        folder = self.home / str(self.runs)
        folder.mkdir()
        return folder

    def books(self, *texts, **more):
        folder = self.folder()
        files = [folder / f"rows-{at}.ndjson" for at in range(len(texts))]
        for file, text in zip(files, texts):
            file.write_text(text)
        return Books(folder, files, **more)

    def world(self, name):
        files = [WORLDS / f"{file}.ndjson" for file in FILES[name]]
        return Books(self.folder(), files), files[-1].read_text()


class Stories(Case):
    def check(self, text):
        world = World(text)
        books = self.books(*world.files())
        self.assertEqual(books.told(), world.wanted)
        self.assertEqual(books.asked(), world.asks)
        self.assertEqual(books.apart(world.files()[-1]), dict(world.apart))
        if world.opened:
            self.assertEqual(books.told(True), world.opened)

    def test_every_account(self):
        for line in RULES.strip().splitlines():
            did, posting, wanted = line.split(" | ")
            with self.subTest(case=f"{did} | {posting}"):
                self.check(f"{STOCK}60 {did}\n  {posting}\n" + "".join(f"= 60 {event}\n" for event in wanted.split(" ; ")))

    def test_every_story(self):
        for story in CASES.split("\n== ")[1:]:
            title, _, text = story.partition("\n")
            with self.subTest(case=title):
                self.check(text)

    def test_invented_mornings(self):
        for seed in SEEDS:
            morning = Morning(seed)
            world = World("\n".join(morning.lines))
            for files in ([world.rows()], world.files()):
                with self.subTest(seed=seed, files=len(files)):
                    wanted, books = Counter(morning.want), self.books(*files)
                    for seen, answered, amount in morning.apart:
                        if len(files) > 1 and START + seen * 1000 < world.cut <= START + answered * 1000:
                            wanted["begin", "unresolved", "cr"] += amount
                            wanted["move", "", "cr"] += amount
                    self.assertEqual(counted(books.events), +wanted)
                    self.assertEqual(books.apart(files[-1]), morning.left())
                    self.assertEqual(books.asked(), [])


class Lantern(Case):
    def test_the_sums_worked_out_by_hand(self):
        books, _ = self.world("one file")
        sums = books.sums()
        self.assertEqual({name: sums[name] for name in LANTERN}, LANTERN)
        self.assertEqual({name for name in sums if not name.startswith("memo:")}, {*LANTERN, "asset:stock"})
        self.assertEqual(self.orders(books), ORDERS)

    def orders(self, books):
        sums = Counter()
        for (account, purpose), amount in books.sums(lambda entry, end: (end.get("purpose", "-"),)).items():
            if account.startswith(("revenue", "expense")):
                sums[purpose] -= amount
        return dict(sums)

    def test_two_files_tell_what_one_file_tells(self):
        one, two = (self.world(name)[0].sums() for name in ("one file", "two files"))
        dearer = {"equity:opening": -3 * 600, "equity:unidentified:missing": 600, "asset:stock": 2 * 600}
        self.assertEqual({name: two[name] - one[name] for name in {*one, *two} if two[name] != one[name]}, dearer)

    def test_every_total_of_ecdysis_beside_ours(self):
        books, _ = self.world("one file")
        sums, orders, reports = books.sums(), self.orders(books), json.loads((WORLDS / "lantern/reports.json").read_text())
        rows = dict(re.findall(r"^\| ([^|]+) \| ([-0-9.,]+ \| [-0-9.,]+) \| [^|]+ \|$", PAGE, re.M))
        for name, (theirs, ours) in COMPARED.items():
            sign = -1 if name in COSTS or name in ("Revenue", "**Result**") and ours else 1
            if isinstance(theirs, str):
                there = int(reports["orders"][theirs]["earnedCenti"]) - int(reports["orders"][theirs]["spentCenti"])
            else:
                there = sum(one if isinstance(one, int) else int(reports[one[0]][one[1]]) for one in theirs) * (-1 if name in COSTS else 1)
            if isinstance(ours, str):
                here = orders[ours]
            else:
                exact = lambda account: any(account.startswith(one) if one.endswith(":") else account == one for one in ours)
                here = ours if isinstance(ours, int) else sign * sum(amount for account, amount in sums.items() if exact(account))
            with self.subTest(case=name):
                self.assertEqual(rows.get(name), f"{credits(there)} | {credits(here)}")
        self.assertEqual(list(rows), list(COMPARED))

    def test_the_policy_holds_ways_and_prices(self):
        policy = self.world("one file")[0].policy
        self.assertEqual([(way["id"], way["gives"]["units"], [need["units"] for need in way["needs"]], way["fees"], way["hoursMs"]) for way in policy["ways"]], [
            ("carry:water:borealis:aurora", "24", ["6", "24"], "0", "300000"), ("fetch:ore:foundry", "20", ["7"], "0", "540000"),
            ("make:module:foundry", "1", ["2"], "150", "0"), ("make:steel:foundry", "10", ["20"], "3000", "0")])
        self.assertEqual([(one["item"], one["place"], one["side"], one["price"], one["depth"]) for one in policy["quotes"]], [
            ("water", "aurora", "ask", "1500", "30"), ("water", "aurora", "bid", "1400", "20"), ("fuel", "borealis", "ask", "200", None), ("water", "borealis", "ask", "1000", "100"),
            ("water", "borealis", "bid", "900", "50"), ("ore", "foundry", "ask", "300", "100"), ("ore", "foundry", "bid", "200", "100"), ("steel", "foundry", "ask", "3400", "50"),
            ("steel", "foundry", "bid", "3000", "50")])


class Worlds(Case):
    def test_every_place_holds_what_ecdysis_says(self):
        for name, files in FILES.items():
            with self.subTest(case=name):
                books, rows = self.world(name)
                self.assertEqual(books.apart(rows), OPEN.get(files[0].split("/")[0], {}))
                self.assertIn("WHAT TO DO NEXT" if "file" in name else "DO", ran("report", books.folder / "journal.ndjson", books.folder / "policy.json", "--brief"))

    def test_the_same_rows_give_the_same_bytes(self):
        one, two = (self.world("every rule")[0].folder for _ in range(2))
        for name in ("events.ndjson", "policy.json", "questions.json"):
            self.assertEqual((one / name).read_bytes(), (two / name).read_bytes())

    def test_an_order_becomes_a_job_with_a_plan(self):
        books, moment = self.books(World(ORE_RUN).rows()), lambda text: (int(text) - START) // 1000
        policy = books.policy
        purposes = [{**row, "plan": [(one["measure"], one["amount"]) for one in row["plan"]],
                     "revisions": [(one["revision"], moment(one["effectiveMs"]), moment(one["admittedMs"]), one["status"], one["authority"], one["ceiling"]) for one in row["revisions"]]} for row in policy["purposes"]]
        goods = lambda one: f"{one['units']} {one['item']} {one['place']}"
        self.assertEqual({
            "purposes": purposes, "uses": [(one["item"], one["place"], one["designation"]) for one in policy["uses"]],
            "quotes": [(one["item"], one["place"], one["side"], one["price"], one["depth"], int(one["atMs"]) - START) for one in policy["quotes"]],
            "ways": [(way["id"], goods(way["gives"]), [goods(need) for need in way["needs"]], way["fees"], way["ship"], way["hoursMs"]) for way in policy["ways"]]}, POLICY)
        self.assertEqual((policy["period"], policy["prior"]), ({"fromMs": str(START - 1), "toMs": str(START + HOUR - 1), "knownByMs": str(START + HOUR)}, None))
        kinds = {place["id"]: (place["parent"], place["kind"]) for place in policy["places"]}
        self.assertEqual((kinds["aurora"], kinds["hold:pilot-1"], kinds["wallet:pilot-1"]), (("dawn", "station"), ("aurora", "ship"), (None, "account")))
        self.assertEqual([(party["id"], party["kind"]) for party in policy["parties"]], [("pilot-1", "member"), ("pilot-2", "member"), ("pilot-3", "member"), ("vega", "independent")])

    def test_our_own_policy_replaces_what_ecdysis_says(self):
        own = self.home / "own.json"
        own.write_text('{"turnMs":"600000","reserve":"100","uses":[]}')
        policy = self.books(World(ORE_RUN).rows(), own=own).policy
        self.assertEqual((policy["turnMs"], policy["reserve"], policy["uses"], len(policy["ways"])), ("600000", "100", [], 1))


class Refusals(Case):
    def refused(self, wanted, call):
        with self.assertRaises(AssertionError) as caught:
            call()
        self.assertIn(wanted, str(caught.exception))

    def test_a_broken_file(self):
        rows = World("had 1 cr wallet\n60 read\n  1 cr nobody > wallet").rows().splitlines()
        self.books("\n".join(rows))
        for name, change, wanted in REFUSED:
            with self.subTest(case=name):
                self.refused(wanted, lambda: self.books("\n".join(change(rows))))

    def test_files_that_do_not_follow_each_other(self):
        world = World("had 1 cr wallet", hours=3)
        first, last = world.rows(until=START + HOUR), world.rows(START + 2 * HOUR)
        self.refused("One file ends at 1800003599999, the next begins at 1800007199999. Export the time between them", lambda: self.books(first, last))
        next_, older = world.rows(START + HOUR), first.replace(f'"snapshot_ms":{START + HOUR}', f'"snapshot_ms":{START + 9 * HOUR}')
        self.refused("The files are not in the order in which they were taken", lambda: self.books(older, next_))

    def test_words_that_say_too_little(self):
        rows = self.home / "rows.ndjson"
        rows.write_text(World("had 1 cr wallet").rows())
        for words, wanted in WORDS:
            with self.subTest(case=" ".join(words)):
                self.refused(wanted, lambda: ran("import", *[{"ROWS": rows, "OUT": self.home / "out"}.get(word, word) for word in words]))

    def test_the_help_says_what_to_run(self):
        text = ran("import", "--help")
        self.assertEqual(text, ran("import"))
        for path in re.findall(r"\S+\.sql", text):
            self.assertTrue((ROOT / path).is_file())
        for line in ("gaiap.from_ms=FROM", "psql", "gaiap import", "gaiap book", "gaiap report"):
            self.assertIn(line, text)


if __name__ == "__main__":
    ecdysis_rows.PROGRAM = str(Path(sys.argv.pop(1)).resolve())
    if sys.argv[1:] and sys.argv[1][0].isdigit():
        SEEDS = range(*map(int, sys.argv.pop(1).split("-")))
    unittest.main()
