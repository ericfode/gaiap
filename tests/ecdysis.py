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

COMPARED = """
In the treasury | wealth.treasuryCenti | purse:treasury
In wallets | wealth.walletsCenti | purse:wallet:
Set aside for a parcel, and tax paid ahead | trial_balance.Assets — Committed Funds + trial_balance.Assets — Tax Prepayments | asset:restricted + asset:advance:tax
Stock | balance_sheet.currentAssetsCenti - cash_flow.closingCashCenti - trial_balance.Assets — Committed Funds - trial_balance.Assets — Tax Prepayments | asset:stock
Ships and stations | balance_sheet.capitalAssetsCenti | asset:plant
**Together** | balance_sheet.totalAssetsCenti | asset:
Paid in, or there at the start | balance_sheet.contributedStarterCapitalCenti | equity:opening + equity:contributed
Found, less missing | trial_balance.Equity — Unattributed (Audit) | equity:unidentified:
Changed beside the result | trial_balance.Equity — PP&E Material Capitalization + trial_balance.OpEx — Tax & Bounties | nothing
Result | income_statement.netIncomeCenti | revenue: + expense:
**Together** | equity_bridge.actualClosingEquityCenti | asset:
Revenue | income_statement.totalRevenueCenti | revenue:
Goods | trial_balance.COGS — Market Purchases | expense:goods + expense:fee:listing
Fuel | trial_balance.COGS — Fuel | expense:fuel
Fees of plants | trial_balance.COGS — Facility Labor | nothing
Fees of markets | trial_balance.COGS — Market & Service Fees | expense:fee
Insurance | trial_balance.OpEx — Other | expense:premium
Upkeep of the station | trial_balance.OpEx — Station Active MRO + trial_balance.OpEx — Station MRO Variance | expense:upkeep:station
Goods that vanished | trial_balance.OpEx — Lockbox Physical Shrinkage | nothing
Goods given away | balance_sheet.totalLiabilitiesCenti | expense:aid
Goods lost with a ship | balance_sheet.totalLiabilitiesCenti | expense:loss:pirate
Stock at the price of today | income_statement.netNonOperatingCenti | nothing
**Together** | income_statement.netIncomeCenti | revenue: + expense:
At the start | cash_flow.openingCashCenti | flow:equity:opening
From owners | cash_flow.financingCashFlowCenti | flow:equity:contributed
For ships and stations | cash_flow.investingCashFlowCenti | flow:asset:plant + flow:asset:plant:building
For all other work | cash_flow.operatingCashFlowCenti | flow:asset:advance: + flow:asset:advance + flow:asset:stock + flow:expense: + flow:liability: + flow:revenue: + flow:asset:restricted + asset:restricted + asset:advance:tax
Not explained | cash_flow.unidentifiedCashFlowCenti | flow:equity:unidentified:
Set aside | cash_flow.cashCommittedNetCenti | nothing - asset:restricted - asset:advance:tax
**At the end** | cash_flow.closingCashCenti | asset:cash
Guard the lanes | order_economics.guard-lanes.cashCenti | job:guard-lanes
Make steel at Foundry | order_economics.lantern-steel.cashCenti | job:lantern-steel
Trade water into Aurora | order_economics.trade-water.cashCenti | job:trade-water
Carry freight for others | order_economics.carry-freight.cashCenti | job:carry-freight
The three others | order_economics.mine-ore.cashCenti + order_economics.grow-foundry.cashCenti + orders.keep-aurora.earnedCenti | job:mine-ore + job:grow-foundry + job:keep-aurora
Without an order | balance_sheet.totalLiabilitiesCenti | job:-
**Together** | wealth.totalEarnedCr - wealth.totalSpentCr | job:
With what the orders delivered | order_economics.*.realizedCenti | job:
Hours of all orders | orders.*.berthHours | hours
"""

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

LATE = """
0 @- #- nobody count cash(0 treasury)
60 #trade-ore buy <vega> by(cash wallet:pilot-1 4000) goods(ore 20 hold:pilot-1)
180 #trade-ore sell <vega> goods(ore 5 hold:pilot-1) by(cash wallet:pilot-1 1500) seen(postgres:6, postgres:7, 240)
480 #trade-ore sell <kestrel> goods(ore 4 hold:pilot-1) by(cash wallet:pilot-1 1200) seen(postgres:11, postgres:12, 540)
480 #trade-ore collect <reserve> from(support) to(cash wallet:pilot-1 100) seen(postgres:11, postgres:12, 540)
660 #trade-ore begin bids:pilot-1 as(bid) cash(wallet:pilot-1 9400) seen(postgres:14, postgres:15, 720)
840 #trade-ore buy <vega> by(escrow bids:pilot-1 3760) goods(water 4 locker:aurora:pilot-1)
1020 #trade-ore move cash(bids:pilot-1 5640) to(wallet:pilot-1) seen(postgres:20, postgres:21, 1080)
1020 #trade-ore close bids:pilot-1 seen(postgres:20, postgres:21, 1080)
1140 #trade-ore move goods(ore 2 hold:pilot-1) to(locker:aurora:pilot-1)
1260 #trade-ore begin asks:aurora:pilot-1 as(ask) goods(ore 2 locker:aurora:pilot-1, ore 4 hold:pilot-1) seen(postgres:24, postgres:25, 1320)
1560 #trade-ore move goods(ore 6 asks:aurora:pilot-1) to(locker:aurora:pilot-1) seen(postgres:29, postgres:30, 1620)
1560 #trade-ore close asks:aurora:pilot-1 seen(postgres:29, postgres:30, 1620)
1740 #trade-ore gap how(found) cash(wallet:pilot-1 800) seen(postgres:32, postgres:33, 1800)
1740 #trade-ore gap how(missing) goods(ore 3 hold:pilot-1) seen(postgres:32, postgres:33, 1800)
1740 @- #- count goods(fuel 50 tank:pilot-1, ore 2 hold:pilot-1) cash(95840 wallet:pilot-1)
1860 @- #- nobody count goods(ore 6 locker:aurora:pilot-1, water 4 locker:aurora:pilot-1)
3599.999 @- #trade-ore work ship:pilot-1 time(work 1860000)
"""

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
    return f"{'−' if amount < 0 else ''}{abs(amount) // 100:,}.{abs(amount) % 100:02}"


def added(text, value):
    terms = re.split(r" ([+-]) ", f"nothing + {text}")
    return sum((-1 if sign == "-" else 1) * value(name) for sign, name in zip(["+", *terms[1::2]], terms[::2]) if name != "nothing")


def reported(reports, path):
    found = [reports]
    for key in path.split("."):
        found = [inner for one in found for inner in (one.values() if key == "*" else [one[key]])]
    credit = path.startswith(("trial_balance.COGS", "trial_balance.OpEx", "trial_balance.Equity"))
    return (-1 if credit else 1) * (sum(map(int, found)) if isinstance(found[0], str) else round(100 * sum(found)))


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

    def totals(self, books):
        sums = Counter({account: amount if account.startswith("asset:") else -amount for account, amount in books.sums().items()})
        for (account, place), amount in books.sums(lambda entry, end: (end.get("place"),)).items():
            sums[f"purse:{place}"] += amount if account == "asset:cash" else 0
        for purpose, amount in self.orders(books).items():
            sums[f"job:{purpose}"] = amount
        for entry in books.journal:
            for move in entry["moves"]:
                source, target = move["from"]["account"], move["to"]["account"]
                if target == "asset:cash" != source:
                    sums[f"flow:{source}"] += int(move["amount"])
                if source == "asset:cash" != target:
                    sums[f"flow:{target}"] -= int(move["amount"])
                if source == "time:available":
                    sums["hours"] += int(move["amount"])
        sums["hours"] //= HOUR // 100
        return sums

    def test_every_total_of_ecdysis_beside_ours(self):
        sums, reports = self.totals(self.world("one file")[0]), json.loads((WORLDS / "lantern/reports.json").read_text())
        ours = lambda name: sum(amount for account, amount in sums.items() if account == name or name.endswith(":") and account.startswith(name))
        wanted, parts = [], [0, 0]
        for line in COMPARED.strip().splitlines():
            name, there, here = line.split(" | ")
            pair = [added(there, lambda path: reported(reports, path)), added(here, ours)]
            wanted.append((name, *map(credits, pair)))
            if name.startswith("**"):
                self.assertEqual(parts, pair, name)
            parts = [0, 0] if name.startswith("**") else [one + other for one, other in zip(parts, pair)]
        self.assertEqual(re.findall(r"^\| ([^|]+) \| (−?[\d,.]+) \| (−?[\d,.]+) \|", PAGE, re.M), wanted)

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

    def test_late_answers_are_told_when_the_change_was_seen(self):
        books, _ = self.world("late")
        self.assertEqual(books.told(), LATE.strip().splitlines())
        self.assertEqual(books.asked(), ["a message or a late answer names a sum that no reading shows: 900"])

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
