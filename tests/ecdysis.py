"""Check the ecdysis export, the register of its accounts, the oracle's books and the reference importer."""

import ast
import copy
import itertools
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict, namedtuple
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "examples/ecdysis"
sys.path.insert(0, str(HERE / "reference"))

from events import Teller, convert
from export import Fact, Register
from pairs import Offer, pairs
from rows import Refused, read
from scene import Scene
from story import Story

COLUMNS = json.loads((HERE / "columns.json").read_text())
REGISTER = json.loads((HERE / "accounts.json").read_text())
FIRST = HERE / "lantern/first-hour.ndjson"
STORY = HERE / "lantern/rows.ndjson"
LATER = HERE / "lantern/second-hour.ndjson"
RULES = HERE / "every-rule/rows.ndjson"
ANSWERS = HERE / "late/rows.ndjson"
WORLDS = (FIRST, STORY, LATER, RULES, ANSWERS)
HOUR = 3_600_000
DAY = 24 * HOUR
START = 1_800_000_000_000

PARTS = ("opening_scaled", "before_scaled", "within_scaled", "after_scaled")
FORMS = {"amount": r"-?\d+", "count": r"-?\d+", "time": r"\d+", "unit": r"cr|usd|tokens|item:.+"}
DOCUMENTS = (dict, list)

ECDYSIS = """
cr asset:pilot_wallet:pilot-1 13450
cr asset:pilot_wallet:pilot-2 31700
cr asset:pilot_wallet:pilot-3 31200
cr asset:pilot_wallet:pilot-4 5500
cr asset:faction_treasury 524455
cr asset:transfer_control_out:treasury 50000
cr asset:transfer_control_in:treasury -50000
cr asset:transfer_control_out:fleet 4500
cr asset:transfer_control_in:fleet -4500
cr asset:tax_prepayment 2500
cr asset:shipping_escrow 2000
cr asset:ppe:owned_bases:aurora 2000000
cr asset:ppe:facilities:foundry 25000
cr equity:opening_balance -2641100
cr equity:unattributed -800
cr expense:market_purchase 45600
cr expense:fuel_purchase 2000
cr expense:exchange_or_service_fee 545
cr expense:facility_labor:foundry 3150
cr expense:insurance_premium 1500
cr expense:tax_and_bounty 5000
cr revenue:market_sale -22000
cr revenue:mission_or_bounty -8700
cr revenue:salvage_scrap -1000
cr revenue:insurance_payout -20000
cr asset:ppe:facilities_materials:foundry 6000
cr equity:ppe_material_capitalization -6000
cr expense:station_mro:aurora 11200
cr expense:station_mro_variance:aurora 2800
cr expense:lockbox_shrinkage:aurora 3400
cr asset:inventory_lockbox:aurora -17400
"""

GAIAP = {
    "asset:cash": 606305, "asset:restricted": 2000, "asset:advance": 2500, "asset:stock": 25216, "asset:plant": 2040600,
    "equity:opening": -2626100, "equity:contributed": -10000, "equity:unidentified": -238,
    "revenue:goods": -22000, "revenue:service": -9700, "revenue:recovery": -20000,
    "expense:goods": 5884, "expense:fuel": 240, "expense:upkeep": 2248, "expense:fee": 645, "expense:aid": 900, "expense:premium": 1500,
}

HOURS = (
    {"revenue": 14_500, "cost-of-sales": -3934, "operating-cost": -1535},
    {"revenue": 17_200, "cost-of-sales": -1950, "operating-cost": -3998, "recovery": 20_000},
)

GIVEN_AWAY = {"item:water": 1}
LOST_SHIP = {"postgres:60/open": (["postgres:60"], [])}

SHIPS = {
    "asset:cash": 5200, "asset:stock": 1750,
    "revenue:service": -3000, "revenue:grant": -9100, "revenue:recovery": -1750,
    "expense:loss": 4700, "expense:premium": 2200,
}


def summed(tables, *names):
    sums = Counter()
    for row in tables["balances"]:
        sums[row["unit"], row["account_id"]] += sum(int(row[name]) for name in names)
    return some(sums)


def some(sums):
    return {key: amount for key, amount in sums.items() if amount}


def closing(tables):
    return summed(tables, *PARTS[:3])


def rule(account, unit):
    found = []
    for row in REGISTER["accounts"]:
        pattern = "[^:]+".join(map(re.escape, re.split(r"\{\w+\}", row["account"])))
        if (row["unit"] == "cr") == (unit == "cr") and re.fullmatch(pattern, account):
            found.append((-sum(not part.startswith("{") for part in row["account"].split(":")), row))
    found.sort(key=lambda one: one[0])
    if not found or len(found) > 1 and found[0][0] == found[1][0]:
        raise AssertionError(f"{account} in {unit} fits {len(found)} patterns")
    return found[0][1]


def folded(place, lot):
    if lot:
        return lot if lot.startswith(("bids:", "asks:")) else lot.split(":")[0]
    if place is None:
        return "nowhere"
    parts = place.split(":")
    return ":".join(parts[:{"locker": 2, "fitted": 1, "bay": 1, "field": 1}.get(parts[0], len(parts))])


def held_by_ecdysis(tables, strangers=None):
    cells = Counter({(unit, "gift"): -amount for unit, amount in (strangers or {}).items()})
    for (unit, account), amount in closing(tables).items():
        row = rule(account, unit)
        names = re.fullmatch(re.sub(r"\\\{(\w+)\\\}", r"(?P<\1>[^:]+)", re.escape(row["account"])), account).groupdict()
        place, lot = ((row.get(key) or "").format_map(defaultdict(lambda: "?", names)) or None for key in ("place", "lot"))
        if row["role"] in ("cash", "goods", "escrow", "claim") and not account.startswith("stock:self_transfer:"):
            cells[unit, folded(None if lot else place, lot)] += amount
        elif row["role"] == "between":
            cells[unit, "gift"] += amount
    return some(cells)


def held_by_gaiap(journal, left_out):
    cells = Counter()
    for entry in journal:
        for move in entry["moves"]:
            counted = entry["kind"] != "gap" and move["basis"] == "unexplained"
            for sign, end in ((-1, move["from"]), (1, move["to"])):
                here = {**entry["at"], **end}
                known = move["unit"] == "cr" and end["account"].startswith(("asset:cash", "asset:restricted", "asset:advance", "liability:payable"))
                goods = move["unit"].startswith("item:") and end["account"].startswith("held:")
                goods = goods and (end["account"] != "held:service" or (here.get("lot") or "").startswith(("fitted:", "drones:")))
                if (known or goods) and not counted:
                    place = here.get("place")
                    lot = None if end["account"] in ("asset:cash", "held:custody") else here.get("lot")
                    cells[move["unit"], folded(None if lot else place, lot)] += sign * int(move["amount"])
    for row in left_out["booked_before_seen"]:
        cells[row["unit"], folded(None if row["lot"] else row["place"], row["lot"])] -= int(row["amount"])
    for row in left_out.get("on_trips", ()):
        cells[row["unit"], folded(row["place"], None)] += int(row["amount"])
    return some(cells)


def counted(journal):
    return {entry["id"]: entry for entry in journal if entry["kind"] == "count"}


def disagreed(journal):
    wrong = {}
    for id, entry in counted(journal).items():
        for move in entry["moves"]:
            if move["basis"] == "unexplained" and move["unit"].startswith(("cr", "item:")):
                sign, end = (1, move["to"]) if move["to"]["account"].startswith(("held:", "asset:")) else (-1, move["from"])
                wrong[id, move["unit"], {**entry["at"], **end}.get("place")] = sign * int(move["amount"])
    return wrong


def explained(journal):
    pairs = [(entry["id"], move["clears"].rsplit(":", 1)[0]) for entry in journal for move in entry["moves"] if move["clears"]]
    return [(id, gap) for id, gap in pairs if not id.startswith(f"{gap}/")]


def unexplained(journal):
    left = Counter()
    for entry in journal:
        for at, move in enumerate(entry["moves"]):
            amount = int(move["amount"])
            if move["clears"]:
                left[move["clears"].rsplit(":", 1)[0]] -= amount
            elif move["unit"] == "cr" and move["basis"] == "unexplained":
                left[entry["id"]] += amount
            elif move["unit"].startswith("item:"):
                for sign, end in ((-1, move["from"]), (1, move["to"])):
                    if end["account"] in ("in:found", "out:missing"):
                        left[move["unit"], {**entry["at"], **end}["place"]] += sign * amount
    return some(left)


def classes(journal):
    sums = Counter()
    for entry in journal:
        for move in entry["moves"]:
            if move["unit"] == "cr":
                for sign, end in ((-1, move["from"]), (1, move["to"])):
                    sums[":".join(end["account"].split(":")[:2])] += sign * int(move["amount"])
    return {code: amount for code, amount in sums.items() if amount and not code.startswith("memo:")}


def kept(value, names):
    if isinstance(value, dict):
        return {name: kept(inner, names) for name, inner in value.items() if name in names}
    return [kept(inner, names) for inner in value] if isinstance(value, list) else value


def documented(tables):
    tables = copy.deepcopy(tables)
    for where, listed in COLUMNS["documents"].items():
        table, column = where.split(".")
        for row in tables[table]:
            row[column] = kept(row[column], {*listed["frame"], *listed["fields"]} or row[column])
    return tables


class Books(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def sound(self, told, policy):
        def walk(value):
            if isinstance(value, dict):
                self.assertNotEqual(value.get("units") or value.get("amount"), "0")
            for inner in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
                walk(inner)
        for event in told:
            if event["kind"] != "count":
                walk(event["data"])
            if event["kind"] in ("pay", "collect", "apply"):
                paid, came = ({one["as"] for one in event["data"][side]} & {"cash", "escrow"} for side in ("from", "to"))
                self.assertEqual(event["kind"], "pay" if paid and not came else "collect" if came and not paid else "apply" if not paid else "move", event["id"])
        for part in "places", "purposes":
            listed = {one["id"] for one in policy[part]}
            self.assertEqual([one["id"] for one in policy[part] if one["parent"] and one["parent"] not in listed], [])

    def booked(self, *files, before=""):
        told, policy, left_out = convert(list(map(documented, files)), "lantern")
        self.sound(told, policy)
        events, journal = self.folder / "events.ndjson", self.folder / "journal.ndjson"
        events.write_text("".join(json.dumps(event) + "\n" for event in told))
        journal.write_text(before)
        (self.folder / "policy.json").write_text(json.dumps(policy))
        journal.write_text(before + needs(self, "book", *(["--prior", journal] if before else []), events, self.folder / "policy.json"))
        return read_lines(journal), left_out

    def told(self, *since):
        statement = json.loads(needs(self, "close", self.folder / "journal.ndjson", self.folder / "policy.json", *since))
        self.assertEqual([check["id"] for check in statement["checks"] if not check["holds"]], [])
        return statement


class Export(unittest.TestCase):
    def test_every_row_has_the_documented_columns(self):
        for path in WORLDS:
            for line in path.read_text().splitlines():
                one = json.loads(line)
                self.assertEqual(list(one), ["table", "row"])
                columns = COLUMNS["tables"][one["table"]]["columns"]
                if one["table"] == "end":
                    continue
                self.assertEqual(sorted(one["row"]), sorted(columns), f"{path.name}: {one['table']}")
                for name, kind in columns.items():
                    self.fits(one["row"][name], kind, f"{path.name}: {one['table']}.{name}")

    def fits(self, value, kind, where):
        if value is None:
            self.assertTrue(kind.endswith("?"), f"{where} is missing")
            return
        kind = kind.rstrip("?")
        self.assertIn(kind, COLUMNS["kinds"], where)
        if kind == "flag":
            self.assertIsInstance(value, bool, where)
        elif kind == "document":
            self.assertIsInstance(value, DOCUMENTS, where)
        else:
            self.assertRegex(value, rf"\A(?:{FORMS.get(kind, '(?s:.*)')})\Z", where)

    def test_tables_come_in_order_and_the_last_line_counts_them(self):
        for path in WORLDS:
            seen = [json.loads(line)["table"] for line in path.read_text().splitlines()]
            order = list(COLUMNS["tables"])
            self.assertEqual(seen, sorted(seen, key=order.index), path.name)
            self.assertEqual((seen[0], seen[-1], seen.count("export"), seen.count("end")), ("export", "end", 1, 1))
            end = json.loads(path.read_text().splitlines()[-1])["row"]
            counts = Counter(seen)
            self.assertEqual({name: int(count) for name, count in end.items() if not name.endswith("_in_other_epochs")},
                             {name: counts[name] for name in end if not name.endswith("_in_other_epochs")}, path.name)
            self.assertEqual(set(order) - {"export", "end"}, {name for name in end if not name.endswith("_in_other_epochs")})

    def test_every_posting_is_in_the_window_in_order_and_has_its_fact(self):
        for path in WORLDS:
            tables = read(path)
            head = tables["export"][0]
            facts = {f"postgres:{row['seq']}" for row in tables["game_facts"]}
            keys = [(int(row["at_ms"]), row["group_id"], row["unit"], int(row["line_no"])) for row in tables["postings"]]
            self.assertEqual(keys, sorted(keys), path.name)
            self.assertEqual(len(keys), len(set(keys)))
            for at, group, _, _ in keys:
                self.assertTrue(int(head["from_ms"]) <= at < int(head["until_ms"]), group)
                named = re.findall(r"postgres:\d+", group)
                self.assertTrue(set(named) <= facts, group)

    def test_every_group_adds_up_and_every_balance_is_its_postings(self):
        for path in WORLDS:
            tables = read(path)
            groups, within, counts = Counter(), Counter(), Counter()
            for row in tables["postings"]:
                key = row["unit"], row["account_id"]
                groups[row["at_ms"], row["group_id"], row["unit"]] += int(row["delta_scaled"])
                within[key] += int(row["delta_scaled"])
                counts[key] += 1
            self.assertEqual(some(groups), {}, path.name)
            self.assertEqual(summed(tables, "within_scaled"), some(within), path.name)
            self.assertEqual(summed(tables, "within_count"), counts, path.name)
            evidenced = {(row["unit"], row["account_id"]): int(row["evidenced_scaled"]) for row in tables["accounts"]}
            self.assertEqual(summed(tables, *PARTS), some(evidenced), path.name)

    def test_the_second_hour_opens_where_the_first_one_ends(self):
        first, second = read(STORY), read(LATER)
        cut = int(second["export"][0]["from_ms"])
        sums = Counter(summed(first, "opening_scaled"))
        for row in first["postings"]:
            if int(row["at_ms"]) < cut:
                sums[row["unit"], row["account_id"]] += int(row["delta_scaled"])
        self.assertEqual(some(sums), summed(second, "opening_scaled"))

    def test_the_first_look_at_the_books_is_the_start_of_the_later_one(self):
        first, story = read(FIRST), read(STORY)
        for name in ("events", "postings", "orders", "order_revisions"):
            self.assertEqual(first[name], [row for row in story[name] if row in first[name]], name)
        changed = {key: amount - summed(first, "opening_scaled").get(key, 0) for key, amount in summed(story, "opening_scaled").items()}
        self.assertEqual(changed, {("cr", "asset:cash:restricted_reserve"): 1100, ("cr", "equity:opening_balance"): -1100,
                                   ("cr", "expense:tax_and_bounty"): 5000, ("cr", "liability:payable:tax_and_bounty"): -5000})

    def test_the_key_of_every_table_names_one_row(self):
        for path in WORLDS:
            for name, rows in read(path).items():
                key = COLUMNS["tables"][name].get("key")
                self.assertEqual(key is None, name in ("export", "end"), name)
                if key:
                    self.assertEqual(len({tuple(row[column] for column in key) for row in rows}), len(rows), f"{path.name}: {name}")


class Oracle(unittest.TestCase):
    maxDiff = None

    def test_the_story_closes_at_the_balances_worked_out_by_hand(self):
        want = {tuple(line.split()[:2]): int(line.split()[2]) for line in ECDYSIS.strip().splitlines()}
        have = {key: amount for key, amount in closing(read(STORY)).items() if key[0] == "cr"}
        self.assertEqual(have, want)

    def test_ecdysis_reports_the_same_trial_balance(self):
        reports = json.loads((HERE / "lantern/reports.json").read_text())
        money = {account: amount for (unit, account), amount in closing(read(STORY)).items() if unit == "cr"}
        kinds = Counter()
        for account, amount in money.items():
            kinds[account.split(":")[0]] += amount
        said = Counter()
        for line in reports["trial_balance"]["lines"]:
            said[line["kind"]] += int(line["netSignedCenti"])
        self.assertEqual(some(said), some(kinds))
        self.assertEqual(int(reports["trial_balance"]["totalDebitsCenti"]), sum(amount for amount in money.values() if amount > 0))
        self.assertEqual(int(reports["wealth"]["treasuryCenti"]), money["asset:faction_treasury"])
        self.assertEqual(int(reports["wealth"]["walletsCenti"]), sum(amount for account, amount in money.items() if account.startswith("asset:pilot_wallet:")))


class Accounts(unittest.TestCase):
    def test_every_account_fits_one_pattern_with_a_known_role(self):
        for path in WORLDS:
            for row in read(path)["accounts"]:
                found = rule(row["account_id"], row["unit"])
                self.assertIn(found["role"], REGISTER["roles"])
                self.assertNotEqual(found["role"], "unused", row["account_id"])

    def test_every_account_that_ecdysis_writes_is_in_the_invented_rows(self):
        seen = {(row["account_id"], row["unit"]) for path in WORLDS for row in read(path)["postings"]}
        found = {(rule(account, unit)["account"], unit == "cr") for account, unit in seen}
        self.assertEqual({(row["account"], row["unit"] == "cr") for row in REGISTER["accounts"] if row["role"] != "unused"} - found, set())

    def test_every_pattern_says_what_its_role_needs(self):
        needs = {"cash": {"place"}, "escrow": {"lot", "begins"}, "claim": {"as", "lot", "party"}, "plant": {"lot"}, "guest": {"lot", "begins"},
                 "cause": {"in", "out"}, "unused": {"like"}}
        names = [row["account"] for row in REGISTER["accounts"]]
        for row in REGISTER["accounts"]:
            self.assertTrue(needs.get(row["role"], set()) <= set(row), row["account"])
            self.assertEqual(names.count(row["account"]), 1, row["account"])

    def test_every_basis_in_the_rows_is_known(self):
        for path in WORLDS:
            for row in read(path)["postings"]:
                self.assertIn(row["basis"], REGISTER["bases"])


class Importer(Books):
    def test_the_events_are_the_committed_ones(self):
        events, policy, left_out = convert([read(STORY)], "lantern")
        self.assertEqual("".join(json.dumps(event, separators=(",", ":")) + "\n" for event in events), (HERE / "lantern/events.ndjson").read_text())
        self.assertEqual(json.dumps(policy, indent=1) + "\n", (HERE / "lantern/policy.json").read_text())
        self.assertEqual(json.dumps(left_out, indent=1) + "\n", (HERE / "lantern/left-out.json").read_text())

    def test_the_order_of_rows_that_say_when_they_happened_does_not_matter(self):
        tables = read(STORY)
        shuffled = copy.deepcopy(tables)
        for name in ("events", "game_facts", "accounts", "balances", "orders", "audit_actions"):
            random.Random(7).shuffle(shuffled[name])
        self.assertEqual(convert([shuffled], "lantern"), convert([tables], "lantern"))

    def test_the_importer_reads_only_the_documented_fields_of_a_document(self):
        for path in WORLDS:
            tables = read(path)
            self.assertEqual(convert([documented(tables)], "lantern"), convert([tables], "lantern"), path.name)

    def test_the_story_books_to_the_amounts_worked_out_by_hand(self):
        journal, _ = self.booked(read(STORY))
        self.assertEqual(classes(journal), GAIAP)

    def test_the_story_closes_with_every_check_and_the_result_worked_out_by_hand(self):
        self.booked(read(STORY))
        self.assertEqual(self.told()["result"]["net"], "40283")

    def test_gaiap_holds_what_ecdysis_holds(self):
        for path in (STORY, LATER):
            tables = read(path)
            journal, left_out = self.booked(tables)
            self.assertEqual(held_by_gaiap(journal, left_out), held_by_ecdysis(tables, GIVEN_AWAY), path.name)

    def test_money_and_goods_agree_for_every_rule(self):
        tables = read(RULES)
        journal, left_out = self.booked(tables)
        have, want = held_by_gaiap(journal, left_out), held_by_ecdysis(tables)
        for kind in ("wallet:", "treasury", "prior-cash", "hold:", "tank:", "locker:", "bunker:", "aurora", "bids:", "asks:", "tax"):
            self.assertEqual({key: amount for key, amount in have.items() if key[1].startswith(kind)},
                             {key: amount for key, amount in want.items() if key[1].startswith(kind)}, kind)

    def test_what_ecdysis_holds_back_is_listed(self):
        self.assertEqual(convert([read(STORY)], "lantern")[2]["held_back"], [])
        self.assertEqual(convert([read(RULES)], "lantern")[2]["held_back"], [
            {"account": "asset:faction_treasury", "reserved": "20000", "floor": "100000"},
            {"account": "stock:lockbox:aurora:water", "reserved": "0", "floor": "40"},
        ])

    def test_what_comes_and_goes_in_one_fact_is_told_both_ways(self):
        wallet, ore = "asset:pilot_wallet:pilot-1", "stock:pilot_cargo:pilot-1:ore"
        for name, moves, want in (
            ("sell", [("expense:exchange_or_service_fee", "revenue:market_sale", "cr", 300, "cash_realized"), ("expense:cogs_volume:ore", ore, "item:ore", 2, "cash_realized")],
             {"revenue:goods": -300, "expense:fee": 300}),
            ("complete_mission", [(wallet, "revenue:mission_or_bounty", "cr", 950, "cash_realized"),
                                  ("expense:exchange_or_service_fee", "revenue:mission_or_bounty", "cr", 50, "cash_realized")],
             {"asset:cash": 950, "revenue:service": -1000, "expense:fee": 50}),
            ("travel", [("expense:fuel_burn:fuel", "revenue:extraction_volume:fuel", "item:fuel", 3, "cash_realized")], {}),
        ):
            world = World(["pilot-1"])
            world.fact("pilot-1", "command", {}, [(ore, "equity:opening_balance:ore", "item:ore", 5, "starter_capital")])
            world.fact("pilot-1", "command", world.command("spacemolt", name), moves)
            journal, left_out = self.booked(world.tables())
            self.assertEqual(held_by_gaiap(journal, left_out), some(world.held), name)
            self.assertEqual(classes(journal), want, name)
        self.assertEqual([(move["unit"], move["amount"], move["to"]["account"]) for entry in journal for move in entry["moves"] if move["unit"] == "item:fuel"],
                         [("item:fuel", "3", "held:free"), ("item:fuel", "3", "out:used")])

    def test_our_own_prices_do_not_count(self):
        _, policy, left_out = convert([read(RULES)], "lantern")
        found = [(one["item"], one["side"], one["price"], one["depth"], one["atMs"]) for one in policy["quotes"]]
        self.assertEqual(found, [
            ("ore", "ask", "300", "100", "1800000000000"), ("ore", "bid", "200", "100", "1800000000000"),
            ("steel", "ask", "3400", "100", "1800000000000"), ("steel", "bid", "3000", "100", "1800000000000"),
            ("water", "ask", "1500", "300", "1800002150000"), ("water", "ask", "1800", "40", "1800002150000"),
            ("water", "bid", "1400", "200", "1800002150000"), ("water", "bid", "1500", "5", "1800002150000"),
        ])
        self.assertEqual({one["standing"]: one["levels"] for one in left_out["price_levels"]},
                         {"ours": "1", "cut-short": "1", "station": "1", "named": "1", "unnamed": "6"})

    def test_random_worlds_hold_the_same_money_and_goods(self):
        matched = 0
        for seed in range(80):
            world = Random(seed, early=seed % 2 * 900_000)
            journal, left_out = self.booked(world.tables())
            with self.subTest(seed=seed):
                self.assertEqual(held_by_gaiap(journal, left_out), some(world.held))
                self.assertEqual(disagreed(journal), {})
                sums, when = classes(journal), {entry["id"]: int(entry["effectiveMs"]) for entry in journal}
                for code, amount in world.results.items():
                    self.assertEqual(sums.get(code, 0), amount, code)
                if seed % 2 == 0:
                    self.assertGreaterEqual(len(counted(journal)), len(world.pilots))
                    costs = sum(sums.get(code, 0) for code in ("asset:stock", "asset:wip", "expense:goods", "expense:fuel", "expense:loss"))
                    self.assertEqual(costs - world.spent, -sums.get("equity:unidentified", 0) - world.found)
                for id, gap in explained(journal):
                    matched += 1
                    self.assertGreater(when[gap], world.sent[id.split("/")[0]])
        self.assertGreater(matched, 100)


class Ships(Books):
    def after(self, world):
        have = held_by_gaiap(*self.booked(world.tables()))
        self.assertEqual({key: amount for key, amount in have.items() if key != ("cr", "policy")}, some(world.held))
        return classes(read_lines(self.folder / "journal.ndjson"))

    def test_the_last_chapter_of_the_rules_books_to_the_amounts_worked_out_by_hand(self):
        journal, _ = self.booked(read(RULES))
        chapter = [entry for entry in journal if (found := re.match(r"postgres:(\d+)/", entry["id"])) and int(found[1]) >= 213]
        self.assertEqual(classes(chapter), SHIPS)
        causes = {end["account"] for entry in chapter for move in entry["moves"] for end in (move["from"], move["to"])}
        self.assertLessEqual({"expense:loss:pirate", "expense:loss:capture"}, causes)

    def test_ecdysis_keeps_the_modules_of_lost_ships_and_gaiap_does_not(self):
        tables = read(RULES)
        fitted = {unit: amount for (unit, account), amount in closing(tables).items() if account == "expense:ship_fitting:module"}
        self.assertEqual(fitted, {"item:module": 3})
        self.assertNotIn(("item:module", "fitted"), held_by_gaiap(*self.booked(tables)))

    def test_a_policy_is_used_up_day_by_day(self):
        for days, used in ((3, 429), (6, 857), (8, 1000)):
            world = World(["pilot-1"], 5000)
            world.insure("pilot-1", 1000)
            world.at += days * DAY
            world.drift("pilot-1", 1)
            sums = self.after(world)
            self.assertEqual((sums["expense:premium"], sums.get("asset:advance", 0)), (used, 1000 - used))

    def test_a_new_policy_takes_over_what_is_left_of_the_old_one(self):
        for refunded, used in ((None, 286 + 188), (7, 286 + 14 + 186), (0, 286 + 714 + 86), (8, 286 + 188)):
            world = World(["pilot-1"], 5000)
            world.insure("pilot-1", 1000)
            world.at += 2 * DAY
            world.insure("pilot-1", 600, **({} if refunded is None else {"refunded": refunded}))
            world.at += DAY + HOUR
            world.drift("pilot-1", 1)
            sums = self.after(world)
            self.assertEqual((sums["expense:premium"], sums["asset:advance"]), (used, 1600 - used), refunded)

    def test_a_third_policy_takes_over_what_the_second_one_took_over(self):
        world = World(["pilot-1"], 5000)
        for premium, days in (1000, 2), (600, 1), (100, 0):
            world.insure("pilot-1", premium)
            world.at += days * DAY + HOUR * (days > 0)
        sums = self.after(world)
        self.assertEqual((sums["expense:premium"], sums["asset:advance"]), (286 + 188, 100 + 1000 + 600 - 286 - 188))

    def test_a_premium_of_nearly_nothing_is_used_up_before_its_days_are(self):
        world = World(["pilot-1"], 5000)
        world.insure("pilot-1", 1)
        world.at += 5 * DAY
        world.lose("pilot-1", -700)
        self.assertEqual(self.after(world), {"asset:cash": 4299, "equity:opening": -5000, "expense:premium": 1, "expense:loss": 700})

    def test_a_loss_ends_the_policy_of_that_ship_only(self):
        for switched, used in ((False, 1000), (True, 143)):
            world = World(["pilot-1"], 50_000)
            world.insure("pilot-1", 1000)
            if switched:
                world.fact("pilot-1", "command", world.command("spacemolt_ship", "switch_ship", active_ship_id="ship-2", stored_ship_id="ship-1"), [])
            world.at += DAY
            world.lose("pilot-1", 300)
            self.assertEqual(self.after(world)["expense:premium"], used)

    @staticmethod
    def ordered(world, name, *moves, outcome="ok", **details):
        return world.fact("pilot-1", "command", {**world.command(*name.split("/"), **details), "outcome": outcome}, list(moves))

    def fitted(self, ship=True, module=True):
        world, hold = World(["pilot-1"], 50_000), "stock:pilot_cargo:pilot-1:module"
        if module:
            self.ordered(world, "spacemolt/buy", ("expense:market_purchase", PAID, "cr", 1200, "cash_realized"), (hold, "revenue:purchase_volume:module", "item:module", 1, "cash_realized"))
        if ship:
            self.ordered(world, "spacemolt_ship/buy_listed_ship", ("expense:market_purchase", PAID, "cr", 9000, "cash_realized"), ship_id="ship-2", old_ship_id="ship-1")
        if module:
            self.ordered(world, "spacemolt/install_mod", ("expense:ship_fitting:module", hold, "item:module", 1, "cash_realized"))
        return world

    def results(self, world):
        self.journal, self.left_out = self.booked(world.tables())
        held = {f"{unit[5:]} {place}": amount for (unit, place), amount in held_by_gaiap(self.journal, {"booked_before_seen": []}).items() if unit != "cr"}
        return {code: amount for code, amount in classes(self.journal).items() if code != "equity:opening"}, held

    def test_a_pilot_flies_the_ship_that_they_bought_until_a_switch_works(self):
        for outcomes, lost in ((), 9000), (("ok",), 0), (("refused",), 9000), (("ambiguous",), 9000), (("ok", "ok"), 9000):
            world = self.fitted(module=False)
            for outcome, (to, away) in zip(outcomes, itertools.permutations(("ship-1", "ship-2"))):
                self.ordered(world, "spacemolt_ship/switch_ship", outcome=outcome, active_ship_id=to, stored_ship_id=away)
            world.lose("pilot-1", 300)
            sums = self.after(world)
            self.assertEqual((sums.get("expense:loss", 0), sums.get("asset:plant", 0)), (lost, 9000 - lost), outcomes)

    def test_a_ship_without_a_name_is_called_after_its_receipt(self):
        world = World(["pilot-1"], 50_000)
        self.ordered(world, "spacemolt_ship/buy_listed_ship", ("expense:market_purchase", PAID, "cr", 9000, "cash_realized"))
        self.assertEqual(self.after(world)["asset:plant"], 9000)
        self.assertEqual([entry["at"].get("lot") or [end["lot"] for move in entry["moves"] for end in (move["from"], move["to"]) if "lot" in end][0] for entry in read_lines(self.folder / "journal.ndjson") if entry["kind"] == "buy"], ["ship:postgres:2"])
        world.lose("pilot-1", 300)
        self.assertEqual(self.berths(world), [(2000, "in:bought", "held:service", "ship", "ship:postgres:2", False), (3000, "held:service", "out:lost", "ship", "ship:postgres:2", False)])
        self.assertEqual(self.after(world)["expense:loss"], 9000)

    def test_only_a_command_that_worked_ends_a_ship_and_its_policy(self):
        for name, details, gone in ("spacemolt/self_destruct", {}, "expense:loss"), ("spacemolt_ship/scrap_ship", {"scrapped_ship_id": "ship-2"}, "expense:impairment"):
            for outcome in "ok", "refused", "ambiguous":
                world = self.fitted(module=False)
                world.insure("pilot-1", 1000)
                self.ordered(world, name, (PAID, "equity:unattributed", "cr", 1, "audit_adjustment"), outcome=outcome, **details)
                want = {gone: 9000, "expense:premium": 1000} if outcome == "ok" else {"asset:plant": 9000, "asset:advance": 1000}
                self.assertEqual(self.results(world)[0], {"asset:cash": 40_001, "equity:unidentified": -1, **want}, (name, outcome))

    def test_a_ship_that_was_sold_needs_no_policy(self):
        world = self.fitted(module=False)
        world.insure("pilot-1", 1000)
        self.ordered(world, "spacemolt_ship/switch_ship", active_ship_id="ship-1", stored_ship_id="ship-2")
        self.ordered(world, "spacemolt_ship/sell_ship_to_order", (PAID, "revenue:market_sale", "cr", 9500, "cash_realized"), ship_id="ship-2")
        self.assertEqual(self.results(world), ({"asset:cash": 49_500, "expense:premium": 1000, "revenue:gain": -500}, {}))

    def test_a_ship_left_behind_at_a_purchase_keeps_its_modules(self):
        world = self.fitted(ship=False)
        self.ordered(world, "spacemolt_ship/buy_listed_ship", ("expense:market_purchase", PAID, "cr", 9000, "cash_realized"), ship_id="ship-2", old_ship_id="ship-1")
        self.ordered(world, "spacemolt_ship/switch_ship", active_ship_id="ship-1", stored_ship_id="ship-2")
        world.fact("pilot-1", "ship_lost", {}, [])
        self.assertEqual(self.results(world), ({"asset:cash": 39_800, "asset:plant": 9000, "expense:loss": 1200}, {}))

    def test_what_a_lost_ship_held_is_lost_and_what_a_locker_misses_is_not(self):
        locker, tank, nobody = "stock:pilot_storage:pilot-1:aurora:ore", "stock:ship_tank:pilot-1:fuel", "equity:unattributed"
        for kind, name, detail, cause in (
            ("ship_lost", None, {}, "expense:casualty_or_disposal"), ("observed", "player_died", {}, nobody), ("observed", "ship_captured", {"formerOwnerId": "pilot-1"}, nobody),
        ):
            world = World(["pilot-1"], 5000)
            for place, units in (ORE, 5), (locker, 2):
                self.ordered(world, "spacemolt/buy", ("expense:market_purchase", PAID, "cr", 100 * units, "cash_realized"), (place, "revenue:purchase_volume:ore", "item:ore", units, "cash_realized"))
            world.fact("pilot-1", kind, {"events": [{"name": name, "detail": detail}]} if name else {}, [
                (f"{cause}:ore", ORE, "item:ore", 5, "casualty_writeoff"), (f"{nobody}:ore", locker, "item:ore", 2, "audit_adjustment"), (tank, f"{cause}:fuel", "item:fuel", 7, "casualty_writeoff")])
            self.assertEqual(self.results(world), ({"asset:cash": 4300, "expense:loss": 500, "equity:unidentified": 200}, {"fuel tank:pilot-1": 7}), (kind, name))
            self.assertEqual({move["from"]["account"] for entry in self.journal for move in entry["moves"] if move["unit"] == "item:fuel" and entry["kind"] != "count"}, {"in:given"})

    def test_a_module_comes_out_of_the_ship_that_the_command_names(self):
        for args, plant, stock in ({}, 9000 + 1200, 500), ({"ship_id": "ship-1"}, 9000 + 500, 1200):
            world, hold, locker = self.fitted(ship=False), "stock:pilot_cargo:pilot-1:module", "stock:pilot_storage:pilot-1:aurora:module"
            self.ordered(world, "spacemolt_ship/buy_listed_ship", ("expense:market_purchase", PAID, "cr", 9000, "cash_realized"), ship_id="ship-2", old_ship_id="ship-1")
            self.ordered(world, "spacemolt/buy", ("expense:market_purchase", PAID, "cr", 500, "cash_realized"), (hold, "revenue:purchase_volume:module", "item:module", 1, "cash_realized"))
            self.ordered(world, "spacemolt/install_mod", ("expense:ship_fitting:module", hold, "item:module", 1, "cash_realized"))
            world.fact("pilot-1", "command", {**world.command("spacemolt", "uninstall_mod"), "args": args}, [(locker, "expense:ship_fitting:module", "item:module", 1, "cash_realized")])
            sums, held = self.results(world)
            self.assertEqual((sums["asset:plant"], sums["asset:stock"], held), (plant, stock, {"module fitted": 1, "module locker:aurora": 1}))

    def test_a_module_fitted_before_the_books_comes_out_without_a_gap(self):
        world, hold = World(["pilot-1"]), "stock:pilot_cargo:pilot-1:module"
        world.at = START - 60_000
        world.fact("pilot-1", "command", {}, [(hold, "equity:opening_balance:module", "item:module", 1, "starter_capital")])
        self.ordered(world, "spacemolt/install_mod", ("expense:ship_fitting:module", hold, "item:module", 1, "cash_realized"))
        world.at = START + 60_000
        self.ordered(world, "spacemolt/uninstall_mod", (hold, "expense:ship_fitting:module", "item:module", 1, "cash_realized"))
        self.assertEqual((self.results(world)[1], unexplained(self.journal)), ({"module hold:pilot-1": 1}, {}))

    def test_a_module_that_nobody_saw_go_in_is_not_taken_from_another_pilot(self):
        world = World(["pilot-1", "pilot-2"], 5000)
        for pilot, name, sides in ("pilot-2", "install_mod", (1, 0)), ("pilot-1", "uninstall_mod", (0, 1)):
            ends = "expense:ship_fitting:module", f"stock:pilot_cargo:{pilot}:module"
            if pilot == "pilot-2":
                world.fact(pilot, "command", world.command("spacemolt", "buy"), [
                    ("expense:market_purchase", "asset:pilot_wallet:pilot-2", "cr", 500, "cash_realized"), (ends[1], "revenue:purchase_volume:module", "item:module", 1, "cash_realized")])
            world.fact(pilot, "command", world.command("spacemolt", name), [(ends[1 - sides[0]], ends[sides[0]], "item:module", 1, "cash_realized")])
        self.assertEqual(self.results(world)[1], {"module fitted": 1, "module hold:pilot-1": 1})
        self.assertEqual(unexplained(self.journal), {("item:module", "hold:pilot-1"): -1})

    def test_a_ship_that_follows_a_lost_one_is_another_ship(self):
        world, hold = self.fitted(), "stock:pilot_cargo:pilot-1:module"
        world.fact("pilot-1", "ship_lost", {}, [])
        self.ordered(world, "spacemolt/buy", ("expense:market_purchase", PAID, "cr", 500, "cash_realized"), (hold, "revenue:purchase_volume:module", "item:module", 1, "cash_realized"))
        self.ordered(world, "spacemolt/install_mod", ("expense:ship_fitting:module", hold, "item:module", 1, "cash_realized"))
        sums, _ = self.results(world)
        self.assertEqual((sums["expense:loss"], sums["asset:plant"]), (9000 + 1200, 500))
        racks = [entry["at"]["lot"] for entry in self.journal if entry["kind"] == "begin"]
        self.assertEqual(racks, ["fitted:pilot-1:ship-2", "fitted:pilot-1:after-1"])

    def test_a_ship_is_sold_with_the_modules_in_it(self):
        for ship, module, price, fee, want in (
            (True, True, 10_000, 300, {"asset:cash": 49_500, "expense:fee": 300, "expense:impairment": 200}),
            (True, True, 12_000, 0, {"asset:cash": 51_800, "revenue:gain": -1800}),
            (False, True, 10_000, 0, {"asset:cash": 58_800, "revenue:gain": -8800}),
            (False, False, 10_000, 300, {"asset:cash": 59_700, "expense:fee": 300, "revenue:gain": -10_000}),
        ):
            world, (sold, flown) = self.fitted(ship, module), ("ship-2", "ship-1") if ship else ("ship-1", "ship-3")
            self.ordered(world, "spacemolt_ship/switch_ship", active_ship_id=flown, stored_ship_id=sold)
            charge = [("expense:exchange_or_service_fee", "revenue:market_sale", "cr", fee, "cash_realized")] if fee else []
            self.ordered(world, "spacemolt_ship/sell_ship_to_order", (PAID, "revenue:market_sale", "cr", price - fee, "cash_realized"), *charge, ship_id=sold)
            self.assertEqual(self.results(world), (want, {}))
            self.ordered(world, "spacemolt_ship/sell_ship_to_order", (PAID, "revenue:market_sale", "cr", 700, "cash_realized"), ship_id=sold)
            self.assertEqual(self.results(world), ({**want, "asset:cash": want["asset:cash"] + 700, "revenue:gain": want.get("revenue:gain", 0) - 700}, {}))

    def journal_of(self, kind):
        return [entry for entry in read_lines(self.folder / "journal.ndjson") if entry["kind"] == kind]

    def berths(self, world):
        self.journal = self.booked(world.tables())[0]
        return self.hulls()

    def hulls(self):
        moves = []
        for entry in self.journal:
            for move in entry["moves"]:
                lot = {**entry["at"], **move["from"], **move["to"]}.get("lot") or ""
                if move["unit"].startswith("item:") and lot.split(":")[0] in ("ship", "facility"):
                    blank = any(other["unit"] == f"unpriced:{move['unit'][5:]}" for other in entry["moves"])
                    moves.append((int(entry["effectiveMs"]) - START, move["from"]["account"], move["to"]["account"], move["unit"][5:], lot, blank))
        return moves

    def test_a_ship_that_nobody_saw_come_was_there_all_along(self):
        world = World(["pilot-1"], 50_000)
        world.lose("pilot-1", 300, {"cause": "pirate", "shipLost": "hauler", "insurancePayout": 3})
        world.lose("pilot-1", 300)
        self.assertEqual(self.berths(world), [
            (-1, "in:opening", "held:service", "hauler", "ship:pilot-1", True), (2000, "held:service", "out:lost", "hauler", "ship:pilot-1", True),
            (2000, "in:given", "held:service", "ship", "ship:pilot-1:after-1", True), (3000, "held:service", "out:lost", "ship", "ship:pilot-1:after-1", True)])
        self.assertEqual(self.after(world), {"asset:cash": 50_600, "revenue:recovery": -600, "equity:opening": -50_000})
        verdict = next(one for one in self.told()["verdicts"] if one["id"] == "earned")
        self.assertEqual((verdict["value"], verdict["low"], verdict["firm"]), ("600", None, False))

    def test_a_pilot_who_joins_later_brings_the_ship_that_they_lose(self):
        world = World(["pilot-1", "pilot-2"])
        world.fact("pilot-1", "command", {}, [("asset:pilot_wallet:pilot-1", "equity:opening_balance", "cr", 50_000, "starter_capital")])
        world.at = START + HOUR
        world.fact("pilot-2", "command", {}, [("asset:pilot_wallet:pilot-2", "equity:opening_balance", "cr", 700, "starter_capital")])
        world.lose("pilot-2", 300)
        self.assertEqual(self.berths(world), [
            (HOUR + 1000, "in:given", "held:service", "ship", "ship:pilot-2", True), (HOUR + 2000, "held:service", "out:lost", "ship", "ship:pilot-2", True)])

    def test_a_ship_has_the_name_and_the_class_that_its_message_states(self):
        world = World(["pilot-1"], 50_000)
        self.ordered(world, "spacemolt_ship/buy_listed_ship", ("expense:market_purchase", PAID, "cr", 9000, "cash_realized"), ship_id="ship-2", old_ship_id="ship-1", class_id="miner")
        self.ordered(world, "spacemolt_ship/sell_ship_to_order", (PAID, "revenue:market_sale", "cr", 4000, "cash_realized"), ship_id="ship-1", class_id="old barge")
        self.ordered(world, "spacemolt_ship/scrap_ship", scrapped_ship_id="ship-5", scrapped_class="scout", modules_to_storage=[])
        world.fact("pilot-1", "observed", {"events": [{"name": "ship_captured", "detail": {"formerOwnerId": "pilot-1", "shipId": "ship-2", "shipClass": "miner"}}]}, [])
        world.fact("pilot-1", "observed", {"events": [{"name": "ship_captured", "detail": {"formerOwnerId": "pilot-1", "shipId": "ship-7", "shipClass": "dart"}}]}, [])
        self.assertEqual(sorted(self.berths(world)), sorted([
            (2000, "in:bought", "held:service", "miner", "ship:ship-2", False), (5000, "held:service", "out:lost", "miner", "ship:ship-2", False),
            (-1, "in:opening", "held:service", "old.20barge", "ship:ship-1", True), (3000, "held:service", "out:sold", "old.20barge", "ship:ship-1", True),
            (-1, "in:opening", "held:service", "scout", "ship:ship-5", True), (4000, "held:service", "out:used", "scout", "ship:ship-5", True),
            (5000, "in:given", "held:service", "dart", "ship:ship-7", True), (6000, "held:service", "out:lost", "dart", "ship:ship-7", True)]))
        self.assertEqual(self.results(world)[0], {"asset:cash": 45_000, "revenue:gain": -4000, "expense:loss": 9000})

    def test_a_pilot_who_sold_the_ship_that_they_flew_has_another_one(self):
        taken = {"events": [{"name": "ship_captured", "detail": {"formerOwnerId": "pilot-1", "shipId": "ship-4"}}]}
        for kind, payload, last in ("ship_lost", {}, "ship:postgres:5"), ("observed", taken, "ship:ship-4"):
            world = World(["pilot-1"], 50_000)
            for price in 4000, 3000:
                self.ordered(world, "spacemolt_ship/sell_ship_to_order", (PAID, "revenue:market_sale", "cr", price, "cash_realized"), ship_id="ship-1")
            self.ordered(world, "spacemolt_ship/buy_listed_ship", ("expense:market_purchase", PAID, "cr", 9000, "cash_realized"), ship_id="ship-2")
            self.ordered(world, "spacemolt_ship/scrap_ship", scrapped_ship_id="ship-2")
            world.fact("pilot-1", kind, payload, [])
            self.assertEqual(sorted(self.berths(world)), sorted([
                (-1, "in:opening", "held:service", "ship", "ship:ship-1", True), (2000, "held:service", "out:sold", "ship", "ship:ship-1", True),
                (3000, "in:found", "held:service", "ship", "ship:ship-1", True), (3000, "held:service", "out:sold", "ship", "ship:ship-1", True),
                (4000, "in:bought", "held:service", "ship", "ship:ship-2", False), (5000, "held:service", "out:used", "ship", "ship:ship-2", False),
                (-1, "in:opening", "held:service", "ship", last, True), (6000, "held:service", "out:lost", "ship", last, True)]))
            self.assertEqual(self.results(world)[0], {"asset:cash": 48_000, "revenue:gain": -7000, "expense:impairment": 9000})

    def test_a_ship_that_the_game_gave_came_with_the_loss_that_it_makes_good(self):
        world = World(["pilot-1"], 50_000)
        world.lose("pilot-1", 300)
        self.ordered(world, "spacemolt_ship/buy_listed_ship", ("expense:market_purchase", PAID, "cr", 9000, "cash_realized"), ship_id="ship-2", old_ship_id="ship-1")
        world.lose("pilot-1", 300)
        self.ordered(world, "spacemolt_ship/sell_ship_to_order", (PAID, "revenue:market_sale", "cr", 4000, "cash_realized"), ship_id="ship-1")
        world.lose("pilot-1", 300)
        self.assertEqual(sorted(self.berths(world)), sorted([
            (-1, "in:opening", "held:service", "ship", "ship:pilot-1", True), (2000, "held:service", "out:lost", "ship", "ship:pilot-1", True),
            (3000, "in:bought", "held:service", "ship", "ship:ship-2", False), (4000, "held:service", "out:lost", "ship", "ship:ship-2", False),
            (2000, "in:given", "held:service", "ship", "ship:ship-1", True), (5000, "held:service", "out:sold", "ship", "ship:ship-1", True),
            (4000, "in:given", "held:service", "ship", "ship:pilot-1:after-2", True), (6000, "held:service", "out:lost", "ship", "ship:pilot-1:after-2", True)]))
        self.assertEqual({tuple(entry["evidence"]) for entry in self.journal_of("gain")}, {("postgres:2", "postgres:5"), ("postgres:4", "postgres:6")})

    def test_a_ship_of_ours_that_is_for_sale_had_left_us_with_all_that_was_in_it(self):
        world, hold = self.fitted(), "stock:pilot_cargo:pilot-1:module"
        for price, ship, old in (100, "old-ship-2", "ship-2"), (5000, "ship-2", "old-ship-2"), (70, "ship-4", "ship-2"):
            self.ordered(world, "spacemolt_ship/buy_listed_ship", ("expense:market_purchase", PAID, "cr", price, "cash_realized"), ship_id=ship, old_ship_id=old)
            if price == 100:
                self.ordered(world, "spacemolt/buy", ("expense:market_purchase", PAID, "cr", 800, "cash_realized"), (hold, "revenue:purchase_volume:module", "item:module", 1, "cash_realized"))
                self.ordered(world, "spacemolt/install_mod", ("expense:ship_fitting:module", hold, "item:module", 1, "cash_realized"))
        self.assertEqual([move[1:5] for move in self.berths(world)][2:4], [("held:service", "out:missing", "ship", "ship:ship-2"), ("in:bought", "held:service", "ship", "ship:ship-2:postgres:8")])
        self.assertEqual(self.results(world), ({"asset:cash": 33_830, "asset:plant": 5970, "equity:unidentified": 10_200}, {"module fitted": 1}))
        self.assertEqual({entry["at"]["place"] for entry in self.journal_of("gap")}, {"aurora"})
        self.ordered(world, "spacemolt_ship/sell_ship_to_order", (PAID, "revenue:market_sale", "cr", 6000, "cash_realized"), ship_id="ship-2")
        self.assertEqual(self.results(world)[0], {"asset:cash": 39_830, "asset:plant": 970, "revenue:gain": -1000, "equity:unidentified": 10_200})

    def test_a_ship_keeps_the_class_that_the_books_know(self):
        world = World(["pilot-1"], 50_000)
        for name in "barge", "dart":
            self.ordered(world, "spacemolt_ship/sell_ship_to_order", (PAID, "revenue:market_sale", "cr", 4000, "cash_realized"), ship_id="ship-1", class_id=name)
        self.ordered(world, "spacemolt_ship/buy_listed_ship", ("expense:market_purchase", PAID, "cr", 900, "cash_realized"), ship_id="ship-1", class_id="dart")
        self.ordered(world, "spacemolt_ship/scrap_ship", scrapped_ship_id="ship-1", scrapped_class="barge")
        self.assertEqual(sorted(move[:5] for move in self.berths(world)), sorted([
            (-1, "in:opening", "held:service", "barge", "ship:ship-1"), (2000, "held:service", "out:sold", "barge", "ship:ship-1"),
            (3000, "in:found", "held:service", "barge", "ship:ship-1"), (3000, "held:service", "out:sold", "barge", "ship:ship-1"),
            (4000, "in:bought", "held:service", "dart", "ship:ship-1:postgres:4"), (5000, "held:service", "out:used", "dart", "ship:ship-1:postgres:4")]))

    def test_random_yards_book_what_an_independent_count_says(self):
        came = Counter()
        for seed in range(60):
            yard = Yard(seed)
            with self.subTest(seed=seed):
                moves = self.berths(yard)
                self.assertEqual(classes(read_lines(self.folder / "journal.ndjson")), some(yard.results))
                self.assertEqual(Counter(end for move in moves for end in move[1:3] if end != "held:service"), yard.units)
                for lot in {move[4] for move in moves}:
                    begins = [move[2] == "held:service" for move in sorted(moves, key=lambda move: move[0]) if move[4] == lot]
                    self.assertEqual(begins, [number % 2 == 0 for number in range(len(begins))], lot)
                came += yard.units
        self.assertGreater(min(came[name] for name in ("in:opening", "in:given", "in:bought", "in:made", "out:sold", "out:used", "out:lost", "out:missing")), 40)

    OWN, SHOT = {"cause": "self_destruct", "cloneCost": 5, "selfDestructFee": 2}, {"cause": "pirate", "cloneCost": 5, "insurancePayout": 30}

    def losses(self):
        return [(entry["id"], entry["at"]["place"], {end["account"] for move in entry["moves"] for end in (move["from"], move["to"]) if end["account"].startswith("expense:loss")}, entry["evidence"])
                for entry in self.journal if entry["kind"] in ("lose", "spend") and "loss" in f"{entry['id']} {entry['moves']}"]

    def test_one_death_is_one_loss_however_many_facts_tell_it(self):
        for told in (["both"], ["lost", "told"], ["told", "lost"], ["look", "both"], ["both", "look"], ["fight", "both"], ["look", "fight", "fight", "lost", "told", "look"],
                     ["order", "both"], ["order", "lost", "told"], ["order", "told", "lost"], ["look", "order", "look", "told", "lost"]):
            for died, change, sums in (self.OWN, -700, {"expense:loss": 9700}), (self.SHOT, 2500, {"expense:loss": 9500, "revenue:recovery": -3000}):
                for shown in range(len(told)) if "order" not in told or died is self.OWN else ():
                    world = self.fitted(module=False)
                    world.dies("pilot-1", told, {shown: change}, **died, shipLost="hauler", wreckPoiId="belt-7")
                    first = 2 + min(number for number, name in enumerate(told, 1) if name not in ("look", "fight"))
                    self.assertEqual(self.berths(world)[1:], [(1000 * first, "held:service", "out:lost", "ship", "ship:ship-2", False)], (told, shown))
                    self.assertEqual(classes(self.journal), {"asset:cash": 41_000 + change, "equity:opening": -50_000, **sums}, (told, shown))
                    self.assertEqual({(place, *accounts) for _, place, accounts, _ in self.losses()}, {("belt-7", f"expense:loss:{died['cause']}")})
                    self.assertTrue(all(f"postgres:{3 + max(told.index(name) for name in ('both', 'told') if name in told)}" in evidence for *_, evidence in self.losses()))
                    self.assertEqual({int(entry["effectiveMs"]) - START - 3000 for kind in ("lose", "collect") for entry in self.journal_of(kind) for move in entry["moves"] if "asset:cash" in (move["from"]["account"], move["to"]["account"])}, {1000 * shown})

    def test_a_payout_and_a_cost_that_show_one_after_the_other_are_told_where_they_show(self):
        for told, changes, want in (
            (["lost", "told"], {0: 3000, 1: -500}, {3000: 3000, 4000: -500}), (["lost", "told"], {0: -500, 1: 3000}, {3000: -500, 4000: 3000}), (["lost", "told", "look"], {0: 2000, 2: 500}, {3000: 2000, 5000: 500}),
        ):
            world = self.fitted(module=False)
            world.dies("pilot-1", told, changes, **self.SHOT)
            self.assertEqual(self.results(world)[0], {"asset:cash": 43_500, "expense:loss": 9500, "revenue:recovery": -3000}, told)
            cash = Counter()
            for entry in [*self.journal_of("lose"), *self.journal_of("collect")]:
                for move in entry["moves"]:
                    for sign, end in (-1, move["from"]), (1, move["to"]):
                        cash[int(entry["effectiveMs"]) - START] += sign * int(move["amount"]) if end["account"] == "asset:cash" else 0
            self.assertEqual(some(cash), want)
            message = f"postgres:{3 + told.index('told')}"
            self.assertTrue(all(message in entry["evidence"] for entry in (*self.journal_of("lose"), *self.journal_of("collect"))))

    def test_a_ship_that_nobody_saw_come_takes_its_class_from_the_message_that_comes_later(self):
        world = World(["pilot-1"], 50_000)
        world.dies("pilot-1", ["order", "lost", "told"], {}, **self.OWN, shipLost="old barge")
        self.assertEqual({move[3] for move in self.berths(world)}, {"old.20barge"})

    def test_facts_of_one_death_lie_within_an_hour_of_the_first_one(self):
        for wait, ships in (HOUR // 2 - 1000, 2), (HOUR // 2 - 1001, 1):
            world = self.fitted(module=False)
            for name in "order", "lost", "told":
                world.dies("pilot-1", [name], {}, **self.OWN)
                world.at += wait
            self.assertEqual(sum(move[2] == "out:lost" for move in self.berths(world)), ships)

    def test_two_messages_at_once_keep_their_own_money(self):
        world = self.fitted(module=False)
        for number, change in enumerate((0, 2500)):
            world.dies("pilot-1", ["told"], {0: change}, **self.SHOT, wreckId=f"wreck-{number}")
        self.assertEqual(self.results(world)[0], {"asset:cash": 43_500, "expense:loss": 10_000, "revenue:recovery": -6000, "equity:unidentified": 2500})
        self.assertEqual([int(entry["effectiveMs"]) - START for entry in self.journal_of("lose")], [3000, 4000])

    def test_a_message_that_comes_twice_is_told_where_it_came_first(self):
        world, died = self.fitted(module=False), {**self.OWN, "wreckId": "wreck-1"}
        world.dies("pilot-1", ["look", "told"], {0: -700}, **died)
        world.at += 2 * HOUR
        world.dies("pilot-1", ["told"], {}, **died)
        self.assertEqual((self.results(world)[0], unexplained(self.journal)), ({"asset:cash": 40_300, "expense:loss": 9700}, {}))

    def test_two_deaths_are_two_losses(self):
        wreck = {"cause": "pirate", "wreckId": "wreck-1"}
        for first, wait, then, ships in (
            (("order", {}), 0, ("order", {}), 2), (("both", {}), 0, ("both", {}), 2), (("lost", {}), 0, ("lost", {}), 2), (("told", {}), 0, ("told", {}), 2),
            (("lost", {}), HOUR - 1000, ("told", {}), 2), (("lost", {}), HOUR - 1001, ("told", {}), 1), (("order", {}), HOUR - 1000, ("lost", {}), 2), (("order", {}), HOUR - 1001, ("both", self.OWN), 1),
            (("order", {}), 0, ("both", self.SHOT), 2), (("both", self.OWN), 0, ("order", {}), 2), (("lost", {}), 0, ("order", {}), 2), (("both", self.SHOT), 0, ("order", {}), 2),
            (("both", wreck), 2 * HOUR, ("told", wreck), 1), (("both", wreck), 0, ("told", {**wreck, "wreckId": "wreck-2"}), 2), (("taken", {}), 0, ("both", self.SHOT), 2), (("taken", {}), 0, ("told", {}), 2),
        ):
            world = self.fitted(module=False)
            for name, died in first, then:
                if name == "taken":
                    world.fact("pilot-1", "observed", {"events": [{"name": "ship_captured", "detail": {"formerOwnerId": "pilot-1"}}]}, [])
                else:
                    world.dies("pilot-1", [name], {}, **died)
                world.at += wait
            self.assertEqual(sum(move[2] == "out:lost" for move in self.berths(world)), ships, (first, wait, then))

    def test_a_death_costs_what_its_message_says(self):
        for told, changes, left in (
            (["order", "both"], {0: -500}, {0: 200}), (["order", "both"], {0: -900}, {0: -200}), (["order", "both"], {0: -500, 1: -200}, {}), (["order", "both"], {0: -900, 1: -200}, {0: -200, 1: -200}),
            (["order", "both"], {0: -500, 1: -400}, {1: -200}), (["order", "both"], {0: -300, 1: -300}, {1: 100}), (["order", "both"], {1: -500}, {1: 200}),
            (["lost", "told"], {1: -900}, {1: -200}), (["told", "lost"], {0: -900}, {0: -200}), (["lost", "told"], {0: -100, 1: -500}, {1: 100}), (["lost", "told"], {0: -500}, {0: 200}), (["lost", "told"], {}, {1: 700}),
            (["look", "told"], {0: -700, 1: -700}, {0: -700}), (["look", "told"], {0: -700, 1: -900}, {0: -700, 1: -200}), (["look", "told"], {0: -700, 1: -300}, {1: -300}), (["look", "told"], {0: -400, 1: -300}, {0: -400, 1: 400}),
            (["lost", "told"], {0: -700, 1: -300}, {1: -300}), (["lost", "told"], {0: -500, 1: 300}, {0: 200, 1: 300}), (["both"], {0: -900}, {0: -200}), (["both"], {0: 400}, {0: 1100}), (["both"], {}, {0: 700}),
        ):
            world = self.fitted(module=False)
            world.dies("pilot-1", told, changes, **self.OWN)
            self.assertEqual(self.results(world)[0], some({"asset:cash": 41_000 + sum(changes.values()), "expense:loss": 9700, "equity:unidentified": -sum(left.values())}), (told, changes))
            gaps = {(int(entry["effectiveMs"]) - START - 3000) // 1000: sum(int(move["amount"]) * (1 if move["to"]["account"] == "asset:cash" else -1) for move in entry["moves"]) for entry in self.journal_of("gap")}
            self.assertEqual(gaps, left, (told, changes))

    def test_a_message_without_sums_leaves_the_money_to_the_words_of_ecdysis(self):
        for told, change, want in ("both", -700, {"expense:loss": 9700}), ("both", 2500, {"expense:loss": 9000, "revenue:recovery": -2500}), ("told", -700, {"expense:loss": 9000, "equity:unidentified": 700}):
            world = self.fitted(module=False)
            world.dies("pilot-1", [told], {0: change}, cause="pirate", wreckPoiId="belt-7")
            self.assertEqual(self.results(world)[0], {"asset:cash": 41_000 + change, **want})
            self.assertEqual({(place, *accounts) for _, place, accounts, _ in self.losses()}, {("belt-7", "expense:loss:pirate")})

    def test_money_of_a_death_is_looked_for_in_its_own_readings_and_in_those_within_ten_seconds(self):
        for first, wait, then, open_lines in (
            ("order", HOUR - 2000, "told", 0), ("told", HOUR - 2000, "lost", 0), ("look", 9000, "both", 0), ("both", 9000, "look", 0), ("look", 9001, "both", 2), ("both", 9001, "look", 2), ("fight", 9000, "both", 0), ("fight", 9001, "both", 2),
        ):
            world, amounts = self.fitted(module=False), ({}, {0: -700}) if first in ("told", "both") else ({0: -700}, {})
            for name, changes, pause in (first, amounts[0], wait), (then, amounts[1], 0):
                world.dies("pilot-1", [name], changes, **self.OWN)
                world.at += pause
            self.assertEqual(self.results(world)[0], {"asset:cash": 40_300, "expense:loss": 9700}, (first, wait, then))
            self.assertEqual(sorted(unexplained(self.journal).values()), [700] * open_lines)

    def test_a_reading_beside_a_death_keeps_what_the_death_does_not_explain(self):
        for seen, change, cash, left in (
            ((PAID, "cr", 900), 0, 40_100, {700: 1, 900: 1}), ((PAID, "cr", 600), 0, 40_400, {600: 1, 700: 1}), ((PAID, "cr", -700), 0, 41_700, {700: 2}), (("asset:faction_treasury", "cr", 700), 0, 40_300, {700: 2}),
            ((PAID, "cr", 700), -700, 39_600, {700: 1}), ((ORE, "item:ore", 2), -700, 40_300, {2: 1}), ((ORE, "item:ore", 700), 0, 41_000, {700: 2}),
        ):
            for late in True, False:
                world, (where, unit, amount) = self.fitted(module=False), seen
                self.ordered(world, "spacemolt/buy", (PAID, "expense:market_purchase", "cr", 0, "cash_realized"), (ORE, "revenue:purchase_volume:ore", "item:ore", 1000, "cash_realized"))
                self.ordered(world, "spacemolt_faction/deposit_credits", ("asset:faction_treasury", PAID, "cr", 1000, "internal_transfer"))
                nobody = "equity:unattributed" + ":ore" * (unit != "cr")
                moves = [(*(nobody, where)[::1 if amount > 0 else -1], unit, abs(amount), "audit_adjustment")]
                steps = [lambda: world.fact("pilot-1", "observed", {}, moves), lambda: world.dies("pilot-1", ["both"], {0: change}, **self.OWN)]
                for step in steps[::-1] if late else steps:
                    step()
                sums, _ = self.results(world)
                self.assertEqual(({name: sums[name] for name in ("asset:cash", "expense:loss")}, Counter(unexplained(self.journal).values())), ({"asset:cash": cash, "expense:loss": 9700}, left), (seen, change, late))
                self.assertFalse([name for name in unexplained(self.journal) if "count" in name], (seen, change, late))

    def test_what_other_messages_say_is_set_aside_before_the_money_of_a_death_is_looked_for(self):
        for told, changes, bounties, want in (
            (["look", "both"], {0: -200}, {0: 5}, {"asset:cash": 40_800, "revenue:service": -500}), (["lost", "told"], {0: -200}, {0: 5}, {"asset:cash": 40_800, "revenue:service": -500}),
            (["order", "told"], {0: -200, 1: 200}, {1: 7}, {"asset:cash": 41_000, "revenue:service": -700}),
        ):
            for wait in (0, 60_000) if told[0] == "order" else (0,):
                world = self.fitted(module=False)
                for number, name in enumerate(told):
                    world.dies("pilot-1", [name], {0: changes.get(number, 0)}, {0: [world.felled(bounties[number])] if number in bounties else []}, **self.OWN)
                    world.at += wait
                self.assertEqual((self.results(world)[0], unexplained(self.journal), self.left_out["notes"]), ({**want, "expense:loss": 9700}, {}, []), (told, wait))
        world = self.fitted(module=False)
        self.ordered(world, "spacemolt/buy", ("expense:market_purchase", PAID, "cr", 500, "cash_realized"), (ORE, "revenue:purchase_volume:ore", "item:ore", 5, "cash_realized"))
        Said().offers(world, "pilot-1", "vega", offer_items=Said.items(ore=3), request_credits=5)
        world.fact("pilot-1", "observed", {"events": [{"name": "trade_complete", "detail": {"tradeId": "trade-1"}}]}, Said.loose("pilot-1", -200, ore=-3))
        world.dies("pilot-1", ["both"], {}, **self.OWN)
        self.assertEqual((self.results(world)[0], unexplained(self.journal), self.left_out["notes"]), (
            {"asset:cash": 40_300, "asset:stock": 200, "revenue:goods": -500, "expense:goods": 300, "expense:loss": 9700}, {}, []))

    def test_a_death_leaves_money_to_the_answer_of_another_command(self):
        for near, taken, want in (["repair", "look"], "postgres:4", {"expense:upkeep": 700}), (["look", "repair"], "postgres:3", {"expense:upkeep": 700}), (["repair"], "postgres:3", {"expense:upkeep": 700, "equity:unidentified": -700}):
            world = self.fitted(module=False)
            asked, loose = world.ask("spacemolt/repair"), ("equity:unattributed", PAID, "cr", 700, "audit_adjustment")
            for name in near:
                world.unclear("pilot-1", asked, loose) if name == "repair" else world.fact("pilot-1", "observed", {}, [loose])
            world.dies("pilot-1", ["both"], {}, **self.OWN)
            world.answer("pilot-1", asked, {}, "expense:hull_repair", "expense", 700)
            self.assertEqual(self.results(world)[0], {"asset:cash": 41_000 - 700 * len(near), "expense:loss": 9700, **want})
            died = f"postgres:{3 + len(near)}"
            self.assertEqual([evidence for *_, evidence in self.losses()], [[taken, died], [died]], near)

    def test_the_order_to_blow_up_in_a_fight_loses_nothing(self):
        for changes, ore, want in ({}, 0, {}), ({0: -700}, 0, {"equity:unidentified": 700}), ({1: 500}, 0, {"equity:unidentified": -500}), ({}, 2, {"equity:unidentified": 200, "asset:stock": 300}):
            world = self.fitted(module=False)
            if ore:
                self.ordered(world, "spacemolt/buy", ("expense:market_purchase", PAID, "cr", 500, "cash_realized"), (ORE, "revenue:purchase_volume:ore", "item:ore", 5, "cash_realized"))
                self.ordered(world, "spacemolt_battle/self_destruct", ("expense:casualty_or_disposal:ore", ORE, "item:ore", ore, "casualty_writeoff"))
            world.dies("pilot-1", ["fight", "fight"], changes)
            self.assertEqual(self.results(world)[0], {"asset:cash": 41_000 + sum(changes.values()) - 500 * (ore > 0), "asset:plant": 9000, **want})

    def test_a_late_answer_tells_no_second_death(self):
        for wait, first, then, gaps in (0, -700, 0, 0), (0, 0, -700, 0), (0, -200, -500, 0), (60_000, -700, 0, 1), (60_000, -200, -500, 1), (60_000, 0, -700, 0):
            world = self.fitted(module=False)
            asked = world.ask("spacemolt/self_destruct")
            world.unclear("pilot-1", asked, *([("equity:unattributed", PAID, "cr", -first, "audit_adjustment")] if first else []))
            world.at += wait
            world.dies("pilot-1", ["both"], {0: then}, **self.OWN)
            world.answer("pilot-1", asked, {}, "expense:casualty_or_disposal", "expense", -first)
            self.assertEqual([move[:3] for move in self.berths(world)[1:]], [(4000 + wait, "held:service", "out:lost")], (wait, first, then))
            self.assertEqual((classes(self.journal), unexplained(self.journal)), ({"asset:cash": 40_300, "equity:opening": -50_000, "expense:loss": 9700}, {}), (wait, first, then))
            self.assertEqual({(place, *accounts) for _, place, accounts, _ in self.losses()}, {("aurora", "expense:loss:self_destruct")})
            self.assertEqual(sum(entry["kind"] == "gap" for entry in self.journal), gaps)

    def test_a_late_answer_and_a_message_explain_the_money_of_a_death_once(self):
        paid = {"asset:cash": 43_300, "expense:loss": 9700, "revenue:recovery": -3000}
        for insured, first, (told, then), want, left in (
            (0, -900, ("both", 0), {"asset:cash": 40_100, "expense:loss": 9700, "equity:unidentified": 200}, [200]),
            (0, -500, ("both", 0), {"asset:cash": 40_500, "expense:loss": 9700, "equity:unidentified": -200}, [200]),
            (0, -200, ("told", -500), {"asset:cash": 40_300, "expense:loss": 9700}, []),
            (0, -300, ("told", -600), {"asset:cash": 40_100, "expense:loss": 9700, "equity:unidentified": 200}, [200]),
            (0, -700, ("both", -500), {"asset:cash": 39_800, "expense:loss": 9700, "equity:unidentified": 500}, [500]),
            (30, 2300, ("both", 0), paid, []), (30, 2000, ("both", 300), paid, []), (30, 2000, ("told", 300), paid, []),
            (30, 2600, ("both", 0), {**paid, "asset:cash": 43_600, "equity:unidentified": -300}, [300]),
        ):
            for wait in 0, 60_000:
                world = self.fitted(module=False)
                asked, way = world.ask("spacemolt/self_destruct"), 1 if first > 0 else -1
                world.unclear("pilot-1", asked, (*(PAID, "equity:unattributed")[::way], "cr", abs(first), "audit_adjustment"))
                world.at += wait
                world.dies("pilot-1", [told], {0: then}, **self.OWN, insurancePayout=insured)
                world.answer("pilot-1", asked, {}, *(("revenue:insurance_payout", "income") if first > 0 else ("expense:casualty_or_disposal", "expense")), abs(first))
                self.assertEqual((self.results(world)[0], sorted(unexplained(self.journal).values()), self.left_out["notes"]), (want, left, []), (insured, first, told, then, wait))
                self.assertEqual(sum(move[2] == "out:lost" for move in self.hulls()), 1)

    def test_an_order_that_was_sent_after_a_death_is_another_one(self):
        for sent, died, ships in (-1, None, 1), (0, None, 2), (-1, self.OWN, 1), (-1, self.SHOT, 2):
            world = self.fitted(module=False)
            asked = world.ask("spacemolt/self_destruct")
            asked["decisionAtMs"] = world.at + 1000 + sent
            world.dies("pilot-1", ["both" if died else "lost"], {}, **died or {})
            world.answer("pilot-1", asked, {}, "expense:casualty_or_disposal", "expense", 0)
            self.assertEqual(sum(move[2] == "out:lost" for move in self.berths(world)), ships, (sent, died))

    def test_what_lay_in_a_ship_comes_back_from_its_wreck_whoever_told_the_loss(self):
        world = self.fitted(module=False)
        self.ordered(world, "spacemolt/buy", ("expense:market_purchase", PAID, "cr", 500, "cash_realized"), (ORE, "revenue:purchase_volume:ore", "item:ore", 5, "cash_realized"))
        self.ordered(world, "spacemolt/self_destruct", ("expense:casualty_or_disposal:ore", ORE, "item:ore", 3, "casualty_writeoff"))
        world.fact("pilot-1", "ship_lost", {"events": [{"name": "player_died", "detail": {"wreckId": "wreck-1"}}]}, [("expense:casualty_or_disposal:ore", ORE, "item:ore", 2, "casualty_writeoff")])
        for units in 4, 2:
            world.fact("pilot-1", "command", {**world.command("spacemolt_salvage", "loot_wreck"), "args": {"id": "wreck-1"}}, [(ORE, "revenue:combat_salvage:ore", "item:ore", units, "cash_realized")])
        self.assertEqual(self.results(world), ({"asset:cash": 40_500, "expense:loss": 9500, "asset:stock": 500, "revenue:recovery": -500}, {"ore hold:pilot-1": 6}))
        back = [[(one["of"], one["units"]) for one in event["data"]["goods"]] for event in read_lines(self.folder / "events.ndjson") if event["data"].get("how") == "recovered"]
        self.assertEqual(back, [[("postgres:4/lose/self_destruct", "3"), ("postgres:5/lose/self_destruct", "1")], [("postgres:5/lose/self_destruct", "1")]])

    def test_what_comes_with_the_money_of_a_death_is_told_apart(self):
        bounty, trade = World.felled(5), {"name": "trade_complete", "detail": {"tradeId": "trade-1"}}
        for died, message, change, want in (
            ({"insurancePayout": 30}, bounty, 3500, {"expense:loss": 9000, "revenue:recovery": -3000, "revenue:service": -500}),
            ({"cloneCost": 7}, trade, -1200, {"expense:loss": 9700, "expense:aid": 500}),
            ({"cloneCost": 7}, bounty, -200, {"expense:loss": 9700, "revenue:service": -500}),
            ({"cloneCost": 5}, bounty, 0, {"expense:loss": 9500, "revenue:service": -500}),
            ({"cloneCost": 3}, bounty, 200, {"expense:loss": 9300, "revenue:service": -500}),
            ({"insurancePayout": 30, "cloneCost": 7}, bounty, 2800, {"expense:loss": 9700, "revenue:recovery": -3000, "revenue:service": -500}),
            ({"insurancePayout": 30}, trade, 2500, {"expense:loss": 9000, "revenue:recovery": -3000, "expense:aid": 500}),
        ):
            for told in ["both"], ["told"]:
                for where in "with", "before", "after":
                    world = self.fitted(module=False)
                    Said().offers(world, "pilot-1", "vega", offer_credits=5)
                    if where == "before":
                        world.fact("pilot-1", "observed", {"events": [message]}, [])
                    world.dies("pilot-1", told, {0: change}, {0: [message] * (where == "with")}, **died)
                    if where == "after":
                        world.fact("pilot-1", "observed", {"events": [message]}, [])
                    self.assertEqual(self.results(world)[0], {"asset:cash": 41_000 + change, **want}, (told, where))
                    self.assertEqual((unexplained(self.journal), self.left_out["notes"]), ({}, []))

    def test_random_deaths_cost_what_their_messages_say(self):
        for seed in range(150):
            fate = Fate(seed)
            with self.subTest(seed=seed):
                self.assertEqual((self.results(fate)[0], unexplained(self.journal), self.left_out["notes"]), (fate.sums_wanted, {}, []))
                self.assertEqual(sum(move[2] == "out:lost" for move in self.hulls()), 1)

    def test_a_loss_and_two_trades_in_one_reading_are_told_once_each(self):
        locker, module = "stock:pilot_storage:pilot-1:aurora:module", "expense:casualty_or_disposal:module"
        for payload, moves, want, held in (
            ({"events": [{"name": "player_died", "detail": self.SHOT}]}, [(PAID, "revenue:insurance_payout", "cr", 2500, "casualty_writeoff")],
             {"asset:cash": 39_800 + 2500, "expense:loss": 10_700, "revenue:recovery": -3000}, {}),
            (World.command(None, "spacemolt_ship", "scrap_ship", scrapped_ship_id="ship-2", modules_to_storage=[{"module_type": "module"}]), [(locker, module, "item:module", 1, "cash_realized")],
             {"asset:cash": 39_800, "expense:impairment": 9000, "asset:stock": 1200}, {"module locker:aurora": 1}),
            (World.command(None, "spacemolt_ship", "refit_ship", modules_returned=1), [], {"asset:cash": 39_800, "asset:plant": 9000, "asset:stock": 1200}, {"module locker:aurora": 1}),
        ):
            for first in True, False:
                world, sold = self.fitted(), [("expense:cogs_volume:ore", ORE, "item:ore", 3, "cash_realized"), (PAID, "revenue:market_sale", "cr", 900, "cash_realized")]
                world.fact("pilot-1", "command", world.command("spacemolt", "mine"), [(ORE, "revenue:extraction_volume:ore", "item:ore", 3, "cash_realized")])
                fills = Fills.told(("sell", "ore", 1, 5, "kestrel"), ("sell", "ore", 2, 2, "vega"))
                world.fact("pilot-1", "ship_lost" if "tool" not in payload else "command", {**payload, "events": [*payload["events"], *fills]}, [*sold, *moves] if first else [*moves, *sold])
                self.assertEqual(self.results(world), ({**want, "asset:cash": want["asset:cash"] + 900, "revenue:goods": -900}, held))
                self.assertEqual((sorted(entry["at"].get("party") for entry in self.journal_of("sell")), unexplained(self.journal), self.left_out["notes"]), (["kestrel", "vega"], {}, []))
                self.assertFalse({entry["at"].get("party") for entry in self.journal if entry["kind"] != "sell"} & {"kestrel", "vega"})

    def test_a_reading_that_tells_of_two_deaths_says_so(self):
        world = self.fitted(module=False)
        world.fact("pilot-1", "ship_lost", {"events": [{"name": "player_died", "detail": died} for died in (self.OWN, self.SHOT)]}, [(PAID, "revenue:insurance_payout", "cr", 2500, "casualty_writeoff")])
        self.assertEqual(self.results(world)[0], {"asset:cash": 43_500, "expense:loss": 9500, "revenue:recovery": -3000})
        self.assertEqual(self.left_out["notes"], [{"note": "one reading tells of several deaths, and only the last one is in the books", "times": "1"}])

    def test_a_ship_that_blew_itself_up_is_not_paid_for(self):
        for order, want in (True, {"revenue:grant": -5200}), (False, {"revenue:recovery": -5200}):
            world = World(["pilot-1"], 5800)
            world.insure("pilot-1", 1000)
            world.dies("pilot-1", ["order"] if order else ["lost"], {0: 5200})
            self.assertEqual(self.after(world), {"asset:cash": 10_000, "equity:opening": -5800, "expense:premium": 1000, **want})

    def test_a_scrapped_ship_leaves_what_its_answer_names(self):
        module, locker, back = [{"module_type": "module"}], "stock:pilot_storage:pilot-1:aurora:", ("asset:cash", 39_800)
        for details, want, held in (
            ({"modules_to_storage": module, "cargo_to_storage": [{"item_id": "ore", "quantity": 3}]},
             {"expense:impairment": 9000, "asset:stock": 1200}, {"module locker:aurora": 1, "ore locker:aurora": 3}),
            ({"modules_to_storage": []}, {"expense:impairment": 10_200}, {}),
            ({}, {"expense:impairment": 9000, "equity:unidentified": 1200}, {}),
        ):
            for look in "never", "with", "later":
                world = self.fitted()
                self.ordered(world, "spacemolt_ship/switch_ship", active_ship_id="ship-1", stored_ship_id="ship-2")
                seen = [(f"{locker}{name.split()[0]}", amount) for name, amount in held.items()] if look != "never" else []
                arrived = [(place, f"expense:casualty_or_disposal:{place.split(':')[-1]}", f"item:{place.split(':')[-1]}", amount, "cash_realized") for place, amount in seen]
                self.ordered(world, "spacemolt_ship/scrap_ship", *(arrived if look == "with" else []), scrapped_ship_id="ship-2", **details)
                if look == "later":
                    world.fact("pilot-1", "observed", {}, [(place, f"equity:opening_balance:{place.split(':')[-1]}", *rest[:2], "starter_capital") for place, _, *rest in arrived])
                self.assertEqual(self.results(world), (dict([back]) | want, held), (details, look))
                ahead = {row["unit"]: int(row["amount"]) for row in self.left_out["booked_before_seen"]}
                self.assertEqual(ahead, {f"item:{name.split()[0]}": amount for name, amount in held.items()} if look == "never" else {})

    def test_a_scrapped_ship_leaves_as_many_modules_as_it_had_and_its_answer_names(self):
        rack, hold, locker = "expense:ship_fitting:module", "stock:pilot_cargo:pilot-1:module", "stock:pilot_storage:pilot-1:aurora:module"
        for fitted, parked, listed, seen, impaired, stock, missing, left, ahead in (
            (1, True, 2, 0, 9000, 1200, 0, 2, 2), (2, True, 1, 0, 9850, 850, 0, 1, 1), (2, True, 2, 1, 9000, 1700, 0, 2, 1), (2, True, 1, 2, 9000, 1700, 0, 2, 0),
            (1, False, 1, 0, 9000, 0, 1200, 0, 0), (1, False, 0, 0, 10_200, 0, 0, 0, 0), (2, False, 1, 0, 9850, 0, 850, 0, 0), (1, False, 2, 0, 9000, 0, 1200, 0, 0),
        ):
            world = self.fitted()
            if fitted > 1:
                self.ordered(world, "spacemolt/buy", ("expense:market_purchase", PAID, "cr", 500, "cash_realized"), (hold, "revenue:purchase_volume:module", "item:module", 1, "cash_realized"))
                self.ordered(world, "spacemolt/install_mod", (rack, hold, "item:module", 1, "cash_realized"))
            self.ordered(world, "spacemolt_ship/switch_ship", active_ship_id="ship-1", **({"stored_ship_id": "ship-2"} if parked else {}))
            arrived = [(locker, "expense:casualty_or_disposal:module", "item:module", seen, "cash_realized")] if seen else []
            self.ordered(world, "spacemolt_ship/scrap_ship", *arrived, scrapped_ship_id="ship-2", modules_to_storage=[{"module_type": "module"}] * listed)
            if left:
                world.inspect("pilot-1", {"module": str(left)}, "personal_storage", "pilot-1")
            cash = 39_800 if fitted == 1 else 39_300
            self.assertEqual(self.results(world), (
                some({"asset:cash": cash, "expense:impairment": impaired, "asset:stock": stock, "equity:unidentified": missing}), some({"module locker:aurora": left})),
                (fitted, parked, listed, seen))
            self.assertEqual([event["at"]["lot"] for event in read_lines(self.folder / "events.ndjson") if event["kind"] == "close"], ["fitted:pilot-1:ship-2"] * (impaired > 9000) + ["ship:ship-2"])
            self.assertEqual(([int(row["amount"]) for row in self.left_out["booked_before_seen"]], disagreed(self.journal)), ([ahead] if ahead else [], {}))

    def test_a_refit_puts_modules_and_cargo_into_the_locker(self):
        for answer, held in (({"modules_returned": 1}, {"module locker:aurora": 1, "ore locker:aurora": 5}), ({"modules_returned": 0}, {"module fitted": 1, "ore locker:aurora": 5}),
                             ({}, {"module fitted": 1, "ore locker:aurora": 5})):
            world, hold = self.fitted(ship=False), "stock:pilot_cargo:pilot-1:ore"
            self.ordered(world, "spacemolt/mine", (hold, "revenue:extraction_volume:ore", "item:ore", 5, "cash_realized"))
            self.ordered(world, "spacemolt_ship/refit_ship", ("expense:ship_fitting:ore", hold, "item:ore", 5, "cash_realized"), **answer, cargo_returned=5)
            self.assertEqual(self.results(world)[1], held)
        world = self.fitted(ship=False)
        self.ordered(world, "spacemolt_ship/refit_ship", modules_returned=1)
        self.assertEqual(self.results(world)[1], {"module locker:aurora": 1})

    def test_a_loss_has_the_cause_that_the_message_names(self):
        for cause, account in ("hazard", "hazard"), ("wildlife", "wildlife"), ("meteor", "casualty"), (None, "casualty"):
            world = self.fitted(module=False)
            world.dies("pilot-1", ["both"], {0: -500}, cause=cause, cloneCost=5)
            self.assertEqual(self.results(world)[0], {"asset:cash": 40_500, "expense:loss": 9500})
            self.assertEqual([accounts for _, _, accounts, _ in self.losses()], [{f"expense:loss:{account}"}])

    def blamed(self):
        return {entry["at"].get("party") for entry in self.journal if any(end["account"].startswith("expense:loss") for move in entry["moves"] for end in (move["from"], move["to"]))}

    def test_a_loss_names_who_did_it_if_the_message_says_so(self):
        for died, party in (
            ({"cause": "combat", "killerName": "Vega Trader", "killerId": "player-9"}, "Vega.20Trader"), ({"cause": "combat", "killerId": "player-9"}, "player-9"), ({"killerName": "vega"}, "vega"),
            ({"cause": "pirate", "killerName": "vega", "killerId": "pirate-9"}, "pirates"), ({"cause": "wildlife", "killerName": "Moth"}, "wildlife"), ({"cause": "police", "killerName": "Patrol"}, "empire"),
            ({"cause": "hazard", "killerName": "Radiation"}, None), ({"cause": "self_destruct", "killerName": "vega"}, None), ({"cause": "combat"}, None), ({}, None),
        ):
            for told, shown in (["both"], 0), (["look", "both"], 0), (["lost", "told"], 0), (["lost", "told"], 1), (["told", "lost"], 1):
                world = self.fitted(module=False)
                world.dies("pilot-1", told, {shown: -500}, cloneCost=5, **died)
                self.assertEqual((self.results(world)[0], self.blamed(), self.left_out["notes"]), ({"asset:cash": 40_500, "expense:loss": 9500}, {party}, []), (died, told, shown))

    def test_a_captured_ship_names_who_took_it(self):
        for taken, party in (
            ({"captorKind": "player", "captorUsername": "vega", "captorId": "player-9"}, "vega"), ({"captorKind": "player", "captorId": "player-9"}, "player-9"), ({"captorUsername": "vega"}, "vega"),
            ({"captorKind": "pirate", "captorUsername": "vega"}, "pirates"), ({"captorKind": "npc", "captorUsername": "Patrol"}, "npcs"), ({}, None),
        ):
            world = self.fitted(module=False)
            world.fact("pilot-1", "observed", {"events": [{"name": "ship_captured", "detail": {"formerOwnerId": "pilot-1", **taken}}]}, [])
            self.assertEqual((self.results(world)[0], self.blamed()), ({"asset:cash": 41_000, "expense:loss": 9000}, {party}), taken)
        world = self.fitted(module=False)
        world.dies("pilot-1", ["told"], {}, {0: [{"name": "ship_captured", "detail": {"formerOwnerId": "kestrel", "captorKind": "player", "captorUsername": "drifter"}}]}, cause="combat", killerName="vega")
        self.assertEqual((self.results(world)[0], self.blamed()), ({"asset:cash": 41_000, "expense:loss": 9000}, {"vega"}))

    def test_one_of_our_own_who_destroys_a_ship_is_noted_and_stays_a_member(self):
        for event in {"name": "player_died", "detail": {"cause": "combat", "killerName": "pilot-2"}}, {"name": "ship_captured", "detail": {"formerOwnerId": "pilot-1", "captorKind": "player", "captorUsername": "pilot-2"}}:
            world = self.fitted(module=False)
            world.pilots.append("pilot-2")
            world.fact("pilot-1", "observed", {"events": [event]}, [])
            self.assertEqual((self.results(world)[0], self.blamed(), self.left_out["notes"]), (
                {"asset:cash": 41_000, "expense:loss": 9000}, {None}, [{"note": "one of our own pilots destroyed or took what was lost", "times": "1"}]))
            self.assertIn({"id": "pilot-2", "kind": "member"}, json.loads((self.folder / "policy.json").read_text())["parties"])

    def test_a_loss_is_booked_where_the_wreck_lies(self):
        for died, place in ({"wreckPoiId": "belt-7", "wreckSystemId": "system-9"}, "belt-7"), ({"wreckSystemId": "system-9"}, "system-9"), ({}, "aurora"):
            world = self.fitted()
            world.fact("pilot-1", "ship_lost", {"events": [{"name": "player_died", "detail": died}]}, [])
            self.results(world)
            self.assertEqual([entry["at"]["place"] for entry in self.journal if entry["kind"] == "lose"], [place])

    def test_a_loss_belongs_to_the_order_that_its_pilot_worked_on(self):
        for cargo, tagged, purpose in (0, None, "order-1"), (2, "order-2", "order-2"), (2, None, None):
            world, hold = self.fitted(), "stock:pilot_cargo:pilot-1:ore"
            if cargo:
                self.ordered(world, "spacemolt/buy", ("expense:market_purchase", PAID, "cr", 200, "cash_realized"), (hold, "revenue:purchase_volume:ore", "item:ore", cargo, "cash_realized"))
            id = world.fact("pilot-1", "ship_lost", {}, [("expense:casualty_or_disposal:ore", hold, "item:ore", cargo, "casualty_writeoff")] if cargo else [])
            world.mark(id, order_id="order-1")
            for _, row in world.postings:
                if row["event_id"] == id:
                    row["order_id"] = tagged
            self.results(world)
            self.assertEqual([entry["at"].get("purpose") for entry in self.journal if entry["kind"] == "lose"], [purpose])
        for ore, money, purpose in (None, "order-2", "order-2"), ("order-2", None, "order-2"), ("order-2", "order-3", None):
            world, hold = self.fitted(module=False), "stock:pilot_cargo:pilot-1:ore"
            self.ordered(world, "spacemolt/mine", (hold, "revenue:extraction_volume:ore", "item:ore", 2, "cash_realized"))
            id = world.fact("pilot-1", "ship_lost", {"events": [{"name": "player_died", "detail": self.SHOT}]}, [
                ("expense:casualty_or_disposal:ore", hold, "item:ore", 2, "casualty_writeoff"), (PAID, "revenue:insurance_payout", "cr", 2500, "casualty_writeoff")])
            for _, row in world.postings:
                if row["event_id"] == id:
                    row["order_id"] = ore if row["unit"] == "item:ore" else money
            self.assertEqual(self.results(world)[0], {"asset:cash": 43_500, "expense:loss": 9500, "revenue:recovery": -3000})
            self.assertEqual({entry["at"].get("purpose") for kind in ("lose", "collect") for entry in self.journal_of(kind)}, {purpose})

    def test_what_our_own_wreck_gives_back_is_no_loot(self):
        for named, recovered in (True, 5), (False, 0):
            world = World(["pilot-1"], 50_000)
            self.ordered(world, "spacemolt/buy", ("expense:market_purchase", PAID, "cr", 500, "cash_realized"), (ORE, "revenue:purchase_volume:ore", "item:ore", 5, "cash_realized"))
            world.fact("pilot-1", "ship_lost", {"events": [{"name": "player_died", "detail": {"wreckId": "wreck-1"} if named else {}}]}, [
                ("expense:casualty_or_disposal:ore", ORE, "item:ore", 5, "casualty_writeoff")])
            for units, args, details in (3, {"id": "wreck-1"}, {}), (4, {}, {"wreck_id": "wreck-1"}), (1, {}, {}), (2, {"id": "wreck-2"}, {}):
                payload = {**world.command("spacemolt_salvage", "loot_wreck", **details), "args": args}
                world.fact("pilot-1", "command", payload, [(ORE, "revenue:combat_salvage:ore", "item:ore", units, "cash_realized")])
            back = 100 * recovered
            self.assertEqual(self.results(world), (some({"asset:cash": 49_500, "expense:loss": 500, "asset:stock": back, "revenue:recovery": -back}), {"ore hold:pilot-1": 10}))
            came = Counter()
            for move in (move for entry in self.journal for move in entry["moves"] if move["unit"] == "item:ore"):
                came[move["from"]["account"]] += int(move["amount"])
            self.assertEqual((came["in:salvaged"], came["in:looted"]), (recovered, 10 - recovered))

    def test_what_is_thrown_overboard_is_ours_first_and_never_what_another_pilot_carries(self):
        world = self.fitted()
        world.pilots.append("pilot-2")
        carried = {"pilot-1": ("shipment-1", 4), "pilot-2": ("shipment-3", 3)}
        self.ordered(world, "spacemolt/buy", ("expense:market_purchase", PAID, "cr", 500, "cash_realized"), (WATER, "revenue:purchase_volume:water", "item:water", 5, "cash_realized"))
        for pilot, (shipment, units) in sorted(carried.items(), reverse=True):
            world.fact(pilot, "command", world.command("spacemolt_shipping", "accept", shipment_id=shipment), [
                (f"stock:pilot_cargo:{pilot}:water", "stock:carried_freight:water", "item:water", units, "internal_transfer")])
        for units in 7, 1:
            self.ordered(world, "spacemolt/jettison", ("expense:casualty_or_disposal:water", WATER, "item:water", units, "cash_realized"))
        self.assertEqual(self.results(world), (
            {"asset:cash": 39_300, "asset:plant": 10_200, "expense:loss": 500}, {"module fitted": 1, "water hold:pilot-1": 1, "water hold:pilot-2": 3}))

    def test_what_a_mission_hands_out_goes_back_to_it(self):
        world = World(["pilot-1"], 5000)
        for _ in range(2):
            self.ordered(world, "spacemolt/accept_mission", (WATER, "revenue:mission_reward:water", "item:water", 3, "cash_realized"), mission_id="mission-1")
        self.ordered(world, "spacemolt/complete_mission", ("expense:cogs_volume:water", WATER, "item:water", 2, "cash_realized"), mission_id="mission-1")
        self.assertEqual(self.results(world), ({"asset:cash": 5000}, {"water hold:pilot-1": 4}))
        self.assertEqual([entry["at"]["lot"] for entry in self.journal if entry["kind"] == "begin"], ["entrusted:mission-1", "entrusted:postgres:3/2"])
        self.ordered(world, "spacemolt/abandon_mission", ("expense:mission_forfeit:water", WATER, "item:water", 4, "cash_realized"), mission_id="mission-1")
        self.assertEqual(self.results(world), ({"asset:cash": 5000}, {}))
        self.assertEqual([entry["at"]["lot"] for entry in self.journal if entry["kind"] == "close"], ["entrusted:mission-1", "entrusted:postgres:3/2"])

    def test_a_mission_takes_our_own_goods_and_not_the_freight_of_others(self):
        world = World(["pilot-1"], 5000)
        self.ordered(world, "spacemolt/buy", ("expense:market_purchase", PAID, "cr", 300, "cash_realized"), (WATER, "revenue:purchase_volume:water", "item:water", 3, "cash_realized"))
        self.ordered(world, "spacemolt_shipping/accept", (WATER, "stock:carried_freight:water", "item:water", 5, "internal_transfer"), shipment_id="shipment-1")
        self.ordered(world, "spacemolt/complete_mission", ("expense:cogs_volume:water", WATER, "item:water", 3, "cash_realized"), mission_id="mission-1")
        self.assertEqual(self.results(world), ({"asset:cash": 4700, "expense:goods": 300}, {"water hold:pilot-1": 5}))

    def test_a_wallet_lifted_to_the_floor_is_help_and_not_insurance(self):
        for cash, change, died, want in (
            (4800, 5200, None, {"revenue:grant": -5200}),
            (4800, 6000, None, {"revenue:recovery": -6000}),
            (4800, 5200, {"insurancePayout": 30, "cloneCost": 0}, {"revenue:recovery": -3000, "revenue:grant": -2200}),
            (4800, 5200, {"insurancePayout": 0, "cloneCost": 5}, {"revenue:grant": -5700, "expense:loss": 500}),
            (20_000, 25_000, {"insurancePayout": 250, "cloneCost": 0}, {"revenue:recovery": -25_000}),
            (20_000, 24_000, {"insurancePayout": 250, "cloneCost": 0}, {"revenue:recovery": -25_000, "equity:unidentified": 1000}),
            (20_000, 26_000, {"insurancePayout": 250, "cloneCost": 0}, {"revenue:recovery": -25_000, "equity:unidentified": -1000}),
            (20_000, -700, {"insurancePayout": 0, "cloneCost": 5, "selfDestructFee": 2}, {"expense:loss": 700}),
            (20_000, -700, {"cloneCost": 5}, {"expense:loss": 500, "equity:unidentified": 200}),
            (20_000, 25_000, {"insurancePayout": 250}, {"revenue:recovery": -25_000}),
            (20_000, -700, None, {"expense:loss": 700}),
        ):
            world = World(["pilot-1"], cash)
            world.lose("pilot-1", change, died)
            sums = self.after(world)
            self.assertEqual({code: amount for code, amount in sums.items() if not code.startswith("asset:") and code != "equity:opening"}, want)

    def test_an_insured_ship_is_paid_for_also_when_that_makes_a_round_sum(self):
        world = World(["pilot-1"], 5800)
        world.insure("pilot-1", 1000)
        world.lose("pilot-1", 5200)
        self.assertEqual(self.after(world), {"asset:cash": 10_000, "equity:opening": -5800, "expense:premium": 1000, "revenue:recovery": -5200})
        world = World(["pilot-1"], 5800)
        world.insure("pilot-1", 1000)
        world.lose("pilot-1", 5200, {"insurancePayout": 30, "cloneCost": 2})
        self.assertEqual(self.after(world), {"asset:cash": 10_000, "equity:opening": -5800, "expense:premium": 1000, "expense:loss": 200, "revenue:recovery": -3000, "revenue:grant": -2400})

    def test_a_bounty_in_the_reading_of_a_death_does_not_hide_the_help(self):
        world = World(["pilot-1"], 4800)
        world.fact("pilot-1", "ship_lost", {"events": [{"name": "player_died", "detail": {"insurancePayout": 0, "cloneCost": 5}}, {"name": "pirate_destroyed", "detail": {"creditsEarned": 7}}]}, [
            (PAID, "revenue:insurance_payout", "cr", 5200, "casualty_writeoff")])
        self.assertEqual(self.after(world), {"asset:cash": 10_000, "equity:opening": -4800, "expense:loss": 500, "revenue:service": -700, "revenue:grant": -5000})

    def test_a_late_answer_names_no_more_than_the_message_also_when_help_came(self):
        world = World(["pilot-1"], 5000)
        asked = world.ask("spacemolt/self_destruct")
        world.unclear("pilot-1", asked, ("equity:unattributed", PAID, "cr", 900, "audit_adjustment"))
        world.at += 60_000
        world.dies("pilot-1", ["both"], {0: 5900}, **self.OWN)
        world.answer("pilot-1", asked, {}, "expense:casualty_or_disposal", "expense", 900)
        self.assertEqual(self.after(world), {"asset:cash": 10_000, "equity:opening": -5000, "expense:loss": 700, "revenue:grant": -5900, "equity:unidentified": 200})

    def test_a_fare_that_ecdysis_books_itself_is_not_taken_for_the_money_of_a_death(self):
        for died, change, fare, want in (self.OWN, -700, 700, {"expense:loss": 9700}), ({"cause": "pirate", "cloneCost": 0, "insurancePayout": 2}, 200, 900, {"expense:loss": 9000, "revenue:recovery": -200}):
            world = self.fitted(module=False)
            world.dies("pilot-1", ["look"], {0: change})
            world.fact("pilot-1", "command", {**world.command("spacemolt", "dock"), "events": [{"name": "player_died", "detail": died}, {"name": "passenger_arrivals", "detail": {"fareCollected": 7}}]}, [
                (PAID, "revenue:passenger_fare", "cr", fare, "cash_realized")])
            self.assertEqual((self.results(world)[0], unexplained(self.journal)), ({"asset:cash": 41_000 + change + fare, **want, "revenue:service": -fare}, {}))


class Counts(Books):
    def events(self, tables, kind):
        return {event["id"]: event for event in convert([tables], "lantern")[0] if event["kind"] == kind}

    def test_counts_agree_with_the_books_and_find_what_ecdysis_never_books(self):
        more = {("postgres:207/count/v2", "item:ore", "aurora"): -1, ("postgres:207/count/v2", "item:steel", "aurora"): 2}
        for path, found in ((STORY, {}), (LATER, {}), (RULES, more)):
            journal, _ = self.booked(read(path))
            self.assertGreater(len(counted(journal)), 5, path.name)
            self.assertEqual(disagreed(journal), found, path.name)

    def test_what_nobody_counted_is_said(self):
        self.booked(read(STORY))
        statement = json.loads(needs(self, "close", self.folder / "journal.ndjson", self.folder / "policy.json"))
        self.assertEqual(sorted((doubt["unit"], doubt["amount"], doubt["place"]) for doubt in statement["doubts"] if doubt["kind"] == "uncounted"),
                         [("item:ship", "1", "aurora"), ("item:smelter", "1", "foundry"), ("item:station", "1", "aurora"), ("item:steel", "1", "foundry"), ("item:water", "6", "borealis")])

    def test_the_treasury_is_counted_when_somebody_read_it(self):
        counts = self.events(read(STORY), "count")
        self.assertEqual({id: event["data"]["cash"][0]["amount"] for id, event in counts.items() if event["data"].get("cash", [{}])[0].get("place") == "treasury"}, {
            "postgres:7/count": "500000", "postgres:43/count": "541205", "postgres:58/count": "524055", "postgres:68/count": "523355",
            "postgres:73/count": "524455", "postgres:83/count": "524455"})
        self.assertEqual(counts["postgres:83/count"]["effectiveMs"], str(START + 3 * HOUR + 5 * 60_000))

    def test_the_tank_of_a_station_is_not_ours(self):
        tables = read(STORY)
        tank = [row for row in tables["storage_observation_latest"] if row["owner_id"] == "station"]
        self.assertEqual([row["quantities_json"] for row in tank], [{"fuel": "400", "max_fuel": "1000"}])
        bunker = [one for event in self.events(tables, "count").values() for one in event["data"].get("goods", []) if one.get("place") == "bunker:aurora"]
        self.assertEqual(bunker, [{"item": "fuel", "units": "78", "place": "bunker:aurora"}])
        self.assertNotIn("max_fuel", json.dumps(convert([tables], "lantern")))

    def opened(self, tables):
        found = {}
        for id, event in self.events(tables, "open").items():
            places = {one["place"] for one in event["data"].get("balances", []) + event["data"].get("goods", []) if "place" in one}
            found[id] = event["evidence"], sorted(places)
        return found

    def test_an_opening_rests_on_the_first_look_and_is_asserted_otherwise(self):
        self.assertEqual(self.opened(read(LATER)), {
            "opening/open": ([], ["aurora", "borealis", "bunker:aurora", "elsewhere", "prior-cash", "treasury", "wallet:pilot-2"]),
            "opening/open/postgres:48": (["postgres:48"], ["tank:pilot-1", "wallet:pilot-1"]),
            "opening/open/postgres:58": (["postgres:58"], ["treasury"]),
            "opening/open/postgres:60": (["postgres:60"], ["hold:pilot-3", "tank:pilot-3", "wallet:pilot-3"]),
            "opening/open/postgres:63": (["postgres:63"], ["hold:pilot-2", "tank:pilot-2"]),
            **LOST_SHIP,
        })

    def test_a_first_look_vouches_for_the_opening_unless_something_was_missing(self):
        for change, resting, more, wrong in (
            (1, ["tank:pilot-1", "wallet:pilot-1"], {"postgres:48/open": (["postgres:48"], ["wallet:pilot-1"]), **LOST_SHIP}, {("postgres:79/count", "cr", "wallet:pilot-1"): -1}),
            (-1, ["tank:pilot-1"], LOST_SHIP, {("postgres:48/count", "cr", "wallet:pilot-1"): -1, ("postgres:79/count", "cr", "wallet:pilot-1"): 1}),
        ):
            tables = read(LATER)
            first = next(row for row in tables["sights"] if row["event_id"] == "postgres:48")
            first["credits_centi"] = str(int(first["credits_centi"]) + change)
            found = self.opened(tables)
            self.assertEqual("wallet:pilot-1" in found["opening/open"][1], change < 0)
            self.assertEqual(found["opening/open/postgres:48"], (["postgres:48"], resting))
            self.assertEqual({id: how for id, how in found.items() if not id.startswith("opening/")}, more)
            self.assertEqual(disagreed(self.booked(tables)[0]), wrong)

    def test_a_count_waits_for_the_look_that_proves_what_was_there(self):
        for more in 0, 1:
            tables = read(LATER)
            clocks = {row["seq"]: row for row in tables["game_facts"]}
            clocks["48"]["received_at_ms"] = str(int(clocks["79"]["received_at_ms"]) + 1000)
            for row in tables["sights"]:
                row["credits_centi"] = str(int(row["credits_centi"]) + more * (row["pilot_id"] == "pilot-1"))
            journal, _ = self.booked(tables)
            counts = [entry["id"] for entry in journal if "wallet:pilot-1" in json.dumps(entry) and entry["kind"] == "count"]
            self.assertEqual((disagreed(journal), counts), ({}, ["postgres:48/count", "postgres:79/count"]), more)
        world = World([], 0)
        for known in world.at + 60_000, None:
            world.fact("pilot-1", "observed", {}, [], known=known)
        tables = world.tables()
        for row in tables["sights"]:
            row["cargo_json"] = {"water": "12"}
        journal, _ = self.booked(tables)
        self.assertEqual((disagreed(journal), [entry["id"] for entry in journal if entry["kind"] == "count"]), ({}, ["postgres:1/count", "postgres:2/count"]))

    def test_the_first_count_of_a_store_completes_the_opening(self):
        store = "stock:lockbox:aurora:water"
        for wait in 0, 2 * HOUR:
            for moved, seen, opened, missing in (0, 12, 12, 0), (10, 40, 30, 0), (10, 4, 0, 6), (-10, 40, 50, 0):
                world = World(["pilot-1"], 5000)
                world.at += wait
                world.fact("pilot-1", "command", world.command("spacemolt", "mine"), [(WATER, "revenue:extraction_volume:water", "item:water", 10, "cash_realized")])
                if moved:
                    world.fact("pilot-1", "command", world.command("spacemolt_storage", "move"), [(*(store, WATER)[::1 if moved > 0 else -1], "item:water", 10, "internal_transfer")])
                world.inspect("pilot-1", {"water": str(seen)})
                journal, _ = self.booked(world.tables())
                sums, opens = Counter(), {entry["effectiveMs"] for entry in journal if entry["kind"] == "open"}
                for move in (move for entry in journal for move in entry["moves"] if move["unit"] == "item:water"):
                    sums[move["from"]["account"]] -= int(move["amount"])
                    sums[move["to"]["account"]] += int(move["amount"])
                have = {account: amount for account, amount in sums.items() if account in ("in:opening", "in:found", "out:missing") and amount}
                self.assertEqual((have, opens), (some({"in:opening": -opened, "out:missing": missing}), {str(START - 1)}), (wait, moved, seen))

    def test_the_first_count_of_a_locker_completes_what_a_new_pilot_brought(self):
        world = World(["pilot-1", "pilot-2"])
        world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 5000, "starter_capital")])
        world.at = START + 2 * HOUR
        joined = world.fact("pilot-2", "command", {}, [("asset:pilot_wallet:pilot-2", "equity:opening_balance", "cr", 700, "starter_capital")])
        came = world.at
        world.at += HOUR
        for pilot in world.pilots:
            world.stores.clear()
            world.inspect(pilot, {"water": "7"}, "personal_storage", pilot)
            told = [(event["id"], event["kind"], event["effectiveMs"], event["at"].get("party")) for event in convert([world.tables()], "lantern")[0] if "goods" in event["data"] and event["kind"] != "count"]
            self.assertEqual(told, [(f"postgres:{world.seq}/open", "open", str(START - 1), None)] if pilot == "pilot-1" else [(f"postgres:{world.seq}/gain", "gain", str(came), "pilot-2")])
        self.assertEqual(classes(self.booked(world.tables())[0]), {"asset:cash": 5700, "equity:opening": -5000, "equity:contributed": -700})

    def test_an_offer_that_is_seen_late_was_there_when_its_pilot_came(self):
        for pilot, later in ("pilot-1", 3), ("pilot-2", 2), ("pilot-2", 3):
            world = World(["pilot-1", "pilot-2"])
            world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 5000, "starter_capital")])
            world.at = START + 2 * HOUR
            world.fact("pilot-2", "command", {}, [("asset:pilot_wallet:pilot-2", "equity:opening_balance", "cr", 700, "starter_capital")])
            came = START - 1 if pilot == "pilot-1" else world.at
            world.at = START + later * HOUR
            seen = world.fact(pilot, "observed", {}, [
                (f"asset:escrow:pilot:{pilot}", "equity:opening_balance", "cr", 300, "starter_capital"), (f"stock:market_escrow:{pilot}:aurora:water", "equity:opening_balance:water", "item:water", 5, "starter_capital")])
            told = [event for event in convert([world.tables()], "lantern")[0] if event["id"].startswith(f"{seen}/") and event["kind"] != "count"]
            self.assertEqual(sorted((event["kind"], event["effectiveMs"]) for event in told), sorted((kind, str(came)) for kind in (("open",) if pilot == "pilot-1" else ("gain", "collect")) + ("begin", "begin")))
            sums = classes(self.booked(world.tables())[0])
            self.assertEqual(sums, {"asset:cash": 5700, "asset:restricted": 300, **({"equity:opening": -5300, "equity:contributed": -700} if pilot == "pilot-1" else {"equity:opening": -5000, "equity:contributed": -1000})})

    def test_money_that_is_first_seen_after_a_day_was_found_and_goods_were_there(self):
        treasury, bids, store = "asset:faction_treasury", "asset:escrow:pilot:{}", "stock:pilot_storage:{}:aurora:water"
        for pilot, account, wait, how in (
            (None, treasury, DAY - 1, "opening"), (None, treasury, DAY, "unidentified"), ("pilot-1", bids, DAY - 1, "opening"), ("pilot-1", bids, DAY, "unidentified"),
            ("pilot-2", bids, 2 * HOUR + DAY, "contributed"), ("pilot-2", bids, 2 * HOUR + DAY + 1, "unidentified")):
            world = World(["pilot-1", "pilot-2"])
            world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 5000, "starter_capital")])
            for at, who, rows in (
                (START + 2 * HOUR, "pilot-2", [("asset:pilot_wallet:pilot-2", "equity:opening_balance", "cr", 700, "starter_capital")]),
                (START + wait, pilot or "pilot-1", [(account.format(pilot), "equity:opening_balance", "cr", 300, "starter_capital"), (store.format(pilot or "pilot-1"), "equity:opening_balance:water", "item:water", 7, "starter_capital")])):
                world.at = at - world.step()[0]
                world.fact(who, "observed", {}, rows)
            journal, _ = self.booked(world.tables())
            sums = Counter({"equity:opening": -5000, "equity:contributed": -700, "asset:cash": 5700})
            sums["asset:restricted" if account == bids else "asset:cash"] += 300
            sums[f"equity:{how}"] -= 300
            self.assertEqual((classes(journal), disagreed(journal)), (dict(sums), {}), (pilot, wait))
            came = {move["from"]["account"] for entry in journal for move in entry["moves"] if move["unit"] == "item:water" and move["to"]["account"] == "held:free"}
            self.assertEqual((came, list(unexplained(journal).values())), ({"in:given" if pilot == "pilot-2" else "in:opening"}, [300] * (how == "unidentified")))

    def test_what_was_never_money_or_goods_stays_out_of_the_opening_and_is_named(self):
        world, plain = World(["pilot-1"]), []
        world.at = START - HOUR
        world.fact("pilot-1", "command", {}, [
            (PAID, "equity:opening_balance", "cr", 5000, "starter_capital"), ("expense:tokens", "equity:tokens", "usd", 7, "rw_shadow_meter"), (PAID, "equity:opening_balance", "cr", 60, "v1_shadow_tap")])
        world.at = START
        world.fact("pilot-1", "observed", {}, [])
        journal, left_out = self.booked(world.tables())
        self.assertEqual((classes(journal), [note["note"] for note in left_out["notes"]]), ({"asset:cash": 5060, "equity:opening": -5060}, [
            f"{account} held amounts of basis {basis} before the books" for account, basis in (
                (PAID, "v1_shadow_tap"), ("equity:opening_balance", "v1_shadow_tap"), ("equity:tokens", "rw_shadow_meter"), ("expense:tokens", "rw_shadow_meter"))]))

    def test_a_pilot_joins_when_something_of_their_own_is_seen(self):
        world = World(["pilot-1", "pilot-2"])
        world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 5000, "starter_capital")])
        world.at = START + 2 * HOUR
        world.fact("pilot-2", "command", world.command("spacemolt_storage", "view_faction_storage"), [("stock:lockbox:aurora:water", "equity:opening_balance:water", "item:water", 7, "starter_capital")])
        world.at = START + 3 * HOUR
        world.fact("pilot-2", "command", {}, [("asset:pilot_wallet:pilot-2", "equity:opening_balance", "cr", 700, "starter_capital")])
        self.assertEqual([event["effectiveMs"] for event in convert([world.tables()], "lantern")[0] if event["kind"] == "collect"], [str(world.at)])
        for late, kinds in (0, ["open", "open"]), (1, ["open", "collect"]):
            world = World(["pilot-1", "pilot-2"])
            world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 5000, "starter_capital")])
            world.at = START + HOUR - 1001 + late
            world.fact("pilot-2", "command", {}, [("asset:pilot_wallet:pilot-2", "equity:opening_balance", "cr", 700, "starter_capital")])
            self.assertEqual([event["kind"] for event in convert([world.tables()], "lantern")[0] if event["kind"] != "count"], kinds)

    def test_a_pilot_who_joins_later_is_known_by_name_and_by_number(self):
        world = World(["pilot-1", "pilot-2"])
        world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 5000, "starter_capital"), (WATER, "equity:opening_balance:water", "item:water", 4, "starter_capital")])
        world.fact("pilot-1", "command", world.command("spacemolt", "sell", item_id="water", counterparty_id="Captain Two"), [
            (PAID, "revenue:market_sale", "cr", 900, "cash_realized"), ("expense:cogs_volume:water", WATER, "item:water", 2, "cash_realized")])
        world.at = START + 2 * HOUR
        world.fact("pilot-2", "command", {}, [("asset:pilot_wallet:pilot-2", "equity:opening_balance", "cr", 700, "starter_capital")])
        tables = world.tables()
        for name, party in ("pilot-2", "Captain.20Two"), ("Captain Two", "pilot-2"):
            tables["pilot_checkpoints"][1]["name"] = name
            self.assertEqual([event["at"]["party"] for event in convert([tables], "lantern")[0] if event["kind"] == "sell"], [party])

    def test_what_cannot_open_the_books_is_noted(self):
        world, module = World(["pilot-1"]), "stock:pilot_cargo:pilot-1:laser"
        world.at = START - HOUR
        world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 5000, "starter_capital"), ("asset:transfer_control_out:fleet", PAID, "cr", 300, "internal_transfer"),
            ("asset:ppe_materials:aurora:steel", "equity:opening_balance:steel", "item:steel", 4, "starter_capital"), (module, "expense:ship_fitting:laser", "item:laser", 1, "cash_realized")])
        journal, left_out = self.booked(world.tables(until=START + HOUR))
        self.assertEqual((classes(journal), {place: units for (unit, place), units in held_by_gaiap(journal, {"booked_before_seen": []}).items() if unit != "cr"}), (
            {"asset:cash": 4700, "equity:opening": -4700}, {"hold:pilot-1": 1}))
        self.assertEqual([note["note"] for note in left_out["notes"]], [f"{account} held {amount} before the books" for account, amount in (
            ("asset:ppe_materials:aurora:steel", 4), ("asset:transfer_control_out:fleet", 300), ("expense:ship_fitting:laser", -1))])

    def test_stations_and_facilities_open_where_they_stand(self):
        world, stated = World(["pilot-1"]), "asset:ppe:owned_bases:aurora"
        world.at = START - HOUR
        world.fact("pilot-1", "command", {}, [(account, "equity:opening_balance", "cr", amount, "starter_capital") for account, amount in (
            ("asset:ppe:facilities:aurora", 900), ("asset:ppe:facilities:borealis", 100), ("asset:ppe:bases", 5000), (stated, 7000))])
        opened = [(one["lot"], one["item"], one["place"], one["amount"]) for event in convert([world.tables(until=START + HOUR)], "lantern")[0] for one in event["data"].get("plant", [])]
        self.assertEqual(sorted(opened), [
            ("facility:aurora:before", "facility", "aurora", "900"), ("facility:borealis:before", "facility", "borealis", "100"),
            ("station:aurora", "station", "aurora", "7000"), ("station:elsewhere:before", "station", "elsewhere", "5000")])

    def test_a_store_that_a_new_pilot_reads_first_was_ours_before(self):
        world = World(["pilot-1", "pilot-2"])
        world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 5000, "starter_capital")])
        world.at = START + 2 * HOUR
        world.fact("pilot-2", "command", {}, [("asset:pilot_wallet:pilot-2", "equity:opening_balance", "cr", 700, "starter_capital")])
        world.fact("pilot-2", "command", world.command("spacemolt_storage", "view_faction_storage"), [("stock:lockbox:aurora:water", "equity:opening_balance:water", "item:water", 7, "starter_capital")])
        told = [(event["kind"], event["effectiveMs"], event["at"].get("party")) for event in convert([world.tables()], "lantern")[0] if event["id"].startswith("postgres:3/") and event["kind"] != "count"]
        self.assertEqual(told, [("open", str(START - 1), None)])

    def test_a_treasury_that_adds_up_to_nothing_does_not_open(self):
        world, clearing = World(["pilot-1"]), "asset:treasury_clearing"
        world.at = START - HOUR
        world.fact("pilot-1", "command", {}, [("asset:faction_treasury", "equity:opening_balance", "cr", 700, "starter_capital"), (PAID, clearing, "cr", 700, "internal_transfer")])
        world.at = START + HOUR
        world.fact("pilot-1", "command", world.command("spacemolt_faction", "info"), [(clearing, "asset:faction_treasury", "cr", 700, "internal_transfer")])
        world.audits.append((world.known, {"at_ms": str(world.at)}))
        rows = world.tables()
        opened = [event["data"] for event in convert([rows], "lantern")[0] if event["kind"] == "open"]
        self.assertEqual(opened, [{"balances": [{"as": "cash", "place": "wallet:pilot-1", "amount": "700"}]}])
        self.assertEqual(classes(self.booked(rows)[0]), {"asset:cash": 700, "equity:opening": -700})

    def test_a_place_that_ecdysis_holds_below_nothing_opens_empty(self):
        world, store, chest = World(["pilot-1"]), "stock:lockbox:aurora:water", "asset:transfer_control_in:treasury"
        world.at = START - HOUR
        world.fact("pilot-1", "command", world.command("spacemolt_storage", "withdraw", target="faction"), [(PAID, chest, "cr", 700, "internal_transfer"), (WATER, store, "item:water", 4, "internal_transfer")])
        world.fact("pilot-1", "command", world.command("spacemolt_market", "cancel_order"), [(PAID, "asset:escrow:pilot:pilot-1", "cr", 60, "internal_transfer")])
        world.fact("pilot-1", "command", world.command("spacemolt", "sell"), [("expense:cogs_volume:ore", ORE, "item:ore", 3, "cash_realized")])
        world.at = START + HOUR
        world.fact("pilot-1", "command", world.command("spacemolt_faction", "info"), [
            ("asset:transfer_control_out:treasury", "asset:faction_treasury", "cr", 700, "internal_transfer"), ("asset:faction_treasury", "equity:opening_balance", "cr", 2700, "starter_capital")])
        world.audits.append((world.known, {"at_ms": str(world.at)}))
        world.inspect("pilot-1", {"water": "9"})
        rows = world.tables()
        journal, left_out = self.booked(rows)
        self.assertEqual((classes(journal), unexplained(journal), disagreed(journal)), ({"asset:cash": 2760, "equity:opening": -2760}, {}, {}))
        self.assertEqual(held_by_gaiap(journal, {"booked_before_seen": []}), {
            ("cr", "wallet:pilot-1"): 760, ("cr", "treasury"): 2000, ("item:water", "hold:pilot-1"): 4, ("item:water", "aurora"): 9})
        self.assertEqual({(one["place"] or one["lot"], one["unit"]): one["amount"] for one in left_out["booked_before_seen"]}, {("aurora", "item:water"): "13", ("bids:pilot-1", "cr"): "60", ("hold:pilot-1", "item:ore"): "3"})
        self.assertEqual(held_by_gaiap(journal, left_out), held_by_ecdysis(rows))
        self.assertEqual([one["times"] for one in left_out["notes"] if "less than nothing" in one["note"]], ["4"])

    def test_what_only_the_first_look_shows_is_listed_until_ecdysis_books_it(self):
        store, water = "stock:lockbox:aurora:water", "equity:unattributed:water"
        for units, waits in ((None, 9), (4, 5), (9, 0), (12, 0)):
            world = World(["pilot-1"], 5000)
            world.inspect("pilot-1", {"water": "9"})
            if units:
                world.fact("pilot-1", "observed", {}, [(store, water, "item:water", units, "audit_adjustment")])
            rows = world.tables()
            journal, left_out = self.booked(rows)
            more = max((units or 0) - 9, 0)
            self.assertEqual((held_by_gaiap(journal, {"booked_before_seen": []})["item:water", "aurora"], unexplained(journal)), (9 + more, some({("item:water", "aurora"): -more})), units)
            self.assertEqual([(one["place"], one["unit"], one["amount"]) for one in left_out["booked_before_seen"]], [("aurora", "item:water", str(waits))] if waits else [], units)
            self.assertEqual(held_by_gaiap(journal, left_out), held_by_ecdysis(rows), units)

    def test_money_that_the_first_look_showed_is_not_found_again(self):
        world = World(["pilot-1"], 5000)
        world.sights[-1][1]["credits_centi"] = "5900"
        world.fact("pilot-1", "observed", {}, [(PAID, "equity:unattributed", "cr", 900, "audit_adjustment")])
        journal, left_out = self.booked(world.tables())
        self.assertEqual((classes(journal), disagreed(journal), left_out["booked_before_seen"]), ({"asset:cash": 5900, "equity:opening": -5900}, {}, []))

    def test_a_file_taken_before_the_first_look_was_stored_lists_what_the_second_shows(self):
        tank = "stock:ship_tank:pilot-1:fuel"
        world = World(["pilot-1"])
        world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 600, "starter_capital"), (tank, "equity:opening_balance:fuel", "item:fuel", 74, "starter_capital")], known=START + 9000)
        world.fact("pilot-1", "observed", {}, [(PAID, "equity:unattributed", "cr", 900, "audit_adjustment")])
        rows = world.tables(snapshot=START + 5000)
        journal, left_out = self.booked(rows)
        self.assertEqual((classes(journal), disagreed(journal)), ({"asset:cash": 1500, "equity:opening": -600, "equity:unidentified": -900}, {}))
        self.assertEqual({(one["place"], one["unit"]): one["amount"] for one in left_out["booked_before_seen"]}, {("wallet:pilot-1", "cr"): "600", ("tank:pilot-1", "item:fuel"): "74"})
        self.assertEqual(held_by_gaiap(journal, left_out), held_by_ecdysis(rows))
        journal, left_out = self.booked(world.tables())
        self.assertEqual((classes(journal), left_out["booked_before_seen"]), ({"asset:cash": 1500, "equity:opening": -600, "equity:unidentified": -900}, []))

    def test_a_store_that_holds_less_than_the_books_is_a_difference(self):
        world = World(["pilot-1"], 5000)
        world.fact("pilot-1", "command", world.command("spacemolt", "mine"), [
            ("stock:pilot_cargo:pilot-1:ore", "revenue:extraction_volume:ore", "item:ore", 9, "cash_realized")])
        world.fact("pilot-1", "command", world.command("spacemolt_storage", "faction_deposit"), [
            ("stock:lockbox:aurora:ore", "stock:pilot_cargo:pilot-1:ore", "item:ore", 9, "internal_transfer")])
        world.inspect("pilot-1", {"ore": "7"})
        self.assertEqual(disagreed(self.booked(world.tables())[0]), {("postgres:4/count", "item:ore", "aurora"): -2})

    def test_money_on_its_way_between_two_receipts_is_not_counted(self):
        world = World(["pilot-1", "pilot-2"], 5000)
        world.give("pilot-1", "pilot-2", 700)
        world.drift("pilot-2", 1)
        world.receive("pilot-1", "pilot-2", 700, seen=False)
        journal, _ = self.booked(world.tables())
        self.assertEqual(disagreed(journal), {})
        self.assertNotIn("postgres:4/count", {id for id, event in self.events(world.tables(), "count").items() if "cash" in event["data"]})

    def test_a_gift_after_a_loss_does_not_hide_the_help(self):
        world = World(["pilot-1", "pilot-2"], 4800)
        world.lose("pilot-1", 5200)
        world.give("pilot-2", "pilot-1", 3000)
        world.receive("pilot-2", "pilot-1", 3000)
        sums = classes(self.booked(world.tables())[0])
        self.assertEqual({code: amount for code, amount in sums.items() if code.startswith("revenue:")}, {"revenue:grant": -5200})


COST, PAID = {"cost": 12}, "asset:pilot_wallet:pilot-1"
SPENT = (
    ("spacemolt/pay_bounty", {}, COST, "expense:tax_and_bounty", "expense:penalty"),
    ("spacemolt/repair", {}, COST, "expense:hull_repair", "expense:upkeep"),
    ("spacemolt/distress_signal", {}, COST, "expense:exchange_or_service_fee", "expense:fee"),
    ("spacemolt_salvage/insure", {}, COST, "expense:insurance_premium", "asset:advance"),
    ("spacemolt/prepay_tax", {}, COST, "asset:tax_prepayment", "asset:advance"),
    ("spacemolt_shipping/post", {}, {**COST, "shipment_id": "shipment-1"}, "asset:shipping_escrow", "asset:restricted"),
    ("spacemolt_citizenship/apply", {}, COST, "expense:citizenship_fee", "asset:restricted"),
    ("spacemolt_facility/job_add", {}, {**COST, "job_id": "job-1"}, "expense:facility_labor:aurora", "asset:restricted"),
    ("spacemolt_market/create_buy_order", {}, {"quantity_listed": 4, "price_each": 3, "total_cost": 12}, "expense:market_purchase", "asset:restricted"),
    ("spacemolt_storage/deposit", {"target": "pilot-2"}, {"credits": 12}, "asset:transfer_control_out:fleet", "asset:restricted"),
    ("spacemolt_storage/deposit", {"target": "vega"}, {"credits": 12}, "asset:transfer_control_out:fleet", "expense:aid"),
    ("spacemolt_storage/deposit", {"target": "faction"}, {"credits": 12}, "asset:transfer_control_out:treasury", "asset:cash"),
    ("spacemolt_facility/faction_build", {}, {**COST, "facility_id": "smelter-1"}, "asset:ppe:facilities:aurora", "asset:plant"),
    ("spacemolt_ship/buy_listed_ship", {}, {**COST, "ship_id": "ship-9", "seller": "vega"}, "expense:market_purchase", "asset:plant"),
    ("spacemolt/buy", {}, {"total_cost": 12}, "expense:market_purchase", "asset:advance"),
    ("spacemolt/self_destruct", {}, {}, "expense:casualty_or_disposal", "expense:loss"),
)
EARNED = (
    ("spacemolt/complete_mission", {}, {"credits_earned": 12}, "revenue:mission_or_bounty", "revenue:service"),
    ("spacemolt/unload_passenger", {}, {"credits_earned": 12}, "revenue:passenger_fare", "revenue:service"),
    ("spacemolt_salvage/scrap_wreck", {}, {"credits_earned": 12}, "revenue:salvage_scrap", "revenue:service"),
    ("spacemolt/sell", {}, {"credits_earned": 12}, "revenue:market_sale", "revenue:goods"),
    ("spacemolt_storage/withdraw", {"target": "faction"}, {"credits": 12}, "asset:transfer_control_in:treasury", "asset:cash"),
    ("spacemolt/self_destruct", {}, {}, "revenue:insurance_payout", "revenue:recovery"),
)


LOOKS = ("before", "with", "after", "receipt")
CARGO, TANK = "stock:pilot_cargo:pilot-1:steel", "stock:ship_tank:pilot-1:fuel"
DEALS = (
    ("spacemolt/buy", {"item_id": "steel", "quantity": 4, "total_cost": 12}, ("expense:market_purchase", PAID), (CARGO, "revenue:purchase_volume:steel")),
    ("spacemolt/refuel", {"fuel": 4, "cost": 12}, ("expense:fuel_purchase", PAID), (TANK, "revenue:purchase_volume:fuel")),
    ("spacemolt/sell", {"item_id": "steel", "quantity_sold": 4, "credits_earned": 12}, (PAID, "revenue:market_sale"), ("expense:cogs_volume:steel", CARGO)),
)


class Receipts(Books):
    def closed(self, world, gone=0):
        tables = world.tables()
        journal, left_out = self.booked(tables)
        want, have = held_by_ecdysis(tables, {"cr": gone}), held_by_gaiap(journal, left_out)
        for key in ("cr", "policy"), ("cr", "purchase"), ("cr", "citizenship"), ("cr", "job"), ("cr", "ship"):
            have.pop(key, None)
        self.assertEqual(have, want)
        self.assertEqual(disagreed(journal), {})
        self.told()
        return journal, left_out

    def answered(self, old, seen, name, args, details, account, way, look="with"):
        world = World(["pilot-1", "pilot-2"], 50_000)
        world.fact("pilot-2", "command", world.command("spacemolt_faction", "deposit_credits"), [
            ("asset:transfer_control_out:treasury", "asset:pilot_wallet:pilot-2", "cr", 20_000, "internal_transfer")])
        ends = ("equity:unattributed", PAID) if way == "expense" else (PAID, "equity:unattributed")
        for amount in old:
            world.fact("pilot-1", "observed", {}, [(*ends, "cr", amount, "audit_adjustment")])
        world.at += 20_000
        moves, asked = [(*ends, "cr", seen, "audit_adjustment")] if seen else [], world.ask(name, **args)
        if look == "before":
            world.fact("pilot-1", "observed", {}, moves)
        world.unclear("pilot-1", asked, *(moves if look == "with" else []))
        if look == "after":
            world.fact("pilot-1", "observed", {}, moves)
        world.at += 300_000
        world.answer("pilot-1", asked, details, account, way, 1200)
        return world

    def test_a_late_receipt_clears_the_gap_of_its_own_command_and_not_the_oldest_one(self):
        for way, table, sign, how in (("expense", SPENT, 1, "missing"), ("income", EARNED, -1, "found")):
            for name, args, details, account, code in table:
                for look in ("before", "with", "after"):
                    with self.subTest(name=name, args=args, look=look):
                        journal, _ = self.closed(self.answered([700, 300], 1200, name, args, details, account, way, look), 1200 if code == "expense:aid" else 0)
                        self.assertEqual(unexplained(journal), {f"postgres:4/{how}": 700, f"postgres:5/{how}": 300})
                        sums = classes(journal)
                        cash = 100_000 - sign * (1000 + 1200)
                        want = {"asset:cash": cash, "equity:opening": -100_000, "equity:unidentified": sign * 1000}
                        want[code] = want.get(code, 0) + sign * 1200
                        self.assertEqual(sums, want)

    @staticmethod
    def dealt(name, details, paid, moved, money, goods):
        world = World(["pilot-1"])
        world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 50_000, "starter_capital"), *(
            (place, f"equity:opening_balance:{item}", f"item:{item}", 9, "starter_capital") for place, item in ((CARGO, "steel"), (TANK, "fuel")))])
        item, asked, looks = f"item:{moved[0 if moved[0] in (CARGO, TANK) else 1].split(':')[-1]}", world.ask(name), defaultdict(list)
        for look, ends, unit, amount, nobody in ((money, paid, "cr", 1200, "equity:unattributed"), (goods, moved, item, 4, f"equity:unattributed:{item[5:]}")):
            known = look == "receipt"
            ends = ends if known else [end if end in (PAID, CARGO, TANK) else nobody for end in ends]
            looks[look].append((*ends, unit, amount, "cash_realized" if known else "audit_adjustment"))
        way, account = ("expense", paid[0]) if paid[1] == PAID else ("income", paid[1])
        if looks["before"]:
            world.fact("pilot-1", "observed", {}, looks["before"])
        world.unclear("pilot-1", asked, *looks["with"])
        if looks["after"]:
            world.fact("pilot-1", "observed", {}, looks["after"])
        world.answer("pilot-1", asked, details, account, way, 0 if money == "receipt" else 1200, *looks["receipt"])
        return world

    def test_money_and_goods_of_one_receipt_meet_whenever_each_was_seen(self):
        for deal in DEALS:
            bought = deal[2][1] == PAID
            want = {"asset:cash": 48_800, "asset:stock": 1200} if bought else {"asset:cash": 51_200, "revenue:goods": -1200}
            for money, goods in itertools.product(LOOKS, (*LOOKS, "never") if deal[0] == "spacemolt/buy" else LOOKS):
                with self.subTest(name=deal[0], money=money, goods=goods):
                    journal, left_out = self.closed(self.dealt(*deal, money, goods))
                    self.assertEqual(unexplained(journal), {})
                    self.assertEqual(classes(journal), {**want, "equity:opening": -50_000})
                    ahead = {(row["unit"], int(row["amount"])) for row in left_out["booked_before_seen"]}
                    self.assertEqual(ahead, {("item:steel", 4)} if goods == "never" else set())

    def test_a_bonus_in_a_late_answer_explains_its_part_of_the_money(self):
        name, details, paid, moved = DEALS[2]
        fill = {"counterparty": "vega", "price_each": 2, "quantity": 4, "reserve_bonus": 4, "subtotal": 8, "source": "exchange"}
        journal, _ = self.closed(self.dealt(name, {**details, "fills": [fill]}, paid, moved, "with", "with"))
        self.assertEqual((unexplained(journal), classes(journal)), (
            {}, {"asset:cash": 51_200, "revenue:goods": -800, "revenue:support": -400, "equity:opening": -50_000}))

    def test_a_bonus_may_be_larger_than_each_sum_that_was_seen(self):
        for seen, price, bonus in ((300, 900), 2, 4), ((600, 600), 1, 8), ((1200,), 2, 4):
            world = World(["pilot-1"], 50_000)
            world.fact("pilot-1", "command", world.command("spacemolt", "buy", item_id="steel", quantity=4), [
                ("expense:market_purchase", PAID, "cr", 400, "cash_realized"), (CARGO, "revenue:purchase_volume:steel", "item:steel", 4, "cash_realized")])
            asked = world.ask("spacemolt/sell")
            for amount in seen:
                world.drift("pilot-1", amount)
            world.held["item:steel", "hold:pilot-1"] -= 4
            fill = {"counterparty": "vega", "price_each": price, "quantity": 4, "reserve_bonus": bonus, "subtotal": 4 * price, "source": "exchange"}
            world.answer("pilot-1", asked, {**DEALS[2][1], "fills": [fill]}, "revenue:market_sale", "income", 1200)
            journal, _ = self.closed(world)
            self.assertEqual((unexplained(journal), classes(journal)), ({}, {
                "asset:cash": 50_800, "revenue:goods": -400 * price, "revenue:support": -100 * bonus, "expense:goods": 400, "equity:opening": -50_000}))

    def test_a_late_answer_names_every_partner_and_what_each_one_traded(self):
        fills = [{"counterparty": party, "price_each": 3, "quantity": units, "subtotal": 3 * units, "source": "exchange"} for party, units in (("vega", 1), ("kestrel", 3))]
        for deal, kind, looks in (DEALS[0], "buy", ("with", "never")), (DEALS[2], "sell", ("with",)):
            name, details, *ends = deal
            for money, goods in itertools.product(("with", "receipt"), looks):
                journal, left_out = self.closed(self.dealt(name, {**details, "fills": fills}, *ends, money, goods))
                trades = [(entry["at"]["party"], unit, sum(int(move["amount"]) for move in entry["moves"] if move["unit"] == unit and not {move["from"]["account"], move["to"]["account"]} & {"expense:goods"}))
                          for entry in journal if entry["kind"] == kind for unit in ("item:steel", "cr")]
                self.assertEqual(sorted(trades), [("kestrel", "cr", 900), ("kestrel", "item:steel", 3), ("vega", "cr", 300), ("vega", "item:steel", 1)], (name, money, goods))
                self.assertEqual((unexplained(journal), len(left_out["booked_before_seen"])), ({}, goods == "never"))

    def test_a_command_from_before_the_books_clears_only_what_moved_since(self):
        for way, name, account, code, sign in (
            ("expense", "spacemolt/repair", "expense:hull_repair", "expense:upkeep", 1), ("income", "spacemolt/complete_mission", "revenue:mission_or_bounty", "revenue:service", -1),
        ):
            world, asked = World(["pilot-1"]), {}
            world.at = START - 60_000
            world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 50_000, "starter_capital")])
            for amount in 700, 1200, 300:
                world.at += 5000
                asked[amount] = world.ask(name)
                world.fact("pilot-1", "observed", {}, [(*("equity:unattributed", PAID)[::sign], "cr", amount, "audit_adjustment")])
            world.at = START + 10_000
            world.answer("pilot-1", asked[1200], {}, account, way, 1200)
            journal, _ = self.closed(world)
            self.assertEqual(unexplained(journal), {f"opening/{'missing' if sign > 0 else 'found'}/postgres:4": 300})
            self.assertEqual(classes(journal), {
                "asset:cash": 50_000 - sign * 2200, "equity:opening": -(50_000 - sign * 700), "equity:unidentified": sign * 300, code: sign * 1200})

    def test_two_receipts_for_changes_from_before_the_books_clear_both(self):
        world, asked = World(["pilot-1"]), {}
        world.at = START - 60_000
        world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 50_000, "starter_capital")])
        for amount in 700, 1200, 300:
            world.at += 5000
            asked[amount] = world.ask("spacemolt/repair")
            world.fact("pilot-1", "observed", {}, [("equity:unattributed", PAID, "cr", amount, "audit_adjustment")])
        world.at = START + 10_000
        for amount in 700, 1200:
            world.answer("pilot-1", asked[amount], {}, "expense:hull_repair", "expense", amount)
        journal, left_out = self.closed(world)
        self.assertEqual((unexplained(journal), left_out["notes"]), ({"opening/missing/postgres:4": 300}, []))
        self.assertEqual(classes(journal), {"asset:cash": 47_800, "equity:opening": -50_000, "equity:unidentified": 300, "expense:upkeep": 1900})

    def test_a_command_from_before_the_books_that_clears_nothing_opens_no_gap(self):
        world = World(["pilot-1"])
        world.at = START - 60_000
        world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 50_000, "starter_capital")])
        asked = world.ask("spacemolt/repair")
        world.fact("pilot-1", "observed", {}, [("equity:unattributed", PAID, "cr", 300, "audit_adjustment")])
        world.at = START + 10_000
        world.fact("pilot-1", "command", {**asked, "outcome": "ok"}, [("expense:hull_repair", PAID, "cr", 500, "cash_realized")])
        journal, _ = self.closed(world)
        self.assertEqual(classes(journal), {"asset:cash": 49_200, "equity:opening": -49_700, "expense:upkeep": 500})

    def test_a_receipt_takes_the_gap_of_its_own_amount_before_an_older_one(self):
        world = World(["pilot-1"], 50_000)
        asked, ends = world.ask("spacemolt/repair"), ("equity:unattributed", PAID)
        world.fact("pilot-1", "observed", {}, [(*ends, "cr", 500, "audit_adjustment")])
        world.unclear("pilot-1", asked, (*ends, "cr", 1200, "audit_adjustment"))
        world.answer("pilot-1", asked, COST, "expense:hull_repair", "expense", 1200)
        journal, _ = self.closed(world)
        self.assertEqual(unexplained(journal), {"postgres:2/missing": 500})
        self.assertEqual(classes(journal), {"asset:cash": 48_300, "equity:opening": -50_000, "equity:unidentified": 500, "expense:upkeep": 1200})

    def test_a_late_answer_gives_back_what_was_set_aside_for_a_shipment(self):
        for named in {"shipment_id": "shipment-2"}, {}:
            world = World(["pilot-1"], 50_000)
            for number, amount in enumerate((900, 1200, 700), 1):
                world.fact("pilot-1", "command", world.command("spacemolt_shipping", "post", shipment_id=f"shipment-{number}"), [("asset:shipping_escrow", PAID, "cr", amount, "internal_transfer")])
            asked = world.ask("spacemolt_shipping/cancel")
            world.unclear("pilot-1", asked, (PAID, "equity:unattributed", "cr", 1200, "audit_adjustment"))
            world.answer("pilot-1", asked, named, "asset:shipping_escrow", "income", 1200)
            journal, _ = self.closed(world)
            self.assertEqual((unexplained(journal), classes(journal)), ({}, {"asset:cash": 48_400, "asset:restricted": 1600, "equity:opening": -50_000}))
            self.assertEqual([entry["at"]["lot"] for entry in journal if entry["kind"] == "close"], ["shipment:shipment-2"])

    def test_a_late_answer_that_empties_an_order_leaves_it_open(self):
        for back in 1200, 700:
            world, waits = World(["pilot-1"], 50_000), ("expense:market_purchase", PAID, "cr", 1200, "cash_realized")
            world.fact("pilot-1", "command", world.command("spacemolt_market", "create_buy_order", quantity_listed=4, price_each=3), [waits])
            asked = world.ask("spacemolt_market/cancel_order")
            world.unclear("pilot-1", asked, (PAID, "equity:unattributed", "cr", back, "audit_adjustment"))
            world.answer("pilot-1", asked, {}, "revenue:market_sale", "income", back)
            journal, _ = self.closed(world)
            self.assertEqual((unexplained(journal), classes(journal)), ({}, some({"asset:cash": 48_800 + back, "asset:restricted": 1200 - back, "equity:opening": -50_000})))
            self.assertEqual([entry for entry in journal if entry["kind"] == "close"], [])

    def test_a_late_answer_that_gives_back_a_part_leaves_the_shipment_open(self):
        world = World(["pilot-1"], 50_000)
        world.fact("pilot-1", "command", world.command("spacemolt_shipping", "post", shipment_id="shipment-1"), [("asset:shipping_escrow", PAID, "cr", 1200, "internal_transfer")])
        asked = world.ask("spacemolt_shipping/cancel")
        world.unclear("pilot-1", asked, (PAID, "equity:unattributed", "cr", 700, "audit_adjustment"))
        world.answer("pilot-1", asked, {"shipment_id": "shipment-1"}, "asset:shipping_escrow", "income", 700)
        journal, _ = self.closed(world)
        self.assertEqual((unexplained(journal), classes(journal)), ({}, {"asset:cash": 49_500, "asset:restricted": 500, "equity:opening": -50_000}))
        self.assertEqual([entry for entry in journal if entry["kind"] == "close"], [])

    def test_tax_that_was_paid_ahead_is_one_claim_from_the_moment_it_was_seen(self):
        journal, _ = self.closed(self.answered([], 1200, "spacemolt/prepay_tax", {}, COST, "asset:tax_prepayment", "expense"))
        lots = [(entry["effectiveMs"], end["lot"]) for entry in journal for move in entry["moves"] for end in (move["from"], move["to"]) if end["account"].startswith("asset:advance")]
        found = next(entry["effectiveMs"] for entry in journal if entry["kind"] == "gap")
        self.assertEqual(lots, [(found, "tax:pilot-1")])

    def test_an_answer_explains_what_its_own_pilot_lost(self):
        world, asked = World(["pilot-1", "pilot-2"], 50_000), {}
        for pilot in world.pilots:
            asked[pilot] = world.ask("spacemolt/repair")
        for pilot in world.pilots:
            world.unclear(pilot, asked[pilot], ("equity:unattributed", f"asset:pilot_wallet:{pilot}", "cr", 1200, "audit_adjustment"))
        world.answer("pilot-2", asked["pilot-2"], COST, "expense:hull_repair", "expense", 1200)
        journal, _ = self.closed(world)
        self.assertEqual(unexplained(journal), {"postgres:3/missing": 1200})

    def test_the_earliest_word_about_a_command_says_when_it_was_sent(self):
        world = World(["pilot-1"], 50_000)
        asked = world.ask("spacemolt/repair")
        world.fact("pilot-1", "observed", {}, [("equity:unattributed", PAID, "cr", 1200, "audit_adjustment")])
        world.unclear("pilot-1", {name: value for name, value in asked.items() if name != "decisionAtMs"})
        world.answer("pilot-1", asked, COST, "expense:hull_repair", "expense", 1200)
        journal, _ = self.closed(world)
        self.assertEqual(unexplained(journal), {})

    def test_a_late_answer_belongs_to_the_station_where_its_command_was_sent(self):
        world = World(["pilot-1"], 50_000)
        asked = {**world.ask("spacemolt/repair"), "requestBaseId": "aurora"}
        world.unclear("pilot-1", asked, ("equity:unattributed", PAID, "cr", 1200, "audit_adjustment"))
        world.answer("pilot-1", asked, COST, "expense:hull_repair", "expense", 1200)
        world.away(f"postgres:{world.seq}", "borealis")
        journal, _ = self.closed(world)
        self.assertEqual([entry["at"]["place"] for entry in journal if entry["kind"] == "spend"], ["aurora"])

    def test_a_second_answer_gives_the_reason_that_the_first_one_did_not(self):
        world, ends = World(["pilot-1"], 50_000), ("equity:unattributed", PAID, "cr", 1200, "audit_adjustment")
        world.fact("pilot-1", "observed", {}, [ends])
        world.at += 20_000
        asked = world.ask("spacemolt/repair")
        world.unclear("pilot-1", asked, ends)
        for account in "expense:unclassified", "expense:hull_repair":
            world.answer("pilot-1", asked, COST, account, "expense", 1200)
        journal, _ = self.closed(world)
        self.assertEqual(unexplained(journal), {"postgres:2/missing": 1200})
        self.assertEqual(classes(journal), {"asset:cash": 47_600, "equity:opening": -50_000, "equity:unidentified": 1200, "expense:upkeep": 1200})

    def test_what_was_paid_before_the_goods_came_waits_with_the_one_who_was_paid(self):
        for deal, party, lot, early, late in (DEALS[0], "seller", "purchase", "asset:advance", "liability:payable"), (DEALS[2], "counterparty_id", "sale", "liability:unearned", "asset:receivable"):
            for money, goods, claim in ("with", "receipt", early), ("receipt", "with", late):
                name, details, *ends = deal
                journal, _ = self.closed(self.dealt(name, {**details, party: "vega"}, *ends, money, goods))
                claims = {(end["account"], end["lot"], {**entry["at"], **end}["party"]) for entry in journal for move in entry["moves"] for end in (move["from"], move["to"]) if "lot" in end}
                self.assertEqual(claims, {(claim, f"{lot}:postgres:3", "vega")})

    def test_a_receipt_without_a_reason_leaves_the_gap_open(self):
        for way, account, how in (("expense", "expense:unclassified", "missing"), ("income", "revenue:unclassified", "found")):
            journal, _ = self.closed(self.answered([700], 1200, "spacemolt/whistle", {}, COST, account, way))
            self.assertEqual(unexplained(journal), {f"postgres:4/{how}": 700, f"postgres:5/{how}": 1200})

    def test_a_receipt_that_names_more_than_was_seen_opens_a_gap_the_other_way(self):
        for way, name, details, account, code, sign, hows in (
            ("expense", "spacemolt/repair", COST, "expense:hull_repair", "expense:upkeep", 1, ("missing", "found")),
            ("income", "spacemolt/complete_mission", {"credits_earned": 12}, "revenue:mission_or_bounty", "revenue:service", -1, ("found", "missing")),
        ):
            for seen in (900, 0):
                journal, left_out = self.closed(self.answered([700, 300, 400], seen, name, {}, details, account, way))
                self.assertEqual(unexplained(journal), {
                    f"postgres:4/{hows[0]}": 700, f"postgres:5/{hows[0]}": 300, f"postgres:6/{hows[0]}": 400, f"postgres:8/{hows[1]}": 1200 - seen})
                self.assertEqual(classes(journal)[code], sign * 1200)
                self.assertIn({"note": "a receipt names more money than was seen to move since its command", "times": "1"}, left_out["notes"])

    def test_goods_of_a_receipt_that_were_not_all_seen_are_missing(self):
        for name, account, details, hold, place in (
            ("spacemolt/buy", "expense:market_purchase", {"item_id": "steel", "quantity": 4, "total_cost": 12}, CARGO, "hold:pilot-1"),
            ("spacemolt/refuel", "expense:fuel_purchase", {"fuel": 4, "cost": 12}, TANK, "tank:pilot-1"),
        ):
            world, item = World(["pilot-1"], 50_000), hold.split(":")[-1]
            asked = world.ask(name)
            world.fact("pilot-1", "observed", {}, [
                (hold, f"equity:unattributed:{item}", f"item:{item}", 3, "audit_adjustment"), ("equity:unattributed", PAID, "cr", 1200, "audit_adjustment")])
            world.answer("pilot-1", asked, details, account, "expense", 1200)
            journal, left_out = self.closed(world)
            self.assertEqual((unexplained(journal), left_out["booked_before_seen"]), ({(f"item:{item}", place): 1, "postgres:3/missing": 300}, []))
            self.assertEqual(classes(journal), {"asset:cash": 48_800, "asset:stock": 900, "equity:unidentified": 300, "equity:opening": -50_000})
            if item == "steel":
                world.held["item:steel", place] -= 3
                world.fact("pilot-1", "command", world.command("spacemolt", "sell", item_id=item, quantity=3), [(PAID, "revenue:market_sale", "cr", 600, "cash_realized")])
                journal, left_out = self.closed(world)
                self.assertEqual(classes(journal), {
                    "asset:cash": 49_400, "revenue:goods": -600, "expense:goods": 900, "equity:unidentified": 300, "equity:opening": -50_000})

    def test_goods_that_came_beside_those_of_a_receipt_stay_unexplained(self):
        world = World(["pilot-1"], 50_000)
        asked = world.ask("spacemolt/buy")
        world.fact("pilot-1", "observed", {}, [
            (CARGO, "equity:unattributed:steel", "item:steel", 6, "audit_adjustment"), ("equity:unattributed", PAID, "cr", 1200, "audit_adjustment")])
        world.answer("pilot-1", asked, DEALS[0][1], "expense:market_purchase", "expense", 1200)
        journal, _ = self.closed(world)
        self.assertEqual((unexplained(journal), classes(journal)), (
            {("item:steel", "hold:pilot-1"): -2}, {"asset:cash": 48_800, "asset:stock": 1200, "equity:opening": -50_000}))

    def test_goods_that_were_sold_and_did_not_all_leave_are_found(self):
        world = World(["pilot-1"], 50_000)
        world.fact("pilot-1", "command", world.command("spacemolt", "buy", item_id="steel", quantity=9), [
            ("expense:market_purchase", PAID, "cr", 900, "cash_realized"), (CARGO, "revenue:purchase_volume:steel", "item:steel", 9, "cash_realized")])
        asked = world.ask("spacemolt/sell")
        world.fact("pilot-1", "observed", {}, [("equity:unattributed:steel", CARGO, "item:steel", 3, "audit_adjustment"), (PAID, "equity:unattributed", "cr", 1200, "audit_adjustment")])
        world.answer("pilot-1", asked, DEALS[2][1], "revenue:market_sale", "income", 1200)
        journal, _ = self.closed(world)
        self.assertEqual(unexplained(journal), {("item:steel", "hold:pilot-1"): -1})
        self.assertEqual(classes(journal), {"asset:cash": 50_300, "asset:stock": 540, "revenue:goods": -1200, "expense:goods": 900 * 4 // 10, "equity:opening": -50_000})
        world.fact("pilot-1", "command", world.command("spacemolt", "sell", item_id="steel", quantity=7), [(PAID, "revenue:market_sale", "cr", 600, "cash_realized")])
        journal, left_out = self.closed(world)
        self.assertEqual((classes(journal)["asset:stock"], left_out["booked_before_seen"]), (540, []))

    def test_goods_that_were_seen_once_are_those_of_one_receipt(self):
        world = World(["pilot-1"], 50_000)
        asked = [world.ask("spacemolt/buy") for _ in range(2)]
        world.fact("pilot-1", "observed", {}, [
            (CARGO, "equity:unattributed:steel", "item:steel", 4, "audit_adjustment"), ("equity:unattributed", PAID, "cr", 2400, "audit_adjustment")])
        for one in asked:
            world.answer("pilot-1", one, DEALS[0][1], "expense:market_purchase", "expense", 1200)
        journal, left_out = self.closed(world)
        self.assertEqual((classes(journal), unexplained(journal)), ({"asset:cash": 47_600, "asset:stock": 2400, "equity:opening": -50_000}, {}))
        self.assertEqual([(one["place"], one["unit"], one["amount"]) for one in left_out["booked_before_seen"]], [("locker:aurora:pilot-1", "item:steel", "4")])


ORE, WATER, STEEL = (f"stock:pilot_cargo:pilot-1:{item}" for item in ("ore", "water", "steel"))


def stock(journal):
    sums = Counter()
    for entry in journal:
        for move in entry["moves"]:
            for sign, end in ((-1, move["from"]), (1, move["to"])):
                if move["unit"] == "cr" and end["account"] == "asset:stock":
                    sums[{**entry["at"], **end}["item"]] += sign * int(move["amount"])
    return some(sums)


class Small(Books):
    def ends(self, world):
        self.journal, self.left_out = self.booked(world.tables())
        return classes(self.journal)

    def held(self, *kinds):
        cells = held_by_gaiap(self.journal, {"booked_before_seen": []})
        return {f"{unit[5:]} {place}": amount for (unit, place), amount in cells.items() if unit != "cr" and (not kinds or place.startswith(kinds))}

    def bought(self, world, item, units, price):
        world.fact("pilot-1", "command", world.command("spacemolt", "buy", item_id=item, quantity=units), [
            ("expense:market_purchase", PAID, "cr", units * price, "cash_realized"),
            (f"stock:pilot_cargo:pilot-1:{item}", f"revenue:purchase_volume:{item}", f"item:{item}", units, "cash_realized")])

    def closed(self):
        return [entry["at"]["lot"] for entry in self.journal if entry["kind"] == "close"]

    def early(self):
        return {(one["place"] or one["lot"], one["unit"]): int(one["amount"]) for one in self.left_out["booked_before_seen"]}

    def noted(self):
        return {one["note"]: int(one["times"]) for one in self.left_out["notes"]}


class Rules(Small):
    def test_a_gift_to_nobody_named_is_not_what_the_same_pilot_gets(self):
        world = World(["pilot-1"], 5000)
        for ends in ("asset:transfer_control_out:fleet", PAID), (PAID, "asset:transfer_control_in:fleet"):
            world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit"), [(*ends, "cr", 700, "internal_transfer")])
        self.assertEqual(self.ends(world), {"asset:cash": 5000, "asset:restricted": 700, "equity:opening": -5000, "equity:unidentified": -700})
        self.bought(world, "water", 3, 100)
        world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit"), [("stock:gift_transit:aurora:water", WATER, "item:water", 3, "internal_transfer")])
        self.assertEqual((self.ends(world), self.held()), (
            {"asset:cash": 4700, "asset:stock": 300, "asset:restricted": 700, "equity:opening": -5000, "equity:unidentified": -700}, {"water gift": 3}))

    def test_a_gift_goes_once_from_the_pilot_who_is_named_to_the_pilot_who_is_named(self):
        purse = "asset:pilot_wallet:{}".format
        for target, senders, moved in (
            ("pilot-1", ["pilot-2"], True), (None, ["pilot-2"], True), ("pilot-1", [None], True), (None, [None], True), ("pilot-1", ["pilot-2", "pilot-2"], True),
            ("pilot-3", ["pilot-2"], False), ("pilot-1", ["pilot-3"], False), ("pilot-3", ["pilot-3"], False),
        ):
            world = World(["pilot-1", "pilot-2", "pilot-3"], 5000)
            world.fact("pilot-2", "command", {**world.command("spacemolt_storage", "deposit"), "args": {"target": target} if target else {}}, [("asset:transfer_control_out:fleet", purse("pilot-2"), "cr", 700, "internal_transfer")])
            for sender in senders:
                world.fact("pilot-1", "gift_received", {"events": [{"name": "gift_received", "detail": {"senderId": sender} if sender else {}}]}, [
                    (purse("pilot-1"), "asset:transfer_control_in:fleet", "cr", 700, "internal_transfer")])
            unknown = 700 * (len(senders) - moved)
            self.assertEqual(self.ends(world), some({"asset:cash": 14_300 + 700 * len(senders), "asset:restricted": 700 * (not moved), "equity:opening": -15_000, "equity:unidentified": -unknown}), (target, senders))
            self.assertEqual([event["id"] for event in read_lines(self.folder / "events.ndjson") if event["kind"] in ("move", "gap")], [
                *(["postgres:4/give/postgres:5"] if moved else []), *(["postgres:6/found"] if len(senders) > 1 else [] if moved else ["postgres:5/found"])], (target, senders))

    def test_fuel_from_another_ship_arrives_at_most_a_tick_before_it_left(self):
        apart = {("item:fuel", "tank:pilot-1"): -5, ("item:fuel", "tank:pilot-2"): 5}
        for first, wait, left, name in (
            ("pilot-1", 1000, {}, ("spacemolt", "refuel")), ("pilot-1", HOUR, {}, ("spacemolt", "refuel")), ("pilot-2", 1000, {}, ("spacemolt", "refuel")),
            ("pilot-2", 10_000, {}, ("spacemolt", "refuel")), ("pilot-2", 10_001, apart, ("spacemolt", "refuel")), ("pilot-1", 1000, apart, ("spacemolt_social", "chat")),
        ):
            world, fuel = World(["pilot-1", "pilot-2"]), "equity:unattributed:fuel"
            for pilot in world.pilots:
                world.fact(pilot, "command", {}, [(f"stock:ship_tank:{pilot}:fuel", "equity:opening_balance:fuel", "item:fuel", 20, "starter_capital")])
            for pilot in sorted(world.pilots, key=lambda pilot: pilot != first):
                payload = {**world.command(*name), "args": {"target": "pilot-2", "item_id": "fuel", "quantity": 5}} if pilot == "pilot-1" else {}
                ends = (fuel, f"stock:ship_tank:{pilot}:fuel")[::1 if pilot == "pilot-1" else -1]
                world.at += (wait - 1000) * (pilot != first)
                world.fact(pilot, "command" if payload else "observed", payload, [(*ends, "item:fuel", 5, "audit_adjustment")])
            self.ends(world)
            self.assertEqual(self.held(), {"fuel tank:pilot-1": 15, "fuel tank:pilot-2": 25})
            self.assertEqual({key: -amount for key, amount in unexplained(self.journal).items()}, left)

    def test_goods_of_others_are_in_one_hold_only(self):
        world = World(["pilot-1", "pilot-2"])
        world.at = START - 60_000
        for pilot in world.pilots:
            world.fact(pilot, "command", {}, [(f"stock:pilot_cargo:{pilot}:water", "equity:opening_balance:water", "item:water", 5, "starter_capital")])
        world.fact("pilot-1", "command", world.command("spacemolt_shipping", "accept", shipment_id="shipment-1"), [
            (WATER, "stock:carried_freight:water", "item:water", 5, "internal_transfer")])
        world.at = START + 60_000
        world.fact("pilot-1", "observed", {}, [])
        self.ends(world)
        begun = [move["amount"] for entry in self.journal for move in entry["moves"] if move["unit"] == "item:water" and move["to"]["account"] == "held:custody"]
        self.assertEqual((begun, sum(self.held("hold:").values())), (["5"], 15))

    def test_goods_of_others_are_never_looked_for_in_a_store_of_ours(self):
        world = World(["pilot-1"])
        world.at = START - 60_000
        world.fact("pilot-1", "command", {}, [("stock:lockbox:aurora:water", "equity:opening_balance:water", "item:water", 9, "starter_capital")])
        world.fact("pilot-1", "command", world.command("spacemolt_shipping", "accept", shipment_id="shipment-1"), [(WATER, "stock:carried_freight:water", "item:water", 5, "internal_transfer")])
        world.at = START + 60_000
        world.fact("pilot-1", "observed", {}, [])
        self.ends(world)
        begun = [({**entry["at"], **move["to"]}["place"], move["amount"]) for entry in self.journal for move in entry["moves"] if move["unit"] == "item:water" and move["to"]["account"] == "held:custody"]
        self.assertEqual((begun, self.held()), ([("hold:pilot-1", "5")], {"water aurora": 9, "water hold:pilot-1": 5}))
        self.assertEqual([event["data"] for event in read_lines(self.folder / "events.ndjson") if event["kind"] == "open"], [{"goods": [{"item": "water", "units": "9", "place": "aurora", "amount": None}]}])

    def test_goods_of_others_that_fill_one_hold_are_looked_for_in_the_next(self):
        world, holds = World(["pilot-1", "pilot-2"]), {}
        world.at = START - 60_000
        for pilot, units in ("pilot-1", 3), ("pilot-2", 4):
            world.fact(pilot, "command", {}, [(f"stock:pilot_cargo:{pilot}:water", "stock:carried_freight:water", "item:water", units, "internal_transfer")])
        world.fact("pilot-2", "command", {}, [("stock:carried_freight:water", "equity:opening_balance:water", "item:water", 2, "starter_capital")])
        world.at = START + 60_000
        world.fact("pilot-1", "observed", {}, [])
        self.ends(world)
        for entry in self.journal:
            for move in entry["moves"]:
                if move["unit"] == "item:water" and move["to"]["account"].startswith("held:"):
                    holds[{**entry["at"], **move["to"]}["place"], move["to"]["account"]] = int(move["amount"])
        self.assertEqual(holds, {("hold:pilot-1", "held:custody"): 3, ("hold:pilot-2", "held:custody"): 2, ("hold:pilot-2", "held:free"): 2})

    def test_freight_that_is_not_all_there_is_said_and_never_taken_from_our_goods(self):
        for seen, ours, noted in (7, 2, {}), (3, 0, {"goods of others were not seen where they should be": 1}):
            world = World(["pilot-1"], 5000)
            self.bought(world, "water", 2, 100)
            world.fact("pilot-1", "command", world.command("spacemolt_shipping", "accept", shipment_id="shipment-1"), [(WATER, "stock:carried_freight:water", "item:water", 5, "internal_transfer")])
            world.held["item:water", "hold:pilot-1"] = seen
            world.fact("pilot-1", "observed", {}, [])
            self.ends(world)
            counted = [one["units"] for event in read_lines(self.folder / "events.ndjson") if event["id"] == "postgres:4/count" for one in event["data"]["goods"] if one["item"] == "water"]
            self.assertEqual((counted, self.noted()), ([str(ours)], noted))

    def test_cargo_that_a_switch_of_ships_unloads_lies_in_the_locker(self):
        for named, parts, stored in (3, (5,), 3), (3, (2, 3), 3), (9, (2, 3), 5), (2, (2, 3), 2):
            world = self.full(ore=5)
            unloaded = [{"item_id": "ore", "quantity": named}]
            world.fact("pilot-1", "command", world.command("spacemolt_ship", "switch_ship", active_ship_id="ship-2", stored_ship_id="ship-1", cargo_to_storage=unloaded), [
                ("expense:ship_fitting:ore", ORE, "item:ore", part, "cash_realized") for part in parts])
            self.ends(world)
            self.assertEqual(self.held(), some({"ore locker:aurora": stored, "ore fitted": 5 - stored}), (named, parts))
            self.assertEqual(self.left_out["booked_before_seen"], [{"place": "locker:aurora:pilot-1", "lot": None, "unit": "item:ore", "amount": str(stored)}])

    def test_two_goods_at_one_price_share_it_by_their_units(self):
        world = World(["pilot-1"], 5000)
        self.bought(world, "ore", 10, 100)
        world.fact("pilot-1", "command", world.command("spacemolt", "craft"), [
            ("expense:craft_input:ore", ORE, "item:ore", 10, "cash_realized"),
            *((f"stock:pilot_cargo:pilot-1:{item}", f"revenue:crafting_output:{item}", f"item:{item}", units, "cash_realized") for item, units in (("steel", 3), ("slag", 1)))])
        self.ends(world)
        self.assertEqual((stock(self.journal), self.left_out["notes"]), ({"steel": 750, "slag": 250}, []))

    def test_an_order_that_is_filled_in_part_buys_and_waits(self):
        world = World(["pilot-1"], 50_000)
        listed = {"quantity_listed": 6, "quantity_filled": 4, "price_each": 15, "listing_fee": 1}
        world.fact("pilot-1", "command", world.command("spacemolt_market", "create_buy_order", item_id="water", total_cost=56, **listed), [
            ("expense:market_purchase", PAID, "cr", 14_700, "cash_realized"), ("asset:escrow:pilot:pilot-1", "expense:market_purchase", "cr", 9000, "cash_realized"),
            (WATER, "revenue:purchase_volume:water", "item:water", 4, "cash_realized")])
        self.assertEqual(self.ends(world), {"asset:cash": 35_300, "asset:restricted": 9000, "asset:stock": 5600, "expense:fee": 100, "equity:opening": -50_000})
        self.assertEqual(self.left_out["booked_before_seen"], [])

    def test_a_new_buy_order_sets_aside_what_its_answer_says(self):
        two = [{"quantity_listed": 2, "price_each": 9, "listing_fee": 1}, "skipped", {"quantity_listed": 3, "price_each": 5, "listing_fee": 2}]
        for paid, came, details, waits, bought, fee, unseen in (
            (3650, 0, {"quantity_listed": 4, "price_each": 9, "listing_fee": 0.5}, 3600, 0, 50, 0),
            (14_700, 4, {"quantity_listed": 6, "quantity_filled": 4, "price_each": 15, "listing_fee": 1}, 9000, 5600, 100, 0),
            (14_700, 4, {"quantity_listed": 6, "listing_fee": 1}, 0, 14_600, 100, 0),
            (5600, 4, {"price_each": 15}, 0, 5600, 0, 0),
            (3700, 0, {"listing_fee": 1}, 3600, 0, 100, 0),
            (3500, 0, {"quantity_listed": 4, "price_each": 9}, 3500, 0, 0, 0),
            (300, 0, {"quantity_listed": 4, "price_each": 9, "listing_fee": 5}, 0, 0, 300, 0),
            (3600, 0, {"results": two}, 3300, 0, 300, 0),
            (3800, 0, {"quantity_listed": 4, "price_each": 9, "remaining_escrowed": 38}, 3800, 0, 0, 0),
            (5600, 0, {"quantity_listed": 0, "quantity_filled": 4, "price_each": 14, "item_id": "water"}, 0, 5600, 0, 4),
        ):
            world = World(["pilot-1"], 50_000)
            goods = [(WATER, "revenue:purchase_volume:water", "item:water", came, "cash_realized")] if came else []
            world.fact("pilot-1", "command", world.command("spacemolt_market", "create_buy_order", **details), [("expense:market_purchase", PAID, "cr", paid, "cash_realized"), *goods])
            self.assertEqual(self.ends(world), some({"asset:cash": 50_000 - paid, "asset:restricted": waits, "asset:stock": bought, "expense:fee": fee, "equity:opening": -50_000}), details)
            ahead = [{"place": None, "lot": "bids:pilot-1", "unit": "cr", "amount": str(waits)}] if waits else []
            ahead += [{"place": "locker:aurora:pilot-1", "lot": None, "unit": "item:water", "amount": str(unseen)}] if unseen else []
            self.assertEqual(self.left_out["booked_before_seen"], ahead)

    @staticmethod
    def full(**holds):
        world = World(["pilot-1"])
        world.fact("pilot-1", "command", {}, [
            (f"stock:pilot_cargo:pilot-1:{item}", f"equity:opening_balance:{item}", f"item:{item}", units, "starter_capital") for item, units in holds.items()])
        return world

    def test_a_new_sell_order_keeps_what_its_answer_does_not_call_sold(self):
        for details, got, waits, missing in (
            ({"quantity_listed": 6, "quantity_filled": 4}, 6000, 6, 0), ({}, 6000, 0, 0), ({}, 0, 10, 0), ({"quantity_filled": 12}, 6000, 0, 0),
            ({"results": [{"quantity_filled": 1}, {"quantity_filled": 3}]}, 6000, 6, 0), ({"quantity_filled": 4}, 0, 6, 4),
        ):
            world, money = self.full(water=10), [(PAID, "revenue:market_sale", "cr", got, "cash_realized")] if got else []
            world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order", **details), [
                ("expense:cogs_volume:water", WATER, "item:water", 10, "cash_realized"), *money])
            self.assertEqual(self.ends(world), some({"asset:cash": got, "revenue:goods": -got}))
            self.assertEqual((self.held(), unexplained(self.journal)), (
                some({"water asks:aurora:pilot-1": waits}), some({("item:water", "hold:pilot-1"): missing})), details)

    def test_a_cancelled_order_gives_back_what_was_set_aside(self):
        for listed, back, stays, found in (4, 3600, 0, 0), (4, 4000, 0, 400), (0, 3600, 0, 3600), (4, 2000, 1600, 0):
            world = World(["pilot-1"], 50_000)
            if listed:
                world.fact("pilot-1", "command", world.command("spacemolt_market", "create_buy_order", quantity_listed=listed, price_each=9), [
                    ("expense:market_purchase", PAID, "cr", 900 * listed, "cash_realized")])
            world.fact("pilot-1", "command", world.command("spacemolt_market", "cancel_order"), [(PAID, "revenue:market_sale", "cr", back, "cash_realized")])
            self.assertEqual(self.ends(world), some({
                "asset:cash": 50_000 - 900 * listed + back, "asset:restricted": stays, "equity:opening": -50_000, "equity:unidentified": -found}))
        world = self.full(water=10)
        world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order"), [("expense:cogs_volume:water", WATER, "item:water", 10, "cash_realized")])
        world.fact("pilot-1", "command", world.command("spacemolt_market", "cancel_order"), [(WATER, "expense:cogs_volume:water", "item:water", 10, "cash_realized")])
        self.ends(world)
        self.assertEqual((self.held(), unexplained(self.journal), self.left_out["booked_before_seen"]), ({"water hold:pilot-1": 10}, {}, []))

    def test_goods_that_left_with_a_new_order_and_are_not_in_it_are_missing(self):
        for told, waits, missing in ({"quantity_listed": 6}, 6, 4), ({"quantity_listed": 8}, 8, 2), ({"quantity_listed": 10}, 10, 0), ({}, 6, 4):
            world = World(["pilot-1"])
            world.fact("pilot-1", "command", {}, [(WATER, "equity:opening_balance:water", "item:water", 10, "starter_capital")])
            world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order", item_id="water", **told), [
                ("expense:cogs_volume:water", WATER, "item:water", 10, "cash_realized"),
                ("stock:market_escrow:pilot-1:aurora:water", "expense:cogs_volume:water", "item:water", 6, "cash_realized")])
            self.ends(world)
            self.assertEqual((self.held(), unexplained(self.journal)), ({"water asks:aurora:pilot-1": waits}, some({("item:water", "hold:pilot-1"): missing})))
            self.assertEqual(self.early(), some({("aurora", "item:water"): waits - 6}))

    def test_what_is_free_is_given_and_what_has_no_price_is_bought_at_an_unknown_one(self):
        for details, source in ({"cost": 0}, "in:given"), ({}, "in:bought"):
            world = World(["pilot-1"], 5000)
            world.fact("pilot-1", "command", world.command("spacemolt", "refuel", fuel=5, **details), [
                (TANK, "revenue:purchase_volume:fuel", "item:fuel", 5, "cash_realized")])
            self.ends(world)
            sources = [move["from"]["account"] for entry in self.journal for move in entry["moves"] if move["unit"] == "item:fuel"]
            self.assertEqual([account for account in sources if account.startswith("in:")], [source])

    def test_a_sale_of_more_than_we_have_moves_no_goods(self):
        for has, left, cost in (4, {}, 400), (3, {"steel hold:pilot-1": 3}, 0):
            world = World(["pilot-1"], 5000)
            self.bought(world, "steel", has, 100)
            world.fact("pilot-1", "command", world.command("spacemolt", "sell", item_id="steel", quantity_sold=4), [(PAID, "revenue:market_sale", "cr", 1200, "cash_realized")])
            sums = self.ends(world)
            self.assertEqual((sums["revenue:goods"], sums.get("expense:goods", 0), self.held()), (-1200, cost, left))

    def test_a_sale_that_nobody_saw_takes_what_its_pilot_offered_and_nothing_from_the_store(self):
        sold = "spacemolt", "sell"
        for offered, left, cost in (4, {"steel asks:aurora:pilot-1": 1}, 300), (0, {"steel aurora": 4}, 0):
            world = World(["pilot-1"], 5000)
            self.bought(world, "steel", 4, 100)
            asked = world.command("spacemolt_market", "create_sell_order", quantity_listed=4) if offered else world.command("spacemolt_storage", "deposit")
            away = "expense:cogs_volume:steel" if offered else "stock:lockbox:aurora:steel"
            world.fact("pilot-1", "command", asked, [(away, STEEL, "item:steel", 4, "cash_realized")])
            world.fact("pilot-1", "command", world.command(*sold, item_id="steel", quantity_sold=3), [(PAID, "revenue:market_sale", "cr", 1200, "cash_realized")])
            sums = self.ends(world)
            self.assertEqual((sums["revenue:goods"], sums.get("expense:goods", 0), self.held()), (-1200, cost, left))

    def test_a_shipment_that_is_handed_over_is_the_one_that_was_named(self):
        world = World(["pilot-1"])
        for number in 1, 2:
            world.fact("pilot-1", "command", world.command("spacemolt_shipping", "accept", shipment_id=f"shipment-{number}"), [
                (WATER, "stock:carried_freight:water", "item:water", 3, "internal_transfer")])
        world.fact("pilot-1", "command", world.command("spacemolt_shipping", "deliver", shipment_id="shipment-2"), [
            ("expense:cogs_volume:water", WATER, "item:water", 3, "cash_realized")])
        self.ends(world)
        self.assertEqual([entry["at"]["lot"] for entry in self.journal if entry["kind"] == "close"], ["shipment:shipment-2"])

    def test_a_shipment_that_nobody_names_comes_back_all_the_same(self):
        world = World(["pilot-1"], 5000)
        self.bought(world, "water", 3, 100)
        for way in 1, -1:
            world.fact("pilot-1", "command", world.command("spacemolt_shipping", "post" if way > 0 else "cancel"), [
                (*("asset:shipping_escrow", PAID)[::way], "cr", 800, "internal_transfer"), (*("stock:shipping_transit:aurora:water", WATER)[::way], "item:water", 3, "internal_transfer")])
        self.assertEqual((self.ends(world), self.held(), unexplained(self.journal)), ({"asset:cash": 4700, "asset:stock": 300, "equity:opening": -5000}, {"water hold:pilot-1": 3}, {}))

    def test_of_two_shipments_without_a_name_the_one_that_fits_comes_back(self):
        for cash, units, left in (500, 2, {"asset:restricted": 800, "water shipment": 3}), (800, 3, {"asset:restricted": 500, "water shipment": 2}):
            world = World(["pilot-1"], 5000)
            self.bought(world, "water", 5, 100)
            for action, price, goods in ("post", 800, 3), ("post", 500, 2), ("cancel", cash, units):
                way = 1 if action == "post" else -1
                world.fact("pilot-1", "command", world.command("spacemolt_shipping", action), [
                    (*("asset:shipping_escrow", PAID)[::way], "cr", price, "internal_transfer"), (*("stock:shipping_transit:aurora:water", WATER)[::way], "item:water", goods, "internal_transfer")])
            sums = self.ends(world)
            self.assertEqual(({"asset:restricted": sums["asset:restricted"], **self.held("shipment")}, len(self.closed())), (left, 1))

    def test_a_reward_names_who_paid_it(self):
        for name, account, code, always in (
            ("spacemolt_shipping/deliver", "revenue:mission_or_bounty", "revenue:service:freight", None), ("spacemolt/unload_passenger", "revenue:passenger_fare", "revenue:service:fare", "citizens"),
        ):
            for field, party in ("shipper", "vega"), ("counterparty_id", "kestrel"), (None, None):
                world = World(["pilot-1"], 5000)
                world.fact("pilot-1", "command", world.command(*name.split("/"), **({field: party} if field else {})), [(PAID, account, "cr", 800, "cash_realized")])
                self.ends(world)
                paid = [{**entry["at"], **move["from"]} for entry in self.journal for move in entry["moves"] if move["from"]["account"].startswith("revenue:")]
                self.assertEqual([(one["account"], one.get("party")) for one in paid], [(code, always or party)])

    def test_a_lost_hold_loses_our_goods_first_and_then_those_of_others(self):
        world = World(["pilot-1"], 50_000)
        self.bought(world, "water", 2, 100)
        world.fact("pilot-1", "command", world.command("spacemolt_shipping", "accept", shipment_id="shipment-1"), [
            (WATER, "stock:carried_freight:water", "item:water", 5, "internal_transfer")])
        world.fact("pilot-1", "ship_lost", {}, [("expense:casualty_or_disposal:water", WATER, "item:water", 7, "casualty_writeoff")])
        self.assertEqual((self.ends(world)["expense:loss"], self.held()), (200, {}))
        self.assertIn({"note": "goods of others were lost, and nobody says what we owe for them", "times": "1"}, self.left_out["notes"])

    def test_income_goes_to_a_holder_before_a_payment_does(self):
        world = World(["pilot-1"], 5000)
        first = world.fact("pilot-1", "observed", {}, [(PAID, "equity:unattributed", "cr", 100, "audit_adjustment")], seen=False)
        world.at += 60_000
        world.post(f"{first}|v2", first, START + 2000, "pilot-1", [
            ("equity:unattributed", PAID, "cr", 1250, "cash_realized"), ("asset:shipping_escrow", "revenue:mission_or_bounty", "cr", 50, "cash_realized"),
            ("asset:shipping_escrow", "equity:unattributed", "cr", 950, "cash_realized"), ("expense:exchange_or_service_fee", "equity:unattributed", "cr", 200, "cash_realized")],
            corrects=first, known=world.at)
        world.reread.append((world.at, {"source_group_id": first, "interpretation_version": "2", "updated_at_ms": str(world.at)}))
        sums = self.ends(world)
        self.assertEqual(sums, {"asset:cash": 3850, "asset:restricted": 1000, "equity:opening": -5000, "revenue:service": -50, "expense:fee": 200})
        earned = [move["to"]["account"] for entry in self.journal for move in entry["moves"] if move["from"]["account"].startswith("revenue:")]
        self.assertEqual(earned, ["asset:restricted"])

    CELL, CRATE = (f"stock:pilot_cargo:pilot-1:{item}" for item in ("cell", "crate"))

    def test_a_cell_that_becomes_fuel_hands_on_its_cost(self):
        for burned, paid, cells, want, has in (
            (0, 0, 2, {"asset:cash": 4200, "asset:stock": 800}, {"cell": 400, "fuel": 400}),
            (3, 0, 2, {"asset:cash": 4200, "asset:stock": 680, "expense:fuel": 120}, {"cell": 400, "fuel": 280}),
            (0, 500, 1, {"asset:cash": 3700, "asset:stock": 1100, "expense:fuel": 200}, {"cell": 600, "fuel": 500}),
        ):
            world = World(["pilot-1"], 5000)
            self.bought(world, "cell", 4, 200)
            world.fact("pilot-1", "command", world.command("spacemolt", "refuel"), [
                ("expense:fuel_burn:cell", self.CELL, "item:cell", cells, "cash_realized"), (TANK, "revenue:purchase_volume:fuel", "item:fuel", 10, "cash_realized"),
                *([("expense:fuel_burn:fuel", TANK, "item:fuel", burned, "cash_realized")] if burned else []),
                *([("expense:fuel_purchase", PAID, "cr", paid, "cash_realized")] if paid else [])])
            self.assertEqual((self.ends(world), stock(self.journal)), ({**want, "equity:opening": -5000}, has))

    def test_cells_that_burn_make_fuel_only_when_fuel_comes_in(self):
        for action, moves, more in ("refuel", [], {}), ("travel", [(WATER, "revenue:purchase_volume:water", "item:water", 3, "cash_realized")], {"water hold:pilot-1": 3}):
            world = World(["pilot-1"], 5000)
            self.bought(world, "cell", 4, 200)
            world.fact("pilot-1", "command", world.command("spacemolt", action), [("expense:fuel_burn:cell", self.CELL, "item:cell", 2, "cash_realized"), *moves])
            self.assertEqual((self.ends(world), self.held(), stock(self.journal)), (
                {"asset:cash": 4200, "asset:stock": 400, "expense:fuel": 400, "equity:opening": -5000}, {"cell hold:pilot-1": 2, **more}, {"cell": 400}))

    def test_supplies_used_beside_a_job_are_no_part_of_it(self):
        world = World(["pilot-1"], 5000)
        self.bought(world, "ore", 8, 100)
        self.bought(world, "crate", 1, 300)
        world.fact("pilot-1", "command", world.command("spacemolt", "craft"), [
            ("expense:craft_input:ore", ORE, "item:ore", 8, "cash_realized"), (STEEL, "revenue:crafting_output:steel", "item:steel", 4, "cash_realized"),
            ("expense:consumables:crate", self.CRATE, "item:crate", 1, "cash_realized")])
        self.assertEqual((self.ends(world), stock(self.journal)), ({"asset:cash": 3900, "asset:stock": 800, "expense:supplies": 300, "equity:opening": -5000}, {"steel": 800}))

    def test_an_opened_crate_hands_its_cost_to_what_was_in_it(self):
        for found, want in (5, {"asset:stock": 300}), (0, {"expense:supplies": 300}):
            world = World(["pilot-1"], 5000)
            self.bought(world, "crate", 1, 300)
            world.fact("pilot-1", "command", world.command("spacemolt", "use_item"), [
                ("expense:consumables:crate", self.CRATE, "item:crate", 1, "cash_realized"), *([(ORE, "revenue:consumable_yield:ore", "item:ore", found, "cash_realized")] if found else [])])
            self.assertEqual(self.ends(world), {"asset:cash": 4700, "equity:opening": -5000, **want})
            self.assertEqual(self.held(), {"ore hold:pilot-1": 5} if found else {})

    def test_a_gift_names_its_giver_or_is_only_found(self):
        for sender, sums in ("vega", {"equity:contributed": -700}), (None, {"equity:unidentified": -700}):
            world = World(["pilot-1"], 5000)
            world.fact("pilot-1", "gift_received", {"signal": "gift_received", "events": [{"name": "gift_received", "detail": {"senderId": sender}}]}, [
                (PAID, "asset:transfer_control_in:fleet", "cr", 700, "internal_transfer"), (WATER, "stock:gift_transit:aurora:water", "item:water", 5, "internal_transfer")])
            self.assertEqual((self.ends(world), self.held()), ({"asset:cash": 5700, "equity:opening": -5000, **sums}, {"water hold:pilot-1": 5}))
            self.assertEqual({entry["at"].get("party") for entry in self.journal if entry["kind"] in ("collect", "gain")}, {"vega"} if sender else set())
            self.assertEqual(unexplained(self.journal), {} if sender else {"postgres:2/found": 700, ("item:water", "hold:pilot-1"): -5})

    def test_goods_handed_in_for_a_mission_are_the_cost_of_its_reward(self):
        world = World(["pilot-1"], 5000)
        self.bought(world, "water", 3, 100)
        world.fact("pilot-1", "command", world.command("spacemolt", "complete_mission"), [
            ("expense:cogs_volume:water", WATER, "item:water", 3, "cash_realized"), (PAID, "revenue:mission_or_bounty", "cr", 1200, "cash_realized")])
        self.assertEqual((self.ends(world), self.held()), ({"asset:cash": 5900, "equity:opening": -5000, "revenue:service": -1200, "expense:goods": 300}, {}))

    def test_a_shipment_gives_back_no_more_than_it_took(self):
        world = World(["pilot-1"], 5000)
        self.bought(world, "water", 6, 100)
        ends = ("asset:shipping_escrow", PAID), ("stock:shipping_transit:aurora:water", WATER)
        for name in "shipment-1", "shipment-2":
            world.fact("pilot-1", "command", world.command("spacemolt_shipping", "post", shipment_id=name), [(*ends[0], "cr", 800, "internal_transfer"), (*ends[1], "item:water", 3, "internal_transfer")])
        world.fact("pilot-1", "command", world.command("spacemolt_shipping", "cancel", shipment_id="shipment-2"), [
            (*ends[0][::-1], "cr", 800, "internal_transfer"), (*ends[1][::-1], "item:water", 5, "internal_transfer")])
        self.assertEqual((self.ends(world), self.held()), ({"asset:cash": 3600, "asset:restricted": 800, "asset:stock": 600, "equity:opening": -5000}, {"water hold:pilot-1": 5, "water shipment": 3}))
        self.assertEqual((unexplained(self.journal), self.closed()), ({("item:water", "hold:pilot-1"): -2}, ["shipment:shipment-2"]))

    def test_a_shipment_that_comes_back_in_part_stays_open(self):
        world, ends = World(["pilot-1"], 5000), ("stock:shipping_transit:aurora:water", WATER)
        self.bought(world, "water", 5, 100)
        for name, way, units in ("post", 1, 5), ("cancel", -1, 2):
            world.fact("pilot-1", "command", world.command("spacemolt_shipping", name, shipment_id="shipment-1"), [(*ends[::way], "item:water", units, "internal_transfer")])
        self.assertEqual((self.ends(world)["asset:stock"], self.held(), self.closed()), (500, {"water hold:pilot-1": 2, "water shipment": 3}, []))

    def test_what_a_receipt_showed_first_meets_what_is_seen_later_in_the_same_direction(self):
        nobody, locker = "equity:unattributed:steel", "stock:pilot_storage:pilot-1:aurora:steel"
        for name, place, account, early, seen, gap, left in (
            ("buy", "locker:aurora:pilot-1", locker, 4, (3, 2), -1, 0), ("buy", "locker:aurora:pilot-1", locker, 4, (-2,), 2, 4),
            ("sell", "hold:pilot-1", STEEL, -4, (-3, -2), 1, 0), ("sell", "hold:pilot-1", STEEL, -4, (2,), -2, -4),
        ):
            world, money = World(["pilot-1"], 5000), ("expense:market_purchase", PAID) if name == "buy" else (PAID, "revenue:market_sale")
            self.bought(world, "steel", 9, 100)
            world.fact("pilot-1", "command", world.command("spacemolt", name, item_id="steel", quantity=4), [(*money, "cr", 400, "cash_realized")], seen=False)
            for change in seen:
                world.fact("pilot-1", "observed", {}, [(*((account, nobody) if change > 0 else (nobody, account)), "item:steel", abs(change), "audit_adjustment")], seen=False)
            self.ends(world)
            self.assertEqual((unexplained(self.journal).get(("item:steel", place), 0), self.early()), (gap, {(place, "item:steel"): left} if left else {}), (name, seen))

    def test_a_first_sight_that_shows_less_than_a_receipt_put_there_leaves_the_rest_missing(self):
        locker = "stock:pilot_storage:pilot-1:aurora:water"
        for seen, opened, missing in (4, 6, 0), (3, 6, 1), (9, 11, 0):
            world = self.full(water=6)
            world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit", target="self"), [("stock:self_transfer:aurora:water", WATER, "item:water", 4, "internal_transfer")])
            world.fact("pilot-1", "observed", {}, [(locker, "equity:opening_balance:water", "item:water", seen, "starter_capital")])
            self.ends(world)
            began = sum(int(move["amount"]) for entry in self.journal for move in entry["moves"] if move["from"]["account"] == "in:opening" and move["unit"] == "item:water")
            self.assertEqual((began, self.held(), unexplained(self.journal), self.early()), (
                opened, {"water hold:pilot-1": 2, "water locker:aurora": seen}, some({("item:water", "locker:aurora:pilot-1"): missing}), {}))

    def test_what_is_found_in_an_offer_that_nobody_placed_has_a_lot(self):
        world = self.full(water=6)
        world.fact("pilot-1", "observed", {}, [
            ("asset:escrow:pilot:pilot-1", "equity:unattributed", "cr", 300, "audit_adjustment"), ("stock:market_escrow:pilot-1:aurora:water", "equity:unattributed:water", "item:water", 5, "audit_adjustment")])
        self.assertEqual((self.ends(world), self.held()), ({"asset:restricted": 300, "equity:unidentified": -300}, {"water hold:pilot-1": 6, "water asks:aurora:pilot-1": 5}))
        self.assertEqual({entry["at"]["lot"] for entry in self.journal if entry["kind"] == "begin"}, {"bids:pilot-1", "asks:aurora:pilot-1"})

    def test_an_order_stays_open_when_it_is_empty(self):
        world = World(["pilot-1"], 5000)
        bid, ends = world.command("spacemolt_market", "create_buy_order", quantity_listed=4, price_each=3), ("expense:market_purchase", PAID)
        world.fact("pilot-1", "command", bid, [(*ends, "cr", 1200, "cash_realized")])
        world.fact("pilot-1", "command", world.command("spacemolt_market", "cancel_order"), [(PAID, "revenue:market_sale", "cr", 1200, "cash_realized")])
        world.fact("pilot-1", "command", bid, [(*ends, "cr", 1200, "cash_realized")])
        self.assertEqual((self.ends(world), self.closed()), ({"asset:cash": 3800, "asset:restricted": 1200, "equity:opening": -5000}, []))

    def test_fuel_that_nobody_saw_arrive_is_in_the_tank(self):
        world = World(["pilot-1"], 5000)
        world.held["item:fuel", "tank:pilot-1"] += 4
        world.fact("pilot-1", "command", world.command("spacemolt", "refuel", fuel=4, cost=12), [("expense:fuel_purchase", PAID, "cr", 1200, "cash_realized")])
        self.assertEqual((self.ends(world), self.held(), self.early()), (
            {"asset:cash": 3800, "asset:stock": 1200, "equity:opening": -5000}, {"fuel tank:pilot-1": 4}, {("tank:pilot-1", "item:fuel"): 4}))

    def test_several_goods_that_nobody_saw_have_no_price_of_their_own(self):
        rows = {"results": [{"item_id": "ore", "quantity": 2}, {"item_id": "steel", "quantity": 1}]}
        for name, told, ends, sums, lot in (
            ("buy", rows, ("expense:market_purchase", PAID), {"asset:cash": 4100, "asset:advance": 900}, "purchase:postgres:2"), ("sell", rows, (PAID, "revenue:market_sale"), {"asset:cash": 5900, "revenue:goods": -900}, None),
            ("buy", {"item_id": "ore"}, ("expense:market_purchase", PAID), {"asset:cash": 4100, "asset:advance": 900}, "purchase:postgres:2"),
        ):
            world = World(["pilot-1"], 5000)
            world.fact("pilot-1", "command", world.command("spacemolt", name, **told, seller="vega"), [(*ends, "cr", 900, "cash_realized")])
            self.assertEqual((self.ends(world), self.held()), ({**sums, "equity:opening": -5000}, {}))
            claims = [{**entry["at"], **move["to"]} for entry in self.journal for move in entry["moves"] if move["to"]["account"] == "asset:advance"]
            self.assertEqual([(one["lot"], one["party"]) for one in claims], [(lot, "vega")] if lot else [])

    def test_a_sale_of_goods_that_nobody_can_name_keeps_its_fee(self):
        world = World(["pilot-1"], 5000)
        world.fact("pilot-1", "command", world.command("spacemolt", "sell", results=[{"item_id": "ore", "quantity": 2}, {"item_id": "steel", "quantity": 1}]), [
            (PAID, "revenue:market_sale", "cr", 900, "cash_realized"), ("expense:exchange_or_service_fee", "revenue:market_sale", "cr", 100, "cash_realized")])
        self.assertEqual(self.ends(world), {"asset:cash": 5900, "revenue:goods": -1000, "expense:fee": 100, "equity:opening": -5000})

    def test_a_trade_between_own_pilots_may_have_goods_or_money_only(self):
        transit, wallets = "stock:fleet_trade_transit:aurora:water", ("asset:transfer_control_out:fleet", "asset:transfer_control_in:fleet")
        for goods, money in (3, 0), (0, 700), (3, 700):
            world = World(["pilot-1", "pilot-2"], 5000)
            self.bought(world, "water", 3, 100)
            for pilot, other, ways in ("pilot-1", "pilot-2", (1, -1)), ("pilot-2", "pilot-1", (-1, 1)):
                hold, wallet = f"stock:pilot_cargo:{pilot}:water", f"asset:pilot_wallet:{pilot}"
                moves = [(*(transit, hold)[::ways[0]], "item:water", goods, "internal_transfer")] * bool(goods)
                moves += [(*((wallets[0], wallet) if ways[1] > 0 else (wallet, wallets[1])), "cr", money, "internal_transfer")] * bool(money)
                world.fact(pilot, "command", world.command("spacemolt_social", "trade_accept", partner_id=other), moves)
            self.assertEqual(self.ends(world), {"asset:cash": 9700, "asset:stock": 300, "equity:opening": -10_000})
            self.assertEqual((held_by_gaiap(self.journal, self.left_out), unexplained(self.journal)), (some(world.held), {}))

    def test_what_nobody_saw_in_between_passes_through_the_purse_of_its_holder(self):
        for pilot, who, base, places in (
            ("pilot-1", "pilot-1", "aurora", {"wallet:pilot-1", "hold:pilot-1"}), ("pilot-1", None, None, {"wallet:pilot-1", "hold:pilot-1"}),
            (None, "pilot-1", None, {"wallet:pilot-1", "hold:pilot-1"}), (None, None, "borealis", {"treasury", "borealis"}), (None, None, None, {"treasury", "aurora"}),
        ):
            world = World(["pilot-1"])
            id = world.fact("pilot-1", "observed", {}, [
                ("expense:exchange_or_service_fee", "revenue:mission_or_bounty", "cr", 50, "cash_realized"), ("expense:fuel_burn:ore", "revenue:extraction_volume:ore", "item:ore", 3, "cash_realized")])
            world.mark(id, pilot_id=pilot)
            for _, row in world.postings:
                row["base_id"], row["pilot_id"] = base, who
            self.assertEqual((self.ends(world), self.held()), ({"revenue:service": -50, "expense:fee": 50}, {}))
            ends = {end["place"] for entry in self.journal for move in entry["moves"] for end in ({**entry["at"], **move[side]} for side in ("from", "to")) if end["account"] in ("asset:cash", "held:free")}
            self.assertEqual(ends, places)

    def test_a_fee_that_may_come_back_waits_with_the_empire(self):
        world, ends = World(["pilot-1"], 5000), ("expense:citizenship_fee", PAID)
        for name, way in ("apply", 1), ("withdraw", -1):
            world.fact("pilot-1", "command", world.command("spacemolt_citizenship", name), [(*ends[::way], "cr", 700, "cash_realized")])
            waits = 700 * (way > 0)
            self.assertEqual(self.ends(world), some({"asset:cash": 5000 - waits, "asset:restricted": waits, "equity:opening": -5000}))
            self.assertEqual([(entry["at"]["lot"], entry["at"].get("party")) for entry in self.journal if entry["kind"] == "begin"], [("citizenship:pilot-1", "empire")])

    def test_what_has_no_order_belongs_to_the_only_one_of_its_receipt(self):
        for orders, wants in ((("order-1", None), {"order-1"}), (("order-1", "order-2", None), {"order-1", "order-2", None})):
            world = World(["pilot-1"], 5000)
            items = ["water", "ore", "steel"][:len(orders)]
            id = world.fact("pilot-1", "command", world.command("spacemolt", "mine"), [
                (f"stock:pilot_cargo:pilot-1:{item}", f"revenue:extraction_volume:{item}", f"item:{item}", 1, "cash_realized") for item in items])
            for _, row in world.postings:
                if row["event_id"] == id:
                    row["order_id"] = dict(zip(items, orders))[row["unit"][5:]]
            self.ends(world)
            told = [entry["at"].get("purpose") for entry in self.journal if entry["kind"] == "gain"]
            self.assertEqual((set(told), len(told)), (wants, len(wants)))

    def test_a_facility_is_bought_or_built(self):
        for name, seller, kinds in ("buy_listing", {"seller": "vega"}, ["buy"]), ("faction_build", {}, ["begin", "spend", "yield"]):
            world = World(["pilot-1"], 5000)
            world.fact("pilot-1", "command", world.command("spacemolt_facility", name, facility_id="smelter-1", **seller), [("asset:ppe:facilities:aurora", PAID, "cr", 700, "cash_realized")])
            self.assertEqual(self.ends(world), {"asset:cash": 4300, "asset:plant": 700, "equity:opening": -5000})
            told = [entry for entry in self.journal if entry["id"].startswith("postgres:2/") and entry["kind"] != "count"]
            self.assertEqual(([entry["kind"] for entry in told], told[0]["at"].get("party")), (kinds, seller.get("seller")))
            plant = "asset:ppe:facilities:aurora"
            world.fact("pilot-1", "command", world.command("spacemolt_facility", "faction_upgrade", facility_id="smelter-1"), [(plant, PAID, "cr", 200, "cash_realized")])
            self.assertEqual(self.ends(world), {"asset:cash": 4100, "asset:plant": 900, "equity:opening": -5000})
            world.fact("pilot-1", "command", world.command("spacemolt_facility", "faction_dismantle", facility_id="smelter-1"), [(PAID, plant, "cr", 300, "cash_realized")])
            self.assertEqual(self.ends(world), {"asset:cash": 4400, "expense:impairment": 900 - 300, "equity:opening": -5000})

    def test_a_facility_that_is_torn_down_leaves_parts_without_a_price(self):
        for built, lost in (700, {"expense:impairment": 700}), (0, {}):
            world, plant = World(["pilot-1"], 5000), "asset:ppe:facilities:aurora"
            if built:
                world.fact("pilot-1", "command", world.command("spacemolt_facility", "faction_build", facility_id="smelter-1"), [(plant, PAID, "cr", built, "cash_realized")])
            world.fact("pilot-1", "command", world.command("spacemolt_facility", "faction_dismantle", facility_id="smelter-1"), [
                ("stock:lockbox:aurora:steel", "asset:ppe_materials:aurora:steel", "item:steel", 2, "cash_realized")])
            self.assertEqual((self.ends(world), self.held()), ({"asset:cash": 5000 - built, **lost, "equity:opening": -5000}, {"steel aurora": 2}))
            self.assertEqual(self.closed()[-1:], ["facility:smelter-1"])

    def test_goods_may_go_from_one_lot_straight_into_another(self):
        world, waits = World(["pilot-1"], 5000), "stock:market_escrow:pilot-1:aurora:water"
        self.bought(world, "water", 6, 100)
        gone = "stock:shipping_transit:aurora:water"
        world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order"), [(waits, WATER, "item:water", 5, "internal_transfer")])
        world.fact("pilot-1", "command", world.command("spacemolt_shipping", "post", shipment_id="shipment-1"), [(gone, WATER, "item:water", 1, "internal_transfer")])
        world.fact("pilot-1", "command", world.command("spacemolt_shipping", "post", shipment_id="shipment-1"), [(gone, waits, "item:water", 2, "internal_transfer")])
        self.assertEqual((self.ends(world)["asset:stock"], self.held()), (600, {"water asks:aurora:pilot-1": 3, "water shipment": 3}))

    def test_money_that_leaves_by_an_opening_is_missing(self):
        world, money, fuel = World(["pilot-1"]), (PAID, "equity:opening_balance"), (TANK, "equity:opening_balance:fuel")
        world.fact("pilot-1", "command", {}, [(*money, "cr", 5000, "starter_capital"), (*fuel, "item:fuel", 5, "starter_capital")])
        world.fact("pilot-1", "command", {}, [(*money[::-1], "cr", 100, "starter_capital"), (*fuel[::-1], "item:fuel", 2, "starter_capital")])
        self.assertEqual((self.ends(world), self.held()), ({"asset:cash": 4900, "equity:opening": -5000, "equity:unidentified": 100}, {"fuel tank:pilot-1": 3}))
        self.assertEqual(unexplained(self.journal), {"postgres:2/missing": 100, ("item:fuel", "tank:pilot-1"): 2})

    def test_a_transfer_that_is_read_again_is_one_move_to_the_right_place(self):
        world = World(["pilot-1"])
        world.fact("pilot-1", "command", {}, [(ORE, "equity:opening_balance:ore", "item:ore", 5, "starter_capital")])
        moved = world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit"), [("stock:lockbox:aurora:ore", ORE, "item:ore", 5, "internal_transfer")])
        world.at += 60_000
        world.post(f"{moved}|v2", moved, START + 2000, "pilot-1", [
            (ORE, "stock:lockbox:aurora:ore", "item:ore", 5, "internal_transfer"), ("stock:pilot_storage:pilot-1:aurora:ore", ORE, "item:ore", 5, "internal_transfer")],
            corrects=moved, known=world.at)
        world.reread.append((world.at, {"source_group_id": moved, "interpretation_version": "2", "updated_at_ms": str(world.at)}))
        self.ends(world)
        last = {event["id"].split("/v")[0]: event["data"] for event in read_lines(self.folder / "events.ndjson") if event["evidence"] == [moved] and event["kind"] != "count"}
        self.assertEqual(last, {f"{moved}/move": {"goods": [{"item": "ore", "units": "5", "place": "hold:pilot-1"}], "to": {"place": "locker:aurora:pilot-1"}}})


class Jobs(Small):
    SPOTS = {"hold": "stock:pilot_cargo:pilot-1:{}", "locker": "stock:pilot_storage:pilot-1:aurora:{}", "store": "stock:lockbox:aurora:{}", "away": "stock:lockbox:borealis:{}"}
    CHEAP = "more went into a job than the books held, so its products cost too little"
    TWICE = "ecdysis booked the goods of a job twice, at the message and when it read the queue"

    def yard(self, spot="hold", units=8):
        world = World(["pilot-1"], 5000)
        self.bought(world, "ore", units, 100)
        if spot != "hold":
            world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit"), [(self.SPOTS[spot].format("ore"), ORE, "item:ore", units, "internal_transfer")])
        return world

    def chest(self, world):
        world.fact("pilot-1", "command", {}, [("asset:faction_treasury", "equity:opening_balance", "cr", 5000, "starter_capital"), (self.SPOTS["store"].format("ore"), "equity:opening_balance:ore", "item:ore", 8, "starter_capital")])
        return world

    @staticmethod
    def paid(amount, purse=PAID):
        return [("expense:facility_labor:aurora", purse, "cr", amount, "cash_realized")] if amount else []

    def used(self, spot="hold", units=8):
        return [("expense:craft_input:ore", self.SPOTS[spot].format("ore"), "item:ore", units, "cash_realized")] if units else []

    def made(self, spot="hold", **goods):
        return [(self.SPOTS[spot].format(item), f"revenue:crafting_output:{item}", f"item:{item}", units, "cash_realized") for item, units in goods.items()]

    @staticmethod
    def back(moves):
        return [(source, sink, *rest) for sink, source, *rest in moves]

    @staticmethod
    def bill(labor=0, fee=0, ore=0):
        return {"labor": labor, "fee": fee, "inputs": [{"item_id": "ore", "quantity": ore}] if ore else []}

    @staticmethod
    def order(world, action, args=None, /, tool="spacemolt_facility", **details):
        return {**world.command(tool, action, **details), "args": args or {}}

    def add(self, world, name, moves, args=None, **details):
        details = {"job_id": name, "runs": 2, "produces": [{"item_id": "steel", "quantity": 2}], **details}
        return world.fact("pilot-1", "command", self.order(world, "job_add", args, **details), moves)

    @staticmethod
    def hear(world, storage, moves, *more, **goods):
        told = [{"outputs": [{"itemId": item, "quantity": units} for item, units in made.items()], "storage": where} for where, made in ((storage, goods), *more)]
        return world.fact("pilot-1", "observed", {"events": [{"name": "crafting_update", "detail": one} for one in told]}, moves)

    def read(self, world, moves, *still, facility="mill-1"):
        return world.fact("pilot-1", "command", self.order(world, "job_list", facility_id=facility, jobs=[{"job_id": name} for name in still]), moves)

    def open(self):
        return {one["lot"][4:]: (int(one["cash"]), {unit[5:]: int(units) for unit, units in one["goods"].items()}) for one in self.left_out["unfinished_jobs"]}

    def test_a_job_takes_what_its_answer_says_from_whoever_paid(self):
        chest, faction = "asset:treasury_clearing", {"source": "faction"}
        own = {"asset:cash": 2900, "asset:restricted": 1300, "asset:stock": 800, "equity:opening": -5000}
        shared = {"asset:cash": 3700, "asset:restricted": 1300, "equity:opening": -5000}
        for world, args, moves, sums, early in (
            (self.yard(), {}, self.paid(1300) + self.used(), own, {}),
            (self.yard("locker"), {}, self.paid(1300), own, {("locker:aurora:pilot-1", "item:ore"): -8}),
            (self.yard("locker"), {"source": "storage"}, self.paid(1300) + self.used("locker", 5), own, {("locker:aurora:pilot-1", "item:ore"): -3}),
            (self.chest(World(["pilot-1"])), faction, self.paid(1000, chest) + self.used("store"), shared, {("treasury", "cr"): -300}),
            (self.chest(World(["pilot-1"])), {"deliver_to": "faction:mill"}, [], shared, {("treasury", "cr"): -1300, ("aurora", "item:ore"): -8}),
            (self.chest(World(["pilot-1"], 5000)), {}, [], {"asset:cash": 8700, "asset:restricted": 1300, "equity:opening": -10_000}, {("treasury", "cr"): -1300, ("aurora", "item:ore"): -8}),
        ):
            self.add(world, "job-1", moves, args, escrowed=self.bill(10, 3, 8))
            self.assertEqual((self.ends(world), self.held(), self.early(), self.noted()), (sums, {"ore job": 8}, early, {}))
            self.assertEqual((self.open(), unexplained(self.journal)), ({"job-1": (1300, {"ore": 8})}, {}))

    def test_what_a_job_took_unseen_is_not_missing_when_somebody_looks(self):
        world = self.yard("locker")
        self.add(world, "job-1", self.paid(1300), escrowed=self.bill(10, 3, 8))
        world.fact("pilot-1", "observed", {}, [("equity:unattributed:ore", self.SPOTS["locker"].format("ore"), "item:ore", 8, "audit_adjustment")])
        self.ends(world)
        self.assertEqual((self.held(), self.early(), unexplained(self.journal)), ({"ore job": 8}, {}, {}))
        self.bought(world, "ore", 6, 100)
        world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit"), [(self.SPOTS["locker"].format("ore"), ORE, "item:ore", 6, "internal_transfer")])
        self.add(world, "job-2", self.paid(100), escrowed=self.bill(1, 0, 2))
        self.add(world, "job-3", self.paid(100) + self.used("locker", 5), escrowed=self.bill(1, 0, 4))
        self.ends(world)
        self.assertEqual((self.open(), self.early()), ({"job-1": (1300, {"ore": 8}), "job-2": (100, {"ore": 2}), "job-3": (100, {"ore": 4})}, {("locker:aurora:pilot-1", "item:ore"): -1}))

    def test_what_ecdysis_books_for_the_next_job_was_taken_by_the_one_before(self):
        world = self.yard("locker")
        self.add(world, "job-1", self.paid(1300), escrowed=self.bill(10, 3, 8))
        self.add(world, "job-2", self.paid(100) + self.used("locker"))
        self.ends(world)
        self.assertEqual((self.open(), self.early()), ({"job-1": (1300, {"ore": 8}), "job-2": (100, {})}, {}))

    def test_a_wallet_that_fell_by_less_than_the_bill_got_the_rest_from_somewhere(self):
        want = {"asset:cash": 3400, "asset:restricted": 1300, "asset:stock": 800, "equity:opening": -5000, "equity:unidentified": -500}
        world = self.yard()
        self.add(world, "job-1", self.paid(800) + self.used(), escrowed=self.bill(10, 3, 8))
        self.assertEqual((self.ends(world), self.early(), unexplained(self.journal)), (want, {}, {"postgres:3/found": 500}))
        world = self.yard()
        asked = world.ask("spacemolt_facility/job_add")
        world.unclear("pilot-1", asked, ("equity:unattributed", PAID, "cr", 800, "audit_adjustment"))
        world.answer("pilot-1", asked, {"job_id": "job-1", "escrowed": self.bill(10, 3, 8)}, "expense:facility_labor:aurora", "expense", 1000, *self.used())
        self.assertEqual((self.ends(world), self.early(), unexplained(self.journal)), (want, {}, {"postgres:4/found": 500}))

    def test_goods_from_the_store_are_booked_when_ecdysis_books_them(self):
        world = World(["pilot-1"])
        world.fact("pilot-1", "command", {}, [("asset:faction_treasury", "equity:opening_balance", "cr", 5000, "starter_capital"), (self.SPOTS["store"].format("ore"), "equity:opening_balance:ore", "item:ore", 16, "starter_capital")])
        self.add(world, "job-1", [], escrowed=self.bill(10, 3, 8))
        self.add(world, "job-2", self.paid(1000, "asset:treasury_clearing") + self.used("store"), {"source": "faction"})
        self.ends(world)
        self.assertEqual((self.open(), self.early()), ({"job-1": (1300, {"ore": 8}), "job-2": (1000, {"ore": 8})}, {("treasury", "cr"): -1300, ("aurora", "item:ore"): -8}))

    def test_what_a_job_took_from_nowhere_is_said(self):
        for args, moves, kind, sums, times, opened in (
            ({}, self.paid(1300), "command", {"asset:cash": 2900, "asset:stock": 800, "asset:restricted": 1300}, 1, {"job-1": (1300, {})}),
            ({"source": "cargo"}, self.used(), "command", {"asset:cash": 4200, "asset:stock": 800}, 1, {"job-1": (0, {"ore": 8})}),
            ({}, [], "signal", {"asset:cash": 4200, "asset:stock": 800}, 2, {}),
        ):
            world = self.yard()
            details = {"job_id": "job-1", "runs": 2, "produces": [{"item_id": "steel", "quantity": 2}], "escrowed": self.bill(10, 3, 8)}
            asked = self.order(world, "job_add", args, **details)
            world.fact("pilot-1", kind, asked if kind == "command" else {"signal": "command_resolved", "detail": asked}, moves)
            self.assertEqual((self.ends(world), self.noted(), self.open()), ({**sums, "equity:opening": -5000}, {self.CHEAP: times}, opened))

    def test_jobs_of_one_answer_each_take_their_own(self):
        world = self.yard()
        rows = [{"job_id": "job-1", "escrowed": self.bill(10, 0, 3)}, {"job_id": "job-2", "escrowed": self.bill(2, 3, 5)}, {"job_id": "job-3", "success": False, "escrowed": self.bill(9, 9, 9)}]
        self.add(world, None, self.paid(1500) + self.used(), results=rows)
        self.assertEqual((self.ends(world)["asset:restricted"], self.open(), self.noted()), (1500, {"job-1": (1000, {"ore": 3}), "job-2": (500, {"ore": 5})}, {}))
        for first, second, takes, notes in (4, 4, (4, 4), {}), (9, 5, (8, 0), {self.CHEAP: 1}):
            world = self.yard()
            world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit"), [(self.SPOTS["locker"].format("ore"), ORE, "item:ore", 3, "internal_transfer")])
            rows = [{"job_id": name, "escrowed": self.bill(1, 0, ore)} for name, ore in (("job-1", first), ("job-2", second))]
            self.add(world, None, self.paid(200) + self.used(units=5) + self.used("locker", 3), results=rows)
            self.ends(world)
            self.assertEqual((self.open(), self.noted()), ({name: (100, {"ore": ore} if ore else {}) for name, ore in zip(("job-1", "job-2"), takes)}, notes))

    def test_a_refused_job_takes_nothing(self):
        world = self.yard("locker")
        asked = self.order(world, "job_add", job_id="job-1", escrowed=self.bill(10, 3, 8))
        world.fact("pilot-1", "command", {**asked, "outcome": "error"}, [])
        self.assertEqual((self.ends(world), self.open()), ({"asset:cash": 4200, "asset:stock": 800, "equity:opening": -5000}, {}))

    def test_a_job_and_a_payment_for_another_purpose_in_one_reading(self):
        world = self.yard("locker")
        id = self.add(world, "job-1", [("expense:hull_repair", PAID, "cr", 200, "cash_realized"), *self.paid(1300)], escrowed=self.bill(10, 3, 8))
        for _, row in world.postings:
            if row["event_id"] == id:
                row["order_id"] = "order-1" if row["line_no"] in ("0", "1") else "order-2"
        self.assertEqual((self.ends(world)["asset:restricted"], self.open(), self.early()), (1300, {"job-1": (1300, {"ore": 8})}, {("locker:aurora:pilot-1", "item:ore"): -8}))
        id = world.fact("pilot-1", "command", self.order(world, "job_cancel", job_id="job-1", refunded=self.bill(10, 3, 8)), [("expense:hull_repair", PAID, "cr", 200, "cash_realized"), *self.back(self.paid(1300))])
        for _, row in world.postings:
            if row["event_id"] == id:
                row["order_id"] = "order-1" if row["line_no"] in ("0", "1") else "order-2"
        self.assertEqual((self.ends(world), self.held(), self.early()), ({"asset:cash": 3800, "asset:stock": 800, "expense:upkeep": 400, "equity:opening": -5000}, {"ore locker:aurora": 8}, {}))

    def test_what_an_old_job_made_is_not_from_the_new_one(self):
        world = self.yard(units=16)
        for made in {}, {"steel": 4}:
            self.add(world, f"job-{2 if made else 1}", self.paid(1000) + self.used() + self.made(**made), escrowed=self.bill(10, 0, 8))
        self.ends(world)
        self.assertEqual((stock(self.journal), self.held(), self.open()), ({"ore": 800, "steel": 1800}, {"steel hold:pilot-1": 4, "ore job": 8}, {"job-2": (1000, {"ore": 8})}))

    def test_a_job_that_delivers_in_parts_costs_in_parts(self):
        for product, shares, steps in (
            ({"steel": 4}, 0, (("steel", 1, 750, {"ore": 600, "steel": 450}), ("steel", 1, 500, {"ore": 400, "steel": 900}), ("steel", 2, 0, {"steel": 1800}))),
            ({"steel": 3, "slag": 1}, 1, (("steel", 3, 250, {"ore": 200, "steel": 1350}), ("slag", 1, 0, {"steel": 1350, "slag": 450}))),
        ):
            world, made = self.yard(), [{"item_id": item, "quantity": units} for item, units in product.items()]
            self.add(world, "job-1", self.paid(1000) + self.used(), runs=1, produces=made)
            for item, units, waits, has in steps:
                world.fact("pilot-1", "command", world.command("spacemolt_storage", "view"), self.made(**{item: units}))
                sums = self.ends(world)
                self.assertEqual((sums.get("asset:restricted", 0), stock(self.journal)), (waits, has))
            note = "a job brought several goods in parts, and each part took its share of the cost by units"
            self.assertEqual(self.noted(), {note: 1} if shares else {})
            waits = [{one["item"]: int(one["units"]) for one in event["data"]["makes"]} for event in read_lines(self.folder / "events.ndjson") if event["kind"] == "amend"]
            self.assertEqual(waits, [{"slag": 1}] if shares else [{"steel": 3}, {"steel": 2}])

    def test_a_part_of_a_job_names_its_goods_in_the_order_of_their_names(self):
        took = [*self.used(), ("expense:craft_input:water", WATER, "item:water", 4, "cash_realized")]
        for moves in took, took[::-1]:
            world = self.yard()
            self.bought(world, "water", 4, 50)
            self.add(world, "job-1", moves)
            self.hear(world, "faction", self.made("store", steel=1), steel=1)
            self.ends(world)
            lines = [event["data"].get("used") for event in read_lines(self.folder / "events.ndjson") if event["kind"] == "yield"]
            self.assertEqual(lines[:1], [[{"item": "ore", "units": "2", "lot": "job:job-1"}, {"item": "water", "units": "1", "lot": "job:job-1"}]])

    def test_a_job_may_take_goods_or_labor_only(self):
        for labor, ore, sums in (0, 8, {"asset:cash": 4200, "asset:stock": 800}), (1000, 0, {"asset:cash": 3200, "asset:stock": 800 + 1000}):
            world = self.yard()
            self.add(world, "job-1", self.paid(labor) + self.used(units=ore))
            self.read(world, self.made("store", steel=4))
            self.assertEqual((self.ends(world), self.open()), ({**sums, "equity:opening": -5000}, {}))
            self.assertEqual(stock(self.journal)["steel"], labor + 100 * ore)

    def test_what_does_not_divide_evenly_goes_to_each_part_by_running_totals(self):
        for ore, labor, steps in (3, 5, ((1, 2, 4), (1, 1, 2), (1, 1, 1), (1, 0, 0))), (1, 1, ((1, 1, 1), (1, 0, 0), (2, 0, 0))), (3, 2, ((3, 1, 0), (1, 0, 0))):
            world = self.yard()
            self.add(world, "job-1", self.paid(labor) + self.used(units=ore))
            for units, left, waits in steps:
                self.hear(world, "faction", self.made("store", steel=units), steel=units)
                sums = self.ends(world)
                self.assertEqual((self.held("job"), sums.get("asset:restricted", 0)), ({"ore job": left} if left else {}, waits), (ore, labor, units))
                self.assertEqual(stock(self.journal).get("steel", 0), 100 * (ore - left) + labor - waits)

    def test_a_message_says_what_a_job_made_and_where_it_lies(self):
        whole = {"asset:cash": 3200, "asset:stock": 1800, "equity:opening": -5000}
        for storage, spot, place, seen in (
            ("station", "locker", "locker:aurora", 0), ("station", "locker", "locker:aurora", 1), ("cargo", "hold", "hold:pilot-1", 0), ("cargo+station", "locker", "locker:aurora", 0), ("faction", "store", "aurora", 0), ("faction", "store", "aurora", 4),
        ):
            world = self.yard()
            self.add(world, "job-1", self.paid(1000) + self.used())
            if storage == "cargo":
                world.held["item:steel", "hold:pilot-1"] += 4
            self.hear(world, storage, self.made(spot, steel=seen) if seen else [], steel=4)
            late = {(f"{place}:pilot-1" if spot == "locker" else place, "item:steel"): 4 - seen} if seen < 4 else {}
            self.assertEqual((self.ends(world), self.held(), self.early(), self.open()), (whole, {f"steel {place}": 4}, late, {}))
            self.assertEqual({entry["at"].get("actor") for entry in self.journal if entry["id"].startswith("postgres:4/") and entry["kind"] != "count"}, {"pilot-1"})
            if spot == "locker" and storage != "station":
                world.fact("pilot-1", "command", world.command("spacemolt", "craft"), self.made(spot, steel=6))
                self.assertEqual((self.ends(world), self.held(), self.early()), (whole, {f"steel {place}": 6}, {}))
            elif spot == "locker":
                world.fact("pilot-1", "observed", {}, [(self.SPOTS[spot].format("steel"), "equity:unattributed:steel", "item:steel", 4 - seen, "audit_adjustment")])
                self.assertEqual((self.ends(world), self.early(), unexplained(self.journal)), (whole, {}, {}))

    def test_a_message_and_a_posting_meet_item_by_item(self):
        both = [{"item_id": "steel", "quantity": 3}, {"item_id": "slag", "quantity": 1}]
        for storage, moves, more, goods, held, early in (
            ("faction", self.made("store", steel=3), (), {"steel": 3, "slag": 1}, {"steel aurora": 3, "slag aurora": 1}, {("aurora", "item:slag"): 1}),
            ("cargo+station", self.made(steel=2, slag=1), (), {"steel": 3, "slag": 1}, {"steel hold:pilot-1": 2, "slag hold:pilot-1": 1, "steel locker:aurora": 1}, {("locker:aurora:pilot-1", "item:steel"): 1}),
            ("cargo", self.made(steel=3, slag=1), [("cargo+station", {"steel": 2, "slag": 1})], {"steel": 1}, {"steel hold:pilot-1": 3, "slag hold:pilot-1": 1}, {}),
        ):
            world = self.yard()
            self.add(world, "job-1", self.paid(1000) + self.used(), runs=1, produces=both)
            self.hear(world, storage, moves, *more, **goods)
            self.assertEqual((self.ends(world), self.held(), self.early(), self.noted()), ({"asset:cash": 3200, "asset:stock": 1800, "equity:opening": -5000}, held, early, {}))

    def test_one_reading_may_name_the_same_goods_in_two_places(self):
        world = self.yard()
        self.add(world, "job-1", self.paid(1000) + self.used())
        self.hear(world, "cargo", self.made(steel=2), ("station", {"steel": 2}), steel=2)
        self.ends(world)
        self.assertEqual((self.held(), self.early(), self.open()), ({"steel hold:pilot-1": 2, "steel locker:aurora": 2}, {("locker:aurora:pilot-1", "item:steel"): 2}, {}))

    def test_a_message_about_an_old_job_may_come_with_the_answer_to_a_new_one(self):
        world = self.yard(units=16)
        self.add(world, "job-1", self.paid(1000) + self.used(), facility_id="mill-1")
        told = {"name": "crafting_update", "detail": {"outputs": [{"itemId": "steel", "quantity": 4}], "storage": "station"}}
        asked = self.order(world, "job_add", job_id="job-2", facility_id="mill-2", runs=2, produces=[{"item_id": "steel", "quantity": 2}])
        world.fact("pilot-1", "command", {**asked, "events": [told]}, self.paid(900) + self.used())
        self.ends(world)
        self.assertEqual((self.open(), self.held("locker:"), stock(self.journal)["steel"]), ({"job-2": (900, {"ore": 8})}, {"steel locker:aurora": 4}, 1800))

    def test_a_list_of_no_jobs_may_be_empty_or_nothing(self):
        for listed in [], None:
            world = self.yard()
            self.add(world, "job-1", self.paid(1000) + self.used())
            world.fact("pilot-1", "command", self.order(world, "job_list", jobs=listed), self.made("store", steel=4))
            self.ends(world)
            self.assertEqual((self.held(), self.open()), ({"steel aurora": 4}, {}))

    def test_a_message_between_payments_for_two_purposes_is_heard_once(self):
        world = self.yard()
        self.add(world, "job-1", self.paid(1000) + self.used())
        id = self.hear(world, "station", [("expense:hull_repair", PAID, "cr", 200, "cash_realized"), ("expense:exchange_or_service_fee", PAID, "cr", 100, "cash_realized")], steel=4)
        for _, row in world.postings:
            if row["event_id"] == id:
                row["order_id"] = "order-1" if row["line_no"] in ("0", "1") else "order-2"
        self.assertEqual((self.ends(world), self.held(), self.noted()), (
            {"asset:cash": 2900, "asset:stock": 1800, "expense:upkeep": 200, "expense:fee": 100, "equity:opening": -5000}, {"steel locker:aurora": 4}, {}))

    def test_only_what_went_to_the_store_is_booked_twice(self):
        world = self.yard()
        self.add(world, "job-1", self.paid(1000) + self.used())
        self.hear(world, "station", [], steel=4)
        self.read(world, self.made("store", steel=4))
        self.ends(world)
        self.assertEqual((self.held(), self.noted(), stock(self.journal)), ({"steel locker:aurora": 4, "steel aurora": 4}, {}, {"steel": 1800}))
        world = self.yard()
        self.add(world, "job-1", self.paid(1000) + self.used())
        self.hear(world, "faction", self.made("store", steel=4), steel=4)
        world.fact("pilot-1", "command", world.command("spacemolt", "craft"), self.made("store", steel=4))
        self.ends(world)
        self.assertEqual((self.held(), self.noted(), self.early()), ({"steel aurora": 8}, {}, {}))

    def test_whoever_is_at_the_station_can_read_what_a_job_made(self):
        for base, opened, place in ("aurora", [], "steel aurora"), ("borealis", ["job-1"], "steel borealis"):
            world = self.yard()
            self.add(world, "job-1", self.paid(1000) + self.used())
            world.pilots.append("pilot-2")
            world.mark(world.fact("pilot-2", "command", self.order(world, "job_list", jobs=[]), self.made("store" if base == "aurora" else "away", steel=4)), base_id=base)
            self.ends(world)
            self.assertEqual((sorted(self.open()), self.held("aurora", "borealis"), self.early()), (opened, {place: 4}, {}))

    def test_a_message_about_an_unknown_job_waits_for_a_look(self):
        world = self.yard()
        self.add(world, "job-1", self.paid(1000) + self.used())
        self.hear(world, "station", [], slag=2)
        self.ends(world)
        self.assertEqual((self.held(), self.noted()), ({"ore job": 8}, {"a message names goods that no open job expects, so they wait until somebody sees them": 1}))

    def test_goods_that_ecdysis_books_twice_are_there_once(self):
        both = {("aurora", "item:steel"): -4}
        for names, listed, still, facility, has, opened, early, notes in (
            (["job-1"], 4, (), "mill-1", 4, [], both, {self.TWICE: 1}),
            (["job-1"], 3, (), "mill-1", 4, [], {("aurora", "item:steel"): -3}, {self.TWICE: 1}),
            (["job-1", "job-2"], 8, (), "mill-1", 8, [], both, {self.TWICE: 1}),
            (["job-1", "job-2"], 4, ("job-2",), "mill-1", 4, ["job-2"], both, {self.TWICE: 1}),
            (["job-1", "job-2"], 4, (), "mill-2", 4, ["job-2"], both, {self.TWICE: 1}),
            (["job-1", "job-2"], 7, ("job-2",), "mill-1", 7, ["job-2"], both, {self.TWICE: 1}),
        ):
            world = self.yard(units=8 * len(names))
            for name in names:
                self.add(world, name, self.paid(1000) + self.used(), facility_id="mill-1")
            self.hear(world, "faction", self.made("store", steel=4), steel=4)
            self.read(world, self.made("store", steel=listed), *still, facility=facility)
            self.ends(world)
            self.assertEqual((self.held("aurora"), sorted(self.open()), self.early(), self.noted()), ({"steel aurora": has}, opened, early, notes))
            self.assertEqual(stock(self.journal)["steel"], 1800 * (len(names) - len(opened)))
            self.read(world, self.made("store", steel=6), *still)
            self.ends(world)
            left = (4 - listed) * (listed < 4)
            self.assertEqual((self.held("aurora"), self.early()), ({"steel aurora": has + 6 - left}, {place: amount - left for place, amount in early.items()}))

    def test_what_a_job_made_lies_where_the_job_ran(self):
        for moves, early in (self.made("away", steel=4), {("borealis", "item:steel"): -4, ("aurora", "item:steel"): 4}), ([], {("aurora", "item:steel"): 4}):
            world = self.yard()
            self.add(world, "job-1", self.paid(1000) + self.used())
            world.mark(self.hear(world, "faction", moves, steel=4), base_id="borealis")
            self.ends(world)
            self.assertEqual((self.held(), stock(self.journal), self.early(), self.open()), ({"steel aurora": 4}, {"steel": 1800}, early, {}))

    def test_a_job_here_comes_before_a_job_elsewhere(self):
        world = self.yard(units=16)
        for name in "job-1", "job-2":
            world.mark(self.add(world, name, self.paid(1000) + self.used()), base_id="aurora" if name == "job-2" else "borealis")
        self.hear(world, "station", [], steel=4)
        self.ends(world)
        self.assertEqual((sorted(self.open()), self.held("locker:")), (["job-1"], {"steel locker:aurora": 4}))

    def test_a_cancelled_job_gives_back_what_it_had_taken(self):
        world = self.yard()
        self.add(world, "job-1", self.paid(1000) + self.used())
        world.fact("pilot-1", "command", self.order(world, "job_cancel", job_id="job-1"), self.back(self.paid(1000) + self.used()))
        self.assertEqual((self.ends(world), self.held(), self.closed()), ({"asset:cash": 4200, "asset:stock": 800, "equity:opening": -5000}, {"ore hold:pilot-1": 8}, ["job:job-1"]))
        for named, gone, found in ("job-2", ["job-2"], 0), ("job-1", ["job-1"], 0), (None, ["job-1"], 0), ("job-7", [], 1000):
            world = self.yard(units=16)
            for name in "job-1", "job-2":
                self.add(world, name, self.paid(1000) + self.used())
            world.fact("pilot-1", "command", self.order(world, "job_cancel", job_id=named), self.back(self.paid(1000) + self.used()))
            sums = self.ends(world)
            self.assertEqual((sums.get("equity:unidentified", 0), self.closed(), sorted(self.open())), (-found, [f"job:{name}" for name in gone], sorted({"job-1", "job-2"} - {*gone})))
            self.assertEqual(self.held("hold:"), {"ore hold:pilot-1": 8})

    def test_what_a_cancelled_job_keeps_is_wasted_and_what_comes_on_top_is_found(self):
        for bill, cash, ore, sums, found in (
            (self.bill(6, 0, 5), 600, 5, {"asset:cash": 3800, "asset:stock": 500, "expense:waste": 700}, {}),
            (self.bill(), 0, 0, {"asset:cash": 3200, "expense:waste": 1800}, {}),
            (self.bill(12, 0, 9), 1200, 9, {"asset:cash": 4400, "asset:stock": 800, "equity:unidentified": -200}, {"postgres:4/found": 200, ("item:ore", "hold:pilot-1"): -1}),
        ):
            world = self.yard()
            self.add(world, "job-1", self.paid(1000) + self.used())
            world.fact("pilot-1", "command", self.order(world, "job_cancel", job_id="job-1", refunded=bill), self.back(self.paid(cash) + self.used(units=ore)))
            self.assertEqual((self.ends(world), self.closed()), ({**sums, "equity:opening": -5000}, ["job:job-1"]))
            self.assertEqual((unexplained(self.journal), self.early()), (found, {}))

    def test_only_a_cancellation_that_worked_ends_a_job(self):
        for action, outcome, opened in ("job_cancel", "ok", []), ("job_cancel", "rejected", ["job-1"]), ("job_retarget", "ok", ["job-1"]):
            world = self.yard()
            self.add(world, "job-1", self.paid(1000) + self.used())
            asked = self.order(world, action, {"job_id": "job-1"}, job_id="job-1")
            world.fact("pilot-1", "command", {**asked, "outcome": outcome}, [])
            self.ends(world)
            self.assertEqual(sorted(self.open()), opened)

    def test_goods_that_a_cancelled_job_never_held_are_found(self):
        world = self.yard()
        self.add(world, "job-1", self.paid(1000) + self.used())
        world.fact("pilot-1", "command", self.order(world, "job_cancel", job_id="job-1", refunded=self.bill(10, 0, 8)), [
            *self.back(self.paid(1000) + self.used()), (STEEL, "expense:craft_input:steel", "item:steel", 2, "cash_realized")])
        self.assertEqual((self.ends(world), self.closed()), ({"asset:cash": 4200, "asset:stock": 800, "equity:opening": -5000}, ["job:job-1"]))
        self.assertEqual((unexplained(self.journal), self.early()), ({("item:steel", "hold:pilot-1"): -2}, {}))

    def test_an_answer_with_payments_for_two_purposes_cancels_a_job_once(self):
        world = self.yard()
        self.add(world, "job-1", self.paid(1000) + self.used())
        id = world.fact("pilot-1", "command", self.order(world, "job_cancel", job_id="job-1", refunded=self.bill(10, 0, 8)), [
            ("expense:hull_repair", PAID, "cr", 200, "cash_realized"), *self.back(self.paid(1000) + self.used())])
        for _, row in world.postings:
            if row["event_id"] == id:
                row["order_id"] = "order-1" if row["unit"] == "cr" and row["line_no"] in ("0", "1") else "order-2"
        self.assertEqual((self.ends(world), self.closed(), self.early(), unexplained(self.journal)), (
            {"asset:cash": 4000, "asset:stock": 800, "expense:upkeep": 200, "equity:opening": -5000}, ["job:job-1"], {}, {}))

    def test_what_a_cancelled_job_gives_back_unseen_is_what_its_answer_says(self):
        for bill, cash, ore, sums in (
            (self.bill(6, 0, 5), 600, 5, {"asset:cash": 3800, "asset:stock": 500, "expense:waste": 700}), (self.bill(), 0, 0, {"asset:cash": 3200, "expense:waste": 1800}),
            (self.bill(12, 0, 9), 1000, 8, {"asset:cash": 4200, "asset:stock": 800}),
        ):
            world = self.yard()
            self.add(world, "job-1", self.paid(1000) + self.used())
            world.held["cr", "wallet:pilot-1"] += cash
            world.held["item:ore", "hold:pilot-1"] += ore
            world.fact("pilot-1", "command", self.order(world, "job_cancel", job_id="job-1", refunded=bill), [])
            self.assertEqual((self.ends(world), self.closed(), unexplained(self.journal)), ({**sums, "equity:opening": -5000}, ["job:job-1"], {}))
            self.assertEqual(self.early(), some({("wallet:pilot-1", "cr"): cash, ("hold:pilot-1", "item:ore"): ore}))

    def test_a_cancelled_job_that_does_not_say_what_it_gives_back_is_checked_by_the_next_count(self):
        world = self.yard()
        self.add(world, "job-1", self.paid(1000) + self.used())
        world.fact("pilot-1", "command", self.order(world, "job_cancel", job_id="job-1"), self.back(self.paid(500) + self.used()))
        self.assertEqual((self.ends(world), self.early()), ({"asset:cash": 3700, "asset:stock": 800, "equity:opening": -5000, "equity:unidentified": 500}, {("wallet:pilot-1", "cr"): 500}))

    def test_a_job_that_was_cancelled_unseen_gives_back_at_once(self):
        world = self.yard(units=16)
        for name in "job-1", "job-2":
            self.add(world, name, self.paid(1000) + self.used())
        world.held["cr", "wallet:pilot-1"] += 1000
        world.held["item:ore", "hold:pilot-1"] += 8
        world.fact("pilot-1", "command", self.order(world, "job_cancel", {"job_id": "job-2"}), [])
        want = ({"asset:cash": 2400, "asset:restricted": 1000, "asset:stock": 1600, "equity:opening": -5000}, {"ore hold:pilot-1": 8, "ore job": 8}, ["job:job-2"])
        self.assertEqual((self.ends(world), self.held(), self.closed(), self.early()), (*want, {("wallet:pilot-1", "cr"): 1000, ("hold:pilot-1", "item:ore"): 8}))
        world.held["cr", "wallet:pilot-1"] -= 1000
        world.held["item:ore", "hold:pilot-1"] -= 8
        world.fact("pilot-1", "observed", {}, [(PAID, "equity:unattributed", "cr", 1000, "audit_adjustment"), (ORE, "equity:unattributed:ore", "item:ore", 8, "audit_adjustment")])
        self.assertEqual((self.ends(world), self.held(), self.closed(), self.early()), (*want, {}))
        self.assertEqual(unexplained(self.journal), {})

    def test_what_comes_back_unseen_lies_where_it_came_from(self):
        world, crate = self.yard("locker"), ("expense:craft_input:crate", self.SPOTS["hold"].format("crate"), "item:crate", 1, "cash_realized")
        self.bought(world, "crate", 1, 300)
        bill = {"labor": 13, "fee": 0, "inputs": [{"item_id": "ore", "quantity": 8}, {"item_id": "crate", "quantity": 1}]}
        self.add(world, "job-1", [*self.paid(1300), crate], escrowed=bill)
        world.held["cr", "wallet:pilot-1"] += 1300
        world.held["item:crate", "hold:pilot-1"] += 1
        world.fact("pilot-1", "command", self.order(world, "job_cancel", job_id="job-1", refunded=bill), [])
        self.assertEqual((self.ends(world), self.held()), ({"asset:cash": 3900, "asset:stock": 1100, "equity:opening": -5000}, {"ore locker:aurora": 8, "crate hold:pilot-1": 1}))
        self.assertEqual((self.early(), unexplained(self.journal)), ({("wallet:pilot-1", "cr"): 1300, ("hold:pilot-1", "item:crate"): 1}, {}))

    def test_a_job_paid_before_its_answer_came_gives_back_to_the_wallet(self):
        world, bill = self.yard(), self.bill(10, 0, 8)
        asked = world.ask("spacemolt_facility/job_add")
        world.unclear("pilot-1", asked, ("equity:unattributed", PAID, "cr", 1000, "audit_adjustment"))
        world.at += 60_000
        world.answer("pilot-1", asked, {"job_id": "job-1", "escrowed": bill}, "expense:facility_labor:aurora", "expense", 1000, *self.used())
        world.held["cr", "wallet:pilot-1"] += 1000
        world.held["item:ore", "hold:pilot-1"] += 8
        world.fact("pilot-1", "command", self.order(world, "job_cancel", job_id="job-1", refunded=bill), [])
        self.assertEqual((self.ends(world), unexplained(self.journal)), ({"asset:cash": 4200, "asset:stock": 800, "equity:opening": -5000}, {}))
        self.assertEqual(self.early(), {("wallet:pilot-1", "cr"): 1000, ("hold:pilot-1", "item:ore"): 8})

    def test_an_answer_about_an_unknown_job_leaves_the_money_unexplained(self):
        world, ends = World(["pilot-1"], 5000), (PAID, "equity:unattributed", "cr", 1000, "audit_adjustment")
        world.fact("pilot-1", "observed", {}, [ends])
        world.at += 20_000
        asked = world.ask("spacemolt_facility/job_cancel")
        world.unclear("pilot-1", asked, ends)
        for account, left, sums in (
            ("expense:facility_labor:aurora", {"postgres:2/found": 1000, "postgres:3/found": 1000}, {"equity:unidentified": -2000}),
            ("revenue:mission_or_bounty", {"postgres:2/found": 1000}, {"equity:unidentified": -1000, "revenue:service": -1000}),
        ):
            world.answer("pilot-1", asked, {"job_id": "job-7"}, account, "income", 1000)
            self.assertEqual((self.ends(world), unexplained(self.journal)), ({"asset:cash": 7000, "equity:opening": -5000, **sums}, left))

    def test_jobs_cancelled_in_one_answer_all_give_back(self):
        for tool, action in ("spacemolt_facility", "job_cancel"), ("spacemolt", "craft"):
            world = self.chest(World(["pilot-1"]))
            for name in "job-1", "job-2", "job-3":
                self.add(world, name, self.paid(1000, "asset:treasury_clearing") + self.used("store", 2))
            rows = [{"job_id": "job-1", "refunded": self.bill(10, 0, 2)}, {"job_id": "job-2", "refunded": self.bill(4, 0, 2)}, {"job_id": "job-3", "success": False, "error": "gone"}]
            world.fact("pilot-1", "command", self.order(world, action, tool=tool, action="job_cancel", results=rows), [])
            self.assertEqual((self.ends(world), self.held()), ({"asset:cash": 3400, "asset:restricted": 1000, "expense:waste": 600, "equity:opening": -5000}, {"ore aurora": 6, "ore job": 2}))
            self.assertEqual((self.closed(), sorted(self.open()), self.early()), (["job:job-1", "job:job-2"], ["job-3"], {("treasury", "cr"): 1400, ("aurora", "item:ore"): 4}))

    def test_goods_of_a_cancelled_job_may_come_back_to_two_places(self):
        world = self.yard()
        self.add(world, "job-1", self.paid(1000) + self.used())
        world.fact("pilot-1", "command", self.order(world, "job_cancel", job_id="job-1"), self.back(self.paid(700) + self.paid(300, "asset:faction_treasury") + self.used(units=3) + self.used("locker", 5)))
        self.assertEqual((self.ends(world), self.held(), self.closed()), ({"asset:cash": 4200, "asset:stock": 800, "equity:opening": -5000}, {"ore hold:pilot-1": 3, "ore locker:aurora": 5}, ["job:job-1"]))
        self.assertEqual(held_by_gaiap(self.journal, self.left_out)["cr", "treasury"], 300)

    def test_an_answer_that_comes_late_explains_what_a_job_took_and_gave_back(self):
        world = self.yard()
        for way, name, bill, moves in ("expense", "job_add", "escrowed", self.used()), ("income", "job_cancel", "refunded", self.back(self.used())):
            asked, ends = world.ask(f"spacemolt_facility/{name}"), ("equity:unattributed", PAID)
            world.unclear("pilot-1", asked, (*(ends if way == "expense" else ends[::-1]), "cr", 1000, "audit_adjustment"))
            world.at += 60_000
            world.answer("pilot-1", asked, {"job_id": "job-1", bill: self.bill(10, 0, 8)}, "expense:facility_labor:aurora", way, 1000, *moves)
            self.assertEqual(self.ends(world), {"asset:cash": 3200, "asset:restricted": 1000, "asset:stock": 800, "equity:opening": -5000} if way == "expense" else {"asset:cash": 4200, "asset:stock": 800, "equity:opening": -5000})
            self.assertEqual((unexplained(self.journal), self.early(), self.noted()), ({}, {}, {}))
        self.assertEqual((self.closed(), self.open()), (["job:job-1"], {}))


class Said(Small):
    SILENT = "a message states money or goods that the books do not show at that time"

    @staticmethod
    def loose(pilot, cr=0, **goods):
        rows = [(f"asset:pilot_wallet:{pilot}", "equity:unattributed", "cr", cr)] if cr else []
        for item, units in goods.items():
            hold = f"stock:ship_tank:{pilot}:fuel" if item == "fuel" else f"stock:pilot_cargo:{pilot}:{item}"
            rows.append((hold, f"equity:unattributed:{item}", f"item:{item}", units))
        return [(sink, source, unit, amount, "audit_adjustment") if amount > 0 else (source, sink, unit, -amount, "audit_adjustment") for sink, source, unit, amount in rows]

    @staticmethod
    def items(**goods):
        return [{"item_id": item, "quantity": units} for item, units in goods.items()]

    def hears(self, world, pilot, name, cr=0, known=None, detail=None, **goods):
        return world.fact(pilot, "observed", {"events": [{"name": name, "detail": detail or {}}] if name else []}, self.loose(pilot, cr, **goods), known=known)

    def offers(self, world, pilot, target, id="trade-1", outcome="ok", **terms):
        return world.fact(pilot, "command", {**world.command("spacemolt_transfer", "trade_offer", trade_id=id), "outcome": outcome, "args": {"target": target, **terms}}, [])

    def accepts(self, world, pilot, id="trade-1", cr=0, details=None, **goods):
        rows = [("expense:player_trade", f"asset:pilot_wallet:{pilot}", "cr", -cr) if cr < 0 else (f"asset:pilot_wallet:{pilot}", "revenue:player_trade", "cr", cr)] if cr else []
        for item, units in goods.items():
            hold = f"stock:pilot_cargo:{pilot}:{item}"
            rows.append((hold, f"revenue:player_trade_volume:{item}", f"item:{item}", units) if units > 0 else (f"expense:player_trade_volume:{item}", hold, f"item:{item}", -units))
        return world.fact(pilot, "command", {**world.command("spacemolt_transfer", "trade_accept", **(details or {})), "args": {"trade_id": id}}, [(*row, "cash_realized") for row in rows])

    def stocked(self, *pilots):
        world = World(pilots or ["pilot-1"], 10_000)
        self.bought(world, "water", 5, 400)
        return world

    def events(self, *kinds):
        return [event for event in read_lines(self.folder / "events.ndjson") if event["kind"] in kinds]

    def test_a_bounty_a_fare_and_a_rescue_are_named_by_the_message_that_states_them(self):
        for name, key, word, party in (("pirate_destroyed", "creditsEarned", "bounty", None), ("passenger_arrivals", "fareCollected", "fare", "citizens")):
            for came, stated, noted in (2500, 2500, {}), (3100, 2500, {}), (2000, 2500, {self.SILENT: 1}), (0, 2500, {self.SILENT: 1}):
                world = World(["pilot-1"], 10_000)
                self.hears(world, "pilot-1", name, came, detail={key: stated // 100})
                earned = min(came, stated)
                self.assertEqual(self.ends(world), {key: amount for key, amount in {
                    "asset:cash": 10_000 + came, "equity:opening": -10_000, "revenue:service": -earned, "equity:unidentified": earned - came}.items() if amount})
                self.assertEqual(self.noted(), noted)
                self.assertEqual([(entry["moves"][0]["from"]["account"], entry["at"].get("party")) for entry in self.journal if entry["kind"] == "earn"], [(f"revenue:service:{word}", party)] * bool(came))
        world = World(["pilot-1"], 10_000)
        world.fact("pilot-1", "command", world.command("spacemolt", "refuel", rescue_completed=True, rescue_reward=40, fuel=9), self.loose("pilot-1", 4000))
        self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 14_000, "equity:opening": -10_000, "revenue:service": -4000}, {}))

    def test_a_message_without_details_explains_nothing(self):
        world = World(["pilot-1"], 10_000)
        world.fact("pilot-1", "observed", {"events": [{"name": "pirate_destroyed"}, {"name": "refueled_by"}, {"name": "passenger_arrivals"}]}, self.loose("pilot-1", 2500))
        self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 12_500, "equity:opening": -10_000, "equity:unidentified": -2500}, {}))

    def test_a_fare_that_the_answer_and_the_message_state_counts_once(self):
        for said in {}, {"events": [{"name": "passenger_arrivals", "detail": {"fareCollected": 25}}]}:
            world = World(["pilot-1"], 10_000)
            world.fact("pilot-1", "command", {**world.command("spacemolt", "dock", passenger_arrivals={"fare_collected": 25}), **said}, self.loose("pilot-1", 6000))
            self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 16_000, "equity:opening": -10_000, "revenue:service": -2500, "equity:unidentified": -3500}, {}))

    def test_a_message_about_money_names_no_goods(self):
        world = World(["pilot-1"], 10_000)
        world.fact("pilot-1", "observed", {"events": [{"name": "pirate_destroyed", "detail": {"creditsEarned": 25}}]}, self.loose("pilot-1", 2500, ore=3)[::-1])
        self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 12_500, "equity:opening": -10_000, "revenue:service": -2500}, {}))
        self.assertEqual([event["data"] for event in self.events("gap")], [{"how": "found", "goods": [{"item": "ore", "units": "3", "place": "hold:pilot-1"}]}])

    def test_two_messages_in_one_reading_add_up(self):
        for came, told, left in (4000, (15, 25), 0), (4500, (15, 25), 500), (4000, (20, 20), 0), (4000, (40, None), 0):
            world = World(["pilot-1"], 10_000)
            world.fact("pilot-1", "observed", {"events": [{"name": "pirate_destroyed", "detail": {} if one is None else {"creditsEarned": one}} for one in told]}, self.loose("pilot-1", came))
            self.assertEqual((self.ends(world).get("revenue:service"), self.ends(world).get("equity:unidentified", 0), self.noted()), (-4000, -left, {}))

    def test_what_ecdysis_already_named_for_two_messages_is_not_taken_twice(self):
        for named, loose, left in (4000, 0, 0), (1500, 2500, 0), (4000, 500, 500), (3000, 1000, 0):
            world = World(["pilot-1"], 10_000)
            world.fact("pilot-1", "command", {**world.command("spacemolt", "attack"), "events": [{"name": "pirate_destroyed", "detail": {"creditsEarned": one}} for one in (15, 25)]}, [
                (PAID, "revenue:mission_or_bounty", "cr", named, "cash_realized"), *self.loose("pilot-1", loose)])
            self.assertEqual((self.ends(world), self.noted()), (some({"asset:cash": 14_000 + left, "equity:opening": -10_000, "revenue:service": -4000, "equity:unidentified": -left}), {}))

    def test_a_message_explains_money_of_two_orders_in_one_reading(self):
        world = World(["pilot-1"], 10_000)
        shown = world.fact("pilot-1", "observed", {"events": [{"name": "pirate_destroyed", "detail": {"creditsEarned": 25}}]}, [
            (PAID, "equity:unattributed", "cr", amount, "audit_adjustment") for amount in (1500, 1600)])
        for number, (_, row) in enumerate(row for row in world.postings if row[1]["event_id"] == shown):
            row["order_id"] = f"order-{number // 2 + 1}"
        self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 13_100, "equity:opening": -10_000, "revenue:service": -2500, "equity:unidentified": -600}, {}))

    def test_each_message_stands_for_one_receipt(self):
        for last, sums in (1500, {"revenue:service": -5500}), (1200, {"revenue:service": -5200, "equity:unidentified": -300}):
            world = World(["pilot-1"], 10_000)
            asked = [world.ask("spacemolt/attack") for _ in range(3)]
            world.fact("pilot-1", "observed", {"events": [{"name": "pirate_destroyed", "detail": {"creditsEarned": one}} for one in (15, 25)]}, self.loose("pilot-1", 5500))
            for one, amount in zip(asked, (1500, 2500, last)):
                world.answer("pilot-1", one, {}, "revenue:mission_or_bounty", "income", amount)
            self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 15_500, "equity:opening": -10_000, **sums}, {}))

    def test_what_a_message_named_before_a_command_was_sent_is_not_its_answer(self):
        world = World(["pilot-1"], 10_000)
        self.hears(world, "pilot-1", "pirate_destroyed", 2500, detail={"creditsEarned": 25})
        asked = world.ask("spacemolt/attack")
        world.fact("pilot-1", "observed", {}, self.loose("pilot-1", 2500))
        world.answer("pilot-1", asked, {}, "revenue:mission_or_bounty", "income", 2500)
        self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 15_000, "equity:opening": -10_000, "revenue:service": -5000}, {}))

    def test_guests_that_arrive_pay_once_however_often_it_is_said(self):
        message, answer = {"events": [{"name": "passenger_arrivals", "detail": {"station": "borealis", "delivered": 1, "stranded": 0, "fareCollected": 12}}]}, {"passenger_arrivals": {"fare_collected": 12, "reserve_bonus": 1.5}}
        for facts, support, open, noted in (
            ([("answer", 1350)], 150, 0, {}), ([("answer", 1500)], 150, 150, {}), ([("answer", 1200)], 0, 0, {self.SILENT: 1}), ([("answer", 0), (None, 1350)], 150, 0, {}),
            ([("message", 1200), ("answer", 0)], 0, 0, {}), ([("answer", 1350), ("message", 0)], 150, 0, {}), ([("both", 1200)], 0, 0, {}),
            ([("message", 1200), ("later", 1200)], 0, 0, {}), ([("message", 1200), ("tick", 0)], 0, 0, {}), ([("message", 1200), ("tick", 1200)], 0, 1200, {}),
        ):
            world = World(["pilot-1"], 10_000)
            for said, came in facts:
                world.at += {"later": 9001, "tick": 9000}.get(said, 0)
                payload = {**world.command("spacemolt", "dock", **(answer if said in ("answer", "both") else {})), **(message if said in ("message", "both", "later", "tick") else {})}
                world.fact("pilot-1", "command", payload, self.loose("pilot-1", came))
            sums = self.ends(world)
            earned = sum(came for _, came in facts) - support - open
            self.assertEqual((sums.get("revenue:service", 0), sums.get("revenue:support", 0), sums.get("equity:unidentified", 0), self.noted()), (-earned, -support, -open, noted), facts)

    def test_a_trade_does_not_stand_in_for_a_receipt_of_the_same_size(self):
        world = World(["pilot-1"], 10_000)
        asked = world.ask("spacemolt/buy", item_id="ore", quantity=2)
        world.unclear("pilot-1", asked, *self.loose("pilot-1", -1000))
        self.offers(world, "pilot-1", "vega", offer_credits=10, request_items=self.items(water=1))
        self.hears(world, "pilot-1", "trade_complete", -1000, detail={"tradeId": "trade-1"}, water=1)
        world.answer("pilot-1", asked, {"item_id": "ore", "quantity": 2}, "expense:market_purchase", "expense", 1000)
        self.assertEqual((self.ends(world), self.noted(), unexplained(self.journal)), ({"asset:cash": 8000, "asset:stock": 2000, "equity:opening": -10_000}, {}, {}))
        self.assertEqual(self.held(), {"ore locker:aurora": 2, "water hold:pilot-1": 1})

    def test_a_message_explains_the_reading_beside_it_only_in_full_and_within_ten_seconds(self):
        for wait, came, first, named in (1, 2500, True, True), (9, 2500, True, True), (9, 2500, False, True), (10, 2500, True, False), (1, 2600, True, False), (1, 2400, False, False):
            world = World(["pilot-1", "pilot-2"], 10_000)
            told = lambda: self.hears(world, "pilot-1", "pirate_destroyed", detail={"creditsEarned": 25})
            facts = [told()] if first else [self.hears(world, "pilot-1", None, came)]
            world.at += 1000 * wait - 1000 * (wait < 10)
            facts.append(self.hears(world, "pilot-1", None, came) if first else told())
            sums = self.ends(world)
            self.assertEqual((sums.get("revenue:service", 0), sums.get("equity:unidentified", 0)), (-came, 0) if named else (0, -came), (wait, came, first))
            self.assertEqual(self.noted(), {} if named else {self.SILENT: 1})
            self.assertEqual([event["evidence"] for event in self.events("earn")], [facts] * named)

    def test_a_message_leaves_what_was_seen_with_a_command_to_the_answer_of_that_command(self):
        world = self.stocked()
        self.offers(world, "pilot-1", "vega", offer_items=self.items(water=2), request_credits=28)
        first = self.hears(world, "pilot-1", None, water=-2)
        world.at += 1000
        self.hears(world, "pilot-1", "trade_complete", 2800, detail={"tradeId": "trade-1"})
        asked = world.ask("spacemolt/sell")
        sale = world.unclear("pilot-1", asked, *self.loose("pilot-1", 900, water=-2))
        self.assertEqual((self.ends(world)["equity:unidentified"], self.events("sell")[0]["evidence"][-1]), (-900 + 400 * 2, sale))
        world.fact("pilot-1", "signal", {"signal": "command_resolved", "detail": {**asked, "outcome": "acknowledged", "details": {"item_id": "water", "quantity_sold": 2, "total_earned": 9}}}, [], seen=False)
        self.assertEqual((self.ends(world), self.noted(), self.early(), disagreed(self.journal)), (
            {"asset:cash": 11_700, "asset:stock": 400, "revenue:goods": -3700, "expense:goods": 1600, "equity:opening": -10_000}, {}, {}, {}))
        self.assertEqual([event["evidence"] for event in self.events("sell")], [["postgres:3", first, "postgres:5"], [sale, "postgres:7"]])
        world = World(["pilot-1"], 10_000)
        self.hears(world, "pilot-1", None, 2500)
        world.at += 1000
        self.hears(world, "pilot-1", "pirate_destroyed", detail={"creditsEarned": 25})
        asked = world.ask("spacemolt/attack")
        world.unclear("pilot-1", asked, *self.loose("pilot-1", 2500))
        world.answer("pilot-1", asked, {}, "revenue:mission_or_bounty", "income", 2500)
        self.assertEqual((self.ends(world), self.noted(), unexplained(self.journal)), ({"asset:cash": 15_000, "revenue:service": -5000, "equity:opening": -10_000}, {}, {}))

    def test_a_bounty_that_ecdysis_knew_already_is_not_told_twice(self):
        for beside in False, True:
            world = World(["pilot-1"], 10_000)
            message = {"events": [{"name": "pirate_destroyed", "detail": {"creditsEarned": 25}}]}
            if beside:
                world.fact("pilot-1", "observed", message, [])
            paid = world.fact("pilot-1", "command", {**world.command("spacemolt", "attack"), **({} if beside else message)}, [(PAID, "revenue:mission_or_bounty", "cr", 2500, "cash_realized")])
            self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 12_500, "equity:opening": -10_000, "revenue:service": -2500}, {}))
            self.assertEqual([event["evidence"] for event in self.events("earn")], [[paid]])

    def test_a_receipt_that_repeats_a_message_is_booked_once(self):
        for told, came, more in (25, 2500, 0), (25, 2500, 400), (25, 2500, 2500), (10, 2500, 0), (10, 1000, 0):
            for sent_first in True, False:
                world = World(["pilot-1"], 10_000)
                asked = world.ask("spacemolt/attack") if sent_first else None
                world.fact("pilot-1", "command", {**(asked or world.ask("spacemolt/hunt")), "outcome": "ambiguous", "events": [{"name": "pirate_destroyed", "detail": {"creditsEarned": told}}]}, self.loose("pilot-1", came))
                self.assertEqual((self.ends(world).get("equity:unidentified", 0), self.noted()), (100 * told - came, {}))
                world.at += 1
                asked = asked or world.ask("spacemolt/attack")
                world.answer("pilot-1", asked, {}, "revenue:mission_or_bounty", "income", came)
                last = world.fact("pilot-1", "observed", {}, self.loose("pilot-1", more))
                sums = self.ends(world)
                self.assertNotIn(last, [id for event in self.events("earn") for id in event["evidence"]])
                self.assertEqual(sums["revenue:service"], -(came if sent_first else 100 * told + came), (told, came, more, sent_first))
                self.assertEqual(sums.get("equity:unidentified", 0), -more if sent_first else 100 * told - more, (told, came, more, sent_first))
                self.assertEqual(self.noted(), {} if sent_first else {"a receipt names more money than was seen to move since its command": 1})

    def test_the_bonus_of_a_fare_and_of_a_delivery_is_support(self):
        for name, account, details, came, support, noted in (
            ("spacemolt/unload_passenger", "revenue:passenger_fare", {"fare_collected": 12, "reserve_bonus": 1.5}, 1350, 150, 0),
            ("spacemolt/unload_passenger", "revenue:passenger_fare", {"fare_collected": 12}, 1200, 0, 0),
            ("spacemolt/unload_passenger", "revenue:passenger_fare", {"fare_collected": 12, "reserve_bonus": 1.5}, 1200, 0, 1),
            ("spacemolt/unload_passenger", "revenue:passenger_fare", {}, 1200, 0, 0),
            ("spacemolt_shipping/deliver", "revenue:mission_or_bounty", {"contract": {"carrier_payout": 90, "reserve_bonus": 20}}, 9000, 2000, 0),
            ("spacemolt_shipping/deliver", "revenue:mission_or_bounty", {"contract": {"carrier_payout": 90}}, 9000, 0, 0),
            ("spacemolt_shipping/deliver", "revenue:mission_or_bounty", {"contract": {"carrier_payout": 90, "reserve_bonus": 20}}, 8000, 0, 1),
            ("spacemolt_shipping/deliver", "revenue:mission_or_bounty", {"contract": {}}, 8000, 0, 0),
        ):
            world = World(["pilot-1"], 10_000)
            world.fact("pilot-1", "command", world.command(*name.split("/"), **details), [(PAID, account, "cr", came, "cash_realized")])
            sums = self.ends(world)
            self.assertEqual((sums["revenue:service"], sums.get("revenue:support", 0), self.noted()), (support - came, -support, {Fills.HIDDEN: 1} if noted else {}))

    def test_an_offer_that_somebody_accepted_is_a_trade_a_gift_or_a_toll(self):
        water, ore, cash, stock = self.items(water=2), self.items(ore=3), 8000, 2000
        for terms, moved, want in (
            ({"offer_items": water, "request_credits": 28}, {"cr": 2800, "water": -2}, {"asset:cash": cash + 2800, "asset:stock": stock - 800, "revenue:goods": -2800, "expense:goods": 800}),
            ({"offer_credits": 10, "request_items": ore}, {"cr": -1000, "ore": 3}, {"asset:cash": cash - 1000, "asset:stock": stock + 1000}),
            ({"offer_items": water, "request_items": ore}, {"water": -2, "ore": 3}, {"asset:cash": cash, "asset:stock": stock}),
            ({"offer_items": water, "offer_credits": 5, "request_items": ore}, {"cr": -500, "water": -2, "ore": 3}, {"asset:cash": cash - 500, "asset:stock": stock + 500}),
            ({"offer_items": water, "request_credits": 5, "request_items": ore}, {"cr": 500, "water": -2, "ore": 3}, {"asset:cash": cash + 500, "asset:stock": stock - 500}),
            ({"offer_items": water, "request_credits": 10, "request_items": ore}, {"cr": 1000, "water": -2, "ore": 3}, {"asset:cash": cash + 1000, "asset:stock": stock - 800, "revenue:goods": -200}),
            ({"offer_items": water}, {"water": -2}, {"asset:cash": cash, "asset:stock": stock - 800, "expense:aid": 800}),
            ({"offer_credits": 7}, {"cr": -700}, {"asset:cash": cash - 700, "asset:stock": stock, "expense:aid": 700}),
            ({"request_credits": 7}, {"cr": 700}, {"asset:cash": cash + 700, "asset:stock": stock, "equity:contributed": -700}),
        ):
            world = self.stocked()
            self.offers(world, "pilot-1", "vega", **terms)
            self.hears(world, "pilot-1", "trade_complete", moved.pop("cr", 0), detail={"tradeId": "trade-1", "yourCredits": 1}, **moved)
            self.assertEqual((self.ends(world), self.noted(), self.early()), ({**want, "equity:opening": -10_000}, {}, {}), terms)
            self.assertEqual({(event["at"]["party"], tuple(event["evidence"])) for event in self.events("sell", "use", "spend", "collect") or self.events("buy")[1:]}, {("vega", ("postgres:3", "postgres:4"))})
        for paid, came in (15, 1500), (9, 900), (0, 0):
            world = World(["pilot-1"], 10_000)
            self.offers(world, "pilot-1", "vega", request_credits=15, offer_safe_passage=True)
            self.hears(world, "pilot-1", "trade_complete", came, detail={"tradeId": "trade-1", "paidCredits": paid, "passUntilTick": 2160})
            self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 10_000 + came, "equity:opening": -10_000, **({"revenue:service": -came} if came else {})}, {}))

    def test_an_offer_whose_goods_nobody_saw_leaves_the_money_as_an_advance_or_a_sale(self):
        for cr, sums in (-500, {"asset:cash": 9500, "asset:advance": 500}), (500, {"asset:cash": 10_500, "revenue:goods": -500}):
            world = World(["pilot-1"], 10_000)
            self.hears(world, "pilot-1", "trade_offer_received", detail={"tradeId": "trade-1", "offererId": "vega"})
            self.accepts(world, "pilot-1", cr=cr)
            self.assertEqual((self.ends(world), self.noted()), ({**sums, "equity:opening": -10_000}, {}))
        for wanted, sums in ({"ore": 3}, {"asset:cash": 9000, "asset:stock": 1000}), ({"ore": 3, "steel": 1}, {"asset:cash": 9000, "asset:advance": 1000}):
            world = World(["pilot-1"], 10_000)
            self.offers(world, "pilot-1", "vega", offer_credits=10, request_items=self.items(**wanted))
            self.hears(world, "pilot-1", "trade_complete", -1000, detail={"tradeId": "trade-1"})
            self.assertEqual((self.ends(world), self.noted()), ({**sums, "equity:opening": -10_000}, {self.SILENT: 1}))

    def test_a_sale_and_a_purchase_in_one_reading_are_no_swap(self):
        world = self.stocked()
        world.fact("pilot-1", "observed", {}, [(PAID, "revenue:market_sale", "cr", 2800, "cash_realized"), ("expense:cogs_volume:water", WATER, "item:water", 2, "cash_realized"),
                                               ("expense:market_purchase", PAID, "cr", 600, "cash_realized"), (ORE, "revenue:purchase_volume:ore", "item:ore", 3, "cash_realized")])
        self.assertEqual(self.ends(world), {"asset:cash": 10_200, "asset:stock": 1800, "revenue:goods": -2800, "expense:goods": 800, "equity:opening": -10_000})
        self.assertEqual([(event["kind"], event["id"]) for event in self.events("sell", "buy")], [("buy", "postgres:2/buy"), ("buy", "postgres:3/buy"), ("sell", "postgres:3/sell")])

    def test_what_an_offer_moved_can_show_in_two_readings(self):
        sold = {"asset:cash": 10_800, "asset:stock": 1200, "revenue:goods": -2800, "expense:goods": 800, "equity:opening": -10_000}
        bought = {"asset:cash": 7000, "asset:stock": 3000, "equity:opening": -10_000}
        sell, buy = {"offer_items": self.items(water=2), "request_credits": 28}, {"offer_credits": 10, "request_items": self.items(ore=3)}
        for terms, first, then, sums in (
            (sell, {"cr": 2800, "water": -1}, {"water": -1}, sold), (sell, {"cr": 1500, "water": -2}, {"cr": 1300}, sold),
            (sell, {"cr": 2800}, {"water": -2}, sold), (sell, {"water": -2}, {"cr": 2800}, sold),
            (buy, {"cr": -1000}, {"ore": 3}, bought), (buy, {"ore": 3}, {"cr": -1000}, bought),
        ):
            for early in True, False:
                with self.subTest(first=first, then=then, early=early):
                    world, message = self.stocked(), {"detail": {"tradeId": "trade-1"}}
                    self.offers(world, "pilot-1", "vega", **terms)
                    facts = [self.hears(world, "pilot-1", "trade_complete" if told else None, **(message if told else {}), **moved) for told, moved in ((early, first), (not early, then))]
                    self.assertEqual((self.ends(world), self.noted(), self.early(), disagreed(self.journal)), (sums, {}, {}, {}))
                    trade, = self.events("sell") or self.events("buy")[1:]
                    self.assertEqual((trade["at"]["party"], trade["evidence"], int(trade["effectiveMs"])), ("vega", ["postgres:3", *facts], START + 4000))

    def test_the_second_half_of_a_trade_brings_nothing_else_with_it(self):
        world = self.stocked()
        self.bought(world, "ore", 4, 100)
        self.offers(world, "pilot-1", "vega", offer_items=self.items(water=2), request_credits=28)
        world.at = START + HOUR - 3000
        self.hears(world, "pilot-1", "trade_complete", 2800, detail={"tradeId": "trade-1"})
        then = self.hears(world, "pilot-1", None, water=-2, ore=-1, steel=3)
        self.assertEqual((self.ends(world), self.noted(), self.early(), disagreed(self.journal)), (
            {"asset:cash": 10_400, "asset:stock": 1500, "revenue:goods": -2800, "expense:goods": 800, "equity:unidentified": 100, "equity:opening": -10_000}, {}, {}, {}))
        self.assertEqual({(tuple(event["evidence"]), int(event["effectiveMs"]) - START - HOUR) for event in self.events("gap")}, {((then,), -1000)})
        for number, units, halves in (2, 2, ({"cr": 2800}, {"water": -2})), (3, 1, ({"water": -1}, {"cr": 2800})):
            world.at = START + number * HOUR - 2500
            self.offers(world, "pilot-1", "vega", offer_items=self.items(water=units), request_credits=28, id=f"trade-{number}")
            self.hears(world, "pilot-1", "trade_complete", detail={"tradeId": f"trade-{number}"}, **halves[0])
            self.hears(world, "pilot-1", None, **halves[1])
            self.assertEqual((self.ends(world)["revenue:goods"], self.noted(), self.early(), disagreed(self.journal)), (-2800 * number, {}, {}, {}))

    def test_an_accepted_offer_explains_no_more_than_its_terms(self):
        terms = {"offer_items": self.items(water=2), "request_credits": 28}
        for cr, water, sums, noted in (
            (3000, -3, {"asset:cash": 11_000, "asset:stock": 800, "equity:unidentified": 200, "revenue:goods": -2800, "expense:goods": 800}, {}),
            (2800, 0, {"asset:cash": 10_800, "asset:stock": 1200, "revenue:goods": -2800, "expense:goods": 800}, {self.SILENT: 1}),
        ):
            world = self.stocked()
            self.offers(world, "pilot-1", "vega", **terms)
            self.hears(world, "pilot-1", "trade_complete", cr, detail={"tradeId": "trade-1"}, **({"water": water} if water else {}))
            self.assertEqual((self.ends(world), self.noted()), ({**sums, "equity:opening": -10_000}, noted))
            self.assertEqual(self.early(), {("hold:pilot-1", "item:water"): -2} if noted else {})

    def test_an_offer_that_only_its_target_heard_of_leaves_the_trade_open(self):
        world = self.stocked("pilot-1", "pilot-2")
        self.hears(world, "pilot-2", "trade_offer_received", detail={"tradeId": "trade-1", "offererId": "pilot-1", "offerCredits": 0, "requestCredits": 28})
        self.hears(world, "pilot-1", "trade_complete", 2800, detail={"tradeId": "trade-1"})
        self.assertEqual((self.ends(world)["equity:unidentified"], self.noted()), (-2800, {"somebody accepted an offer of ours, and no file says what it was": 1}))

    def test_fuel_that_burned_beside_a_trade_is_no_part_of_it(self):
        world = self.stocked()
        world.fact("pilot-1", "command", world.command("spacemolt", "refuel", item_id="fuel", quantity=10), [
            ("expense:fuel_purchase", PAID, "cr", 1000, "cash_realized"), (TANK, "revenue:purchase_volume:fuel", "item:fuel", 10, "cash_realized")])
        self.hears(world, "pilot-1", "trade_offer_received", detail={"tradeId": "trade-1", "offererId": "vega"})
        accepted = self.accepts(world, "pilot-1", cr=2800, water=-2)
        world.post(accepted, accepted, world.at, "pilot-1", [("expense:fuel_burn:fuel", TANK, "item:fuel", 3, "cash_realized")])
        self.assertEqual((self.ends(world), self.noted()), (
            {"asset:cash": 9800, "asset:stock": 1200 + 700, "revenue:goods": -2800, "expense:goods": 800, "expense:fuel": 300, "equity:opening": -10_000}, {}))

    def test_money_that_shows_in_the_treasury_is_no_bounty_of_the_pilot(self):
        world = World(["pilot-1"], 10_000)
        world.fact("pilot-1", "command", {**world.command("spacemolt_faction", "info"), "events": [{"name": "pirate_destroyed", "detail": {"creditsEarned": 25}}]}, [
            ("asset:faction_treasury", "revenue:faction_treasury_unattributed", "cr", 2500, "audit_adjustment")])
        self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 12_500, "equity:opening": -10_000, "equity:unidentified": -2500}, {self.SILENT: 1}))

    def test_an_offer_without_terms_leaves_the_trade_open(self):
        for made, detail, note in (
            (lambda world: None, {"tradeId": "trade-1"}, "somebody accepted an offer of ours, and no file says what it was"),
            (lambda world: self.offers(world, "pilot-1", "vega", outcome="failed", request_credits=28), {"tradeId": "trade-1"}, "somebody accepted an offer of ours, and no file says what it was"),
            (lambda world: self.offers(world, "pilot-1", "vega", request_credits=28), {"tradeId": "trade-1", "stationId": "aurora"}, "a station was sold, and ecdysis does not book it"),
        ):
            world = self.stocked()
            made(world)
            self.hears(world, "pilot-1", "trade_complete", 2800, detail=detail)
            self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 10_800, "asset:stock": 2000, "equity:opening": -10_000, "equity:unidentified": -2800}, {note: 1}))

    def test_an_offer_and_an_order_that_trade_in_one_reading_stay_one_sale(self):
        world = self.stocked()
        self.offers(world, "pilot-1", "vega", offer_items=self.items(water=2), request_credits=28)
        world.fact("pilot-1", "observed", {"events": [
            {"name": "trade_complete", "detail": {"tradeId": "trade-1"}}, {"name": "exchange_fill", "detail": {"side": "sell", "itemId": "water", "quantity": 1, "priceEach": 10, "counterpartyPilotId": "kestrel"}}]},
            [(PAID, "revenue:market_sale", "cr", 3800, "cash_realized"), ("expense:cogs_volume:water", WATER, "item:water", 3, "cash_realized")])
        self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 11_800, "asset:stock": 800, "revenue:goods": -3800, "expense:goods": 1200, "equity:opening": -10_000}, {self.SILENT: 1, Fills.HIDDEN: 1, Fills.UNCLEAR: 1}))
        self.assertEqual([event["at"].get("party") for event in self.events("sell")], [None])

    def test_a_trade_between_own_pilots_through_an_offer_is_a_move(self):
        for terms, gives, gets in (
            ({"offer_items": self.items(water=2), "request_credits": 28}, {"cr": 2800, "water": -2}, {"cr": -2800, "water": 2}),
            ({"offer_items": self.items(water=2), "request_items": self.items(ore=3)}, {"water": -2, "ore": 3}, {"water": 2, "ore": -3}),
            ({"offer_items": self.items(water=2), "offer_credits": 5, "request_items": self.items(ore=3)}, {"cr": -500, "water": -2, "ore": 3}, {"cr": 500, "water": 2, "ore": -3}),
            ({"offer_items": self.items(water=2)}, {"water": -2}, {"water": 2}),
            ({"offer_credits": 7}, {"cr": -700}, {"cr": 700}),
            ({"offer_credits": 10, "request_items": self.items(ore=3, steel=1)}, {"cr": -1000, "ore": 3, "steel": 1}, {"cr": 1000, "ore": -3, "steel": -1}),
        ):
            for late, halves in itertools.product((False, True), repeat=2):
                world = self.stocked("pilot-1", "pilot-2")
                world.fact("pilot-2", "command", world.command("spacemolt", "mine"), [
                    (f"stock:pilot_cargo:pilot-2:{item}", f"revenue:extraction_volume:{item}", f"item:{item}", 4, "cash_realized") for item in ("ore", "steel")])
                self.offers(world, "pilot-1", "pilot-2", **terms)
                parts = [dict([*gives.items()][:1]), dict([*gives.items()][1:])] if halves else [gives]
                sides = [lambda: self.accepts(world, "pilot-2", **gets), *(
                    lambda name=name, moved=moved: self.hears(world, "pilot-1", name, detail={"tradeId": "trade-1"}, **moved) for name, moved in zip(("trade_complete", None), parts))]
                began = world.at + 1000
                for side in sides[::-1] if late else sides:
                    side()
                self.assertEqual((self.ends(world), self.noted(), self.early()), ({"asset:cash": 18_000, "asset:stock": 2000, "equity:opening": -20_000}, {}, {}), (terms, late, halves))
                self.assertEqual({tuple(int(event[clock]) - began for clock in ("effectiveMs", "observedMs")) for event in self.events("move")},
                                 {(1000 if late and halves and not parts[1] else 0, 2000 if late and halves else 1000)}, (terms, late, halves))
                self.assertEqual({key: amount for key, amount in held_by_gaiap(self.journal, self.left_out).items() if key[0] != "item:fuel"}, some(world.held))

    def test_a_purchase_at_the_market_is_not_the_other_side_of_an_offer(self):
        world = self.stocked("pilot-1", "pilot-2")
        world.fact("pilot-2", "command", world.command("spacemolt", "buy", item_id="water", quantity=2), [
            ("expense:market_purchase", "asset:pilot_wallet:pilot-2", "cr", 2800, "cash_realized"), ("stock:pilot_cargo:pilot-2:water", "revenue:purchase_volume:water", "item:water", 2, "cash_realized")])
        self.offers(world, "pilot-1", "pilot-2", offer_items=self.items(water=2), request_credits=28)
        sold = self.hears(world, "pilot-1", "trade_complete", 2800, detail={"tradeId": "trade-1"}, water=-2)
        self.assertEqual((self.ends(world)["revenue:goods"], self.noted()), (-2800, {Fills.ALONE: 1}))
        bought = self.accepts(world, "pilot-2", cr=-2800, water=2)
        self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 15_200, "asset:stock": 4800, "equity:opening": -20_000}, {}))
        self.assertEqual([event["id"] for event in self.events("move")], [f"{sold}/give/{bought}"])

    def test_who_made_the_offer_that_we_accept_stands_in_its_message(self):
        for message, details, moved, want in (
            ({"offererId": "vega"}, {}, {"cr": 2800, "water": -2}, ("sell", "vega", {"revenue:goods": -2800, "expense:goods": 800})),
            ({"offererId": "vega"}, {}, {"cr": -1000, "ore": 3}, ("buy", "vega", {})),
            ({"offererId": "vega"}, {}, {"water": -2, "ore": 3}, ("buy", "vega", {})),
            (None, {}, {"water": -2, "ore": 3}, ("buy", None, {})),
            ({"offererId": "vega", "offerSafePassage": True}, {"paid_credits": 15, "pass_until_tick": 2160}, {"cr": -1500}, ("spend", "vega", {"expense:fee": 1500})),
            ({"offererId": "vega", "offerSafePassage": True}, {"paid_credits": 0, "pass_until_tick": 0}, {"cr": -1500}, ("spend", "vega", {"expense:fee": 1500})),
        ):
            world = self.stocked()
            if message:
                self.hears(world, "pilot-1", "trade_offer_received", detail={"tradeId": "trade-1", **message})
            self.accepts(world, "pilot-1", details=details, **moved)
            sums = self.ends(world)
            event = self.events("sell", "buy", "spend")[-1]
            self.assertEqual((event["kind"], event["at"].get("party"), {name: amount for name, amount in sums.items() if name.startswith(("revenue", "expense"))}, self.noted()), (*want, {}))
            self.assertEqual(sum(sums.values()), 0)

    def test_fuel_from_a_stranger_is_a_gift(self):
        id, name = "sourcePlayerId", "sourceUsername"
        for keys, giver, fuel, came, want, noted in (
            ((id, name), "vega", 30, 30, [("vega", "30")], {}), ((id,), "vega", 30, 30, [("vega", "30")], {}), ((name,), "vega", 30, 30, [("vega", "30")], {}), ((), "vega", 30, 30, [], {}),
            ((id, name), "vega", 30, 25, [("vega", "25")], {self.SILENT: 1}), ((id, name), "pilot-2", 30, 30, [], {}), ((id, name), "vega", None, 30, [], {}),
        ):
            world = self.stocked("pilot-1", "pilot-2")
            self.hears(world, "pilot-1", "refueled_by", fuel=came, detail={**dict.fromkeys(keys, giver), "fuel": fuel})
            self.ends(world)
            self.assertEqual(([(event["at"]["party"], event["data"]["goods"][0]["units"]) for event in self.events("gain")], self.noted()), (want, noted))
            self.assertEqual(len(self.events("gap")), 0 if want else 1)

    def test_fuel_from_a_pilot_of_ours_is_one_move_whoever_is_seen_first(self):
        fuel, detail = "spacemolt/refuel", {"sourcePlayerId": "pilot-2", "sourceUsername": "pilot-2", "fuel": 30}
        for wait, kinds in (-60_000, ["move"]), (-1000, ["move"]), (1000, ["move"]), (10_000, ["move"]), (10_001, ["gap", "gap"]):
            for named in True, False:
                world = self.stocked("pilot-1", "pilot-2")
                world.fact("pilot-2", "command", world.command(*fuel.split("/"), item_id="fuel", quantity=40), [
                    ("expense:fuel_purchase", "asset:pilot_wallet:pilot-2", "cr", 800, "cash_realized"), ("stock:ship_tank:pilot-2:fuel", "revenue:purchase_volume:fuel", "item:fuel", 40, "cash_realized")])
                sides = [lambda: world.fact("pilot-2", "command", {**world.command(*fuel.split("/"), fuel=30), "args": {"target": "pilot-1"}}, self.loose("pilot-2", fuel=-30)),
                         lambda: self.hears(world, "pilot-1", "refueled_by" if named else None, fuel=30, detail=detail)]
                for at, side in enumerate(sides if wait < 0 else sides[::-1]):
                    world.at += (abs(wait) - 1000) * at
                    side()
                self.ends(world)
                self.assertEqual(([event["kind"] for event in self.events("move", "gap", "gain")], disagreed(self.journal)), (kinds, {}), (wait, named))


    def test_only_fuel_that_appears_in_a_tank_is_looked_for_at_a_pilot_who_gave_some_away(self):
        def received(pilot, giver, account, transit, unit, amount):
            world.fact(pilot, "gift_received", {"events": [{"name": "gift_received", "detail": {"senderId": giver}}]}, [(account, transit, unit, amount, "internal_transfer")])
        def filled(*more):
            world.fact("pilot-2", "command", {**world.command("spacemolt", "refuel", fuel=30), "args": {"target": "pilot-1"}}, [*self.loose("pilot-2", fuel=-30), *more])
        world = self.stocked("pilot-1", "pilot-2")
        filled(("expense:fuel_purchase", "asset:pilot_wallet:pilot-2", "cr", 500, "cash_realized"))
        received("pilot-1", "pilot-2", PAID, "asset:transfer_control_in:fleet", "cr", 500)
        self.ends(world)
        self.assertEqual([(event["kind"], event["id"]) for event in self.events("move", "gap")], [("gap", "postgres:4/missing"), ("gap", "postgres:5/found")])
        world = self.stocked("pilot-1", "pilot-2")
        world.fact("pilot-1", "command", {**world.command("spacemolt_storage", "deposit"), "args": {"target": "pilot-2"}}, [("stock:gift_transit:aurora:water", WATER, "item:water", 2, "internal_transfer")])
        self.hears(world, "pilot-2", None, water=2)
        received("pilot-2", "pilot-1", "stock:pilot_cargo:pilot-2:water", "stock:gift_transit:aurora:water", "item:water", 2)
        self.ends(world)
        self.assertEqual([(event["kind"], event["id"]) for event in self.events("move", "gap")], [("gap", "postgres:5/found"), ("move", "postgres:4/give/postgres:6")])
        world = self.stocked("pilot-1", "pilot-2")
        filled()
        world.fact("pilot-1", "observed", {}, [("expense:consumables:fuel", "expense:fuel_burn:fuel", "item:fuel", 30, "audit_adjustment")])
        self.ends(world)
        self.assertEqual([(event["kind"], event["id"]) for event in self.events("move", "gap", "use")], [("gap", "postgres:4/missing"), ("gap", "postgres:5/found"), ("use", "postgres:5/use/supplies")])
        world = self.stocked("pilot-1", "pilot-2", "pilot-3")
        filled()
        self.hears(world, "pilot-3", None, fuel=30)
        self.ends(world)
        self.assertEqual([(event["kind"], event["id"]) for event in self.events("move", "gap")], [("gap", "postgres:5/missing"), ("gap", "postgres:6/found")])

    def test_fuel_that_a_pilot_buys_is_not_the_fuel_that_a_friend_gives(self):
        world, bought = self.stocked("pilot-1", "pilot-2"), lambda pilot, units: [
            ("expense:fuel_purchase", f"asset:pilot_wallet:{pilot}", "cr", 20 * units, "cash_realized"), (f"stock:ship_tank:{pilot}:fuel", "revenue:purchase_volume:fuel", "item:fuel", units, "cash_realized")]
        world.fact("pilot-2", "command", world.command("spacemolt", "refuel", item_id="fuel", quantity=40), bought("pilot-2", 40))
        world.fact("pilot-2", "command", {**world.command("spacemolt", "refuel", fuel=30), "args": {"target": "pilot-1"}}, self.loose("pilot-2", fuel=-30))
        world.fact("pilot-1", "command", world.command("spacemolt", "refuel", item_id="fuel", quantity=30), bought("pilot-1", 30))
        self.ends(world)
        self.assertEqual([(event["kind"], event["data"]["goods"][0]["units"]) for event in self.events("move", "gap", "gain", "buy")], [("buy", "5"), ("buy", "40"), ("gap", "30"), ("buy", "30")])

    def ordered(self, *answers, outcome="ok", **details):
        world = self.stocked()
        world.fact("pilot-1", "command", world.command("spacemolt_ship", "commission_ship", commission_id="order-1", credits_paid=60, materials_supplied=self.items(water=2)), [
            ("asset:ship_commission", PAID, "cr", 6000, "internal_transfer"), *self.loose("pilot-1", water=-2)])
        return world

    def test_a_ship_that_was_ordered_costs_all_that_went_into_it(self):
        world = self.ordered()
        self.assertEqual(self.ends(world), {"asset:cash": 2000, "asset:restricted": 6000, "asset:stock": 2000, "equity:opening": -10_000})
        self.assertEqual(self.held("commission")["water commission"], 2)
        self.hears(world, "pilot-1", "ship_commission_complete", detail={"commissionId": "order-1", "baseId": "borealis", "shipId": "ship-9", "shipClass": "hauler"})
        self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 2000, "asset:stock": 1200, "asset:plant": 6800, "equity:opening": -10_000}, {}))
        made, = self.events("yield")
        self.assertEqual((made["at"]["place"], made["data"]["plant"]), ("borealis", [{"lot": "ship:ship-9", "item": "hauler"}]))
        world.fact("pilot-1", "command", {**world.command("spacemolt_ship", "switch_ship", active_ship_id="ship-9"), "args": {"id": "ship-9"}}, [])
        world.fact("pilot-1", "ship_lost", {"events": [{"name": "player_died", "detail": {"cause": "combat"}}]}, [])
        self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 2000, "asset:stock": 1200, "expense:loss": 6800, "equity:opening": -10_000}, {}))

    def test_a_new_ship_that_is_scrapped_leaves_its_modules_where_it_was_built(self):
        for ordered in True, False:
            world = self.ordered() if ordered else self.stocked()
            self.hears(world, "pilot-1", "ship_commission_complete", detail={"commissionId": "order-1", "baseId": "borealis", "shipId": "ship-9", "shipClass": "hauler"})
            world.fact("pilot-1", "command", world.command("spacemolt_ship", "scrap_ship", scrapped_ship_id="ship-9", modules_to_storage=[{"module_type": "module"}]), [])
            self.assertEqual(self.ends(world), {**({"asset:cash": 2000, "expense:impairment": 6800} if ordered else {"asset:cash": 8000}), "asset:stock": 1200 if ordered else 2000, "equity:opening": -10_000})
            self.assertEqual(self.held("locker"), {"module locker:borealis": 1})

    def test_a_ship_that_is_ready_is_told_once_with_the_name_and_the_place_that_are_known(self):
        sales = Fills.told(("sell", "water", 1, 14, "vega"), ("sell", "water", 1, 15, "kestrel"))
        sold = [(PAID, "revenue:market_sale", "cr", 2900, "cash_realized"), ("expense:cogs_volume:water", WATER, "item:water", 2, "cash_realized")]
        for told, more, rows, place, plant in (
            ({"shipId": "ship-9"}, [], [], "aurora", {"lot": "ship:ship-9", "item": "ship"}),
            ({"baseId": "borealis", "shipClass": "hauler"}, sales, sold, "borealis", {"lot": "ship:order-1", "item": "hauler"}),
        ):
            for paid in 6000, 0:
                world = self.stocked()
                world.fact("pilot-1", "command", world.command("spacemolt_ship", "commission_ship", commission_id="order-1", credits_paid=paid / 100, materials_supplied=self.items(water=2)), [
                    *([("asset:ship_commission", PAID, "cr", paid, "internal_transfer")] if paid else []), *self.loose("pilot-1", water=-2)])
                world.fact("pilot-1", "observed", {"events": [{"name": "ship_commission_complete", "detail": {"commissionId": "order-1", **told}}, *more]}, rows)
                income = {"revenue:goods": -2900, "expense:goods": 800} if rows else {}
                self.assertEqual((self.ends(world), self.noted()), ({
                    "asset:cash": 8000 - paid + 2900 * bool(rows), "asset:stock": 1200 - 800 * bool(rows), "asset:plant": 800 + paid, "equity:opening": -10_000, **income}, {}))
                made, = self.events("yield")
                self.assertEqual((made["at"]["place"], made["data"]["plant"], len(self.events("spend"))), (place, [plant], bool(paid)))

    def test_a_price_for_a_ship_is_no_order(self):
        world = self.stocked()
        world.fact("pilot-1", "command", world.command("spacemolt_ship", "commission_quote", materials_supplied=self.items(water=2)), self.loose("pilot-1", water=-2))
        self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 8000, "asset:stock": 1200, "equity:unidentified": 800, "equity:opening": -10_000}, {}))

    def test_a_ship_that_was_ordered_before_the_books_was_there_all_along(self):
        ship = {"lot": "ship:ship-9", "item": "hauler", "amount": None}
        for late in False, True:
            world = World(["pilot-1", "pilot-2"])
            world.fact("pilot-2" if late else "pilot-1", "command", {}, [(PAID.replace("1", "2") if late else PAID, "equity:opening_balance", "cr", 10_000, "starter_capital")])
            world.at = START + HOUR
            world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 700, "starter_capital")] if late else [])
            self.hears(world, "pilot-1", "ship_commission_complete", detail={"commissionId": "order-1", "baseId": "borealis", "shipId": "ship-9", "shipClass": "hauler"})
            have = {"asset:cash": 10_700, "equity:opening": -10_000, "equity:contributed": -700} if late else {"asset:cash": 10_000, "equity:opening": -10_000}
            self.assertEqual((self.ends(world), self.noted()), (have, {}))
            told, = (event for event in self.events("open", "gain") if "plant" in event["data"])
            self.assertEqual((int(told["effectiveMs"]) - START, told["data"]), (HOUR + 1000, {"how": "contributed", "plant": [ship]}) if late else (-1, {"plant": [ship]}))
            world.fact("pilot-1", "command", {**world.command("spacemolt_ship", "sell_ship_to_order", ship_id="ship-9"), "args": {"ship_id": "ship-9"}}, [(PAID, "revenue:market_sale", "cr", 4000, "cash_realized")])
            self.assertEqual((self.ends(world), self.noted()), ({**have, "asset:cash": have["asset:cash"] + 4000, "revenue:gain": -4000}, {}))
            self.hears(world, "pilot-1", "ship_commission_complete", detail={"commissionId": "order-1", "baseId": "borealis", "shipId": "ship-9", "shipClass": "hauler"})
            self.ends(world)
            self.assertEqual(len([event for event in self.events("open", "gain", "gap") if "ship-9" in json.dumps(event)]), 1)

    def test_a_building_that_was_lost_and_brings_money_later_was_found_again(self):
        world = World(["pilot-1"], 10_000)
        plant = "asset:ppe:facilities:aurora"
        world.fact("pilot-1", "command", world.command("spacemolt_facility", "faction_build", facility_id="smelter-1"), [(plant, PAID, "cr", 700, "cash_realized")])
        self.hears(world, "pilot-1", "base_destroyed", detail={"baseId": "aurora", "ownerId": "lantern", "attackerId": "vega"})
        world.fact("pilot-1", "command", world.command("spacemolt_facility", "faction_dismantle", facility_id="smelter-1", facility_type="smelter"), [(PAID, plant, "cr", 300, "cash_realized")])
        self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 9600, "expense:loss": 700, "revenue:gain": -300, "equity:opening": -10_000}, {}))
        self.assertEqual([event["data"] for event in self.events("gap")], [{"how": "found", "goods": [{"item": "facility", "units": "1", "lot": "facility:smelter-1"}]}])

    def test_a_building_that_nobody_saw_built_was_there_all_along(self):
        for details, item in ({"facility_type": "smelter"}, "smelter"), ({}, "facility"):
            for cash in 300, 0:
                world = World(["pilot-1"], 10_000)
                rows = [(PAID, "asset:ppe:facilities:aurora", "cr", cash, "cash_realized")] if cash else [(WATER, "asset:ppe_materials:aurora:water", "item:water", 2, "internal_transfer")]
                world.fact("pilot-1", "command", world.command("spacemolt_facility", "faction_dismantle", facility_id="smelter-1", **details), rows)
                self.assertEqual((self.ends(world), self.noted()), (some({"asset:cash": 10_000 + cash, "revenue:gain": -cash, "equity:opening": -10_000}), {}))
                self.assertEqual([event["data"] for event in self.events("open")][1:], [{"plant": [{"lot": "facility:smelter-1", "item": item, "amount": None}]}])
                self.assertEqual([event["id"] for event in self.events("sell", "close")], ["postgres:2/sell/plant" if cash else "postgres:2/close/facility:smelter-1"])

    def test_an_order_for_a_ship_that_is_called_off_wastes_what_does_not_come_back(self):
        started = {"asset:cash": 2000, "asset:restricted": 6000, "asset:stock": 2000}
        for came, water, details, want, ahead in (
            (6000, 2, {"refund": 60, "materials_returned": self.items(water=2)}, {"asset:cash": 8000, "asset:stock": 2000}, {}),
            (6000, 0, {"refund": 60, "materials_returned": self.items(water=2)}, {"asset:cash": 8000, "asset:stock": 2000}, {("locker:aurora:pilot-1", "item:water"): 2}),
            (3000, 0, {"refund": 30}, {"asset:cash": 5000, "asset:stock": 1200, "expense:waste": 3800}, {}),
            (0, 0, {"refund": 60, "refunded_to": "Lantern"}, {"asset:cash": 8000, "asset:stock": 1200, "expense:waste": 800}, {("treasury", "cr"): 6000}),
            (0, 0, {"refund": 0}, {"asset:cash": 2000, "asset:stock": 1200, "expense:waste": 6800}, {}),
            (3000, 0, {}, {**started, "asset:cash": 5000, "asset:restricted": 3000}, {}),
        ):
            world = self.ordered()
            world.fact("pilot-1", "command", {**world.command("spacemolt_ship", "cancel_commission", **details), "args": {"id": "order-1"}}, [
                *([(PAID, "asset:ship_commission", "cr", came, "internal_transfer")] if came else []), *([(WATER, "stock:commission_materials:water", "item:water", water, "internal_transfer")] if water else [])])
            self.assertEqual((self.ends(world), self.early(), self.noted()), ({**want, "equity:opening": -10_000}, ahead, {}), details)
            self.assertEqual("commission:order-1" in self.closed(), "refund" in details)

    def test_what_comes_back_from_an_order_comes_once_and_only_when_it_is_called_off(self):
        box, back = ("locker:aurora:pilot-1", "item:water"), {"refund": 0, "materials_returned": self.items(water=2)}
        cancel = lambda world, details, rows=(), sales=(): world.fact("pilot-1", "command", {
            **world.command("spacemolt_ship", "cancel_commission", **details), "args": {"id": "order-1"}, "events": Fills.told(*sales)}, list(rows))
        world = self.ordered()
        world.fact("pilot-1", "command", world.command("spacemolt_ship", "commission_status", commission_id="order-1", refund=60), self.loose("pilot-1", -100))
        self.assertEqual((self.ends(world), self.early()), ({"asset:cash": 1900, "asset:restricted": 6000, "asset:stock": 2000, "equity:unidentified": 100, "equity:opening": -10_000}, {}))
        world = self.stocked()
        cancel(world, {"refund": 60})
        self.assertEqual((self.ends(world), self.early()), ({"asset:cash": 8000, "asset:stock": 2000, "equity:opening": -10_000}, {}))
        world = self.ordered()
        cancel(world, back, [("stock:pilot_storage:pilot-1:aurora:water", WATER, "item:water", 2, "internal_transfer")])
        self.assertEqual((self.ends(world), self.early()), ({"asset:cash": 2000, "asset:stock": 2000, "expense:waste": 6000, "equity:opening": -10_000}, {box: 2}))
        world = self.ordered()
        cancel(world, back, [(PAID, "revenue:market_sale", "cr", 2900, "cash_realized"), ("expense:cogs_volume:water", WATER, "item:water", 2, "cash_realized")], [("sell", "water", 1, 14, "vega"), ("sell", "water", 1, 15, "kestrel")])
        self.assertEqual((self.ends(world), self.early()), ({
            "asset:cash": 4900, "asset:stock": 1200, "revenue:goods": -2900, "expense:goods": 800, "expense:waste": 6000, "equity:opening": -10_000}, {box: 2}))

    def test_goods_for_an_order_go_to_the_ship_that_the_command_names(self):
        world = self.stocked()
        world.fact("pilot-1", "command", {**world.command("spacemolt_ship", "supply_commission", supplied=2), "args": {"id": "order-1", "item_id": "water", "quantity": 2}}, [
            ("stock:commission_materials:water", WATER, "item:water", 2, "internal_transfer")])
        self.ends(world)
        self.assertEqual([event["at"]["lot"] for event in self.events("begin")], ["commission:order-1"])

    def launched(self, **drones):
        world = World(["pilot-1", "pilot-2"], 10_000)
        for item, units in drones.items():
            self.bought(world, item, units, 500)
            world.fact("pilot-1", "command", world.command("spacemolt_drone", "deploy"), [(f"stock:drone_field:{item}", f"stock:pilot_cargo:pilot-1:{item}", f"item:{item}", units, "internal_transfer")])
        return world

    def test_a_drone_that_is_shot_down_is_lost_at_its_cost(self):
        unknown = {"a drone was lost, and nobody says which one it was": 1}
        for drones, told, lost, noted in (
            ({"scout": 3}, [{"droneId": "drone-1", "droneType": "scout", "ownerId": "pilot-1"}], 500, {}),
            ({"scout": 3}, [{"droneId": "drone-1", "droneType": "scout", "ownerId": "pilot-1"}] * 2, 500, {}),
            ({"scout": 3}, [{"droneId": f"drone-{at}", "droneType": "scout"} for at in (1, 2)], 1000, {}),
            ({"scout": 3}, [{"droneId": "drone-1", "droneType": "mk1", "ownerId": "pilot-1"}], 500, {}),
            ({"scout": 3, "miner": 1}, [{"droneId": "drone-1", "droneType": "miner"}], 500, {}),
            ({"scout": 3, "miner": 1}, [{"droneId": "drone-1", "droneType": "mk1"}], 0, unknown),
            ({}, [{"droneId": "drone-1", "droneType": "mk1"}], 0, unknown),
            ({"scout": 3}, [{"droneId": "drone-1", "droneType": "scout", "ownerId": "vega"}], 0, {}),
            ({"scout": 1, "miner": 1}, [{"droneId": "drone-1", "droneType": "miner"}, {"droneId": "drone-2"}], 1000, {}),
            ({"scout": 1}, [{"droneId": f"drone-{at}", "droneType": "scout"} for at in (1, 2)], 500, unknown),
        ):
            world, spent = self.launched(**drones), 500 * sum(drones.values())
            for one in told:
                self.hears(world, "pilot-1", "drone_destroyed", detail=one)
            sums = {"asset:cash": 20_000 - spent, "asset:plant": spent - lost, "expense:loss": lost, "equity:opening": -20_000}
            self.assertEqual((self.ends(world), self.noted()), ({name: amount for name, amount in sums.items() if amount}, noted), told)

    def test_an_outpost_that_is_destroyed_takes_its_store_and_its_buildings_with_it(self):
        for base, hall, lost in ("aurora", 25_000, 26_600), ("aurora", 0, 1600), ("borealis", 25_000, 0):
            world = self.stocked()
            world.fact(None, "command", {}, [("asset:faction_treasury", "equity:opening_balance", "cr", 30_000, "starter_capital")], seen=False)
            if hall:
                world.fact("pilot-1", "command", world.command("spacemolt_facility", "build", facility_id="hall-1", facility_type="hall"), [
                    ("asset:ppe:facilities:aurora", "asset:faction_treasury", "cr", hall, "internal_transfer")])
            world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit"), [("stock:lockbox:aurora:water", WATER, "item:water", 4, "internal_transfer")])
            for _ in range(2):
                self.hears(world, "pilot-1", "base_destroyed", detail={"baseId": base, "ownerId": "lantern", "attackerId": "vega"})
            sums = {"asset:cash": 38_000 - hall, "asset:stock": 2000 - 1600 * bool(lost), "asset:plant": hall * (not lost), "expense:loss": lost, "equity:opening": -40_000}
            self.assertEqual((self.ends(world), self.noted()), ({name: amount for name, amount in sums.items() if amount}, {}))

    def test_a_drone_and_an_outpost_name_who_destroyed_them(self):
        world = self.launched(scout=2)
        for number, killer in enumerate(({"killerId": "player-9"}, {}), 1):
            self.hears(world, "pilot-1", "drone_destroyed", detail={"droneId": f"drone-{number}", "droneType": "scout", **killer})
        self.ends(world)
        self.assertEqual([event["at"].get("party") for event in self.events("lose")], ["player-9", None])
        for told, party in ({"attackerId": "player-9", "attackerName": "Vega Trader"}, "Vega.20Trader"), ({"attackerId": "player-9"}, "player-9"), ({}, None):
            world = self.stocked()
            world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit"), [("stock:lockbox:aurora:water", WATER, "item:water", 4, "internal_transfer")])
            self.hears(world, "pilot-1", "base_destroyed", detail={"baseId": "aurora", "ownerId": "lantern", **told})
            self.ends(world)
            self.assertEqual([event["at"].get("party") for event in self.events("lose")], [party])

    def test_an_outpost_that_is_destroyed_takes_nothing_that_stands_there_for_sale(self):
        world = self.stocked()
        world.post("station_ppe:aurora:act_9", None, START, None, [("asset:ppe:owned_bases:aurora", "equity:opening_balance", "cr", 700, "starter_capital")])
        world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order", item_id="water", quantity=2, quantity_listed=2, price_each=9), [
            ("stock:market_escrow:pilot-1:aurora:water", "expense:cogs_volume:water", "item:water", 2, "internal_transfer"), ("expense:cogs_volume:water", WATER, "item:water", 2, "internal_transfer")])
        self.assertEqual(self.ends(world), {"asset:cash": 8000, "asset:stock": 2000, "asset:plant": 700, "equity:opening": -10_700})
        self.hears(world, "pilot-1", "base_destroyed", detail={"baseId": "aurora", "ownerId": "lantern", "attackerId": "vega"})
        self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 8000, "asset:stock": 2000, "expense:loss": 700, "equity:opening": -10_700}, {}))
        self.assertEqual([event["data"] for event in self.events("lose")], [{"cause": "combat", "plant": [{"lot": "station:aurora"}]}])

    def test_the_last_warning_about_rent_is_listed(self):
        world = World(["pilot-1"], 10_000)
        for base, owed in ("borealis", {"creditsOwed": 40}), ("aurora", {"creditsOwed": 15}), ("borealis", {"creditsOwed": 60.5}), ("foundry", {}), ("quarry", {"creditsOwed": 0}):
            self.hears(world, "pilot-1", "facility_rent_warning", detail={"baseId": base, **owed, "facilitiesBehind": 1, "missedCycles": 2})
        self.assertEqual(self.ends(world), {"asset:cash": 10_000, "equity:opening": -10_000})
        self.assertEqual([(one["place"], one["amount"], int(one["atMs"]) - START) for one in self.left_out["rent_owed"]],
                         [("aurora", "1500", 3000), ("borealis", "6050", 4000), ("foundry", None, 5000), ("quarry", "0", 6000)])


class Causes(Books):
    def test_a_station_that_only_the_opening_names_is_in_the_policy(self):
        world = World(["pilot-1"])
        world.at = START - 60_000
        world.fact("pilot-1", "command", {}, [(f"stock:{store}:{item}", f"equity:opening_balance:{item}", f"item:{item}", 5, "starter_capital") for store, item in (("pilot_storage:pilot-1:quarry", "ore"), ("lockbox:foundry", "steel"))])
        world.at = START + 60_000
        world.fact("pilot-1", "observed", {}, [])
        self.booked(world.tables())
        places = {one["id"]: (one["parent"], one["kind"]) for one in json.loads((self.folder / "policy.json").read_text())["places"]}
        self.assertEqual(places, {
            "aurora": ("system-1", "station"), "system-1": (None, "space"), "quarry": (None, "station"), "foundry": (None, "station"), "locker:quarry:pilot-1": ("quarry", "storage"),
            "wallet:pilot-1": (None, "account"), "tank:pilot-1": (None, "ship")})

    RESERVE, UNSURE = "asset:cash:restricted_reserve", "revenue:unclassified"
    OWED, FINED = "liability:payable:tax_and_bounty", "expense:tax_and_bounty"

    def told_of(self, *kinds):
        return [event for event in read_lines(self.folder / "events.ndjson") if event["kind"] in kinds]

    @staticmethod
    def steered(world, tool, *done):
        return {**world.tables(snapshot=max(world.known, world.hour(world.at) + HOUR, *(at + 1 for at, _ in done))), "audit_actions": [
            {"action_id": f"act_{number}", "at_ms": str(at), "tool": tool, "args_json": args} for number, (at, args) in enumerate(done)]}

    def test_cash_from_before_the_books_that_management_names_later_is_no_income(self):
        world = World(["pilot-1"], 5000)
        got = world.fact("pilot-1", "observed", {}, [(PAID, self.UNSURE, "cr", 1100, "cash_realized")])
        at, named = world.at, world.at + 600_000
        world.post(f"prior_cash_open:{got}:{self.UNSURE}", None, START + 500, None, [(self.RESERVE, "equity:opening_balance", "cr", 1100, "starter_capital")], known=named)
        world.post(f"prior_cash_release:{got}:{self.UNSURE}", None, at, None, [(self.UNSURE, self.RESERVE, "cr", 1100, "cash_realized")], known=named)
        journal, left_out = self.booked(self.steered(world, "reclassify_prior_cash", (named, {"sourceGroupId": got, "sourceAccountId": self.UNSURE})))
        self.assertEqual((classes(journal), unexplained(journal)), ({"asset:cash": 6100, "equity:opening": -6100}, {}))
        self.assertEqual(held_by_gaiap(journal, left_out), {("cr", "wallet:pilot-1"): 6100})
        self.assertEqual([(event["data"]["cash"], event["data"]["to"], event["admittedMs"]) for event in self.told_of("move")],
                         [([{"place": "prior-cash", "amount": "1100"}], {"place": "wallet:pilot-1"}, str(named))])

    def test_every_release_of_prior_cash_has_its_own_moment(self):
        world, done = World(["pilot-1"], 5000), []
        for number, amount, minutes in (5, 300, 9), (55, 500, 7):
            world.seq = number - 1
            got, named = world.drift("pilot-1", amount), START + minutes * 60_000
            world.post(f"prior_cash_open:{got}", None, START - DAY, None, [(self.RESERVE, "equity:opening_balance", "cr", amount, "starter_capital")], known=named)
            world.post(f"prior_cash_release:{got}", None, world.at, None, [("equity:unattributed", self.RESERVE, "cr", amount, "audit_adjustment")], known=named)
            done.append((named, {"sourceGroupId": got}))
        journal, _ = self.booked(self.steered(world, "reclassify_prior_cash", *done))
        self.assertEqual((classes(journal), unexplained(journal)), ({"asset:cash": 5800, "equity:opening": -5800}, {}))
        self.assertEqual({event["id"]: event["admittedMs"] for event in self.told_of("move")}, {f"postgres:{number}/move": str(at) for number, (at, _) in zip((5, 55), done)})

    def test_a_fine_that_was_owed_before_it_was_paid_costs_when_it_was_owed(self):
        for payer in "pilot", "faction":
            world, owed = World(["pilot-1"], 5000), START + 5000
            world.fact("pilot-1", "command", {}, [("asset:faction_treasury", "equity:opening_balance", "cr", 9000, "starter_capital")])
            world.at = START + 2 * HOUR
            cost, purse = (self.FINED, PAID) if payer == "pilot" else ("expense:faction_treasury_unattributed", "asset:faction_treasury")
            paid = world.fact("pilot-1", "command", world.command("spacemolt", "pay_bounty"), [(cost, purse, "cr", 1200, "cash_realized")])
            leg = next(row["posting_id"] for _, row in world.postings if row["event_id"] == paid and int(row["delta_scaled"]) > 0)
            name, settled = f"posting:{leg}" if payer == "pilot" else f"event:{paid}:{leg}", 1200 if payer == "pilot" else 700
            world.post(f"bounty_prior_accrual:{name}", None, owed, "pilot-1", [(self.FINED, self.OWED, "cr", settled, "audit_adjustment")])
            world.post(f"bounty_prior_settle:{name}", None, world.at, "pilot-1", [(self.OWED, cost, "cr", settled, "audit_adjustment")])
            journal, _ = self.booked(self.steered(world, "reclassify_detention_bounties", (world.at + 1000, {})))
            self.assertEqual(classes(journal), some({"asset:cash": 12_800, "equity:opening": -14_000, "expense:penalty": settled, "equity:unidentified": 1200 - settled}))
            moments = {move["to"]["account"].split(":")[1]: int(entry["effectiveMs"]) for entry in journal for move in entry["moves"] if move["to"]["account"].startswith(("expense:penalty", "liability:"))}
            self.assertEqual(moments, {"penalty": owed, "payable": world.at})

    def test_goods_that_a_count_missed_had_left_before_it(self):
        world, store = World(["pilot-1"]), "stock:lockbox:aurora:ore"
        world.fact("pilot-1", "command", {}, [(store, "equity:opening_balance:ore", "item:ore", 50, "starter_capital")])
        world.at += 60_000
        counted_at, reading = world.at + 1000, world.inspect("pilot-1", {"ore": "47"})
        gone = ("expense:lockbox_shrinkage_volume:aurora:ore", store, "item:ore", 3, "physical_variance")
        world.post(f"station-storage:aurora:{reading}", None, counted_at, None, [gone])
        world.at += 60_000
        taken = world.fact("pilot-1", "command", world.command("spacemolt_storage", "withdraw"), [(ORE, store, "item:ore", 3, "internal_transfer")])
        world.post(f"station-storage:aurora:{reading}|{taken}", None, counted_at, None, [(store, gone[0], *gone[2:])])
        journal, left_out = self.booked(world.tables())
        self.assertEqual((held_by_gaiap(journal, left_out), unexplained(journal), disagreed(journal)), ({("item:ore", "aurora"): 47, ("item:ore", "hold:pilot-1"): 3}, {}, {}))
        self.assertEqual([(event["id"], event["effectiveMs"], event["observedMs"]) for event in self.told_of("move")], [(f"{taken}/move", str(counted_at), str(world.at))])

    def test_a_kind_of_group_that_nobody_described_is_refused(self):
        for group in "wishes:1", "postgres:1|x2", "postgres:1|v", "bounty_prior:posting:1":
            world = World(["pilot-1"], 5000)
            world.post(group, "postgres:1", world.at, "pilot-1", [("expense:hull_repair", PAID, "cr", 5, "cash_realized")])
            with self.assertRaisesRegex(Refused, re.escape(f"{group}: unknown kind of group")):
                convert([world.tables()], "lantern")

    def test_facts_of_one_moment_keep_the_order_in_which_they_came(self):
        world = World(["pilot-1"], 5000)
        world.seq = 8
        Rules.bought(self, world, "steel", 4, 100)
        world.at -= 1000
        world.fact("pilot-1", "command", world.command("spacemolt", "sell", item_id="steel", quantity_sold=4), [(PAID, "revenue:market_sale", "cr", 1200, "cash_realized")])
        journal, _ = self.booked(world.tables())
        self.assertEqual({entry["effectiveMs"] for entry in journal if entry["id"].startswith(("postgres:9/buy", "postgres:10/sell"))}, {str(world.at)})
        self.assertEqual(classes(journal), {"asset:cash": 5800, "equity:opening": -5000, "revenue:goods": -1200, "expense:goods": 400})

    def test_what_happens_in_space_happens_at_the_nearest_place_that_is_known(self):
        for columns, place in ({"base_id": "borealis"}, "borealis"), ({"base_id": None, "poi_id": "belt-1"}, "belt-1"), ({"base_id": None}, "system-1"), ({"base_id": None, "system_id": None}, None):
            world = World(["pilot-1"], 5000)
            world.mark(world.fact("pilot-1", "observed", {}, [(PAID, "revenue:mission_or_bounty", "cr", 700, "cash_realized")]), **columns)
            self.booked(world.tables())
            self.assertEqual([event["at"].get("place") for event in self.told_of("earn")], [place])
            parent, kind = ("system-1", "station") if place in ("borealis", None) else (None, "space")
            self.assertIn({"id": place or "aurora", "parent": parent, "kind": kind}, json.loads((self.folder / "policy.json").read_text())["places"])

    def test_only_an_answer_that_came_late_speaks_for_its_command(self):
        asked = {"tool": "spacemolt_market", "action": "cancel_order", "outcome": "acknowledged", "details": {"item_id": "water"}}
        for payload, want in (
            ({"signal": "command_resolved", "detail": asked}, "found"), ({"signal": "notice", "detail": asked}, "post"), ({"signal": "command_resolved", "detail": None}, "post"), ({}, "post"),
        ):
            world = World(["pilot-1"], 5000)
            world.fact("pilot-1", "signal", payload, [(PAID, "revenue:market_sale", "cr", 900, "cash_realized")])
            self.booked(world.tables())
            self.assertEqual([event["data"].get("how", event["kind"]) for event in self.told_of("gap", "post")], [want])

    def test_a_command_is_never_later_than_what_it_caused(self):
        world = World(["pilot-1"], 50_000)
        asked = {**world.ask("spacemolt/repair"), "decisionAtMs": world.at + DAY}
        world.unclear("pilot-1", asked, ("equity:unattributed", PAID, "cr", 1200, "audit_adjustment"))
        world.at += 60_000
        world.answer("pilot-1", asked, COST, "expense:hull_repair", "expense", 1200)
        journal, _ = self.booked(world.tables())
        self.assertEqual((classes(journal), unexplained(journal)), ({"asset:cash": 48_800, "equity:opening": -50_000, "expense:upkeep": 1200}, {}))

    def test_an_opening_that_management_changes_is_restated_when_it_did(self):
        for acted in True, False:
            world = World(["pilot-1"])
            world.at = START - 60_000
            world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 5000, "starter_capital")])
            world.at = START + HOUR
            first, named = world.tables(until=START + HOUR, snapshot=START + HOUR), START + 3 * HOUR
            world.post("station_ppe:aurora:act_9", None, START - DAY, None, [("asset:ppe:owned_bases:aurora", "equity:opening_balance", "cr", 700, "starter_capital")], known=named)
            world.at = START + 4 * HOUR
            world.drift("pilot-1", 1)
            second = world.tables()
            second["audit_actions"] = [{"action_id": f"act_{number}", "at_ms": str(at), "tool": "config_station", "args_json": {}} for number, at in ((7, START), (9, named), (11, named + 5))] if acted else []
            journal, _ = self.booked(first, second)
            self.assertEqual(classes(journal), {"asset:cash": 5001, "asset:plant": 700, "equity:opening": -5700, "equity:unidentified": -1})
            opened = [(event["id"], event["admittedMs"]) for event in self.told_of("open")]
            self.assertEqual(opened, [("opening/open", str(START - 1)), ("opening/open/v2", str(named if acted else second["export"][0]["snapshot_ms"]))])


class Fills(Books):
    BID, ASK = "asset:escrow:pilot:pilot-1", "stock:market_escrow:pilot-1:aurora:water"
    STORE, SHELF, POT, TILL = "stock:lockbox:aurora:water", "stock:faction_market_escrow:aurora:water", "asset:escrow:faction", "asset:treasury_clearing"
    PAID, ORE, WATER = ({f"pilot-{number}": account.replace("pilot-1", f"pilot-{number}") for number in (1, 2, 3)} for account in (PAID, ORE, WATER))
    UNCLEAR = "one reading shows several trades, and their messages do not explain what moved"
    ALONE = "only one side of a trade inside the group is known, so it stands as a trade with nobody named"
    HIDDEN = "a sale, a fare or a delivery brought another sum than its answer says, so a fee or a bonus of the Galactic Reserve may hide in it"

    @staticmethod
    def told(*fills, **more):
        return [{"name": "exchange_fill", "detail": {"side": side, "itemId": item, "quantity": units, "priceEach": price, "counterpartyPilotId": party, **more}}
                for side, item, units, price, party in fills]

    @staticmethod
    def fills(*rows):
        return [{"counterparty": party, "quantity": units, "price_each": price, "subtotal": units * price, "source": "exchange", **({"reserve_bonus": bonus[0]} if bonus else {})}
                for party, units, price, *bonus in rows]

    def moves(self, side, pilot, item, units, cash):
        purse, hold = self.PAID[pilot], f"stock:pilot_cargo:{pilot}:{item}"
        if side == "sell":
            return [(purse, "revenue:market_sale", "cr", cash, "cash_realized"), (f"expense:cogs_volume:{item}", hold, f"item:{item}", units, "cash_realized")]
        return [("expense:market_purchase", purse, "cr", cash, "cash_realized"), (hold, f"revenue:purchase_volume:{item}", f"item:{item}", units, "cash_realized")]

    def read(self, world, pilot, *fills, moves=None):
        if moves is None:
            moves = [(self.PAID[pilot], "revenue:market_sale", "cr", sum(100 * units * price for _, _, units, price, _ in fills), "cash_realized")]
            moves += [(f"expense:cogs_volume:{item}", f"stock:pilot_cargo:{pilot}:{item}", f"item:{item}", units, "cash_realized")
                      for item, units in Counter({item: sum(one[2] for one in fills if one[1] == item) for _, item, *_ in fills}).items()]
        return world.fact(pilot, "observed", {"events": self.told(*fills)}, moves)

    def struck(self, world, side, pilot, item, *rows, tax=0):
        units, worth = sum(row[1] for row in rows), sum(100 * row[1] * row[2] for row in rows)
        details = {"quantity": units, "total_cost": worth + tax} if side == "buy" else {"quantity_sold": units, "total_earned": worth}
        paid = worth + tax + sum(100 * row[3] for row in rows if len(row) > 3)
        return world.fact(pilot, "command", world.command("spacemolt", side, item_id=item, fills=self.fills(*rows), **details), self.moves(side, pilot, item, units, paid))

    def full(self, *pilots, treasury=0, **holds):
        world = World(pilots, 10_000)
        for pilot in pilots:
            world.fact(pilot, "command", world.command("spacemolt", "mine"), [
                (f"stock:pilot_cargo:{pilot}:{item}", f"revenue:extraction_volume:{item}", f"item:{item}", units, "cash_realized") for item, units in holds.items()])
        if treasury:
            world.fact(None, "command", {}, [("asset:faction_treasury", "equity:opening_balance", "cr", treasury, "starter_capital")], seen=False)
        return world

    def events(self, *kinds):
        return [event for event in read_lines(self.folder / "events.ndjson") if event["kind"] in kinds]

    def trades(self, world):
        self.journal, self.left_out = self.booked(world.tables())
        return sorted((event["kind"], event["at"].get("party") or "", sorted((one["item"], one["units"]) for one in event["data"]["goods"]), sum(int(one["amount"]) for one in event["data"].get("by", [])))
                      for event in self.events("buy", "sell"))

    def notes(self):
        return {one["note"]: int(one["times"]) for one in self.left_out["notes"]}

    def inside(self, world):
        trades, held = self.trades(world), some(world.held)
        self.assertEqual({key: amount for key, amount in held_by_gaiap(self.journal, self.left_out).items() if key in held}, held)
        return trades, [event["data"] for event in self.events("move") if "cash" in event["data"]]

    def test_every_partner_of_one_reading_has_their_own_trade(self):
        for fills, want in (
            ([("sell", "water", 2, 14, "vega"), ("sell", "ore", 3, 5, "kestrel")], [("sell", "kestrel", [("ore", "3")], 1500), ("sell", "vega", [("water", "2")], 2800)]),
            ([("sell", "water", 2, 14, "vega"), ("sell", "water", 1, 15, "kestrel")], [("sell", "kestrel", [("water", "1")], 1500), ("sell", "vega", [("water", "2")], 2800)]),
            ([("sell", "water", 2, 14, "vega"), ("sell", "water", 1, 15, "vega")], [("sell", "vega", [("water", "3")], 4300)]),
        ):
            world = Rules.full(water=5, ore=4)
            self.read(world, "pilot-1", *fills)
            self.assertEqual((self.trades(world), self.notes()), (want, {}))

    def test_messages_that_do_not_explain_what_moved_name_nobody(self):
        fills = ("sell", "water", 2, 14, "vega"), ("sell", "water", 1, 0, "kestrel")
        for moved, ahead in ([("expense:cogs_volume:water", WATER, "item:water", 3, "cash_realized")], []), ([], [{"place": "hold:pilot-1", "lot": None, "unit": "item:water", "amount": "-3"}]):
            world = Rules.full(water=5)
            self.read(world, "pilot-1", *fills, moves=[(PAID, "revenue:market_sale", "cr", 4300, "cash_realized"), *moved])
            self.assertEqual((self.trades(world), self.notes(), self.left_out["booked_before_seen"]), ([("sell", "", [("water", "3")], 4300)], {self.UNCLEAR: 1}, ahead))

    def test_more_goods_than_the_only_message_says_name_nobody(self):
        for side, item, told, moved, party in (
            ("sell", "water", 1, {"water": 1}, "vega"), ("sell", "water", 1, {"water": 3}, ""), ("sell", "water", 1, {"water": 1, "ore": 2}, ""), ("sell", "water", 3, {"water": 1}, "vega"),
            ("buy", "ore", 1, {"ore": 1}, "vega"), ("buy", "ore", 1, {"ore": 3}, ""), ("buy", "ore", 1, {"ore": 1, "steel": 1}, ""),
        ):
            with self.subTest(side=side, told=told, moved=moved):
                world = self.full("pilot-1", water=5, ore=5)
                cash, *_ = self.moves(side, "pilot-1", item, 1, 1000 * told)
                self.read(world, "pilot-1", (side, item, told, 10, "vega"), moves=[cash, *(self.moves(side, "pilot-1", one, units, 1)[1] for one, units in moved.items())])
                self.assertEqual((self.trades(world), self.notes()), (
                    [(side, party, sorted((one, str(units)) for one, units in moved.items()), 1000 * told)], {} if party else {self.UNCLEAR: 1}))

    def test_a_fill_of_the_faction_does_not_explain_what_a_pilot_sold(self):
        world = self.full("pilot-1", water=5)
        told = [*self.told(("sell", "water", 1, 10, "vega")), *self.told(("sell", "water", 2, 10, "vega"), factionOrder=True)]
        world.fact("pilot-1", "observed", {"events": told}, self.moves("sell", "pilot-1", "water", 3, 1000))
        self.assertEqual(self.trades(world), [("sell", "", [("water", "3")], 1000)])
        self.assertIn(self.UNCLEAR, self.notes())

    def test_a_purchase_and_a_sale_in_one_reading_stay_two_trades(self):
        world = self.full("pilot-1", water=5)
        world.fact("pilot-1", "command", world.command("spacemolt_market", "create_buy_order", quantity_listed=2, price_each=5), [
            ("expense:market_purchase", PAID, "cr", 1000, "cash_realized"), (self.BID, "expense:market_purchase", "cr", 1000, "cash_realized")])
        self.read(world, "pilot-1", ("buy", "ore", 2, 5, "kestrel"), ("sell", "water", 1, 14, "vega"), moves=[
            (PAID, "revenue:market_sale", "cr", 1400, "cash_realized"), ("expense:market_purchase", self.BID, "cr", 1000, "cash_realized"),
            (ORE, "revenue:purchase_volume:ore", "item:ore", 2, "cash_realized"), ("expense:cogs_volume:water", WATER, "item:water", 1, "cash_realized")])
        self.assertEqual(self.trades(world), [("buy", "kestrel", [("ore", "2")], 1000), ("sell", "vega", [("water", "1")], 1400)])
        self.assertEqual((classes(self.journal), self.notes()), ({"asset:cash": 10_400, "asset:stock": 1000, "equity:opening": -10_000, "revenue:goods": -1400}, {}))

    def test_the_tax_of_a_purchase_is_not_shared_with_a_sale_beside_it(self):
        for order, foundry, kestrel in ((0, 1, 2), 631, 1053), ((2, 0, 1), 631, 1053), ((1, 2, 0), 632, 1052):
            world = self.full("pilot-1", water=5)
            fills = ("buy", "ore", 1, 10, "kestrel"), ("buy", "ore", 1, 6, "foundry"), ("sell", "water", 1, 14, "vega")
            self.read(world, "pilot-1", *(fills[at] for at in order), moves=[*self.moves("buy", "pilot-1", "ore", 2, 1684), *self.moves("sell", "pilot-1", "water", 1, 1400)])
            self.assertEqual((self.trades(world), self.notes()), (
                [("buy", "foundry", [("ore", "1")], foundry), ("buy", "kestrel", [("ore", "1")], kestrel), ("sell", "vega", [("water", "1")], 1400)], {}))

    def test_two_sellers_stay_unnamed_when_their_messages_do_not_add_up(self):
        for units, paid in (2, 1500), (3, 1600), (3, 1700):
            world = self.full("pilot-1")
            self.read(world, "pilot-1", ("buy", "ore", 1, 10, "kestrel"), ("buy", "ore", 1, 6, "foundry"), moves=self.moves("buy", "pilot-1", "ore", units, paid))
            self.assertEqual((self.trades(world), self.notes()), ([("buy", "", [("ore", str(units))], paid)], {self.UNCLEAR: 1}))

    def test_two_sellers_are_named_though_their_money_was_not_seen(self):
        world = self.full("pilot-1")
        self.read(world, "pilot-1", ("buy", "ore", 1, 10, "kestrel"), ("buy", "ore", 1, 6, "foundry"), moves=[move for move in self.moves("buy", "pilot-1", "ore", 2, 0) if move[3]])
        self.assertEqual((self.trades(world), self.notes()), ([("buy", "foundry", [("ore", "1")], 0), ("buy", "kestrel", [("ore", "1")], 0)], {}))

    def test_the_answer_to_a_trade_names_who_was_on_the_other_side(self):
        for side, item, rows, tax, want in (
            ("sell", "water", [("vega", 2, 14)], 0, [("vega", 2, 2800)]),
            ("sell", "water", [("vega", 2, 14), ("kestrel", 1, 15), ("vega", 1, 14)], 0, [("kestrel", 1, 1500), ("vega", 3, 4200)]),
            ("buy", "steel", [("vega", 2, 5)], 50, [("vega", 2, 1050)]),
            ("buy", "steel", [("vega", 2, 5), ("kestrel", 1, 6)], 81, [("kestrel", 1, 630), ("vega", 2, 1051)]),
            ("buy", "steel", [("Station Market", 2, 5), ("Ramen's v1.0", 1, 6)], 0, [("Ramen.27s.20v1.2E0", 1, 600), ("Station.20Market", 2, 1000)]),
        ):
            world = self.full("pilot-1", water=5)
            self.struck(world, side, "pilot-1", item, *rows, tax=tax)
            self.assertEqual((self.trades(world), self.notes()), ([(side, party, [(item, str(units))], cash) for party, units, cash in want], {}))

    def test_a_price_and_a_question_about_prices_are_no_trade(self):
        world = self.full("pilot-1", water=5)
        world.fact("pilot-1", "command", {**world.command("spacemolt_market", "estimate_purchase", item_id="ore", fills=self.fills(("kestrel", 9, 9))), "events": self.told(("sell", "water", 2, 14, "vega"))},
                   self.moves("sell", "pilot-1", "water", 2, 2800))
        self.assertEqual((self.trades(world), self.notes()), ([("sell", "vega", [("water", "2")], 2800)], {}))

    def test_a_bonus_of_the_reserve_is_support_and_no_price(self):
        for rows, want, support in (
            ([("vega", 2, 14, 1)], [("sell", "vega", [("water", "2")], 2800)], 100),
            ([("vega", 2, 14, 1), ("kestrel", 1, 15)], [("sell", "kestrel", [("water", "1")], 1500), ("sell", "vega", [("water", "2")], 2800)], 100),
            ([("vega", 2, 14, 1), ("kestrel", 1, 15, 2)], [("sell", "kestrel", [("water", "1")], 1500), ("sell", "vega", [("water", "2")], 2800)], 300),
        ):
            world = self.full("pilot-1", water=5)
            self.struck(world, "sell", "pilot-1", "water", *rows)
            self.assertEqual((self.trades(world), self.notes()), (want, {}))
            given = [(move["amount"], move["from"].get("party")) for entry in self.journal for move in entry["moves"] if move["from"]["account"] == "revenue:support"]
            self.assertEqual((given, classes(self.journal)["revenue:goods"]), ([(str(support), "reserve")], -sum(one[3] for one in want)))

    def test_a_bonus_of_the_reserve_is_taken_from_the_money_of_the_sale(self):
        money = [(PAID, "revenue:mission_or_bounty", "cr", 300, "cash_realized"), ("expense:exchange_or_service_fee", "revenue:market_sale", "cr", 50, "cash_realized"), (PAID, "revenue:market_sale", "cr", 2850, "cash_realized")]
        for rows in itertools.permutations(money):
            world = self.full("pilot-1", water=5)
            world.fact("pilot-1", "command", world.command("spacemolt", "sell", item_id="water", quantity_sold=2, total_earned=28, fills=self.fills(("vega", 2, 14, 1))), [
                *rows, ("expense:cogs_volume:water", WATER, "item:water", 2, "cash_realized")])
            self.journal, self.left_out = self.booked(world.tables())
            self.assertEqual((classes(self.journal), self.notes()), (
                {"asset:cash": 13_150, "equity:opening": -10_000, "revenue:goods": -2800, "revenue:support": -100, "revenue:service": -300, "expense:fee": 50}, {}))

    def test_a_sale_that_brought_more_than_its_price_says_so(self):
        for fill, came, noted in (("water", 2, 14), 2900, 1), (("water", 2, 14), 2700, 1), (("water", 2, 14), 2800, 0), (("water", 2, 0), 2800, 0):
            world = self.full("pilot-1", water=5)
            self.read(world, "pilot-1", ("sell", *fill, "vega"), moves=self.moves("sell", "pilot-1", "water", 2, came))
            self.assertEqual((self.trades(world), self.notes()), ([("sell", "vega", [("water", "2")], came)], {self.HIDDEN: 1} if noted else {}))
        for fills, came, noted in ([("vega", 2, 14, 1)], 2850, 1), ([], 2850, 0):
            world = self.full("pilot-1", water=5)
            world.fact("pilot-1", "command", world.command("spacemolt", "sell", item_id="water", quantity_sold=2, fills=self.fills(*fills)), self.moves("sell", "pilot-1", "water", 2, came))
            self.assertEqual((self.trades(world), self.notes()), ([("sell", "vega" if fills else "", [("water", "2")], came)], {self.HIDDEN: 1} if noted else {}))

    def test_a_trade_between_own_pilots_is_one_move_that_keeps_its_price(self):
        for tax, first in itertools.product((0, 140), ("answer", "message")):
            world = self.full("pilot-1", "pilot-2", water=5)
            sides = {"answer": lambda: self.struck(world, "buy", "pilot-2", "water", ("pilot-1", 2, 14), tax=tax), "message": lambda: self.read(world, "pilot-1", ("sell", "water", 2, 14, "pilot-2"))}
            for side in sorted(sides, key=lambda side: side != first):
                sides[side]()
            self.assertEqual((self.inside(world), self.notes()), (([], [{
                "goods": [{"item": "water", "units": "2", "place": "hold:pilot-1"}], "cash": [{"place": "wallet:pilot-2", "amount": "2800", "to": {"place": "wallet:pilot-1"}}],
                "to": {"place": "hold:pilot-2"}}]), {}))
            self.assertEqual(classes(self.journal), {"asset:cash": 20_000 - tax, "equity:opening": -20_000, **({"expense:fee": tax} if tax else {})})
            self.assertEqual(int(super().told()["result"]["net"]), -tax)

    def test_a_fee_inside_the_sale_is_a_cost_of_the_trade_between_own_pilots(self):
        sale = [(PAID, "revenue:market_sale", "cr", 2700, "cash_realized"), ("expense:exchange_or_service_fee", "revenue:market_sale", "cr", 100, "cash_realized")]
        for money in sale, sale[::-1]:
            world = self.full("pilot-1", "pilot-2", water=5)
            self.read(world, "pilot-1", ("sell", "water", 2, 14, "pilot-2"), moves=[*money, ("expense:cogs_volume:water", WATER, "item:water", 2, "cash_realized")])
            self.struck(world, "buy", "pilot-2", "water", ("pilot-1", 2, 14))
            self.assertEqual((self.inside(world), self.notes()), (([], [{
                "goods": [{"item": "water", "units": "2", "place": "hold:pilot-1"}], "cash": [{"place": "wallet:pilot-2", "amount": "2700", "to": {"place": "wallet:pilot-1"}}],
                "to": {"place": "hold:pilot-2"}}]), {}))
            self.assertEqual(classes(self.journal), {"asset:cash": 19_900, "equity:opening": -20_000, "expense:fee": 100})

    def test_two_purchases_are_no_trade_between_the_two_pilots(self):
        world = self.full("pilot-1", "pilot-2")
        self.struck(world, "buy", "pilot-2", "water", ("pilot-1", 2, 14))
        world.fact("pilot-1", "command", world.command("spacemolt", "buy", item_id="water", quantity=2, total_cost=28), self.moves("buy", "pilot-1", "water", 2, 2800))
        self.assertEqual((self.trades(world), self.notes()), ([("buy", "", [("water", "2")], 2800)] * 2, {self.ALONE: 1}))

    def test_each_fill_of_an_own_order_finds_its_own_other_side(self):
        for split in (False, True), (True, False), (True, True):
            world = self.full("pilot-1", "pilot-2", water=5)
            rows = ("pilot-1", 2, 14), ("pilot-1", 1, 15), ("pilot-1", 2, 14)
            for part in [[row] for row in rows] if split[0] else [rows]:
                self.struck(world, "buy", "pilot-2", "water", *part, tax=sum(70 * row[1] for row in part))
            heard = [("sell", "water", units, price, "pilot-2") for _, units, price in rows]
            for part in [[one] for one in heard] if split[1] else [heard]:
                self.read(world, "pilot-1", *part)
            trades, moves = self.inside(world)
            self.assertEqual((trades, sorted((one["goods"][0]["units"], one["cash"][0]["amount"]) for one in moves), self.notes()), ([], [("1", "1500"), ("2", "2800"), ("2", "2800")], {}))
            self.assertEqual(classes(self.journal), {"asset:cash": 20_000 - 350, "equity:opening": -20_000, "expense:fee": 350})

    def test_an_order_of_the_faction_that_an_own_pilot_takes_is_a_move(self):
        for side, other, seer in itertools.product(("sell", "buy"), ("Lantern", "pilot-2", None), ("pilot-1", "pilot-2", "same")):
            world = self.full("pilot-1", "pilot-2", treasury=9000, water=5)
            if side == "sell":
                world.fact("pilot-2", "command", world.command("spacemolt_storage", "deposit"), [(self.STORE, self.WATER["pilot-2"], "item:water", 4, "internal_transfer")])
                world.fact("pilot-2", "command", world.command("spacemolt_faction_commerce", "create_sell_order", quantity_listed=3), [(self.SHELF, self.STORE, "item:water", 3, "internal_transfer")])
                ours, mine = [(self.TILL, "revenue:market_sale", "cr", 2800, "cash_realized"), ("expense:cogs_volume:water", self.SHELF, "item:water", 2, "cash_realized")], "buy"
            else:
                world.fact("pilot-2", "command", world.command("spacemolt_faction_commerce", "create_buy_order", quantity_listed=3, price_each=14), [(self.POT, self.TILL, "cr", 4200, "internal_transfer")])
                ours, mine = [("expense:market_purchase", self.POT, "cr", 2800, "cash_realized"), (self.STORE, "revenue:purchase_volume:water", "item:water", 2, "cash_realized")], "sell"
            message, tax = self.told((side, "water", 2, 14, "pilot-1"), factionOrder=True), 140 if mine == "buy" else 0
            trade = self.moves(mine, "pilot-1", "water", 2, 2800 + tax)
            answer = world.command("spacemolt", mine, item_id="water", fills=self.fills((other, 2, 14)))
            world.fact("pilot-1", "command", {**answer, "events": message if seer == "same" else []}, [*trade, *(ours if seer == "same" else [])])
            if seer != "same":
                world.fact(seer, "observed", {"events": message}, ours)
            trades, moves = self.inside(world)
            goods, purse = {"item": "water", "units": "2"}, {"place": "wallet:pilot-1"}
            self.assertEqual((trades, moves, self.notes()), ([], [
                {"goods": [{**goods, "lot": "asks:aurora:faction"}], "cash": [{**purse, "amount": "2800", "to": {"place": "treasury"}}], "to": {"place": "hold:pilot-1"}} if side == "sell" else
                {"goods": [{**goods, "place": "hold:pilot-1"}], "cash": [{"lot": "bids:faction", "amount": "2800", "to": purse}], "to": {"place": "aurora"}}], {}))
            self.assertEqual({name: amount for name, amount in classes(self.journal).items() if name[:7] in ("revenue", "expense")}, {"expense:fee": tax} if tax else {})
            self.assertEqual({event["at"]["actor"] for event in self.events("move") if "cash" in event["data"]}, {"pilot-1"})

    def test_an_order_of_the_faction_is_no_trade_of_the_pilot_who_saw_it(self):
        world = self.full("pilot-1", ore=5, water=5)
        world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit"), [("stock:lockbox:aurora:ore", ORE, "item:ore", 4, "internal_transfer")])
        world.fact("pilot-1", "command", world.command("spacemolt_faction_commerce", "create_sell_order"), [
            ("stock:faction_market_escrow:aurora:ore", "stock:lockbox:aurora:ore", "item:ore", 4, "internal_transfer")])
        world.fact("pilot-1", "observed", {"events": self.told(("sell", "ore", 3, 5, "kestrel"), factionOrder=True) + self.told(("sell", "water", 2, 14, "vega"))}, [
            *self.moves("sell", "pilot-1", "water", 2, 2800), (self.TILL, "revenue:market_sale", "cr", 1500, "cash_realized"),
            ("expense:cogs_volume:ore", "stock:faction_market_escrow:aurora:ore", "item:ore", 3, "cash_realized")])
        want = [("sell", "kestrel", [("ore", "3")], 1500), ("sell", "vega", [("water", "2")], 2800)]
        self.assertEqual((self.trades(world), self.notes()), (want, {}))
        world.postings = [(known, row) for known, row in world.postings if row["account_id"] not in ("expense:cogs_volume:water", self.WATER["pilot-1"]) or row["event_id"] != "postgres:5"]
        world.sights[-1][1]["cargo_json"]["water"] = "3"
        self.assertEqual((self.trades(world), self.notes()), (want, {}))
        self.assertEqual([(one["place"], one["unit"], one["amount"]) for one in self.left_out["booked_before_seen"]], [("hold:pilot-1", "item:water", "-2")])

    def test_what_was_filled_at_once_stands_in_the_fills_when_nothing_else_says_it(self):
        world = self.full("pilot-1", water=5, ore=5)
        world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order", item_id="water", fills=self.fills(("vega", 2, 14))), [
            (self.PAID["pilot-1"], "revenue:market_sale", "cr", 2800, "cash_realized"), ("expense:cogs_volume:water", self.WATER["pilot-1"], "item:water", 5, "cash_realized")])
        self.assertEqual((self.trades(world), self.notes()), ([("sell", "vega", [("water", "2")], 2800)], {}))
        self.assertEqual(held_by_gaiap(self.journal, {"booked_before_seen": []})["item:water", "asks:aurora:pilot-1"], 3)

    def test_the_other_side_is_the_one_that_was_named_or_else_the_nearest(self):
        for named, want in ("pilot-3", "postgres:9/give/postgres:10"), (None, "postgres:9/give/postgres:10"), ("pilot-1", "postgres:8/give/postgres:10"):
            world = self.full("pilot-1", "pilot-2", "pilot-3", water=5)
            world.fact("pilot-1", "observed", {}, [])
            for seller in ("pilot-1", "pilot-3"):
                self.read(world, seller, ("sell", "water", 2, 14, "pilot-2"))
            self.struck(world, "buy", "pilot-2", "water", (named, 2, 14))
            trades = self.trades(world)
            self.assertEqual(([event["id"] for event in self.events("move")], trades, self.notes()), ([want], [("sell", "", [("water", "2")], 2800)], {self.ALONE: 1}))

    def test_a_sale_goes_to_the_purchase_that_names_it_or_else_to_the_nearest(self):
        for names, taken in (("pilot-1", None), 0), ((None, "pilot-1"), 1), ((None, None), 1):
            world = self.full("pilot-1", "pilot-2", water=5)
            buys = [self.struck(world, "buy", "pilot-2", "water", (names[0], 2, 14))]
            world.at += 5000
            sale = self.read(world, "pilot-1", ("sell", "water", 2, 14, "pilot-2"))
            buys.append(self.struck(world, "buy", "pilot-2", "water", (names[1], 2, 14)))
            self.assertEqual((self.trades(world), [event["id"] for event in self.events("move")]), ([("buy", "", [("water", "2")], 2800)], [f"{sale}/give/{buys[taken]}"]), names)

    def test_one_side_of_an_own_trade_stands_alone_and_is_listed(self):
        for sell in ("pilot-2", 3, 14), ("pilot-3", 2, 14), ("pilot-2", 2, 15), None:
            world = self.full("pilot-1", "pilot-2", "pilot-3", water=5)
            self.struck(world, "buy", "pilot-2", "water", ("pilot-1", 2, 14))
            if sell:
                self.read(world, "pilot-1", ("sell", "water", *sell[1:], sell[0]))
            want = [("buy", "", [("water", "2")], 2800)] + ([("sell", "", [("water", str(sell[1]))], 100 * sell[1] * sell[2])] if sell else [])
            self.assertEqual((self.trades(world), self.notes()), (want, {self.ALONE: len(want)}))

    def test_a_sale_inside_the_group_whose_money_was_not_seen_is_not_joined(self):
        world = self.full("pilot-1", "pilot-2", water=5)
        self.struck(world, "buy", "pilot-2", "water", ("pilot-1", 2, 14))
        self.read(world, "pilot-1", ("sell", "water", 2, 14, "pilot-2"), moves=[("expense:cogs_volume:water", WATER, "item:water", 2, "cash_realized")])
        self.assertNotIn("expense:fee", classes(self.booked(world.tables())[0]))

    def test_what_a_new_order_trades_at_once_has_a_partner_too(self):
        world = self.full("pilot-1", water=5)
        world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order", item_id="water", quantity_filled=2, quantity_listed=3, fills=self.fills(("vega", 2, 14))), [
            (PAID, "revenue:market_sale", "cr", 2800, "cash_realized"), ("expense:cogs_volume:water", WATER, "item:water", 5, "cash_realized")])
        world.fact("pilot-1", "command", world.command(
            "spacemolt_market", "create_buy_order", item_id="ore", quantity_filled=2, quantity_listed=3, remaining_escrowed=15.75, listing_fee=0.2, fills=self.fills(("kestrel", 2, 5))), [
                ("expense:market_purchase", PAID, "cr", 2645, "cash_realized"), (ORE, "revenue:purchase_volume:ore", "item:ore", 2, "cash_realized")])
        self.assertEqual((self.trades(world), self.notes()), ([("buy", "kestrel", [("ore", "2")], 1050), ("sell", "vega", [("water", "2")], 2800)], {}))
        self.assertEqual(classes(self.journal), {
            "asset:cash": 10_155, "asset:restricted": 1575, "asset:stock": 1050, "equity:opening": -10_000, "revenue:goods": -2800, "expense:fee": 20})
        cells = held_by_gaiap(self.journal, {"booked_before_seen": []})
        self.assertEqual((cells["item:water", "asks:aurora:pilot-1"], cells["cr", "bids:pilot-1"]), (3, 1575))
        self.assertEqual({entry["at"]["lot"]: entry["at"].get("party") for entry in self.journal if entry["kind"] == "begin"}, {"asks:aurora:pilot-1": None, "bids:pilot-1": None})

    def test_a_new_order_that_meets_an_own_one_is_a_move_too(self):
        world = self.full("pilot-1", "pilot-2", water=5)
        world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order", item_id="water", quantity_filled=2, quantity_listed=3, fills=self.fills(("pilot-2", 2, 14))), [
            (PAID, "revenue:market_sale", "cr", 2800, "cash_realized"), ("expense:cogs_volume:water", WATER, "item:water", 5, "cash_realized")])
        self.read(world, "pilot-2", ("buy", "water", 2, 14, "pilot-1"), moves=self.moves("buy", "pilot-2", "water", 2, 2800))
        self.assertEqual((self.trades(world), self.notes(), classes(self.journal)), ([], {}, {"asset:cash": 20_000, "equity:opening": -20_000}))

    def test_many_orders_in_one_answer_keep_apart_what_each_item_traded(self):
        world = self.full("pilot-1", water=5, ore=9)
        rows = [{"item_id": "ore", "quantity_filled": 4, "quantity_listed": 5, "fills": self.fills(("kestrel", 4, 5))}, {"item_id": "water", "quantity_filled": 1, "quantity_listed": 4, "fills": self.fills(("vega", 1, 14))},
                {"success": False, "error": "no such item"}]
        world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order", results=rows), [
            (PAID, "revenue:market_sale", "cr", 3400, "cash_realized"), ("expense:cogs_volume:ore", ORE, "item:ore", 9, "cash_realized"), ("expense:cogs_volume:water", WATER, "item:water", 5, "cash_realized")])
        self.assertEqual((self.trades(world), self.notes()), ([("sell", "kestrel", [("ore", "4")], 2000), ("sell", "vega", [("water", "1")], 1400)], {}))
        cells = held_by_gaiap(self.journal, {"booked_before_seen": []})
        self.assertEqual((cells["item:ore", "asks:aurora:pilot-1"], cells["item:water", "asks:aurora:pilot-1"]), (5, 4))

    def test_a_gift_without_a_name_is_not_from_the_one_we_sold_to(self):
        world = self.full("pilot-1", water=5)
        world.fact("pilot-1", "observed", {"events": [*self.told(("sell", "water", 2, 14, "vega")), {"name": "gift_received", "detail": {}}]}, [
            *self.moves("sell", "pilot-1", "water", 2, 2800), (ORE, "stock:gift_transit:aurora:ore", "item:ore", 3, "internal_transfer")])
        self.assertEqual((self.trades(world), [event["data"]["how"] for event in self.events("gap")]), ([("sell", "vega", [("water", "2")], 2800)], ["found"]))


class Orders(Books):
    @staticmethod
    def given(tables, status, ended, *made, **more):
        ends = {f"{name}_at_ms": str(START + ended) if status == name else None for name in ("ended", "withdrawn")}
        tables["orders"] = [{"order_id": "lantern-water", "parent_order_id": None, "title": "Water", "kind": "upkeep", "status": status, "budget_cr_scaled": "60000", **ends, **more}]
        tables["order_revisions"] = [
            {"order_revision_id": f"revision-{number}", "order_id": "lantern-water", "revision_num": str(number), "status": state, "created_by": "lantern-leader",
             "created_at_ms": str(START + created), "activated_at_ms": None if active is None else str(START + active)}
            for number, (state, created, active) in enumerate(made, 1)]
        return tables

    def purpose(self, *order, **more):
        purpose, = convert([self.given(World(["pilot-1"], 5000).tables(), *order, **more)], "lantern")[1]["purposes"]
        return purpose

    def test_an_order_is_active_from_its_first_decision_until_it_ended(self):
        for status, ended, made, want in (
            ("ended", 900, (("retired", 4, 5), ("incumbent", 6, 6), ("draft", 8, None)), ((5, "active", 1), (6, "active", 2), (900, "closed", 2))),
            ("withdrawn", 5, (("incumbent", 4, 5),), ((5, "closed", 1),)),
            ("withdrawn", 900, (("draft", 5, None),), ((900, "closed", 1),)),
            ("draft", None, (("draft", 5, None), ("draft", 7, None)), ((5, "paused", 1), (7, "paused", 2))),
            ("active", None, (("retired", 5, None), ("incumbent", 5, 5), ("draft", 9, None)), ((5, "active", 2),)),
            ("active", None, (("retired", 1, 2), ("incumbent", 5, 8)), ((2, "active", 1), (8, "active", 2))),
            ("ended", 900, (), ()),
        ):
            self.assertEqual(self.purpose(status, ended, *made)["revisions"], [
                {"revision": number, "effectiveMs": str(START + at), "admittedMs": str(START + at), "status": state, "officer": "lantern-leader",
                 "authority": f"revision-{revision}", "ceiling": "60000"} for number, (at, state, revision) in enumerate(want, 1)], (status, made))

    def test_an_order_has_a_name_an_aim_and_only_a_parent_that_is_listed(self):
        plain = {"id": "lantern-water", "parent": None, "title": "Water", "level": "standing", "aim": "support", "goals": [], "revisions": []}
        for more, want in ({}, {}), ({"title": ""}, {"title": "lantern-water"}), ({"parent_order_id": "gone"}, {}), ({"kind": "revenue"}, {"level": "order", "aim": "earn"}):
            self.assertEqual(self.purpose("active", None, **more), plain | want)
        tables = self.given(World(["pilot-1"], 5000).tables(), "active", None, parent_order_id="lantern")
        tables["orders"].append({**tables["orders"][0], "order_id": "lantern", "parent_order_id": None})
        self.assertEqual([(one["id"], one["parent"]) for one in convert([tables], "lantern")[1]["purposes"]], [("lantern", None), ("lantern-water", "lantern")])

    def test_only_what_was_spent_after_the_end_of_an_order_is_out_of_order(self):
        for ended, wrong in (HOUR, False), (1500, True):
            world = World(["pilot-1"], 5000)
            world.fact("pilot-1", "command", world.command("spacemolt", "repair"), [("expense:hull_repair", PAID, "cr", 700, "cash_realized")])
            tables = self.given(world.tables(), "ended", ended, ("incumbent", 0, 0))
            for row in (*tables["postings"], *tables["events"]):
                row["order_id"] = "lantern-water"
            self.booked(tables)
            flows = json.loads(needs(self, "flows", self.folder / "journal.ndjson", self.folder / "policy.json"))
            self.assertEqual("after-close" in {one["kind"] for one in flows["findings"]}, wrong)

    def test_the_books_belong_to_the_epoch_in_which_they_begin(self):
        tables = World(["pilot-1"], 5000).tables()
        tables["game_epochs"] = [{"epoch_id": name, "started_at_ms": str(START + at)} for name, at in (("next", 1), ("now", 0), ("before", -HOUR))]
        self.assertEqual({event["epoch"] for event in convert([tables], "lantern")[0]}, {"now"})


class Offers(Small):
    TAUGHT = 79, 157, 227, 370, 530, 710, 1967, 2318
    POT, TILL, SPENT = "asset:escrow:faction", "asset:treasury_clearing", "expense:market_purchase"
    UNSPLIT = "an offer was placed or raised, and nothing says which part of the money is tax, so all of it counts as price"

    def bid(self, world, shown=True, pilot="pilot-1", units=9, tax=400, **more):
        worth, purse = 1000 * units, f"asset:pilot_wallet:{pilot}"
        world.fact(pilot, "command", world.command("spacemolt_market", "create_buy_order", item_id="ore", quantity=units, price_each=10, quantity_listed=units, remaining_escrowed=(worth + tax) / 100, **more), [
            (self.SPENT, purse, "cr", worth + tax, "cash_realized"), *([(f"asset:escrow:pilot:{pilot}", self.SPENT, "cr", worth, "cash_realized")] if shown else [])])

    def taken(self, world, units, pilot="pilot-1", party="vega", price=10, **more):
        world.fact(pilot, "observed", {"events": Fills.told(("buy", "ore", units, price, party), **more)}, [
            (self.SPENT, f"asset:escrow:pilot:{pilot}", "cr", 100 * price * units, "cash_realized"), (f"stock:pilot_storage:{pilot}:aurora:ore", "revenue:purchase_volume:ore", "item:ore", units, "cash_realized")])

    def back(self, world, amount, worth, shown=True, **more):
        world.fact("pilot-1", "command", world.command("spacemolt_market", "cancel_order", returned_credits=amount / 100, **more), [
            (PAID, "revenue:market_sale", "cr", amount, "cash_realized"), *([("revenue:market_sale", Fills.BID, "cr", worth, "cash_realized")] if shown else [])])

    @staticmethod
    def shows(world, amount):
        ends = (Fills.BID, "equity:unattributed") if amount > 0 else ("equity:unattributed", Fills.BID)
        world.fact("pilot-1", "observed", {}, [(*ends, "cr", abs(amount), "audit_adjustment")])

    def stands(self, world, cash, waits, cost, hidden, **more):
        self.assertEqual(self.ends(world), some({"asset:cash": cash, "asset:restricted": waits, "asset:stock": cost, "equity:opening": -50_000, **more}))
        self.assertEqual((self.early(), self.noted()), ({("bids:pilot-1", "cr"): hidden} if hidden else {}, {}))

    def test_the_tax_of_an_offer_waits_with_it_and_each_fill_takes_its_share(self):
        for shown in True, False:
            world = World(["pilot-1"], 50_000)
            self.bid(world, shown)
            self.stands(world, 40_600, 9400, 0, 400 if shown else 9400)
            if not shown:
                self.shows(world, 9000)
            self.taken(world, 4)
            self.stands(world, 40_600, 5222, 4178, 222)
            half = copy.deepcopy(world)
            self.taken(world, 5)
            self.stands(world, 40_600, 0, 9400, 0)
            for told in True, False:
                rest = copy.deepcopy(half)
                self.back(rest, 5222, 5000, told)
                if not told:
                    self.stands(rest, 45_822, 0, 4178, -5000)
                    self.shows(rest, -5000)
                self.stands(rest, 45_822, 0, 4178, 0)

    def test_a_tax_that_does_not_divide_evenly_goes_to_each_fill_by_running_totals(self):
        for tax, takes in (1, (0, 1, 0, 0)), (5, (1, 2, 1, 1)), (3, (1, 1, 0, 1)):
            world, taken = World(["pilot-1"], 50_000), 0
            self.bid(world, units=4, tax=tax)
            for number, part in enumerate(takes, 1):
                self.taken(world, 1)
                taken += part
                self.stands(world, 46_000 - tax, 4000 - 1000 * number + tax - taken, 1000 * number + taken, tax - taken)

    def test_a_fill_takes_the_tax_of_its_own_offer_or_else_of_the_oldest(self):
        for units, named, tax in (4, {}, 178), (4, {"orderId": "order-1"}, 178), (4, {"orderId": "order-2"}, 89), (13, {}, 489), (18, {}, 600), (4, None, 178), (2, 4, 89):
            world = World(["pilot-1"], 50_000)
            self.bid(world, order_id="order-1")
            self.bid(world, tax=200, order_id="order-2")
            self.stands(world, 31_400, 18_600, 0, 600)
            told = Fills.told(("buy", "ore", named if isinstance(named, int) else units, 10, "vega"), **(named if isinstance(named, dict) else {})) if named is not None else []
            world.fact("pilot-1", "observed", {"events": told}, [(self.SPENT, Fills.BID, "cr", 1000 * units, "cash_realized"), (ORE, "revenue:purchase_volume:ore", "item:ore", units, "cash_realized")])
            cost = 1000 * units + tax
            self.stands(world, 31_400, 18_600 - cost, cost, 600 - tax)

    def test_two_sellers_who_fill_two_offers_in_one_reading_pay_the_tax_of_their_own(self):
        for sellers, want in (("kestrel", "foundry"), [("foundry", 4089), ("kestrel", 4178)]), (("vega", "vega"), [("vega", 4178 + 4089)]):
            world = World(["pilot-1"], 50_000)
            self.bid(world, order_id="order-1")
            self.bid(world, tax=200, order_id="order-2")
            told = [one for seller, order in zip(sellers, ("order-1", "order-2")) for one in Fills.told(("buy", "ore", 4, 10, seller), orderId=order)]
            world.fact("pilot-1", "observed", {"events": told}, [
                (self.SPENT, Fills.BID, "cr", 8000, "cash_realized"), (ORE, "revenue:purchase_volume:ore", "item:ore", 8, "cash_realized")])
            self.stands(world, 31_400, 18_600 - 8267, 8267, 600 - 267)
            bought = [(event["at"]["party"], sum(int(one["amount"]) for one in event["data"]["by"])) for event in read_lines(self.folder / "events.ndjson") if event["kind"] == "buy"]
            self.assertEqual(sorted(bought), want)

    def test_calling_off_an_offer_gives_back_its_own_tax_or_else_that_of_the_oldest(self):
        for args, details, tax in (
            ({"order_id": "order-2"}, {"returned_credits": 92}, 200), ({}, {"returned_credits": 92, "order_id": "order-2"}, 200), ({"order_id": "order-1"}, {"returned_credits": 92, "order_id": "order-2"}, 200),
            ({}, {"results": [{"returned_credits": 92, "order_id": "order-2"}, {"returned_credits": None, "order_id": "order-1"}]}, 200), ({"order_id": "order-1"}, {"returned_credits": 94}, 400), ({}, {"returned_credits": 94}, 400),
        ):
            world = World(["pilot-1"], 50_000)
            self.bid(world, order_id="order-1")
            self.bid(world, tax=200, order_id="order-2")
            world.fact("pilot-1", "command", {**world.command("spacemolt_market", "cancel_order", **details), "args": args}, [
                (PAID, "revenue:market_sale", "cr", 9000 + tax, "cash_realized"), ("revenue:market_sale", Fills.BID, "cr", 9000, "cash_realized")])
            self.stands(world, 40_400 + tax, 9600 - tax, 0, 600 - tax)
            self.taken(world, 4)
            share = {200: 178, 400: 89}[tax]
            self.stands(world, 40_400 + tax, 5600 - tax - share, 4000 + share, 600 - tax - share)

    def test_an_answer_without_numbers_leaves_the_tax_of_an_offer_to_what_was_seen(self):
        for known, (name, tax) in itertools.product(({}, {"quantity_listed": 9, "price_each": 10}), (("order-1", 400), ("order-2", 200))):
            one = World(["pilot-1"], 50_000)
            one.fact("pilot-1", "command", one.command("spacemolt_market", "create_buy_order", order_id="order-1", **known), [
                (self.SPENT, PAID, "cr", 9400, "cash_realized"), (Fills.BID, self.SPENT, "cr", 9000, "cash_realized")])
            self.bid(one, tax=200, order_id="order-2")
            self.stands(one, 31_400, 18_600, 0, 600)
            one.fact("pilot-1", "command", one.command("spacemolt_market", "cancel_order", order_id=name), [
                (PAID, "revenue:market_sale", "cr", 9000 + tax, "cash_realized"), ("revenue:market_sale", Fills.BID, "cr", 9000, "cash_realized")])
            self.taken(one, 4)
            share = {200: 178, 400: 89}[tax]
            self.stands(one, 40_400 + tax, 5600 - tax - share, 4000 + share, 600 - tax - share)

    def test_offers_that_are_called_off_together_leave_the_tax_of_the_others(self):
        world = World(["pilot-1"], 50_000)
        for number, tax in (1, 400), (2, 200), (3, 100):
            self.bid(world, tax=tax, order_id=f"order-{number}")
        gone = [{"order_id": "order-1", "returned_credits": 94}, {"order_id": "order-2", "returned_credits": 92}]
        world.fact("pilot-1", "command", world.command("spacemolt_market", "cancel_order", results=gone), [
            (PAID, "revenue:market_sale", "cr", 18_600, "cash_realized"), ("revenue:market_sale", Fills.BID, "cr", 18_000, "cash_realized")])
        self.stands(world, 40_900, 9100, 0, 100)
        self.taken(world, 4)
        self.stands(world, 40_900, 9100 - 4044, 4044, 56)

    def test_an_offer_waits_with_no_more_than_what_was_paid_for_it(self):
        for paid, offers, share in (5000, [(9, 94)], 0), (9200, [(9, 94)], 89), (9300, [(9, 94), (9, 92)], 133), (18_500, [(9, 94), (9, 92)], 178):
            world = World(["pilot-1"], 50_000)
            results = [{"order_id": f"order-{at}", "quantity_listed": units, "price_each": 10, "remaining_escrowed": waits} for at, (units, waits) in enumerate(offers, 1)]
            world.fact("pilot-1", "command", world.command("spacemolt_market", "create_buy_order", item_id="ore", results=results), [(self.SPENT, PAID, "cr", paid, "cash_realized"), (Fills.BID, self.SPENT, "cr", paid, "cash_realized")])
            self.taken(world, 4, orderId="order-1")
            self.stands(world, 50_000 - paid, paid - 4000 - share, 4000 + share, -share)

    def test_an_offer_that_is_called_off_gives_back_only_what_it_held(self):
        gone = [(PAID, "revenue:market_sale", "cr", 9400, "cash_realized"), ("revenue:market_sale", Fills.BID, "cr", 9000, "cash_realized")]
        world = World(["pilot-1"], 50_000)
        self.bought(world, "ore", 6, 100)
        self.bid(world)
        world.fact("pilot-1", "command", world.command("spacemolt_market", "cancel_order", returned_credits=94), [*gone, ("stock:pilot_storage:pilot-1:aurora:ore", ORE, "item:ore", 5, "internal_transfer")])
        self.stands(world, 49_400, 0, 600, 0)
        world = World(["pilot-1"], 50_000)
        world.fact("pilot-1", "command", {}, [(Fills.BID, "equity:opening_balance", "cr", 5000, "starter_capital")])
        world.fact("pilot-1", "command", world.command("spacemolt_market", "cancel_order", returned_credits=94), gone)
        self.stands(world, 59_400, 0, 0, 0, **{"equity:opening": -55_000, "equity:unidentified": -4400})
        self.assertEqual(disagreed(self.journal), {})

    def test_a_sale_in_the_same_reading_takes_nothing_from_the_tax_of_an_offer(self):
        world = World(["pilot-1"], 50_000)
        self.bought(world, "water", 5, 400)
        self.bid(world, order_id="order-1")
        self.bid(world, tax=200, order_id="order-2")
        world.fact("pilot-1", "observed", {"events": [*Fills.told(("sell", "water", 1, 14, "vega"), orderId="ask-1"), *Fills.told(("buy", "ore", 4, 10, "kestrel"), orderId="order-2")]}, [
            (self.SPENT, Fills.BID, "cr", 4000, "cash_realized"), (ORE, "revenue:purchase_volume:ore", "item:ore", 4, "cash_realized"),
            (PAID, "revenue:market_sale", "cr", 1400, "cash_realized"), ("expense:cogs_volume:water", WATER, "item:water", 1, "cash_realized")])
        self.stands(world, 30_800, 14_511, 1600 + 4089, 511, **{"revenue:goods": -1400, "expense:goods": 400})

    def test_an_offer_that_is_partly_filled_at_once_pays_tax_on_that_part_only(self):
        for shown in True, False:
            world = World(["pilot-1"], 50_000)
            world.fact("pilot-1", "command", world.command(
                "spacemolt_market", "create_buy_order", item_id="ore", quantity=9, price_each=10, quantity_filled=4, quantity_listed=5, total_spent=33.42, remaining_escrowed=52.22), [
                    (self.SPENT, PAID, "cr", 8564, "cash_realized"), (ORE, "revenue:purchase_volume:ore", "item:ore", 4, "cash_realized"),
                    *([(Fills.BID, self.SPENT, "cr", 5000, "cash_realized")] if shown else [])])
            self.stands(world, 41_436, 5222, 3342, 222 if shown else 5222)

    def change(self, world, moved, escrow, fee=0, shown=True, **more):
        fees, up = "expense:exchange_or_service_fee", moved > 0
        money = [(self.SPENT, PAID, moved + fee)] if up else [(PAID, self.SPENT, -moved - fee), (fees, self.SPENT, fee)]
        rest = [(Fills.BID, self.SPENT, escrow), (fees, self.SPENT, fee)] if up else [(self.SPENT, Fills.BID, -escrow)]
        world.fact("pilot-1", "command", world.command("spacemolt_market", "modify_order", **more, **({"listing_fee": fee / 100} if fee else {})), [
            (*ends, "cr", amount, "cash_realized") for *ends, amount in money + rest * shown if amount])
        if escrow and not shown:
            self.shows(world, escrow)

    def test_a_changed_offer_takes_and_gives_back_its_tax(self):
        for tax, price, moved, hidden, share in (400, 11, 940, 440, 196), (400, 9, -940, 360, 160), (409, 9, -941, 368, 164):
            for fee, shown in itertools.product((0, 100), (True, False)):
                world, cash, paid = World(["pilot-1"], 50_000), 41_000 - tax - moved - fee, {"expense:fee": fee} if fee else {}
                self.bid(world, tax=tax)
                self.change(world, moved, 900 * (price - 10), fee, shown, old_price=10, new_price=price)
                self.stands(world, cash, 900 * price + hidden, 0, hidden, **paid)
                self.taken(world, 4, price=price)
                self.stands(world, cash, 500 * price + hidden - share, 400 * price + share, hidden - share, **paid)
                self.taken(world, 5, price=price)
                self.stands(world, cash, 0, 900 * price + hidden, 0, **paid)

    def test_offers_that_are_changed_together_each_keep_their_own_tax(self):
        for prices, moved, hidden, fills in (
            ((12, 9), 960, 660, ((2, 4, 80), (1, 4, 213), (2, 5, 100), (1, 5, 267))),
            ((9, 11), -20, 580, ((2, 4, 98), (1, 4, 160), (2, 5, 122), (1, 5, 200))),
        ):
            for shown in True, False:
                world, cost = World(["pilot-1"], 50_000), 0
                self.bid(world, order_id="order-1")
                self.bid(world, tax=200, order_id="order-2")
                rows = [{"order_id": f"order-{number}", "old_price": 10, "new_price": price} for number, price in enumerate(prices, 1)]
                self.change(world, moved, 900 * (sum(prices) - 20), 0, shown, results=[*rows, {"order_id": "order-3", "success": False, "error": "gone"}])
                waits, tax_left = 900 * sum(prices) + hidden, hidden
                self.stands(world, 31_400 - moved, waits, 0, hidden)
                for number, units, tax in fills:
                    self.taken(world, units, price=prices[number - 1], orderId=f"order-{number}")
                    worth = 100 * units * prices[number - 1]
                    waits, cost, tax_left = waits - worth - tax, cost + worth + tax, tax_left - tax
                    self.stands(world, 31_400 - moved, waits, cost, tax_left)

    def test_an_offer_that_does_not_say_what_was_listed_lists_what_was_not_bought(self):
        for told, tax, noted in (
            ({"quantity": 9, "price_each": 10}, 400, 0), ({"quantity": 12, "quantity_filled": 3, "price_each": 10}, 400, 0),
            ({"quantity": 9}, 0, 1), ({"price_each": 10}, 0, 1)):
            world = World(["pilot-1"], 50_000)
            filled = 1000 * (told.get("quantity_filled") or 0)
            world.fact("pilot-1", "command", world.command("spacemolt_market", "create_buy_order", order_id="order-1", item_id="ore", **told), [
                (self.SPENT, PAID, "cr", 9400 + filled, "cash_realized"), *([(ORE, "revenue:purchase_volume:ore", "item:ore", filled // 1000, "cash_realized")] if filled else [])])
            self.assertEqual((self.ends(world), len(self.noted())), (some({"asset:cash": 40_600 - filled, "asset:restricted": 9000 if filled else 9400, "asset:stock": filled + 400 if filled else 0, "equity:opening": -50_000}), noted), told)
            if not filled:
                self.taken(world, 4)
                share = 178 if tax else 0
                self.assertEqual((self.ends(world)["asset:stock"]), 4000 + share)

    def test_the_two_prices_of_a_changed_offer_must_explain_the_money(self):
        for moved, shown, prices, left in (
            (2089, False, True, 0), (2488, False, True, 0), (2489, False, True, 495), (2089, False, False, 90), (2089, True, False, 0), (2489, True, True, 0)):
            world = World(["pilot-1"], 50_000)
            self.bid(world, units=1, tax=44)
            self.change(world, moved, 2000, 0, shown, **({"old_price": 10, "new_price": 30} if prices else {}))
            self.taken(world, 1, price=30)
            self.assertEqual(self.ends(world), some({"asset:cash": 48_956 - moved, "asset:restricted": left, "asset:stock": 1044 + moved - left, "equity:opening": -50_000}), (moved, shown))
            self.assertEqual((self.early(), self.noted()), ({("bids:pilot-1", "cr"): left} if left else {}, {self.UNSPLIT: 1} if left else {}))

    def test_an_offer_from_before_the_books_that_is_raised_says_so(self):
        for shown in True, False:
            world = World(["pilot-1"], 50_000)
            world.fact("pilot-1", "command", {}, [(Fills.BID, "equity:opening_balance", "cr", 9000, "starter_capital")])
            self.change(world, 940, 900, 0, shown, order_id="order-1", old_price=10, new_price=11)
            self.assertEqual(self.ends(world), {"asset:cash": 49_060, "asset:restricted": 9940, "equity:opening": -59_000})
            self.assertEqual((self.early(), len(self.noted())), ({("bids:pilot-1", "cr"): 40}, 0 if shown else 1))

    def test_the_faction_pays_the_tax_of_its_offers_too(self):
        world = World([])
        world.fact(None, "command", {}, [("asset:faction_treasury", "equity:opening_balance", "cr", 50_000, "starter_capital")], seen=False)
        world.fact("pilot-1", "command", world.command("spacemolt_faction_commerce", "create_buy_order", item_id="ore", quantity=9, price_each=10, quantity_listed=9, total_escrowed=94, remaining_escrowed=94), [
            (self.POT, self.TILL, "cr", 9400, "internal_transfer")], seen=False)
        self.assertEqual((self.ends(world), self.early()), ({"asset:cash": 40_600, "asset:restricted": 9400, "equity:opening": -50_000}, {}))
        world.fact("pilot-1", "observed", {"events": Fills.told(("buy", "ore", 4, 10, "vega"), factionOrder=True)}, [
            (self.SPENT, self.POT, "cr", 4000, "cash_realized"), ("stock:lockbox:aurora:ore", "revenue:purchase_volume:ore", "item:ore", 4, "cash_realized")], seen=False)
        self.assertEqual((self.ends(world), self.early()), ({"asset:cash": 40_600, "asset:restricted": 5222, "asset:stock": 4178, "equity:opening": -50_000}, {("bids:faction", "cr"): -178}))
        world.fact("pilot-1", "command", world.command("spacemolt_market", "cancel_order", faction_order=True, returned_credits=52.22), [(self.TILL, self.POT, "cr", 5222, "internal_transfer")], seen=False)
        self.assertEqual((self.ends(world), self.early()), ({"asset:cash": 45_822, "asset:stock": 4178, "equity:opening": -50_000}, {("bids:faction", "cr"): -178}))
        world.fact(None, "command", {}, [(self.POT, "equity:unattributed", "cr", 300, "audit_adjustment")], seen=False)
        self.assertEqual(self.ends(world), {"asset:cash": 45_822, "asset:restricted": 300, "asset:stock": 4178, "equity:opening": -50_000, "equity:unidentified": -300})

    def test_tax_on_a_trade_between_own_pilots_is_a_cost(self):
        for asked, told in ({}, {}), ({"order_id": "order-1"}, {"orderId": "order-1"}):
            world = World(["pilot-1", "pilot-2"], 25_000)
            self.bought(world, "ore", 4, 200)
            self.bid(world, pilot="pilot-2", **asked)
            world.fact("pilot-1", "command", world.command("spacemolt", "sell", item_id="ore", quantity_sold=4, total_earned=40, fills=Fills.fills(("pilot-2", 4, 10))), [
                (PAID, "revenue:market_sale", "cr", 4000, "cash_realized"), ("expense:cogs_volume:ore", ORE, "item:ore", 4, "cash_realized")])
            self.taken(world, 4, "pilot-2", "pilot-1", **told)
            self.assertEqual(self.ends(world), {"asset:cash": 50_000 - 800 - 9400 + 4000, "asset:restricted": 5222, "asset:stock": 800, "expense:fee": 178, "equity:opening": -50_000})
            self.assertEqual((self.held(), self.early(), self.noted()), ({"ore locker:aurora": 4}, {("bids:pilot-2", "cr"): 222}, {}))
            world.fact("pilot-2", "command", world.command("spacemolt_market", "cancel_order", returned_credits=60), [
                ("asset:pilot_wallet:pilot-2", "revenue:market_sale", "cr", 6000, "cash_realized"), ("revenue:market_sale", "asset:escrow:pilot:pilot-2", "cr", 5000, "cash_realized")])
            self.assertEqual(self.ends(world), {"asset:cash": 50_000 - 800 - 178 + 6000 - 5222, "asset:stock": 800, "expense:fee": 178, "equity:opening": -50_000, "equity:unidentified": 5222 - 6000})

    def test_what_a_trade_left_over_and_offered_by_itself_is_set_aside(self):
        for shown in True, False:
            world = World(["pilot-1"], 50_000)
            world.fact("pilot-1", "command", world.command("spacemolt", "buy", item_id="ore", quantity=4, total_cost=56, auto_listed={"quantity": 9, "price_each": 10, "escrow": 94, "listing_fee": 1}), [
                (self.SPENT, PAID, "cr", 15_100, "cash_realized"), (ORE, "revenue:purchase_volume:ore", "item:ore", 4, "cash_realized"), *([(Fills.BID, self.SPENT, "cr", 9000, "cash_realized")] if shown else [])])
            self.stands(world, 34_900, 9400, 5600, 400 if shown else 9400, **{"expense:fee": 100})
            world.fact("pilot-1", "command", world.command("spacemolt", "sell", item_id="ore", quantity_sold=1, total_earned=20, auto_listed={"quantity": 3, "price_each": 20}), [
                (PAID, "revenue:market_sale", "cr", 2000, "cash_realized"), ("expense:cogs_volume:ore", ORE, "item:ore", 4, "cash_realized"),
                *([("stock:market_escrow:pilot-1:aurora:ore", "expense:cogs_volume:ore", "item:ore", 3, "cash_realized")] if shown else [])])
            self.assertEqual(self.ends(world), {"asset:cash": 36_900, "asset:restricted": 9400, "asset:stock": 4200, "expense:fee": 100, "expense:goods": 1400, "revenue:goods": -2000, "equity:opening": -50_000})
            self.assertEqual(self.held(), {"ore asks:aurora:pilot-1": 3})

    def test_random_offers_lose_no_centi_however_late_their_answers_come(self):
        for seed in *range(60), *self.TAUGHT:
            with self.subTest(seed=seed):
                shop = Shop(seed)
                self.assertEqual(self.ends(shop), some({
                    "asset:cash": shop.cash_left, "asset:restricted": shop.waits, "asset:stock": shop.cost + 200 * shop.water, "expense:fee": shop.fees,
                    "revenue:goods": -shop.earned, "expense:goods": 200 * (1000 - shop.water), "equity:opening": -10_000_000}))
                self.assertEqual((self.held(), sum(self.early().values()), self.noted(), disagreed(self.journal)), (shop.places, shop.tax, some({Fills.UNCLEAR: shop.unnamed}), {}))

    def test_goods_offered_from_two_places_are_sold_once(self):
        for units in 1, 2, 3, 4:
            world, locker, sold = World(["pilot-1"], 50_000), "stock:pilot_storage:pilot-1:aurora:ore", "expense:cogs_volume:ore"
            self.bought(world, "ore", 5, 200)
            world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit"), [(locker, ORE, "item:ore", 2, "internal_transfer")])
            world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order", item_id="ore", quantity=5, quantity_filled=units, quantity_listed=5 - units, total_earned=9 * units), [
                (PAID, "revenue:market_sale", "cr", 900 * units, "cash_realized"), (sold, ORE, "item:ore", 3, "cash_realized"), (sold, locker, "item:ore", 2, "cash_realized")])
            self.assertEqual(self.ends(world), {
                "asset:cash": 49_000 + 900 * units, "asset:stock": 1000 - 200 * units, "expense:goods": 200 * units, "revenue:goods": -900 * units, "equity:opening": -50_000})
            self.assertEqual((self.held(), self.noted()), ({"ore asks:aurora:pilot-1": 5 - units}, {}))


class Desks(Small):
    TAUGHT, SPENT = (), Offers.SPENT
    OFFER = {"item_id": "ore", "quantity": 9, "price_each": 10, "total_escrowed": 94}
    OLD = "the price of an offer from before the books changed, and nobody knows whose offer it is"

    def setUp(self):
        super().setUp()
        self.fresh()

    def fresh(self, waits=0, pilots=()):
        self.world = World(pilots, 50_000)
        self.world.fact(None, "command", {}, [(Desk.READ, "equity:opening_balance", "cr", 50_000, "starter_capital"), *Desk.moves("equity:opening_balance", Desk.BID, waits, basis="starter_capital")], seen=False)

    def step(self, payload, rows, *fills):
        events = [one for order, item, units, price, *party in fills for one in Fills.told(("buy", item, units, price, *(party or ["vega"])), factionOrder=True, orderId=order)]
        rows = [*rows, *(row for _, item, units, price, *_ in fills for row in Desk.came(item, units, 100 * units * price))]
        self.world.fact("pilot-1", "command" if payload else "observed", {**payload, "events": events}, rows, seen=False)

    def place(self, *offers, fills=()):
        results = [{"success": True, "order_id": f"order-{number}", "quantity_filled": 0, "quantity_listed": one["quantity"], **one} for number, one in enumerate(offers, 1)]
        self.step(self.world.command("spacemolt_faction_commerce", "create_buy_order", results=results), Desk.placed(results), *fills)

    def change(self, *prices, fills=(), outcome="ok"):
        results = [{"success": True, "order_id": order, "old_price": old, "new_price": new, **({"listing_fee": fee[0]} if fee else {})} for order, old, new, *fee in prices]
        self.step({**self.world.command("spacemolt_market", "modify_order", results=results), "outcome": outcome}, [], *fills)

    def late(self, old, new, shown, *fills, fee=0):
        asked, details = self.world.ask("spacemolt_market/modify_order"), {"order_id": "order-1", "old_price": old, "new_price": new, "listing_fee": fee / 100}
        self.step({**asked, "outcome": "ambiguous"}, [])
        self.read(shown)
        self.step({"signal": "command_resolved", "detail": {**asked, "outcome": "acknowledged", "details": details}}, [], *fills)

    def undo(self, order, back, *fills):
        self.step(self.world.command("spacemolt_market", "cancel_order", faction_order=True, order_id=order, returned_credits=back / 100), Desk.moves(Desk.BID, Desk.TILL, back, basis="internal_transfer"), *fills)

    def read(self, off=0):
        self.world.fact("pilot-1", "read", {}, Desk.looked(self.world.sums["cr", Desk.TILL], off), seen=False)

    def stands(self, cash, waits, cost, till=0, lot=0, noted=(), **more):
        self.assertEqual(self.ends(self.world), some({"asset:cash": cash, "asset:restricted": waits, "asset:stock": cost, "equity:opening": -50_000, **more}))
        self.assertEqual((self.early(), list(self.noted())), (some({("treasury", "cr"): till, ("bids:faction", "cr"): lot}), list(noted)))

    def test_each_offer_of_one_answer_has_its_own_tax(self):
        self.place(self.OFFER, {**self.OFFER, "quantity": 5, "total_escrowed": 52})
        self.stands(35_400, 14_600, 0)
        self.step({}, [], ("order-1", "ore", 9, 10))
        self.stands(35_400, 5200, 9400, lot=-400)
        self.step({}, [], ("order-2", "ore", 5, 10))
        self.stands(35_400, 0, 14_600, lot=-600)

    def test_the_part_of_an_offer_that_is_filled_at_once_has_paid_its_tax(self):
        self.place({**self.OFFER, "quantity": 10, "quantity_filled": 4, "quantity_listed": 6, "total_escrowed": 104, "total_spent": 37.44, "escrow_refunded": 4.16})
        self.stands(40_016, 6240, 3744)
        self.step({}, [], ("order-1", "ore", 6, 10))
        self.stands(40_016, 0, 9984, lot=-240)

    def test_a_new_price_moves_money_between_the_treasury_and_the_offer(self):
        for (new, moved, cost), fee in itertools.product(((11, 940, 4596), (9, -940, 3760)), (0, 200)):
            self.fresh()
            self.place(self.OFFER)
            self.change(("order-1", 10, new, fee / 100))
            cash, waits, paid = 40_600 - moved - fee, 9400 + moved, {"expense:fee": fee}
            self.stands(cash, waits, 0, till=-moved - fee, lot=moved, **paid)
            self.read(-moved - fee)
            self.stands(cash, waits, 0, lot=moved, **paid)
            self.step({}, [], ("order-1", "ore", 4, new))
            self.stands(cash, waits - cost, cost, lot=moved - cost + 400 * new, **paid)
            self.undo("order-1", waits - cost)
            self.stands(cash + waits - cost, 0, cost, lot=moved - cost + 400 * new, **paid)

    def test_fills_from_before_the_new_prices_are_told_with_them_or_later(self):
        fills = ("order-1", "ore", 4, 10), ("order-2", "ore", 2, 20), ("order-2", "ore", 1, 20, "kestrel")
        for how in "with", "after", "after a reading":
            self.fresh()
            self.place({**self.OFFER, "total_escrowed": 90}, {**self.OFFER, "quantity": 5, "price_each": 20, "total_escrowed": 105})
            self.change(("order-1", 10, 11), ("order-2", 20, 15), fills=fills * (how == "with"))
            if how == "after a reading":
                self.read(550)
            if how != "with":
                self.step({}, [], *fills)
            self.stands(31_050, 8650, 10_300, till=550 * (how != "after a reading"), lot=-850)
            self.assertEqual(self.deals(), [("buy", "kestrel", "ore", 2100), ("buy", "vega", "ore", 8200)])

    def test_fills_from_before_a_new_price_that_are_told_one_by_one_are_each_paid(self):
        self.place({**self.OFFER, "price_each": 1, "total_escrowed": 9})
        self.change(("order-1", 1, 2))
        for party in "vega", "kestrel", "vega":
            self.step({}, [], ("order-1", "ore", 1, 1, party))
        self.stands(48_500, 1200, 300, till=-600, lot=600)
        self.assertEqual(self.deals(), [("buy", "kestrel", "ore", 100), ("buy", "vega", "ore", 100), ("buy", "vega", "ore", 100)])

    def test_one_answer_tells_fills_at_the_old_and_at_the_new_price(self):
        for parties in ("vega", "vega"), ("vega", "kestrel"), ("kestrel", "vega"):
            fills = [("order-1", "ore", 4, 10, parties[0]), ("order-1", "ore", 2, 11, parties[1])]
            self.fresh()
            self.place(self.OFFER)
            self.change(("order-1", 10, 11), fills=fills)
            self.stands(40_078, 3446, 6476, till=-522, lot=522 - 178 - 98)
            self.fresh(pilots=["pilot-1"])
            Offers.bid(self, self.world, order_id="order-1")
            told = Fills.told(*(("buy", item, units, price, party) for _, item, units, price, party in fills), orderId="order-1")
            self.world.fact("pilot-1", "command", {**self.world.command("spacemolt_market", "modify_order", order_id="order-1", old_price=10, new_price=11), "events": told}, [
                (self.SPENT, PAID, "cr", 522, "cash_realized"), (self.SPENT, Shop.BID, "cr", 5700, "cash_realized"), (Shop.LOCKER.format("ore"), "revenue:purchase_volume:ore", "item:ore", 6, "cash_realized")])
            self.assertEqual(self.ends(self.world), {"asset:cash": 90_078, "asset:restricted": 3446, "asset:stock": 6476, "equity:opening": -100_000})
            self.assertEqual((self.early(), self.noted()), ({("bids:pilot-1", "cr"): 146}, {}))

    def test_a_fill_told_after_a_second_new_price_belongs_to_the_first(self):
        first, second = ("order-1", "ore", 4, 10), ("order-1", "ore", 1, 11)
        self.place(self.OFFER)
        self.change(("order-1", 10, 11))
        self.change(("order-1", 11, 12), fills=[first])
        self.step({}, [], second)
        self.stands(39_660, 5013, 5327, till=-940, lot=940 - 178 - 49)
        self.fresh(pilots=["pilot-1"])
        Offers.bid(self, self.world, order_id="order-1")
        for old, paid, lot, fills in (10, 522, 3500, []), (11, 418, 700, [first]):
            self.world.fact("pilot-1", "command", {**self.world.command("spacemolt_market", "modify_order", order_id="order-1", old_price=old, new_price=old + 1), "events": Fills.told(*(("buy", *one[1:], "vega") for one in fills), orderId="order-1")}, [
                (self.SPENT, PAID, "cr", paid, "cash_realized"), (self.SPENT, Shop.BID, "cr", lot, "cash_realized"), *Desk.moves("revenue:purchase_volume:ore", Shop.LOCKER.format("ore"), 4 * len(fills), "item:ore")])
        self.world.fact("pilot-1", "observed", {"events": Fills.told(("buy", *second[1:], "vega"), orderId="order-1")}, Desk.moves("revenue:purchase_volume:ore", Shop.LOCKER.format("ore"), 1, "item:ore"))
        self.assertEqual(self.ends(self.world), {"asset:cash": 89_660, "asset:restricted": 5013, "asset:stock": 5327, "equity:opening": -100_000})
        self.assertEqual((self.early(), self.noted()), ({("bids:pilot-1", "cr"): 213}, {}))

    def test_a_fill_told_too_late_is_paid_from_what_its_offer_still_has(self):
        self.place(self.OFFER, self.OFFER)
        for order, old, new in ("order-1", 10, 11), ("order-2", 10, 11), ("order-2", 11, 12):
            self.change((order, old, new))
        self.step({}, [], ("order-1", "ore", 4, 10), ("order-2", "ore", 2, 10))
        self.stands(28_798, 14_935, 4178 + 2089, till=-522 - 940 - 940, lot=2135)

    def test_a_fill_at_a_price_that_came_back_belongs_to_the_last_change(self):
        self.place(self.OFFER)
        self.change(("order-1", 10, 11))
        self.read(-940)
        self.change(("order-1", 11, 10), fills=[("order-1", "ore", 4, 10)])
        self.read(940)
        self.stands(40_600, 5222, 4178, lot=-178)
        self.assertEqual(disagreed(self.journal), {})

    def test_two_new_prices_that_cancel_out_still_count(self):
        self.place({**self.OFFER, "quantity": 5, "total_escrowed": 50}, {**self.OFFER, "quantity": 5, "price_each": 20, "total_escrowed": 100})
        self.change(("order-1", 10, 12), ("order-2", 20, 18))
        self.stands(35_000, 15_000, 0)
        self.step({}, [], ("order-1", "ore", 1, 12))
        self.stands(35_000, 13_800, 1200)
        self.undo("order-1", 4800)
        self.stands(39_800, 9000, 1200)

    def test_what_an_ended_offer_left_waits_for_its_own_message(self):
        self.place(self.OFFER, self.OFFER, self.OFFER)
        self.step({}, [], ("order-1", "ore", 4, 10))
        self.undo("order-1", 5300)
        self.stands(27_100, 18_800, 4178, lot=-100, **{"expense:fee": -78})
        self.undo("order-2", 5222)
        self.stands(32_322, 9400, 4178, lot=-4278, **{"expense:fee": -78, "equity:unidentified": 4178})
        self.step({}, [], ("order-3", "ore", 4, 10))
        self.stands(32_322, 5222, 8356, lot=-4456, **{"expense:fee": -78, "equity:unidentified": 4178})
        self.step({}, [], ("order-2", "ore", 4, 10))
        self.stands(32_322, 5222, 12_534, lot=-456, **{"expense:fee": -78})

    def test_two_sellers_told_after_the_end_of_an_offer_share_what_did_not_come_back(self):
        self.place({**self.OFFER, "price_each": 1, "total_escrowed": 10})
        self.undo("order-1", 870)
        self.step({}, [], ("order-1", "ore", 1, 1), ("order-1", "ore", 1, 1, "kestrel"))
        self.stands(49_870, 0, 130, lot=-130 + 200)
        self.assertEqual(self.deals(), [("buy", "kestrel", "ore", 65), ("buy", "vega", "ore", 65)])

    def test_a_sale_told_with_the_answer_that_ends_or_changes_its_offer_is_a_sale(self):
        sold = {"events": Fills.told(("sell", "water", 2, 7, "vega"), factionOrder=True, orderId="ask-1")}
        for action, details, back, fee in ("cancel_order", {"faction_order": True, "returned_items": {"item_id": "water", "quantity": 3}}, 3, 0), ("modify_order", {"old_price": 7, "new_price": 9, "listing_fee": 1}, 0, 100):
            self.fresh()
            self.place({"item_id": "water", "quantity": 5, "price_each": 2, "quantity_filled": 5, "quantity_listed": 0, "total_escrowed": 10, "total_spent": 10})
            store, listed = Desk.LOCKER.format("water"), {"order_id": "ask-1", "item_id": "water", "quantity": 5, "price_each": 7, "quantity_filled": 0, "quantity_listed": 5}
            self.step(self.world.command("spacemolt_faction_commerce", "create_sell_order", **listed), Desk.moves(store, Desk.ASK, 5, "item:water", "internal_transfer"))
            self.world.fact("pilot-1", "command", {**self.world.command("spacemolt_market", action, order_id="ask-1", **details), **sold}, [*Desk.moves(Desk.ASK, store, back, "item:water", "internal_transfer"), *Desk.left(2, 1400)], seen=False)
            self.stands(50_400 - fee, 0, 600, till=-fee, **{"revenue:goods": -1400, "expense:goods": 400, "expense:fee": fee})
            self.assertEqual(self.held(), {"water aurora": 3} if back else {"water asks:aurora:faction": 3})

    def test_a_refused_change_changes_nothing(self):
        self.place(self.OFFER)
        self.change(("order-1", 10, 11, 2), outcome="error")
        self.stands(40_600, 9400, 0)
        self.change(("order-1", 10, 11, 2), fills=[("order-1", "ore", 4, 10)], outcome="error")
        self.stands(40_600, 5222, 4178, lot=-178)

    def test_a_new_price_whose_answer_comes_late_explains_what_the_treasury_had_shown(self):
        for (new, moved), fee, other in itertools.product(((11, 940), (9, -940)), (0, 200), (0, 300)):
            self.fresh()
            self.place(self.OFFER)
            self.late(10, new, -moved - fee - other, fee=fee)
            self.stands(40_600 - moved - fee - other, 9400 + moved, 0, till=other * (moved < 0), lot=moved, **{"expense:fee": fee, "equity:unidentified": other})

    def test_a_late_answer_tells_fills_from_before_an_earlier_new_price(self):
        self.place(self.OFFER)
        self.change(("order-1", 10, 11))
        self.late(11, 12, -1044, ("order-1", "ore", 4, 10))
        self.stands(39_556, 6266, 4178, lot=866)
        self.assertEqual(disagreed(self.journal), {})

    def test_a_new_price_explains_nothing_that_was_missing_before_its_command(self):
        self.place(self.OFFER)
        self.read(-940)
        self.change(("order-1", 10, 11))
        self.stands(38_720, 10_340, 0, till=-940, lot=940, **{"equity:unidentified": 940})

    def test_a_fee_that_a_pilot_paid_is_paid_once(self):
        self.fresh(pilots=["pilot-1"])
        self.place(self.OFFER)
        self.world.fact("pilot-1", "command", self.world.command("spacemolt_market", "modify_order", order_id="order-1", old_price=10, new_price=11, listing_fee=2), [(Desk.FEE, PAID, "cr", 200, "cash_realized")])
        self.stands(89_460, 10_340, 0, till=-940, lot=940, **{"expense:fee": 200, "equity:opening": -100_000})

    def test_an_answer_that_changes_an_offer_of_a_pilot_and_one_of_the_faction_charges_each_its_fee(self):
        self.fresh(pilots=["pilot-1"])
        self.place(self.OFFER)
        Offers.bid(self, self.world, order_id="order-9")
        results = [{"success": True, "order_id": order, "old_price": 10, "new_price": 11, "listing_fee": fee} for order, fee in (("order-1", 2), ("order-9", 3))]
        self.world.fact("pilot-1", "command", self.world.command("spacemolt_market", "modify_order", results=results), [
            (self.SPENT, PAID, "cr", 1240, "cash_realized"), (Shop.BID, self.SPENT, "cr", 900, "cash_realized"), (Desk.FEE, self.SPENT, "cr", 300, "cash_realized")])
        self.assertEqual(self.ends(self.world), {"asset:cash": 100_000 - 2 * 9400 - 2 * 940 - 500, "asset:restricted": 2 * 10_340, "expense:fee": 500, "equity:opening": -100_000})
        self.assertEqual((self.early(), self.noted()), ({("treasury", "cr"): -1140, ("bids:faction", "cr"): 940, ("bids:pilot-1", "cr"): 440}, {}))

    def test_a_new_price_of_an_offer_from_before_the_books_is_noted(self):
        for waits, name, noted in (9000, "order-9", [self.OLD]), (9000, "ask-1", []), (0, "order-9", []):
            self.fresh(waits)
            self.step(self.world.command("spacemolt_market", "create_sell_order", order_id="ask-1", item_id="ore", quantity=3, quantity_listed=3, price_each=10), [])
            self.change((name, 10, 11))
            self.read(-940)
            self.stands(49_060, waits, 0, noted=noted, **{"equity:opening": -50_000 - waits, "equity:unidentified": 940})

    def test_a_new_price_that_a_pilot_paid_for_is_no_price_of_the_faction(self):
        self.fresh(9000, ["pilot-1"])
        self.world.fact("pilot-1", "command", self.world.command("spacemolt_market", "modify_order", order_id="order-9", old_price=10, new_price=11), [
            (Desk.SPENT, PAID, "cr", 900, "cash_realized"), (Shop.BID, Desk.SPENT, "cr", 900, "cash_realized")])
        self.assertEqual((self.ends(self.world), self.OLD in self.noted()), ({"asset:cash": 99_100, "asset:restricted": 9900, "equity:opening": -109_000}, False))

    def test_a_late_fill_of_a_pilot_explains_no_fill_of_the_faction(self):
        self.fresh(pilots=["pilot-1"])
        Offers.bid(self, self.world, order_id="order-9")
        Offers.back(self, self.world, 5222, 9000, order_id="order-9")
        self.world.fact("pilot-1", "observed", {"events": Fills.told(("buy", "ore", 4, 10, "vega"), orderId="order-9")}, [("stock:pilot_storage:pilot-1:aurora:ore", "revenue:purchase_volume:ore", "item:ore", 4, "cash_realized")])
        self.stands(95_822, 0, 4178, **{"equity:opening": -100_000})
        self.place(self.OFFER)
        self.step({}, [], ("order-1", "ore", 4, 10))
        self.stands(86_422, 5222, 8356, lot=-178, **{"equity:opening": -100_000})

    def test_the_goods_of_a_fill_are_not_taken_for_its_money(self):
        self.place({**self.OFFER, "quantity": 2, "total_escrowed": 24}, {**self.OFFER, "quantity": 400, "price_each": 1, "total_escrowed": 420})
        self.world.fact("pilot-1", "observed", {"events": Fills.told(("buy", "ore", 400, 1, "vega"), factionOrder=True, orderId="order-2")}, Desk.came("ore", 400, 40_000)[::-1], seen=False)
        self.stands(5600, 2400, 42_000, lot=-2000)

    def test_an_answer_that_trades_two_goods_says_what_each_was_worth(self):
        ours, orders = (Desk.TILL, Desk.LOCKER, "spacemolt_faction_commerce"), (("ore", 4, 36, 60), ("steel", 5, 150, 250))
        for purse, store, tool in ours, (PAID, "stock:pilot_cargo:pilot-1:{}", "spacemolt_market"):
            self.fresh(pilots=["pilot-1"] * (purse == PAID))
            for action, side in ("create_buy_order", 2), ("create_sell_order", 3):
                results = [{"success": True, "item_id": one[0], "quantity": one[1], "quantity_filled": one[1], "quantity_listed": 0, "total_spent" if side == 2 else "total_earned": one[side]} for one in orders]
                rows = [row for one in orders for row in (*Desk.moves(*((purse, Desk.SPENT) if side == 2 else (Desk.SALE, purse)), 100 * one[side]),
                                                          *Desk.moves(*((Desk.MADE, store) if side == 2 else (store, Desk.GONE)), one[1], f"item:{one[0]}"))]
                rows = [tuple(name.format(unit[5:]) for name in ends) + (unit, amount, basis) for *ends, unit, amount, basis in rows]
                self.world.fact("pilot-1", "command", self.world.command(tool, action, results=results), rows, seen=purse == PAID)
                if side == 2:
                    self.ends(self.world)
                    self.assertEqual(stock(self.journal), {"ore": 3600, "steel": 15_000})
            self.ends(self.world)
            self.assertEqual(self.deals(), [("buy", None, "ore", 3600), ("buy", None, "steel", 15_000), ("sell", None, "ore", 6000), ("sell", None, "steel", 25_000)])

    def test_what_is_bought_at_once_and_what_another_offer_gets_are_two_purchases(self):
        self.place({**self.OFFER, "item_id": "water", "quantity": 4, "total_escrowed": 42})
        self.place({**self.OFFER, "order_id": "order-2", "quantity": 4, "quantity_filled": 4, "quantity_listed": 0, "total_escrowed": 36, "total_spent": 36}, fills=[("order-1", "water", 4, 10)])
        self.stands(42_200, 0, 7800, lot=-200)
        self.assertEqual((stock(self.journal), self.deals()), ({"ore": 3600, "water": 4200}, [("buy", "vega", "water", 4200), ("buy", None, "ore", 3600)]))

    def test_random_offers_of_the_faction_lose_no_centi(self):
        for seed in *range(60), *self.TAUGHT:
            with self.subTest(seed=seed):
                desk = Desk(seed)
                self.assertEqual(self.ends(desk), some({
                    "asset:cash": desk.cash_left, "asset:restricted": desk.waits, "asset:stock": sum(desk.costs.values()), "expense:fee": desk.fees,
                    "revenue:goods": -desk.earned, "expense:goods": 200 * (1000 - desk.water), "equity:opening": -10_000_000}))
                self.assertEqual((stock(self.journal), self.held()), (desk.costs, desk.places))
                self.assertEqual((self.early(), self.noted(), disagreed(self.journal)), (some({("bids:faction", "cr"): desk.waiting}), {}, {}))

    def deals(self):
        told = [event for event in read_lines(self.folder / "events.ndjson") if event["kind"] in ("buy", "sell")]
        return sorted(((one["kind"], one["at"].get("party"), one["data"]["goods"][0]["item"], sum(int(part["amount"]) for part in one["data"]["by"])) for one in told), key=str)


class Endings(Small):
    POT, TILL, SPENT, SALE, ASK = Offers.POT, Offers.TILL, Offers.SPENT, "revenue:market_sale", "stock:market_escrow:pilot-1:aurora:ore"
    STORE, GONE, MADE, NOBODY = "stock:pilot_storage:pilot-1:aurora:ore", "expense:cogs_volume:ore", "revenue:purchase_volume:ore", "equity:unattributed"
    WAYS = {
        "with the answer": lambda told, money, goods, lot: [(told, [*money, *goods, *lot])],
        "with the answer, goods later": lambda told, money, goods, lot: [(told, [*money, *lot]), ((), goods)],
        "later": lambda told, money, goods, lot: [((), [*money, *lot]), (told, goods)],
        "later, with all that ecdysis saw": lambda told, money, goods, lot: [((), money), (told, [*goods, *lot])],
    }
    bid, taken, back, stands, shows = Offers.bid, Offers.taken, Offers.back, Offers.stands, staticmethod(Offers.shows)

    def two(self, others=1):
        world = World(["pilot-1"], 50_000)
        self.bid(world, order_id="order-1")
        if others:
            self.bid(world, tax=200, order_id="order-2")
        return world

    def move(self, source, sink, amount, unit="cr"):
        return [(sink, source, unit, amount, "cash_realized")] if amount > 0 else [(source, sink, unit, -amount, "cash_realized")] if amount else []

    def told(self, world, action, details, facts):
        for number, (events, rows) in enumerate(facts):
            payload = {} if number else world.command("spacemolt_market", action, **details)
            world.fact("pilot-1", "observed" if number else "command", {**payload, **({"events": events} if events else {})}, rows)

    def sold(self):
        return sorted((event["at"].get("party"), sum(int(one["amount"]) for one in event["data"]["by"])) for event in read_lines(self.folder / "events.ndjson") if event["kind"] in ("buy", "sell") and event["at"].get("party"))

    def test_what_an_offer_gives_back_at_its_end_settles_the_tax_of_its_fills(self):
        for fills, cases in (
            ((4,), ((5222, 0, 0), (5200, 22, 0), (5122, 100, 0), (5121, 0, 101), (5300, -78, 0), (5322, -100, 0), (5323, 0, -101))),
            ((2, 2), ((5222, 0, 0), (5022, 200, 0), (5021, 0, 201), (5400, -178, 0), (5401, 0, -179))),
            ((), ((9400, 0, 0), (9399, 0, 1), (9401, 0, -1))),
        ):
            for (came, fee, missing), others in itertools.product(cases, (0, 1)):
                world = self.two(others)
                for units in fills:
                    self.taken(world, units, orderId="order-1")
                self.back(world, came, 9000 - 1000 * sum(fills), order_id="order-1")
                self.stands(world, 40_600 + came - 9200 * others, 9200 * others, 4178 * bool(fills), 200 * others, **{"expense:fee": fee, "equity:unidentified": missing})

    def test_offers_that_end_together_settle_their_taxes_one_by_one(self):
        world = self.two()
        for number in 1, 2:
            self.taken(world, 4, orderId=f"order-{number}")
        world.fact("pilot-1", "command", world.command("spacemolt_market", "cancel_order", results=[{"order_id": f"order-{number}", "returned_credits": 52} for number in (1, 2)]), [
            (PAID, self.SALE, "cr", 10_400, "cash_realized"), (self.SALE, Fills.BID, "cr", 10_000, "cash_realized")])
        self.stands(world, 41_800, 0, 4178 + 4089, 0, **{"expense:fee": 22 - 89})

    def test_other_money_in_the_reading_of_an_end_stays_open(self):
        for came, missing in (4000, 1222), (6000, -778):
            world = self.two(0)
            self.taken(world, 4, orderId="order-1")
            world.fact("pilot-1", "command", world.command("spacemolt_market", "cancel_order", returned_credits=52.22, order_id="order-1"), [
                (PAID, self.SALE, "cr", came, "cash_realized"), (self.SALE, Fills.BID, "cr", 5000, "cash_realized")])
            self.stands(world, 40_600 + came, 0, 4178, 0, **{"equity:unidentified": missing})

    def test_calling_off_all_offers_names_none_of_them(self):
        for name, (came, worth, cash, waits, hidden, tax) in itertools.product(("all", "*"), ((18_600, 18_000, 50_000, 0, 0, 44), (9400, 9000, 40_800, 9200, 200, 89))):
            world = self.two()
            world.fact("pilot-1", "command", {**world.command("spacemolt_market", "cancel_order", returned_credits=came / 100), "args": {"order_id": name}}, [
                (PAID, self.SALE, "cr", came, "cash_realized"), (self.SALE, Fills.BID, "cr", worth, "cash_realized")])
            self.stands(world, cash, waits, 0, hidden)
            self.bid(world, tax=100, order_id="order-3")
            self.taken(world, 4)
            self.stands(world, cash - 9100, waits + 5100 - tax, 4000 + tax, hidden + 100 - tax)

    def test_the_faction_settles_the_tax_of_an_offer_at_its_end_too(self):
        for (came, fee, missing), told, others in itertools.product(((5222, 0, 0), (5200, 22, 0), (5122, 100, 0), (5300, -78, 0), (5323, 0, -101)), ("before", "with", "after", "never"), (0, 1)):
            world, bought = World([]), [(self.SPENT, self.POT, "cr", 4000, "cash_realized"), ("stock:lockbox:aurora:ore", self.MADE, "item:ore", 4, "cash_realized")]
            world.fact(None, "command", {}, [("asset:faction_treasury", "equity:opening_balance", "cr", 50_000, "starter_capital")], seen=False)
            for number in range(1, 2 + others):
                world.fact("pilot-1", "command", world.command("spacemolt_faction_commerce", "create_buy_order", item_id="ore", quantity=9, price_each=10, quantity_listed=9, total_escrowed=94, order_id=f"order-{number}"), [
                    (self.POT, self.TILL, "cr", 9400, "internal_transfer")], seen=False)
            fill = {"events": Fills.told(("buy", "ore", 4, 10, "vega"), factionOrder=True, orderId="order-1")}
            if told == "before":
                world.fact("pilot-1", "observed", fill, bought, seen=False)
            world.fact("pilot-1", "command", {**world.command("spacemolt_market", "cancel_order", faction_order=True, order_id="order-1", returned_credits=came / 100), **(fill if told == "with" else {})}, [
                (self.TILL, self.POT, "cr", came, "internal_transfer"), *(bought if told == "with" else [])], seen=False)
            if told == "after":
                world.fact("pilot-1", "observed", fill, bought, seen=False)
            left = {"before": (4178, fee, missing), "with": (9400 - came, 0, 0), "after": (9400 - came, 0, 0), "never": (0, 0, 9400 - came)}[told]
            if told == "with" and missing:
                left = 4178, 0, missing
            self.assertEqual(self.ends(world), some({
                "asset:cash": 40_600 + came - 9400 * others, "asset:restricted": 9400 * others, "asset:stock": left[0], "expense:fee": left[1], "equity:unidentified": left[2], "equity:opening": -50_000}))
            shown = came - 9400 + 4000 * (told != "never")
            self.assertEqual((self.early(), self.noted()), ({("bids:faction", "cr"): shown}, {}))

    def test_a_purchase_told_with_or_after_the_end_of_its_offer_costs_what_did_not_come_back(self):
        fill = Fills.told(("buy", "ore", 4, 10, "vega"), orderId="order-1")
        for (name, way), before, came, others in itertools.product(self.WAYS.items(), (0, 2), (5222, 5200, 5250), (0, 1)):
            world, made = self.two(others), self.MADE if name.startswith("later") else self.GONE
            if before:
                self.taken(world, before, orderId="order-1")
            events = Fills.told(("buy", "ore", 4 - before, 10, "vega"), orderId="order-1")
            goods = [(self.STORE, self.NOBODY + ":ore", "item:ore", 4 - before, "audit_adjustment")] if name.endswith("goods later") else self.move(made, self.STORE, 4 - before, "item:ore")
            lot = self.move(Fills.BID, self.SPENT if name.endswith("saw") else self.SALE, 9000 - 1000 * before)
            self.told(world, "cancel_order", {"returned_credits": came / 100, "order_id": "order-1"}, way(events, self.move(self.SALE, PAID, came), goods, lot))
            self.stands(world, 40_600 + came - 9200 * others, 9200 * others, 9400 - came, 200 * others)
            self.assertEqual(self.held(), {"ore locker:aurora": 4})
        world = self.two(0)
        self.told(world, "cancel_order", {"returned_credits": 52.22, "order_id": "order-1"}, [((), [*self.move(self.SALE, PAID, 5222), *self.move(self.GONE, self.STORE, 4, "item:ore"), *self.move(Fills.BID, self.SALE, 9000)]), (fill, [])])
        self.stands(world, 45_822, 0, 0, 0, **{"equity:unidentified": 4178})
        self.assertEqual(self.held(), {"ore locker:aurora": 4})

    def test_two_sellers_of_an_offer_that_ended_are_each_paid_their_part(self):
        for later, want in (False, [("kestrel", 1045), ("vega", 3133)]), (True, [("kestrel", 1044), ("vega", 3134)]):
            world, events = self.two(), Fills.told(("buy", "ore", 3, 10, "vega"), ("buy", "ore", 1, 10, "kestrel"), orderId="order-1")
            self.told(world, "cancel_order", {"returned_credits": 52.22, "order_id": "order-1"}, self.WAYS["later" if later else "with the answer"](
                events, self.move(self.SALE, PAID, 5222), self.move(self.MADE if later else self.GONE, self.STORE, 4, "item:ore"), self.move(Fills.BID, self.SALE, 9000)))
            self.stands(world, 36_622, 9200, 4178, 200)
            self.assertEqual(self.sold(), want)

    def test_a_message_decides_whether_an_offer_gave_back_less_or_had_been_filled(self):
        for told, cost, fee in (False, 214, 107), (True, 321, 0):
            world = World(["pilot-1"], 50_000)
            world.fact("pilot-1", "command", world.command("spacemolt_market", "create_buy_order", item_id="ore", quantity=30, price_each=1, quantity_listed=30, remaining_escrowed=32.1, order_id="order-1"), [
                (self.SPENT, PAID, "cr", 3210, "cash_realized"), (Fills.BID, self.SPENT, "cr", 3000, "cash_realized")])
            for _ in range(2):
                self.taken(world, 1, price=1, orderId="order-1")
            self.told(world, "cancel_order", {"returned_credits": 28.89, "order_id": "order-1"}, [
                ((), [*self.move(self.SALE, PAID, 2889), *self.move(Fills.BID, self.SALE, 2800)]),
                *([(Fills.told(("buy", "ore", 1, 1, "vega"), orderId="order-1"), self.move(self.MADE, self.STORE, 1, "item:ore"))] if told else [])])
            self.stands(world, 49_679, 0, cost, 0, **{"expense:fee": fee})

    def test_a_sale_told_with_or_after_the_end_of_its_order_takes_the_goods_that_did_not_come_back(self):
        fill, back, lot = Fills.told(("sell", "ore", 4, 10, "vega"), orderId="order-1"), self.move(self.GONE, self.STORE, 5, "item:ore"), self.move(self.ASK, self.GONE, 9, "item:ore")
        cash, seen = self.move(self.SALE, PAID, 4000), [(PAID, self.NOBODY, "cr", 4000, "audit_adjustment")]
        for facts, right, notes in (
            ([(fill, [*cash, *back, *lot])], True, 0), ([((), [*back, *lot]), (fill, cash)], True, 0), ([((), back), (fill, [*cash, *lot])], True, 0),
            ([(fill, [*back, *lot]), ((), seen)], False, 1), ([((), [*cash, *back, *lot]), (fill, [])], False, 0),
        ):
            for others in 0, 1:
                world = World(["pilot-1"], 50_000)
                self.bought(world, "ore", 9 + 9 * others, 200)
                for number in range(1, 2 + others):
                    world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order", order_id=f"order-{number}", item_id="ore", quantity_listed=9, price_each=10), [
                        *self.move(ORE, self.GONE, 9, "item:ore"), *self.move(self.GONE, self.ASK, 9, "item:ore")])
                self.told(world, "cancel_order", {"returned_items": {"item_id": "ore", "quantity": 5}, "order_id": "order-1"}, facts)
                traded = {"revenue:goods": -4000, "expense:goods": 800} if right else {"equity:unidentified": -3200}
                self.assertEqual(self.ends(world), {"asset:cash": 52_200 - 1800 * others, "asset:stock": 1000 + 1800 * others, "equity:opening": -50_000, **traded})
                self.assertEqual((self.held(), self.early(), sum(self.noted().values())), (some({"ore locker:aurora": 5, "ore asks:aurora:pilot-1": 9 * others}), {}, notes))

    def test_goods_sold_through_an_offer_leave_the_offer_and_not_the_hold(self):
        world = World(["pilot-1"], 50_000)
        self.bought(world, "ore", 13, 200)
        world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order", order_id="order-1", item_id="ore", quantity_listed=9, price_each=10), [
            *self.move(ORE, self.GONE, 9, "item:ore"), *self.move(self.GONE, self.ASK, 9, "item:ore")])
        world.fact("pilot-1", "observed", {"events": Fills.told(("sell", "ore", 4, 10, "vega"), orderId="order-1")}, self.move(self.SALE, PAID, 4000))
        self.assertEqual(self.ends(world), {"asset:cash": 51_400, "asset:stock": 1800, "revenue:goods": -4000, "expense:goods": 800, "equity:opening": -50_000})
        self.assertEqual((self.held(), self.early()), ({"ore hold:pilot-1": 4, "ore asks:aurora:pilot-1": 5}, {("aurora", "item:ore"): -4}))

    def test_a_purchase_from_before_a_change_of_price_is_paid_at_the_old_price(self):
        for (price, paid, waits, hidden), (name, way), others in itertools.product(((11, 522, 5744, 244), (9, -522, 4700, 200)), self.WAYS.items(), (0, 1)):
            world, late = self.two(others), name.startswith("later")
            fill = Fills.told(("buy", "ore", 4, 10, "vega"), orderId="order-1")
            goods = [(self.STORE, self.NOBODY + ":ore", "item:ore", 4, "audit_adjustment")] if name.endswith("goods later") else self.move(self.MADE, self.STORE, 4, "item:ore")
            facts = way(fill, self.move(PAID, self.SPENT, paid), goods, self.move(Fills.BID, self.SPENT, 9000 - 500 * price))
            if name == "later":
                facts = [((), [*self.move(PAID, self.SPENT, paid), *self.move(self.SPENT, Fills.BID, 900 * (price - 10))]), (fill, [*goods, *self.move(Fills.BID, self.SPENT, 400 * price)])]
            self.told(world, "modify_order", {"order_id": "order-1", "old_price": 10, "new_price": price}, facts)
            self.stands(world, 40_600 - paid - 9200 * others, waits + 9200 * others, 4178, hidden + 200 * others)
            self.taken(world, 5, price=price, orderId="order-1")
            self.stands(world, 40_600 - paid - 9200 * others, 9200 * others, 4178 + waits, 200 * others)

    def test_a_purchase_that_nobody_tells_before_a_change_of_price_leaves_its_money_missing(self):
        world = self.two(0)
        self.told(world, "modify_order", {"order_id": "order-1", "old_price": 10, "new_price": 40}, [
            ((), [*self.move(PAID, self.SPENT, 15_600), *self.move(self.SPENT, Fills.BID, 27_000)]), ((), [(self.NOBODY, Fills.BID, "cr", 16_000, "audit_adjustment")])])
        self.stands(world, 25_000, 20_822, 0, 822, **{"equity:unidentified": 4178})
        self.taken(world, 5, price=40, orderId="order-1")
        self.stands(world, 25_000, 0, 20_822, 0, **{"equity:unidentified": 4178})

    def test_a_change_of_price_whose_sums_fit_no_number_of_units_hides_no_purchase(self):
        for paid, shown in itertools.product((1200, -100), (0, 900)):
            world = self.two(0)
            self.told(world, "modify_order", {"order_id": "order-1", "old_price": 10, "new_price": 11}, [((), [*self.move(PAID, self.SPENT, paid), *self.move(self.SPENT, Fills.BID, shown)])])
            self.assertEqual(self.ends(world), {"asset:cash": 40_600 - paid, "asset:restricted": 9400 + paid, "equity:opening": -50_000})
            self.assertEqual((self.early(), self.noted()), ({("bids:pilot-1", "cr"): 400 + paid - shown}, {Offers.UNSPLIT: 1} if paid > 0 and not shown else {}))

    def test_a_missing_purchase_is_paid_once_though_the_old_price_comes_back(self):
        world, fill = self.two(0), Fills.told(("buy", "ore", 4, 10, "vega"), orderId="order-1")
        self.told(world, "modify_order", {"order_id": "order-1", "old_price": 10, "new_price": 11}, [
            ((), [*self.move(PAID, self.SPENT, 522), *self.move(self.SPENT, Fills.BID, 900)]), (fill, [*self.move(self.MADE, self.STORE, 4, "item:ore"), *self.move(Fills.BID, self.SPENT, 4400)])])
        self.told(world, "modify_order", {"order_id": "order-1", "old_price": 11, "new_price": 10}, [((), [*self.move(self.SPENT, PAID, 522), *self.move(Fills.BID, self.SPENT, 500)])])
        self.stands(world, 40_600, 5222, 4178, 222)
        self.taken(world, 2, orderId="order-1")
        self.stands(world, 40_600, 3133, 6267, 133)

    def test_an_offer_that_the_books_do_not_know_takes_nothing_from_one_that_they_know(self):
        rose, back = {"order_id": "order-9", "old_price": 10, "new_price": 11}, {"order_id": "order-9", "old_price": 11, "new_price": 10}
        fill, goods = Fills.told(("buy", "ore", 4, 10, "vega"), orderId="order-9"), self.move(self.MADE, self.STORE, 4, "item:ore")
        for (action, details, cash, paid), told, shown in itertools.product((
            ("cancel_order", {"order_id": "order-9", "returned_credits": 52.22}, self.move(self.SALE, PAID, 5222), 0),
            ("modify_order", back, self.move(self.SPENT, PAID, 522), 0),
            ("modify_order", rose, self.move(PAID, self.SPENT, 522), 522),
        ), ("never", "with", "after"), (True, False)):
            world, came = World(["pilot-1"], 50_000), sum(amount if sink == PAID else -amount for sink, _, _, amount, _ in cash)
            self.bid(world, shown, order_id="order-1")
            moved = [*cash, *([] if shown else self.move(self.SALE if action == "cancel_order" else self.SPENT, Fills.BID, 9000))]
            self.told(world, action, details, [(fill, [*moved, *goods])] if told == "with" else [((), moved), *([(fill, goods)] if told == "after" else [])])
            cost, waits, notes = paid * (told == "after"), paid * (told != "after"), {Offers.UNSPLIT: 1} if paid else {}
            for left in 9400, 0:
                self.assertEqual(self.ends(world), some({
                    "asset:cash": 50_000 - left + came, "asset:restricted": left + waits, "asset:stock": cost, "equity:unidentified": -came * (not paid), "equity:opening": -50_000}))
                self.assertEqual((self.early(), self.noted(), self.held()), (some({("bids:pilot-1", "cr"): waits + 400 * (left > 0)}), notes, {"ore locker:aurora": 4} if told != "never" else {}))
                self.back(world, 9400, 9000, order_id="order-1")

    def test_a_change_of_price_takes_no_more_tax_than_was_seen_to_come_back(self):
        world = self.two(0)
        self.taken(world, 8, orderId="order-1")
        self.told(world, "modify_order", {"order_id": "order-1", "old_price": 10, "new_price": 8}, [((), [*self.move(self.SPENT, PAID, 200), *self.move(Fills.BID, self.SPENT, 200)])])
        self.stands(world, 40_800, 844, 8356, 44)
        self.taken(world, 1, price=8, orderId="order-1")
        self.stands(world, 40_800, 0, 9200, 0)

    def test_a_fill_is_told_apart_from_a_change_of_another_offer_that_shows_with_it(self):
        world = World(["pilot-1"], 50_000)
        self.bid(world, order_id="order-1")
        self.bid(world, False, tax=200, order_id="order-2")
        fill, goods = Fills.told(("buy", "ore", 4, 10, "vega"), orderId="order-1"), self.move(self.MADE, self.STORE, 4, "item:ore")
        placed = copy.deepcopy(world)
        world.fact("pilot-1", "observed", {"events": fill}, [*goods, *self.move(self.SPENT, Fills.BID, 5000)])
        self.stands(world, 31_400, 14_422, 4178, 422)
        placed.fact("pilot-1", "observed", {}, [(Fills.BID, self.NOBODY, "cr", 9000, "audit_adjustment")])
        self.back(placed, 9200, 9000, False, order_id="order-2")
        self.stands(placed, 40_600, 9400, 0, -8600)
        for sale in False, True:
            ended = copy.deepcopy(placed)
            if sale:
                self.bought(ended, "ore", 9, 200)
                ended.fact("pilot-1", "command", ended.command("spacemolt_market", "create_sell_order", order_id="order-3", item_id="ore", quantity_listed=9, price_each=10), [
                    *self.move(ORE, self.GONE, 9, "item:ore"), *self.move(self.GONE, self.ASK, 9, "item:ore")])
                ended.fact("pilot-1", "observed", {"events": Fills.told(("sell", "ore", 4, 10, "vega"), orderId="order-3")}, [
                    *self.move(self.SALE, PAID, 4000), *self.move(Fills.BID, self.SALE, 9000), *self.move(self.ASK, self.GONE, 4, "item:ore")])
                self.stands(ended, 42_800, 9400, 1000, 400, **{"revenue:goods": -4000, "expense:goods": 800})
            else:
                ended.fact("pilot-1", "observed", {"events": fill}, [*goods, *self.move(Fills.BID, self.SPENT, 13_000)])
                self.stands(ended, 40_600, 5222, 4178, 222)

    def test_a_fill_at_the_new_price_told_with_the_change_is_paid_at_the_new_price(self):
        for (price, units, paid, cost, waits, hidden), others in itertools.product((
            (11, 4, 940, 4596, 5744, 244), (9, 4, -940, 3760, 4700, 200), (40, 6, 28_200, 25_067, 12_533, 533), (15, 8, 4700, 12_533, 1567, 67)), (0, 1)):
            world = self.two(others)
            self.told(world, "modify_order", {"order_id": "order-1", "old_price": 10, "new_price": price}, [(Fills.told(("buy", "ore", units, price, "vega"), orderId="order-1"), [
                *self.move(PAID, self.SPENT, paid), *self.move(self.MADE, self.STORE, units, "item:ore"), *self.move(self.SPENT, Fills.BID, 900 * (price - 10) - 100 * units * price)])])
            self.stands(world, 40_600 - paid - 9200 * others, waits + 9200 * others, cost, hidden + 200 * others)

    def test_a_raise_pays_its_fills_though_the_offers_show_only_what_came_before_it(self):
        world = World(["pilot-1"], 50_000)
        self.bid(world, False, order_id="order-1")
        self.told(world, "modify_order", {"order_id": "order-1", "old_price": 10, "new_price": 15}, [(Fills.told(("buy", "ore", 8, 15, "vega"), orderId="order-1"), [
            *self.move(PAID, self.SPENT, 4700), *self.move(self.MADE, self.STORE, 8, "item:ore"), *self.move(self.SPENT, Fills.BID, 9000)])])
        self.stands(world, 35_900, 1567, 12_533, -7433)
        world.fact("pilot-1", "observed", {}, [(self.NOBODY, Fills.BID, "cr", 7500, "audit_adjustment")])
        self.stands(world, 35_900, 1567, 12_533, 67)

    def test_what_comes_in_with_a_change_pays_its_fills_though_the_change_before_did_not_show(self):
        world = self.two(0)
        world.fact("pilot-1", "command", world.command("spacemolt_market", "modify_order", order_id="order-1", old_price=10, new_price=5), self.move(self.SPENT, PAID, 4700))
        self.told(world, "modify_order", {"order_id": "order-1", "old_price": 5, "new_price": 10}, [(Fills.told(("buy", "ore", 5, 10, "vega"), orderId="order-1"), [
            *self.move(PAID, self.SPENT, 4700), *self.move(self.MADE, self.STORE, 5, "item:ore"), *self.move(Fills.BID, self.SPENT, 5000)])])
        self.stands(world, 40_600, 4178, 5222, 178)

    def test_a_fill_after_a_price_came_back_says_nothing_about_the_first_change(self):
        world = self.two(0)
        for old, new in (10, 11), (11, 10):
            rose = 900 * (new - old)
            world.fact("pilot-1", "command", world.command("spacemolt_market", "modify_order", order_id="order-1", old_price=old, new_price=new), [*self.move(PAID, self.SPENT, rose), *self.move(self.SPENT, Fills.BID, rose)])
        self.taken(world, 1, orderId="order-1")
        self.stands(world, 40_600, 8356, 1044, 356)
        self.assertNotIn("gap", {event["kind"] for event in read_lines(self.folder / "events.ndjson")})

    def test_money_that_is_missing_did_not_go_to_an_offer_that_shows_with_it(self):
        world = World(["pilot-1"], 50_000)
        self.bid(world, False, order_id="order-1")
        world.fact("pilot-1", "observed", {}, [(self.NOBODY, PAID, "cr", 500, "audit_adjustment"), (Fills.BID, self.NOBODY, "cr", 9000, "audit_adjustment")])
        self.stands(world, 40_100, 9400, 0, 400, **{"equity:unidentified": 500})

    def test_goods_of_another_order_that_show_with_a_sale_are_not_sold(self):
        world = World(["pilot-1"], 50_000)
        self.bought(world, "ore", 18, 200)
        for number, shown in (1, True), (2, False):
            world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order", order_id=f"order-{number}", item_id="ore", quantity_listed=9, price_each=10), [
                *self.move(ORE, self.GONE, 9, "item:ore"), *self.move(self.GONE, self.ASK, 9 * shown, "item:ore")])
        world.fact("pilot-1", "observed", {"events": Fills.told(("sell", "ore", 4, 10, "vega"), orderId="order-1")}, [
            *self.move(self.SALE, PAID, 4000), *self.move(self.GONE, self.ASK, 5, "item:ore")])
        self.assertEqual(self.ends(world), {"asset:cash": 50_400, "asset:stock": 2800, "equity:opening": -50_000, "revenue:goods": -4000, "expense:goods": 800})
        self.assertEqual((self.held(), self.early(), self.noted()), ({"ore asks:aurora:pilot-1": 14}, {}, {}))

    def test_an_offer_takes_its_own_money_when_another_shows_with_its_answer(self):
        for before, shown, waits, hidden in ("placed", 18_000, 18_600, 600), ("placed", 9000, 18_600, 9600), ("placed", 0, 18_600, 18_600), ("ended", 0, 9200, 200), ("ended", -9000, 9200, 9200):
            world, start = World(["pilot-1"], 50_000), 31_400 if before == "placed" else 40_800
            self.bid(world, before == "ended", order_id="order-1")
            if before == "ended":
                self.back(world, 9400, 9000, False, order_id="order-1")
            world.fact("pilot-1", "command", world.command("spacemolt_market", "create_buy_order", item_id="ore", quantity=9, price_each=10, quantity_listed=9, remaining_escrowed=92, order_id="order-2"), [
                (self.SPENT, PAID, "cr", 9200, "cash_realized"), *self.move(self.SPENT, Fills.BID, shown)])
            self.stands(world, start, waits, 0, hidden)
            self.taken(world, 9, orderId="order-2")
            self.stands(world, start, waits - 9200, 9200, hidden - 200)

    def test_a_fee_is_a_cost_though_its_money_seemed_to_go_to_the_offers(self):
        world = World(["pilot-1"], 50_000)
        self.bid(world, order_id="order-1")
        self.bid(world, False, tax=200, order_id="order-2")
        self.told(world, "modify_order", {"order_id": "order-1", "old_price": 10, "new_price": 11, "listing_fee": 4}, [((), [*self.move(PAID, self.SPENT, 1340), *self.move(self.SPENT, Fills.BID, 9900)])])
        self.stands(world, 30_060, 19_540, 0, 640, **{"expense:fee": 400})


class Parts(unittest.TestCase):
    def test_no_part_of_a_teller_hides_another(self):
        for whole in Story, Scene:
            names = Counter(name for one in whole.__mro__[:-1] for name in vars(one) if not name.startswith("__"))
            self.assertEqual([name for name, times in names.items() if times > 1], [])

    def test_no_name_is_given_twice_in_one_place(self):
        for file in Path(__file__), *HERE.glob("**/*.py"):
            for place in ast.walk(ast.parse(file.read_text())):
                if isinstance(place, (ast.Module, ast.ClassDef)):
                    names = Counter(one.name for one in place.body if isinstance(one, (ast.FunctionDef, ast.ClassDef)))
                    self.assertEqual([(file.name, name) for name, times in names.items() if times > 1], [])


class Late(Small):
    SOLD, SPENT, MADE = "expense:cogs_volume:ore", "expense:market_purchase", "revenue:purchase_volume:ore"
    LOCKER, ASKS = "stock:pilot_storage:pilot-1:aurora:ore", "stock:market_escrow:pilot-1:aurora:ore"
    BUY, SELL, UNDO = "spacemolt_market/create_buy_order", "spacemolt_market/create_sell_order", "spacemolt_market/cancel_order"
    SALE = {"item_id": "ore", "quantity_sold": 5, "total_earned": 20}
    OPEN = "an answer that came late states a trade that the readings around it do not show"

    def stocked(self, units=5, stored=0):
        world = World(["pilot-1", "pilot-2"], 25_000)
        if units:
            self.bought(world, "ore", units, 200)
        if stored:
            world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit"), [(self.LOCKER, ORE, "item:ore", stored, "internal_transfer")])
        return world

    def late(self, world, name, details, look, *shows, rule=(), last=(), outcome="acknowledged", **args):
        asked = world.ask(name, **args)
        for when in "before", "with", "answer", "after":
            moves = shows if when == look else ()
            if when == "with":
                world.unclear("pilot-1", asked, *moves)
            elif when == "answer":
                told = {**asked, "requestBaseId": "aurora", "outcome": outcome, "details": details}
                world.away(world.fact("pilot-1", "signal", {"signal": "command_resolved", "detail": told}, [(*move, "cash_realized") for move in rule], seen=False), "borealis")
            elif when == "after" or moves:
                world.fact("pilot-1", "observed", {}, [*moves, *(last if when == "after" else ())])

    def stands(self, world, sums, held, hidden=None, notes=None):
        self.assertEqual(self.ends(world), some({**sums, "equity:opening": -50_000}))
        self.assertEqual((self.held(), self.early(), self.noted(), disagreed(self.journal)), (held, hidden or {}, notes or {}, {}))

    def times(self, world, kind):
        told, start = [event for event in read_lines(self.folder / "events.ndjson") if event["kind"] == kind], START
        return [tuple((int(event[clock]) - start) // 1000 for clock in ("effectiveMs", "observedMs", "admittedMs")) for event in told]

    def test_seven_late_answers_of_ecdysis_itself_book_to_the_amounts_worked_out_by_hand(self):
        self.journal, self.left_out = self.booked(read(ANSWERS))
        self.assertEqual(classes(self.journal), {
            "asset:cash": 95_840, "asset:stock": 5360, "revenue:goods": -1200, "revenue:gain": -500, "revenue:support": -100, "expense:goods": 800, "equity:unidentified": 600 - 800, "equity:opening": -100_000})
        self.assertEqual(self.held(), {"fuel tank:pilot-1": 50, "ore hold:pilot-1": 2, "ore locker:aurora": 6, "water locker:aurora": 4})
        self.assertEqual((self.early(), self.noted(), disagreed(self.journal)), ({}, {self.OPEN: 1}, {}))
        self.assertEqual(closing(read(ANSWERS))["cr", "expense:market_purchase"], -1400)
        self.told()

    def test_a_sale_is_dated_when_it_first_showed_and_known_when_its_answer_came(self):
        for look, times in ("before", (4, 6, 6)), ("with", (4, 5, 5)), ("after", (5, 5, 6)):
            world = self.stocked()
            self.late(world, "spacemolt/sell", self.SALE, look, *Said.loose("pilot-1", 2000, ore=-5))
            self.stands(world, {"asset:cash": 51_000, "revenue:goods": -2000, "expense:goods": 1000}, {})
            self.assertEqual(self.times(world, "sell"), [times])

    def test_goods_that_ecdysis_books_with_the_answer_belong_to_money_that_shows_later(self):
        fill = {"counterparty": "vega", "quantity": 5, "price_each": 4, "subtotal": 20, "reserve_bonus": 1}
        for bonus in 0, 1:
            world = self.stocked()
            self.late(world, "spacemolt/sell", {**self.SALE, "fills": [{**fill, "reserve_bonus": bonus}]}, "after", *Said.loose("pilot-1", 2000 + 100 * bonus), rule=[(self.SOLD, ORE, "item:ore", 5)])
            self.stands(world, {"asset:cash": 51_000 + 100 * bonus, "revenue:goods": -2000, "revenue:support": -100 * bonus, "expense:goods": 1000}, {})
            self.assertEqual({entry["at"].get("party") for entry in self.journal if entry["kind"] == "sell"}, {"vega"})

    def test_a_sale_that_ecdysis_books_with_its_answer_stays_as_it_is(self):
        world, fill = self.stocked(), {"counterparty": "vega", "quantity": 5, "price_each": 4, "subtotal": 20, "reserve_bonus": 1}
        self.late(world, "spacemolt/sell", {**self.SALE, "fills": [fill]}, None, rule=[(PAID, "revenue:market_sale", "cr", 2100), (self.SOLD, ORE, "item:ore", 5)])
        self.stands(world, {"asset:cash": 51_100, "revenue:goods": -2000, "revenue:support": -100, "expense:goods": 1000}, {})
        self.assertEqual(({entry["at"].get("party") for entry in self.journal if entry["kind"] == "sell"}, self.times(world, "sell")), ({"vega"}, [(5, 5, 5)]))

    def test_what_ecdysis_books_of_an_answer_that_no_reading_confirms_is_still_told_apart(self):
        world, details = self.stocked(), {"item_id": "water", "order_id": "order-9", "quantity": 11, "quantity_filled": 1, "quantity_listed": 10, "price_each": 9, "listing_fee": 1, "remaining_escrowed": 90, "total_spent": 9}
        self.late(world, self.BUY, details, None, rule=[(Fills.BID, PAID, "cr", 9000), (self.SPENT, PAID, "cr", 1000)], item_id="water", quantity=11, price_each=9)
        self.stands(world, {"asset:cash": 39_000, "asset:restricted": 9000, "asset:stock": 1900, "expense:fee": 100}, {"ore hold:pilot-1": 5, "water locker:aurora": 1}, {("locker:aurora:pilot-1", "item:water"): 1}, {self.OPEN: 1})

    def test_an_answer_that_ecdysis_books_too_high_is_named_for_its_own_sum_only(self):
        world = self.stocked()
        self.late(world, "spacemolt/sell", self.SALE, None, rule=[(PAID, "revenue:market_sale", "cr", 2000), (self.SOLD, ORE, "item:ore", 5)], last=Said.loose("pilot-1", 300))
        self.stands(world, {"asset:cash": 51_300, "revenue:goods": -2000, "expense:goods": 1000, "equity:unidentified": -300}, {})

    def test_money_and_goods_that_show_one_after_the_other_are_one_sale(self):
        for first, second in ({"cr": 2000}, {"ore": -5}), ({"ore": -5}, {"cr": 2000}):
            world = self.stocked()
            asked = world.ask("spacemolt/sell")
            for moved in first, second:
                world.fact("pilot-1", "observed", {}, Said.loose("pilot-1", **moved))
            world.fact("pilot-1", "signal", {"signal": "command_resolved", "detail": {**asked, "outcome": "acknowledged", "details": self.SALE}}, [], seen=False)
            self.stands(world, {"asset:cash": 51_000, "revenue:goods": -2000, "expense:goods": 1000}, {})
            self.assertEqual(self.times(world, "sell"), [(4, 6, 6)])
            between = START + 4500
            self.journal, self.left_out = self.booked(world.tables(until=between, snapshot=between), world.tables(begin=between))
            self.assertEqual((disagreed(self.journal), self.noted(), self.times(world, "sell")), ({}, {}, [(4, 6, 6)]))

    def test_goods_that_only_changed_their_place_beside_a_late_sale_stay_together(self):
        stored = (self.LOCKER, "equity:unattributed:ore", "item:ore", 3, "audit_adjustment")
        for sold, sums, found in (
            (2, {"asset:cash": 49_800, "asset:stock": 600, "revenue:goods": -800, "expense:goods": 400}, []),
            (4, {"asset:cash": 50_600, "asset:stock": 200, "revenue:goods": -1600, "expense:goods": 800}, ["2"]),
        ):
            world = self.stocked()
            asked = world.ask("spacemolt/sell")
            world.fact("pilot-1", "observed", {}, [*Said.loose("pilot-1", 400 * sold, ore=-5), stored])
            world.fact("pilot-1", "signal", {"signal": "command_resolved", "detail": {**asked, "outcome": "acknowledged", "details": {"item_id": "ore", "quantity_sold": sold, "total_earned": 4 * sold}}}, [], seen=False)
            self.stands(world, sums, {"ore locker:aurora": 3})
            self.assertEqual([part["units"] for event in read_lines(self.folder / "events.ndjson") if event["kind"] == "gap" for part in event["data"]["goods"]], found)

    def test_messages_beside_a_late_answer_are_told_once_and_not_with_its_trade(self):
        world = self.stocked()
        asked, fill = world.ask("spacemolt/sell"), {"side": "sell", "itemId": "water", "quantity": 1, "priceEach": 3, "counterpartyPilotId": "kestrel"}
        world.fact("pilot-1", "observed", {}, Said.loose("pilot-1", 2000, ore=-5))
        world.fact("pilot-1", "signal", {"signal": "command_resolved", "detail": {**asked, "outcome": "acknowledged", "details": {**self.SALE, "fills": [{"counterparty": "vega", "quantity": 5, "price_each": 4}]}},
                                         "events": [{"name": "exchange_fill", "detail": fill}, {"name": "pirate_destroyed", "detail": {"creditsEarned": 7}}]}, Said.loose("pilot-1", 700), seen=False)
        self.stands(world, {"asset:cash": 51_700, "revenue:goods": -2000, "expense:goods": 1000, "revenue:service": -700}, {})
        self.assertEqual([entry["at"].get("party") for entry in self.journal if entry["kind"] in ("sell", "earn")], ["vega", None])

    def test_money_that_comes_and_goes_with_one_answer_does_not_date_the_trade(self):
        world, details = self.stocked(), {"item_id": "ore", "quantity": 5, "price_each": 4, "quantity_filled": 1, "quantity_listed": 4, "total_earned": 4, "listing_fee": 4}
        self.late(world, self.SELL, details, "after", *Said.loose("pilot-1", ore=-5), rule=[(self.ASKS, self.SOLD, "item:ore", 4)])
        self.stands(world, {"asset:cash": 49_000, "asset:stock": 800, "revenue:goods": -400, "expense:goods": 200, "expense:fee": 400}, {"ore asks:aurora:pilot-1": 4})
        self.assertEqual(self.times(world, "sell"), [(5, 5, 6)])

    def test_what_nobody_saw_of_a_locker_is_booked_before_it_is_seen(self):
        for rule, hidden in ([(self.SOLD, self.LOCKER, "item:ore", 2)], {}), ([], {("locker:aurora:pilot-1", "item:ore"): -2}):
            world = self.stocked(5, 2)
            self.late(world, "spacemolt/sell", {**self.SALE, "from_cargo": 3, "from_storage": 2}, "with", *Said.loose("pilot-1", 2000, ore=-3), rule=rule)
            self.stands(world, {"asset:cash": 51_000, "revenue:goods": -2000, "expense:goods": 1000}, {}, hidden)
            if hidden:
                world.fact("pilot-1", "observed", {}, [("equity:unattributed:ore", self.LOCKER, "item:ore", 2, "audit_adjustment")])
                self.stands(world, {"asset:cash": 51_000, "revenue:goods": -2000, "expense:goods": 1000}, {})

    def test_an_offer_whose_answer_came_late_sets_its_money_and_its_tax_aside(self):
        details = {"item_id": "ore", "quantity": 9, "price_each": 10, "quantity_listed": 9, "total_escrowed": 94, "remaining_escrowed": 94}
        shown = (Fills.BID, self.SPENT, "cr", 9000)
        for look in "before", "with", "after":
            world = self.stocked(0)
            self.late(world, self.BUY, details, look, *Said.loose("pilot-1", -9400), rule=[shown], item_id="ore", quantity=9, price_each=10)
            self.stands(world, {"asset:cash": 40_600, "asset:restricted": 9400}, {}, {("bids:pilot-1", "cr"): 400})
            Offers.taken(self, world, 4)
            self.stands(world, {"asset:cash": 40_600, "asset:restricted": 5222, "asset:stock": 4178}, {"ore locker:aurora": 4}, {("bids:pilot-1", "cr"): 222})
        world = self.stocked(0)
        self.late(world, self.BUY, details, "after", *Said.loose("pilot-1", -9400), (Fills.BID, "equity:unattributed", "cr", 9000, "audit_adjustment"))
        self.stands(world, {"asset:cash": 40_600, "asset:restricted": 9400}, {}, {("bids:pilot-1", "cr"): 400})

    def test_an_offer_that_was_partly_filled_and_answered_late(self):
        details = {"item_id": "ore", "quantity": 9, "price_each": 10, "quantity_filled": 4, "quantity_listed": 5, "total_spent": 33.42, "remaining_escrowed": 52.22, "listing_fee": 1}
        for more, args, where in ({}, {}, "hold:pilot-1"), ({"delivered_to_storage": 4}, {}, "locker:aurora"), ({}, {"deliver_to": "storage"}, "locker:aurora"):
            world = self.stocked(0)
            goods = {"ore": 4} if where.startswith("hold") else {}
            rule = [(Fills.BID, self.SPENT, "cr", 5000), *([] if goods else [(self.LOCKER, self.MADE, "item:ore", 4)])]
            self.late(world, self.BUY, {**details, **more}, "with", *Said.loose("pilot-1", -8664, **goods), rule=rule, item_id="ore", quantity=9, price_each=10, **args)
            self.stands(world, {"asset:cash": 41_336, "asset:restricted": 5222, "asset:stock": 3342, "expense:fee": 100}, {f"ore {where}": 4}, {("bids:pilot-1", "cr"): 222})

    def test_goods_that_were_offered_and_answered_late_wait_at_the_market(self):
        details = {"item_id": "ore", "quantity": 5, "price_each": 9, "quantity_filled": 1, "quantity_listed": 4, "from_cargo": 3, "from_storage": 2, "total_earned": 9, "listing_fee": 1}
        for look in "before", "with", "after":
            world = self.stocked(5, 2)
            self.late(world, self.SELL, details, look, *Said.loose("pilot-1", 800, ore=-3), rule=[(self.ASKS, self.SOLD, "item:ore", 4), (self.SOLD, self.LOCKER, "item:ore", 2)], item_id="ore", quantity=5, price_each=9)
            self.stands(world, {"asset:cash": 49_800, "asset:stock": 800, "revenue:goods": -900, "expense:goods": 200, "expense:fee": 100}, {"ore asks:aurora:pilot-1": 4})

    def test_a_late_answer_that_names_only_the_whole_offer_still_moves_its_goods(self):
        for look in "before", "with", "after":
            world = self.stocked()
            self.late(world, self.SELL, {"item_id": "ore", "quantity": 5, "price_each": 9, "listing_fee": 1}, look, *Said.loose("pilot-1", -100, ore=-5), rule=[(self.ASKS, self.SOLD, "item:ore", 5)], item_id="ore", quantity=5, price_each=9)
            self.stands(world, {"asset:cash": 48_900, "asset:stock": 1000, "expense:fee": 100}, {"ore asks:aurora:pilot-1": 5})

    def test_a_cancelled_offer_gives_back_its_money_and_its_tax_whenever_the_answer_came(self):
        falls = ("equity:unattributed", Fills.BID, "cr", 9000, "audit_adjustment")
        for look in "before", "with", "after":
            world = self.stocked(0)
            Offers.bid(self, world)
            self.late(world, self.UNDO, {"order_id": "order-9", "returned_credits": 94}, look, *Said.loose("pilot-1", 9400), last=[falls])
            self.stands(world, {"asset:cash": 50_000}, {})

    def test_goods_of_a_cancelled_offer_go_back_whenever_the_answer_came(self):
        back = {"order_id": "order-9", "returned_items": {"item_id": "ore", "quantity": 5}}
        falls = ("equity:unattributed:ore", self.ASKS, "item:ore", 5, "audit_adjustment")
        for more, account, place in ({}, self.LOCKER, "locker:aurora"), ({"delivered_to": "storage"}, self.LOCKER, "locker:aurora"), ({"delivered_to": "cargo"}, ORE, "hold:pilot-1"):
            for seen in True, False:
                world = self.stocked()
                world.fact("pilot-1", "command", world.command("spacemolt_market", "create_sell_order", item_id="ore", quantity=5, quantity_listed=5), [(self.ASKS, ORE, "item:ore", 5, "internal_transfer")])
                self.late(world, self.UNDO, {**back, **more}, "after", *([(account, "equity:unattributed:ore", "item:ore", 5, "audit_adjustment")] if seen else []), last=[falls])
                if seen or place.startswith("locker"):
                    self.stands(world, {"asset:cash": 49_000, "asset:stock": 1000}, {f"ore {place}": 5}, {} if seen else {(f"{place}:pilot-1", "item:ore"): 5})
                else:
                    self.ends(world)
                    self.assertEqual((self.noted(), unexplained(self.journal)), ({self.OPEN: 1}, {"postgres:7/missing": 1000, ("item:ore", "aurora"): 5}))

    def test_an_answer_whose_sums_nobody_saw_explains_nothing(self):
        for money, goods in (1500, -5), (2000, -4), (2000, 0), (0, -5), (-2000, 5):
            world = self.stocked()
            self.late(world, "spacemolt/sell", self.SALE, "before", *Said.loose("pilot-1", money, **({"ore": goods} if goods else {})))
            self.assertNotIn("revenue:goods", self.ends(world))
            gaps = [(event["data"]["how"], int(one.get("units") or one["amount"])) for event in read_lines(self.folder / "events.ndjson") if event["kind"] == "gap" for part in ("cash", "goods") for one in event["data"].get(part, ())]
            self.assertEqual((self.noted(), sorted(gaps)), ({self.OPEN: 1}, sorted(("found" if amount > 0 else "missing", abs(amount)) for amount in (money, goods) if amount)))

    def test_an_answer_takes_its_part_of_a_larger_change_and_leaves_the_rest(self):
        world = self.stocked()
        self.late(world, "spacemolt/sell", {**self.SALE, "quantity_sold": 4}, "with", *Said.loose("pilot-1", 2700, ore=-5))
        self.stands(world, {"asset:cash": 51_700, "revenue:goods": -2000, "expense:goods": 800, "equity:unidentified": 200 - 700}, {})

    def test_an_answer_explains_nothing_from_before_its_command_or_after_the_next_reading(self):
        for first in True, False:
            world, moves = self.stocked(), Said.loose("pilot-1", 2000, ore=-5)
            if first:
                world.fact("pilot-1", "observed", {}, moves)
            self.late(world, "spacemolt/sell", self.SALE, None)
            if not first:
                world.fact("pilot-1", "observed", {}, moves)
            self.assertNotIn("revenue:goods", self.ends(world))
            self.assertEqual(self.noted(), {self.OPEN: 1})

    def test_a_reading_one_millisecond_after_the_command_counts(self):
        for after, named in (1, True), (0, False):
            world = self.stocked()
            asked = world.ask("spacemolt/sell")
            world.at += after - 1000
            world.fact("pilot-1", "observed", {}, Said.loose("pilot-1", 2000, ore=-5))
            world.fact("pilot-1", "signal", {"signal": "command_resolved", "detail": {**asked, "outcome": "acknowledged", "details": self.SALE}}, [], seen=False)
            self.assertEqual((self.ends(world).get("revenue:goods"), self.noted()), (-2000, {}) if named else (None, {self.OPEN: 1}))

    def test_what_another_pilot_does_next_does_not_end_the_search(self):
        world = self.stocked()
        asked = world.ask("spacemolt/sell")
        world.fact("pilot-1", "signal", {"signal": "command_resolved", "detail": {**asked, "outcome": "acknowledged", "details": self.SALE}}, [], seen=False)
        world.fact("pilot-2", "observed", {}, Said.loose("pilot-2", 2000))
        world.fact("pilot-1", "observed", {}, Said.loose("pilot-1", 2000, ore=-5))
        self.stands(world, {"asset:cash": 53_000, "revenue:goods": -2000, "expense:goods": 1000, "equity:unidentified": -2000}, {})

    def test_only_answers_about_own_goods_that_were_done_count(self):
        for more in {"outcome": "refused"}, {"details": {**self.SALE, "faction_order": True}}:
            world = self.stocked()
            self.late(world, "spacemolt/sell", **{"details": self.SALE, "look": "before", **more})
            self.assertEqual((self.ends(world), self.noted()), ({"asset:cash": 49_000, "asset:stock": 1000, "equity:opening": -50_000}, {}))

    def test_two_answers_share_one_reading_and_one_answer_counts_once(self):
        for named in True, False:
            self.shared(named)

    def shared(self, named):
        world = self.stocked()
        asked = [{name: value for name, value in world.ask("spacemolt/sell").items() if named or name != "requestId"} for _ in range(2)]
        for one in asked:
            world.unclear("pilot-1", one)
        for one, units in (asked[0], 2), *[(asked[0], 2)] * named, (asked[1], 3):
            world.fact("pilot-1", "signal", {"signal": "command_resolved", "detail": {**one, "outcome": "acknowledged", "details": {"item_id": "ore", "quantity_sold": units, "total_earned": 4 * units}}}, [], seen=False)
        world.fact("pilot-1", "observed", {}, Said.loose("pilot-1", 2000, ore=-5))
        self.stands(world, {"asset:cash": 51_000, "revenue:goods": -2000, "expense:goods": 1000}, {})

    def test_what_ecdysis_books_with_an_answer_belongs_to_it_before_anything_older(self):
        world, ends = self.stocked(2), {"item_id": "ore", "quantity_sold": 1}
        first, moves = world.ask("spacemolt/sell"), Said.loose("pilot-1", 700, ore=-1)
        world.at += 1000
        second = world.ask("spacemolt/sell")
        world.unclear("pilot-1", first, *moves)
        world.fact("pilot-1", "signal", {"signal": "command_resolved", "detail": {**second, "outcome": "acknowledged", "details": {**ends, "total_earned": 5}}}, [(self.SOLD, ORE, "item:ore", 1, "cash_realized")], seen=False)
        world.fact("pilot-1", "observed", {}, Said.loose("pilot-1", 500))
        world.fact("pilot-1", "signal", {"signal": "command_resolved", "detail": {**first, "outcome": "acknowledged", "details": {**ends, "total_earned": 7}}}, [], seen=False)
        self.stands(world, {"asset:cash": 50_000 - 400 + 1200, "revenue:goods": -1200, "expense:goods": 400}, {})

    def test_an_answer_to_a_command_from_before_the_books_counts_only_if_a_reading_shows_exactly_what_it_says(self):
        shown, open = {"revenue:goods": -3000, "expense:goods": 1000}, {"equity:unidentified": 1000 - 3000}
        part = {"asset:stock": 200, "revenue:goods": -2000, "expense:goods": 800, "equity:unidentified": 200 - 1000}
        for sent, units, total, sums, notes in (60_000, 5, 30, shown, {}), (60_000, 4, 30, open, {self.OPEN: 1}), (60_000, 5, 20, open, {self.OPEN: 1}), (2, 4, 20, open, {self.OPEN: 1}), (1, 4, 20, part, {}):
            world = World(["pilot-1", "pilot-2"], 25_000)
            now, world.at = world.at, START - sent
            asked, world.at = world.ask("spacemolt/sell"), now
            self.bought(world, "ore", 5, 200)
            world.fact("pilot-1", "observed", {}, Said.loose("pilot-1", 3000, ore=-5))
            world.fact("pilot-1", "signal", {"signal": "command_resolved", "detail": {**asked, "outcome": "acknowledged", "details": {"item_id": "ore", "quantity_sold": units, "total_earned": total}}}, [], seen=False)
            self.stands(world, {"asset:cash": 52_000, **{name: amount for name, amount in sums.items() if name != "asset:stock"}}, {}, notes=notes)

    def test_a_late_sale_to_a_pilot_of_ours_is_a_move(self):
        for look in "before", "after":
            world = self.stocked()
            Offers.bid(self, world, pilot="pilot-2", tax=0)
            fills = Fills.fills(("pilot-2", 5, 4))
            self.late(world, "spacemolt/sell", {**self.SALE, "fills": fills}, look, *Said.loose("pilot-1", 2000, ore=-5))
            world.fact("pilot-2", "observed", {"events": Fills.told(("buy", "ore", 5, 4, "pilot-1"))}, [
                (self.SPENT, "asset:escrow:pilot:pilot-2", "cr", 2000, "cash_realized"), ("stock:pilot_storage:pilot-2:aurora:ore", self.MADE, "item:ore", 5, "cash_realized")])
            self.stands(world, {"asset:cash": 50_000 - 1000 - 9000 + 2000, "asset:restricted": 7000, "asset:stock": 1000}, {"ore locker:aurora": 5})

    def test_a_late_sale_to_two_buyers_is_two_sales(self):
        world = self.stocked()
        self.late(world, "spacemolt/sell", {**self.SALE, "fills": Fills.fills(("vega", 2, 4), ("kestrel", 3, 4))}, "before", *Said.loose("pilot-1", 2000, ore=-5))
        self.stands(world, {"asset:cash": 51_000, "revenue:goods": -2000, "expense:goods": 1000}, {})
        self.assertEqual({entry["at"]["party"]: sum(int(move["amount"]) for move in entry["moves"] if move["unit"] == "item:ore") for entry in self.journal if entry["kind"] == "sell"}, {"vega": 2, "kestrel": 3})


class Trips(Small):
    TANK = "stock:ship_tank:{}:fuel".format

    def crew(self, *pilots, order="mine-ore"):
        world = World(pilots or ["pilot-1"], 50_000)
        for pilot in world.pilots:
            world.fact(pilot, "command", world.command("spacemolt", "refuel", fuel=100), [
                ("expense:fuel_purchase", f"asset:pilot_wallet:{pilot}", "cr", 10_000, "cash_realized"),
                (self.TANK(pilot), "revenue:purchase_volume:fuel", "item:fuel", 100, "cash_realized")])
            if order:
                world.assign(pilot, order)
        return world

    def flies(self, world, units, pilot="pilot-1"):
        return world.fact(pilot, "command", world.command("spacemolt", "travel"), [("expense:fuel_burn:fuel", self.TANK(pilot), "item:fuel", units, "cash_realized")])

    @staticmethod
    def wins(world, by="extraction_volume", pilot="pilot-1", more=(), **goods):
        return world.fact(pilot, "command", world.command("spacemolt", "mine"), [
            *((f"stock:pilot_cargo:{pilot}:{item}", f"revenue:{by}:{item}", f"item:{item}", units, "cash_realized") for item, units in goods.items()), *more])

    @staticmethod
    def stores(pilot="pilot-1", **goods):
        return [(f"stock:lockbox:aurora:{item}", f"stock:pilot_cargo:{pilot}:{item}", f"item:{item}", units, "internal_transfer") for item, units in goods.items()]

    def unloads(self, world, pilot="pilot-1", **goods):
        return world.fact(pilot, "command", world.command("spacemolt_storage", "faction_deposit"), self.stores(pilot, **goods))

    @staticmethod
    def earns(world, amount):
        return world.fact("pilot-1", "command", world.command("spacemolt", "complete_mission"), [(PAID, "revenue:mission_or_bounty", "cr", amount, "cash_realized")])

    def told(self, *kinds):
        return [event for event in read_lines(self.folder / "events.ndjson") if event["kind"] in kinds]

    def costs(self, world, bids=()):
        tables = world.tables()
        if bids:
            book = {"bids": [{"qty": str(units), "itemId": item, "priceCenti": str(price)} for item, units, price in bids]}
            tables["market_books"] = [{"base_id": "borealis", "observed_at_ms": str(START), "book_json": book}]
        self.journal, self.left_out = self.booked(tables)
        self.assertEqual(disagreed(self.journal), {})
        self.assertEqual(held_by_gaiap(self.journal, self.left_out), some(world.held))
        sums = classes(self.journal)
        self.assertEqual(sums.pop("equity:opening"), -50_000 * len(world.pilots))
        cash, stores = sums.pop("asset:cash"), stock(self.journal)
        self.assertEqual(sums.pop("asset:stock", 0), sum(stores.values()))
        self.assertEqual(cash + sum(stores.values()) + sum(sums.values()), 50_000 * len(world.pilots))
        return stores, sums

    def test_goods_share_what_their_trip_cost(self):
        world = self.crew()
        self.flies(world, 30)
        self.wins(world, ore=24)
        self.wins(world, gas=16)
        self.flies(world, 20)
        self.unloads(world, ore=24, gas=16)
        self.assertEqual(self.costs(world), ({"fuel": 5000, "ore": 3000, "gas": 2000}, {}))
        self.assertEqual(self.held(), {"fuel tank:pilot-1": 50, "ore aurora": 24, "gas aurora": 16})
        begin, landing = self.told("begin", "yield")
        self.assertEqual((begin["id"], begin["at"]["purpose"], begin["data"]), ("postgres:4/trip", "mine-ore", {"as": "run"}))
        self.assertEqual((landing["id"], landing["at"]["lot"], landing["at"]["actor"], landing["evidence"]), ("postgres:8/land", "trip:postgres:4", "pilot-1", ["postgres:5", "postgres:6", "postgres:8"]))

    def test_goods_without_a_price_take_no_cost_beside_goods_with_one(self):
        world = self.crew()
        self.flies(world, 50)
        self.wins(world, crystal=10, gravel=40)
        self.unloads(world, crystal=10, gravel=40)
        self.assertEqual(self.costs(world, [("crystal", 10, 1000)]), ({"fuel": 5000, "crystal": 5000}, {}))

    def test_what_a_trip_earns_takes_part_in_the_sharing(self):
        world = self.crew()
        self.flies(world, 46)
        self.earns(world, 20_000)
        self.wins(world, ore=5)
        self.unloads(world, ore=5)
        self.assertEqual(self.costs(world, [("ore", 5, 600)]), ({"fuel": 5400, "ore": 600}, {"revenue:service": -20_000, "expense:fuel": 4000}))
        self.assertEqual([event["at"].get("lot") for event in self.told("earn")], ["trip:postgres:4"])

    def test_every_way_to_win_goods_and_every_cost_of_a_trip_count(self):
        world = self.crew()
        for item, units in ("round", 10), ("kit", 10):
            self.bought(world, item, units, 100)
        world.fact("pilot-1", "command", world.command("spacemolt", "use_item"), [("expense:consumables:kit", "stock:pilot_cargo:pilot-1:kit", "item:kit", 4, "cash_realized")])
        self.flies(world, 10)
        self.wins(world, "combat_salvage", scrap=3, more=[("expense:combat_ammo:round", "stock:pilot_cargo:pilot-1:round", "item:round", 5, "cash_realized")])
        self.wins(world, "salvage_scrap", steel=2)
        self.wins(world, ore=1)
        world.fact("pilot-1", "command", world.command("spacemolt", "pay_crew"), [("expense:crew_payroll", PAID, "cr", 100, "cash_realized")])
        world.fact("pilot-1", "observed", {"events": [{"name": "trade_offer_received", "detail": {"tradeId": "pass-1", "offererId": "vega", "offerSafePassage": True}}]}, [])
        world.fact("pilot-1", "command", {**world.command("spacemolt_transfer", "trade_accept", paid_credits=2, pass_until_tick=9), "args": {"trade_id": "pass-1"}}, [("expense:player_trade", PAID, "cr", 200, "cash_realized")])
        world.fact("pilot-1", "command", world.command("spacemolt", "repair"), [("expense:hull_repair", PAID, "cr", 700, "cash_realized")])
        self.unloads(world, scrap=3)
        self.assertEqual(self.costs(world), ({"fuel": 9000, "round": 500, "kit": 600, "scrap": 1100, "steel": 733, "ore": 367}, {"expense:upkeep": 700}))
        ways = Counter({(move["from"]["account"], move["unit"]): int(move["amount"]) for entry in self.journal for move in entry["moves"] if move["from"]["account"].startswith("in:") and entry["kind"] == "yield"})
        self.assertEqual(ways, {("in:looted", "item:scrap"): 3, ("in:salvaged", "item:steel"): 2, ("in:mined", "item:ore"): 1})

    def test_a_second_landing_takes_what_was_spent_since_the_first(self):
        world = self.crew()
        for fuel, ore in (10, 10), (5, 3):
            self.flies(world, fuel)
            self.wins(world, ore=ore)
            self.unloads(world, ore=ore)
        self.flies(world, 3)
        self.assertEqual(self.costs(world), ({"fuel": 8200, "ore": 1500}, {"asset:wip": 300}))
        world.round("pilot-1")
        self.assertEqual(self.costs(world), ({"fuel": 8200, "ore": 1500}, {"expense:fuel": 300}))
        self.assertEqual([event["at"]["lot"] for event in self.told("yield", "close")], ["trip:postgres:4", "trip:postgres:7", "trip:postgres:10"])

    def test_what_a_fact_holds_for_another_order_is_on_no_trip(self):
        other = "sell-water"
        for parts, stores, rest, on in (
            ({10: other}, {"fuel": 7000, "ore": 2000}, {"expense:fuel": 1000}, ["11"]), ({10: None}, {"fuel": 7000, "ore": 3000}, {}, ["11"]),
            ({20: None}, {"fuel": 7000, "ore": 1000}, {"expense:fuel": 2000}, ["11"]), ({20: other, 10: other}, {"fuel": 7000}, {"expense:fuel": 3000}, []),
            ({8: other}, {"fuel": 7000, "ore": 3000}, {}, ["3"]), ({8: None}, {"fuel": 7000, "ore": 3000}, {}, ["11"]),
            ({8: other, 3: other}, {"fuel": 7000}, {"expense:fuel": 3000}, []), ({8: None, 3: None}, {"fuel": 7000, "ore": 3000}, {}, ["11"]),
            ({8: other, 10: None}, {"fuel": 7000, "ore": 2000}, {"expense:fuel": 1000}, ["3"]), ({8: None, 3: None, 10: other}, {"fuel": 7000}, {"expense:fuel": 3000}, []),
        ):
            world = self.crew()
            self.flies(world, 20)
            self.wins(world, ore=8, more=[("expense:fuel_burn:fuel", self.TANK("pilot-1"), "item:fuel", 10, "cash_realized"), (ORE, "revenue:extraction_volume:ore", "item:ore", 3, "cash_realized")])
            for _, row in world.postings:
                row["order_id"] = parts.get(abs(int(row["delta_scaled"])), row["order_id"])
            self.unloads(world, ore=11)
            self.assertEqual(self.costs(world), (stores, rest), parts)
            self.assertEqual([event["data"]["goods"][0]["units"] for event in self.told("yield")], on, parts)
            self.assertEqual(len(self.told("begin")), len(on), parts)

    def test_what_no_pilot_did_is_on_no_trip(self):
        world = self.crew()
        world.orders[None] = "mine-ore"
        for kind, moves in ("assigned", []), ("command", [
            ("expense:fuel_burn:fuel", self.TANK("pilot-1"), "item:fuel", 10, "cash_realized"), ("stock:lockbox:aurora:ore", "revenue:extraction_volume:ore", "item:ore", 5, "cash_realized")]), ("cycle_marked", []):
            world.fact(None, kind, {}, moves, seen=False)
        self.assertEqual((self.costs(world), self.told("yield")), (({"fuel": 9000}, {"expense:fuel": 1000}), []))

    def test_a_cost_that_nobody_could_explain_at_first_is_on_no_trip(self):
        for fuel in 10, 0:
            world, asked = self.crew(), None
            if fuel:
                self.flies(world, fuel)
            asked = world.ask("spacemolt/pay_crew")
            world.unclear("pilot-1", asked, ("equity:unattributed", PAID, "cr", 300, "audit_adjustment"))
            self.wins(world, ore=5)
            world.answer("pilot-1", asked, {}, "expense:crew_payroll", "expense", 300)
            self.unloads(world, ore=5)
            self.assertEqual(self.costs(world), ({"fuel": 10_000 - 100 * fuel, **({"ore": 1000} if fuel else {})}, {"expense:labor": 300}))

    def test_a_reward_that_nobody_could_explain_at_first_is_on_no_trip(self):
        world = self.crew()
        self.flies(world, 15)
        asked = world.ask("spacemolt/complete_mission")
        world.unclear("pilot-1", asked, (PAID, "equity:unattributed", "cr", 300, "audit_adjustment"))
        self.wins(world, ore=5)
        world.answer("pilot-1", asked, {}, "revenue:mission_or_bounty", "income", 300, (PAID, "revenue:mission_or_bounty", "cr", 500, "cash_realized"))
        self.unloads(world, ore=5)
        self.assertEqual(self.costs(world, [("ore", 5, 200)]), ({"fuel": 8500, "ore": 1000}, {"revenue:service": -800, "expense:fuel": 500}))
        self.assertEqual([(event["effectiveMs"], event["at"].get("lot")) for event in self.told("earn")], [(str(START + 5000), None), (str(START + 7000), "trip:postgres:4")])

    def test_other_goods_of_the_same_kind_do_not_end_the_trip(self):
        world = self.crew("pilot-1", "pilot-2")
        world.fact("pilot-1", "command", world.command("spacemolt_ship", "install_mod"), [("expense:ship_fitting:scanner", "equity:opening_balance:scanner", "item:scanner", 1, "starter_capital")])
        world.fact("pilot-2", "command", {}, [("stock:pilot_cargo:pilot-2:scanner", "equity:opening_balance:scanner", "item:scanner", 1, "starter_capital")])
        self.flies(world, 10)
        self.wins(world, "combat_salvage", scanner=1)
        world.fact("pilot-1", "command", world.command("spacemolt_ship", "uninstall_mod"), [("stock:pilot_cargo:pilot-1:scanner", "expense:ship_fitting:scanner", "item:scanner", 1, "internal_transfer")])
        world.fact("pilot-1", "command", world.command("spacemolt_transfer", "trade_accept", partner_id="pilot-2"), [
            ("expense:player_trade", PAID, "cr", 300, "cash_realized"), ("stock:pilot_cargo:pilot-1:scanner", "revenue:player_trade_volume:scanner", "item:scanner", 1, "cash_realized")])
        world.fact("pilot-2", "command", world.command("spacemolt_transfer", "trade_accept", partner_id="pilot-1"), [
            ("asset:pilot_wallet:pilot-2", "revenue:player_trade", "cr", 300, "cash_realized"), ("expense:player_trade_volume:scanner", "stock:pilot_cargo:pilot-2:scanner", "item:scanner", 1, "cash_realized")])
        self.flies(world, 5)
        world.round("pilot-1")
        self.booked(world.tables())
        self.assertEqual([(event["id"], event["data"]["goods"]) for event in self.told("yield")], [
            ("postgres:15/land", [{"item": "scanner", "units": "1", "place": "hold:pilot-1", "how": "looted"}])])

    def test_what_is_seen_with_the_mark_belongs_to_the_round_that_it_ends(self):
        for goods, rest in ({"ore": 5}, {}), ({}, {"expense:fuel": 1000}):
            world = self.crew()
            self.flies(world, 4)
            self.wins(world, **goods or {"gas": 1})
            if not goods:
                self.unloads(world, gas=1)
            self.flies(world, 5)
            world.fact("pilot-1", "cycle_marked", {}, [
                ("expense:fuel_burn:fuel", self.TANK("pilot-1"), "item:fuel", 5, "cash_realized"),
                *([(ORE, "revenue:extraction_volume:ore", "item:ore", 2, "cash_realized")] if goods else [])])
            self.assertEqual(self.costs(world), ({"fuel": 8600, **({"ore": 1400} if goods else {"gas": 400})}, rest))
            seen = {move["unit"] for entry in counted(self.journal).values() for move in entry["moves"]}
            self.assertEqual("item:ore" in seen, bool(goods))
            self.assertEqual(self.held("hold"), {"ore hold:pilot-1": 7} if goods else {})

    def test_a_pilot_who_is_first_seen_after_a_landing_did_not_have_the_goods_before(self):
        world = World([], 0)
        world.orders["pilot-1"] = "mine-ore"
        world.fact("pilot-1", "assigned", {}, [], seen=False)
        for moves in [(self.TANK("pilot-1"), "equity:opening_balance:fuel", "item:fuel", 20, "starter_capital")], [
            ("expense:fuel_burn:fuel", self.TANK("pilot-1"), "item:fuel", 10, "cash_realized"), (ORE, "revenue:extraction_volume:ore", "item:ore", 5, "cash_realized")]:
            world.fact("pilot-1", "command", world.command("spacemolt", "mine"), moves, seen=False)
        world.round("pilot-1")
        journal, left_out = self.booked(world.tables())
        self.assertEqual((held_by_gaiap(journal, left_out), disagreed(journal)), (some(world.held), {}))
        self.assertEqual([entry["kind"] for entry in journal if "item:ore" in json.dumps(entry)], ["yield", "count"])

    def test_a_count_waits_until_it_is_known_what_landed(self):
        world = self.crew()
        self.flies(world, 10)
        world.fact("pilot-1", "command", world.command("spacemolt", "mine"), [(ORE, "revenue:extraction_volume:ore", "item:ore", 5, "cash_realized")], known=world.at + 60_000)
        world.round("pilot-1")
        self.flies(world, 1)
        self.assertEqual(self.costs(world)[0], {"fuel": 8900, "ore": 1000})
        self.assertEqual([entry["id"] for entry in self.journal if entry["kind"] == "count" and "r2" in entry["id"]], [])

    def test_a_trip_that_brings_nothing_is_a_cost(self):
        world = self.crew()
        self.flies(world, 12)
        self.assertEqual((self.costs(world), self.told("begin")), (({"fuel": 8800}, {"expense:fuel": 1200}), []))
        world.round("pilot-1")
        self.flies(world, 8)
        self.wins(world, ore=2)
        self.unloads(world, ore=2)
        world.round("pilot-1")
        for units, state in ((5, "asset:wip"), (6, "expense:fuel")):
            self.flies(world, units)
            self.assertEqual(self.costs(world), ({"fuel": 8000 - (500 if units == 5 else 1100), "ore": 800}, {"expense:fuel": 1200 + (0 if units == 5 else 500 + 600)} | ({"asset:wip": 500} if units == 5 else {})), state)
            world.round("pilot-1")

    def test_goods_that_go_down_with_their_ship_cost_what_the_trip_cost(self):
        world = self.crew()
        self.flies(world, 10)
        self.wins(world, ore=5)
        world.fact("pilot-1", "ship_lost", {}, [("expense:casualty_or_disposal:ore", ORE, "item:ore", 5, "casualty_writeoff")])
        self.assertEqual(self.costs(world), ({"fuel": 9000}, {"expense:loss": 1000}))

    def test_another_order_ends_the_trip(self):
        for turn in lambda world: world.assign("pilot-1", "haul-water"), lambda world: world.release("pilot-1"):
            world = self.crew()
            self.flies(world, 10)
            self.wins(world, ore=5)
            turn(world)
            self.flies(world, 7)
            self.assertEqual(self.costs(world), ({"fuel": 8300, "ore": 1000}, {"expense:fuel": 700}))
            self.assertEqual([(event["kind"], event["effectiveMs"]) for event in self.told("yield")], [("yield", str(START + 6000))])

    def test_a_store_that_is_read_for_another_order_does_not_end_the_trip(self):
        world = self.crew()
        self.flies(world, 10)
        then = world.at + 1
        self.flies(world, 20)
        self.wins(world, ore=5)
        self.unloads(world, ore=5)
        world.assign("pilot-1", "count-stores")
        reading = world.inspect("pilot-1")
        world.post(f"station-storage:aurora:{reading}", None, then, None, [
            ("expense:station_mro_volume:aurora:ore", "stock:lockbox:aurora:ore", "item:ore", 1, "station_mro_accrual"),
            ("stock:lockbox:aurora:ore", "expense:station_mro_volume:aurora:ore", "item:ore", 1, "station_mro_accrual")])
        self.assertEqual(self.costs(world), ({"fuel": 7000, "ore": 3000}, {}))

    def test_the_same_order_given_again_or_a_fact_without_one_does_not_end_the_trip(self):
        world = self.crew()
        self.flies(world, 10)
        world.assign("pilot-1", "mine-ore")
        world.mark(world.drift("pilot-1", 1), order_id=None)
        self.wins(world, ore=5)
        self.unloads(world, ore=5)
        self.assertEqual(self.costs(world), ({"fuel": 9000, "ore": 1000}, {"equity:unidentified": -1}))

    def test_a_trip_that_may_have_begun_before_the_books_gives_no_cost(self):
        world = self.crew(order=None)
        world.orders["pilot-1"] = "mine-ore"
        for fuel in 10, 20:
            self.flies(world, fuel)
            self.wins(world, ore=5)
            self.unloads(world, ore=5)
            world.round("pilot-1")
        self.assertEqual(self.costs(world), ({"fuel": 7000, "ore": 2000}, {"expense:fuel": 1000}))
        self.assertEqual([event["at"]["lot"] for event in self.told("yield")], ["trip:postgres:7"])

    def test_the_first_trip_of_a_pilot_who_joined_later_has_all_its_costs(self):
        world = World(["pilot-1"], 50_000)
        world.at += 2 * HOUR
        world.orders["pilot-2"] = "mine-ore"
        world.fact("pilot-2", "observed", {}, [(self.TANK("pilot-2"), "equity:unattributed:fuel", "item:fuel", 50, "starter_capital")])
        self.flies(world, 10, "pilot-2")
        self.wins(world, pilot="pilot-2", ore=5)
        self.unloads(world, "pilot-2", ore=5)
        journal, _ = self.booked(world.tables())
        self.assertEqual([event["at"]["lot"] for event in self.told("yield")], ["trip:postgres:3"])
        self.assertEqual(disagreed(journal), {})

    def test_goods_that_come_and_go_in_one_moment_are_on_no_trip(self):
        world = self.crew()
        self.flies(world, 10)
        self.wins(world, ore=5, more=self.stores(ore=5))
        self.assertEqual((self.costs(world), self.told("yield")), (({"fuel": 9000}, {"expense:fuel": 1000}), []))
        self.wins(world, ore=5)
        self.wins(world, ore=3, more=self.stores(ore=8))
        self.assertEqual(self.costs(world), ({"fuel": 9000, "ore": 1000}, {}))
        self.assertEqual({event["id"]: event["data"]["goods"][0]["units"] for event in self.told("yield", "gain")}, {"postgres:5/gain": "5", "postgres:7/land": "5", "postgres:7/gain": "3"})

    def test_goods_on_a_trip_that_still_runs_are_named_and_not_missed(self):
        world = self.crew()
        self.flies(world, 10)
        self.wins(world, ore=5)
        self.assertEqual(self.costs(world), ({"fuel": 9000}, {"asset:wip": 1000}))
        self.assertEqual(self.left_out["on_trips"], [{"lot": "trip:postgres:4", "place": "hold:pilot-1", "unit": "item:ore", "amount": "5"}])
        self.assertEqual({move["unit"] for entry in counted(self.journal).values() for move in entry["moves"]} & {"item:ore"}, set())

    def test_goods_that_another_pilot_takes_first_have_landed(self):
        world = self.crew("pilot-1", "pilot-2")
        self.flies(world, 10)
        self.wins(world, ore=5)
        world.fact("pilot-2", "command", {**world.command("spacemolt_transfer", "trade_accept", partner_id="pilot-1")}, [
            ("expense:player_trade", "asset:pilot_wallet:pilot-2", "cr", 300, "cash_realized"),
            ("stock:pilot_cargo:pilot-2:ore", "revenue:player_trade_volume:ore", "item:ore", 5, "cash_realized")])
        world.fact("pilot-1", "command", world.command("spacemolt_transfer", "trade_accept", partner_id="pilot-2"), [
            (PAID, "revenue:player_trade", "cr", 300, "cash_realized"), ("expense:player_trade_volume:ore", ORE, "item:ore", 5, "cash_realized")])
        self.assertEqual(self.costs(world), ({"fuel": 19_000, "ore": 1000}, {}))
        self.assertEqual((self.held("hold"), [event["id"] for event in self.told("yield", "move")]), ({"ore hold:pilot-2": 5}, ["postgres:9/land", "postgres:10/give/postgres:9"]))

    def test_what_a_scrapped_ship_leaves_was_not_won_on_a_trip(self):
        world = self.crew()
        self.flies(world, 10)
        world.fact("pilot-1", "command", world.command("spacemolt_ship", "scrap_ship", ship_id="ship-9"), [("stock:pilot_cargo:pilot-1:steel", "revenue:salvage_scrap:steel", "item:steel", 4, "cash_realized")])
        self.assertEqual((self.costs(world), self.told("yield", "begin")), (({"fuel": 9000}, {"expense:fuel": 1000}), []))

    def test_random_crews_book_what_an_independent_count_says(self):
        landed = Counter()
        for seed in range(100):
            crew = Crew(seed)
            with self.subTest(seed=seed):
                stores, sums = self.costs(crew)
                want = crew.expected()
                self.assertEqual((stores.get("ore", 0), stores.get("fuel", 0), sums), want)
                self.assertEqual(sum(int(one["amount"]) for one in self.left_out["on_trips"]), crew.aloft())
                landed.update(event["kind"] for event in self.told("yield", "close"))
        self.assertGreater(min(landed["yield"], landed["close"]), 40)


class Handed(Small):
    GIVE, TAKE, CHEST = "spacemolt_storage/deposit", "spacemolt_storage/withdraw", "asset:faction_treasury"
    STORE, LOCKER = "stock:lockbox:aurora:ore", "stock:pilot_storage:pilot-1:aurora:ore"
    ONE, TWO, SHELF, BOX = "wallet:pilot-1", "wallet:pilot-2", "aurora", "locker:aurora:pilot-1"
    HELD = {"asset:cash": 24_000, "asset:stock": 1000, "equity:opening": -25_000}
    late, times = Late.late, Late.times

    def full(self):
        world = World(["pilot-1", "pilot-2"], 10_000)
        world.fact(None, "command", {}, [(self.CHEST, "equity:opening_balance", "cr", 5000, "starter_capital")], seen=False)
        self.bought(world, "ore", 5, 200)
        world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit"), [(self.LOCKER, ORE, "item:ore", 2, "internal_transfer")])
        return world

    def moved(self):
        told = [event for event in read_lines(self.folder / "events.ndjson") if event["kind"] == "move"][1:]
        return [(int(part.get("units") or part["amount"]), part["place"], event["data"]["to"]["place"])
                for event in told for part in (*event["data"].get("goods", ()), *event["data"].get("cash", ()))]

    def stands(self, world, moves, hidden=None, sums=None, notes=None):
        self.assertEqual(self.ends(world), sums or self.HELD)
        self.assertEqual((self.moved(), self.early(), self.noted(), disagreed(self.journal)), (moves, hidden or {}, notes or {}, {}))

    def test_what_a_late_answer_moves_is_one_move_from_place_to_place(self):
        ore, cash = {"item_id": "ore", "quantity": 1}, {"item_id": "credits", "quantity": 5}
        parts = {"items": [ore, ore]}, {"results": [ore, {**ore, "quantity": 9, "success": False}, ore]}
        cases = [
            (self.GIVE, {"target": "faction", **cash}, {"amount": 5}, {"cr": -500}, ((500,), self.ONE, "treasury")),
            (self.TAKE, {"target": "faction", **cash}, {"amount": 5}, {"cr": 500}, ((500,), "treasury", self.ONE)),
            (self.GIVE, {"target": "faction", **ore}, ore, {"ore": -1}, ((1,), "hold:pilot-1", self.SHELF)),
            (self.GIVE, {"target": "self", "source": "cargo", **ore}, ore, {"ore": -1}, ((1,), "hold:pilot-1", self.BOX)),
            (self.GIVE, {"target": "self", **parts[0]}, parts[1], {"ore": -2}, ((1, 1), "hold:pilot-1", self.BOX)),
            (self.TAKE, {"target": "self", **ore}, ore, {"ore": 1}, ((1,), self.BOX, "hold:pilot-1")),
            (self.GIVE, {"target": "faction", "source": "storage", **ore}, ore, {}, ((1,), self.BOX, self.SHELF)),
        ]
        for name, args, details, shown, (units, giver, taker) in cases:
            unit = "cr" if "cr" in shown else "item:ore"
            hidden = {(place, unit): way * sum(units) for place, way in ((giver, -1), (taker, 1)) if place in ("treasury", self.SHELF, self.BOX)}
            for look in ("before", "with", "after") if shown else (None,):
                with self.subTest(name=name, args=args, look=look):
                    world = self.full()
                    self.late(world, name, details, look, *Said.loose("pilot-1", **shown), **args)
                    self.stands(world, [(part, giver, taker) for part in units], hidden)

    def test_a_later_look_at_the_other_place_finds_nothing_new(self):
        for name, way, account in (self.GIVE, 1, "revenue"), (self.TAKE, -1, "expense"):
            world = self.full()
            self.late(world, name, {"amount": 5}, "before", *Said.loose("pilot-1", -500 * way), target="faction", item_id="credits", quantity=5)
            ends = (self.CHEST, f"{account}:faction_treasury_unattributed")[::way]
            world.fact("pilot-1", "command", world.command("spacemolt_faction", "info"), [(*ends, "cr", 500, "audit_adjustment")])
            self.stands(world, [(500, *(self.ONE, "treasury")[::way])])

    def test_a_late_gift_to_a_pilot_of_ours_is_one_move_and_to_others_it_is_aid(self):
        ore = {"item_id": "ore", "quantity": 1}
        money, goods = ({"credits_sent": 5}, {"cr": -500}, {"credits": 5}), ({**ore, "source": "cargo"}, {"ore": -1}, ore)
        for (details, shown, args), sums, ends in (money, {"asset:cash": 23_500, "expense:aid": 500}, (500, self.ONE, self.TWO)), (goods, {"asset:stock": 800, "expense:aid": 200}, (1, "hold:pilot-1", "hold:pilot-2")):
            for look in "before", "with", "after":
                world = self.full()
                self.late(world, self.GIVE, details, look, *Said.loose("pilot-1", **shown), target="vega", **args)
                self.stands(world, [], sums={**self.HELD, **sums})
                world = self.full()
                self.late(world, self.GIVE, details, look, *Said.loose("pilot-1", **shown), target="pilot-2", **args)
                into, transit = (("asset:pilot_wallet:pilot-2", "asset:transfer_control_in:fleet"), ("cr", 500)) if "cr" in shown else (("stock:pilot_cargo:pilot-2:ore", "stock:gift_transit:aurora:ore"), ("item:ore", 1))
                world.fact("pilot-2", "gift_received", {"events": [{"name": "gift_received", "detail": {"senderId": "pilot-1"}}]}, [(*into, *transit, "internal_transfer")])
                self.stands(world, [ends], {("gift", transit[0]): transit[1]})

    def test_a_move_that_ecdysis_explained_itself_is_told_once(self):
        cash, ore = {"item_id": "credits", "quantity": 5}, {"item_id": "ore", "quantity": 1}
        for args, details, leg, ends in (cash, {"amount": 5}, ("asset:transfer_control_out:treasury", PAID, "cr", 500), (500, self.ONE, "treasury")), (ore, ore, (self.STORE, ORE, "item:ore", 1), (1, "hold:pilot-1", self.SHELF)):
            for look, rule in ("with", []), (None, [leg]):
                world = self.full()
                self.late(world, self.GIVE, details, look, (*leg, "internal_transfer"), rule=rule, last=Said.loose("pilot-1", -700, ore=-2), target="faction", **args)
                self.stands(world, [ends], sums={"asset:cash": 23_300, "asset:stock": 600, "equity:opening": -25_000, "equity:unidentified": 1100})

    def test_a_gap_that_ecdysis_calls_a_gift_stays_apart_from_what_the_other_pilot_got(self):
        world = self.full()
        asked = world.ask(self.GIVE, target="pilot-2", credits=5)
        world.unclear("pilot-1", asked, *Said.loose("pilot-1", -500))
        world.receive("pilot-1", "pilot-2", 500)
        world.answer("pilot-1", asked, {}, "asset:transfer_control_out:fleet", "expense", 500)
        self.stands(world, [], sums={**self.HELD, "asset:restricted": 500, "equity:unidentified": -500})

    def test_who_sees_a_gap_in_the_treasury_is_not_the_one_who_made_it(self):
        world = World(["pilot-1"], 10_000)
        world.fact(None, "command", {}, [(self.CHEST, "equity:opening_balance", "cr", 5000, "starter_capital")], seen=False)
        world.fact("pilot-1", "command", world.command("spacemolt_storage", "deposit"), [
            (self.CHEST, "revenue:faction_treasury_unattributed", "cr", 700, "audit_adjustment"), ("equity:unattributed", PAID, "cr", 300, "audit_adjustment")])
        for _, row in world.postings:
            row["order_id"] = "order-1" if row["pilot_id"] else None
        self.assertEqual(self.ends(world), {"asset:cash": 15_400, "equity:opening": -15_000, "equity:unidentified": -400})
        self.assertEqual({event["id"]: (event["at"], event["data"]["cash"]) for event in read_lines(self.folder / "events.ndjson") if event["kind"] == "gap"}, {
            "postgres:3/missing": ({"place": "aurora", "purpose": "order-1", "actor": "pilot-1"}, [{"place": "wallet:pilot-1", "amount": "300"}]),
            "postgres:3/found/shared": ({}, [{"place": "treasury", "amount": "700"}])})

    def test_an_equal_move_after_the_answer_is_another_move(self):
        world, ore = self.full(), {"item_id": "ore", "quantity": 1}
        self.late(world, self.GIVE, ore, "with", *Said.loose("pilot-1", ore=-1), last=[(self.STORE, ORE, "item:ore", 1, "internal_transfer")], target="faction", **ore)
        self.stands(world, [(1, "hold:pilot-1", self.SHELF)] * 2, {(self.SHELF, "item:ore"): 1})

    def test_a_late_answer_explains_no_more_than_what_moved(self):
        for shown, left in ((-300, 300), (-500, 0), (-800, 300), (500, -500)):
            world = self.full()
            self.late(world, self.GIVE, {"amount": 5}, "before", *Said.loose("pilot-1", shown), target="faction", item_id="credits", quantity=5)
            moves = [(500, self.ONE, "treasury")] if shown in (-500, -800) else []
            sums = some({**self.HELD, "asset:cash": 24_000 - left, "equity:unidentified": left})
            self.stands(world, moves, {("treasury", "cr"): 500} if moves else {}, sums)

    def test_an_answer_that_names_no_target_was_refused_or_is_about_the_treasury_alone_moves_nothing(self):
        for args, outcome in ({}, "acknowledged"), ({"target": "faction"}, "refused"), ({"target": "faction", "source": "faction"}, "acknowledged"):
            world = self.full()
            self.late(world, self.GIVE, {"amount": 5}, "before", *Said.loose("pilot-1", -500), outcome=outcome, item_id="credits", quantity=5, **args)
            self.stands(world, [], sums={**self.HELD, "asset:cash": 23_500, "equity:unidentified": 500})

    def test_goods_from_a_place_that_the_importer_does_not_know_stay_a_gap(self):
        world, ore = self.full(), {"item_id": "ore", "quantity": 1}
        self.late(world, self.GIVE, ore, "before", *Said.loose("pilot-1", ore=-1), target="faction", source="crate", **ore)
        self.stands(world, [], sums={**self.HELD, "asset:stock": 800, "equity:unidentified": 200})


class Pairs(unittest.TestCase):
    def test_which_late_answers_are_read_again(self):
        gives, takes, gift = "spacemolt_storage/deposit", "spacemolt_storage/withdraw", {"credits_sent": 5}
        for name, args, details, outcome, read in (
            (gives, {"target": "vega"}, gift, "acknowledged", True), (takes, {"target": "faction"}, {"amount": 5}, "acknowledged", True), (gives, {}, gift, "acknowledged", False),
            (gives, {"target": "vega"}, gift, "refused", False), ("spacemolt/repair", {"target": "vega"}, {"item_id": "kit", "quantity": 1}, "acknowledged", False),
            ("spacemolt/sell", {}, {"quantity_sold": 5, "total_earned": 20}, "acknowledged", True), ("spacemolt/sell", {}, {"quantity_sold": 5}, "acknowledged", False),
            ("spacemolt_market/cancel_order", {}, {"returned_credits": 5}, "acknowledged", True), ("spacemolt_market/modify_order", {}, {"returned_credits": 5}, "acknowledged", False),
        ):
            tool, action = name.split("/")
            told = {"tool": tool, "action": action, "args": args, "outcome": outcome, "details": details, "requestId": "request-1", "decisionAtMs": START}
            late, soon = ({"signal": "command_resolved", "detail": told}, told)
            self.assertEqual([bool(Fact("postgres:1", START, START, None, {"payload_json": payload}).unread) for payload in (late, soon)], [read, False], (name, args, outcome))

    def test_an_offer_may_hold_tax_without_a_price(self):
        self.assertEqual([Offer(worth, tax).waits for worth, tax in ((0, 5), (0, 0), (8, 5))], [(0, 5), (0, 0), (8, 5)])

    def test_money_that_is_too_little_for_an_offer_waits_for_its_price_first(self):
        details = {"quantity": 9, "quantity_filled": 4, "quantity_listed": 5, "price_each": 10, "remaining_escrowed": 52.22, "listing_fee": 1}
        fact = Fact("postgres:1", START, START, None, {"payload_json": {"tool": "spacemolt_market", "action": "create_buy_order", "outcome": "ok", "details": details}})
        for left, fee, waits, tax, bought in (8664, 100, 5000, 222, 3342), (5201, 100, 5000, 101, 0), (5100, 100, 5000, 0, 0), (200, 100, 100, 0, 0), (50, 50, 0, 0, 0):
            self.assertEqual(dict(map(reversed, Story.bid(fact, left, fee, False, False))), {"spend:fee": fee, "set": waits, "levy": tax, "buy": bought})

    ASK, BID, COGS, FLEET = "stock:market_escrow:pilot-1:aurora:water", "asset:escrow:pilot:pilot-1", "expense:cogs_volume:water", "asset:escrow:faction"
    LOCKER, STORE, TILL = "stock:pilot_storage:pilot-1:aurora:water", "stock:lockbox:aurora:water", "asset:faction_treasury"

    def made(self, unit, *groups):
        fact = Fact("postgres:1", START, START, "postgres:1", {"pilot_id": "pilot-1", "payload_json": {}})
        legs = [{"account_id": account, "unit": unit, "amount": amount, "group_id": f"postgres:1{tail}", "order_id": None, "base_id": None, "pilot_id": None, **more}
                for tail, *lines in groups for account, amount, more in lines]
        return pairs(Register(), fact, legs, Counter())

    def told(self, unit, *groups):
        return [(pair.amount, *(end.lot or end.place or end.account for end in (pair.source, pair.sink)), pair.order, pair.base, pair.pilot)
                for pair in self.made(unit, *groups)]

    def test_every_amount_goes_from_one_end_to_one_other(self):
        self.assertEqual(self.told("cr", ("", (PAID, -1000, {}), (self.TILL, -500, {}), (self.BID, 700, {}), (self.FLEET, 800, {}))), [
            (700, "wallet:pilot-1", "bids:pilot-1", None, None, None), (300, "wallet:pilot-1", "bids:faction", None, None, None), (500, "treasury", "bids:faction", None, None, None)])

    def test_a_pair_knows_what_either_side_says(self):
        for one, two in itertools.permutations(({"order_id": "trade-water"}, {"base_id": "aurora", "pilot_id": "pilot-1"})):
            self.assertEqual(self.told("cr", ("", (PAID, -9, one), (self.TILL, 9, two))), [(9, "wallet:pilot-1", "treasury", "trade-water", "aurora", "pilot-1")])

    def test_what_comes_and_what_goes_through_one_tank_stays_two_moves(self):
        bought, burned = "revenue:purchase_volume:fuel", "expense:fuel_burn:fuel"
        self.assertEqual(self.told("item:fuel", ("", (TANK, 10, {}), (bought, -10, {}), (TANK, -6, {}), (burned, 6, {}))), [
            (10, bought, "tank:pilot-1", None, None, None), (6, "tank:pilot-1", burned, None, None, None)])

    def test_two_steps_through_one_cause_are_one_move(self):
        left, listed = {"order_id": "trade-water", "pilot_id": "pilot-1"}, {"base_id": "aurora"}
        hold, asks = "hold:pilot-1", "asks:aurora:pilot-1"
        self.assertEqual(self.told("item:water", ("", (self.COGS, 10, left), (WATER, -10, left)), ("", (self.ASK, 4, listed), (self.COGS, -4, listed))), [
            (4, hold, asks, "trade-water", "aurora", "pilot-1"), (6, hold, self.COGS, "trade-water", None, "pilot-1")])
        self.assertEqual(self.told("item:water", ("", (self.COGS, 4, left), (WATER, -4, left)), ("", (self.ASK, 10, listed), (self.COGS, -10, listed))), [
            (4, hold, asks, "trade-water", "aurora", "pilot-1"), (6, self.COGS, asks, None, "aurora", None)])
        self.assertEqual(self.told("item:water", *(("", (self.COGS, units, {}), (place, -units, {})) for place, units in ((WATER, 3), (self.LOCKER, 5))),
                                   *(("", (place, 4, {}), (self.COGS, -4, {})) for place in (self.ASK, self.STORE))), [
            (3, hold, asks, None, None, None), (1, "locker:aurora:pilot-1", asks, None, None, None), (4, "locker:aurora:pilot-1", "aurora", None, None, None)])
        for one, two in itertools.permutations((left, listed)):
            self.assertEqual(self.told("item:water", ("", (self.COGS, 4, one), (WATER, -4, one)), ("", (self.ASK, 4, two), (self.COGS, -4, two))), [(4, hold, asks, "trade-water", "aurora", "pilot-1")])

    def test_only_a_move_that_nobody_explained_is_a_guess(self):
        for cause, word in (self.COGS, None), ("equity:unattributed:water", "guessed"):
            made = self.made("item:water", ("", (cause, 4, {}), (WATER, -4, {})), ("", (self.ASK, 4, {}), (cause, -4, {})))
            self.assertEqual([(pair.amount, pair.word) for pair in made], [(4, word)], cause)

    def test_a_correction_that_takes_everything_back_leaves_nothing(self):
        self.assertEqual(self.told("item:water", ("", (WATER, 5, {}), (self.STORE, -5, {})), ("|v2", (WATER, -5, {}), (self.STORE, 5, {}))), [])


class Dates(unittest.TestCase):
    @staticmethod
    def event(known, *evidence, units="5"):
        return {"kind": "gap", "effectiveMs": 10, "observedMs": 10, "evidence": ["fact-1", *evidence], "at": {}, "data": {"goods": [{"item": "ore", "units": units}]}, "known": known}

    def admitted(self, *looks):
        teller = Teller()
        for start, told in looks:
            teller.compare(told, start)
        return {event["id"]: event["admittedMs"] for event in teller.events}

    def test_a_change_is_dated_with_the_news_that_caused_it(self):
        first, last = self.event(20), self.event(90, "fact-9")
        self.assertEqual(self.admitted((0, {"sight": first, "answer": last})), {"sight": 20, "answer": 90})
        for told, at in ({"answer": last}, 50), ({}, 50):
            self.assertEqual(self.admitted((0, {"sight": first, **told}), (50, {"sight": self.event(20, units="3"), **told}))["sight/v2"], at)
        for start in 20, 50:
            for news in ({"answer": last}, {"answer": last, "message": self.event(70, "fact-7")}, {"message": self.event(70, "fact-7"), "answer": last}):
                self.assertEqual(self.admitted((0, {"sight": first}), (start, {"sight": self.event(20, units="3"), **news}))["sight/v2"], 90, (start, list(news)))
                self.assertEqual(self.admitted((0, {"sight": first}), (start, news))["sight/void"], 90, (start, list(news)))
        self.assertEqual(self.admitted((0, {"other": first}), (15, {"other": first, "sight": self.event(60), "answer": last}))["sight"], 60)


class Results(Books):
    def told_of(self, tables, **more):
        events, _, self.left_out = convert([{**tables, **more}], "lantern")
        self.events = sorted((event for event in events if event["kind"] in ("work", "achieve")), key=lambda event: event["effectiveMs"])
        return [{**event["data"], "at": event["at"], "ms": int(event["effectiveMs"]) - START} for event in self.events]

    def test_an_hour_says_how_long_a_pilot_was_there_and_what_was_spent(self):
        hours = [{"bucket_start_ms": str(START + at * HOUR), "order_revision_id": "revision-1", "order_id": "lantern-water", "pilot_id": "pilot-1", "assigned_berth_ms": str(there),
                  "active_socket_ms": str(busy), "tokens_total": str(tokens), "direct_cash_usd_micro": str(paid), "direct_shadow_usd_micro": "0"}
                 for at, there, busy, tokens, paid in ((0, HOUR, 3_000_000, 1200, 0), (1, 1000, 1000, 0, 70), (2, 0, 0, 0, 0))]
        tables, at = World(["pilot-1"], 5000).tables(), {"purpose": "lantern-water", "actor": "pilot-1"}
        self.assertEqual(self.told_of(tables, rollup_revision_pilot_hourly=hours), [
            {"time": [{"as": "work", "amount": "3000000"}, {"as": "offline", "amount": "600000"}], "spent": [{"unit": "tokens", "amount": "1200"}], "at": at, "ms": 0},
            {"time": [{"as": "work", "amount": "1000"}], "spent": [{"unit": "micro_usd", "amount": "70"}], "at": at, "ms": HOUR}])
        self.assertEqual(self.left_out["not_recorded"], ["direct_shadow_usd_micro"])
        self.assertEqual((self.told_of(tables), self.left_out["not_recorded"]), ([], []))

    def test_a_cycle_is_a_result_and_one_in_vain_is_another(self):
        cycles = [{"cycle_id": f"postgres:{number}", "ended_at_ms": str(START + number), "is_washout": vain, "order_id": "lantern-water", "pilot_id": "pilot-1"}
                  for number, vain in ((1, False), (2, True))]
        at = {"purpose": "lantern-water", "actor": "pilot-1"}
        self.assertEqual(self.told_of(World(["pilot-1"], 5000).tables(), order_cycles=cycles), [
            {"results": [{"metric": metric, "amount": "1"}], "at": at, "ms": number} for number, metric in ((1, "cycles"), (2, "washouts"))])
        self.assertEqual([int(event["admittedMs"]) - START for event in self.events], [1000, 2])

    def test_a_fight_belongs_to_the_last_order_of_its_pilot_before_it_ended(self):
        world, none = World(["pilot-1", "pilot-2"]), {"enemy_kills": "0", "friendly_losses": "0", "ships_captured": "0", "ships_lost_to_capture": "0"}
        for pilot, order in ("pilot-1", "guard"), ("pilot-2", "haul"), ("pilot-1", None), ("pilot-1", "water"), ("pilot-1", "mine"):
            world.mark(world.fact(pilot, "observed", {}, []), order_id=order)
        counts = {"enemy_kills": "2", "friendly_losses": "1", "ships_captured": "3", "ships_lost_to_capture": "4"}
        fights = [{"conflict_id": f"inc:{pilot}:system-1:{number}", "status": status, "outcome": "victory", "system_id": system, "ended_at_ms": ended and str(START + ended),
                   "last_event_at_ms": str(START + last), **seen} for number, (pilot, status, system, ended, last, seen) in enumerate((
                       ("pilot-1", "ended", "system-1", 4000, 3000, counts), ("pilot-1", "ended", "system-1", None, 3500, none),
                       ("pilot-1", "ongoing", "system-1", None, 3500, none), ("vega", "ended", None, 3600, 3600, none)))]
        won = {"metric": "fight-victory", "amount": "1"}
        self.assertEqual(self.told_of(world.tables(), combat_conflicts=fights), [
            {"results": [won], "at": {"place": "system-1", "purpose": "guard", "actor": "pilot-1"}, "ms": 3500}, {"results": [won], "at": {}, "ms": 3600},
            {"results": [won, *({"metric": metric, "amount": amount} for metric, amount in (("enemy-kills", "2"), ("ships-lost", "1"), ("ships-taken", "3"), ("ships-taken-from-us", "4")))],
             "at": {"place": "system-1", "purpose": "water", "actor": "pilot-1"}, "ms": 4000}])

    def test_what_ecdysis_holds_back_is_listed_with_either_amount(self):
        world = World(["pilot-1"], 5000)
        tables = world.tables()
        for reserved, floor in ("30", "0"), ("0", "40"):
            tables["accounts"][0].update(reserved_out_scaled=reserved, survival_floor_scaled=floor)
            self.told_of(tables)
            self.assertEqual(self.left_out["held_back"], [{"account": PAID, "reserved": reserved, "floor": floor}])

    def test_a_market_that_shows_one_side_only_has_quotes_of_that_side(self):
        for side, name in ("asks", "ask"), ("bids", "bid"):
            tables = World(["pilot-1"], 5000).tables()
            tables["market_books"] = [{"base_id": "aurora", "observed_at_ms": str(START), "book_json": {side: [{"qty": "30", "itemId": "water", "priceCenti": "1500"}]}}]
            self.assertEqual(convert([tables], "lantern")[1]["quotes"], [
                {"item": "water", "place": "aurora", "side": name, "price": "1500", "depth": "30", "atMs": str(START)}])


class Continued(Books):
    def grown(self, files):
        journal, events, since = "", [], []
        for count in range(1, len(files) + 1):
            entries, left_out = self.booked(*files[:count], before=journal)
            events, old = read_lines(self.folder / "events.ndjson"), events
            self.assertEqual(events[:len(old)], old)
            journal, statement = (self.folder / "journal.ndjson").read_text(), self.told(*since)
            (self.folder / "statement.json").write_text(json.dumps(statement))
            since = ["--prior", self.folder / "statement.json"]
            yield entries, left_out, statement

    def test_two_files_of_the_story_book_to_the_amounts_worked_out_by_hand(self):
        (_, _, first), (journal, left_out, second) = self.grown([read(FIRST), read(STORY)])
        for statement, groups in zip((first, second), HOURS):
            self.assertEqual({one["group"]: int(one["amount"]) for one in statement["result"]["groups"] if int(one["amount"])}, groups)
            self.assertEqual(int(statement["result"]["net"]), sum(groups.values()))
        self.assertEqual(second["result"]["prior"]["then"], second["result"]["prior"]["now"])
        self.assertEqual(classes(journal), GAIAP)
        self.assertEqual(held_by_gaiap(journal, left_out), held_by_ecdysis(read(STORY), GIVEN_AWAY))

    def test_a_trip_that_runs_at_the_end_of_a_file_lands_in_the_next_one(self):
        fly, dig, home = Trips.flies, Trips.wins, Trips.stores
        for rounds, first, then in (1, {"asset:wip": 500, "asset:stock": 9500}, 0), (0, {"expense:fuel": 500, "asset:stock": 9500}, -500):
            world = World(["pilot-1"], 50_000)
            world.fact("pilot-1", "command", world.command("spacemolt", "refuel", fuel=100), [
                ("expense:fuel_purchase", PAID, "cr", 10_000, "cash_realized"), ("stock:ship_tank:pilot-1:fuel", "revenue:purchase_volume:fuel", "item:fuel", 100, "cash_realized")])
            world.assign("pilot-1", "mine-ore")
            for _ in range(rounds):
                fly(Trips(), world, 10)
                dig(world, ore=5)
                world.fact("pilot-1", "command", world.command("spacemolt_storage", "faction_deposit"), home(ore=5))
                world.round("pilot-1")
            fly(Trips(), world, 5)
            early = world.tables(until=START + HOUR, snapshot=START + HOUR)
            world.at = START + HOUR + 1000
            dig(world, ore=4)
            world.fact("pilot-1", "command", world.command("spacemolt_storage", "faction_deposit"), home(ore=4))
            (journal, _, one), (later, left_out, two) = self.grown([early, world.tables(START + HOUR, START + 2 * HOUR)])
            self.assertEqual(classes(journal), {"asset:cash": 40_000, "equity:opening": -50_000, **first})
            self.assertEqual((classes(later), left_out["on_trips"]), ({"asset:cash": 40_000, "equity:opening": -50_000, "asset:stock": 10_000}, []))
            self.assertEqual((one["result"]["net"], two["result"]["net"]), (str(then), "0"))
            self.assertEqual([two["result"]["prior"][when]["net"] for when in ("then", "now")], [str(then), "0"])

    def test_a_death_whose_message_comes_in_the_next_file_is_told_again(self):
        world = Ships().fitted(module=False)
        world.dies("pilot-1", ["order", "lost"], {0: -900})
        early = world.tables(until=START + HOUR, snapshot=START + HOUR)
        world.at = START + HOUR
        world.dies("pilot-1", ["told"], {}, **Ships.OWN, wreckPoiId="belt-7")
        (first, _, one), (then, _, two) = self.grown([early, world.tables(START + HOUR, START + 2 * HOUR)])
        self.assertEqual(classes(first), {"asset:cash": 40_100, "equity:opening": -50_000, "expense:loss": 9900})
        self.assertEqual(classes(then), {"asset:cash": 40_100, "equity:opening": -50_000, "expense:loss": 9700, "equity:unidentified": 200})
        self.assertEqual([two["result"]["prior"][when]["net"] for when in ("then", "now")], ["-9900", "-9700"])
        lost = [event for event in read_lines(self.folder / "events.ndjson") if event["id"].startswith("postgres:3/lose")]
        self.assertEqual([(event["revision"], event["at"]["place"], event["evidence"]) for event in lost], [(1, "aurora", ["postgres:3"]), (2, "belt-7", ["postgres:3", "postgres:5"])])

    def test_the_order_of_the_files_does_not_matter(self):
        self.assertEqual(convert([read(STORY), read(FIRST)], "lantern"), convert([read(FIRST), read(STORY)], "lantern"))

    def test_random_worlds_told_in_several_files_book_like_one(self):
        for seed in range(12):
            with self.subTest(seed=seed):
                world = Random(seed, 10)
                files = world.exports()
                for tables, (journal, left_out, _) in zip(files, self.grown(files)):
                    self.assertEqual(held_by_gaiap(journal, left_out), held_by_ecdysis(tables))
                once, left_out = self.booked(files[-1] if len(files) == 1 else world.tables(snapshot=max(known for known, _ in world.postings)))
                self.assertEqual(classes(once), classes(journal))
                self.assertEqual(held_by_gaiap(once, left_out), held_by_ecdysis(files[-1]))

    def test_files_that_do_not_follow_each_other_are_refused(self):
        first, story = read(FIRST), read(STORY)

        def headed(tables, **head):
            return {**tables, "export": [{**tables["export"][0], **{name: str(value) for name, value in head.items()}}]}
        for files, reason in (
            ([headed(first, books_ms=0)], "the books have no beginning"),
            ([headed(first, from_ms=START + 5)], f"nobody exported the time from {START} to {START + 4}"),
            ([first, headed(story, from_ms=START + HOUR + 5)], f"nobody exported the time from {START + HOUR} to {START + HOUR + 4}"),
            ([first, read(LATER)], "two files belong to books that begin at different times"),
            ([first, first], "two files were taken at the same moment"),
            ([first, headed(story, until_ms=START + HOUR - 5)], "a later file ends before the one it follows"),
        ):
            with self.assertRaisesRegex(Refused, reason):
                convert(files, "lantern")

    def test_a_row_that_should_never_change_and_did_is_refused(self):
        story = read(STORY)
        story["events"][0] = {**story["events"][0], "at_ms": "1"}
        with self.assertRaisesRegex(Refused, f"events {story['events'][0]['event_id']} is not the same in two files"):
            convert([read(FIRST), story], "lantern")

    def test_what_is_taken_back_and_told_again_gets_a_new_name(self):
        world, ends = World(["pilot-1"], 50_000), ("equity:unattributed", "revenue:mission_or_bounty")
        asked = world.ask("spacemolt/complete_mission")
        drift, files = world.drift("pilot-1", 900), [world.tables()]
        for version, cells in (2, ends), (3, ends[::-1]):
            world.at += 60_000
            world.post(f"{drift}|v{version}", drift, START + 2000, "pilot-1", [(*cells, "cr", 900, "cash_realized")], corrects=drift, known=world.at)
            world.reread.append((world.at, {"source_group_id": drift, "interpretation_version": str(version), "updated_at_ms": str(world.at)}))
            files.append(world.tables(snapshot=START + HOUR + world.at - START))
        world.answer("pilot-1", asked, {}, "revenue:mission_or_bounty", "income", 900)
        files.append(world.tables(snapshot=START + HOUR + world.at - START))
        results = [classes(journal) for journal, _, _ in self.grown(files)]
        found, earned = ({"asset:cash": 50_900, "equity:opening": -50_000, code: -900} for code in ("equity:unidentified", "revenue:service"))
        self.assertEqual(results, [found, earned, found, earned])
        ids = [event["id"].removeprefix("postgres:2/") for event in read_lines(self.folder / "events.ndjson") if event["id"].startswith("postgres:2/")]
        self.assertEqual(sorted(ids), ["count", "earn/mission", "earn/mission/void", "found", "found/again", "found/void"])

    def test_a_second_look_at_the_same_time_restates_its_period(self):
        world = World(["pilot-1"], 5000)
        files = [world.tables(until=START + HOUR, snapshot=START + at * HOUR) for at in (1, 2)]
        policy = convert(files, "lantern")[1]
        self.assertEqual([policy["prior"], policy["period"]], [
            {"fromMs": str(START - 1), "toMs": str(START + HOUR - 1), "knownByMs": str(START + at * HOUR)} for at in (1, 2)])

    def test_a_row_without_an_epoch_books_like_any_other(self):
        tables = World(["pilot-1"], 5000).tables()
        blank = copy.deepcopy(tables)
        for row in blank["postings"]:
            row["epoch_id"] = None
        for row in blank["balances"]:
            row["epoch_key"] = ""
        self.assertEqual(convert([blank], "lantern"), convert([tables], "lantern"))

    def test_a_reading_of_the_treasury_that_arrives_late_takes_its_place(self):
        world, treasury = World(["pilot-1"]), "asset:faction_treasury"
        world.fact("pilot-1", "command", {}, [(treasury, "equity:opening_balance", "cr", 5000, "starter_capital")])
        world.at = START + 20 * 60_000
        world.fact("pilot-1", "observed", {}, [(treasury, "equity:unattributed", "cr", 300, "audit_adjustment")])
        first = world.tables(until=START + HOUR, snapshot=START + HOUR)
        world.at = START + 10 * 60_000
        world.fact("pilot-1", "observed", {}, [("equity:unattributed", treasury, "cr", 700, "audit_adjustment")], known=START + HOUR + 1000)
        world.at = START + HOUR
        world.fact("pilot-1", "observed", {}, [])
        *_, (journal, _, _) = self.grown([first, world.tables()])
        self.assertEqual((disagreed(journal), classes(journal)["asset:cash"]), ({}, 4600))

    def test_every_reading_of_the_treasury_is_counted_in_every_file(self):
        world, files = World(["pilot-1"]), []
        world.fact("pilot-1", "command", {}, [("asset:faction_treasury", "equity:opening_balance", "cr", 5000, "starter_capital")])
        for hour in range(3):
            world.at = START + hour * HOUR + 60_000
            world.fact("pilot-1", "observed", {}, [])
            world.at -= 1000
            world.fact("pilot-1", "command", world.command("spacemolt_faction", "info"), [("asset:faction_treasury", "equity:unattributed", "cr", 300, "audit_adjustment")] if hour == 2 else [])
            world.audits.append((world.known, {"at_ms": str(world.at)}))
            files.append(world.tables(until=START + (hour + 1) * HOUR))
        *_, (journal, _, _) = self.grown(files)
        events = read_lines(self.folder / "events.ndjson")
        read_at = [(event["id"], one["amount"]) for event in events if event["kind"] == "count" for one in event["data"].get("cash", []) if one["place"] == "treasury"]
        self.assertEqual((read_at, [event["id"] for event in events if event["kind"] == "void"], disagreed(journal)), (
            [(f"postgres:{number}/count", amount) for number, amount in ((1, "5000"), (3, "5000"), (5, "5000"), (7, "5300"))], [], {}))

    def test_a_look_in_a_later_file_does_not_change_what_an_opening_rests_on(self):
        world = World(["pilot-1"])
        world.at = START - 60_000
        world.fact("pilot-1", "command", {}, [
            ("stock:pilot_storage:pilot-1:aurora:ore", "equity:opening_balance:ore", "item:ore", 7, "starter_capital"), (PAID, "equity:opening_balance", "cr", 5000, "starter_capital")])
        world.at = START
        world.fact("pilot-1", "observed", {}, [])
        first = world.tables()
        world.at = START + HOUR
        world.inspect("pilot-1", {"ore": "7"}, "personal_storage", "pilot-1")
        told = [event["id"] for event in convert([first, world.tables()], "lantern")[0]]
        self.assertEqual(told, ["opening/open", "opening/open/postgres:2", "postgres:2/count", "postgres:3/count", "postgres:3/count/2"])

    def test_a_clock_that_runs_ahead_or_behind_does_not_stop_the_books(self):
        world = World(["pilot-1"], 50_000)
        asked = world.ask("spacemolt/repair")
        world.unclear("pilot-1", asked, ("equity:unattributed", PAID, "cr", 1200, "audit_adjustment"))
        world.answer("pilot-1", asked, COST, "expense:hull_repair", "expense", 1200)
        for late in -5, HOUR + 5:
            tables = world.tables()
            tables["game_facts"][-1]["received_at_ms"] = str(world.at + late)
            self.assertEqual(classes(self.booked(tables)[0]), {"asset:cash": 48_800, "equity:opening": -50_000, "expense:upkeep": 1200})
            self.assertEqual(int(self.told()["result"]["net"]), -1200)
            events, period = read_lines(self.folder / "events.ndjson"), json.loads((self.folder / "policy.json").read_text())["period"]
            self.assertEqual([event["id"] for event in events if int(event["admittedMs"]) < int(event["observedMs"] or 0)], [])
            self.assertEqual(int(period["knownByMs"]), max(START + HOUR, world.at + late))

    def test_a_posting_that_is_dated_after_the_next_file_stays_in_the_books(self):
        world = World(["pilot-1"], 5000)
        world.at = START + 10 * HOUR
        world.drift("pilot-1", 40)
        for row in world.facts[-1:] + world.events[-1:] + world.sights[-1:] + world.postings[-2:]:
            row[1].update({"received_at_ms": str(START + HOUR)} if "received_at_ms" in row[1] else {})
        early = [[(START + HOUR, row) if known > START + 9 * HOUR else (known, row) for known, row in rows] for rows in (world.facts, world.events, world.sights, world.postings)]
        world.facts, world.events, world.sights, world.postings = early
        files = [world.tables(until=START + 12 * HOUR, snapshot=START + 2 * HOUR), world.tables(until=START + 3 * HOUR, snapshot=START + 4 * HOUR)]
        self.assertEqual([event["id"] for event in convert(files, "lantern")[0] if event["id"].startswith("late:")], [])

    def test_a_pilot_who_joins_later_was_a_stranger_before(self):
        world = World(["pilot-1", "pilot-2"])
        ore, wallets = "stock:pilot_cargo:pilot-1:ore", [f"asset:pilot_wallet:{pilot}" for pilot in world.pilots]
        world.fact("pilot-1", "command", {}, [
            (wallets[0], "equity:opening_balance", "cr", 50_000, "starter_capital"), (ore, "equity:opening_balance:ore", "item:ore", 9, "starter_capital")])
        world.give("pilot-1", "pilot-2", 1000)
        world.fact("pilot-1", "command", world.command("spacemolt", "sell", item_id="ore", quantity_sold=2, fills=Fills.fills(("pilot-2", 2, 7))), [
            (wallets[0], "revenue:market_sale", "cr", 1400, "cash_realized"), ("expense:cogs_volume:ore", ore, "item:ore", 2, "cash_realized")])
        world.at = START + 2 * HOUR
        world.fact("pilot-2", "command", {}, [(wallets[1], "equity:opening_balance", "cr", 3000, "starter_capital")])
        self.assertEqual(classes(self.booked(world.tables())[0]), {
            "asset:cash": 53_400, "equity:opening": -50_000, "equity:contributed": -3000, "revenue:goods": -1400, "equity:distributed": 1000})
        kinds = {party["id"]: party["kind"] for party in json.loads((self.folder / "policy.json").read_text())["parties"]}
        self.assertEqual((kinds["pilot-1"], kinds["pilot-2"]), ("member", "related"))
        result = self.told()["result"]
        self.assertEqual((result["net"], result["withoutFriends"]), ("1400", "0"))

    def test_a_pilot_who_had_money_when_the_books_began_brings_nothing_later(self):
        world = World(["pilot-1"])
        world.at = START - 60_000
        world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 50_000, "starter_capital")])
        world.at = START + 3 * HOUR
        world.fact("pilot-1", "command", {}, [("stock:pilot_storage:pilot-1:aurora:ore", "equity:opening_balance:ore", "item:ore", 7, "starter_capital")])
        ends = {(move["from"]["account"], entry["effectiveMs"]) for entry in self.booked(world.tables())[0] for move in entry["moves"] if move["unit"] == "item:ore"}
        self.assertEqual(ends, {("in:opening", str(START - 1))})

    def test_what_management_settled_is_not_told_again_when_it_settles_more(self):
        world = World(["pilot-1"], 50_000)

        def paid(amount):
            fine = world.fact("pilot-1", "command", world.command("spacemolt", "pay_bounty"), [("expense:tax_and_bounty", PAID, "cr", amount, "cash_realized")])
            leg = next(row["posting_id"] for _, row in world.postings if row["event_id"] == fine and int(row["delta_scaled"]) > 0)
            at, owed = world.at, ("expense:tax_and_bounty", "liability:payable:tax_and_bounty")
            world.at += 600_000
            world.post(f"bounty_prior_accrual:{leg}", None, START - DAY, "pilot-1", [(*owed, "cr", amount, "audit_adjustment")], known=world.at)
            world.post(f"bounty_prior_settle:posting:{leg}", None, at, "pilot-1", [(*owed[::-1], "cr", amount, "cash_realized")], known=world.at)
            actions.append({"action_id": f"act_{len(actions)}", "at_ms": str(world.at), "tool": "reclassify_detention_bounties", "args_json": {}})
            files.append({**world.tables(snapshot=world.at + 1), "audit_actions": list(actions)})
        actions, files = [], []
        paid(900)
        paid(300)
        (once, _, _), (twice, _, _) = self.grown(files)
        self.assertEqual(classes(once), {"asset:cash": 49_100, "equity:opening": -49_100})
        self.assertEqual(classes(twice), {"asset:cash": 48_800, "equity:opening": -48_800})
        first = [[entry["id"] for entry in journal if entry["id"].startswith("postgres:2/")] for journal in (once, twice)]
        self.assertEqual(*first)

    def test_books_that_go_on_from_older_ones_have_no_first_hour_for_new_pilots(self):
        for older, brought in (True, {"equity:opening": -50_000, "equity:contributed": -3000}), (False, {"equity:opening": -53_000}):
            world = World(["pilot-1", "pilot-2"])
            world.at = START - 60_000 if older else START
            world.fact("pilot-1", "command", {}, [(PAID, "equity:opening_balance", "cr", 50_000, "starter_capital")])
            world.at = START + 600_000
            world.fact("pilot-2", "command", {}, [("asset:pilot_wallet:pilot-2", "equity:opening_balance", "cr", 3000, "starter_capital")])
            self.assertEqual(classes(self.booked(world.tables())[0]), {"asset:cash": 53_000, **brought})

    def test_a_locker_seen_late_was_always_there_unless_its_pilot_is_new(self):
        world = World(["pilot-1", "pilot-2"])
        world.fact("pilot-1", "command", {}, [("asset:pilot_wallet:pilot-1", "equity:opening_balance", "cr", 50_000, "starter_capital")])
        world.at = START + 3 * HOUR
        for pilot in world.pilots:
            world.fact(pilot, "command", {}, [
                (f"asset:pilot_wallet:{pilot}", "equity:opening_balance", "cr", 10, "starter_capital"),
                (f"stock:pilot_storage:{pilot}:aurora:ore", "equity:opening_balance:ore", "item:ore", 7, "starter_capital")])
        ends = {(move["from"]["account"], {**entry["at"], **move["to"]}["place"], entry["effectiveMs"])
                for entry in self.booked(world.tables())[0] for move in entry["moves"] if move["unit"] == "item:ore"}
        self.assertEqual(ends, {("in:opening", "locker:aurora:pilot-1", str(START - 1)), ("in:given", "locker:aurora:pilot-2", str(START + 3 * HOUR + 2000))})

    @staticmethod
    def late(moves, begin, before=()):
        world, changed = World(["pilot-1"], 50_000), START + 7 * DAY
        world.drift("pilot-1", 900)
        if before:
            world.fact("pilot-1", "command", world.command("spacemolt", "buy"), [(*move, "cash_realized") for move in before])
        first, middle = world.tables(), world.tables(begin=START + HOUR, until=begin, snapshot=changed - 1)
        world.post("postgres:2|v2", "postgres:2", START + 2000, "pilot-1", moves, corrects="postgres:2", known=changed)
        world.reread.append((changed, {"source_group_id": "postgres:2", "interpretation_version": "2", "updated_at_ms": str(changed)}))
        world.at = START + 8 * DAY - 5000
        world.drift("pilot-1", 100)
        last = world.tables(begin=begin)
        last["audit_actions"] = [{"action_id": "act_1", "at_ms": str(changed + 1), "tool": "config_station", "args_json": {}}]
        return [first, middle, last], world.tables()

    def test_a_change_that_no_file_shows_asks_for_an_earlier_start(self):
        files, _ = self.late([("expense:hull_repair", PAID, "cr", 300, "cash_realized")], START + 6 * DAY)
        with self.assertRaisesRegex(Refused, "a change from before this file is in no file. Export again from an earlier hour"):
            convert(files, "lantern")

    def test_a_change_too_old_for_any_file_is_told_by_its_sums(self):
        files, all_in_one = self.late([("expense:hull_repair", PAID, "cr", 300, "cash_realized")], START + DAY)
        *_, (journal, left_out, _) = self.grown(files)
        self.assertEqual(classes(journal), {"asset:cash": 50_700, "equity:opening": -50_000, "equity:unidentified": -1000, "expense:upkeep": 300})
        self.assertEqual(held_by_gaiap(journal, left_out), held_by_ecdysis(files[-1]))
        told = [entry for entry in journal if entry["id"].startswith("late:")]
        self.assertEqual([(entry["id"], entry["effectiveMs"], entry["admittedMs"]) for entry in told],
                         [(f"late:{START + 7 * DAY + 1}/spend/upkeep:repair", str(START + DAY - 1), str(START + 7 * DAY + 1))])
        self.assertEqual(classes(self.booked(all_in_one)[0]), classes(journal))

    def test_a_change_told_by_its_sums_is_still_there_in_the_next_file(self):
        files, _ = self.late([("expense:hull_repair", PAID, "cr", 300, "cash_realized"), ("expense:tax_and_bounty", PAID, "cr", 40, "cash_realized")], START + DAY)
        last = copy.deepcopy(files[-1])
        last["export"][0].update(until_ms=str(START + 8 * DAY + HOUR), snapshot_ms=str(START + 8 * DAY + HOUR))
        *_, (before, _, _), (after, _, _) = self.grown([*files, last])
        self.assertEqual(classes(before), {"asset:cash": 50_660, "equity:opening": -50_000, "equity:unidentified": -1000, "expense:upkeep": 300, "expense:penalty": 40})
        self.assertEqual(classes(after), classes(before))

    def test_what_only_a_record_can_show_stays_open_in_a_change_told_by_its_sums(self):
        offer, asked, way, freight = "asset:escrow:pilot:pilot-1", "stock:market_escrow:pilot-1:aurora:ore", "stock:shipping_transit:aurora:ore", "stock:carried_freight:ore"
        gift, tax, works, came = "asset:transfer_control_out:fleet", "asset:tax_prepayment", "asset:ppe:facilities:aurora", "revenue:purchase_volume:ore"
        bought = [("expense:market_purchase", PAID, "cr", 4000), (ORE, came, "item:ore", 20)]
        for ends, how in (
            (("expense:casualty_or_disposal", PAID), "missing"), (("expense:casualty_or_disposal:ore", ORE), "missing"), (("expense:mission_forfeit:ore", ORE), "missing"),
            ((gift, PAID), "missing"), ((PAID, gift), "found"), (("stock:gift_transit:aurora:ore", ORE), "missing"),
            ((freight, ORE), "missing"), ((ORE, freight), "found"), ((PAID, offer), "found"), ((ORE, asked), "found"), ((ORE, way), "found"),
            ((PAID, "asset:shipping_escrow"), "found"), (("expense:hull_repair", PAID), None), ((ORE, "revenue:extraction_volume:ore"), None), (("asset:faction_treasury", PAID), None),
            ((offer, PAID), None), (("expense:market_purchase", offer), "listed"), (("expense:casualty_or_disposal:ore", asked), "listed"), ((way, came), "listed"),
            (("equity:unattributed", gift), "listed"), ((PAID, tax), None), ((PAID, works), "found"),
        ):
            unit, amount, mine = ("item:ore", 3, ORE) if any(end.endswith(":ore") for end in ends) else ("cr", 300, PAID)
            held = [(end, mine, unit, amount) for end in ends if end in (offer, asked, way, gift, tax, works)] + [(mine, end, unit, amount) for end in ends if end == freight]
            with self.subTest(ends=ends):
                files, _ = self.late([(*ends, unit, amount, "cash_realized")], START + DAY, [*bought, *held])
                *_, (journal, left_out, _) = self.grown(files)
                have, want = held_by_gaiap(journal, left_out), held_by_ecdysis(files[-1])
                self.assertEqual(*({spot: held.get(spot) for spot in (("cr", "wallet:pilot-1"), ("item:ore", "hold:pilot-1"))} for held in (have, want)))
                told = [event["data"].get("how") if event["kind"] == "gap" else None for event in convert(files, "lantern")[0] if event["id"].startswith("late:")]
                self.assertEqual(told, [] if how == "listed" else [how])
                self.assertEqual(left_out["renamed"], [{"unit": unit, "from": ends[1], "to": ends[0], "amount": str(amount)}] if how == "listed" else [])

    def test_an_old_change_that_moves_no_money_and_no_goods_is_listed(self):
        for sink, source in ("equity:unattributed", "revenue:mission_or_bounty"), ("asset:tax_prepayment", "expense:tax_and_bounty"):
            files, _ = self.late([(sink, source, "cr", 900, "cash_realized")], START + DAY)
            *_, (journal, left_out, _) = self.grown(files)
            self.assertEqual(classes(journal), {"asset:cash": 51_000, "equity:opening": -50_000, "equity:unidentified": -1000})
            self.assertEqual(left_out["renamed"], [{"unit": "cr", "from": source, "to": sink, "amount": "900"}])


class Page(unittest.TestCase):
    maxDiff = None
    TEXT = (ROOT / "docs/ecdysis.md").read_text()

    def part(self, start, end):
        self.assertEqual((self.TEXT.count(f"\n{start}\n"), self.TEXT.count(f"\n{end}\n")), (1, 1), f"{start}, {end}")
        return self.TEXT.split(f"\n{start}\n")[1].split(f"\n{end}\n")[0]

    @staticmethod
    def rows(text):
        cells = [[cell.strip() for cell in line.strip("|").split("|")] for line in text.splitlines() if line.startswith("| ")]
        return [row for row in cells if not set(row[0]) <= {"-", ":"}]

    @staticmethod
    def names(cell):
        return re.findall(r"`([^`]+)`", cell)

    def short(self):
        text = self.part("**What the faction holds**", "**The same account after another command**")
        return [(name, row[1:]) for row in self.rows(text) for name in self.names(row[0])]

    @staticmethod
    def begins(account, name):
        return f"{account}:".startswith(f"{name}:")

    def test_every_account_is_in_one_row_of_the_short_mapping(self):
        names = [name for name, _ in self.short()]
        self.assertEqual(len(names), len(set(names)))
        used = set()
        for row in REGISTER["accounts"]:
            fits = [name for name in names if self.begins(row["account"], name)]
            if row["role"] == "unused":
                self.assertEqual(fits, [], row["account"])
            else:
                self.assertTrue(fits, f"{row['account']} is not on the page")
                used.add(max(fits, key=len))
        self.assertEqual(set(names), used)

    def test_every_row_of_the_short_mapping_says_what_the_register_says(self):
        cells = {"cash": "asset:cash", "escrow": "asset:restricted", "claim": None, "goods": "held:", "guest": "held:custody", "plant": "asset:plant", "between": "`move`"}
        kinds = {"open": "open", "found": "gap", "missing": "gap", "sell": "sell", "buy": "buy", "job": "begin", "insure": "begin", "hold": "begin", "forfeit": "lose"}
        page = dict(self.short())
        for row in REGISTER["accounts"]:
            fits = [name for name in page if self.begins(row["account"], name)]
            if not fits:
                continue
            said = " | ".join(page[max(fits, key=len)])
            if row["role"] in cells:
                self.assertIn(cells[row["role"]] or row["as"], said, row["account"])
            elif row["role"] == "estimate":
                self.assertIn("left-out.json", said, row["account"])
            else:
                first, second = (row["out"], row["in"]) if row["account"].startswith("expense") else (row["in"], row["out"])
                word = (second if first in ("found", "missing") else first).split(":")[0]
                self.assertIn(f"`{kinds.get(word, word)}`", said, row["account"])

    def test_every_command_that_changes_the_meaning_of_an_account_is_on_the_page(self):
        text = self.part("**The same account after another command**", "**The orders**")
        said = {(account, command) for row in self.rows(text) for account in self.names(row[0]) for command in self.names(row[1])}
        have = {(re.sub(r":\{.*", "", row["account"]), cause.split("/")[1]) for row in REGISTER["accounts"] for case in row.get("when", [])
                for cause in case["causes"] if "/" in cause}
        self.assertEqual(said, have)

    def test_every_basis_is_on_the_page(self):
        text = self.part("**What the receipts are worth**", "## Where each report went")
        said = {name: row[1] for row in self.rows(text)[1:] for name in self.names(row[0])}
        self.assertEqual(set(said), set(REGISTER["bases"]))
        for name, basis in REGISTER["bases"].items():
            self.assertIn(basis or ("Not booked" if name == "nrv_mark" else "Refused"), said[name], name)

    @staticmethod
    def centi(text):
        return int(text.replace(",", "").replace(".", "").replace("\u2212", "-") or 0)

    def test_the_two_files_of_the_story_book_to_the_amounts_on_the_page(self):
        text = self.part("### The next file", "### A receipt that comes late")
        rows = [[self.centi(cell) for cell in row[1:]] for row in self.rows(text) if len(row) == 4 and row[0] != "Lantern"]
        want = [[one.get(group, 0) for one in HOURS] for group in ("revenue", "cost-of-sales", "operating-cost", "recovery")]
        want.append([sum(one.values()) for one in HOURS])
        self.assertEqual(rows, [[*row, sum(row)] for row in want])

    def test_the_second_file_adds_as_many_events_as_the_page_says(self):
        first, both = convert([read(FIRST)], "lantern")[0], convert([read(FIRST), read(STORY)], "lantern")[0]
        self.assertEqual(both[:len(first)], first)
        for count, label in (len(first), "first file<br/>{} events"), (len(both), '"{} events<br/>'), (len(first), "the first {} unchanged"):
            self.assertIn(label.format(count), self.part("### The next file", "### A receipt that comes late"))

    def test_the_commands_on_the_page_run(self):
        blocks = [block for block in re.findall(r"```sh\n(.*?)```", self.TEXT, re.S) if "gaiap book" in block]
        self.assertEqual(len(blocks), 2)
        for block in blocks:
            with tempfile.TemporaryDirectory() as folder:
                (Path(folder) / "gaiap").symlink_to(PROGRAM)
                ran = subprocess.run(["sh", "-euc", re.sub(r"\bout\b", folder, block)], capture_output=True, text=True, cwd=ROOT,
                                     env={**os.environ, "PATH": f"{folder}:{os.environ['PATH']}"})
                if ran.returncode and re.search("not built yet|Usage", ran.stderr):
                    self.skipTest("this program has not every command yet")
                self.assertEqual(ran.returncode, 0, ran.stderr)

    def test_the_two_books_differ_by_the_amounts_on_the_page(self):
        centi, text = self.centi, self.part("## One story, two books", "### A trade")
        rows = [row for row in self.rows(text) if len(row) == 2][1:]
        amounts = [centi(row[1]) for row in rows]
        reports = json.loads((HERE / "lantern/reports.json").read_text())["statements"]
        self.assertEqual(amounts[0], int(reports["incomeStatement"]["netIncomeCenti"]))
        self.assertEqual(-amounts[1], int(reports["incomeStatement"]["netNonOperatingCenti"]))
        self.assertEqual(sum(amounts[:-1]), amounts[-1])
        self.assertEqual(amounts[-1], -sum(amount for code, amount in GAIAP.items() if code.startswith(("revenue", "expense"))))
        held = {row[0]: [centi(cell) for cell in row[1:3]] for row in self.rows(text) if len(row) == 4 and row[1] != "ecdysis, cr"}
        sheet = {name.removesuffix("Centi"): int(amount) for name, amount in reports["balanceSheetDetail"]["lines"].items()}
        self.assertEqual(held, {
            "Cash": [sheet["cashAndEscrow"], GAIAP["asset:cash"]], "Money set aside": [sheet["committedFunds"], GAIAP["asset:restricted"]],
            "Tax paid ahead": [sheet["taxPrepayments"], GAIAP["asset:advance"]], "Stock": [sheet["inventoryNrv"], GAIAP["asset:stock"]],
            "Stations, facilities, ships": [sheet["ownedBases"] + sheet["facilities"], GAIAP["asset:plant"]],
            "Together": [int(reports["balanceSheet"]["totalAssetsCenti"]), sum(amount for code, amount in GAIAP.items() if code.startswith("asset"))]})

    def test_every_table_and_every_private_column_is_on_the_page(self):
        text = self.part("## The export", "## The oracle")
        said = {row[0].strip("`"): row for row in self.rows(text) if len(row) == 3 and row[0].startswith("`")}
        self.assertEqual(list(said), list(COLUMNS["tables"]))
        for name, table in COLUMNS["tables"].items():
            want = defaultdict(set)
            for column, kind in table["columns"].items():
                if kind.rstrip("?") in COLUMNS["private"]:
                    want[kind.rstrip("?")].add(column)
            have = {part.split(":")[0]: set(self.names(part)) for part in said[name][2].split("<br>") if part}
            self.assertEqual(have, want, name)

    def test_every_field_that_names_somebody_is_on_the_page(self):
        text = self.part("## The export", "## The oracle")
        said = {row[0].strip("`"): row[1:] for row in self.rows(text) if len(row) == 5 and row[0].startswith("`")}
        for name, document in COLUMNS["documents"].items():
            fields = [{field for field, kind in document["fields"].items() if kind == wanted} for wanted in ("who", "where", "thing", "mixed")]
            self.assertEqual([set(self.names(cell)) for cell in said.get(name, [""] * 4)], fields, name)
            self.assertFalse({"plan", "text", "document"} & set(document["fields"].values()), name)

    def test_the_line_on_the_page_is_a_line_of_the_export(self):
        line = json.loads(re.search(r"```json\n(.*?)```", self.part("## The export", "## The oracle"), re.S)[1])
        self.assertIn(line["row"], read(STORY)[line["table"]])

    def test_every_part_of_the_left_out_list_is_on_the_page(self):
        said = {name for row in self.rows(self.part("## What stays out", "## What ecdysis does not know")) for name in self.names(row[0])}
        self.assertEqual(said, set(convert([read(STORY)], "lantern")[2]) - {"format"})

    def test_every_link_leads_somewhere(self):
        def heads(text):
            return {re.sub(r"[^\w\- ]", "", line.lstrip("#").strip().lower()).replace(" ", "-") for line in text.splitlines() if line.startswith("#")}
        for link in re.findall(r"\]\(([^)]+)\)", self.TEXT):
            path, _, head = link.partition("#")
            target = (ROOT / "docs" / path) if path else ROOT / "docs/ecdysis.md"
            self.assertTrue(target.exists(), link)
            self.assertTrue(not head or head in heads(target.read_text()), link)


def recounted(tables):
    within, counts, held = Counter(), Counter(), Counter()
    for row in tables["postings"]:
        key = row["account_id"], row["unit"], row["basis"], row["epoch_id"]
        within[key] += int(row["delta_scaled"])
        counts[key] += 1
    rows = {(row["account_id"], row["unit"], row["basis"], row["epoch_key"]): row for row in tables["balances"]}
    blank = dict.fromkeys((*PARTS, "within_count"), "0")
    for key in sorted({*rows, *counts}):
        row = {**blank, **dict(zip(COLUMNS["tables"]["balances"]["key"], key)), **rows.get(key, {}), "within_scaled": str(within[key]), "within_count": str(counts[key])}
        rows[key] = row
        held[key[:2]] += sum(int(row[name]) for name in PARTS)
    known = {(row["account_id"], row["unit"]): row for row in tables["accounts"]}
    some_row = tables["accounts"][0]
    tables["balances"] = list(rows.values())
    tables["accounts"] = [{**known.get(key, some_row), "account_id": key[0], "unit": key[1], "evidenced_scaled": str(amount)} for key, amount in sorted(held.items())]


class Mistakes(unittest.TestCase):
    def refused(self, change, reason, count=recounted):
        tables = copy.deepcopy(read(STORY))
        change(tables)
        count(tables)
        with self.assertRaisesRegex(Refused, reason):
            convert([tables], "lantern")

    def test_a_file_whose_sums_and_rows_do_not_agree(self):
        def gone(tables):
            tables["postings"].pop(0)
        def worth(tables):
            tables["postings"][0]["delta_scaled"] = "1"
        def uncounted(tables):
            tables["balances"].pop(0)
        def account(tables):
            tables["accounts"][0]["evidenced_scaled"] = "1"
        def unlisted(tables):
            tables["accounts"] = [row for row in tables["accounts"] if row["account_id"] != "asset:faction_treasury"]
        for change, reason in ((gone, "the file holds . of . postings"), (worth, "its postings in the file add up to"), (uncounted, "ecdysis has not counted these"),
                               (account, "its postings add up to .*, and ecdysis says 1"), (unlisted, "asset:faction_treasury: it has postings, and it is not in the list of accounts")):
            self.refused(change, reason, count=lambda _: None)

    def test_a_file_that_is_cut_short(self):
        lines, ended = STORY.read_text().splitlines(), "no end line"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "rows.ndjson"
            for keep, reason in ((lines[:-1], "no end line"), (lines[1:], "does not start"), (lines[:300] + lines[301:], "the end line says"),
                                 ([lines[0].replace("ecdysis/1", "ecdysis/2"), *lines[1:]], "unknown export version"),
                                 (["{", *lines], "line 1"), (['{"table":"export"}', *lines], "line 1: a line holds"), (['["table","row"]', *lines], "line 1: a line holds"),
                                 ([], "does not start"), ([*lines[:-2], lines[-1], lines[-2]], ended), ([*lines, lines[-1]], ended)):
                path.write_text("\n".join(keep))
                with self.assertRaisesRegex(Refused, reason):
                    read(path)

    def test_a_file_that_leaves_out_other_epochs(self):
        *lines, last = STORY.read_text().splitlines()
        end = json.loads(last)
        end["row"]["postings_in_other_epochs"] = "3"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "rows.ndjson"
            path.write_text("\n".join([*lines, json.dumps(end)]))
            with self.assertRaisesRegex(Refused, "leaves out postings of other epochs"):
                read(path)

    def test_a_group_that_does_not_add_up(self):
        def change(tables):
            tables["postings"][0]["delta_scaled"] = str(int(tables["postings"][0]["delta_scaled"]) + 1)
        self.refused(change, "does not add up to zero")

    def test_an_account_nobody_described(self):
        def change(tables):
            tables["postings"][0]["account_id"] = "asset:piggy_bank"
        self.refused(change, "asset:piggy_bank in cr is not in accounts.json")

    def test_an_account_without_a_writer(self):
        def change(tables):
            tables["postings"][0]["account_id"] = "asset:cash"
        self.refused(change, "asset:cash has no known writer")

    def test_goods_in_a_wallet(self):
        world = World(["pilot-1"], 5000)
        world.fact("pilot-1", "command", {}, [(WATER, PAID, "item:water", 5, "cash_realized")], seen=False)
        with self.assertRaisesRegex(Refused, "asset:pilot_wallet:pilot-1 in item:water is not in accounts.json"):
            convert([world.tables()], "lantern")

    def test_a_file_that_knows_of_changes_before_its_books(self):
        def change(tables):
            next(row for row in tables["balances"] if row["account_id"] == PAID)["before_scaled"] = "5"
        self.refused(change, f"{PAID}: a change from before this file is in no file")

    def test_a_basis_nobody_described(self):
        def change(tables):
            tables["postings"][0]["basis"] = "guess"
        self.refused(change, "unknown basis guess")

    def test_a_row_of_a_shadow_or_a_test(self):
        for basis in ("test_balanced", "v1_shadow_tap", "v1_shadow_tap_inferred", "rw_cash_accrual", "rw_shadow_meter"):
            def change(tables):
                for row in tables["postings"][:2]:
                    row["basis"] = basis
            self.refused(change, f"rows with basis {basis} are no books")

    def test_a_posting_without_its_fact(self):
        def change(tables):
            tables["game_facts"].pop(0)
        self.refused(change, "its fact is not in the export")

    def test_a_holder_that_nobody_names(self):
        world = World(["pilot-1"])
        world.fact(None, "command", world.command("spacemolt", "install_mod"), [("expense:ship_fitting:module", "stock:lockbox:aurora:module", "item:module", 1, "cash_realized")], seen=False)
        with self.assertRaisesRegex(Refused, "postgres:1: nobody says the by of expense:ship_fitting:module"):
            convert([world.tables()], "lantern")

    def test_a_group_of_which_only_one_side_is_known_yet(self):
        world = World(["pilot-1"], 5000)
        fact = world.drift("pilot-1", 900)
        later = world.fact("pilot-1", "observed", {}, [])
        tables = world.tables()
        next(row for row in tables["postings"] if row["group_id"] == fact)["event_id"] = later
        with self.assertRaisesRegex(Refused, f"{fact}: legs without their other side"):
            convert([tables], "lantern")

    def test_a_correction_that_nobody_dated(self):
        def change(tables):
            tables["fact_interpretations"].clear()
        self.refused(change, "nobody says when it was read again")

    def test_a_window_no_epoch_covers(self):
        def change(tables):
            tables["game_epochs"].clear()
        self.refused(change, "no epoch covers")

    def test_a_claim_on_the_wrong_side_or_brought_by_a_new_pilot(self):
        world = World(["pilot-1", "pilot-2"], 5000)
        world.at = START + 2 * HOUR
        world.fact("pilot-3", "command", {}, [("asset:pilot_wallet:pilot-3", "equity:opening_balance", "cr", 700, "starter_capital"), ("asset:tax_prepayment", "equity:opening_balance", "cr", 90, "starter_capital")])
        world.postings[-1][1]["account_id"], world.postings[-2][1]["account_id"] = "equity:opening_balance", "asset:tax_prepayment"
        with self.assertRaisesRegex(Refused, "postgres:3: a pilot brings more than cash and goods"):
            convert([world.tables()], "lantern")
        for account, amount, wrong in ("asset:tax_prepayment", -90, "asset:tax_prepayment: -90 is no advance"), ("liability:payable:tax_and_bounty", 90, "liability:payable:tax_and_bounty: 90 is no payable"):
            world = World(["pilot-1"])
            world.at = START - HOUR
            world.fact("pilot-1", "command", {}, [(*(account, "equity:opening_balance")[::1 if amount > 0 else -1], "cr", 90, "starter_capital")])
            with self.assertRaisesRegex(Refused, wrong):
                convert([world.tables(until=START + HOUR)], "lantern")

    def test_details_that_have_another_shape(self):
        sold, late = World.command(None, "spacemolt", "sell"), {"tool": "spacemolt", "action": "sell", "args": {}, "outcome": "acknowledged"}
        for kind, payload in (
            ("command", {**sold, "details": {"item_id": "ore", "fills": [{"quantity": 5}]}}), ("command", {**sold, "details": {"item_id": "ore", "fills": [{"quantity": 5, "price_each": "much"}]}}),
            ("command", {**sold, "details": {"results": 7}}), ("observed", {"events": [{"name": "trade_complete"}]}), ("observed", {"events": [{"name": "trade_offer_received", "detail": {"tradeId": "trade-1"}}]}),
            ("observed", {"events": [{"name": "facility_rent_warning", "detail": {"creditsOwed": 3}}]}), ("observed", {"events": [{"name": "drone_destroyed", "detail": {}}]}),
            ("signal", {"signal": "command_resolved", "detail": {**late, "details": {"item_id": "ore", "quantity_sold": 5, "total_earned": []}}}),
        ):
            world = World(["pilot-1"], 5000)
            id = world.fact("pilot-1", kind, payload, [(PAID, "revenue:market_sale", "cr", 900, "cash_realized")])
            with self.assertRaisesRegex(Refused, f"^{id}: its details have another shape than ecdysis writes: ", msg=str(payload)):
                convert([world.tables()], "lantern")

    def test_a_list_of_prices_that_has_another_shape(self):
        def change(tables):
            tables["market_books"][0]["book_json"] = {"asks": [{"itemId": "ore"}]}
        self.refused(change, f"market_books of {read(STORY)['market_books'][0]['base_id']}: its details have another shape")

    def test_a_name_that_must_stay_private(self):
        def change(tables):
            for row in tables["events"]:
                row["base_id"] = row["base_id"] and "Aurora Station"
        self.refused(change, "is no public name")


Root = namedtuple("Root", "known at group pilot way amount")


class World:
    def __init__(self, pilots, cash=None):
        self.at, self.seq, self.asked, self.pilots = START, 0, 0, pilots
        self.postings, self.events, self.facts, self.reread, self.stores, self.sights, self.audits = [], [], [], [], [], [], []
        self.roots, self.sent, self.orders = {}, {}, {}
        self.held, self.sums = Counter(), Counter()
        for pilot in pilots if cash is not None else ():
            self.fact(pilot, "command", {}, [(f"asset:pilot_wallet:{pilot}", "equity:opening_balance", "cr", cash, "starter_capital")])

    def step(self):
        return 1000, 0

    def fact(self, pilot, kind, payload, moves, seen=True, known=None):
        self.seq += 1
        wait, delay = self.step()
        self.at += wait
        id, self.known = f"postgres:{self.seq}", known or self.at + delay
        self.facts.append((self.known, {"seq": str(self.seq), "received_at_ms": str(self.known)}))
        self.events.append((self.known, {
            "event_id": id, "at_ms": str(self.at), "epoch_id": "epoch:1", "source": "holder_journal", "kind": kind, "order_id": self.orders.get(pilot), "order_revision_id": None,
            "procedure_key": None, "pilot_id": pilot, "base_id": "aurora", "system_id": "system-1", "poi_id": None, "payload_json": payload}))
        self.post(id, id, self.at, pilot, moves)
        if seen:
            self.sights.append((self.known, self.sight(id, pilot)))
        return id

    def assign(self, pilot, order):
        self.orders[pilot] = order
        return self.fact(pilot, "assigned", {}, [])

    def release(self, pilot):
        self.orders.pop(pilot, None)
        return self.fact(pilot, "released", {"reason": "done"}, [])

    def round(self, pilot):
        return self.fact(pilot, "cycle_marked", {}, [])

    def mark(self, id, **columns):
        for _, row in (*self.events, *self.postings):
            if row["event_id"] == id:
                row.update({name: value for name, value in columns.items() if name in row})

    def away(self, id, base):
        for _, row in self.events:
            if row["event_id"] == id:
                row["base_id"] = base

    def sight(self, id, pilot):
        return {"pilot_id": pilot, "event_id": id, "at_ms": str(self.at), "credits_centi": str(self.cash(pilot)),
                "fuel": str(self.held["item:fuel", f"tank:{pilot}"]), "cargo_json": self.inside(f"hold:{pilot}")}

    def inside(self, place):
        return {unit[5:]: str(amount) for unit, amount in self.stock(place)}

    def stock(self, place):
        return sorted((unit, amount) for (unit, where), amount in self.held.items() if where == place and amount > 0)

    def inspect(self, pilot, holds=None, custody="lockbox", owner="faction"):
        id = self.fact(pilot, "command", self.command("spacemolt_storage", "view_faction_storage"), [])
        self.stores.append((self.known, {
            "epoch_id": "epoch:1", "base_id": "aurora", "custody": custody, "owner_id": owner, "observed_at_ms": str(self.at), "source_fact_id": id,
            "continuity": "continuous", "quantities_json": self.inside("aurora") if holds is None else holds}))
        return id

    def post(self, group, event, at, pilot, moves, corrects=None, root=None, known=None):
        lines = Counter()
        for sink, source, unit, amount, basis in moves:
            for account, delta in ((sink, amount), (source, -amount)):
                self.postings.append((known or self.known, {
                    "posting_id": str(len(self.postings) + 1), "group_id": group, "at_ms": str(at), "epoch_id": "epoch:1", "unit": unit,
                    "line_no": str(lines[unit]), "account_id": account, "delta_scaled": str(delta), "order_id": self.orders.get(pilot), "order_revision_id": None,
                    "base_id": "aurora", "pilot_id": pilot, "procedure_key": None, "basis": basis, "event_id": event,
                    "interpretation_version": "2" if corrects else "1", "correction_of_group_id": corrects, "suspense_root_id": root}))
                if (account, unit, basis, root) == ("equity:unattributed", "cr", "audit_adjustment", None):
                    self.roots[f"{group}:{lines[unit]}"] = Root(known or self.known, at, group, pilot, "expense" if delta > 0 else "income", abs(delta))
                lines[unit] += 1
                self.sums[unit, account] += delta
                self.keep(unit, account, delta)

    def keep(self, unit, account, delta):
        head, kind, *rest = account.split(":")
        place = {"pilot_wallet": "wallet", "pilot_cargo": "hold", "ship_tank": "tank"}.get(kind)
        if place:
            self.held[unit, f"{place}:{rest[0]}"] += delta
        elif kind == "lockbox":
            self.held[unit, rest[0]] += delta
        elif kind in ("faction_treasury", "treasury_clearing", "transfer_control_in", "transfer_control_out") and rest != ["fleet"]:
            self.held[unit, "treasury"] += delta

    def command(self, tool, action, /, **details):
        return {"tool": tool, "action": action, "outcome": "ok", "details": details, "events": []}

    def ask(self, name, **args):
        self.asked += 1
        tool, action = name.split("/")
        return {"tool": tool, "action": action, "args": args, "requestId": f"request-{self.asked}", "decisionAtMs": self.at}

    def unclear(self, pilot, asked, *moves):
        return self.fact(pilot, "command", {**asked, "outcome": "ambiguous"}, moves)

    def answer(self, pilot, asked, details, account, way, amount, *moves):
        id = self.fact(pilot, "signal", {"signal": "command_resolved", "detail": {**asked, "outcome": "acknowledged", "details": details}}, moves, seen=False)
        self.sent[id], left, taken = asked["decisionAtMs"], amount, self.taken(self.known)
        for name, root in sorted(self.roots.items(), key=lambda one: (one[1].at, one[0])):
            part = min(left, root.amount - taken[name]) if (root.pilot, root.way) == (pilot, way) else 0
            if part:
                left -= part
                ends = (account, "equity:unattributed") if way == "expense" else ("equity:unattributed", account)
                self.post(f"{id}|suspense:{name}", id, self.at, pilot, [(*ends, "cr", part, "cash_realized")], root=name)
        return amount - left

    def taken(self, now):
        cleared = Counter()
        for known, row in self.postings:
            if known <= now and row["suspense_root_id"] and int(row["delta_scaled"]) > 0:
                cleared[row["suspense_root_id"]] += int(row["delta_scaled"])
        return cleared

    def cash(self, pilot):
        return self.held["cr", f"wallet:{pilot}"]

    def insure(self, pilot, premium, **details):
        self.fact(pilot, "command", self.command("spacemolt_salvage", "insure", **details), [
            ("expense:insurance_premium", f"asset:pilot_wallet:{pilot}", "cr", premium, "cash_realized")])

    def lose(self, pilot, change, died=None):
        ends = [f"asset:pilot_wallet:{pilot}", "revenue:insurance_payout"] if change > 0 else ["expense:casualty_or_disposal", f"asset:pilot_wallet:{pilot}"]
        payload = {} if died is None else {"events": [{"name": "player_died", "detail": died}]}
        self.fact(pilot, "ship_lost", payload, [(*ends, "cr", abs(change), "casualty_writeoff")])

    @staticmethod
    def felled(credits):
        return {"name": "pirate_destroyed", "detail": {"creditsEarned": credits}}

    def dies(self, pilot, told, changes, news=None, **died):
        for number, name in enumerate(told):
            change, known = changes.get(number, 0), name not in ("told", "look")
            events = [{"name": "player_died", "detail": died}] * (name in ("both", "told")) + (news or {}).get(number, [])
            order = {"order": "spacemolt", "fight": "spacemolt_battle"}.get(name)
            cause = "equity:unattributed" if not known else "revenue:insurance_payout" if change > 0 else "expense:casualty_or_disposal"
            ends = [f"asset:pilot_wallet:{pilot}", cause][::1 if change > 0 else -1]
            self.fact(pilot, "command" if order else "ship_lost" if known else "observed", self.command(order, "self_destruct") if order else {"events": events} if events else {},
                      [(*ends, "cr", abs(change), "casualty_writeoff" if known else "audit_adjustment")] if change else [])

    def give(self, pilot, other, amount):
        self.fact(pilot, "command", self.command("spacemolt_storage", "deposit", target_id=other), [
            ("asset:transfer_control_out:fleet", f"asset:pilot_wallet:{pilot}", "cr", amount, "internal_transfer")])

    def receive(self, pilot, other, amount, seen=True):
        self.fact(other, "gift_received", {"signal": "gift_received", "events": [{"name": "gift_received", "detail": {"senderId": pilot}}]}, [
            (f"asset:pilot_wallet:{other}", "asset:transfer_control_in:fleet", "cr", amount, "internal_transfer")], seen)

    def drift(self, pilot, amount):
        return self.fact(pilot, "observed", {}, [(f"asset:pilot_wallet:{pilot}", "equity:unattributed", "cr", amount, "audit_adjustment")])

    def hour(self, at):
        return START + HOUR * ((at - START) // HOUR)

    def tables(self, begin=START, until=None, snapshot=None):
        until = until or self.hour(self.at) + HOUR
        snapshot = snapshot or max([until, *(known for known, _ in self.facts)])

        def visible(rows, clock=None):
            return [row for known, row in rows if known <= snapshot and (clock is None or begin <= int(row[clock]) < until)]

        def ends(rows, key):
            last = {}
            for row in sorted(rows, key=lambda row: int(row["at_ms"])):
                last.setdefault(row[key], []).append(row)
            return [row for name in sorted(last) for row in (last[name][:1] + last[name][-1:] if len(last[name]) > 1 else last[name])]

        booked = visible(self.postings)
        parts = defaultdict(Counter)
        for row in booked:
            at, amount = int(row["at_ms"]), int(row["delta_scaled"])
            part = parts[row["account_id"], row["unit"], row["basis"], row["epoch_id"]]
            part["opening_scaled" if at < START else "before_scaled" if at < begin else "within_scaled" if at < until else "after_scaled"] += amount
            part["within_count"] += begin <= at < until
        held = Counter()
        for (account, unit, _, _), part in parts.items():
            held[account, unit] += sum(part[name] for name in PARTS)
        versions = {row["source_group_id"]: row for row in visible(self.reread)}
        stores, taken = {row["base_id"]: row for row in visible(self.stores)}, self.taken(snapshot)
        read = [row["at_ms"] for row in visible(self.audits)]
        tables = {name: [] for name in COLUMNS["tables"]}
        tables.update(
            export=[{"format": "gaiap-ecdysis/1", "epoch": "", "books_ms": str(START), "from_ms": str(begin), "until_ms": str(until), "snapshot_ms": str(snapshot),
                     "last_fact_seq": str(self.seq), "booked_fact_seq": str(self.seq), "treasury_seen_ms": max(read, default=None),
                     "oldest_posting_ms": str(START), "oldest_event_ms": str(START)}],
            game_epochs=[{"epoch_id": "epoch:1", "started_at_ms": str(START - HOUR)}],
            accounts=[{"account_id": account, "unit": unit, "evidenced_scaled": str(amount), "reserved_out_scaled": "0", "survival_floor_scaled": "0"}
                      for (account, unit), amount in held.items()],
            balances=[{"account_id": account, "unit": unit, "basis": basis, "epoch_key": epoch,
                       **{name: str(part[name]) for name in (*PARTS, "within_count")}}
                      for (account, unit, basis, epoch), part in parts.items()],
            postings=visible(self.postings, "at_ms"), events=visible(self.events, "at_ms"), game_facts=visible(self.facts),
            fact_interpretations=list(versions.values()), sights=ends(visible(self.sights, "at_ms"), "pilot_id"),
            storage_observation_latest=[row for row in stores.values() if int(row["observed_at_ms"]) < until],
            suspense_roots=[
                {"root_id": name, "scope_kind": "pilot", "scope_key": root.pilot, "unit": "cr", "direction": root.way, "suspense_account_id": "equity:unattributed",
                 "source_group_id": root.group, "opened_at_ms": str(root.at), "epoch_id": "epoch:1", "original_scaled": str(root.amount),
                 "remaining_scaled": str(root.amount - taken[name]), "reconciled_at_ms": None}
                for name, root in self.roots.items() if root.known <= snapshot and root.at < until],
            pilot_checkpoints=[{"pilot_id": pilot, "name": pilot} for pilot in self.pilots])
        return copy.deepcopy(tables)


UNCLEAR = (
    ("spacemolt/repair", "expense:hull_repair", "expense", "expense:upkeep"),
    ("spacemolt/pay_bounty", "expense:tax_and_bounty", "expense", "expense:penalty"),
    ("spacemolt/complete_mission", "revenue:mission_or_bounty", "income", "revenue:service"),
    ("spacemolt_salvage/scrap_wreck", "revenue:salvage_scrap", "income", "revenue:service"),
)


class Random(World):
    def __init__(self, seed, pace=1, early=0):
        self.dice, self.pace, self.soon = random.Random(seed), pace, 0
        super().__init__([f"pilot-{number}" for number in range(1, self.dice.randint(2, 5))])
        self.at -= early
        self.gaps, self.results, self.spent, self.found, self.away, self.waiting, self.unread, self.hidden = [], Counter(), 0, 0, [], [], [], Counter()
        for pilot in self.pilots:
            self.fact(pilot, "command", {}, [
                (f"asset:pilot_wallet:{pilot}", "equity:opening_balance", "cr", self.dice.randint(50_000, 90_000), "starter_capital"),
                (f"stock:ship_tank:{pilot}:fuel", "equity:opening_balance:fuel", "item:fuel", self.dice.randint(20, 90), "starter_capital")])
        acts = (self.buy, self.sell, self.refuel, self.travel, self.mine, self.deposit, self.withdraw, self.stray, self.stray, self.gift, self.gift,
                self.arrive, self.bank, self.audit, self.inspect, self.whistle, self.whistle, self.hear, self.hear, self.reread_one, self.bounty, self.deal, self.tardy, self.learn, self.slip, self.order, self.lap, self.lap, self.crash)
        for _ in range(self.dice.randint(30, 90)):
            self.dice.choice(acts)(self.dice.choice(self.pilots))
        while self.away:
            self.arrive()

    def step(self):
        return self.dice.randint(1, self.soon or 40_000 * self.pace), self.dice.randint(0, 5000 * self.pace)

    def order(self, pilot):
        order = self.dice.choice(("order-1", "order-1", "order-2", None))
        self.assign(pilot, order) if order else self.release(pilot)

    def lap(self, pilot):
        if pilot in self.orders:
            self.round(pilot)

    def counts(self, amount):
        return amount if self.at >= START else 0

    def buy(self, pilot):
        item, units, price = self.dice.choice(("water", "ore", "steel")), self.dice.randint(1, 20), self.dice.randint(1, 900)
        if self.cash(pilot) >= units * price:
            self.fact(pilot, "command", self.command("spacemolt", "buy", item_id=item, quantity=units), [
                ("expense:market_purchase", f"asset:pilot_wallet:{pilot}", "cr", units * price, "cash_realized"),
                (f"stock:pilot_cargo:{pilot}:{item}", f"revenue:purchase_volume:{item}", f"item:{item}", units, "cash_realized")])
            self.spent += self.counts(units * price)

    def sell(self, pilot):
        if stock := self.stock(f"hold:{pilot}"):
            unit, has = self.dice.choice(stock)
            units, price = self.dice.randint(1, has), self.dice.randint(1, 900)
            total, item = units * price, unit[5:]
            fee = self.dice.choice((0, total // 100))
            moves = [(f"asset:pilot_wallet:{pilot}", "revenue:market_sale", "cr", total - fee, "cash_realized")]
            if fee:
                moves.append(("expense:exchange_or_service_fee", "revenue:market_sale", "cr", fee, "cash_realized"))
            moves.append((f"expense:cogs_volume:{item}", f"stock:pilot_cargo:{pilot}:{item}", unit, units, "cash_realized"))
            self.fact(pilot, "command", self.command("spacemolt", "sell", item_id=item, quantity_sold=units), moves)
            self.results["revenue:goods"] -= self.counts(total)
            self.results["expense:fee"] += self.counts(fee)

    def refuel(self, pilot):
        units, price = self.dice.randint(1, 30), self.dice.randint(1, 300)
        if self.cash(pilot) >= units * price:
            self.fact(pilot, "command", self.command("spacemolt", "refuel", fuel=units), [
                ("expense:fuel_purchase", f"asset:pilot_wallet:{pilot}", "cr", units * price, "cash_realized"),
                (f"stock:ship_tank:{pilot}:fuel", "revenue:purchase_volume:fuel", "item:fuel", units, "cash_realized")])
            self.spent += self.counts(units * price)

    def travel(self, pilot):
        if has := self.held["item:fuel", f"tank:{pilot}"]:
            units = self.dice.randint(1, has)
            self.fact(pilot, "command", self.command("spacemolt", "travel"), [
                ("expense:fuel_burn:fuel", f"stock:ship_tank:{pilot}:fuel", "item:fuel", units, "cash_realized")])

    def mine(self, pilot):
        units = self.dice.randint(1, 30)
        self.fact(pilot, "command", self.command("spacemolt", "mine"), [
            (f"stock:pilot_cargo:{pilot}:ore", "revenue:extraction_volume:ore", "item:ore", units, "cash_realized")])

    def deposit(self, pilot):
        self.carry(pilot, f"hold:{pilot}", "faction_deposit")

    def withdraw(self, pilot):
        self.carry(pilot, "aurora", "faction_withdraw")

    def carry(self, pilot, place, action):
        if stock := self.stock(place):
            unit, has = self.dice.choice(stock)
            ends = [f"stock:lockbox:aurora:{unit[5:]}", f"stock:pilot_cargo:{pilot}:{unit[5:]}"]
            sink, source = ends if place != "aurora" else reversed(ends)
            self.fact(pilot, "command", self.command("spacemolt_storage", action), [(sink, source, unit, self.dice.randint(1, has), "internal_transfer")])

    def stray(self, pilot):
        amount = self.dice.randint(1, 500)
        if self.dice.random() < 0.7:
            self.found += amount
            self.gaps.append(f"{self.drift(pilot, amount)}:1")
        elif self.cash(pilot) >= amount:
            self.found -= amount
            self.fact(pilot, "observed", {}, [("equity:unattributed", f"asset:pilot_wallet:{pilot}", "cr", amount, "audit_adjustment")])

    def exports(self):
        first, last = (pick(known for known, _ in self.postings) for pick in (min, max))
        files, begin, until, taken = [], START, START, 0
        for snapshot in sorted({last, *(self.dice.randint(first, last) for _ in range(self.dice.randint(1, 4)))}):
            missing = [int(row["at_ms"]) for known, row in self.postings if taken < known <= snapshot]
            begin = self.dice.choice((START, self.hour(min([until, snapshot, *missing])))) if files else START
            past = snapshot < last and self.hour(snapshot) >= max(until, START + HOUR) and self.dice.random() < 0.5
            until, taken = self.hour(snapshot) + (0 if past else HOUR), snapshot
            files.append(self.tables(begin, until, snapshot))
            until = min(until, snapshot)
        return files

    def whistle(self, pilot):
        name, account, way, code = self.dice.choice(UNCLEAR)
        amount, sign = self.dice.randint(1, 3000), 1 if way == "expense" else -1
        if self.cash(pilot) < amount and way == "expense":
            return
        asked, seen = self.ask(name), self.dice.choice((0, amount, amount, self.dice.randint(1, amount)))
        ends = ["equity:unattributed", f"asset:pilot_wallet:{pilot}"][::sign]
        moves, first = [(*ends, "cr", seen, "audit_adjustment")] if seen else [], self.dice.random() < 0.3
        if first:
            self.fact(pilot, "observed", {}, moves)
        self.unclear(pilot, asked, *([] if first else moves))
        self.found -= sign * seen
        self.waiting.append((pilot, asked, {}, account, way, amount, code))

    def hear(self, _):
        if self.waiting:
            *receipt, code = self.waiting.pop(self.dice.randrange(len(self.waiting)))
            told = self.answer(*receipt) * (1 if receipt[4] == "expense" else -1)
            self.found += told
            self.results[code] += self.counts(told)

    def reread_one(self, _):
        gaps = [name for name, root in self.roots.items() if name in self.gaps and not self.taken(self.known)[name]]
        if gaps:
            name = self.dice.choice(gaps)
            root = self.roots.pop(name)
            known = max(self.at + 6000, root.known + 1) + len(self.reread)
            self.found -= root.amount
            self.results["revenue:service"] -= root.amount if root.at >= START else 0
            moves = [("equity:unattributed", "revenue:mission_or_bounty", "cr", root.amount, "cash_realized")]
            self.post(f"{root.group}|v2", root.group, root.at, root.pilot, moves, corrects=root.group, known=known)
            self.reread.append((known, {"source_group_id": root.group, "interpretation_version": "2", "updated_at_ms": str(known)}))

    def gift(self, pilot):
        other = self.dice.choice([one for one in self.pilots if one != pilot] or [None])
        amount = self.dice.randint(1, 5000)
        if other and self.cash(pilot) >= amount:
            self.give(pilot, other, amount)
            self.away.append((pilot, other, amount))

    def arrive(self, _=None):
        if self.away:
            self.receive(*self.away.pop(self.dice.randrange(len(self.away))), seen=self.dice.random() < 0.5)

    def bounty(self, pilot):
        came = self.dice.randint(1, 500)
        told = self.dice.choice((self.dice.randint(1, came), 100_000 + self.seq))
        self.fact(pilot, "observed", {"events": [{"name": "pirate_destroyed", "detail": {"creditsEarned": told / 100}}]}, Said.loose(pilot, came))
        self.results["revenue:service"] -= self.counts(min(came, told))
        self.found += max(came - told, 0)

    def crash(self, pilot):
        own, cost, kill = self.dice.random() < 0.3, 100 * self.dice.randint(0, 50), self.dice.choice((0, 0, self.dice.randint(1, 60)))
        paid, told = 0 if own else 100 * (1000 + self.seq), ["order"] * own + self.dice.choice((["both"], ["lost", "told"], ["told", "lost"], ["look", "both"], ["both", "look"]))
        if self.counts(1) and self.cash(pilot) >= cost:
            spot, news = told.index("look") if "look" in told and not own else told.index("both") if "both" in told else self.dice.randrange(len(told)), self.dice.randrange(own, len(told))
            self.soon = 9999
            self.dies(pilot, told, {number: (paid - cost) * (number == spot) + 100 * kill * (number == news) for number in range(len(told))}, {news: [self.felled(kill)] * (kill > 0)},
                      cause="self_destruct" if own else "pirate", insurancePayout=paid // 100, cloneCost=cost // 100)
            self.soon = 0
            self.spent += cost
            self.results.update({"revenue:recovery": -paid, "expense:loss": cost, "revenue:service": -100 * kill})

    def deal(self, pilot):
        stock, price = self.stock(f"hold:{pilot}"), self.dice.randint(1, 5000)
        other = self.dice.choice([*(one for one in self.pilots if one != pilot and self.cash(one) >= price), "vega"])
        if not stock or not self.counts(1):
            return
        unit, has = self.dice.choice(stock)
        units, item, id = self.dice.randint(1, has), unit[5:], f"trade-{self.seq}"
        self.fact(pilot, "command", {**self.command("spacemolt_transfer", "trade_offer", trade_id=id), "args": {
            "target": other, "offer_items": [{"item_id": item, "quantity": units}], "request_credits": price / 100}}, [])
        message = {"events": [{"name": "trade_complete", "detail": {"tradeId": id}}]}
        parts = self.dice.choice(([(message, {"cr": price, item: -units})], [(message, {"cr": price}), ({}, {item: -units})], [({}, {item: -units}), (message, {"cr": price})]))
        sides = [lambda: self.shows(pilot, parts)]
        if other == "vega":
            self.results["revenue:goods"] -= price
        else:
            sides.append(lambda: self.fact(other, "command", {**self.command("spacemolt_transfer", "trade_accept"), "args": {"trade_id": id}}, [
                ("expense:player_trade", f"asset:pilot_wallet:{other}", "cr", price, "cash_realized"),
                (f"stock:pilot_cargo:{other}:{item}", f"revenue:player_trade_volume:{item}", unit, units, "cash_realized")]))
        for side in self.dice.sample(sides, len(sides)):
            side()

    def shows(self, pilot, parts):
        for payload, moved in parts:
            self.fact(pilot, "observed", payload, Said.loose(pilot, **moved))
            self.soon = 9999
        self.soon = 0

    def tardy(self, pilot):
        if stock := self.stock(f"hold:{pilot}"):
            unit, has = self.dice.choice(stock)
            units, total, look, asked = self.dice.randint(1, has), self.dice.randint(1, 9000), self.dice.choice(("before", "with", "after")), self.ask("spacemolt/sell")
            shown = Said.loose(pilot, total, **{unit[5:]: -units})
            if look == "before":
                self.fact(pilot, "observed", {}, shown)
            at, sale = self.at, (pilot, asked, {"item_id": unit[5:], "quantity_sold": units, "total_earned": total / 100}, total)
            self.unclear(pilot, asked, *(shown if look == "with" else []))
            self.found += total
            self.unread.append((*sale, at if look == "before" else self.at))
            if look == "after":
                by_rule = [(f"expense:cogs_volume:{unit[5:]}", f"stock:pilot_cargo:{pilot}:{unit[5:]}", unit, units, "cash_realized")] if self.dice.random() < 0.5 else []
                self.learn(rule=by_rule, late=True)
                self.fact(pilot, "observed", {}, shown[:1] if by_rule else shown)

    def learn(self, _=None, rule=(), late=False):
        if self.unread:
            pilot, asked, details, total, at = self.unread.pop(-1 if late else self.dice.randrange(len(self.unread)))
            self.fact(pilot, "signal", {"signal": "command_resolved", "detail": {**asked, "outcome": "acknowledged", "details": details}}, rule, seen=False)
            self.found -= total
            self.results["revenue:goods"] -= total if (self.at if late else at) >= START else 0

    def slip(self, pilot):
        target, look = self.dice.choice(["faction", *(one for one in self.pilots if one != pilot)]), self.dice.choice(("before", "with", "after"))
        unit, has = self.dice.choice([("cr", min(self.cash(pilot), 3000) // 100), *(self.stock(f"hold:{pilot}") if target == "faction" and self.at >= START else [])])
        if has:
            told, item = self.dice.randint(1, has), unit[5:]
            amount, asked = 100 * told if unit == "cr" else told, self.ask("spacemolt_storage/deposit", target=target)
            shown = Said.loose(pilot, **{"cr" if unit == "cr" else item: -amount})
            details = {"item_id": item, "quantity": told} if item else {"amount" if target == "faction" else "credits_sent": told}
            if look == "before":
                self.fact(pilot, "observed", {}, shown)
            at = self.at
            self.unclear(pilot, asked, *(shown if look == "with" else []))
            at = at if look == "before" else self.at
            self.fact(pilot, "signal", {"signal": "command_resolved", "detail": {**asked, "outcome": "acknowledged", "details": details}}, [], seen=False)
            if look == "after":
                at = self.at
                self.fact(pilot, "observed", {}, shown)
            if target == "faction":
                self.hidden[unit, "treasury" if unit == "cr" else "aurora"] += amount
            else:
                self.held["cr", "gift"] -= amount if at >= START else 0
                self.away.append((pilot, target, amount))

    def inspect(self, pilot):
        inside = Counter({unit: amount for unit, amount in self.stock("aurora")}) + Counter({unit: amount for (unit, place), amount in self.hidden.items() if place == "aurora"})
        super().inspect(pilot, {unit[5:]: str(amount) for unit, amount in sorted(inside.items())})

    def bank(self, pilot):
        amount = self.dice.randint(1, 5000)
        if self.cash(pilot) >= amount:
            self.fact(pilot, "command", self.command("spacemolt_faction", "deposit_credits"), [
                ("asset:transfer_control_out:treasury", f"asset:pilot_wallet:{pilot}", "cr", amount, "internal_transfer")])

    def audit(self, pilot):
        unread = self.held["cr", "treasury"] - self.sums["cr", "asset:faction_treasury"]
        extra = self.dice.choice((0, 0, self.dice.randint(1, 500)))
        self.found += extra
        moves = [("asset:faction_treasury", cause, "cr", amount, basis) for cause, amount, basis in (
            ("asset:transfer_control_in:treasury", unread, "internal_transfer"),
            ("revenue:faction_treasury_unattributed", extra + self.hidden.pop(("cr", "treasury"), 0), "audit_adjustment")) if amount]
        self.fact(pilot, "command", self.command("spacemolt_faction", "info"), moves)
        self.audits.append((self.known, {"at_ms": str(self.at)}))


class Crew(World):
    def __init__(self, seed):
        super().__init__(["pilot-1", "pilot-2", "pilot-3"], 50_000)
        self.dice, self.legs, self.good, self.whole = random.Random(seed), {}, set(), set()
        self.stowed, self.sums_wanted = Counter(), Counter()
        for pilot in self.pilots:
            self.fact(pilot, "command", self.command("spacemolt", "refuel", fuel=300), [
                ("expense:fuel_purchase", f"asset:pilot_wallet:{pilot}", "cr", 30_000, "cash_realized"),
                (f"stock:ship_tank:{pilot}:fuel", "revenue:purchase_volume:fuel", "item:fuel", 300, "cash_realized")])
        for pilot in self.pilots[:2]:
            self.turn(pilot, "mine-ore")
        self.orders["pilot-3"] = "mine-ore"
        self.legs["pilot-3"] = Leg("mine-ore", False)
        self.burn("pilot-3")
        for _ in range(self.dice.randint(10, 60)):
            self.dice.choice((self.burn, self.burn, self.burn, self.dig, self.dig, self.store, self.sink, self.earn, self.finish, self.finish, self.change))(self.dice.choice(self.pilots))

    def turn(self, pilot, order):
        if pilot in self.legs and self.legs[pilot].order == order:
            self.assign(pilot, order)
            return
        self.ended(pilot, True)
        if order:
            self.assign(pilot, order)
            self.legs[pilot] = Leg(order, True)
        else:
            self.legs.pop(pilot, None)
            self.release(pilot)

    def change(self, pilot):
        self.turn(pilot, self.dice.choice(("mine-ore", "guard-lanes", "guard-lanes", None)))

    def finish(self, pilot):
        if pilot in self.legs:
            self.round(pilot)
            self.ended(pilot, True)

    def burn(self, pilot):
        units = self.dice.randint(1, 9)
        if self.held["item:fuel", f"tank:{pilot}"] >= units:
            self.fact(pilot, "command", self.command("spacemolt", "travel"), [("expense:fuel_burn:fuel", f"stock:ship_tank:{pilot}:fuel", "item:fuel", units, "cash_realized")])
            if pilot in self.legs:
                self.legs[pilot].cost += 100 * units
            else:
                self.sums_wanted["expense:fuel"] += 100 * units

    def dig(self, pilot):
        units = self.dice.randint(1, 30)
        self.fact(pilot, "command", self.command("spacemolt", "mine"), [
            (f"stock:pilot_cargo:{pilot}:ore", "revenue:extraction_volume:ore", "item:ore", units, "cash_realized")])
        if pilot in self.legs:
            self.legs[pilot].units += units

    def empty(self, pilot, kind, sink, basis):
        units = self.held["item:ore", f"hold:{pilot}"]
        if units:
            if pilot in self.legs and self.legs[pilot].units:
                self.ended(pilot, False)
            self.fact(pilot, kind, self.command("spacemolt_storage", "faction_deposit") if kind == "command" else {}, [
                (sink, f"stock:pilot_cargo:{pilot}:ore", "item:ore", units, basis)])
        return self.stowed.pop(pilot, 0) if units else 0

    def store(self, pilot):
        self.stowed["aurora"] += self.empty(pilot, "command", "stock:lockbox:aurora:ore", "internal_transfer")

    def sink(self, pilot):
        self.sums_wanted["expense:loss"] += self.empty(pilot, "ship_lost", "expense:casualty_or_disposal:ore", "casualty_writeoff")

    def earn(self, pilot):
        amount = self.dice.randint(1, 5000)
        self.fact(pilot, "command", self.command("spacemolt", "complete_mission"), [(f"asset:pilot_wallet:{pilot}", "revenue:mission_or_bounty", "cr", amount, "cash_realized")])
        self.sums_wanted["revenue:service"] -= amount
        if pilot in self.legs:
            self.legs[pilot].earned += amount

    def ended(self, pilot, over):
        leg = self.legs.get(pilot)
        if leg:
            bore = max(leg.cost - leg.earned, 0) if leg.whole and leg.units else 0
            self.stowed[pilot] += bore
            self.sums_wanted["expense:fuel"] += leg.cost - bore
            won = leg.won or leg.units > 0
            (self.good.add if won else self.good.discard)((pilot, leg.order))
            self.legs[pilot] = Leg(leg.order, True, won and not over)

    def runs(self, pilot, leg):
        return leg.whole and leg.cost and (leg.units or (pilot, leg.order) in self.good)

    def aloft(self):
        return sum(leg.units for pilot, leg in self.legs.items() if self.runs(pilot, leg))

    def expected(self):
        sums = Counter(self.sums_wanted)
        for pilot, leg in self.legs.items():
            sums["asset:wip" if self.runs(pilot, leg) else "expense:fuel"] += leg.cost
        return sum(self.stowed.values()), 100 * sum(self.held["item:fuel", f"tank:{pilot}"] for pilot in self.pilots), some(sums)


class Leg:
    def __init__(self, order, whole, won=False):
        self.order, self.whole, self.won, self.cost, self.units, self.earned = order, whole, won, 0, 0, 0


class Hull:
    def __init__(self, name, came, cost=None):
        self.name, self.came, self.cost = name, came, cost


class Fate(World):
    def __init__(self, seed):
        super().__init__(["pilot-1"], 50_000)
        dice = random.Random(seed)
        own, late, kill = dice.random() < 0.6, dice.random() < 0.5, dice.choice((0, 0, 6, 11, 27))
        paid, clone, fee = dice.choice((0, 0, 20, 31)), dice.choice((0, 3, 5, 8)), own * dice.choice((0, 2, 4))
        told, net = dice.choice((["both"], ["lost", "told"], ["told", "lost"])), 100 * (paid - clone - fee)
        first = dice.choice((0, net, net if paid else -100 * fee)) if own else 0
        way, asked = 1 if first > 0 else -1, self.ask("spacemolt/self_destruct")
        if own and late:
            self.unclear("pilot-1", asked, *([(*(PAID, "equity:unattributed")[::way], "cr", abs(first), "audit_adjustment")] if first else []))
        elif own:
            self.dies("pilot-1", ["order"], {0: first})
        self.at += own * dice.choice((0, 60_000))
        spot, news = dice.randrange(len(told)), dice.randrange(len(told))
        for number, name in enumerate(told):
            self.dies("pilot-1", [name], {0: (net - first) * (number == spot) + 100 * kill * (number == news)}, {0: [self.felled(kill)] * (kill > 0 and number == news)},
                      cause="self_destruct" if own else "pirate", insurancePayout=paid, cloneCost=clone, selfDestructFee=fee)
        if own and late:
            self.answer("pilot-1", asked, {}, *(("revenue:insurance_payout", "income") if first > 0 else ("expense:casualty_or_disposal", "expense")), abs(first))
        self.sums_wanted = some({"asset:cash": 50_000 + net + 100 * kill, "expense:loss": 100 * (clone + fee), "revenue:recovery": -100 * paid, "revenue:service": -100 * kill})


class Yard(World):
    def __init__(self, seed):
        self.dice, self.names, self.units, self.results = random.Random(seed), itertools.count(1), Counter(), Counter()
        super().__init__([f"pilot-{number}" for number in range(1, self.dice.randint(2, 5))])
        self.came, self.flown, self.docked, self.building, self.sold = {}, {}, {}, [], []
        acts = self.buy, self.buy, self.switch, self.sell, self.scrap, self.sink, self.sink, self.capture, self.order, self.ready, self.surprise, self.regain, self.regain
        for pilots, came in (self.pilots[:-1], "in:opening"), (self.pilots[-1:], "in:given"):
            for pilot in pilots:
                self.join(pilot, came)
            for _ in range(self.dice.randint(4, 30) if self.flown else 0):
                self.dice.choice(acts)(self.dice.choice(sorted(self.flown)))
            self.at = max(self.at, START + HOUR)

    def hull(self, came, cost=None):
        return Hull(f"ship-{next(self.names)}", came, cost)

    def join(self, pilot, came):
        self.fact(pilot, "command", {}, [(f"asset:pilot_wallet:{pilot}", "equity:opening_balance", "cr", 900_000, "starter_capital")])
        self.results.update({"asset:cash": 900_000, "equity:opening" if came == "in:opening" else "equity:contributed": -900_000})
        self.came[pilot], self.flown[pilot], self.docked[pilot] = came, self.hull(came), [self.hull(came) for _ in range(self.dice.randint(0, 2))]

    def works(self, pilot, action, moves=(), /, **details):
        wallet = f"asset:pilot_wallet:{pilot}"
        self.fact(pilot, "command", self.command("spacemolt_ship", action, **details), [
            (*((wallet, other) if amount > 0 else (other, wallet)), "cr", abs(amount), basis) for other, amount, basis in moves])

    def maybe(self, **details):
        return details if self.dice.random() < 0.8 else {}

    def goes(self, hull, way, price=0):
        cost = hull.cost or 0
        if hull.cost is None:
            self.units[hull.came] += 1
        self.units[way] += 1
        self.results["asset:plant"] -= cost
        self.results["asset:cash"] += price
        self.results["revenue:gain"] -= max(price - cost, 0)
        self.results["expense:loss" if way == "out:lost" else "expense:impairment"] += max(cost - price, 0)

    def spare(self, pilot):
        return self.docked[pilot].pop(self.dice.randrange(len(self.docked[pilot]))) if self.docked[pilot] else None

    def buy(self, pilot, name=None):
        price, old = self.dice.randint(1, 9000), self.flown[pilot]
        self.flown[pilot] = Hull(name, "in:bought", price) if name else self.hull("in:bought", price)
        self.docked[pilot].append(old)
        self.units["in:bought"] += 1
        self.results.update({"asset:cash": -price, "asset:plant": price})
        ship = {"ship_id": self.flown[pilot].name}
        self.works(pilot, "buy_listed_ship", [("expense:market_purchase", -price, "cash_realized")], old_ship_id=old.name, **(ship if name else self.maybe(**ship)), **self.maybe(class_id="hauler"))

    def regain(self, pilot):
        ship = self.spare(self.dice.choice(sorted(self.flown))) if self.dice.random() < 0.5 else None
        if ship and ship.cost is not None:
            self.units["out:missing"] += 1
            self.results.update({"asset:plant": -ship.cost, "equity:unidentified": ship.cost})
        if ship or self.sold:
            self.buy(pilot, (ship or self.sold.pop()).name)

    def switch(self, pilot):
        ship = self.spare(pilot)
        if ship:
            old, self.flown[pilot] = self.flown[pilot], ship
            self.docked[pilot].append(old)
            self.works(pilot, "switch_ship", active_ship_id=ship.name, stored_ship_id=old.name)

    def sell(self, pilot):
        ship, price = self.spare(pilot), self.dice.randint(1, 9000)
        if ship:
            self.sold.append(ship)
            self.goes(ship, "out:sold", price)
            self.works(pilot, "sell_ship_to_order", [("revenue:market_sale", price, "cash_realized")], ship_id=ship.name, **self.maybe(class_id="hauler"))

    def scrap(self, pilot):
        ship = self.spare(pilot)
        if ship:
            self.goes(ship, "out:used")
            self.works(pilot, "scrap_ship", scrapped_ship_id=ship.name, modules_to_storage=[], **self.maybe(scrapped_class="hauler"))

    def sink(self, pilot):
        own, cost, paid = self.dice.random() < 0.3, 100 * self.dice.randint(0, 9), 100 * self.dice.randint(0, 90)
        paid, told = 0 if own else paid, ["order"] * own + self.dice.choice((["both"], ["lost", "told"], ["told", "lost"], ["fight", "both"]))
        self.goes(self.flown[pilot], "out:lost")
        self.results.update({"asset:cash": paid - cost, "revenue:recovery": -paid, "expense:loss": cost})
        self.dies(pilot, told, {self.dice.randrange(len(told)): paid - cost}, insurancePayout=paid // 100, cloneCost=cost // 100, **self.maybe(shipLost="hauler"), **self.maybe(cause="self_destruct" if own else "pirate"))
        self.flown[pilot] = self.hull("in:given")

    def capture(self, pilot):
        self.goes(self.flown[pilot], "out:lost")
        self.fact(pilot, "observed", {"events": [{"name": "ship_captured", "detail": {"formerOwnerId": pilot, "shipId": self.flown[pilot].name, "shipClass": "hauler"}}]}, [])
        self.flown[pilot] = self.hull("in:given")

    def order(self, pilot):
        paid = self.dice.randint(1, 9000)
        self.building.append((pilot, self.hull("in:made", paid)))
        self.results.update({"asset:cash": -paid, "asset:restricted": paid})
        self.works(pilot, "commission_ship", [("asset:ship_commission", -paid, "internal_transfer")], commission_id=f"order-{self.building[-1][1].name}", credits_paid=paid / 100)

    def ready(self, _):
        if self.building:
            pilot, ship = self.building.pop(self.dice.randrange(len(self.building)))
            self.results.update({"asset:restricted": -ship.cost, "asset:plant": ship.cost})
            self.stands(pilot, ship)

    def surprise(self, pilot):
        self.stands(pilot, self.hull(self.came[pilot], 0))

    def stands(self, pilot, ship):
        self.units[ship.came] += 1
        self.docked[pilot].append(ship)
        self.fact(pilot, "observed", {"events": [{"name": "ship_commission_complete", "detail": {"commissionId": f"order-{ship.name}", "shipId": ship.name, "shipClass": "hauler"}}]}, [])


class Shop(World):
    BID, SPENT, FEE, SALE = "asset:escrow:pilot:pilot-1", "expense:market_purchase", "expense:exchange_or_service_fee", "revenue:market_sale"
    ASK, LOCKER, GONE, NOBODY = "stock:market_escrow:pilot-1:aurora:water", "stock:pilot_storage:pilot-1:aurora:{}", "expense:cogs_volume:{}", "equity:unattributed"

    def __init__(self, seed, acts=20):
        self.hidden, self.unnamed = Counter(), 0
        super().__init__(["pilot-1"], 10_000_000)
        self.dice, self.offers, self.asks = random.Random(seed), [], []
        self.whole = self.dice.choice((None, "ROUND_FLOOR", "ROUND_HALF_UP", "ROUND_CEILING"))
        self.fact("pilot-1", "command", self.command("spacemolt", "buy", item_id="water", quantity=1000), [
            (self.SPENT, PAID, "cr", 200_000, "cash_realized"), (self.LOCKER.format("water"), "revenue:purchase_volume:water", "item:water", 1000, "cash_realized")])
        self.cash_left, self.cost, self.fees, self.earned, self.water, self.ore = 10_000_000 - 200_000, 0, 0, 0, 1000, 0
        for _ in range(self.dice.randint(3, acts)):
            acts = [(self.place, None), (self.show, None), *((act, one) for one in self.offers for act in (self.fill, self.fill, self.undo, self.change)), *((act, one) for one in self.asks for act in (self.sell, self.sell, self.take))]
            act, one = self.dice.choice(acts)
            act(*[one] * (one is not None))
        self.fact("pilot-1", "observed", {}, [])

    def fact(self, pilot, kind, payload, moves, **more):
        if kind != "signal":
            for lot, unit, causes, nobody in (self.BID, "cr", (self.SPENT, self.SALE), self.NOBODY), (self.ASK, "item:water", (self.GONE.format("water"),), f"{self.NOBODY}:water"):
                shown = self.hidden.pop(lot, 0) + sum(amount * ((sink == lot) - (source == lot)) for sink, source, _, amount, _ in moves)
                named = [one for sink, source, kept, _, _ in moves for one in (sink, source) if kept == unit and one in causes]
                moves = [move for move in moves if lot not in move[:2]] + self.moves((named or [nobody])[0], lot, shown, unit, "cash_realized" if named else "audit_adjustment")
                told = [one["detail"] for one in payload.get("events") or () if one["detail"]["side"] == ("buy" if unit == "cr" else "sell")]
                worth = sum(one["quantity"] * (100 * one["priceEach"] if unit == "cr" else 1) for one in told)
                self.unnamed += kind == "observed" and len({one["counterpartyPilotId"] for one in told}) > 1 and shown < 0 and shown != -worth
        return super().fact(pilot, kind, payload, moves, **more)

    def hide(self, lot, amount):
        self.hidden[lot] += amount
        if self.dice.random() < 0.5:
            self.fact("pilot-1", "observed", {}, [])

    @property
    def tax(self):
        return sum(self.estimate(offer) for offer in self.offers)

    @property
    def waits(self):
        return self.tax + sum(100 * (offer.units - offer.gone) * offer.price for offer in self.offers)

    @property
    def places(self):
        shown = sum(ask.units for ask in self.asks)
        return some({"water asks:aurora:pilot-1": shown, "water locker:aurora": self.water - shown, "ore locker:aurora": self.ore})

    @staticmethod
    def estimate(offer):
        return offer.tax - int((Decimal(offer.tax) * offer.gone / offer.units + Decimal("0.5")).to_integral_value("ROUND_FLOOR"))

    def rounded(self, centi):
        return 100 * int((Decimal(centi) / 100).to_integral_value(self.whole)) if self.whole else int(centi)

    def kept(self, offer):
        return self.rounded(Decimal(offer.levied) * (offer.units - offer.gone) / offer.units) if self.whole else self.estimate(offer)

    @classmethod
    def moves(cls, source, sink, amount, unit="cr", basis="cash_realized"):
        return [(sink, source, unit, amount, basis)] if amount > 0 else [(source, sink, unit, -amount, basis)] if amount else []

    def answer(self, action, args, details, rows, events=()):
        self.fact("pilot-1", "command", {**self.command("spacemolt_market", action, **details), "args": args, **({"events": events} if events else {})}, rows)

    def seen(self, rows, events=()):
        if rows:
            self.fact("pilot-1", "observed", {"events": events} if events else {}, rows)

    def tell(self, action, args, details, paid, rose):
        way, late = 1 if paid > 0 else -1, self.dice.choice((None, None, "before", "with", "after"))
        cash, lot = self.moves(self.NOBODY, PAID, paid, basis="audit_adjustment"), self.moves(self.NOBODY, self.BID, rose, basis="audit_adjustment")
        if late is None:
            shown, cause = self.dice.random() < 0.7, self.SALE if paid > 0 else self.SPENT
            self.answer(action, args, details, [*self.moves(cause, PAID, paid), *(self.moves(cause, self.BID, rose) if shown else [])])
            return None if shown else self.hide(self.BID, rose)
        asked = self.ask(f"spacemolt_market/{action}", **args)
        self.seen(cash if late == "before" else [])
        self.unclear("pilot-1", asked, *(cash if late == "with" else []))
        rule = self.moves(self.SPENT, self.BID, rose) if rose > 0 else []
        self.fact("pilot-1", "signal", {"signal": "command_resolved", "detail": {**asked, "outcome": "acknowledged", "details": details}}, rule, seen=False)
        self.fact("pilot-1", "observed", {}, [*(cash if late == "after" else []), *([] if rule else lot)])

    def place(self):
        units, price, name, fee = self.dice.randint(1, 30), self.dice.randint(1, 40), f"bid-{self.seq}", 100 * self.dice.choice((0, 0, 1, 4))
        worth, rate = 100 * units * price, self.dice.choice((0, 3, 5, 7))
        tax = self.rounded(Decimal(worth * rate) / 100)
        self.tell("create_buy_order", {"item_id": "ore", "quantity": units, "price_each": price}, {
            "order_id": name, "item_id": "ore", "price_each": price, "quantity": units, "quantity_listed": units, "remaining_escrowed": (worth + tax) / 100, **({"listing_fee": fee / 100} if fee else {})},
            -worth - tax - fee, worth)
        self.offers.append(SimpleNamespace(name=name, units=units, price=price, rate=rate, tax=tax, levied=tax, gone=0))
        self.cash_left, self.fees = self.cash_left - worth - tax - fee, self.fees + fee

    def told(self, side, item, units, order):
        some = self.dice.choice((0, 0, self.dice.randint(0, units)))
        return Fills.told(*((side, item, part, order.price, who) for part, who in ((units - some, "vega"), (some, "kestrel")) if part), orderId=order.name)

    def bought(self, offer, units):
        before = self.estimate(offer)
        offer.gone += units
        self.ore, self.cost = self.ore + units, self.cost + 100 * units * offer.price + before - self.estimate(offer)
        return self.told("buy", "ore", units, offer)

    def fill(self, offer):
        units = self.dice.randint(1, offer.units - offer.gone)
        self.seen([*self.moves(self.BID, self.SPENT, 100 * units * offer.price), *self.moves("revenue:purchase_volume:ore", self.LOCKER.format("ore"), units, "item:ore")], self.bought(offer, units))
        if offer.gone == offer.units:
            self.offers.remove(offer)

    def unheard(self, offer):
        left = offer.units - offer.gone
        units = self.dice.randint(1, left - 1) if left > 1 and self.dice.random() < 0.5 else 0
        return units, 100 * units * offer.price, self.bought(offer, units) if units else (), self.dice.choice(("at once", "goods later", "told later", "all later"))

    def beside(self, offer):
        others = [one for one in self.offers if one is not offer]
        if not others or self.dice.random() < 0.5:
            return 0, 0, ()
        other = self.dice.choice(others)
        units = self.dice.randint(1, other.units - other.gone)
        more = self.bought(other, units)
        if other.gone == other.units:
            self.offers.remove(other)
        return units, 100 * units * other.price, more

    def after(self, offer, action, args, details, cause, money, rose, believed, units, worth, told, how):
        ore, held = f"item:ore", self.LOCKER.format("ore")
        now, rows = how in ("at once", "goods later"), money if how == "all later" else [*money, *self.moves(cause, self.BID, believed if how == "told later" else rose)]
        goods = self.moves(self.GONE.format("ore") if action == "cancel_order" else "revenue:purchase_volume:ore", held, units, ore)
        self.answer(action, args, details, rows + goods * (how == "at once"), told if now else ())
        if how == "goods later":
            self.seen(self.moves("equity:unattributed:ore", held, units, ore, "audit_adjustment"))
        elif not now:
            more, price, others = self.beside(offer)
            shown = price - rose + believed * (how == "told later")
            self.seen([*self.moves("revenue:purchase_volume:ore", held, units + more, ore), *self.moves(self.BID, self.SPENT, shown)], (*told, *others))

    def change(self, offer):
        price, before = self.dice.choice([one for one in range(1, 41) if one != offer.price]), offer.units - offer.gone
        units, worth, told, how = self.unheard(offer)
        left, kept = offer.units - offer.gone, self.kept(offer)
        rose, fee = 100 * left * (price - offer.price), 100 * self.dice.choice((0, 0, 1, 4)) * (price > offer.price)
        levied = self.rounded(Decimal(100 * left * price * offer.rate) / 100)
        paid = rose + levied - kept
        money = self.moves(PAID, self.SPENT, paid + fee) if paid > 0 else [*self.moves(self.SPENT, PAID, -paid - fee), *self.moves(self.SPENT, self.FEE, fee)]
        details = {"order_id": offer.name, "old_price": offer.price, "new_price": price, **({"listing_fee": fee / 100} if fee else {})}
        believed = 100 * before * (price - offer.price)
        offer.tax, offer.levied, offer.units, offer.gone, offer.price = self.estimate(offer) + levied - kept, levied, left, 0, price
        self.cash_left, self.fees = self.cash_left - paid - fee, self.fees + fee
        if units:
            self.after(offer, "modify_order", {"order_id": offer.name, "new_price": price}, details, self.SPENT, money, rose - worth, believed, units, worth, told, how)
        else:
            shown, more = self.dice.random() < 0.7, self.dice.randint(0, left - 1) if self.dice.random() < 0.4 else 0
            told, rose = self.bought(offer, more) if more else (), rose - 100 * more * price
            self.answer("modify_order", {"order_id": offer.name, "new_price": price}, details, [
                *money, *self.moves("revenue:purchase_volume:ore", self.LOCKER.format("ore"), more, "item:ore"),
                *(self.moves(self.SPENT, self.BID, rose) + self.moves(self.SPENT, self.FEE, fee * (paid > 0))) * shown], told)
            if not shown:
                self.hide(self.BID, rose)

    def undo(self, offer):
        before = offer.units - offer.gone
        units, worth, told, how = self.unheard(offer)
        rest, kept = 100 * (offer.units - offer.gone) * offer.price, self.kept(offer)
        over = self.estimate(offer) - kept
        args, details = {"order_id": offer.name}, {"order_id": offer.name, "returned_credits": (rest + kept) / 100}
        if units:
            self.after(offer, "cancel_order", args, details, self.SALE, self.moves(self.SALE, PAID, rest + kept), -rest - worth, -rest - worth, units, worth, told, how)
        else:
            self.tell("cancel_order", args, details, rest + kept, -rest)
        self.cash_left, self.cost, self.fees = self.cash_left + rest + kept, self.cost + over * (units > 0), self.fees + over * (not units)
        self.offers.remove(offer)

    def show(self):
        units, price, name, fee = self.dice.randint(1, 30), self.dice.randint(1, 40), f"ask-{self.seq}", 100 * self.dice.choice((0, 0, 1, 4))
        gone, shown = self.GONE.format("water"), self.dice.random() < 0.7
        self.answer("create_sell_order", {"item_id": "water", "quantity": units, "price_each": price}, {
            "order_id": name, "item_id": "water", "price_each": price, "quantity": units, "quantity_listed": units, **({"listing_fee": fee / 100} if fee else {})}, [
                *self.moves(self.LOCKER.format("water"), gone, units, "item:water"), *self.moves(gone, self.ASK, units * shown, "item:water"), *self.moves(PAID, self.FEE, fee)])
        if not shown:
            self.hide(self.ASK, units)
        self.asks.append(SimpleNamespace(name=name, units=units, price=price))
        self.cash_left, self.fees = self.cash_left - fee, self.fees + fee

    def sold(self, ask, units):
        worth = 100 * units * ask.price
        ask.units, self.water, self.earned, self.cash_left = ask.units - units, self.water - units, self.earned + worth, self.cash_left + worth
        return worth, self.told("sell", "water", units, ask)

    def sell(self, ask):
        units = self.dice.randint(1, ask.units)
        worth, told = self.sold(ask, units)
        self.seen([*self.moves(self.SALE, PAID, worth), *self.moves(self.ASK, self.GONE.format("water"), units, "item:water")], told)
        if not ask.units:
            self.asks.remove(ask)

    def take(self, ask):
        before, gone, water = ask.units, self.GONE.format("water"), "item:water"
        units = self.dice.randint(0, before - 1)
        (worth, told), how = self.sold(ask, units) if units else (0, ()), self.dice.choice(("at once", "told later", "all later"))
        back, rest, money = self.moves(gone, self.LOCKER.format("water"), ask.units, water), self.moves(self.ASK, gone, before, water), self.moves(self.SALE, PAID, worth)
        now = how == "at once" or not units
        self.answer("cancel_order", {"order_id": ask.name}, {"order_id": ask.name, "returned_items": {"item_id": "water", "quantity": ask.units}}, back + rest * (how != "all later") + money * now, told if now else ())
        self.seen(rest * (how == "all later") + money * (not now), () if now else told)
        self.asks.remove(ask)


class Desk(Shop):
    BID, TILL, READ, ASK = "asset:escrow:faction", "asset:treasury_clearing", "asset:faction_treasury", "stock:faction_market_escrow:aurora:water"
    MORE, LESS = "revenue:faction_treasury_unattributed", "expense:faction_treasury_unattributed"
    LOCKER, MADE = "stock:lockbox:aurora:{}", "revenue:purchase_volume:{}"

    def __init__(self, seed, acts=20):
        World.__init__(self, [])
        self.dice, self.offers, self.asks = random.Random(seed), [], []
        self.whole = self.dice.choice((None, None, None, "ROUND_FLOOR", "ROUND_HALF_UP", "ROUND_CEILING"))
        self.cash_left, self.fees, self.earned, self.water, self.cost, self.stored = 10_000_000 - 200_000, 0, 0, 1000, Counter(), Counter()
        self.fact(None, "command", {}, [(self.READ, "equity:opening_balance", "cr", 10_000_000, "starter_capital")])
        self.desk("create_buy_order", {"order_id": "first", "item_id": "water", "quantity": 1000, "price_each": 2, "quantity_filled": 1000, "quantity_listed": 0, "total_escrowed": 2000, "total_spent": 2000}, [
            *self.moves(self.TILL, self.SPENT, 200_000), *self.moves(self.MADE.format("water"), self.LOCKER.format("water"), 1000, "item:water")])
        for _ in range(self.dice.randint(3, acts)):
            acts = [(self.place, None), (self.show, None), (self.read, None), *((act, one) for one in self.offers for act in (self.fill, self.fill, self.undo, *[self.change] * (not self.whole), *[self.say] * bool(one.late))),
                    *((act, one) for one in self.asks for act in (self.sell, self.sell, self.take, self.dress))]
            act, one = self.dice.choice(acts)
            act(*[one] * (one is not None))
        for offer in self.offers:
            self.say(offer)
        self.read()

    def fact(self, pilot, kind, payload, moves, **more):
        return World.fact(self, pilot, kind, payload, moves, seen=False)

    @property
    def waiting(self):
        return self.waits - self.sums["cr", self.BID]

    @property
    def costs(self):
        return some({**self.cost, "water": 200 * self.water})

    @property
    def places(self):
        shown = sum(ask.units for ask in self.asks)
        return some({"water asks:aurora:faction": shown, "water aurora": self.water - shown, **{f"{item} aurora": units for item, units in self.stored.items()}})

    @classmethod
    def looked(cls, cleared, off):
        return [*cls.moves(cls.TILL, cls.READ, cleared, basis="internal_transfer"), *cls.moves(cls.MORE if off > 0 else cls.LESS, cls.READ, off, basis="audit_adjustment")]

    @classmethod
    def placed(cls, results):
        rows = []
        for one in results:
            put, spent, back, fee = (round(100 * one.get(name, 0)) for name in ("total_escrowed", "total_spent", "escrow_refunded", "listing_fee"))
            rows += [*cls.moves(cls.TILL, cls.BID, put - spent, basis="internal_transfer"), *cls.moves(cls.TILL, cls.SPENT, spent), *cls.moves(cls.TILL, cls.FEE, fee), *cls.moves(cls.BID, cls.TILL, back, basis="internal_transfer"),
                     *cls.moves(cls.MADE.format(one["item_id"]), cls.LOCKER.format(one["item_id"]), one["quantity_filled"], f"item:{one['item_id']}")]
        return rows

    @classmethod
    def came(cls, item, units, worth):
        return [*cls.moves(cls.BID, cls.SPENT, worth), *cls.moves(cls.MADE.format(item), cls.LOCKER.format(item), units, f"item:{item}")]

    @classmethod
    def left(cls, units, worth):
        return [*cls.moves(cls.SALE, cls.TILL, worth), *cls.moves(cls.ASK, cls.GONE.format("water"), units, "item:water")]

    def read(self):
        cleared = self.sums["cr", self.TILL]
        rows = self.looked(cleared, self.cash_left - cleared - self.sums["cr", self.READ])
        if rows:
            self.fact("pilot-1", "read", {}, rows)

    def desk(self, action, details, rows, events=(), tool="spacemolt_faction_commerce"):
        self.fact("pilot-1", "command", {**self.command(tool, action, **details), "events": list(events)}, rows)

    def market(self, action, details, rows, events=()):
        if action == "cancel_order" or self.dice.random() < 0.7:
            self.desk(action, details, rows, events, "spacemolt_market")
            return
        asked = self.ask(f"spacemolt_market/{action}")
        self.unclear("pilot-1", asked)
        self.read()
        self.fact("pilot-1", "signal", {"signal": "command_resolved", "detail": {**asked, "outcome": "acknowledged", "details": details}, "events": list(events)}, rows)

    def told(self, *trade):
        return [{**one, "detail": {**one["detail"], "factionOrder": True}} for one in super().told(*trade)]

    def bought(self, offer, units):
        before = self.estimate(offer)
        offer.gone += units
        self.stored[offer.item] += units
        self.cost[offer.item] += 100 * units * offer.price + before - self.estimate(offer)
        if offer.gone == offer.units:
            self.offers.remove(offer)
        offer.late.append((self.came(offer.item, units, 100 * units * offer.price), self.told("buy", offer.item, units, offer)))

    def heard(self, *offers):
        news = [one for offer in offers for one in offer.late]
        for offer in offers:
            offer.late = []
        return [row for rows, _ in news for row in rows], [one for _, told in news for one in told]

    def say(self, offer):
        self.seen(*self.heard(offer))

    def fill(self, offer):
        self.bought(offer, self.dice.randint(1, offer.units - offer.gone))
        self.say(offer)

    def unheard(self, offer):
        left = offer.units - offer.gone
        if left > 1 and self.dice.random() < 0.5:
            self.bought(offer, self.dice.randint(1, left - 1))

    def place(self):
        others = [one for one in [self.dice.choice([None, None, *self.offers])] if one]
        for one in others:
            self.bought(one, self.dice.randint(1, one.units - one.gone))
        rows, told = self.heard(*others)
        results = []
        for number in range(self.dice.choice((1, 1, 2, 3))):
            units, price, rate, fee = self.dice.randint(1, 30), self.dice.randint(1, 40), self.dice.choice((0, 3, 5, 7)), 100 * self.dice.choice((0, 0, 1, 4))
            item, done, name = self.dice.choice(("ore", "ore", "steel")), self.dice.choice((0, 0, self.dice.randint(0, units))), f"bid-{self.seq}-{number}"
            most, least, rest = (100 * count * each for count, each in ((done, price), (done, self.dice.randint(1, price)), (units - done, price)))
            held, spent, tax = (worth * named + self.rounded(Decimal(worth * rate) / 100) for worth, named in ((most, 1), (least, 1), (rest, 0)))
            results.append({"success": True, "order_id": name, "item_id": item, "quantity": units, "price_each": price, "quantity_filled": done, "quantity_listed": units - done,
                            "total_escrowed": (held + rest + tax) / 100, "total_spent": spent / 100, "escrow_refunded": (held - spent) / 100, "listing_fee": fee / 100})
            self.cash_left, self.fees = self.cash_left - spent - rest - tax - fee, self.fees + fee
            self.cost[item], self.stored[item] = self.cost[item] + spent, self.stored[item] + done
            self.offers += [SimpleNamespace(name=name, item=item, units=units - done, price=price, been={price}, rate=rate, tax=tax, levied=tax, gone=0, late=[])] * (done < units)
        self.desk("create_buy_order", results[0] if len(results) == 1 else {"results": results}, [*self.placed(results), *rows], told)

    def ends(self, action, details, rows, offers, older):
        now = self.dice.random() < 0.5
        newer = [one.late[count:] for one, count in zip(offers, older)]
        for one, count in zip(offers, older):
            one.late = one.late if now else one.late[:count]
        goods, told = self.heard(*offers)
        self.market(action, details, rows + goods, told)
        for one, late in zip(offers, newer * (not now)):
            one.late = late
            if late and (action == "cancel_order" or one not in self.offers or self.dice.random() < 0.5):
                if self.dice.random() < 0.5:
                    self.read()
                self.say(one)

    def change(self, offer):
        others, results = [one for one in self.offers if one is not offer], []
        changed = [offer, *self.dice.sample(others, min(len(others), self.dice.choice((0, 0, 1, 2))))]
        older = [len(one.late) for one in changed]
        for one in changed:
            self.unheard(one)
            price, left, kept, fee = self.dice.choice([price for price in range(1, 41) if price not in one.been]), one.units - one.gone, self.estimate(one), 100 * self.dice.choice((0, 0, 1, 4))
            one.been.add(price)
            levied = (2 * kept * price + one.price) // (2 * one.price)
            self.cash_left, self.fees = self.cash_left - 100 * left * (price - one.price) - levied + kept - fee, self.fees + fee
            results.append({"success": True, "order_id": one.name, "old_price": one.price, "new_price": price, "listing_fee": fee / 100})
            one.tax, one.units, one.gone, one.price = levied, left, 0, price
            if self.dice.random() < 0.3:
                self.bought(one, self.dice.randint(1, left))
        self.ends("modify_order", results[0] if len(results) == 1 else {"results": results}, [], changed, older)

    def undo(self, offer):
        older = len(offer.late)
        self.unheard(offer)
        rest, kept, heard = 100 * (offer.units - offer.gone) * offer.price, self.kept(offer), len(offer.late) > older
        over = self.estimate(offer) - kept
        self.cash_left, self.fees = self.cash_left + rest + kept, self.fees + over * (not heard)
        self.cost[offer.item] += over * heard
        self.offers.remove(offer)
        self.ends("cancel_order", {"order_id": offer.name, "faction_order": True, "returned_credits": (rest + kept) / 100}, self.moves(self.BID, self.TILL, rest + kept, basis="internal_transfer"), [offer], [older])

    def show(self):
        units, price, name, fee = self.dice.randint(1, 30), self.dice.randint(1, 40), f"ask-{self.seq}", 100 * self.dice.choice((0, 0, 1, 4))
        done, water, unit = self.dice.choice((0, 0, self.dice.randint(0, units))), self.LOCKER.format("water"), "item:water"
        self.desk("create_sell_order", {"order_id": name, "item_id": "water", "price_each": price, "quantity": units, "quantity_filled": done, "quantity_listed": units - done, "total_earned": done * price, "listing_fee": fee / 100}, [
            *self.moves(self.TILL, self.FEE, fee), *self.moves(self.SALE, self.TILL, 100 * done * price), *self.moves(water, self.ASK, units - done, unit, "internal_transfer"), *self.moves(water, self.GONE.format("water"), done, unit)])
        self.asks += [SimpleNamespace(name=name, units=units - done, price=price)] * (done < units)
        self.cash_left, self.fees, self.earned, self.water = self.cash_left + 100 * done * price - fee, self.fees + fee, self.earned + 100 * done * price, self.water - done

    def sell(self, ask):
        units = self.dice.randint(1, ask.units)
        worth, told = self.sold(ask, units)
        self.seen(self.left(units, worth), told)
        if not ask.units:
            self.asks.remove(ask)

    def dress(self, ask):
        price, fee = self.dice.choice([price for price in range(1, 41) if price != ask.price]), 100 * self.dice.choice((0, 1, 4))
        old, ask.price, self.cash_left, self.fees = ask.price, price, self.cash_left - fee, self.fees + fee
        self.market("modify_order", {"order_id": ask.name, "old_price": old, "new_price": price, "listing_fee": fee / 100}, [])

    def take(self, ask):
        units, now = self.dice.randint(0, ask.units - 1), self.dice.random() < 0.5
        worth, told = self.sold(ask, units) if units else (0, [])
        self.desk("cancel_order", {"order_id": ask.name, "faction_order": True, "returned_items": {"item_id": "water", "quantity": ask.units}}, [
            *self.moves(self.ASK, self.LOCKER.format("water"), ask.units, "item:water", "internal_transfer"), *self.left(units, worth) * now], told * now, "spacemolt_market")
        self.seen(self.left(units, worth) * (not now), told)
        self.asks.remove(ask)


def read_lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def run(command, *files):
    return subprocess.run([PROGRAM, command, *files], capture_output=True, text=True)


def needs(test, command, *files):
    ran = run(command, *files)
    if ran.returncode and re.search("not built yet|Usage", ran.stderr):
        test.skipTest(f"this program has no command {command} yet")
    test.assertEqual(ran.returncode, 0, ran.stderr)
    return ran.stdout


if __name__ == "__main__":
    PROGRAM = str(Path(sys.argv.pop(1)).resolve())
    unittest.main()
