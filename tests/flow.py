"""Check gaiap flows with journals worked out by hand, random journals worked out twice, and leaks planted in one of two equal weeks."""

import json
import subprocess
import sys
import tempfile
import unittest
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORIES = ROOT / "examples" / "flow"
HOURS = 3_600_000
TESTS = str(Path(__file__).resolve().parent)
if TESTS not in sys.path:
    sys.path.insert(0, TESTS)

from flow_audit import Broken, audit
from flow_journals import Journal, policy, purpose
from flow_random import book
from flow_twin import Twin, differences

BINARY = None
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


def of(rows, **wanted):
    return [row for row in rows if all(row[key] == value for key, value in wanted.items())]


def amounts(rows, *keys, amount="amount"):
    sums = {}
    for row in rows:
        key = tuple(row[name] for name in keys)
        sums[key[0] if len(keys) == 1 else key] = sums.get(key[0] if len(keys) == 1 else key, 0) + int(row[amount])
    return sums


class Case(unittest.TestCase):
    maxDiff = None

    def write(self, name, text):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder / name).write_text(text)
        return folder / name

    def files(self, journal, rules):
        return self.write("journal.ndjson", journal.text()), self.write("policy.json", json.dumps(rules))

    def flows(self, journal, rules, *options):
        files = self.files(journal, rules)
        full = json.loads(answer(*files, "--all", "--apart", "all"))
        self.assertEqual(differences(audit(full), Twin(journal.rows, rules).report()), [])
        return audit(json.loads(answer(*files, *options)))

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
        for name in ("plates", "fuel", "leaks"):
            self.assertEqual(answer(STORIES / f"{name}.ndjson", STORIES / f"{name}.policy.json"), (STORIES / f"{name}.flows.json").read_text(), name)
        asked = answer(STORIES / "fuel.ndjson", STORIES / "fuel.policy.json", "--trace", "fuel-day-2")
        self.assertEqual(asked, (STORIES / "fuel.trace.json").read_text())
        first, second = (self.write(f"{week}.json", answer(STORIES / "weeks.ndjson", STORIES / f"{week}.policy.json")) for week in ("week-1", "week-2"))
        self.assertEqual(answer("--compare", first, second), (STORIES / "weeks.change.json").read_text())


class Chain(Case):
    def test_every_credit_of_the_chain_ends_once(self):
        page = story("plates")
        self.assertEqual(amounts(page["sources"], "unit"), amounts(page["ends"], "unit"))
        self.assertEqual(amounts(of(page["sources"], unit="cr"), "nature"), {"opening": 100000, "earned": 4500})
        self.assertEqual(amounts(of(page["ends"], unit="cr"), "end", "line"), {("held", "cash"): 100210, ("held", "stock"): 1200, ("sold", "cost-of-sales"): 2500,
            ("lost", "casualties"): 500, ("used", "fees"): 90})
        self.assertEqual(amounts(of(page["ends"], unit="item:plates"), "end"), {"sold": 25, "lost": 5, "held": 10})
        self.assertEqual(amounts(of(page["ends"], unit="item:ore"), "end"), {"made-into": 400})
        self.assertEqual(amounts(of(page["sources"], unit="ms"), "nature"), {"available": 8.5 * HOURS})

    def test_mined_ore_becomes_plates_and_the_plates_are_sold_lost_and_kept(self):
        page = story("plates")
        chain = {"cr,bought,stock,fuel,quarry,mine-ore,vega": (1375, 750, 275, 0), "cr,paid,work-in-progress:labor,,quarry,mine-ore,": (625, 250, 125, 0),
            "cr,paid,work-in-progress:fee,,foundry,make-plates,kestrel": (500, 200, 100, 0), "cr,paid,fees,,aurora,sell-plates,vega": (0, 0, 0, 90)}
        for key, wanted in chain.items():
            [row] = of(page["origins"], id=key)
            ends = amounts(row["ends"], "end")
            self.assertEqual(tuple(ends.get(end, 0) for end in WAYS), wanted, key)
        [fuel] = of(page["origins"], id="cr,bought,stock,fuel,quarry,mine-ore,vega")
        self.assertEqual(amounts(fuel["ends"], "end", "item"), {("sold", "plates"): 1375, ("held", "plates"): 550, ("held", "fuel"): 200, ("lost", "plates"): 275})
        self.assertEqual({end: row["entries"] for row in fuel["ends"] for end in [row["end"]] if end in ("sold", "lost")}, {"sold": ["sell"], "lost": ["raid"]})

    def test_each_stage_hands_on_its_cost_and_its_hours(self):
        page = story("plates")
        made = {name: [row for row in self.purpose(page, name)["made"] if row["nature"] != "bought"] for name in ("mine-ore", "make-plates")}
        self.assertEqual([(row["amount"], row["cost"]) for rows in made.values() for row in rows], [("400", "3000"), ("40", "4000")])
        self.assertEqual(made["make-plates"][0]["perUnit"], {"cost": "100", "timeMs": "630000"})
        into = {name: amounts(self.purpose(page, name)["into"], "nature") for name in ("mine-ore", "haul-ore", "make-plates")}
        self.assertEqual(into, {"mine-ore": {"fuel": 2000, "labor": 1000}, "haul-ore": {"fuel": 200}, "make-plates": {"goods": 3200, "fee": 800}})
        self.assertEqual(amounts(self.purpose(page, "haul-ore")["moved"], "unit"), {"item:ore": 400})
        sale = self.purpose(page, "sell-plates")
        self.assertEqual([sale[key] for key in ("result", "ownMs", "fullMs", "perHour")], ["1410", "5400000", "23400000", "217"])
        hours, tokens = (amounts(of(sale["full"], unit=unit), "purpose") for unit in ("ms", "tokens"))
        self.assertEqual(hours, {"mine-ore": 10800000, "haul-ore": 5400000, "make-plates": 2700000, "sell-plates": 4500000})
        self.assertEqual(tokens, {"mine-ore": 30000, "haul-ore": 15000, "make-plates": 7500, "sell-plates": 10000})
        self.assertEqual({name: self.judged(page, name)[0] for name in ("mine-ore", "haul-ore", "make-plates", "sell-plates", "plates")},
            {"mine-ore": "feeds", "haul-ore": "feeds", "make-plates": "feeds", "sell-plates": "pays", "plates": "pays"})
        self.assertEqual([self.purpose(page, "plates")["whole"][key] for key in ("purposes", "back", "used", "lost", "result", "capital")], ["5", "4500", "2590", "500", "1410", "1200"])

    def test_the_result_can_be_cut_four_ways(self):
        cuts = {cut["by"]: {row["id"]: int(row["result"]) for row in cut["rows"] if row["result"] != "0"} for cut in story("plates")["cuts"]}
        self.assertEqual(cuts, {"place": {"aurora": 1410}, "pilot": {"pilot-2": 1410}, "item": {"plates": 1500, None: -90}, "party": {"vega": 1910, None: -500}})

    def test_the_two_open_questions_are_asked(self):
        self.assertEqual(self.found(story("plates"), "place", "item"), [("still-stock", None, "cr", "1000", "aurora", "plates"), ("loss", "sell-plates", "cr", "500", "aurora", "plates")])


class Spending(Case):
    def test_the_fuel_bought_at_vega_on_day_two_ends_five_ways(self):
        page = story("fuel", "--trace", "fuel-day-2")
        ends = amounts(of(page["forward"]["ends"], unit="cr"), "end", "line", "item")
        self.assertEqual(ends, {("lost", "casualties", None): 2100, ("held", "work-in-progress", None): 630, ("sold", "cost-of-sales", "ore"): 630, ("held", "stock", "fuel"): 420,
            ("held", "stock", "ore"): 420})
        self.assertEqual(amounts(of(page["forward"]["ends"], unit="item:fuel"), "end", "purpose"), {("used", "far-run"): 150, ("used", "ore-run"): 75, ("held", None): 75})
        self.assertEqual({row["entries"][0] for row in page["forward"]["ends"] if row["end"] == "lost"}, {"run-lost"})
        self.assertEqual([row["id"] for row in page["backward"]["origins"]], ["cr,bought,stock,fuel,aurora,fuel-store,vega", "item:fuel,bought,free,fuel,aurora,fuel-store,vega"])

    def test_an_origin_an_end_and_a_purpose_can_be_followed_too(self):
        page = story("fuel", "--origin", "cr,bought,stock,fuel,aurora,fuel-store,kestrel")
        self.assertEqual(sorted(amounts(page["forward"]["ends"], "end", "item").items(), key=str), [(("held", "fuel"), 100), (("held", "ore"), 100), (("held", None), 150),
            (("lost", None), 500), (("sold", "ore"), 150)])
        lost = story("fuel", "--end", "lost")
        self.assertIsNone(lost["forward"])
        self.assertEqual(amounts(of(lost["backward"]["origins"], unit="cr"), "id"), {"cr,bought,stock,fuel,aurora,fuel-store,vega": 2100,
            "cr,bought,stock,fuel,aurora,fuel-store,kestrel": 500, "cr,opening,plant,hauler,aurora,,": 3000})
        run = story("fuel", "--purpose", "ore-run")
        self.assertEqual(amounts(of(run["backward"]["origins"], unit="cr"), "id"), {"cr,bought,stock,fuel,aurora,fuel-store,vega": 630, "cr,bought,stock,fuel,aurora,fuel-store,kestrel": 150})
        both = story("fuel", "--end", "sold", "--purpose", "ore-run")
        self.assertEqual(amounts(both["backward"]["origins"], "unit"), {"cr": 780, "item:ore": 30})

    def test_the_purposes_of_the_fuel_story(self):
        page = story("fuel")
        self.assertEqual({row["id"]: (row["verdict"], row["because"], row["result"]) for row in page["purposes"] if row["id"] != "unassigned"}, {
            "fuel-store": ("feeds", "goods-went-on", "0"), "ore-run": ("pays", "revenue-covers-cost", "1020"), "smelting": ("unfinished", "goal-not-reached", "0"),
            "far-run": ("unknown", "no-goal-set", "-5600")})
        self.assertEqual([self.purpose(page, name)["capital"] for name in ("fuel-store", "smelting")], ["1820", "0"])
        self.assertEqual(self.found(page, "lot", "item"), [("loss", "far-run", "cr", "3000", "ship-2", "hauler"), ("loss", "far-run", "cr", "2600", "run-2", None),
            ("unfinished-job", "smelting", "cr", "780", "smelt-1", None), ("still-stock", None, "cr", "520", None, "ore")])


class Weeks(Case):
    PARTS = {"guest-water": {"started": 30, "quantity": 2560, "place": 600, "price": 600, "cost": -240, "other:other-costs:rent": -50},
        "scrap-trade": {"stopped": -150}, "plate-trade": {"started": 300}}

    def compared(self, first, second):
        pages = [self.write(f"{name}.json", answer(STORIES / "weeks.ndjson", STORIES / f"{name}.policy.json")) for name in (first, second)]
        page = json.loads(answer("--compare", *pages))
        self.assertEqual(of(page["checks"], holds=False), [])
        return page

    def test_the_change_is_split_into_price_quantity_mix_and_new_work(self):
        page = self.compared("week-1", "week-2")
        self.assertEqual((page["relation"], [page["result"][key] for key in ("before", "after", "change")]), ("next", ["6010", "9660", "3650"]))
        self.assertEqual(amounts(page["result"]["parts"], "part"), {"started": 330, "stopped": -150, "quantity": 2621, "mix": -61, "place": 600, "price": 600, "cost": -240,
            "other:other-costs:rent": -50})
        for name, wanted in self.PARTS.items():
            [row] = of(page["purposes"], id=name)
            parts = amounts([part for line in row["lines"] for part in line["parts"]], "part")
            self.assertEqual({key: value for key, value in parts.items() if value}, wanted, name)
            self.assertEqual(int(row["result"]["change"]), sum(wanted.values()))
        self.assertEqual({row["id"]: row["status"] for row in page["purposes"] if row["id"] in self.PARTS}, {"guest-water": "continued", "scrap-trade": "stopped", "plate-trade": "started"})

    def test_the_change_is_cut_by_place_item_and_party(self):
        cuts = {cut["by"]: {row["id"]: (row["before"], row["after"]) for row in cut["rows"] if row["change"] != "0"} for cut in self.compared("week-1", "week-2")["cuts"]}
        self.assertEqual(cuts["place"], {"borealis": ("3150", "5400"), "aurora": ("2860", "3960"), "foundry": ("0", "300")})
        self.assertEqual(cuts["item"], {"water": ("6000", "9360"), "plates": ("0", "300"), "oxygen": ("160", "320"), "scrap": ("150", "0"), None: ("-300", "-350"), "ice": ("0", "30")})
        self.assertEqual(cuts["party"], {"guest": ("6310", "10010"), "kestrel": ("-300", "-350")})

    def test_a_late_bill_restates_the_first_week(self):
        page = self.compared("week-1", "week-1-again")
        self.assertEqual((page["relation"], page["result"]["change"]), ("restates", "-120"))
        [cash] = of(page["ends"], unit="cr", line="cash")
        self.assertEqual((cash["before"], cash["after"]), ("56010", "55890"))
        restated = self.compared("week-1", "week-2")["restated"]
        self.assertEqual([(row["line"], row["change"]) for row in restated if row["unit"] == "cr"], [("cash", "-120")])


class Leaks(Case):
    PLANTED = {
        ("loss", "border-run", "cr"): 4000, ("waste", "workshop", "cr"): 80, ("unexplained", None, "cr"): 300, ("unexplained", "guest-water", "cr"): 140,
        ("unexplained", None, "item:ore"): 5, ("idle-time", None, "ms"): 28 * HOURS, ("still-stock", None, "cr"): 2500, ("unfinished-job", "smelting", "cr"): 900,
        ("late-shipment", "crate-post", "cr"): 400, ("old-claim", "berth-service", "cr"): 1200, ("old-claim", "border-run", "cr"): 2500, ("overdue-debt", "station-upkeep", "cr"): 640,
        ("unproven-result", "guard-gate", "metric:watches"): 2, ("route-loss", "far-run", "cr"): 600, ("losing", "guest-berths", "cr"): 500, ("unpriced-input", "ice-sales", "cr"): 700,
        ("friend-price", "pal-trade", "cr"): 340, ("unknown-party", None, "cr"): 300, ("no-evidence", None, "cr"): 200, ("same-receipt", None, "cr"): 100, ("no-time", None, "cr"): 55,
        ("uncertain", None, "count"): 1, ("dear-make", "gear-shop", "cr"): 240, ("crossed-trades", None, "cr"): 200, ("no-result", "survey", "cr"): 450,
        ("goal-missed", "ferry", "cr"): 150, ("no-purpose", None, "cr"): 260, ("no-purpose", None, "ms"): 10 * HOURS, ("over-budget", "dock", "cr"): 600,
        ("over-allocated", "expansion", "cr"): 2000, ("after-close", "old-dock", "cr"): 120, ("while-paused", "outpost", "cr"): 75, ("without-authority", "new-wing", "cr"): 90,
        ("closed-with-duties", "old-lease", "cr"): 330}
    JUDGED = {
        "border-run": ("costs", "cost-exceeds-revenue", -1900), "berth-service": ("pays", "revenue-covers-cost", 1200), "guest-water": ("pays", "revenue-covers-cost", 1200),
        "far-run": ("costs", "cost-exceeds-revenue", -600), "guest-berths": ("costs", "cost-exceeds-revenue", -500), "ice-sales": ("unknown", "unpriced-input", 700),
        "panel-shop": ("pays", "revenue-covers-cost", 200), "gear-shop": ("pays", "revenue-covers-cost", 560), "pal-trade": ("unknown", "friend-price", 300),
        "scrap-sales": ("unknown", "unknown-party", 250), "tool-shop": ("unknown", "no-evidence", 140), "snack-bar": ("pays", "revenue-covers-cost", 120),
        "map-sales": ("quiet", "nothing-used", 0), "smelting": ("unfinished", "nothing-sold-yet", 0), "crate-post": ("unfinished", "nothing-sold-yet", 0),
        "trading": ("unknown", "unpriced-input", 1670), "station-upkeep": ("serves", "goal-reached", -640), "cold-store": ("serves", "goal-reached", 0),
        "workshop": ("serves", "goal-reached", -400), "ferry": ("costs", "goal-missed", -150), "home": ("serves", "goal-reached", -1190),
        "survey": ("unknown", "no-result-recorded", -450), "guard-gate": ("unknown", "result-not-proven", 0), "dock": ("serves", "goal-reached", 0),
        "expansion": ("unfinished", "goal-not-reached", -200), "wing-a": ("unfinished", "goal-not-reached", -100), "wing-b": ("unfinished", "goal-not-reached", -100),
        "old-dock": ("serves", "goal-reached", -120), "outpost": ("unfinished", "goal-not-reached", -75), "new-wing": ("unknown", "goal-set-late", -90),
        "old-lease": ("serves", "goal-reached", -330), "unassigned": ("unknown", "no-purpose-named", -260)}
    LOWS = {"ice-sales": None, "trading": None, "pal-trade": -40, "scrap-sales": -50, "tool-shop": 0, "snack-bar": 60, "guest-water": 1060, "home": -1245, "station-upkeep": -695,
        "unassigned": -560}

    def test_every_planted_leak_is_found_once_and_nothing_else(self):
        found = self.found(story("leaks"))
        self.assertEqual(len(found), len(self.PLANTED))
        self.assertEqual({row[:3]: int(row[3]) for row in found}, self.PLANTED)

    def test_every_leak_names_its_entries_its_share_and_a_question(self):
        for row in story("leaks")["findings"]:
            self.assertTrue(row["entries"] and row["asks"].endswith("?") and int(row["share"]["amount"]) >= int(row["amount"]), row)
        kinds = {row["kind"]: row for row in story("leaks")["findings"]}
        self.assertEqual([kinds["loss"][key] for key in ("cause", "recovered", "entries")], ["piracy", "1500", ["raid"]])
        self.assertEqual(kinds["unpriced-input"]["breakEven"], "14")
        self.assertEqual([kinds["friend-price"][key] for key in ("result", "withoutIt")], ["300", "-40"])
        self.assertEqual(kinds["unknown-party"]["parties"], [{"party": "drifter", "amount": "300", "count": "1"}])
        self.assertEqual(kinds["idle-time"]["pilots"], [{"pilot": "pilot-7", "idleMs": str(28 * HOURS)}])
        self.assertEqual(kinds["goal-missed"]["goals"], [{"metric": "passengers", "amount": "12", "claimed": "0", "goal": "20"}])

    def test_no_leak_tells_a_leader_what_to_do(self):
        orders = ("should", "must", "stop ", "sell ", "buy ", "cancel", "raise", "lower", "please", "we recommend")
        self.assertEqual([row["asks"] for row in story("leaks")["findings"] if any(word in row["asks"].lower() for word in orders)], [])

    def test_the_same_week_without_the_leaks_asks_nothing(self):
        page = story("clean")
        self.assertEqual(page["findings"], [])
        self.assertEqual({row["verdict"] for row in page["purposes"] if row["id"] != "unassigned"} - {"pays", "serves"}, {"unfinished"})
        self.assertEqual([self.purpose(page, name)["whole"]["result"] for name in ("trading", "home")], ["9200", "-2505"])

    def test_every_purpose_of_the_leaking_week_is_judged(self):
        page = story("leaks")
        self.assertEqual({row["id"]: (row["verdict"], row["because"], int((row["whole"] or row)["result"])) for row in page["purposes"]}, self.JUDGED)
        lows = {row["id"]: row["range"]["low"] for row in page["purposes"] if row["range"]["gaps"]}
        self.assertEqual({name: None if low is None else int(low) for name, low in lows.items()}, self.LOWS)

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


def order(holds, level):
    journal = Journal()
    journal.add("open", 0, "open", "", f"""
        {OPENING}
        cr {2000 + holds} equity:opening > asset:stock place=aurora item=water
        item:water {(2000 + holds) // 100} in:opening place=aurora > held:free place=aurora
        cr 2500 equity:opening > asset:stock place=aurora item=fuel
        item:fuel 25 in:opening place=aurora > held:free place=aurora""")
    journal.add("aside", 1, "begin", "place=aurora lot=set-1 purpose=trade", f"""
        count 1 memo:contra > memo:open:reserve agreed
        cr {2000 + holds} asset:stock item=water lot=- > asset:stock item=water allocated
        item:water {(2000 + holds) // 100} held:free lot=- > held:reserved""")
    journal.add("burn", 2, "use", "place=aurora purpose=trade", """
        cr 2500 asset:stock item=fuel > expense:fuel item=fuel allocated
        item:fuel 25 held:free > out:used""")
    journal.add("sold", 3, "sell", "place=aurora lot=set-1 purpose=trade party=vega", """
        cr 3000 revenue:goods item=water > asset:cash place=treasury
        cr 2000 asset:stock item=water > expense:goods item=water allocated
        item:water 20 held:reserved > out:sold""")
    return journal, policy([purpose("trade", None, "earn", level)])


def deal(kind, bid):
    journal = Journal()
    journal.add("open", 0, "open", "", f"""
        {OPENING}
        cr 4000 equity:opening > asset:stock place=aurora item=water
        item:water 4 in:opening place=aurora > held:free place=aurora""")
    journal.add("sold", 3, "sell", "place=aurora purpose=trade party=pal", """
        cr 6000 revenue:goods item=water > asset:cash place=treasury
        cr 4000 asset:stock item=water > expense:goods item=water allocated
        item:water 4 held:free > out:sold""")
    return journal, policy([purpose("trade", None, "earn")], quotes=[("water", "aurora", "bid", bid, 4, 3)] if bid else [], parties=[("pal", kind)])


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
    return journal, policy([purpose("ore-run", None, "earn")], quotes=[("fuel", "aurora", "ask", ask, 100, 160)] if ask else [])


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


class Verdicts(Case):
    def judge(self, made, name="trade", *findings):
        page = self.flows(*made)
        row = self.purpose(page, name)
        self.assertEqual([found["kind"] for found in page["findings"] if found["purpose"] == name], list(findings))
        return row["verdict"], row["because"], int(row["result"]), row["range"]["low"] and int(row["range"]["low"])

    def test_what_an_order_still_holds_can_close_the_gap(self):
        self.assertEqual(self.judge(order(4000, "order")), ("unfinished", "value-still-held", -1500, -1500))
        self.assertEqual(self.judge(order(2000, "order"), "trade", "route-loss"), ("costs", "cost-exceeds-revenue", -1500, -1500))
        self.assertEqual(self.judge(order(4000, "standing"), "trade", "route-loss"), ("costs", "cost-exceeds-revenue", -1500, -1500))

    def test_a_sale_to_a_friend_or_a_stranger_is_tried_at_the_independent_price(self):
        for kind, doubt, told in (("related", "friend-price", ["friend-price"]), ("unknown", "unknown-party", [])):
            self.assertEqual(self.judge(deal(kind, 875), "trade", *told), ("unknown", doubt, 2000, -500))
            self.assertEqual(self.judge(deal(kind, 1100)), ("pays", "revenue-covers-cost", 2000, 400))
            self.assertEqual(self.judge(deal(kind, None), "trade", *told), ("unknown", doubt, 2000, -4000))
        self.assertEqual(self.judge(deal("independent", None)), ("pays", "revenue-covers-cost", 2000, 2000))

    def test_goods_bought_cheaply_from_a_friend_are_tried_at_the_independent_price(self):
        self.assertEqual(self.judge(bargain(1200), "trade", "friend-price"), ("unknown", "friend-price", 1500, -600))
        self.assertEqual(self.judge(bargain(900)), ("pays", "revenue-covers-cost", 1500, 300))
        self.assertEqual(self.judge(bargain(None), "trade", "friend-price"), ("unknown", "friend-price", 1500, None))
        self.assertEqual(self.judge(bargain(900), "stock-up"), ("feeds", "goods-went-on", 0, 0))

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
            journal = Journal()
            journal.add("note", 5, "begin", "place=aurora purpose=trade lot=run-9", "count 1 memo:contra > memo:open:run agreed")
            self.assertEqual(self.judge((journal, policy([purpose("trade", None, "earn", level)]))), ("quiet", "nothing-happened", 0, 0))


if __name__ == "__main__":
    BINARY = str(Path(sys.argv.pop(1)).resolve())
    unittest.main(verbosity=1)
