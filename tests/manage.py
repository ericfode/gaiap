"""gaiap report prints the pages that were worked out by hand, and the same as a second calculation."""

from fractions import Fraction
import itertools
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from manage_twin import Twin, differences
from manage_world import HOUR, World

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES, GUIDE = ROOT / "examples", ROOT / "docs" / "report.md"
sys.path.insert(0, str(EXAMPLES / "manager"))

import faction
import pilot
from say import asset, cash, good, into, line, till

PROGRAM, WRITE = Path(sys.argv.pop(1)).resolve(), "--write" in sys.argv
sys.argv = [word for word in sys.argv if word != "--write"]
HOME = tempfile.TemporaryDirectory()
CR, DAY, WEEKS = 100, 24 * HOUR, (1, 2, 3, 4)
NEVER = r"null|None|_| \n| [,.;:]|\.\.|\(\)|\b1 [a-z]+s (at|in|are)\b"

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
owns          6100   7300   8700  10100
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
    1: [["open plate aurora at 12.00", "50000", "100", "1250", "70000", "0", "bid"], ["move bring-ore to plate aurora at 12.00", "30000", "100", "750", "90000", "0", "bid"]],
    2: [["make ore foundry", "20000", "200", "500", "0", "0", "need"]], 3: [], 4: []}
GROWS = {"carried": "Only with your savings", "closed": "Not yet. The rise came from a service you owe and did not give", "dear": "Not yet. The rise came from better prices",
         "idle": "No, it stands still: what you added has no work", "loan": "Yes", "loan-2": "Only with money from outside", "old-stock": "No, it stands still: it eats up your stock",
         "own-fuel": "Nobody can say yet: this is the first week", "replaced": "Not yet. The rise came from losses that did not come again", "two-haulers": "No, it slows down",
         "unpriced": "Nobody can say: nobody knows what spice brought at Foundry the week before", "unsure": "Nobody can say: 4.77% of what moved in this week is unexplained", "water": "No, it runs down: it eats up your stock"}
PLANS = {1: (["open plate aurora at 12.00"], "120000"), 2: (["make ore foundry"], "140000"), 3: ([], None), 4: ([], None)}


def run(*words):
    return subprocess.run([PROGRAM, *map(str, words)], text=True, capture_output=True)


def told(*words):
    done = run(*words)
    if done.returncode:
        raise AssertionError(f"{words}: {done.stderr}")
    return done.stdout


def booked(name, events, policy):
    folder = Path(HOME.name) / name
    folder.mkdir(parents=True, exist_ok=True)
    if not isinstance(events, Path):
        (folder / "events.ndjson").write_text("".join(json.dumps(event) + "\n" for event in events))
        events = folder / "events.ndjson"
    (folder / "policy.json").write_text(json.dumps(policy))
    (folder / "journal.ndjson").write_text(told("book", events, folder / "policy.json"))
    return folder / "journal.ndjson", folder / "policy.json"


def page(books, *words):
    return json.loads(told("report", *books, *words))


def brief(books):
    return told("report", *books, "--brief")


def loaded(path):
    text = path.read_text()
    return [json.loads(line) for line in text.splitlines()] if path.suffix == ".ndjson" else json.loads(text)


def week(number):
    return loaded(EXAMPLES / "plates" / "events.ndjson"), loaded(EXAMPLES / "plates" / f"week-{number}.policy.json")


def fare(name, hour, amount):
    return pilot.event(name, hour, "earn", {"services": [line("fare", amount * CR)], "by": [cash()]}, purpose="mine", actor="pilot-1", party="yard", place="aurora")


def at(node, path):
    for name in path.split("."):
        node = node and (node[int(name)] if isinstance(node, list) else node[name])
    return node


def row(rows, **keys):
    return next((own for own in rows if all(own[key] == value for key, value in keys.items())), None)


def total(rows, name):
    return sum(int(own["amount"]) for own in rows if (own["item"] or own["use"]) == name)


def job(page, name):
    return row(page["jobs"]["rows"], id=name)


def cents(text):
    return None if text == "-" else round(Fraction(text) * CR)


def whole(value):
    return None if value is None else int(value)


def laid(node, room=300, pad=""):
    text = json.dumps(node, ensure_ascii=False, separators=(",", ":"))
    if len(pad) + len(text) <= room or not isinstance(node, (dict, list)) or not node:
        return text
    more = pad + " "
    parts = [f"{json.dumps(key)}:{laid(value, room, more)}" for key, value in node.items()] if isinstance(node, dict) else [laid(value, room, more) for value in node]
    return "{["[isinstance(node, list)] + "\n" + ",\n".join(more + part for part in parts) + "\n" + pad + "}]"[isinstance(node, list)]


READ = {
    "received": lambda own: own["result"]["credits"]["received"],
    **{name: lambda own, name=name: total(own["went"]["credits"]["out"]["rows"], name) for name in ("fuel", "fees", "ore", "hauler")},
    "result": lambda own: own["result"]["result"], "before": lambda own: own["result"]["before"], "purse": lambda own: own["result"]["credits"]["end"],
    "free": lambda own: own["result"]["credits"]["free"], "owns": lambda own: own["result"]["owns"]["end"],
    "carry": lambda own: job(own, "sell-plates")["result"], "carry-hour": lambda own: job(own, "sell-plates")["perHour"],
    "mine": lambda own: job(own, "bring-ore")["result"], "mine-hour": lambda own: job(own, "bring-ore")["perHour"], "smelt": lambda own: job(own, "smelt")["result"],
    "usual": lambda own: own["jobs"]["usual"]["rows"][0]["perHour"], "crafting": lambda own: own["crafts"]["adds"], "saving": lambda own: own["crafts"]["saves"],
    "left": lambda own: own["wheel"]["turns"][-1]["left"], "more": lambda own: at(own["wheel"]["turns"][-1], "more.amount"),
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
                    if name in SAID:
                        self.assertEqual(SAID[name](self.pages[number]), value)
                    else:
                        self.assertEqual(whole(READ[name](self.pages[number])), cents(value))

    def test_the_levers_are_the_ones_worked_out_by_hand(self):
        for number, own in self.pages.items():
            with self.subTest(week=number):
                rows, plan = own["levers"]["rows"], own["levers"]["plan"]
                self.assertEqual([[lever[key] for key in ("name", "adds", "units", "perHour")] + [lever["needs"]["credits"], lever["once"], lever["ends"]] for lever in rows], LEVERS[number])
                self.assertEqual(([lever["lever"] for lever in plan["rows"]], plan["result"]), PLANS[number])
                self.assertEqual([[(other["lever"], other["what"]) for other in lever["shares"]] for lever in rows], [[(lever["name"], "bid")] for lever in reversed(rows)] if number == 1 else [[] for _ in rows])

    def test_a_ship_that_must_be_bought_is_paid_once_and_is_no_part_of_the_plan(self):
        books = self.altered(lambda events, policy: (events["hauler-3"].update(data=None), events["count-1"]["data"]["cash"][0].update(amount="270000"), row(policy["quotes"], item="ore", side="ask").update(depth="300")))
        own = page(books)["levers"]
        self.assertEqual([(lever["name"], lever["adds"], lever["once"], lever["needs"]["ships"][0]["buy"]) for lever in own["rows"]],
                         [("open plate aurora at 12.00 with new ships", "50000", "70000", "1"), ("move bring-ore to plate aurora at 12.00", "30000", "0", "0")])
        self.assertEqual([(lever["lever"], lever["units"], lever["adds"]) for lever in own["plan"]["rows"]], [("move bring-ore to plate aurora at 12.00", "75", "22500")])
        self.assertIn("+500.00 a week: sell 100 more plates at Aurora for 12.00 each. Buy 200 ore at Foundry for it. It takes 1 more hauler for 700.00 once. It needs 700.00 for goods and fees first, and ends when the bid is filled.", " ".join(brief(books).split()))

    def test_crafting_at_a_loss_is_said_and_stops_only_where_the_plates_are_not_needed(self):
        def dearer(_, policy):
            row(policy["quotes"], item="ore", side="sold")["price"] = "300"
        books = self.altered(dearer)
        own = page(books)
        self.assertEqual((own["crafts"]["adds"], own["crafts"]["rows"][0]["parts"][0]["brings"], own["crafts"]["rows"][0]["loses"]), ("-2000", "48000", True))
        self.assertIn("Yes. 100 plates at Foundry lost 20.00: they bring 560.00, the ore in them would have brought 480.00, and the fees were 100.00.", " ".join(brief(books).split()))
        self.assertEqual([lever["kind"] for lever in own["levers"]["rows"]], ["open", "move"])

    def test_plates_that_cost_less_outside_are_bought_and_two_levers_share_them(self):
        def cheaper(_, policy):
            row(policy["quotes"], item="plate", side="ask").update(price="280", depth="150")
        own = page(self.altered(cheaper))["levers"]
        buy, best = row(own["rows"], kind="buy"), row(own["rows"], kind="open")
        self.assertEqual((buy["adds"], buy["says"]), ("14000", "buy 100 plates at Foundry for 280.00 instead of making them. The 200 ore in them would have brought 320.00, and the fees were 100.00."))
        self.assertEqual((best["adds"], best["needs"]["credits"]), ("72000", "48000"))
        self.assertIn({"lever": best["name"], "what": "ask"}, buy["shares"])
        self.assertEqual(([lever["lever"] for lever in own["plan"]["rows"]], own["plan"]["adds"]), ([best["name"]], "72000"))

    def test_gaps_above_one_hundredth_make_everything_unsure(self):
        for missing, share, status in ((2_400, "100", "sound"), (3_000, "124", "unsure")):
            with self.subTest(missing=missing):
                books = self.altered(lambda events, _: events["count-1"]["data"]["cash"][0].update(amount=str(200_000 - missing)))
                own, text = page(books), brief(books)
                self.assertEqual((own["trust"]["gaps"], own["trust"]["share"]), (str(missing), share))
                self.assertEqual({own[name]["status"] for name in ("trust", "result", "jobs", "crafts", "levers")}, {status})
                self.assertEqual((own["result"]["result"], own["result"]["credits"]["unexplained"], own["ask"]["rows"][0]["worth"]), ("70000", str(-missing), str(missing)))
                self.assertEqual("Do not rely on this page yet." in text, status == "unsure")

    def test_plan_and_actual_split_into_quantity_and_price(self):
        def fewer(events, policy):
            events["sale-1-2-paid"]["data"]["goods"][0].update(amount="110000")
            events["count-1"]["data"]["cash"][0].update(amount="190000")
            row(policy["purposes"], id="sell-plates")["plan"] = [{"measure": "units:plate", "amount": "80"}, {"measure": "received", "amount": "96000"}]
        own = job(page(self.altered(fewer)), "sell-plates")["plan"]
        self.assertEqual([[line[key] for key in ("plan", "actual", "more", "quantity", "price")] for line in own], [["80", "100", "20", None, None], ["96000", "110000", "14000", "24000", "-10000"]])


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
        self.assertEqual(int(self.page["result"]["result"]), everything)
        self.assertEqual(everything, 3_572_885)

    def test_the_faction_adds_up_to_its_own_totals(self):
        money, own = self.page["result"]["credits"], self.page
        self.assertEqual((money["start"], money["end"], money["free"], own["trust"]["gaps"]), ("20548960", "24000000", "12000000", str(faction.UNEXPLAINED)))
        self.assertEqual(sum(int(kind["ships"]) for kind in own["stuck"]["ships"]["rows"]) + sum(faction.JOBS[key]["ships"] for key in faction.JOBS), 312)
        self.assertEqual([(kind["kind"], kind["ships"]) for kind in own["stuck"]["ships"]["rows"]], [("hauler", "26")])
        hands = [(own["id"], hand["to"], hand["item"], hand["units"], hand["price"]) for own in own["jobs"]["rows"] for hand in own["gave"]["rows"]]
        self.assertEqual(hands, [("ice", "guests", "water", "2850", str(2_850 * faction.WATER_ASK))])
        self.assertEqual([lever["lever"] for lever in own["levers"]["plan"]["rows"]], ["stop outer", "open plate aurora at 9.10", "open fare borealis at 9.25", "stop vega"])
        self.assertEqual(own["levers"]["plan"]["result"], str(3_572_885 + 7_514_225 + 7_200 * 910 - 14_400 * 200 - 120 * 13_000 + 4_800 * 925 - 160 * 18_000 + 300_000))


class Small(unittest.TestCase):
    def test_a_pilot_with_one_ship_reads_a_short_page(self):
        books = booked("pilot", pilot.events(), pilot.policy())
        own, text = page(books), brief(books)
        self.assertLessEqual(len(text.splitlines()), 40)
        self.assertEqual([(found["id"], found["result"], found["perHour"], found["trip"]["each"]) for found in own["jobs"]["rows"]], [("mine", "40000", "250", "4000")])
        self.assertEqual([(step["what"], step["as"], step["amount"], step["each"]) for step in own["jobs"]["rows"][0]["trip"]["steps"]["rows"]], [("fuel", "spent", "-80000", "-8000"), ("ore", "received", "120000", "12000")])
        self.assertEqual([(lever["kind"], lever["adds"], lever["once"]) for lever in own["levers"]["rows"]], [("open", "20000", None), ("move", "12000", "0")])
        self.assertEqual(own["levers"]["plan"]["result"], "52000")
        self.assertEqual([(ask["kind"], ask["worth"]) for ask in own["ask"]["rows"]], [("no-price", None)])

    def test_a_trip_tells_each_step_where_it_happened(self):
        trip = {"lot": "trip-1", "purpose": "trade", "actor": "pilot-1"}
        events = [
            pilot.event("start", 0, "open", {"balances": [cash(500 * CR)], "plant": [asset(pilot.SHIP, 700 * CR, item="hauler", place="foundry")]}),
            pilot.event("go", 1, "begin", {"as": "run", "with": pilot.SHIP}, place="foundry", **trip),
            pilot.event("fuel", 1, "spend", {"by": [cash(10 * CR)], "into": [into("trip-1", "fuel")]}, place="foundry", party="yard", **trip),
            pilot.event("water", 5, "buy", {"goods": [good("water", 20, 40 * CR, lot="trip-1")], "by": [cash()]}, place="aurora", party="kestrel", **trip),
            pilot.event("more-fuel", 6, "spend", {"by": [cash(30 * CR)], "into": [into("trip-1", "fuel")]}, place="aurora", party="yard", **trip),
            pilot.event("land", 9, "yield", {"how": "landed", "goods": [good("water", 20)], "to": {"place": "borealis"}, "final": True}, place="borealis", **trip),
            pilot.event("sale", 9, "sell", {"goods": [good("water", 20, 100 * CR)], "by": [cash()], "from": {"place": "borealis"}}, place="borealis", party="vega", **trip),
            pilot.event("hours", 9, "work", {"time": [{"as": "work", "amount": str(8 * HOUR)}]}, purpose="trade", actor="pilot-1")]
        policy = {**pilot.policy(), "purposes": [{**pilot.policy()["purposes"][0], "id": "trade", "title": "Trade water"}], "places": pilot.policy()["places"] + [{"id": "borealis", "parent": None, "kind": "station"}]}
        whole = page(booked("steps", events, policy))
        own = job(whole, "trade")
        self.assertEqual([[step["place"], step["what"], step["as"], int(step["afterMs"]) // HOUR, step["each"]] for step in own["trip"]["steps"]["rows"]],
                         [["foundry", "fuel", "spent", 0, "-1000"], ["aurora", "water", "spent", 4, "-4000"], ["aurora", "fuel", "spent", 5, "-3000"], ["borealis", "water", "received", 8, "10000"]])
        self.assertEqual((own["trip"]["each"], own["result"], own["hoursMs"], own["perHour"]), ("2000", "2000", "0", None))
        self.assertIn("8 hours of work for Trade water name no ship. An hour has a worth only with its ship.", [ask["says"] for ask in whole["ask"]["rows"]])

    def test_a_ship_costs_a_job_what_it_lost_on_it(self):
        at = {"purpose": "hall", "actor": "pilot-1", "place": "foundry"}
        for aim, price, received, spent, lost, kept, each in (("support", None, 0, 750, 0, 700, 50), ("build", None, 0, 750, 0, 700, 750), ("support", 800, 100, 50, 0, 0, 50), ("support", 600, 0, 150, 100, 100, 150)):
            with self.subTest(aim=aim, price=price):
                events = [
                    pilot.event("start", 0, "open", {"balances": [cash(1000 * CR)]}),
                    pilot.event("buy", 2, "buy", {"by": [cash(700 * CR)], "plant": [asset(pilot.SHIP, 700 * CR, item="hauler", place="foundry")]}, party="yard", **at),
                    pilot.event("rent", 3, "spend", {"by": [cash(50 * CR)], "into": [line("upkeep")]}, party="yard", **at),
                    pilot.event("share", 4, "spend", {"by": [cash(30 * CR)], "into": [line("distributed")]}, **at),
                    pilot.event("done", 5, "achieve", {"results": [{"metric": "ships", "amount": "1"}]}, **at)]
                events += [pilot.event("sale", 9, "sell", {"by": [cash(price * CR)], "plant": [asset(pilot.SHIP, price * CR)]}, party="vega", **at)] if price else []
                books = booked("ship", events, {**pilot.policy(), "purposes": [{**pilot.policy()["purposes"][0], "id": "hall", "title": "Hall of Aurora", "aim": aim}]})
                whole = page(books)
                own, result = job(whole, "hall"), received - spent - lost + kept
                self.assertEqual([int(own[name]) for name in ("received", "spent", "lost", "kept", "result")], [amount * CR for amount in (received, spent, lost, kept, result)])
                self.assertEqual((own["goals"][0]["each"], whole["result"]["result"], whole["result"]["owns"]["owners"]), (str(each * CR), str(result * CR), str(-30 * CR)))
                self.assertRegex(brief(books), rf"(?s)\n{abs(result)}\.00 {'lost' if result < 0 else 'earned'} this week\..*{f'{price}.00 came in for sold equipment' if price else 'Nothing came in'}\.")

    def test_goods_between_two_jobs_say_what_they_count_at(self):
        events = [pilot.event("start", 0, "open", {"balances": [cash(100 * CR)], "goods": [good("water", 20, 40 * CR, place="aurora")]}),
                  pilot.event("drink", 9, "use", {"goods": [good("water", 5)], "into": [line("supplies")]}, purpose="mine", actor="pilot-1", place="aurora")]
        blind, some, unknown = "Nobody wrote down a price for ", "what they would have cost outside, or as the full report says where nobody knows that", ", because nobody knows what they would have cost outside"
        last = [f"{blind}the last 2 water at Aurora. Between your jobs they count at their cost of 4.00 until then."]
        water, melt, carry = lambda place: {"item": "water", "place": place, "units": "1"}, (4, 9, ()), (1, 3, ("foundry",))
        for offers, ways, price, source, says, asks in (
            ("", (), 10, "cost", f"cost{unknown}", [f"{blind}water at Aurora. The 15 there cost 30.00. Between your jobs it counts at its cost of 10.00 until then."]),
            ("bid aurora 3 9", (), 15, "brings", f"what outsiders would pay{unknown}", []), ("ask aurora 3 9", (), 15, "outside", "what they would have cost outside", []),
            ("ask aurora 3 3", (), 13, "mixed", some, last), ("ask aurora 3 3, bid aurora 1 9", (), 11, "mixed", some, []), ("", (melt,), 20, "gets", f"what it takes to get them{unknown}", []),
            ("ask aurora 3 3", (melt,), 17, "mixed", some, []), ("bid aurora 2 3", (melt,), 10, "mixed", some, []), ("ask foundry 2 9", (carry,), 13, "mixed", some, last)):
            with self.subTest(offers=offers, ways=ways):
                quotes = [{"item": "water", "place": place, "side": side, "price": each + "00", "depth": depth, "atMs": pilot.policy()["period"]["toMs"]} for side, place, each, depth in (offer.split() for offer in offers.split(", ") if offer)]
                ways = [{"id": f"way-{fees}", "gives": water("aurora"), "needs": [water(place) for place in needs], "fees": str(fees * CR), "ship": None, "hoursMs": "0", "most": str(most)} for fees, most, needs in ways]
                books = booked("between", events, {**pilot.policy(), "quotes": quotes, "ways": ways, "materiality": "0"})
                own = page(books)
                self.assertEqual([(hand["units"], hand["cost"], hand["price"], hand["source"]) for hand in job(own, "mine")["took"]["rows"]], [("5", "1000", str(price * CR), source)])
                self.assertEqual([ask["says"] for ask in own["ask"]["rows"] if ask["kind"] == "no-price"], asks)
                self.assertIn(f"Goods that one job hands to the next count at {says}.", " ".join(brief(books).split()))

    def test_the_plan_takes_no_ship_from_a_job_that_goes_on(self):
        at = {"lot": "trip-1", "purpose": "dig", "actor": "pilot-1", "place": "foundry"}
        events = [pilot.event("start", 0, "open", {"balances": [cash(900 * CR)], "plant": [asset(pilot.SHIP, 700 * CR, item="hauler", place="foundry")]}),
                  pilot.event("go", 1, "begin", {"as": "run", "with": pilot.SHIP}, **at), pilot.event("fuel", 1, "spend", {"by": [cash(200 * CR)], "into": [into("trip-1", "fuel")]}, party="yard", **at),
                  pilot.event("ore", 41, "yield", {"how": "mined", "goods": [good("ore", 100)], "to": {"place": "foundry"}, "final": True}, **at), pilot.event("hours", 41, "work", {"time": [{"as": "work", "amount": str(40 * HOUR), "lot": pilot.SHIP}]}, purpose="dig", actor="pilot-1"),
                  pilot.event("feed", 50, "use", {"goods": [good("ore", 100)], "into": [line("supplies")]}, purpose="hall", actor="pilot-1", place="foundry")]
        spot = lambda item, place, units: {"item": item, "place": place, "units": str(units)}
        quote = lambda item, place, side, price, depth: {"item": item, "place": place, "side": side, "price": str(price * CR), "depth": str(depth), "atMs": pilot.policy()["period"]["toMs"]}
        policy = {**pilot.policy(), "purposes": [{**pilot.policy()["purposes"][0], "id": name, "title": name.capitalize(), "aim": aim} for name, aim in (("dig", "earn"), ("hall", "support"))],
                  "quotes": [quote("ore", "foundry", "ask", 1, 100), quote("fuel", "foundry", "ask", 5, 100), quote("lamp", "aurora", "bid", 10, 50)],
                  "ways": [{"id": "carry-lamps", "gives": spot("lamp", "aurora", 50), "needs": [spot("ore", "foundry", 100), spot("fuel", "foundry", 40)], "fees": "0", "ship": "hauler", "hoursMs": str(40 * HOUR), "most": None}]}
        own = page(booked("busy", events, policy))
        self.assertEqual([(lever["name"], lever["adds"], lever["after"]) for lever in own["levers"]["rows"]], [("open lamp aurora at 10.00", "20000", ["stop dig"]), ("stop dig", "10000", [])])
        self.assertEqual([(taken["lever"], taken["adds"]) for taken in own["levers"]["plan"]["rows"]], [("stop dig", "10000")])

    def test_the_last_gap_is_the_one_that_hides_the_growth(self):
        count = lambda name, hour, amount: pilot.event(name, hour, "count", {"cash": [till(amount * CR)]}, actor="pilot-1")
        events = [pilot.event("start", -168, "open", {"balances": [cash(100 * CR)]}), fare("first", -100, 40), count("old", -1, 145), fare("second", 100, 40), count("new", 167, 195)]
        text = " ".join(brief(booked("gaps", events, pilot.policy())).split())
        self.assertIn("DOES IT GROW BY ITSELF? Nobody can say: 20.00% of what moved in this week is unexplained.", text)
        self.assertIn("40.00 came in for fares.", text)

    def test_a_week_is_compared_only_with_a_whole_week(self):
        policy = {**pilot.policy(), "reserve": str(500 * CR), "target": {"title": "A second ship", "price": str(700 * CR)}}
        for start, before, lacks, weeks, says in ((-400, "9000", 200, 23, "That is 50.00 less than the week before."), (-168, "9000", 270, 25, "That is 50.00 less than the week before."), (-150, None, 270, 25, "The week before is not in the books.")):
            events = [pilot.event("start", start, "open", {"balances": [cash(100 * CR)]}), *([fare("old", -200, 70)] if start < -200 else []), fare("last", -100, 90), fare("new", 100, 40)]
            books = booked("before", events, policy)
            self.assertEqual(page(books)["result"]["before"], before)
            for part in (says, f"A second ship costs 700.00, and your reserve still lacks {lacks}.00. Both take {weeks} more weeks like this one, if nothing else is bought."):
                self.assertIn(part, " ".join(brief(books).split()))

    def test_goods_that_pass_between_two_jobs_at_two_places_are_told_once(self):
        drink = lambda place: pilot.event(f"drink-{place}", 9, "use", {"goods": [good("water", 5)], "into": [line("supplies")]}, purpose="mine", actor="pilot-1", place=place)
        start = {"balances": [cash(100 * CR)], "goods": [good("water", 20, 40 * CR, place="aurora"), good("water", 10, 50 * CR, place="foundry")]}
        own = page(booked("two-places", [pilot.event("start", 0, "open", start), drink("aurora"), drink("foundry")], pilot.policy()))
        self.assertEqual(own["went"]["goods"][0]["between"]["rows"], [{"from": "shared", "to": "mine", "units": "10", "cost": "3500"}])

    def test_ships_and_goods_that_were_put_in_are_told_apart(self):
        at = {"purpose": "mine", "actor": "pilot-1", "place": "foundry", "party": "yard"}
        quotes = [{"item": "ore", "place": "foundry", "side": side, "price": price, "depth": "40", "atMs": pilot.policy()["period"]["toMs"]} for side, price in (("bid", "900"), ("ask", "300"))]
        for other, says in (("hauler", "1,450.00 went into 2 haulers, ore and water."), ("miner", "1,400.00 went into more ships and stations, and 50.00 into more goods.")):
            plant = [asset(f"ship:{number}", 700 * CR, item=kind, place="foundry") for number, kind in enumerate(("hauler", other))]
            events = [pilot.event("start", 0, "open", {"balances": [cash(3000 * CR)]}), pilot.event("ships", 2, "buy", {"by": [cash(1400 * CR)], "plant": plant}, **at),
                      pilot.event("goods", 3, "buy", {"by": [cash(50 * CR)], "goods": [good("ore", 10, 30 * CR), good("water", 5, 20 * CR)]}, **at)]
            self.assertIn(f"{says} Ore holds you back: a bid for 40 more ore at Foundry waits. It pays 9.00 each, and you can get it for 3.00.", " ".join(brief(booked("put-in", events, {**pilot.policy(), "quotes": quotes})).split()))

    def test_a_page_about_many_things_still_fits(self):
        halls, letters = [f"hall-{number}" for number in range(14)], "abcdefghijklmnopqrstuvwxyz"
        events = [pilot.event("start", 0, "open", {"balances": [cash(900 * CR)], "goods": [good(f"{name}-battery", 10, 10 * CR, place="aurora") for name in letters], "plant": [asset(f"ship:{name}", 10 * CR, item=f"boat-{name}", place="aurora") for name in letters]})]
        events += [pilot.event(f"bid-{number}", 5, "begin", {"as": "bid", "cash": [till(10 * CR)]}, lot=f"bid-{number}", purpose="hall-1", actor="pilot-1", place="aurora") for number in range(9)]
        for number, name in enumerate(halls):
            at = {"purpose": name, "actor": "pilot-1", "place": "aurora"}
            events += [pilot.event(f"{name}-rent", 2, "spend", {"by": [cash((10 + number) * CR)], "into": [line("upkeep")]}, party="yard", **at),
                       pilot.event(f"{name}-days", 9, "achieve", {"results": [{"metric": metric, "amount": "5"} for metric in ("open-days", "guests", "meals", "beds")]}, **at)]
        goals = [{"metric": metric, "amount": "7"} for metric in ("open-days", "guests", "meals")]
        quotes = [{"item": f"{name}-battery", "place": "aurora", "side": "bid", "price": "300", "depth": "10", "atMs": pilot.policy()["period"]["toMs"]} for name in letters]
        books = booked("halls", events, {**pilot.policy(), "quotes": quotes, "purposes": [{**pilot.policy()["purposes"][0], "id": name, "title": name.replace("-", " ").capitalize(), "aim": "support", "goals": goals} for name in halls]})
        text, own = brief(books), page(books)
        self.assertLessEqual(len(text.splitlines()), 80)
        self.assertEqual([(len(part["rows"]), part["rest"] and part["rest"]["count"]) for part in (own["stuck"]["ships"], own["stuck"]["goods"], own["levers"], own["jobs"])], [(25, "1"), (25, "1"), (25, "1"), (14, None)])
        for what in ("10 a batteries at Aurora that nobody uses", "Also recorded: meals 5 and beds 5", *(rf"\d+ more {name} are in the full report\." for name in ("kinds", "goods", "bids"))):
            self.assertRegex(text, what)
        self.assertRegex(text, r"-\d+\.00  \d+ more jobs in between")
        self.assertEqual(sum(int(amount) for amount in re.findall(r"^ +-(\d+)\.00  (?:Hall \d+|\d+ more jobs)", text, re.M)), sum(10 + number for number in range(14)))

    def test_only_what_waits_too_long_is_late(self):
        at = {"purpose": "mine", "actor": "pilot-1", "place": "foundry"}
        bid = lambda name, hour, amount: pilot.event(name, hour, "begin", {"as": "bid", "cash": [till(amount * CR)]}, lot=name, **at)
        go = lambda name, hour: pilot.event(f"{name}-go", hour, "begin", {"as": "run", "with": pilot.SHIP}, lot=name, **at)
        end = lambda name, hour: pilot.event(f"{name}-end", hour, "close", {"into": [line("kind")]}, lot=name, **at)
        events = [pilot.event("start", 0, "open", {"balances": [cash(500 * CR)], "plant": [asset(pilot.SHIP, 700 * CR, item="hauler", place="foundry")]}),
                  go("trip-1", 1), end("trip-1", 11), bid("half-filled", 12, 40), go("trip-2", 13), end("trip-2", 23), bid("old", 100, 50), go("late", 143), go("fair", 153), bid("new", 160, 30),
                  pilot.event("half", 161, "buy", {"goods": [good("fuel", 4, 20 * CR)], "by": [{"as": "escrow", "lot": "half-filled"}]}, party="yard", **at)]
        own = page(booked("late", events, pilot.policy()))
        self.assertEqual([(open["lot"], open["amount"], int(open["quietMs"]) // HOUR) for open in own["stuck"]["orders"]["rows"]], [("old", "5000", 68)])
        self.assertEqual([(open["lot"], int(open["ageMs"]) // HOUR) for open in own["stuck"]["unfinished"]["rows"]], [("late", 25)])
        self.assertEqual([(lever["name"], lever["adds"]) for lever in own["levers"]["rows"] if not lever["per"] == "turn"], [("free old", "5000")])
        self.assertEqual((own["result"]["credits"]["setAside"], own["result"]["credits"]["free"], own["stuck"]["ships"]["rows"]), ("10000", "38000", []))

    def test_goods_that_nobody_took_for_a_week_are_stuck(self):
        at, water = {"purpose": "hall", "actor": "pilot-1", "place": "aurora"}, {"item": "water", "place": "aurora"}
        events = [
            pilot.event("start", -40, "open", {"balances": [cash(100 * CR)], "goods": [good("water", 20, 40 * CR, place="aurora")], "plant": [asset(pilot.SHIP, 700 * CR, item="hauler", place="aurora")]}),
            pilot.event("order", 30, "begin", {"as": "ask", "goods": [good("water", 5)]}, lot="ask-1", **at),
            pilot.event("go", -20, "begin", {"as": "run", "with": pilot.SHIP, "goods": [good("water", 4)]}, lot="trip-1", **at)]
        policy = {**pilot.policy(), "purposes": [{**pilot.policy()["purposes"][0], "id": "hall", "title": "Hall of Aurora"}], "quotes": [{**water, "side": "bid", "price": "300", "depth": "100", "atMs": pilot.policy()["period"]["toMs"]}]}
        drink = pilot.event("drink", 50, "use", {"goods": [good("water", 1)], "into": [line("supplies")]}, **at)
        for more, words, units in (([], {}, 11), ([], {"keep": [{**water, "units": "4"}]}, 7), ([], {"uses": [{**water, "designation": "supply"}]}, 0), ([drink], {}, 0)):
            with self.subTest(units=units, words=words):
                own, left = page(booked("aside", events + more, {**policy, **words})), 20 - len(more)
                self.assertEqual([[row[name] for name in ("units", "setAside", "underWay", "cost", "brings")] for row in own["stock"]["rows"]], [[str(left), "5", "4", str(200 * left), str(300 * left)]])
                self.assertEqual(own["stuck"]["goods"]["rows"], [{**water, "units": str(units), "cost": str(200 * units), "brings": str(300 * units)}] if units else [])
                self.assertEqual([(lever["name"], lever["units"], lever["adds"]) for lever in own["levers"]["rows"]], [("sell water aurora", str(units), str(300 * units))] if units else [])
                self.assertEqual([open["lot"] for open in own["stuck"]["unfinished"]["rows"]], ["trip-1"])

    def test_a_goal_that_nobody_recorded_is_not_a_missed_goal(self):
        for days, each, reason in ((None, None, "no-record"), (5, "1000", "goal-missed"), (10, "500", "as-planned")):
            with self.subTest(days=days):
                at = {"purpose": "hall", "actor": "pilot-1", "place": "aurora"}
                events = [pilot.event("start", 0, "open", {"balances": [cash(500 * CR)]}), pilot.event("lamps", 2, "spend", {"by": [cash(50 * CR)], "into": [line("upkeep")]}, party="yard", **at)]
                events += [pilot.event("open-days", 100, "achieve", {"results": [{"metric": "open-days", "amount": str(days)}]}, **at)] if days else []
                hall = {**pilot.policy()["purposes"][0], "id": "hall", "title": "Hall of Aurora", "aim": "support", "goals": [{"metric": "open-days", "amount": "7"}], "plan": [{"measure": "metric:open-days", "amount": "7"}]}
                books = booked("hall", events, {**pilot.policy(), "purposes": [hall]})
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
            inside = json.loads(re.sub(r'"place": "(foundry|aurora)"', r'"place": "store:\1"', json.dumps(events)))
            places = policy["places"] + [{"id": f"store:{name}", "parent": name, "kind": "storage"} for name in ("foundry", "aurora")]
            self.assertEqual(page(booked(f"inside-{number}", inside, {**policy, "places": places})), page(booked(f"week-{number}", *week(number))))

    def test_a_hold_counts_where_the_ship_lies_and_its_deals_where_they_were_made(self):
        hold, trade = {"place": "hold:hauler-1"}, {"purpose": "trade", "actor": "pilot-1"}
        events = [
            pilot.event("start", 0, "open", {"balances": [cash(500 * CR)], "goods": [good("water", 3, 30 * CR, place="store:aurora")], "plant": [asset(pilot.SHIP, 700 * CR, item="hauler", place="foundry")]}),
            pilot.event("buy", 2, "buy", {"by": [cash(100 * CR)], "goods": [good("water", 10, **hold)]}, place="borealis", party="vega", **trade),
            pilot.event("sale", 9, "sell", {"goods": [good("water", 4, **hold)], "by": [cash(60 * CR)]}, place="aurora", party="kestrel", **trade),
            pilot.event("count", 168, "count", {"cash": [till(460 * CR)], "goods": [good("water", 5, **hold), good("water", 3, place="store:aurora")]}, place="foundry", actor="pilot-1")]
        spot = lambda item, place, units: {"item": item, "place": place, "units": str(units)}
        policy = {**pilot.policy(), "purposes": [{**pilot.policy()["purposes"][0], "id": "trade", "title": "Trade water"}],
                  "places": [{"id": name, "parent": parent, "kind": kind} for name, parent, kind in (("aurora", None, "station"), ("borealis", None, "station"), ("foundry", None, "station"), ("hold:hauler-1", "foundry", "ship"), ("store:aurora", "aurora", "storage"), ("treasury", None, "account"))],
                  "quotes": [{"item": "fuel", "place": "borealis", "side": "ask", "price": "500", "depth": "100", "atMs": pilot.policy()["period"]["toMs"]}],
                  "ways": [{"id": "draw-water", "gives": spot("water", "borealis", 10), "needs": [spot("fuel", "borealis", 2)], "fees": "0", "ship": "hauler", "hoursMs": "3600000", "most": None}]}
        books = booked("aboard", events, policy)
        own = page(books)
        self.assertEqual({line["place"]: [line[name] for name in ("units", "cost", "gets", "brings", "from")] for line in own["stock"]["rows"]},
                         {"foundry": ["5", "5000", None, None, []], "aurora": ["3", "3000", None, "3600", ["sold"]]})
        self.assertEqual([[lever[name] for name in ("name", "adds", "units")] for lever in own["levers"]["rows"]], [["make water borealis", "9000", "10"], ["sell water aurora", "3600", "3"]])
        self.assertEqual([line["says"] for line in own["ask"]["rows"]], ["Nobody wrote down a price for water at Foundry. The 5 there cost 50.00.",
                         "1 water worth 10.00 is missing in the hold of hauler-1. Nobody had counted there before. Who took it, or which record is missing?"])


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = EXAMPLES / "book"
        cls.books = {path.stem: (path, loaded(cases / "policy.json")) for path in sorted((cases / "cases").glob("*.ndjson"))}
        events, policy = EXAMPLES / "lantern" / "events.ndjson", loaded(EXAMPLES / "lantern" / "policy.json")
        start = int(policy["period"]["fromMs"])
        for first, last in itertools.combinations(range(0, 11, 2), 2):
            ends = {"fromMs": str(start + first * DAY), "toMs": str(start + last * DAY), "knownByMs": str(start + last * DAY)}
            cls.books[f"lantern-{first}-{last}"] = (events, {**policy, "period": ends})
        folder = Path(HOME.name, "wheel")
        folder.mkdir()
        subprocess.run([sys.executable, EXAMPLES / "wheel" / "make.py", folder], check=True)
        cls.books |= {path.stem: (path, loaded(path.with_suffix(".policy.json"))) for path in sorted(folder.glob("*.ndjson"))}
        events, policy = cls.books["loan"]
        start, end = (int(policy["period"][name]) - 2 * 7 * DAY for name in ("fromMs", "toMs"))
        cls.books["loan-2"] = (events, {**policy, "period": {"fromMs": str(start), "toMs": str(end), "knownByMs": policy["period"]["knownByMs"]}})

    def test_every_page_adds_up_and_fits(self):
        for name, (events, policy) in self.books.items():
            with self.subTest(name):
                books = booked(f"pages/{name}", events, policy)
                text, own = brief(books), page(books)
                self.assertLessEqual(len(text.splitlines()), 80)
                self.assertLessEqual(max(map(len, text.splitlines())), 110)
                self.assertTrue(all(check["left"] == check["right"] for check in own["checks"]) and len(own["checks"]) == 9)
                self.assertNotRegex(text, NEVER)
                self.assertIn(f"DOES IT GROW BY ITSELF? {GROWS[name]}." if name in GROWS else "", " ".join(text.split()))
                close, flows, value, wheel = (json.loads(told(word, *books)) for word in ("close", "flows", "value", "wheel"))
                self.assertEqual((own["result"]["result"], own["trust"]["share"], own["result"]["owns"]["end"]), (close["result"]["net"], close["trust"]["share"], close["equity"][-1]["amount"]))
                self.assertEqual({found["id"]: found["books"] for found in own["jobs"]["rows"] if found["books"] != "0"}, {found["id"] or "shared": found["result"] for found in flows["jobs"] if found["result"] != "0"})
                self.assertEqual(own["wheel"]["turns"], wheel["turns"][-8:])
                self.assertEqual(len([craft for craft in value["crafts"] if not craft["item"].startswith("unpriced:")]), len(own["crafts"]["rows"]) + int((own["crafts"]["rest"] or {"count": 0})["count"]))

    def test_books_from_a_game_can_be_read(self):
        for path in sorted((EXAMPLES / "ecdysis").glob("*/rows.ndjson")):
            with self.subTest(path.parent.name):
                folder = Path(HOME.name) / "game" / path.parent.name
                folder.parent.mkdir(exist_ok=True)
                told("import", path, "--entity", "lantern", "--out", folder)
                books = booked(f"game/{path.parent.name}", folder / "events.ndjson", loaded(folder / "policy.json"))
                text, own = brief(books), page(books)
                self.assertLessEqual((len(text.splitlines()), max(map(len, text.splitlines()))), (80, 110))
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
                self.assertLessEqual(len(own["rows"]), most, name)
                counts, sums = ([len(part["rows"]) + int((part["rest"] or {"count": 0})["count"]) for part in (own, full)], lambda part, key: sum(int(line[key]) for line in [*part["rows"], part["rest"] or {key: 0}]))
                self.assertEqual(*counts, name)
                for key in {"result", "price", "amount"} & (own["rows"][0].keys() if own["rows"] else set()):
                    heavy = lambda part: sorted((abs(int(line[key])) for line in part["rows"]), reverse=True)[:most]
                    self.assertEqual(heavy(own), heavy(full), f"{name} {key}")
                for key in (own["rest"] or {}).keys() - {"count"}:
                    self.assertEqual(sums(own, key), sums(full, key), f"{name} {key}")
            for key in own.keys() & full.keys():
                self.compare(own[key], full[key], most, f"{name}.{key}")

    def test_words_that_nobody_knows_are_refused(self):
        journal, policy = booked("pilot", pilot.events(), pilot.policy())
        for words in ((), (journal,), (journal, policy, "--short"), (journal, policy, "--rows"), (journal, policy, "--rows", "few")):
            done = run("report", *words)
            self.assertNotEqual(done.returncode, 0)
            self.assertIn("Usage: gaiap report JOURNAL.ndjson POLICY.json [--brief] [--rows N|all]", done.stderr)


class Factions(unittest.TestCase):
    def test_jobs_hands_usual_and_levers_are_the_same_twice(self):
        noticed = dict.fromkeys(("cost", "books", "lost", "craft"), 0)
        for seed in range(120):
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
        plates = {f"plates/week-{number}": booked(f"week-{number}", *week(number)) for number in WEEKS}
        lantern = booked("lantern", EXAMPLES / "lantern" / "events.ndjson", loaded(EXAMPLES / "lantern" / "policy.json"))
        others = {"lantern/report": lantern, "pilot/report": booked("pilot", pilot.events(), pilot.policy()), "faction/report": booked("faction", faction.Week().write(), faction.policy())}
        for name, books in {**plates, **others}.items():
            self.same(EXAMPLES / "manager" / f"{name}.json", laid(page(books, *(["--rows", "all"] if name.startswith("faction") else []))) + "\n")
            self.same(EXAMPLES / "manager" / f"{name}.txt", brief(books))
        for name, text in {**faction.files(), **pilot.files()}.items():
            self.same(EXAMPLES / "manager" / name, text)
        shown = f"```text\n{brief(plates['plates/week-1'])}```"
        self.same(GUIDE, re.sub(r"```text\n.*?```", lambda _: shown, GUIDE.read_text(), count=1, flags=re.S))

    def test_the_sample_of_the_format_is_a_part_of_the_first_week(self):
        def inside(part, whole, name):
            self.assertIs(type(part), type(whole), name)
            for key, value in part.items() if isinstance(part, dict) else enumerate(part) if isinstance(part, list) else ():
                inside(value, whole[key], f"{name} {key}")
            if not isinstance(part, (dict, list)):
                self.assertEqual(part, whole, name)
        sample = re.search(r"## gaiap-report/1\n.*?```json\n(.*?)```", (ROOT / "docs" / "formats.md").read_text(), re.S)[1]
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

    def same(self, path, text):
        if WRITE:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        with self.subTest(path.relative_to(ROOT)):
            self.assertEqual(path.read_text() if path.exists() else None, text)


if __name__ == "__main__":
    unittest.main()
