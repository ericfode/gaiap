"""gaiap report prints the pages that were worked out by hand, and the same as a second calculation."""

from fractions import Fraction
import itertools
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
import unittest

import book_events
from manage_twin import Twin, differences, whole
from manage_world import HOUR, World

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES, GUIDE = ROOT / "examples", ROOT / "docs" / "report.md"
sys.path.insert(0, str(EXAMPLES / "manager"))

import faction
import make
from pages import Desk, finished, loaded
import pilot
from pilot import event, purpose, quote, way
from say import asset, cash, good, into, line, till

HOME = tempfile.TemporaryDirectory()
DESK = Desk(sys.argv.pop(1), HOME.name)
run, told, booked, page, brief = DESK.run, DESK.told, DESK.booked, DESK.page, DESK.brief
CR, DAY, WEEKS = 100, 24 * HOUR, (1, 2, 3, 4)
NEVER = r"null|None (?!of)|[Oo]nly 0\.00|say 0\.00|for 0\.00|_| \n| [,.;:]|\.\.|\(\)|\b1 [a-z]+s (at|in|are)\b|(?m:^(?! +-?[\d.,]+  ).*\S  \S)|counted (?:[^.]* )?([\w-]+),[^.]* \2(?![\w-])"

PLATES = """
received      1200   2400   2400   2400
fuel           400    600    800    800
fees           100    200    200    200
ore              0    400      0      0
hauler         700    700      0      0
result         700   1200   1400   1400
before           -    700   1200   1400
purse         2000   2500   3900   5300
free             0    500   1900   3300
equity        6100   7300   8700  10100
carry          400    800    800    800
carry-hour      10     10     10     10
mine           200    200    400    400
mine-hour        5      5      5      5
smelt          100    200    200    200
usual         7.50   8.33   7.50   7.50
crafting       140    280    280    280
saving         300    400    600    600
left           700   1200   1400   1400
more             -    500    200      0
payback          -    1.4    3.5      -
verdict    unknown  turns  turns stands
holds        ships  goods buyers buyers
"""
LEVERS = {
    1: [["open plate aurora at 12.00", "50000", "100", "1250", "70000", "0", "bid"], ["move bring-ore to open plate aurora at 12.00", "30000", "100", "750", "90000", "0", "bid"]],
    2: [["make ore foundry", "20000", "200", "500", "0", "0", "need"]], 3: [], 4: []}
GROWS = {"carried": "Only with your savings", "closed": "Not yet. The rise came from a service you owe and did not give", "dear": "Not yet. The rise came from better prices",
         "idle": "No, it stands still: what you added has no work", "loan": "Yes", "loan-2": "Only with money from outside", "old-stock": "No, it stands still: it eats up your stock",
         "own-fuel": "Nobody can say yet: this is the first week", "replaced": "Not yet. The rise came from losses that did not come again", "two-haulers": "No, it slows down",
         "unpriced": "Nobody can say: nobody knows what spice brought at Foundry the week before", "unsure": "Nobody can say: 4.77% of what moved in this week is unexplained", "water": "No, it runs down: it eats up your stock"}
PLANS = {1: (["open plate aurora at 12.00"], "120000"), 2: (["make ore foundry"], "140000"), 3: ([], None), 4: ([], None)}


week = lambda number: (loaded(EXAMPLES / "plates" / "events.ndjson"), loaded(EXAMPLES / "plates" / f"week-{number}.policy.json"))
fare = lambda name, hour, amount: event(name, hour, "earn", {"services": [line("fare", amount * CR)], "by": [cash()]}, purpose="mine", actor="pilot-1", party="yard", place="aurora")
row = lambda rows, **keys: next((own for own in rows if all(own[key] == value for key, value in keys.items())), None)
job = lambda page, name: row(page["jobs"]["rows"], id=name)
cents = lambda text: None if text == "-" else round(Fraction(text) * CR)
answered = lambda own: not any(turn["holdsBack"] and turn["holdsBack"]["way"] and turn["holdsBack"]["by"] != "buyers" for turn in own["wheel"]["turns"][-1:]) or own["levers"]["rows"] or "say until then if" in str(own["ask"])


READ = {
    "received": lambda own: own["result"]["cash"]["received"],
    **{name: lambda own, name=name: sum(int(part["amount"]) for part in own["went"]["credits"]["out"]["rows"] if (part["item"] or part["use"]) == name) for name in ("fuel", "fees", "ore", "hauler")},
    "result": lambda own: own["result"]["netIncome"], "before": lambda own: own["result"]["before"], "purse": lambda own: own["result"]["cash"]["end"],
    "free": lambda own: own["result"]["cash"]["free"], "equity": lambda own: own["result"]["equity"]["end"],
    "carry": lambda own: job(own, "sell-plates")["result"], "carry-hour": lambda own: job(own, "sell-plates")["perHour"],
    "mine": lambda own: job(own, "bring-ore")["result"], "mine-hour": lambda own: job(own, "bring-ore")["perHour"], "smelt": lambda own: job(own, "smelt")["result"],
    "usual": lambda own: own["jobs"]["usual"]["rows"][0]["perHour"], "crafting": lambda own: own["crafts"]["adds"], "saving": lambda own: own["crafts"]["saves"],
    "left": lambda own: own["wheel"]["turns"][-1]["left"], "more": lambda own: (own["wheel"]["turns"][-1]["more"] or {"amount": None})["amount"],
    "payback": lambda own: None if own["wheel"]["turns"][-1]["payback"] is None else Fraction(own["wheel"]["turns"][-1]["payback"]) / 100,
}
SAID = {"verdict": lambda own: own["wheel"]["turns"][-1]["verdict"], "holds": lambda own: own["wheel"]["turns"][-1]["holdsBack"]["by"]}


class Plates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.books = {number: booked(f"week-{number}", *week(number)) for number in WEEKS}
        cls.pages = {number: page(books) for number, books in cls.books.items()}

    def altered(self, change, number=1):
        events, policy = week(number)
        events = [event for event in events if int(event["effectiveMs"]) <= int(policy["period"]["toMs"])]
        change({event["id"]: event for event in events}, policy)
        return booked("altered", [event for event in events if event["data"]], policy)

    def test_four_weeks_give_the_numbers_of_the_table(self):
        for name, *values in map(str.split, PLATES.strip().splitlines()):
            for number, value in zip(WEEKS, values, strict=True):
                with self.subTest(week=number, line=name):
                    own = self.pages[number]
                    self.assertEqual(*((SAID[name](own), value) if name in SAID else (whole(READ[name](own)), cents(value))))

    def test_the_levers_are_the_ones_worked_out_by_hand(self):
        for number, own in self.pages.items():
            with self.subTest(week=number):
                rows, plan = own["levers"]["rows"], own["levers"]["plan"]
                self.assertEqual([[lever[key] for key in ("name", "adds", "units", "perHour")] + [lever["needs"]["credits"], lever["once"], lever["ends"]] for lever in rows], LEVERS[number])
                self.assertEqual(([lever["lever"] for lever in plan["rows"]], plan["netIncome"]), PLANS[number])
                self.assertEqual([[(other["lever"], other["what"]) for other in lever["shares"]] for lever in rows], [[(lever["name"], "bid")] for lever in reversed(rows)] if number == 1 else [[] for _ in rows])

    def test_a_ship_that_must_be_bought_is_paid_once_and_is_no_part_of_the_plan(self):
        books = self.altered(lambda events, policy: (events["hauler-3"].update(data=None), events["count-1"]["data"]["cash"][0].update(amount="270000"), row(policy["quotes"], item="ore", side="ask").update(depth="300")))
        own = page(books)["levers"]
        self.assertEqual([(lever["name"], lever["adds"], lever["once"], lever["needs"]["ships"][0]["buy"]) for lever in own["rows"]],
                         [("open plate aurora at 12.00 with new ships", "50000", "70000", "1"), ("move bring-ore to open plate aurora at 12.00", "30000", "0", "0")])
        self.assertEqual([(lever["lever"], lever["units"], lever["adds"]) for lever in own["plan"]["rows"]], [("move bring-ore to open plate aurora at 12.00", "75", "22500")])
        self.assertIn("+500.00 a week: sell 100 more plates at Aurora for 12.00 each. Buy 200 ore at Foundry for it. It takes 1 more hauler for 700.00 once. That is back in 1.4 weeks. It needs 700.00 for goods and fees first, and ends when the bid is filled.", " ".join(brief(books).split()))

    def test_a_bid_or_a_purchase_that_lacks_a_price_is_a_question_and_no_lever(self):
        fuel = lambda _, policy: policy["quotes"].remove(row(policy["quotes"], item="fuel", side="ask"))
        more = lambda events, policy: (fuel(events, policy), policy["quotes"].append(quote("plate", "bid", "aurora", 11, 10)))
        ways = lambda _, policy: (policy.update(ways=[]), policy["quotes"].append(quote("relic", "bid", "aurora", 90, 10)))
        ores = lambda _, policy: (policy.update(ways=[]), row(policy["quotes"], item="plate", side="bid").update(item="ore", price="700"))
        price, way = "price for fuel at Foundry", "way to get plates at Aurora"
        for number, change, what, worth, tells in ((1, fuel, price, 109_920, "the bid for 100 plates at Aurora pays."), (1, more, price, 119_912, "the bid for 100 plates at Aurora pays. 1 more answer waits for it."),
                (1, ways, way, 119_900, "the bid for 100 plates at Aurora pays."), (1, ores, "way to get ore at Aurora", 69_900, "the bid for 100 ore at Aurora pays."), (2, fuel, price, 39_960, "you should get 200 ore at Foundry yourself instead of buying.")):
            books = self.altered(change, number)
            own = page(books)
            self.assertEqual((own["levers"]["rows"], [(ask["says"], ask["worth"]) for ask in own["ask"]["rows"] if ask["worth"]]), ([], [(f"Nobody wrote down a {what}. Nobody can say until then if {tells}", str(worth))]))
            self.assertIn(f"This page finds nothing that adds credits. It knows {"no open bid of a buyer and " if number == 2 else ""}no {what}. Write that down, and it can say more.", " ".join(brief(books).split()))

    def test_crafting_at_a_loss_is_said_and_so_is_where_it_pays(self):
        for price, adds, answer, carried, kinds in ((3, -20, "Only if you sell where you make", " Carried to Aurora they would have added 420.00.", ["open", "move"]), (8, -820, "Yes", "", ["buy", "open", "move"])):
            books = self.altered(lambda _, policy: row(policy["quotes"], item="ore", side="sold").update(price=str(price * CR)))
            own = page(books)
            self.assertEqual((own["crafts"]["adds"], own["crafts"]["rows"][0]["parts"][0]["brings"], own["crafts"]["rows"][0]["loses"], own["crafts"]["rows"][0]["from"]), (str(adds * CR), str(160 * price * CR), True, ["sold"]))
            self.assertIn(f"{answer}. 100 plates at Foundry lost {-adds}.00: they would bring 560.00, the ore in them would have brought {160 * price:,}.00, and the fees were 100.00.{carried} Buying them would have cost 300.00 more. These prices come from {"open bids and " if carried else ""}what others paid less 20%.", " ".join(brief(books).split()))
            self.assertEqual([lever["kind"] for lever in own["levers"]["rows"]], kinds)

    def test_idle_goods_are_carried_to_where_somebody_pays(self):
        for here, units, brings, less, sell, idle in ((25, 40, 240, 180, "40 lamps at Foundry and at Aurora that nobody uses", "At Foundry and at Aurora they"), (0, 30, 210, 150, "30 lamps at Aurora that nobody uses at Foundry", "At Aurora 30 of them")):
            def lamps(events, policy):
                events["start"]["data"]["goods"] = [good("lamp", 40, 80 * CR, place="foundry")]
                policy["quotes"] += [quote("lamp", "bid", "aurora", 9, 30), *([quote("lamp", "bid", "foundry", 3, here)] if here else [])]
                policy["ways"].append(way("carry-lamps", ("lamp", "aurora", 10), ("lamp", "foundry", 10), ("fuel", "foundry", 4), ship="hauler", hours=4))
            books = self.altered(lamps)
            own, text = page(books), " ".join(brief(books).split())
            self.assertEqual([[lever[key] for key in ("name", "units", "adds", "per")] + [lever["needs"]["credits"]] for lever in own["levers"]["rows"][2:]],
                             [["sell lamp foundry", str(units), str(brings * CR), "once", "6000"], ["move bring-ore to sell lamp foundry", str(units), str(less * CR), "once", "12000"]])
            self.assertIn(f"40 lamps at Foundry that nobody uses. {idle} would bring {brings}.00 after the costs of the way.", text)
            self.assertIn(f"3. +{brings}.00 once: sell {sell}. Send hauler-3. It needs 60.00 for goods and fees first. It needs the same bid as 4 and the same ships as 1.", text)

    def test_plates_that_cost_less_outside_are_bought_and_two_levers_share_them(self):
        cheaper = lambda _, policy: row(policy["quotes"], item="plate", side="ask").update(price="280", depth="150")
        own = page(self.altered(cheaper))["levers"]
        buy, best = row(own["rows"], kind="buy"), row(own["rows"], kind="open")
        self.assertEqual((buy["adds"], buy["says"]), ("14000", "buy 100 plates at Foundry for 280.00 instead of making them. The 200 ore in them would have brought 320.00, and the fees were 100.00."))
        self.assertEqual((best["adds"], best["needs"]["credits"]), ("72000", "48000"))
        self.assertIn({"lever": best["name"], "what": "ask"}, buy["shares"])
        self.assertEqual(([lever["lever"] for lever in own["plan"]["rows"]], own["plan"]["adds"]), ([best["name"]], "72000"))
        rows = page(self.altered(lambda events, policy: (row(policy["quotes"], item="plate", side="ask").update(price="280", depth="900"), policy["period"].update(fromMs=week(1)[1]["period"]["fromMs"]), events["plates-2-start"]["data"].update(recipe="plate-from-scrap")), 2))["levers"]["rows"]
        self.assertEqual([(lever["name"], [other["lever"] for other in lever["shares"]]) for lever in rows if lever["kind"] == "buy"], [(f"buy plate foundry smelt plate-from-{what}", ["stop smelt"]) for what in ("scrap", "ore")])

    def test_gaps_above_one_hundredth_make_everything_unsure(self):
        for missing, share, status in ((2_400, "100", "sound"), (3_000, "124", "unsure")):
            books = self.altered(lambda events, _: events["count-1"]["data"]["cash"][0].update(amount=str(200_000 - missing)))
            own, text = page(books), brief(books)
            self.assertEqual((own["trust"]["gaps"], own["trust"]["share"]), (str(missing), share))
            self.assertEqual({own[name]["status"] for name in ("trust", "result", "jobs", "crafts", "levers")}, {status})
            self.assertEqual((own["result"]["netIncome"], own["result"]["cash"]["unexplained"], own["ask"]["rows"][0]["worth"]), ("70000", str(-missing), str(missing)))
            self.assertEqual("Do not rely on this page yet." in text, status == "unsure")

    def test_plan_and_actual_split_into_quantity_and_price(self):
        def fewer(events, policy):
            events["sale-1-2-paid"]["data"]["goods"][0].update(amount="110000")
            events["count-1"]["data"]["cash"][0].update(amount="190000")
            row(policy["purposes"], id="sell-plates")["plan"] = [{"measure": "units:plate", "amount": "80"}, {"measure": "received", "amount": "96000"}]
            policy["purposes"].append({**row(policy["purposes"], id="smelt"), "id": "lamps", "title": "Make lamps", "plan": [{"measure": "result", "amount": "5000"}]})
        books = self.altered(fewer)
        own, text = job(page(books), "sell-plates")["plan"], " ".join(brief(books).split())
        self.assertEqual([[line[key] for key in ("plan", "actual", "more", "quantity", "price")] for line in own], [["80", "100", "20", None, None], ["96000", "110000", "14000", "24000", "-10000"]])
        for says in ("You planned to receive 960.00. It is 140.00 more: +240.00 from more plates and -100.00 as each brought less.", "0.00 Make lamps no ships You planned 50.00. It is 50.00 less."):
            self.assertIn(says, text)


class Large(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.books = booked("faction", faction.Week().write(), faction.policy())
        cls.page = page(cls.books, "--rows", "all")

    def test_every_trip_is_the_trip_that_was_written(self):
        everything = 0
        for key, own in faction.JOBS.items():
            found = job(self.page, key)
            trips, price = {trip["id"]: trip for trip in found["trips"]["rows"]}, faction.COST[own["kind"]]
            lost, given = faction.gone(own), faction.WATER_ASK * {"ice": faction.WATER[0], "guests": -faction.WATER[1]}.get(key, 0)
            self.assertEqual(len(trips), own["trips"])
            result = 0
            for number, parts in enumerate(faction.amounts(own)):
                trip, fate, legs = trips[f"{key}-{number + 1}"], lost.get(number), own["hours"] * HOUR // 3
                sums = [sum(amount for amount in parts if amount > 0), -sum(amount for amount in parts if amount < 0)]
                last = sums[0] - sums[1] + (0 if fate else given) - (price if fate else 0)
                self.assertEqual([int(trip[name]) for name in ("received", "spent", "lost", "result")], [*sums, price if fate else 0, last], trip["id"])
                self.assertEqual(int(trip["hoursMs"]), int((fate[0] + fate[1]) * legs) if fate else 3 * legs - faction.MINUTE, trip["id"])
                result += last
            self.assertEqual((int(found["result"]), int(found["trips"]["apart"])), (result, 0), key)
            everything += result
        self.assertEqual((int(self.page["result"]["netIncome"]), everything), (3_572_885, 3_572_885))

    def test_the_faction_adds_up_to_its_own_totals(self):
        money, own = self.page["result"]["cash"], self.page
        self.assertEqual((money["start"], money["end"], money["free"], own["trust"]["gaps"]), ("20548960", "24000000", "12000000", str(faction.UNEXPLAINED)))
        self.assertEqual(([(kind["kind"], kind["ships"]) for kind in own["stuck"]["ships"]["rows"]], sum(row["ships"] for row in faction.JOBS.values())), ([("hauler", "26")], 312 - 26))
        hands = [(own["id"], hand["to"], hand["item"], hand["units"], hand["price"]) for own in own["jobs"]["rows"] for hand in own["gave"]["rows"]]
        self.assertEqual(hands, [("ice", "guests", "water", "2850", str(2_850 * faction.WATER_ASK))])
        self.assertEqual([lever["lever"] for lever in own["levers"]["plan"]["rows"]], ["stop outer", "open plate aurora at 9.10", "open fare borealis at 9.25", "stop vega"])
        self.assertEqual(own["levers"]["plan"]["netIncome"], str(3_572_885 + 7_514_225 + 7_200 * 910 - 14_400 * 200 - 120 * 13_000 + 300_000))
        self.assertEqual([(lever["name"], lever["per"], lever["adds"]) for lever in own["levers"]["rows"] if lever["name"].startswith("open fare")], [("open fare borealis at 9.25", "once", str(4_800 * 925 - 160 * 18_000))])


class Charges(unittest.TestCase):
    at = {"purpose": "mine", "place": "foundry", "party": "yard"}

    def setUp(self):
        self.rules = pilot.policy(quotes=[], ways=[])
        self.start = event("start", 0, "open", {"balances": [cash(10000)]})

    def test_fees_and_tax_are_in_expenses_even_when_the_buyer_still_owes_us(self):
        self.start["data"]["goods"] = [good("ore", 1, 100, place="foundry")]
        charges = [line("tax", 230), line("fee:market", 120), line("fee:listing", 30)]
        for by, received, paid in [(cash(), "2000", "380"), (line("receivable", 2000, lot="sale"), "0", "0")]:
            with self.subTest(by=by):
                sale = event("sale", 5, "sell", {"goods": [good("ore", 1, 2000)], "by": [by], "charges": charges}, **self.at)
                books = booked("sale", [self.start, sale], self.rules)
                result = page(books, "--rows", "1")["result"]
                self.assertEqual((result["revenue"], result["expenses"], result["netIncome"]), ("2000", "480", "1520"))
                self.assertEqual((result["cash"]["received"], result["cash"]["paid"]), (received, paid))
                self.assertEqual(result.get("costs"), [{"what": "fees", "amount": "150"}, {"what": "tax", "amount": "230"}])
                self.assertIn("Expenses include 1.50 in fees and 2.30 in tax.", brief(books))

    def test_tax_belongs_to_the_week_it_is_charged(self):
        bill = event("bill", 3, "spend", {"by": [line("tax", 230, lot="duty")], "into": [line("tax", 230)]}, **self.at)
        paid = event("settle", 170, "pay", {"from": [cash(230)], "to": [line("tax", lot="duty")]}, **self.at)
        events = [self.start, bill, paid]
        end = str(pilot.START + 2 * pilot.WEEK)
        later = {**self.rules, "prior": self.rules["period"], "period": {"fromMs": self.rules["period"]["toMs"], "toMs": end, "knownByMs": end}}
        first = page(booked("due", events, self.rules))["result"]
        second = page(booked("paid", events, later))["result"]
        self.assertEqual((first["cash"]["paid"], first.get("costs")), ("0", [{"what": "tax", "amount": "230"}]))
        self.assertEqual((second["cash"]["paid"], second["expenses"]), ("230", "0"))
        self.assertNotIn("costs", second)

    def test_a_purchase_total_is_no_evidence_of_its_parts(self):
        journals = []
        for extra in ({}, {"charges": [line("fee", 120), line("tax", 230)]}):
            buy = event("buy", 5, "buy", {"goods": [good("ore", 1)], "by": [cash(2000)], **extra}, **self.at)
            books = booked("buy", [self.start, buy], self.rules)
            journals.append(books[0].read_bytes())
            result = page(books)["result"]
            self.assertEqual((result["expenses"], result["stock"]["cost"]), ("0", "2000"))
            self.assertNotIn("costs", result)
            self.assertNotIn("Expenses include", brief(books))
        self.assertEqual(*journals)

    def test_charges_in_stock_cost_are_not_counted_again_when_sold(self):
        buy = event("buy", 3, "buy", {"goods": [good("ore", 2)], "by": [cash(2000)],
            "charges": [line("fee", 120), line("tax", 230)]}, **self.at)
        sale = event("sale", 5, "sell", {"goods": [good("ore", 1, 2000)], "by": [cash()],
            "charges": [line("fee", 80), line("tax", 130)]}, **self.at)
        books = booked("mixed", [self.start, buy, sale], self.rules)
        result = page(books)["result"]
        self.assertEqual((result["stock"]["cost"], result["expenses"], result["netIncome"]), ("1000", "1210", "790"))
        self.assertEqual(result.get("costs"), [{"what": "fees", "amount": "80"}, {"what": "tax", "amount": "130"}])
        self.assertIn("Expenses include 0.80 in fees and 1.30 in tax.", brief(books))

    def test_service_charges_add_up_to_the_receipts(self):
        roll = random.Random(311)
        receipts = [(roll.randint(500, 5000), roll.randint(1, 100), roll.randint(1, 250)) for _ in range(24)]
        earned = [event(f"fare-{hour}", hour, "earn", {"services": [line("fare", gross)], "by": [cash()],
            "charges": [line("tax", tax), line("fee:market", fee)]}, **self.at)
            for hour, (gross, fee, tax) in enumerate(receipts, 1)]
        revenue, fees, taxes = map(sum, zip(*receipts))
        result = page(booked("fares", [self.start, *earned], self.rules), "--rows", "1")["result"]
        self.assertEqual(result.get("costs"), [{"what": "fees", "amount": str(fees)}, {"what": "tax", "amount": str(taxes)}])
        self.assertEqual((result["expenses"], result["netIncome"]), (str(fees + taxes), str(revenue - fees - taxes)))


class IdleStock(unittest.TestCase):
    def setUp(self):
        self.goods = [good("ore", 1, 100, place="foundry")]
        self.events = [event("open", 0, "open", {"balances": [cash(10000)], "goods": self.goods})]
        self.bid = quote("ore", "bid", "aurora", 12, 1)
        self.rules = pilot.policy(materiality="0", quotes=[self.bid], ways=[], limits={"idleMs": "1"})

    def test_an_unpriced_delivery_is_a_question_until_its_cost_is_known(self):
        for fee, ask, sell in [(None, True, False), (1, False, True), (13, False, False)]:
            with self.subTest(fee=fee):
                ways = [] if fee is None else [way("carry", ("ore", "aurora", 1), ("ore", "foundry", 1), fees=fee)]
                books = booked("idle", self.events, {**self.rules, "ways": ways})
                report = page(books)
                rows = [row for row in report["ask"]["rows"] if row["says"].startswith("Check delivery")]
                self.assertEqual([row["place"] for row in rows], ["aurora"] if ask else [])
                self.assertEqual([row["adds"] for row in report["levers"]["rows"] if row["kind"] == "sell"], ["1100"] if sell else [])
                self.assertEqual((report["result"]["revenue"], report["result"]["stock"]["cost"]), ("0", "100"))
                if ask:
                    self.assertIsNone(rows[0]["worth"])
                    self.assertEqual(rows[0]["names"], ["ore", "foundry"])
                    text = " ".join(brief(books).split())
                    self.assertIn("Check delivery of ore from Foundry to Aurora before deciding whether to sell your unused stock.", text)
                    self.assertNotIn("Find a new buyer", text)

    def test_delivery_needs_spare_stock_and_a_reachable_buyer_with_open_demand(self):
        for change in [
                {"keep": [pilot.spot("ore", "foundry", 1)]},
                {"uses": [{"item": "ore", "place": "foundry", "designation": "supply"}]},
                {"unreachable": [{"item": "ore", "from": "foundry", "to": "aurora"}]},
                {"materiality": "1200"},
                {"quotes": [{**self.bid, "atMs": self.rules["period"]["fromMs"]}]},
                {"quotes": [{**self.bid, "depth": "0"}]}]:
            with self.subTest(change=change):
                books = booked("idle", self.events, {**self.rules, **change})
                self.assertNotIn("Check delivery", brief(books))
        self.goods.append(good("ore", 1, 100, place="aurora"))
        self.assertNotIn("Check delivery", brief(booked("idle", self.events, self.rules)))

    def test_the_replacement_cost_of_unsold_ore_is_not_income_from_the_rest(self):
        self.goods[0] = good("ore", 2, 200, place="foundry")
        self.rules["quotes"].append(quote("ore", "ask", "foundry", 11, 1))
        for limit, ask in [(1199, True), (1200, False)]:
            with self.subTest(limit=limit):
                books = booked("cost", self.events, {**self.rules, "materiality": str(limit)})
                self.assertEqual("Check delivery" in brief(books), ask)


class Routes(unittest.TestCase):
    blocked = {"item": "plate", "from": "foundry", "to": "aurora"}

    def setUp(self):
        self.forge(1)

    def forge(self, units):
        batch = {"purpose": "smelt", "lot": "batch", "place": "foundry"}
        ore = 2 * units
        self.events = [
            event("opening", 0, "open", {"balances": [cash(10000)], "goods": [good("ore", ore, 100 * ore, place="foundry")]}),
            event("start", 2, "begin", {"as": "job", "goods": [good("ore", ore)], "from": {"place": "foundry"}, "makes": [good("plate", units)], "recipe": "plate-from-ore"}, **batch),
            event("fee", 2, "spend", {"by": [cash(100 * units)], "into": [into("batch", "fee")]}, purpose="smelt", place="foundry"),
            event("done", 3, "yield", {"used": [good("ore", ore)], "goods": [good("plate", units)], "to": {"place": "foundry"}, "final": True}, **batch),
            event("count", 168, "count", {"goods": [good("plate", units, place="foundry")], "cash": [till(10000 - 100 * units)]})]
        for entry in self.events:
            entry["entity"] = "lantern"
        self.rules = pilot.policy(entity="lantern", materiality="0", purposes=[purpose("smelt", "Smelt", "make")],
            places=pilot.policy()["places"] + [{"id": "borealis", "kind": "station"}],
            quotes=[quote("ore", "ask", "foundry", 1, ore), quote("ore", "sold", "foundry", 2, ore),
                    quote("plate", "bid", "borealis", 4, units), quote("plate", "bid", "aurora", 12, units)],
            ways=[way("make", ("plate", "foundry", 1), ("ore", "foundry", 2), fees=1),
                  {**way("haul", ("plate", "borealis", 1), ("plate", "foundry", 1), most=units), "fees": "50"}])

    def test_delivery_questions_for_stock_and_production_keep_their_own_reasons(self):
        self.events[0]["data"]["goods"].append(good("lamp", 1, 200, place="foundry"))
        self.events[-1]["data"]["goods"].append(good("lamp", 1, place="foundry"))
        self.rules["quotes"].append(quote("lamp", "bid", "aurora", 4, 1))
        for blocked in (False, True):
            with self.subTest(blocked=blocked):
                books = booked("both", self.events, {**self.rules, "unreachable": [self.blocked] if blocked else []})
                questions = [row["says"] for row in page(books)["ask"]["rows"] if row["says"].startswith("Check delivery")]
                expected = ["Check delivery of lamps from Foundry to Aurora before deciding whether to sell your unused stock."]
                if not blocked:
                    expected.append("Check delivery of plates from Foundry to Aurora before deciding whether to keep making them.")
                self.assertCountEqual(questions, expected)
                text = " ".join(brief(books).split())
                self.assertEqual("Delivery costs could change the answer." in text, not blocked)
                self.assertEqual("stop making plates" in text, blocked)

    def test_delivery_is_priced_for_the_quantity_the_buyer_can_take(self):
        self.forge(2)
        original = booked("original", self.events, self.rules)[0].read_bytes()
        for capacity, depth, fee, amount, adds, ask in [
                (1, 2, 2, "750", "-90", True), (1, 1, 2, "750", "-90", False),
                (2, 2, 2, "800", "-40", False), (2, 2, 1, "1000", "160", False)]:
            with self.subTest(capacity=capacity, depth=depth, fee=fee):
                route = way("deliver", ("plate", "aurora", 1), ("plate", "foundry", 1), fees=fee, most=capacity)
                self.rules["quotes"][-1] = quote("plate", "bid", "aurora", 6, depth)
                books = booked("capacity", self.events, {**self.rules, "ways": [*self.rules["ways"], route]})
                report = page(books)
                self.assertEqual(books[0].read_bytes(), original)
                self.assertEqual((report["result"]["revenue"], report["result"]["stock"]["cost"]), ("0", "600"))
                best = report["crafts"]["rows"][0]["best"]
                self.assertEqual((best["amount"], best["adds"]), (amount, adds))
                self.assertEqual(sum(int(row["units"]) for row in best["sales"] if row["place"] == "aurora"), min(depth, capacity))
                self.assertEqual([row["place"] for row in report["ask"]["rows"]], ["aurora"] if ask else [])
                if ask:
                    [question] = report["ask"]["rows"]
                    self.assertIsNone(question["worth"])
                    self.assertIn("Delivery is priced for only 1 of 2.", question["says"])
                self.assertEqual(any(row["kind"] == "stop" for row in report["levers"]["rows"]), int(adds) < 0 and not ask)

    def test_two_carriers_cannot_burn_the_same_fuel(self):
        self.forge(2)
        self.rules["quotes"][-1] = quote("plate", "bid", "aurora", 6, 2)
        for name in ("first", "second"):
            self.rules["ways"].append(way(name, ("plate", "aurora", 1), ("plate", "foundry", 1), ("fuel", "foundry", 1), most=1))
        for fuel, amount, ask in [(1, "750", True), (2, "800", False)]:
            with self.subTest(fuel=fuel):
                quotes = [*self.rules["quotes"], quote("fuel", "ask", "foundry", 2, fuel)]
                report = page(booked("carriers", self.events, {**self.rules, "quotes": quotes}))
                self.assertEqual(report["crafts"]["rows"][0]["best"]["amount"], amount)
                self.assertEqual([row["place"] for row in report["ask"]["rows"]], ["aurora"] if ask else [])
                self.assertEqual(any(row["kind"] == "stop" for row in report["levers"]["rows"]), not ask)

    def test_the_buyer_can_take_local_stock_before_another_delivery(self):
        self.forge(2)
        self.events[0]["data"]["goods"].append(good("plate", 1, 300, place="aurora"))
        self.events[-1]["data"]["goods"].append(good("plate", 1, place="aurora"))
        self.rules["ways"].append(way("deliver", ("plate", "aurora", 1), ("plate", "foundry", 1), fees=2, most=1))
        for depth, ask in [(2, False), (3, True)]:
            with self.subTest(depth=depth):
                self.rules["quotes"][-1] = quote("plate", "bid", "aurora", 6, depth)
                text = " ".join(brief(booked("local", self.events, self.rules)).split())
                self.assertEqual("Check delivery of plates from Foundry to Aurora" in text, ask)
                self.assertEqual("stop making plates" in text, not ask)

    def test_only_the_unpriced_tail_can_change_the_answer(self):
        self.forge(2)
        self.rules["ways"].append(way("deliver", ("plate", "aurora", 1), ("plate", "foundry", 1), ("fuel", "foundry", 1)))
        self.rules["quotes"][-1] = quote("plate", "bid", "aurora", 6, 1)
        self.rules["quotes"].append(quote("fuel", "ask", "foundry", 2, 1))
        for side, price, ask in (("bid", 439, False), ("bid", 440, True), ("sold", 549, False), ("sold", 550, True)):
            with self.subTest(side=side, price=price):
                last = {**quote("plate", side, "aurora", 1, 1), "price": str(price)}
                books = booked("tiers", self.events, {**self.rules, "quotes": [last, *self.rules["quotes"]]})
                text = " ".join(brief(books).split())
                self.assertEqual("Check delivery of plates from Foundry to Aurora" in text, ask)
                self.assertEqual("stop making plates" in text, not ask)

    def test_only_a_known_loss_justifies_stopping_the_forge(self):
        original = booked("original", self.events, self.rules)[0].read_bytes()
        for name, fee, offer, blocked, buyer, adds, stop, ask in [
                ("missing", None, False, False, "borealis", "-70", False, True),
                ("pays", 2, False, False, "aurora", "580", False, False),
                ("expensive", 9, False, False, "borealis", "-70", True, False),
                ("offer", None, True, False, "borealis", "-70", False, True),
                ("blocked", None, False, True, "borealis", "-70", True, False)]:
            with self.subTest(name):
                rules = {**self.rules, "ways": self.rules["ways"].copy(), "quotes": self.rules["quotes"].copy()}
                if fee is not None:
                    rules["ways"].append(way("deliver", ("plate", "aurora", 1), ("plate", "foundry", 1), fees=fee, most=1))
                if offer:
                    rules["quotes"].append(quote("plate", "ask", "aurora", 14, 1))
                if blocked:
                    rules["unreachable"] = [self.blocked]
                books = booked(name, self.events, rules)
                own, text = page(books), " ".join(brief(books).split())
                self.assertEqual(books[0].read_bytes(), original)
                self.assertEqual((own["result"]["revenue"], own["result"]["netIncome"], own["result"]["stock"]["cost"]), ("0", "0", "300"))
                [craft] = own["crafts"]["rows"]
                self.assertEqual((craft["adds"], craft["best"]["sales"][0]["place"], craft["best"]["adds"]), ("-120", buyer, adds))
                self.assertEqual([row["kind"] for row in own["levers"]["rows"] if row["kind"] == "stop"], ["stop"] if stop else [])
                self.assertEqual(any(row["lever"].startswith("stop making") for row in own["levers"]["plan"]["rows"]), stop)
                self.assertEqual("stop making plates" in text, stop)
                self.assertEqual("Check delivery" in text, ask)
                self.assertEqual([row["place"] for row in own["ask"]["rows"]], ["aurora"] if ask else [])
                self.assertEqual(any("open plate aurora" in row["name"] for row in own["levers"]["rows"]), buyer == "aurora")
                if offer:
                    price = json.loads(told("value", *books, "plate@aurora=1"))["prices"][0]
                    self.assertEqual(price["gets"]["amount"], "1400")

    def test_hauling_requires_a_price_for_fuel(self):
        self.rules["ways"].append(way("deliver", ("plate", "aurora", 1), ("plate", "foundry", 1), ("fuel", "foundry", 1)))
        for fuel, adds, stop in ((None, "-70", False), (2, "580", False), (9, "-70", True)):
            with self.subTest(fuel=fuel):
                quotes = self.rules["quotes"] + ([quote("fuel", "ask", "foundry", fuel, 1)] if fuel else [])
                own = page(booked("fuel", self.events, {**self.rules, "quotes": quotes}))
                self.assertEqual(own["crafts"]["rows"][0]["best"]["adds"], adds)
                self.assertEqual(any(row["kind"] == "stop" for row in own["levers"]["rows"]), stop)
                self.assertEqual([row["place"] for row in own["ask"]["rows"] if row["says"].startswith("Check delivery")], ["aurora"] if fuel is None else [])

    def test_delivery_to_a_previous_buyer_depends_on_the_haircut(self):
        for price, ask in ((12, True), (5, False)):
            with self.subTest(price=price):
                self.rules["quotes"][-1] = quote("plate", "sold", "aurora", price, 1)
                text = " ".join(brief(booked("sold", self.events, self.rules)).split())
                self.assertEqual("Check delivery of plates from Foundry to Aurora" in text, ask)
                self.assertEqual("stop making plates" in text, not ask)

    def test_only_ask_about_a_destination_that_could_take_the_plate(self):
        self.rules["places"].append({"id": "quarry", "kind": "station"})
        self.rules["quotes"].append({**quote("plate", "bid", "quarry", 1, 1), "price": "1"})
        own = page(booked("penny", self.events, self.rules))
        self.assertEqual([row["place"] for row in own["ask"]["rows"]], ["aurora"])

    def test_check_delivery_before_looking_for_another_buyer(self):
        self.rules["quotes"][-2] = quote("plate", "bid", "borealis", 2, 1)
        self.rules["quotes"].append(quote("plate", "ask", "aurora", 14, 1))
        text = " ".join(brief(booked("buyer", self.events, self.rules)).split())
        self.assertIn("Check delivery of plates from Foundry to Aurora", text)
        self.assertNotIn("Find a new buyer", text)

    def test_a_small_stale_or_empty_bid_does_not_change_the_decision(self):
        for change in ({"price": "419"}, {"depth": "0"}, {"atMs": self.rules["period"]["fromMs"]}):
            with self.subTest(change):
                rules = {**self.rules, "quotes": self.rules["quotes"][:-1] + [{**self.rules["quotes"][-1], **change}]}
                books = booked("small", self.events, rules)
                self.assertIn("stop making plates", brief(books))
                self.assertNotIn("Check delivery", brief(books))

    def test_a_reverse_route_or_another_load_does_not_move_our_plate(self):
        self.rules["ways"].extend([way("back", ("plate", "foundry", 1), ("plate", "aurora", 1)),
                                   way("other", ("lamp", "aurora", 1), ("lamp", "foundry", 1))])
        self.rules["unreachable"] = [{"item": "lamp", "from": "borealis", "to": "aurora"}]
        text = " ".join(brief(booked("reverse", self.events, self.rules)).split())
        self.assertIn("Check delivery of plates from Foundry to Aurora", text)
        self.assertNotIn("stop making plates", text)

    def test_a_route_through_another_station_is_known_and_cannot_be_declared_unreachable(self):
        self.rules["ways"].insert(0, way("onward", ("plate", "aurora", 1), ("plate", "borealis", 1), fees=9))
        books = booked("onward", self.events, self.rules)
        self.assertIn("stop making plates", brief(books))
        for routes, reason in (([self.blocked], "both reachable and unreachable"),
                               ([{**self.blocked, "to": "quarry"}], "Place quarry is not in the policy"),
                               ([{**self.blocked, "item": "lamp"}] * 2, "twice")):
            with self.subTest(routes):
                books[1].write_text(json.dumps({**self.rules, "unreachable": routes}))
                result = run("report", *books)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(reason, result.stderr)


class Small(unittest.TestCase):
    def test_a_pilot_with_one_ship_reads_a_short_page(self):
        books = booked("pilot", pilot.events(), pilot.policy())
        own, text = page(books), brief(books)
        self.assertLessEqual(len(text.splitlines()), 40)
        self.assertEqual([(found["id"], found["result"], found["perHour"], found["trip"]["each"]) for found in own["jobs"]["rows"]], [("mine", "40000", "250", "4000")])
        self.assertEqual([(step["what"], step["as"], step["amount"], step["each"]) for step in own["jobs"]["rows"][0]["trip"]["steps"]["rows"]], [("fuel", "spent", "-80000", "-8000"), ("ore", "received", "120000", "12000")])
        self.assertEqual([(lever["kind"], lever["adds"], lever["once"]) for lever in own["levers"]["rows"]], [("open", "20000", None), ("move", "12000", "0")])
        self.assertEqual((own["levers"]["plan"]["netIncome"], [(ask["kind"], ask["worth"]) for ask in own["ask"]["rows"]]), ("52000", [("no-price", None)]))

    def test_a_trip_tells_each_step_where_it_happened(self):
        trip = {"lot": "trip-1", "purpose": "trade", "actor": "pilot-1"}
        events = [event("start", 0, "open", {"balances": [cash(500 * CR)], "plant": [asset(pilot.SHIP, 700 * CR, item="hauler", place="foundry")]}),
            event("go", 1, "begin", {"as": "run", "with": pilot.SHIP}, place="foundry", **trip),
            event("fuel", 1, "spend", {"by": [cash(10 * CR)], "into": [into("trip-1", "fuel")]}, place="foundry", party="yard", **trip),
            event("water", 5, "buy", {"goods": [good("water", 20, 40 * CR, lot="trip-1")], "by": [cash()]}, place="aurora", party="kestrel", **trip),
            event("more-fuel", 6, "spend", {"by": [cash(30 * CR)], "into": [into("trip-1", "fuel")]}, place="aurora", party="yard", **trip),
            event("land", 9, "yield", {"how": "landed", "goods": [good("water", 20)], "to": {"place": "borealis"}, "final": True}, place="borealis", **trip),
            event("sale", 9, "sell", {"goods": [good("water", 20, 100 * CR)], "by": [cash()], "from": {"place": "borealis"}}, place="borealis", party="vega", **trip),
            event("hours", 9, "work", {"time": [{"as": "work", "amount": str(8 * HOUR)}]}, purpose="trade", actor="pilot-1")]
        whole = page(booked("steps", events, pilot.policy(purposes=[purpose("trade", "Trade water")], places=pilot.policy()["places"] + [{"id": "borealis", "parent": None, "kind": "station"}])))
        own = job(whole, "trade")
        self.assertEqual([[step["place"], step["what"], step["as"], int(step["afterMs"]) // HOUR, step["each"]] for step in own["trip"]["steps"]["rows"]],
                         [["foundry", "fuel", "spent", 0, "-1000"], ["aurora", "water", "spent", 4, "-4000"], ["aurora", "fuel", "spent", 5, "-3000"], ["borealis", "water", "received", 8, "10000"]])
        self.assertEqual((own["trip"]["each"], own["result"], own["hoursMs"], own["perHour"]), ("2000", "2000", "0", None))
        self.assertIn("8 hours of work for Trade water name no ship. An hour has a worth only with its ship.", [ask["says"] for ask in whole["ask"]["rows"]])

    def test_a_ship_costs_a_job_what_it_lost_on_it(self):
        at = {"purpose": "hall", "actor": "pilot-1", "place": "foundry"}
        for aim, price, received, spent, lost, kept, each in (("support", None, 0, 750, 0, 700, 50), ("build", None, 0, 750, 0, 700, 750), ("support", 800, 100, 90, 0, 40, 50), ("support", 600, 0, 190, 100, 140, 150)):
            with self.subTest(aim=aim, price=price):
                events = [event("start", 0, "open", {"balances": [cash(1000 * CR)]}),
                    event("buy", 2, "buy", {"by": [cash(700 * CR)], "plant": [asset(pilot.SHIP, 700 * CR, item="hauler", place="foundry")]}, party="yard", **at),
                    event("rent", 3, "spend", {"by": [cash(50 * CR)], "into": [line("upkeep")]}, party="yard", **at),
                    event("share", 4, "spend", {"by": [cash(30 * CR)], "into": [line("distributed")]}, **at),
                    event("done", 5, "achieve", {"results": [{"metric": "ships", "amount": "1"}]}, **at)]
                late = {"unit": "cr", "amount": str(40 * CR), "from": {"account": "asset:cash", "place": "treasury"}, "to": {"account": "asset:plant", "lot": pilot.SHIP, "item": "hauler"}}
                events += [event("sale", 9, "sell", {"by": [cash(price * CR)], "plant": [asset(pilot.SHIP, price * CR)]}, party="vega", **at), event("late", 20, "post", {"moves": [late]}, **at)] if price else []
                books = booked("ship", events, pilot.policy(purposes=[purpose("hall", "Hall of Aurora", aim)]))
                whole = page(books)
                own, result = job(whole, "hall"), received - spent - lost + kept
                self.assertEqual([int(own[name]) for name in ("received", "spent", "lost", "kept", "result")], [amount * CR for amount in (received, spent, lost, kept, result)])
                self.assertEqual((own["goals"][0]["each"], whole["result"]["netIncome"], whole["result"]["equity"]["contributions"], len(whole["stuck"]["ships"]["rows"])), (str(each * CR), str(result * CR), str(-30 * CR), int(not price)))
                self.assertRegex(brief(books), rf"(?s)\nNet income is {result}\.00 this week: .*{f'{price}.00 came in for sold equipment' if price else 'Nothing came in'}\.")

    def test_goods_that_a_job_still_holds_count_at_their_cost(self):
        for sold, held, price, shared, trade in ((0, 100, 50, 0, 0), (40, 60, 230, 180, 20), (100, 0, 500, 450, 50)):
            with self.subTest(sold=sold):
                events = [event("start", 0, "open", {"balances": [cash(100 * CR)], "goods": [good("plate", 100, 50 * CR, place="foundry")]}),
                          event("go", 9, "begin", {"as": "run", "goods": [good("plate", 100)], "from": {"place": "foundry"}}, purpose="mine", actor="pilot-1", lot="trip-1", place="foundry"),
                          event("land", 12, "yield", {"how": "landed", "goods": [good("plate", 100)], "to": {"place": "aurora"}, "final": True}, purpose="mine", actor="pilot-1", lot="trip-1", place="aurora")]
                events += [event("sale", 13, "sell", {"goods": [good("plate", sold, sold * 550)], "by": [cash()], "from": {"place": "aurora"}}, purpose="mine", actor="pilot-1", place="aurora", party="vega")] if sold else []
                own = page(booked("held", events, pilot.policy(quotes=[quote("plate", "ask", "foundry", 5, 900)])))
                self.assertEqual([(hand["units"], hand["held"], hand["cost"], hand["price"], hand["source"]) for hand in job(own, "mine")["took"]["rows"]], [("100", str(held), "5000", str(price * CR), "outside")])
                self.assertEqual((job(own, "mine")["result"], job(own, "shared")["result"] if shared else "0", own["result"]["netIncome"]), (str(trade * CR), str(shared * CR), str((shared + trade) * CR)))

    def test_a_reward_that_comes_only_once_is_named_and_stays_out_of_the_usual_hour(self):
        fly = lambda name, hour, *what: event(name, hour, "earn", {"services": [line(*what)], "by": [cash()]}, purpose="mine", actor="pilot-1", party="travellers", place="aurora")
        events = [event("start", 0, "open", {"balances": [cash(100 * CR)], "plant": [asset(pilot.SHIP, 700 * CR, item="hauler", place="foundry")]}), fly("fares", 5, "fares", 80 * CR), fly("story", 6, "grant:mission", 400 * CR),
                  event("hours", 12, "work", {"time": [{"as": "work", "amount": str(10 * HOUR), "lot": pilot.SHIP}]}, purpose="mine", actor="pilot-1")]
        books = booked("once", events, pilot.policy())
        whole, text = page(books), " ".join(brief(books).split())
        own = job(whole, "mine")
        self.assertEqual([own[name] for name in ("received", "once", "result", "perHour", "usual", "above")], [str(amount * CR) for amount in (480, 400, 480, 48, 8, 400)])
        self.assertEqual([whole["result"][name] for name in ("netIncome", "repeats", "once")], [str(amount * CR) for amount in (480, 80, 400)])
        for part in ("Without 400.00 that will not come again, it would be 80.00.", "That counts 400.00 that comes only once.", "A hauler usually earned 8.00 an hour. It was at work for 6% of its hours."):
            self.assertIn(part, text)

    def test_many_jobs_are_told_as_lines_of_work(self):
        jobs = [purpose("mines", "Mines"), *(purpose(f"mine-{n}", f"Mine {n}", parent="mines") for n in range(1, 15)), purpose("hall", "Hall", "support")]
        spent = lambda name, amount: event(f"pay-{name}", 5, "spend", {"by": [cash(amount * CR)], "into": [line("fee")]}, purpose=name, actor="pilot-1", place="aurora", party="yard")
        events = [event("start", 0, "open", {"balances": [cash(9_000 * CR)]}), spent("hall", 7), *(spent(f"mine-{n}", n) for n in range(1, 15))]
        books = booked("lines", events, pilot.policy(purposes=jobs))
        own, text = page(books), brief(books)
        self.assertEqual((job(own, "mines")["whole"]["jobs"], job(own, "mines")["whole"]["result"], job(own, "hall")["reason"]), ("15", str(-105 * CR), "no-plan"))
        self.assertIn("WHAT EACH LINE OF WORK EARNED\n    -7.00  Hall            no ships\n  -105.00  Mines, 14 jobs  no ships\n  The worst: Mine 14 (-14.00), Mine 13 (-13.00) and Mine 12 (-12.00).", text)

    def test_stock_without_a_buyer_is_told_apart(self):
        events = [event("start", 0, "open", {"balances": [cash(100 * CR)], "goods": [good("plate", 100, 50 * CR, place="aurora")]})]
        for quotes, brings, gets, unknown, says in (
            ([quote("plate", "bid", "aurora", 2, 100)], 200, 0, 0, "Buyers would pay 200.00 for it, going by open bids."),
            ([quote("plate", "bid", "aurora", 2, 40), quote("plate", "ask", "aurora", 1, 900)], 140, 60, 0, "Buyers would pay 80.00 for a part of it, going by open bids. The rest has no known buyer. It would take 60.00 to get it again."),
            ([quote("plate", "ask", "aurora", 3, 900)], 300, 300, 0, "It has no known buyer. It would take 300.00 to get it again."), ([], None, 0, 50, "Nobody knows what it would bring.")):
            with self.subTest(says=says):
                books = booked("buyers", events, pilot.policy(quotes=quotes))
                self.assertEqual(page(books)["result"]["stock"], {"cost": "5000", "brings": brings and str(brings * CR), "gets": str(gets * CR), "unknown": str(unknown * CR)})
                self.assertIn(f"Your stock cost 50.00. {says}", " ".join(brief(books).split()))

    def test_goods_between_two_jobs_say_what_they_count_at(self):
        events = [event("start", 0, "open", {"balances": [cash(100 * CR)], "goods": [good("water", 20, 40 * CR, place="aurora")]}),
                  event("drink", 9, "use", {"goods": [good("water", 5)], "into": [line("supplies")]}, purpose="mine", actor="pilot-1", place="aurora")]
        blind, some, unknown = "Nobody wrote down a price for ", "what they would have cost outside, or as the full report says where nobody knows that", ", because nobody knows what they would have cost outside"
        last = [f"{blind}the last 2 water at Aurora. Between your jobs they count at their cost of 4.00 until then."]
        melt, carry = (4, 9, ()), (1, 3, (("water", "foundry", 1),))
        for offers, ways, price, source, says, asks in (
            ("", (), 10, "cost", f"cost{unknown}", [f"{blind}water at Aurora. The 15 there cost 30.00. Between your jobs it counts at its cost of 10.00 until then."]),
            ("bid aurora 3 9", (), 15, "brings", f"what outsiders would pay{unknown}", []), ("ask aurora 3 9", (), 15, "outside", "what they would have cost outside", []),
            ("ask aurora 3 3", (), 13, "mixed", some, last), ("ask aurora 3 3, bid aurora 1 9", (), 11, "mixed", some, []), ("", (melt,), 20, "gets", f"what it takes to get them{unknown}", []),
            ("ask aurora 3 3", (melt,), 17, "mixed", some, []), ("bid aurora 2 3", (melt,), 10, "mixed", some, []), ("ask foundry 2 9", (carry,), 13, "mixed", some, last)):
            with self.subTest(offers=offers, ways=ways):
                quotes = [quote("water", side, place, int(each), depth) for side, place, each, depth in (offer.split() for offer in offers.split(", ") if offer)]
                books = booked("between", events, pilot.policy(quotes=quotes, ways=[way(f"way-{fees}", ("water", "aurora", 1), *needs, fees=fees, most=most) for fees, most, needs in ways], materiality="0"))
                own = page(books)
                self.assertEqual([(hand["units"], hand["cost"], hand["price"], hand["source"]) for hand in job(own, "mine")["took"]["rows"]], [("5", "1000", str(price * CR), source)])
                self.assertEqual([ask["says"] for ask in own["ask"]["rows"] if ask["kind"] == "no-price"], asks)
                self.assertIn(f"Goods that one job hands to the next count at {says}.", " ".join(brief(books).split()))

    def test_the_plan_takes_no_ship_from_a_job_that_goes_on(self):
        at = {"lot": "trip-1", "purpose": "dig", "actor": "pilot-1", "place": "foundry"}
        events = [event("start", 0, "open", {"balances": [cash(900 * CR)], "plant": [asset(pilot.SHIP, 700 * CR, item="hauler", place="foundry")]}),
                  event("go", 1, "begin", {"as": "run", "with": pilot.SHIP}, **at), event("fuel", 1, "spend", {"by": [cash(200 * CR)], "into": [into("trip-1", "fuel")]}, party="yard", **at),
                  event("ore", 41, "yield", {"how": "mined", "goods": [good("ore", 100)], "to": {"place": "foundry"}, "final": True}, **at), event("hours", 41, "work", {"time": [{"as": "work", "amount": str(40 * HOUR), "lot": pilot.SHIP}]}, purpose="dig", actor="pilot-1"),
                  event("feed", 50, "use", {"goods": [good("ore", 100)], "into": [line("supplies")]}, purpose="hall", actor="pilot-1", place="foundry")]
        policy = pilot.policy(purposes=[purpose("dig", "Dig"), purpose("hall", "Hall", "support")], quotes=[quote("ore", "ask", "foundry", 1, 100), quote("ore", "bid", "foundry", 9, 100), quote("fuel", "ask", "foundry", 5, 100),
                              quote("lamp", "bid", "aurora", 10, 50)], ways=[way("carry-lamps", ("lamp", "aurora", 50), ("fuel", "foundry", 40), ship="hauler", hours=40)])
        own = page(booked("busy", events, policy))
        self.assertEqual([(lever["name"], lever["adds"], lever["after"]) for lever in own["levers"]["rows"]], [("open ore foundry at 9.00", "80000", []), ("open lamp aurora at 10.00", "30000", ["stop dig"]), ("stop dig", "10000", [])])
        self.assertEqual([(taken["lever"], taken["adds"]) for taken in own["levers"]["plan"]["rows"]], [("open ore foundry at 9.00", "80000")])

    def test_the_last_gap_is_the_one_that_hides_the_growth(self):
        count = lambda name, hour, amount: event(name, hour, "count", {"cash": [till(amount * CR)]}, actor="pilot-1")
        events = [event("start", -168, "open", {"balances": [cash(100 * CR)]}), fare("first", -100, 40), count("old", -1, 145), fare("second", 100, 40), count("new", 167, 195)]
        self.assertRegex(" ".join(brief(booked("gaps", events, pilot.policy())).split()), r" 40\.00 came in for fares\..* DOES IT GROW BY ITSELF\? Nobody can say: 20\.00% of what moved in this week is unexplained\.")

    def test_a_gap_of_last_week_that_is_given_up_is_a_loss_of_this_one(self):
        events = [event("start", -168, "open", {"balances": [cash(100 * CR)]}), fare("first", -100, 40), event("count", -1, "count", {"cash": [till(130 * CR)]}, actor="pilot-1"), fare("second", 100, 40),
                  event("give-up", 120, "gap", {"how": "given-up", "cash": [till(None)]}, purpose="mine")]
        self.assertEqual(page(booked("given-up", events, pilot.policy()))["result"]["equity"], {"start": "13000", "netIncome": "3000", "contributions": "0", "unexplained": "1000", "end": "17000"})

    def test_a_week_is_compared_only_with_a_whole_week(self):
        less, gone, both = "That is 50.00 less than the week before.", "The week before is not in the books.", "your reserve and the stock to keep still lack 320.00. All this takes 26"
        for start, before, says, reserve, keep, saved in ((-400, "9000", less, 500, 0, "your reserve still lacks 200.00. Both take 23"), (-168, "9000", less, 500, 0, "your reserve still lacks 270.00. Both take 25"),
                (-150, None, gone, 500, 10, both), (-150, None, gone, 0, 10, "180.00 of it is saved, besides 50.00 for the stock to keep. The rest takes 13")):
            events = [event("start", start, "open", {"balances": [cash(100 * CR)]}), *([fare("old", -200, 70)] if start < -200 else []), fare("last", -100, 90), fare("new", 100, 40)]
            books = booked("before", events, pilot.policy(reserve=str(reserve * CR), keep=[pilot.spot("fuel", "foundry", keep)], target={"title": "A second ship", "price": str(700 * CR)}))
            self.assertEqual(page(books)["result"]["before"], before)
            for part in (says, f"700.00 is the price of A second ship, and {saved} more weeks like this one, if nothing else is bought."):
                self.assertIn(part, " ".join(brief(books).split()))

    def test_goods_that_pass_between_two_jobs_at_two_places_are_told_once(self):
        drink = lambda place: event(f"drink-{place}", 9, "use", {"goods": [good("water", 5)], "into": [line("supplies")]}, purpose="mine", actor="pilot-1", place=place)
        start = {"balances": [cash(100 * CR)], "goods": [good("water", 20, 40 * CR, place="aurora"), good("water", 10, 50 * CR, place="foundry")]}
        own = page(booked("two-places", [event("start", 0, "open", start), drink("aurora"), drink("foundry")], pilot.policy()))
        self.assertEqual(own["went"]["goods"][0]["between"]["rows"], [{"from": "shared", "to": "mine", "units": "10", "cost": "3500"}])

    def test_ships_and_goods_that_were_put_in_are_told_apart(self):
        at = {"purpose": "mine", "actor": "pilot-1", "place": "foundry", "party": "yard"}
        for others, says, keep, each in ((["hauler"], "1,450.00 went into 2 haulers, ore and water.", 0, 3), (["miner"], "1,400.00 went into more ships and stations, and 50.00 into more goods.", 4, 3), (["hauler"] * 27, "1,450.00 went into more ships, stations and goods.", 0, 3), (["hauler"], "1,420.00 went into 2 haulers and water.", 0, 0)):
            policy = pilot.policy(quotes=[quote("ore", "bid", "foundry", 9, 40), quote("ore", "ask", "foundry", each, 40)], keep=[pilot.spot("ore", "foundry", keep)])
            plant = [asset(f"ship:{number}", 1400 * CR // (1 + len(others)), item=kind, place="foundry") for number, kind in enumerate(["hauler", *others])]
            events = [event("start", 0, "open", {"balances": [cash(3000 * CR)]}), event("ships", 2, "buy", {"by": [cash(1400 * CR)], "plant": plant}, **at),
                      event("goods", 3, "buy", {"by": [cash(50 * CR)], "goods": [good("ore", 10, 30 * CR), good("water", 5, 20 * CR)]}, **at)]
            text = " ".join(brief(booked("put-in", events, policy)).split())
            self.assertIn(f"{says} Ore holds you back: a bid for {30 + keep} more ore at Foundry waits. It pays 9.00 each, and you can get it for {'3.00' if each else 'nothing'}.", text)
            self.assertIn(f"sell {30 + keep} more ore at Foundry for 9.00 each.", text)

    def test_a_page_about_many_things_still_fits(self):
        halls, letters = [f"hall-{number}" for number in range(14)], "abcdefghijklmnopqrstuvwxyz"
        events = [event("start", 0, "open", {"balances": [cash(900 * CR)], "goods": [good(f"{name}-battery", 10, 10 * CR, place="aurora") for name in letters], "plant": [asset(f"ship:{name}", 10 * CR, item=f"boat-{name}", place="aurora") for name in letters]})]
        events += [event(f"bid-{number}", 5, "begin", {"as": "bid", "cash": [till(10 * CR)]}, lot=f"bid-{number}", purpose="hall-1", actor="pilot-1", place="aurora") for number in range(9)]
        for number, name in enumerate(halls):
            at = {"purpose": name, "actor": "pilot-1", "place": "aurora"}
            events += [event(f"{name}-rent", 2, "spend", {"by": [cash((10 + number) * CR)], "into": [line("upkeep")]}, party="yard", **at),
                       event(f"{name}-days", 9, "achieve", {"results": [{"metric": metric, "amount": "5"} for metric in ("open-days", "guests", "meals", "beds")]}, **at)]
        goals = [(metric, 7) for metric in ("open-days", "guests", "meals")]
        books = booked("halls", events, pilot.policy(quotes=[quote(f"{name}-battery", "bid", "aurora", 3, 10) for name in letters], purposes=[purpose(name, name.replace("-", " ").capitalize(), "support", goals) for name in halls]))
        text, own = brief(books), page(books)
        self.assertLessEqual(len(text.splitlines()), 80)
        self.assertEqual([(len(part["rows"]), part["rest"] and part["rest"]["count"]) for part in (own["stuck"]["ships"], own["stuck"]["goods"], own["levers"], own["jobs"])], [(25, "1"), (25, "1"), (25, "1"), (14, None)])
        for what in ("10 a batteries at Aurora that nobody uses", "Also recorded: meals 5 and beds 5", r"-\d+\.00  \d+ more jobs in between", *(rf"\d+ more {name} are in the full report\." for name in ("kinds", "goods", "bids"))):
            self.assertRegex(text, what)
        self.assertEqual(sum(int(amount) for amount in re.findall(r"^ +-(\d+)\.00  (?:Hall \d+|\d+ more jobs)", text, re.M)), sum(10 + number for number in range(14)))

    def test_only_what_waits_too_long_is_late(self):
        at = {"purpose": "mine", "actor": "pilot-1", "place": "foundry"}
        bid = lambda name, hour, amount: event(name, hour, "begin", {"as": "bid", "cash": [till(amount * CR)]}, lot=name, **at)
        go = lambda name, hour: event(f"{name}-go", hour, "begin", {"as": "run", "with": pilot.SHIP}, lot=name, **at)
        end = lambda name, hour: event(f"{name}-end", hour, "close", {"into": [line("kind")]}, lot=name, **at)
        events = [event("start", -300, "open", {"balances": [cash(500 * CR), {"as": "lent", "lot": "bill-1", "party": "kestrel", "amount": str(5 * CR)}], "plant": [asset(pilot.SHIP, 700 * CR, item="hauler", place="foundry")]}), event("damage", -190, "begin", {"as": "claim", "claimed": str(15 * CR)}, lot="bill-1", party="vega"),
                  *(event(name, -200, "earn", {"services": [line("berth", amount * CR)], "by": [{"as": "receivable", "lot": "bill-1"}]}, party=name, **at) for name, amount in (("vega", 30), ("kestrel", 20))),
                  go("trip-1", 1), end("trip-1", 11), bid("half-filled", 12, 40), go("trip-2", 13), end("trip-2", 23), bid("old", 100, 50), go("late", 143), go("fair", 153), bid("new", 160, 30),
                  event("half", 161, "buy", {"goods": [good("fuel", 4, 20 * CR)], "by": [{"as": "escrow", "lot": "half-filled"}]}, party="yard", **at)]
        own = page(booked("late", events, pilot.policy()))
        self.assertEqual([(open["lot"], open["amount"], int(open["quietMs"]) // HOUR) for open in own["stuck"]["orders"]["rows"]], [("old", "5000", 68)])
        self.assertEqual([(open["lot"], int(open["ageMs"]) // HOUR) for open in own["stuck"]["unfinished"]["rows"]], [("late", 25)])
        self.assertEqual([(lever["name"], lever["adds"], lever["says"]) for lever in own["levers"]["rows"] if lever["per"] == "once"], [
            ("free old", "5000", "take back the bid at Foundry that nobody has filled for 68 hours."), ("collect bill-1 from vega", "3000", "ask Vega for it. It has been owed since 24 October."),
            ("collect bill-1 from kestrel", "2500", "ask Kestrel for it. It has been owed since 20 October."), ("collect bill-1 claimed from vega", "1500", "ask Vega for it. You claimed it on 25 October.")])
        self.assertEqual([ask["says"] for ask in own["ask"]["rows"] if ask["kind"] == "late"][:2], ["Vega owes 30.00 since 24 October. Ask for it, or agree on a day.", "Kestrel owes 20.00 since 24 October. Ask for it, or agree on a day."])
        self.assertEqual((own["result"]["cash"]["setAside"], own["result"]["cash"]["free"], own["stuck"]["ships"]["rows"]), ("10000", "38000", []))

    def test_goods_that_nobody_took_for_a_week_are_stuck(self):
        at, water = {"purpose": "hall", "actor": "pilot-1", "place": "aurora"}, {"item": "water", "place": "aurora"}
        events = [event("start", -40, "open", {"balances": [cash(100 * CR)], "goods": [good("water", 20, 40 * CR, place="aurora")], "plant": [asset(pilot.SHIP, 700 * CR, item="hauler", place="aurora")]}),
            event("order", 30, "begin", {"as": "ask", "goods": [good("water", 5)]}, lot="ask-1", **at),
            event("go", -20, "begin", {"as": "run", "with": pilot.SHIP, "goods": [good("water", 4)]}, lot="trip-1", **at),
            event("give", -20, "begin", {"as": "parcel", "goods": [good("water", 2)]}, lot="parcel-1", **at)]
        policy = pilot.policy(purposes=[purpose("hall", "Hall of Aurora")], quotes=[quote("water", "bid", "aurora", 3, 100)])
        drink = event("drink", 50, "use", {"goods": [good("water", 1)], "into": [line("supplies")]}, **at)
        for more, words, units in (([], {}, 9), ([], {"keep": [{**water, "units": "4"}]}, 5), ([], {"uses": [{**water, "designation": "supply"}]}, 0), ([drink], {}, 0)):
            own, left = page(booked("aside", events + more, {**policy, **words})), 20 - len(more)
            self.assertEqual([[row[name] for name in ("units", "setAside", "underWay", "cost", "brings")] for row in own["stock"]["rows"]], [[str(left), "5", "6", str(200 * left), str(300 * left)]])
            self.assertEqual(own["stuck"]["goods"]["rows"], [{**water, "units": str(units), "cost": str(200 * units), "brings": str(300 * units), "at": ["aurora"], "from": ["bid"]}] if units else [])
            self.assertEqual([(lever["name"], lever["units"], lever["adds"]) for lever in own["levers"]["rows"]], [("sell water aurora", str(units), str(300 * units))] if units else [])
            self.assertEqual([open["lot"] for open in own["stuck"]["unfinished"]["rows"]], ["trip-1", "parcel-1"])

    def test_goods_that_a_job_uses_up_are_told_before_they_run_out(self):
        at, goods = {"purpose": "hall", "actor": "pilot-1", "place": "aurora"}, {"water": 100, "spare-parts": 12, "ice": 100, "fuel": 10, "lamp": 10}
        use = lambda item, units, hour=50: event(f"{item}-{hour}", hour, "use", {"goods": [good(item, units)], "into": [line("supplies")]}, **at)
        events = [event("start", 0, "open", {"balances": [cash(900 * CR)], "goods": [good(item, units, units * CR, place="aurora") for item, units in goods.items()]}), use("water", 60), use("spare-parts", 10), use("ice", 5),
                  event("raid", 60, "lose", {"cause": "raid", "goods": [good("ice", 80)]}, **at), event("fuel", 40, "buy", {"by": [cash()], "goods": [good("fuel", 500, 500 * CR)]}, party="yard", **at), use("fuel", 505),
                  event("sale", 60, "sell", {"by": [cash()], "goods": [good("lamp", 10, 90 * CR)]}, party="vega", **at)]
        rows = page(booked("low", events, pilot.policy(purposes=[purpose("hall", "Hall of Aurora")], keep=[pilot.spot("tea", "aurora", 5), pilot.spot("ice", "aurora", 16)])))["stock"]["runsOut"]["rows"]
        self.assertEqual([(row["emptyMs"] and int(row["emptyMs"]) // HOUR, row["says"]) for row in rows], [
            (None, "No tea is left at Aurora. You want to keep 5."), (504, "15 of 100 ice is left at Aurora, enough for 21 days at this pace. You want to keep 16. Hall of Aurora needs it."),
            (33, "2 of 12 spare parts are left at Aurora, enough for 34 hours at this pace. Hall of Aurora needs them."), (112, "40 of 100 water is left at Aurora, enough for 4 days at this pace. Hall of Aurora needs it.")])

    def test_a_goal_that_nobody_recorded_is_not_a_missed_goal(self):
        for days, each, reason in ((None, None, "no-record"), (5, "1000", "goal-missed"), (10, "500", "as-planned")):
            at = {"purpose": "hall", "actor": "pilot-1", "place": "aurora"}
            events = [event("start", 0, "open", {"balances": [cash(500 * CR)]}), event("lamps", 2, "spend", {"by": [cash(50 * CR)], "into": [line("upkeep")]}, party="yard", **at)]
            events += [event("open-days", 100, "achieve", {"results": [{"metric": "open-days", "amount": str(days)}]}, **at)] if days else []
            books = booked("hall", events, pilot.policy(purposes=[purpose("hall", "Hall of Aurora", "support", [("open-days", 7)], plan=[{"measure": "metric:open-days", "amount": "7"}])]))
            whole, reached = page(books), days and str(days)
            own = job(whole, "hall")
            self.assertEqual((own["goals"], own["verdict"], own["reason"]), ([{"metric": "open-days", "goal": "7", "reached": reached, "each": each}], "serves", reason))
            self.assertEqual((own["plan"][0]["actual"], own["plan"][0]["more"]), (reached, days and str(days - 7)))
            self.assertEqual("Nobody recorded open days for Hall of Aurora. The goal is 7." in [ask["says"] for ask in whole["ask"]["rows"]], days is None)
            self.assertEqual(f"Open days: {days}, at a cost of {int(each or 0) // CR}.00 each. The goal was 7." in brief(books), days is not None)


class Aboard(unittest.TestCase):
    def test_a_store_counts_as_the_station_it_is_in(self):
        for number in WEEKS:
            events, policy = week(number)
            policy["keep"] = [pilot.spot("ore", "foundry", 30), pilot.spot("plate", "aurora", 7)]
            inside, within = json.loads(re.sub(r'"place": "(foundry|aurora)"', r'"place": "store:\1"', json.dumps([events, policy])))
            within["places"] += [{"id": f"store:{name}", "parent": name, "kind": "storage"} for name in ("foundry", "aurora")]
            self.assertEqual(page(booked(f"inside-{number}", inside, within)), page(booked(f"kept-{number}", events, policy)))

    def test_a_hold_counts_where_the_ship_lies_and_its_deals_where_they_were_made(self):
        hold, trade = {"place": "hold:hauler-1"}, {"purpose": "trade", "actor": "pilot-1"}
        events = [event("start", 0, "open", {"balances": [cash(500 * CR)], "goods": [good("water", 3, 30 * CR, place="store:aurora"), good("scanner", 1, 20 * CR, place="foundry")], "plant": [asset(pilot.SHIP, 700 * CR, item="hauler", place="foundry")]}),
            event("fit", 1, "move", {"goods": [good("scanner", 1)], "from": {"place": "foundry"}, "to": {"lot": pilot.SHIP}}), event("look", 1, "count", {"goods": [good(item, 1, lot=pilot.SHIP) for item in ("hauler", "scanner")]}),
            event("buy", 2, "buy", {"by": [cash(100 * CR)], "goods": [good("water", 10, **hold)]}, place="borealis", party="vega", **trade),
            event("sale", 9, "sell", {"goods": [good("water", 4, **hold)], "by": [cash(60 * CR)]}, place="aurora", party="kestrel", **trade),
            event("tidy", 20, "move", {"goods": [good("water", 2, place="store:aurora")], "to": {"place": "aurora"}}, place="aurora", **trade),
            event("count", 168, "count", {"cash": [till(460 * CR)], "goods": [good("water", 5, **hold), good("water", 1, place="store:aurora"), good("water", 2, place="aurora")]}, place="foundry", actor="pilot-1")]
        places = (("aurora", None, "station"), ("borealis", None, "station"), ("foundry", None, "station"), ("hold:hauler-1", "foundry", "ship"), ("store:aurora", "aurora", "storage"), ("treasury", None, "account"))
        policy = pilot.policy(purposes=[purpose("trade", "Trade water")], places=[{"id": name, "parent": parent, "kind": kind} for name, parent, kind in places], quotes=[quote("fuel", "ask", "borealis", 5, 100)],
                              ways=[way("draw-water", ("water", "borealis", 10), ("fuel", "borealis", 2), ship="hauler", hours=1)])
        books = booked("aboard", events, policy)
        own = page(books)
        self.assertEqual({line["place"]: [line[name] for name in ("units", "cost", "gets", "brings", "from", "lastsMs", "usedBy")] for line in own["stock"]["rows"]},
                         {"foundry": ["5", "5000", None, None, [], str(210 * HOUR), "trade"], "aurora": ["3", "3000", None, "3600", ["sold"], None, None]})
        self.assertEqual([[lever[name] for name in ("name", "adds", "units")] for lever in own["levers"]["rows"]], [["make water borealis", "9000", "10"], ["sell water aurora", "3600", "3"]])
        self.assertEqual({line["says"]: line["names"] for line in own["ask"]["rows"]}, {"Nobody counted hauler-1 at Foundry. The books say 720.00.": ["ship:hauler-1"], "Nobody wrote down a price for water at Foundry. The 5 there cost 50.00.": ["water"],
                         "1 water worth 10.00 is missing in the hold of hauler-1, counted on 9 November. Nobody had counted there before. Who took it, or which record is missing?": ["count"]})

    def test_growth_counts_goods_aboard_where_they_were_loaded_until_they_are_sold(self):
        when, inside = lambda hour: str(pilot.START + hour * HOUR), lambda hold, *goods: [good(item, units, units * CR, place=hold) for item, units in goods]
        deal = lambda name, hour, kind, place, *goods, hold="hold:hauler-1": event(name, hour, kind, {"goods": inside(hold, *goods), "by": [cash()]}, place=place, purpose="mine", actor="pilot-1", party="yard")
        events = [event("start", 0, "open", {"balances": [cash(500 * CR)], "goods": inside("hold:hauler-1", ("lamp", 6))}), deal("load", 2, "buy", "borealis", ("water", 10), ("ore", 10)), deal("tea", 3, "buy", "aurora", ("tea", 5), hold="store:foundry"),
                  {**deal("late", 5, "buy", "foundry", ("water", 8)), "admittedMs": when(12)}, event("count", 8, "count", {"goods": [good("ore", 11, place="hold:hauler-1")]}, place="aurora", actor="pilot-1"), deal("sale", 9, "sell", "aurora", ("water", 4), ("ore", 4), ("lamp", 2)), deal("rest", 30, "sell", "borealis", ("water", 1), ("lamp", 3))]
        sale = {"water aurora": 4, "ore aurora": 4, "lamp aurora": 2}
        for parent, until, sold, stock in ((None, 168, {**sale, "water borealis": 1, "lamp borealis": 3}, {"water borealis": 10, "water foundry": 3, "ore borealis": 6, "lamp aurora": -5, "tea foundry": 5}), ("foundry", 11, sale, {"water borealis": 6, "ore borealis": 6, "lamp aurora": -2, "tea foundry": 5})):
            policy = pilot.policy(period={"fromMs": when(0), "toMs": when(until), "knownByMs": when(until)})
            policy["places"] += [{"id": name, "parent": own, "kind": kind} for name, own, kind in (("borealis", None, "station"), ("store:foundry", "foundry", "storage"), ("hold:hauler-1", parent, "ship"))]
            turn = page(booked("loaded", events, policy))["wheel"]["turns"][-1]
            self.assertEqual([{f"{row['item']} {row['place']}": int(row["units"]) for row in turn[name]["rows"] if row["units"]} for name in ("received", "stock", "once")], [sold, stock, {"ore borealis": 1}])


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.books = {path.stem: (path, loaded(EXAMPLES / "book" / "policy.json")) for path in sorted((EXAMPLES / "book" / "cases").glob("*.ndjson"))}
        events, policy = EXAMPLES / "lantern" / "events.ndjson", loaded(EXAMPLES / "lantern" / "policy.json")
        start = int(policy["period"]["fromMs"])
        for first, last in itertools.combinations(range(0, 11, 2), 2):
            cls.books[f"lantern-{first}-{last}"] = (events, {**policy, "period": {"fromMs": str(start + first * DAY), "toMs": str(start + last * DAY), "knownByMs": str(start + last * DAY)}})
        cls.books |= {f"story-{seed}": (book_events.World(seed, 45).events, make.policy()) for seed in range(9)}
        folder = Path(tempfile.mkdtemp(dir=HOME.name))
        subprocess.run([sys.executable, EXAMPLES / "wheel" / "make.py", folder], check=True)
        cls.books |= {path.stem: (path, loaded(path.with_suffix(".policy.json"))) for path in sorted(folder.glob("*.ndjson"))}
        for story in ("dear", "lower-bid", "saved-up"):
            (path, policy), hold = cls.books[story], {"place": "hold:hauler-1"}
            events = [{**event, "data": {**event["data"], **({"to": hold} if event["data"].get("how") == "landed" else {"from": hold} if event["kind"] == "sell" else {})}} for event in loaded(path)]
            cls.books[f"{story}-aboard"] = (events, {**policy, "places": [*policy["places"], {"id": hold["place"], "parent": "foundry", "kind": "ship"}]})
        for story in ("loan", "old-stock"):
            events, policy = cls.books[story]
            start, end = (int(policy["period"][name]) - 2 * 7 * DAY for name in ("fromMs", "toMs"))
            cls.books[f"{story}-2"] = (events, {**policy, "period": {"fromMs": str(start), "toMs": str(end), "knownByMs": policy["period"]["knownByMs"]}})

    def test_every_page_adds_up_and_fits(self):
        turns = {}
        for name, (events, policy) in self.books.items():
            with self.subTest(name):
                books = booked(f"pages/{name}", events, policy)
                text, own = brief(books), page(books)
                self.assertTrue(len(text.splitlines()) <= 80 and max(map(len, text.splitlines())) <= 110 and answered(own), text)
                self.assertTrue(all(check["left"] == check["right"] for check in own["checks"]) and len(own["checks"]) == 11)
                self.assertNotRegex(text, NEVER)
                self.assertIn(f"DOES IT GROW BY ITSELF? {GROWS[name]}." if name in GROWS else "", " ".join(text.split()))
                close, flows, value, wheel = (json.loads(told(word, *books)) for word in ("close", "flows", "value", "wheel"))
                self.assertEqual((own["result"]["netIncome"], own["trust"]["share"], own["result"]["equity"]["end"]), (close["result"]["net"], close["trust"]["share"], close["equity"][-1]["amount"]))
                costs = [{"what": row["line"], "amount": row["amount"]} for row in close["performance"] if row["line"] in ("fees", "tax") and int(row["count"])]
                self.assertEqual(own["result"].get("costs", []), costs)
                self.assertEqual({found["id"]: found["books"] for found in own["jobs"]["rows"] if found["books"] != "0"}, {found["id"] or "shared": found["result"] for found in flows["jobs"] if found["result"] != "0"})
                self.assertEqual((own["wheel"]["turns"], len(own["crafts"]["rows"]) + int((own["crafts"]["rest"] or {"count": 0})["count"])), (turns.setdefault(name.removesuffix("-aboard"), wheel["turns"][-8:]), len([craft for craft in value["crafts"] if not craft["item"].startswith("unpriced:")])))

    def test_books_from_a_game_can_be_read(self):
        for path in sorted((EXAMPLES / "ecdysis").glob("*/rows.ndjson")):
            with self.subTest(path.parent.name):
                folder = Path(HOME.name, f"rows-{path.parent.name}")
                told("import", path, "--entity", "lantern", "--out", folder)
                books = booked(f"game/{path.parent.name}", folder / "events.ndjson", loaded(folder / "policy.json"))
                text, own = brief(books), page(books)
                self.assertTrue(len(text.splitlines()) <= 80 and max(map(len, text.splitlines())) <= 110 and answered(own), text)
                self.assertRegex(text, r"^Lantern, .* UTC\. A turn is (40 minutes|210 minutes|1 hour)\.\n")
                self.assertNotRegex(text, NEVER)
                self.assertFalse([line["place"] for line in own["stock"]["rows"] if re.match("hold:|tank:|locker:|bunker:", line["place"] or "")])

    def test_no_list_is_longer_than_asked_and_the_rest_is_summed(self):
        books = booked("faction", faction.Week().write(), faction.policy())
        full = page(books, "--rows", "all")
        for words, most in (((), 25), (("--rows", "3"), 3)):
            own = page(books, *words)
            self.assertEqual(told("report", *books, *words), told("report", *books, *words))
            self.compare(own, full, most)

    def compare(self, own, full, most, name=""):
        if isinstance(own, dict) and isinstance(full, dict):
            if isinstance(own.get("rows"), list) and "rest" in own:
                self.assertLessEqual(len(own["rows"]), 25 if name.startswith(".wheel") else most, name)
                counts, sums = ([len(part["rows"]) + int((part["rest"] or {"count": 0})["count"]) for part in (own, full)], lambda part, key: sum(int(line[key]) for line in [*part["rows"], part["rest"] or {key: 0}]))
                self.assertEqual(*counts, name)
                for key in {"result", "price", "amount"} & (own["rows"][0].keys() if own["rows"] else set()):
                    heavy = lambda part: sorted((abs(int(line[key])) for line in part["rows"]), reverse=True)[:most]
                    self.assertEqual(heavy(own), heavy(full), f"{name} {key}")
                for key in (own["rest"] or {}).keys() - {"count"}:
                    self.assertEqual(sums(own, key), sums(full, key), f"{name} {key}")
            for key in own.keys() & full.keys():
                self.compare(own[key], full[key], most, f"{name}.{key}")

    def test_words_that_nobody_knows_and_goods_that_never_came_are_refused(self):
        journal, policy = booked("pilot", pilot.events(), pilot.policy())
        for words in ((), (journal,), (journal, policy, "--short"), (journal, policy, "--rows"), (journal, policy, "--rows", "few")):
            done = run("report", *words)
            self.assertTrue(done.returncode and "Usage: gaiap report JOURNAL.ndjson POLICY.json [--brief] [--rows N|all]" in done.stderr)
        Path(journal).write_text(Path(journal).read_text().replace('"unit":"item:ore","amount":"60"', '"unit":"item:ore","amount":"50"', 1))
        self.assertIn("trip-10-sale: More ore left foundry than ever came: 10", run("report", journal, policy).stderr)


class Factions(unittest.TestCase):
    def test_jobs_hands_usual_and_levers_are_the_same_twice(self):
        noticed = dict.fromkeys(("cost", "books", "lost", "craft", "delivery", "stock", "once", "held", "inside"), 0)
        for seed in (*range(120), 514, 2263, 2865, 6412, 25786, 31156):
            with self.subTest(seed=seed):
                world = World(seed)
                own = page(booked(f"random/{seed}", world.events, world.policy()))
                twin = Twin(world)
                self.assertEqual(differences(own, twin), [])
                if len(twin.rows) <= 6:
                    self.assertGreaterEqual(int(own["levers"]["plan"]["adds"]) + int(own["levers"]["plan"]["once"]) + 5, twin.best())
                for rule in noticed:
                    noticed[rule] += bool(differences(own, Twin(world, (rule,))))
        self.assertGreater(min(noticed.values()), 0, noticed)


class Finished(unittest.TestCase):
    def test_the_finished_pages_are_what_the_program_prints(self):
        for path, text in finished(DESK).items():
            with self.subTest(path.relative_to(ROOT)):
                self.assertEqual(path.read_text() if path.exists() else None, text)

    def test_the_sample_of_the_format_is_a_part_of_the_first_week(self):
        def inside(part, whole, name):
            self.assertIs(type(part), type(whole), name)
            for key, value in part.items() if isinstance(part, dict) else enumerate(part) if isinstance(part, list) else ():
                inside(value, whole[key], f"{name} {key}")
            self.assertTrue(isinstance(part, (dict, list)) or part == whole, name)
        sample = re.search(r"## gaiap-report/2\n.*?```json\n(.*?)```", (ROOT / "docs" / "formats.md").read_text(), re.S)[1]
        inside(json.loads(sample), page(booked("week-1", *week(1))), "page")

    def test_the_guide_explains_every_field(self):
        names, seen = set(re.findall(r"`(\w+)`", GUIDE.read_text())), set()

        def look(node):
            for key, value in node.items() if isinstance(node, dict) else enumerate(node) if isinstance(node, list) else ():
                seen.update([key] if isinstance(key, str) else [])
                look({} if key == "wheel" else value)
        for path in sorted((EXAMPLES / "manager").glob("*/*.json")):
            if not path.name.startswith("policy"):
                look(loaded(path))
        self.assertGreater(len(seen), 100)
        self.assertEqual(sorted(seen - names), [])


if __name__ == "__main__":
    unittest.main()
