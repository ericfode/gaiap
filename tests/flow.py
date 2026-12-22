"""Check gaiap flows with journals worked out by hand, random journals worked out twice, and leaks planted in one of two equal weeks."""

import json
import random
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from decimal import Decimal
from functools import cache
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
STORIES = ROOT / "examples" / "flow"
HOURS = 3_600_000
TESTS = str(Path(__file__).resolve().parent)
if TESTS not in sys.path:
    sys.path.insert(0, TESTS)

from flow_audit import Broken, audit
from flow_journals import Journal, policy, purpose
from flow_random import DEBTS, HARMS, SHARES, TRADES, book, guarded, named, wanted
from flow_twin import AGAIN, UNSAID, Twin, differences

BINARY = None
FITS = Draft202012Validator(json.loads((ROOT / "schema/flows-v1.schema.json").read_text()))
WAYS = ("sold", "held", "lost", "used")
OPENING = "cr 100000 equity:opening > asset:cash place=treasury"


def run(*args):
    return subprocess.run([BINARY, "flows", *map(str, args)], capture_output=True, text=True, timeout=60)


def answer(*args):
    done = run(*args)
    if done.returncode:
        raise AssertionError(done.stderr)
    return done.stdout


@cache
def story(name, *options):
    return json.loads(answer(STORIES / f"{'weeks' if name.startswith('week') else name}.ndjson", STORIES / f"{name}.policy.json", *options))


def cr(credits):
    if isinstance(credits, dict):
        return {key: cr(value) for key, value in credits.items()}
    if isinstance(credits, (list, tuple)):
        return type(credits)(map(cr, credits))
    return credits and (str(int(credits) * 100) if isinstance(credits, str) else credits * 100)


def of(rows, **wanted):
    return [row for row in rows if all(row[key] == value for key, value in wanted.items())]


def amounts(rows, *keys, amount="amount"):
    sums = {}
    for row in rows:
        key = tuple(row[name] for name in keys)
        sums[key[0] if len(keys) == 1 else key] = sums.get(key[0] if len(keys) == 1 else key, 0) + int(row[amount])
    return sums


def settled(sums):
    return {key: amount for key, amount in sums.items() if amount}


def nobody(row):
    unsigned = lambda side: {name: value for name, value in side.items() if name != "actor"}
    return {**row, "at": unsigned(row["at"]), "moves": [{**move, "from": unsigned(move["from"]), "to": unsigned(move["to"])} for move in row["moves"]]}


def without(span, *whats):
    gone = [gap for gap in span["gaps"] if gap["what"] in whats]
    low, high = (span[side] and str(int(span[side]) - sum(int(gap[side]) for gap in gone)) for side in ("low", "high"))
    return {"low": low, "high": high, "gaps": [gap for gap in span["gaps"] if gap not in gone]}


class Case(unittest.TestCase):
    maxDiff = None

    def write(self, name, text):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder / name).write_text(text)
        return folder / name

    def files(self, journal, rules):
        return self.write("journal.ndjson", journal.text()), self.write("policy.json", json.dumps(rules))

    def compared(self, journal, rules):
        twin = Twin(journal.rows, rules).report()
        self.assertEqual(differences(audit(json.loads(answer(*self.files(journal, rules), "--all", "--apart", "all"))), twin), [])
        return twin

    def flows(self, journal, rules, *options):
        self.compared(journal, rules)
        page = json.loads(answer(*self.files(journal, rules), *options))
        FITS.validate(page)
        return audit(page)

    def trace(self, journal, rules, *options):
        page = json.loads(answer(*self.files(journal, rules), *options))
        self.assertEqual(of(page["checks"], holds=False), [])
        return page

    def purpose(self, page, name):
        [row] = of(page["purposes"], id=name)
        return row

    def judged(self, page, name):
        row = self.purpose(page, name)
        return row["verdict"], row["because"]

    def origin(self, page, key):
        [row] = of(page["origins"], id=key)
        return amounts(row["ends"], "end", "line")

    def found(self, page, *keys):
        return [tuple(row[key] for key in ("kind", "purpose", "unit", "amount", *keys)) for row in page["findings"]]


class Stories(Case):
    def test_each_story_is_sound_and_agrees_with_the_second_calculation(self):
        for name in ("plates", "fuel", "week-1", "week-2", "week-1-again", "leaks", "clean"):
            with self.subTest(name):
                rows = [json.loads(line) for line in (STORIES / f"{'weeks' if name.startswith('week') else name}.ndjson").read_text().splitlines()]
                rules = json.loads((STORIES / f"{name}.policy.json").read_text())
                audit(story(name))
                self.assertEqual(differences(audit(story(name, "--all", "--apart", "all")), Twin(rows, rules).report()), [])

    def test_the_stored_reports_are_what_the_program_prints(self):
        printed = {f"{name}.flows": answer(STORIES / f"{name}.ndjson", STORIES / f"{name}.policy.json") for name in ("plates", "fuel", "leaks")}
        printed["fuel.trace"] = answer(STORIES / "fuel.ndjson", STORIES / "fuel.policy.json", "--trace", "fuel-day-2")
        weeks = [self.write(f"{week}.json", answer(STORIES / "weeks.ndjson", STORIES / f"{week}.policy.json")) for week in ("week-1", "week-2")]
        printed["weeks.change"] = answer("--compare", *weeks)
        self.assertEqual([name for name, text in printed.items() if text != (STORIES / f"{name}.json").read_text()], [])


class Chain(Case):
    def test_every_credit_of_the_chain_ends_once(self):
        page = story("plates")
        self.assertEqual(amounts(page["sources"], "unit"), amounts(page["ends"], "unit"))
        self.assertEqual(amounts(of(page["sources"], unit="cr"), "nature"), cr({"opening": 100000, "earned": 4500}))
        self.assertEqual(amounts(of(page["ends"], unit="cr"), "end", "line"), cr({("held", "cash"): 100210, ("held", "stock"): 1200, ("sold", "cost-of-sales"): 2500,
            ("lost", "casualties"): 500, ("used", "fees"): 90}))
        self.assertEqual(amounts(of(page["ends"], unit="item:plates"), "end"), {"sold": 25, "lost": 5, "held": 10})
        self.assertEqual(amounts(of(page["ends"], unit="item:ore"), "end"), {"made-into": 400})
        self.assertEqual(amounts(of(page["sources"], unit="ms"), "nature"), {"available": 9.5 * HOURS})

    def test_mined_ore_becomes_plates_and_the_plates_are_sold_lost_and_kept(self):
        page = story("plates")
        chain = {"cr,bought,stock,fuel,quarry,mine-ore,vega": (1375, 750, 275, 0), "cr,paid,work-in-progress:labor,,quarry,mine-ore,": (625, 250, 125, 0),
            "cr,paid,work-in-progress:fee,,foundry,make-plates,kestrel": (500, 200, 100, 0), "cr,paid,fees,,aurora,sell-plates,vega": (0, 0, 0, 90)}
        for key, wanted in chain.items():
            [row] = of(page["origins"], id=key)
            ends = amounts(row["ends"], "end")
            self.assertEqual(tuple(ends.get(end, 0) for end in WAYS), cr(wanted), key)
        [fuel] = of(page["origins"], id="cr,bought,stock,fuel,quarry,mine-ore,vega")
        self.assertEqual(amounts(fuel["ends"], "end", "item"), cr({("sold", "plates"): 1375, ("held", "plates"): 550, ("held", "fuel"): 200, ("lost", "plates"): 275}))
        self.assertEqual({end: row["entries"] for row in fuel["ends"] for end in [row["end"]] if end in ("sold", "lost")}, {"sold": ["sell"], "lost": ["raid"]})

    def test_each_stage_hands_on_its_cost_and_its_hours(self):
        page = story("plates")
        made = {name: [row for row in self.purpose(page, name)["made"] if row["nature"] != "bought"] for name in ("mine-ore", "make-plates")}
        self.assertEqual([(row["amount"], row["cost"]) for rows in made.values() for row in rows], [("400", cr("3000")), ("40", cr("4000"))])
        self.assertEqual(made["make-plates"][0]["perUnit"], {"cost": cr("100"), "timeMs": "720000"})
        into = {name: amounts(self.purpose(page, name)["into"], "nature") for name in ("mine-ore", "haul-ore", "make-plates")}
        self.assertEqual(into, cr({"mine-ore": {"fuel": 2000, "labor": 1000}, "haul-ore": {"fuel": 200}, "make-plates": {"goods": 3200, "fee": 800}}))
        self.assertEqual(amounts(self.purpose(page, "haul-ore")["moved"], "unit"), {"item:ore": 400})
        sale = self.purpose(page, "sell-plates")
        self.assertEqual([sale[key] for key in ("result", "ownMs", "fullMs", "perHour")], [cr("1410"), "5400000", "27000000", cr("188")])
        hours, tokens = (amounts(of(sale["full"], unit=unit), "purpose") for unit in ("ms", "tokens"))
        self.assertEqual(hours, {"mine-ore": 10800000, "haul-ore": 8100000, "make-plates": 2700000, "sell-plates": 5400000})
        self.assertEqual(tokens, {"mine-ore": 30000, "haul-ore": 15000, "make-plates": 7500, "sell-plates": 12000})
        self.assertEqual({name: self.judged(page, name)[0] for name in ("mine-ore", "haul-ore", "make-plates", "sell-plates", "plates")},
            {"mine-ore": "feeds", "haul-ore": "feeds", "make-plates": "feeds", "sell-plates": "pays", "plates": "pays"})
        self.assertEqual([self.purpose(page, "plates")["whole"][key] for key in ("purposes", "back", "used", "lost", "result", "capital")], ["5", *cr(["4500", "2590", "500", "1410", "1200"])])

    def test_the_result_can_be_cut_four_ways(self):
        cuts = {cut["by"]: {row["id"]: int(row["result"]) for row in cut["rows"] if row["result"] != "0"} for cut in story("plates")["cuts"]}
        self.assertEqual(cuts, cr({"place": {"aurora": 1410}, "pilot": {"pilot-2": 1410}, "item": {"plates": 1500, None: -90}, "party": {"vega": 1910, None: -500}}))

    def test_the_loss_is_asked_about_and_plates_that_wait_for_a_day_are_not(self):
        self.assertEqual(self.found(story("plates"), "place", "item"), [("loss", "sell-plates", "cr", cr("500"), "aurora", "plates")])


class Spending(Case):
    def test_the_fuel_bought_at_vega_on_day_two_ends_five_ways(self):
        page = story("fuel", "--trace", "fuel-day-2")
        ends = amounts(of(page["forward"]["ends"], unit="cr"), "end", "line", "item")
        self.assertEqual(ends, cr({("lost", "casualties", None): 2100, ("held", "work-in-progress", None): 630, ("sold", "cost-of-sales", "ore"): 630,
            ("held", "stock", "fuel"): 420, ("held", "stock", "ore"): 420}))
        self.assertEqual(amounts(of(page["forward"]["ends"], unit="item:fuel"), "end", "purpose"), {("used", "far-run"): 150, ("used", "ore-run"): 75, ("held", None): 75})
        self.assertEqual({row["entries"][0] for row in page["forward"]["ends"] if row["end"] == "lost"}, {"run-lost"})
        self.assertEqual([row["id"] for row in page["backward"]["origins"]], ["cr,bought,stock,fuel,aurora,fuel-store,vega", "item:fuel,bought,free,fuel,aurora,fuel-store,vega"])

    def test_an_origin_an_end_and_a_purpose_can_be_followed_too(self):
        page = story("fuel", "--origin", "cr,bought,stock,fuel,aurora,fuel-store,kestrel")
        self.assertEqual(amounts(page["forward"]["ends"], "end", "item"), cr({("held", "fuel"): 100, ("held", "ore"): 100, ("held", None): 150, ("lost", None): 500, ("sold", "ore"): 150}))
        lost = story("fuel", "--end", "lost")
        self.assertIsNone(lost["forward"])
        self.assertEqual(amounts(of(lost["backward"]["origins"], unit="cr"), "id"), cr({"cr,bought,stock,fuel,aurora,fuel-store,vega": 2100,
            "cr,bought,stock,fuel,aurora,fuel-store,kestrel": 500, "cr,opening,plant,hauler,aurora,,": 3000}))
        run = story("fuel", "--purpose", "ore-run")
        self.assertEqual(amounts(of(run["backward"]["origins"], unit="cr"), "id"), cr({"cr,bought,stock,fuel,aurora,fuel-store,vega": 630, "cr,bought,stock,fuel,aurora,fuel-store,kestrel": 150}))
        both = story("fuel", "--end", "sold", "--purpose", "ore-run")
        self.assertEqual(amounts(both["backward"]["origins"], "unit"), {"cr": cr(780), "item:ore": 30})

    def test_the_purposes_of_the_fuel_story(self):
        page = story("fuel")
        self.assertEqual({row["id"]: (row["verdict"], row["because"], row["result"]) for row in page["purposes"] if row["id"] != "unassigned"}, {
            "fuel-store": ("feeds", "goods-went-on", "0"), "ore-run": ("pays", "revenue-covers-cost", cr("1020")), "smelting": ("unfinished", "goal-not-reached", "0"),
            "far-run": ("unknown", "no-goal-set", cr("-5600"))})
        self.assertEqual([self.purpose(page, name)["capital"] for name in ("fuel-store", "smelting")], [cr("1820"), "0"])
        self.assertEqual(self.found(page, "lot", "item"), [("loss", "far-run", "cr", cr("3000"), "ship-2", "hauler"), ("loss", "far-run", "cr", cr("2600"), "run-2", None),
            ("unfinished-job", "smelting", "cr", cr("780"), "smelt-1", None), ("still-stock", None, "cr", cr("520"), None, "ore")])


class Weeks(Case):
    PARTS = cr({"guest-water": {"started": 30, "quantity": 2560, "place": 600, "price": 600, "cost": -240, "other:other-costs:rent": -50},
        "scrap-trade": {"stopped": -150}, "plate-trade": {"started": 300}})

    def change(self, first, second):
        pages = [self.write(f"{name}.json", answer(STORIES / "weeks.ndjson", STORIES / f"{name}.policy.json")) for name in (first, second)]
        page = json.loads(answer("--compare", *pages))
        self.assertEqual(of(page["checks"], holds=False), [])
        return page

    def test_the_change_is_split_into_price_quantity_mix_and_new_work(self):
        page = self.change("week-1", "week-2")
        self.assertEqual((page["relation"], [page["result"][key] for key in ("before", "after", "change")]), ("next", cr(["6010", "9660", "3650"])))
        self.assertEqual(amounts(page["result"]["parts"], "part"), {"quantity": 262128, "mix": -6128,
            **cr({"started": 330, "stopped": -150, "place": 600, "price": 600, "cost": -240, "other:other-costs:rent": -50})})
        for name, wanted in self.PARTS.items():
            [row] = of(page["purposes"], id=name)
            parts = amounts([part for line in row["lines"] for part in line["parts"]], "part")
            self.assertEqual({key: value for key, value in parts.items() if value}, wanted, name)
            self.assertEqual(int(row["result"]["change"]), sum(wanted.values()))
        self.assertEqual({row["id"]: row["status"] for row in page["purposes"] if row["id"] in self.PARTS}, {"guest-water": "continued", "scrap-trade": "stopped", "plate-trade": "started"})

    def test_the_change_is_cut_by_place_item_and_party(self):
        cuts = {cut["by"]: {row["id"]: (row["before"], row["after"]) for row in cut["rows"] if row["change"] != "0"} for cut in self.change("week-1", "week-2")["cuts"]}
        self.assertEqual(cuts["place"], cr({"borealis": ("3150", "5400"), "aurora": ("2860", "3960"), "foundry": ("0", "300")}))
        self.assertEqual(cuts["item"], cr({"water": ("6000", "9360"), "plates": ("0", "300"), "oxygen": ("160", "320"), "scrap": ("150", "0"), None: ("-300", "-350"), "ice": ("0", "30")}))
        self.assertEqual(cuts["party"], cr({"guest": ("6310", "10010"), "kestrel": ("-300", "-350")}))

    def test_a_small_loss_that_was_joined_with_others_is_not_called_new(self):
        books = Journal()
        books.add("open", 0, "open", "", OPENING)
        for name, hour, amount in (("south", 10, 300), ("north", 11, 200), ("north", 170, 5000), ("east", 171, 7000)):
            books.add(f"raid-{hour}", hour, "lose", f"place=aurora purpose={name}", f"cr {amount} asset:cash place=treasury > expense:loss:piracy")
        rules = {**policy([purpose(name, None, "defend") for name in ("north", "south", "east")]), "materiality": "1000"}
        pages = [self.flows(books, {**rules, "period": {"fromMs": str(start * HOURS), "toMs": str(stop * HOURS), "knownByMs": str(336 * HOURS)}}) for start, stop in ((0, 168), (168, 336))]
        page = json.loads(answer("--compare", *(self.write("page.json", json.dumps(one)) for one in pages)))
        FITS.validate(page)
        self.assertEqual([(row["status"], row["purpose"], row["place"], row["before"], row["after"], row.get("rest")) for row in page["findings"] if row["kind"] == "loss"],
            [("gone", None, None, "500", None, True), ("not-listed-before", "east", "aurora", None, "7000", None), ("not-listed-before", "north", "aurora", None, "5000", None)])

    def test_more_ships_and_dearer_ships_are_told_apart(self):
        books = Journal()
        books.add("open", 0, "open", "place=aurora", "\n".join([OPENING, *(f"cr 80000 equity:opening > asset:plant item=hauler lot=ship-{n}\nitem:hauler 1 in:opening > held:service lot=ship-{n}" for n in (1, 2, 3))]))
        for number, hour, price in ((1, 24, 100000), (2, 192, 105000), (3, 216, 105000)):
            ship(books, f"sold-{number}", hour, 80000, price, "vega", lot=f"ship-{number}")
        pages = [self.flows(books, policy([purpose("trade", None, "earn")], start=start, stop=start + 168)) for start in (0, 168)]
        page = json.loads(answer("--compare", *(self.write("page.json", json.dumps(one)) for one in pages)))
        [row] = of(page["purposes"], id="trade")
        self.assertEqual([row["result"][key] for key in ("before", "after", "change")], ["20000", "50000", "30000"])
        self.assertEqual(settled(amounts(row["result"]["parts"], "part")), {"quantity": 20000, "price": 10000})
        self.assertEqual([(line["line"], line["item"], line["native"]) for line in row["lines"]], [("disposal-gains", "hauler", {"unit": "item:hauler", "before": "1", "after": "2"})])

    def test_a_late_bill_restates_the_first_week(self):
        page = self.change("week-1", "week-1-again")
        self.assertEqual((page["relation"], page["result"]["change"]), ("restates", cr("-120")))
        [cash] = of(page["ends"], unit="cr", line="cash")
        self.assertEqual((cash["before"], cash["after"]), cr(("56010", "55890")))
        restated = self.change("week-1", "week-2")["restated"]
        self.assertEqual([(row["line"], row["change"]) for row in restated if row["unit"] == "cr"], [("cash", cr("-120"))])


class Leaks(Case):
    PLANTED = {
        ("loss", "border-run", "cr"): 4000, ("waste", "workshop", "cr"): 80, ("unexplained", None, "cr"): 300, ("unexplained", "guest-water", "cr"): 140,
        ("unexplained", None, "item:ore"): 5, ("idle-time", None, "ms"): 28 * HOURS, ("still-stock", None, "cr"): 2500, ("unfinished-job", "smelting", "cr"): 900,
        ("late-shipment", "crate-post", "cr"): 400, ("old-claim", "berth-service", "cr"): 1200, ("old-claim", "border-run", "cr"): 2500, ("overdue-debt", "station-upkeep", "cr"): 640,
        ("overdue-promise", "panel-shop", "cr"): 450,
        ("unproven-result", "guard-gate", "metric:watches"): 2, ("route-loss", "far-run", "cr"): 600, ("losing", "guest-berths", "cr"): 500, ("unpriced-input", "ice-sales", "cr"): 700,
        ("friend-price", "pal-trade", "cr"): 340, ("unknown-party", None, "cr"): 300, ("no-evidence", None, "cr"): 200, ("same-receipt", None, "cr"): 100, ("no-time", None, "cr"): 55,
        ("uncertain", None, "count"): 1, ("dear-make", "gear-shop", "cr"): 240, ("dear-fetch", "salt-run", "cr"): 150,
        ("low-per-hour", "courier-desk", "cr"): 300, ("low-per-hour", "border-run", "cr"): 560, ("crossed-trades", None, "cr"): 200, ("no-result", "survey", "cr"): 450,
        ("goal-missed", "ferry", "cr"): 150, ("no-purpose", None, "cr"): 260, ("no-purpose", None, "ms"): 10 * HOURS, ("over-budget", "dock", "cr"): 600,
        ("over-allocated", "expansion", "cr"): 2000, ("after-close", "old-dock", "cr"): 120, ("while-paused", "outpost", "cr"): 75, ("without-authority", "new-wing", "cr"): 90,
        ("officer-paid", "wing-b", "cr"): 100, ("closed-with-duties", "old-lease", "cr"): 330, ("idle-asset", None, "cr"): 900,
        ("only-with-help", "tea-room", "cr"): 150, ("better-as-it-was", "lens-shop", "cr"): 40 * 20 - 320, ("loss", "guard-gate", "cr"): 150, ("loss-elsewhere", "pottery", "cr"): 150,
        ("friend-owes", "loan-desk", "cr"): 200}
    JUDGED = {
        "border-run": ("costs", "cost-exceeds-revenue", -1900), "berth-service": ("pays", "revenue-covers-cost", 1200), "guest-water": ("pays", "revenue-covers-cost", 1200),
        "far-run": ("costs", "cost-exceeds-revenue", -600), "guest-berths": ("costs", "cost-exceeds-revenue", -500), "ice-sales": ("unknown", "unpriced-input", 700),
        "panel-shop": ("pays", "revenue-covers-cost", 200), "gear-shop": ("pays", "revenue-covers-cost", 560),
        "salt-run": ("pays", "revenue-covers-cost", 100), "courier-desk": ("pays", "revenue-covers-cost", 300), "pal-trade": ("unknown", "friend-price", 300),
        "scrap-sales": ("unknown", "unknown-party", 250), "tool-shop": ("unknown", "no-evidence", 140), "snack-bar": ("pays", "revenue-covers-cost", 120),
        "map-sales": ("quiet", "nothing-used", 0), "smelting": ("unfinished", "nothing-sold-yet", 0), "crate-post": ("unfinished", "nothing-sold-yet", 0),
        "tea-room": ("pays", "revenue-covers-cost", 300 + 150 - 400), "lens-shop": ("pays", "revenue-covers-cost", 600 - 320 - 80), "pottery": ("unknown", "loss-elsewhere", 200 - 150),
        "loan-desk": ("unknown", "friend-owes", 50), "trading": ("unknown", "unpriced-input", 2070 + 50 + 200 + 50 + 50), "station-upkeep": ("serves", "goal-reached", -640), "cold-store": ("serves", "goal-reached", 0),
        "workshop": ("serves", "goal-reached", -400), "ferry": ("costs", "goal-missed", -150), "home": ("serves", "goal-reached", -1190),
        "survey": ("unknown", "no-result-recorded", -450), "guard-gate": ("unknown", "result-not-proven", -150), "dock": ("serves", "goal-reached", 0),
        "expansion": ("serves", "goal-reached", -200), "wing-a": ("unfinished", "goal-not-reached", -100), "wing-b": ("unfinished", "goal-not-reached", -100),
        "old-dock": ("serves", "goal-reached", -120), "outpost": ("unfinished", "goal-not-reached", -75), "new-wing": ("unknown", "goal-set-late", -90),
        "old-lease": ("serves", "goal-reached", -330), "unassigned": ("unknown", "no-purpose-named", -260)}
    LOWS = {"ice-sales": None, "trading": None, "pal-trade": -40, "scrap-sales": -50, "tool-shop": 0, "snack-bar": 60, "guest-water": 1060, "home": -1245, "station-upkeep": -695,
        "pottery": 50 - 150, "loan-desk": 50 - 200, "unassigned": -560}

    def test_every_planted_leak_is_found_once_and_nothing_else(self):
        found = self.found(story("leaks"))
        self.assertEqual(len(found), len(self.PLANTED))
        self.assertEqual({row[:3]: int(row[3]) for row in found}, {key: cr(amount) if key[2] == "cr" else amount for key, amount in self.PLANTED.items()})

    def test_every_leak_names_its_entries_its_share_and_a_question(self):
        for row in story("leaks")["findings"]:
            self.assertTrue(row["entries"] and row["asks"].endswith("?") and int(row["share"]["amount"]) >= int(row["amount"]), row)
        kinds = {row["kind"]: row for row in reversed(story("leaks")["findings"])}
        self.assertEqual([kinds["loss"][key] for key in ("cause", "recovered", "entries")], ["piracy", cr("1500"), ["raid"]])
        self.assertEqual(kinds["unpriced-input"]["breakEven"], cr("14"))
        margins = {"friend-price": ("300", "-40"), "only-with-help": ("50", "-100"), "better-as-it-was": ("200", "-280"), "loss-elsewhere": ("50", "-100"), "friend-owes": ("50", "-150")}
        self.assertEqual({name: tuple(kinds[name].get(key) or kinds[name].get("withIt") for key in ("result", "withoutIt")) for name in margins}, {name: tuple(cr(list(pair))) for name, pair in margins.items()})
        self.assertEqual(kinds["unknown-party"]["parties"], [{"party": "drifter", "amount": cr("300"), "count": "1"}])
        self.assertEqual(kinds["idle-time"]["pilots"], [{"pilot": "pilot-7", "idleMs": str(28 * HOURS)}])
        self.assertEqual(kinds["goal-missed"]["goals"], [{"metric": "passengers", "amount": "12", "claimed": "0", "goal": "20"}])
        self.assertEqual([kinds["officer-paid"][key] for key in ("party", "timeMs", "perHour", "entries")], ["pilot-5", str(4 * HOURS), cr("25"), ["plan-b"]])

    def test_no_leak_tells_a_leader_what_to_do(self):
        orders = ("should", "must", "stop ", "sell ", "buy ", "cancel", "raise", "lower", "please", "we recommend")
        self.assertEqual([row["asks"] for row in story("leaks")["findings"] if any(word in row["asks"].lower() for word in orders)], [])

    def test_the_same_week_without_the_leaks_asks_nothing(self):
        page = story("clean")
        self.assertEqual(page["findings"], [])
        self.assertEqual({row["verdict"] for row in page["purposes"] if row["id"] != "unassigned"} - {"pays", "serves"}, {"unfinished"})
        self.assertEqual([self.purpose(page, name)["whole"]["result"] for name in ("trading", "home")], cr([str(9800 + 250 + 200 + 100 + 50), "-2505"]))

    def test_every_purpose_of_the_leaking_week_is_judged(self):
        page = story("leaks")
        self.assertEqual({row["id"]: (row["verdict"], row["because"], int((row["whole"] or row)["result"])) for row in page["purposes"]},
            {name: (verdict, because, cr(result)) for name, (verdict, because, result) in self.JUDGED.items()})
        lows = {row["id"]: row["range"]["low"] for row in page["purposes"] if row["range"]["gaps"]}
        self.assertEqual({name: None if low is None else int(low) for name, low in lows.items()}, cr(self.LOWS))

    def test_the_leaking_week_against_the_clean_one_shows_each_leak_gone(self):
        page = json.loads(answer("--compare", *(self.write(f"{name}.json", answer(STORIES / f"{name}.ndjson", STORIES / f"{name}.policy.json")) for name in ("leaks", "clean"))))
        self.assertEqual(of(page["checks"], holds=False), [])
        self.assertEqual({row["status"] for row in page["findings"]}, {"gone"})
        self.assertEqual(sorted((row["kind"], str(row["purpose"]), row["unit"]) for row in page["findings"]), sorted((kind, str(name), unit) for kind, name, unit in self.PLANTED))

    def test_a_week_against_itself_changed_nothing(self):
        path = self.write("leaks.json", answer(STORIES / "leaks.ndjson", STORIES / "leaks.policy.json"))
        page = json.loads(answer("--compare", path, path))
        self.assertEqual((page["relation"], page["result"]["change"], {part["amount"] for part in page["result"]["parts"]} - {"0"}), ("restates", "0", set()))
        self.assertEqual({row["status"] for row in page["findings"]}, {"still"})


class Desk(Journal):
    def __init__(self, cash=1000):
        super().__init__()
        self.add("open", 0, "open", "", f"cr {cash} equity:opening > asset:cash place=treasury")

    def buy(self, name, hour, item, units, cost, place="aurora", party="vega", **rest):
        self.add(name, hour, "buy", f"place={place} purpose=store party={party}", f"""
            cr {cost} asset:cash place=treasury > asset:stock item={item}
            item:{item} {units} in:bought > held:free""", **rest)

    def sell(self, name, hour, item, units, cost, price, place="aurora", **rest):
        self.add(name, hour, "sell", f"place={place} purpose=store party=guest", f"""
            cr {price} revenue:goods item={item} > asset:cash place=treasury
            cr {cost} asset:stock item={item} > expense:goods item={item} allocated
            item:{item} {units} held:free > out:sold""", **rest)

    def carry(self, name, hour, item, units, cost, source, target):
        self.add(name, hour, "move", "purpose=store", f"""
            cr {cost} asset:stock item={item} place={source} > asset:stock item={item} place={target} allocated
            item:{item} {units} held:free place={source} > held:free place={target}""")

    def aside(self, name, hour, item, units, lot, cost=0, word="contract"):
        own = f"cr {cost} asset:stock item={item} lot=- > asset:stock item={item} allocated" if cost else ""
        self.add(name, hour, "begin", f"place=aurora purpose=store lot={lot}", f"""count 1 memo:contra > memo:open:{word} agreed
            item:{item} {units} held:free lot=- > held:reserved
            {own}""")


RULES = policy([purpose("store", None, "earn"), purpose("shop", None, "earn")])


class Rules(Case):
    def credits(self, page, *keys):
        return amounts(of(page["ends"], unit="cr"), *(keys or ("end", "line")))

    def test_cash_is_one_purse_so_no_sale_pays_for_a_given_purchase(self):
        books = Desk()
        books.add("berth", 1, "earn", "place=aurora purpose=store party=guest", "cr 500 revenue:service > asset:cash place=treasury")
        books.buy("supply", 2, "water", 3, 300)
        page = self.flows(books, RULES)
        self.assertEqual([row["id"] for row in of(page["origins"], unit="cr")], ["cr,bought,stock,water,aurora,store,vega"])
        self.assertEqual(self.credits(page), {("held", "cash"): 1200, ("held", "stock"): 300})

    def test_what_leaves_a_shelf_is_shared_over_its_origins_and_nothing_is_lost_in_rounding(self):
        books = Desk()
        for name, cost in (("kestrel", 100), ("vega", 101), ("guest", 99)):
            books.buy(f"from-{name}", 1, "water", 10, cost, party=name)
        books.sell("sold", 2, "water", 10, 100, 150)
        page = self.flows(books, RULES)
        shares = {name: self.origin(page, f"cr,bought,stock,water,aurora,store,{name}") for name in ("guest", "kestrel", "vega")}
        self.assertEqual({name: (row["sold", "cost-of-sales"], row["held", "stock"]) for name, row in shares.items()}, {"guest": (33, 66), "kestrel": (33, 67), "vega": (34, 67)})

    def test_goods_set_aside_stay_in_the_pool_of_their_place(self):
        def sold(own, lot, cost):
            books = Desk(100000)
            books.buy("cheap", 1, "plate", 10, 5000, party="kestrel")
            books.aside("aside", 2, "plate", 10, "set-1", own)
            books.buy("dear", 3, "plate", 10, 15000)
            books.add("sold", 4, "sell", "place=aurora purpose=store party=guest", f"""
                cr 8000 revenue:goods item=plate > asset:cash place=treasury
                cr {cost} asset:stock item=plate lot={lot if own else "-"} > expense:goods item=plate allocated
                item:plate 10 {"held:free" if lot == "-" else "held:reserved"} lot={lot} > out:sold""")
            page = self.flows(books, RULES)
            parts = [[self.origin(page, f"{key},plate,aurora,store,{party}") for party in ("kestrel", "vega")] for key in ("cr,bought,stock", "item:plate,bought,free")]
            return int(self.purpose(page, "store")["result"]), [part.get(("sold", "cost-of-sales"), 0) for part in parts[0]], [part.get(("sold", "sold"), 0) for part in parts[1]]

        self.assertEqual([sold(0, lot, 10000) for lot in ("-", "set-1")], [(8000 - 10000, [2500, 7500], [5, 5])] * 2)
        self.assertEqual(sold(5000, "set-1", 5000), (8000 - 5000, [5000, 0], [10, 0]))
        self.assertEqual(sold(5000, "-", 15000), (8000 - 15000, [0, 15000], [0, 10]))

    def test_what_a_pool_does_not_know_and_the_hours_in_it_reach_what_is_set_aside_too(self):
        for home in ("held:free lot=-", "held:reserved"):
            books = Desk(100000)
            books.buy("bought", 1, "ore", 10, 5000)
            books.add("gift", 2, "gain", "place=aurora purpose=store lot=set-1 party=kestrel", f"item:ore 10 in:given > held:reserved\nunpriced:ore 10 in:given > {home}")
            books.add("dig", 3, "work", "place=quarry purpose=shop lot=run-1 actor=pilot-1", f"ms {8 * HOURS} time:available > time:work")
            books.add("land", 3, "yield", "place=aurora purpose=shop lot=run-1", "item:ore 20 in:mined > held:free lot=-")
            books.sell("sold", 4, "ore", 20, 2500, 8000)
            store = self.purpose(self.flows(books, RULES), "store")
            self.assertEqual((amounts(store["unpriced"], "unit", "nature"), store["fullMs"]), ({("item:ore", "received"): 5}, str(4 * HOURS)))

    def test_a_refund_takes_its_own_purchase_first(self):
        books = Desk()
        books.buy("cheap", 1, "fuel", 100, 100, party="kestrel")
        books.buy("dear", 1, "fuel", 100, 300)
        books.add("back", 2, "refund", "place=aurora purpose=store party=vega", """
            cr 200 asset:stock item=fuel > asset:cash place=treasury allocated
            item:fuel 100 held:free > in:bought""")
        page = self.flows(books, RULES)
        self.assertEqual(self.origin(page, "cr,bought,stock,fuel,aurora,store,vega"), {("returned", "cash"): 200, ("held", "stock"): 100})
        self.assertEqual(self.origin(page, "cr,bought,stock,fuel,aurora,store,kestrel"), {("held", "stock"): 100})
        self.assertEqual(self.origin(page, "item:fuel,bought,free,fuel,aurora,store,vega"), {("returned", "bought"): 100})

    def test_a_trace_after_a_refund_says_what_the_report_says(self):
        books = Desk()
        books.buy("cheap", 1, "fuel", 100, 100, party="kestrel")
        books.buy("dear", 1, "fuel", 100, 300)
        books.add("back", 2, "refund", "place=aurora purpose=store party=vega", """
            cr 200 asset:stock item=fuel > asset:cash place=treasury allocated
            item:fuel 100 held:free > in:bought""")
        books.sell("sold", 3, "fuel", 100, 200, 350)
        ends = lambda name: amounts(of(self.trace(books, RULES, "--trace", name)["forward"]["ends"], unit="cr"), "end")
        self.assertEqual((ends("cheap"), ends("dear")), ({"sold": 100}, {"returned": 200, "sold": 100}))
        came = lambda *asked: amounts(of(self.trace(books, RULES, *asked)["backward"]["origins"], unit="cr"), "id")
        vega, kestrel = (f"cr,bought,stock,fuel,aurora,store,{party}" for party in ("vega", "kestrel"))
        self.assertEqual([came("--end", "sold"), came("--trace", "sold")], [{kestrel: 100, vega: 100}, {kestrel: 100, vega: 100, "cr,earned,sales,fuel,aurora,store,guest": 350}])
        self.assertEqual(came("--end", "returned"), {vega: 200})

    def test_what_comes_back_from_an_end_is_taken_off_where_it_came_from(self):
        books = Desk()
        books.buy("early", 1, "fuel", 200, 200)
        for name, hour, amount in (("burnt-before", 2, 100), ("burnt", 31, 50)):
            books.add(name, hour, "use", "place=aurora purpose=shop", f"""
                cr {amount} asset:stock item=fuel > expense:supplies item=fuel allocated
                item:fuel {amount} held:free > out:used""")
            if hour == 2:
                books.buy("late", 30, "fuel", 100, 100, party="kestrel")
        books.add("unburnt", 32, "use", "place=aurora purpose=shop", """
            cr 20 expense:supplies item=fuel > asset:stock item=fuel allocated
            item:fuel 20 out:used > held:free""")
        rules = {**RULES, "period": {**RULES["period"], "fromMs": str(24 * HOURS)}}
        page = self.flows(books, rules)
        vega, kestrel = (f"cr,bought,stock,fuel,aurora,store,{party}" for party in ("vega", "kestrel"))
        self.assertEqual([self.origin(page, key)["used", "supplies"] for key in (vega, kestrel)], [8, 22])
        self.assertEqual([row["entries"] for row in of(self.trace(books, rules, "--end", "used")["backward"]["origins"], unit="cr")], [["late"], ["early", "burnt", "unburnt"]])
        self.assertEqual(amounts(of(self.trace(books, rules, "--end", "used")["backward"]["origins"], unit="cr"), "id"), {vega: 8, kestrel: 22})

    def test_more_sold_than_was_there_is_an_overdraft_that_the_next_purchase_fills(self):
        books = Desk()
        books.buy("first", 1, "water", 6, 600)
        books.sell("sold", 2, "water", 10, 1000, 1500)
        books.buy("second", 3, "water", 5, 500, party="kestrel")
        page = self.flows(books, RULES)
        self.assertEqual(self.origin(page, "item:water,overdrawn,free,water,aurora,store,"), {("sold", "sold"): 4})
        self.assertEqual(self.origin(page, "item:water,bought,free,water,aurora,store,kestrel"), {("overdrawn", "free"): 4, ("held", "free"): 1})
        self.assertEqual(self.origin(page, "cr,bought,stock,water,aurora,store,kestrel"), {("overdrawn", "stock"): 400, ("held", "stock"): 100})
        [short] = of(page["findings"], kind="below-zero")
        self.assertEqual([short[key] for key in ("unit", "amount", "native", "entries")], ["cr", "400", {"unit": "item:water", "amount": "4"}, ["sold"]])

    def test_within_one_moment_goods_arrive_before_they_leave(self):
        books = Desk()
        books.sell("a-sold", 2, "plates", 5, 500, 900)
        books.carry("b-carried", 2, "plates", 5, 500, "foundry", "aurora")
        books.buy("c-bought", 2, "plates", 5, 500, "foundry")
        page = self.flows(books, RULES)
        self.assertEqual(self.origin(page, "cr,bought,stock,plates,foundry,store,vega"), {("sold", "cost-of-sales"): 500})
        self.assertEqual([row["origin"]["nature"] for row in page["origins"]], ["bought", "bought"])

    def test_a_circle_within_one_moment_starts_where_the_goods_are(self):
        for emptied in (False, True):
            books = Desk()
            if emptied:
                books.buy("gone", 1, "ore", 10, 100, "foundry")
                books.sell("sold", 1, "ore", 10, 100, 150, "foundry")
            books.buy("supply", 1, "ore", 10, 100, "quarry")
            books.carry("a-back", 2, "ore", 10, 100, "foundry", "quarry")
            books.carry("b-there", 2, "ore", 10, 100, "quarry", "foundry")
            page = self.flows(books, RULES)
            self.assertEqual([(row["id"], self.origin(page, row["id"])) for row in page["origins"] if "foundry" not in row["id"]], [("cr,bought,stock,ore,quarry,store,vega", {("held", "stock"): 100}),
                ("item:ore,bought,free,ore,quarry,store,vega", {("held", "free"): 10})])
            self.assertEqual(of(page["findings"], kind="below-zero"), [])

    def test_a_circle_with_nothing_in_it_overdraws_only_once(self):
        books = Desk()
        books.add("a-there", 2, "move", "purpose=store", "item:ore 10 held:free place=quarry > held:free place=foundry")
        books.add("b-back", 2, "move", "purpose=store", "item:ore 10 held:free place=foundry > held:free place=quarry")
        page = self.flows(books, RULES)
        self.assertEqual([(row["origin"]["nature"], row["amount"], amounts(row["ends"], "end")) for row in page["origins"]], [("overdrawn", "10", {"overdrawn": 10})])

    def test_in_a_circle_of_three_only_the_first_one_overdraws(self):
        books = Desk()
        for name, source, target in (("a", "quarry", "foundry"), ("b", "aurora", "quarry"), ("c", "foundry", "aurora")):
            books.add(name, 2, "move", "purpose=store", f"item:ore 10 held:free place={source} > held:free place={target}")
        page = self.flows(books, RULES)
        self.assertEqual([(row["origin"]["nature"], row["origin"]["place"], row["amount"], row["entries"]) for row in page["origins"]], [("overdrawn", "quarry", "10", ["a"])])

    def test_who_only_waits_for_a_circle_comes_after_it(self):
        books = Desk()
        books.buy("here", 1, "ore", 10, 100, "quarry", party="vega")
        books.buy("there", 1, "ore", 10, 100, "foundry", party="kestrel")
        books.carry("b-back", 2, "ore", 10, 100, "foundry", "quarry")
        books.carry("c-out", 2, "ore", 10, 100, "quarry", "foundry")
        books.sell("a-sold", 2, "ore", 10, 100, 150, "quarry")
        page = self.flows(books, RULES)
        sold = {row["origin"]["party"]: amounts(row["ends"], "end") for row in page["origins"] if row["unit"] == "item:ore"}
        self.assertEqual(sold, {"vega": {"sold": 5, "held": 5}, "kestrel": {"sold": 5, "held": 5}})

    def test_a_corrected_purchase_counts_once_under_the_last_name_a_person_gave_it(self):
        books = Desk()
        books.buy("supply", 1, "water", 5, 500)
        fix = "cr 50 asset:stock item=water place=aurora > asset:cash place=treasury"
        books.add("supply-fixed", 1, "buy", "purpose=store party=vega", fix, known=3, corrects="supply")
        for later in (False, True):
            if later:
                books.add("supply-fixed/r3", 1, "buy", "purpose=store party=vega", "cr 10 asset:stock item=water place=aurora > asset:cash place=treasury", known=4, corrects="supply-fixed")
            page = self.flows(books, RULES)
            [row] = of(page["origins"], unit="cr")
            self.assertEqual((row["id"], row["amount"], row["entries"]), ("cr,bought,stock,water,aurora,store,vega", "440" if later else "450", ["supply-fixed"]))
            self.assertEqual((page["entries"], page["corrections"]), ("3", "2") if later else ("2", "1"))

    def test_an_entry_without_a_time_is_left_out_named_and_weighed(self):
        books = Desk()
        books.add("berth", 1, "earn", "place=aurora purpose=store party=guest", "cr 200 revenue:service > asset:cash place=treasury")
        books.add("bill", None, "spend", "place=aurora purpose=store party=kestrel", "cr 55 asset:cash place=treasury > expense:upkeep", known=5)
        page = self.flows(books, RULES)
        self.assertEqual((page["entries"], page["undated"]), ("1", {"count": "1", "entries": ["bill"]}))
        row = self.purpose(page, "store")
        self.assertEqual((row["result"], row["range"]["low"], row["range"]["high"], self.judged(page, "store")), ("200", "145", "200", ("pays", "revenue-covers-cost")))
        self.assertEqual(self.found(page), [("no-time", None, "cr", "55")])

    def test_goods_kept_for_others_never_count_as_ours(self):
        books = Desk()
        books.add("stored", 1, "store", "place=aurora lot=box-1 party=guest", "item:oxygen 5 custody:owner > held:custody")
        books.add("handed", 2, "store", "place=aurora lot=box-1 party=guest", "item:oxygen 3 held:custody > custody:owner")
        page = self.flows(books, RULES)
        self.assertEqual(of(page["ends"], unit="item:oxygen"), [])
        self.assertEqual([row["closing"] for row in page["nodes"] if row["account"] == "custody:owner"], ["2"])

    def test_money_nobody_can_explain_stays_apart_until_someone_explains_it(self):
        books = Desk()
        books.add("gift", 1, "gap", "place=aurora purpose=store", "cr 200 equity:unidentified > asset:cash place=treasury")
        books.add("known", 3, "explain", "place=aurora purpose=store party=guest", "cr 150 revenue:service > equity:unidentified clears=gift:0")
        page = self.flows(books, RULES)
        self.assertEqual(amounts(of(page["sources"], unit="cr"), "nature"), {"opening": 1000, "earned": 150, "unexplained": 50})
        row = self.purpose(page, "store")
        self.assertEqual((row["result"], row["range"]["low"], row["range"]["high"]), ("150", "150", "200"))
        self.assertEqual([(line["nature"], line["way"], line["amount"]) for line in row["unexplained"]], [("unidentified", "in", "50")])
        self.assertEqual(self.found(page), [("unexplained", "store", "cr", "50")])

    def test_hours_travel_with_the_goods_they_made_and_late_hours_stay(self):
        books = Desk()
        mine = "place=quarry purpose=shop lot=run-1"
        books.add("dig", 1, "work", f"{mine} actor=pilot-1", f"ms {HOURS} time:available > time:work")
        books.add("land", 1, "yield", mine, "item:ore 10 in:mined > held:free lot=-")
        books.add("rest", 2, "work", f"{mine} actor=pilot-1", f"ms {HOURS // 2} time:available > time:work")
        books.add("sold", 3, "sell", "place=quarry purpose=store party=vega", "cr 90 revenue:goods item=ore > asset:cash place=treasury\nitem:ore 10 held:free > out:sold")
        page = self.flows(books, RULES)
        self.assertEqual({name: self.purpose(page, name)["fullMs"] for name in ("shop", "store")}, {"shop": str(HOURS // 2), "store": str(HOURS)})
        self.assertEqual({name: self.purpose(page, name)["ownMs"] for name in ("shop", "store")}, {"shop": str(HOURS * 3 // 2), "store": "0"})

    def yard(self):
        return [purpose("store", None, "earn"), purpose("mine", None, "make"), purpose("haul", None, "move"), purpose("dock", None, "build"), purpose("watch", None, "defend")]

    def shift(self, books, name, hour, work, hours):
        books.add(name, hour, "work", f"purpose={work} actor=pilot-1", f"ms {hours * HOURS} time:available > time:work")

    def hours(self, books, start=0, stop=168):
        page = self.flows(books, policy(self.yard(), start=start, stop=stop))
        return {row["id"]: int(row["fullMs"]) / HOURS for row in page["purposes"] if int(row["ownMs"]) or int(row["fullMs"])}

    def take(self, books, name, hour, item, units, how="store", way="out:sold"):
        books.add(name, hour, "sell", f"place=quarry purpose={how} party=vega", f"cr 90 revenue:goods item={item} > asset:cash place=treasury\nitem:{item} {units} held:free > {way}")

    def test_hours_that_name_no_job_are_shared_over_all_that_the_work_made(self):
        books = Desk()
        for day, (units, hours) in enumerate(((30, 3), (10, 1))):
            books.add(f"dig-{day}", 24 * day + 5, "yield", f"place=quarry purpose=mine lot=run-{day}", f"item:ore {units} in:mined > held:free lot=-")
            self.shift(books, f"shift-{day}", 24 * day + 20, "mine", hours)
        self.take(books, "sold", 6, "ore", 20)
        self.shift(books, "stall", 21, "store", 1)
        self.assertEqual(self.hours(books), {"mine": 0, "store": 2 + 1})

    def test_such_hours_are_shared_within_the_period_of_the_report(self):
        books = Desk()
        for day, hours in enumerate((10, 5)):
            books.add(f"dig-{day}", 24 * day + 5, "yield", "place=quarry purpose=mine", "item:ore 10 in:mined > held:free")
            self.shift(books, f"shift-{day}", 24 * day + 20, "mine", hours)
        self.take(books, "sold", 26, "ore", 10)
        self.shift(books, "idle-dig", 60, "mine", 2)
        self.assertEqual(self.hours(books, 24, 48), {"mine": 0, "store": 10})
        self.assertEqual(self.hours(books, 0, 48), {"mine": 0, "store": 15 / 2})
        self.assertEqual(self.hours(books, 48, 72), {"mine": 2})

    def test_such_hours_follow_the_cost_of_what_was_brought_and_not_what_came_back(self):
        books = Desk()
        for item, cost in (("ore", 300), ("water", 100)):
            books.buy(f"buy-{item}", 1, item, 5, cost)
            books.add(f"ship-{item}", 4, "move", "purpose=haul", f"cr {cost} asset:stock item={item} place=aurora > asset:stock item={item} place=quarry allocated\nitem:{item} 5 held:free place=aurora > held:free place=quarry")
        books.buy("buy-ice", 1, "ice", 5, 800)
        books.add("ice-leaves", 5, "begin", "purpose=haul lot=trip-1", "item:ice 5 held:free lot=- place=aurora > held:transit place=-")
        books.add("ice-returns", 9, "yield", "purpose=haul lot=trip-1", "item:ice 5 held:transit place=- > held:free lot=- place=aurora")
        self.shift(books, "flights", 20, "haul", 4)
        self.take(books, "sold", 30, "ore", 5)
        self.take(books, "drunk", 30, "water", 5, "watch", "out:used")
        self.assertEqual(self.hours(books), {"haul": 0, "store": 3, "watch": 1})

    def test_a_guard_who_finds_a_plate_keeps_the_hours_of_the_watch(self):
        books = Desk()
        books.add("wreck", 5, "yield", "place=quarry purpose=watch", "item:plates 1 in:looted > held:free")
        self.shift(books, "patrol", 20, "watch", 9)
        self.take(books, "sold", 30, "plates", 1)
        self.assertEqual(self.hours(books), {"watch": 9})

    def test_the_hours_of_builders_go_into_what_they_built(self):
        books = Desk()
        books.add("pay", 1, "spend", "purpose=dock lot=dock-1", "cr 800 asset:cash place=treasury lot=- > asset:plant:building:labor")
        books.add("ready", 8, "yield", "purpose=dock lot=dock-1", "cr 800 asset:plant:building:labor > asset:plant")
        self.shift(books, "shift", 20, "dock", 6)
        books.add("raid", 30, "lose", "purpose=watch lot=dock-1", "cr 200 asset:plant > expense:loss:raid")
        self.assertEqual(self.hours(books), {"dock": 0, "watch": 1.5})

    def test_a_thing_that_goes_into_service_shows_its_cost_its_hours_and_what_it_rests_on(self):
        books = Desk(3000)
        books.buy("panels", 1, "panel", 4, 600)
        books.add("wreck", 1, "gain", "place=aurora purpose=watch", "item:scrap 3 in:salvaged > held:free")
        dock = "place=aurora purpose=dock lot=dock-1"
        books.add("start", 2, "begin", dock, """
            cr 600 asset:stock item=panel lot=- > asset:plant:building allocated
            item:panel 4 held:free lot=- > out:spent
            cr 400 asset:cash place=treasury lot=- > asset:plant:building:fee""")
        books.add("toil", 3, "work", f"{dock} actor=pilot-1", f"ms {2 * HOURS} time:available > time:work")
        for hour, thing, more in ((4, "tank", ""), (5, "shed", "item:scrap 3 held:free lot=- > out:spent")):
            books.add(f"{thing}-ready", hour, "yield", dock, f"""{more}
                item:{thing} 1 in:made lot={thing} > held:service lot={thing}
                cr 300 asset:plant:building > asset:plant item={thing} lot={thing}
                cr 200 asset:plant:building:fee > asset:plant item={thing} lot={thing}""")
        self.shift(books, "shift", 20, "dock", 6)
        books.add("hull", 30, "buy", "place=aurora purpose=store party=vega", "cr 900 asset:cash place=treasury > asset:plant item=hull lot=hull-1\nitem:hull 1 in:bought lot=hull-1 > held:service lot=hull-1")
        page = self.flows(books, policy(self.yard()))
        rows = {row["item"]: row for name in ("dock", "store") for row in self.purpose(page, name)["made"]}
        self.assertEqual({item: (row["cost"], int(row["timeMs"]) / HOURS, row["restsOn"], row["perUnit"]["cost"]) for item, row in rows.items()}, {
            "panel": ("600", 0, [], "150"), "tank": ("500", 1 + 3, [], "500"), "shed": ("500", 1 + 3, [{"unit": "item:scrap", "amount": "3"}], None), "hull": ("900", 0, [], "900")})

    def test_a_swap_and_a_conversion_in_one_entry_hand_their_cost_on(self):
        books = Desk()
        books.buy("buy-ore", 1, "ore", 10, 500)
        books.add("swap", 2, "buy", "place=aurora purpose=store party=vega", """
            cr 200 asset:stock item=ore > asset:stock item=water allocated
            item:ore 4 held:free > out:sold
            item:water 5 in:bought > held:free""")
        books.add("melt", 3, "yield", "place=aurora purpose=store", """
            cr 300 asset:stock item=ore > asset:stock item=plates allocated
            item:ore 6 held:free > out:spent
            item:plates 2 in:made > held:free""")
        page = self.flows(books, RULES)
        self.assertEqual({row["item"]: (row["cost"], row["unpriced"], row["perUnit"]["cost"]) for row in self.purpose(page, "store")["made"]},
            {"ore": ("500", "0", "50"), "water": ("200", "0", "40"), "plates": ("300", "0", "150")})

    def test_part_of_a_job_takes_the_same_part_of_its_hours(self):
        books = Desk()
        make = "place=foundry purpose=shop lot=job-1"
        books.add("pay", 1, "spend", make, "cr 1000 asset:cash place=treasury lot=- > asset:wip:labor")
        books.add("toil", 1, "work", f"{make} actor=pilot-1", "ms 10000 time:available > time:work")
        books.add("some", 2, "yield", make, "cr 400 asset:wip:labor > asset:stock item=plates lot=- allocated\nitem:plates 4 in:made > held:free lot=-")
        books.sell("sold", 3, "plates", 4, 400, 700, "foundry")
        page = self.flows(books, RULES)
        self.assertEqual({name: self.purpose(page, name)["fullMs"] for name in ("shop", "store")}, {"shop": "0", "store": "4000"})
        self.assertEqual(self.credits(page), {("held", "cash"): 700, ("held", "work-in-progress"): 600, ("sold", "cost-of-sales"): 400})

    def test_origins_beyond_the_bound_are_merged_and_still_add_up(self):
        books = Desk(5000)
        for number, cost in enumerate((500, 40, 300, 20, 10)):
            books.buy(f"buy-{number}", 1, ("water", "ore", "fuel", "ice", "scrap")[number], 1, cost)
        page = self.flows(books, RULES, "--apart", "2")
        rows = of(page["origins"], unit="cr")
        self.assertEqual([(row["origin"]["item"], row["amount"], row.get("merged")) for row in rows], [("water", "500", None), ("fuel", "300", None), (None, "70", "3")])
        self.assertEqual(page["detail"]["origins"], "10")

    def test_a_row_for_many_origins_says_how_many_and_keeps_apart_what_nobody_can_explain(self):
        books = Desk(5000)
        for name, cost in (("water", 500), ("fuel", 300), ("ore", 20)):
            books.add(f"odd-{name}", 1, "gap", "place=aurora purpose=store", f"cr {cost} equity:unidentified > asset:stock item={name} lot=-\nitem:{name} 1 in:found > held:free lot=-")
        for name, cost in (("ice", 40), ("scrap", 30), ("plates", 25)):
            books.sell(f"sold-{name}", 2, name, 1, cost, 60)
        for most, rows in (("all", [("overdrawn", "ice", "40", None), ("overdrawn", "plates", "25", None), ("overdrawn", "scrap", "30", None),
                    ("unexplained", "fuel", "300", None), ("unexplained", "ore", "20", None), ("unexplained", "water", "500", None)]),
                ("1", [("overdrawn", None, "55", "2"), ("overdrawn", "ice", "40", None), ("unexplained", None, "320", "2"), ("unexplained", "water", "500", None)])):
            page = self.flows(books, RULES, "--apart", most)
            told = [(row["origin"]["nature"], row["origin"]["item"], row["amount"], row.get("merged")) for row in of(page["origins"], unit="cr")]
            self.assertEqual(sorted(told, key=lambda row: (row[0], row[1] or "")), rows)
            self.assertEqual(page["detail"]["origins"], "12")
        rest = "cr,unexplained,,,,store,"
        self.assertEqual([(row["id"], row["amount"], row["merged"]) for row in self.trace(books, RULES, "--apart", "1", "--end", "held", "--purpose", "store")["backward"]["origins"]
            if row["id"] == rest], [(rest, "320", "2")])


def order(holds, level, own=True):
    lot, cost = ("", f"cr {2000 + holds} asset:stock item=water lot=- > asset:stock item=water allocated") if own else (" lot=-", "")
    journal = Journal()
    journal.add("open", 0, "open", "", f"""
        {OPENING}
        cr {2000 + holds} equity:opening > asset:stock place=aurora item=water
        item:water {(2000 + holds) // 100} in:opening place=aurora > held:free place=aurora
        cr 2500 equity:opening > asset:stock place=aurora item=fuel
        item:fuel 25 in:opening place=aurora > held:free place=aurora""")
    journal.add("aside", 1, "begin", "place=aurora lot=set-1 purpose=trade", f"""
        count 1 memo:contra > memo:open:reserve agreed
        item:water {(2000 + holds) // 100} held:free lot=- > held:reserved
        {cost}""")
    journal.add("burn", 2, "use", "place=aurora purpose=trade", """
        cr 2500 asset:stock item=fuel > expense:fuel item=fuel allocated
        item:fuel 25 held:free > out:used""")
    journal.add("sold", 3, "sell", "place=aurora lot=set-1 purpose=trade party=vega", f"""
        cr 3000 revenue:goods item=water > asset:cash place=treasury
        cr 2000 asset:stock item=water{lot} > expense:goods item=water allocated
        item:water 20 held:reserved > out:sold""")
    return journal, policy([purpose("trade", None, "earn", level)])


def deal(kind, bid, ask=None):
    asks = [("water", "aurora", "ask", ask, 4, 2)] if ask else []
    journal = Journal()
    journal.add("open", 0, "open", "", f"""
        {OPENING}
        cr 4000 equity:opening > asset:stock place=aurora item=water
        item:water 4 in:opening place=aurora > held:free place=aurora""")
    journal.add("sold", 3, "sell", "place=aurora purpose=trade party=pal", """
        cr 6000 revenue:goods item=water > asset:cash place=treasury
        cr 4000 asset:stock item=water > expense:goods item=water allocated
        item:water 4 held:free > out:sold""")
    return journal, policy([purpose("trade", None, "earn")], quotes=asks + [("water", "aurora", "bid", bid, 4, 3)] * (bid is not None), parties=[("pal", kind)])


def bargain(ask):
    journal = Journal()
    journal.add("open", 0, "open", "", OPENING)
    journal.add("bought", 1, "buy", "place=aurora purpose=stock-up party=pal", """
        cr 2000 asset:cash place=treasury > asset:stock item=water
        item:water 4 in:bought > held:free""")
    journal.add("sold", 3, "sell", "place=aurora purpose=trade party=vega", """
        cr 3000 revenue:goods item=water > asset:cash place=treasury
        cr 1500 asset:stock item=water > expense:goods item=water allocated
        item:water 3 held:free > out:sold""")
    return journal, policy([purpose("trade", None, "earn"), purpose("stock-up", None, "support")], quotes=[("water", "aurora", "ask", ask, 4, 1)] if ask else [], parties=[("pal", "related")])


def gift(ask=None):
    journal = Journal()
    journal.add("open", 0, "open", "", OPENING)
    journal.add("gift", 1, "gain", "place=aurora purpose=ore-run party=pal", "item:fuel 100 in:given > held:free")
    journal.add("burn", 2, "use", "place=aurora purpose=ore-run lot=run-1", "item:fuel 100 held:free lot=- > out:used")
    journal.add("hours", 5, "work", "place=quarry purpose=ore-run lot=run-1 actor=pilot-1", f"ms {3 * HOURS} time:available > time:work")
    journal.add("land", 5, "yield", "place=aurora purpose=ore-run lot=run-1", "item:ore 50 in:mined > held:free lot=-")
    journal.add("sold", 9, "sell", "place=aurora purpose=ore-run party=vega", """
        cr 900 revenue:goods item=ore > asset:cash place=treasury
        item:ore 30 held:free > out:sold""")
    return journal, policy([purpose("ore-run", None, "earn")], quotes=[] if ask is None else [("fuel", "aurora", "ask", ask, 100, 160)])


def crates(upkeep, level="standing", sale=True):
    journal = Journal()
    journal.add("open", 0, "open", "", f"{OPENING}\nitem:crate 10 in:opening place=aurora > held:free place=aurora")
    journal.add("taken", 1, "gain", "place=aurora purpose=trade", "item:lamp 10 in:salvaged > held:free")
    journal.add("rent", 1, "spend", "place=aurora purpose=trade party=kestrel", f"cr {upkeep} asset:cash place=treasury > expense:upkeep")
    if sale:
        journal.add("sold", 3, "sell", "place=aurora purpose=trade party=vega", "cr 2000 revenue:goods item=lamp > asset:cash place=treasury\nitem:lamp 10 held:free > out:sold")
    else:
        journal.add("used", 3, "use", "place=aurora purpose=trade", "item:lamp 10 held:free > out:used")
        journal.add("bought", 4, "buy", "place=aurora purpose=trade party=vega", "cr 700 asset:cash place=treasury > asset:stock item=wire\nitem:wire 7 in:bought > held:free")
    return journal, policy([purpose("trade", None, "earn", level)])


def ship(journal, name, hour, cost, price, party, lot="ship-9", into="asset:cash place=treasury", back=False):
    left = [f"cr {min(cost, price)} asset:plant item=hauler lot={lot} > {into} allocated"]
    if price > cost:
        left.append(f"cr {price - cost} revenue:gain item=hauler lot={lot} > {into}")
    if price < cost:
        left.append(f"cr {cost - price} asset:plant item=hauler lot={lot} > expense:impairment:disposal item=hauler lot={lot} allocated")
    left.append(f"item:hauler 1 held:service lot={lot} > out:sold")
    turned = [f"{' '.join(line.split()[:2])} {line.split(' > ')[1].replace(' allocated', '')} > {' '.join(line.split(' > ')[0].split()[2:])}" for line in left]
    journal.add(name, hour, "return" if back else "sell", f"place=aurora purpose=trade party={party}", "\n".join(turned if back else left))


def yard(price, *offers, kind="independent", into="asset:cash place=treasury"):
    journal = Journal()
    journal.add("open", 0, "open", "", f"""
        {OPENING}
        cr 80000 equity:opening > asset:stock place=aurora item=plate
        item:plate 10 in:opening place=aurora > held:free place=aurora""")
    journal.add("frame", 24, "use", "place=aurora purpose=trade lot=hull-1", """
        cr 80000 asset:stock item=plate lot=- > asset:wip:goods allocated
        item:plate 10 held:free lot=- > out:spent""")
    journal.add("weld", 48, "work", "place=aurora purpose=trade lot=hull-1 actor=pilot-1", f"ms {10 * HOURS} time:available > time:work")
    journal.add("launch", 72, "yield", "place=aurora purpose=trade lot=hull-1", """
        cr 80000 asset:wip:goods > asset:plant item=hauler lot=ship-9 allocated
        item:hauler 1 in:made > held:service lot=ship-9""")
    ship(journal, "sold", 120, 80000, price, "pal", into=into)
    return journal, policy([purpose("trade", None, "earn")], quotes=[("hauler", "aurora", "bid", bid, 1, 120) for bid in offers], parties=[("pal", kind)])


def belated(*weeks, now=(10000, 8000), wait=48, unit="cr"):
    books = Desk(100000)
    ways = {"cr": ("asset:cash place=treasury > expense:upkeep", "revenue:service > asset:cash place=treasury"), "metric:crates": ("outcome:achieved > outcome:measured", "outcome:measured > outcome:achieved")}
    for week, amount in enumerate(weeks, 1):
        if amount:
            books.add(f"late-{week}", 168 * week - 10, "spend", "place=aurora purpose=trade party=guest", f"{unit} {abs(amount)} {ways[unit][amount > 0]}", known=168 * week + wait)
    for name, hour, amount, way in (("guests", 600, now[0], ways["cr"][1]), ("rent", 610, now[1], ways["cr"][0])):
        if amount:
            books.add(name, hour, "earn", "place=aurora purpose=trade party=guest", f"cr {amount} {way}")
    return books, policy([purpose("trade", None, "earn")], start=504, stop=672, known=696)


def bill(*later, kind="related", other=10000, bid=None, into="asset:receivable lot=bill-1", hour=3, stop=48, known=None, **rest):
    journal = Journal()
    journal.add("open", 0, "open", "", f"""
        {OPENING}
        cr 16000 equity:opening > asset:stock place=aurora item=plate
        item:plate 20 in:opening place=aurora > held:free place=aurora""")
    journal.add("sold", hour, "sell", "place=aurora purpose=trade party=pal", f"""
        cr 20000 revenue:goods item=plate > {into}
        cr 8000 asset:stock item=plate > expense:goods item=plate allocated
        item:plate 10 held:free > out:sold""", known=4 if hour is None else None, **rest)
    if other:
        journal.add("guest", 4, "earn", "place=aurora purpose=trade party=vega", f"cr {other} revenue:service > asset:cash place=treasury")
    for name, when, work, moves in later:
        journal.add(name, when, "collect", f"place=aurora purpose={work} party=pal", moves)
    quotes = [("plate", "aurora", "bid", bid, 10, 3)] if bid else []
    return journal, policy([purpose("shop", None, "support"), purpose("trade", "shop", "earn"), purpose("office", "shop", "support")], stop=stop, known=known, quotes=quotes, parties=[("pal", kind)])


class Verdicts(Case):
    def judge(self, made, name="trade", *findings):
        page = self.flows(*made)
        row = self.purpose(page, name)
        self.assertEqual([found["kind"] for found in page["findings"] if found["purpose"] == name], list(findings))
        return row["verdict"], row["because"], int(row["result"]), row["range"]["low"] and int(row["range"]["low"])

    def test_what_an_order_still_holds_can_close_the_gap(self):
        for own in (True, False):
            self.assertEqual(self.judge(order(4000, "order", own)), ("unfinished", "value-still-held", -1500, -1500))
            self.assertEqual(self.judge(order(2000, "order", own), "trade", "route-loss"), ("costs", "cost-exceeds-revenue", -1500, -1500))
        self.assertEqual(self.judge(order(4000, "standing"), "trade", "route-loss"), ("costs", "cost-exceeds-revenue", -1500, -1500))

    def test_work_without_an_end_runs_for_thirty_days(self):
        for level, stop, wanted in (("order", 721, "unfinished"), ("order", 722, "costs"), ("project", 722, "costs"), ("initiative", 721, "costs"), ("standing", 721, "costs")):
            journal, rules = order(4000, level)
            row = self.purpose(self.flows(journal, {**rules, "period": policy([], stop=stop)["period"]}), "trade")
            self.assertEqual((row["verdict"], row["endsMs"]), (wanted, str(721 * HOURS) if level in ("order", "project") else None), (level, stop))

    def test_a_sale_to_a_friend_or_a_stranger_is_tried_at_the_independent_price(self):
        for kind, doubt, told in (("related", "friend-price", ["friend-price"]), ("unknown", "unknown-party", [])):
            self.assertEqual(self.judge(deal(kind, 875), "trade", *told), ("unknown", doubt, 2000, -500))
            self.assertEqual(self.judge(deal(kind, 1100)), ("pays", "revenue-covers-cost", 2000, 400))
            self.assertEqual(self.judge(deal(kind, None), "trade", *told), ("unknown", doubt, 2000, -4000))
        self.assertEqual(self.judge(deal("independent", None)), ("pays", "revenue-covers-cost", 2000, 2000))

    def credit(self, kind, *later, stop=48, known=None):
        journal, rules = deal(kind, 1100)
        journal.rows[1]["moves"][0]["to"].update({"account": "asset:receivable", "place": None, "lot": "bill-1"})
        for name, hour, move in later:
            journal.add(name, hour, "collect", "place=aurora purpose=trade party=pal", move)
        return journal, {**rules, "period": policy([], stop=stop, known=known)["period"]}

    def paid(self, amount, hour, lot="bill-1"):
        return f"paid-{hour}", hour, f"cr {amount} asset:receivable lot={lot} > asset:cash place=treasury"

    def test_a_bid_that_only_hopes_for_a_bargain_is_no_price(self):
        self.assertEqual(self.judge(deal("related", 1100, 2200)), ("pays", "revenue-covers-cost", 6000 - 4000, 4 * 1100 - 4000))
        self.assertEqual(self.judge(deal("related", 1100, 2201), "trade", "friend-price"), ("unknown", "friend-price", 6000 - 4000, 0 - 4000))

    def test_receipts_that_come_late_every_week_can_still_turn_this_one(self):
        self.assertEqual(self.judge(belated(-2500, -3000, -2800)), ("unknown", "late-receipts", 2000, 2000 - 2800))
        page = self.flows(*belated(-2500, -3000, -2800))
        [gap], [asked] = self.purpose(page, "trade")["range"]["gaps"], page["findings"]
        self.assertEqual(gap, {"what": "late-receipts", "low": "-2800", "high": "0", "count": "1", "entries": ["late-3"]})
        self.assertEqual({key: asked[key] for key in ("kind", "amount", "share", "entries", "unjudged")},
            {"kind": "late-receipts", "amount": "2800", "share": {"of": "sales-and-costs", "amount": "18000"}, "entries": ["late-3"], "unjudged": ["trade"]})
        for weeks, low in (((-2500, -3000, -1900), 100), ((0, -3000, -2000), 0), ((0, 0, -9000), 2000), ((-899, 0, -9000), 2000), ((3000, 2500, -2800), 2000), ((-3000, -2500, 0), 2000), ((2500, 3000, 2800), 2000)):
            self.assertEqual(self.judge(belated(*weeks)), ("pays", "revenue-covers-cost", 2000, low), weeks)
        self.assertEqual(self.judge(belated(-900, 0, -9000)), ("unknown", "late-receipts", 2000, 2000 - 9000))
        row = self.purpose(self.flows(*belated(2500, 3000, 2800, now=(8000, 8500))), "trade")
        self.assertEqual((row["verdict"], row["because"], row["range"]["low"], row["range"]["high"]), ("unknown", "late-receipts", "-500", str(2800 - 500)))
        self.assertEqual(self.judge(belated(-2500, -3000, -2800, now=(0, 0))), ("quiet", "nothing-happened", 0, 0))

    def test_a_receipt_is_late_if_the_report_of_its_time_could_not_know_it(self):
        sure = ("pays", "revenue-covers-cost", 2000, 2000)
        self.assertEqual(self.judge(belated(-2500, -3000, -2800, wait=24)), sure)
        books, rules = belated(-2500, -3000, -2800)
        for known, wanted in ((551, ("unknown", "late-receipts", 2000, -800)), (552, sure)):
            self.assertEqual(self.judge((books, {**rules, "prior": policy([], start=336, stop=504, known=known)["period"]})), wanted, known)
        for row in books.rows:
            row["observedMs"] = row["admittedMs"] = str(650 * HOURS)
        self.assertEqual(self.judge((books, rules)), sure)

    def test_a_report_for_one_day_expects_a_seventh_of_what_came_late_in_a_week(self):
        books, rules = belated(-2500, -3000, -2100)
        books.add("late-day", 400, "spend", "place=aurora purpose=trade", "cr 700 asset:cash place=treasury > expense:upkeep", known=433)
        books.add("today", 510, "earn", "place=aurora purpose=trade party=guest", "cr 401 revenue:service > asset:cash place=treasury")
        for known, low in ((552, 401 - (2100 + 700) // 7), (553, 401 - 2100 // 7)):
            self.assertEqual(self.judge((books, {**rules, "period": policy([], start=504, stop=528, known=known)["period"]})), ("pays", "revenue-covers-cost", 401, low), known)

    def crates(self, *weeks, reached, goal, more=()):
        books, rules = belated(*weeks, unit="metric:crates")
        books.add("moved", 520, "achieve", "place=aurora purpose=trade", f"metric:crates {reached} outcome:measured > outcome:achieved")
        for hour, name in more:
            books.add(name, hour, "achieve", "place=aurora purpose=trade", "metric:crates 3 outcome:measured > outcome:achieved", known=530, receipt="receipt-trip")
        page = self.flows(books, {**rules, "purposes": policy([purpose("trade", None, "move", goals=[("crates", goal)])])["purposes"]})
        return self.judged(page, "trade"), [(row["kind"], row["unit"], row["amount"], row["share"]) for row in page["findings"]]

    def test_results_that_come_late_every_week_count_too(self):
        asked = [("late-receipts", "count", "1", {"of": "all-entries", "amount": "4"})]
        for weeks, reached, goal, wanted in (((3, 4, 3), 8, 8, ("serves", "goal-reached")), ((3, 4, 3), 8, 11, ("unknown", "late-receipts")), ((3, 4, 3), 8, 12, ("costs", "goal-missed")),
                ((-3, -4, -3), 14, 11, ("serves", "goal-reached")), ((-3, -4, -3), 14, 12, ("unknown", "late-receipts")), ((3, -4, -3), 14, 12, ("unknown", "late-receipts")), ((3, 4, -3), 14, 12, ("serves", "goal-reached"))):
            told, found = self.crates(*weeks, reached=reached, goal=goal)
            self.assertEqual((told, [row for row in found if row[0] == "late-receipts"]), (wanted, asked if wanted[1] == "late-receipts" else []), (weeks, goal))

    def test_doubts_that_turn_nothing_alone_can_do_it_together(self):
        for goal, wanted, twice, undated in ((8, "serves", "goal-reached", "goal-reached"), (9, "unknown", "same-receipt", "no-time"), (11, "unknown", "same-receipt", "no-time"),
                (12, "unknown", "same-receipt", "no-time"), (14, "unknown", "same-receipt", "no-time"), (15, "costs", "goal-missed", "goal-missed")):
            self.assertEqual(self.crates(-3, -4, -3, reached=8, goal=goal, more=((525, "trip"), (525, "trip-again")))[0], (wanted, twice), goal)
            self.assertEqual(self.crates(3, 4, 3, reached=8, goal=goal, more=((None, "undated"),))[0], (wanted, undated), goal)

    def test_what_a_friend_or_a_stranger_has_not_paid_yet_may_never_come(self):
        told, sure = ("unknown", "friend-price", 2000), ("pays", "revenue-covers-cost", 2000)
        self.assertEqual(self.judge(self.credit("independent")), (*sure, 2000))
        self.assertEqual(self.judge(self.credit("unknown"), "trade"), ("unknown", "unknown-party", 2000, -4000))
        for later, low in (((), -4000), ((self.paid(3999, 9),), -1), ((self.paid(3999, 50),), -4000), ((("new-name", 9, "cr 6000 asset:receivable lot=bill-1 > asset:receivable lot=bill-2"),), -4000),
                ((("loan", 9, "cr 6000 asset:receivable lot=bill-1 > asset:lent lot=loan-1"),), -4000)):
            self.assertEqual(self.judge(self.credit("related", *later), "trade", "friend-price"), (*told, low), later)
        for later, low in (((self.paid(4000, 9),), 0), ((self.paid(4400, 9),), 400), ((self.paid(6000, 9),), 400)):
            self.assertEqual(self.judge(self.credit("related", *later)), (*sure, low), later)
        self.assertEqual(self.judge(self.credit("related", self.paid(6000, 50), known=60)), (*sure, 400))
        self.assertEqual(self.judge(self.credit("related", self.paid(1000, 9), self.paid(2500, 50), known=60), "trade", "friend-price"), (*told, -500))
        self.assertEqual(self.judge(self.credit("related", ("new-name", 50, "cr 6000 asset:receivable lot=bill-1 > asset:receivable lot=bill-2"), known=60), "trade", "friend-price"), (*told, -4000))
        for kind, name in (("related", "friend-price"), ("unknown", "unknown-party")):
            [row] = [row for row in self.flows(*self.credit(kind, self.paid(1000, 9)))["findings"] if row["kind"] == name]
            self.assertEqual((row["amount"], row["unpaid"], row["entries"]), ("5000", "5000", ["sold"]))

    def test_a_claim_that_is_doubted_for_its_age_is_not_doubted_twice(self):
        lows = [self.judge(self.credit("related", stop=24 * days), "trade", *asked)[3] for days, asked in ((3, ["friend-price"]), (4, ["friend-price", "old-claim"]), (8, ["old-claim"]))]
        self.assertEqual(lows, [0 - 4000] * 3)

    def test_a_claim_that_was_given_up_is_lost_only_once(self):
        gone, worst = "cr 20000 asset:receivable lot=bill-1 > expense:credit agreed", 0 - 8000 + 10000
        doubted, written = "cr 20000 asset:allowance lot=bill-1 > expense:credit estimated", "cr 20000 asset:receivable lot=bill-1 > asset:allowance lot=bill-1"
        for later in ((("gone", 5, "trade", gone),), (("doubted", 5, "trade", doubted),), (("doubted", 5, "trade", doubted), ("gone", 6, "trade", written))):
            self.assertEqual(self.judge(bill(*later), "trade", "loss"), ("pays", "revenue-covers-cost", 20000 - 8000 - 20000 + 10000, worst), later)
        half = ("doubted", 5, "trade", doubted.replace("20000", "15000"))
        self.assertEqual(self.judge(bill(half), "trade", "loss"), ("pays", "revenue-covers-cost", 20000 - 8000 - 15000 + 10000, worst))
        freed = ("freed", 6, "trade", "cr 5000 expense:credit > asset:allowance lot=bill-1 estimated")
        self.assertEqual(self.judge(bill(("doubted", 5, "trade", doubted), freed), "trade", "loss"), ("pays", "revenue-covers-cost", 20000 - 8000 - 15000 + 10000, worst))

    def test_what_a_friend_paid_and_what_was_given_up_stand_beside_each_other(self):
        paid, gone = ("paid", 5, "trade", "cr 5000 asset:receivable lot=bill-1 > asset:cash place=treasury"), ("gone", 6, "trade", "cr 15000 asset:receivable lot=bill-1 > expense:credit agreed")
        for bid, brings in ((900, 5000), (400, 4000), (None, 0)):
            self.assertEqual(self.judge(bill(paid, gone, bid=bid), "trade", "loss"), ("pays", "revenue-covers-cost", 20000 - 8000 - 15000 + 10000, brings - 8000 + 10000), bid)

    def test_a_claim_given_up_for_another_purpose_leaves_the_sale_open(self):
        page = self.flows(*bill(("gone", 5, "office", "cr 20000 asset:receivable lot=bill-1 > expense:credit agreed"), other=5000))
        self.assertEqual({row["id"]: (row["verdict"], int((row["whole"] or row)["result"]), int(row["range"]["low"])) for row in page["purposes"] if row["id"] != "unassigned"}, {
            "trade": ("unknown", 20000 - 8000 + 5000, 0 - 8000 + 5000), "office": ("unknown", -20000, -20000), "shop": ("unknown", 20000 - 8000 + 5000 - 20000, 0 - 8000 + 5000)})
        [asked] = of(page["findings"], kind="friend-price")
        self.assertEqual([asked[key] for key in ("purpose", "amount", "result", "withoutIt", "entries")], ["trade", "20000", "17000", "-3000", ["sold"]])

    def test_only_what_a_stranger_can_still_take_away_is_asked_about(self):
        made = bill(("doubted", 5, "trade", "cr 15000 asset:allowance lot=bill-1 > expense:credit estimated"), kind="unknown", other=5000)
        self.assertEqual(self.judge(made, "trade", "loss"), ("unknown", "unknown-party", 20000 - 8000 - 15000 + 5000, 0 - 8000 + 5000))
        [asked] = of(self.flows(*made)["findings"], kind="unknown-party")
        self.assertEqual([asked[key] for key in ("amount", "unpaid", "entries")], ["5000", "5000", ["sold"]])

    def test_an_old_claim_counts_with_what_did_not_come_by_the_cutoff(self):
        end, whole = 24 * 9, 20000 - 8000 + 5000
        paid = lambda amount, hour=end + 5: ("paid", hour, "trade", f"cr {amount} asset:receivable lot=bill-1 > asset:cash place=treasury")
        late = lambda *later, known=end + 10, **more: bill(*later, kind="independent", other=5000, stop=end, known=known, **more)
        self.assertEqual(self.judge(late(), "trade", "old-claim"), ("unknown", "sits-still", whole, whole - 20000))
        self.assertEqual(self.judge(late(paid(20000))), ("pays", "revenue-covers-cost", whole, whole))
        self.assertEqual(self.judge(late(paid(10000)), "trade", "old-claim"), ("pays", "revenue-covers-cost", whole, whole - 10000))
        self.assertEqual(self.judge(late(paid(20000), known=end + 4), "trade", "old-claim"), ("unknown", "sits-still", whole, whole - 20000))
        for lost in ("expense:credit agreed", "asset:allowance lot=bill-1", "revenue:goods item=plate"):
            self.assertEqual(self.judge(late(("lost", end + 5, "trade", f"cr 20000 asset:receivable lot=bill-1 > {lost}")), "trade", "old-claim"), ("unknown", "sits-still", whole, whole - 20000), lost)
        journal, rules = late(paid(20000))
        journal.rows[-1]["evidence"] = []
        self.assertEqual(self.judge((journal, rules), "trade", "old-claim"), ("unknown", "sits-still", whole, whole - 20000))
        journal, rules = late(paid(20000))
        journal.add("taken-back", end + 5, "collect", "place=aurora purpose=trade party=pal", "cr 15000 asset:cash place=treasury > asset:receivable lot=bill-1", known=end + 6, corrects="paid")
        self.assertEqual(self.judge((journal, rules), "trade", "old-claim"), ("pays", "revenue-covers-cost", whole, whole - 15000))

    def test_an_old_claim_of_a_friend_is_lost_only_once(self):
        end, whole = 24 * 9, 20000 - 8000 + 10000
        self.assertEqual(self.judge(bill(stop=end), "trade", "old-claim"), ("pays", "revenue-covers-cost", whole, whole - 20000))
        paid = ("paid", end + 5, "trade", "cr 20000 asset:receivable lot=bill-1 > asset:cash place=treasury")
        for bid, brings in ((1500, 15000), (None, 0)):
            self.assertEqual(self.judge(bill(paid, stop=end, known=end + 10, bid=bid)), ("pays", "revenue-covers-cost", whole, whole - 20000 + brings), bid)

    def test_a_sale_without_a_record_looks_no_better_than_with_one(self):
        cash, whole = "asset:cash place=treasury", 20000 - 8000 + 5000
        for evidence, doubt in ((True, "friend-price"), (False, "no-evidence")):
            asked = ["friend-price"] * evidence
            self.assertEqual(self.judge(bill(other=5000, into=cash, evidence=evidence), "trade", *asked), ("unknown", doubt, whole, 0 - 8000 + 5000))
            self.assertEqual(self.judge(bill(other=5000, bid=1500, evidence=evidence), "trade", *asked), ("unknown", doubt, whole, 0 - 8000 + 5000))
        self.assertEqual(self.judge(bill(other=5000, into=cash, bid=1500)), ("pays", "revenue-covers-cost", whole, 15000 - 8000 + 5000))
        self.assertEqual(self.judge(bill(other=5000, into=cash, bid=1500, evidence=False)), ("pays", "revenue-covers-cost", whole, 5000))
        self.assertEqual(self.judge(bill(other=5000, into=cash, bid=1100, evidence=False)), ("pays", "revenue-covers-cost", whole, 5000))
        self.assertEqual(self.judge(bill(other=5000, into=cash, bid=700, evidence=False)), ("pays", "revenue-covers-cost", whole, 7000 - 8000 + 5000))
        self.assertEqual(self.judge(bill(other=5000, into=cash, kind="independent", evidence=False)), ("pays", "revenue-covers-cost", whole, 5000))

    def test_a_small_claim_without_a_record_hides_no_price_of_a_friend(self):
        journal, rules = bill(other=5000, into="asset:cash place=treasury")
        journal.rows[1]["moves"].append({"unit": "cr", "amount": "100", "from": {"account": "asset:cash", "place": "treasury"}, "to": {"account": "expense:fee"}, "basis": "asserted", "clears": None})
        self.assertEqual(self.judge((journal, rules), "trade", "friend-price"), ("unknown", "friend-price", 20000 - 8000 + 5000 - 100, 0 - 8000 + 5000 - 100))

    def test_a_price_of_which_a_part_is_only_told_is_lost_once(self):
        for told in ((0,), (1,), (0, 1)):
            journal, rules = bill(other=5000, into="asset:cash place=treasury")
            price = journal.rows[1]["moves"].pop(0)
            journal.rows[1]["moves"] += [{**price, "amount": amount, "basis": "asserted" if at in told else "observed"} for at, amount in enumerate(("12000", "8000"))]
            self.assertEqual(self.judge((journal, rules)), ("unknown", "no-evidence", 20000 - 8000 + 5000, 0 - 8000 + 5000), told)

    def test_an_allowance_from_before_the_books_covers_the_oldest_claim(self):
        journal, rules = bill(kind="independent", other=10000, stop=24 * 9)
        journal.add("older", 0, "open", "place=aurora purpose=trade party=pal", """
            cr 20000 equity:opening > asset:receivable lot=bill-1
            cr 15000 asset:allowance lot=bill-1 > equity:opening""")
        self.assertEqual(self.judge((journal, rules), "trade", "old-claim"), ("unknown", "sits-still", 20000 - 8000 + 10000, 20000 - 8000 + 10000 - 5000 - 20000))

    def test_a_sale_without_a_time_can_have_been_a_friend_s_in_this_period(self):
        cash = "asset:cash place=treasury"
        self.assertEqual(self.judge(bill(other=5000, into=cash, hour=None)), ("unknown", "no-time", 5000, 5000 - 8000))
        self.assertEqual(self.judge(bill(other=5000, into=cash, hour=None, kind="independent")), ("pays", "revenue-covers-cost", 5000, 5000))

    def test_an_old_claim_from_a_sale_without_a_record_is_lost_only_once(self):
        end, whole = 24 * 9, 20000 - 8000
        for evidence in (True, False):
            self.assertEqual(self.judge(bill(kind="independent", stop=end, evidence=evidence), "trade", "old-claim"), ("pays", "revenue-covers-cost", whole + 10000, whole + 10000 - 20000))
        journal, rules = bill(kind="independent", stop=end, receipt="r-1", other=1000)
        journal.rows.insert(2, {**journal.rows[1], "id": "sold-again"})
        self.assertEqual(self.judge((journal, rules), "trade", "old-claim"), ("unknown", "sits-still", 2 * whole + 1000, 2 * whole + 1000 - 2 * 20000))

    def test_a_price_of_zero_is_no_price(self):
        self.assertEqual(self.judge(gift(0), "ore-run", "unpriced-input"), self.judge(gift(None), "ore-run", "unpriced-input"))
        journal, rules = deal("related", 1100)
        self.assertEqual(self.judge((journal, {**rules, "quotes": [{**rules["quotes"][0], "price": "0"}]}), "trade", "friend-price"), ("unknown", "friend-price", 2000, -4000))

    def test_goods_bought_cheaply_from_a_friend_are_tried_at_the_independent_price(self):
        self.assertEqual(self.judge(bargain(1200), "trade", "friend-price"), ("unknown", "friend-price", 1500, -600))
        self.assertEqual(self.judge(bargain(900)), ("pays", "revenue-covers-cost", 1500, 300))
        self.assertEqual(self.judge(bargain(None), "trade", "friend-price"), ("unknown", "friend-price", 1500, None))
        self.assertEqual(self.judge(bargain(900), "stock-up"), ("feeds", "goods-went-on", 0, 0))

    def test_a_favor_is_measured_at_the_place_of_the_purchase(self):
        journal = Desk(5000)
        journal.buy("bought", 1, "water", 10, 1000, party="pal")
        journal.sell("sold", 24, "water", 10, 1000, 5000)
        near, late, far, dear = ("water", "aurora", "ask", 600, 10, 1), ("water", "aurora", "ask", 600, 10, 30), ("water", "quarry", "ask", 200, 10, 1), ("water", "borealis", "ask", 700, 10, 1)
        few, nine = (("water", "aurora", "ask", 600, units, 1) for units in (4, 9))
        for quotes, answer in (([near, far], ("unknown", "friend-price", 4000, -1000)), ([far], ("pays", "revenue-covers-cost", 4000, 3000)), ([late, far], ("pays", "revenue-covers-cost", 4000, 3000)),
                ([dear, far], ("pays", "revenue-covers-cost", 4000, 3000)), ([dear], ("unknown", "friend-price", 4000, -2000)), ([far, few], ("pays", "revenue-covers-cost", 4000, 1400)),
                ([nine, far], ("unknown", "friend-price", 4000, -600)), ([nine], ("unknown", "friend-price", 4000, None))):
            rules = policy([purpose("store", None, "earn")], quotes=quotes, parties=[("pal", "related")])
            self.assertEqual(self.judge((journal, rules), "store", *["friend-price"] * (answer[0] == "unknown")), answer, quotes)

    def test_a_ship_from_a_friend_is_tried_at_the_independent_price(self):
        journal = Journal()
        journal.add("open", 0, "open", "", OPENING)
        journal.add("bought", 1, "buy", "place=aurora purpose=trade party=pal", """
            cr 2000 asset:cash place=treasury > asset:plant item=hull lot=hull-1
            item:hull 1 in:bought lot=hull-1 > held:service lot=hull-1""")
        journal.add("sold", 3, "sell", "place=aurora purpose=trade party=vega", """
            cr 3000 revenue:goods item=hull > asset:cash place=treasury
            cr 2000 asset:plant item=hull lot=hull-1 > expense:goods item=hull allocated
            item:hull 1 held:service lot=hull-1 > out:sold""")
        for ask, wanted, told in ((2000, ("pays", "revenue-covers-cost", 1000, 1000), []), (2600, ("pays", "revenue-covers-cost", 1000, 400), []), (3500, ("unknown", "friend-price", 1000, -500), ["friend-price"])):
            rules = policy([purpose("trade", None, "earn")], quotes=[("hull", "aurora", "ask", ask, 4, 1)], parties=[("pal", "related")])
            self.assertEqual(self.judge((journal, rules), "trade", *told), wanted)

    def test_a_ship_that_is_sold_is_a_sale(self):
        self.assertEqual(self.judge(yard(100000)), ("pays", "revenue-covers-cost", 20000, 20000))
        self.assertEqual(self.judge(yard(80000)), ("pays", "revenue-covers-cost", 0, 0))
        self.assertEqual(self.judge(yard(70000), "trade", "loss"), ("costs", "cost-exceeds-revenue", -10000, -10000))
        row = self.purpose(self.flows(*yard(100000)), "trade")
        [gain] = row["back"]
        self.assertEqual((gain["nature"], gain["amount"], gain["native"]), ("disposal-gains", "20000", {"unit": "item:hauler", "amount": "1"}))
        self.assertEqual((row["ownMs"], row["fullMs"], row["perHour"]), (str(10 * HOURS), str(10 * HOURS), "2000"))

    def test_a_ship_sold_to_a_friend_or_a_stranger_is_tried_at_the_independent_price(self):
        for kind, doubt, told in (("related", "friend-price", ["friend-price"]), ("unknown", "unknown-party", [])):
            self.assertEqual(self.judge(yard(100000, kind=kind), "trade", *told), ("unknown", doubt, 20000, -80000))
            self.assertEqual(self.judge(yard(100000, 75000, kind=kind), "trade", *told), ("unknown", doubt, 20000, -5000))
            self.assertEqual(self.judge(yard(100000, 90000, kind=kind)), ("pays", "revenue-covers-cost", 20000, 10000))
            self.assertEqual(self.judge(yard(100000, 90000, kind=kind, into="asset:receivable lot=bill-1"), "trade", *told), ("unknown", doubt, 20000, -80000))
            self.assertEqual(self.judge(yard(70000, 60000, kind=kind), "trade", "loss"), ("costs", "cost-exceeds-revenue", -10000, -20000))
        [found] = self.flows(*yard(100000, 75000, kind="related"))["findings"]
        self.assertEqual([found[key] for key in ("kind", "amount", "result", "withoutIt", "unpaid", "entries")], ["friend-price", "25000", "20000", "-5000", "0", ["sold"]])
        self.assertEqual(found["share"], {"of": "sales-and-favors", "amount": "100000"})

    def test_a_dear_ship_that_nobody_has_paid_for_yet(self):
        journal = Journal()
        journal.add("open", 0, "open", "", f"""
            {OPENING}
            cr 8000 equity:opening > asset:plant place=aurora item=hauler lot=ship-9
            item:hauler 1 in:opening place=aurora > held:service place=aurora lot=ship-9""")
        ship(journal, "sold", 167, 8000, 50000, "pal", into="asset:receivable lot=bill-1")
        rules = policy([purpose("trade", None, "earn")], quotes=[("hauler", "aurora", "bid", 49000, 1, 167)], parties=[("pal", "related")])
        self.assertEqual(self.judge((journal, rules), "trade", "friend-price"), ("unknown", "friend-price", 42000, -8000))

    def test_a_ship_that_is_booked_like_goods_is_tried_once(self):
        journal = Journal()
        journal.add("open", 0, "open", "place=aurora", f"{OPENING}\ncr 2000 equity:opening > asset:plant item=hull lot=hull-1\nitem:hull 1 in:opening > held:service lot=hull-1")
        journal.add("sold", 3, "sell", "place=aurora purpose=trade party=pal", """
            cr 3000 revenue:goods item=hull > asset:cash place=treasury
            cr 2000 asset:plant item=hull lot=hull-1 > expense:goods item=hull allocated
            item:hull 1 held:service lot=hull-1 > out:sold""")
        rules = policy([purpose("trade", None, "earn")], quotes=[("hull", "aurora", "bid", 1600, 4, 3)], parties=[("pal", "related")])
        self.assertEqual(self.judge((journal, rules), "trade", "friend-price"), ("unknown", "friend-price", 1000, 1000 - (3000 - 1600)))

    def test_a_ship_that_came_back_was_not_sold(self):
        journal, rules = yard(100000, kind="related")
        ship(journal, "again", 130, 80000, 100000, "pal", back=True)
        page = self.flows(journal, rules)
        self.assertEqual((self.judged(page, "trade"), self.purpose(page, "trade")["result"]), (("costs", "nothing-sold"), "0"))

    def test_a_gift_stays_visible_until_the_sale_that_rests_on_it(self):
        self.assertEqual(self.judge(gift(), "ore-run", "unpriced-input"), ("unknown", "unpriced-input", 900, None))
        self.assertEqual(self.judge(gift(10), "ore-run"), ("pays", "revenue-covers-cost", 900, 300))
        self.assertEqual(self.judge(gift(20), "ore-run", "unpriced-input"), ("unknown", "unpriced-input", 900, -300))
        page = self.flows(*gift())
        row = self.purpose(page, "ore-run")
        self.assertEqual(amounts(row["unpriced"], "unit", "nature"), {("item:fuel", "received"): 60})
        [ore] = of(row["made"], unit="item:ore")
        self.assertEqual((ore["cost"], ore["unpriced"], ore["restsOn"], ore["perUnit"]["cost"]), ("0", "0", [{"unit": "item:fuel", "amount": "100"}], None))
        self.assertEqual(row["fullMs"], str(3 * HOURS * 30 // 50))
        self.assertEqual(page["findings"][0]["breakEven"], str(900 // 60))

    def test_a_loss_that_no_price_can_undo_is_sure(self):
        self.assertEqual(self.judge(crates(5000), "trade", "losing"), ("costs", "cost-exceeds-revenue", -3000, None))
        self.assertEqual(self.judge(crates(500), "trade", "unpriced-input"), ("unknown", "unpriced-input", 1500, None))

    def test_an_order_that_holds_goods_and_sold_nothing_is_unfinished_whatever_its_input_cost(self):
        self.assertEqual(self.judge(crates(500, "order", False)), ("unfinished", "nothing-sold-yet", -500, None))

    def test_hours_alone_are_a_use(self):
        for level, wanted, told in (("order", ("unfinished", "nothing-sold-yet", 0, 0), []), ("standing", ("costs", "nothing-sold", 0, 0), ["losing"])):
            journal = Journal()
            journal.add("work", 5, "work", "place=aurora purpose=trade actor=pilot-1", f"ms {5 * HOURS} time:available > time:work")
            self.assertEqual(self.judge((journal, policy([purpose("trade", None, "earn", level)])), "trade", *told), wanted)

    def test_an_order_that_has_only_begun_is_not_quiet(self):
        for level, begun, wanted in (("order", True, ("unfinished", "nothing-sold-yet", 0, 0)), ("standing", True, ("quiet", "nothing-used", 0, 0)), ("order", False, ("quiet", "nothing-happened", 0, 0))):
            journal = Desk()
            if begun:
                journal.add("note", 5, "begin", "place=aurora purpose=trade lot=run-9", "count 1 memo:contra > memo:open:run agreed")
            self.assertEqual(self.judge((journal, policy([purpose("trade", None, "earn", level)]))), wanted)

    def test_what_was_taken_back_did_not_happen_unless_nobody_can_show_that(self):
        rules = policy([purpose("stall", None, "earn"), purpose("order-1", "stall", "earn", "order"), purpose("shop", None, "earn"), purpose("dig", None, "make", "order", goals=[("ore", 5)])])
        quiet, bought = ("quiet", "nothing-happened", 0, 0), "cr 30 asset:cash place=treasury > asset:stock item=crate\nitem:crate 3 in:bought > held:free"
        returned = "cr 30 asset:stock item=crate > asset:cash place=treasury\nitem:crate 3 held:free > in:bought"
        for what, moves, undone, low, standing in (
                ("buy", bought, returned, 0, "quiet"),
                ("build", f"ms {HOURS} time:available > time:work\n{bought}", f"ms {HOURS} time:work > time:available\n{returned}", 0, "unknown"),
                ("begin", "count 1 memo:contra > memo:open:run lot=run-1", "count 1 memo:open:run lot=run-1 > memo:contra", 0, "quiet"),
                ("work", f"ms {HOURS} time:available > time:work", f"ms {HOURS} time:work > time:available", 0, "unknown"),
                ("spend", "cr 5 asset:cash place=treasury > expense:upkeep", "cr 5 expense:upkeep > asset:cash place=treasury", -5, "unknown")):
            for name in ("order-1", "shop", "dig"):
                for shown in (True, False):
                    journal = Desk()
                    journal.add("done", 24, what, f"place=aurora purpose={name} actor=pilot-1", moves)
                    journal.add("undone", 24, "correct", f"place=aurora purpose={name} actor=pilot-1", undone, known=40, corrects="done", evidence=["note"] if shown else [])
                    page = self.flows(journal, rules)
                    ends = lambda name: (*self.judged(page, name), *(int(self.purpose(page, name)["range"][end]) for end in ("low", "high")))
                    word = "quiet" if shown else standing if name == "shop" else "unknown"
                    with self.subTest(what, name=name, shown=shown):
                        self.assertEqual(ends(name), quiet if word == "quiet" else ("unknown", "no-evidence", low, 0))
                        self.assertEqual([(found["kind"], found["unjudged"]) for found in page["findings"]], [("no-evidence", [name])] if word == "unknown" else [])
                        if name == "order-1": self.assertEqual(ends("stall")[0], "quiet" if shown else standing)

    def test_a_correction_that_nobody_can_show_asks_nothing_where_it_changes_nothing(self):
        journal = Desk()
        for name in ("kept", "done"):
            journal.add(name, 24, "build", "place=aurora purpose=trade actor=pilot-1", "ms 5 time:available > time:work\ncr 30 asset:cash place=treasury > asset:stock item=crate\nitem:crate 3 in:bought > held:free")
        journal.add("undone", 24, "correct", "place=aurora purpose=trade actor=pilot-1", "ms 5 time:work > time:available\ncr 30 asset:stock item=crate > asset:cash place=treasury\nitem:crate 3 held:free > in:bought",
            known=40, corrects="done", evidence=[])
        for level, start, wanted in (("standing", 0, ("costs", "nothing-sold")), ("order", 0, ("unfinished", "nothing-sold-yet")), ("standing", 168, ("quiet", "nothing-happened")), ("order", 168, ("quiet", "nothing-happened"))):
            page = self.flows(journal, policy([purpose("trade", None, "earn", level)], start=start, stop=start + 168))
            row = self.purpose(page, "trade")
            with self.subTest(level, start=start):
                self.assertEqual((self.judged(page, "trade"), row["range"]["gaps"], (row["toDate"] or row)["range"]["gaps"]), (wanted, [], []))
                self.assertEqual(of(page["findings"], kind="no-evidence"), [])

    def test_an_entry_without_a_time_can_wake_a_quiet_purpose(self):
        rules = policy([purpose("trade", None, "earn"), purpose("watch", None, "defend", goals=[("watches", 5)]), purpose("still", None, "earn")])
        for name, kind, moves, low, high in (
                ("trade", "sell", "cr 60 revenue:service > asset:cash place=treasury", 0, 60), ("trade", "spend", "cr 20 asset:cash place=treasury > expense:upkeep", -20, 0),
                ("trade", "work", f"ms {HOURS} time:available > time:work", 0, 0), ("watch", "work", f"ms {HOURS} time:available > time:work", 0, 0),
                ("watch", "achieve", "metric:watches 5 outcome:measured > outcome:achieved", 0, 0)):
            journal = Desk()
            journal.add("undated", None, kind, f"place=aurora purpose={name} actor=pilot-1", moves, known=5)
            page = self.flows(journal, rules)
            row = self.purpose(page, name)
            self.assertEqual((row["verdict"], row["because"], row["result"], row["range"]["low"], row["range"]["high"]), ("unknown", "no-time", "0", str(low), str(high)), (name, kind))
            self.assertEqual([gap["entries"] for gap in row["range"]["gaps"]], [["undated"]])
            self.assertEqual(self.judged(page, "still"), ("quiet", "nothing-happened"))
            self.assertEqual([(found["kind"], found["unjudged"]) for found in page["findings"]], [("no-time", [name])])

    def test_an_undated_entry_known_before_the_period_changes_nothing(self):
        journal = Desk()
        journal.add("undated", None, "sell", "place=aurora purpose=trade", "cr 60 revenue:service > asset:cash place=treasury", known=0)
        self.assertEqual(self.judge((journal, policy([purpose("trade", None, "earn")]))), ("quiet", "nothing-happened", 0, 0))

    def test_a_result_told_twice_with_one_receipt_is_open(self):
        journal = Desk()
        for name in ("first", "again"):
            journal.add(name, 5, "achieve", "place=quarry purpose=watch actor=pilot-1", "metric:watches 3 outcome:measured > outcome:achieved", receipt="receipt-watch")
        journal.add("toil", 5, "work", "place=quarry purpose=watch actor=pilot-1", f"ms {HOURS} time:available > time:work")
        for goal, wanted in ((3, ("serves", "goal-reached")), (6, ("unknown", "same-receipt")), (7, ("costs", "goal-missed"))):
            page = self.flows(journal, policy([purpose("watch", None, "defend", goals=[("watches", goal)])]))
            self.assertEqual(self.judged(page, "watch"), wanted)

    def test_a_goal_of_zero_is_no_goal(self):
        journal = Desk()
        journal.add("pay", 5, "spend", "place=quarry purpose=watch", "cr 20 asset:cash place=treasury > expense:upkeep")
        journal.add("stood", 5, "achieve", "place=quarry purpose=watch actor=pilot-1", "metric:watches 3 outcome:measured > outcome:achieved")
        for goals, wanted in (([("watches", 0)], ("unknown", "no-goal-set")), ([("watches", 0), ("visits", 2)], ("unknown", "no-result-recorded")), ([("visits", 0), ("watches", 3)], ("serves", "goal-reached"))):
            page = self.flows(journal, policy([purpose("watch", None, "defend", goals=goals)]))
            self.assertEqual(self.judged(page, "watch"), wanted)
            self.assertEqual({row["nature"]: row["goal"] for row in self.purpose(page, "watch")["back"] if row["unit"].startswith("metric:")},
                {"watches": None} | {metric: str(goal) for metric, goal in goals if goal})

    def test_beside_a_goal_stands_what_was_reached_before(self):
        journal = Desk()
        journal.add("pay", 170, "spend", "place=quarry purpose=run-north", "cr 20 asset:cash place=treasury > expense:fuel")
        for name, hour, amount, way in (("too-early", 0, 90, "outcome:achieved"), ("week-one", 100, 12, "outcome:achieved"), ("told", 110, 50, "outcome:claimed"), ("last-hour", 168, 8, "outcome:achieved"),
                ("week-two", 200, 6, "outcome:achieved")):
            journal.add(name, hour, "achieve", "place=quarry purpose=run-north actor=pilot-1", f"metric:crates {amount} outcome:measured > {way}")
        for goal, start, before, lowered in ((5, 168, 20, 15), (20, 168, 20, None), (30, 168, 20, None), (5, 160, None, None), (5, 176, 20, 15)):
            rules = policy([purpose("borealis", None, "move", goals=[("crates", goal)]), purpose("run-north", "borealis", "move", goals=[("crates", goal)])], start=start, stop=start + 168)
            page = self.flows(journal, rules)
            text = lambda amount: None if amount is None else str(amount)
            [row] = of(self.purpose(page, "run-north")["back"], nature="crates")
            self.assertEqual((row["wholeBefore"], row["lowered"]), (text(before), text(lowered)), (goal, start))
            [above] = self.purpose(page, "borealis")["whole"]["goals"]
            self.assertEqual((above["before"], above["lowered"]), (text(before), text(lowered)), (goal, start))
            self.assertEqual(self.judged(page, "run-north"), ("serves", "goal-reached") if goal <= int(row["amount"]) else ("costs", "goal-missed"))

    def test_a_result_that_somebody_only_tells_is_open(self):
        journal = Desk()
        journal.add("told", 5, "achieve", "place=quarry purpose=watch actor=pilot-1", "metric:watches 3 outcome:measured > outcome:claimed")
        journal.add("toil", 5, "work", "place=quarry purpose=watch actor=pilot-1", f"ms {HOURS} time:available > time:work")
        for goal, level, wanted in ((3, "standing", ("unknown", "result-not-proven")), (3, "order", ("unknown", "result-not-proven")), (4, "standing", ("costs", "goal-missed")), (4, "order", ("unfinished", "goal-not-reached"))):
            page = self.flows(journal, policy([purpose("watch", None, "defend", level, goals=[("watches", goal)])]))
            self.assertEqual(self.judged(page, "watch"), wanted)


class Feeds(Case):
    def fed(self, *rows, name="mine", works=None, dug="cr 50 asset:cash place=treasury > asset:wip:labor lot=run-1", ore="cr 50 asset:wip:labor lot=run-1 > asset:stock item=ore lot=- allocated", **span):
        books = Store(1000)
        books.add("dig", 10, "spend", "place=quarry purpose=mine lot=run-1", dug)
        books.add("ore", 20, "mine", "place=quarry purpose=mine lot=run-1", f"{ore}\nitem:ore 25 in:mined > held:free lot=-")
        for at, (hour, kind, dims, moves) in enumerate(rows):
            books.add(f"e{at}", hour, kind, f"place=quarry {dims}", moves)
        works = works or [purpose("firm", None, "make"), purpose("mine", "firm", "make"), purpose("foundry", "firm", "make")]
        return self.judged(self.flows(books, policy(works, **span)), name)

    def job(self, who="foundry", hour=48, to="asset:wip:goods lot=job-1", held="held:job lot=job-1"):
        return hour, "begin", f"purpose={who}", f"cr 50 asset:stock item=ore > {to} allocated\nitem:ore 25 held:free > {held}"

    def test_goods_in_a_running_job_of_somebody_else_have_fed_it(self):
        fed, not_yet = ("feeds", "goods-went-on"), ("unknown", "no-goal-set")
        queued = 48, "order", "purpose=foundry", "count 1 memo:contra > memo:open:job lot=job-1\nitem:ore 25 held:free > held:reserved lot=job-1"
        self.assertEqual([self.fed(self.job()), self.fed(self.job("-")), self.fed(self.job("mine")), self.fed(queued), self.fed()], [fed, fed, not_yet, not_yet, not_yet])
        self.assertEqual(self.fed(self.job(), name="firm"), not_yet)
        back = 60, "cancel", "purpose=foundry", "cr 50 asset:wip:goods lot=job-1 > asset:stock item=ore allocated\nitem:ore 25 held:job lot=job-1 > held:free"
        self.assertEqual(self.fed(self.job(), back), not_yet)

    def test_ore_that_nobody_priced_feeds_a_job_too(self):
        dug, ore = f"ms {HOURS} time:available > time:work", "unpriced:ore 25 in:mined > held:free lot=-"
        job = 48, "begin", "purpose=foundry", "item:ore 25 held:free > held:job lot=job-1\nunpriced:ore 25 held:free > held:job lot=job-1 allocated"
        self.assertEqual([self.fed(*rows, dug=dug, ore=ore) for rows in ((job,), ())], [("feeds", "goods-went-on"), ("unknown", "no-goal-set")])
        wreck = 30, "salvage", "purpose=mine", "item:hauler 1 in:salvaged > held:free\nunpriced:hauler 1 in:salvaged > held:free"
        served = 48, "equip", "purpose=foundry", "item:hauler 1 held:free > held:service lot=ship-1\nunpriced:hauler 1 held:free > held:service lot=ship-1 allocated"
        self.assertEqual([self.fed(*rows, dug=dug, ore=ore) for rows in ((wreck, served), (wreck,))], [("feeds", "goods-went-on"), ("unknown", "no-goal-set")])

    def test_work_that_was_paid_for_the_job_of_somebody_else_has_fed_it(self):
        for lot, end in (("job-1", "asset:wip"), ("build-1", "asset:plant:building")):
            begun = 40, "begin", "purpose=foundry", f"count 1 memo:contra > memo:open:job lot={lot}"
            paid = 48, "spend", "purpose=mine", f"cr 30 asset:cash place=treasury > {end}:labor lot={lot}"
            done = 60, "finish", "purpose=foundry", f"cr 30 {end}:labor lot={lot} > asset:plant item=smelter lot={lot} allocated"
            for rows in ((begun, paid), (begun, paid, done)):
                self.assertEqual(self.fed(*rows), ("feeds", "goods-went-on"), (lot, len(rows)))

    def test_what_is_built_in_has_fed_the_builder_and_a_ship_that_was_bought_has_not(self):
        begun = self.job(to="asset:plant:building:goods lot=build-1", held="held:job lot=build-1")
        done = 60, "finish", "purpose=foundry", "cr 50 asset:plant:building:goods lot=build-1 > asset:plant item=smelter lot=build-1 allocated\nitem:ore 25 held:job lot=build-1 > out:spent\nitem:smelter 1 in:made > held:service lot=build-1"
        for rows in ((begun,), (begun, done)):
            self.assertEqual(self.fed(*rows), ("feeds", "goods-went-on"))
        ship = lambda to, held: (30, "buy", "purpose=mine party=kestrel", f"cr 160 asset:cash place=treasury > {to}\nitem:hauler 1 in:bought > {held}")
        served = 60, "equip", "purpose=foundry", "cr 160 asset:stock item=hauler > asset:plant item=hauler lot=ship-1 allocated\nitem:hauler 1 held:free > held:service lot=ship-1"
        self.assertEqual(self.fed(ship("asset:plant item=hauler lot=ship-1", "held:service lot=ship-1")), ("unknown", "no-goal-set"))
        self.assertEqual(self.fed(ship("asset:stock item=hauler", "held:free"), served), ("feeds", "goods-went-on"))

    def test_a_job_that_began_a_week_ago_was_fed_a_week_ago(self):
        more = 200, "mine", "purpose=mine", "item:ore 5 in:mined > held:free"
        for level, verdict in (("standing", ("unknown", "no-goal-set")), ("order", ("feeds", "goods-went-on"))):
            works = [purpose("mine", None, "make", level), purpose("foundry", None, "make")]
            self.assertEqual(self.fed(self.job(), more, works=works, start=168, stop=336), verdict)
            self.assertEqual(self.fed(self.job("mine"), more, works=works, start=168, stop=336), ("unknown", "no-goal-set"))
        self.assertEqual(self.fed(self.job(hour=190), more, works=works[1:] + [purpose("mine", None, "make")], start=168, stop=336), ("feeds", "goods-went-on"))


class Standard(Case):
    def week(self):
        books = Desk(26000)
        books.add("water", 0, "open", "place=aurora", "cr 4000 equity:opening > asset:stock item=water\nitem:water 4 in:opening > held:free")
        books.add("guests", 20, "sell", "place=aurora purpose=guest-water party=guest", """
            cr 6000 revenue:service item=water > asset:cash place=treasury
            cr 4000 asset:stock item=water > expense:goods item=water allocated
            item:water 4 held:free > out:sold""")
        books.add("upkeep", 21, "spend", "place=aurora purpose=guest-water", "cr 200 asset:cash place=treasury > expense:upkeep")
        books.add("serve", 22, "work", "place=aurora purpose=guest-water actor=pilot-1", f"ms {2 * HOURS} time:available > time:work")
        books.add("trip", 30, "spend", "place=borealis purpose=borealis-run", "cr 3500 asset:cash place=treasury > expense:fuel")
        books.add("fly", 35, "work", "place=borealis purpose=borealis-run actor=pilot-1", f"ms {5 * HOURS} time:available > time:travel")
        books.add("crates", 35, "achieve", "place=borealis purpose=borealis-run", "metric:crates 20 outcome:measured > outcome:achieved")
        books.add("guards", 50, "spend", "place=quarry purpose=quarry-watch", "cr 2000 asset:cash place=treasury > expense:labor")
        books.add("stand", 62, "work", "place=quarry purpose=quarry-watch actor=pilot-2", f"ms {12 * HOURS} time:available > time:work")
        books.add("days", 62, "achieve", "place=quarry purpose=quarry-watch", "metric:watch-days 3 outcome:measured > outcome:achieved")
        books.add("theft", 70, "lose", "place=aurora", "cr 1100 asset:cash place=treasury > expense:loss:theft")
        books.add("support", 80, "earn", "", "cr 500 revenue:support > asset:cash place=treasury")
        return books, policy([purpose("guest-water", None, "earn"), purpose("borealis-run", None, "move", "order", goals=[("crates", 20)]),
            purpose("quarry-watch", None, "defend", goals=[("watch-days", 7)])], uses=[("water", None, "supply")])

    def test_the_week_of_section_607(self):
        page = self.flows(*self.week())
        self.assertEqual(amounts(of(page["sources"], unit="cr"), "nature"), {"opening": 30000, "earned": 6500})
        self.assertEqual(amounts(of(page["ends"], unit="cr"), "end"), {"sold": 4000, "used": 5700, "lost": 1100, "held": 25700})
        self.assertEqual({row["id"]: (row["verdict"], int(row["result"]), int(row["ownMs"])) for row in page["purposes"]}, {
            "guest-water": ("pays", 1800, 2 * HOURS), "borealis-run": ("serves", -3500, 5 * HOURS), "quarry-watch": ("costs", -2000, 12 * HOURS), "unassigned": ("unknown", -600, 0)})
        self.assertEqual(self.purpose(page, "borealis-run")["perUnit"], [{"metric": "crates", "cost": "175", "result": "-175"}])

    def test_the_week_of_section_607_cut_by_place(self):
        [cut] = of(self.flows(*self.week())["cuts"], by="place")
        rows = {row["id"]: tuple(int(row[key]) for key in ("back", "used", "lost", "result", "capital")) for row in cut["rows"]}
        self.assertEqual(rows, {"aurora": (6000, 4200, 1100, 700, 0), "borealis": (0, 3500, 0, -3500, 0), "quarry": (0, 2000, 0, -2000, 0), None: (500, 0, 0, 500, 0), "treasury": (0, 0, 0, 0, 25700)})

    def test_what_each_place_ties_up_stands_beside_its_result(self):
        books = Desk(5)
        books.add("dock", 0, "open", "place=aurora lot=dock-1", "cr 1600 equity:opening > asset:plant item=dock")
        books.add("wear", 9, "wear", "place=aurora lot=dock-1 purpose=store", "cr 100 asset:wear item=dock > expense:wear")
        for place, cost, fee in (("aurora", 500, 140), ("borealis", 300, 15)):
            books.add(f"stock-{place}", 0, "open", f"place={place}", f"cr {cost} equity:opening > asset:stock item=water\nitem:water 5 in:opening > held:free")
            books.add(f"berth-{place}", 9, "earn", f"place={place} purpose=store party=guest", f"cr {fee} revenue:service > asset:receivable lot=bill-1 place=-")
        cuts = {cut["by"]: {row["id"]: (int(row["result"]), int(row["capital"])) for row in cut["rows"]} for cut in self.flows(books, RULES)["cuts"]}
        self.assertEqual(cuts["place"], {"aurora": (40, 2000), "borealis": (15, 300), "treasury": (0, 5), None: (0, 155)})
        self.assertEqual({name: cuts["item"][name][1] for name in ("dock", "water")}, {"dock": 1500, "water": 800})
        self.assertEqual(cuts["party"], {"guest": (155, 155), None: (-100, 2305)})

    def test_what_a_pilot_holds_is_unknown_unless_the_policy_lists_their_places(self):
        books = Desk(1000)
        for place, amount in (("wallet-1", 400), ("locker-4", 60)):
            books.add(f"open-{place}", 0, "open", f"place={place}", f"cr {amount} equity:opening > asset:cash")
        books.add("open-bill", 0, "open", "party=vega", "cr 200 equity:opening > asset:receivable lot=bill-1")
        books.add("supply", 84, "buy", "place=hold-1 purpose=store party=vega actor=pilot-1", "cr 100 asset:cash place=treasury > asset:stock item=water\nitem:water 5 in:bought > held:free")
        for pilot in ("pilot-2", "pilot-3"):
            books.add(f"work-{pilot}", 84, "work", f"place=aurora purpose=store actor={pilot}", f"ms {HOURS} time:available > time:work")
        rules = policy([purpose("store", None, "support")], parties=[("pilot-4", "member"), ("pilot-5", "member")])
        rules["places"] += [{"id": name, "parent": parent, "kind": "account"} for name, parent in (("wallet-1", "pilot-1"), ("hold-1", "ship-1"), ("ship-1", "pilot-1"),
            ("pilot-1", "pilot-2"), ("pilot-2", None), ("locker-4", "pilot-4"), ("locker-5", "pilot-5"))]
        page = self.flows(books, rules)
        cuts = {cut["by"]: {row["id"]: (row["capital"], row["average"]) for row in cut["rows"]} for cut in page["cuts"]}
        self.assertEqual(cuts["pilot"], {"pilot-1": ("500", "450"), "pilot-2": ("0", "0"), "pilot-3": (None, None), "pilot-4": ("60", "60"), "pilot-5": ("0", "0"), None: ("1100", "1150")})
        self.assertEqual({name: cuts["place"][name] for name in ("wallet-1", "hold-1", "locker-4", "treasury")}, {"wallet-1": ("400", "400"), "hold-1": ("100", "50"), "locker-4": ("60", "60"), "treasury": ("900", "950")})
        few = json.loads(answer(*self.files(books, rules), "--rows", "3"))
        [cut] = of(few["cuts"], by="pilot")
        self.assertEqual([(row["id"], row["capital"], row.get("merged")) for row in cut["rows"]], [("pilot-2", "0", None), ("pilot-3", None, None), (None, "1660", "4")])

    def test_work_that_only_one_pilot_does_is_marked(self):
        books = Desk()
        for name, hour, about, hours in (("old-help", 20, "purpose=watch actor=pilot-2", 5), ("watch", 30, "purpose=watch actor=pilot-1", 4), ("haul", 31, "purpose=haul actor=pilot-1", 3),
                ("errand", 33, "actor=pilot-2", 2)):
            books.add(name, hour, "work", "place=quarry " + about, f"ms {hours * HOURS} time:available > time:work")
        books.add("toll", 34, "spend", "place=quarry purpose=haul actor=pilot-2", "cr 10 asset:cash place=treasury > expense:fee")
        page = self.flows(books, policy([purpose("watch", None, "defend"), purpose("haul", None, "move")], start=24))
        self.assertEqual({row["pilot"]: [(work["purpose"], int(work["amount"]) // HOURS, work["alone"]) for work in row["purposes"]] for row in page["pilots"]},
            {"pilot-1": [("watch", 4, True), ("haul", 3, False)], "pilot-2": [(None, 2, True)]})

    def test_the_leaks_of_the_week_of_section_607(self):
        page = self.flows(*self.week())
        self.assertEqual([(row["kind"], row["purpose"], row["unit"], row["amount"]) for row in page["findings"]], [
            ("goal-missed", "quarry-watch", "cr", "2000"), ("loss", None, "cr", "1100")])

    def shelved(self, weeks, *uses, more=lambda books: None):
        books = Desk(400000)
        books.buy("stock", 0, "plate", 1060, 318000)
        for week, units in enumerate((20, 30, 10)[:weeks]):
            books.add(f"use-{week}", 168 * week + 24, "use", "place=aurora purpose=store", f"""
                cr {300 * units} asset:stock item=plate > expense:supplies item=plate allocated
                item:plate {units} held:free > out:used""")
        more(books)
        page = self.flows(books, policy([purpose("store", None, "support")], start=168 * (weeks - 1), stop=168 * weeks, uses=uses))
        return [(row["amount"], row["native"]["amount"], row.get("forUse"), row["sinceMs"]) for row in page["findings"] if row["kind"] == "still-stock"]

    def test_the_word_for_use_covers_what_three_periods_used(self):
        self.assertEqual(self.shelved(3, ("plate", "aurora", "supply")), [("282000", "940", "60", str(360 * HOURS))])
        self.assertEqual(self.shelved(3, ("plate", None, "supply")), [("282000", "940", "60", str(360 * HOURS))])
        for uses in ((), (("plate", "borealis", "supply"),), (("plate", "aurora", "sale"),)):
            self.assertEqual(self.shelved(3, *uses), [("300000", "1000", None, str(360 * HOURS))])

    def raids(self, *losses):
        books = Desk(100000)
        for at, (name, place, amount) in enumerate(losses):
            books.add(f"raid-{at + 1}", 10 + at, "lose", f"place={place} purpose={name}", f"cr {amount} asset:cash place=treasury > expense:loss:piracy")
        page = self.flows(books, {**policy([purpose(name, None, "defend") for name in ("north", "south")]), "materiality": "1000"})
        return [(row["amount"], row["cases"], row["purpose"], row["place"], row.get("rest", False), row["share"]["of"], row["entries"]) for row in page["findings"] if row["kind"] == "loss"]

    def test_small_amounts_stand_together_and_keep_what_they_share(self):
        large = ("5000", "1", "north", "quarry", False, "cost-of-the-purpose", ["raid-1"])
        self.assertEqual(self.raids(("north", "quarry", 5000), ("south", "aurora", 300), ("north", "aurora", 200)),
            [large, ("500", "2", None, "aurora", True, "everything-put-in", ["raid-2", "raid-3"])])
        self.assertEqual(self.raids(("north", "quarry", 5000), ("south", "aurora", 300), ("south", "borealis", 200), ("south", "foundry", 999)),
            [large, ("1499", "3", "south", None, True, "everything-put-in", ["raid-2", "raid-3", "raid-4"])])

    def test_one_small_amount_alone_stays_what_it_is(self):
        self.assertEqual(self.raids(("north", "quarry", 5000), ("south", "aurora", 300)),
            [("5000", "1", "north", "quarry", False, "cost-of-the-purpose", ["raid-1"]), ("300", "1", "south", "aurora", False, "cost-of-the-purpose", ["raid-2"])])

    def test_at_most_five_rows_of_a_kind_are_told_apart(self):
        rows = self.raids(*(("south", place, 1000 + at) for at, place in enumerate(("aurora", "borealis", "foundry", "quarry", "treasury", "dock", "yard"))))
        self.assertEqual([(row[0], row[1], row[4]) for row in rows], [("2001", "2", True), *((str(1006 - at), "1", False) for at in range(5))])

    def test_a_short_period_calls_nothing_still_before_half_the_idle_limit(self):
        def still(day, idle=None):
            books = Desk()
            books.buy("salt", 1, "salt", 10, 100)
            rules = policy([purpose("store", None, "support")], start=24 * day - 24, stop=24 * day)
            page = self.flows(books, {**rules, "limits": {"idleMs": str(24 * idle * HOURS)}} if idle else rules)
            return [row["sinceMs"] for row in page["findings"] if row["kind"] == "still-stock"]

        self.assertEqual([still(day) for day in (1, 2, 3, 4, 9)], [[], [], [], [str(HOURS)], [str(HOURS)]])
        self.assertEqual([still(day, 2) for day in (1, 2, 3)], [[], [str(HOURS)], [str(HOURS)]])

    def test_what_waits_for_a_job_is_asked_about_with_the_job(self):
        for cost, word, asked in ((0, "job", [("still-stock", None, "5000"), ("unfinished-job", "job-1", "5000")]), (0, "contract", [("still-stock", None, "10000")])):
            for own in (cost, 5000):
                books = Desk(100000)
                books.buy("plates", 1, "plate", 20, 10000)
                books.aside("queue", 2, "plate", 10, "job-1", own, word)
                page = self.flows(books, RULES)
                self.assertEqual(sorted((row["kind"], row["lot"], row["amount"]) for row in page["findings"]), asked)
                self.assertEqual([(row["what"], row["amount"], row["entries"]) for row in self.purpose(page, "store")["waiting"] if row["unit"] == "cr"], [("work-in-progress", "5000", ["queue"])] * (word == "job"))

    def test_a_sale_or_a_round_trip_is_no_use(self):
        kept = ("plate", "aurora", "supply")
        def sold(books):
            books.sell("sale", 340, "plate", 100, 30000, 50000)
        def round_trip(books):
            for at in (180, 440):
                books.add(f"leave-{at}", at, "begin", f"purpose=store lot=run-{at}", """
                    cr 60000 asset:stock item=plate place=aurora lot=- > asset:stock item=plate allocated
                    item:plate 200 held:free place=aurora lot=- > held:transit""")
                books.add(f"back-{at}", at + 9, "yield", f"purpose=store lot=run-{at}", """
                    cr 60000 asset:stock item=plate > asset:stock item=plate place=aurora lot=- allocated
                    item:plate 200 held:transit > held:free place=aurora lot=-""")
        self.assertEqual(self.shelved(3, kept, more=sold), [("252000", "840", "60", str(360 * HOURS))])
        self.assertEqual(self.shelved(3, kept, more=round_trip), [("282000", "940", "60", str(360 * HOURS))])
        self.assertEqual(self.shelved(3, more=round_trip), [("300000", "1000", None, str(360 * HOURS))])

    def test_goods_sent_on_are_used_here_as_far_as_somebody_used_them_up(self):
        def sent(there, word="expense:supplies", how="out:used"):
            def more(books):
                books.carry("on", 345, "plate", 100, 30000, "aurora", "borealis")
                books.carry("back", 346, "plate", 30, 9000, "borealis", "aurora")
                if there:
                    books.add("there", 347, "use", "place=borealis purpose=store", f"cr {300 * there} asset:stock item=plate > {word} item=plate allocated\nitem:plate {there} held:free > {how}")
            return more
        for more, used in ((sent(0), 60), (sent(40), 60 + 40), (sent(70), 60 + 70), (sent(70, "expense:goods", "out:sold"), 60), (sent(70, "asset:wip:goods lot=job-9", "out:spent lot=job-9"), 60 + 70)):
            [row] = [row for row in self.shelved(3, ("plate", "aurora", "supply"), more=more) if row[2]]
            self.assertEqual(row, (str(300 * (1000 - 100 + 30 - used)), str(930 - used), str(used), str(360 * HOURS)))

    def harbor(self, named=True):
        books = Desk(50000)
        fleet = [("ship-1", "hauler", 4000, 1), ("ship-2", "hauler", 4000, 1), ("ship-3", "hauler", 3000, 2), ("ship-4", "hauler", 2000, 3), ("ship-5", "hauler", 1000, 90), ("ship-6", "hauler", 1500, 4),
            ("ship-7", "hauler", 2500, 5), ("ship-8", "hauler", 1200, 6), ("hall-1", "hall", 6000, 7), ("mill-1", "mill", 800, 8), ("mill-2", "mill", 700, 8), ("scout-1", "scout", 0, 9), ("scout-2", "scout", 0, 9)]
        for lot, item, cost, hour in fleet:
            paid = f"cr {cost} asset:cash place=treasury > asset:plant item={item} lot={lot}\n" if cost else ""
            books.add(lot, hour, "buy" if cost else "gain", f"place={'foundry' if item == 'mill' else 'aurora'} purpose=fleet party=vega", f"{paid}item:{item} 1 {'in:bought' if cost else 'in:given'} > held:service lot={lot}")

        def begin(name, hour, lot, with_, shell="run"):
            busy = f"\ncount 1 memo:contra lot={with_} > memo:open:busy lot={with_}" if with_ and named else ""
            books.add(name, hour, "begin", "place=aurora purpose=fleet", f"count 1 memo:contra lot={lot} > memo:open:{shell} lot={lot}{busy}")

        def close(name, hour, lot, with_, shell="run"):
            busy = f"\ncount 1 memo:open:busy lot={with_} > memo:contra lot={with_}" if with_ and named else ""
            books.add(name, hour, "close", "place=aurora purpose=fleet", f"count 1 memo:open:{shell} lot={lot} > memo:contra lot={lot}{busy}")

        books.add("wear", 20, "wear", "place=aurora purpose=fleet lot=ship-2", "cr 500 asset:wear item=hauler lot=ship-2 > expense:wear")
        for name, start, stop, lot, with_, shell in (("a", 100, 110, "trip-1", "ship-1", "run"), ("c", 10, 20, "trip-3", "ship-3", "run"), ("d", 50, None, "trip-4", "ship-4", "run"), ("m", 95, 99, "job-1", "mill-1", "job"),
                ("s", 101, 102, "trip-5", "scout-1", "run"), ("nobody", 103, 104, "trip-6", None, "run")):
            begin(name + "-out", start, lot, with_, shell)
            if stop: close(name + "-back", stop, lot, with_, shell)
        if named:
            books.add("ferry", 120, "move", "purpose=fleet lot=ship-6", """
                cr 1500 asset:plant item=hauler lot=ship-6 place=aurora > asset:plant item=hauler lot=ship-6 place=borealis allocated
                item:hauler 1 held:service lot=ship-6 place=aurora > held:service lot=ship-6 place=borealis""")
            books.add("guard", 100, "work", "place=aurora purpose=fleet lot=ship-7 actor=pilot-1", f"ms {HOURS} time:available > time:work")
        books.add("gone", 130, "sell", "place=aurora purpose=fleet party=vega", """
            cr 1200 asset:plant item=hauler lot=ship-8 > asset:cash place=treasury
            item:hauler 1 held:service lot=ship-8 > out:sold""")
        return books

    def parked(self, page):
        self.assertTrue(all(row["holds"] for row in page["checks"]))
        return {(row["item"], row["place"]): (row["unit"], int(row["amount"]), row["cases"], int(row["sinceMs"]) // HOURS, [(lot["lot"], int(lot["amount"]), int(lot["sinceMs"]) // HOURS) for lot in row["lots"]], row["entries"])
            for row in page["findings"] if row["kind"] == "idle-asset"}

    def test_ships_and_machines_that_nobody_uses(self):
        rules = policy([purpose("fleet", None, "support")])
        page = self.flows(self.harbor(), rules)
        self.assertEqual(self.parked(page), {
            ("hauler", "aurora"): ("cr", 3500 + 3000, "2", 1, [("ship-2", 3500, 1), ("ship-3", 3000, 20)], ["ship-2", "ship-3", "c-back"]),
            ("mill", "foundry"): ("cr", 700, "1", 8, [("mill-2", 700, 8)], ["mill-2"]),
            ("scout", "aurora"): ("item:scout", 1, "1", 9, [("scout-2", 0, 9)], ["scout-2"])})
        known = 4000 + 3500 + 3000 + 2000 + 1000 + 1500 + 2500 + 800 + 700
        self.assertEqual({row["what"]: (row["by"], row["unit"], int(row["amount"]), int(row["known"])) for row in page["attributed"] if row["what"] in ("trips", "assets")},
            {"trips": ("ship", "count", 5, 4), "assets": ("use", "cr", known + 6000, known)})

    def test_no_ship_is_called_idle_before_half_the_idle_limit(self):
        for start, wanted in ((48, {}), (72, {("hauler", "aurora"): ["ship-1", "ship-2", "ship-7", "ship-6", "ship-8"], ("mill", "foundry"): ["mill-2"]})):
            page = self.flows(self.harbor(), policy([], start=start, stop=start + 24))
            self.assertEqual({key: [lot[0] for lot in row[4]] for key, row in self.parked(page).items()}, wanted)

    def test_books_that_name_no_ship_say_only_that(self):
        page = self.flows(self.harbor(named=False), policy([purpose("fleet", None, "support")]))
        self.assertEqual(self.parked(page), {})
        self.assertEqual({row["what"]: (int(row["amount"]), int(row["known"])) for row in page["attributed"] if row["what"] in ("trips", "assets")}, {"trips": (5, 0), "assets": (25000, 0)})

    def test_books_younger_than_three_periods_leave_the_word_alone(self):
        self.assertEqual(self.shelved(2, ("plate", "aurora", "supply")), [])
        self.assertEqual(self.shelved(2), [("303000", "1010", None, str(192 * HOURS))])

    def dear(self, write, *asks, start=0):
        books = Desk(400000)
        write(books)
        page = self.flows(books, policy([purpose("store", None, "support")], start=start, quotes=[(item, place, side, price, depth, hour) for item, place, side, price, depth, hour in asks]))
        return [(row["kind"], row["place"], int(row["amount"]), int(row["native"]["amount"]), int(row["share"]["amount"]), row["entries"]) for row in page["findings"] if row["kind"].startswith("dear-")]

    def dig(self, books, name="ore", hour=10, units=40, cost=240):
        books.add(f"{name}-fuel", hour - 5, "use", f"place=quarry purpose=store lot={name}", f"cr {cost} asset:cash place=treasury lot=- > asset:wip:fuel")
        books.add(name, hour, "yield", f"place=foundry purpose=store lot={name}", f"""
            cr {cost} asset:wip:fuel place=quarry > asset:stock item=ore lot=- allocated
            item:ore {units} in:mined > held:free lot=-""")

    def haul(self, books, target, fuel=50):
        books.buy("plates", 1, "plate", 10, 1000)
        books.add("leave", 2, "begin", "purpose=store lot=run-1", """
            cr 1000 asset:stock item=plate place=aurora lot=- > asset:stock item=plate allocated
            item:plate 10 held:free place=aurora lot=- > held:transit""")
        books.add("burn", 2, "use", "purpose=store lot=run-1", f"cr {fuel} asset:cash place=treasury lot=- > asset:wip:fuel")
        books.add("land", 9, "yield", f"purpose=store lot=run-1", f"""
            cr 1000 asset:stock item=plate > asset:stock item=plate place={target} lot=- allocated
            cr {fuel} asset:wip:fuel > asset:stock item=plate place={target} lot=- allocated
            item:plate 10 held:transit > held:free place={target} lot=-""")

    def test_ore_that_was_dug_for_more_than_its_ask_there(self):
        self.assertEqual(self.dear(self.dig, ("ore", "foundry", "ask", 5, 30, 12)), [("dear-fetch", "foundry", 180 - 150, 30, 240, ["ore"])])
        for ask in (("ore", "foundry", "ask", 6, 30, 12), ("ore", "aurora", "ask", 1, 30, 12), ("ore", "foundry", "bid", 5, 30, 12), ("ore", "foundry", "ask", 5, 30, 35)):
            self.assertEqual(self.dear(self.dig, ask), [], ask)

    def test_one_offer_is_held_against_no_more_units_than_it_has(self):
        def twice(books):
            self.dig(books)
            self.dig(books, "more", 11, 10, 100)
        self.assertEqual(self.dear(twice, ("ore", "foundry", "ask", 5, 45, 12)), [("dear-fetch", "foundry", 240 - 200 + 50 - 25, 45, 340, ["ore", "more"])])
        self.assertEqual(self.dear(twice, ("ore", "foundry", "ask", 5, 45, 12), start=10.5), [("dear-fetch", "foundry", 100 - 50, 10, 100, ["more"])])

    def test_goods_that_were_carried_there_for_more_than_their_ask_there(self):
        self.assertEqual(self.dear(lambda books: self.haul(books, "borealis"), ("plate", "borealis", "ask", 104, 4, 9), ("plate", "aurora", "ask", 90, 4, 9)),
            [("dear-fetch", "borealis", 420 - 416, 4, 1050, ["land"])])

    def test_goods_that_came_back_were_not_fetched(self):
        self.assertEqual(self.dear(lambda books: self.haul(books, "aurora"), ("plate", "aurora", "ask", 90, 4, 9)), [])

    def against(self, *deals):
        books = Desk(400000)
        books.add("shelf", 0, "open", "place=aurora", "cr 500 equity:opening > asset:stock item=crate\nitem:crate 100 in:opening > held:free")
        for number, (side, units, credits, who) in enumerate(deals):
            books.add(f"{side}-{number}", number + 1, side, f"place=aurora party=vega {who}", f"""
                cr {credits} asset:cash place=treasury > asset:stock item=crate
                item:crate {units} in:bought > held:free""" if side == "buy" else f"""
                cr {credits} revenue:goods item=crate > asset:cash place=treasury
                item:crate {units} held:free > out:sold""")
        rows = of(self.flows(books, RULES)["findings"], kind="crossed-trades")
        self.assertEqual([row["place"] for row in rows], ["aurora"] * len(rows))
        return [(int(row["native"]["amount"]), int(row["amount"]), sorted(row["entries"])) for row in rows]

    def test_pilots_who_buy_for_more_than_others_of_us_sell(self):
        one, two = "actor=pilot-1 purpose=store", "actor=pilot-2 purpose=store"
        bought = ("buy", 10, 100, one)
        self.assertEqual(self.against(bought, ("sell", 8, 56, two)), [(8, 8 * (10 - 7), ["buy-0", "sell-1"])])
        self.assertEqual(self.against(bought, ("sell", 8, 56, "purpose=store")), [(8, 8 * (10 - 7), ["buy-0", "sell-1"])])
        self.assertEqual(self.against(bought, ("sell", 8, 56, one), ("sell", 2, 14, two)), [(2, 2 * (10 - 7), ["buy-0", "sell-1", "sell-2"])])
        self.assertEqual(self.against(("buy", 10, 100, "purpose=store"), ("sell", 8, 56, "purpose=shop")), [(8, 8 * (10 - 7), ["buy-0", "sell-1"])])
        self.assertEqual(self.against(bought, ("sell", 8, 56, one)), [])
        self.assertEqual(self.against(bought, ("sell", 8, 56, "actor=pilot-1 purpose=shop")), [])
        self.assertEqual(self.against(("buy", 10, 100, "purpose=store"), ("sell", 8, 56, "purpose=store")), [])
        self.assertEqual(self.against(bought, ("sell", 8, 88, two)), [])

    def test_a_ship_that_was_built_for_more_than_its_ask_there(self):
        journal, rules = yard(100000)
        for ask, wanted in ((("aurora", "ask", 60000, 1, 72), [("dear-make", "trade", "aurora", "hauler", "20000", ["launch"])]), (("aurora", "ask", 80000, 1, 72), []), (("borealis", "ask", 60000, 1, 72), [])):
            page = self.flows(journal, {**rules, "quotes": policy([], quotes=[("hauler", *ask)])["quotes"]})
            self.assertEqual([tuple(row[key] for key in ("kind", "purpose", "place", "item", "amount", "entries")) for row in page["findings"]], wanted, ask)

    def test_a_ship_that_flies_somewhere_was_not_fetched(self):
        journal = Journal()
        journal.add("open", 0, "open", "place=aurora", f"{OPENING}\ncr 80000 equity:opening > asset:plant item=hauler lot=ship-9\nitem:hauler 1 in:opening > held:service lot=ship-9")
        journal.add("fly", 5, "move", "purpose=trade lot=ship-9", """
            cr 80000 asset:plant item=hauler place=aurora > asset:plant item=hauler place=borealis allocated
            item:hauler 1 held:service place=aurora > held:service place=borealis""")
        page = self.flows(journal, policy([purpose("trade", None, "move")], quotes=[("hauler", "borealis", "ask", 60000, 1, 5)]))
        self.assertEqual([row["kind"] for row in page["findings"]], ["idle-asset"])

    def test_a_pilot_who_buys_a_ship_for_more_than_another_of_us_sells_one(self):
        for who, price, wanted in (("pilot-2", 50000, [("aurora", "hauler", "30000", "1", ["bought", "sold"])]), ("pilot-1", 50000, []), ("pilot-2", 80000, []), ("pilot-2", 30000, [("aurora", "hauler", "50000", "1", ["bought", "sold"])])):
            journal = Journal()
            journal.add("open", 0, "open", "place=aurora", f"{OPENING}\ncr 40000 equity:opening > asset:plant item=hauler lot=ship-9\nitem:hauler 1 in:opening > held:service lot=ship-9")
            journal.add("bought", 5, "buy", "place=aurora purpose=trade party=vega actor=pilot-1", """
                cr 80000 asset:cash place=treasury > asset:plant item=hauler lot=ship-10
                item:hauler 1 in:bought > held:service lot=ship-10""")
            ship(journal, "sold", 7, 40000, price, f"vega actor={who}")
            rows = of(self.flows(journal, policy([purpose("trade", None, "earn")]))["findings"], kind="crossed-trades")
            self.assertEqual([(row["place"], row["item"], row["amount"], row["native"]["amount"], sorted(row["entries"])) for row in rows], wanted, (who, price))

    def hired(self, least, write, *purposes):
        books = Desk()
        write(books)
        rules = policy(list(purposes) or [purpose("store", None, "earn")], hourly=least)
        page = self.flows(books, rules)
        self.assertEqual(page["limits"]["perHour"], least and str(least))
        return [(row["purpose"], int(row["amount"]), int(row["share"]["amount"]), int(row["timeMs"]) / HOURS, int(row["perHour"]), row["entries"]) for row in page["findings"] if row["kind"] == "low-per-hour"]

    def shift(self, hours=4, earned=1000, spent=0, name="store", more=""):
        def write(books):
            books.add(f"{name}-shift", 5, "work", f"place=aurora purpose={name} actor=pilot-1", f"ms {hours * HOURS} time:available > time:work")
            if earned:
                books.add(f"{name}-paid", 6, "earn", f"place=aurora purpose={name} party=guest", f"cr {earned} revenue:service > asset:cash place=treasury")
            if spent:
                books.add(f"{name}-cost", 6, "spend", f"place=aurora purpose={name}", f"cr {spent} asset:cash place=treasury > expense:upkeep")
            if more:
                books.add(f"{name}-more", 7, "gap", f"place=aurora purpose={name}", more)
        return write

    def test_work_that_brings_less_for_an_hour_than_the_policy_asks(self):
        short = lambda least: [("store", 4 * least - 1000, 4 * least, 4, 250, ["store-shift"])]
        self.assertEqual([self.hired(least, self.shift()) for least in (None, 250, 251, 300)], [[], [], short(251), short(300)])
        self.assertEqual(self.hired(300, self.shift(2, 100, 500)), [("store", 600, 600, 2, -200, ["store-shift"])])
        self.assertEqual(self.hired(300, self.shift(), purpose("store", None, "serve", goals=[("guests", 1)])), [])

    def test_an_amount_that_may_belong_to_the_work_leaves_the_hour_open(self):
        self.assertEqual(self.hired(300, self.shift(more="cr 200 equity:unidentified > asset:cash place=treasury unexplained")), [])
        self.assertEqual(self.hired(300, self.shift(more="cr 199 equity:unidentified > asset:cash place=treasury unexplained")), [("store", 200, 1200, 4, 250, ["store-shift"])])

    def test_a_parent_is_asked_only_about_the_hours_that_its_parts_did_not_tell(self):
        parts = [purpose("shop", None, "earn", "initiative"), purpose("store", "shop", "earn"), purpose("desk", "shop", "earn")]
        def both(books, hours, earned):
            self.shift()(books)
            self.shift(hours, earned, name="desk")(books)
        self.assertEqual(self.hired(300, lambda books: both(books, 1, 2000), *parts), [("store", 200, 1200, 4, 250, ["store-shift"])])
        def above(books):
            self.shift()(books)
            self.shift(2, 0, name="shop")(books)
        self.assertEqual(self.hired(300, above, *parts), [("shop", 600, 1800, 6, 167, ["shop-shift", "store-shift"]), ("store", 200, 1200, 4, 250, ["store-shift"])])

    def test_the_hours_that_came_with_the_goods_count(self):
        def sold(books):
            books.add("dig", 1, "work", "place=quarry purpose=mine lot=trip actor=pilot-1", f"ms {3 * HOURS} time:available > time:work")
            books.add("land", 2, "yield", "place=aurora purpose=mine lot=trip", "item:ore 10 in:mined > held:free lot=-")
            books.add("stand", 3, "work", "place=aurora purpose=store actor=pilot-1", f"ms {HOURS} time:available > time:work")
            books.add("sale", 4, "sell", "place=aurora purpose=store party=guest", "cr 1000 revenue:goods item=ore > asset:cash place=treasury\nitem:ore 10 held:free > out:sold")
        rules = [purpose("mine", None, "make"), purpose("store", None, "earn")]
        self.assertEqual([self.hired(least, sold, *rules) for least in (250, 300)], [[], [("store", 200, 1200, 4, 250, ["stand", "sale"])]])

    def test_goods_that_can_be_shown_are_what_came_of_the_work(self):
        books = Desk(20000)
        books.buy("ore", 1, "ore", 40, 400, "quarry")
        books.buy("fuel", 1, "fuel", 10, 100, "quarry")
        books.add("carried", 10, "move", "purpose=haul", """
            cr 100 asset:stock item=ore place=quarry > asset:stock item=ore place=foundry allocated
            item:ore 10 held:free place=quarry > held:free place=foundry""")
        books.add("dug", 20, "yield", "place=quarry purpose=mine", "item:gem 5 in:mined > held:free")
        books.add("salt", 30, "buy", "place=aurora purpose=buyer party=vega", """
            cr 50 asset:cash place=treasury > asset:stock item=salt
            item:salt 5 in:bought > held:free""")
        books.add("map", 30, "buy", "place=aurora purpose=scout party=vega", """
            cr 70 asset:cash place=treasury > asset:stock item=map
            item:map 1 in:bought > held:free""")
        books.add("map-used", 31, "use", "place=aurora purpose=scout", """
            cr 70 asset:stock item=map > expense:supplies item=map allocated
            item:map 1 held:free > out:used""")
        books.add("started", 40, "begin", "place=quarry purpose=smelt lot=job-1", "count 1 memo:contra > memo:open:job")
        books.add("burned", 40, "use", "place=quarry purpose=smelt", """
            cr 40 asset:stock item=fuel lot=- > asset:wip:fuel lot=job-1 allocated
            item:fuel 4 held:free lot=- > out:used""")
        for at, name in enumerate(("haul", "mine", "buyer", "scout", "smelt", "watch")):
            books.add(f"{name}-hours", 50 + at, "work", f"purpose={name} actor=pilot-{at + 1}", f"ms {(at + 1) * HOURS} time:available > time:work")
        rules = [purpose(name, None, aim) for name, aim in (("store", "support"), ("haul", "move"), ("mine", "make"), ("buyer", "support"), ("scout", "explore"), ("smelt", "make"), ("watch", "defend"))]
        page = self.flows(books, policy(rules))
        self.assertEqual({row["id"]: row["because"] for row in page["purposes"] if row["id"] not in ("store", "unassigned")},
            {"haul": "goods-went-on", "mine": "no-goal-set", "buyer": "no-goal-set", "scout": "no-goal-set", "smelt": "no-goal-set", "watch": "no-goal-set"})
        self.assertEqual({(row["purpose"], row["unit"], int(row["amount"])) for row in page["findings"] if row["kind"] == "no-result"}, {("scout", "cr", 70), ("watch", "ms", 6 * HOURS)})

    def lent(self, days, due=None, paid=(), more=(), interest=(), billed=()):
        books = Desk(20000)
        books.add("lend", 24, "pay", "place=aurora purpose=store lot=loan-1 party=pilot-5", "cr 10000 asset:cash place=treasury lot=- > asset:lent" + (f"\nclock {due * 24 * HOURS} memo:contra > memo:due agreed" if due else ""))
        for day in paid:
            books.add(f"cent-{day}", 24 * day, "collect", "purpose=store lot=loan-1 party=pilot-5", "cr 1 asset:lent > asset:cash place=treasury lot=-")
        for day in more:
            books.add(f"more-{day}", 24 * day, "pay", "purpose=store lot=loan-1 party=pilot-5", "cr 1 asset:cash place=treasury lot=- > asset:lent")
        for day in interest:
            books.add(f"interest-{day}", 24 * day, "earn", "purpose=store lot=loan-1 party=pilot-5", "cr 50 revenue:interest > asset:cash place=treasury lot=-")
        for day in billed:
            books.add(f"bill-{day}", 24 * day, "earn", "purpose=store lot=loan-1 party=pilot-5", "cr 50 revenue:interest > asset:receivable")
            books.add(f"paid-{day}", 24 * day + 1, "collect", "purpose=store lot=loan-1 party=pilot-5", "cr 50 asset:receivable > asset:cash place=treasury lot=-")
        [row] = [row for row in self.flows(books, policy([purpose("store", None, "support")], stop=24 * days))["findings"] if row["kind"] == "old-claim"] or [None]
        return row and (row["pastLimit"], int(row["seenMs"]) // (24 * HOURS), row["dueMs"] and int(row["dueMs"]) // (24 * HOURS))

    def test_a_far_date_counts_for_thirty_days(self):
        self.assertEqual([self.lent(days, 300) for days in (31, 32, 38, 39)], [None, (False, 1, 300), (False, 1, 300), (True, 1, 300)])
        self.assertEqual([self.lent(days, 10) for days in (10, 11, 17, 18)], [None, (False, 1, 10), (False, 1, 10), (True, 1, 10)])

    def test_a_cent_a_week_keeps_no_claim_alive(self):
        for given in ({}, {"paid": (3,)}, {"paid": range(3, 9)}, {"more": range(3, 9)}, {"billed": (3,)}, {"paid": (3,), "more": (4,)}):
            self.assertEqual([self.lent(days, **given) for days in (8, 9)], [(False, 1, None), (True, 1, None)], given)

    def test_all_that_was_due_shows_that_a_claim_lives(self):
        for given in ({"interest": (5,)}, {"billed": (5,)}):
            self.assertEqual([self.lent(days, 60, **given) for days in (32, 35, 36, 42, 43)], [None, None, (False, 5, 60), (False, 5, 60), (True, 5, 60)], given)
        self.assertEqual([self.lent(days, 60, paid=(5,)) for days in (31, 32, 38, 39)], [None, (False, 1, 60), (False, 1, 60), (True, 1, 60)])
        self.assertEqual([self.lent(days, 4, billed=(5,)) for days in (11, 12)], [(False, 1, 4), (True, 1, 4)])

    def waits(self, books, days, *kinds, **rest):
        page = self.flows(books, policy([purpose("store", None, "support")], stop=24 * days), "--all")
        day = lambda ms: Decimal(ms) / (24 * HOURS)
        rows = [(row["lot"], row["amount"], day(row["sinceMs"])) for row in self.purpose(page, "store")["waiting"]]
        asked = {(row["lot"], row["amount"], day(row["sinceMs"]), day(row["seenMs"]), row["pastLimit"]) for row in page["findings"] if row["kind"] in ("old-claim", "overdue-debt", "late-shipment")}
        self.assertLessEqual({(row["lot"], row["what"]) for row in page["findings"] if "what" in row}, {(row["lot"], row["what"]) for row in self.purpose(page, "store")["waiting"]})
        return rows, asked

    def test_a_claim_with_a_new_name_is_as_old_as_before(self):
        def renamed(*moves):
            books = Desk(20000)
            books.add("sale", 24, "sell", "place=aurora purpose=store party=vega", "cr 500 revenue:service > asset:receivable lot=bill-1")
            for day, move in moves:
                books.add(f"new-name-{day}", 24 * day, "agree", "place=aurora purpose=store party=vega", move)
            return books
        loan = "cr 500 asset:receivable lot=bill-1 > asset:lent lot=loan-1"
        self.assertEqual(self.waits(renamed((6, loan)), 9), ([("loan-1", "500", 1)], {("loan-1", "500", 1, 1, True)}))
        self.assertEqual(self.waits(renamed((3, loan), (5, "cr 500 asset:lent lot=loan-1 > asset:lent lot=loan-2")), 8), ([("loan-2", "500", 1)], {("loan-2", "500", 1, 1, False)}))
        split = "cr 200 asset:receivable lot=bill-1 > asset:receivable lot=bill-2\ncr 100 asset:receivable lot=bill-1 > asset:advance lot=order-1"
        self.assertEqual(self.waits(renamed((6, split)), 9), ([("bill-1", "200", 1), ("bill-2", "200", 1), ("order-1", "100", 1)],
            {("bill-1", "200", 1, 1, True), ("bill-2", "200", 1, 1, True), ("order-1", "100", 1, 1, True)}))
        more = "cr 500 asset:receivable lot=bill-1 > asset:receivable lot=bill-2\ncr 70 revenue:service > asset:receivable lot=bill-2"
        rows, asked = self.waits(renamed((6, more)), 9)
        self.assertEqual((rows, asked), ([("bill-2", "570", 1)], {("bill-2", "570", 1, 1, True)}))

    def test_a_question_about_a_claim_or_a_debt_says_what_it_is(self):
        books = Desk(20000)
        for hour, account in enumerate(("asset:receivable", "asset:advance", "asset:lent")):
            books.add(f"claim-{hour}", hour, "agree", f"place=aurora purpose=store lot=deal-{hour} party=vega", f"cr {hour + 10} asset:cash place=treasury lot=- > {account}")
        for hour, account in enumerate(("liability:payable", "liability:tax", "liability:borrowed", "liability:deposit"), 3):
            books.add(f"debt-{hour}", hour, "agree", f"place=aurora purpose=store lot=deal-{hour} party=vega", f"cr {hour + 10} {account} > asset:cash place=treasury lot=-")
        page = self.flows(books, policy([purpose("store", None, "support")], stop=24 * 6))
        self.assertEqual({(row["kind"], row["what"], row["amount"]) for row in page["findings"] if "what" in row}, {("old-claim", "receivables", "10"), ("old-claim", "advances", "11"), ("old-claim", "loans", "12"),
            ("overdue-debt", "payables", "13"), ("overdue-debt", "tax-due", "14"), ("overdue-debt", "borrowings", "15"), ("overdue-debt", "deposits", "16")})

    def test_more_back_than_was_sent_is_below_zero_and_not_late(self):
        books = Desk(20000)
        books.buy("water", 1, "water", 50, 500)
        books.add("back", 5, "receive", "place=aurora purpose=store lot=trip-1", "item:water 10 held:transit > held:free lot=-")
        books.add("freed", 5, "end", "place=aurora purpose=store lot=bid-1", "cr 50 memo:committed > memo:contra agreed")
        rules = policy([purpose("store", None, "support", revisions=[(0, None, "closed", None)])], stop=24 * 12)
        page = self.flows(books, rules, "--all")
        self.assertEqual([(row["what"], row["side"], row["lot"], row["amount"]) for row in self.purpose(page, "store")["waiting"]], [("committed", "promised", "bid-1", "-50"), ("in-transit", "ours", "trip-1", "-10")])
        asked = {(row["kind"], row["unit"], row["amount"]) for row in page["findings"]}
        self.assertIn(("below-zero", "item:water", "10"), asked)
        self.assertEqual({kind for kind, _, _ in asked} & {"late-shipment", "old-claim", "overdue-debt", "closed-with-duties"}, set())

    def test_a_thing_that_secures_a_loan_is_no_claim_that_waits(self):
        books = Desk(20000)
        books.add("lend", 24, "pay", "place=aurora purpose=store lot=loan-1 party=vega", f"""
            cr 5000 asset:cash place=treasury lot=- > asset:lent
            clock {5 * 24 * HOURS} memo:contra > memo:due agreed
            cr 9000 memo:contra > memo:claimed:pledge agreed""")
        books.add("borrow", 24, "pay", "place=aurora purpose=store lot=loan-2 party=vega", f"""
            cr 7000 liability:borrowed > asset:cash place=treasury lot=-
            clock {30 * 24 * HOURS} memo:contra > memo:due agreed
            cr 8000 memo:contra > memo:exposed:pledge agreed""")
        self.assertEqual(self.waits(books, 10), ([("loan-1", "5000", 1), ("loan-2", "7000", 1)], {("loan-1", "5000", 1, 1, False)}))

    def test_what_lantern_promised_is_owed_by_lantern(self):
        def promises(status):
            books = Desk(20000)
            for hour, (lot, word, amount, due) in enumerate((("contract-1", "promised", 9000, 5), ("contract-2", "committed", 4000, 6), ("bid-1", "committed", 50, None))):
                books.add(lot, hour, "begin", f"place=aurora purpose=store lot={lot} party=vega", f"cr {amount} memo:contra > memo:{word} agreed"
                    + (f"\nclock {due * 24 * HOURS} memo:contra > memo:due agreed" if due else ""))
            return books, lambda days: policy([purpose("store", None, "support", revisions=[(0, None, status, None)])], stop=24 * days)
        books, rules = promises("active")
        page = self.flows(books, rules(10), "--all")
        self.assertEqual([(row["what"], row["side"], row["lot"], row["amount"]) for row in self.purpose(page, "store")["waiting"]],
            [("promised", "promised", "contract-1", "9000"), ("committed", "promised", "contract-2", "4000"), ("committed", "promised", "bid-1", "50")])
        asked = lambda page: {(row["kind"], row["lot"], row["amount"], row["share"]["of"], row["share"]["amount"]) for row in page["findings"]}
        self.assertEqual(asked(page), {("overdue-promise", "contract-1", "9000", "all-we-promised", "13050"), ("overdue-promise", "contract-2", "4000", "all-we-promised", "13050")})
        self.assertEqual(asked(self.flows(books, rules(5))), set())
        books, rules = promises("closed")
        self.assertEqual(asked(self.flows(books, rules(5))), {("closed-with-duties", None, "13050", "all-we-owe-and-promised", "13050")})

    def test_a_debt_with_a_new_name_is_as_old_as_before(self):
        books = Desk(20000)
        books.add("repair", 24, "buy", "place=aurora purpose=store party=vega", "cr 300 liability:payable lot=bill-1 > expense:upkeep")
        books.add("later", 24 * 6, "agree", "place=aurora purpose=store party=vega", "cr 300 liability:borrowed lot=loan-1 > liability:payable lot=bill-1")
        self.assertEqual([self.waits(books, days) for days in (9, 10)], [([("loan-1", "300", 1)], asked) for asked in (set(), {("loan-1", "300", 1, 6, False)})])

    def test_a_loan_that_pays_a_loan_is_as_old_as_the_first(self):
        def loans(*steps):
            books = Desk(20000)
            for day, lot, amount in steps:
                sides = ("asset:cash place=treasury lot=-", f"asset:lent lot={lot}")
                books.add(f"{lot}-{day}", 24 * day, "pay", "place=aurora purpose=store party=pilot-5", f"cr {abs(amount)} {' > '.join(sides if amount > 0 else sides[::-1])}")
            return books
        first = (1, "loan-1", 100)
        for steps, days, wanted in (
                ((first, (30, "loan-1", -100), (31, "loan-2", 100)), 32, {("loan-2", "100", 1, 1, True)}),
                ((first, (29, "loan-2", 100), (30, "loan-1", -100)), 32, {("loan-2", "100", 1, 1, True)}),
                ((first, (30, "loan-1", -100), (37, "loan-2", 100)), 38, {("loan-2", "100", 1, 1, True)}),
                ((first, (30, "loan-1", -100), (38, "loan-2", 100)), 39, set()),
                ((first, (30, "loan-1", -60), (31, "loan-2", 100)), 32, {("loan-1", "40", 1, 1, True), ("loan-2", "100", 1, 1, True)}),
                ((first, (30, "loan-1", -100), (31, "loan-2", 100), (60, "loan-2", -100), (61, "loan-3", 100)), 62, {("loan-3", "100", 1, 1, True)})):
            self.assertEqual(self.waits(loans(*steps), days)[1], wanted, steps)
        rows, _ = self.waits(loans(first, (30, "loan-1", -60), (31, "loan-2", 100)), 32)
        self.assertEqual(rows, [("loan-1", "40", 1), ("loan-2", "100", 1)])

    def test_what_was_settled_by_the_cutoff_raises_no_question(self):
        end = 24 * 9
        began = {"old-claim": "cr 500 revenue:service > asset:receivable", "overdue-debt": "cr 500 liability:payable > expense:upkeep",
            "overdue-promise": f"cr 500 memo:contra > memo:promised agreed\nclock {48 * HOURS} memo:contra > memo:due agreed", "unfinished-job": "cr 500 asset:stock item=fuel lot=- > asset:wip:fuel allocated",
            "late-shipment": "item:water 500 held:free item=water lot=- > held:transit", "unexplained": "cr 500 equity:unidentified lot=- > asset:cash place=treasury lot=-",
            "uncertain": "count 500 memo:contra > memo:open:uncertain"}
        ended = {"old-claim": "asset:receivable > asset:cash place=treasury lot=-", "overdue-debt": "asset:cash place=treasury lot=- > liability:payable", "overdue-promise": "memo:promised > memo:contra agreed",
            "unfinished-job": "asset:wip:fuel > asset:stock item=ore lot=- allocated", "late-shipment": "held:transit > held:free lot=-", "unexplained": "revenue:service > equity:unidentified lot=- clears=began:0",
            "uncertain": "memo:open:uncertain > memo:contra"}
        units = {"late-shipment": "item:water", "uncertain": "count"}
        for kind, opening in began.items():
            for amount, known, evidence, left in ((0, 5, True, 500), (200, 5, True, 300), (500, 5, True, 0), (500, 3, True, 500), (500, 5, False, 500)):
                books = Desk(20000)
                books.buy("water", 0, "water", 500, 500)
                books.buy("fuel", 0, "fuel", 500, 500)
                books.add("began", 1, "begin", "place=aurora purpose=store lot=deal-1 party=vega", opening)
                if amount:
                    books.add("ended", end + 4, "end", "place=aurora purpose=store lot=deal-1 party=vega", f"{units.get(kind, 'cr')} {amount} {ended[kind]}", evidence=evidence)
                page = self.flows(books, policy([purpose("store", None, "support")], stop=end, known=end + known), "--all")
                asked = [int(row["amount"]) for row in page["findings"] if row["kind"] == kind]
                self.assertEqual(asked, [left] * (left > 0), (kind, amount, known, evidence))
                row = self.purpose(page, "store")
                [told] = [line for line in row["waiting"] + row["unexplained"] if line["amount"] == "500" and "settled" in line and line["unit"] == units.get(kind, "cr")]
                self.assertEqual(int(told["settled"]), 500 - left, (kind, amount, known, evidence))

    def test_a_debt_or_a_promise_that_is_let_off_waits_no_more_but_a_claim_does(self):
        end = 24 * 9
        for kind, began, ended, left in (("overdue-debt", "cr 500 liability:payable > expense:upkeep", "cr 500 revenue:gain > liability:payable", []),
                ("overdue-promise", f"item:water 500 memo:contra > memo:promised agreed\nclock {48 * HOURS} memo:contra > memo:due agreed", "item:water 500 memo:promised > in:found agreed", []),
                ("old-claim", "cr 500 revenue:service > asset:receivable", "cr 500 asset:receivable > expense:aid", ["500"]),
                ("late-shipment", "item:water 500 held:free item=water lot=- > held:transit", "item:water 500 held:transit > out:lost", ["500"])):
            books = Desk(20000)
            books.buy("water", 0, "water", 500, 500)
            books.add("began", 1, "begin", "place=aurora purpose=store lot=deal-1 party=vega", began)
            books.add("ended", end + 4, "end", "place=aurora purpose=store lot=deal-1 party=vega", ended)
            page = self.flows(books, policy([purpose("store", None, "support")], stop=end, known=end + 5), "--all")
            self.assertEqual([row["amount"] for row in page["findings"] if row["kind"] == kind], left, kind)

    def test_the_rest_of_a_claim_is_as_old_as_what_is_left_of_it(self):
        end = 24 * 9
        books = Desk(20000)
        books.add("old", 1, "sell", "place=aurora purpose=store party=vega", "cr 500 revenue:service > asset:receivable lot=bill-1")
        books.add("new", end - 24, "sell", "place=aurora purpose=store party=vega", "cr 70 revenue:service > asset:receivable lot=bill-1")
        books.add("paid", end + 4, "collect", "place=aurora purpose=store party=vega", "cr 500 asset:receivable lot=bill-1 > asset:cash place=treasury")
        books.add("more", end + 4, "sell", "place=aurora purpose=store party=vega", "cr 900 revenue:service > asset:receivable lot=bill-1")
        for known, asked in ((end + 3, [("570", "0", True)]), (end + 5, [])):
            page = self.flows(books, policy([purpose("store", None, "support")], stop=end, known=known), "--all")
            self.assertEqual([(row["amount"], row["sinceMs"], row["pastLimit"]) for row in page["findings"] if row["kind"] == "old-claim"], [(amount, str(HOURS), late) for amount, _, late in asked])
            [told] = self.purpose(page, "store")["waiting"]
            self.assertEqual((told["amount"], told["settled"], told["sinceMs"]), ("570", "500" if not asked else "0", str(HOURS)))

    def test_goods_that_change_the_ship_are_on_the_way_since_they_left(self):
        def trip(swaps, stop):
            books = Desk(20000)
            books.buy("water", 1, "water", 10, 400)
            books.add("left", 20, "ship", "place=aurora purpose=store lot=trip-0 party=kestrel", """
                cr 400 asset:stock item=water lot=- > asset:stock item=water allocated
                item:water 10 held:free lot=- > held:transit""")
            for swap in range(swaps):
                books.add(f"swap-{swap}", 21 + swap / 4, "ship", "place=aurora purpose=store party=kestrel", f"""
                    cr 400 asset:stock item=water lot=trip-{swap} > asset:stock item=water lot=trip-{swap + 1} allocated
                    item:water 10 held:transit lot=trip-{swap} > held:transit lot=trip-{swap + 1}""")
            page = self.flows(books, policy([purpose("store", None, "support")], stop=stop))
            return [(row["lot"], row["amount"], int(row["sinceMs"]) // HOURS, row["longestMs"]) for row in page["findings"] if row["kind"] == "late-shipment"]
        self.assertEqual([trip(swaps, 23) for swaps in (0, 4)], [[], []])
        self.assertEqual([trip(swaps, 20 + 85) for swaps in (0, 4)], [[("trip-0", "10", 20, None)], [("trip-4", "10", 20, None)]])

    def berths(self, *rows, **rest):
        page = self.flows(*berths(*rows, **rest))
        told = {row["id"]: (*self.judged(page, row["id"]), int((row["whole"] or row)["result"]), int(row["range"]["low"]), int(row["range"]["high"])) for row in page["purposes"]}
        return told, [(row["amount"], row["cases"], sorted(row["entries"]), row["unjudged"]) for row in page["findings"] if row["kind"] == "same-receipt"]

    def test_one_receipt_under_two_like_entries_is_one_event_at_worst(self):
        minute = 1 / 60
        claim = {"into": "asset:receivable lot=bill-1"}
        for first, change in (({}, {}), ({}, {"hour": 10 + minute}), ({}, {"hour": 34}), ({}, {"known": 40}), (claim, {**claim, "hour": 10 + minute})):
            told, asked = self.berths(first, change, upkeep={"north": 60})
            self.assertEqual((told["north"], asked), (("unknown", "same-receipt", 40, -10, 40), [("50", "1", ["berth-0", "berth-1"], ["north"])]), change)
        for change in ({"party": "guest"}, {"actor": "pilot-2"}, {"place": "borealis"}, {"kind": "rent"}, {"receipts": ["receipt-other"]}, {"receipts": []}):
            told, asked = self.berths({}, {"hour": 10 + minute, **change}, upkeep={"north": 60})
            self.assertEqual((told["north"][2], asked), (40, []), change)
        told, asked = self.berths({}, {"amount": 51}, upkeep={"north": 60})
        self.assertEqual((told["north"], asked), (("pays", "revenue-covers-cost", 41, 41, 41), []))
        for receipts in ([["a"], ["a"], ["a"]], [["b"], ["a"], ["a", "b"]], [["a", "b"], ["b", "c"], ["c"]], [["a"], ["c"], ["a", "b"], ["c", "b"]]):
            told, asked = self.berths(*({"hour": 10 + at, "receipts": own} for at, own in enumerate(receipts)), upkeep={"north": 90})
            result, more = 50 * len(receipts) - 90, len(receipts) - 1
            self.assertEqual((told["north"], asked), (("unknown", "same-receipt", result, -40, result), [(str(50 * more), str(more), [f"berth-{at}" for at in range(more + 1)], ["north"])]), receipts)

    def test_a_deal_booked_for_two_purposes_stays_with_the_first(self):
        for first, second in (("north", "south"), ("south", "north")):
            told, asked = self.berths({"purpose": first}, {"purpose": second, "hour": 11}, upkeep={"north": 20, "south": 20})
            self.assertEqual(told, {"station": ("pays", "revenue-covers-cost", 60, 10, 60), first: ("pays", "revenue-covers-cost", 30, 30, 30), second: ("unknown", "same-receipt", 30, -20, 30)})
            self.assertEqual(asked, [("50", "1", ["berth-0", "berth-1"], [second])])
            told, asked = self.berths({"purpose": second, "hour": 11, "known": 30}, {"purpose": first, "hour": 11, "known": 12}, upkeep={"north": 20, "south": 20})
            self.assertEqual((told[first][3:], told[second][:2], told[second][3:]), ((30, 30), ("unknown", "same-receipt"), (-20, 30)))
            self.assertEqual(asked, [("50", "1", ["berth-0", "berth-1"], [second])])
        told, asked = self.berths({}, {"purpose": "south", "hour": 11}, {"hour": 12}, upkeep={"north": 20, "south": 20})
        self.assertEqual({name: row[2:] for name, row in told.items()}, {"station": (110, 10, 110), "north": (80, 30, 80), "south": (30, -20, 30)})
        self.assertEqual(asked, [("100", "2", ["berth-0", "berth-1", "berth-2"], ["south"])])
        told, asked = self.berths({}, {"purpose": "station", "hour": 11}, upkeep={"north": 20, "station": 20})
        self.assertEqual({name: row[2:] for name, row in told.items()}, {"station": (60, 10, 60), "north": (30, 30, 30), "south": (0, 0, 0)})

    def test_an_older_entry_makes_the_one_of_this_period_the_repeat(self):
        week = {"start": 168, "stop": 336}
        for older in ({"hour": 100}, {"hour": None, "known": 100}):
            told, asked = self.berths(older, {"hour": 200}, upkeep={}, **week)
            self.assertEqual((told["north"], asked), (("unknown", "same-receipt", 49, -1, 49), [("50", "1", ["berth-0", "berth-1"], ["north"])]), older)
        told, asked = self.berths({"hour": None, "known": 200}, {"hour": 200}, upkeep={}, **week)
        self.assertEqual((told["north"], asked), (("pays", "revenue-covers-cost", 49, 49, 99), []))
        for level, answer, asked in (("standing", ("costs", "nothing-sold"), []), ("order", ("unknown", "same-receipt"), [("50", "1", ["berth-0", "berth-1"], ["north"])])):
            self.assertEqual(self.berths({"hour": 100}, {"hour": 101}, upkeep={"north": 60}, level=level, **week)[1], asked, level)
            self.assertEqual(self.berths({"hour": 100}, {"hour": 101}, upkeep={"north": 60}, level=level, **week)[0]["north"], (*answer, -1, -1, -1), level)
        for upkeep, more, wanted in ((30, [], ("pays", "revenue-covers-cost", -1, -1, -1)), (60, [{"hour": 200}], ("unknown", "same-receipt", 49, -1, 49))):
            told, _ = self.berths({"hour": None, "known": 90}, {"hour": 100}, *more, upkeep={"north": upkeep}, level="order", **week)
            self.assertEqual(told["north"], wanted)

    def test_a_repeat_may_hold_the_same_line_twice(self):
        for older, known in ((100, 100), (None, 100)):
            books, twice = Desk(), "\n".join(["cr 25 revenue:service > asset:cash place=treasury"] * 2)
            books.add("berth", older, "earn", "place=aurora purpose=north party=vega", twice, known=known, receipt="receipt-berth")
            books.add("again", 200, "earn", "place=aurora purpose=north party=vega", twice, receipt="receipt-berth")
            [row] = self.flows(books, policy([purpose("north", None, "earn")], start=168, stop=336))["purposes"]
            self.assertEqual((row["result"], row["range"]["low"], row["range"]["high"], [gap["what"] for gap in row["range"]["gaps"]]), ("50", "0", "50", ["same-receipt"]), older)

    def test_days_worked_out_under_one_receipt_are_no_repeats(self):
        for hours, purposes, wanted in (((25, 49), ("north", "north"), {"north": ("costs", "cost-exceeds-revenue", -20, -20)}), ((25, 25), ("north", "north"), {"north": ("unknown", "same-receipt", -20, 40)}),
                ((25, 25), ("north", "south"), {"north": ("pays", "revenue-covers-cost", 40, 40), "south": ("costs", "nothing-sold", -60, -60)})):
            books = Desk()
            books.add("insured", 1, "begin", "place=aurora lot=policy-1 party=guest", "cr 120 asset:cash place=treasury > asset:advance\nlife:days 2 memo:contra > memo:life estimated", receipt="receipt-policy")
            books.add("berth", 10, "earn", "place=aurora purpose=north party=vega", "cr 100 revenue:service > asset:cash place=treasury")
            for day, (hour, whose) in enumerate(zip(hours, purposes)):
                books.add(f"day-{day}", hour, "wear", f"place=aurora lot=policy-1 party=guest purpose={whose}", "cr 60 asset:advance > expense:premium estimated\nlife:days 1 memo:life > memo:contra",
                    receipt="receipt-policy")
            page = self.flows(books, policy([purpose("north", None, "earn"), purpose("south", None, "earn")]))
            told = {name: (*self.judged(page, name), int(self.purpose(page, name)["result"]), int(self.purpose(page, name)["range"]["high"])) for name in wanted}
            self.assertEqual(told, wanted, (hours, purposes))

    def test_a_repeated_sale_to_a_friend_counts_with_the_worse_of_two_answers(self):
        for kind, offers, low in (("independent", [], 6000 + 10000 - 3900), ("related", [], 6000 - 8000), ("related", [(300, 10)], 6000 - 8000 + 3000), ("related", [(300, 20)], 6000 - 8000 + 6000),
                ("related", [(500, 20)], 6000 + 5000 - 3900)):
            books = Desk(5)
            books.add("plates", 0, "open", "place=aurora", "cr 8000 equity:opening > asset:stock item=plate\nitem:plate 20 in:opening > held:free")
            for name, hour, cost in (("sold", 5, 3900), ("sold-again", 6, 4100)):
                books.add(name, hour, "sell", "place=aurora purpose=trade party=pal", f"""
                    cr 10000 revenue:goods item=plate > asset:cash place=treasury
                    cr {cost} asset:stock item=plate > expense:goods item=plate allocated
                    item:plate 10 held:free > out:sold""", receipt="receipt-sale")
            books.add("guest", 7, "earn", "place=aurora purpose=trade party=vega", "cr 6000 revenue:service > asset:cash place=treasury")
            page = self.flows(books, policy([purpose("trade", None, "earn")], parties=[("pal", kind)], quotes=[("plate", "aurora", "bid", price, units, 3) for price, units in offers]))
            row = self.purpose(page, "trade")
            self.assertEqual((int(row["result"]), int(row["range"]["low"]), row["verdict"]), (18000, low, "unknown" if low < 0 else "pays"), (kind, offers))
            self.assertEqual([gap["entries"] for gap in row["range"]["gaps"] if gap["what"] == "same-receipt"], [["sold", "sold-again"]])

    def test_a_friends_deal_for_two_purposes_is_lost_once_for_each(self):
        books = Desk(5)
        books.add("plates", 0, "open", "place=aurora", "cr 8000 equity:opening > asset:stock item=plate\nitem:plate 20 in:opening > held:free")
        for whose, hour in (("trade", 5), ("shop", 6)):
            books.add(f"sold-{whose}", hour, "sell", f"place=aurora purpose={whose} party=pal", """
                cr 10000 revenue:goods item=plate > asset:cash place=treasury
                cr 4000 asset:stock item=plate > expense:goods item=plate allocated
                item:plate 10 held:free > out:sold""", receipt="receipt-sale")
        books.add("guest", 7, "earn", "place=aurora purpose=trade party=vega", "cr 6000 revenue:service > asset:cash place=treasury")
        page = self.flows(books, policy([purpose("firm", None, "earn"), purpose("trade", "firm", "earn"), purpose("shop", "firm", "earn")], parties=[("pal", "related")]))
        told = {row["id"]: (row["verdict"], int((row["whole"] or row)["result"]), int(row["range"]["low"]), {gap["what"]: int(gap["low"]) for gap in row["range"]["gaps"]}) for row in page["purposes"] if row["verdict"] != "quiet"}
        self.assertEqual(told, {"firm": ("unknown", 18000, -2000, {"friend-price": -10000, "same-receipt": -10000}), "trade": ("pays", 12000, 2000, {"friend-price": -10000}),
            "shop": ("unknown", 6000, -4000, {"same-receipt": -10000})})

    def test_a_cost_that_one_decision_moves_twice_may_have_moved_once(self):
        cases = ((("north", "south"), {"trade": (18, -11, 18), "north": (21, 21, 21), "south": (21, 21, 50), "firm": (60, 60, 60)}),
            (("north", "trade"), {"trade": (-11, -11, -11), "north": (21, 21, 21), "south": (50, 50, 50), "firm": (60, 60, 60)}))
        for takers, wanted in cases:
            books = Desk()
            for name, amount in (("trade", 60), ("north", 50), ("south", 50)):
                books.add(f"berth-{name}", 5, "earn", f"place=aurora purpose={name} party=vega", f"cr {amount} revenue:service > asset:cash place=treasury")
            books.add("fuel", 6, "spend", "place=aurora purpose=trade", "cr 100 asset:cash place=treasury > expense:fuel")
            for turn, taker in enumerate(takers):
                books.add(f"decided-{turn}", 7 + turn, "classify", "place=aurora", f"cr 29 expense:fuel purpose=trade > expense:upkeep purpose={taker}", receipt="receipt-decision")
            page = self.flows(books, policy([purpose("firm", None, "earn"), *(purpose(name, "firm", "earn") for name in ("trade", "north", "south"))]))
            told = {row["id"]: (int((row["whole"] or row)["result"]), int(row["range"]["low"]), int(row["range"]["high"])) for row in page["purposes"] if row["verdict"] != "quiet"}
            self.assertEqual(told, wanted, takers)

    def test_a_name_that_no_account_keeps_still_tells_two_events_apart(self):
        for second, cases in (("pilot-2", []), ("pilot-1", ["1"])):
            books = Desk()
            for turn, pilot in enumerate(("pilot-1", second)):
                books.add(f"interest-{turn}", 3 + turn, "earn", f"purpose=trade party=vega lot=loan-1 actor={pilot}", "cr 50 revenue:interest > asset:cash place=treasury", receipt="receipt-letter")
            page = self.flows(books, policy([purpose("trade", None, "earn")]))
            self.assertEqual([row["cases"] for row in page["findings"] if row["kind"] == "same-receipt"], cases, second)

    def test_an_offer_is_held_against_the_certain_sales_before_the_repeated_one(self):
        books = Desk(5)
        books.add("plates", 0, "open", "place=aurora", "cr 12000 equity:opening > asset:stock item=plate\nitem:plate 30 in:opening > held:free")
        for name, hour, price, receipt in (("sold", 5, 10000, "sale"), ("sold-again", 6, 10000, "sale"), ("other", 7, 5000, "other")):
            books.add(name, hour, "sell", "place=aurora purpose=trade party=pal", f"""
                cr {price} revenue:goods item=plate > asset:cash place=treasury
                cr 4000 asset:stock item=plate > expense:goods item=plate allocated
                item:plate 10 held:free > out:sold""", receipt=f"receipt-{receipt}")
        page = self.flows(books, policy([purpose("trade", None, "earn")], parties=[("pal", "related")], quotes=[("plate", "aurora", "bid", 500, 20, 3)]))
        row = self.purpose(page, "trade")
        self.assertEqual((int(row["result"]), {gap["what"]: int(gap["low"]) for gap in row["range"]["gaps"]}), (25000 - 12000, {"friend-price": 5000 - 10000, "same-receipt": -10000}))

    def test_two_explanations_under_one_receipt_are_two_if_they_explain_two_amounts(self):
        for second, cases in (("gift-1", []), ("gift-0", ["1"])):
            books = Desk()
            for turn in range(2):
                books.add(f"gift-{turn}", 2, "receive", "", "cr 100 equity:unidentified > asset:cash place=treasury")
            for name, about in (("first", "gift-0"), ("next", second)):
                books.add(name, 3, "classify", "place=aurora purpose=trade party=vega", f"cr 50 revenue:service > equity:unidentified clears={about}:0", receipt="receipt-letter")
            page = self.flows(books, policy([purpose("trade", None, "earn")]))
            self.assertEqual([row["cases"] for row in page["findings"] if row["kind"] == "same-receipt"], cases, second)


class Store(Journal):
    def __init__(self, cash=1000, *stock):
        super().__init__()
        self.add("open", 0, "open", "", "\n".join([f"cr {cash} equity:opening > asset:cash place=treasury"] + [
            f"item:{item} {units} in:opening place={place} > held:free place={place}" + (f"\ncr {cost} equity:opening > asset:stock place={place} item={item}" if cost else "")
            for item, units, cost, place in stock]))

    def buy(self, name, hour, item, units, cost, at="", purse="asset:cash place=treasury", **rest):
        self.add(name, hour, "buy", f"place=aurora party=vega {at}", f"cr {cost} {purse} > asset:stock item={item}\nitem:{item} {units} in:bought > held:free", **rest)

    def sell(self, name, hour, item, units, cost, price, at="", back=0, into="asset:cash place=treasury", **rest):
        written = f"\ncr {back} asset:stock item={item} > asset:writedown item={item} allocated" if back else ""
        self.add(name, hour, "sell", f"place=aurora party=guest {at}", f"""cr {price} revenue:goods item={item} > {into}
            cr {cost} asset:stock item={item} > expense:goods item={item} allocated
            item:{item} {units} held:free > out:sold{written}""", **rest)

    def forth(self, name, hour, item, units, cost, price, at="", into="asset:cash place=treasury", more=(), **rest):
        lines = [f"cr {min(cost, price)} asset:stock item={item} > {into}", f"item:{item} {units} held:free > in:bought", *more]
        lines += [f"cr {price - cost} revenue:gain item={item} > {into}"] * (price > cost) + [f"cr {cost - price} asset:stock item={item} > expense:other item={item}"] * (cost > price)
        self.add(name, hour, "sell", f"place=aurora party=guest {at}", "\n".join(lines), **rest)

    def lose(self, name, hour, item, units, cost, at="", **rest):
        self.add(name, hour, "lose", f"place=aurora {at}", f"cr {cost} asset:stock item={item} > expense:loss:raid item={item} allocated\nitem:{item} {units} held:free > out:lost", **rest)

    def burn(self, name, hour, units, cost, at="place=aurora", **rest):
        self.add(name, hour, "use", at, f"cr {cost} asset:stock item=fuel > expense:fuel item=fuel allocated\nitem:fuel {units} held:free > out:used", **rest)

    def back(self, name, hour, deal, item, units, cost, price, paid, at="", purse="asset:cash place=treasury", again="asset:cash place=treasury", gift=False, evidence=True, more=()):
        told, basis = f"receipt-{name}" if evidence else name, "observed" if evidence else "asserted"
        near = f"place=aurora party=guest {at}"
        undone = f"cr {price} {purse} > revenue:goods item={item}\ncr {price} liability:borrowed lot={deal} > {purse}\n" if price else ""
        number = 2 + sum(row["id"].startswith(f"{deal}/r") for row in self.rows)
        self.add(f"{deal}/r{number}", int(self.row(deal)["effectiveMs"]) / HOURS, "aid" if gift else "sell", near, f"""{undone}cr {cost} expense:{'aid' if gift else 'goods'} item={item} > asset:stock item={item} allocated
            item:{item} {units} {'out:given' if gift else 'out:sold'} > held:free
            cr {cost} asset:stock item={item} > asset:stock item={item} lot={deal} allocated
            item:{item} {units} held:free > held:away lot={deal}""", known=hour, corrects=deal if number == 2 else f"{deal}/r{number - 1}", receipt=told)
        self.rows[-1].update(evidence=list(dict.fromkeys([name, told])), at=self.row(deal)["at"])
        lines = [f"cr {cost} asset:stock item={item} lot={deal} > asset:stock item={item} allocated", f"item:{item} {units} held:away lot={deal} > held:free {basis}", *more]
        owed = min(price, paid)
        lines += [f"cr {owed} {again} > liability:borrowed lot={deal} {basis}"] * (owed > 0) + [f"cr {price - paid} revenue:gain item={item} > liability:borrowed lot={deal} {basis}"] * (paid < price)
        lines += [f"cr {paid - price} {again} > expense:other item={item} {basis}"] * (paid > price)
        self.add(name, hour, "buy", near, "\n".join(lines), evidence=evidence)

    def row(self, name):
        [row] = [row for row in self.rows if row["id"] == name]
        return row


ORDERS = [purpose("order-1", None, "earn", "order"), purpose("order-2", None, "earn", "order"), purpose("watch", None, "defend")]
SHOPS = [purpose("shop", None, "earn"), purpose("order-1", None, "earn", "order"), purpose("mine", None, "make")]


class Owners(Case):
    def ends(self, page, *names):
        return [(row["verdict"], *(row["range"][end] and int(row["range"][end]) for end in ("low", "high"))) for row in (self.purpose(page, name) for name in names)]

    def ask(self, page, kind, *keys):
        return [tuple(int(row[key]) if key in ("amount", "result", "withoutIt", "costsOfOthers", "givenUp") and row.get(key) else row.get(key) for key in ("purpose", "amount", *keys)) for row in of(page["findings"], kind=kind)]

    def crates(self, *rows, price=50, units=10, cost=100, back=0, into="asset:cash place=treasury"):
        books = Store()
        books.buy("bought", 24, "crate", 10, 100, "purpose=order-1")
        for name, hour, kind, at, moves in rows:
            books.add(name, hour, kind, at, moves)
        books.sell("sold", 72, "crate", units, cost, price, "purpose=order-1", back, into)
        return books

    def test_a_loss_without_a_purpose_belongs_to_what_bought_the_goods(self):
        off = "cr 60 asset:writedown item=crate > expense:impairment:price item=crate estimated"
        raid = "cr 50 asset:stock item=crate > expense:loss:raid item=crate allocated\nitem:crate 5 held:free > out:lost"
        gone = "cr 50 asset:stock item=crate > equity:unidentified item=crate unexplained\nitem:crate 5 held:free > out:missing unexplained"
        claim = "asset:receivable lot=claim-1 agreed"
        for name, books, wanted in (
                ("written-off", self.crates(("off", 48, "impair", "place=aurora", off), cost=40, back=60), ("costs", 50 - 40 - 60, 50 - 40 - 60)),
                ("raided", self.crates(("raid", 48, "lose", "place=aurora", raid), units=5, cost=50, price=60), ("costs", 60 - 50 - 50, 60 - 50 - 50)),
                ("allowed", self.crates(("off", 80, "impair", "party=guest", "cr 150 asset:allowance lot=claim-1 > expense:credit lot=claim-1 estimated"), price=150, into=claim), ("costs", 150 - 100 - 150, 150 - 100 - 150)),
                ("given-up", self.crates(("off", 80, "impair", "party=guest", "cr 150 asset:receivable lot=claim-1 > expense:credit lot=claim-1 agreed"), price=150, into=claim), ("costs", 150 - 100 - 150, 150 - 100 - 150)),
                ("not-found", self.crates(("count", 48, "count", "place=aurora", gone), units=5, cost=50, price=60), ("unknown", 60 - 50 - 50, 60 - 50)),
                ("elsewhere", self.crates(("off", 48, "impair", "place=aurora purpose=watch", off), cost=40, back=60), ("unknown", 50 - 40 - 60, 50 - 40))):
            with self.subTest(name):
                self.assertEqual(self.ends(self.flows(books, policy(ORDERS)), "order-1"), [wanted])

    def test_two_orders_share_a_loss_by_what_each_of_them_paid(self):
        books = Store()
        books.buy("one", 24, "crate", 10, 100, "purpose=order-1")
        books.buy("two", 25, "crate", 10, 60, "purpose=order-2")
        books.add("off", 48, "impair", "place=aurora", "cr 40 asset:writedown item=crate > expense:impairment:price item=crate estimated")
        for number in (1, 2):
            books.sell(f"sold-{number}", 72, "crate", 10, 60, 80, f"purpose=order-{number}", back=20)
        page = self.flows(books, policy(ORDERS))
        self.assertEqual(self.ends(page, "order-1", "order-2"), [("costs", 80 - 60 - 25, 80 - 60 - 25), ("pays", 80 - 60 - 15, 80 - 60 - 15)])
        [loss] = of(page["findings"], kind="loss")
        self.assertEqual((loss["purpose"], loss["amount"], loss["purposes"], loss["share"]), (None, "40",
            [{"purpose": "order-1", "amount": "25"}, {"purpose": "order-2", "amount": "15"}], {"of": "cost-of-these-purposes", "amount": str(2 * 60 + 40)}))
        traced = self.trace(books, policy(ORDERS), "--trace", "off")["forward"]["ends"]
        self.assertEqual([(row["purpose"], row["line"], row["amount"]) for row in traced], [("order-1", "impairment", "25"), ("order-2", "impairment", "15")])

    def test_a_recovery_booked_against_a_loss_is_shared_once(self):
        books = Store()
        books.buy("one", 24, "crate", 10, 100, "purpose=order-1")
        books.buy("two", 25, "crate", 10, 60, "purpose=order-2")
        books.lose("raid", 48, "crate", 5, 40)
        books.add("cover", 72, "recover", "place=aurora party=insurer", "cr 32 revenue:recovery item=crate > expense:loss:raid item=crate")
        page = self.flows(books, policy(ORDERS))
        lost = [line["amount"] for name in ("order-1", "order-2", "unassigned") for line in self.purpose(page, name)["lost"] if line["unit"] == "cr"]
        first, second = round(32 * 25 / (40 + 32)), round(32 * 40 / (40 + 32))
        self.assertEqual((self.ends(page, "order-1", "order-2"), lost), ([("unfinished", -25, -25), ("unfinished", -15, -15)], [str(25 + first), str(15 + second - first), str(32 - second)]))
        self.assertEqual([row["amount"] for row in page["ends"] if (row["unit"], row["end"]) == ("cr", "lost")], [str(40 + 32)])

    def test_what_is_lost_in_a_job_or_with_a_ship_belongs_to_who_began_or_bought_it(self):
        for at in ("place=aurora lot=job-1", "lot=job-1"):
            books = Store()
            books.buy("plates", 24, "plate", 10, 100, "purpose=order-2")
            books.add("feed", 30, "use", "place=aurora lot=job-1 purpose=order-1", "cr 30 asset:stock item=plate lot=- > asset:wip:goods allocated\nitem:plate 3 held:free lot=- > out:spent")
            books.add("burst", 40, "lose", at, "cr 30 asset:wip:goods > expense:loss:accident")
            self.assertEqual([row[1:] for row in self.ends(self.flows(books, policy(ORDERS)), "order-1", "order-2")], [(-30, -30), (0, 0)], at)
        books = Store()
        books.add("hull", 24, "buy", "place=aurora party=vega purpose=order-1 lot=ship-1", "cr 500 asset:cash place=treasury lot=- > asset:plant item=hauler\nitem:hauler 1 in:bought > held:service")
        books.add("wear", 30, "wear", "place=aurora lot=ship-1 purpose=order-2", "cr 20 asset:wear item=hauler > expense:wear item=hauler")
        books.add("shot", 40, "lose", "place=aurora lot=ship-1", "cr 480 asset:plant item=hauler > expense:loss:combat item=hauler\nitem:hauler 1 held:service > out:lost")
        self.assertEqual([row[1:] for row in self.ends(self.flows(books, policy(ORDERS)), "order-1", "order-2")], [(-480, -480), (-20, -20)])

    def test_what_a_job_used_up_for_nothing_belongs_to_who_began_it(self):
        for free in (True, False):
            books = Store(1000)
            books.add("queue", 9, "begin", "place=aurora lot=job-1 purpose=order-1", "count 1 memo:contra > memo:open:job")
            for hour, units, name in ((1, 10, "order-1"), (2, 5, "order-2")):
                near = f"place=aurora purpose={name}"
                if free:
                    books.add(f"dig-{hour}", hour, "gain", near, f"item:ore {units} in:mined > held:free\nunpriced:ore {units} in:mined > held:free")
                else:
                    books.buy(f"buy-{hour}", hour, "ore", units, units * 2, near)
                more = f"unpriced:ore {units} held:free lot=- > out:spent allocated" if free else f"cr {units * 2} asset:stock item=ore lot=- > asset:wip:goods allocated"
                books.add(f"feed-{hour}", 10 + hour, "use", f"{near} lot=job-1", f"item:ore {units} held:free lot=- > out:spent\n{more}")
            for hour, name in ((1, "order-1"), (3, "order-2")):
                books.add(f"toil-{hour}", 15 + hour, "work", f"place=aurora lot=job-1 actor=pilot-{hour} purpose={name}", f"ms {hour * HOURS} time:available > time:work")
            books.add("over", 30, "end", "place=aurora lot=job-1", "count 1 memo:open:job > memo:contra" + "\ncr 30 asset:wip:goods > expense:waste" * (not free))
            page = self.flows(books, policy(ORDERS, quotes=[("ore", "aurora", "ask", 2, 50, 160)]))
            self.assertEqual({name: int(self.purpose(page, name)["fullMs"]) // HOURS for name in ("order-1", "order-2")}, {"order-1": 1, "order-2": 3} if free else {"order-1": 1 + 3, "order-2": 0})
            self.assertEqual([row[1:] for row in self.ends(page, "order-1", "order-2")], [(-15 * 2, 0 if free else -15 * 2), (0, 0)], free)
            self.assertEqual([(row["purpose"], row["amount"]) for row in self.purpose(page, "order-1")["unpriced"]], [("order-1", "10"), ("order-2", "5")] * free)

    def test_goods_lost_on_a_trip_belong_to_who_bought_them_and_not_to_the_trip(self):
        books = Store()
        books.buy("crates", 24, "crate", 10, 100, "purpose=order-1")
        books.add("depart", 30, "begin", "lot=trip-1 purpose=order-2", "count 1 memo:contra > memo:open:run\ncr 40 asset:stock item=crate place=aurora lot=- > asset:stock item=crate allocated\nitem:crate 4 held:free place=aurora lot=- > held:transit")
        books.add("raid", 40, "lose", "lot=trip-1", "cr 40 asset:stock item=crate > expense:loss:pirates item=crate allocated\nitem:crate 4 held:transit > out:lost")
        self.assertEqual([row[1:] for row in self.ends(self.flows(books, policy(ORDERS)), "order-1", "order-2")], [(-40, -40), (0, 0)])

    def test_what_comes_back_for_a_loss_goes_where_the_loss_went(self):
        books = self.crates(("raid", 48, "lose", "place=aurora", "cr 50 asset:stock item=crate > expense:loss:raid item=crate allocated\nitem:crate 5 held:free > out:lost"),
            ("salvage", 50, "recover", "place=aurora", "cr 30 revenue:recovery item=crate > asset:stock item=crate\nitem:crate 3 in:salvaged > held:free"), units=8, cost=80, price=96)
        self.assertEqual(self.ends(self.flows(books, policy(ORDERS)), "order-1"), [("costs", 96 - 80 - 50 + 30, 96 - 80 - 50 + 30)])
        books = Store()
        books.buy("bought", 24, "crate", 10, 100, "purpose=order-1")
        books.lose("raid", 48, "crate", 5, 50)
        books.add("raid-again", 48, "lose", "place=aurora", "cr 20 expense:loss:raid item=crate > asset:stock item=crate allocated\nitem:crate 2 out:lost > held:free", corrects="raid")
        books.sell("sold", 72, "crate", 7, 70, 84, "purpose=order-1")
        page = self.flows(books, policy(ORDERS))
        self.assertEqual((self.ends(page, "order-1"), self.ask(page, "loss", "purposes")), ([("costs", 84 - 70 - 30, 84 - 70 - 30)], [("order-1", 30, None)]))

    def test_a_loss_of_last_week_counts_for_an_order_and_not_for_a_shop(self):
        books = Store()
        for name in ("order-1", "shop"):
            item = {"order-1": "crate", "shop": "plate"}[name]
            books.buy(f"buy-{name}", 24, item, 10, 100, f"purpose={name}")
            books.lose(f"raid-{name}", 48, item, 5, 50)
            books.sell(f"sell-{name}", 200, item, 5, 50, 60, f"purpose={name}")
        page = self.flows(books, policy(SHOPS, start=168, stop=336))
        self.assertEqual((self.ends(page, "shop"), int(self.purpose(page, "order-1")["toDate"]["result"]), self.purpose(page, "order-1")["verdict"]), ([("pays", 60 - 50, 60 - 50)], 60 - 50 - 50, "costs"))

    def shop(self, *rows, price=60, stock=("aurora", 10, 25), **rest):
        place, units, cost = stock
        books = Store(1000, ("water", 4, 40, "aurora"), *((("fuel", units, cost, place),) if cost else ()))
        books.add("wallets", 0, "open", "", "cr 100 equity:opening > asset:cash place=wallet-1\ncr 100 equity:opening > asset:cash place=wallet-2")
        books.sell("guests", 20, "water", 4, 40, price, "purpose=shop actor=pilot-1")
        for row in rows:
            row(books)
        rules = policy(SHOPS, **rest)
        rules["places"] += [{"id": name, "parent": parent, "kind": "account"} for name, parent in (("ship-1", "pilot-1"), ("ship-2", "pilot-2"), ("wallet-1", "pilot-1"), ("wallet-2", "pilot-2"), ("pilot-1", None), ("pilot-2", None))]
        return books, rules

    def test_whoever_leaves_the_purpose_out_opens_the_verdict_of_what_they_worked_for(self):
        burn = lambda at: lambda books: books.burn("burn", 30, 10, 25, at)
        fuel = lambda books: books.buy("fuel", 10, "fuel", 10, 25, "purpose=shop")
        fee = lambda wallet: lambda books: books.add("fee", 30, "spend", "", f"cr 25 asset:cash place={wallet} > expense:fee")
        won = lambda books: books.add("prize", 32, "earn", "actor=pilot-1", "cr 30 revenue:service > asset:cash place=treasury")
        sale = lambda party: lambda books: books.sell("sold", 34, "fuel", 5, 10, 30, f"party={party} actor=pilot-1")
        for name, (books, rules), wanted in (
                ("by-the-pilot-of-the-shop", self.shop(burn("place=aurora actor=pilot-1")), ("unknown", 20 - 25, 20)),
                ("fuel-of-the-shop", self.shop(fuel, burn("place=aurora actor=pilot-2"), stock=("", 0, 0)), ("unknown", 20 - 25, 20)),
                ("from-the-ship-of-its-pilot", self.shop(burn("place=ship-1"), stock=("ship-1", 10, 25)), ("unknown", 20 - 25, 20)),
                ("named", self.shop(burn("place=aurora purpose=shop actor=pilot-1")), ("costs", 20 - 25, 20 - 25)),
                ("by-another-pilot", self.shop(burn("place=aurora actor=pilot-2")), ("pays", 20, 20)),
                ("from-the-ship-of-another", self.shop(burn("place=ship-2"), stock=("ship-2", 10, 25)), ("pays", 20, 20)),
                ("from-the-wallet-of-its-pilot", self.shop(fee("wallet-1")), ("unknown", 20 - 25, 20)),
                ("from-the-wallet-of-another", self.shop(fee("wallet-2")), ("pays", 20, 20)),
                ("income-that-names-nothing", self.shop(won, price=30), ("unknown", 30 - 40, 30 - 40 + 30)),
                ("sold-to-a-friend", self.shop(sale("ally"), stock=("aurora", 10, 20), parties=[("ally", "related")]), ("pays", 20 - 10, 20 + 30 - 10)),
                ("sold-to-a-stranger", self.shop(sale("walk-in"), stock=("aurora", 10, 20)), ("pays", 20 - 10, 20 + 30 - 10)),
                ("sold-to-a-guest", self.shop(sale("guest"), stock=("aurora", 10, 20)), ("pays", 20, 20 + 30 - 10)),
                ("both", self.shop(won, burn("place=aurora actor=pilot-1")), ("unknown", 20 - 25, 20 + 30))):
            with self.subTest(name):
                self.assertEqual(self.ends(self.flows(books, rules), "shop"), [wanted])

    def test_only_the_share_of_its_goods_that_others_used_counts(self):
        fuel = lambda books: books.buy("fuel", 10, "fuel", 10, 10, "purpose=shop")
        books, rules = self.shop(fuel, lambda books: books.burn("burn", 30, 25, 25, "place=aurora actor=pilot-2"), stock=("aurora", 15, 15))
        self.assertEqual(self.ends(self.flows(books, rules), "shop"), [("pays", 20 - 10, 20)])

    def test_a_pilot_whose_lines_cancel_out_hides_nothing(self):
        for fee, back in ((0, 0), (5, 5), (5, 0)):
            books = Store(1000)
            books.buy("fuel", 10, "fuel", 10, 30, "purpose=shop")
            books.add("guests", 20, "earn", "place=aurora party=guest purpose=shop actor=pilot-1", "cr 50 revenue:service > asset:cash place=treasury")
            books.add("burn", 30, "use", "place=aurora", "\n".join(["cr 30 asset:stock item=fuel > expense:fuel item=fuel allocated", "item:fuel 10 held:free > out:used"]
                + [f"cr {fee} asset:cash place=treasury > expense:fee actor=pilot-1"] * bool(fee) + [f"cr {back} expense:fee:pier actor=pilot-1 > asset:cash place=treasury"] * bool(back)))
            self.assertEqual(self.ends(self.flows(books, policy(SHOPS)), "shop"), [("pays", 50 - 30 - (fee if fee > back else 0), 50)], (fee, back))

    def test_what_a_pilot_did_and_whose_goods_the_rest_used_add_up(self):
        works = [purpose("shop", None, "earn"), purpose("station", None, "earn")]
        guests = lambda books: [books.add(f"guests-{name}", 20, "earn", f"place=aurora party=guest purpose={name} actor={who}", "cr 60 revenue:service > asset:cash place=treasury") for name, who in (("shop", "pilot-1"), ("station", "pilot-2"))]
        books = Store(1000)
        books.buy("ore", 10, "ore", 10, 20, "purpose=shop")
        books.buy("fuel", 10, "fuel", 10, 30, "purpose=station")
        guests(books)
        books.add("burn", 30, "use", "place=aurora", "cr 30 asset:stock item=fuel > expense:fuel item=fuel actor=pilot-1 allocated\ncr 20 asset:stock item=ore > expense:supplies item=ore allocated\nitem:fuel 10 held:free > out:used\nitem:ore 10 held:free > out:used")
        self.assertEqual(self.ends(self.flows(books, policy(works)), "shop", "station"), [("pays", 60 - 30 - 20, 60), ("pays", 60 - 30, 60)])
        books = Store(1000)
        books.add("mined", 10, "gain", "place=aurora purpose=shop", "item:fuel 10 in:mined > held:free\nunpriced:fuel 10 in:mined > held:free")
        guests(books)
        books.add("burn", 30, "use", "place=aurora actor=pilot-1", "item:fuel 10 held:free > out:used\nunpriced:fuel 10 held:free > out:used allocated")
        self.assertEqual(self.ends(self.flows(books, policy(works, quotes=[("fuel", "aurora", "ask", 3, 20, 160)])), "shop", "station"), [("pays", 60 - 10 * 3, 60), ("pays", 60, 60)])

    def test_costs_that_name_no_purpose_are_asked_about(self):
        books, rules = self.shop(lambda books: books.burn("burn", 30, 10, 25, "place=aurora actor=pilot-1"))
        page = self.flows(books, rules)
        [found] = of(page["findings"], kind="no-purpose")
        self.assertEqual((found["amount"], found["share"], found["unjudged"], found["entries"]), ("25", {"of": "all-costs", "amount": str(40 + 25)}, ["shop"], ["burn"]))
        self.assertIn({"what": "costs", "by": "purpose", "unit": "cr", "amount": "65", "known": "40"}, page["attributed"])

    def test_what_a_purpose_bought_and_nobody_used_is_asked_about_too(self):
        named, nameless = "place=aurora purpose=shop", "place=aurora"
        for name, bought, burned, wanted in (("used-for-the-shop", "", named, []), ("unused", "", None, [("25", ["fuel"])]), ("of-the-shop", "purpose=shop", nameless, [("25", ["burn"])]), ("never-named", "", nameless, [("25", ["burn"])])):
            books = Store()
            books.buy("fuel", 10, "fuel", 10, 25, bought)
            if burned:
                books.burn("burn", 30, 10, 25, burned)
            with self.subTest(name):
                self.assertEqual([(row["amount"], row["entries"]) for row in of(self.flows(books, policy(SHOPS))["findings"], kind="no-purpose")], wanted)

    def test_a_margin_that_only_help_gives_is_asked_about(self):
        def shop(price, *more):
            books, rules = self.shop(lambda books: [books.add(name, 40, "earn", "place=aurora party=vega purpose=shop", line) for name, line in more], price=price)
            page = self.flows(books, rules)
            return self.ends(page, "shop"), [(row["amount"], row["result"], row["withoutIt"], row["help"]) for row in of(page["findings"], kind="only-with-help")]
        cash, theft = "asset:cash place=treasury", ("theft", "cr 10 asset:cash place=treasury > expense:loss:theft")
        for account, nature in (("support", "support"), ("grant", "grants"), ("recovery", "recoveries")):
            help_ = ("help", f"cr 15 revenue:{account} > {cash}")
            self.assertEqual(shop(30, help_), ([("pays", 30 + 15 - 40, 30 + 15 - 40)], [("15", "5", str(30 - 40), [{"nature": nature, "amount": "15"}])]), account)
            self.assertEqual(shop(45, help_), ([("pays", 45 + 15 - 40, 45 + 15 - 40)], []), account)
        self.assertEqual(shop(45, theft, ("back", f"cr 10 revenue:recovery > {cash}")), ([("pays", 45 - 40, 45 - 40)], []))
        self.assertEqual(shop(38, theft, ("back", f"cr 15 revenue:recovery > {cash}")), ([("pays", 38 - 40 - 10 + 15, 38 - 40 - 10 + 15)], [("5", "3", str(38 - 40), [{"nature": "recoveries", "amount": "5"}])]))

    def plates(self, *quotes, books=None, price=600, pools="place", ore=320, shelf="held:free"):
        books = books or Store(1000, ("ore", 40, 320, "foundry"))
        written = f"\ncr {320 - ore} asset:stock item=ore place=foundry > asset:writedown item=ore place=foundry allocated" if ore < 320 else ""
        books.add("runs", 48, "begin", "purpose=refinery", f"""
            cr {ore} asset:stock item=ore place=foundry > asset:wip:goods lot=job-1 allocated
            cr 80 asset:cash place=treasury > asset:wip:fee lot=job-1
            item:ore 40 {shelf} place=foundry > held:job lot=job-1{written}""")
        books.add("melted", 50, "yield", "purpose=refinery", f"""
            cr {ore} asset:wip:goods lot=job-1 > asset:stock item=plate place=foundry allocated
            cr 80 asset:wip:fee lot=job-1 > asset:stock item=plate place=foundry allocated
            item:ore 40 held:job lot=job-1 > out:spent
            item:plate 4 in:made > held:free place=foundry""")
        return self.sells(books, quotes, price, ore + 80, pools)

    def sells(self, books, quotes, price=600, cost=400, pools="place"):
        if price:
            books.add("sold", 72, "sell", "purpose=refinery place=foundry party=kestrel", f"""cr {price} revenue:goods item=plate > asset:cash place=treasury
                cr {cost} asset:stock item=plate > expense:goods item=plate allocated
                item:plate 4 held:free > out:sold""")
        page = self.flows(books, {**policy([purpose("refinery", None, "earn")], quotes=quotes), "pools": pools})
        leaks = {row["kind"]: (int(row["amount"]), int(row["share"]["amount"]), row.get("withIt"), row.get("forgone")) for row in page["findings"]}
        return page, self.ends(page, "refinery")[0], leaks

    def test_goods_that_others_wanted_more_as_they_were(self):
        plain, ask = ("pays", 600 - 400, 600 - 400), ("plate", "foundry", "ask", 180, 4, 48)
        for bid, *asks, wanted in ((20, {"better-as-it-was": (800 - 320, 80 + 800, str(600 - 800 - 80), None)}), (12, {}), (20, ask, {"better-as-it-was": (800 - 320, 80 + 800, str(600 - 800 - 80), None), "dear-make": (800 + 80 - 720, 800 + 80, None, str(800 - 320))}), (12, ask, {})):
            page, ends, leaks = self.plates(("ore", "foundry", "bid", bid, 40, 48), *asks)
            self.assertEqual((ends, leaks), (plain, wanted), (bid, asks))
            [row] = page["purposes"][0]["forgone"]
            self.assertEqual((row["purpose"], row["unit"], row["item"], row["amount"], row["entries"]), ("refinery", "cr", "ore", str(40 * bid - 320), ["sold"]))
            for found in of(page["findings"], kind="better-as-it-was"):
                self.assertEqual((found["result"], found["share"]["of"]), ("200", "cost-with-what-others-bid"))
                self.assertEqual(found["goods"], [{"item": "ore", "amount": "480", "quote": {"side": "bid", "place": "foundry", "price": "20", "depth": "40", "atMs": str(48 * HOURS)}}])
        self.assertEqual(self.plates(("ore", "foundry", "bid", 20, 40, 48), price=300)[1:], (("costs", -100, -100), {"losing": (100, 400, None, None)}))
        self.assertEqual(self.plates(("ore", "foundry", "bid", 20, 40, 48), ("plate", "foundry", "ask", 180, 2, 48))[2]["dear-make"], ((880 - 720) // 2, 880, None, "240"))

    def above(self, page, name="refinery"):
        return {row["item"]: int(row["amount"]) for row in self.purpose(page, name)["forgone"]}

    def test_what_a_bid_would_have_brought_counts_as_far_as_it_goes(self):
        bid = lambda price=20, depth=40, hour=48, place="foundry": ("ore", place, "bid", price, depth, hour)
        for name, quotes, wanted in (
                ("only-ten-wanted", [bid(depth=10)], 200 - 80), ("ten-at-30-and-the-rest-at-10", [bid(30, 10), bid(10, 40)], 300 + 30 * 10 - 320), ("the-rest-below-its-cost", [bid(30, 10), bid(7, 40)], 300 - 80),
                ("a-day-old", [bid(hour=24)], 800 - 320), ("older-than-a-day", [bid(hour=23)], 0), ("the-nearest-look", [bid(30, hour=40), bid(20, hour=47)], 800 - 320), ("at-another-place", [bid(place="aurora")], 0),
                ("two-prices", [bid(30, 20), bid(20, 20)], 600 + 400 - 320), ("half-of-what-others-ask", [bid(20), ("ore", "foundry", "ask", 40, 40, 48)], 800 - 320), ("less-than-half", [bid(20), ("ore", "foundry", "ask", 41, 40, 48)], 0)):
            with self.subTest(name):
                self.assertEqual(self.above(self.plates(*quotes)[0]), {"ore": wanted} if wanted else {})

    def test_the_fee_of_the_last_own_sale_there_goes_off_what_a_bid_would_have_brought(self):
        for name, sales, wanted in (("ten-per-cent", [(10, "foundry", 10)], 800 - 80 - 320), ("the-last-one", [(10, "foundry", 50), (20, "foundry", 5)], 800 - 40 - 320), ("elsewhere", [(10, "aurora", 50)], 800 - 320),
                ("after-the-use", [(60, "foundry", 50)], 800 - 320), ("in-the-same-moment", [(48, "foundry", 50)], 800 - 320), ("never-more-than-the-price", [(10, "foundry", 120)], 0),
                ("the-fee-came-back", [(10, "foundry", 10), (20, "foundry", -10)], 800 - 320), ("at-two-places", [(10, "foundry", 5), (10, "aurora", 50), (20, "foundry aurora", 20)], 800 - 80 - 320),
                ("taken-back-there", [(20, "aurora -foundry", 20)], 800 - 320)):
            books = Store(1000, ("ore", 40, 320, "foundry"))
            for number, (hour, places, fee) in enumerate(sales):
                sold = [f"cr 40 asset:cash place=treasury > revenue:goods item=water place={place[1:]}" if place[0] == "-" else f"cr 100 revenue:goods item=water place={place} > asset:cash place=treasury" for place in places.split()]
                paid = [f"cr {part} asset:cash place=treasury > expense:{what}" for what, part in (("fee", fee // 2), ("tax", fee - fee // 2)) if fee > 0] + [f"cr {-fee} expense:fee > asset:cash place=treasury"] * (fee < 0)
                books.add(f"a-sale-{number}", hour, "sell", "party=guest purpose=other", "\n".join(sold + paid))
            with self.subTest(name):
                self.assertEqual(self.above(self.plates(("ore", "foundry", "bid", 20, 40, 48), books=books)[0]), {"ore": wanted} if wanted else {})

    def test_ore_that_was_wanted_where_it_was_dug(self):
        for pools in ("place", "entity"):
            for name, there, here, wanted in (("at-the-mine", 20, None, 800 - 280), ("both", 20, 30, 1200 - 320), ("less-at-the-foundry", 20, 15, 800 - 280), ("only-here", None, 30, 1200 - 320)):
                books = Store(1000, ("ore", 40, 280, "quarry"))
                moved = "cr 280 asset:stock item=ore place=quarry > asset:stock item=ore place=foundry allocated\n" if pools == "place" else ""
                books.add("carried", 40, "move", "purpose=refinery", f"""{moved}cr 40 asset:cash place=treasury > asset:stock item=ore place=foundry
                    item:ore 40 held:free place=quarry > held:free place=foundry""")
                quotes = [("ore", place, "bid", price, 40, hour) for place, price, hour in (("quarry", there, 40), ("foundry", here, 48)) if price]
                with self.subTest(name, pools=pools):
                    page, ends, leaks = self.plates(*quotes, books=books, pools=pools)
                    self.assertEqual((ends, self.above(page), leaks), (("pays", 200, 200), {"ore": wanted}, {"better-as-it-was": (wanted, 80 + 320 + wanted, str(200 - wanted), None)}))

    def test_one_bid_serves_each_unit_once(self):
        for cost, wanted in ((160, ({"ore": 20 * (20 - 8)}, {"ore": 20 * (20 - 8)})), (400, ({}, {"ore": 40 * (20 - 8)})), (500, ({}, {"ore": 40 * (20 - 8)}))):
            books = Store(1000, ("ore", 60, 320 + cost, "foundry"))
            books.add("first", 47, "use", "purpose=other place=foundry", f"cr {cost} asset:stock item=ore > expense:supplies item=ore allocated\nitem:ore 20 held:free > out:used")
            page, _, _ = self.plates(("ore", "foundry", "bid", 20, 40, 48), books=books)
            self.assertEqual((self.above(page, "other"), self.above(page)), wanted, cost)

    def test_what_goods_stand_at_when_they_go_into_a_job(self):
        bid = ("ore", "foundry", "bid", 20, 40, 48)
        books = Store(1000, ("ore", 40, 320, "foundry"))
        books.add("worse", 10, "impair", "place=foundry", "cr 120 asset:writedown item=ore > expense:impairment:price item=ore estimated")
        self.assertEqual(self.above(self.plates(bid, books=books, ore=200)[0]), {"ore": 800 - 200})
        books = Store(1000, ("ore", 40, 320, "foundry"))
        books.add("aside", 30, "reserve", "purpose=refinery", "item:ore 40 held:free place=foundry > held:reserved place=foundry lot=order-7")
        self.assertEqual(self.above(self.plates(bid, books=books, shelf="held:reserved lot=order-7")[0]), {"ore": 800 - 320})
        books = Store(1000, ("ore", 40, 320, "foundry"))
        books.add("melted", 48, "yield", "purpose=refinery place=foundry", """cr 320 asset:stock item=ore > asset:stock item=plate allocated
            cr 80 asset:cash place=treasury > asset:stock item=plate
            item:ore 40 held:free > out:spent
            item:plate 4 in:made > held:free""")
        page, ends, _ = self.sells(books, [bid])
        self.assertEqual((ends, self.above(page)), (("pays", 200, 200), {"ore": 800 - 320}))

    def test_ore_that_left_on_a_trip_and_the_best_bid_of_all(self):
        books = Store(1000, ("ore", 40, 320, "quarry"))
        books.add("leaves", 30, "begin", "purpose=haul lot=trip-1", """cr 320 asset:stock item=ore place=quarry lot=- > asset:stock item=ore allocated
            item:ore 40 held:free place=quarry lot=- > held:transit""")
        books.add("lands", 40, "yield", "purpose=haul lot=trip-1", """cr 320 asset:stock item=ore > asset:stock item=ore place=foundry lot=- allocated
            item:ore 40 held:transit > held:free place=foundry lot=-""")
        page, ends, leaks = self.plates(("ore", "quarry", "bid", 15, 40, 30), ("ore", "foundry", "bid", 20, 10, 48), ("ore", "foundry", "bid", 18, 30, 48), books=books)
        haul, refinery = 40 * 15 - 320, 200 + 540 - 600
        self.assertEqual({(row["purpose"], row["amount"]) for row in self.purpose(page, "refinery")["forgone"]}, {("haul", str(haul)), ("refinery", str(refinery))})
        self.assertEqual((ends, leaks["better-as-it-was"]), (("pays", 200, 200), (haul + refinery, 400 + haul + refinery, str(200 - haul - refinery), None)))
        [found] = of(page["findings"], kind="better-as-it-was")
        self.assertEqual([(row["item"], row["amount"], row["quote"]["place"], row["quote"]["price"]) for row in found["goods"]], [("ore", str(haul + refinery), "foundry", "20")])

    def test_a_ship_built_from_plates_that_others_wanted(self):
        for dock in ("ship-1", "job-1"):
            books = Store(1000, ("plate", 4, 400, "foundry"))
            books.add("keel", 40, "begin", f"purpose=yard lot={dock}", """cr 400 asset:stock item=plate place=foundry lot=- > asset:plant:building item=hauler place=foundry allocated
                item:plate 4 held:free place=foundry lot=- > held:job place=foundry""")
            books.add("launch", 48, "yield", f"purpose=yard lot={dock}", """cr 400 asset:plant:building item=hauler place=foundry > asset:plant item=hauler place=foundry lot=ship-1 allocated
                item:plate 4 held:job place=foundry > out:spent
                item:hauler 1 in:made > held:service place=foundry lot=ship-1""")
            for bid, wanted in ((150, [("dear-make", str(600 - 500), "600", "200")]), (125, [])):
                page = self.flows(books, policy([purpose("yard", None, "build")], quotes=[("plate", "foundry", "bid", bid, 4, 40), ("hauler", "foundry", "ask", 500, 1, 48)]))
                self.assertEqual([(row["kind"], row["amount"], row["share"]["amount"], row["forgone"]) for row in page["findings"] if row["kind"].startswith("dear")], wanted, dock)

    def test_the_best_bid_for_goods_that_one_purpose_used_twice(self):
        books = Store(1000, ("fuel", 20, 80, "aurora"))
        for name, hour in (("first", 10), ("next", 40)):
            books.burn(name, hour, 10, 40, "place=aurora purpose=shop")
        books.add("fare", 50, "earn", "place=aurora party=guest purpose=shop", "cr 90 revenue:service > asset:cash place=treasury")
        for bids, best in (((6, 7), "7"), ((7, 6), "7")):
            page = self.flows(books, policy(SHOPS, quotes=[("fuel", "aurora", "bid", bid, 10, hour) for bid, hour in zip(bids, (10, 40))]))
            [found] = of(page["findings"], kind="better-as-it-was")
            self.assertEqual((found["amount"], [(row["amount"], row["quote"]["price"]) for row in found["goods"]]), (str(130 - 80), [(str(130 - 80), best)]))

    def test_what_others_bid_is_no_doubt_about_a_friends_price(self):
        books = Store(1000)
        books.add("b", 10, "buy", "place=foundry party=ally purpose=refinery", "cr 320 asset:cash place=treasury > asset:stock item=ore\nitem:ore 40 in:bought > held:free")
        books.add("rest", 11, "open", "place=quarry", "cr 80 equity:opening > asset:stock item=ore\nitem:ore 10 in:opening > held:free")
        books.add("u", 20, "use", "place=foundry purpose=refinery", "cr 320 asset:stock item=ore > expense:supplies item=ore allocated\nitem:ore 40 held:free > out:used")
        books.add("v", 20, "use", "place=quarry purpose=refinery", "cr 80 asset:stock item=ore > expense:supplies item=ore allocated\nitem:ore 10 held:free > out:used")
        page = self.flows(books, policy([purpose("refinery", None, "earn")], parties=[("ally", "related")],
            quotes=[("ore", "foundry", "ask", 10, 40, 10), ("ore", "foundry", "bid", 9, 40, 20), ("ore", "quarry", "bid", 9, 10, 20)]))
        self.assertEqual(self.above(page), {"ore": 40 * 9 - 320 + 10 * 9 - 80})
        self.assertEqual([(gap["what"], gap["low"], gap["entries"]) for gap in self.purpose(page, "refinery")["range"]["gaps"]], [("friend-price", str(320 - 400), ["u"])])

    def test_what_still_lies_there_has_not_been_given_up(self):
        for price in (600, None):
            page, _, leaks = self.plates(("ore", "foundry", "bid", 20, 40, 48), price=price)
            self.assertEqual((self.above(page), "better-as-it-was" in leaks), ({"ore": 480}, True) if price else ({}, False))
        books = Store(1000, ("ore", 40, 320, "quarry"))
        books.add("carried", 40, "move", "purpose=refinery", """cr 320 asset:stock item=ore place=quarry > asset:stock item=ore place=foundry allocated
            item:ore 40 held:free place=quarry > held:free place=foundry""")
        books.add("back", 45, "sell", "purpose=refinery place=foundry party=vega", "cr 320 asset:stock item=ore > asset:cash place=treasury\nitem:ore 40 held:free > in:bought")
        page = self.flows(books, policy([purpose("refinery", None, "earn")], quotes=[("ore", "quarry", "bid", 20, 40, 40)]))
        self.assertEqual(self.above(page), {})

    def test_fuel_that_others_would_have_bought(self):
        for bid, wanted in ((6, [("trade", 60 - 40, 10, "-10")]), (5, [])):
            books = Store(1000, ("fuel", 10, 40, "aurora"))
            books.burn("fly", 24, 10, 40, "place=aurora purpose=run-1")
            books.add("fare", 30, "earn", "place=aurora party=guest purpose=run-1", "cr 50 revenue:service > asset:cash place=treasury")
            page = self.flows(books, policy([purpose("trade", None, "earn"), purpose("run-1", "trade", "earn")], quotes=[("fuel", "aurora", "bid", bid, 10, 24)]))
            self.assertEqual(self.ask(page, "better-as-it-was", "result", "withIt"), [(("run-1",) + row[1:]) for row in wanted])
            self.assertEqual([int(row["whole"]["forgone"]) for row in page["purposes"] if row["whole"]], [10 * (bid - 4)])

    def rent(self, *bills, station=None, goods=("water", 4, 45, "aurora"), hours=(20, 48), more=lambda books: None, **span):
        books = Store(1000, goods)
        books.sell("guests", hours[0], "water", 4, 45, 60, "purpose=shop")
        for number, lines in enumerate(bills):
            books.add(f"rent-{number}", hours[1], "spend", "place=aurora party=yard", "\n".join(f"cr {amount} asset:cash place=treasury > {cost}" for amount, cost in lines))
        more(books)
        return self.flows(books, policy([purpose("works", None, "earn"), purpose("shop", "works", "earn"), purpose("station", station, "support")], **span))

    def shared(self, page, *names):
        return [int(self.purpose(page, name)["shared"]["amount"]) for name in names]

    def test_a_share_of_the_rent_stands_beside_what_the_shop_used(self):
        shop, rest = (25, "expense:upkeep purpose=shop"), (75, "expense:upkeep purpose=station")
        one, two = self.rent([shop, rest]), self.rent([shop], [rest])
        for page, shares, field in ((one, [25, 75], "25"), (two, [0, 0], None)):
            self.assertEqual((self.ends(page, "shop"), self.shared(page, "shop", "station")), ([("costs", 60 - 45 - 25, 60 - 45 - 25)], shares))
            [found] = of(page["findings"], kind="losing")
            self.assertEqual((found["purpose"], found["amount"], found.get("shared")), ("shop", "10", field))
        self.assertEqual([self.purpose(one, name)["shared"]["entries"] for name in ("shop", "station")], [["rent-0"], ["rent-0"]])
        self.assertEqual(int(self.purpose(one, "works")["whole"]["shared"]), 25)
        inside = self.rent([shop, rest], station="works")
        self.assertEqual((self.shared(inside, "shop", "station"), self.purpose(inside, "works")["whole"]["shared"]), ([25, 75], "0"))

    def test_what_makes_two_lines_of_one_entry_costs_of_their_own(self):
        for name, first, second, shares in (
                ("nobody", "expense:upkeep purpose=shop", "expense:upkeep", [25]), ("two-pilots", "expense:labor purpose=shop actor=pilot-1", "expense:labor purpose=station actor=pilot-2", [0, 0]),
                ("one-pilot", "expense:labor purpose=shop actor=pilot-1", "expense:labor purpose=station actor=pilot-1", [25, 75]), ("two-costs", "expense:upkeep purpose=shop", "expense:fee purpose=station", [0, 0]),
                ("two-words", "expense:fee:listing purpose=shop", "expense:fee:docking purpose=station", [0, 0]), ("two-places", "expense:upkeep purpose=shop place=aurora", "expense:upkeep purpose=station place=borealis", [0, 0]),
                ("two-yards", "expense:upkeep purpose=shop", "expense:upkeep purpose=station party=vega", [0, 0]), ("two-ships", "expense:upkeep purpose=shop lot=ship-1", "expense:upkeep purpose=station lot=ship-2", [0, 0]),
                ("two-goods", "expense:supplies purpose=shop item=plate", "expense:supplies purpose=station item=ore", [0, 0]), ("one-purpose", "expense:upkeep purpose=shop", "expense:upkeep purpose=shop place=borealis", [0]),
                ("payouts", "equity:distributed purpose=shop", "equity:distributed purpose=station", [0, 0])):
            with self.subTest(name):
                self.assertEqual(self.shared(self.rent([(25, first), (75, second)]), "shop", "station")[:len(shares)], shares)
        both = lambda item, one, other: f"item:{item} {one} held:free > out:used purpose=shop\nitem:{item} {other} held:free > out:used purpose=station"
        for name, units, shares in (("measured", both("fuel", 1, 3), [0, 0]), ("together", "item:fuel 4 held:free > out:used", [10, 30]), ("one-of-them", "item:fuel 4 held:free > out:used purpose=shop", [10, 30]),
                ("other-goods", f"item:fuel 4 held:free > out:used\n{both('ore', 1, 1)}", [10, 30])):
            books = Store(1000, ("fuel", 4, 40, "aurora"), ("ore", 2, 2, "aurora"))
            books.add("burn", 10, "use", "place=aurora", f"cr 10 asset:stock item=fuel > expense:fuel item=fuel purpose=shop allocated\ncr 30 asset:stock item=fuel > expense:fuel item=fuel purpose=station allocated\n{units}")
            with self.subTest(name):
                self.assertEqual(self.shared(self.flows(books, policy([purpose("shop", None, "earn"), purpose("station", None, "support")])), "shop", "station"), shares)

    def test_two_jobs_of_one_entry_share_only_what_neither_has_alone(self):
        one, other = "asset:wip:goods lot=job-1", "asset:wip:goods lot=job-2"
        ore = lambda cost, job: f"cr {cost} asset:stock item=ore lot=- > {job} allocated"
        units = lambda *far: "\n".join(f"item:ore {count} held:free lot=- > {cell}" for count, cell in far)
        for name, moves, shares in (
                ("own-ore", (ore(30, one), ore(50, other), units((3, "held:job lot=job-1"), (5, "held:job lot=job-2"))), [0, 0]),
                ("own-fuel", (ore(30, one), ore(50, other), units((3, "out:used lot=job-1"), (5, "out:used lot=job-2"))), [0, 0]),
                ("one-heap", (ore(30, one), ore(50, other), units((8, "out:used"))), [30, 50]), ("only-one-weighed", (ore(30, one), ore(50, other), units((3, "held:job lot=job-1"), (5, "out:used"))), [30, 50]),
                ("wages", (f"cr 30 asset:cash place=treasury > {one}", f"cr 50 asset:cash place=treasury > {other}"), [30, 50]),
                ("two-purses", (f"cr 30 asset:cash place=treasury > {one}", f"cr 50 asset:cash place=aurora > {other}"), [0, 0]),
                ("opening", (f"cr 30 equity:opening > {one}", f"cr 50 equity:opening > {other}"), [0, 0]), ("a-friend-pays", (f"cr 30 equity:contributed party=patron > {one}", f"cr 50 equity:contributed party=patron > {other}"), [30, 50])):
            books = Store(1000, ("ore", 8, 80, "aurora"))
            for number, who in enumerate(("shop", "station"), 1):
                books.add(f"job-{number}", 5, "begin", f"place=aurora purpose={who} lot=job-{number}", "count 1 memo:contra > memo:open:job")
            books.add("divided", 10, "spend", "place=aurora", "\n".join(moves))
            for number, (who, cost) in enumerate((("shop", 30), ("station", 50)), 1):
                books.add(f"end-{number}", 20, "close", f"place=aurora purpose={who} lot=job-{number}", f"cr {cost} asset:wip:goods > expense:waste allocated")
            with self.subTest(name):
                page = self.flows(books, policy([purpose("shop", None, "earn"), purpose("station", None, "support")]))
                self.assertEqual((self.shared(page, "shop", "station"), [int(self.purpose(page, who)["result"]) for who in ("shop", "station")]), (shares, [-30, -50]))

    def test_goods_and_ships_that_one_entry_buys_are_no_common_cost(self):
        works, labor = [purpose("shop", None, "earn"), purpose("station", None, "support")], "cr 30 asset:cash place=treasury > asset:wip:labor lot=job-2"
        water = "cr 70 asset:cash place=treasury > asset:stock item=water lot=-"
        for name, moves, shares in (("bought", (water, "item:water 5 in:bought > held:free lot=-", labor), [0, 0]), ("freight", (water, labor), [70, 30]),
                ("other-goods", (water, "item:fuel 5 in:bought > held:free lot=-", labor), [70, 30]), ("elsewhere", (water, "item:water 5 in:bought > held:free lot=- place=borealis", labor), [70, 30]),
                ("own-parcel", (water, "item:water 5 in:bought > held:free lot=parcel-1", labor), [70, 30]), ("moved", (water, "item:water 5 held:free lot=- place=borealis > held:free lot=- place=aurora", labor), [70, 30])):
            books = Store(1000, ("water", 5, 20, "aurora"), ("water", 5, 5, "borealis"))
            books.add("job-2", 5, "begin", "place=aurora purpose=station lot=job-2", "count 1 memo:contra > memo:open:job")
            books.add("paid", 10, "spend", "place=aurora purpose=shop", "\n".join(moves))
            books.add("poured", 20, "use", "place=aurora purpose=shop", "cr 90 asset:stock item=water > expense:supplies item=water allocated")
            books.add("ended", 21, "close", "place=aurora purpose=station lot=job-2", "cr 30 asset:wip:labor > expense:waste allocated")
            with self.subTest(name):
                self.assertEqual(self.shared(self.flows(books, policy(works)), "shop", "station"), shares)
        for where, shares in (("expense:waste", [54, 70 - 54]), ("equity:distributed party=pilot-1", [0, 0]), ("equity:unidentified unexplained", [0, 0])):
            books = Store(1000, ("water", 5, 20, "aurora"))
            books.add("job-2", 5, "begin", "place=aurora purpose=station lot=job-2", "count 1 memo:contra > memo:open:job")
            books.add("paid", 10, "spend", "place=aurora purpose=shop", f"{water}\n{labor}")
            books.add("gone", 20, "lose", "place=aurora item=water", f"cr 90 asset:stock item=water > {where}")
            with self.subTest(where):
                rows = {row["id"]: int(row["shared"]["amount"]) for row in self.flows(books, policy(works))["purposes"]}
                self.assertEqual([rows["shop"], rows.get("unassigned", 0)], shares)
        ship = lambda cost, lot, how: f"cr {cost} asset:cash place=treasury > asset:plant item=hauler lot={lot}" + f"\nitem:hauler 1 in:bought > held:service lot={lot}" * how
        pass_ = lambda cost, lot, how: f"cr {cost} asset:cash place=treasury > asset:right lot={lot}"
        ship_beside_wages = lambda cost, lot, how: ship(cost, lot, how) if lot == "thing-1" else pass_(cost, lot, how)
        for name, line, account, first, bought, shares in (("two-ships", ship, "asset:plant item=hauler", 0, True, [0, 0]), ("one-refit", ship, "asset:plant item=hauler", 500, False, [30, 70]), ("two-passes", pass_, "asset:right", 0, False, [30, 70]),
                ("a-ship-and-a-pass", ship_beside_wages, None, 0, True, [0, 0])):
            books = Store(2000)
            for number, who in enumerate(("shop", "station"), 1):
                books.add(f"own-{number}", 5, "buy", f"place=aurora purpose={who} lot=thing-{number}", line(first, f"thing-{number}", True) if first else "count 1 memo:contra > memo:open:thing")
            books.add("paid", 10, "spend", "place=aurora", "\n".join(line(cost, f"thing-{number}", bought) for number, cost in ((1, 30), (2, 70))))
            for number, (who, cost) in enumerate((("shop", 30), ("station", 70)), 1):
                books.add(f"gone-{number}", 20, "lose", f"place=aurora purpose={who} lot=thing-{number}", f"cr {first + cost} {account or ('asset:right', 'asset:plant item=hauler')[who == 'shop']} > expense:loss:storm allocated")
            with self.subTest(name):
                self.assertEqual(self.shared(self.flows(books, policy(works)), "shop", "station"), shares)

    def test_a_parent_shares_only_what_is_divided_beyond_it(self):
        works = [purpose("lantern", None, "earn"), purpose("base", "lantern", "earn"), purpose("shop", "base", "earn"), purpose("station", "base", "support"), purpose("harbor", "lantern", "support"), purpose("arms", None, "defend")]
        for bill, wanted in ((dict(shop=25, station=75), dict(shop=25, station=75, base=0, lantern=0)), (dict(shop=25, station=35, harbor=40), dict(shop=25, station=35, harbor=40, base=60, lantern=0)),
                (dict(shop=25, arms=75), dict(shop=25, arms=75, base=25, lantern=25)), (dict(shop=25, base=75), dict(shop=25, base=0, lantern=0))):
            books = Store(1000)
            books.add("rent", 10, "spend", "place=aurora party=yard", "\n".join(f"cr {amount} asset:cash place=treasury > expense:upkeep purpose={name}" for name, amount in bill.items()))
            page = self.flows(books, policy(works))
            with self.subTest(bill):
                self.assertEqual({name: int((self.purpose(page, name)["whole"] or {"shared": self.shared(page, name)[0]})["shared"]) for name in wanted}, wanted)

    def test_a_payment_explained_later_is_divided_when_it_is_explained(self):
        books = Store(1000)
        books.add("gap", 10, "gap", "place=aurora", "cr 100 asset:cash place=treasury > equity:unidentified unexplained")
        books.add("told", 20, "explain", "place=aurora", "cr 25 equity:unidentified > expense:upkeep purpose=shop clears=gap:0\ncr 75 equity:unidentified > expense:upkeep purpose=station clears=gap:0")
        self.assertEqual(self.shared(self.flows(books, policy([purpose("shop", None, "earn"), purpose("station", None, "support")])), "shop", "station"), [25, 75])

    def test_a_share_of_the_rent_goes_on_with_the_goods(self):
        works = [purpose(name, None, aim) for name, aim in (("refinery", "make"), ("arms", "make"), ("shop", "earn"), ("station", "support"))]
        for idle, jobs, shares in (("purpose=station", ("refinery", "arms"), [15, 15, 0, 20, 10]), ("", ("refinery", "arms"), [15, 15, 0, 20, 0]), ("purpose=station", ("refinery", "refinery"), [15, 15, 0, 20, 10]), ("purpose=refinery", ("refinery", "refinery"), [0, 0, 0, 0, 0])):
            books = Store(1000, ("ore", 40, 320, "foundry"))
            for number, name in enumerate(jobs, 1):
                books.add(f"runs-{number}", 48, "begin", f"purpose={name} lot=job-{number}", """cr 160 asset:stock item=ore place=foundry lot=- > asset:wip:goods allocated
                    item:ore 20 held:free place=foundry lot=- > held:job""")
            books.add("rent", 49, "spend", "party=yard", f"""cr 30 asset:cash place=treasury > asset:wip:rent lot=job-1
                cr 20 asset:cash place=treasury > asset:wip:rent lot=job-2
                cr 10 asset:cash place=treasury > expense:idle {idle}""")
            books.add("plates", 50, "yield", "purpose=refinery lot=job-1", """cr 160 asset:wip:goods > asset:stock item=plate place=foundry lot=- allocated
                cr 30 asset:wip:rent > asset:stock item=plate place=foundry lot=- allocated
                item:ore 20 held:job > out:spent
                item:plate 4 in:made > held:free place=foundry lot=-""")
            books.add("sold", 60, "sell", "place=foundry party=vega purpose=shop", """cr 150 revenue:goods item=plate > asset:cash place=treasury
                cr 95 asset:stock item=plate > expense:goods item=plate allocated
                item:plate 2 held:free > out:sold""")
            books.add("spoiled", 61, "lose", "place=foundry purpose=refinery", "cr 95 asset:stock item=plate > expense:loss:raid item=plate allocated\nitem:plate 2 held:free > out:lost")
            books.add("ended", 62, "close", f"purpose={jobs[1]} lot=job-2", "cr 160 asset:wip:goods > expense:waste allocated\ncr 20 asset:wip:rent > expense:waste allocated\nitem:ore 20 held:job > out:lost")
            page = self.flows(books, policy(works))
            waste = "arms" if jobs[1] == "arms" else None
            told = self.shared(page, "shop", "refinery", "arms", "station")
            with self.subTest(idle=idle, jobs=jobs):
                self.assertEqual(told, [shares[0], shares[1] + (0 if waste else shares[3]), shares[3] if waste else 0, shares[4]])

    def test_a_bill_for_a_trip_and_for_the_rent_is_one_divided_cost(self):
        works = [purpose(name, None, aim) for name, aim in (("shop", "earn"), ("station", "support"), ("mine", "make"))]
        def shares(*lines):
            books = Store(1000)
            books.add("trip", 1, "begin", "place=quarry purpose=mine lot=run-1", "count 1 memo:contra > memo:open:run")
            books.add("bill", 2, "spend", "place=aurora party=yard", "\n".join(f"cr {amount} {purse} > {cost}" for amount, purse, cost in lines))
            books.add("lands", 3, "arrive", "place=aurora purpose=mine lot=run-1", "cr 25 asset:wip:labor place=quarry > asset:stock item=ore lot=- allocated\nitem:ore 25 in:mined > held:free lot=-")
            books.sell("s", 24, "ore", 10, 10, 80, "purpose=shop")
            return self.shared(self.flows(books, policy(works)), "shop", "station", "mine")
        cash, bank, trip = "asset:cash place=treasury", "asset:cash place=wallet-1", "asset:wip:labor lot=run-1 place=quarry"
        rent, tax = "expense:upkeep purpose=station", "expense:tax purpose=station"
        self.assertEqual(shares((25, cash, trip), (75, cash, rent)), [25 * 10 // 25, 75, 0])
        self.assertEqual(shares((25, cash, trip), (40, cash, rent), (35, cash, rent.replace("station", "shop"))), [35 + 10, 40, 0])
        for lines in (((25, cash, trip), (70, cash, rent), (5, cash, tax)), ((25, cash, trip), (75, bank, rent)), ((25, cash, trip), (75, cash, rent.replace("station", "mine"))), ((25, cash, trip), (75, rent, cash))):
            self.assertEqual(shares(*lines), [0, 0, 0])

    def tied(self, books, *names, works=None, **span):
        page = self.flows(books, policy(works or [purpose("firm", None, "earn"), purpose("shop", "firm", "earn"), purpose("order-1", "firm", "earn", "order")], **span))
        rows = {row["id"]: row for row in page["purposes"]}
        return [int(rows[name]["average"]) for name in names]

    def test_a_hauler_without_a_home_is_tied_up_by_the_purpose_that_bought_it(self):
        books, works = Store(1000), [purpose(name, "firm", "earn") for name in ("trade-loop", "guest-water")]
        books.add("ship", 0, "buy", "purpose=trade-loop party=kestrel", "cr 160 asset:cash place=treasury > asset:plant item=hauler lot=ship-1\nitem:hauler 1 in:bought > held:service lot=ship-1")
        books.buy("crates", 0, "crate", 4, 40, "purpose=trade-loop")
        books.buy("water", 0, "water", 9, 90, "purpose=guest-water")
        page = self.flows(books, policy([purpose("firm", None, "earn"), *works]))
        self.assertEqual({row["id"]: row["average"] for row in page["purposes"]}, {"firm": "0", "trade-loop": str(160 + 40), "guest-water": "90"})
        self.assertEqual(self.purpose(page, "firm")["whole"]["average"], str(160 + 40 + 90))
        self.assertEqual([row["average"] for cut in page["cuts"] if cut["by"] == "place" for row in cut["rows"] if row["id"] == "treasury"], [str(1000 - 160 - 40 - 90)])

    def test_what_is_tied_up_counts_for_as_long_as_it_was(self):
        half, rest = 168 // 2, 168 // 4
        def shop(*rows, names=("shop",)):
            books = Store(1000)
            for name, hour, kind, at, moves in rows:
                books.add(name, hour, kind, f"place=aurora {at}", moves)
            return self.tied(books, *names)
        crates = ("b", half, "buy", "purpose=shop party=vega", "cr 40 asset:cash place=treasury > asset:stock item=crate\nitem:crate 4 in:bought > held:free")
        sold = ("s", half + rest, "sell", "purpose=shop party=vega", "cr {} revenue:goods item=crate > {}\ncr 40 asset:stock item=crate > expense:goods item=crate allocated\nitem:crate 4 held:free > out:sold")
        paid, owed = "asset:cash place=treasury", "asset:receivable lot=claim-1"
        sale = lambda price, purse: (*sold[:4], sold[4].format(price, purse))
        self.assertEqual(shop(crates), [40 // 2])
        self.assertEqual(shop(crates, sale(80, paid)), [40 // 4])
        self.assertEqual(shop(crates, sale(80, owed)), [40 // 4 + 80 // 4])
        doubt = ("d", half + rest, "impair", "party=vega", f"cr 60 asset:allowance lot=claim-1 > expense:credit estimated")
        self.assertEqual(shop(crates, sale(80, owed), doubt), [40 // 4 + (80 - 60) // 4])
        gone = ("g", half + rest, "impair", "party=vega", f"cr 60 {owed} > asset:allowance lot=claim-1")
        self.assertEqual(shop(crates, sale(80, owed), doubt, gone), [40 // 4 + (80 - 60) // 4])
        self.assertEqual(shop(("o", half, "order", "purpose=order-1", f"cr 80 {paid} > asset:restricted lot=offer-1"), names=("shop", "order-1")), [0, 80 // 2])
        job = ("j", half + rest, "begin", "purpose=order-1", "cr 40 asset:stock item=crate > asset:wip:goods lot=job-1 allocated\nitem:crate 4 held:free > held:job lot=job-1")
        self.assertEqual(shop(crates, job, names=("shop", "order-1")), [40 // 4, 40 // 4])
        right = ("r", half, "begin", "purpose=order-1 party=kestrel", f"cr 80 {paid} > asset:right lot=berth-1")
        self.assertEqual(shop(right, names=("order-1",)), [80 // 2])

    def test_an_allowance_stands_against_the_oldest_claims(self):
        def told(*rows, names=("shop", "order-1"), start=0):
            books = Store(1000)
            for at, (hour, purpose, kind, line) in enumerate(rows):
                books.add(f"e{at}", hour, kind, f"party=vega{purpose and ' purpose=' + purpose}", f"cr {line}")
            return self.tied(books, *names, start=start, stop=start + 168)
        claim, doubt = "asset:receivable", "asset:allowance"
        two = (0, "shop", "sell", f"40 revenue:service > {claim}"), (0, "order-1", "sell", f"40 revenue:service > {claim}")
        self.assertEqual(told(*two), [40, 40])
        self.assertEqual(told(*two, (0, "", "impair", f"60 {doubt} > expense:credit")), [0, 80 - 60])
        self.assertEqual(told(*two, (0, "", "impair", f"60 {doubt} > expense:credit"), (84, "", "impair", f"30 expense:credit > {doubt}")), [(40 - 30) // 2, (80 - 60 + 40) // 2])
        self.assertEqual(told(*two, (0, "", "impair", f"60 {doubt} > expense:credit"), (0, "", "impair", f"40 {claim} > {doubt}"), (84, "", "collect", f"10 {claim} > asset:cash place=treasury")), [0, 80 - 60 - 10 // 2])
        self.assertEqual(told(two[0], (1, "", "impair", f"40 {doubt} > expense:credit"), (2, "", "impair", f"40 {claim} > {doubt}"), (3, "", "impair", f"40 {doubt} > {claim}"), names=("shop",), start=84), [0])
        self.assertEqual(told(two[0], (84, "", "impair", f"10 expense:credit > {doubt}"), names=("shop", "unassigned")), [40, 10 // 2])
        early = (84, "", "impair", f"40 expense:credit > {doubt}"), (126, "", "impair", f"40 {doubt} > expense:credit")
        self.assertEqual(told(two[0], *early, names=("shop", "unassigned")), [40, 40 // 4])
        self.assertEqual(told(two[0], *early, (126, "", "impair", f"20 {doubt} > expense:credit"), names=("shop", "unassigned")), [40 - 20 // 4, 40 // 4])
        self.assertEqual(told(*two, (0, "", "collect", f"90 {claim} > asset:cash place=treasury"), names=("shop", "order-1", "unassigned")), [0, 0, 80 - 90])

    def test_claims_given_up_one_after_another_are_lost_from_the_oldest(self):
        books = Store(1000)
        for name, hour in (("shop", 1), ("order-1", 2)):
            books.add(name, hour, "sell", f"party=vega purpose={name}", "cr 40 revenue:service > asset:receivable")
        for at, amount in enumerate((40, 30, 20)):
            books.add(f"d{at}", 10 + 10 * at, "impair", "party=vega", f"cr {amount} asset:allowance > expense:credit")
        page = self.flows(books, policy([purpose("shop", None, "earn"), purpose("order-1", None, "earn", "order")]))
        lost = {row["id"]: [(line["amount"], line["entries"]) for line in row["lost"]] for row in page["purposes"]}
        self.assertEqual(lost, {"shop": [("40", ["d0"])], "order-1": [(str(30 + 40 - 30), ["d1", "d2"])], "unassigned": [(str(20 - 10), ["d2"])]})

    def test_a_shelf_below_zero_ties_up_nobodys_money(self):
        books = Store(1000)
        books.buy("b", 0, "crate", 4, 40, "purpose=shop")
        books.sell("s", 84, "crate", 6, 60, 90, "purpose=shop")
        self.assertEqual(self.tied(books, "shop", "unassigned"), [40 // 2, -20 // 2])
        books.buy("c", 126, "crate", 4, 40, "purpose=order-1")
        self.assertEqual(self.tied(books, "shop", "order-1", "unassigned"), [40 // 2, 20 // 4, -20 // 4])

    def test_a_refund_of_a_shared_bill_takes_the_share_back_first(self):
        shop, rest = (25, "expense:upkeep purpose=shop"), (75, "expense:upkeep purpose=station")
        own = lambda books: books.add("bill", 50, "spend", "place=aurora party=yard purpose=shop", "cr 15 asset:cash place=treasury > expense:upkeep")
        def back(*lines):
            return lambda books: (own(books), books.add("back", 60, "collect", "place=aurora party=yard", "\n".join(f"cr {amount} expense:upkeep purpose={name} > asset:cash place=treasury" for amount, name in lines)))
        for name, more, shares in (("none", own, [25, 75]), ("shared", back((5, "shop"), (15, "station")), [20, 60]), ("own", back((10, "shop")), [25, 75]), ("more-than-its-own", back((20, "shop")), [20, 75])):
            with self.subTest(name):
                page = self.rent([shop, rest], more=more)
                self.assertEqual(self.shared(page, "shop", "station"), shares)
        moved = self.rent([(100, "expense:upkeep purpose=station")], more=lambda books: books.add("divide", 60, "classify", "place=aurora party=yard", "cr 25 expense:upkeep purpose=station > expense:upkeep purpose=shop allocated"))
        self.assertEqual(self.shared(moved, "shop", "station"), [25, 0])
        for bill, shares in ((25, [0]), (100, [25])):
            named = self.rent([(bill, "expense:upkeep")], more=lambda books: books.add("named", 48, "spend", "place=aurora party=yard", "cr 25 expense:upkeep > expense:upkeep purpose=shop allocated", known=60, corrects="rent-0"))
            self.assertEqual((self.shared(named, "shop"), self.ends(named, "shop")[0][1]), (shares, -10))

    def test_a_share_from_before_the_period_counts_only_since_the_start(self):
        shop, rest = (25, "expense:upkeep purpose=shop"), (75, "expense:upkeep purpose=station")
        books = Store(1000, ("water", 4, 45, "aurora"))
        books.add("rent", 48, "spend", "place=aurora party=yard", "cr 25 asset:cash place=treasury > expense:upkeep purpose=order-1\ncr 75 asset:cash place=treasury > expense:upkeep purpose=watch")
        books.sell("guests", 80, "water", 4, 45, 60, "purpose=order-1")
        page = self.flows(books, policy(ORDERS, start=72))
        self.assertEqual((self.shared(page, "order-1"), self.purpose(page, "order-1")["shared"]["entries"], self.purpose(page, "order-1")["toDate"]["shared"]), ([0], [], "25"))
        self.assertEqual([(row["amount"], row["shared"]) for row in of(page["findings"], kind="losing")], [("10", "25")])

    def test_goods_that_came_as_a_gift_are_tried_at_the_ask(self):
        for name, kind, ask, wanted in (("dear", "related", 6, ("unknown", 50 - 60, 50 - 10)), ("cheap", "related", 4, ("pays", 50 - 40, 50 - 10)), ("unasked", "related", None, ("unknown", None, 50 - 10)), ("vega", "independent", 6, ("pays", 50 - 10, 50 - 10))):
            books = Store()
            books.add("gift", 10, "gain", "place=aurora party=patron purpose=shop", "cr 10 equity:contributed > asset:stock item=water\nitem:water 10 in:given > held:free")
            books.sell("guests", 20, "water", 10, 10, 50, "purpose=shop")
            with self.subTest(name):
                self.assertEqual(self.ends(self.flows(books, policy(SHOPS, parties=[("patron", kind)], quotes=[("water", "aurora", "ask", ask, 50, 10)] if ask else [])), "shop"), [wanted])

    def test_a_bill_that_is_taken_back_needs_a_record_of_its_own(self):
        for name, evidence, moves, wanted in (
                ("credit-note", "receipt-note", "cr 50 expense:upkeep > liability:payable lot=bill-1 agreed", (20, 20)), ("changed-by-it", "receipt-bill", "cr 45 expense:upkeep > liability:payable lot=bill-1 agreed", (20 - 5, 20 - 5)),
                ("on-the-old-one", "receipt-bill", "cr 50 expense:upkeep > liability:payable lot=bill-1 agreed", (20 - 50, 20)), ("typed-away", None, "cr 50 expense:upkeep > liability:payable lot=bill-1 agreed", (20 - 50, 20)),
                ("typed-down", None, "cr 50 expense:upkeep > liability:payable lot=bill-1 agreed\ncr 5 liability:payable lot=bill-1 > expense:upkeep asserted", (20 - 50, 20 - 5))):
            books = Store()
            books.add("guests", 10, "sell", "place=aurora party=guest purpose=shop", "cr 20 revenue:service > asset:cash place=treasury")
            books.add("bill", 20, "bill", "place=aurora party=vega purpose=shop", "cr 50 liability:payable lot=bill-1 > expense:upkeep agreed", receipt="receipt-bill")
            books.add("again", 20, "bill", "place=aurora party=vega purpose=shop", moves, known=30, corrects="bill", evidence=bool(evidence), receipt=evidence)
            with self.subTest(name):
                self.assertEqual([row[1:] for row in self.ends(self.flows(books, policy(SHOPS)), "shop")], [wanted])

    def friendly(self, books, *quotes):
        page = self.flows(books, policy(SHOPS, parties=[("ally", "related")], quotes=list(quotes)))
        return page, self.ends(page, "shop")

    def test_of_a_sale_that_comes_back_only_what_stays_away_is_tried(self):
        bid = ("crate", "aurora", "bid", 3, 10, 20)
        def deal(units, price, paid, into="asset:cash place=treasury", sold=True, shown=True):
            books = Store(1000, ("crate", 10, 80, "aurora"))
            books.sell("s", 24, "crate", 10, 80, 80, "purpose=shop party=ally", into=into, evidence=sold)
            books.back("r", 72, "s", "crate", units, 8 * units, price, paid, "purpose=shop party=ally", purse=into, evidence=shown)
            return books
        claim = "asset:receivable lot=claim-1"
        self.assertEqual(self.friendly(deal(5, 40, 40), bid)[1], [("unknown", 5 * 3 - 40, 40 - 40)])
        self.assertEqual(self.friendly(deal(5, 40, 40, claim), bid)[1], [("unknown", -80, 0)])
        self.assertEqual(self.friendly(deal(5, 40, 40, shown=False), bid)[1], [("unknown", 10 * 3 - 80, 0)])
        self.assertEqual(self.friendly(deal(5, 40, 40, sold=False), bid)[1], [("unknown", 5 * 3 - 40, 0)])
        books = deal(10, 80, 80)
        books.rows[-1]["moves"][-1]["from"] = {"account": "equity:contributed"}
        self.assertEqual(self.friendly(books, bid)[1], [("quiet", 0, 0)])

    def test_what_came_back_uses_no_offer_any_more(self):
        def again(hour, *quotes):
            books = Store(1000, ("crate", 10, 80, "aurora"))
            books.sell("s", 24, "crate", 10, 80, 80, "purpose=shop party=ally")
            books.back("r", 30, "s", "crate", 5, 40, 40, 40, "purpose=shop party=ally")
            books.sell("again", hour, "crate", 5, 40, 40, "purpose=shop party=ally")
            return self.friendly(books, *quotes)[1]
        first, second = (("crate", "aurora", "bid", 3, 10, hour) for hour in (20, 70))
        self.assertEqual(again(35, first), [("unknown", 5 * 3 + 5 * 3 - 80, 0)])
        self.assertEqual(again(80, first), [("unknown", 5 * 3 - 80, 0)])
        self.assertEqual(again(80, first, second), [("unknown", 5 * 3 + 5 * 3 - 80, 0)])

    def test_what_comes_back_after_the_limit_changes_nothing_about_the_sale(self):
        for hour, tried in ((100, 5), (190, 10)):
            books = Store(1000, ("crate", 10, 80, "aurora"))
            books.sell("s", 10, "crate", 10, 80, 80, "purpose=shop party=ally")
            books.add("refund", hour, "refund", "place=aurora purpose=shop party=ally", """
                cr 40 asset:cash place=treasury > revenue:goods item=crate
                cr 40 expense:goods item=crate > asset:stock item=crate allocated
                item:crate 5 out:sold > held:free""")
            page = self.flows(books, policy(SHOPS, stop=336, parties=[("ally", "related")], quotes=[("crate", "aurora", "bid", 3, 10, 9)]))
            self.assertEqual(self.ends(page, "shop"), [("unknown", tried * 3 - tried * 8, 0)], hour)

    def test_an_offer_serves_the_deals_first_that_surely_happened(self):
        books = Store(1000, ("plate", 30, 120, "aurora"))
        for name, hour, price, receipt in (("one", 20, 100, "receipt-1"), ("twin", 21, 100, "receipt-1"), ("two", 22, 50, "receipt-2")):
            books.sell(name, hour, "plate", 10, 40, price, "purpose=shop party=ally", receipt=receipt)
        self.assertEqual(self.friendly(books, ("plate", "aurora", "bid", 5, 20, 10))[1], [("unknown", (50 - 40) + (50 - 40) - 40, 100 + 100 + 50 - 120)])

    def test_what_a_friend_owes_may_never_come(self):
        cash = "asset:cash place=treasury"
        def owes(*rows, week=False, **rest):
            books, rules = self.shop(parties=[("ally", "related"), ("walk-in", "unknown")], **rest)
            for at, (hour, line, about) in enumerate(rows):
                books.add(f"tie-{at}", hour, "lend", f"purpose=shop {about}", line)
            page = self.flows(books, rules)
            return self.ends(page, "shop"), [(row["amount"], row["result"], row["withoutIt"], row["parties"], row["share"], row["entries"]) for row in of(page["findings"], kind="friend-owes")]
        lent = (40, f"cr 50 {cash} > asset:lent lot=loan-1", "party=ally")
        self.assertEqual(owes(lent), ([("unknown", 20 - 50, 20)], [("50", "20", "-30", [{"party": "ally", "amount": "50"}], {"of": "all-open-claims", "amount": "50"}, ["tie-0"])]))
        self.assertEqual(owes(lent, (50, f"cr 35 asset:lent lot=loan-1 > {cash}", "party=ally")), ([("pays", 20 - 15, 20)], []))
        self.assertEqual(owes(lent, (41, f"cr 9 {cash} > asset:advance lot=order-7", "party=walk-in"))[1][0][:4], ("59", "20", str(20 - 59), [{"party": "ally", "amount": "50"}, {"party": "walk-in", "amount": "9"}]))
        self.assertEqual(owes((40, f"cr 50 {cash} > asset:lent lot=loan-1", "party=vega")), ([("pays", 20, 20)], []))
        self.assertEqual(owes((40, "cr 50 equity:contributed > asset:receivable lot=pledge-1", "party=ally")), ([("pays", 20, 20)], []))
        bill = (40, "cr 50 liability:payable lot=bill-1 > asset:advance lot=order-7", "party=ally")
        self.assertEqual(owes(bill), ([("pays", 20, 20)], []))
        self.assertEqual(owes(bill, (44, "cr 30 revenue:gain > liability:payable lot=bill-1", "party=ally")), ([("pays", 20 + 30 - 30, 20 + 30)], []))
        self.assertEqual(owes(lent, stop=400), ([("unknown", 20 - 50, 20)], []))
        self.assertEqual(owes(bill, (44, f"cr 30 {cash} > liability:payable lot=bill-1", "party=ally")), ([("unknown", 20 - 30, 20)], [("30", "20", "-10", [{"party": "ally", "amount": "30"}], {"of": "all-open-claims", "amount": "50"}, ["tie-0"])]))

    def test_what_a_friend_owes_and_the_gain_on_what_came_back_are_lost_once(self):
        cash, claim = "asset:cash place=treasury", "asset:receivable lot=claim-1"
        def deal(into, paid=0, water=30):
            books = Store(1000, ("water", 10, water, "aurora"), ("crate", 10, 80, "aurora"))
            books.sell("vega", 20, "water", 10, water, 10, "purpose=shop party=vega")
            books.sell("s", 24, "crate", 10, 80, 100, "purpose=shop party=ally", into=into)
            if paid:
                books.add("part", 30, "collect", "purpose=shop party=ally", f"cr {paid} {into} > {cash}")
            books.back("r", 72, "s", "crate", 10, 80, 100, 60, "purpose=shop party=ally", purse=into)
            return self.friendly(books)[1]
        self.assertEqual(deal(cash), [("unknown", 10 - 30, 10 - 30 + 40)])
        self.assertEqual(deal(claim), [("unknown", 10 - 30 - 60, 10 - 30 + 40)])
        self.assertEqual(deal(claim, paid=70), [("unknown", 10 - 30, 10 - 30 + 40)])
        self.assertEqual(deal(claim, paid=20), [("unknown", 10 - 30 + 40 - 80, 10 - 30 + 40)])
        self.assertEqual(deal(cash, water=5), [("pays", 10 - 5, 10 - 5 + 40)])
        def again(*rows):
            books = Store(1000, ("water", 10, 30, "aurora"), ("crate", 10, 80, "aurora"))
            books.sell("vega", 20, "water", 10, 30, 10, "purpose=shop party=vega")
            books.sell("s", 24, "crate", 10, 80, 100, "purpose=shop party=ally", into=claim)
            books.add("part", 30, "collect", "purpose=shop party=ally", f"cr 70 {claim} > {cash}")
            for name, units, price, paid in rows:
                books.back(name, 72, "s", "crate", units, 8 * units, price, paid, "purpose=shop party=ally", purse=claim)
            return books
        self.assertEqual(self.friendly(again(("r", 5, 50, 30), ("q", 5, 50, 30)))[1], [("unknown", 10 - 30, 10 - 30 + 40)])
        books = again(("r", 10, 100, 60))
        books.add("more", 72, "buy", "place=aurora purpose=shop party=ally", "cr 20 liability:borrowed lot=s > revenue:gain item=crate\ncr 20 asset:cash place=treasury > liability:borrowed lot=s", known=90, corrects="r")
        self.assertEqual(self.friendly(books)[1], [("unknown", 10 - 30 + 70 - 60 - 20, 10 - 30 + 40 - 20)])

    def test_a_claim_is_lost_where_it_began_and_a_gain_where_it_was_made(self):
        cash, claim = "asset:cash place=treasury", "asset:receivable lot=claim-1"
        works = [purpose("firm", None, "earn"), purpose("shop", "firm", "earn"), purpose("order-1", "firm", "earn", "order")]
        def told(buyer, into, paid=30):
            books = Store(1000, ("crate", 10, 80, "aurora"))
            books.sell("s", 24, "crate", 10, 80, 100, "purpose=shop party=ally", into=into)
            books.back("b", 72, "s", "crate", 5, 40, 50, paid, f"purpose={buyer} party=ally", purse=into)
            quotes = [("crate", "aurora", side, 10, 100, hour) for side in ("bid", "ask") for hour in (24, 72)]
            return [row[1:] for row in self.ends(self.flows(books, policy(works, quotes=quotes, parties=[("ally", "related")])), "shop", "order-1", "firm")]
        self.assertEqual(told("order-1", claim), [(50 - 40 - 100, 50 - 40), (0, 50 - 30), (30 - 100, 30)])
        self.assertEqual(told("order-1", cash), [(50 - 40, 50 - 40), (0, 50 - 30), (10, 30)])
        self.assertEqual(told("shop", claim), [(30 - 100, 30), (0, 0), (30 - 100, 30)])
        self.assertEqual(told("order-1", claim, 60), [(50 - 40 - 100, 50 - 40), (50 - 60, 50 - 60), (-100, 0)])

    def docked(self, books, works, **more):
        rules = policy(works, parties=[("ally", "related"), ("pilot-3", "member")], **more)
        rules["places"] = [{"id": name, "parent": parent, "kind": kind} for name, parent, kind in (("system-1", None, "space"), ("aurora", "system-1", "station"), ("borealis", "system-1", "station"), ("quarry", "system-1", "space"),
            ("hold:pilot-1", None, "ship"), ("hold:pilot-2", None, "ship"), ("hold:pilot-3", "pilot-3", "account"), ("locker", "aurora", "storage"), ("drawer", "locker", "storage"))]
        return self.flows(books, rules)

    def test_what_others_bid_at_a_station_counts_for_its_lockers_and_its_docked_ships(self):
        def sold(out, station, *bids):
            books = Store(1000, ("plate", 10, 100, out))
            books.add("s", 24, "sell", f"place={station} party=ally purpose=shop", f"""cr 200 revenue:goods item=plate > asset:cash place=treasury
                cr 100 asset:stock item=plate place={out} > expense:goods item=plate allocated
                item:plate 10 held:free place={out} > out:sold place={out}""")
            return self.ends(self.docked(books, SHOPS, quotes=[("plate", place, "bid", price, 10, 24) for place, price in bids]), "shop")
        for out in ("hold:pilot-1", "hold:pilot-3", "locker", "drawer", "aurora"):
            for station in ("aurora", "locker"):
                self.assertEqual(sold(out, station, ("aurora", 9), ("borealis", 15)), [("unknown", 90 - 100, 200 - 100)], (out, station))
        self.assertEqual(sold("hold:pilot-1", "borealis", ("aurora", 9), ("borealis", 15)), [("pays", 150 - 100, 200 - 100)])
        for out, station in (("hold:pilot-1", "hold:pilot-1"), ("hold:pilot-1", "-"), ("hold:pilot-3", "hold:pilot-1"), ("quarry", "aurora")):
            self.assertEqual(sold(out, station, ("aurora", 9), ("borealis", 15)), [("unknown", -100, 200 - 100)], (out, station))

    def test_goods_reach_a_place_when_they_leave_the_ship_there(self):
        def moved(*steps):
            books = Store(1000, ("ore", 40, 400, "aurora"), ("ore", 9, 90, "borealis"))
            for number, (station, units, out, into) in enumerate(steps):
                cost = f"cr {10 * units} asset:stock item=ore place={out} > asset:stock item=ore place={into} allocated\n" if out not in ("mined", into) else ""
                goods = f"item:ore {units} {'in:mined' if out == 'mined' else f'held:free place={out}'} > held:{'reserved' if out == into else 'free'} place={into}"
                books.add(f"step-{number}", 24 + number, "move", f"place={station} purpose=haul", cost + goods)
            row = self.purpose(self.docked(books, [purpose("haul", None, "move")]), "haul")
            return [(int(line["amount"]), sorted(line["entries"])) for line in row["moved"]]
        hold, other = "hold:pilot-1", "hold:pilot-2"
        load, unload = ("aurora", 20, "aurora", hold), ("borealis", 20, hold, "borealis")
        self.assertEqual(moved(load), [])
        self.assertEqual(moved(load, unload), [(20, ["step-1"])])
        self.assertEqual(moved(load, ("aurora", 20, hold, "aurora")), [])
        self.assertEqual(moved(load, ("aurora", 20, hold, "locker")), [])
        self.assertEqual(moved(load, ("borealis", 5, hold, "borealis"), ("aurora", 15, hold, "locker")), [(5, ["step-1"])])
        self.assertEqual(moved(load, unload, ("borealis", 9, "borealis", hold), ("borealis", 9, hold, "borealis")), [(20, ["step-1"])])
        self.assertEqual(moved(load, ("borealis", 8, "borealis", hold), ("borealis", 28, hold, "borealis")), [(28, ["step-2"])])
        self.assertEqual(moved(load, ("-", 20, hold, other), ("borealis", 20, other, "borealis")), [(20, ["step-2"])])
        self.assertEqual(moved(load, ("-", 20, hold, other), ("aurora", 20, other, "aurora")), [])
        self.assertEqual(moved(load, ("borealis", 20, hold, hold), ("aurora", 20, hold, "aurora")), [])
        self.assertEqual(moved(("aurora", 20, hold, "aurora")), [(20, ["step-0"])])
        for station, wanted in (("aurora", []), ("borealis", [(20, ["last"])])):
            books = Store(1000, ("ore", 40, 400, "aurora"))
            for name, at, out, into in (("load", "aurora", "held:free place=aurora lot=-", f"held:free place={hold} lot=-"), ("start", "aurora", f"held:free place={hold} lot=-", f"held:transit place={hold}"),
                    ("land", "borealis", f"held:transit place={hold}", f"held:free place={hold} lot=-"), ("last", station, f"held:free place={hold} lot=-", f"held:free place={station} lot=-")):
                books.add(name, 24 + len(books.rows), "move", f"place={at} purpose=haul lot=trip-1", f"item:ore 20 {out} > {into}")
            row = self.purpose(self.docked(books, [purpose("haul", None, "move")]), "haul")
            self.assertEqual([(int(line["amount"]), sorted(line["entries"])) for line in row["moved"]], wanted, station)
        self.assertEqual(moved(("quarry", 7, "mined", hold), ("aurora", 7, hold, "aurora")), [(7, ["step-1"])])
        self.assertEqual(moved(("-", 7, "mined", hold), ("aurora", 7, hold, "aurora")), [(7, ["step-1"])])

    def test_goods_from_no_known_place_reach_another_one_only_if_their_trip_says_so(self):
        for trip, wanted in (("aurora", []), ("quarry", [(5, ["land"])])):
            books = Store(1000)
            books.add("found", 5, "open", "", "item:ore 5 in:opening place=- > held:free place=-")
            books.add("start", 24, "begin", "purpose=haul lot=trip-1", f"item:ore 5 held:free place=- lot=- > held:transit place={trip}")
            books.add("land", 30, "yield", "purpose=haul lot=trip-1", f"item:ore 5 held:transit place={trip} > held:free place=aurora lot=-")
            row = self.purpose(self.docked(books, [purpose("haul", None, "move")]), "haul")
            self.assertEqual([(int(line["amount"]), sorted(line["entries"])) for line in row["moved"]], wanted, trip)

    def test_goods_leave_a_station_when_a_job_or_another_station_takes_them(self):
        def forgone(out, into, station="aurora", bid="aurora", fee=0):
            books = Store(1000, ("ore", 40, 320, out))
            if fee:
                books.add("a-sale", 10, "sell", "place=locker party=guest purpose=order-1", f"cr 100 revenue:goods item=water > asset:cash place=treasury\ncr {fee} asset:cash place=treasury > expense:fee")
            books.add("use", 24, "use", f"place={station} purpose=shop", f"cr 320 asset:stock item=ore place={out} > {'asset:stock item=ore' if into.startswith('held') else 'expense:supplies item=ore'}{into.removeprefix('held:free').removeprefix('out:used')} allocated\nitem:ore 40 held:free place={out} > {into}")
            if into.startswith("held"):
                near = into.removeprefix("held:free ")
                books.add("sold", 72, "sell", f"purpose=shop party=vega place=borealis", f"cr 600 revenue:goods item=ore > asset:cash place=treasury\ncr 320 asset:stock item=ore {near} > expense:goods item=ore allocated\nitem:ore 40 held:free {near} > out:sold")
            page = self.docked(books, SHOPS, quotes=[("ore", bid, "bid", 20, 40, 24)])
            return [int(row["amount"]) for row in self.purpose(page, "shop")["forgone"]]
        for out in ("aurora", "locker", "hold:pilot-1"):
            self.assertEqual(forgone(out, "out:used"), [800 - 320], out)
        self.assertEqual(forgone("aurora", "out:used", fee=10), [800 - 80 - 320])
        self.assertEqual(forgone("hold:pilot-1", "out:used", station="-"), [])
        self.assertEqual(forgone("locker", "held:free place=borealis"), [800 - 320])
        self.assertEqual(forgone("locker", "held:free place=hold:pilot-1"), [])
        self.assertEqual(forgone("locker", "held:free place=aurora"), [])

    def test_asks_and_trades_count_for_the_whole_station(self):
        books = Store(1000)
        books.add("make", 24, "make", "place=foundry purpose=shop", "cr 300 asset:cash place=treasury > asset:stock item=plate place=locker\nitem:plate 10 in:made > held:free place=locker")
        [row] = of(self.docked(books, SHOPS, quotes=[("plate", "aurora", "ask", 20, 10, 24)])["findings"], kind="dear-make")
        self.assertEqual((row["place"], row["amount"]), ("aurora", str(300 - 200)))
        def crossed(station):
            books = Store(1000, ("plate", 8, 40, "hold:pilot-2"))
            books.add("buy", 24, "buy", "place=aurora purpose=shop party=vega actor=pilot-1", "cr 100 asset:cash place=treasury > asset:stock item=plate place=hold:pilot-1\nitem:plate 10 in:bought > held:free place=hold:pilot-1")
            books.add("sell", 25, "sell", f"place={station} purpose=shop party=guest actor=pilot-2", "cr 56 revenue:goods item=plate > asset:cash place=treasury\ncr 40 asset:stock item=plate place=hold:pilot-2 > expense:goods item=plate allocated\nitem:plate 8 held:free place=hold:pilot-2 > out:sold place=hold:pilot-2")
            return [(row["place"], int(row["amount"])) for row in of(self.docked(books, SHOPS)["findings"], kind="crossed-trades")]
        self.assertEqual((crossed("aurora"), crossed("borealis")), ([("aurora", 8 * (10 - 7))], []))
        for station, fair in (("aurora", 200), ("locker", 200), ("borealis", 140)):
            books = Store(1000)
            books.add("buy", 24, "buy", f"place={station} purpose=shop party=ally", "cr 100 asset:cash place=treasury > asset:stock item=plate place=hold:pilot-1\nitem:plate 10 in:bought > held:free place=hold:pilot-1")
            books.add("sell", 72, "sell", "place=borealis purpose=shop party=guest", "cr 150 revenue:goods item=plate > asset:cash place=treasury\ncr 100 asset:stock item=plate place=hold:pilot-1 > expense:goods item=plate allocated\nitem:plate 10 held:free place=hold:pilot-1 > out:sold")
            page = self.docked(books, SHOPS, quotes=[("plate", "aurora", "ask", 20, 10, 24), ("plate", "borealis", "ask", 14, 10, 24)])
            self.assertEqual(self.ends(page, "shop")[0][1:], (150 - fair, 150 - 100))

    def test_a_gain_on_what_went_to_and_fro_is_a_sale_of_its_purpose(self):
        def shop(party, *more, price=120, into="asset:cash place=treasury", rent=5, evidence=None):
            books = Store(1000)
            books.buy("b", 24, "plate", 10, 80, f"purpose=shop party={party}")
            books.forth("s", 72, "plate", 10, 80, price, f"purpose=shop party={party}", into=into, **({} if evidence is None else {"evidence": evidence}))
            if rent:
                books.add("rent", 80, "pay", "purpose=shop", f"cr {rent} asset:cash place=treasury > expense:upkeep")
            for add in more:
                add(books)
            return self.friendly(books)[1]
        self.assertEqual(shop("vega"), [("pays", 40 - 5, 40 - 5)])
        self.assertEqual(shop("vega", rent=0), [("pays", 40, 40)])
        self.assertEqual(shop("ally"), [("unknown", -5, 40 - 5)])
        self.assertEqual(shop("ally", price=70), [("costs", -10 - 5, -10 - 5)])
        self.assertEqual(shop("vega", rent=50), [("costs", 40 - 50, 40 - 50)])
        self.assertEqual(shop("vega", evidence=False), [("unknown", -5, 40 - 5)])
        self.assertEqual(shop("ally", into="asset:receivable lot=claim-1"), [("unknown", -80 - 5, 40 - 5)])

    def test_what_goes_back_to_a_friend_takes_what_the_friend_brought_first(self):
        cash, first = "asset:cash place=treasury", [("plate", "aurora", side, price, 500, hour) for side, price in (("bid", 9), ("ask", 10)) for hour in (24, 48, 72)]
        def shop(stock, units, cost, *moves, sold=()):
            books = Store(1000, *[("plate", stock, 8 * stock, "aurora")] * (stock > 0))
            books.buy("a", 24, "plate", units, cost, "purpose=shop party=ally")
            books.add("b", 48, "sell", "place=aurora purpose=shop party=ally", "\n".join(moves))
            if sold:
                books.sell("c", 72, "plate", *sold, "purpose=shop party=vega")
            return self.friendly(books, *first)[1]
        gone, back, gain = "item:plate {} held:free > out:sold", "item:plate {} held:free > in:bought", f"cr {{}} revenue:gain item=plate > {cash}"
        left, price, goods = f"cr {{}} asset:stock item=plate > {cash}", f"cr {{}} revenue:goods item=plate > {cash}", "cr {} asset:stock item=plate > expense:goods item=plate allocated"
        both = left.format(40), gain.format(110), back.format(10), price.format(150), goods.format(80), gone.format(10)
        for moves in (both, both[::-1]):
            self.assertEqual(shop(10, 10, 40, *moves), [("pays", 90 - 80, 300 - 40 - 80)])
        self.assertEqual(shop(0, 20, 80, left.format(40), gain.format(20), back.format(10), sold=(10, 40, 90)), [("unknown", 90 - 100, 20 + 90 - 40)])
        self.assertEqual(shop(10, 10, 40, left.format(20), gain.format(30), back.format(5), sold=(15, 100, 135)), [("pays", 135 - 80 - 50, 30 + 135 - 100)])

    def test_a_loss_finds_only_what_stayed_of_a_purchase_whatever_was_paid_for_the_rest(self):
        shop = "purpose=shop party=vega"
        def told(units, cost, price, *more, given=False):
            books = Store(1000, ("plate", 30, 300, "aurora"))
            books.buy("b", 24, "plate", 30, 300, shop)
            if given:
                books.add("s", 48, "use", f"place=aurora {shop}", "\n".join([f"item:plate {units} held:free > in:bought", f"cr {cost} asset:stock item=plate > expense:aid item=plate", *more]))
            else:
                books.forth("s", 48, "plate", units, cost, price, shop, more=more)
            books.lose("raid", 72, "plate", 10, 100)
            page = self.flows(books, policy(SHOPS))
            [own] = [row for row in page["origins"] if row["origin"]["purpose"] == "shop" and row["unit"] == "cr" and row["origin"]["line"] == "stock"]
            return int(self.purpose(page, "shop")["result"]), {(end["end"], end["line"]): int(end["amount"]) for end in own["ends"]}
        stays = {("lost", "casualties"): 25, ("held", "stock"): 75}
        self.assertEqual(told(20, 200, 200), (-25, {("returned", "cash"): 200, **stays}))
        self.assertEqual(told(20, 200, 500), (300 - 25, {("returned", "cash"): 200, **stays}))
        self.assertEqual(told(20, 200, 80), (80 - 200 - 25, {("returned", "cash"): 80, ("used", "other-costs"): 120, **stays}))
        self.assertEqual(told(20, 200, 0, given=True), (-200 - 25, {("given", "aid-given"): 200, **stays}))
        more = "item:plate 10 held:free > out:given", "cr 100 asset:stock item=plate > expense:aid item=plate allocated"
        self.assertEqual(told(30, 300, 0, *more, given=True), (-300 - 100, {("given", "aid-given"): 300}))

    def test_free_goods_that_go_back_leave_no_unpriced_ones_behind(self):
        books, near = Store(1000, ("water", 10, 40, "aurora")), "place=aurora purpose=shop party=vega"
        books.add("gift", 24, "earn", near, "item:water 10 in:given > held:free")
        books.add("home", 48, "aid", near, "item:water 6 held:free > in:given")
        books.sell("sold", 72, "water", 7, 20, 70, "purpose=shop")
        [free] = self.purpose(self.flows(books, policy(SHOPS)), "shop")["unpriced"]
        self.assertEqual((free["unit"], int(free["amount"])), ("item:water", (10 - 6) * 7 // (20 - 6)))
        books = Store(1000)
        books.add("gift", 24, "earn", near, "item:water 4 in:given > held:free\nitem:crate 5 in:given > held:free")
        books.add("more", 30, "earn", near.replace("vega", "guest"), "item:water 10 in:given > held:free")
        books.add("home", 48, "aid", near, "item:water 6 held:free > in:given\nitem:crate 5 held:free > in:given")
        books.add("sold", 72, "sell", near, "cr 70 revenue:goods item=water > asset:cash place=treasury\nitem:water 8 held:free > out:sold")
        [free] = self.purpose(self.flows(books, policy(SHOPS)), "shop")["unpriced"]
        self.assertEqual((free["unit"], int(free["amount"])), ("item:water", 10 - (6 - 4)))

    def test_goods_that_went_back_were_an_ordinary_sale_if_nobody_can_show_their_purchase(self):
        shop, typed, own = "purpose=shop party=vega", dict(evidence=False), ("plate", 10, 100, "aurora")
        def told(*rows, stock=own, name="shop"):
            books = Store(1000, stock)
            for act, *row, how in rows:
                getattr(books, act)(*row, **how)
            return self.ends(self.flows(books, policy(SHOPS)), name)
        back = lambda units, cost, price, at=shop: ("forth", "s", 72, "plate", units, cost, price, at, {})
        bought = lambda name, units, cost, how=typed, at=shop, hour=24: ("buy", name, hour, "plate", units, cost, at, how)
        self.assertEqual(told(bought("b", 10, 10), back(10, 10, 90)), [("unknown", 90 - 100, 90 - 10)])
        self.assertEqual(told(bought("b", 10, 10, {}), back(10, 10, 90)), [("pays", 90 - 10, 90 - 10)])
        self.assertEqual(told(bought("b", 10, 210), back(10, 210, 200), stock=("plate", 10, 80, "aurora")), [("unknown", 200 - 210, 200 - 80)])
        self.assertEqual(told(bought("b", 10, 10), back(4, 4, 36)), [("unknown", 36 - 40, 36 - 4)])
        self.assertEqual(told(bought("b", 10, 10, dict(receipt="paper")), bought("again", 10, 10, dict(receipt="paper")), back(20, 20, 180)), [("pays", 180 - 10 - 100, 180 - 20)])
        self.assertEqual(told(bought("b", 10, 90), back(10, 90, 90), stock=("plate", 10, 90, "aurora")), [("unknown", 90 - 90, 90 - 90)])
        self.assertEqual(told(bought("k", 10, 10, at="purpose=shop party=kestrel"), bought("b", 10, 80, {}), back(10, 80, 90), stock=("ore", 1, 1, "aurora")), [("pays", 90 - 80, 90 - 80)])

    def test_goods_go_back_at_the_price_they_came_for_whatever_else_their_pool_holds(self):
        shop, typed = "purpose=shop party=vega", dict(evidence=False)
        def told(*rows, stock=("plate", 5, 100, "aurora"), name="shop"):
            books = Store(1000, stock)
            for act, *row, how in rows:
                getattr(books, act)(*row, **how)
            return self.ends(self.flows(books, policy(SHOPS)), name)
        sold = ("sell", "sale", 48, "plate", 5, 42, 60, "purpose=shop", {})
        self.assertEqual(told(("buy", "b", 24, "plate", 5, 10, shop, {}), ("buy", "k", 24, "plate", 5, 15, "purpose=shop party=kestrel", typed), sold, ("forth", "s", 72, "plate", 5, 10, 90, shop, {})),
            [("pays", (60 - 55) + (90 - 55), (60 - 42) + (90 - 10))])
        self.assertEqual(told(("buy", "b", 24, "plate", 5, 10, shop, {}), ("buy", "k", 24, "plate", 9, 27, "purpose=shop party=kestrel", typed), ("forth", "s", 72, "plate", 5, 10, 90, shop, {}), ("sell", "sale", 96, "plate", 5, 45, 60, "purpose=shop", {})),
            [("pays", 90 - 10 + 60 - 100, 90 - 10 + 60 - 45)])
        large, few = ("buy", "b", 24, "plate", 10, 100, shop, {}), ("sell", "sale", 48, "plate", 8, 53, 100, "purpose=shop", {})
        self.assertEqual(told(large, ("buy", "k", 24, "plate", 10, 90, "purpose=shop party=kestrel", typed), few, ("forth", "s", 72, "plate", 10, 100, 120, shop, {}), stock=("plate", 10, 10, "aurora")),
            [("pays", 100 - 53 + 120 - 100, 100 - 44 + 120 - 66)])
        self.assertEqual(told(("buy", "b", 24, "plate", 10, 80, shop, {}), ("buy", "k", 24, "plate", 10, 60, "purpose=shop party=kestrel", typed), ("sell", "sale", 48, "plate", 10, 70, 100, "purpose=shop", {}),
            ("forth", "s", 72, "plate", 10, 70, 100, shop, {}), stock=("ore", 1, 1, "aurora")), [("pays", 100 - 80 + 100 - 70, 100 - 70 + 100 - 70)])
        self.assertEqual(told(("buy", "b", 24, "plate", 10, 20, shop, {}), ("add", "c", 24, "buy", "place=aurora purpose=shop party=vega", "cr 60 asset:cash place=treasury > asset:stock item=plate", dict(typed, corrects="b", known=30)),
            ("buy", "k", 24, "plate", 12, 10, "purpose=shop party=kestrel", {}), ("sell", "sale", 48, "plate", 5, 20, 40, "purpose=shop", {}), ("forth", "s", 72, "plate", 10, 70, 100, shop, {}), stock=("ore", 1, 1, "aurora")),
            [("pays", 40 - 20 + 100 - 70, 40 - 7 + 100 - 20)])
        self.assertEqual(told(("buy", "b", 24, "plate", 10, 10, shop, {}), ("buy", "k", 24, "plate", 10, 100, "purpose=shop party=kestrel", typed), ("forth", "s", 72, "plate", 15, 10 + 50, 90, shop, {}), stock=("ore", 1, 1, "aurora")),
            [("pays", 90 - 60, 90 - 10 - 20)])
        self.assertEqual(told(("buy", "b", 24, "plate", 10, 10, shop, typed), ("add", "fee", 48, "pay", "place=aurora purpose=shop", "cr 20 asset:cash place=treasury > asset:stock item=plate", {}), ("forth", "s", 72, "plate", 10, 30, 90, shop, {}), stock=("ore", 1, 1, "aurora")),
            [("pays", 90 - 30, 90 - 30)])
        apart = told(("buy", "b", 24, "plate", 10, 10, "purpose=order-1 party=vega", typed), ("forth", "s", 72, "plate", 10, 10, 90, shop, {}), stock=("plate", 10, 100, "aurora"))
        self.assertEqual(apart, [("unknown", 90 - 100, 90 - 10)])

    def handed(self, *rows, stock=(("plate", 10, 100, "aurora"),), start=0, stop=168, name="shop", party="vega"):
        books = Store(1000, *stock)
        for row in rows:
            evidence = "typed" not in row
            row = [part for part in row if part != "typed"]
            if isinstance(row[1], str):
                books.add(row[0], row[2], row[1], f"place=aurora purpose=shop party={party}", "\n".join(row[3:]), evidence=evidence)
            else:
                books.buy(row[0], row[1], row[2], row[3], row[4], f"purpose=shop party={row[5] if len(row) > 5 else party}", evidence=evidence)
        return self.ends(self.flows(books, policy(SHOPS, start=start, stop=stop, parties=[("ally", "related")])), name)

    def test_what_a_return_would_have_cost_goes_where_its_money_goes(self):
        typed, away, ore = ("b", 24, "plate", 10, 10, "typed"), "item:plate 10 held:free > in:bought", "item:ore 30 in:bought > held:free"
        sold = ("sale", "sell", 96, "cr 90 revenue:goods item=ore > asset:cash place=treasury", "cr {} asset:stock item=ore > expense:goods item=ore allocated", "item:ore 30 held:free > out:sold")
        sale = lambda cost: (*sold[:4], sold[4].format(cost), sold[5])
        self.assertEqual(self.handed(typed, ("s", "use", 72, "cr 10 asset:stock item=plate > expense:aid item=plate", away)), [("costs", -100, -10)])
        self.assertEqual(self.handed((*typed[:-1], "ally", "typed"), ("s", "use", 72, "cr 10 asset:stock item=plate > equity:distributed", away), party="ally"), [("quiet", 0, 0)])
        self.assertEqual(self.handed(typed, ("s", "buy", 72, "cr 10 asset:stock item=plate > asset:stock item=ore allocated", away, ore), sale(10)), [("unknown", 90 - 100, 90 - 10)])
        self.assertEqual(self.handed(("b", 24, "plate", 10, 40, "typed"), ("s", "buy", 72, "cr 15 asset:stock item=plate > asset:stock item=ore allocated", "cr 25 asset:stock item=plate > asset:cash place=treasury allocated", away, ore), sale(15)),
            [("pays", 90 - (100 - 25), 90 - 15)])
        self.assertEqual(self.handed(("b", 24, "plate", 10, 210, "typed"), ("s", "buy", 72, "cr 250 asset:stock item=plate > asset:stock item=ore allocated", away, "item:plate 5 held:free > out:sold", ore), sale(250), stock=(("plate", 20, 160, "aurora"),)),
            [("costs", 90 - 210 - 5 * 8, 90 - 15 * 8)])

    def test_a_swap_back_costs_a_purpose_only_what_it_then_uses(self):
        typed, away, ore = ("b", 24, "plate", 10, 10, "typed"), "item:plate 10 held:free > in:bought", "item:ore 30 in:bought > held:free"
        swap = ("s", "buy", 72, "cr 10 asset:stock item=plate > asset:stock item=ore allocated", away, ore)
        sale = ("sale", "sell", 96, "cr 60 revenue:goods item=plate > asset:cash place=treasury", "cr 50 asset:stock item=plate > expense:goods item=plate allocated", "item:plate 5 held:free > out:sold")
        gift = ("b", "buy", 24, "item:plate 10 in:given > held:free", "typed")
        self.assertEqual(self.handed(typed, swap), [("quiet", 0, 0)])
        self.assertEqual(self.handed(typed, swap, sale, stock=(("plate", 20, 200, "aurora"),)), [("pays", 10, 10)])
        self.assertEqual(self.handed(gift, ("s", "use", 72, "item:plate 10 held:free > in:given")), [("unknown", -100, 0)])

    def test_a_changed_average_is_shared_like_the_cost_that_it_changes(self):
        use = ("use", "use", 72, "cr 14 asset:stock item=fuel > expense:fuel item=fuel allocated", "cr 56 asset:stock item=fuel > expense:fuel item=fuel purpose=order-1 allocated", "item:fuel 10 held:free > out:used")
        rows, stock = (("k", 24, "fuel", 10, 40, "kestrel", "typed"), use), (("fuel", 10, 100, "aurora"),)
        self.assertEqual((self.handed(*rows, stock=stock), self.handed(*rows, stock=stock, name="order-1")), ([("costs", -20, -14)], [("costs", -80, -56)]))

    def test_a_return_that_changes_no_cost_can_still_have_been_a_sale(self):
        back = ("s", "sell", 72, "cr 90 asset:stock item=plate > asset:cash place=treasury", "item:plate 10 held:free > in:bought")
        same = (("plate", 10, 90, "aurora"),)
        self.assertEqual(self.handed(("b", 24, "plate", 10, 90, "typed"), back, stock=same), [("unknown", 0, 0)])
        self.assertEqual(self.handed(("b", 24, "plate", 10, 90), back, stock=same), [("quiet", 0, 0)])
        self.assertEqual(self.handed(("b", 10, "plate", 10, 90, "typed"), back, stock=same, start=48), [("unknown", 0, 0)])
        early = ("e", "sell", 20, "cr 50 asset:stock item=plate > asset:cash place=treasury", "item:plate 5 held:free > in:bought")
        swap = ("s", "buy", 72, "cr 50 asset:stock item=plate > asset:stock item=ore allocated", "item:plate 5 held:free > in:bought", "item:ore 30 in:bought > held:free")
        self.assertEqual(self.handed(("b", 10, "plate", 10, 100, "typed"), early, swap, start=48), [("quiet", 0, 0)])

    def test_what_goes_back_belongs_to_the_oldest_deals_within_the_limit(self):
        back = lambda hour, units, cost, price: ("s", "sell", hour, f"cr {min(cost, price)} asset:stock item=plate > asset:cash place=treasury", f"item:plate {units} held:free > in:bought",
            f"cr {price - cost} revenue:gain item=plate > asset:cash place=treasury" if price > cost else f"cr {cost - price} asset:stock item=plate > expense:other item=plate")
        ends = lambda *rows, **how: self.handed(*rows, **how)
        self.assertEqual(ends(("b", 1, "plate", 10, 5, "typed"), ("c", 100, "plate", 10, 80), back(180, 10, 80, 90), stock=(("plate", 10, 300, "aurora"),), stop=240), [("pays", 10, 10)])
        self.assertEqual(ends(("b", 1, "plate", 10, 80, "typed"), ("c", 100, "plate", 10, 5), back(160, 10, 80, 90), stock=(), stop=240), [("pays", 90 - 80, 90 - 5)])
        self.assertEqual(ends(("b", 24, "plate", 10, 100), ("c", 30, "plate", 10, 10, "typed"), back(72, 10, 100, 90), stock=()), [("costs", -10, -10)])
        self.assertEqual(ends(("b", 24, "plate", 10, 100), ("c", 30, "plate", 10, 40, "typed"), back(72, 12, 100 + 8, 150), stock=(("plate", 10, 200, "aurora"),)), [("pays", 150 - 100 - 2 * 20, 150 - 108)])
        self.assertEqual(ends(("b", 24, "plate", 10, 10, "typed"), back(72, 15, 10 + 50, 160), stock=(("plate", 20, 200, "aurora"),)), [("pays", 160 - 50 - 10 * 10, 160 - 60)])

    def test_only_what_goes_back_has_a_fixed_cost(self):
        cash, back = "asset:cash place=treasury", "item:plate 10 held:free > in:bought"
        more = ("s", "sell", 72, f"cr 200 asset:stock item=plate > {cash}", "cr 10 asset:stock item=plate > expense:other item=plate", back,
            f"cr 100 revenue:goods item=plate > {cash}", "cr 40 asset:stock item=plate > expense:goods item=plate allocated", "item:plate 5 held:free > out:sold")
        self.assertEqual(self.handed(("b", 24, "plate", 10, 210, "typed"), more, stock=(("plate", 20, 160, "aurora"),)), [("pays", 300 - 250, 300 - 15 * 8)])
        beside = ("s", "sell", 72, f"cr 10 asset:stock item=plate > {cash}", f"cr 80 revenue:gain item=plate > {cash}", back, "cr 40 asset:stock item=ore > expense:supplies item=ore", "item:ore 10 held:free > out:used")
        self.assertEqual(self.handed(("b", 24, "plate", 10, 10), ("k", 24, "ore", 10, 50, "typed"), beside, stock=(("plate", 10, 100, "aurora"), ("ore", 10, 30, "aurora"))), [("pays", 80 - 40, 80 - 30)])
        fee = ("fee", "pay", 48, f"cr 20 {cash} > asset:stock item=plate", "typed")
        self.assertEqual(self.handed(("b", 24, "plate", 10, 80), fee, ("s", "sell", 72, f"cr 80 asset:stock item=plate > {cash}", f"cr 10 revenue:gain item=plate > {cash}", back), stock=()), [("pays", 10, 10)])
        part = ("sale", "buy", 72, "cr 30 asset:stock item=plate > asset:stock item=ore allocated", f"cr 10 asset:stock item=plate > {cash} allocated", "item:plate 5 held:free > out:sold", "item:ore 30 in:bought > held:free")
        used = ("use", "use", 96, "cr 30 asset:stock item=ore > expense:supplies item=ore allocated", "item:ore 30 held:free > out:used")
        self.assertEqual(self.handed(("b", 24, "plate", 10, 60, "typed"), part, used, stock=(("plate", 10, 100, "aurora"),)), [("costs", -(5 * 10 - 10), -30)])

    def test_an_earlier_version_of_a_purchase_changes_what_went_back(self):
        def told(old, change, units, cost, price, more=""):
            books = Store(1000, ("plate", 10, 100, "aurora"))
            books.add("b", 24, "buy", "place=aurora purpose=shop party=vega", f"cr {old} asset:cash place=treasury > asset:stock item=plate\nitem:plate 10 in:bought > held:free{more}")
            books.add("c", 24, "buy", "place=aurora purpose=shop party=vega", change, known=30, corrects="b", evidence=False)
            books.forth("s", 72, "plate", units, cost, price, "purpose=shop party=vega")
            return self.ends(self.flows(books, policy(SHOPS)), "shop")
        cash = "asset:cash place=treasury"
        self.assertEqual(told(100, f"cr 90 asset:stock item=plate > {cash}", 10, 10, 90), [("unknown", 90 - 100, 90 - 10)])
        self.assertEqual(told(30, "item:plate 4 held:free > in:bought", 6, 30, 90), [("pays", 90 - 30, 90 - 18)])
        self.assertEqual(told(100, f"cr 100 asset:stock item=ore > {cash}", 10, 100, 120, f"\ncr 600 {cash} > asset:stock item=ore\nitem:ore 10 in:bought > held:free"), [("pays", 20, 20)])

    def test_books_that_hand_goods_back_at_an_average_keep_it(self):
        def told(typed, *more, units=10, cost=60, average=80):
            books = Store(1000, ("plate", 10, 100, "aurora"))
            books.buy("b", 24, "plate", units, cost, "purpose=shop", evidence=not typed)
            for change in more:
                books.add("c", 24, "buy", "place=aurora purpose=shop party=vega", change, known=30, corrects="b", evidence=False)
            books.forth("s", 72, "plate", 10, average, 90, "purpose=shop party=vega")
            return self.ends(self.flows(books, policy(SHOPS)), "shop")
        self.assertEqual(told(True), [("unknown", 90 - 100, 90 - 80)])
        self.assertEqual(told(False), [("pays", 10, 10)])
        self.assertEqual(told(False, "cr 5 asset:cash place=treasury > asset:stock item=ore\nitem:ore 5 in:bought > held:free"), [("pays", 10, 10)])
        self.assertEqual(told(False, "item:plate 5 in:bought > held:free", units=5, cost=30, average=65), [("pays", 90 - 32 - 49, 90 - 65)])

    def test_a_purchase_that_was_taken_back_sends_nothing_back(self):
        books, cash = Store(1000, ("plate", 20, 400, "aurora")), "asset:cash place=treasury"
        books.buy("b", 24, "plate", 10, 50, "purpose=shop", evidence=False)
        books.add("c", 24, "buy", "place=aurora purpose=order-1 party=vega", f"cr 50 asset:stock item=plate > {cash}\nitem:plate 10 held:free > in:bought", known=30, corrects="b", evidence=False)
        books.forth("s", 72, "plate", 5, 100, 90, "purpose=shop party=vega")
        self.assertEqual(self.ends(self.flows(books, policy(SHOPS)), "shop"), [("costs", 90 - 100, 90 - 100)])

    def test_an_entry_that_brings_and_hands_back_counts_on_balance(self):
        cash, vega, hold = "asset:cash place=treasury", "place=aurora purpose=shop party=vega", "place=hold:pilot-1"
        both = f"cr 9 {cash} > asset:stock item=plate\ncr 9 {cash} > asset:stock item=plate {hold}\nitem:plate 5 in:bought > held:free\nitem:plate 5 in:bought > held:free {hold}\nitem:plate 4 held:free > in:bought"
        def told(*rows):
            books = Store(1000, ("plate", 100, 1000, "aurora"), ("plate", 100, 1000, "hold:pilot-1"))
            for name, hour, moves, evidence in rows:
                books.add(name, hour, "buy", vega, moves, evidence=evidence)
            return self.ends(self.docked(books, SHOPS), "shop")
        back = lambda units, cost, price: f"cr {cost} asset:stock item=plate > {cash}\ncr {price - cost} revenue:gain item=plate > {cash}\nitem:plate {units} held:free > in:bought"
        self.assertEqual(told(("b", 24, both, False), ("s", 72, back(8, 18 + 40, 200), True)), [("pays", 200 - 40 - 59, 200 - 58)])
        older = f"cr 15 {cash} > asset:stock item=plate {hold}\ncr 500 {cash} > asset:stock item=ore\nitem:ore 5 in:bought > held:free\nitem:plate 5 in:bought > held:free {hold}"
        self.assertEqual(told(("a", 12, older, True), ("b", 24, both, False), ("s", 72, back(5, 15, 90), True)), [("pays", 90 - 15, 90 - 15)])
        self.assertEqual(told(("a", 12, older, False), ("s", 72, back(5, 15, 90), True)), [("pays", 90 - 50, 90 - 15)])
        two = f"cr 200 asset:stock item=ore > {cash}\nitem:ore 2 held:free > in:bought\n{back(5, 15, 90)}"
        self.assertEqual(told(("a", 12, older, False), ("s", 72, two, True)), [("pays", 90 - 50, 90 - 15)])
        apart = older.replace(hold, "place=borealis").replace("item:ore 5", "item:ore 2")
        self.assertEqual(told(("a", 12, apart, False), ("s", 72, back(5, 15, 90), True)), [("pays", 90 - 15, 90 - 15)])
        swap = f"cr 15 asset:stock item=plate > {cash}\ncr 63 asset:stock item=plate {hold} > {cash}\ncr 62 revenue:gain item=plate > {cash}\nitem:plate 5 held:free > in:bought\nitem:plate 5 held:free {hold} > in:bought\ncr 12 {cash} > asset:stock item=plate\nitem:plate 4 in:bought > held:free"
        cheap = f"cr 30 {cash} > asset:stock item=plate\nitem:plate 10 in:bought > held:free"
        self.assertEqual(told(("b", 24, cheap, False), ("s", 72, swap, True)), [("pays", 140 - 5 * 10 - 60 - 10, 140 - 78)])

    def test_only_what_stayed_of_a_purchase_goes_back(self):
        books, cash = Store(1000, ("plate", 20, 400, "aurora")), "asset:cash place=treasury"
        books.buy("b", 24, "plate", 10, 50, "purpose=shop", evidence=False)
        books.add("c", 24, "buy", "place=aurora purpose=order-1 party=vega", f"cr 30 asset:stock item=plate > {cash}\nitem:plate 6 held:free > in:bought", known=30, corrects="b", evidence=False)
        books.forth("s", 72, "plate", 8, 20 + 100, 200, "purpose=shop party=vega")
        self.assertEqual(self.ends(self.flows(books, policy(SHOPS)), "shop"), [("pays", 200 - 100 - 75, 200 - 120)])
        books = Store(1000, ("plate", 20, 200, "aurora"))
        books.add("b", 24, "buy", "place=aurora purpose=shop party=vega", f"cr 10 {cash} > expense:supplies item=plate\nitem:plate 10 in:bought > out:used", evidence=False)
        books.forth("s", 72, "plate", 10, 50, 90, "purpose=shop party=vega")
        self.assertEqual(self.ends(self.flows(books, policy(SHOPS)), "shop"), [("pays", 90 - 50 - 10, 90 - 50)])

    def test_goods_that_go_back_from_two_stores_leave_each_at_its_own_cost(self):
        books = Store(1000, ("plate", 10, 200, "aurora"), ("plate", 10, 100, "hold:pilot-1"))
        books.buy("b", 24, "plate", 10, 10, "purpose=shop", evidence=False)
        books.add("s", 72, "sell", "place=aurora purpose=shop party=vega", """cr 5 asset:stock item=plate > asset:cash place=treasury
            cr 5 asset:stock item=plate place=hold:pilot-1 > asset:cash place=treasury
            cr 80 revenue:gain item=plate > asset:cash place=treasury
            item:plate 5 held:free > in:bought
            item:plate 5 held:free place=hold:pilot-1 > in:bought""")
        self.assertEqual(self.ends(self.docked(books, SHOPS), "shop"), [("unknown", 90 - 5 * 20 - 5 * 10, 90 - 10)])

    def test_each_earlier_price_of_a_purchase_counts_in_the_store_that_hands_it_back(self):
        books, more = Store(1000, ("plate", 20, 200, "hold:pilot-1")), dict(at="place=aurora purpose=shop party=vega", evidence=False)
        books.buy("b", 24, "plate", 10, 30, "purpose=shop")
        books.add("c", 24, "buy", moves="cr 20 asset:stock item=plate > asset:cash place=treasury", known=30, corrects="b", **more)
        books.add("d", 24, "buy", moves="cr 50 asset:cash place=treasury > asset:stock item=plate", known=40, corrects="c", **more)
        books.add("s", 72, "sell", "place=aurora purpose=shop party=vega", """cr 60 asset:stock item=plate place=hold:pilot-1 > asset:cash place=treasury
            cr 30 revenue:gain item=plate > asset:cash place=treasury
            item:plate 10 held:free place=hold:pilot-1 > in:bought""")
        self.assertEqual(self.ends(self.docked(books, SHOPS), "shop"), [("pays", 90 - 60, 90 - 10)])

    def test_a_right_that_is_sold_brings_its_whole_price(self):
        def shop(price, party="vega", cost=80, evidence=True, kind="sell", quotes=()):
            books, near = Store(1000), f"place=aurora purpose=shop party={party}"
            books.add("b", 24, "begin", "purpose=shop party=kestrel", f"cr {cost} asset:cash place=treasury > asset:right lot=berth-1")
            rest = f"cr {price - cost} revenue:gain lot=berth-1 > asset:cash place=treasury" if price > cost else f"cr {cost - price} asset:right lot=berth-1 > expense:other lot=berth-1"
            books.add("s", 48, kind, near, f"cr {min(price, cost)} asset:right lot=berth-1 party=kestrel > asset:cash place=treasury\n{rest}", evidence=evidence)
            return self.friendly(books, *quotes)[1]
        self.assertEqual((shop(120), shop(60)), ([("pays", 120 - 80, 120 - 80)], [("costs", 60 - 80, 60 - 80)]))
        self.assertEqual(shop(120, evidence=False), [("unknown", 0, 120 - 80)])
        self.assertEqual(shop(120, "ally"), [("unknown", 0 - 80, 120 - 80)])

    def test_who_buys_a_right_decides_and_not_who_gave_it(self):
        right, cash = "asset:right lot=berth-1 party=kestrel", "asset:cash place=treasury"
        def sold(at, issuer="kestrel", purse=cash, **how):
            books = Store(1000)
            books.add("b", 24, "begin", f"purpose=shop party={issuer}", f"cr 80 {cash} > asset:right lot=berth-1")
            books.add("rent", 30, "pay", "purpose=shop actor=pilot-1", f"cr 10 {cash} > expense:upkeep")
            books.add("s", how.pop("hour", 48), "sell", f"place=aurora {at}", f"cr 80 {right.replace('kestrel', issuer)} > {purse}\ncr 40 revenue:gain lot=berth-1 > {purse}", known=48, **how)
            if purse != cash:
                books.add("off", 60, "impair", "purpose=order-1 party=ally", f"cr 120 {purse} > expense:credit")
            page, ends = self.friendly(books)
            return ends, [(row["amount"], row["known"]) for row in page["attributed"] if row["what"] == "sales"]
        friend = "party=ally actor=pilot-1"
        self.assertEqual(sold(f"{friend} purpose=shop"), ([("unknown", 0 - 80 - 10, 120 - 80 - 10)], [("120", "120")]))
        self.assertEqual(sold(friend), ([("unknown", 0 - 80 - 10, 120 - 80 - 10)], [("120", "120")]))
        for at in (friend, f"{friend} purpose=shop"):
            self.assertEqual(sold(at, hour=None)[0], [("unknown", 0 - 80 - 10, 120 - 80 - 10)])
        self.assertEqual(sold(f"{friend} purpose=shop", purse="asset:receivable lot=claim-1")[0], [("unknown", 0 - 80 - 10, 120 - 80 - 10)])
        self.assertEqual(sold("party=vega purpose=shop", issuer="nobody"), ([("pays", 120 - 80 - 10, 120 - 80 - 10)], [("120", "120")]))
        self.assertEqual(sold("party=nobody purpose=shop"), ([("unknown", 0 - 80 - 10, 120 - 80 - 10)], [("120", "0")]))

    def test_a_right_that_begins_or_is_used_is_no_sale(self):
        right, cash = "asset:right lot=berth-1", "asset:cash place=treasury"
        def order(price, ends=None, *moves):
            books = Store(1000)
            books.buy("b", 24, "crate", 10, 100, "purpose=order-1")
            books.add("r", 30, "begin", "purpose=order-1 party=kestrel", f"cr 80 {cash} > {right}")
            books.sell("s", 48, "crate", 2, 20, price, "purpose=order-1 party=vega")
            if ends:
                books.add("e", 60, ends, "purpose=order-1 party=vega", "\n".join(moves))
            page = self.flows(books, policy(SHOPS))
            row = self.purpose(page, "order-1")
            return row["verdict"], row["because"], int(row["result"])
        self.assertEqual(order(25), ("pays", "revenue-covers-cost", 25 - 20))
        self.assertEqual(order(40, "use", f"cr 80 {right} > expense:freight"), ("unfinished", "value-still-held", 40 - 20 - 80))
        self.assertEqual(order(22, "sell", f"cr 80 {right} > {cash}", f"cr 10 revenue:gain lot=berth-1 > {cash}", f"cr 30 {cash} > expense:tax"), ("costs", "cost-exceeds-revenue", 22 - 20 + 10 - 30))

    def test_a_gain_without_a_purpose_loses_what_its_claim_does_not_lose_already(self):
        claim = "asset:receivable lot=claim-1"
        works = [purpose("firm", None, "earn"), purpose("shop", "firm", "earn"), purpose("order-1", "firm", "earn", "order")]
        def told(team, fuel, own=False, seller="purpose=shop"):
            books = Store(1000, ("crate", 10, 80, "aurora"))
            books.buy("tank", 1, "fuel", fuel, fuel, "purpose=order-1")
            books.sell("s", 24, "crate", 10, 80, 100, f"{seller} party=ally", into=claim)
            books.add("work", 48, "work", f"purpose={team} actor=pilot-{8 if own else 7}", f"ms {HOURS} time:available > time:work")
            burnt = [f"cr {fuel} asset:stock item=fuel > expense:fuel item=fuel allocated", f"item:fuel {fuel} held:free > out:used"] if own else [f"cr {fuel} asset:cash place=treasury > expense:fuel"]
            books.back("b", 72, "s", "crate", 5, 40, 50, 30, "party=ally actor=pilot-7", purse=claim, more=burnt)
            quotes = [("crate", "aurora", side, 10, 100, hour) for side in ("bid", "ask") for hour in (24, 72)]
            return [row[1:] for row in self.ends(self.flows(books, policy(works, quotes=quotes, parties=[("ally", "related")])), team, "firm")]
        self.assertEqual(told("order-1", 15), [(-15, 20 - 15), (50 - 40 - 100, 50 - 40 + 20 - 15)])
        self.assertEqual(told("shop", 15), [(50 - 40 - 100, 50 - 40 + 20 - 15), (50 - 40 - 100, 50 - 40 + 20 - 15)])
        self.assertEqual(told("shop", 25), [(50 - 40 - 100 + 20 - 25, 50 - 40), (50 - 40 - 100 + 20 - 25, 50 - 40)])
        self.assertEqual(told("order-1", 25, own=True), [(-25, 0), (50 - 40 - 100 + 20 - 25, 50 - 40)])
        self.assertEqual(told("order-1", 15, seller="actor=pilot-7"), [((50 - 40 - 50) + (0 - 15), (50 - 40) + (20 - 15))] * 2)

    def test_a_friends_price_without_a_purpose_counts_as_far_as_others_bid(self):
        def shop(*bids, known=True):
            books = Store(1000)
            books.buy("b", 1, "water", 20, 80, "purpose=shop")
            books.add("rent", 24, "pay", "purpose=shop actor=pilot-1", "cr 10 asset:cash place=treasury > expense:upkeep")
            books.sell("s", 48 if known else None, "water", 10, 40, 60, "party=ally actor=pilot-1", known=48)
            return self.friendly(books, *(("water", "aurora", "bid", price, depth, 48) for price, depth in bids))[1]
        self.assertEqual(shop(), [("unknown", -40 - 10, 60 - 40 - 10)])
        self.assertEqual(shop((9, 10)), [("unknown", -10, 60 - 40 - 10)])
        self.assertEqual(shop((3, 10)), [("unknown", 30 - 40 - 10, 60 - 40 - 10)])
        self.assertEqual(shop((5, 4)), [("unknown", 20 - 40 - 10, 60 - 40 - 10)])
        self.assertEqual(shop((9, 10), known=False), [("unknown", -40 - 10, 60 - 40 - 10)])

    def test_income_that_was_no_sale_never_becomes_a_cost(self):
        def ends(purpose, *rows, **how):
            books = Store(1000)
            books.add("help", 24, "earn", f"purpose={purpose} party=vega", "cr 50 revenue:support > asset:cash place=treasury", evidence=False)
            for at, line in enumerate(rows):
                books.add(f"more-{at}", 30, "pay", f"purpose={purpose}", line)
            return self.ends(self.flows(books, policy(SHOPS)), purpose)
        rent = "cr 10 asset:cash place=treasury > expense:upkeep"
        self.assertEqual((ends("shop"), ends("order-1")), ([("quiet", 0, 50)], [("unfinished", 0, 50)]))
        self.assertEqual((ends("shop", rent), ends("order-1", rent)), ([("costs", -10, 40)], [("costs", -10, 40)]))

    def test_income_that_was_no_sale_covers_no_cost_at_the_better_end(self):
        def ends(name, at, line, **how):
            books, rules = Store(1000), policy([purpose("shop", None, "earn"), purpose("watch", None, "defend", goals=[("patrols", 5)])], known=400)
            books.add("wallets", 0, "open", "", "cr 100 equity:opening > asset:cash place=wallet-1")
            books.add("rent", 24, "pay", f"purpose={name} actor=pilot-1", "cr 50 asset:cash place=treasury > expense:upkeep\nmetric:patrols 1 outcome:measured > outcome:achieved" if name == "watch" else "cr 50 asset:cash place=treasury > expense:upkeep")
            books.add("more", how.pop("hour", 48), "earn", at, line, known=48, **how)
            rules["places"] += [{"id": "wallet-1", "parent": "pilot-1", "kind": "account"}, {"id": "pilot-1", "parent": None, "kind": "account"}]
            return self.ends(self.flows(books, rules), name)
        support, found = "cr 50 revenue:support > asset:cash place=treasury", "cr {} equity:unidentified > asset:cash place=wallet-1 unexplained"
        self.assertEqual(ends("shop", "purpose=shop party=vega", support, hour=None), [("costs", -50, 50 - 50)])
        self.assertEqual(ends("shop", "party=vega actor=pilot-1", support), [("costs", -50, 50 - 50)])
        self.assertEqual(ends("watch", "purpose=watch", found.format(50)), [("costs", -50, 50 - 50)])
        self.assertEqual(ends("shop", "", found.format(60)), [("unknown", -50, 60 - 50)])

    def test_what_names_no_purpose_is_tried_by_itself(self):
        cash, claim = "asset:cash place=treasury", "asset:receivable lot=claim-1"
        def shop(books, *quotes):
            books.add("rent", 20, "pay", "purpose=shop actor=pilot-1", f"cr 5 {cash} > expense:upkeep")
            return self.friendly(books, *quotes)[1]
        books = Store(1000, ("water", 4, 40, "aurora"))
        books.sell("guests", 24, "water", 4, 40, 60, "purpose=shop actor=pilot-1")
        books.add("refund", 48, "refund", "place=aurora party=guest actor=pilot-1", f"cr 60 {cash} > revenue:goods item=water\ncr 40 expense:goods item=water > asset:stock item=water allocated\nitem:water 4 out:sold > held:free")
        books.add("help", 30, "earn", "purpose=shop party=vega", f"cr 10 revenue:support > {cash}")
        self.assertEqual(shop(books), [("unknown", 60 - 40 + 10 - 5 - 60 + 40, 60 - 40 + 10 - 5)])
        books = Store(1000)
        books.add("both", 48, "earn", "party=ally actor=pilot-1", f"cr 30 revenue:service purpose=shop > {cash}\ncr 20 revenue:service > {cash}")
        self.assertEqual(shop(books), [("unknown", 30 - 30 - 5, 30 + 20 - 5)])
        books = Store(1000, ("crate", 10, 80, "aurora"))
        books.sell("s", 24, "crate", 10, 80, 100, "party=ally actor=pilot-1", into=claim)
        books.back("r", 72, "s", "crate", 10, 80, 100, 60, "party=ally actor=pilot-1", purse=claim)
        books.rows[-1]["moves"].append({"unit": "cr", "amount": "10", "from": {"account": "asset:cash", "place": "treasury"}, "to": {"account": "expense:fee"}, "basis": "observed", "clears": None})
        self.assertEqual(shop(books), [("unknown", -10 - 5, 40 - 10 - 5)])

    def test_a_loan_to_a_friend_counts_where_it_was_given(self):
        books = Store(1000)
        for day in (4, 10):
            books.add(f"g{day}", 24 * day, "earn", "purpose=shop party=guest", "cr 20 revenue:service > asset:cash place=treasury")
        books.add("l", 24 * 5, "lend", "purpose=shop party=ally", "cr 80 asset:cash place=treasury > asset:lent lot=claim-1")
        books.add("o", 24 * 5, "lend", "purpose=order-1 party=ally", "cr 30 asset:cash place=treasury > asset:lent lot=claim-2")
        books.add("e", 24 * 10, "earn", "purpose=order-1 party=guest", "cr 20 revenue:service > asset:cash place=treasury")
        for start, stop, shop, order in ((0, 168, ("unknown", 20 - 80, 20), 0 - 30), (168, 264, ("pays", 20, 20), 20 - 30)):
            page = self.flows(books, policy(SHOPS, start, stop, parties=[("ally", "related")]))
            row = self.purpose(page, "order-1")
            self.assertEqual((self.ends(page, "shop"), int((row["toDate"] or row)["range"]["low"])), ([shop], order))

    def test_a_payment_that_nobody_can_show_was_perhaps_never_made(self):
        cash, claim = "asset:cash place=treasury", "asset:receivable lot=claim-1"
        def sale(*paid, party="ally", bid=4, stop=168, **how):
            books = Store(1000, ("plate", 10, 30, "aurora"))
            books.sell("s", 24, "plate", 10, 30, 80, f"purpose=shop party={party}", into=claim)
            for at, (amount, record) in enumerate(paid):
                books.add(f"r{at}", 48 + at, "collect", f"purpose=shop party={party}", f"cr {amount} {claim} > {cash}", **record)
            page = self.flows(books, policy(SHOPS, stop=stop, parties=[("ally", "related")], quotes=[("plate", "aurora", "bid", bid, 10, 24)]))
            [low, high] = self.ends(page, "shop")[0][1:]
            return self.ends(page, "shop")[0][0], low, high, sorted({name for gap in self.purpose(page, "shop")["range"]["gaps"] for name in gap["entries"]})
        shown, typed, one = {}, {"evidence": False}, {"receipt": "receipt-1"}
        self.assertEqual(sale((80, shown)), ("pays", 40 - 30, 80 - 30, ["s"]))
        self.assertEqual(sale((80, typed)), ("unknown", -30, 80 - 30, ["r0", "s"]))
        self.assertEqual(sale((40, shown), (40, typed), bid=8), ("pays", 80 - 40 - 30, 80 - 30, ["r1", "s"]))
        self.assertEqual(sale((40, one), (40, one), bid=8), ("pays", 80 - 40 - 30, 80 - 30, ["r1", "s"]))
        self.assertEqual(sale((40, shown), (40, shown), bid=8), ("pays", 80 - 30, 80 - 30, []))
        self.assertEqual(sale((80, typed), party="vega"), ("pays", 80 - 30, 80 - 30, []))
        self.assertEqual(sale((80, typed), party="vega", stop=336), ("unknown", -30, 80 - 30, ["r0", "s"]))
        self.assertEqual(sale((80, shown), party="vega", stop=336), ("pays", 80 - 30, 80 - 30, []))
        def loan(**record):
            books, rules = self.shop(parties=[("ally", "related")])
            books.add("lent", 40, "lend", "purpose=shop party=ally", f"cr 50 {cash} > asset:lent lot=loan-1")
            books.add("back", 50, "lend", "purpose=shop party=ally", f"cr 50 asset:lent lot=loan-1 > {cash}", **record)
            page = self.flows(books, rules)
            return self.ends(page, "shop"), [(row["amount"], row["result"], row["withoutIt"], row["entries"]) for row in of(page["findings"], kind="friend-owes")]
        self.assertEqual(loan(), ([("pays", 20, 20)], []))
        self.assertEqual(loan(evidence=False), ([("unknown", 20 - 50, 20)], [("50", "20", str(20 - 50), ["lent", "back"])]))

    def test_no_name_decides_what_happened_first_in_one_moment(self):
        cash, claim, typed = "asset:cash place=treasury", "asset:receivable lot=claim-1", {"evidence": False}
        def ends(*rows, bid=0):
            books = Store(1000, ("plate", 10, 100, "aurora"))
            for row in rows:
                row(books)
            return self.ends(self.flows(books, policy(SHOPS, parties=[("ally", "related")], quotes=[("plate", "aurora", "bid", bid, 10, 24)] if bid else [])), "shop")
        for first, last in (("a", "b"), ("b", "a")):
            bought = lambda books: books.buy(first, 24, "plate", 10, 10, "purpose=shop", **typed)
            sold = lambda books: books.sell(last, 24, "plate", 10, 55, 60, "purpose=shop")
            self.assertEqual(ends(bought, sold), [("unknown", 60 - 100, 60 - 55)], first)
            shown = lambda books: books.buy(first, 24, "plate", 10, 10, "purpose=shop")
            more = lambda books: books.add("more", 24, "sell", "place=aurora party=guest purpose=shop", f"cr 30 revenue:goods item=plate > {cash}", corrects=last, known=30, **typed)
            self.assertEqual(ends(shown, sold, more), [("pays", 60 - 55, 90 - 55)], first)
            owed = lambda books: books.sell(first, 24, "plate", 10, 100, 150, "purpose=shop party=ally", into=claim)
            lost = lambda books: books.add(last, 24, "lose", "party=ally", f"cr 150 {claim} > expense:credit")
            paid = lambda books: books.add(last, 24, "collect", "purpose=shop party=ally", f"cr 150 {claim} > {cash}", **typed)
            feared = lambda books: books.add(last, 24, "impair", "party=ally", "cr 150 asset:allowance lot=claim-1 > expense:credit lot=claim-1 estimated")
            used = lambda books: books.add("0", 24, "lose", "party=ally", f"cr 150 {claim} > asset:allowance lot=claim-1")
            for loss in ((lost,), (feared,), (feared, used)):
                self.assertEqual(ends(owed, *loss, bid=5), [("costs", -100, -100)], (first, len(loss)))
            self.assertEqual(ends(owed, paid, bid=5), [("unknown", -100, 150 - 100)], first)

    def test_what_nobody_paid_is_lost_only_once(self):
        cash, claim = "asset:cash place=treasury", "asset:receivable lot=claim-1"
        def owed(*rows, goods=True):
            books = Store(1000, ("plate", 10, 30, "aurora"))
            books.sell("s", 24, "plate", 10, 30, 80, "purpose=shop party=ally", into=claim)
            for at, (line, record) in enumerate(rows):
                books.add(f"r{at}", 48 + at, "settle", "purpose=shop party=ally", line, evidence=record)
            return self.friendly(books, ("plate", "aurora", "bid", 8, 10, 24))[1]
        self.assertEqual(owed((f"cr 80 {claim} > expense:credit lot=claim-1", False)), [("unknown", -30, 80 - 30)])
        self.assertEqual(owed(("cr 30 asset:allowance lot=claim-1 > expense:credit lot=claim-1 estimated", True), (f"cr 80 {claim} > {cash}", False)), [("unknown", -30, 80 - 30 - 30)])
        books, rules = self.shop(parties=[("ally", "related")])
        books.add("bill", 40, "buy", "purpose=shop party=ally", "cr 50 liability:payable lot=bill-1 > asset:advance lot=order-7")
        books.add("paid", 44, "pay", "purpose=shop party=ally", f"cr 30 {cash} > liability:payable lot=bill-1")
        books.add("back", 50, "collect", "purpose=shop party=ally", f"cr 20 asset:advance lot=order-7 > {cash}", evidence=False)
        self.assertEqual(self.ends(self.flows(books, rules), "shop"), [("unknown", 20 - 30, 20)])
        books = Store(1000)
        books.add("work", 24, "earn", "purpose=shop party=ally", f"cr 60 revenue:service > {cash}\ncr 20 revenue:service > {cash} asserted")
        self.assertEqual(self.friendly(books)[1], [("unknown", 0, 60 + 20)])

    def test_an_order_keeps_its_goods_when_nobody_can_show_a_payment(self):
        books = Store(1000)
        books.buy("b", 10, "plate", 80, 80, "purpose=order-1")
        books.add("s", 24, "sell", "place=aurora purpose=order-1 party=vega", """
            cr 50 revenue:goods item=plate > asset:cash place=treasury
            cr 30 revenue:goods item=plate > asset:receivable lot=claim-1
            cr 30 asset:stock item=plate > expense:goods item=plate allocated
            item:plate 30 held:free > out:sold""")
        books.add("rent", 30, "pay", "purpose=order-1", "cr 60 asset:cash place=treasury > expense:upkeep")
        books.add("paid", 40, "collect", "purpose=order-1 party=vega", "cr 30 asset:receivable lot=claim-1 > asset:cash place=treasury", evidence=False)
        self.assertEqual(self.ends(self.flows(books, policy(SHOPS, stop=336)), "order-1"), [("unfinished", 80 - 30 - 60 - 30, 80 - 30 - 60)])

    def test_an_earlier_version_of_a_sale_to_a_friend_is_tried_at_the_bids(self):
        books = Store(1000, ("plate", 10, 50, "aurora"))
        books.sell("s", 20, "plate", 4, 20, 40, "purpose=shop party=ally")
        books.add("void", 20, "sell", "place=aurora purpose=shop party=ally", """
            cr 40 asset:cash place=treasury > revenue:goods item=plate asserted
            cr 20 expense:goods item=plate > asset:stock item=plate allocated
            item:plate 4 out:sold > held:free asserted""", known=48, corrects="s", evidence=False)
        self.assertEqual(self.friendly(books, ("plate", "aurora", "bid", 4, 10, 20))[1], [("unknown", 4 * 4 - 20, 40 - 20)])
        for into, worst in (("asset:cash place=treasury", 10 * 4 - 50), ("asset:receivable lot=claim-1", 0 - 50)):
            books = Store(1000, ("plate", 10, 50, "aurora"))
            books.sell("s", 20, "plate", 10, 50, 100, "purpose=shop party=ally", into=into)
            books.add("fewer", 20, "sell", "place=aurora purpose=shop party=ally", f"""
                cr 20 {into} > revenue:goods item=plate asserted
                cr 10 expense:goods item=plate > asset:stock item=plate allocated
                item:plate 2 out:sold > held:free asserted""", known=48, corrects="s", evidence=False)
            self.assertEqual(self.friendly(books, ("plate", "aurora", "bid", 4, 10, 20))[1], [("unknown", worst, 100 - 50)], into)
        for how in ({}, {"evidence": False}, {"hour": None}):
            books = Store(1000, ("crate", 10, 80, "aurora"))
            books.sell("s", how.get("hour", 20), "crate", 10, 80, 152, "purpose=shop party=ally", evidence=how.get("evidence", True), known=20)
            self.assertEqual(self.friendly(books)[1], [("unknown", -80, 152 - 80)], how)

    def test_units_and_hours_that_leave_together_add_up(self):
        books = Store()
        for hour, name, units in ((10, "shop", 30), (11, "mine", 10)):
            books.add(f"dig-{name}", hour, "gain", f"place=aurora purpose={name}", f"item:ore {units} in:mined > held:free\nunpriced:ore {units} in:mined > held:free")
        books.add("smelt", 20, "use", "place=aurora purpose=shop", "item:ore 14 held:free > out:used\nunpriced:ore 14 held:free > out:used allocated")
        books.add("guests", 30, "sell", "place=aurora purpose=shop party=guest", "cr 400 revenue:service > asset:cash place=treasury")
        page = self.flows(books, policy(SHOPS, quotes=[("ore", "aurora", "ask", 7, 50, 160)]))
        self.assertEqual(({row["purpose"]: row["amount"] for row in self.purpose(page, "shop")["unpriced"]}, self.ends(page, "shop")), ({"shop": "11", "mine": "3"}, [("pays", 400 - 14 * 7, 400)]))
        books = Store()
        for name in ("shop", "mine"):
            books.add(f"dig-{name}", 10, "work", f"place=aurora purpose={name} lot=dig-{name} actor=pilot-1", "ms 3 time:available > time:work\nitem:ore 2 in:mined > held:free lot=-")
        books.add("smelt", 20, "use", "place=aurora purpose=shop", "item:ore 2 held:free > out:used")
        self.assertEqual(sorted(int(row["amount"]) for row in self.purpose(self.flows(books, policy(SHOPS)), "shop")["full"] if row["unit"] == "ms"), [1, 2])

    def test_units_stand_only_beside_the_money_of_their_own_purpose(self):
        books = Store(1000, ("water", 8, 40, "aurora"))
        books.add("both", 20, "sell", "place=aurora party=guest", """
            cr 50 revenue:goods item=water purpose=shop > asset:cash place=treasury
            cr 25 asset:stock item=water > expense:goods item=water purpose=shop allocated
            item:water 5 held:free > out:sold purpose=shop
            item:water 3 held:free > out:sold purpose=mine""")
        row = self.purpose(self.flows(books, policy(SHOPS)), "shop")
        five = {"unit": "item:water", "amount": "5"}
        self.assertEqual([(line["nature"], line["amount"], line["native"]) for line in row["in"] + row["back"] if line["unit"] == "cr"], [("cost-of-sales", "25", five), ("sales", "50", five)])

    def test_one_ask_is_held_against_no_more_bought_units_than_it_has(self):
        def bought(depth, *shown):
            books = Store()
            for at, (units, cost, evidence) in enumerate(shown):
                books.add(f"buy-{at}", 10 + at, "buy", "place=aurora purpose=shop party=ally", f"cr {cost} asset:cash place=treasury > asset:stock item=plate\nitem:plate {units} in:bought > held:free", evidence=evidence)
            books.sell("guests", 30, "plate", 20, 110, 180, "purpose=shop")
            return self.friendly(books, ("plate", "aurora", "ask", 7, depth, 10))[1]
        self.assertEqual(bought(10, (10, 50, True), (10, 60, True)), [("unknown", None, 180 - 110)])
        self.assertEqual(bought(20, (10, 50, True), (10, 60, True)), [("pays", 180 - 20 * 7, 180 - 110)])

    def test_an_open_purchase_moves_the_cost_of_all_that_left_its_pool_later(self):
        def told(books, *kinds):
            page = self.flows(books, policy(SHOPS))
            return self.ends(page, "shop"), [(kind, row["amount"], row.get("costsOfOthers"), row["unjudged"]) for kind in kinds for row in of(page["findings"], kind=kind)]
        books = Store(100000, ("plate", 10, 10000, "aurora"))
        books.buy("cheap", 24, "plate", 90, 900, "purpose=order-1", evidence=False)
        books.sell("sold", 48, "plate", 10, 1090, 5000, "purpose=shop")
        self.assertEqual(told(books, "no-evidence"), ([("unknown", 5000 - 10000, 5000 - 1090)], [("no-evidence", "1", str(10000 - 1090), ["shop"])]))
        books = Store(1000, ("plate", 10, 10, "aurora"))
        books.buy("undated", None, "plate", 10, 100, "purpose=order-1", known=24)
        books.sell("sold", 72, "plate", 10, 10, 50, "purpose=shop")
        self.assertEqual(told(books, "no-time"), ([("unknown", 50 - 55, 50 - 10)], [("no-time", "1", str(55 - 10), ["order-1", "shop"])]))
        books = Store(1000, ("plate", 10, 100, "aurora"))
        books.buy("once", 24, "plate", 10, 10, "purpose=order-1", receipt="receipt-1")
        books.buy("twice", 24.5, "plate", 10, 10, "purpose=order-1", receipt="receipt-1")
        books.sell("sold", 48, "plate", 10, 40, 50, "purpose=shop")
        self.assertEqual(told(books, "same-receipt"), ([("unknown", 50 - 55, 50 - 40)], [("same-receipt", "1", str(55 - 40), ["shop"])]))

    def test_a_purchase_that_undoes_a_deal_takes_the_deal_with_it(self):
        books = Store(1000, ("plate", 10, 100, "aurora"))
        books.sell("x", 1, "plate", 10, 100, 100, "purpose=order-1 party=vega", evidence=False)
        books.back("b", 24, "x", "plate", 10, 100, 100, 10, "purpose=shop party=vega")
        books.sell("sold", 48, "plate", 10, 100, 30, "purpose=shop")
        for start in (0, 12):
            self.assertEqual(self.ends(self.flows(books, policy(SHOPS, start=start)), "shop"), [("unknown", 30 - 55, 90 + 30 - 100)], start)
        books.rows.pop()
        self.assertEqual(self.ends(self.flows(books, policy(SHOPS, start=12)), "shop"), [("unknown", 0, 90)])
        books = Store(1000, ("plate", 10, 100, "aurora"))
        books.sell("x", 1, "plate", 10, 100, 100, "purpose=order-1 party=vega", evidence=False)
        books.back("b", 24, "x", "plate", 10, 100, 100, 0, "purpose=shop party=vega")
        books.rows[-1]["moves"][-1]["from"] = {"account": "equity:contributed"}
        books.sell("sold", 48, "plate", 10, 100, 130, "purpose=shop")
        self.assertEqual(self.ends(self.flows(books, policy(SHOPS)), "shop"), [("pays", 130 - 100, 130 - (100 + 0) // 2)])
        books = Store()
        books.buy("water", 1, "water", 15, 60, "purpose=shop")
        books.sell("s", 24, "water", 5, 20, 50, "purpose=shop")
        books.back("r", 48, "s", "water", 5, 20, 50, 55, "purpose=shop", evidence=False)
        self.assertEqual(self.ends(self.flows(books, policy(SHOPS)), "shop"), [("unknown", 50 - 55, 50 - 20)])
        books = Store()
        books.buy("water", 1, "water", 15, 60, "purpose=shop")
        books.add("a", 24, "aid", "place=aurora party=guest purpose=shop", "cr 20 asset:stock item=water > expense:aid item=water allocated\nitem:water 5 held:free > out:given")
        books.back("r", 48, "a", "water", 5, 20, 0, 25, "purpose=shop", gift=True, evidence=False)
        self.assertEqual(self.ends(self.flows(books, policy(SHOPS)), "shop"), [("costs", -25, -20)])

    def test_a_purchase_that_undoes_two_deals_splits_its_gain_by_their_units(self):
        books = Store(1000, ("plate", 10, 100, "aurora"))
        for name, hour, shown in (("x", 1, False), ("y", 2, True)):
            books.sell(name, hour, "plate", 5, 50, 50, "purpose=order-1 party=vega", evidence=shown)
        for name in ("x", "y"):
            books.back("b", 24, name, "plate", 5, 50, 50, 20, "purpose=shop party=vega")
        both = [row for row in books.rows if row["id"] == "b"]
        both[0]["moves"] += both[1]["moves"]
        books.rows.remove(both[1])
        books.sell("sold", 48, "plate", 10, 100, 90, "purpose=shop")
        left, plain, kept = 5 * 10, 20, 50
        self.assertEqual(self.ends(self.flows(books, policy(SHOPS)), "shop"), [("pays", 30 + 90 - (left + plain + kept) * 10 // 15, 30 + 30 + 90 - 100)])

    def test_goods_that_a_correction_put_straight_back_are_taken_out_where_it_was_booked(self):
        books = Store(1000, ("plate", 10, 100, "aurora"))
        books.sell("s", 24, "plate", 10, 100, 120, "purpose=shop party=vega")
        books.buy("dear", 30, "plate", 10, 200, "purpose=order-1")
        books.add("s/r2", 24, "sell", "place=aurora purpose=shop party=vega", """
            cr 120 asset:cash place=treasury > revenue:goods item=plate
            cr 100 expense:goods item=plate > asset:stock item=plate allocated
            item:plate 10 out:sold > held:free
            cr 120 liability:borrowed lot=s > asset:cash place=treasury""", known=48, corrects="s")
        books.rows[-1]["evidence"] = ["r"]
        books.add("r", 48, "buy", "place=aurora purpose=shop party=vega", "cr 120 asset:cash place=treasury > liability:borrowed lot=s asserted", evidence=False)
        books.sell("sold", 60, "plate", 10, 150, 160, "purpose=shop")
        self.assertEqual(self.ends(self.flows(books, policy(SHOPS)), "shop"), [("unknown", 120 - 100 + 160 - 200, 160 - 150)])

    def test_units_that_nobody_can_show_are_tried_as_missing_from_the_pool(self):
        books = Store(1000, ("plate", 10, 100, "aurora"))
        books.add("bought", 24, "buy", "place=aurora party=vega purpose=order-1", "cr 20 asset:cash place=treasury > asset:stock item=plate\nitem:plate 10 in:bought > held:free asserted")
        books.sell("sold", 48, "plate", 10, 60, 100, "purpose=shop")
        self.assertEqual(self.ends(self.flows(books, policy(SHOPS)), "shop"), [("unknown", 100 - 120, 100 - 60)])

    def test_what_is_open_goes_from_job_to_job_in_the_order_of_the_moves(self):
        books = Store(1000, ("plate", 10, 100, "aurora"))
        books.add("feed", 24, "use", "place=aurora lot=job-1 purpose=order-1", "cr 30 asset:stock item=plate lot=- > asset:wip:goods allocated\nitem:plate 3 held:free lot=- > out:spent", evidence=False)
        books.add("burst", 30, "lose", "place=aurora purpose=shop", "cr 30 asset:wip:goods lot=job-1 > asset:wip:goods lot=job-2\ncr 30 asset:wip:goods lot=job-2 > expense:loss:accident lot=job-2")
        self.assertEqual([row[1:] for row in self.ends(self.flows(books, policy(SHOPS)), "shop")], [(-30, 0)])

    def test_a_purchase_of_last_week_that_was_changed_without_a_record_still_happened(self):
        books = Store(1000, ("plate", 10, 10, "aurora"))
        books.buy("bought", 24, "plate", 10, 100, "purpose=order-1")
        books.add("again", 24, "buy", "place=aurora purpose=order-1 party=vega", "cr 50 asset:stock item=plate > asset:cash place=treasury asserted", known=30, corrects="bought", evidence=False)
        books.sell("sold", 200, "plate", 10, 30, 80, "purpose=shop")
        for start in (0, 168):
            self.assertEqual(self.ends(self.flows(books, policy(SHOPS, start=start, stop=336)), "shop"), [("pays", 80 - 55, 80 - 30)], start)

    def test_an_order_begins_with_its_approval(self):
        books = Store(1000, ("fuel", 10, 25, "aurora"))
        books.burn("burn", 48, 10, 25, "place=aurora actor=pilot-1")
        books.buy("crates", 72, "crate", 10, 40, "purpose=order-1 actor=pilot-1")
        books.sell("sold", 96, "crate", 10, 40, 60, "purpose=order-1 actor=pilot-1")
        for approved, known, wanted in ((24, 24, ("unknown", 60 - 40 - 25, 60 - 40)), (72, 72, ("pays", 20, 20)), (24, 500, ("pays", 20, 20)), (None, None, ("pays", 20, 20))):
            works = [purpose("drive", None, "earn", "project"), purpose("order-1", "drive", "earn", "order", revisions=[(approved, known, "active", None, "pilot-1")] if approved else [])]
            self.assertEqual(self.ends(self.flows(books, policy(works)), "order-1", "drive"), [wanted, wanted], (approved, known))

    def test_who_counts_or_writes_down_did_not_do_it(self):
        gone = "cr 40 asset:stock item=crate > equity:unidentified item=crate unexplained\nitem:crate 5 held:free > out:missing unexplained"
        extra = [("rack", "place=aurora", "cr 80 equity:opening > asset:stock item=crate\nitem:crate 10 in:opening > held:free")]
        for name, *lines in (("missing", ("count", gone)), ("written-down", ("off", "cr 40 asset:writedown item=crate > expense:impairment:price item=crate estimated")), ("found", ("till", "cr 31 equity:unidentified > asset:cash place=treasury unexplained")),
                ("given-up", ("count", gone), ("theft", "cr 40 equity:unidentified item=crate > expense:shrinkage item=crate clears=count:0\nitem:crate 5 out:missing > out:lost"))):
            books, rules = self.shop(lambda books: [books.add(name, 0, "open", *rest) for name, *rest in extra], lambda books: [books.add(name, 40 + at, "count", "place=aurora actor=pilot-1", moves) for at, (name, moves) in enumerate(lines)])
            page = self.flows(books, rules)
            with self.subTest(name):
                self.assertEqual((self.ends(page, "shop"), {row["pilot"]: row["cost"] for row in page["pilots"]}), ([("pays", 20, 20)], {"pilot-1": "40"}))

    def test_a_loss_under_the_name_of_another_purpose_is_told_to_the_one_that_earns(self):
        works = [purpose("shop", None, "earn"), purpose("stall", "shop", "earn"), purpose("mine", None, "make"), purpose("watch", None, "defend")]
        def lost(buyer, named):
            books = Store()
            books.buy("crates", 10, "crate", 10, 100, f"purpose={buyer}")
            books.sell("sold", 20, "crate", 5, 50, 60, f"purpose={buyer}")
            books.lose("raid", 30, "crate", 5, 50, f"purpose={named}")
            page = self.flows(books, policy(works))
            return self.ends(page, buyer), [(row["purpose"], row["amount"], row["result"], row["withIt"], row["purposes"]) for row in of(page["findings"], kind="loss-elsewhere")]
        self.assertEqual(lost("stall", "shop"), ([("unknown", 60 - 50 - 50, 60 - 50)], [("stall", "50", "10", "-40", ["shop"])]))
        self.assertEqual(lost("shop", "stall")[1], [])
        self.assertEqual(lost("stall", "watch")[1][0], ("stall", "50", "10", "-40", ["watch"]))
        books = Store()
        books.add("dig", 10, "gain", "place=aurora purpose=mine", "cr 40 asset:cash place=treasury > asset:stock item=ore\nitem:ore 10 in:mined > held:free")
        books.add("smelt", 20, "use", "place=aurora purpose=shop", "cr 20 asset:stock item=ore > expense:supplies item=ore allocated\nitem:ore 5 held:free > out:used")
        books.lose("raid", 30, "ore", 5, 20, "purpose=shop")
        self.assertEqual(self.ends(self.flows(books, policy(works)), "mine", "shop"), [("feeds", 0, 0), ("costs", -40, -40)])

    def test_goods_without_a_price_that_were_lost_count_for_what_brought_them(self):
        books = Store()
        books.add("dig", 1, "gain", "place=aurora purpose=shop", "item:water 10 in:mined > held:free\nunpriced:water 10 in:mined > held:free")
        books.add("guests", 2, "sell", "place=aurora purpose=shop party=guest", "cr 20 revenue:service > asset:cash place=treasury")
        books.add("raid", 24, "lose", "place=aurora", "item:water 5 held:free > out:lost\nunpriced:water 5 held:free > out:lost allocated")
        self.assertEqual(self.ends(self.flows(books, policy(SHOPS, quotes=[("water", "aurora", "ask", 6, 50, 160)])), "shop"), [("unknown", 20 - 5 * 6, 20)])
        self.assertEqual(self.ends(self.flows(books, policy(SHOPS)), "shop"), [("unknown", None, 20)])

    def test_a_result_that_was_changed_without_a_record_counts_as_far_as_both_versions_hold_it(self):
        books = Store()
        books.add("visits", 20, "achieve", "purpose=order-1", "metric:visits 5 outcome:measured > outcome:achieved")
        books.add("more", 20, "achieve", "purpose=order-1", "metric:visits 5 outcome:achieved > outcome:measured\nmetric:visits 7 outcome:measured > outcome:achieved asserted", known=30, corrects="visits", evidence=False)
        books.add("fare", 25, "spend", "purpose=order-1", "cr 9 asset:cash place=treasury > expense:fuel")
        page = self.flows(books, policy([purpose("order-1", None, "serve", "order", goals=[("visits", 7)])]))
        [line] = of(self.purpose(page, "order-1")["back"], unit="metric:visits")
        self.assertEqual((line["amount"], line["claimed"], self.judged(page, "order-1")), ("5", "2", ("unknown", "result-not-proven")))
        books = Store()
        books.add("visits", 20, "achieve", "purpose=order-1", "metric:visits 7 outcome:measured > outcome:achieved\ncr 9 asset:cash place=treasury > expense:fuel")
        books.add("fewer", 20, "achieve", "purpose=order-1", "metric:visits 2 outcome:achieved > outcome:measured asserted\ncr 1 expense:fuel > asset:cash place=treasury asserted", known=30, corrects="visits", evidence=False)
        page = self.flows(books, policy([purpose("order-1", None, "serve", "order", goals=[("visits", 7)])]))
        [line] = of(self.purpose(page, "order-1")["back"], unit="metric:visits")
        self.assertEqual((line["amount"], line["claimed"], self.judged(page, "order-1")), ("5", "0", ("unknown", "no-evidence")))

    def test_a_claim_that_was_partly_given_up_is_asked_about_once(self):
        books = Store()
        books.add("berth", 0, "sell", "place=aurora purpose=shop party=vega", "cr 150 revenue:service > asset:receivable lot=claim-1")
        books.add("off", 300, "impair", "party=vega", "cr 90 asset:allowance lot=claim-1 > expense:credit lot=claim-1 estimated")
        page = self.flows(books, policy(SHOPS, start=168, stop=336))
        self.assertEqual((self.ask(page, "loss"), self.ask(page, "old-claim", "givenUp")), ([("shop", 90)], [("shop", 150 - 90, 90)]))
        [line] = self.purpose(page, "shop")["lost"]
        self.assertEqual((line["amount"], line["byOrigin"]), ("90", "90"))
        books.add("rest", 310, "impair", "party=vega", "cr 60 asset:allowance lot=claim-1 > expense:credit lot=claim-1 estimated")
        page = self.flows(books, policy(SHOPS, start=168, stop=336))
        self.assertEqual((self.ask(page, "loss"), self.ask(page, "old-claim")), ([("shop", 150)], []))

    def test_an_age_from_before_the_books_is_told_as_a_least_age(self):
        books = Store()
        books.add("owed", 0, "open", "party=vega purpose=shop", "cr 70 equity:opening > asset:receivable lot=claim-1")
        books.add("berth", 1, "sell", "place=aurora purpose=shop party=vega", "cr 30 revenue:service > asset:receivable lot=claim-2")
        page = self.flows(books, policy(SHOPS, stop=400))
        self.assertEqual({row["lot"]: row["atLeast"] for row in of(page["findings"], kind="old-claim")}, {"claim-1": True, "claim-2": False})
        self.assertEqual({row["lot"]: row["atLeast"] for row in self.purpose(page, "shop")["waiting"]}, {"claim-1": True, "claim-2": False})


class Rulings(Case):
    def shop(self, *orders, to="guest"):
        books = Store(1000)
        for at, (hour, name, price) in enumerate(orders or ((24, "shop", 50),)):
            books.buy(f"b{at}", hour, "crate", 3, 30, f"purpose={name}")
            books.sell(f"s{at}", hour + 1, "crate", 3, 30, price, f"purpose={name} party={to}")
        return books

    def statement(self, rules, *verdicts, **other):
        rows = [{"id": "earned", "unit": "cr", "value": "0", "low": "0", "high": "0", "answer": "even", "firm": True}]
        rows += [{"id": f"pays:purpose:{name}", "subject": name, "value": str(value), **{key: end if end is None else str(end) for key, end in (("low", low), ("high", high))}, "answer": answer, "firm": firm} for name, low, value, high, answer, firm in verdicts]
        page = {"format": "gaiap-statement/1", "entity": "lantern", "source": "books", "epoch": "s1", "period": rules["period"], "rules": {"journal": "sha256:" + "a" * 64, "policy": "sha256:" + "b" * 64}, "verdicts": rows}
        return self.write("statement.json", json.dumps({**page, **other}))

    def ruled(self, books, rules, *verdicts):
        return self.flows(books, rules, "--statement", self.statement(rules, *verdicts))

    def test_a_verdict_is_as_doubtful_as_the_more_careful_report(self):
        rules, alone = policy([purpose("shop", None, "earn")]), ("pays", "revenue-covers-cost")
        self.assertIsNone(self.flows(self.shop(), rules)["statement"])
        for said, judged, ends in (
                ((-10, 20, 20, "yes", False), ("unknown", "statement"), (-10, 20, [(-30, 0)])), ((-10, 20, 35, "yes", False), ("unknown", "statement"), (-10, 35, [(-30, 15)])),
                ((None, 20, None, "yes", False), ("unknown", "statement"), (None, None, [(None, None)])), ((5, 20, None, "yes", True), alone, (5, None, [(-15, None)])),
                ((20, 20, 20, "yes", True), alone, (20, 20, [])), ((20, 20, 20, "yes", False), ("unknown", "statement"), (20, 20, []))):
            page = self.ruled(self.shop(), rules, ("shop", *said))
            row = self.purpose(page, "shop")
            number = lambda text: text and int(text)
            with self.subTest(said):
                self.assertEqual(self.judged(page, "shop"), judged)
                self.assertEqual((number(row["range"]["low"]), number(row["range"]["high"]), [(number(gap["low"]), number(gap["high"])) for gap in row["range"]["gaps"]]), ends)
                self.assertEqual({gap["what"] for gap in row["range"]["gaps"]}, {"statement"} if ends[2] else set())
                self.assertEqual(page["statement"], {"journal": "sha256:" + "a" * 64, "policy": "sha256:" + "b" * 64, "judged": "1", "wider": str(len(ends[2])), "narrower": []})

    def test_a_loss_may_be_a_profit_in_the_more_careful_report(self):
        rules = policy([purpose("shop", None, "earn")])
        for said, judged in ((-20, -20, 5, "no", False), "unknown"), ((-20, -20, None, "no", False), "unknown"), ((-20, -20, None, "no", True), "unknown"), ((None, -20, -20, "no", True), "costs"), ((-20, -20, -1, "no", True), "costs"):
            page = self.ruled(self.shop((24, "shop", 10)), rules, ("shop", *said))
            self.assertEqual(self.judged(page, "shop"), (judged, "statement" if judged == "unknown" else "cost-exceeds-revenue"), said)

    def test_every_answer_of_a_statement_has_its_verdict(self):
        rules = policy([purpose("rest", None, "earn"), purpose("order-1", None, "earn", "order"), purpose("depot", None, "earn"), purpose("shop", None, "earn")])
        books = self.shop()
        books.buy("b8", 30, "plate", 3, 30, "purpose=order-1")
        books.buy("b9", 30, "crate", 3, 30, "purpose=depot")
        books.sell("s9", 31, "crate", 3, 30, 40, "purpose=shop")
        page = self.ruled(books, rules, ("rest", 0, 0, 0, "quiet", True), ("order-1", 0, 0, 0, "unfinished", True), ("depot", 0, 0, 0, "feeds", True), ("shop", 30, 30, 30, "yes", True))
        self.assertEqual({row["id"]: row["verdict"] for row in page["purposes"]}, {"rest": "quiet", "order-1": "unfinished", "depot": "feeds", "shop": "pays"})
        self.assertEqual(page["statement"]["judged"], "4")

    def test_a_doubt_that_only_this_report_has_stays(self):
        rules = policy([purpose("shop", None, "earn")], parties=[("pal", "related")])
        page = self.ruled(self.shop(to="pal"), rules, ("shop", 20, 20, 20, "yes", True))
        self.assertEqual((self.judged(page, "shop"), self.purpose(page, "shop")["range"]["low"]), (("unknown", "friend-price"), "-30"))
        self.assertEqual(page["statement"]["narrower"], [{"purpose": "shop", "low": "20", "high": "20"}])
        page = self.ruled(self.shop(to="pal"), rules, ("shop", -31, 20, None, "yes", False))
        self.assertEqual([(gap["what"], gap["low"], gap["high"]) for gap in self.purpose(page, "shop")["range"]["gaps"]], [("statement", "-1", None), ("friend-price", "-50", "0")])
        self.assertEqual(page["statement"]["narrower"], [])
        books = self.shop()
        books.add("rent", 40, "spend", "purpose=shop place=aurora", "cr 5 asset:cash place=treasury > expense:upkeep asserted")
        books.add("dug", 41, "make", "purpose=shop place=aurora", "item:ore 4 in:mined > held:free\nunpriced:ore 4 in:mined > held:free")
        books.add("burnt", 42, "use", "purpose=shop place=aurora", "item:ore 4 held:free > out:used\nunpriced:ore 4 held:free > out:used allocated")
        page = self.ruled(books, rules, ("shop", 5, 15, 15, "yes", True))
        self.assertEqual({gap["what"]: (gap["low"], gap["high"]) for gap in self.purpose(page, "shop")["range"]["gaps"]}, {"no-evidence": ("0", "5"), "unpriced-input": (None, "0")})
        self.assertEqual((self.purpose(page, "shop")["range"]["low"], self.purpose(page, "shop")["range"]["high"], page["statement"]["wider"]), (None, "20", "0"))
        self.assertEqual(page["statement"]["narrower"], [{"purpose": "shop", "low": "5", "high": "15"}])
        self.assertEqual(self.ruled(books, rules, ("shop", 5, 15, 20, "yes", True))["statement"]["narrower"], [{"purpose": "shop", "low": "5", "high": "20"}])
        self.assertEqual(self.ruled(books, rules, ("shop", None, 15, 20, "yes", False))["statement"]["narrower"], [])
        self.assertEqual(self.ruled(books, rules, ("shop", None, 15, 19, "yes", False))["statement"]["narrower"], [{"purpose": "shop", "low": None, "high": "19"}])

    def test_a_purpose_is_named_when_the_statement_missed_an_end(self):
        rules = policy([purpose(name, None, "earn") for name in ("arcade", "bakery", "cellar", "depot")], parties=[("pal", "related")])
        books = Store(1000)
        for at, name in enumerate(("arcade", "bakery", "cellar", "depot")):
            books.buy(f"b{at}", 24 + at, "crate", 3, 30, f"purpose={name}")
            books.sell(f"s{at}", 30 + at, "crate", 3, 30, 50, f"purpose={name} party=pal")
        page = self.ruled(books, rules, ("arcade", -30, 20, 20, "yes", False), ("bakery", -29, 20, 21, "yes", False), ("cellar", None, 20, 20, "yes", False), ("depot", -31, 20, 20, "yes", False))
        self.assertEqual({row["id"]: (row["range"]["low"], row["range"]["high"], row["verdict"]) for row in page["purposes"]},
            {"arcade": ("-30", "20", "unknown"), "bakery": ("-30", "21", "unknown"), "cellar": (None, "20", "unknown"), "depot": ("-31", "20", "unknown")})
        self.assertEqual(page["statement"], {"journal": "sha256:" + "a" * 64, "policy": "sha256:" + "b" * 64, "judged": "4", "wider": "3", "narrower": [{"purpose": "bakery", "low": "-29", "high": "21"}]})

    def test_a_verdict_that_neither_doubts_must_be_the_same(self):
        rules = policy([purpose("shop", None, "earn")])
        page = json.loads(answer(*self.files(self.shop(), rules), "--statement", self.statement(rules, ("shop", 20, 20, 20, "no", True))))
        self.assertEqual(of(page["checks"], holds=False), [{"id": "verdicts-agree-with-the-statement", "holds": False, "left": "1", "right": "0"}])
        self.assertEqual(self.judged(page, "shop"), ("pays", "revenue-covers-cost"))

    def test_an_order_is_compared_since_its_beginning(self):
        rules = policy([purpose("order-1", None, "earn", "order"), purpose("shop", None, "earn"), purpose("till", "shop", "earn")], start=168, stop=336)
        books = self.shop((24, "order-1", 90), (200, "order-1", 40), (30, "till", 70), (210, "till", 45))
        page = self.ruled(books, rules, ("order-1", -5, 60 + 10, 70, "yes", False), ("shop", 1, 15, 15, "yes", True), ("till", 15, 15, 15, "yes", True))
        order, shop = self.purpose(page, "order-1"), self.purpose(page, "shop")
        self.assertEqual((order["verdict"], order["range"], order["toDate"]["range"]["low"], order["toDate"]["range"]["high"]), ("unknown", {"low": "10", "high": "10", "gaps": []}, "-5", "70"))
        self.assertEqual((shop["verdict"], shop["range"]["low"], self.purpose(page, "till")["range"]["low"]), ("pays", "1", "15"))
        self.assertEqual(page["statement"]["wider"], "2")

    def test_only_reports_made_in_one_way_are_compared(self):
        def week(at, *said):
            rules = policy([purpose("shop", None, "earn")], start=168 * at, stop=168 * at + 168)
            told = ("--statement", self.statement(rules, ("shop", *said))) if said else ()
            return self.write(f"week-{at}-{len(said)}.json", answer(*self.files(self.shop((24, "shop", 50), (200, "shop", 70)), rules), *told))
        bare, ruled, later, sure = week(0), week(0, 20, 20, 20, "yes", True), week(1, -4, 40, 40, "yes", False), week(1)
        for first, second in ((bare, later), (ruled, sure)):
            self.assertIn("Only one of the reports took the verdicts of a statement", run("--compare", first, second).stderr)
        self.assertEqual([of(json.loads(answer("--compare", *pair))["purposes"], id="shop")[0]["verdict"] for pair in ((bare, sure), (ruled, later))], [{"before": "pays", "after": "pays"}, {"before": "pays", "after": "unknown"}])

    def test_a_low_margin_an_hour_is_no_question_if_the_best_end_is_open(self):
        rules = policy([purpose("shop", None, "earn")], hourly=100)
        books = self.shop()
        books.add("w", 50, "work", "purpose=shop actor=pilot-1", f"ms {HOURS} time:available > time:work")
        for best, asked in ((20, 1), (99, 1), (100, 0), (None, 0)):
            page = self.ruled(books, rules, ("shop", 20, 20, best, "yes", True))
            self.assertEqual(len(of(page["findings"], kind="low-per-hour")), asked, best)

    def test_a_statement_about_something_else_is_refused(self):
        rules = policy([purpose("shop", None, "earn")])
        good = "shop", 20, 20, 20, "yes", True
        for told, words in (
                (self.statement(rules, ("shop", 20, 21, 21, "yes", True)), "The statement about the purpose shop: 21 there and 20 here"), (self.statement(rules, good, entity="vega"), "another entity"),
                (self.statement(rules, good, epoch="s2"), "another epoch"), (self.statement(rules, good, period={**rules["period"], "toMs": "7"}), "another period"),
                (self.statement(rules, ("bakery", *good[1:])), "bakery: nothing here names that purpose"), (self.statement(rules, good, format="gaiap-flows/1"), "another format"),
                (self.statement(rules, (*good[:4], "perhaps", True)), "shop: the answer perhaps is no verdict"), (self.statement(rules, good, good), "shop: it stands there twice"),
                (self.statement(rules, ("shop", 21, 20, 30, "yes", True)), "shop: its range does not reach its own value 20"), (self.statement(rules, ("shop", None, 20, 19, "yes", True)), "shop: its range"),
                (self.statement(rules, (*good[:4], "yes", None)), "shop: firm is neither true nor false"), (self.write("broken.json", "{"), "The statement: ")):
            done = run(*self.files(self.shop(), rules), "--statement", told)
            self.assertEqual((done.returncode != 0, done.stdout), (True, ""))
            self.assertIn(words, done.stderr)
        done = run(*self.files(self.shop(), rules), "--statement", self.statement(rules, good), "--trace", "b0")
        self.assertIn("Leave --statement out", done.stderr)


WATCHES = [purpose("defence", None, "defend"), purpose("quarry-watch", "defence", "defend", goals=[("days", 7)]), purpose("patrol", "defence", "defend", "order"), purpose("shop", None, "earn")]


class Watches(Case):
    def told(self, page, name="quarry-watch"):
        watch = self.purpose(page, name)["watch"]
        turn = lambda row: row and (int(row["ownMs"]) // HOURS, int(row["used"]), int(row["lost"]), int(row["placeless"]), row["stake"] and (row["stake"]["place"], int(row["stake"]["amount"])), sorted(row["entries"]))
        return watch["places"], turn(watch["before"]), turn(watch["now"])

    def raids(self):
        books = Store(1000, ("ore", 129, 129, "quarry"), ("fuel", 20, 20, "quarry"), ("ore", 50, 50, "aurora"))
        books.lose("r1", 48, "ore", 40, 40, "place=quarry")
        books.lose("r2", 120, "ore", 24, 24, "place=quarry")
        books.lose("r3", 144, "ore", 30, 30)
        books.add("r4", 150, "lose", "", "cr 5 asset:stock item=ore place=aurora > expense:loss:raid item=ore place=- allocated\nitem:ore 5 held:free place=aurora > out:lost place=-")
        books.burn("f", 192, 20, 20, "place=quarry purpose=quarry-watch")
        books.lose("r5", 216, "ore", 9, 9, "place=quarry")
        self.guard(books, "h", 240, 12, "place=quarry")
        books.buy("m", 250, "ore", 34, 34, "place=quarry purpose=shop")
        books.add("d", 260, "result", "purpose=quarry-watch", "metric:days 3 outcome:measured > outcome:achieved")
        return books

    def guard(self, books, name, hour, hours, at, purpose="quarry-watch"):
        books.add(name, hour, "work", f"purpose={purpose} actor=pilot-1 {at}", f"ms {hours * HOURS} time:available > time:work")

    def test_what_was_lost_where_a_watch_stands_is_told_now_and_before(self):
        page = self.flows(self.raids(), policy(WATCHES, start=168, stop=336))
        left = 129 + 20 - 40 - 24
        watched = ["quarry"], (0, 0, 40 + 24, 5, ("quarry", left), ["r1", "r2"]), (12, 20, 9, 0, ("quarry", left - 20 - 9 + 34), ["r5"])
        self.assertEqual([self.told(page, name) for name in ("quarry-watch", "defence")], [watched, watched])
        self.assertEqual(self.told(page, "patrol"), ([], (0, 0, 40 + 24 + 30 + 5, 0, ("quarry", left), ["r1", "r2", "r3", "r4"]), (0, 0, 9, 0, ("quarry", left - 20 - 9 + 34), ["r5"])))
        self.assertIsNone(self.purpose(page, "shop")["watch"])
        self.assertEqual(self.judged(page, "quarry-watch"), ("costs", "goal-missed"))

    def test_the_table_of_a_watch_is_what_the_program_says(self):
        told = lambda *quotes: self.told(self.flows(self.raids(), policy(WATCHES, start=168, stop=336, quotes=quotes)))[1:]
        plain, asked = told(), told(("ore", "quarry", "ask", 2, 200, 330))
        shown = [[int(cell) for cell in cells] for _, *cells in Docs.table("| `watch` of `quarry-watch` |")]
        self.assertEqual(shown, [*([turn[at] for turn in plain] for at in range(4)), *([turn[4][1] for turn in turns] for turns in (plain, asked))])

    def test_the_week_before_is_what_the_report_of_that_week_said(self):
        books = self.raids()
        self.guard(books, "h0", 100, 3, "place=quarry")
        before, after = (self.told(self.flows(books, policy(WATCHES, start=start, stop=start + 168))) for start in (0, 168))
        self.assertEqual((before[0], before[2]), (after[0], after[1]))
        self.assertEqual(before[2][:3], (3, 0, 40 + 24))

    def test_a_watch_over_a_system_covers_the_stations_in_it(self):
        rules = policy(WATCHES, start=168, stop=336)
        kinds = {"rim": (None, "space"), "ring": ("rim", "system"), "quarry": ("ring", "station"), "aurora": (None, "station"), "locker": ("quarry", "storage"), "hold": (None, "ship")}
        rules["places"] = [{"id": name, "parent": parent, "kind": kind} for name, (parent, kind) in kinds.items()]
        for at, near in (("rim", {"ring", "quarry", "locker", "docked"}), ("ring", {"ring", "quarry", "locker", "docked"}), ("quarry", {"quarry", "locker", "docked"}), ("locker", {"quarry", "locker", "docked"})):
            books, lost = Store(1000, ("ore", 100, 100, "ring"), ("ore", 100, 100, "quarry"), ("ore", 100, 100, "locker"), ("ore", 100, 100, "hold"), ("ore", 100, 100, "aurora")), {}
            for number, (name, place, station) in enumerate((("ring", "ring", "ring"), ("quarry", "quarry", "quarry"), ("locker", "locker", "locker"), ("docked", "hold", "quarry"), ("sailing", "hold", "-"), ("aurora", "aurora", "aurora"))):
                lost[name] = 1 << number
                sides = [f"{account} place={place}" for account in ("asset:stock item=ore", "expense:loss:raid item=ore", "held:free", "out:lost")]
                books.add(name, 200 + number, "lose", f"place={station}", f"cr {lost[name]} {sides[0]} > {sides[1]} allocated\nitem:ore {lost[name]} {sides[2]} > {sides[3]}")
            self.guard(books, "h", 240, 12, f"place={at}")
            page = self.flows(books, rules)
            with self.subTest(at):
                places, _, now = self.told(page)
                self.assertEqual((places, now[2], now[3]), ([{"locker": "quarry"}.get(at, at)], sum(lost[name] for name in near), lost["sailing"]))

    def test_a_week_that_the_books_do_not_hold_is_unknown(self):
        for first, start, known in ((0, 168, True), (0, 100, False), (1, 168, False)):
            books = Journal()
            books.add("open", first, "open", "", "cr 100 equity:opening > asset:cash place=treasury\ncr 40 equity:opening > asset:stock item=ore place=quarry\nitem:ore 4 in:opening > held:free place=quarry")
            self.guard(books, "h", start + 10, 1, "place=quarry")
            page = self.flows(books, policy(WATCHES, start=start, stop=start + 168))
            self.assertEqual(self.told(page), (["quarry"], (0, 0, 0, 0, ("quarry", 40), []) if known else None, (1, 0, 0, 0, ("quarry", 40), [])))

    def test_goods_without_a_price_that_were_lost_are_told_in_units(self):
        books = Store(1000)
        books.add("m", 10, "mine", "place=quarry purpose=shop", "item:ore 30 in:mined > held:free\nunpriced:ore 30 in:mined > held:free")
        books.add("r", 200, "lose", "place=quarry", "item:ore 12 held:free > out:lost\nunpriced:ore 12 held:free > out:lost allocated")
        books.add("r/r2", 200, "lose", "place=quarry", "item:ore 2 out:lost > held:free\nunpriced:ore 2 out:lost > held:free allocated", known=220, corrects="r")
        page = self.flows(books, policy(WATCHES, start=168, stop=336))
        now = self.purpose(page, "patrol")["watch"]["now"]
        self.assertEqual((now["lost"], now["unpriced"], now["count"], now["entries"]), ("0", [{"unit": "item:ore", "amount": "10"}], "1", ["r"]))
        self.assertEqual(now["stake"], {"place": "quarry", "amount": "0", "carried": "0", "unpriced": [{"unit": "item:ore", "amount": str(30 - 10)}]})

    def test_what_one_raid_could_cost_is_all_that_stands_at_one_place(self):
        books = Store(1000, ("ore", 40, 40, "quarry"), ("ore", 90, 90, "aurora"))
        books.add("off", 10, "impair", "place=quarry", "cr 15 asset:writedown item=ore > expense:impairment:price item=ore estimated")
        books.add("job", 20, "begin", "place=aurora purpose=shop", "cr 30 asset:stock item=ore > asset:wip:goods lot=job-1 allocated\nitem:ore 30 held:free > held:job lot=job-1")
        books.add("ship", 30, "buy", "place=quarry purpose=shop party=kestrel", "cr 160 asset:cash place=treasury > asset:plant item=hauler lot=ship-1\nitem:hauler 1 in:bought > held:service lot=ship-1")
        books.add("wear", 40, "wear", "place=quarry purpose=shop", "cr 20 asset:wear item=hauler lot=ship-1 > expense:wear allocated")
        books.add("right", 50, "begin", "place=quarry purpose=shop party=kestrel", "cr 300 asset:cash place=treasury > asset:right lot=berth-1")
        books.add("owed", 60, "sell", "place=quarry purpose=shop party=vega", "cr 500 revenue:service > asset:receivable lot=claim-1")
        page = self.flows(books, policy(WATCHES))
        self.assertEqual(self.told(page, "patrol")[2][4], ("quarry", 40 - 15 + 160 - 20))
        books.buy("more", 70, "ore", 80, 80, "purpose=shop")
        self.assertEqual(self.told(self.flows(books, policy(WATCHES)), "patrol")[2][4], ("aurora", 90 + 80))
        books.buy("tie", 80, "ore", 5, 5, "place=quarry purpose=shop")
        self.assertEqual(self.told(self.flows(books, policy(WATCHES)), "patrol")[2][4], ("aurora", 40 - 15 + 160 - 20 + 5))


    def stake(self, books, *asks, when="now", **span):
        page = self.flows(books, policy(WATCHES, quotes=[(item, "aurora", "ask", price, depth, *(hour or [160])) for item, price, depth, *hour in asks], **span))
        row = self.purpose(page, "patrol")["watch"][when]["stake"]
        return row and (int(row["amount"]), int(row["carried"]), {more["unit"].removeprefix("item:"): int(more["amount"]) for more in row["unpriced"]})

    def test_what_one_raid_could_cost_counts_at_what_others_ask(self):
        books = Store(1000, ("ore", 90, 180, "quarry"))
        for asks, told in (([], (180, 180)), ([("ore", 3, 200)], (270, 0)), ([("ore", 1, 200)], (90, 0)), ([("ore", 3, 30)], (30 * 3 + 60 * 2, 60 * 2)), ([("ore", 4, 40), ("ore", 3, 30)], (30 * 3 + 40 * 4 + 20 * 2, 20 * 2)),
                ([("ore", 3, 200, 100)], (180, 180)), ([("fuel", 3, 200)], (180, 180))):
            self.assertEqual(self.stake(books, *asks), (*told, {}), asks)
        self.assertEqual([self.stake(books, ("ore", 3, 200, 160), ("ore", 5, 200, 330), when=when, start=168, stop=336) for when in ("before", "now")], [(270, 0, {}), (450, 0, {})])
        books.add("set-aside", 20, "begin", "place=quarry lot=job-9", "item:ore 30 held:free lot=- > held:reserved")
        books.add("loaded", 30, "move", "place=quarry lot=trip-1", "cr 40 asset:stock item=ore lot=- > asset:stock item=ore allocated\nitem:ore 20 held:free lot=- > held:transit")
        self.assertEqual(self.stake(books, ("ore", 3, 200)), (270, 0, {}))
        books.add("lent", 40, "lend", "place=quarry lot=loan-1 party=kestrel", "cr 50 asset:stock item=ore lot=- > asset:stock item=ore allocated\nitem:ore 25 held:free lot=- > held:away")
        self.assertEqual([self.stake(books, *asks) for asks in ([], [("ore", 3, 200)])], [(130, 130, {}), (65 * 3, 0, {})])

    def test_goods_with_neither_a_price_nor_a_cost_are_named(self):
        books = Store(1000, ("ore", 10, 30, "quarry"))
        books.add("m", 10, "mine", "place=quarry purpose=shop", "item:ore 20 in:mined > held:free\nunpriced:ore 20 in:mined > held:free")
        for asks, told in (([], (30, 30, {"ore": 20})), ([("ore", 2, 15)], (15 * 2 + 15, 15, {"ore": 10})), ([("ore", 2, 7)], (7 * 2 + 23, 23, {"ore": 15})), ([("ore", 2, 30)], (60, 0, {}))):
            self.assertEqual(self.stake(books, *asks), told, asks)
        books = Store(1000)
        books.add("found", 10, "find", "place=quarry purpose=shop", "item:relic 3 in:found > held:free")
        self.assertEqual([self.stake(books, *asks) for asks in ([], [("relic", 7, 2)])], [(0, 0, {"relic": 3}), (14, 0, {"relic": 1})])

    def test_a_job_counts_at_its_cost_and_a_ship_at_what_others_ask(self):
        books = Store(1000, ("ore", 25, 50, "quarry"))
        books.add("job", 20, "begin", "place=quarry purpose=shop lot=job-1", "cr 50 asset:stock item=ore lot=- > asset:wip:goods allocated\ncr 10 asset:cash place=treasury > asset:wip:labor\nitem:ore 25 held:free lot=- > held:job")
        self.assertEqual(self.stake(books, ("ore", 9, 200)), (60, 60, {}))
        for number, cost, worn in ((2, 120, 20), (1, 160, 20)):
            books.add(f"ship-{number}", 30, "buy", f"place=quarry purpose=shop party=kestrel lot=ship-{number}", f"cr {cost} asset:cash place=treasury > asset:plant item=hauler\nitem:hauler 1 in:bought > held:service")
            books.add(f"worn-{number}", 40, "wear", f"place=quarry purpose=shop lot=ship-{number}", f"cr {worn} asset:wear item=hauler > expense:wear allocated")
        self.assertEqual([self.stake(books, *asks) for asks in ([], [("hauler", 200, 1)], [("hauler", 200, 2)])], [(60 + 140 + 100, 300, {}), (60 + 200 + 100, 160, {}), (60 + 400, 60, {})])
        books = Store(1000)
        books.add("m", 10, "mine", "place=quarry purpose=shop", "item:ore 25 in:mined > held:free\nunpriced:ore 25 in:mined > held:free\nitem:hauler 1 in:found > held:service lot=ship-9")
        books.add("job", 20, "begin", "place=quarry purpose=shop lot=job-1", "item:ore 25 held:free lot=- > held:job\nunpriced:ore 25 held:free lot=- > held:job allocated")
        for asks, told in (([], (0, 0, {"ore": 25, "hauler": 1})), ([("ore", 2, 20)], (40, 0, {"ore": 5, "hauler": 1})), ([("ore", 2, 25), ("hauler", 90, 1)], (50 + 90, 0, {}))):
            self.assertEqual(self.stake(books, *asks), told, asks)

    def test_a_cost_without_goods_and_goods_that_a_shelf_lacks(self):
        books = Store(1000, ("ore", 20, 40, "quarry"))
        books.add("tools", 5, "open", "place=quarry", "cr 9 equity:opening > asset:stock item=tool")
        books.add("wall", 10, "open", "place=quarry", "cr 80 equity:opening > asset:plant item=wall\ncr 100 equity:opening > asset:plant item=hauler\nitem:hauler 1 in:opening > held:service")
        self.assertEqual([self.stake(books, *asks) for asks in ([], [("hauler", 200, 1)])], [(40 + 9 + 80 + 100, 229, {}), (40 + 9 + 80 + 200, 129, {})])
        books.add("wing", 20, "open", "place=quarry lot=wing", "cr 300 equity:opening > asset:plant item=tank\nitem:tank 3 in:opening > held:service")
        self.assertEqual([self.stake(books, ("tank", 500, depth)) for depth in (2, 3)], [(229 + 300, 529, {}), (229 + 1500, 229, {})])
        books.add("used", 30, "use", "place=quarry purpose=shop", "cr 48 asset:stock item=ore > expense:supplies item=ore allocated\nitem:ore 24 held:free > out:used")
        left = 9 + 80 + 100 + 300
        self.assertEqual([self.stake(books, *asks) for asks in ([], [("ore", 3, 200)])], [(left, left, {}), (left, left, {})])


def berths(*rows, upkeep, level="standing", **span):
    books = Desk()
    for index, change in enumerate(rows):
        given = {"hour": 10, "known": None, "kind": "earn", "amount": 50, "into": "asset:cash place=treasury", "purpose": "north", "place": "aurora", "party": "vega", "actor": "pilot-1",
            "receipts": ["receipt-berth"], **change}
        books.add(f"berth-{index}", given["hour"], given["kind"], " ".join(f"{key}={given[key]}" for key in ("purpose", "place", "party", "actor")),
            f"cr {given['amount']} revenue:service > {given['into']}", known=given["known"])
        books.rows[-1]["evidence"] = given["receipts"]
    for name, amount in upkeep.items():
        books.add(f"upkeep-{name}", 110, "spend", f"place=aurora purpose={name}", f"cr {amount} asset:cash place=treasury > expense:upkeep")
    books.add("fee", 201, "spend", "place=aurora purpose=north", "cr 1 asset:cash place=treasury > expense:fee")
    return books, policy([purpose("station", None, "earn"), purpose("north", "station", "earn", level), purpose("south", "station", "earn")], **span)


def crates_in_two_weeks(level):
    books = Desk(100000)
    books.buy("crates", 24, "crate", 10, 10000)
    books.add("search", 48, "spend", "place=aurora purpose=store", "cr 4000 asset:cash place=treasury > expense:other:search")
    books.sell("sold", 200, "crate", 10, 10000, 13000)
    return books, [purpose("store", None, "earn", level)]


def plates_in_two_weeks(level, *weeks):
    books = Desk(100000)
    for week, units in enumerate(weeks):
        books.add(f"fuel-{week}", 168 * week + 24, "spend", "place=aurora purpose=store", "cr 2000 asset:cash place=treasury > expense:fuel")
        if units:
            books.add(f"made-{week}", 168 * week + 30, "achieve", "place=aurora purpose=store", f"metric:plates {units} outcome:measured > outcome:achieved")
    return books, [purpose("store", None, "make", level, goals=[("plates", 300)], revisions=[(0, None, "active", None)])]


def doubted_before(level, party="guest", hour=48, upkeep=1000, twice=False, **rest):
    books = Desk(100000)
    books.buy("crates", 24, "crate", 20, 10000)
    for name in ("sold", "sold-again")[:1 + twice]:
        books.add(name, hour, "sell", f"place=aurora purpose=store party={party}", f"""
            cr {15000 // (1 + twice)} revenue:goods item=crate > asset:cash place=treasury
            cr {10000 // (1 + twice)} asset:stock item=crate > expense:goods item=crate allocated
            item:crate {20 // (1 + twice)} held:free > out:sold""", **rest)
    books.add("upkeep", 200, "spend", "place=aurora purpose=store", f"cr {upkeep} asset:cash place=treasury > expense:upkeep")
    return books, [purpose("store", None, "earn", level)]


class Lives(Case):
    SECOND = {"start": 168, "stop": 336}

    def week(self, made, **rest):
        books, purposes = made
        page = self.flows(books, policy(purposes, **(rest or self.SECOND)))
        return self.purpose(page, "store"), page["findings"]

    def test_an_order_is_judged_by_all_it_did_since_its_first_entry(self):
        for level in ("order", "project"):
            row, [asked] = self.week(crates_in_two_weeks(level))
            self.assertEqual((row["verdict"], row["because"], row["result"], row["span"], int(row["begunMs"]) // HOURS), ("costs", "cost-exceeds-revenue", "3000", "start", 24))
            self.assertEqual([row["toDate"][key] for key in ("back", "used", "lost", "result")], ["13000", "14000", "0", "-1000"])
            self.assertEqual((asked["kind"], asked["amount"], asked["share"], asked["span"], asked["stillRunning"], sorted(asked["entries"])),
                ("losing", "1000", {"of": "cost-of-the-purpose", "amount": "14000"}, "start", "0", ["search", "sold"]))
        for level in ("standing", "initiative"):
            row, asked = self.week(crates_in_two_weeks(level))
            self.assertEqual((row["verdict"], row["because"], row["result"], row["span"], row["toDate"], asked), ("pays", "revenue-covers-cost", "3000", "period", None, []))
        row, asked = self.week(crates_in_two_weeks("order"), stop=168)
        self.assertEqual((row["verdict"], row["because"], row["toDate"], [found["kind"] for found in asked]), ("unfinished", "nothing-sold-yet", None, ["still-stock"]))

    def test_an_order_reaches_its_goal_over_two_weeks_and_a_standing_service_within_one(self):
        row, asked = self.week(plates_in_two_weeks("order", 200, 100))
        self.assertEqual((row["verdict"], row["because"], asked), ("serves", "goal-reached", []))
        self.assertEqual((row["perUnit"], row["toDate"]["perUnit"]), ([{"metric": "plates", "cost": "20", "result": "-20"}], [{"metric": "plates", "cost": "13", "result": "-13"}]))
        for level in ("standing", "initiative"):
            for weeks in ((200, 100), (0, 100)):
                row, [asked] = self.week(plates_in_two_weeks(level, *weeks))
                self.assertEqual((row["verdict"], row["because"], row["endsMs"], row["toDate"]), ("costs", "goal-missed", None, None), level)
                self.assertEqual((asked["kind"], asked["amount"], asked["goals"], asked["span"]), ("goal-missed", "2000", [{"metric": "plates", "amount": "100", "claimed": "0", "goal": "300"}], "period"))
        row, asked = self.week(plates_in_two_weeks("order", 0, 100))
        self.assertEqual((row["verdict"], row["because"], asked), ("unfinished", "goal-not-reached", []))

    def test_a_gap_from_before_the_period_keeps_an_order_open_and_is_listed(self):
        row, asked = self.week(doubted_before("order"))
        self.assertEqual((row["verdict"], row["result"], row["toDate"]["result"], asked), ("pays", "-1000", "4000", []))
        cases = (({"party": "drifter"}, "unknown-party", ["sold"], "15000", "15000"), ({"evidence": False}, "no-evidence", ["sold"], "15000", "26000"),
            ({"hour": None, "known": 48}, "no-time", ["sold"], "15000", "16000"), ({"twice": True, "receipt": "receipt-1", "upkeep": 3000}, "same-receipt", ["sold", "sold-again"], "7500", "28000"))
        for given, doubt, entries, amount, whole in cases:
            row, [asked, *lying] = self.week(doubted_before("order", **given))
            self.assertEqual((row["verdict"], row["because"]), ("unknown", doubt), doubt)
            self.assertEqual((asked["kind"], sorted(asked["entries"]), asked["amount"], asked["share"]["amount"], asked["cases"], asked["unjudged"]), (doubt, entries, amount, whole, "1", ["store"]))
            self.assertEqual([found["kind"] for found in lying], ["still-stock"] if doubt == "no-time" else [])
            row, found = self.week(doubted_before("standing", **given))
            self.assertEqual((row["verdict"], row["because"], [asked["entries"] for asked in of(found, kind="losing")], len(found)), ("costs", "nothing-sold", [["upkeep"]], 1 + len(lying)), doubt)

    def test_books_that_begin_after_the_work_say_so(self):
        books = Journal()
        books.add("open", 5, "open", "", OPENING)
        books.add("kept", 5, "open", "place=aurora purpose=store", "cr 4000 equity:opening > asset:stock item=water\nitem:water 4 in:opening > held:free")
        for hour, name in enumerate(("store", "shop", "yard"), 6):
            books.add(f"rent-{name}", hour, "spend", f"place=aurora purpose={name}", "cr 100 asset:cash place=treasury > expense:upkeep")
        rules = [purpose("firm", None, "earn", "initiative"), purpose("store", "firm", "earn", "order"), purpose("other", None, "earn", "initiative"),
            *(purpose(name, "other", "earn", "order", revisions=[(hour, None, "active", None)]) for name, hour in (("shop", 5), ("yard", 4)))]
        for stop, wanted in ((168, {"store", "firm", "yard", "other"}),):
            page = self.flows(books, policy(rules, stop=stop))
            self.assertEqual({row["id"] for row in page["purposes"] if row["older"]}, wanted)

    def test_a_parent_judged_for_the_period_takes_off_what_its_parts_lost_in_it(self):
        books = Desk(100000)
        for name, hour, amount, whose in (("old", 24, 10000, "haul"), ("new", 200, 3000, "haul"), ("sign", 201, 2000, "trade")):
            books.add(name, hour, "spend", f"place=aurora purpose={whose}", f"cr {amount} asset:cash place=treasury > expense:fee")
        for level in ("initiative", "standing", "project"):
            page = self.flows(books, policy([purpose("trade", None, "earn", level), purpose("haul", "trade", "earn", "order")], **self.SECOND))
            self.assertEqual({row[:4] for row in self.found(page)}, {("losing", "haul", "cr", "13000"), ("losing", "trade", "cr", "2000")}, level)

    def test_a_question_says_how_much_of_it_still_runs(self):
        books = Desk(100000)
        for name, whose, move in (("crates", "hold", "cr 10000 asset:cash place=treasury > asset:stock item=crate\nitem:crate 10 in:bought > held:free"), ("search", "hold", "cr 4000 asset:cash place=treasury > expense:fee"),
                ("dud", "lost", "cr 2500 asset:cash place=treasury > expense:fee"), ("sign", "trade", "cr 500 asset:cash place=treasury > expense:fee")):
            books.add(name, 10, "spend", f"place=aurora purpose={whose}", move)
        page = self.flows(books, policy([purpose("trade", None, "earn", "initiative"), purpose("hold", "trade", "earn", "order"), purpose("lost", "trade", "earn", "order")]))
        self.assertEqual({row["id"]: row["verdict"] for row in page["purposes"]}, {"trade": "costs", "hold": "unfinished", "lost": "costs"})
        self.assertEqual({(row["purpose"], row["amount"], row["stillRunning"]) for row in of(page["findings"], kind="losing")}, {("lost", "2500", "0"), ("trade", "4500", "4000")})

    def test_what_a_running_order_used_is_not_asked_about_above_it(self):
        books = Desk(100000)
        for whose, amount in (("wing", 10000), ("growth", 200)):
            books.add(f"fee-{whose}", 10, "spend", f"place=aurora purpose={whose}", f"cr {amount} asset:cash place=treasury > expense:fee")
        page = self.flows(books, policy([purpose("growth", None, "build", "initiative", goals=[("rooms", 8)]), purpose("wing", "growth", "build", "order", goals=[("rooms", 4)])]))
        self.assertEqual([(row["id"], row["verdict"], row["because"]) for row in page["purposes"]], [("growth", "unknown", "no-result-recorded"), ("wing", "unfinished", "goal-not-reached")])
        self.assertEqual(self.found(page), [("no-result", "growth", "cr", "200")])

    def test_what_lay_in_a_place_counts_for_as_long_as_it_lay_there(self):
        books = Desk(5)
        books.add("stock", 0, "open", "place=borealis", "cr 1000 equity:opening > asset:stock item=water\nitem:water 10 in:opening > held:free")
        books.carry("moved", 216, "water", 10, 1000, "borealis", "aurora")
        page = self.flows(books, policy([purpose("store", None, "earn")], stop=240))
        cuts = {cut["by"]: {row["id"]: (row["capital"], row["average"]) for row in cut["rows"]} for cut in page["cuts"]}
        self.assertEqual(cuts["place"], {"borealis": ("0", "900"), "aurora": ("1000", "100"), "treasury": ("5", "5")})
        self.assertEqual(cuts["item"], {"water": ("1000", "1000"), None: ("5", "5")})

    def test_a_report_for_one_day_looks_back_three_weeks(self):
        books = Desk(400000)
        books.buy("stock", 0, "plate", 1060, 318000)
        for day, units in ((2, 20), (9, 30), (16, 10)):
            books.add(f"use-{day}", 24 * day, "use", "place=aurora purpose=store", f"""
                cr {300 * units} asset:stock item=plate > expense:supplies item=plate allocated
                item:plate {units} held:free > out:used""")
        page = self.flows(books, policy([purpose("store", None, "support")], start=480, stop=504, uses=[("plate", "aurora", "supply")]))
        self.assertEqual([(row["amount"], row["native"]["amount"], row["forUse"], int(row["sinceMs"]) // HOURS) for row in page["findings"]], [("282000", "940", "60", 384)])
        self.assertEqual(int(page["limits"]["lookBackMs"]), 7 * 24 * HOURS)
        self.assertEqual(int(self.flows(books, policy([], stop=504))["limits"]["lookBackMs"]), 21 * 24 * HOURS)


class Authority(Case):
    def reviewed(self, books, rules, name="store"):
        page = self.flows(books, rules)
        return self.purpose(page, name)["authority"], [(row["kind"], row["amount"], row["entries"]) for row in page["findings"] if row["purpose"] == name]

    def test_open_bids_charges_and_what_remains(self):
        books = Desk()
        for number in (1, 2):
            books.add(f"bid-{number}", 1, "begin", f"place=aurora purpose=store lot=bid-{number}", "cr 50 memo:contra > memo:committed agreed")
        books.add("filled", 30, "buy", "place=aurora purpose=store lot=bid-1 party=vega", """
            cr 43 asset:cash place=treasury lot=- > asset:stock item=water lot=-
            cr 1 asset:cash place=treasury lot=- > expense:fee
            item:water 1 in:bought > held:free lot=-
            cr 50 memo:committed > memo:contra agreed""")
        rules = policy([purpose("all", None, "earn", revisions=[(0, None, "active", 400000)]), purpose("store", "all", "earn", revisions=[(0, None, "active", 300000)])], start=24)
        for name, ceiling, delegated in (("store", 300000, 0), ("all", 400000, 300000)):
            row, _ = self.reviewed(books, rules, name)
            self.assertEqual([int(row[key]) for key in ("ceiling", "delegated", "charged", "committed", "remaining")], [ceiling, delegated, 44, 50, ceiling - 94], name)
            self.assertEqual(row["inPeriod"], {"charged": "44", "committed": "-50"})
            self.assertEqual(row["direct"], {"charged": "44", "committed": "50"} if name == "store" else {"charged": "0", "committed": "0"})
            self.assertEqual(row["exceptions"], [])

    def test_what_counts_as_a_charge(self):
        for moves, charged in (
                ("cr 80 asset:cash place=treasury > expense:upkeep", 80), ("cr 80 liability:payable lot=bill-1 party=vega > expense:upkeep", 80), ("cr 80 asset:cash place=treasury > asset:plant lot=ship-1 item=hauler", 80),
                ("cr 80 equity:unidentified > expense:upkeep clears=lost-cash:0", 0), ("cr 80 asset:cash place=treasury > expense:credit", 80), ("cr 80 asset:receivable lot=bill-2 party=vega > expense:credit", 0),
                ("cr 80 asset:cash place=treasury > expense:loss:theft", 0), ("cr 80 asset:cash place=treasury > liability:payable lot=bill-1 party=vega", 0), ("cr 80 expense:upkeep > asset:cash place=treasury", -80)):
            books = Desk()
            if "clears" in moves:
                books.add("lost-cash", 1, "gap", "place=aurora purpose=store", "cr 80 asset:cash place=treasury > equity:unidentified")
                charged = 80
            books.add("act", 2, "act", "place=aurora purpose=store", moves)
            row, _ = self.reviewed(books, policy([purpose("store", None, "support", revisions=[(0, None, "active", 1000)])]))
            self.assertEqual((int(row["charged"]), int(row["remaining"])), (charged, 1000 - charged), moves)

    def test_spending_past_the_ceiling_names_the_entry_that_crossed_it(self):
        books = Desk()
        for name, hour, amount in (("first", 5, 90), ("second", 6, 20), ("third", 7, 5)):
            books.add(name, hour, "spend", "place=aurora purpose=store", f"cr {amount} asset:cash place=treasury > expense:upkeep")
        row, found = self.reviewed(books, policy([purpose("store", None, "support", revisions=[(0, None, "active", 100)])]))
        self.assertEqual([(gone["kind"], int(gone["atMs"]), gone["amount"], gone["entries"]) for gone in row["exceptions"]], [("over-budget", 6 * HOURS, "15", ["second", "third"])])
        self.assertIn(("over-budget", "15", ["second", "third"]), found)
        self.assertEqual(row["remaining"], "-15")

    def test_each_time_without_authority_has_its_own_name(self):
        spends = (("before", 1), ("active", 11), ("paused", 21), ("closed", 31))
        books = Desk()
        for name, hour in spends:
            books.add(name, hour, "spend", "place=aurora purpose=store", f"cr {hour} asset:cash place=treasury > expense:upkeep")
        rules = policy([purpose("store", None, "support", "project", revisions=[(10, None, "active", 1000), (20, None, "paused", 1000), (30, None, "closed", 1000)])])
        row, found = self.reviewed(books, rules)
        wanted = [("without-authority", "1", ["before"]), ("while-paused", "21", ["paused"]), ("after-close", "31", ["closed"])]
        self.assertEqual([(gone["kind"], gone["amount"], gone["entries"]) for gone in row["exceptions"]], wanted)
        self.assertEqual(sorted(one for one in found if one[0] != "no-result"), sorted(wanted))

    def test_a_ceiling_that_became_known_late_is_named_and_not_applied_backwards(self):
        books = Desk()
        books.add("spent", 20, "spend", "place=aurora purpose=store", "cr 50 asset:cash place=treasury > expense:upkeep")
        row, _ = self.reviewed(books, policy([purpose("store", None, "support", revisions=[(0, None, "active", 100), (10, 30, "active", 40)])]))
        self.assertEqual([(gone["kind"], gone["amount"]) for gone in row["exceptions"]], [("late-revision", "50"), ("over-budget", "10")])
        self.assertEqual((row["revision"], row["ceiling"], row["first"]["ceiling"], row["remaining"]), ("2", "40", "100", "-10"))

    def test_a_payment_to_the_officer_who_answers_for_it_is_asked_about(self):
        books = Desk(5000)

        def pay(name, hour, party, amount, work="survey", way="asset:cash place=treasury > expense:labor"):
            books.add(name, hour, "spend", f"place=quarry purpose={work} party={party}", f"cr {amount} {way}")

        pay("last-week", 20, "pilot-2", 900)
        books.add("toil", 30, "work", "place=quarry purpose=survey actor=pilot-2", f"ms {5 * HOURS} time:available > time:work")
        books.add("north-toil", 31, "work", "place=quarry purpose=north actor=pilot-2", f"ms {1 * HOURS} time:available > time:travel")
        books.add("helper", 31, "work", "place=quarry purpose=survey actor=pilot-3", f"ms {7 * HOURS} time:available > time:work")
        pay("wage", 32, "pilot-2", 700)
        pay("helper-wage", 32, "pilot-3", 650)
        pay("north-wage", 33, "pilot-2", 200, "north")
        pay("bill", 34, "pilot-2", 300, "survey", "liability:payable lot=bill-1 party=pilot-2 > expense:labor")
        pay("bill-paid", 40, "pilot-2", 300, "survey", "asset:cash place=treasury > liability:payable lot=bill-1 party=pilot-2")
        pay("sold-to-them", 41, "pilot-2", 80, "survey", "revenue:service > asset:cash place=treasury")
        pay("loan-back", 42, "pilot-2", 60, "survey", "asset:lent lot=loan-1 party=pilot-2 > asset:cash place=treasury")
        pay("south-wage", 43, "pilot-2", 40, "south")
        pay("next-officer", 60, "pilot-2", 500)
        pay("nobody", 61, "pilot-2", 70, "store")
        officers = [(0, None, "active", 9000, "pilot-2"), (48, None, "active", 9000, "pilot-4")]
        rules = policy([purpose("survey", None, "explore", revisions=officers), purpose("north", "survey", "explore"), purpose("south", "survey", "explore", revisions=[(0, None, "active", 100, "pilot-3")]),
            purpose("store", None, "support")], start=24, parties=[("pilot-2", "member"), ("pilot-3", "member")])
        row, found = self.reviewed(books, rules, "survey")
        self.assertEqual(row["toOfficer"], [{"officer": "pilot-2", "amount": "1200", "timeMs": str(6 * HOURS), "perHour": "200", "count": "3", "entries": ["wage", "north-wage", "bill-paid"]}])
        self.assertEqual([one for one in found if one[0] == "officer-paid"], [("officer-paid", "1200", ["wage", "north-wage", "bill-paid"])])
        self.assertEqual(row["exceptions"], [])
        self.assertEqual(self.reviewed(books, rules, "south")[0]["toOfficer"], [])

    def test_a_closed_purpose_with_a_debt_and_a_closed_parent(self):
        books = Desk()
        books.add("bill", 5, "spend", "place=aurora purpose=store party=vega", "cr 30 liability:payable lot=bill-1 > expense:upkeep")
        rules = policy([purpose("all", None, "support", "project", revisions=[(0, None, "active", 100), (10, None, "closed", 100)]),
            purpose("store", "all", "support", "project", revisions=[(0, None, "active", 100)])])
        self.assertEqual([(gone["kind"], gone["amount"]) for gone in self.reviewed(books, rules, "all")[0]["exceptions"]], [("closed-with-duties", "30")])
        self.assertEqual([gone["kind"] for gone in self.reviewed(books, rules)[0]["exceptions"]], ["closed-parent"])


class Sizes(Case):
    LIMITS = ("--edges", "--origins", "--ends", "--rows", "--findings", "--refs", "--apart")

    def test_what_a_limit_cuts_stands_in_an_exact_rest(self):
        full = story("leaks", "--all", "--apart", "all")
        for most in ("1", "2", "3", "7", "20"):
            page = audit(story("leaks", *(word for limit in self.LIMITS for word in (limit, most))))
            shown, rest = amounts(page["edges"], "unit"), amounts(page["detail"]["edges"]["rest"], "unit")
            self.assertEqual({unit: shown.get(unit, 0) + rest.get(unit, 0) for unit in {*shown, *rest}}, amounts(full["edges"], "unit"))
            self.assertLessEqual(max(len(page["edges"]), len(page["findings"])), int(most))
            self.assertEqual((page["detail"]["findings"], page["detail"]["refs"]), (str(len(full["findings"])), most))
            self.assertEqual(amounts(page["origins"], "unit"), amounts(full["origins"], "unit"))
            self.assertLessEqual(max(len(row["entries"]) for row in page["edges"] + page["origins"] + page["ends"] + page["findings"]), int(most))
            for key in ("sources", "ends"):
                self.assertEqual(amounts(page[key], "unit", *(("end",) if key == "ends" else ("nature",))), amounts(full[key], "unit", *(("end",) if key == "ends" else ("nature",))))
            for small, large in zip(page["purposes"], full["purposes"]):
                self.assertEqual([small[key] for key in ("id", "result", "verdict", "because", "holds", "fullMs", "whole")], [large[key] for key in ("id", "result", "verdict", "because", "holds", "fullMs", "whole")])
                for side in ("in", "lost", "back", "into", "full", "unpriced"):
                    self.assertLessEqual(len([row for row in small[side] if row.get("nature") != "rest"]), int(most), (small["id"], side))

    def crowd(self, orders):
        books = Desk(1000)
        for number in range(30):
            books.buy(f"buy-{number:02}", 1, f"part-{number:02}", 1, number + 1)
            books.sell(f"sell-{number:02}", 2, f"part-{number:02}", 1, number + 1, 2 * number + 2)
            books.add(f"trip-{number:02}", 2 + number, "work", f"place=aurora purpose=order-{number:02} actor=pilot-1", f"ms {1000 + number} time:available > time:travel")
        return self.files(books, policy([purpose("store", None, "earn"), *(purpose(f"order-{number:02}", None, "move") for number in range(orders - 1))]))

    def test_many_purposes_share_the_room_and_every_list_ends_in_an_exact_rest(self):
        for orders, options, most in ((100, (), 20), (125, (), 16), (250, (), 8), (900, (), 5), (900, ("--rows", "12"), 12), (900, ("--rows", "all"), 30)):
            page = audit(json.loads(answer(*self.crowd(orders), *options)))
            self.assertEqual((page["detail"]["rows"], page["detail"]["ends"], page["detail"]["apart"]), ("all" if options[1:] == ("all",) else str(most), "10", "1000"), orders)
            [store], [pilot] = of(page["purposes"], id="store"), page["pilots"]
            for rows, whole in ((of(store["in"], unit="cr"), 465), (of(store["back"], unit="cr"), 930), (pilot["purposes"], sum(range(1000, 1030)))):
                self.assertEqual((len(rows), sum(int(row["amount"]) for row in rows)), (most, whole), orders)
                self.assertEqual([int(row["merged"]) for row in rows if "merged" in row], [31 - most] if most < 30 else [], orders)
            self.assertEqual([len(cut["rows"]) for cut in page["cuts"] if cut["by"] == "item"], [{12: 12, 30: 31}.get(most, 20)], orders)

    def test_a_merged_count_is_the_number_of_entries(self):
        for row in story("leaks", "--refs", "1")["ends"]:
            [same] = of(story("leaks", "--all")["ends"], unit=row["unit"], end=row["end"], line=row["line"])
            self.assertEqual((row["amount"], row["count"], len(row["entries"])), (same["amount"], str(len(same["entries"])), 1))


def objects(value, *way):
    if isinstance(value, dict):
        yield way, value
    for key, part in value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ():
        yield from objects(part, *way, key)


def lean(page, way):
    kept = {key: [] if isinstance(value, list) else value for key, value in page.items()}
    if len(way) > 1 and isinstance(page[way[0]], list):
        return {**kept, way[0]: [page[way[0]][way[1]]]}, (way[0], 0, *way[2:])
    return kept, way


def changed(page, way, change):
    page = json.loads(json.dumps(page))
    spot = page
    for step in way:
        spot = spot[step]
    change(spot)
    return page


class Schema(Case):
    FREE = ("merged", "recovered", "native", "timeMs", "breakEven", "forUse", "rest")

    def stored(self):
        for path in sorted(STORIES.glob("*.json")):
            page = json.loads(path.read_text())
            if page["format"] != "gaiap-policy/1":
                yield page

    def test_the_schema_is_one(self):
        Draft202012Validator.check_schema(FITS.schema)

    def test_stored_reports_fit(self):
        for page in self.stored():
            FITS.validate(page)

    def test_random_reports_fit_at_any_size(self):
        for seed in range(810, 822):
            with self.subTest(seed):
                journal, rules = book(seed)
                files = self.files(journal, rules)
                full = json.loads(answer(*files, "--all"))
                asked = [("--trace", edge["entries"][0]) for edge in full["edges"][::7]] + [("--origin", row["id"]) for row in full["origins"][:1]] + [("--end", "lost"), ("--purpose", full["purposes"][0]["id"])]
                for page in (full, *(json.loads(answer(*files, *options)) for options in (("--rows", "2", "--edges", "9", "--ends", "2", "--findings", "4", "--apart", "3"), *asked))):
                    FITS.validate(page)
                period = lambda start, stop: {**rules, "period": {"fromMs": str(start * HOURS), "toMs": str(stop * HOURS), "knownByMs": str(200 * HOURS)}}
                FITS.validate(json.loads(answer("--compare", *(self.write("page.json", answer(*self.files(journal, period(*span)), "--rows", "3")) for span in ((0, 40), (40, 100))))))

    def test_a_field_too_many_or_too_few_is_refused(self):
        seen = set()
        for page in self.stored():
            for way, found in objects(page):
                kind = (page["format"], *("*" if isinstance(step, int) else step for step in way), found.get("kind") if way[:1] == ("findings",) else None, *sorted(found))
                if kind in seen or way[-1:] in (("basis",), ("time",), ("asked",)):
                    continue
                seen.add(kind)
                small, spot = lean(page, way)
                FITS.validate(small)
                self.assertFalse(FITS.is_valid(changed(small, spot, lambda row: row.update(extra="forbidden"))), way)
                for key in found:
                    if key not in self.FREE and (key, "rest") not in found.items():
                        self.assertFalse(FITS.is_valid(changed(small, spot, lambda row: row.pop(key))), (*way, key))
        self.assertGreater(len(seen), 120)


class Docs(Case):
    PAGES = [(ROOT / "docs" / name).read_text() for name in ("formats.md", "flows.md")]

    @classmethod
    def table(cls, header):
        [text] = re.findall(rf"^{re.escape(header)}.*?\n\n", cls.PAGES[1], re.M | re.S)
        return [[cell.strip() for cell in line.strip("|").split("|")] for line in text.strip().splitlines()[2:]]

    @staticmethod
    def last(cell):
        return int(re.search(r"−?\d+(?= less$|$)", cell)[0].replace("−", "-"))

    def published(self):
        blocks = [json.loads(text) for text in re.findall(r"```json\n(.*?)\n```", self.PAGES[0], re.S)]
        return {block.get("format") or block.get("kind"): block for block in blocks}

    def test_the_published_example_is_what_the_program_prints(self):
        shown = self.published()
        journal = Journal()
        journal.add("e1", 0, "open", "place=aurora", """
            cr 10000 equity:opening > asset:cash place=treasury
            cr 10000 equity:opening > asset:stock item=water
            item:water 10 in:opening > held:free""")
        journal.rows.append(shown["gaiap-ledger/2"])
        journal.add("e43", 1, "work", "place=aurora purpose=guest-water actor=pilot-3", "ms 3600000 time:available > time:work")
        journal.add("e44", 1, "achieve", "place=aurora purpose=guest-water actor=pilot-3", "metric:guests 4 outcome:measured > outcome:achieved")
        example, page = shown["gaiap-flows/1"], self.flows(journal, shown["gaiap-policy/1"])
        self.assertEqual(set(example), set(page))
        for key, value in example.items():
            rows = [row for row in page[key] if row in value] if isinstance(value, list) else page[key]
            self.assertEqual(rows, value, key)

    def test_the_published_finding_is_one_of_the_leaks(self):
        self.assertIn(self.published()["route-loss"], story("leaks")["findings"])

    def test_every_word_and_field_of_a_report_is_explained(self):
        def walk(value, words, fields):
            if isinstance(value, dict):
                words |= {word for word in value.get("enum", []) if isinstance(word, str)} | ({value["const"]} if isinstance(value.get("const"), str) else set())
                fields |= set(value["properties"]) if isinstance(value.get("properties"), dict) else set()
            for part in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
                walk(part, words, fields)
            return words, fields

        words, fields = walk(FITS.schema, set(), set())
        joined = "\n".join(self.PAGES)
        named = set(re.findall(r"`([^`\n]+)`|\"([^\"\n]+)\"|^#+ ([a-z]\S+)$", joined, re.M))
        self.assertEqual(sorted({part for word in words | fields for part in word.split()} - {name for names in named for name in names}), [])

    def test_every_option_is_explained(self):
        for option in (*Sizes.LIMITS, "--all", "--trace", "--origin", "--end", "--purpose", "--compare", "--statement"):
            self.assertRegex(self.PAGES[1], rf"`(gaiap flows )?{option}[ `]", option)

    def test_the_steps_between_two_weeks_are_those_of_the_file(self):
        steps = re.findall(r"^\| `([a-z:-]+)` \| ([+−][\d,.]+) \| [\d,.]+ \|", self.PAGES[1], re.M)
        change = json.loads((STORIES / "weeks.change.json").read_text())["result"]["parts"]
        hundredths = {part: int(Decimal(amount.replace(",", "").replace("−", "-")) * 100) for part, amount in steps}
        self.assertEqual(hundredths, {part["part"]: int(part["amount"]) for part in change})

    def test_every_sum_in_the_pages_is_right(self):
        number, sums = r"\d[\d,.]*", []
        value = lambda text: Decimal(text.replace(",", "").replace("−", "-").rstrip("."))
        for page in self.PAGES:
            for terms, total in re.findall(rf"(?<![\w.,])({number}(?: [+−×] {number})+) = (?:<b>|\*\*)?([+−]?{number})", page):
                worked, sign, product = Decimal(0), 1, Decimal(1)
                for mark, part in re.findall(rf"(?:([+−×]) )?({number})", terms):
                    if mark in ("+", "−"):
                        worked, sign, product = worked + sign * product, -1 if mark == "−" else 1, Decimal(1)
                    product *= value(part)
                sums.append((terms, worked + sign * product, value(total)))
        self.assertEqual([row for row in sums if row[1] != row[2]], [])
        self.assertGreater(len(sums), 30)

    def test_the_tables_beside_a_verdict_are_what_the_program_says(self):
        lens = self.purpose(story("leaks"), "lens-shop")
        result, forgone = int(lens["result"]) // 100, sum(int(row["amount"]) for row in lens["forgone"]) // 100
        self.assertEqual([self.last(row[1]) for row in self.table("| | Cr |")], [result, forgone, result - forgone])
        books = Store(1000, ("water", 4, 45, "aurora"))
        books.sell("sold", 24, "water", 4, 45, 60, "purpose=shop party=guest")
        books.add("rent", 48, "spend", "place=aurora", "cr 25 asset:cash place=treasury > expense:upkeep purpose=shop\ncr 75 asset:cash place=treasury > expense:upkeep purpose=station")
        page = self.flows(books, policy([purpose("home", None, "support"), purpose("shop", "home", "earn"), purpose("station", "home", "support")]))
        shop = self.purpose(page, "shop")
        result, shared = int(shop["result"]), int(shop["shared"]["amount"])
        self.assertEqual(([self.last(row[1]) for row in self.table("| | Shop, cr |")], shop["verdict"], self.purpose(page, "home")["whole"]["shared"]), ([result, shared, result + shared], "costs", "0"))

    def test_the_table_of_one_receipt_for_two_entries_is_what_the_program_says(self):
        [table] = re.findall(r"^\| Second entry with the same receipt .*?\n\n", self.PAGES[1], re.M | re.S)
        worked = lambda text: [int(part.replace("−", "-")) for part in re.fullmatch(r"(\d+) − (\d+) = (−?\d+)", text.strip()).groups()]
        shown = [[worked(part) for part in line.strip("|").split("|")[1:]] for line in table.strip().splitlines()[2:]]
        self.assertTrue(all(first - less == left for row in shown for first, less, left in row))
        later = {"hour": 11}
        for change, row in ((later, shown[0]), ({**later, "purpose": "south"}, shown[1]), *(({**later, name: value}, shown[2]) for name, value in (("actor", "pilot-2"), ("party", "guest"), ("place", "borealis")))):
            page = self.flows(*berths({}, change, upkeep={"north": 20, "south": 20}))
            rows = [self.purpose(page, name) for name in ("north", "south", "station")]
            self.assertEqual([int(amount) for row in rows for amount in ((row["whole"] or row)["result"], row["range"]["low"])], [left for _, _, left in row], change)

    def test_the_table_of_a_claim_that_is_lost_once_is_what_the_program_says(self):
        [table] = re.findall(r"^\| What became of the 200 cr .*?\n\n", self.PAGES[1], re.M | re.S)
        number = lambda text: int(Decimal(re.search(r"−?[\d,.]+$", text.strip())[0].replace("−", "-")) * 100)
        shown = [(number(result), number(worst), dict(re.findall(r"`([a-z-]+)` (−?\d+)", gaps))) for _, result, worst, gaps in (line.strip("|").split("|") for line in table.strip().splitlines()[2:])]
        doubted, gone = "cr {} asset:allowance lot=bill-1 > expense:credit estimated", "cr 20000 asset:receivable lot=bill-1 > expense:credit agreed"
        paid = "cr 20000 asset:receivable lot=bill-1 > asset:cash place=treasury"
        made = (bill(other=0), bill(other=0, stop=24 * 9), bill(("doubted", 5, "trade", doubted.format(15000)), other=0), bill(("gone", 5, "trade", gone), other=0),
            bill(("paid", 96, "trade", paid), other=0, stop=48, known=120, bid=1500))
        rows = [self.purpose(self.flows(*one), "trade") for one in made]
        self.assertEqual([(int(row["result"]), int(row["range"]["low"]), {gap["what"]: str(int(gap["low"]) // 100).replace("-", "−") for gap in row["range"]["gaps"]}) for row in rows], shown)


class Refusals(Case):
    def refused(self, *options, books=None, rules=None):
        done = run(*(self.files(books, rules) if books else (STORIES / "leaks.ndjson", STORIES / "leaks.policy.json")), *options)
        self.assertNotEqual(done.returncode, 0, options)
        self.assertEqual(done.stdout, "")
        return done.stderr

    def test_a_question_it_cannot_answer_is_refused_by_name(self):
        for options, words in ((("--what", "7"), "Unknown option --what"), (("--edges", "0"), "positive count or all, not 0"), (("--rows", "-1"), "not -1"), (("--refs", "07"), "not 07"),
                (("--ends",), "--ends needs a value"), (("--trace", "nobody"), "No entry nobody"), (("--trace", "timeless"), "timeless"), (("--origin", "cr,bought"), "No origin cr,bought"),
                (("--end", "gone"), "Unknown end gone"), (("--purpose", "nobody"), "No purpose nobody"), (("--end", "settled"), "common purse"), (("--origin", "cr,rest,,,,,"), "many origins in one row"), (("--trace", "raid", "--end", "lost"), "Ask for one entry"), (("extra.json",), "Usage")):
            self.assertIn(words, self.refused(*options))

    def test_books_of_somebody_else_are_refused(self):
        books = Desk()
        self.assertIn("The journal is about lantern, the policy about vega", self.refused(books=books, rules={**RULES, "entity": "vega"}))
        self.assertIn("No purpose", self.refused("--purpose", "store-2", books=books, rules=RULES))

    def test_a_purpose_below_itself_is_refused(self):
        self.refused(books=Desk(), rules=policy([purpose("a", "b", "earn"), purpose("b", "a", "earn")]))
        self.refused(books=Desk(), rules=policy([purpose("a", "missing", "earn")]))


class Tampered(Case):
    def against(self, first, second):
        done = run("--compare", self.write("first.json", json.dumps(first)), self.write("second.json", json.dumps(second)))
        return done.stderr if done.returncode else done.stdout

    def test_reports_that_do_not_belong_together_are_refused(self):
        one, two = story("week-1"), story("week-2")
        self.assertIn("older than the first", self.against(two, one))
        self.assertIn("knows less than the first", self.against(story("week-1-again"), one))
        self.assertIn("share time", self.against(one, {**two, "period": {**two["period"], "fromMs": "1"}}))
        for key in ("entity", "source", "epoch", "pools"):
            self.assertIn(f"differ in {key}", self.against(one, {**two, key: "other"}))
        for page in (story("fuel", "--trace", "fuel-day-2"), {"format": "gaiap-policy/1"}):
            self.assertIn("The first report: Expected a gaiap-flows/1", self.against(page, two))

    def test_a_report_with_a_changed_number_is_refused(self):
        one = story("week-1")
        for path, value, words in (
                (("purposes", 0, "result"), "936001", "its lines give 936000, not its result 936001"), (("purposes", 0, "back", 0, "amount"), "1", "do not add up"),
                (("purposes", 0, "result"), "007", "canonical"), (("purposes", 0, "result"), 936000, "decimal string"), (("purposes", 1), story("week-2")["purposes"][0], "listed twice")):
            page = json.loads(json.dumps(story("week-2")))
            *way, last = path
            spot = page
            for step in way:
                spot = spot[step]
            spot[last] = value
            self.assertIn(words, self.against(one, page), path)


def trust(rules, seed):
    for row in rules["parties"] if seed % 2 else ():
        row["kind"] = "independent"


class RandomOrders(Case):
    def test_random_loans_and_new_names_keep_their_age(self):
        older = 0
        for seed in range(900, 960):
            with self.subTest(seed):
                journal, rules = book(seed, 50, DEBTS)
                page = self.flows(journal, rules, "--all")
                first = {}
                for row in reversed(journal.rows):
                    for move in row["moves"]:
                        first[move["to"].get("lot") or row["at"].get("lot"), move["to"]["account"]] = int(row["effectiveMs"] or 0)
                older += sum(int(row["sinceMs"]) < first[row["lot"], "asset:lent"] for one in page["purposes"] for row in one["waiting"] if row["what"] == "loans" and row["side"] == "owed-to-us")
        self.assertGreater(older, 9)

    def test_an_order_reads_the_same_in_a_report_over_all_its_time(self):
        seen = Counter()
        sums = ("back", "used", "lost", "unexplained", "result", "ownMs", "idleMs", "operator", "unpriced")
        later = lambda row, keys: {key: str(int(value) + HOURS) if key in keys and value is not None else value for key, value in row.items()}
        for seed in range(2000, 2440):
            journal, rules = book(seed, only=(None, TRADES)[seed % 2])
            if rules["period"]["fromMs"] == "0":
                continue
            trust(rules, seed)
            with self.subTest(seed):
                journal.rows, rules["places"] = [nobody(later(row, ("effectiveMs", "observedMs", "admittedMs"))) for row in journal.rows], []
                period = later(rules["period"], rules["period"])
                short, whole = (json.loads(answer(*self.files(journal, {**rules, "period": {**period, "fromMs": start}}), "--all")) for start in (period["fromMs"], "0"))
                ever = {row["id"]: row for row in whole["purposes"]}
                sides = [side["account"] for row in journal.rows if row["effectiveMs"] is None for move in row["moves"] for side in (move["from"], move["to"])]
                apart = ("late-receipts", *["no-time"] * any(name.startswith(("asset:stock", "asset:wip", "held:")) for name in sides))
                for row in [row for row in short["purposes"] if row["toDate"]]:
                    other = ever[row["id"]]
                    same = sums if other["whole"] else ("result", "ownMs")
                    self.assertEqual([row["toDate"][key] for key in same], [(other["whole"] or other)[key] for key in same], row["id"])
                    asked = of(row["toDate"]["range"]["gaps"], what="late-receipts")
                    self.assertEqual(asked, of(row["range"]["gaps"], what="late-receipts"), row["id"])
                    self.assertEqual(without(row["toDate"]["range"], *apart), without(other["range"], *apart), row["id"])
                    seen["late"] += len(asked)
                    if row["verdict"] != "quiet" and not {row["because"], *apart} & {gap["what"] for one in (row, other) for gap in one["range"]["gaps"]}:
                        seen[row["verdict"]] += 1
                        self.assertEqual((row["verdict"], row["because"]), (other["verdict"], other["because"]), row["id"])
        self.assertGreater(min(seen[word] for word in ("pays", "costs", "feeds", "unfinished", "unknown", "late")), 3, seen)

    def test_random_losses_and_open_entries_agree_with_the_second_calculation(self):
        told = Counter()
        for seed in range(3000, 3170):
            with self.subTest(seed):
                journal, rules = book(seed, only=HARMS)
                trust(rules, seed)
                told.update(what for (_, _, what), ends in self.compared(journal, rules)["again"].items() if ends != UNSAID)
        self.assertGreater(min(told[what] for what in AGAIN), 20, told)

    def test_random_bids_agree_with_the_second_calculation(self):
        seen = Counter()
        for seed in range(3170, 3290):
            with self.subTest(seed):
                journal, rules = book(seed, only=(None, HARMS)[seed % 2])
                wanted(seed, rules)
                page = self.flows(journal, rules)
                seen["books"] += any(row["forgone"] for row in page["purposes"])
                seen["of-others"] += any(line["purpose"] != row["id"] for row in page["purposes"] for line in row["forgone"])
                seen.update(row["kind"] for row in page["findings"])
        self.assertGreater(min(seen[what] for what in ("books", "of-others", "better-as-it-was", "dear-fetch")), 2, seen)

    def test_random_watches_agree_with_the_second_calculation(self):
        seen = Counter()
        for seed in range(3420, 3500):
            with self.subTest(seed):
                journal, rules = book(seed, only=(None, HARMS)[seed % 2])
                guarded(seed, journal, rules)
                for row in self.flows(journal, rules)["purposes"]:
                    watch = row["watch"]
                    turns = [turn for turn in (watch["before"], watch["now"]) if turn] if watch else []
                    seen.update({"everywhere": bool(watch) and not watch["places"], "somewhere": bool(watch and watch["places"]), "before": len(turns) == 2, "ring": bool(watch) and "ring" in watch["places"],
                        "lost": any(turn["lost"] != "0" for turn in turns), "unpriced": any(turn["unpriced"] for turn in turns), "placeless": any(turn["placeless"] != "0" for turn in turns)})
                    for stake in (turn["stake"] for turn in turns if turn["stake"]):
                        seen.update({"asked": stake["carried"] != stake["amount"], "mixed": stake["carried"] not in ("0", stake["amount"]), "bare": bool(stake["unpriced"]), "all-asked": stake["amount"] != "0" == stake["carried"]})
        self.assertGreater(min(seen[word] for word in ("everywhere", "somewhere", "before", "ring", "lost", "unpriced", "placeless", "asked", "mixed", "bare")), 3, seen)


class RandomShares(Case):
    def test_random_divided_costs_agree_with_the_second_calculation(self):
        seen = Counter()
        for seed in range(3300, 3410):
            with self.subTest(seed):
                page = self.flows(*book(seed, only=SHARES))
                for row in page["purposes"]:
                    own = int(row["shared"]["amount"])
                    whole = int(row["whole"]["shared"]) if row["whole"] else own
                    seen.update({"own": own > 0, "parts": whole > own, "inside": whole < own, "before": bool(row["toDate"]) and int(row["toDate"]["shared"]) != whole})
                seen["asked"] += sum("shared" in row for row in of(page["findings"], kind="losing"))
        self.assertGreater(min(seen[word] for word in ("own", "parts", "inside", "before", "asked")), 2, seen)


class Random(Case):
    def test_random_books_agree_with_the_second_calculation(self):
        for seed in range(140):
            with self.subTest(seed):
                self.flows(*book(seed), "--edges", "9", "--origins", "4", "--ends", "3", "--rows", "4", "--findings", "5", "--apart", "6")

    def counts(self, page, at=""):
        if isinstance(page, dict):
            return ([(at, page["count"])] if {"count", "entries"} <= page.keys() else []) + [found for key, part in page.items() for found in self.counts(part, f"{at}.{key}")]
        return [found for part in page for found in self.counts(part, at)] if isinstance(page, list) else []

    def test_a_count_is_the_same_however_many_entries_are_listed(self):
        found = 0
        for seed in range(1000, 1020):
            with self.subTest(seed):
                files = self.files(*book(seed, 150))
                few, every = (self.counts(json.loads(answer(*files, "--refs", refs))) for refs in ("1", "all"))
                self.assertEqual(few, every)
                found += len(every)
        self.assertGreater(found, 2000)

    def test_the_order_in_which_names_come_up_changes_nothing(self):
        for seed in range(960, 1000):
            with self.subTest(seed):
                journal, rules = book(seed, only=(None, DEBTS, HARMS)[seed % 3])
                names = [named(journal, 5000, random.Random(turn)) for turn in range(2)]
                self.assertEqual(len({answer(*self.files(one, rules), "--apart", "8") for one in names}), 1)

    def test_what_is_followed_in_random_books_is_what_the_report_says(self):
        for seed in range(500, 520):
            with self.subTest(seed):
                journal, rules = book(seed)
                files = self.files(journal, rules)
                wide = ("--all", "--apart", ("all", "5")[seed % 2])
                full = json.loads(answer(*files, *wide))
                self.origins_followed(full, seed, lambda *asked: json.loads(answer(*files, *wide, *asked)))

    def origins_followed(self, full, seed, follow):
        keys = ("unit", "end", "line", "word", "item", "place", "lot", "purpose")
        for row in [row for row in full["origins"] if "merged" not in row][seed % 5::9]:
            page = follow("--origin", row["id"])
            self.assertEqual(settled(amounts(page["forward"]["ends"], *keys)), settled(amounts([{"unit": row["unit"], **end} for end in row["ends"]], *keys)), row["id"])
        ended = lambda takes: settled({row["id"]: sum(int(one["amount"]) for one in row["ends"] if takes(row, one)) for row in full["origins"]})
        for end in sorted({one["end"] for row in full["origins"] for one in row["ends"]}):
            page = follow("--end", end)
            self.assertEqual(amounts(page["backward"]["origins"], "id"), ended(lambda row, one: one["end"] == end), end)
            self.assertEqual(of(page["checks"], holds=False), [], end)
        named = {name for row in full["edges"] for name in row["entries"]}
        for name in sorted(named)[seed % 7::11]:
            self.assertEqual(of(follow("--trace", name)["checks"], holds=False), [], name)
        for purpose in full["purposes"]:
            name = purpose["id"]
            if name == "unassigned":
                continue
            page = follow("--purpose", name)
            self.assertEqual(of(page["checks"], holds=False), [], name)
            self.assertEqual(settled(amounts(of(page["forward"]["ends"], unit="cr"), *keys)), settled(amounts([{"unit": "cr", **end} for end in purpose["spent"]["ends"]], *keys)), name)
            self.assertEqual(amounts(page["backward"]["origins"], "id"), ended(lambda row, one: one["purpose"] == name and one["end"] not in ("held", "overdrawn", "returned")), name)
            self.assertEqual(amounts(follow("--end", "sold", "--purpose", name)["backward"]["origins"], "id"), ended(lambda row, one: one["end"] == "sold" and one["purpose"] == name), name)
            held = amounts([row for row in follow("--end", "held", "--purpose", name)["backward"]["origins"] if "merged" not in row], "id")
            self.assertEqual(held, ended(lambda row, one: "merged" not in row and one["end"] == "held" and row["origin"]["purpose"] == name), name)

    def told(self, page, by):
        out = {}
        for row in page["purposes"]:
            for side in ("back", "in", "lost", "unexplained"):
                for line in row[side]:
                    key = (row["id"], side, line["nature"], line["unit"], line.get("word") if line["unit"] == "cr" else None, line.get("item"))
                    out[key] = out.get(key, 0) + int(line["amount"])
            for line in row["made"]:
                out[row["id"], "made", line["nature"], line["unit"]] = tuple(int(line[key]) for key in ("amount", "cost", "timeMs"))
        for cut in page["cuts"]:
            for row in cut["rows"]:
                out[cut["by"], row["id"]] = int(row["result"])
        return out

    def test_what_a_cut_report_hides_is_unknown_and_never_zero(self):
        hidden = 0
        for seed in range(740, 765):
            with self.subTest(seed):
                journal, rules = book(seed, weeks=False)
                period = lambda start, stop: {**rules, "period": {"fromMs": str(start * HOURS), "toMs": str(stop * HOURS), "knownByMs": str(200 * HOURS)}}
                files = [self.files(journal, period(start, stop)) for start, stop in ((0, 40), (40, 100))]
                whole = [self.told(json.loads(answer(*pair, "--rows", "all")), None) for pair in files]
                page = json.loads(answer("--compare", *(self.write("page.json", answer(*pair, "--rows", "2", "--findings", "3")) for pair in files)))
                self.assertEqual(of(page["checks"], holds=False), [])
                said = [((row["id"], line["side"], line["line"], "cr", line["word"], line["item"]), line["before"], line["after"], 0) for row in page["purposes"] for line in row["lines"]]
                said += [((row["id"], line["side"], line["nature"], line["unit"], None, line["item"]), line["before"], line["after"], 0) for row in page["purposes"] for line in row["native"]]
                said += [((row["id"], "made", line["nature"], line["unit"]), line["before"], line["after"], (0, 0, 0)) for row in page["purposes"] for line in row["made"]]
                said += [((cut["by"], row["id"]), row["before"], row["after"], 0) for cut in page["cuts"] for row in cut["rows"]]
                for key, *amounts, none in said:
                    if "rest" in key:
                        continue
                    for at, amount in enumerate(amounts):
                        if amount is None:
                            hidden += 1
                            continue
                        amount = tuple(int(amount[name]) for name in ("amount", "cost", "timeMs")) if isinstance(amount, dict) else int(amount)
                        self.assertEqual(amount, whole[at].get(key, none), (key, at))
        self.assertGreater(hidden, 50)

    def test_a_question_is_new_or_gone_only_if_the_other_report_would_have_shown_it(self):
        said = Counter()
        keys = ("kind", "purpose", "place", "item", "lot", "party", "unit")
        for seed in range(770, 850):
            with self.subTest(seed):
                journal, rules = book(seed, weeks=False)
                period = lambda start, stop, least: {**rules, "materiality": least, "period": {"fromMs": str(start * HOURS), "toMs": str(stop * HOURS), "knownByMs": str(200 * HOURS)}}
                halves = ((0, 40), (40, 100))
                whole = [json.loads(answer(*self.files(journal, period(*half, "0")), "--findings", "all"))["findings"] for half in halves]
                known = [{(*(row[key] for key in keys), row.get("way")) for row in rows} for rows in whole]
                joined = {(row["kind"], row["unit"]) for rows in whole for row in rows if "rest" in row}
                page = json.loads(answer("--compare", *(self.write("page.json", answer(*self.files(journal, period(*half, "60")), "--findings", ("9", "40")[seed % 2])) for half in halves)))
                FITS.validate(page)
                for row in page["findings"]:
                    said[row["status"]] += 1
                    said["rest"] += "rest" in row
                    if "rest" in row or (row["kind"], row["unit"]) in joined:
                        continue
                    there = [(*(row[key] for key in keys), row["way"]) in rows for rows in known]
                    self.assertIn(there, {"new": [[False, True]], "gone": [[True, False]], "still": [[True, True]], "not-listed-before": [[False, True], [True, True]],
                        "not-listed-after": [[True, False], [True, True]]}[row["status"]], row)
        self.assertGreater(min(said.values()), 19, said)

    def test_two_halves_of_random_books_can_be_compared(self):
        for seed in range(700, 725):
            with self.subTest(seed):
                journal, rules = book(seed)
                period = lambda start, stop: {**rules, "period": {"fromMs": str(start * HOURS), "toMs": str(stop * HOURS), "knownByMs": str(200 * HOURS)}}
                pages = [json.loads(answer(*self.files(journal, period(start, stop)))) for start, stop in ((0, 40), (40, 100))]
                page = json.loads(answer("--compare", *(self.write("page.json", json.dumps(one)) for one in pages)))
                self.assertEqual(of(page["checks"], holds=False), [])
                results = [sum(int(row["result"]) for row in one["purposes"]) for one in pages]
                self.assertEqual([int(page["result"][key]) for key in ("before", "after", "change")], [*results, results[1] - results[0]])
                self.assertEqual(sum(int(part["amount"]) for part in page["result"]["parts"]), results[1] - results[0])


if __name__ == "__main__":
    BINARY = str(Path(sys.argv.pop(1)).resolve())
    unittest.main(verbosity=1)
